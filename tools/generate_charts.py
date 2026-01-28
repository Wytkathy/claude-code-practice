"""
Tool: generate_charts.py
Description: Generate visualization charts for the YouTube analytics report.

Inputs:
    --analysis_json: Path to analysis JSON file
    --output_dir: Directory for chart images (default: .tmp/charts/)
    --charts: Comma-separated chart types to generate (default: all)
              Options: top_videos_bar, engagement_scatter, topics_pie,
                      channel_comparison, metrics_summary

Outputs:
    PNG images in output directory:
    - top_videos_bar.png - Bar chart of top 10 videos by views
    - engagement_scatter.png - Views vs engagement rate scatter
    - topics_pie.png - Topic distribution pie chart
    - channel_comparison.png - Top channels bar comparison
    - metrics_summary.png - Key metrics summary graphic

Example:
    python tools/generate_charts.py --analysis_json .tmp/analysis.json
    python tools/generate_charts.py --analysis_json .tmp/analysis.json --charts "top_videos_bar,topics_pie"
"""

import os
import sys
import argparse
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.ticker import FuncFormatter
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Chart styling - Clean & Minimal theme
plt.style.use('seaborn-v0_8-whitegrid')
COLORS = {
    'primary': '#2563EB',      # Blue
    'secondary': '#7C3AED',    # Purple
    'accent': '#059669',       # Green
    'warning': '#D97706',      # Orange
    'neutral': '#6B7280',      # Gray
    'background': '#FFFFFF',
    'text': '#1F2937',
    'light_text': '#6B7280',
}

# Color palette for multiple items
PALETTE = ['#2563EB', '#7C3AED', '#059669', '#D97706', '#DC2626',
           '#0891B2', '#4F46E5', '#65A30D', '#CA8A04', '#BE185D']


def load_analysis(file_path: str) -> Dict:
    """Load analysis data from JSON file."""
    project_root = Path(__file__).parent.parent
    full_path = project_root / file_path if not os.path.isabs(file_path) else Path(file_path)

    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logger.info(f"Loaded analysis from {full_path}")
        return data
    except Exception as e:
        logger.error(f"Failed to load analysis: {e}")
        return {}


def format_number(num: float, pos=None) -> str:
    """Format large numbers with K/M suffix."""
    if num >= 1_000_000:
        return f'{num/1_000_000:.1f}M'
    elif num >= 1_000:
        return f'{num/1_000:.1f}K'
    else:
        return f'{int(num)}'


def truncate_text(text: str, max_length: int = 40) -> str:
    """Truncate text with ellipsis."""
    if len(text) <= max_length:
        return text
    return text[:max_length-3] + '...'


def create_top_videos_bar(analysis: Dict, output_path: str) -> bool:
    """Create horizontal bar chart of top videos by views."""
    try:
        videos = analysis.get('top_videos', [])[:10]
        if not videos:
            logger.warning("No videos data for bar chart")
            return False

        fig, ax = plt.subplots(figsize=(12, 8))

        # Prepare data (reversed for top-to-bottom display)
        titles = [truncate_text(v['title'], 50) for v in reversed(videos)]
        views = [v['view_count'] for v in reversed(videos)]
        colors = [PALETTE[i % len(PALETTE)] for i in range(len(videos))][::-1]

        # Create bars
        bars = ax.barh(titles, views, color=colors, height=0.7)

        # Add value labels
        for bar, view in zip(bars, views):
            ax.text(bar.get_width() + max(views) * 0.01, bar.get_y() + bar.get_height()/2,
                   format_number(view), va='center', fontsize=10, color=COLORS['text'])

        # Styling
        ax.set_xlabel('Views', fontsize=12, color=COLORS['text'])
        ax.set_title('Top 10 Videos by Views', fontsize=16, fontweight='bold',
                    color=COLORS['text'], pad=20)
        ax.xaxis.set_major_formatter(FuncFormatter(format_number))
        ax.tick_params(axis='both', labelsize=10)
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, facecolor='white', bbox_inches='tight')
        plt.close()

        logger.info(f"Created top videos bar chart: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to create top videos bar chart: {e}")
        return False


def create_engagement_scatter(analysis: Dict, output_path: str) -> bool:
    """Create scatter plot of views vs engagement rate."""
    try:
        videos = analysis.get('top_videos', [])
        if not videos:
            logger.warning("No videos data for scatter plot")
            return False

        fig, ax = plt.subplots(figsize=(10, 8))

        views = [v['view_count'] for v in videos]
        engagement = [v['engagement_rate'] for v in videos]

        # Create scatter
        scatter = ax.scatter(views, engagement, c=COLORS['primary'], s=100, alpha=0.7)

        # Add labels for top 3 videos
        for i, v in enumerate(videos[:3]):
            ax.annotate(truncate_text(v['title'], 30),
                       (v['view_count'], v['engagement_rate']),
                       xytext=(10, 10), textcoords='offset points',
                       fontsize=9, color=COLORS['text'],
                       arrowprops=dict(arrowstyle='-', color=COLORS['light_text']))

        # Styling
        ax.set_xlabel('Views', fontsize=12, color=COLORS['text'])
        ax.set_ylabel('Engagement Rate (%)', fontsize=12, color=COLORS['text'])
        ax.set_title('Views vs Engagement Rate', fontsize=16, fontweight='bold',
                    color=COLORS['text'], pad=20)
        ax.xaxis.set_major_formatter(FuncFormatter(format_number))
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, facecolor='white', bbox_inches='tight')
        plt.close()

        logger.info(f"Created engagement scatter plot: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to create engagement scatter plot: {e}")
        return False


def create_topics_pie(analysis: Dict, output_path: str) -> bool:
    """Create pie chart of trending topics."""
    try:
        topics = analysis.get('trending_topics', [])[:8]
        if not topics:
            logger.warning("No topics data for pie chart")
            return False

        fig, ax = plt.subplots(figsize=(10, 8))

        labels = [t['topic'].title() for t in topics]
        counts = [t['video_count'] for t in topics]
        colors = PALETTE[:len(topics)]

        # Create pie
        wedges, texts, autotexts = ax.pie(
            counts, labels=labels, colors=colors,
            autopct='%1.1f%%', startangle=90,
            textprops={'fontsize': 10, 'color': COLORS['text']}
        )

        # Style autopct
        for autotext in autotexts:
            autotext.set_fontsize(9)
            autotext.set_color('white')
            autotext.set_fontweight('bold')

        ax.set_title('Trending Topics Distribution', fontsize=16, fontweight='bold',
                    color=COLORS['text'], pad=20)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, facecolor='white', bbox_inches='tight')
        plt.close()

        logger.info(f"Created topics pie chart: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to create topics pie chart: {e}")
        return False


def create_channel_comparison(analysis: Dict, output_path: str) -> bool:
    """Create bar chart comparing top channels."""
    try:
        channels = analysis.get('top_channels', [])[:8]
        if not channels:
            logger.warning("No channels data for comparison chart")
            return False

        fig, ax = plt.subplots(figsize=(12, 8))

        # Prepare data
        names = [truncate_text(c['title'], 20) for c in channels]
        views = [c['total_views'] for c in channels]
        colors = PALETTE[:len(channels)]

        # Create bars
        bars = ax.bar(names, views, color=colors, width=0.7)

        # Add value labels on top of bars
        for bar, view in zip(bars, views):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height(),
                   format_number(view), ha='center', va='bottom',
                   fontsize=10, color=COLORS['text'])

        # Styling
        ax.set_ylabel('Total Views', fontsize=12, color=COLORS['text'])
        ax.set_title('Top Channels by Total Views', fontsize=16, fontweight='bold',
                    color=COLORS['text'], pad=20)
        ax.yaxis.set_major_formatter(FuncFormatter(format_number))
        plt.xticks(rotation=45, ha='right')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, facecolor='white', bbox_inches='tight')
        plt.close()

        logger.info(f"Created channel comparison chart: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to create channel comparison chart: {e}")
        return False


def create_metrics_summary(analysis: Dict, output_path: str) -> bool:
    """Create a visual summary of key metrics."""
    try:
        summary = analysis.get('summary', {})
        if not summary:
            logger.warning("No summary data for metrics")
            return False

        fig, ax = plt.subplots(figsize=(12, 6))
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 6)
        ax.axis('off')

        # Metrics to display
        metrics = [
            ('Videos Analyzed', format_number(summary.get('total_videos_analyzed', 0)), COLORS['primary']),
            ('Total Views', format_number(summary.get('total_views', 0)), COLORS['secondary']),
            ('Total Likes', format_number(summary.get('total_likes', 0)), COLORS['accent']),
            ('Avg Engagement', f"{summary.get('avg_engagement_rate', 0):.1f}%", COLORS['warning']),
        ]

        # Draw metric boxes
        box_width = 2.2
        spacing = 0.3
        start_x = 0.5

        for i, (label, value, color) in enumerate(metrics):
            x = start_x + i * (box_width + spacing)
            y = 2

            # Draw box
            rect = mpatches.FancyBboxPatch(
                (x, y), box_width, 2.5,
                boxstyle=mpatches.BoxStyle("Round", pad=0.1),
                facecolor=color, alpha=0.1, edgecolor=color, linewidth=2
            )
            ax.add_patch(rect)

            # Value text
            ax.text(x + box_width/2, y + 1.7, value,
                   fontsize=24, fontweight='bold', ha='center', va='center',
                   color=color)

            # Label text
            ax.text(x + box_width/2, y + 0.7, label,
                   fontsize=12, ha='center', va='center',
                   color=COLORS['light_text'])

        # Title
        ax.text(5, 5.3, 'Key Performance Metrics',
               fontsize=18, fontweight='bold', ha='center',
               color=COLORS['text'])

        plt.tight_layout()
        plt.savefig(output_path, dpi=150, facecolor='white', bbox_inches='tight')
        plt.close()

        logger.info(f"Created metrics summary: {output_path}")
        return True

    except Exception as e:
        logger.error(f"Failed to create metrics summary: {e}")
        return False


# Chart generators mapping
CHART_GENERATORS = {
    'top_videos_bar': create_top_videos_bar,
    'engagement_scatter': create_engagement_scatter,
    'topics_pie': create_topics_pie,
    'channel_comparison': create_channel_comparison,
    'metrics_summary': create_metrics_summary,
}


def main(
    analysis_json: str,
    output_dir: str = '.tmp/charts/',
    charts: Optional[str] = None
) -> Dict:
    """
    Main function to generate charts.

    Args:
        analysis_json: Path to analysis JSON file
        output_dir: Directory for chart images
        charts: Comma-separated chart types (default: all)

    Returns:
        Dict with status and generated charts info
    """
    # Load analysis data
    analysis = load_analysis(analysis_json)
    if not analysis:
        return {
            'status': 'error',
            'message': f'Failed to load analysis from {analysis_json}'
        }

    # Determine which charts to generate
    if charts:
        chart_types = [c.strip() for c in charts.split(',')]
    else:
        chart_types = list(CHART_GENERATORS.keys())

    # Create output directory
    project_root = Path(__file__).parent.parent
    output_path = project_root / output_dir
    output_path.mkdir(parents=True, exist_ok=True)

    # Generate charts
    generated = []
    failed = []

    for chart_type in chart_types:
        if chart_type not in CHART_GENERATORS:
            logger.warning(f"Unknown chart type: {chart_type}")
            failed.append(chart_type)
            continue

        file_path = output_path / f"{chart_type}.png"
        generator = CHART_GENERATORS[chart_type]

        if generator(analysis, str(file_path)):
            generated.append({
                'type': chart_type,
                'path': str(file_path)
            })
        else:
            failed.append(chart_type)

    return {
        'status': 'success' if generated else 'error',
        'message': f'Generated {len(generated)} charts',
        'generated': generated,
        'failed': failed,
        'output_dir': str(output_path)
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Generate visualization charts for YouTube analytics'
    )
    parser.add_argument(
        '--analysis_json',
        type=str,
        required=True,
        help='Path to analysis JSON file'
    )
    parser.add_argument(
        '--output_dir',
        type=str,
        default='.tmp/charts/',
        help='Directory for chart images (default: .tmp/charts/)'
    )
    parser.add_argument(
        '--charts',
        type=str,
        default=None,
        help='Comma-separated chart types to generate (default: all)'
    )

    args = parser.parse_args()

    result = main(
        analysis_json=args.analysis_json,
        output_dir=args.output_dir,
        charts=args.charts
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
