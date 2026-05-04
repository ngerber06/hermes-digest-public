# Hermes Daily Digest

Automated daily news digest generator with charts, visual banners, and email delivery.

## Files
- `digest.py` - Main digest script (uses MIME attachments for images)
- `digest_new.py` - Alternative version with PIL-based banner generation
- `.env.template` - Environment template (copy to `.env` and fill in)
- `.gitignore` - Git ignore rules

## Setup
1. Copy `.env.template` to `.env`
2. Add your Gmail credentials and recipient email
3. Run: `python digest.py`

## Features
- Fetches news from RSS feeds
- Generates portfolio performance chart
- Creates category distribution chart
- Embeds images via MIME attachments (reliable in Gmail)
- Sends HTML email digest

## Cron
Set to run daily at 7:30 AM CT via cron job.
