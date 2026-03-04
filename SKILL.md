# SKILL.md — Video Summary

**Purpose:** Fetch video transcripts from YouTube/TikTok/Instagram, generate AI summaries, store in Obsidian

## Triggers

Use this skill when the user asks to:
- Summarize a video from YouTube, TikTok, or Instagram
- `/yt <url>` - Quick video summary command
- Get key takeaways from a video
- Extract wisdom from video content

## Platforms Supported

| Platform | URL Patterns |
|----------|-------------|
| YouTube | `youtube.com/watch?v=`, `youtu.be/`, `youtube.com/shorts/` |
| TikTok | `tiktok.com/@user/video/`, `vm.tiktok.com/` |
| Instagram | `instagram.com/reel/`, `instagram.com/p/` |

## API

- **Provider:** ScrapeCreators
- **Key:** Configured in `config.json`
- **Base URL:** `https://api.scrapecreators.com/v1`

## Functions

### `summarize_video(video_url, options?)`
Main function: Fetch transcript → Generate AI summary → Format for Obsidian

**Parameters:**
- `video_url`: Video URL (YouTube/TikTok/Instagram)
- `options` (optional):
  - `output_folder`: Obsidian folder path (default: `INBOX`)
  - `include_transcript`: Include full transcript (default: true)
  - `dry_run`: Return markdown without writing (default: false)

**Returns:**
- `title`: Video title
- `channel`: Creator/channel name
- `markdown`: Formatted Obsidian note
- `filepath`: Path where note was saved
- `tags`: Extracted tags

### `get_transcript(video_url)`
Fetch raw transcript from video

**Parameters:**
- `video_url`: Video URL

**Returns:**
- `transcript`: Full text
- `timestamps`: Array of `{time, text}`
- `metadata`: Title, channel, duration, views, etc.

---

## Output Format (Obsidian)

```markdown
---
title: "Video Title"
video_url: https://youtube.com/watch?v=xxx
channel: "Channel Name"
published_date: 2026-03-04
created_date: 2026-03-04
feature: thumbnails/external/xxx.jpg
thumbnail: https://img.youtube.com/vi/xxx/maxresdefault.jpg
uuid: xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx
tags:
 - channel_name
 - topic1
 - topic2
aliases:
 - "Video Title"
---

<p align="center">
  <a href="https://youtube.com/watch?v=xxx" target="_blank">
    <img src="..." width="600" alt="Video Thumbnail"/>
  </a>
</p>

# Video Title

**🎥 Channel**: [Channel Name](url)
**📅 Published**: 2026-03-04
**🔗 Watch**: [YouTube](url)

---

## 📚 Content Summary

### 📝 Summary
[AI-generated summary]

### 💡 Key Ideas
- [Insight 1]
- [Insight 2]

### 🔍 Insights
[Deeper observations]

### 💬 Notable Quotes
> "[Quote]"

### 🎯 Key Habits
[If applicable]

### ⭐ Key Points
- [Point 1]
- [Point 2]

---

**📌 Metadata**: UUID `xxx` | Created `2026-03-04`
```

---

## Usage Examples

```
User: /yt https://youtube.com/watch?v=dQw4w9WgXcQ
→ Fetches transcript, generates summary, saves to Obsidian

User: Summarize this TikTok for me: https://tiktok.com/@user/video/123
→ Same flow, TikTok platform

User: What's this Instagram reel about? https://instagram.com/reel/abc
→ Same flow, Instagram platform

User: /yt https://youtube.com/watch?v=abc --dry-run
→ Returns markdown without writing to vault
```

---

## Implementation

- `app.py` — Main entry point with CLI
- `platforms.py` — Platform detection and transcript fetching
- `summarizer.py` — AI summarization logic
- `formatters.py` — Markdown/Obsidian formatting
- `config.json` — API keys and settings

---

## Dependencies

- Python 3.9+
- `requests` — HTTP client
- OpenClaw `obsidian` skill — for writing to vault