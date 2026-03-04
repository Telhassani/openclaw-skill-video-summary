#!/usr/bin/env python3
"""
Video Summary Skill - Fetch transcripts from YouTube/TikTok/Instagram
Generate AI summaries and save to Obsidian vault

Usage:
    python app.py summarize <video_url> [--dry-run]
    python app.py transcript <video_url>
"""

import argparse
import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests

# Load config
SKILL_DIR = Path(__file__).parent
with open(SKILL_DIR / "config.json") as f:
    CONFIG = json.load(f)


# =============================================================================
# Platform Detection & Transcripts
# =============================================================================

def detect_platform(url: str) -> Optional[str]:
    """Detect platform from URL."""
    url_lower = url.lower()
    
    for platform, settings in CONFIG["platforms"].items():
        for pattern in settings["patterns"]:
            if pattern in url_lower:
                return platform
    
    return None


def extract_video_id(url: str, platform: str) -> Optional[str]:
    """Extract video ID from URL based on platform."""
    if platform == "youtube":
        # youtube.com/watch?v=VIDEO_ID or youtu.be/VIDEO_ID
        match = re.search(r'(?:v=|youtu\.be/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})', url)
        return match.group(1) if match else None
    
    elif platform == "tiktok":
        # tiktok.com/@user/video/VIDEO_ID or vm.tiktok.com/SHORT
        match = re.search(r'/video/(\d+)', url)
        if match:
            return match.group(1)
        # Short URL - need to resolve
        return url.split('/')[-1].split('?')[0]
    
    elif platform == "instagram":
        # instagram.com/reel/ID or /p/ID
        match = re.search(r'/(reel|p)/([a-zA-Z0-9_-]+)', url)
        return match.group(2) if match else None
    
    return None


def fetch_transcript(video_url: str) -> dict:
    """Fetch transcript from ScrapeCreators API."""
    platform = detect_platform(video_url)
    
    if not platform:
        raise ValueError(f"Unsupported URL: {video_url}")
    
    video_id = extract_video_id(video_url, platform)
    
    if not video_id:
        raise ValueError(f"Could not extract video ID from: {video_url}")
    
    endpoint = CONFIG["platforms"][platform]["endpoint"]
    
    response = requests.get(
        f"{CONFIG['api']['base_url']}{endpoint}",
        params={"videoId": video_id} if platform == "youtube" else {"url": video_url},
        headers={"x-api-key": CONFIG["api"]["key"]},
        timeout=60
    )
    
    if response.status_code != 200:
        raise Exception(f"API error: {response.status_code} - {response.text}")
    
    data = response.json()
    
    # Normalize response across platforms
    return normalize_response(data, platform, video_url)


def normalize_response(data: dict, platform: str, original_url: str) -> dict:
    """Normalize API response to common format."""
    result = {
        "platform": platform,
        "url": original_url,
        "video_id": data.get("id") or data.get("videoId") or data.get("mediaId", ""),
        "title": "",
        "channel": {"name": "", "url": ""},
        "thumbnail": "",
        "duration": 0,
        "views": 0,
        "publish_date": "",
        "transcript": "",
        "transcript_timestamped": []
    }
    
    if platform == "youtube":
        result["title"] = data.get("title", "")
        result["channel"] = {
            "name": data.get("channelTitle", "") or data.get("channel", {}).get("title", ""),
            "url": f"https://youtube.com/channel/{data.get('channelId', '')}"
        }
        result["thumbnail"] = data.get("thumbnail", {}).get("url", "") if isinstance(data.get("thumbnail"), dict) else data.get("thumbnail", "")
        result["duration"] = data.get("duration", 0)
        result["views"] = data.get("viewCount", 0)
        result["publish_date"] = data.get("publishDate", "") or data.get("publishedAt", "")
        
        # Transcript - could be in different fields
        transcript_data = data.get("transcript", [])
        if isinstance(transcript_data, list):
            result["transcript"] = " ".join([t.get("text", "") for t in transcript_data])
            result["transcript_timestamped"] = [
                {"time": t.get("offset", 0) // 1000, "text": t.get("text", "")}
                for t in transcript_data
            ]
        elif isinstance(transcript_data, str):
            result["transcript"] = transcript_data
        
        # Try transcript_only_text field
        if not result["transcript"]:
            result["transcript"] = data.get("transcript_only_text", "")
    
    elif platform == "tiktok":
        result["title"] = data.get("desc", "")[:200]  # TikTok uses description
        result["channel"] = {
            "name": data.get("author", {}).get("nickname", "") or data.get("authorName", ""),
            "url": f"https://tiktok.com/@{data.get('author', {}).get('uniqueId', '') or data.get('authorId', '')}"
        }
        result["thumbnail"] = data.get("video", {}).get("cover", "") if isinstance(data.get("video"), dict) else data.get("thumbnail", "")
        result["duration"] = data.get("video", {}).get("duration", 0) if isinstance(data.get("video"), dict) else data.get("duration", 0)
        result["views"] = data.get("playCount", 0) or data.get("viewCount", 0)
        result["publish_date"] = ""
        result["transcript"] = data.get("transcript", "") or data.get("text", "")
    
    elif platform == "instagram":
        result["title"] = data.get("caption", "")[:200]
        result["channel"] = {
            "name": data.get("owner", {}).get("username", "") or data.get("username", ""),
            "url": f"https://instagram.com/{data.get('owner', {}).get('username', '') or data.get('username', '')}"
        }
        result["thumbnail"] = data.get("thumbnail_url", "") or data.get("image_url", "")
        result["duration"] = data.get("video_duration", 0) or data.get("duration", 0)
        result["views"] = data.get("video_view_count", 0) or data.get("play_count", 0)
        result["publish_date"] = data.get("taken_at_timestamp", "")
        result["transcript"] = data.get("transcript", "")
    
    return result


# =============================================================================
# AI Summarization
# =============================================================================

def generate_summary_prompt(transcript: str, title: str) -> str:
    """Generate prompt for AI summarization."""
    return f"""Analyze this video transcript and provide a comprehensive summary.

VIDEO TITLE: {title}

TRANSCRIPT:
{transcript}

Please provide your analysis in this EXACT format:

SUMMARY:
[2-3 sentence executive summary of the main topic and key message]

IDEAS:
- [Key idea 1 - one line]
- [Key idea 2 - one line]
- [Key idea 3 - one line]
[Continue for 5-10 key ideas]

INSIGHTS:
[Deeper observations about the content - what makes this noteworthy, patterns observed, implications]

QUOTES:
> "[Notable quote 1]"
> "[Notable quote 2]"
[Include 3-5 quotable moments if available]

HABITS:
- [Practical habit or action mentioned - if applicable]
- [Another habit or practice - if applicable]
[Only include if the content discusses habits, practices, or actionable behaviors]

KEY POINTS:
- [Important point 1]
- [Important point 2]
[5-10 critical points]

TAKEAWAYS:
- [Actionable takeaway 1]
- [Actionable takeaway 2]
[What should the viewer take away from this video]

TAGS:
#[tag1] #[tag2] #[tag3]
[List 5-15 hashtags that would help categorize this content - use snake_case]
"""


# =============================================================================
# Obsidian Formatting (Based on User Template)
# =============================================================================

def clean_title(title: str) -> str:
    """Clean video title for display."""
    if not title:
        return ""
    return re.sub(r'#\w+', '', title).replace('\\s+', ' ').strip()


def escape_yaml(s: str) -> str:
    """Escape string for YAML frontmatter."""
    if not s:
        return ""
    return s.replace('\\', '\\\\').replace('"', '\\"')


def camel_to_underscore(s: str) -> str:
    """Convert camelCase or spaced string to snake_case."""
    if not s:
        return ""
    
    # Replace spaces with underscores
    result = re.sub(r'\s+', '_', s)
    
    # Handle camelCase
    result = re.sub(r'(\p{Ll})(\p{Lu})', r'\1_\2', result, flags=re.UNICODE)
    
    return result.lower()


def generate_uuid() -> str:
    """Generate a UUID for the note."""
    return str(uuid.uuid4())


def safe_filename(title: str) -> str:
    """Create safe filename from title."""
    if not title:
        return f"video-summary-{generate_uuid()}"
    
    return (title
        .replace('%', ' percent')
        .replace('/', ' ')
        .replace('\\', ' ')
        .replace(':', ' ')
        .replace('"', '')
        .replace("'", '')
        .replace('<', '')
        .replace('>', '')
        .replace('|', '')
        .replace('?', '')
        .replace('*', '')
        .strip()[:100])


def format_timestamp(seconds: int) -> str:
    """Format seconds to MM:SS or HH:MM:SS."""
    if seconds < 3600:
        mins, secs = divmod(seconds, 60)
        return f"{mins:02d}:{secs:02d}"
    else:
        hours, remainder = divmod(seconds, 3600)
        mins, secs = divmod(remainder, 60)
        return f"{hours:02d}:{mins:02d}:{secs:02d}"


def parse_ai_output(ai_output: str) -> dict:
    """Parse AI output into structured sections."""
    sections = {
        "SUMMARY": "",
        "IDEAS": [],
        "INSIGHTS": "",
        "QUOTES": [],
        "HABITS": [],
        "KEY_POINTS": [],
        "TAKEAWAYS": [],
        "TAGS": []
    }
    
    current_section = None
    current_content = []
    
    for line in ai_output.split('\n'):
        # Check for section headers
        section_match = re.match(r'^(SUMMARY|IDEAS|INSIGHTS|QUOTES|HABITS|KEY POINTS|TAKEAWAYS|TAGS):\s*$', line.strip(), re.IGNORECASE)
        
        if section_match:
            # Save previous section
            if current_section and current_content:
                content = '\n'.join(current_content).strip()
                if current_section == "SUMMARY":
                    sections["SUMMARY"] = content
                elif current_section == "INSIGHTS":
                    sections["INSIGHTS"] = content
                elif current_section in ["IDEAS", "HABITS", "KEY_POINTS", "TAKEAWAYS"]:
                    sections[current_section] = [l.strip('- ') for l in current_content if l.strip().startswith('-')]
                elif current_section == "QUOTES":
                    sections["QUOTES"] = [l.strip()[2:-1] if l.strip().startswith('> ') else l.strip() for l in current_content if l.strip()]
                elif current_section == "TAGS":
                    # Extract hashtags
                    tags = re.findall(r'#([\wÀ-ÿ_]+)', ' '.join(current_content))
                    sections["TAGS"] = tags
            
            current_section = section_match.group(1).upper().replace(' ', '_')
            if current_section == 'KEY_POINTS':
                current_section = 'KEY_POINTS'
            current_content = []
        else:
            current_content.append(line)
    
    # Save last section
    if current_section and current_content:
        content = '\n'.join(current_content).strip()
        if current_section == "SUMMARY":
            sections["SUMMARY"] = content
        elif current_section == "INSIGHTS":
            sections["INSIGHTS"] = content
        elif current_section in ["IDEAS", "HABITS", "KEY_POINTS", "TAKEAWAYS"]:
            sections[current_section] = [l.strip('- ') for l in current_content if l.strip().startswith('-')]
        elif current_section == "TAGS":
            tags = re.findall(r'#([\wÀ-ÿ_]+)', ' '.join(current_content))
            sections["TAGS"] = tags
    
    return sections


def format_section_header(section: str) -> str:
    """Convert section name to markdown header."""
    section_titles = {
        'SUMMARY': '### 📝 Summary',
        'IDEAS': '### 💡 Key Ideas',
        'INSIGHTS': '### 🔍 Insights',
        'QUOTES': '### 💬 Notable Quotes',
        'HABITS': '### 🎯 Key Habits',
        'KEY_POINTS': '### ⭐ Key Points',
        'TAKEAWAYS': '### 🎁 Takeaways'
    }
    return section_titles.get(section, f'### {section}')


def format_markdown(video_data: dict, ai_output: str) -> tuple[str, str]:
    """Format video data and AI summary into Obsidian markdown.
    
    Returns: (markdown_content, filename)
    """
    now = datetime.now().strftime("%Y-%m-%d")
    note_uuid = generate_uuid()
    
    # Parse AI output
    sections = parse_ai_output(ai_output)
    
    # Clean title
    title = clean_title(video_data.get("title", ""))
    escaped_title = escape_yaml(title)
    filename = safe_filename(title)
    
    # Get channel name for tags
    channel_name = video_data.get("channel", {}).get("name", "")
    channel_tag = camel_to_underscore(channel_name)
    
    # Build tags list
    tags = sections.get("TAGS", [])[:CONFIG["summarizer"]["max_tags"] - 2]  # Reserve 2 for channel and platform
    if channel_tag and channel_tag not in tags:
        tags.insert(0, channel_tag)
    
    platform_tag = video_data.get("platform", "video")
    if platform_tag not in tags:
        tags.append(platform_tag)
    
    tags = list(dict.fromkeys(tags))[:CONFIG["summarizer"]["max_tags"]]  # Dedupe and limit
    
    # Format tags for YAML
    tags_yaml = '\n'.join([f" - {t}" for t in tags])
    
    # Video URL and ID
    video_url = video_data.get("url", "")
    video_id = video_data.get("video_id", note_uuid)
    platform = video_data.get("platform", "youtube")
    
    # Thumbnail
    thumbnail_url = video_data.get("thumbnail", "")
    if not thumbnail_url and platform == "youtube":
        thumbnail_url = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
    
    feature_path = f"thumbnails/external/{video_id}.jpg"
    
    # Publish date
    publish_date = video_data.get("publish_date", "")
    if publish_date:
        # Try to format date
        try:
            from datetime import datetime
            dt = datetime.fromisoformat(publish_date.replace('Z', '+00:00').replace('+00:00', ''))
            publish_date = dt.strftime("%Y-%m-%d")
        except:
            pass
    
    # Build iframe/preview (matching user's template exactly)
    iframe = f"""
<p align="center">
  <a href="{video_url}" target="_blank">
    <img src="{thumbnail_url}" width="600" alt="Video Thumbnail"/>
  </a>
</p>
"""
    
    # Platform emoji
    platform_emoji = {"youtube": "🎥", "tiktok": "🎵", "instagram": "📷"}.get(platform, "📺")
    
    # Build sections content with proper headers
    sections_md = []
    
    summary = sections.get("SUMMARY", "")
    if summary:
        sections_md.append(f"### 📝 Summary\n{summary}")
    
    ideas = sections.get("IDEAS", [])
    if ideas:
        ideas_text = '\n'.join([f"- {idea}" for idea in ideas])
        sections_md.append(f"### 💡 Key Ideas\n{ideas_text}")
    
    insights = sections.get("INSIGHTS", "")
    if insights:
        sections_md.append(f"### 🔍 Insights\n{insights}")
    
    quotes = sections.get("QUOTES", [])
    if quotes:
        quotes_text = '\n'.join([f"> {q}" for q in quotes])
        sections_md.append(f"### 💬 Notable Quotes\n{quotes_text}")
    
    habits = sections.get("HABITS", [])
    if habits:
        habits_text = '\n'.join([f"- {h}" for h in habits])
        sections_md.append(f"### 🎯 Key Habits\n{habits_text}")
    
    key_points = sections.get("KEY_POINTS", [])
    if key_points:
        points_text = '\n'.join([f"- {p}" for p in key_points])
        sections_md.append(f"### ⭐ Key Points\n{points_text}")
    
    takeaways = sections.get("TAKEAWAYS", [])
    if takeaways:
        takeaways_text = '\n'.join([f"- {t}" for t in takeaways])
        sections_md.append(f"### 🎁 Takeaways\n{takeaways_text}")
    
    # Full markdown (matching user's template exactly)
    md = f"""---
title: "{escaped_title}"
video_url: {video_url}
channel: "{escape_yaml(channel_name)}"
published_date: {publish_date}
created_date: {now}
feature: {feature_path}
thumbnail: {thumbnail_url}
uuid: {note_uuid}
tags:
{tags_yaml}
aliases:
 - "{escaped_title}"
---

{iframe}

# {title}

**{platform_emoji} Channel**: [{channel_name}]({video_url})
**📅 Published**: {publish_date}
**🔗 Watch**: [{platform.capitalize()}]({video_url})

---

## 📚 Content Summary

{chr(10 + chr(10)).join(sections_md)}

---

**📌 Metadata**: UUID `{note_uuid}` | Created `{now}`
"""
    
    return md, f"{filename}.md"


# =============================================================================
# Obsidian Integration
# =============================================================================

def write_to_obsidian(markdown: str, filename: str, folder: str = None) -> str:
    """Write note to Obsidian vault via SSH."""
    if folder is None:
        folder = CONFIG["obsidian"]["default_folder"]
    
    vault_path = CONFIG["obsidian"]["vault_path"]
    ssh_host = CONFIG["obsidian"]["ssh_host"]
    ssh_user = CONFIG["obsidian"]["ssh_user"]
    
    # Full path in vault
    full_folder = f"{vault_path}/{folder}"
    full_path = f"{full_folder}/{filename}"
    
    # Ensure folder exists
    mkdir_cmd = f'ssh {ssh_user}@{ssh_host} "mkdir -p \\"{full_folder}\\""'
    subprocess.run(mkdir_cmd, shell=True, check=True)
    
    # Write file via SSH (encode content to avoid quoting issues)
    import base64
    encoded = base64.b64encode(markdown.encode('utf-8')).decode('ascii')
    
    write_cmd = f'ssh {ssh_user}@{ssh_host} "echo \\"{encoded}\\" | base64 -d > \\"{full_path}\\""'
    subprocess.run(write_cmd, shell=True, check=True)
    
    return full_path


# =============================================================================
# CLI Entry Point
# =============================================================================

def cmd_summarize(url: str, dry_run: bool = False, folder: str = None) -> dict:
    """Summarize a video and optionally save to Obsidian."""
    print(f"📹 Fetching transcript for: {url}")
    
    # Fetch transcript
    video_data = fetch_transcript(url)
    print(f"✅ Got transcript from {video_data['platform'].capitalize()}: {video_data['title'][:50]}...")
    
    # Get AI summary (this will be handled by the calling agent)
    # For now, return the transcript and let the agent summarize
    
    return {
        "platform": video_data["platform"],
        "title": video_data["title"],
        "channel": video_data["channel"]["name"],
        "url": video_data["url"],
        "transcript": video_data["transcript"],
        "video_data": video_data,
        "status": "ready_for_summary"
    }


def cmd_transcript(url: str) -> dict:
    """Fetch transcript only (no summary)."""
    video_data = fetch_transcript(url)
    return video_data


def main():
    parser = argparse.ArgumentParser(description="Video Summary Skill")
    subparsers = parser.add_subparsers(dest="command", help="Commands")
    
    # Summarize command
    sum_parser = subparsers.add_parser("summarize", help="Summarize a video")
    sum_parser.add_argument("url", help="Video URL (YouTube/TikTok/Instagram)")
    sum_parser.add_argument("--dry-run", action="store_true", help="Don't write to Obsidian")
    sum_parser.add_argument("--folder", help="Obsidian folder path")
    
    # Transcript command
    trans_parser = subparsers.add_parser("transcript", help="Fetch transcript only")
    trans_parser.add_argument("url", help="Video URL")
    
    # Format command (for formatting existing transcript)
    fmt_parser = subparsers.add_parser("format", help="Format transcript with AI summary")
    fmt_parser.add_argument("--title", required=True, help="Video title")
    fmt_parser.add_argument("--channel", required=True, help="Channel name")
    fmt_parser.add_argument("--platform", default="youtube", help="Platform")
    fmt_parser.add_argument("--url", required=True, help="Video URL")
    fmt_parser.add_argument("--summary", required=True, help="AI-generated summary")
    fmt_parser.add_argument("--folder", help="Obsidian folder")
    fmt_parser.add_argument("--dry-run", action="store_true")
    
    args = parser.parse_args()
    
    if args.command == "summarize":
        result = cmd_summarize(args.url, args.dry_run, args.folder)
        print(json.dumps(result, indent=2))
    
    elif args.command == "transcript":
        result = cmd_transcript(args.url)
        print(json.dumps(result, indent=2))
    
    elif args.command == "format":
        video_data = {
            "title": args.title,
            "channel": {"name": args.channel},
            "platform": args.platform,
            "url": args.url
        }
        markdown, filename = format_markdown(video_data, args.summary)
        
        if args.dry_run:
            print(f"\n📄 Output:\n{'-'*50}")
            print(markdown)
        else:
            path = write_to_obsidian(markdown, filename, args.folder)
            print(f"✅ Saved to: {path}")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()