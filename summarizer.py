"""
Video Summarizer - AI-powered summarization using OpenClaw's model

This module handles the AI summarization of video transcripts.
"""

import json
import re
from typing import Optional

# Prompt template for video summarization
SUMMARY_PROMPT = """Analyze this video transcript and provide a comprehensive summary.

VIDEO TITLE: {title}
PLATFORM: {platform}
CHANNEL: {channel}

TRANSCRIPT:
{transcript}

Please provide your analysis in this EXACT format:

SUMMARY:
[2-3 sentence executive summary of the main topic and key message. Be specific and informative.]

IDEAS:
- [Key idea 1 - one concise line]
- [Key idea 2 - one concise line]
- [Key idea 3 - one concise line]
[Continue for 5-10 key ideas from the video]

INSIGHTS:
[Provide deeper observations about this content - what makes it noteworthy, patterns observed, broader implications, unique perspectives shared in the video. This should be 2-3 paragraphs that add value beyond just summarizing.]

QUOTES:
> "[Notable quote 1 - exact quote from the video]"
> "[Notable quote 2 - another memorable moment]"
[Include 3-8 quotable moments if available in the content]

HABITS:
- [Practical habit or action mentioned in the video]
- [Another habit or practice discussed]
[Only include this section if the content discusses habits, practices, routines, or actionable behaviors. If not applicable, write "N/A" with no bullets]

KEY POINTS:
- [Important point 1 - critical information]
- [Important point 2 - critical information]
[Include 5-10 critical points that someone should remember from this video]

TAKEAWAYS:
- [Actionable takeaway 1 - what can the viewer DO]
- [Actionable takeaway 2 - what can the viewer DO]
[What should the viewer take away and apply from this video?]

TAGS:
#[tag1] #[tag2] #[tag3] #[tag4] #[tag5]
[List 5-15 relevant hashtags using snake_case. Include topic, category, and specific themes. Each tag should be #word or #word_word format.]
"""


def extract_sections(ai_output: str) -> dict:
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
    
    # Define section markers
    section_markers = ["SUMMARY:", "IDEAS:", "INSIGHTS:", "QUOTES:", "HABITS:", "KEY POINTS:", "TAKEAWAYS:", "TAGS:"]
    
    lines = ai_output.split('\n')
    current_section = None
    current_content = []
    
    for line in lines:
        # Check if this line starts a new section
        section_found = None
        for marker in section_markers:
            if line.strip().upper().startswith(marker):
                section_found = marker.replace(":", "").upper()
                if section_found == "KEY POINTS":
                    section_found = "KEY_POINTS"
                break
        
        if section_found:
            # Save previous section
            if current_section:
                _save_section(sections, current_section, current_content)
            
            current_section = section_found
            current_content = []
        else:
            current_content.append(line)
    
    # Save last section
    if current_section:
        _save_section(sections, current_section, current_content)
    
    return sections


def _save_section(sections: dict, section_name: str, content: list) -> None:
    """Save content to the appropriate section."""
    text = '\n'.join(content).strip()
    
    if section_name == "SUMMARY":
        sections["SUMMARY"] = text
    
    elif section_name == "INSIGHTS":
        sections["INSIGHTS"] = text
    
    elif section_name in ["IDEAS", "HABITS", "KEY_POINTS", "TAKEAWAYS"]:
        # Extract bullet points
        bullets = []
        for line in content:
            stripped = line.strip()
            if stripped.startswith('- ') or stripped.startswith('* '):
                bullet = stripped[2:].strip()
                if bullet:
                    bullets.append(bullet)
            elif stripped.startswith('• '):
                bullet = stripped[2:].strip()
                if bullet:
                    bullets.append(bullet)
        sections[section_name] = bullets
    
    elif section_name == "QUOTES":
        # Extract quotes (lines starting with >)
        quotes = []
        for line in content:
            stripped = line.strip()
            if stripped.startswith('> '):
                quote = stripped[2:].strip()
                # Remove surrounding quotes if present
                if quote.startswith('"') and quote.endswith('"'):
                    quote = quote[1:-1]
                if quote:
                    quotes.append(quote)
        sections["QUOTES"] = quotes
    
    elif section_name == "TAGS":
        # Extract hashtags
        all_text = ' '.join(content)
        tags = re.findall(r'#([\wÀ-ÿ_]+)', all_text)
        sections["TAGS"] = [t.lower() for t in tags]


def validate_sections(sections: dict) -> dict:
    """Validate and clean up sections, add defaults if missing."""
    # Ensure we have at least some content
    if not sections["SUMMARY"]:
        sections["SUMMARY"] = "Unable to generate summary from transcript."
    
    if not sections["IDEAS"]:
        sections["IDEAS"] = ["Key ideas could not be extracted."]
    
    if not sections["KEY_POINTS"]:
        sections["KEY_POINTS"] = ["Key points could not be extracted."]
    
    if not sections["TAGS"]:
        sections["TAGS"] = ["video", "content"]
    
    return sections


def get_summarization_prompt(title: str, channel: str, platform: str, transcript: str) -> str:
    """Generate the prompt for AI summarization."""
    return SUMMARY_PROMPT.format(
        title=title or "Unknown Title",
        channel=channel or "Unknown Channel",
        platform=platform.upper(),
        transcript=transcript[:15000]  # Limit transcript length
    )


def format_summary_for_output(sections: dict) -> str:
    """Format sections back into text for user display."""
    output = []
    
    if sections["SUMMARY"]:
        output.append(f"SUMMARY:\n{sections['SUMMARY']}")
    
    if sections["IDEAS"]:
        ideas = '\n'.join([f"- {i}" for i in sections["IDEAS"]])
        output.append(f"IDEAS:\n{ideas}")
    
    if sections["INSIGHTS"]:
        output.append(f"INSIGHTS:\n{sections['INSIGHTS']}")
    
    if sections["QUOTES"]:
        quotes = '\n'.join([f'> "{q}"' for q in sections["QUOTES"]])
        output.append(f"QUOTES:\n{quotes}")
    
    if sections["HABITS"]:
        habits = '\n'.join([f"- {h}" for h in sections["HABITS"]])
        output.append(f"HABITS:\n{habits}")
    
    if sections["KEY_POINTS"]:
        points = '\n'.join([f"- {p}" for p in sections["KEY_POINTS"]])
        output.append(f"KEY POINTS:\n{points}")
    
    if sections["TAKEAWAYS"]:
        takeaways = '\n'.join([f"- {t}" for t in sections["TAKEAWAYS"]])
        output.append(f"TAKEAWAYS:\n{takeaways}")
    
    if sections["TAGS"]:
        tags = ' '.join([f"#{t}" for t in sections["TAGS"]])
        output.append(f"TAGS:\n{tags}")
    
    return '\n\n'.join(output)