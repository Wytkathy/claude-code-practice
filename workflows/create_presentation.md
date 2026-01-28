# Workflow: Create Presentation

## Objective
Generate a professional Google Slides presentation from YouTube analytics data with visualizations and insights.

## Required Inputs
| Input | Description | Required |
|-------|-------------|----------|
| `title` | Presentation title | Yes |
| `analysis_json` | Path to analysis JSON | Yes |
| `charts_dir` | Path to chart images | No (default: .tmp/charts/) |

## Tools Used
- `tools/create_slides_deck.py`

## Execution Steps

### Step 1: Create Presentation

```bash
python tools/create_slides_deck.py \
    --title "AI YouTube Analytics - Weekly Report" \
    --analysis_json .tmp/analysis.json \
    --charts_dir .tmp/charts/
```

**What happens**:
1. Creates new Google Slides presentation
2. Uploads chart images to Google Drive
3. Builds title slide with date
4. Adds metrics summary slide
5. Creates top videos table
6. Inserts chart slides
7. Adds recommendations slide

---

## Slide Deck Structure

### Slide 1: Title
- Report title
- Subtitle: "Weekly Insights Report"
- Date of generation

### Slide 2: Key Metrics
Four metric cards showing:
- Videos Analyzed
- Total Views
- Total Likes
- Average Engagement Rate

### Slide 3: Top Performing Videos
Table with columns:
- Title (truncated to 45 chars)
- Views (formatted with K/M suffix)
- Engagement Rate (percentage)

Shows top 7 videos by view velocity.

### Slide 4: Topics Distribution
Pie chart (`topics_pie.png`) showing:
- Trending topic breakdown
- Percentage share of each topic

### Slide 5: Top Channels
Bar chart (`channel_comparison.png`) showing:
- Top channels by total views
- Visual comparison

### Slide 6: Recommendations
Bullet list with:
- Top content recommendations
- Opportunity areas
- Best practices

---

## Expected Output

```json
{
  "status": "success",
  "message": "Presentation created successfully",
  "presentation_id": "1abc123xyz...",
  "presentation_url": "https://docs.google.com/presentation/d/1abc123xyz.../edit",
  "slides_created": 6,
  "charts_included": ["topics_pie.png", "channel_comparison.png"]
}
```

---

## Slide Styling

### Theme: Clean & Minimal
- **Background**: White (#FFFFFF)
- **Primary Color**: Blue (#2563EB)
- **Secondary Color**: Purple (#7C3AED)
- **Text Color**: Dark Gray (#1F2937)
- **Font**: Arial

### Dimensions
- Aspect Ratio: 16:9
- Width: 10 inches
- Height: 5.625 inches

---

## Chart Image Requirements

For best results, ensure chart images:
- Format: PNG
- Resolution: 150 DPI
- Size: ~1200x800 pixels
- Background: White

The `generate_charts.py` tool creates properly formatted images.

---

## Google Drive Integration

Chart images are uploaded to Google Drive for embedding in slides:

1. Tool uploads each PNG to Drive
2. Sets file permission to "anyone with link can view"
3. Gets shareable URL
4. Embeds in slide via Slides API

**Storage**: Images remain in your Drive (can be cleaned up manually)

---

## Edge Cases

### Missing Chart Files
**Detection**: Chart file not found in `charts_dir`
**Handling**: Skip chart slide, continue with text slides
**Result**: Presentation created without that chart

### Image Upload Fails
**Detection**: Drive API error
**Handling**: Retry once, then skip
**Result**: Chart slide has placeholder or is omitted

### API Rate Limits
**Detection**: HTTP 429 response
**Handling**: Built-in delays between operations
**Prevention**: Limit chart count to 5

### Large Presentations
**Detection**: Slide count > 10
**Handling**: Consider splitting or paginating
**Recommendation**: Keep to 6-8 slides for readability

---

## Customization

### Change Presentation Title
Pass custom `--title` argument:
```bash
python tools/create_slides_deck.py --title "Q1 AI Analytics"
```

### Add More Charts
1. Generate additional charts in `generate_charts.py`
2. Modify `create_slides_deck.py` to include new charts
3. Add new chart slide builder function

### Modify Slide Layout
Edit the builder functions in `create_slides_deck.py`:
- `build_title_slide()`
- `build_metrics_slide()`
- `build_top_videos_slide()`
- `build_chart_slide()`
- `build_recommendations_slide()`

### Change Colors
Edit `COLORS` dictionary in `create_slides_deck.py`:
```python
COLORS = {
    'primary': {'red': 0.145, 'green': 0.388, 'blue': 0.922},
    # RGB values from 0 to 1
}
```

---

## Troubleshooting

### "Insufficient Permission" Error
**Cause**: OAuth scopes missing
**Fix**: Run `google_auth.py` to refresh with correct scopes

### "Presentation Not Found" Error
**Cause**: Invalid presentation ID
**Fix**: Check that presentation was created successfully

### Charts Not Appearing
**Cause**: Image URL not accessible
**Fix**: Verify Drive permissions set correctly

### Text Overflow
**Cause**: Long video titles
**Fix**: Text is automatically truncated to 45-50 characters
