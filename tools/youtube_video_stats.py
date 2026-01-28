"""
Tool: youtube_video_stats.py
Description: Get detailed statistics for YouTube videos using the YouTube Data API v3.

Inputs:
    --video_ids: Comma-separated video IDs OR path to CSV with video_id column
    --output: Output CSV path (default: .tmp/video_stats.csv)

Outputs:
    CSV file with columns: video_id, title, channel_id, channel_title,
    published_at, view_count, like_count, comment_count, duration, tags,
    category_id, thumbnail_url, description

Example:
    python tools/youtube_video_stats.py --video_ids "abc123,def456,ghi789"
    python tools/youtube_video_stats.py --video_ids .tmp/search_results.csv
"""

import os
import sys
import argparse
import json
import logging
import csv
from pathlib import Path
from typing import List, Dict, Optional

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


def load_video_ids(source: str) -> List[str]:
    """
    Load video IDs from comma-separated string or CSV file.

    Args:
        source: Comma-separated IDs or path to CSV file

    Returns:
        List of video IDs
    """
    # Check if it's a file path
    if source.endswith('.csv') or os.path.isfile(source):
        try:
            project_root = Path(__file__).parent.parent
            file_path = project_root / source if not os.path.isabs(source) else Path(source)

            video_ids = []
            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    if 'video_id' in row and row['video_id']:
                        video_ids.append(row['video_id'])

            logger.info(f"Loaded {len(video_ids)} video IDs from {file_path}")
            return video_ids

        except Exception as e:
            logger.error(f"Failed to load video IDs from file: {e}")
            return []
    else:
        # Treat as comma-separated IDs
        video_ids = [vid.strip() for vid in source.split(',') if vid.strip()]
        logger.info(f"Parsed {len(video_ids)} video IDs from input")
        return video_ids


def get_video_statistics(youtube_service, video_ids: List[str]) -> List[Dict]:
    """
    Get detailed statistics for a batch of videos.

    Args:
        youtube_service: Authenticated YouTube API service
        video_ids: List of video IDs (max 50 per request)

    Returns:
        List of video statistics dictionaries
    """
    videos = []

    # Process in batches of 50 (API limit)
    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i+50]
        ids_string = ','.join(batch)

        try:
            request = youtube_service.videos().list(
                part='snippet,statistics,contentDetails,topicDetails',
                id=ids_string
            )
            response = request.execute()

            for item in response.get('items', []):
                video = parse_video_item(item)
                if video:
                    videos.append(video)

            logger.info(f"Fetched stats for batch {i//50 + 1}, total: {len(videos)}")

        except Exception as e:
            logger.error(f"Failed to fetch batch starting at {i}: {e}")
            continue

    return videos


def parse_video_item(item: Dict) -> Optional[Dict]:
    """
    Parse a video item from the API response.

    Args:
        item: Video item from API response

    Returns:
        Parsed video dictionary
    """
    try:
        snippet = item.get('snippet', {})
        statistics = item.get('statistics', {})
        content_details = item.get('contentDetails', {})
        topic_details = item.get('topicDetails', {})

        # Get best available thumbnail
        thumbnails = snippet.get('thumbnails', {})
        thumbnail_url = (
            thumbnails.get('maxres', {}).get('url') or
            thumbnails.get('high', {}).get('url') or
            thumbnails.get('medium', {}).get('url') or
            thumbnails.get('default', {}).get('url', '')
        )

        # Parse tags
        tags = snippet.get('tags', [])
        tags_string = ','.join(tags[:20]) if tags else ''  # Limit to 20 tags

        # Parse topic categories
        topic_categories = topic_details.get('topicCategories', [])
        topics_string = ','.join(topic_categories) if topic_categories else ''

        video = {
            'video_id': item.get('id', ''),
            'title': snippet.get('title', ''),
            'channel_id': snippet.get('channelId', ''),
            'channel_title': snippet.get('channelTitle', ''),
            'published_at': snippet.get('publishedAt', ''),
            'description': snippet.get('description', '')[:1000],  # Truncate
            'view_count': int(statistics.get('viewCount', 0)),
            'like_count': int(statistics.get('likeCount', 0)),
            'comment_count': int(statistics.get('commentCount', 0)),
            'duration': content_details.get('duration', ''),
            'tags': tags_string,
            'category_id': snippet.get('categoryId', ''),
            'thumbnail_url': thumbnail_url,
            'topic_categories': topics_string,
        }

        return video

    except Exception as e:
        logger.warning(f"Error parsing video item: {e}")
        return None


def save_to_csv(videos: List[Dict], output_path: str) -> bool:
    """
    Save video statistics to CSV file.

    Args:
        videos: List of video dictionaries
        output_path: Path to output CSV file

    Returns:
        True if successful, False otherwise
    """
    if not videos:
        logger.warning("No videos to save")
        return False

    try:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        fieldnames = [
            'video_id', 'title', 'channel_id', 'channel_title',
            'published_at', 'view_count', 'like_count', 'comment_count',
            'duration', 'tags', 'category_id', 'thumbnail_url',
            'description', 'topic_categories'
        ]

        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(videos)

        logger.info(f"Saved {len(videos)} videos to {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to save CSV: {e}")
        return False


def main(
    video_ids: str,
    output: str = '.tmp/video_stats.csv'
) -> Dict:
    """
    Main function to get video statistics and save results.

    Args:
        video_ids: Comma-separated IDs or path to CSV
        output: Output CSV path

    Returns:
        Dict with status and results info
    """
    # Load video IDs
    ids_list = load_video_ids(video_ids)

    if not ids_list:
        return {
            'status': 'error',
            'message': 'No video IDs provided or loaded'
        }

    logger.info(f"Processing {len(ids_list)} video IDs")

    # Get credentials and service
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    youtube = get_youtube_service(creds)

    # Get video statistics
    videos = get_video_statistics(youtube, ids_list)

    # Save results
    project_root = Path(__file__).parent.parent
    output_path = project_root / output

    if save_to_csv(videos, str(output_path)):
        # Calculate some summary stats
        total_views = sum(v['view_count'] for v in videos)
        total_likes = sum(v['like_count'] for v in videos)
        avg_views = total_views // len(videos) if videos else 0

        return {
            'status': 'success',
            'message': f'Retrieved stats for {len(videos)} videos',
            'video_count': len(videos),
            'total_views': total_views,
            'total_likes': total_likes,
            'avg_views': avg_views,
            'output_file': str(output_path)
        }
    else:
        return {
            'status': 'error',
            'message': 'Failed to save results',
            'video_count': len(videos)
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Get detailed YouTube video statistics'
    )
    parser.add_argument(
        '--video_ids',
        type=str,
        required=True,
        help='Comma-separated video IDs or path to CSV with video_id column'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='.tmp/video_stats.csv',
        help='Output CSV path (default: .tmp/video_stats.csv)'
    )

    args = parser.parse_args()

    result = main(
        video_ids=args.video_ids,
        output=args.output
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
