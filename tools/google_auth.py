"""
Tool: google_auth.py
Description: Handles Google OAuth2 authentication for YouTube, Slides, and Gmail APIs.
             Manages credential caching and automatic token refresh.

Inputs:
    --scopes: Comma-separated OAuth scopes (default: all required scopes)
    --credentials_file: Path to credentials.json (default: ./credentials.json)
    --token_file: Path to token.json (default: ./token.json)

Outputs:
    Returns authenticated credentials and saves token.json for future use.
    Prints status message confirming authentication.

Example:
    python tools/google_auth.py
    python tools/google_auth.py --scopes "youtube.readonly"
"""

import os
import sys
import argparse
import json
import logging
from pathlib import Path
from typing import List, Optional

from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from dotenv import load_dotenv

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv()

# Default scopes for YouTube Analytics Automation
DEFAULT_SCOPES = [
    'https://www.googleapis.com/auth/youtube.readonly',      # Read YouTube data
    'https://www.googleapis.com/auth/presentations',         # Create/edit Slides
    'https://www.googleapis.com/auth/gmail.send',            # Send emails
    'https://www.googleapis.com/auth/drive.file',            # Upload images to Drive
]

# Scope shortcuts for convenience
SCOPE_SHORTCUTS = {
    'youtube.readonly': 'https://www.googleapis.com/auth/youtube.readonly',
    'youtube': 'https://www.googleapis.com/auth/youtube.readonly',
    'slides': 'https://www.googleapis.com/auth/presentations',
    'presentations': 'https://www.googleapis.com/auth/presentations',
    'gmail.send': 'https://www.googleapis.com/auth/gmail.send',
    'gmail': 'https://www.googleapis.com/auth/gmail.send',
    'drive.file': 'https://www.googleapis.com/auth/drive.file',
    'drive': 'https://www.googleapis.com/auth/drive.file',
}


def expand_scopes(scope_input: str) -> List[str]:
    """
    Expand scope shortcuts to full URLs.

    Args:
        scope_input: Comma-separated scope names or URLs

    Returns:
        List of full scope URLs
    """
    scopes = []
    for scope in scope_input.split(','):
        scope = scope.strip()
        if scope in SCOPE_SHORTCUTS:
            scopes.append(SCOPE_SHORTCUTS[scope])
        elif scope.startswith('https://'):
            scopes.append(scope)
        else:
            logger.warning(f"Unknown scope '{scope}', skipping")
    return scopes


def get_credentials(
    scopes: List[str],
    credentials_file: str = 'credentials.json',
    token_file: str = 'token.json'
) -> Optional[Credentials]:
    """
    Load or create OAuth2 credentials.

    Args:
        scopes: List of OAuth scope URLs
        credentials_file: Path to Google OAuth credentials JSON
        token_file: Path to save/load token JSON

    Returns:
        Authenticated Credentials object, or None if failed
    """
    creds = None

    # Get project root (parent of tools directory)
    project_root = Path(__file__).parent.parent
    credentials_path = project_root / credentials_file
    token_path = project_root / token_file

    # Check if credentials.json exists
    if not credentials_path.exists():
        logger.error(f"Credentials file not found: {credentials_path}")
        logger.info("Please download OAuth credentials from Google Cloud Console:")
        logger.info("1. Go to https://console.cloud.google.com/apis/credentials")
        logger.info("2. Create OAuth 2.0 Client ID (Desktop application)")
        logger.info("3. Download and save as 'credentials.json' in project root")
        return None

    # Try to load existing token
    if token_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(token_path), scopes)
            logger.info(f"Loaded existing credentials from {token_path}")
        except Exception as e:
            logger.warning(f"Could not load existing token: {e}")
            creds = None

    # Refresh or create new credentials
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                logger.info("Refreshing expired credentials...")
                creds.refresh(Request())
                logger.info("Credentials refreshed successfully")
            except Exception as e:
                logger.warning(f"Could not refresh credentials: {e}")
                creds = None

        if not creds:
            try:
                logger.info("Starting OAuth flow...")
                logger.info("A browser window will open for authentication.")
                flow = InstalledAppFlow.from_client_secrets_file(
                    str(credentials_path),
                    scopes
                )
                creds = flow.run_local_server(port=0)
                logger.info("OAuth authentication successful")
            except Exception as e:
                logger.error(f"OAuth flow failed: {e}")
                return None

        # Save credentials for future use
        try:
            with open(token_path, 'w') as token:
                token.write(creds.to_json())
            logger.info(f"Saved credentials to {token_path}")
        except Exception as e:
            logger.warning(f"Could not save token: {e}")

    return creds


def get_youtube_service(credentials: Credentials):
    """Build YouTube API service."""
    return build('youtube', 'v3', credentials=credentials)


def get_slides_service(credentials: Credentials):
    """Build Google Slides API service."""
    return build('slides', 'v1', credentials=credentials)


def get_gmail_service(credentials: Credentials):
    """Build Gmail API service."""
    return build('gmail', 'v1', credentials=credentials)


def get_drive_service(credentials: Credentials):
    """Build Google Drive API service."""
    return build('drive', 'v3', credentials=credentials)


def main(
    scopes: Optional[str] = None,
    credentials_file: str = 'credentials.json',
    token_file: str = 'token.json'
) -> dict:
    """
    Main authentication function.

    Args:
        scopes: Comma-separated scope names or URLs (default: all)
        credentials_file: Path to credentials.json
        token_file: Path to token.json

    Returns:
        Dict with status and credentials info
    """
    # Determine scopes
    if scopes:
        scope_list = expand_scopes(scopes)
    else:
        scope_list = DEFAULT_SCOPES

    logger.info(f"Authenticating with scopes: {scope_list}")

    # Get credentials
    creds = get_credentials(scope_list, credentials_file, token_file)

    if creds:
        return {
            'status': 'success',
            'message': 'Authentication successful',
            'scopes': scope_list,
            'token_file': token_file,
            'valid': creds.valid,
            'expired': creds.expired if hasattr(creds, 'expired') else False
        }
    else:
        return {
            'status': 'error',
            'message': 'Authentication failed. Check credentials.json exists.',
            'scopes': scope_list
        }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(
        description='Google OAuth2 authentication for YouTube Analytics Automation'
    )
    parser.add_argument(
        '--scopes',
        type=str,
        default=None,
        help='Comma-separated OAuth scopes (default: all required scopes)'
    )
    parser.add_argument(
        '--credentials_file',
        type=str,
        default='credentials.json',
        help='Path to Google OAuth credentials JSON'
    )
    parser.add_argument(
        '--token_file',
        type=str,
        default='token.json',
        help='Path to save/load token JSON'
    )

    args = parser.parse_args()

    result = main(
        scopes=args.scopes,
        credentials_file=args.credentials_file,
        token_file=args.token_file
    )

    print(json.dumps(result, indent=2))

    # Exit with appropriate code
    sys.exit(0 if result['status'] == 'success' else 1)
