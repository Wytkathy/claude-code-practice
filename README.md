# WAT Framework - YouTube Analytics Project

A practical implementation of the **WAT (Workflows, Agents, Tools)** framework for automated YouTube analytics and reporting.

## What is WAT?

WAT is an architecture pattern that separates concerns between:

- **Workflows** - Markdown SOPs defining *what* to do
- **Agents** - AI that makes intelligent decisions and coordinates execution
- **Tools** - Python scripts that perform deterministic tasks

This separation allows AI to handle reasoning while code handles reliable execution.

## Project Structure

```
.
├── workflows/          # Markdown SOPs (Standard Operating Procedures)
│   ├── youtube_analytics_report.md
│   ├── collect_youtube_data.md
│   ├── analyze_youtube_trends.md
│   ├── create_presentation.md
│   └── deliver_report.md
├── tools/              # Python scripts for execution
│   ├── youtube_search.py
│   ├── youtube_channel_info.py
│   ├── youtube_video_stats.py
│   ├── analyze_trends.py
│   ├── generate_charts.py
│   ├── create_slides_deck.py
│   ├── google_auth.py
│   └── send_gmail.py
├── .tmp/               # Temporary files (gitignored)
├── tests/              # Unit tests
├── CLAUDE.md           # Agent instructions
├── .env.example        # Environment variables template
└── requirements.txt    # Python dependencies
```

## Features

- **YouTube Data Collection** - Search videos, get channel info, fetch video statistics
- **Trend Analysis** - Analyze YouTube trends with data processing
- **Chart Generation** - Create visualizations from collected data
- **Presentation Creation** - Generate Google Slides decks automatically
- **Email Delivery** - Send reports via Gmail

## Getting Started

### Prerequisites

- Python 3.11+
- Google Cloud project with YouTube Data API and Gmail API enabled
- OAuth 2.0 credentials

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/Wytkathy/claude-code-practice.git
   cd claude-code-practice
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your API keys
   ```

4. Set up Google OAuth:
   - Place `credentials.json` in the project root
   - Run any Google API tool to generate `token.json`

## Usage

### Running Tools Directly

```bash
# Search YouTube videos
python tools/youtube_search.py --query "AI tutorials" --max-results 10

# Get channel information
python tools/youtube_channel_info.py --channel-id UC_x5XG1OV2P6uZZ5FSM9Ttw

# Analyze trends
python tools/analyze_trends.py --input data.json --output analysis.json
```

### Using with AI Agent

The project is designed to work with Claude Code. The agent reads workflows from `workflows/` and executes the appropriate tools based on the task.

Example:
```
User: "Generate a YouTube analytics report for AI content"
Agent: Reads workflows/youtube_analytics_report.md → Executes tools in sequence → Delivers report
```

## Environment Variables

See `.env.example` for required variables:

- `YOUTUBE_API_KEY` - YouTube Data API key
- `GOOGLE_CLIENT_ID` - OAuth client ID
- `GOOGLE_CLIENT_SECRET` - OAuth client secret

## License

MIT
