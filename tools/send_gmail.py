"""
Tool: send_gmail.py
Description: Send an email via Gmail API with the YouTube analytics report.

Inputs:
    --to: Recipient email address(es), comma-separated
    --subject: Email subject
    --presentation_url: Google Slides presentation URL
    --analysis_json: Path to analysis JSON for summary (optional)
    --body: Custom email body (optional, overrides auto-generated)

Outputs:
    Sends HTML email with report summary and link to presentation.
    Returns message ID confirming delivery.

Example:
    python tools/send_gmail.py --to "team@example.com" --subject "Weekly AI Report" --presentation_url "https://docs.google.com/..."
"""

import os
import sys
import argparse
import json
import logging
import base64
from pathlib import Path
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Dict, List, Optional

from googleapiclient.discovery import build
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


def load_analysis(file_path: str) -> Dict:
    """Load analysis data from JSON file."""
    project_root = Path(__file__).parent.parent
    full_path = project_root / file_path if not os.path.isabs(file_path) else Path(file_path)

    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.warning(f"Could not load analysis: {e}")
        return {}


def format_number(num: int) -> str:
    """Format large numbers with K/M suffix."""
    if num >= 1_000_000:
        return f'{num/1_000_000:.1f}M'
    elif num >= 1_000:
        return f'{num/1_000:.1f}K'
    return str(num)


def generate_email_html(
    presentation_url: str,
    analysis: Optional[Dict] = None
) -> str:
    """
    Generate HTML email body with report summary.

    Args:
        presentation_url: Link to Google Slides presentation
        analysis: Analysis data for generating summary

    Returns:
        HTML string for email body
    """
    today = datetime.now().strftime("%B %d, %Y")

    # Extract summary data
    summary = analysis.get('summary', {}) if analysis else {}
    recommendations = analysis.get('recommendations', []) if analysis else []
    top_videos = analysis.get('top_videos', []) if analysis else []

    # Build key highlights
    highlights = []
    if summary:
        highlights.append(f"Analyzed <strong>{summary.get('total_videos_analyzed', 0)}</strong> videos")
        highlights.append(f"Total views: <strong>{format_number(summary.get('total_views', 0))}</strong>")
        highlights.append(f"Average engagement: <strong>{summary.get('avg_engagement_rate', 0):.1f}%</strong>")

    if top_videos:
        top_video = top_videos[0]
        highlights.append(f"Top video: <strong>{top_video.get('title', '')[:50]}...</strong>")

    highlights_html = "\n".join([f"<li>{h}</li>" for h in highlights])

    # Build recommendations
    recs_html = ""
    if recommendations:
        recs_items = "\n".join([f"<li>{r}</li>" for r in recommendations[:3]])
        recs_html = f"""
        <h3 style="color: #1F2937; margin-top: 24px;">Top Recommendations</h3>
        <ul style="color: #4B5563; line-height: 1.8;">
            {recs_items}
        </ul>
        """

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; line-height: 1.6; color: #1F2937; max-width: 600px; margin: 0 auto; padding: 20px;">

        <div style="background: linear-gradient(135deg, #2563EB 0%, #7C3AED 100%); padding: 32px; border-radius: 12px; margin-bottom: 24px;">
            <h1 style="color: white; margin: 0; font-size: 24px;">AI YouTube Analytics Report</h1>
            <p style="color: rgba(255,255,255,0.9); margin: 8px 0 0 0;">{today}</p>
        </div>

        <p style="color: #4B5563;">Hi there,</p>

        <p style="color: #4B5563;">Your weekly AI niche YouTube analytics report is ready. Here are the key highlights:</p>

        <div style="background: #F9FAFB; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h3 style="color: #1F2937; margin-top: 0;">Key Highlights</h3>
            <ul style="color: #4B5563; line-height: 1.8;">
                {highlights_html}
            </ul>
        </div>

        {recs_html}

        <div style="text-align: center; margin: 32px 0;">
            <a href="{presentation_url}" style="display: inline-block; background: #2563EB; color: white; padding: 14px 32px; text-decoration: none; border-radius: 8px; font-weight: 600; font-size: 16px;">
                View Full Report
            </a>
        </div>

        <hr style="border: none; border-top: 1px solid #E5E7EB; margin: 32px 0;">

        <p style="color: #6B7280; font-size: 14px;">
            This report was automatically generated by your YouTube Analytics Automation system.
        </p>

        <p style="color: #4B5563;">Best regards,<br><strong>Your Analytics Bot</strong></p>

    </body>
    </html>
    """

    return html


def generate_plain_text(
    presentation_url: str,
    analysis: Optional[Dict] = None
) -> str:
    """Generate plain text version of email."""
    today = datetime.now().strftime("%B %d, %Y")

    summary = analysis.get('summary', {}) if analysis else {}
    recommendations = analysis.get('recommendations', []) if analysis else []

    text = f"""AI YouTube Analytics Report - {today}

Hi there,

Your weekly AI niche YouTube analytics report is ready.

KEY HIGHLIGHTS:
"""

    if summary:
        text += f"- Analyzed {summary.get('total_videos_analyzed', 0)} videos\n"
        text += f"- Total views: {format_number(summary.get('total_views', 0))}\n"
        text += f"- Average engagement: {summary.get('avg_engagement_rate', 0):.1f}%\n"

    if recommendations:
        text += "\nTOP RECOMMENDATIONS:\n"
        for rec in recommendations[:3]:
            text += f"- {rec}\n"

    text += f"""
VIEW FULL REPORT:
{presentation_url}

---
This report was automatically generated by your YouTube Analytics Automation system.

Best regards,
Your Analytics Bot
"""

    return text


def send_email(
    gmail_service,
    to: List[str],
    subject: str,
    html_body: str,
    plain_body: str
) -> Dict:
    """
    Send an email via Gmail API.

    Args:
        gmail_service: Authenticated Gmail API service
        to: List of recipient email addresses
        subject: Email subject
        html_body: HTML email body
        plain_body: Plain text email body

    Returns:
        Dict with send status and message ID
    """
    try:
        # Create message
        message = MIMEMultipart('alternative')
        message['to'] = ', '.join(to)
        message['subject'] = subject

        # Get sender email from environment or use 'me'
        sender = os.getenv('GMAIL_SENDER_EMAIL', 'me')
        if sender != 'me':
            message['from'] = sender

        # Attach both plain text and HTML versions
        part1 = MIMEText(plain_body, 'plain')
        part2 = MIMEText(html_body, 'html')
        message.attach(part1)
        message.attach(part2)

        # Encode message
        raw_message = base64.urlsafe_b64encode(message.as_bytes()).decode('utf-8')

        # Send
        result = gmail_service.users().messages().send(
            userId='me',
            body={'raw': raw_message}
        ).execute()

        logger.info(f"Email sent successfully. Message ID: {result.get('id')}")

        return {
            'status': 'success',
            'message_id': result.get('id'),
            'thread_id': result.get('threadId'),
            'recipients': to
        }

    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return {
            'status': 'error',
            'message': str(e)
        }


def main(
    to: str,
    subject: str,
    presentation_url: str,
    analysis_json: Optional[str] = None,
    body: Optional[str] = None
) -> Dict:
    """
    Main function to send the analytics report email.

    Args:
        to: Comma-separated recipient emails
        subject: Email subject
        presentation_url: Google Slides URL
        analysis_json: Path to analysis JSON (optional)
        body: Custom email body (optional)

    Returns:
        Dict with send status
    """
    # Parse recipients
    recipients = [email.strip() for email in to.split(',') if email.strip()]

    if not recipients:
        return {
            'status': 'error',
            'message': 'No valid recipients provided'
        }

    # Load analysis if provided
    analysis = None
    if analysis_json:
        analysis = load_analysis(analysis_json)

    # Generate email content
    if body:
        html_body = f"<html><body><p>{body}</p><p><a href='{presentation_url}'>View Report</a></p></body></html>"
        plain_body = f"{body}\n\nView Report: {presentation_url}"
    else:
        html_body = generate_email_html(presentation_url, analysis)
        plain_body = generate_plain_text(presentation_url, analysis)

    # Get credentials
    creds = get_credentials(DEFAULT_SCOPES)
    if not creds:
        return {
            'status': 'error',
            'message': 'Authentication failed'
        }

    # Build Gmail service
    gmail_service = build('gmail', 'v1', credentials=creds)

    # Send email
    result = send_email(
        gmail_service,
        recipients,
        subject,
        html_body,
        plain_body
    )

    if result['status'] == 'success':
        result['presentation_url'] = presentation_url
        result['subject'] = subject

    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Send YouTube analytics report via Gmail'
    )
    parser.add_argument(
        '--to',
        type=str,
        required=True,
        help='Recipient email address(es), comma-separated'
    )
    parser.add_argument(
        '--subject',
        type=str,
        default='AI YouTube Analytics Report',
        help='Email subject'
    )
    parser.add_argument(
        '--presentation_url',
        type=str,
        required=True,
        help='Google Slides presentation URL'
    )
    parser.add_argument(
        '--analysis_json',
        type=str,
        default=None,
        help='Path to analysis JSON for summary'
    )
    parser.add_argument(
        '--body',
        type=str,
        default=None,
        help='Custom email body (overrides auto-generated)'
    )

    args = parser.parse_args()

    result = main(
        to=args.to,
        subject=args.subject,
        presentation_url=args.presentation_url,
        analysis_json=args.analysis_json,
        body=args.body
    )

    print(json.dumps(result, indent=2))
    sys.exit(0 if result['status'] == 'success' else 1)
