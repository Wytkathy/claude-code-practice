"""
Tool: analyze_trends.py
Description: Analyze YouTube data for trends, engagement metrics, and content insights.

Inputs:
    --videos_csv: Path to video statistics CSV
    --channels_csv: Path to channel info CSV (optional)
    --output: Output JSON path (default: .tmp/analysis.json)

Outputs:
    JSON file with analysis results including:
    - Summary metrics
    - Top videos by view velocity
    - Top channels by engagement
    - Trending topics from tags/titles
    - Content gap opportunities
    - Actionable recommendations

Example:
    python tools/analyze_trends.py --videos_csv .tmp/video_stats.csv
    python tools/analyze_trends.py --videos_csv .tmp/video_stats.csv --channels_csv .tmp/channel_info.csv
"""

import os
import sys
import argparse
import json
import logging
import csv
import re
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Optional, Tuple
from collections import Counter

from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Common stop words to filter from topic extraction
STOP_WORDS = {
    'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
    'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were', 'be', 'been',
    'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
    'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
    'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it', 'we',
    'they', 'what', 'which', 'who', 'whom', 'how', 'why', 'when', 'where',
    'my', 'your', 'his', 'her', 'its', 'our', 'their', 'me', 'him', 'us',
    'them', 'not', 'no', 'yes', 'all', 'any', 'both', 'each', 'few', 'more',
    'most', 'other', 'some', 'such', 'than', 'too', 'very', 'just', 'also',
    'now', 'here', 'there', 'new', 'first', 'last', 'long', 'great', 'little',
    'own', 'same', 'still', 'high', 'well', 'back', 'even', 'only', 'many',
    'video', 'videos', 'tutorial', 'tutorials', 'guide', 'learn', 'learning',
    'using', 'use', 'used', 'best', 'top', 'full', 'complete', 'part', '2024',
    '2025', '2026', 'free', 'easy', 'simple', 'step', 'steps', 'beginners',
    'beginner', 'advanced', 'pro', 'tips', 'tricks', 'hack', 'hacks',
}


def load_videos_csv(file_path: str) -> List[Dict]:
    """Load video data from CSV file."""
    project_root = Path(__file__).parent.parent
    full_path = project_root / file_path if not os.path.isabs(file_path) else Path(file_path)

    videos = []
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Convert numeric fields
                row['view_count'] = int(row.get('view_count', 0) or 0)
                row['like_count'] = int(row.get('like_count', 0) or 0)
                row['comment_count'] = int(row.get('comment_count', 0) or 0)
                videos.append(row)

        logger.info(f"Loaded {len(videos)} videos from {full_path}")
        return videos

    except Exception as e:
        logger.error(f"Failed to load videos CSV: {e}")
        return []


def load_channels_csv(file_path: str) -> List[Dict]:
    """Load channel data from CSV file."""
    project_root = Path(__file__).parent.parent
    full_path = project_root / file_path if not os.path.isabs(file_path) else Path(file_path)

    channels = []
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                # Convert numeric fields
                sub_count = row.get('subscriber_count', '0')
                row['subscriber_count'] = int(sub_count) if sub_count != 'hidden' else 0
                row['video_count'] = int(row.get('video_count', 0) or 0)
                row['view_count'] = int(row.get('view_count', 0) or 0)
                channels.append(row)

        logger.info(f"Loaded {len(channels)} channels from {full_path}")
        return channels

    except Exception as e:
        logger.error(f"Failed to load channels CSV: {e}")
        return []


def parse_published_date(date_string: str) -> Optional[datetime]:
    """Parse YouTube date string to datetime."""
    try:
        # Handle ISO format: 2026-01-15T10:30:00Z
        return datetime.fromisoformat(date_string.replace('Z', '+00:00'))
    except Exception:
        return None


def calculate_days_since_upload(published_at: str) -> int:
    """Calculate days since video was uploaded."""
    pub_date = parse_published_date(published_at)
    if pub_date:
        now = datetime.now(timezone.utc)
        delta = now - pub_date
        return max(1, delta.days)  # At least 1 day to avoid division by zero
    return 1


def calculate_view_velocity(video: Dict) -> float:
    """Calculate view velocity (views per day)."""
    days = calculate_days_since_upload(video.get('published_at', ''))
    views = video.get('view_count', 0)
    return views / days if days > 0 else 0


def calculate_engagement_rate(video: Dict) -> float:
    """Calculate engagement rate as percentage."""
    views = video.get('view_count', 0)
    if views == 0:
        return 0
    likes = video.get('like_count', 0)
    comments = video.get('comment_count', 0)
    return ((likes + comments) / views) * 100


def extract_topics(videos: List[Dict]) -> List[Tuple[str, int, float]]:
    """
    Extract trending topics from video tags and titles.

    Returns:
        List of (topic, count, avg_engagement) tuples
    """
    topic_videos: Dict[str, List[Dict]] = {}

    for video in videos:
        # Extract from tags
        tags = video.get('tags', '').lower().split(',')
        tags = [t.strip() for t in tags if t.strip() and len(t.strip()) > 2]

        # Extract from title (words)
        title = video.get('title', '').lower()
        words = re.findall(r'\b[a-z]{3,}\b', title)

        # Combine and filter
        all_topics = set(tags + words)
        all_topics = {t for t in all_topics if t not in STOP_WORDS}

        for topic in all_topics:
            if topic not in topic_videos:
                topic_videos[topic] = []
            topic_videos[topic].append(video)

    # Calculate metrics for each topic
    results = []
    for topic, vids in topic_videos.items():
        if len(vids) >= 3:  # Minimum threshold
            count = len(vids)
            avg_engagement = sum(calculate_engagement_rate(v) for v in vids) / count
            results.append((topic, count, avg_engagement))

    # Sort by count * engagement
    results.sort(key=lambda x: x[1] * x[2], reverse=True)
    return results[:30]  # Top 30 topics


def identify_content_gaps(topics: List[Tuple[str, int, float]]) -> List[Dict]:
    """
    Identify content gap opportunities.

    Look for topics with high search volume but lower engagement,
    indicating room for better content.
    """
    gaps = []

    # Calculate median engagement
    if not topics:
        return gaps

    engagements = [t[2] for t in topics]
    median_engagement = sorted(engagements)[len(engagements) // 2]

    for topic, count, engagement in topics:
        # High volume (many videos) but below-median engagement
        if count >= 5 and engagement < median_engagement:
            opportunity_score = count * (median_engagement - engagement) / 10
            gaps.append({
                'topic': topic,
                'video_count': count,
                'avg_engagement': round(engagement, 2),
                'opportunity_score': round(opportunity_score, 1)
            })

    gaps.sort(key=lambda x: x['opportunity_score'], reverse=True)
    return gaps[:10]


def generate_recommendations(
    top_videos: List[Dict],
    top_channels: List[Dict],
    trending_topics: List[Tuple[str, int, float]],
    content_gaps: List[Dict]
) -> List[str]:
    """Generate actionable recommendations based on analysis."""
    recommendations = []

    # Topic recommendations
    if trending_topics:
        top_topic = trending_topics[0][0]
        recommendations.append(
            f"Focus on '{top_topic}' content - highest trending topic with strong engagement"
        )

    # Content gap recommendations
    if content_gaps:
        gap_topic = content_gaps[0]['topic']
        recommendations.append(
            f"Opportunity in '{gap_topic}' - many videos but room for better quality content"
        )

    # Engagement insights
    if top_videos:
        avg_engagement = sum(v['engagement_rate'] for v in top_videos[:10]) / min(10, len(top_videos))
        if avg_engagement > 5:
            recommendations.append(
                f"Top videos show {avg_engagement:.1f}% engagement - aim for interactive content"
            )

    # Channel insights
    if top_channels:
        top_channel = top_channels[0]
        recommendations.append(
            f"Study '{top_channel['title']}' - leading channel in this niche"
        )

    # General best practices
    recommendations.extend([
        "Post consistently - top channels maintain regular upload schedules",
        "Optimize thumbnails and titles for click-through rate",
        "Engage with comments to boost algorithm favorability"
    ])

    return recommendations[:8]


def analyze_videos(videos: List[Dict]) -> Dict:
    """
    Perform comprehensive analysis on video data.

    Returns:
        Dict with all analysis results
    """
    if not videos:
        return {'status': 'error', 'message': 'No videos to analyze'}

    # Calculate metrics for each video
    for video in videos:
        video['view_velocity'] = calculate_view_velocity(video)
        video['engagement_rate'] = calculate_engagement_rate(video)
        video['days_since_upload'] = calculate_days_since_upload(video.get('published_at', ''))

    # Summary statistics
    total_views = sum(v['view_count'] for v in videos)
    total_likes = sum(v['like_count'] for v in videos)
    total_comments = sum(v['comment_count'] for v in videos)
    avg_views = total_views // len(videos)
    avg_engagement = sum(v['engagement_rate'] for v in videos) / len(videos)

    # Top videos by view velocity
    top_by_velocity = sorted(videos, key=lambda x: x['view_velocity'], reverse=True)[:10]
    top_videos = [
        {
            'video_id': v['video_id'],
            'title': v['title'][:80],
            'channel_title': v['channel_title'],
            'view_count': v['view_count'],
            'like_count': v['like_count'],
            'engagement_rate': round(v['engagement_rate'], 2),
            'view_velocity': round(v['view_velocity'], 0),
            'days_since_upload': v['days_since_upload'],
            'thumbnail_url': v.get('thumbnail_url', '')
        }
        for v in top_by_velocity
    ]

    # Top videos by engagement rate (minimum 1000 views)
    qualified = [v for v in videos if v['view_count'] >= 1000]
    top_by_engagement = sorted(qualified, key=lambda x: x['engagement_rate'], reverse=True)[:10]
    high_engagement_videos = [
        {
            'video_id': v['video_id'],
            'title': v['title'][:80],
            'view_count': v['view_count'],
            'engagement_rate': round(v['engagement_rate'], 2)
        }
        for v in top_by_engagement
    ]

    # Extract trending topics
    trending_topics = extract_topics(videos)
    topics_formatted = [
        {
            'topic': topic,
            'video_count': count,
            'avg_engagement': round(engagement, 2)
        }
        for topic, count, engagement in trending_topics[:15]
    ]

    # Identify content gaps
    content_gaps = identify_content_gaps(trending_topics)

    # Channel aggregation
    channel_stats: Dict[str, Dict] = {}
    for video in videos:
        cid = video['channel_id']
        if cid not in channel_stats:
            channel_stats[cid] = {
                'channel_id': cid,
                'title': video['channel_title'],
                'video_count': 0,
                'total_views': 0,
                'total_engagement': 0
            }
        channel_stats[cid]['video_count'] += 1
        channel_stats[cid]['total_views'] += video['view_count']
        channel_stats[cid]['total_engagement'] += video['engagement_rate']

    # Top channels
    for cid, stats in channel_stats.items():
        stats['avg_views'] = stats['total_views'] // max(1, stats['video_count'])
        stats['avg_engagement'] = round(stats['total_engagement'] / max(1, stats['video_count']), 2)

    top_channels = sorted(
        channel_stats.values(),
        key=lambda x: x['total_views'],
        reverse=True
    )[:10]

    # Generate recommendations
    recommendations = generate_recommendations(
        top_videos, top_channels, trending_topics, content_gaps
    )

    # Compile analysis
    analysis = {
        'generated_at': datetime.now(timezone.utc).isoformat(),
        'summary': {
            'total_videos_analyzed': len(videos),
            'total_channels': len(channel_stats),
            'total_views': total_views,
            'total_likes': total_likes,
            'total_comments': total_comments,
            'avg_views_per_video': avg_views,
            'avg_engagement_rate': round(avg_engagement, 2)
        },
        'top_videos': top_videos,
        'high_engagement_videos': high_engagement_videos,
        'top_channels': top_channels,
        'trending_topics': topics_formatted,
        'content_gaps': content_gaps,
        'recommendations': recommendations
    }

    return analysis


def save_analysis(analysis: Dict, output_path: str) -> bool:
    """Save analysis results to JSON file."""
    try:
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(analysis, f, indent=2, ensure_ascii=False)

        logger.info(f"Saved analysis to {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to save analysis: {e}")
        return False


def main(
    videos_csv: str,
    channels_csv: Optional[str] = None,
    output: str = '.tmp/analysis.json'
) -> Dict:
    """
    Main function to analyze YouTube data.

    Args:
        videos_csv: Path to video statistics CSV
        channels_csv: Path to channel info CSV (optional)
        output: Output JSON path

    Returns:
        Dict with status and analysis summary
    """
    # Load videos
    videos = load_videos_csv(videos_csv)
    if not videos:
        return {
            'status': 'error',
            'message': f'No videos loaded from {videos_csv}'
        }

    # Load channels if provided
    channels = []
    if channels_csv:
        channels = load_channels_csv(channels_csv)

    # Perform analysis
    analysis = analyze_videos(videos)

    # Add channel details if available
    if channels:
        channel_lookup = {c['channel_id']: c for c in channels}
        for tc in analysis.get('top_channels', []):
            if tc['channel_id'] in channel_lookup:
                ch = channel_lookup[tc['channel_id']]
                tc['subscriber_count'] = ch.get('subscriber_count', 0)
                tc['thumbnail_url'] = ch.get('thumbnail_url', '')

    # Save results
    project_root = Path(__file__).parent.parent
    output_path = project_root / output

    if save_analysis(analysis, str(output_path)):
        return {
            'status': 'success',
            'message': f"Analysis complete for {analysis['summary']['total_videos_analyzed']} videos",
            'summary': analysis['summary'],
            'top_video': analysis['top_videos'][0]['title'] if analysis['top_videos'] else None,
            'output_file': str(output_path)
        }
    else:
        return {
            'status': 'error',
            'message': 'Failed to save analysis'
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Analyze YouTube data for trends and insights'
    )
    parser.add_argument(
        '--videos_csv',
        type=str,
        required=True,
        help='Path to video statistics CSV'
    )
    parser.add_argument(
        '--channels_csv',
        type=str,
        default=None,
        help='Path to channel info CSV (optional)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='.tmp/analysis.json',
        help='Output JSON path (default: .tmp/analysis.json)'
    )

    args = parser.parse_args()

    result = main(
        videos_csv=args.videos_csv,
        channels_csv=args.channels_csv,
        output=args.output
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
