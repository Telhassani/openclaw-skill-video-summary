# OpenClaw Video Summary Skill

Multi-platform video summarization skill for OpenClaw — fetches transcripts from **YouTube**, **TikTok**, and **Instagram**, generates AI-powered summaries, and saves formatted notes to your **Obsidian** vault.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![Platforms](https://img.shields.io/badge/platforms-YouTube%20%7C%20TikTok%20%7C%20Instagram-green.svg)
![Deployment](https://img.shields.io/badge/deployment-VPS%20%7C%20Docker-blue.svg)

> **Note**: This skill is designed for OpenClaw instances running on a **VPS or server**. It runs server-side as part of the OpenClaw agent skill system.

## Features

- **Multi-Platform Support**: YouTube, TikTok, and Instagram Reels
- **Auto-Detection**: Automatically detects platform from URL
- **AI Summarization**: Generates structured summaries with key ideas, insights, quotes, and takeaways
- **Obsidian Integration**: Writes formatted markdown notes directly to your vault via SSH
- **Rich Metadata**: YAML frontmatter with video info, tags, UUID, and thumbnail
- **Configurable**: Customizable output folders, tags, and summarization sections
- **VPS Ready**: Runs on your OpenClaw server instance

## Supported Platforms

| Platform | URL Patterns | Status |
|----------|-------------|--------|
| YouTube | `youtube.com/watch?v=`, `youtu.be/`, `youtube.com/shorts/` | ✅ Supported |
| TikTok | `tiktok.com/@user/video/`, `vm.tiktok.com/` | ✅ Supported |
| Instagram | `instagram.com/reel/`, `instagram.com/p/` | ✅ Supported |

## Prerequisites

- [OpenClaw](https://github.com/openclaw/openclaw) installed on a **VPS or server** (`npm install -g openclaw`)
- Python 3.9 or higher (installed on the VPS)
- ScrapeCreators API key ([get one here](https://scrapecreators.com)) — 100 free calls included
- (Optional) Obsidian vault hosted on a separate machine (Mac/PC) with SSH access from the VPS

## Deployment Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    VPS (OpenClaw)                       │
│  ┌─────────────────────────────────────────────────┐   │
│  │  OpenClaw Agent                                  │   │
│  │  └── video-summary skill                         │   │
│  │       ├── app.py (main CLI)                     │   │
│  │       ├── summarizer.py (AI logic)              │   │
│  │       └── config.json (API key)                 │   │
│  └─────────────────────────────────────────────────┘   │
│                         │                               │
│                         │ SSH                           │
│                         ▼                               │
│  ┌─────────────────────────────────────────────────┐   │
│  │  Obsidian Vault (Mac/PC via Tailscale)           │   │
│  │  └── INBOX/video-summary.md                     │   │
│  └─────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────┘
```

## Installation

### Step 1: Clone to OpenClaw Skills Folder

```bash
cd ~/.openclaw/workspace/skills
git clone https://github.com/tariqshara/openclaw-skill-video-summary.git video-summary
```

### Step 2: Install Python Dependencies

```bash
cd video-summary
pip install -r requirements.txt
```

### Step 3: Configure Your API Key

```bash
# Copy the template
cp config.json config.local.json

# Edit with your API key
nano config.local.json
```

Replace `YOUR_SCRAPECREATORS_API_KEY` with your actual key from [scrapecreators.com](https://scrapecreators.com).

### Step 4: Configure Obsidian (Optional)

If you want automatic note saving to your Obsidian vault, edit `config.local.json`:

```json
{
  "obsidian": {
    "default_folder": "INBOX",
    "vault_path": "/Users/yourname/Obsidian",
    "ssh_host": "100.x.x.x",
    "ssh_user": "yourname"
  }
}
```

**Requirements for Obsidian integration:**
- SSH access to the machine hosting your Obsidian vault
- Tailscale or local network connectivity
- The `ssh_user` must have write permissions to the vault path

## Usage

### In OpenClaw

The skill auto-detects video URLs when you ask OpenClaw to summarize:

```
Summarize this video: https://youtube.com/watch?v=dQw4w9WgXcQ
```

```
What's this TikTok about? https://tiktok.com/@user/video/123456789
```

```
Get the key points from this Instagram reel: https://instagram.com/reel/ABC123
```

### CLI Usage

```bash
# Fetch transcript only
python app.py transcript "https://youtube.com/watch?v=dQw4w9WgXcQ"

# Generate summary (returns JSON for AI processing)
python app.py summarize "https://youtube.com/watch?v=dQw4w9WgXcQ"

# Format with AI summary (for scripting)
python app.py format \
  --title "Video Title" \
  --channel "Channel Name" \
  --platform youtube \
  --url "https://youtube.com/watch?v=xxx" \
  --summary "$(cat ai_summary.txt)" \
  --dry-run
```

## Configuration

### config.json Structure

```json
{
  "api": {
    "provider": "scrapecreators",
    "key": "YOUR_SCRAPECREATORS_API_KEY",
    "base_url": "https://api.scrapecreators.com/v1"
  },
  "obsidian": {
    "default_folder": "INBOX",
    "vault_path": "/Users/yourname/Obsidian",
    "ssh_host": "100.x.x.x",
    "ssh_user": "yourname"
  },
  "summarizer": {
    "sections": ["SUMMARY", "IDEAS", "INSIGHTS", "QUOTES", "HABITS", "KEY POINTS", "TAKEAWAYS"],
    "max_tags": 15,
    "default_tags": ["video_summary"]
  },
  "platforms": {
    "youtube": { "patterns": [...], "endpoint": "/youtube/video" },
    "tiktok": { "patterns": [...], "endpoint": "/tiktok/video" },
    "instagram": { "patterns": [...], "endpoint": "/instagram/reel" }
  }
}
```

### Obsidian SSH Setup

1. **Enable SSH on your Mac**: System Preferences → Sharing → Remote Login
2. **Set up Tailscale** (recommended): Install Tailscale on both machines for secure networking
3. **Test SSH access**: `ssh user@100.x.x.x "echo 'SSH works!'"`

## API Reference

### ScrapeCreators API

| Endpoint | Description | Credits |
|----------|-------------|---------|
| `/youtube/video` | Video details + transcript | 1 |
| `/youtube/video/transcript` | Transcript only | 1 |
| `/tiktok/video` | TikTok video + transcript | 1 |
| `/instagram/reel` | Instagram reel + transcript | 1 |

**Pricing**: Pay-as-you-go. ~$0.001 per video. Credits never expire.

**Rate Limits**: Check [scrapecreators.com](https://scrapecreators.com) for current limits.

## Output Format

Each video summary generates an Obsidian-formatted markdown file:

```markdown
---
title: "Video Title"
video_url: https://youtube.com/watch?v=xxx
channel: "Channel Name"
published_date: 2026-03-04
created_date: 2026-03-04
feature: thumbnails/external/xxx.jpg
thumbnail: https://img.youtube.com/vi/xxx/maxresdefault.jpg
uuid: 3b8b4547-d823-4cfc-8d77-45052f42f652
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
[2-3 sentence executive summary]

### 💡 Key Ideas
- [Key idea 1]
- [Key idea 2]

### 🔍 Insights
[Deeper observations]

### 💬 Notable Quotes
> "[Quote 1]"
> "[Quote 2]"

### 🎯 Key Habits
- [Practical habit 1]

### ⭐ Key Points
- [Important point 1]

### 🎁 Takeaways
- [Actionable takeaway 1]

---

**📌 Metadata**: UUID `xxx` | Created `2026-03-04`
```

## Troubleshooting

### "API error: 401 - Unauthorized"

Your API key is missing or invalid. Check `config.local.json`:
```json
"api": { "key": "sk_..." }
```

### "SSH connection failed"

1. Verify SSH works: `ssh user@host "echo test"`
2. Check Tailscale connection: `tailscale status`
3. Ensure Remote Login is enabled on your Mac

### "Transcript not available"

Some videos may not have transcripts:
- Private or age-restricted videos
- Very new videos (transcripts take time)
- Videos without speech

### "No module named 'requests'"

Install dependencies:
```bash
pip install -r requirements.txt
```

## Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/my-feature`
3. Commit your changes: `git commit -am 'Add my feature'`
4. Push to the branch: `git push origin feature/my-feature`
5. Submit a Pull Request

## License

MIT License — see [LICENSE](LICENSE) for details.

## Credits

- Powered by [ScrapeCreators API](https://scrapecreators.com)
- Built for [OpenClaw](https://github.com/openclaw/openclaw)

## Changelog

### v1.0.0 (2026-03-04)
- Initial release
- YouTube, TikTok, Instagram support
- Obsidian integration via SSH
- AI-powered summarization with structured output