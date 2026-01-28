# Workflow: YouTube Analytics Report

## Objective
Generate a comprehensive YouTube analytics report for the AI/AI automation niche, create a professional slide deck with visualizations, and deliver via email.

## Required Inputs
| Input | Description | Default |
|-------|-------------|---------|
| `recipient_email` | Email address for report delivery | From `.env` |
| `report_title` | Custom title for presentation | "AI YouTube Analytics" |
| `date_range_days` | Days to look back for videos | 7 |

## Tools Used
1. `tools/google_auth.py` - OAuth authentication
2. `tools/youtube_search.py` - Video discovery
3. `tools/youtube_video_stats.py` - Video metrics
4. `tools/youtube_channel_info.py` - Channel data
5. `tools/analyze_trends.py` - Trend analysis
6. `tools/generate_charts.py` - Chart creation
7. `tools/create_slides_deck.py` - Presentation generation
8. `tools/send_gmail.py` - Email delivery

## Execution Steps

### Step 1: Authenticate
Ensure Google OAuth credentials are valid for all required APIs.

```bash
python tools/google_auth.py
```

**Expected Output**: `token.json` created/refreshed, status "success"

**If Failed**: Check that `credentials.json` exists and has correct OAuth scopes configured.

---

### Step 2: Collect YouTube Data
Run the data collection sub-workflow to gather video and channel data.

See: `workflows/collect_youtube_data.md`

**Summary**:
```bash
# Search for AI niche videos
python tools/youtube_search.py --all_queries --max_results 50 --output .tmp/all_videos.csv

# Get detailed stats for found videos
python tools/youtube_video_stats.py --video_ids .tmp/all_videos.csv --output .tmp/video_stats.csv

# Get channel information
python tools/youtube_channel_info.py --channel_ids .tmp/video_stats.csv --output .tmp/channel_info.csv
```

**Expected Output**:
- `.tmp/all_videos.csv` - Raw search results
- `.tmp/video_stats.csv` - Detailed video statistics
- `.tmp/channel_info.csv` - Channel information

---

### Step 3: Analyze Trends
Process collected data to identify trends, top performers, and opportunities.

See: `workflows/analyze_youtube_trends.md`

```bash
python tools/analyze_trends.py \
    --videos_csv .tmp/video_stats.csv \
    --channels_csv .tmp/channel_info.csv \
    --output .tmp/analysis.json
```

**Expected Output**: `.tmp/analysis.json` with:
- Summary metrics
- Top 10 videos by view velocity
- Top channels
- Trending topics
- Content gap opportunities
- Recommendations

---

### Step 4: Generate Charts
Create visualization charts for the slide deck.

```bash
python tools/generate_charts.py \
    --analysis_json .tmp/analysis.json \
    --output_dir .tmp/charts/
```

**Expected Output**: PNG files in `.tmp/charts/`:
- `top_videos_bar.png`
- `engagement_scatter.png`
- `topics_pie.png`
- `channel_comparison.png`
- `metrics_summary.png`

---

### Step 5: Create Presentation
Generate the Google Slides presentation with all content and charts.

See: `workflows/create_presentation.md`

```bash
python tools/create_slides_deck.py \
    --title "AI YouTube Analytics - Weekly Report" \
    --analysis_json .tmp/analysis.json \
    --charts_dir .tmp/charts/
```

**Expected Output**:
- `presentation_id` - Google Slides ID
- `presentation_url` - Shareable link to the deck

---

### Step 6: Deliver Report
Send the completed report via email.

See: `workflows/deliver_report.md`

```bash
python tools/send_gmail.py \
    --to "{recipient_email}" \
    --subject "AI YouTube Analytics Report - Weekly" \
    --presentation_url "{presentation_url}" \
    --analysis_json .tmp/analysis.json
```

**Expected Output**: Email delivered with:
- Key highlights summary
- Link to full presentation
- Message ID confirmation

---

## Expected Final Output

1. **Google Slides Presentation** containing:
   - Title slide with report date
   - Key metrics summary (videos analyzed, total views, engagement)
   - Top 10 performing videos table
   - Topic distribution pie chart
   - Channel comparison bar chart
   - Recommendations and next steps

2. **Email Delivery** with:
   - Professional HTML email
   - Key highlights bullet points
   - Direct link to presentation

---

## Edge Cases & Error Handling

| Error | Detection | Recovery |
|-------|-----------|----------|
| YouTube API quota exceeded | HTTP 403 | Wait 24 hours or use backup API key |
| OAuth token expired | HTTP 401 | Auto-refresh via `google_auth.py` |
| No videos found | Empty search results | Expand date range or search queries |
| Chart generation fails | Missing analysis data | Skip chart, continue with text-only slide |
| Email send fails | Gmail API error | Save draft, notify user manually |
| Presentation creation fails | Slides API error | Log error, return partial results |

---

## Cleanup

After successful execution, intermediate files in `.tmp/` can be deleted:
```bash
rm -rf .tmp/*.csv .tmp/*.json .tmp/charts/
```

Or keep them for debugging and historical reference.

---

## Scheduling

### Manual Execution
```bash
# From project root
python tools/google_auth.py && \
python tools/youtube_search.py --all_queries && \
python tools/youtube_video_stats.py --video_ids .tmp/all_videos.csv && \
python tools/youtube_channel_info.py --channel_ids .tmp/video_stats.csv && \
python tools/analyze_trends.py --videos_csv .tmp/video_stats.csv --channels_csv .tmp/channel_info.csv && \
python tools/generate_charts.py --analysis_json .tmp/analysis.json && \
python tools/create_slides_deck.py --title "AI YouTube Analytics" --analysis_json .tmp/analysis.json && \
python tools/send_gmail.py --to "your@email.com" --presentation_url "{url}" --analysis_json .tmp/analysis.json
```

### Weekly Cron Job (Monday 9 AM)
```cron
0 9 * * 1 cd /path/to/project && ./run_report.sh >> /var/log/youtube_analytics.log 2>&1
```

---

## Notes

- First run requires interactive OAuth flow (browser opens for consent)
- Subsequent runs use cached `token.json` for automatic authentication
- API quota: YouTube Data API allows 10,000 units/day on free tier
- Each search query uses ~100 units, video details ~1 unit per video
- Typical run uses ~1,500-2,000 units depending on result volume
