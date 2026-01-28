# Workflow: Deliver Report

## Objective
Send the completed YouTube analytics report via email with a professional HTML email containing key highlights and link to the full presentation.

## Required Inputs
| Input | Description | Required |
|-------|-------------|----------|
| `to` | Recipient email(s), comma-separated | Yes |
| `subject` | Email subject line | No (default provided) |
| `presentation_url` | Google Slides URL | Yes |
| `analysis_json` | Path to analysis for highlights | No |

## Tools Used
- `tools/send_gmail.py`

## Execution Steps

### Step 1: Send Report Email

```bash
python tools/send_gmail.py \
    --to "your@email.com" \
    --subject "AI YouTube Analytics Report - Weekly" \
    --presentation_url "https://docs.google.com/presentation/d/..." \
    --analysis_json .tmp/analysis.json
```

**What happens**:
1. Loads analysis data for summary
2. Generates HTML email with highlights
3. Creates plain text fallback
4. Sends via Gmail API
5. Returns message ID confirmation

---

## Email Content

### Auto-Generated Email Includes

**Header**:
- Gradient banner with report title
- Report date

**Key Highlights** (pulled from analysis):
- Number of videos analyzed
- Total views
- Average engagement rate
- Top video title

**Recommendations** (if available):
- Top 3 actionable recommendations

**Call-to-Action**:
- "View Full Report" button linking to presentation

**Footer**:
- Auto-generation notice
- Sign-off

---

## Email Template

### HTML Version
```html
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif;">

  <div style="background: linear-gradient(135deg, #2563EB, #7C3AED); padding: 32px; border-radius: 12px;">
    <h1 style="color: white;">AI YouTube Analytics Report</h1>
    <p style="color: white;">January 24, 2026</p>
  </div>

  <p>Your weekly AI niche YouTube analytics report is ready.</p>

  <h3>Key Highlights</h3>
  <ul>
    <li>Analyzed <strong>287</strong> videos</li>
    <li>Total views: <strong>12.5M</strong></li>
    <li>Average engagement: <strong>4.2%</strong></li>
  </ul>

  <h3>Top Recommendations</h3>
  <ul>
    <li>Focus on AI agent tutorials</li>
    <li>Post on Tuesday-Wednesday</li>
    <li>Target 10-15 minute videos</li>
  </ul>

  <a href="{presentation_url}" style="background: #2563EB; color: white; padding: 14px 32px; border-radius: 8px;">
    View Full Report
  </a>

</body>
</html>
```

### Plain Text Version
```
AI YouTube Analytics Report - January 24, 2026

Your weekly AI niche YouTube analytics report is ready.

KEY HIGHLIGHTS:
- Analyzed 287 videos
- Total views: 12.5M
- Average engagement: 4.2%

TOP RECOMMENDATIONS:
- Focus on AI agent tutorials
- Post on Tuesday-Wednesday
- Target 10-15 minute videos

VIEW FULL REPORT:
https://docs.google.com/presentation/d/...
```

---

## Expected Output

```json
{
  "status": "success",
  "message_id": "18d5a3b2c1e4f...",
  "thread_id": "18d5a3b2c1e4f...",
  "recipients": ["your@email.com"],
  "presentation_url": "https://docs.google.com/...",
  "subject": "AI YouTube Analytics Report - Weekly"
}
```

---

## Multiple Recipients

Send to multiple people by comma-separating emails:

```bash
python tools/send_gmail.py \
    --to "person1@email.com,person2@email.com,team@company.com" \
    --subject "Weekly AI Report" \
    --presentation_url "..."
```

All recipients receive the same email in the "To" field.

---

## Custom Email Body

Override auto-generated content with custom message:

```bash
python tools/send_gmail.py \
    --to "your@email.com" \
    --subject "Custom Report" \
    --presentation_url "..." \
    --body "Here is this week's special report with custom analysis."
```

Note: Custom body creates simple HTML, less visually rich than auto-generated.

---

## Environment Configuration

### Required in `.env`:
```bash
# Optional: Specify sender email
GMAIL_SENDER_EMAIL=your.email@gmail.com

# Optional: Default recipient
DEFAULT_RECIPIENT_EMAIL=team@company.com
```

If `GMAIL_SENDER_EMAIL` not set, uses authenticated user's email.

---

## Edge Cases

### Invalid Email Address
**Detection**: Gmail API validation error
**Handling**: Returns error before sending
**Fix**: Verify email format

### Recipient Not Found
**Detection**: Bounce notification (async)
**Handling**: Email "sent" but bounces later
**Prevention**: Verify addresses before adding

### Gmail API Quota
**Limits**:
- 100 emails/day for basic account
- Higher limits for Workspace accounts

**If Exceeded**:
- Error returned
- Wait 24 hours

### Large Recipient List
**Limit**: Gmail CC limit is ~500 addresses
**Recommendation**: Keep under 50 for reliability
**Alternative**: Use BCC or mailing list

### OAuth Token Issues
**Detection**: 401 Unauthorized
**Fix**: Run `google_auth.py` to refresh credentials

---

## Delivery Verification

### Check Sent Folder
Email appears in Gmail Sent folder with message ID.

### Message Tracking
Use returned `message_id` to query status:
```python
service.users().messages().get(userId='me', id=message_id).execute()
```

### Common Issues
- **Spam folder**: Check recipient's spam
- **Delayed delivery**: Gmail queues may delay
- **Blocked by recipient**: Corporate filters may block

---

## Customization

### Change Email Subject
```bash
--subject "Your Custom Subject Line"
```

### Add Custom Greeting
Edit `generate_email_html()` in `send_gmail.py`:
```python
<p>Hi {recipient_name},</p>
```

### Change Button Color
Edit the CTA button style in `send_gmail.py`:
```python
style="background: #your_color; ..."
```

### Add Company Logo
Modify HTML template to include hosted image:
```html
<img src="https://your-domain.com/logo.png" alt="Logo">
```
