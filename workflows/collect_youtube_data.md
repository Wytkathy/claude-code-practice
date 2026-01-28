# Workflow: Collect YouTube Data

## Objective
Gather comprehensive YouTube video and channel data for the AI/AI automation niche.

## Required Inputs
| Input | Description | Default |
|-------|-------------|---------|
| `max_results` | Videos per search query | 50 |
| `date_range_days` | Days to look back | 7 |

## Tools Used
- `tools/youtube_search.py`
- `tools/youtube_video_stats.py`
- `tools/youtube_channel_info.py`

## Search Queries
The following AI niche queries are used by default:

1. "AI automation"
2. "artificial intelligence tutorial"
3. "AI tools 2026"
4. "machine learning project"
5. "ChatGPT tutorial"
6. "Claude AI"
7. "AI agent"
8. "no code AI"
9. "AI business automation"
10. "AI workflow"

## Execution Steps

### Step 1: Search Videos
Run searches across all queries and combine results.

```bash
python tools/youtube_search.py \
    --all_queries \
    --max_results 50 \
    --order viewCount \
    --output .tmp/all_videos.csv
```

**What happens**:
- Executes 10 search queries
- Retrieves top 50 videos per query (sorted by view count)
- Deduplicates by video ID
- Saves unique videos to CSV

**Expected Output**: `.tmp/all_videos.csv` with columns:
- `video_id`
- `title`
- `channel_id`
- `channel_title`
- `published_at`
- `description`
- `thumbnail_url`

---

### Step 2: Get Video Statistics
Retrieve detailed metrics for all discovered videos.

```bash
python tools/youtube_video_stats.py \
    --video_ids .tmp/all_videos.csv \
    --output .tmp/video_stats.csv
```

**What happens**:
- Reads video IDs from search results
- Fetches statistics in batches of 50
- Retrieves view counts, likes, comments, duration, tags

**Expected Output**: `.tmp/video_stats.csv` with columns:
- `video_id`, `title`, `channel_id`, `channel_title`
- `published_at`
- `view_count`, `like_count`, `comment_count`
- `duration`
- `tags`
- `category_id`
- `thumbnail_url`
- `description`
- `topic_categories`

---

### Step 3: Get Channel Information
Retrieve channel statistics for all discovered channels.

```bash
python tools/youtube_channel_info.py \
    --channel_ids .tmp/video_stats.csv \
    --output .tmp/channel_info.csv
```

**What happens**:
- Extracts unique channel IDs from video stats
- Fetches channel metadata in batches of 50
- Retrieves subscriber counts, video counts, total views

**Expected Output**: `.tmp/channel_info.csv` with columns:
- `channel_id`, `title`, `description`
- `subscriber_count`
- `video_count`
- `view_count`
- `created_at`
- `country`
- `custom_url`
- `thumbnail_url`
- `keywords`

---

## Expected Outputs

| File | Description | Typical Size |
|------|-------------|--------------|
| `.tmp/all_videos.csv` | Raw search results | 200-400 rows |
| `.tmp/video_stats.csv` | Detailed video data | 200-400 rows |
| `.tmp/channel_info.csv` | Channel information | 100-200 rows |

---

## API Quota Usage

| Operation | Units per Call | Typical Total |
|-----------|---------------|---------------|
| Search query | 100 | 1,000 (10 queries) |
| Video details | 1 per video | 300-400 |
| Channel details | 1 per channel | 100-200 |
| **Total** | | ~1,500-1,600 |

Free tier quota: 10,000 units/day

---

## Edge Cases

### No Results Found
**Cause**: Overly restrictive date filter or niche queries
**Solution**:
- Expand `date_range_days`
- Add more search queries
- Remove date filter entirely

### Rate Limiting
**Cause**: Exceeding API quota
**Solution**:
- Add delays between requests
- Reduce `max_results`
- Use multiple API keys

### Private/Deleted Videos
**Cause**: Videos removed after search
**Solution**:
- Tool automatically skips unavailable videos
- Log warning but continue processing

### Missing Channel Data
**Cause**: Channel has hidden subscriber count
**Solution**:
- Tool marks as "hidden" instead of 0
- Continue analysis with available data

---

## Customization

### Add Custom Search Queries
Edit `DEFAULT_QUERIES` in `tools/youtube_search.py`:

```python
DEFAULT_QUERIES = [
    "AI automation",
    "your custom query here",
    # ...
]
```

### Filter by Date
Add `--published_after` parameter:

```bash
python tools/youtube_search.py \
    --query "AI automation" \
    --published_after "2026-01-01T00:00:00Z"
```

### Sort by Different Criteria
Use `--order` parameter:
- `viewCount` (default) - Most viewed
- `date` - Most recent
- `relevance` - Most relevant
- `rating` - Highest rated
