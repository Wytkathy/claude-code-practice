# Workflow: Analyze YouTube Trends

## Objective
Transform raw YouTube data into actionable insights about trends, engagement, and content opportunities in the AI niche.

## Required Inputs
| Input | Description | Required |
|-------|-------------|----------|
| `videos_csv` | Path to video statistics CSV | Yes |
| `channels_csv` | Path to channel info CSV | No |

## Tools Used
- `tools/analyze_trends.py`
- `tools/generate_charts.py`

## Execution Steps

### Step 1: Run Trend Analysis

```bash
python tools/analyze_trends.py \
    --videos_csv .tmp/video_stats.csv \
    --channels_csv .tmp/channel_info.csv \
    --output .tmp/analysis.json
```

**What happens**:
1. Loads video and channel data from CSV files
2. Calculates engagement metrics for each video
3. Identifies top performers by view velocity
4. Extracts trending topics from tags and titles
5. Detects content gap opportunities
6. Generates actionable recommendations

---

### Step 2: Generate Visualization Charts

```bash
python tools/generate_charts.py \
    --analysis_json .tmp/analysis.json \
    --output_dir .tmp/charts/
```

**What happens**:
1. Loads analysis results
2. Creates matplotlib visualizations
3. Saves PNG files for slide deck

---

## Analysis Metrics

### View Velocity
Measures how quickly a video gains views since upload.

```
velocity = view_count / days_since_upload
```

**Interpretation**:
- High velocity = Viral/trending content
- Useful for identifying breakout videos regardless of age

### Engagement Rate
Measures audience interaction as percentage of views.

```
engagement_rate = (like_count + comment_count) / view_count × 100
```

**Benchmarks**:
- < 2%: Below average
- 2-5%: Average
- 5-10%: Good
- > 10%: Excellent

### Topic Extraction
Identifies trending themes from video metadata.

**Sources**:
- Video tags
- Title keywords (after stopword removal)
- Description keywords (first 500 chars)

**Filtering**:
- Removes common stopwords
- Requires minimum 3 video mentions
- Scores by count × average engagement

### Content Gap Detection
Finds topics with high volume but low engagement.

```
opportunity_score = video_count × (median_engagement - topic_engagement)
```

**Interpretation**:
- High score = Many videos, poor quality (opportunity)
- Good candidates for new content

---

## Expected Outputs

### analysis.json Structure

```json
{
  "generated_at": "2026-01-24T10:30:00Z",
  "summary": {
    "total_videos_analyzed": 287,
    "total_channels": 145,
    "total_views": 12500000,
    "total_likes": 450000,
    "total_comments": 35000,
    "avg_views_per_video": 43554,
    "avg_engagement_rate": 4.2
  },
  "top_videos": [
    {
      "video_id": "abc123",
      "title": "AI Automation Tutorial",
      "channel_title": "Tech Channel",
      "view_count": 500000,
      "like_count": 25000,
      "engagement_rate": 5.2,
      "view_velocity": 71428,
      "days_since_upload": 7,
      "thumbnail_url": "https://..."
    }
  ],
  "high_engagement_videos": [...],
  "top_channels": [
    {
      "channel_id": "UC...",
      "title": "AI Explained",
      "video_count": 12,
      "total_views": 2500000,
      "avg_views": 208333,
      "avg_engagement": 4.8,
      "subscriber_count": 500000
    }
  ],
  "trending_topics": [
    {
      "topic": "chatgpt",
      "video_count": 45,
      "avg_engagement": 5.1
    }
  ],
  "content_gaps": [
    {
      "topic": "claude tutorials",
      "video_count": 15,
      "avg_engagement": 2.1,
      "opportunity_score": 8.5
    }
  ],
  "recommendations": [
    "Focus on 'AI agents' content - highest engagement",
    "Opportunity in 'Claude tutorials' - underserved topic",
    "Post Tuesday-Wednesday for optimal reach",
    "10-15 minute videos perform best"
  ]
}
```

### Chart Files Generated

| File | Description |
|------|-------------|
| `top_videos_bar.png` | Horizontal bar chart of top 10 videos |
| `engagement_scatter.png` | Views vs engagement scatter plot |
| `topics_pie.png` | Pie chart of topic distribution |
| `channel_comparison.png` | Bar chart of top channels |
| `metrics_summary.png` | Key metrics visual summary |

---

## Minimum Data Requirements

| Requirement | Minimum |
|-------------|---------|
| Videos for meaningful analysis | 20 |
| Videos per topic for trending | 3 |
| Views for engagement analysis | 1,000 |

---

## Edge Cases

### Insufficient Data
**Detection**: Less than 20 videos loaded
**Handling**: Warning logged, analysis continues with available data
**Impact**: Trends may be unreliable

### Skewed Distributions
**Detection**: Few viral videos dominating metrics
**Handling**: Uses median instead of mean for central tendency
**Impact**: More representative averages

### Missing Fields
**Detection**: Empty tags, missing stats
**Handling**: Defaults (0 for counts, empty string for text)
**Impact**: May undercount some topics

### Outlier Videos
**Detection**: Engagement > 50% (likely errors/spam)
**Handling**: Not currently filtered (consider adding)
**Impact**: May inflate average engagement

---

## Customization

### Adjust Minimum Thresholds
Edit `analyze_trends.py`:

```python
# Minimum videos per topic
if len(vids) >= 3:  # Change to higher/lower

# Minimum views for engagement ranking
qualified = [v for v in videos if v['view_count'] >= 1000]  # Change threshold
```

### Add Custom Stop Words
Edit `STOP_WORDS` set in `analyze_trends.py`:

```python
STOP_WORDS = {
    # ... existing words ...
    'your_custom_word',
}
```

### Change Chart Style
Edit `generate_charts.py`:

```python
# Change color palette
PALETTE = ['#your', '#custom', '#colors']

# Change matplotlib style
plt.style.use('your_preferred_style')
```
