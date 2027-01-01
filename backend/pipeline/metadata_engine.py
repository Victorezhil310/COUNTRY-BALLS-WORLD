"""SEO YouTube Metadata Generator with Fact-Check Source Attribution (Gemini + Zero-Key fallback)."""

from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field

from backend.config import get_gemini_api_key
from backend.pipeline.gemini_client import run_json_interaction
from backend.pipeline.story_engine import StoryScript


class YouTubeMetadata(BaseModel):
    title: str = Field(description="Catchy SEO YouTube Shorts title <= 95 chars including #Shorts.")
    description: str = Field(description="Engaging YouTube description summarizing the story.")
    hashtags: List[str]
    tags: List[str]
    category_id: str = "27"


def _build_builtin_metadata(script: StoryScript) -> YouTubeMetadata:
    base_title = script.topic_title.strip()
    if len(base_title) > 84:
        base_title = base_title[:81].rstrip() + "..."
    title = f"{base_title} #Shorts"

    countries = [c.name for c in script.character_bible]
    country_tags = [c.replace(" ", "") for c in countries]
    hashtags = ["#Shorts", "#Countryballs", "#WorldHistory", "#Geography"] + [f"#{t}" for t in country_tags[:3]]
    tags = ["countryballs", "world history", "geography", "animated maps", "youtube shorts"] + [
        c.lower() for c in countries
    ]

    return YouTubeMetadata(
        title=title,
        description=f"{script.fact_check_summary} Watch how {', '.join(countries)} shaped this story!",
        hashtags=hashtags,
        tags=tags,
        category_id="27",
    )


def generate_youtube_metadata(script: StoryScript) -> YouTubeMetadata:
    meta: YouTubeMetadata
    if get_gemini_api_key():
        try:
            schema = YouTubeMetadata.model_json_schema()
            countries = ", ".join(c.name for c in script.character_bible)
            prompt = f"""Create SEO-optimized YouTube Shorts metadata for this original Countryballs & History video.

Topic: {script.topic_title}
Category: {script.topic_category}
Era: {script.era_label}
Countries: {countries}
Fact-Check Summary: {script.fact_check_summary}

Rules:
- `title`: Intriguing, accurate, max 95 characters, end with `#Shorts`.
- `description`: 2-3 engaging sentences + historical context note (do not include source links yet, they will be appended automatically).
- `hashtags`: 5-8 relevant hashtags starting with `#` (e.g. #Shorts, #Countryballs, #WorldHistory, #Geography).
- `tags`: 10-15 concise search tags without `#`.
- `category_id`: "27" (Education) or "24" (Entertainment).
"""
            raw = run_json_interaction(
                prompt,
                schema,
                system_instruction="You are a YouTube Shorts SEO & growth specialist.",
                model="gemini-helium",
                thinking_level="low",
            )
            meta = YouTubeMetadata.model_validate(raw)
        except Exception:
            meta = _build_builtin_metadata(script)
    else:
        meta = _build_builtin_metadata(script)

    if len(meta.title) > 100:
        meta.title = meta.title[:96].rstrip() + "..."

    sources_lines = [f"- {s.get('title', 'Reference')}: {s.get('url', '')}" for s in script.sources if s.get("url")]
    hashtags_line = " ".join(h if h.startswith("#") else f"#{h}" for h in meta.hashtags[:8])
    desc_parts = [
        meta.description.strip(),
        "",
        f"Historical Note: {script.distinction_note}",
    ]
    if sources_lines:
        desc_parts.extend(["", "Sources & Fact-Check References:", *sources_lines])
    if hashtags_line:
        desc_parts.extend(["", hashtags_line])
    meta.description = "\n".join(desc_parts)
    return meta
