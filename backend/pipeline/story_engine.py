"""AI Story, Topic Selection, Research, and Scene Script Engine."""

from __future__ import annotations

import json
import random
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from backend.database import get_recent_topics
from backend.pipeline.gemini_client import run_json_interaction, run_text_interaction

TOPIC_CATEGORIES = [
    "Historical Events",
    "Ancient Civilizations",
    "Famous Historical Battles",
    "Country Rivalries",
    "Geographical Mysteries",
    "Border Disputes",
    "Historical Political Events",
    "Interesting Cultural Differences",
    "Unexpected Facts About Nations",
    "Country Balls Storytelling",
    "World History Explained Through Maps",
]


class CountryEntity(BaseModel):
    name: str
    iso2: str = Field(description="2-letter lowercase ISO-3166 code (e.g. 'fr', 'gb', 'jp', 'us'), or 'empire_roman' / 'empire_ottoman' for historical entities.")
    historical_name: Optional[str] = None
    personality: str = Field(description="Consistent personality trait for Countryball acting.")
    accessory: str = Field(description="none | monocle | tophat | crown | helmet | sunglasses | beret | bandana")


class MapMarker(BaseModel):
    label: str
    lat: float
    lon: float
    kind: Literal["city", "battle", "landmark", "capital"] = "city"


class MapRoute(BaseModel):
    from_lat: float
    from_lon: float
    to_lat: float
    to_lon: float
    label: str
    style: Literal["battle", "trade", "migration", "border_shift"] = "battle"


class MapSpec(BaseModel):
    enabled: bool = True
    map_era_year: Optional[int] = Field(default=None, description="Year for historical basemap, or null for modern borders.")
    focus_countries: List[str] = Field(default_factory=list)
    center_lat: float = 25.0
    center_lon: float = 10.0
    zoom_level: float = Field(default=2.5, ge=1.1, le=9.0)
    zoom_target: float = Field(default=3.5, ge=1.1, le=10.0)
    markers: List[MapMarker] = Field(default_factory=list)
    route: Optional[MapRoute] = None
    border_clarification: str = Field(
        description="Explicit clarification shown on map (e.g. 'Historical Borders • c. 1815' or 'Modern Borders for Geographic Reference')."
    )


class SceneActor(BaseModel):
    country_name: str
    iso2: str
    expression: Literal[
        "happy", "angry", "shocked", "smug", "sad", "curious", "worried", "heroic", "suspicious"
    ] = "curious"
    action: Literal["bounce", "shake", "lean_in", "hop", "slide_in", "faceoff", "idle"] = "bounce"
    position: Literal["left", "center", "right"] = "center"
    scale: float = Field(default=1.0, ge=0.65, le=1.35)
    accessory: str = "none"
    speech_tag: Optional[str] = Field(default=None, description="Optional short 1-4 word comic reaction label.")


class SceneSpec(BaseModel):
    scene_index: int
    scene_type: Literal["countryball_dialogue", "animated_map", "hybrid_map_balls", "battle_clash"]
    narration: str
    mood: Literal["cinematic", "comedy", "dramatic", "suspense", "educational"]
    sfx_cue: Literal["whoosh", "pop", "cannon", "ping", "sparkle", "gavel", "none"] = "whoosh"
    backdrop_theme: Literal[
        "parchment_war_room",
        "midnight_atlas",
        "golden_empire",
        "cyber_geopolitics",
        "sunset_frontier",
        "deep_ocean_mystery",
    ] = "midnight_atlas"
    actors: List[SceneActor] = Field(default_factory=list)
    map_spec: MapSpec
    highlight_keywords: List[str] = Field(default_factory=list)


class StoryScript(BaseModel):
    topic_title: str
    topic_category: str
    era_year: int
    is_historical: bool
    era_label: str
    music_mood: Literal["cinematic", "comedy", "dramatic", "suspense", "educational"]
    character_bible: List[CountryEntity]
    scenes: List[SceneSpec]
    fact_check_summary: str
    distinction_note: str
    sources: List[Dict[str, str]] = Field(default_factory=list)


def _target_word_budget(duration_target: int) -> tuple[int, int, int]:
    """Return (min_words, max_words, scene_count) tuned to natural narration cadence (~2.35 words/sec)."""
    min_w = max(28, int(duration_target * 2.15))
    max_w = max(40, int(duration_target * 2.55))
    scene_count = max(3, min(28, round(duration_target / 9.0)))
    return (min_w, max_w, scene_count)


def select_and_research_topic(duration_target: int) -> Dict[str, Any]:
    """Stage 1 & 2: Pick an original non-repeating topic and research verified facts with Google Search."""
    recent_topics = get_recent_topics(limit=80)
    chosen_category = random.choice(TOPIC_CATEGORIES)

    avoid_block = "\n".join(f"- {t}" for t in recent_topics[:50]) if recent_topics else "(None yet)"

    research_prompt = f"""You are the lead historian & geopolitical storyteller for a viral YouTube Shorts Countryballs & World History channel.

Task:
1. Choose ONE completely fresh, fascinating, specific topic in the category "{chosen_category}" (or a closely related world history / geography / countryballs topic) that is visually exciting on maps and fun with Countryball characters.
2. DO NOT repeat or closely paraphrase ANY of these previously generated topics:
{avoid_block}

3. Use Google Search to verify ALL dates, country names, historical borders, geographical coordinates, and key facts.
4. Distinguish established historical/geographical facts from playful Countryball dramatization. Avoid political bias or fabricated statistics.

Return a thorough research dossier in plain text covering:
- Chosen Topic Title (catchy, accurate)
- Category
- Primary Era Year (integer, negative for BCE) and Era Label
- Whether it is historical (`is_historical`: true/false) and what historical borders vs modern borders apply
- Countries involved (exact modern/historical names and ISO-3166 alpha-2 codes)
- 5-7 verified key facts with dates and exact geographic coordinates (latitude/longitude) of key locations
- Authoritative source references (Wikipedia/Britannica/historical archives)
"""

    dossier_text, grounded_sources = run_text_interaction(
        research_prompt,
        system_instruction=(
            "You are a meticulous historian, cartographer, and YouTube Shorts script researcher. "
            "Always verify facts via Google Search before writing."
        ),
        model="gemini-helium",
        use_google_search=True,
        thinking_level="medium",
    )

    return {
        "chosen_category": chosen_category,
        "dossier_text": dossier_text,
        "grounded_sources": grounded_sources,
        "avoid_topics": recent_topics[:50],
    }


def generate_story_script(research_bundle: Dict[str, Any], duration_target: int) -> StoryScript:
    """Stage 3: Transform verified research into a tightly paced, scene-by-scene Countryball + Map script."""
    min_words, max_words, scene_count = _target_word_budget(duration_target)
    dossier_text = research_bundle["dossier_text"]
    grounded_sources = research_bundle.get("grounded_sources", [])

    schema = StoryScript.model_json_schema()

    prompt = f"""Using ONLY the verified facts in the Research Dossier below, write a complete, original YouTube Shorts production script for a {duration_target}-second 9:16 vertical video.

RESEARCH DOSSIER:
{dossier_text}

GROUNDED SOURCES FOUND:
{json.dumps(grounded_sources, indent=2)}

STRICT PRODUCTION RULES:
1. Structure: Exactly {scene_count} scenes.
   - Scene 0 MUST be an irresistible 1-sentence opening hook (question, paradox, or dramatic twist).
   - Middle scenes must alternate dynamically between animated map zoom/route storytelling (`animated_map`, `hybrid_map_balls`) and expressive Countryball character comedy/drama (`countryball_dialogue`, `battle_clash`).
   - Final scene MUST deliver a punchy, verified takeaway AND invite viewers to Like and Subscribe for the next Countryballs history story.
2. Total narration word count across ALL scenes combined MUST be between {min_words} and {max_words} words so it fits naturally into {duration_target} seconds at a crisp storytelling pace.
3. Countryball Accuracy:
   - Every country in `character_bible` and `actors` MUST use the accurate official ISO-3166 2-letter lowercase code (e.g. "us", "gb", "fr", "de", "jp", "in", "cn", "ru", "tr", "eg", "it", "es", "pt", "pl", "ua", "br", "mx", "kr").
   - For ancient/historical empires without an exact modern flag (e.g. Roman Empire, Mongol Empire, Ottoman Empire, Soviet Union, Byzantine Empire, Qing Dynasty), use iso2 codes like `empire_roman`, `empire_mongol`, `empire_ottoman`, `empire_ussr`, `empire_byzantine`, `empire_qing` and note it in `historical_name`.
   - Maintain 100% consistent accessories and personality per country across every scene (`character_bible`).
4. Map & Border Accuracy:
   - Provide real latitude/longitude (`center_lat`, `center_lon`, markers, and routes where applicable).
   - If `is_historical` is true, set `map_era_year` to the closest historical year (e.g., 1815, 1914, 1938, 1492, 1279, 100, -500) AND always write a clear `border_clarification` string like "Historical Borders • c. 1815" or "Modern Reference Borders (Event: 1453)". NEVER pass off historical borders as modern borders without clarification.
5. `highlight_keywords`: For each scene, pick 1 to 3 dramatic or factual keywords actually present in that scene's `narration` for caption highlighting.
6. `sources`: Include at least 2 reliable source objects `{{"title": "...", "url": "..."}}` (preserving URLs from grounded sources when available).

Output valid JSON matching the requested schema.
"""

    raw_data = run_json_interaction(
        prompt,
        schema,
        system_instruction=(
            "You are an elite Countryballs animation director and historical documentary writer. "
            "Every coordinate, flag ISO2 code, and historical date must be accurate and verified."
        ),
        model="gemini-helium",
        thinking_level="medium",
    )

    # Merge grounded sources if schema omitted URLs
    if grounded_sources and not raw_data.get("sources"):
        raw_data["sources"] = grounded_sources[:5]

    script = StoryScript.model_validate(raw_data)
    return script
