"""
Tool: youtube_search.py
Description: Search YouTube for videos matching AI niche queries using the YouTube Data API v3.

Inputs:
    --query: Search query string (e.g., "AI automation tutorial")
    --max_results: Number of results to return (default: 50, max: 50 per request)
    --published_after: ISO date string (e.g., "2026-01-01T00:00:00Z")
    --order: Sort order - relevance, date, viewCount, rating (default: viewCount)
    --output: Output CSV path (default: .tmp/search_results.csv)

Outputs:
    CSV file with columns: video_id, title, channel_id, channel_title,
    published_at, description, thumbnail_url

Example:
    python tools/youtube_search.py --query "AI automation" --max_results 50
    python tools/youtube_search.py --query "Claude AI" --order date --published_after "2026-01-01T00:00:00Z"
"""

import os
import sys
import argparse
import json
import logging
import csv
from pathlib import Path
from datetime import datetime, timedelta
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

# Default AI niche search queries
DEFAULT_QUERIES = [
    "AI automation",
    "artificial intelligence tutorial",
    "AI tools 2026",
    "machine learning project",
    "ChatGPT tutorial",
    "Claude AI",
    "AI agent",
    "no code AI",
    "AI business automation",
    "AI workflow",
]


def search_youtube(
    youtube_service,
    query: str,
    max_results: int = 50,
    published_after: Optional[str] = None,
    order: str = 'viewCount',
    page_token: Optional[str] = None
) -> Dict:
    """
    Execute a YouTube search query.

    Args:
        youtube_service: Authenticated YouTube API service
        query: Search query string
        max_results: Maximum results to return (max 50)
        published_after: ISO date string for filtering
        order: Sort order (relevance, date, viewCount, rating)
        page_token: Token for pagination

    Returns:
        Dict with search results and pagination info
    """
    try:
        request_params = {
            'q': query,
            'part': 'snippet',
            'type': 'video',
            'maxResults': min(max_results, 50),
            'order': order,
            'relevanceLanguage': 'en',
        }

        if published_after:
            request_params['publishedAfter'] = published_after

        if page_token:
            request_params['pageToken'] = page_token

        request = youtube_service.search().list(**request_params)
        response = request.execute()

        return {
            'status': 'success',
            'items': response.get('items', []),
            'next_page_token': response.get('nextPageToken'),
            'total_results': response.get('pageInfo', {}).get('totalResults', 0)
        }

    except Exception as e:
        logger.error(f"Search failed for query '{query}': {e}")
        return {
            'status': 'error',
            'message': str(e),
            'items': []
        }


def parse_search_results(items: List[Dict]) -> List[Dict]:
    """
    Parse YouTube search response items into structured data.

    Args:
        items: List of search result items from API

    Returns:
        List of parsed video dictionaries
    """
    videos = []

    for item in items:
        try:
            snippet = item.get('snippet', {})
            video_id = item.get('id', {}).get('videoId', '')

            if not video_id:
                continue

            # Get best available thumbnail
            thumbnails = snippet.get('thumbnails', {})
            thumbnail_url = (
                thumbnails.get('high', {}).get('url') or
                thumbnails.get('medium', {}).get('url') or
                thumbnails.get('default', {}).get('url', '')
            )

            video = {
                'video_id': video_id,
                'title': snippet.get('title', ''),
                'channel_id': snippet.get('channelId', ''),
                'channel_title': snippet.get('channelTitle', ''),
                'published_at': snippet.get('publishedAt', ''),
                'description': snippet.get('description', '')[:500],  # Truncate
                'thumbnail_url': thumbnail_url,
            }

            videos.append(video)

        except Exception as e:
            logger.warning(f"Error parsing item: {e}")
            continue

    return videos


def save_to_csv(videos: List[Dict], output_path: str) -> bool:
    """
    Save video data to CSV file.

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
        # Ensure output directory exists
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        # Define CSV columns
        fieldnames = [
            'video_id', 'title', 'channel_id', 'channel_title',
            'published_at', 'description', 'thumbnail_url'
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
    query: str,
    max_results: int = 50,
    published_after: Optional[str] = None,
    order: str = 'viewCount',
    output: str = '.tmp/search_results.csv'
) -> Dict:
    """
    Main function to search YouTube and save results.

    Args:
        query: Search query string
        max_results: Maximum results to return
        published_after: ISO date filter
        order: Sort order
        output: Output CSV path

    Returns:
        Dict with status and results info
    """
    # Get credentials and service
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    youtube = get_youtube_service(creds)

    # Perform search
    logger.info(f"Searching YouTube for: '{query}'")
    all_videos = []
    page_token = None
    remaining = max_results

    while remaining > 0:
        batch_size = min(remaining, 50)
        result = search_youtube(
            youtube,
            query=query,
            max_results=batch_size,
            published_after=published_after,
            order=order,
            page_token=page_token
        )

        if result['status'] != 'success':
            logger.error(f"Search failed: {result.get('message')}")
            break

        videos = parse_search_results(result['items'])
        all_videos.extend(videos)

        page_token = result.get('next_page_token')
        remaining -= batch_size

        if not page_token:
            break

        logger.info(f"Fetched {len(all_videos)} videos so far...")

    # Save results
    project_root = Path(__file__).parent.parent
    output_path = project_root / output

    if save_to_csv(all_videos, str(output_path)):
        return {
            'status': 'success',
            'message': f'Found {len(all_videos)} videos',
            'query': query,
            'video_count': len(all_videos),
            'output_file': str(output_path)
        }
    else:
        return {
            'status': 'error',
            'message': 'Failed to save results',
            'video_count': len(all_videos)
        }


def run_multiple_queries(
    queries: List[str] = None,
    max_results_per_query: int = 50,
    published_after: Optional[str] = None,
    order: str = 'viewCount',
    output: str = '.tmp/all_videos.csv'
) -> Dict:
    """
    Run multiple search queries and combine results.

    Args:
        queries: List of search queries (default: AI niche queries)
        max_results_per_query: Max results per query
        published_after: ISO date filter
        order: Sort order
        output: Combined output CSV path

    Returns:
        Dict with status and combined results info
    """
    if queries is None:
        queries = DEFAULT_QUERIES

    # Get credentials and service
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    youtube = get_youtube_service(creds)

    all_videos = []
    seen_ids = set()

    for query in queries:
        logger.info(f"Searching: '{query}'")
        result = search_youtube(
            youtube,
            query=query,
            max_results=max_results_per_query,
            published_after=published_after,
            order=order
        )

        if result['status'] == 'success':
            videos = parse_search_results(result['items'])
            # Deduplicate
            for video in videos:
                if video['video_id'] not in seen_ids:
                    seen_ids.add(video['video_id'])
                    all_videos.append(video)
            logger.info(f"  Found {len(videos)} videos, {len(all_videos)} unique total")

    # Save combined results
    project_root = Path(__file__).parent.parent
    output_path = project_root / output

    if save_to_csv(all_videos, str(output_path)):
        return {
            'status': 'success',
            'message': f'Found {len(all_videos)} unique videos from {len(queries)} queries',
            'queries': queries,
            'video_count': len(all_videos),
            'output_file': str(output_path)
        }
    else:
        return {
            'status': 'error',
            'message': 'Failed to save results',
            'video_count': len(all_videos)
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Search YouTube for AI niche videos'
    )
    parser.add_argument(
        '--query',
        type=str,
        default=None,
        help='Search query (if omitted, runs all default AI niche queries)'
    )
    parser.add_argument(
        '--max_results',
        type=int,
        default=50,
        help='Maximum results to return (default: 50)'
    )
    parser.add_argument(
        '--published_after',
        type=str,
        default=None,
        help='Filter videos published after this date (ISO format)'
    )
    parser.add_argument(
        '--order',
        type=str,
        default='viewCount',
        choices=['relevance', 'date', 'viewCount', 'rating'],
        help='Sort order (default: viewCount)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='.tmp/search_results.csv',
        help='Output CSV path (default: .tmp/search_results.csv)'
    )
    parser.add_argument(
        '--all_queries',
        action='store_true',
        help='Run all default AI niche queries'
    )

    args = parser.parse_args()

    if args.all_queries or args.query is None:
        # Run multiple queries
        result = run_multiple_queries(
            queries=DEFAULT_QUERIES if args.query is None else [args.query],
            max_results_per_query=args.max_results,
            published_after=args.published_after,
            order=args.order,
            output=args.output if args.output != '.tmp/search_results.csv' else '.tmp/all_videos.csv'
        )
    else:
        # Single query
        result = main(
            query=args.query,
            max_results=args.max_results,
            published_after=args.published_after,
            order=args.order,
            output=args.output
        )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
