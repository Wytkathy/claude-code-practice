"""
Tool: create_slides_deck.py
Description: Create a Google Slides presentation for YouTube analytics report.

Inputs:
    --title: Presentation title
    --analysis_json: Path to analysis JSON file
    --charts_dir: Path to charts directory (default: .tmp/charts/)

Outputs:
    Creates a Google Slides presentation with:
    - Title slide
    - Key metrics summary
    - Top videos table
    - Chart slides (engagement, topics, channels)
    - Recommendations slide

    Returns presentation ID and URL

Example:
    python tools/create_slides_deck.py --title "AI YouTube Analytics" --analysis_json .tmp/analysis.json
"""

import os
import sys
import argparse
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from dotenv import load_dotenv

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from tools.google_auth import get_credentials, DEFAULT_SCOPES

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Slide dimensions (in EMUs - English Metric Units)
# 1 inch = 914400 EMUs
EMU_PER_INCH = 914400
SLIDE_WIDTH = 10 * EMU_PER_INCH   # 10 inches
SLIDE_HEIGHT = 5.625 * EMU_PER_INCH  # 16:9 aspect ratio

# Colors (RGB 0-1 range)
COLORS = {
    'primary': {'red': 0.145, 'green': 0.388, 'blue': 0.922},      # #2563EB
    'secondary': {'red': 0.486, 'green': 0.227, 'blue': 0.929},    # #7C3AED
    'accent': {'red': 0.020, 'green': 0.588, 'blue': 0.412},       # #059669
    'dark': {'red': 0.122, 'green': 0.161, 'blue': 0.216},         # #1F2937
    'light': {'red': 0.420, 'green': 0.451, 'blue': 0.498},        # #6B7280
    'white': {'red': 1, 'green': 1, 'blue': 1},
    'background': {'red': 0.976, 'green': 0.980, 'blue': 0.984},   # #F9FAFB
}


def load_analysis(file_path: str) -> Dict:
    """Load analysis data from JSON file."""
    project_root = Path(__file__).parent.parent
    full_path = project_root / file_path if not os.path.isabs(file_path) else Path(file_path)

    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load analysis: {e}")
        return {}


def format_number(num: int) -> str:
    """Format large numbers with K/M suffix."""
    if num >= 1_000_000:
        return f'{num/1_000_000:.1f}M'
    elif num >= 1_000:
        return f'{num/1_000:.1f}K'
    return str(num)


def create_presentation(slides_service, title: str) -> Tuple[str, str]:
    """
    Create a new Google Slides presentation.

    Returns:
        Tuple of (presentation_id, presentation_url)
    """
    body = {
        'title': title
    }

    presentation = slides_service.presentations().create(body=body).execute()
    presentation_id = presentation.get('presentationId')
    url = f"https://docs.google.com/presentation/d/{presentation_id}"

    logger.info(f"Created presentation: {url}")
    return presentation_id, url


def upload_image_to_drive(drive_service, image_path: str, file_name: str) -> Optional[str]:
    """
    Upload an image to Google Drive and return its URL.

    Returns:
        Public URL of the uploaded image
    """
    try:
        file_metadata = {
            'name': file_name,
            'mimeType': 'image/png'
        }

        media = MediaFileUpload(image_path, mimetype='image/png')
        file = drive_service.files().create(
            body=file_metadata,
            media_body=media,
            fields='id, webContentLink'
        ).execute()

        file_id = file.get('id')

        # Make the file publicly accessible
        drive_service.permissions().create(
            fileId=file_id,
            body={'type': 'anyone', 'role': 'reader'}
        ).execute()

        # Get the direct link
        file = drive_service.files().get(
            fileId=file_id,
            fields='webContentLink'
        ).execute()

        url = file.get('webContentLink', '').replace('&export=download', '')
        logger.info(f"Uploaded image: {file_name}")
        return url

    except Exception as e:
        logger.error(f"Failed to upload image {image_path}: {e}")
        return None


def build_title_slide(slide_id: str, title: str, subtitle: str, date: str) -> List[Dict]:
    """Build requests for title slide."""
    requests = []

    # Title text box
    title_box_id = f"{slide_id}_title"
    requests.append({
        'createShape': {
            'objectId': title_box_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 8 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 1 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 1 * EMU_PER_INCH,
                    'translateY': 1.8 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {
            'objectId': title_box_id,
            'text': title
        }
    })

    requests.append({
        'updateTextStyle': {
            'objectId': title_box_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 44, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}},
                'bold': True
            },
            'fields': 'fontFamily,fontSize,foregroundColor,bold'
        }
    })

    # Subtitle text box
    subtitle_box_id = f"{slide_id}_subtitle"
    requests.append({
        'createShape': {
            'objectId': subtitle_box_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 8 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 0.5 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 1 * EMU_PER_INCH,
                    'translateY': 3 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {
            'objectId': subtitle_box_id,
            'text': f"{subtitle}\n{date}"
        }
    })

    requests.append({
        'updateTextStyle': {
            'objectId': subtitle_box_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 20, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['light']}}
            },
            'fields': 'fontFamily,fontSize,foregroundColor'
        }
    })

    return requests


def build_metrics_slide(slide_id: str, summary: Dict) -> List[Dict]:
    """Build requests for metrics summary slide."""
    requests = []

    # Slide title
    title_id = f"{slide_id}_title"
    requests.append({
        'createShape': {
            'objectId': title_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 9 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 0.6 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.5 * EMU_PER_INCH,
                    'translateY': 0.3 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': title_id, 'text': 'Key Performance Metrics'}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': title_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 28, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}},
                'bold': True
            },
            'fields': 'fontFamily,fontSize,foregroundColor,bold'
        }
    })

    # Metrics boxes
    metrics = [
        ('Videos Analyzed', str(summary.get('total_videos_analyzed', 0)), COLORS['primary']),
        ('Total Views', format_number(summary.get('total_views', 0)), COLORS['secondary']),
        ('Total Likes', format_number(summary.get('total_likes', 0)), COLORS['accent']),
        ('Avg Engagement', f"{summary.get('avg_engagement_rate', 0):.1f}%", COLORS['primary']),
    ]

    box_width = 2 * EMU_PER_INCH
    box_height = 1.5 * EMU_PER_INCH
    start_x = 0.75 * EMU_PER_INCH
    y_pos = 1.5 * EMU_PER_INCH
    spacing = 0.4 * EMU_PER_INCH

    for i, (label, value, color) in enumerate(metrics):
        x_pos = start_x + i * (box_width + spacing)

        # Value text
        value_id = f"{slide_id}_value_{i}"
        requests.append({
            'createShape': {
                'objectId': value_id,
                'shapeType': 'TEXT_BOX',
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': box_width, 'unit': 'EMU'},
                        'height': {'magnitude': box_height * 0.6, 'unit': 'EMU'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': x_pos,
                        'translateY': y_pos,
                        'unit': 'EMU'
                    }
                }
            }
        })

        requests.append({
            'insertText': {'objectId': value_id, 'text': value}
        })

        requests.append({
            'updateTextStyle': {
                'objectId': value_id,
                'style': {
                    'fontFamily': 'Arial',
                    'fontSize': {'magnitude': 36, 'unit': 'PT'},
                    'foregroundColor': {'opaqueColor': {'rgbColor': color}},
                    'bold': True
                },
                'fields': 'fontFamily,fontSize,foregroundColor,bold'
            }
        })

        requests.append({
            'updateParagraphStyle': {
                'objectId': value_id,
                'style': {'alignment': 'CENTER'},
                'fields': 'alignment'
            }
        })

        # Label text
        label_id = f"{slide_id}_label_{i}"
        requests.append({
            'createShape': {
                'objectId': label_id,
                'shapeType': 'TEXT_BOX',
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': box_width, 'unit': 'EMU'},
                        'height': {'magnitude': box_height * 0.4, 'unit': 'EMU'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': x_pos,
                        'translateY': y_pos + box_height * 0.5,
                        'unit': 'EMU'
                    }
                }
            }
        })

        requests.append({
            'insertText': {'objectId': label_id, 'text': label}
        })

        requests.append({
            'updateTextStyle': {
                'objectId': label_id,
                'style': {
                    'fontFamily': 'Arial',
                    'fontSize': {'magnitude': 14, 'unit': 'PT'},
                    'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['light']}}
                },
                'fields': 'fontFamily,fontSize,foregroundColor'
            }
        })

        requests.append({
            'updateParagraphStyle': {
                'objectId': label_id,
                'style': {'alignment': 'CENTER'},
                'fields': 'alignment'
            }
        })

    return requests


def build_top_videos_slide(slide_id: str, videos: List[Dict]) -> List[Dict]:
    """Build requests for top videos slide."""
    requests = []

    # Slide title
    title_id = f"{slide_id}_title"
    requests.append({
        'createShape': {
            'objectId': title_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 9 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 0.6 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.5 * EMU_PER_INCH,
                    'translateY': 0.2 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': title_id, 'text': 'Top Performing Videos'}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': title_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 24, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}},
                'bold': True
            },
            'fields': 'fontFamily,fontSize,foregroundColor,bold'
        }
    })

    # Create table content as text
    content_id = f"{slide_id}_content"
    table_text = "Title                                          Views      Engagement\n"
    table_text += "-" * 70 + "\n"

    for v in videos[:7]:  # Top 7 to fit
        title = v.get('title', '')[:45].ljust(45)
        views = format_number(v.get('view_count', 0)).rjust(10)
        engagement = f"{v.get('engagement_rate', 0):.1f}%".rjust(10)
        table_text += f"{title} {views} {engagement}\n"

    requests.append({
        'createShape': {
            'objectId': content_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 9 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 4 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.5 * EMU_PER_INCH,
                    'translateY': 0.9 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': content_id, 'text': table_text}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': content_id,
            'style': {
                'fontFamily': 'Courier New',
                'fontSize': {'magnitude': 11, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}}
            },
            'fields': 'fontFamily,fontSize,foregroundColor'
        }
    })

    return requests


def build_chart_slide(slide_id: str, title: str, image_url: str) -> List[Dict]:
    """Build requests for a chart slide with image."""
    requests = []

    # Slide title
    title_id = f"{slide_id}_title"
    requests.append({
        'createShape': {
            'objectId': title_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 9 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 0.5 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.5 * EMU_PER_INCH,
                    'translateY': 0.2 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': title_id, 'text': title}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': title_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 24, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}},
                'bold': True
            },
            'fields': 'fontFamily,fontSize,foregroundColor,bold'
        }
    })

    # Add image
    if image_url:
        image_id = f"{slide_id}_image"
        requests.append({
            'createImage': {
                'objectId': image_id,
                'url': image_url,
                'elementProperties': {
                    'pageObjectId': slide_id,
                    'size': {
                        'width': {'magnitude': 8 * EMU_PER_INCH, 'unit': 'EMU'},
                        'height': {'magnitude': 4.2 * EMU_PER_INCH, 'unit': 'EMU'}
                    },
                    'transform': {
                        'scaleX': 1, 'scaleY': 1,
                        'translateX': 1 * EMU_PER_INCH,
                        'translateY': 0.8 * EMU_PER_INCH,
                        'unit': 'EMU'
                    }
                }
            }
        })

    return requests


def build_recommendations_slide(slide_id: str, recommendations: List[str]) -> List[Dict]:
    """Build requests for recommendations slide."""
    requests = []

    # Slide title
    title_id = f"{slide_id}_title"
    requests.append({
        'createShape': {
            'objectId': title_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 9 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 0.6 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.5 * EMU_PER_INCH,
                    'translateY': 0.2 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': title_id, 'text': 'Recommendations & Next Steps'}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': title_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 24, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}},
                'bold': True
            },
            'fields': 'fontFamily,fontSize,foregroundColor,bold'
        }
    })

    # Recommendations list
    content_id = f"{slide_id}_content"
    bullets_text = "\n".join([f"• {rec}" for rec in recommendations[:6]])

    requests.append({
        'createShape': {
            'objectId': content_id,
            'shapeType': 'TEXT_BOX',
            'elementProperties': {
                'pageObjectId': slide_id,
                'size': {
                    'width': {'magnitude': 8.5 * EMU_PER_INCH, 'unit': 'EMU'},
                    'height': {'magnitude': 4 * EMU_PER_INCH, 'unit': 'EMU'}
                },
                'transform': {
                    'scaleX': 1, 'scaleY': 1,
                    'translateX': 0.75 * EMU_PER_INCH,
                    'translateY': 0.9 * EMU_PER_INCH,
                    'unit': 'EMU'
                }
            }
        }
    })

    requests.append({
        'insertText': {'objectId': content_id, 'text': bullets_text}
    })

    requests.append({
        'updateTextStyle': {
            'objectId': content_id,
            'style': {
                'fontFamily': 'Arial',
                'fontSize': {'magnitude': 16, 'unit': 'PT'},
                'foregroundColor': {'opaqueColor': {'rgbColor': COLORS['dark']}}
            },
            'fields': 'fontFamily,fontSize,foregroundColor'
        }
    })

    requests.append({
        'updateParagraphStyle': {
            'objectId': content_id,
            'style': {
                'lineSpacing': 150,
                'spaceAbove': {'magnitude': 10, 'unit': 'PT'}
            },
            'fields': 'lineSpacing,spaceAbove'
        }
    })

    return requests


def main(
    title: str,
    analysis_json: str,
    charts_dir: str = '.tmp/charts/'
) -> Dict:
    """
    Main function to create the slides presentation.

    Args:
        title: Presentation title
        analysis_json: Path to analysis JSON file
        charts_dir: Path to charts directory

    Returns:
        Dict with status, presentation ID and URL
    """
    # Load analysis
    analysis = load_analysis(analysis_json)
    if not analysis:
        return {
            'status': 'error',
            'message': f'Failed to load analysis from {analysis_json}'
        }

    # Get credentials
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    # Build services
    slides_service = build('slides', 'v1', credentials=creds)
    drive_service = build('drive', 'v3', credentials=creds)

    # Create presentation
    presentation_id, presentation_url = create_presentation(slides_service, title)

    # Get the default slide ID (created with presentation)
    presentation = slides_service.presentations().get(
        presentationId=presentation_id
    ).execute()
    default_slide_id = presentation['slides'][0]['objectId']

    # Upload chart images to Drive
    project_root = Path(__file__).parent.parent
    charts_path = project_root / charts_dir

    chart_urls = {}
    chart_files = [
        ('top_videos_bar.png', 'Top Videos'),
        ('topics_pie.png', 'Topic Distribution'),
        ('channel_comparison.png', 'Channel Comparison'),
        ('engagement_scatter.png', 'Engagement Analysis'),
    ]

    for filename, chart_title in chart_files:
        file_path = charts_path / filename
        if file_path.exists():
            url = upload_image_to_drive(drive_service, str(file_path), filename)
            if url:
                chart_urls[filename] = url

    # Build all slide requests
    all_requests = []

    # 1. Update title slide (reuse default slide)
    today = datetime.now().strftime("%B %d, %Y")
    all_requests.extend(build_title_slide(
        default_slide_id,
        title,
        "Weekly Insights Report",
        today
    ))

    # 2. Create new slides
    slide_ids = {
        'metrics': 'slide_metrics',
        'top_videos': 'slide_top_videos',
        'topics': 'slide_topics',
        'channels': 'slide_channels',
        'recommendations': 'slide_recommendations',
    }

    # Create slides
    for slide_key, slide_id in slide_ids.items():
        all_requests.append({
            'createSlide': {
                'objectId': slide_id,
                'insertionIndex': len(slide_ids) if slide_key == 'recommendations' else list(slide_ids.keys()).index(slide_key) + 1
            }
        })

    # Execute slide creation first
    try:
        slides_service.presentations().batchUpdate(
            presentationId=presentation_id,
            body={'requests': all_requests}
        ).execute()
        logger.info("Created slide structure")
    except Exception as e:
        logger.error(f"Failed to create slides: {e}")
        return {
            'status': 'error',
            'message': f'Failed to create slides: {e}',
            'presentation_id': presentation_id,
            'presentation_url': presentation_url
        }

    # Build content for each slide
    content_requests = []

    # Metrics slide
    content_requests.extend(build_metrics_slide(
        slide_ids['metrics'],
        analysis.get('summary', {})
    ))

    # Top videos slide
    content_requests.extend(build_top_videos_slide(
        slide_ids['top_videos'],
        analysis.get('top_videos', [])
    ))

    # Chart slides
    if 'topics_pie.png' in chart_urls:
        content_requests.extend(build_chart_slide(
            slide_ids['topics'],
            'Trending Topics Distribution',
            chart_urls['topics_pie.png']
        ))

    if 'channel_comparison.png' in chart_urls:
        content_requests.extend(build_chart_slide(
            slide_ids['channels'],
            'Top Channels Comparison',
            chart_urls['channel_comparison.png']
        ))

    # Recommendations slide
    content_requests.extend(build_recommendations_slide(
        slide_ids['recommendations'],
        analysis.get('recommendations', [])
    ))

    # Execute content updates
    try:
        if content_requests:
            slides_service.presentations().batchUpdate(
                presentationId=presentation_id,
                body={'requests': content_requests}
            ).execute()
            logger.info("Added slide content")
    except Exception as e:
        logger.error(f"Failed to add content: {e}")

    return {
        'status': 'success',
        'message': 'Presentation created successfully',
        'presentation_id': presentation_id,
        'presentation_url': presentation_url,
        'slides_created': len(slide_ids) + 1,
        'charts_included': list(chart_urls.keys())
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Create Google Slides presentation for YouTube analytics'
    )
    parser.add_argument(
        '--title',
        type=str,
        required=True,
        help='Presentation title'
    )
    parser.add_argument(
        '--analysis_json',
        type=str,
        required=True,
        help='Path to analysis JSON file'
    )
    parser.add_argument(
        '--charts_dir',
        type=str,
        default='.tmp/charts/',
        help='Path to charts directory'
    )

    args = parser.parse_args()

    result = main(
        title=args.title,
        analysis_json=args.analysis_json,
        charts_dir=args.charts_dir
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
