"""
Tool: youtube_channel_info.py
Description: Get channel statistics and metadata using the YouTube Data API v3.

Inputs:
    --channel_ids: Comma-separated channel IDs OR path to CSV with channel_id column
    --output: Output CSV path (default: .tmp/channel_info.csv)

Outputs:
    CSV file with columns: channel_id, title, description, subscriber_count,
    video_count, view_count, created_at, country, custom_url, thumbnail_url

Example:
    python tools/youtube_channel_info.py --channel_ids "UC123,UC456"
    python tools/youtube_channel_info.py --channel_ids .tmp/video_stats.csv
"""

import os
import sys
import argparse
import json
import logging
import csv
from pathlib import Path
from typing import List, Dict, Optional, Set

from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.google_auth import get_credentials, get_youtube_service, DEFAULT_SCOPES

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()


def load_channel_ids(source: str) -> List[str]:
    """
    Load channel IDs from comma-separated string or CSV file.

    Args:
        source: Comma-separated IDs or path to CSV file

    Returns:
        List of unique channel IDs
    """
    seen: Set[str] = set()
    channel_ids: List[str] = []

    # Check if it's a file path
    if source.endswith('.csv') or os.path.isfile(source):
        try:
            project_root = Path(__file__).parent.parent
            file_path = project_root / source if not os.path.isabs(source) else Path(source)

            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    channel_id = row.get('channel_id', '').strip()
                    if channel_id and channel_id not in seen:
                        seen.add(channel_id)
                        channel_ids.append(channel_id)

            logger.info(f"Loaded {len(channel_ids)} unique channel IDs from {file_path}")
            return channel_ids

        except Exception as e:
            logger.error(f"Failed to load channel IDs from file: {e}")
            return []
    else:
        # Treat as comma-separated IDs
        for cid in source.split(','):
            cid = cid.strip()
            if cid and cid not in seen:
                seen.add(cid)
                channel_ids.append(cid)

        logger.info(f"Parsed {len(channel_ids)} unique channel IDs from input")
        return channel_ids


def get_channel_info(youtube_service, channel_ids: List[str]) -> List[Dict]:
    """
    Get detailed information for a batch of channels.

    Args:
        youtube_service: Authenticated YouTube API service
        channel_ids: List of channel IDs (max 50 per request)

    Returns:
        List of channel information dictionaries
    """
    channels = []

    # Process in batches of 50 (API limit)
    for i in range(0, len(channel_ids), 50):
        batch = channel_ids[i:i+50]
        ids_string = ','.join(batch)

        try:
            request = youtube_service.channels().list(
                part='snippet,statistics,contentDetails,brandingSettings',
                id=ids_string
            )
            response = request.execute()

            for item in response.get('items', []):
                channel = parse_channel_item(item)
                if channel:
                    channels.append(channel)

            logger.info(f"Fetched info for batch {i//50 + 1}, total: {len(channels)}")

        except Exception as e:
            logger.error(f"Failed to fetch batch starting at {i}: {e}")
            continue

    return channels


def parse_channel_item(item: Dict) -> Optional[Dict]:
    """
    Parse a channel item from the API response.

    Args:
        item: Channel item from API response

    Returns:
        Parsed channel dictionary
    """
    try:
        snippet = item.get('snippet', {})
        statistics = item.get('statistics', {})
        branding = item.get('brandingSettings', {}).get('channel', {})

        # Get best available thumbnail
        thumbnails = snippet.get('thumbnails', {})
        thumbnail_url = (
            thumbnails.get('high', {}).get('url') or
            thumbnails.get('medium', {}).get('url') or
            thumbnails.get('default', {}).get('url', '')
        )

        # Handle hidden subscriber counts
        subscriber_count = statistics.get('subscriberCount', '0')
        if statistics.get('hiddenSubscriberCount', False):
            subscriber_count = 'hidden'
        else:
            subscriber_count = int(subscriber_count)

        channel = {
            'channel_id': item.get('id', ''),
            'title': snippet.get('title', ''),
            'description': snippet.get('description', '')[:500],  # Truncate
            'subscriber_count': subscriber_count,
            'video_count': int(statistics.get('videoCount', 0)),
            'view_count': int(statistics.get('viewCount', 0)),
            'created_at': snippet.get('publishedAt', ''),
            'country': snippet.get('country', ''),
            'custom_url': snippet.get('customUrl', ''),
            'thumbnail_url': thumbnail_url,
            'keywords': branding.get('keywords', ''),
        }

        return channel

    except Exception as e:
        logger.warning(f"Error parsing channel item: {e}")
        return None


def save_to_csv(channels: List[Dict], output_path: str) -> bool:
    """
    Save channel information to CSV file.

    Args:
        channels: List of channel dictionaries
        output_path: Path to output CSV file

    Returns:
        True if successful, False otherwise
    """
    if not channels:
        logger.warning("No channels to save")
        return False

    try:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            'channel_id', 'title', 'description', 'subscriber_count',
            'video_count', 'view_count', 'created_at', 'country',
            'custom_url', 'thumbnail_url', 'keywords'
        ]

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(channels)

        logger.info(f"Saved {len(channels)} channels to {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to save CSV: {e}")
        return False


def main(
    channel_ids: str,
    output: str = '.tmp/channel_info.csv'
) -> Dict:
    """
    Main function to get channel information and save results.

    Args:
        channel_ids: Comma-separated IDs or path to CSV
        output: Output CSV path

    Returns:
        Dict with status and results info
    """
    # Load channel IDs
    ids_list = load_channel_ids(channel_ids)

    if not ids_list:
        return {
            'status': 'error',
            'message': 'No channel IDs provided or loaded'
        }

    logger.info(f"Processing {len(ids_list)} channel IDs")

    # Get credentials and service
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    youtube = get_youtube_service(creds)

    # Get channel information
    channels = get_channel_info(youtube, ids_list)

    # Save results
    project_root = Path(__file__).parent.parent
    output_path = project_root / output

    if save_to_csv(channels, str(output_path)):
        # Calculate summary stats
        total_subs = sum(
            c['subscriber_count'] for c in channels
            if isinstance(c['subscriber_count'], int)
        )
        total_videos = sum(c['video_count'] for c in channels)

        return {
            'status': 'success',
            'message': f'Retrieved info for {len(channels)} channels',
            'channel_count': len(channels),
            'total_subscribers': total_subs,
            'total_videos': total_videos,
            'output_file': str(output_path)
        }
    else:
        return {
            'status': 'error',
            'message': 'Failed to save results',
            'channel_count': len(channels)
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Get YouTube channel statistics and metadata'
    )
    parser.add_argument(
        '--channel_ids',
        type=str,
        required=True,
        help='Comma-separated channel IDs or path to CSV with channel_id column'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='.tmp/channel_info.csv',
        help='Output CSV path (default: .tmp/channel_info.csv)'
    )

    args = parser.parse_args()

    result = main(
        channel_ids=args.channel_ids,
        output=args.output
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
