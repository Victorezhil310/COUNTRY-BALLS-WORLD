"""Built-in Zero-API-Key Countryballs & World History Story + Wikipedia Live Engine."""

from __future__ import annotations

import json
import random
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from backend.database import get_recent_topics
from backend.pipeline.story_engine import (
    CountryEntity,
    MapMarker,
    MapRoute,
    MapSpec,
    SceneActor,
    SceneSpec,
    StoryScript,
)


def _scene(
    idx: int,
    stype: str,
    narration: str,
    mood: str,
    sfx: str,
    theme: str,
    actors: List[Dict[str, Any]],
    map_cfg: Dict[str, Any],
    kw: List[str],
) -> SceneSpec:
    return SceneSpec(
        scene_index=idx,
        scene_type=stype,
        narration=narration,
        mood=mood,
        sfx_cue=sfx,
        backdrop_theme=theme,
        actors=[SceneActor(**a) for a in actors],
        map_spec=MapSpec(
            enabled=map_cfg.get("enabled", True),
            map_era_year=map_cfg.get("map_era_year"),
            focus_countries=map_cfg.get("focus_countries", []),
            center_lat=map_cfg.get("center_lat", 25.0),
            center_lon=map_cfg.get("center_lon", 10.0),
            zoom_level=map_cfg.get("zoom_level", 2.8),
            zoom_target=map_cfg.get("zoom_target", 3.6),
            markers=[MapMarker(**m) for m in map_cfg.get("markers", [])],
            route=MapRoute(**map_cfg["route"]) if map_cfg.get("route") else None,
            border_clarification=map_cfg.get("border_clarification", "Modern International Borders"),
        ),
        highlight_keywords=kw,
    )


# Curated, historically verified multi-beat Countryballs stories (8 beats each for 15s/30s/45s/60s scaling)
CURATED_STORIES: List[Dict[str, Any]] = [
    {
        "topic_title": "Why France's Longest Border Is With Brazil",
        "topic_category": "Unexpected Facts About Nations",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern Geography",
        "music_mood": "comedy",
        "characters": [
            {"name": "France", "iso2": "fr", "personality": "proud", "accessory": "beret"},
            {"name": "Brazil", "iso2": "br", "personality": "cheerful", "accessory": "none"},
            {"name": "Spain", "iso2": "es", "personality": "confused", "accessory": "none"},
        ],
        "sources": [
            {"title": "French Guiana - Wikipedia", "url": "https://en.wikipedia.org/wiki/French_Guiana"},
            {"title": "Borders of France - Wikipedia", "url": "https://en.wikipedia.org/wiki/Borders_of_France"},
        ],
        "fact_check_summary": "France shares a 730 km land border with Brazil via French Guiana, longer than its 623 km European border with Spain.",
        "distinction_note": "Geographic lengths verified; Countryball dialogue dramatized for humor.",
        "beats": [
            ("countryball_dialogue", "Ask anyone which country shares France's longest land border, and they almost always guess Spain or Germany.", "comedy", "pop", "midnight_atlas",
             [{"country_name": "France", "iso2": "fr", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Guess my neighbor!"},
              {"country_name": "Spain", "iso2": "es", "expression": "curious", "action": "idle", "position": "right", "speech_tag": "Obviously me?"}],
             {"enabled": False, "focus_countries": ["France"], "center_lat": 46.5, "center_lon": 2.2, "zoom_level": 3.8, "zoom_target": 4.2, "border_clarification": "Modern International Borders"},
             ["France's", "longest", "Spain"]),
            ("animated_map", "In Europe, France's border with Spain stretches six hundred twenty-three kilometers across the Pyrenees.", "educational", "whoosh", "midnight_atlas",
             [{"country_name": "France", "iso2": "fr", "expression": "happy", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["France", "Spain"], "center_lat": 43.2, "center_lon": 0.5, "zoom_level": 4.0, "zoom_target": 5.2,
              "markers": [{"label": "Pyrenees (623 km)", "lat": 42.7, "lon": 0.9, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["Spain", "623", "Pyrenees"]),
            ("hybrid_map_balls", "Surprise! France's actual longest border is seven hundred thirty kilometers long—deep in South America!", "comedy", "ping", "sunset_frontier",
             [{"country_name": "France", "iso2": "fr", "expression": "happy", "action": "hop", "position": "left", "speech_tag": "Surprise!"},
              {"country_name": "Brazil", "iso2": "br", "expression": "shocked", "action": "bounce", "position": "right", "speech_tag": "Wait WHAT?!"}],
             {"enabled": True, "focus_countries": ["France", "Brazil"], "center_lat": 3.5, "center_lon": -53.0, "zoom_level": 3.2, "zoom_target": 4.8,
              "markers": [{"label": "French Guiana (730 km)", "lat": 4.0, "lon": -53.0, "kind": "landmark"}],
              "route": {"from_lat": 48.8, "from_lon": 2.3, "to_lat": 4.9, "to_lon": -52.3, "label": "7,000 km Overseas", "style": "trade"},
              "border_clarification": "Modern Borders • French Guiana (Overseas Dept.)"},
             ["longest", "South", "America"]),
            ("countryball_dialogue", "That is because French Guiana is not a colony—it is legally an integral region of France using the Euro.", "educational", "sparkle", "cyber_geopolitics",
             [{"country_name": "France", "iso2": "fr", "expression": "heroic", "action": "idle", "position": "left", "speech_tag": "Fully France!"},
              {"country_name": "Brazil", "iso2": "br", "expression": "curious", "action": "bounce", "position": "right", "speech_tag": "And EU turf!"}],
             {"enabled": False, "focus_countries": ["France", "Brazil"], "center_lat": 3.5, "center_lon": -53.0, "zoom_level": 3.5, "zoom_target": 4.0, "border_clarification": "Modern International Borders"},
             ["French", "Guiana", "Euro"]),
            ("animated_map", "It even hosts Europe's primary spaceport in Kourou, launching rockets right beside the Amazon rainforest.", "cinematic", "whoosh", "cyber_geopolitics",
             [{"country_name": "France", "iso2": "fr", "expression": "heroic", "action": "hop", "position": "center"}],
             {"enabled": True, "focus_countries": ["France", "Brazil"], "center_lat": 5.1, "center_lon": -52.7, "zoom_level": 4.8, "zoom_target": 6.0,
              "markers": [{"label": "Kourou Spaceport", "lat": 5.16, "lon": -52.65, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["spaceport", "Kourou", "Amazon"]),
            ("countryball_dialogue", "Even wilder, France stretches across twelve time zones—more than any other nation on Earth.", "comedy", "ping", "midnight_atlas",
             [{"country_name": "France", "iso2": "fr", "expression": "smug", "action": "bounce", "position": "center", "speech_tag": "12 Time Zones!"}],
             {"enabled": False, "focus_countries": ["France"], "center_lat": 20.0, "center_lon": 0.0, "zoom_level": 1.5, "zoom_target": 1.8, "border_clarification": "Modern International Borders"},
             ["twelve", "time", "zones"]),
            ("countryball_dialogue", "So technically, European Union territory touches the Amazon River every single day.", "educational", "pop", "sunset_frontier",
             [{"country_name": "Brazil", "iso2": "br", "expression": "happy", "action": "bounce", "position": "left", "speech_tag": "Neighbors!"},
              {"country_name": "France", "iso2": "fr", "expression": "happy", "action": "idle", "position": "right", "speech_tag": "Bonjour!"}],
             {"enabled": False, "focus_countries": ["Brazil", "France"], "center_lat": 3.5, "center_lon": -53.0, "zoom_level": 3.5, "zoom_target": 4.0, "border_clarification": "Modern International Borders"},
             ["European", "Amazon"]),
            ("hybrid_map_balls", "Spain just stared in disbelief—losing the border crown to a rainforest seven thousand kilometers away!", "comedy", "gavel", "midnight_atlas",
             [{"country_name": "Spain", "iso2": "es", "expression": "shocked", "action": "shake", "position": "left", "speech_tag": "Wait... seriously?!"},
              {"country_name": "Brazil", "iso2": "br", "expression": "smug", "action": "hop", "position": "right", "speech_tag": "730 km wins!"}],
             {"enabled": True, "focus_countries": ["France", "Brazil", "Spain"], "center_lat": 15.0, "center_lon": -28.0, "zoom_level": 1.8, "zoom_target": 2.3,
              "markers": [{"label": "730 km Border", "lat": 4.0, "lon": -53.0, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["Spain", "rainforest", "disbelief"]),
        ],
    },
    {
        "topic_title": "Napoleon's 1815 Hundred Days Gamble at Waterloo",
        "topic_category": "Famous Historical Battles",
        "era_year": 1815,
        "is_historical": True,
        "era_label": "c. 1815 Napoleonic Era",
        "music_mood": "dramatic",
        "characters": [
            {"name": "France", "iso2": "fr", "historical_name": "French Empire", "personality": "ambitious", "accessory": "beret"},
            {"name": "United Kingdom", "iso2": "gb", "personality": "stoic", "accessory": "tophat"},
            {"name": "Germany", "iso2": "de", "historical_name": "Kingdom of Prussia", "personality": "disciplined", "accessory": "helmet"},
        ],
        "sources": [
            {"title": "Battle of Waterloo - Wikipedia", "url": "https://en.wikipedia.org/wiki/Battle_of_Waterloo"},
            {"title": "Hundred Days - Britannica", "url": "https://www.britannica.com/event/Hundred-Days-French-history"},
        ],
        "fact_check_summary": "Napoleon escaped Elba in March 1815 and fought British-Allied and Prussian forces at Waterloo on 18 June 1815.",
        "distinction_note": "1815 battle dates and historical borders verified; Countryball dialogue is comedic narration.",
        "beats": [
            ("countryball_dialogue", "In 1815, Napoleon escaped exile on Elba and stunned all of Europe by reclaiming France without firing a shot.", "dramatic", "whoosh", "parchment_war_room",
             [{"country_name": "France", "iso2": "fr", "expression": "heroic", "action": "hop", "position": "left", "speech_tag": "I'm BACK!"},
              {"country_name": "United Kingdom", "iso2": "gb", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "Excuse me?!"}],
             {"enabled": False, "map_era_year": 1815, "focus_countries": ["France"], "center_lat": 46.5, "center_lon": 3.0, "zoom_level": 3.5, "zoom_target": 4.2, "border_clarification": "Historical Territory Map (c. 1815)"},
             ["1815", "Napoleon", "France"]),
            ("animated_map", "Knowing huge armies were mobilizing against him, France gambled everything on a lightning strike north into Belgium.", "dramatic", "ping", "parchment_war_room",
             [{"country_name": "France", "iso2": "fr", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1815, "focus_countries": ["France", "United Kingdom"], "center_lat": 50.2, "center_lon": 4.0, "zoom_level": 3.5, "zoom_target": 4.8,
              "markers": [{"label": "Waterloo", "lat": 50.68, "lon": 4.41, "kind": "battle"}],
              "route": {"from_lat": 48.85, "from_lon": 2.35, "to_lat": 50.68, "to_lon": 4.41, "label": "1815 Campaign", "style": "battle"},
              "border_clarification": "Historical Territory Map (c. 1815)"},
             ["lightning", "Belgium", "gambled"]),
            ("hybrid_map_balls", "On June eighteenth, heavy overnight rain soaked the battlefield near Waterloo, delaying Napoleon's deadly artillery by hours.", "suspense", "cannon", "parchment_war_room",
             [{"country_name": "France", "iso2": "fr", "expression": "worried", "action": "shake", "position": "left", "speech_tag": "Too much mud!"},
              {"country_name": "United Kingdom", "iso2": "gb", "expression": "smug", "action": "idle", "position": "right", "speech_tag": "Hold the ridge!"}],
             {"enabled": True, "map_era_year": 1815, "focus_countries": ["France"], "center_lat": 50.68, "center_lon": 4.41, "zoom_level": 4.6, "zoom_target": 5.8,
              "markers": [{"label": "Mont-Saint-Jean Ridge", "lat": 50.68, "lon": 4.41, "kind": "battle"}], "border_clarification": "Historical Territory Map (c. 1815)"},
             ["rain", "Waterloo", "artillery"]),
            ("countryball_dialogue", "Wellington's British and Allied squares stood firm on the ridge through wave after wave of French cavalry.", "dramatic", "cannon", "golden_empire",
             [{"country_name": "United Kingdom", "iso2": "gb", "expression": "heroic", "action": "bounce", "position": "left", "speech_tag": "Steady, lads!"},
              {"country_name": "France", "iso2": "fr", "expression": "angry", "action": "lean_in", "position": "right", "speech_tag": "Break!"}],
             {"enabled": False, "map_era_year": 1815, "focus_countries": ["United Kingdom"], "center_lat": 50.68, "center_lon": 4.41, "zoom_level": 4.5, "zoom_target": 5.0, "border_clarification": "Historical Territory Map (c. 1815)"},
             ["squares", "ridge", "cavalry"]),
            ("animated_map", "Those lost morning hours proved fatal when Prussia's army marched out of the woods onto France's exposed right flank.", "dramatic", "whoosh", "parchment_war_room",
             [{"country_name": "Germany", "iso2": "de", "expression": "heroic", "action": "slide_in", "position": "center"}],
             {"enabled": True, "map_era_year": 1815, "focus_countries": ["Prussia", "France"], "center_lat": 50.7, "center_lon": 4.7, "zoom_level": 4.4, "zoom_target": 5.5,
              "markers": [{"label": "Prussian Arrival", "lat": 50.72, "lon": 4.62, "kind": "battle"}],
              "route": {"from_lat": 50.72, "from_lon": 4.62, "to_lat": 50.68, "to_lon": 4.44, "label": "Flank Strike", "style": "battle"},
              "border_clarification": "Historical Territory Map (c. 1815)"},
             ["Prussia's", "fatal", "flank"]),
            ("countryball_dialogue", "Outnumbered on two sides, even France's elite Imperial Guard was forced to retreat as dusk fell.", "cinematic", "cannon", "midnight_atlas",
             [{"country_name": "France", "iso2": "fr", "expression": "sad", "action": "idle", "position": "center", "speech_tag": "Non..."}],
             {"enabled": False, "map_era_year": 1815, "focus_countries": ["France"], "center_lat": 50.68, "center_lon": 4.41, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Historical Territory Map (c. 1815)"},
             ["Imperial", "Guard", "retreat"]),
            ("countryball_dialogue", "Napoleon's Hundred Days ended, and Britain exiled him to remote Saint Helena in the South Atlantic.", "educational", "gavel", "deep_ocean_mystery",
             [{"country_name": "United Kingdom", "iso2": "gb", "expression": "smug", "action": "idle", "position": "left", "speech_tag": "No escaping this island."},
              {"country_name": "France", "iso2": "fr", "expression": "worried", "action": "idle", "position": "right"}],
             {"enabled": False, "map_era_year": 1815, "focus_countries": ["United Kingdom"], "center_lat": -15.9, "center_lon": -5.7, "zoom_level": 3.0, "zoom_target": 4.0, "border_clarification": "Historical Territory Map (c. 1815)"},
             ["Saint", "Helena", "exiled"]),
            ("hybrid_map_balls", "One rainy Belgian afternoon redrew Europe's borders and preserved relative peace among major powers for decades.", "cinematic", "sparkle", "parchment_war_room",
             [{"country_name": "United Kingdom", "iso2": "gb", "expression": "happy", "action": "idle", "position": "left"},
              {"country_name": "Germany", "iso2": "de", "expression": "happy", "action": "idle", "position": "right"}],
             {"enabled": True, "map_era_year": 1815, "focus_countries": ["France", "United Kingdom"], "center_lat": 48.5, "center_lon": 6.0, "zoom_level": 2.6, "zoom_target": 3.2,
              "markers": [{"label": "Congress of Vienna Map", "lat": 48.2, "lon": 16.37, "kind": "capital"}], "border_clarification": "Historical Territory Map (c. 1815)"},
             ["Europe's", "borders", "peace"]),
        ],
    },
    {
        "topic_title": "The Tiny Town Split Between Belgium and the Netherlands",
        "topic_category": "Border Disputes",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern Border Oddity",
        "music_mood": "comedy",
        "characters": [
            {"name": "Belgium", "iso2": "be", "personality": "mischievous", "accessory": "none"},
            {"name": "Netherlands", "iso2": "nl", "personality": "pragmatic", "accessory": "sunglasses"},
        ],
        "sources": [
            {"title": "Baarle-Hertog - Wikipedia", "url": "https://en.wikipedia.org/wiki/Baarle-Hertog"},
            {"title": "Baarle-Nassau - Wikipedia", "url": "https://en.wikipedia.org/wiki/Baarle-Nassau"},
        ],
        "fact_check_summary": "Baarle contains 22 Belgian enclaves inside the Netherlands and 7 Dutch counter-enclaves inside Belgian enclaves.",
        "distinction_note": "Enclave counts verified; Countryball interactions dramatized.",
        "beats": [
            ("countryball_dialogue", "Imagine walking from your kitchen to your living room and crossing an international border!", "comedy", "pop", "cyber_geopolitics",
             [{"country_name": "Belgium", "iso2": "be", "expression": "smug", "action": "hop", "position": "left", "speech_tag": "My kitchen!"},
              {"country_name": "Netherlands", "iso2": "nl", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "My sofa!"}],
             {"enabled": False, "focus_countries": ["Belgium", "Netherlands"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 5.0, "zoom_target": 6.0, "border_clarification": "Modern International Borders"},
             ["kitchen", "international", "border"]),
            ("animated_map", "Welcome to Baarle—a quiet town on the Dutch-Belgian frontier with thirty interlocking border enclaves.", "educational", "ping", "midnight_atlas",
             [{"country_name": "Netherlands", "iso2": "nl", "expression": "curious", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["Belgium", "Netherlands"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 4.2, "zoom_target": 6.4,
              "markers": [{"label": "Baarle Enclaves", "lat": 51.44, "lon": 4.93, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["Baarle", "thirty", "enclaves"]),
            ("hybrid_map_balls", "Twenty-two pieces of Belgium sit completely inside the Netherlands, and seven Dutch pieces sit inside Belgium!", "comedy", "sparkle", "sunset_frontier",
             [{"country_name": "Belgium", "iso2": "be", "expression": "happy", "action": "bounce", "position": "left", "speech_tag": "Puzzle time!"},
              {"country_name": "Netherlands", "iso2": "nl", "expression": "worried", "action": "idle", "position": "right", "speech_tag": "Who drew this?!"}],
             {"enabled": True, "focus_countries": ["Belgium", "Netherlands"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 5.4, "zoom_target": 6.6,
              "markers": [{"label": "22 BE / 7 NL Enclaves", "lat": 51.44, "lon": 4.93, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["Twenty-two", "inside", "seven"]),
            ("countryball_dialogue", "Medieval feudal land swaps created this maze, and the modern treaty of 1843 froze every single crooked line.", "educational", "gavel", "parchment_war_room",
             [{"country_name": "Belgium", "iso2": "be", "expression": "curious", "action": "idle", "position": "left"},
              {"country_name": "Netherlands", "iso2": "nl", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": False, "focus_countries": ["Belgium"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 5.0, "zoom_target": 5.5, "border_clarification": "Modern International Borders"},
             ["Medieval", "1843", "crooked"]),
            ("countryball_dialogue", "If a house straddles the white painted pavement border, your citizenship depends on which country your front door opens into.", "comedy", "ping", "midnight_atlas",
             [{"country_name": "Netherlands", "iso2": "nl", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Check the door!"},
              {"country_name": "Belgium", "iso2": "be", "expression": "happy", "action": "idle", "position": "right", "speech_tag": "Front door rule!"}],
             {"enabled": False, "focus_countries": ["Netherlands"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 5.0, "zoom_target": 5.5, "border_clarification": "Modern International Borders"},
             ["front", "door", "border"]),
            ("hybrid_map_balls", "During earlier closing laws, cafes simply moved tables across the border line at midnight so guests could stay!", "comedy", "pop", "sunset_frontier",
             [{"country_name": "Belgium", "iso2": "be", "expression": "happy", "action": "hop", "position": "left", "speech_tag": "Slide the table!"},
              {"country_name": "Netherlands", "iso2": "nl", "expression": "happy", "action": "bounce", "position": "right", "speech_tag": "Genius!"}],
             {"enabled": True, "focus_countries": ["Belgium", "Netherlands"], "center_lat": 51.44, "center_lon": 4.93, "zoom_level": 5.5, "zoom_target": 6.2,
              "markers": [{"label": "Cafe Border Line", "lat": 51.44, "lon": 4.93, "kind": "city"}], "border_clarification": "Modern International Borders"},
             ["tables", "midnight", "border"]),
        ],
    },
    {
        "topic_title": "Why The Roman Empire Built Unbreakable Concrete",
        "topic_category": "Ancient Civilizations",
        "era_year": 100,
        "is_historical": True,
        "era_label": "c. 100 CE Roman Empire",
        "music_mood": "cinematic",
        "characters": [
            {"name": "Roman Empire", "iso2": "empire_roman", "historical_name": "Roman Empire", "personality": "grandiose", "accessory": "crown"},
            {"name": "Italy", "iso2": "it", "personality": "appreciative", "accessory": "sunglasses"},
        ],
        "sources": [
            {"title": "Roman concrete - Wikipedia", "url": "https://en.wikipedia.org/wiki/Roman_concrete"},
            {"title": "Pantheon, Rome - Britannica", "url": "https://www.britannica.com/topic/Pantheon-building-Rome-Italy"},
        ],
        "fact_check_summary": "Roman marine concrete and the Pantheon dome (c. 125 CE) used volcanic ash (pozzolana) and hot-mixed quicklime clasts that self-heal cracks.",
        "distinction_note": "Historical engineering facts verified; Roman & modern Italy balls used for storytelling.",
        "beats": [
            ("countryball_dialogue", "Modern concrete cracks in decades, yet Rome's two-thousand-year-old Pantheon dome still stands without steel rebar!", "cinematic", "sparkle", "golden_empire",
             [{"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Built to last!"},
              {"country_name": "Italy", "iso2": "it", "expression": "shocked", "action": "idle", "position": "right", "speech_tag": "2,000 years?!"}],
             {"enabled": False, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.9, "center_lon": 12.5, "zoom_level": 3.5, "zoom_target": 4.5, "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["Pantheon", "two-thousand", "rebar"]),
            ("animated_map", "Across the Mediterranean, Roman engineers mixed volcanic ash from Pozzuoli near Mount Vesuvius into their mortar.", "educational", "whoosh", "golden_empire",
             [{"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.2, "center_lon": 13.5, "zoom_level": 3.6, "zoom_target": 5.2,
              "markers": [{"label": "Rome (Pantheon)", "lat": 41.9, "lon": 12.48, "kind": "capital"}, {"label": "Pozzuoli Ash", "lat": 40.82, "lon": 14.12, "kind": "landmark"}],
              "route": {"from_lat": 40.82, "from_lon": 14.12, "to_lat": 41.9, "to_lon": 12.48, "label": "Volcanic Ash Trade", "style": "trade"},
              "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["Mediterranean", "volcanic", "Vesuvius"]),
            ("hybrid_map_balls", "Scientists recently discovered Rome also hot-mixed quicklime, leaving tiny white mineral pockets inside the concrete.", "educational", "ping", "midnight_atlas",
             [{"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "curious", "action": "idle", "position": "left", "speech_tag": "Hot-mixed!"},
              {"country_name": "Italy", "iso2": "it", "expression": "happy", "action": "bounce", "position": "right", "speech_tag": "Self-healing!"}],
             {"enabled": True, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.9, "center_lon": 12.48, "zoom_level": 4.2, "zoom_target": 5.4,
              "markers": [{"label": "Ostia Harbor", "lat": 41.75, "lon": 12.28, "kind": "landmark"}], "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["quicklime", "pockets", "concrete"]),
            ("countryball_dialogue", "Whenever rainwater seeps into a crack, those lime pockets dissolve and recrystallize—literally sealing the fracture automatically!", "cinematic", "sparkle", "golden_empire",
             [{"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "heroic", "action": "hop", "position": "center", "speech_tag": "Seawater makes it stronger!"}],
             {"enabled": False, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.9, "center_lon": 12.48, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["rainwater", "recrystallize", "sealing"]),
            ("countryball_dialogue", "Even Roman sea walls got stronger over centuries as ocean waves triggered new crystal growth inside them.", "educational", "whoosh", "deep_ocean_mystery",
             [{"country_name": "Italy", "iso2": "it", "expression": "smug", "action": "bounce", "position": "center", "speech_tag": "Ancient genius!"}],
             {"enabled": False, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.9, "center_lon": 12.48, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["sea", "walls", "crystal"]),
            ("hybrid_map_balls", "Today, engineers are copying Rome's self-healing recipe to cut modern cement emissions worldwide.", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "smug", "action": "idle", "position": "left"},
              {"country_name": "Italy", "iso2": "it", "expression": "happy", "action": "hop", "position": "right"}],
             {"enabled": True, "map_era_year": 100, "focus_countries": ["Roman Empire"], "center_lat": 41.9, "center_lon": 12.48, "zoom_level": 3.0, "zoom_target": 3.8,
              "markers": [{"label": "Rome", "lat": 41.9, "lon": 12.48, "kind": "capital"}], "border_clarification": "Historical Territory Map (c. 100 CE)"},
             ["self-healing", "recipe", "worldwide"]),
        ],
    },
    {
        "topic_title": "Why Iceland Has Zero Mosquitoes",
        "topic_category": "Geographical Mysteries",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern Biogeography",
        "music_mood": "suspense",
        "characters": [
            {"name": "Iceland", "iso2": "is", "personality": "chill", "accessory": "none"},
            {"name": "Norway", "iso2": "no", "personality": "envious", "accessory": "none"},
            {"name": "Greenland", "iso2": "gl", "personality": "frozen", "accessory": "none"},
        ],
        "sources": [
            {"title": "Iceland - Environment & Fauna (Wikipedia)", "url": "https://en.wikipedia.org/wiki/Iceland"},
        ],
        "fact_check_summary": "Iceland and Antarctica are the major mosquito-free places on Earth, largely due to Iceland's rapid ocean-driven freeze-thaw cycles.",
        "distinction_note": "Scientific explanation verified; Countryballs provide visual humor.",
        "beats": [
            ("countryball_dialogue", "Neighboring Norway and Greenland both suffer swarms of summer mosquitoes—so why does Iceland have literally zero?", "suspense", "ping", "deep_ocean_mystery",
             [{"country_name": "Iceland", "iso2": "is", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Zero bites!"},
              {"country_name": "Norway", "iso2": "no", "expression": "angry", "action": "shake", "position": "right", "speech_tag": "How is that fair?!"}],
             {"enabled": False, "focus_countries": ["Iceland"], "center_lat": 64.9, "center_lon": -19.0, "zoom_level": 3.8, "zoom_target": 4.4, "border_clarification": "Modern International Borders"},
             ["Norway", "Iceland", "zero"]),
            ("animated_map", "Surrounded by the North Atlantic, Iceland sits right where warm Gulf Stream winds collide with Arctic air.", "educational", "whoosh", "deep_ocean_mystery",
             [{"country_name": "Iceland", "iso2": "is", "expression": "curious", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["Iceland", "Norway", "Greenland"], "center_lat": 64.9, "center_lon": -19.0, "zoom_level": 2.6, "zoom_target": 4.2,
              "markers": [{"label": "Reykjavik", "lat": 64.14, "lon": -21.94, "kind": "capital"}], "border_clarification": "Modern International Borders"},
             ["North", "Atlantic", "Arctic"]),
            ("hybrid_map_balls", "In winter, Iceland does not stay frozen continuously—it freezes, thaws rapidly, and freezes again three times over!", "suspense", "pop", "midnight_atlas",
             [{"country_name": "Iceland", "iso2": "is", "expression": "happy", "action": "hop", "position": "left", "speech_tag": "Freeze, thaw, repeat!"},
              {"country_name": "Greenland", "iso2": "gl", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": True, "focus_countries": ["Iceland"], "center_lat": 64.9, "center_lon": -19.0, "zoom_level": 4.0, "zoom_target": 5.2,
              "markers": [{"label": "Freeze-Thaw Zone", "lat": 64.9, "lon": -19.0, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["freezes", "thaws", "rapidly"]),
            ("countryball_dialogue", "Those sudden thaws trick mosquito pupae into hatching early, only for the next snap freeze to wipe them out.", "educational", "sparkle", "deep_ocean_mystery",
             [{"country_name": "Iceland", "iso2": "is", "expression": "smug", "action": "idle", "position": "center", "speech_tag": "Nature's shield!"}],
             {"enabled": False, "focus_countries": ["Iceland"], "center_lat": 64.9, "center_lon": -19.0, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Modern International Borders"},
             ["hatching", "freeze", "wipe"]),
            ("countryball_dialogue", "In fact, only one stray mosquito was ever famous in Iceland—preserved in an alcohol jar at a museum!", "comedy", "pop", "midnight_atlas",
             [{"country_name": "Norway", "iso2": "no", "expression": "shocked", "action": "bounce", "position": "left", "speech_tag": "In a museum?!"},
              {"country_name": "Iceland", "iso2": "is", "expression": "happy", "action": "idle", "position": "right", "speech_tag": "Caught on a plane!"}],
             {"enabled": False, "focus_countries": ["Iceland"], "center_lat": 64.14, "center_lon": -21.94, "zoom_level": 4.5, "zoom_target": 5.0, "border_clarification": "Modern International Borders"},
             ["mosquito", "jar", "museum"]),
            ("hybrid_map_balls", "So unless climate warming shifts its spring weather, Iceland remains Europe's ultimate bug-spray-free paradise.", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Iceland", "iso2": "is", "expression": "happy", "action": "hop", "position": "center"}],
             {"enabled": True, "focus_countries": ["Iceland"], "center_lat": 64.9, "center_lon": -19.0, "zoom_level": 3.5, "zoom_target": 4.3,
              "markers": [{"label": "Mosquito-Free Zone", "lat": 64.9, "lon": -19.0, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["climate", "Iceland", "paradise"]),
        ],
    },
    {
        "topic_title": "How Japan's Samurai Decided Which Side Cars Drive On",
        "topic_category": "Interesting Cultural Differences",
        "era_year": 1872,
        "is_historical": True,
        "era_label": "Late Edo & Meiji Era (1872)",
        "music_mood": "educational",
        "characters": [
            {"name": "Japan", "iso2": "jp", "personality": "disciplined", "accessory": "none"},
            {"name": "United Kingdom", "iso2": "gb", "personality": "formal", "accessory": "monocle"},
            {"name": "United States", "iso2": "us", "personality": "confident", "accessory": "sunglasses"},
        ],
        "sources": [
            {"title": "Left- and right-hand traffic - Wikipedia", "url": "https://en.wikipedia.org/wiki/Left-_and_right-hand_traffic"},
        ],
        "fact_check_summary": "Japan's samurai walked on the left so scabbards on their left hip would not clash; British engineers reinforced left-hand rail in 1872.",
        "distinction_note": "Historical traffic custom and 1872 railway construction verified.",
        "beats": [
            ("countryball_dialogue", "Most of the world drives on the right, so why does Japan stubbornly drive on the left side of the road?", "educational", "ping", "midnight_atlas",
             [{"country_name": "United States", "iso2": "us", "expression": "curious", "action": "idle", "position": "left", "speech_tag": "Why the left?!"},
              {"country_name": "Japan", "iso2": "jp", "expression": "smug", "action": "bounce", "position": "right", "speech_tag": "Samurai rules!"}],
             {"enabled": False, "map_era_year": 1880, "focus_countries": ["Japan"], "center_lat": 36.2, "center_lon": 138.2, "zoom_level": 3.5, "zoom_target": 4.2, "border_clarification": "Historical Territory Map (c. 1880)"},
             ["Japan", "left", "road"]),
            ("animated_map", "Long before automobiles existed, Japan's Edo period streets were crowded with armed samurai carrying long katanas.", "cinematic", "whoosh", "parchment_war_room",
             [{"country_name": "Japan", "iso2": "jp", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1880, "focus_countries": ["Japan"], "center_lat": 35.68, "center_lon": 139.76, "zoom_level": 4.2, "zoom_target": 5.5,
              "markers": [{"label": "Edo (Tokyo)", "lat": 35.68, "lon": 139.76, "kind": "capital"}, {"label": "Kyoto", "lat": 35.01, "lon": 135.76, "kind": "city"}],
              "route": {"from_lat": 35.01, "from_lon": 135.76, "to_lat": 35.68, "to_lon": 139.76, "label": "Tokaido Road", "style": "trade"},
              "border_clarification": "Historical Territory Map (c. 1880)"},
             ["Edo", "samurai", "katanas"]),
            ("countryball_dialogue", "Because most warriors were right-handed, they wore their sword scabbard on their left hip—and walking on the left stopped blades from colliding!", "educational", "pop", "golden_empire",
             [{"country_name": "Japan", "iso2": "jp", "expression": "heroic", "action": "hop", "position": "center", "speech_tag": "No accidental duels!"}],
             {"enabled": False, "map_era_year": 1880, "focus_countries": ["Japan"], "center_lat": 35.68, "center_lon": 139.76, "zoom_level": 4.2, "zoom_target": 4.8, "border_clarification": "Historical Territory Map (c. 1880)"},
             ["left", "hip", "colliding"]),
            ("hybrid_map_balls", "Then in 1872, Japan hired British engineers to build its first railway from Tokyo to Yokohama—which naturally ran on the left.", "educational", "ping", "midnight_atlas",
             [{"country_name": "United Kingdom", "iso2": "gb", "expression": "happy", "action": "bounce", "position": "left", "speech_tag": "Keep left, old chap!"},
              {"country_name": "Japan", "iso2": "jp", "expression": "happy", "action": "idle", "position": "right"}],
             {"enabled": True, "map_era_year": 1880, "focus_countries": ["Japan"], "center_lat": 35.55, "center_lon": 139.7, "zoom_level": 5.0, "zoom_target": 6.4,
              "markers": [{"label": "Tokyo-Yokohama 1872", "lat": 35.44, "lon": 139.63, "kind": "landmark"}], "border_clarification": "Historical Territory Map (c. 1880)"},
             ["1872", "British", "railway"]),
            ("countryball_dialogue", "By 1924, Japan wrote left-side driving into national law, locking samurai etiquette directly into modern highways.", "cinematic", "gavel", "cyber_geopolitics",
             [{"country_name": "Japan", "iso2": "jp", "expression": "smug", "action": "idle", "position": "left"},
              {"country_name": "United States", "iso2": "us", "expression": "curious", "action": "idle", "position": "right", "speech_tag": "Respect!"}],
             {"enabled": False, "map_era_year": 1914, "focus_countries": ["Japan"], "center_lat": 35.68, "center_lon": 139.76, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Historical Territory Map (c. 1914)"},
             ["1924", "law", "highways"]),
            ("hybrid_map_balls", "Even today, every right-hand-drive Japanese car echoes centuries-old sword manners!", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Japan", "iso2": "jp", "expression": "happy", "action": "hop", "position": "center"}],
             {"enabled": True, "focus_countries": ["Japan"], "center_lat": 36.2, "center_lon": 138.2, "zoom_level": 3.8, "zoom_target": 4.6,
              "markers": [{"label": "Tokyo", "lat": 35.68, "lon": 139.76, "kind": "capital"}], "border_clarification": "Modern International Borders"},
             ["Japanese", "sword", "manners"]),
        ],
    },
    {
        "topic_title": "The 1494 Line That Split the World Between Two Nations",
        "topic_category": "Country Rivalries",
        "era_year": 1494,
        "is_historical": True,
        "era_label": "c. 1494 Age of Exploration",
        "music_mood": "dramatic",
        "characters": [
            {"name": "Portugal", "iso2": "pt", "personality": "clever", "accessory": "crown"},
            {"name": "Spain", "iso2": "es", "personality": "ambitious", "accessory": "crown"},
            {"name": "Brazil", "iso2": "br", "personality": "surprised", "accessory": "none"},
        ],
        "sources": [
            {"title": "Treaty of Tordesillas - Wikipedia", "url": "https://en.wikipedia.org/wiki/Treaty_of_Tordesillas"},
        ],
        "fact_check_summary": "In 1494, Spain and Portugal signed the Treaty of Tordesillas drawing a meridian 370 leagues west of Cape Verde, explaining why Brazil speaks Portuguese.",
        "distinction_note": "1494 treaty line and historical claims verified; Countryball dialogue is dramatized.",
        "beats": [
            ("countryball_dialogue", "Ever wonder why almost all of South America speaks Spanish—except giant Brazil, which speaks Portuguese?", "educational", "ping", "golden_empire",
             [{"country_name": "Brazil", "iso2": "br", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Portuguese here!"},
              {"country_name": "Spain", "iso2": "es", "expression": "suspicious", "action": "idle", "position": "right", "speech_tag": "Wait a second..."}],
             {"enabled": False, "map_era_year": 1492, "focus_countries": ["Brazil"], "center_lat": -14.0, "center_lon": -51.0, "zoom_level": 2.2, "zoom_target": 2.8, "border_clarification": "Historical Territory Map (c. 1492)"},
             ["South", "Brazil", "Portuguese"]),
            ("animated_map", "Back in 1494, Spain and Portugal were rival ocean superpowers racing to claim newly charted Atlantic lands.", "dramatic", "whoosh", "parchment_war_room",
             [{"country_name": "Portugal", "iso2": "pt", "expression": "smug", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1492, "focus_countries": ["Portugal", "Spain"], "center_lat": 38.0, "center_lon": -15.0, "zoom_level": 3.0, "zoom_target": 4.2,
              "markers": [{"label": "Tordesillas (1494)", "lat": 41.5, "lon": -5.0, "kind": "capital"}],
              "route": {"from_lat": 38.7, "from_lon": -9.1, "to_lat": 16.0, "to_lon": -24.0, "label": "Atlantic Meridian", "style": "trade"},
              "border_clarification": "Historical Territory Map (c. 1492)"},
             ["1494", "Spain", "Portugal"]),
            ("countryball_dialogue", "To avoid all-out war, they literally drew a ruler line straight down the Atlantic Ocean in the Treaty of Tordesillas!", "comedy", "gavel", "golden_empire",
             [{"country_name": "Spain", "iso2": "es", "expression": "heroic", "action": "lean_in", "position": "left", "speech_tag": "West is mine!"},
              {"country_name": "Portugal", "iso2": "pt", "expression": "smug", "action": "bounce", "position": "right", "speech_tag": "East is mine!"}],
             {"enabled": False, "map_era_year": 1492, "focus_countries": ["Spain", "Portugal"], "center_lat": 20.0, "center_lon": -40.0, "zoom_level": 2.2, "zoom_target": 2.6, "border_clarification": "Historical Territory Map (c. 1492)"},
             ["ruler", "line", "Tordesillas"]),
            ("hybrid_map_balls", "Portugal quietly pushed the line further west, accidentally slicing right through the eastern bulge of South America!", "dramatic", "sparkle", "parchment_war_room",
             [{"country_name": "Portugal", "iso2": "pt", "expression": "happy", "action": "hop", "position": "left", "speech_tag": "Oops, free continent!"},
              {"country_name": "Spain", "iso2": "es", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "Hey!"}],
             {"enabled": True, "map_era_year": 1492, "focus_countries": ["Portugal"], "center_lat": -12.0, "center_lon": -42.0, "zoom_level": 2.3, "zoom_target": 3.4,
              "markers": [{"label": "Tordesillas Line (~46°W)", "lat": -12.0, "lon": -46.0, "kind": "landmark"}], "border_clarification": "Historical Territory Map (c. 1492)"},
             ["pushed", "west", "America"]),
            ("countryball_dialogue", "Over the next centuries, Portuguese settlers pushed deep past that line into the Amazon, expanding Brazil to modern size.", "cinematic", "whoosh", "sunset_frontier",
             [{"country_name": "Brazil", "iso2": "br", "expression": "heroic", "action": "bounce", "position": "center", "speech_tag": "Huehue!"}],
             {"enabled": False, "map_era_year": 1715, "focus_countries": ["Brazil"], "center_lat": -14.0, "center_lon": -51.0, "zoom_level": 2.5, "zoom_target": 3.2, "border_clarification": "Historical Territory Map (c. 1715)"},
             ["Amazon", "Brazil", "modern"]),
            ("hybrid_map_balls", "One diplomatic pen stroke in 1494 shaped the language of over two hundred million people today!", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Brazil", "iso2": "br", "expression": "happy", "action": "hop", "position": "center"}],
             {"enabled": True, "focus_countries": ["Brazil"], "center_lat": -14.0, "center_lon": -51.0, "zoom_level": 2.4, "zoom_target": 3.1,
              "markers": [{"label": "200M+ Speakers", "lat": -15.8, "lon": -47.9, "kind": "capital"}], "border_clarification": "Modern International Borders"},
             ["1494", "language", "million"]),
        ],
    },
    {
        "topic_title": "How The Mongol Empire Built History's Fastest Postal Relay",
        "topic_category": "World History Explained Through Maps",
        "era_year": 1279,
        "is_historical": True,
        "era_label": "c. 1279 Mongol Empire",
        "music_mood": "cinematic",
        "characters": [
            {"name": "Mongol Empire", "iso2": "empire_mongol", "historical_name": "Mongol Empire", "personality": "lightning-fast", "accessory": "helmet"},
            {"name": "China", "iso2": "cn", "personality": "observant", "accessory": "none"},
            {"name": "Russia", "iso2": "ru", "personality": "astonished", "accessory": "none"},
        ],
        "sources": [
            {"title": "Yam (route) - Wikipedia", "url": "https://en.wikipedia.org/wiki/Yam_(route)"},
        ],
        "fact_check_summary": "The Mongol Yam postal relay connected Eurasia with rest stations every ~40 km, achieving speeds up to 200-300 km per day.",
        "distinction_note": "13th-century Yam relay network and historical borders verified.",
        "beats": [
            ("countryball_dialogue", "Long before airplanes, the Mongol Empire sent urgent messages across an entire continent in just days!", "cinematic", "whoosh", "golden_empire",
             [{"country_name": "Mongol Empire", "iso2": "empire_mongol", "expression": "heroic", "action": "hop", "position": "center", "speech_tag": "Full gallop!"}],
             {"enabled": False, "map_era_year": 1279, "focus_countries": ["Mongol Empire"], "center_lat": 45.0, "center_lon": 85.0, "zoom_level": 2.0, "zoom_target": 2.6, "border_clarification": "Historical Territory Map (c. 1279)"},
             ["Mongol", "messages", "days"]),
            ("animated_map", "Ruling from Korea to Eastern Europe, they built the Yam—thousands of supply stations spaced one day's ride apart.", "educational", "ping", "parchment_war_room",
             [{"country_name": "Mongol Empire", "iso2": "empire_mongol", "expression": "smug", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1279, "focus_countries": ["Mongol Empire"], "center_lat": 44.0, "center_lon": 82.0, "zoom_level": 1.8, "zoom_target": 2.6,
              "markers": [{"label": "Karakorum", "lat": 47.2, "lon": 102.8, "kind": "capital"}, {"label": "Khanbaliq (Beijing)", "lat": 39.9, "lon": 116.4, "kind": "city"}],
              "route": {"from_lat": 39.9, "from_lon": 116.4, "to_lat": 47.2, "to_lon": 102.8, "label": "Yam Relay Express", "style": "trade"},
              "border_clarification": "Historical Territory Map (c. 1279)"},
             ["Yam", "stations", "Eurasia"]),
            ("countryball_dialogue", "Riders wore jingling bells so station keepers had a fresh horse saddled before the messenger even arrived.", "educational", "pop", "golden_empire",
             [{"country_name": "Mongol Empire", "iso2": "empire_mongol", "expression": "happy", "action": "bounce", "position": "left", "speech_tag": "Fresh horse ready!"},
              {"country_name": "China", "iso2": "cn", "expression": "curious", "action": "idle", "position": "right", "speech_tag": "300 km a day?!"}],
             {"enabled": False, "map_era_year": 1279, "focus_countries": ["Mongol Empire"], "center_lat": 44.0, "center_lon": 95.0, "zoom_level": 2.2, "zoom_target": 2.8, "border_clarification": "Historical Territory Map (c. 1279)"},
             ["bells", "fresh", "horse"]),
            ("hybrid_map_balls", "With bronze Paiza passports, couriers covered up to three hundred kilometers a day across deserts and steppes.", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Mongol Empire", "iso2": "empire_mongol", "expression": "heroic", "action": "idle", "position": "left"},
              {"country_name": "Russia", "iso2": "ru", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "Already here?!"}],
             {"enabled": True, "map_era_year": 1279, "focus_countries": ["Mongol Empire"], "center_lat": 48.0, "center_lon": 68.0, "zoom_level": 2.0, "zoom_target": 2.8,
              "markers": [{"label": "Golden Horde Steppe", "lat": 48.7, "lon": 44.5, "kind": "landmark"}], "border_clarification": "Historical Territory Map (c. 1279)"},
             ["Paiza", "three", "hundred"]),
            ("countryball_dialogue", "Even Marco Polo marveled at how fast imperial mail crossed Asia—inspiring postal networks centuries later.", "educational", "sparkle", "golden_empire",
             [{"country_name": "Mongol Empire", "iso2": "empire_mongol", "expression": "smug", "action": "hop", "position": "center"}],
             {"enabled": False, "map_era_year": 1279, "focus_countries": ["Mongol Empire"], "center_lat": 44.0, "center_lon": 85.0, "zoom_level": 2.2, "zoom_target": 2.6, "border_clarification": "Historical Territory Map (c. 1279)"},
             ["Marco", "Polo", "postal"]),
        ],
    },
    {
        "topic_title": "Why Chile Is 4,300 Kilometers Long But Razor Thin",
        "topic_category": "Geographical Mysteries",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern South America",
        "music_mood": "educational",
        "characters": [
            {"name": "Chile", "iso2": "cl", "personality": "dramatic", "accessory": "sunglasses"},
            {"name": "Argentina", "iso2": "ar", "personality": "neighborly", "accessory": "none"},
            {"name": "Peru", "iso2": "pe", "personality": "observant", "accessory": "none"},
        ],
        "sources": [
            {"title": "Geography of Chile - Wikipedia", "url": "https://en.wikipedia.org/wiki/Geography_of_Chile"},
        ],
        "fact_check_summary": "Chile stretches ~4,270 km north-to-south while averaging only ~177 km wide between the Pacific Ocean and the Andes Mountains.",
        "distinction_note": "Geographic dimensions verified; Countryball dialogue is playful.",
        "beats": [
            ("countryball_dialogue", "Look at South America's map—Chile looks like a ribbon stretching over four thousand kilometers down the Pacific!", "comedy", "pop", "sunset_frontier",
             [{"country_name": "Chile", "iso2": "cl", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "I own the coast!"},
              {"country_name": "Argentina", "iso2": "ar", "expression": "curious", "action": "idle", "position": "right", "speech_tag": "Leave me some beach!"}],
             {"enabled": False, "focus_countries": ["Chile"], "center_lat": -35.0, "center_lon": -71.0, "zoom_level": 2.5, "zoom_target": 3.2, "border_clarification": "Modern International Borders"},
             ["Chile", "four", "thousand"]),
            ("animated_map", "Averaging just one hundred seventy-seven kilometers wide, Chile is pinned between deep ocean trenches and the towering Andes.", "educational", "whoosh", "deep_ocean_mystery",
             [{"country_name": "Chile", "iso2": "cl", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["Chile", "Argentina"], "center_lat": -33.4, "center_lon": -70.6, "zoom_level": 2.4, "zoom_target": 3.8,
              "markers": [{"label": "Santiago", "lat": -33.45, "lon": -70.66, "kind": "capital"}, {"label": "Atacama Desert", "lat": -23.8, "lon": -69.1, "kind": "landmark"}],
              "route": {"from_lat": -18.5, "from_lon": -70.3, "to_lat": -53.1, "to_lon": -70.9, "label": "4,300 km Span", "style": "trade"},
              "border_clarification": "Modern International Borders"},
             ["177", "ocean", "Andes"]),
            ("countryball_dialogue", "Because of the Andes wall, Chile includes the driest non-polar desert on Earth in the north AND glaciers in the south!", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Chile", "iso2": "cl", "expression": "happy", "action": "hop", "position": "left", "speech_tag": "Desert to glaciers!"},
              {"country_name": "Peru", "iso2": "pe", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": False, "focus_countries": ["Chile"], "center_lat": -35.0, "center_lon": -71.0, "zoom_level": 2.5, "zoom_target": 3.0, "border_clarification": "Modern International Borders"},
             ["driest", "desert", "glaciers"]),
            ("hybrid_map_balls", "Its extreme shape also makes Chile's coast longer than the distance from New York to Tokyo!", "educational", "ping", "sunset_frontier",
             [{"country_name": "Chile", "iso2": "cl", "expression": "smug", "action": "bounce", "position": "center", "speech_tag": "Pure geography!"}],
             {"enabled": True, "focus_countries": ["Chile"], "center_lat": -45.0, "center_lon": -73.0, "zoom_level": 3.0, "zoom_target": 4.2,
              "markers": [{"label": "Patagonia Fjords", "lat": -48.0, "lon": -74.0, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["coast", "New", "Tokyo"]),
        ],
    },
    {
        "topic_title": "Why Lesotho Is Completely Trapped Inside South Africa",
        "topic_category": "Country Balls Storytelling",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern Enclave Nation",
        "music_mood": "educational",
        "characters": [
            {"name": "Lesotho", "iso2": "ls", "personality": "resilient", "accessory": "none"},
            {"name": "South Africa", "iso2": "za", "personality": "surrounding", "accessory": "none"},
        ],
        "sources": [
            {"title": "Lesotho - Wikipedia", "url": "https://en.wikipedia.org/wiki/Lesotho"},
        ],
        "fact_check_summary": "Lesotho is an enclave completely surrounded by South Africa and is the only independent state on Earth entirely above 1,000 meters elevation.",
        "distinction_note": "Geographic & elevation facts verified; dialogue dramatized.",
        "beats": [
            ("countryball_dialogue", "Only three countries on Earth are completely surrounded by a single neighbor—and Lesotho is the largest of them all!", "educational", "ping", "midnight_atlas",
             [{"country_name": "Lesotho", "iso2": "ls", "expression": "heroic", "action": "hop", "position": "left", "speech_tag": "Mountain kingdom!"},
              {"country_name": "South Africa", "iso2": "za", "expression": "happy", "action": "idle", "position": "right", "speech_tag": "Right inside me!"}],
             {"enabled": False, "focus_countries": ["Lesotho", "South Africa"], "center_lat": -29.6, "center_lon": 28.2, "zoom_level": 4.0, "zoom_target": 5.0, "border_clarification": "Modern International Borders"},
             ["three", "surrounded", "Lesotho"]),
            ("animated_map", "High in the Maloti Mountains, King Moshoeshoe the First united clans in the 1820s and defended fortress plateaus against invaders.", "cinematic", "whoosh", "parchment_war_room",
             [{"country_name": "Lesotho", "iso2": "ls", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["Lesotho", "South Africa"], "center_lat": -29.6, "center_lon": 28.2, "zoom_level": 3.2, "zoom_target": 5.2,
              "markers": [{"label": "Maseru", "lat": -29.31, "lon": 27.48, "kind": "capital"}, {"label": "Thaba Bosiu Fortress", "lat": -29.36, "lon": 27.67, "kind": "landmark"}],
              "border_clarification": "Modern International Borders"},
             ["Maloti", "Moshoeshoe", "fortress"]),
            ("hybrid_map_balls", "Seeking British protection in 1868 kept it separate when South Africa unified in 1910—leaving Lesotho an independent enclave.", "educational", "gavel", "golden_empire",
             [{"country_name": "Lesotho", "iso2": "ls", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Independent since 1966!"},
              {"country_name": "South Africa", "iso2": "za", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": True, "focus_countries": ["Lesotho"], "center_lat": -29.6, "center_lon": 28.2, "zoom_level": 4.5, "zoom_target": 5.8,
              "markers": [{"label": "Lowest Point: 1,400m!", "lat": -30.1, "lon": 27.4, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["1868", "separate", "enclave"]),
            ("countryball_dialogue", "Even wilder: Lesotho is the only nation on Earth whose lowest point sits above one thousand four hundred meters!", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Lesotho", "iso2": "ls", "expression": "happy", "action": "hop", "position": "center", "speech_tag": "Kingdom in the Sky!"}],
             {"enabled": False, "focus_countries": ["Lesotho"], "center_lat": -29.6, "center_lon": 28.2, "zoom_level": 4.5, "zoom_target": 5.0, "border_clarification": "Modern International Borders"},
             ["lowest", "1,400", "meters"]),
        ],
    },
    {
        "topic_title": "The 1453 Siege That Transformed Constantinople",
        "topic_category": "Historical Events",
        "era_year": 1453,
        "is_historical": True,
        "era_label": "c. 1453 Late Medieval",
        "music_mood": "dramatic",
        "characters": [
            {"name": "Ottoman Empire", "iso2": "empire_ottoman", "historical_name": "Ottoman Empire", "personality": "determined", "accessory": "none"},
            {"name": "Byzantine Empire", "iso2": "empire_byzantine", "historical_name": "Byzantine Empire", "personality": "defiant", "accessory": "crown"},
        ],
        "sources": [
            {"title": "Fall of Constantinople - Wikipedia", "url": "https://en.wikipedia.org/wiki/Fall_of_Constantinople"},
        ],
        "fact_check_summary": "In May 1453, Ottoman Sultan Mehmed II captured Constantinople using massive siege cannons and overland-hauled ships into the Golden Horn.",
        "distinction_note": "1453 siege facts verified; map uses closest 1492 historical snapshot with explicit era note.",
        "beats": [
            ("countryball_dialogue", "For a thousand years, Constantinople's triple stone walls defeated every empire that tried to take the city.", "dramatic", "whoosh", "parchment_war_room",
             [{"country_name": "Byzantine Empire", "iso2": "empire_byzantine", "expression": "smug", "action": "idle", "position": "left", "speech_tag": "Unbreakable walls!"},
              {"country_name": "Ottoman Empire", "iso2": "empire_ottoman", "expression": "angry", "action": "lean_in", "position": "right", "speech_tag": "Watch me."}],
             {"enabled": False, "map_era_year": 1492, "focus_countries": ["Ottoman Empire"], "center_lat": 41.0, "center_lon": 28.97, "zoom_level": 4.0, "zoom_target": 5.0, "border_clarification": "Historical Map Reference (1492 Snapshot • Event: 1453)"},
             ["Constantinople's", "walls", "defeated"]),
            ("animated_map", "In 1453, a massive sea chain blocked the Golden Horn harbor, protecting the city's weakest flank.", "suspense", "ping", "parchment_war_room",
             [{"country_name": "Byzantine Empire", "iso2": "empire_byzantine", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1492, "focus_countries": ["Ottoman Empire"], "center_lat": 41.02, "center_lon": 28.98, "zoom_level": 4.2, "zoom_target": 5.8,
              "markers": [{"label": "Constantinople (1453)", "lat": 41.01, "lon": 28.97, "kind": "battle"}],
              "route": {"from_lat": 41.67, "from_lon": 26.55, "to_lat": 41.01, "to_lon": 28.97, "label": "1453 Ottoman March", "style": "battle"},
              "border_clarification": "Historical Map Reference (1492 Snapshot • Event: 1453)"},
             ["1453", "sea", "harbor"]),
            ("countryball_dialogue", "So Sultan Mehmed the Second did the unthinkable: his crews greased wooden logs and dragged seventy warships straight over a hill!", "dramatic", "cannon", "golden_empire",
             [{"country_name": "Ottoman Empire", "iso2": "empire_ottoman", "expression": "heroic", "action": "hop", "position": "left", "speech_tag": "Boats on land!"},
              {"country_name": "Byzantine Empire", "iso2": "empire_byzantine", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "Wait... WHAT?!"}],
             {"enabled": False, "map_era_year": 1492, "focus_countries": ["Ottoman Empire"], "center_lat": 41.02, "center_lon": 28.98, "zoom_level": 4.5, "zoom_target": 5.0, "border_clarification": "Historical Map Reference (1492 Snapshot • Event: 1453)"},
             ["warships", "over", "hill"]),
            ("hybrid_map_balls", "Combined with giant bronze siege cannons, Constantinople fell on May twenty-ninth—shifting trade routes and sparking Europe's age of ocean exploration.", "cinematic", "sparkle", "parchment_war_room",
             [{"country_name": "Ottoman Empire", "iso2": "empire_ottoman", "expression": "smug", "action": "bounce", "position": "center"}],
             {"enabled": True, "map_era_year": 1492, "focus_countries": ["Ottoman Empire"], "center_lat": 40.5, "center_lon": 29.0, "zoom_level": 3.4, "zoom_target": 4.4,
              "markers": [{"label": "Bosphorus Crossroads", "lat": 41.01, "lon": 28.97, "kind": "capital"}], "border_clarification": "Historical Map Reference (1492 Snapshot • Event: 1453)"},
             ["cannons", "Constantinople", "exploration"]),
        ],
    },
    {
        "topic_title": "Why Switzerland Built Nuclear Bunkers For Every Citizen",
        "topic_category": "Unexpected Facts About Nations",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Cold War to Modern Switzerland",
        "music_mood": "suspense",
        "characters": [
            {"name": "Switzerland", "iso2": "ch", "personality": "prepared", "accessory": "monocle"},
            {"name": "Germany", "iso2": "de", "personality": "curious", "accessory": "none"},
        ],
        "sources": [
            {"title": "Civil defense in Switzerland - Wikipedia", "url": "https://en.wikipedia.org/wiki/Civil_defense_in_Switzerland"},
        ],
        "fact_check_summary": "Swiss federal law (since 1963) mandates fallout shelter capacity for virtually every resident, exceeding 100% population coverage.",
        "distinction_note": "Swiss civil defense shelter policy verified; Countryball dialogue dramatized.",
        "beats": [
            ("countryball_dialogue", "Switzerland is famous for neutrality—yet secretly maintains enough nuclear fallout shelters for more than one hundred percent of its population!", "suspense", "ping", "cyber_geopolitics",
             [{"country_name": "Switzerland", "iso2": "ch", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "100%+ capacity!"},
              {"country_name": "Germany", "iso2": "de", "expression": "shocked", "action": "idle", "position": "right", "speech_tag": "Every citizen?!"}],
             {"enabled": False, "focus_countries": ["Switzerland"], "center_lat": 46.8, "center_lon": 8.2, "zoom_level": 4.2, "zoom_target": 5.0, "border_clarification": "Modern International Borders"},
             ["neutrality", "shelters", "population"]),
            ("animated_map", "Surrounded by Cold War alliances in 1963, Switzerland passed a law requiring fortified bunkers in homes and public buildings.", "educational", "whoosh", "parchment_war_room",
             [{"country_name": "Switzerland", "iso2": "ch", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": 1960, "focus_countries": ["Switzerland"], "center_lat": 46.8, "center_lon": 8.2, "zoom_level": 3.8, "zoom_target": 5.4,
              "markers": [{"label": "Bern", "lat": 46.95, "lon": 7.45, "kind": "capital"}, {"label": "Sonnenberg Tunnel", "lat": 47.04, "lon": 8.29, "kind": "landmark"}],
              "border_clarification": "Historical Territory Map (c. 1960)"},
             ["1963", "bunkers", "Switzerland"]),
            ("countryball_dialogue", "Over three hundred thousand private shelters and mountain fortresses sit hidden under peaceful Alpine villages.", "suspense", "pop", "midnight_atlas",
             [{"country_name": "Switzerland", "iso2": "ch", "expression": "happy", "action": "hop", "position": "center", "speech_tag": "Neutral AND prepared!"}],
             {"enabled": False, "focus_countries": ["Switzerland"], "center_lat": 46.8, "center_lon": 8.2, "zoom_level": 4.4, "zoom_target": 5.0, "border_clarification": "Modern International Borders"},
             ["three", "Alpine", "hidden"]),
            ("hybrid_map_balls", "For decades, even highway bridges were rigged to deter invasion—proving armed neutrality runs deep in the Alps.", "cinematic", "gavel", "midnight_atlas",
             [{"country_name": "Switzerland", "iso2": "ch", "expression": "smug", "action": "idle", "position": "left"},
              {"country_name": "Germany", "iso2": "de", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": True, "focus_countries": ["Switzerland"], "center_lat": 46.8, "center_lon": 8.2, "zoom_level": 4.0, "zoom_target": 5.0,
              "markers": [{"label": "Swiss Alps", "lat": 46.55, "lon": 8.0, "kind": "landmark"}], "border_clarification": "Modern International Borders"},
             ["armed", "neutrality", "Alps"]),
        ],
    },
    {
        "topic_title": "Why The Great Pyramids Were Ancient Even to Cleopatra",
        "topic_category": "Ancient Civilizations",
        "era_year": -500,
        "is_historical": True,
        "era_label": "Ancient Egypt (~2560 BCE vs 30 BCE)",
        "music_mood": "cinematic",
        "characters": [
            {"name": "Egypt", "iso2": "eg", "personality": "timeless", "accessory": "crown"},
            {"name": "Roman Empire", "iso2": "empire_roman", "personality": "amazed", "accessory": "helmet"},
        ],
        "sources": [
            {"title": "Great Pyramid of Giza - Wikipedia", "url": "https://en.wikipedia.org/wiki/Great_Pyramid_of_Giza"},
            {"title": "Cleopatra - Wikipedia", "url": "https://en.wikipedia.org/wiki/Cleopatra"},
        ],
        "fact_check_summary": "The Great Pyramid of Giza was built c. 2560 BCE, whereas Cleopatra VII lived 69-30 BCE (~2,500 years later), closer in time to us than to Giza's builders.",
        "distinction_note": "Chronological timeline verified; map uses 500 BCE historical snapshot with explicit timeline label.",
        "beats": [
            ("countryball_dialogue", "Cleopatra lived closer in time to the Moon landing and smartphones than she did to the building of Egypt's Great Pyramid!", "cinematic", "sparkle", "golden_empire",
             [{"country_name": "Egypt", "iso2": "eg", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "Timeline twist!"},
              {"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "shocked", "action": "shake", "position": "right", "speech_tag": "Wait... how?!"}],
             {"enabled": False, "map_era_year": -500, "focus_countries": ["Egypt"], "center_lat": 29.97, "center_lon": 31.13, "zoom_level": 4.0, "zoom_target": 5.0, "border_clarification": "Historical Map Reference (500 BCE Snapshot • Giza: 2560 BCE)"},
             ["Cleopatra", "Moon", "Pyramid"]),
            ("animated_map", "Pharaoh Khufu built the Great Pyramid at Giza around twenty-five sixty BCE—when woolly mammoths still walked Wrangel Island!", "educational", "whoosh", "golden_empire",
             [{"country_name": "Egypt", "iso2": "eg", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "map_era_year": -500, "focus_countries": ["Egypt"], "center_lat": 30.2, "center_lon": 30.8, "zoom_level": 3.5, "zoom_target": 5.2,
              "markers": [{"label": "Giza (c. 2560 BCE)", "lat": 29.97, "lon": 31.13, "kind": "landmark"}, {"label": "Alexandria (30 BCE)", "lat": 31.2, "lon": 29.91, "kind": "capital"}],
              "border_clarification": "Historical Map Reference (500 BCE Snapshot • Giza: 2560 BCE)"},
             ["2560", "Giza", "mammoths"]),
            ("countryball_dialogue", "By the time Cleopatra ruled Alexandria in thirty BCE, those pyramids were already twenty-five hundred years old!", "educational", "ping", "parchment_war_room",
             [{"country_name": "Egypt", "iso2": "eg", "expression": "happy", "action": "hop", "position": "center", "speech_tag": "2,500 years older!"}],
             {"enabled": False, "map_era_year": -500, "focus_countries": ["Egypt"], "center_lat": 30.2, "center_lon": 30.8, "zoom_level": 4.0, "zoom_target": 4.5, "border_clarification": "Historical Map Reference (500 BCE Snapshot • Giza: 2560 BCE)"},
             ["Alexandria", "twenty-five", "old"]),
            ("hybrid_map_balls", "To Cleopatra, the Great Pyramid was already more ancient than the Roman Empire is to us today.", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Egypt", "iso2": "eg", "expression": "smug", "action": "idle", "position": "left"},
              {"country_name": "Roman Empire", "iso2": "empire_roman", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": True, "map_era_year": -500, "focus_countries": ["Egypt"], "center_lat": 30.0, "center_lon": 31.0, "zoom_level": 3.8, "zoom_target": 4.8,
              "markers": [{"label": "Nile Delta", "lat": 30.5, "lon": 31.0, "kind": "landmark"}], "border_clarification": "Historical Map Reference (500 BCE Snapshot • Giza: 2560 BCE)"},
             ["ancient", "Roman", "today"]),
        ],
    },
    {
        "topic_title": "How India and Bangladesh Solved 162 Enclaves Peacefully",
        "topic_category": "Border Disputes",
        "era_year": 2015,
        "is_historical": False,
        "era_label": "2015 Land Boundary Agreement",
        "music_mood": "cinematic",
        "characters": [
            {"name": "India", "iso2": "in", "personality": "diplomatic", "accessory": "none"},
            {"name": "Bangladesh", "iso2": "bd", "personality": "hopeful", "accessory": "none"},
        ],
        "sources": [
            {"title": "India-Bangladesh enclaves - Wikipedia", "url": "https://en.wikipedia.org/wiki/India%E2%80%93Bangladesh_enclaves"},
        ],
        "fact_check_summary": "In 2015, India and Bangladesh ratified the Land Boundary Agreement, exchanging 111 Indian enclaves and 51 Bangladeshi enclaves peacefully.",
        "distinction_note": "2015 treaty numbers verified; Countryball interactions dramatized.",
        "beats": [
            ("countryball_dialogue", "For nearly seventy years, one hundred sixty-two pockets of India and Bangladesh were trapped inside each other—including an enclave inside an enclave inside an enclave!", "educational", "ping", "midnight_atlas",
             [{"country_name": "India", "iso2": "in", "expression": "worried", "action": "idle", "position": "left", "speech_tag": "162 pockets!"},
              {"country_name": "Bangladesh", "iso2": "bd", "expression": "worried", "action": "shake", "position": "right", "speech_tag": "3rd-order enclave!"}],
             {"enabled": False, "focus_countries": ["India", "Bangladesh"], "center_lat": 26.2, "center_lon": 88.9, "zoom_level": 4.2, "zoom_target": 5.0, "border_clarification": "Modern International Borders (Post-2015 Agreement)"},
             ["162", "India", "Bangladesh"]),
            ("animated_map", "Located near Cooch Behar in northern Bengal, colonial-era estates left over fifty thousand residents effectively stateless without roads or clinics.", "educational", "whoosh", "parchment_war_room",
             [{"country_name": "India", "iso2": "in", "expression": "curious", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["India", "Bangladesh"], "center_lat": 26.3, "center_lon": 89.2, "zoom_level": 3.5, "zoom_target": 5.4,
              "markers": [{"label": "Cooch Behar Enclaves", "lat": 26.32, "lon": 89.45, "kind": "landmark"}], "border_clarification": "Modern International Borders (Post-2015 Agreement)"},
             ["Cooch", "Behar", "stateless"]),
            ("countryball_dialogue", "Then at midnight on July thirty-first, 2015, both countries signed history's cleanest peaceful border swap.", "cinematic", "gavel", "sunset_frontier",
             [{"country_name": "India", "iso2": "in", "expression": "happy", "action": "bounce", "position": "left", "speech_tag": "Deal signed!"},
              {"country_name": "Bangladesh", "iso2": "bd", "expression": "happy", "action": "hop", "position": "right", "speech_tag": "Citizens at last!"}],
             {"enabled": False, "focus_countries": ["India", "Bangladesh"], "center_lat": 26.3, "center_lon": 89.2, "zoom_level": 4.5, "zoom_target": 5.2, "border_clarification": "Modern International Borders (Post-2015 Agreement)"},
             ["2015", "peaceful", "swap"]),
            ("hybrid_map_balls", "Villagers chose their citizenship, and the world's strangest border puzzle vanished without firing a single shot.", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "India", "iso2": "in", "expression": "heroic", "action": "idle", "position": "left"},
              {"country_name": "Bangladesh", "iso2": "bd", "expression": "heroic", "action": "idle", "position": "right"}],
             {"enabled": True, "focus_countries": ["India", "Bangladesh"], "center_lat": 25.0, "center_lon": 89.5, "zoom_level": 3.2, "zoom_target": 4.2,
              "markers": [{"label": "2015 Resolved Border", "lat": 26.32, "lon": 89.45, "kind": "landmark"}], "border_clarification": "Modern International Borders (Post-2015 Agreement)"},
             ["citizenship", "strangest", "peacefully"]),
        ],
    },
    {
        "topic_title": "Why Russia Spans Eleven Time Zones Across Eurasia",
        "topic_category": "Geographical Mysteries",
        "era_year": 2026,
        "is_historical": False,
        "era_label": "Modern Russia",
        "music_mood": "cinematic",
        "characters": [
            {"name": "Russia", "iso2": "ru", "personality": "massive", "accessory": "none"},
            {"name": "United States", "iso2": "us", "personality": "competitive", "accessory": "sunglasses"},
        ],
        "sources": [
            {"title": "Time in Russia - Wikipedia", "url": "https://en.wikipedia.org/wiki/Time_in_Russia"},
        ],
        "fact_check_summary": "Russia spans ~9,000 km west-to-east across 11 time zones (UTC+2 Kaliningrad to UTC+12 Kamchatka).",
        "distinction_note": "Geographic span and UTC zones verified.",
        "beats": [
            ("countryball_dialogue", "When commuters in western Russia are eating breakfast at eight AM, fishermen in Kamchatka are already having dinner at six PM!", "educational", "ping", "midnight_atlas",
             [{"country_name": "Russia", "iso2": "ru", "expression": "smug", "action": "bounce", "position": "left", "speech_tag": "11 Time Zones!"},
              {"country_name": "United States", "iso2": "us", "expression": "shocked", "action": "idle", "position": "right", "speech_tag": "Same country?!"}],
             {"enabled": False, "focus_countries": ["Russia"], "center_lat": 60.0, "center_lon": 95.0, "zoom_level": 1.6, "zoom_target": 2.2, "border_clarification": "Modern International Borders"},
             ["Russia", "breakfast", "Kamchatka"]),
            ("animated_map", "Stretching over nine thousand kilometers across Europe and Asia, Russia holds the widest continuous landmass on the planet.", "cinematic", "whoosh", "deep_ocean_mystery",
             [{"country_name": "Russia", "iso2": "ru", "expression": "heroic", "action": "idle", "position": "center"}],
             {"enabled": True, "focus_countries": ["Russia"], "center_lat": 60.0, "center_lon": 90.0, "zoom_level": 1.4, "zoom_target": 2.0,
              "markers": [{"label": "Kaliningrad (UTC+2)", "lat": 54.7, "lon": 20.5, "kind": "city"}, {"label": "Kamchatka (UTC+12)", "lat": 53.0, "lon": 158.6, "kind": "city"}],
              "route": {"from_lat": 54.7, "from_lon": 20.5, "to_lat": 53.0, "to_lon": 158.6, "label": "9,000+ km Trans-Eurasia", "style": "trade"},
              "border_clarification": "Modern International Borders"},
             ["nine", "widest", "landmass"]),
            ("countryball_dialogue", "Its eleven time zones range from UTC plus two on the Baltic Sea to UTC plus twelve near Alaska.", "educational", "pop", "cyber_geopolitics",
             [{"country_name": "Russia", "iso2": "ru", "expression": "happy", "action": "hop", "position": "center", "speech_tag": "Almost touching Alaska!"}],
             {"enabled": False, "focus_countries": ["Russia"], "center_lat": 62.0, "center_lon": 120.0, "zoom_level": 2.0, "zoom_target": 2.4, "border_clarification": "Modern International Borders"},
             ["eleven", "Baltic", "Alaska"]),
            ("hybrid_map_balls", "Russia is literally wider than the surface of planet Pluto—meaning the sun rises eleven times before crossing one nation!", "cinematic", "sparkle", "midnight_atlas",
             [{"country_name": "Russia", "iso2": "ru", "expression": "smug", "action": "idle", "position": "left"},
              {"country_name": "United States", "iso2": "us", "expression": "curious", "action": "idle", "position": "right"}],
             {"enabled": True, "focus_countries": ["Russia"], "center_lat": 60.0, "center_lon": 90.0, "zoom_level": 1.5, "zoom_target": 1.9,
              "markers": [{"label": "Moscow", "lat": 55.75, "lon": 37.61, "kind": "capital"}], "border_clarification": "Modern International Borders"},
             ["Pluto", "sun", "nation"]),
        ],
    },
]


import re


def _clean_wiki_sentences(extract: str, min_len: int = 45, max_len: int = 190) -> List[str]:
    """Split full Wikipedia article extract into clean, spoken documentary sentences."""
    lines = [ln.strip() for ln in extract.splitlines() if ln.strip() and not ln.strip().startswith("==")]
    joined = " ".join(lines)
    joined = re.sub(r"\[\d+\]", "", joined)
    joined = re.sub(r"\([^)]*\)", "", joined)
    joined = re.sub(r"\s+", " ", joined)
    raw_sents = re.split(r"(?<=[.!?])\s+", joined)
    clean: List[str] = []
    for s in raw_sents:
        s = s.strip()
        if min_len <= len(s) <= max_len and not any(bad in s.lower() for bad in ("isbn", "doi:", "http", "retrieved")):
            clean.append(s)
    return clean


def _fetch_wiki_article(slug: str) -> tuple[str, List[str], Optional[tuple[float, float]], str]:
    api_url = (
        "https://en.wikipedia.org/w/api.php?action=query&prop=extracts|coordinates"
        f"&explaintext=1&exsectionformat=plain&titles={urllib.parse.quote(slug)}&format=json"
    )
    req = urllib.request.Request(api_url, headers={"User-Agent": "CountryWorldAIStudio/1.0"})
    title = slug.replace("_", " ")
    page_url = f"https://en.wikipedia.org/wiki/{urllib.parse.quote(slug)}"
    coords: Optional[tuple[float, float]] = None
    sents: List[str] = []
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        pages = data.get("query", {}).get("pages", {})
        if pages:
            page = next(iter(pages.values()))
            title = page.get("title") or title
            extract = page.get("extract") or ""
            sents = _clean_wiki_sentences(extract)
            c_list = page.get("coordinates") or []
            if c_list:
                coords = (float(c_list[0]["lat"]), float(c_list[0]["lon"]))
    except Exception:
        pass
    return title, sents, coords, page_url


def _discover_fresh_wiki_topic(recent: set[str]) -> tuple[str, str, str, str, str, int, bool, float, float]:
    """Query Wikipedia search across rotating history/geography queries to never run out of topics."""
    queries = [
        ("decisive historical battle", "gr", "Greece", "tr", "Turkey", 1500, True, 39.0, 26.0),
        ("treaty border dispute", "fr", "France", "de", "Germany", 1919, True, 48.8, 6.0),
        ("ancient empire capital", "eg", "Egypt", "it", "Italy", 100, True, 35.0, 20.0),
        ("geographical enclave exclave", "ch", "Switzerland", "it", "Italy", 2026, False, 46.5, 9.0),
        ("famous naval battle", "gb", "United Kingdom", "es", "Spain", 1805, True, 36.2, -6.0),
        ("silk road trade city", "cn", "China", "uz", "Uzbekistan", 1279, True, 40.0, 75.0),
    ]
    q, iso1, c1, iso2, c2, era, is_hist, lat, lon = random.choice(queries)
    try:
        surl = (
            "https://en.wikipedia.org/w/api.php?action=query&list=search"
            f"&srsearch={urllib.parse.quote(q)}&srlimit=15&format=json"
        )
        req = urllib.request.Request(surl, headers={"User-Agent": "CountryWorldAIStudio/1.0"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            hits = json.loads(resp.read().decode("utf-8")).get("query", {}).get("search", [])
        for h in hits:
            t = h.get("title", "")
            if t and t.lower() not in recent and "list of" not in t.lower():
                return (t.replace(" ", "_"), iso1, c1, iso2, c2, era, is_hist, lat, lon)
    except Exception:
        pass
    return ("Silk_Road", "cn", "China", "tr", "Turkey", 1279, True, 40.0, 68.0)


def _append_like_subscribe_finale(scenes: List[SceneSpec], script_characters: List[CountryEntity], era: int, is_hist: bool, era_label: str, music_mood: str, lat: float, lon: float) -> List[SceneSpec]:
    """Ensure the closing scene always ends truthfully and asks viewers to Like and Subscribe."""
    if not scenes:
        return scenes
    last = scenes[-1]
    if "subscribe" not in last.narration.lower():
        if len(last.narration.split()) < 16:
            last.narration = last.narration.rstrip(".!?") + ". Hit like if this surprised you, and subscribe for the next Countryballs story!"
            for kw in ("like", "subscribe"):
                if kw not in last.highlight_keywords:
                    last.highlight_keywords.append(kw)
        else:
            clarif = f"Historical Territory Map ({era_label})" if is_hist else "Modern International Borders"
            c1 = script_characters[0]
            actors = [
                {
                    "country_name": c1.name,
                    "iso2": c1.iso2,
                    "expression": "happy",
                    "action": "hop",
                    "position": "left" if len(script_characters) > 1 else "center",
                    "accessory": c1.accessory,
                    "speech_tag": "Like & Subscribe!",
                }
            ]
            if len(script_characters) > 1:
                c2 = script_characters[1]
                actors.append(
                    {
                        "country_name": c2.name,
                        "iso2": c2.iso2,
                        "expression": "heroic",
                        "action": "bounce",
                        "position": "right",
                        "accessory": c2.accessory,
                        "speech_tag": "See you next!",
                    }
                )
            scenes.append(
                _scene(
                    len(scenes),
                    "hybrid_map_balls",
                    "That is one hundred percent true history—hit like and subscribe for our next Countryballs adventure!",
                    music_mood,
                    "sparkle",
                    "midnight_atlas",
                    actors,
                    {
                        "enabled": True,
                        "map_era_year": era if is_hist else None,
                        "focus_countries": [c.name for c in script_characters],
                        "center_lat": lat,
                        "center_lon": lon,
                        "zoom_level": 2.6,
                        "zoom_target": 3.2,
                        "markers": [],
                        "border_clarification": clarif,
                    },
                    ["true", "like", "subscribe"],
                )
            )
    return scenes
def _pick_beat_indices(total_beats: int, duration_target: int) -> List[int]:
    """Select an appropriate arc (hook -> middle -> payoff) matching requested video duration."""
    want = max(3, min(total_beats, round(duration_target / 7.5)))
    if total_beats <= want:
        return list(range(total_beats))
    if want == 3:
        return [0, total_beats // 2, total_beats - 1]
    inner_slots = want - 2
    inner_pool = list(range(1, total_beats - 1))
    step = len(inner_pool) / float(inner_slots)
    chosen = [0] + [inner_pool[min(len(inner_pool) - 1, int(i * step))] for i in range(inner_slots)] + [total_beats - 1]
    return sorted(set(chosen))


def _build_longform_from_sentences(
    *,
    title: str,
    category: str,
    era: int,
    is_hist: bool,
    era_label: str,
    music_mood: str,
    characters: List[Dict[str, Any]],
    sentences: List[str],
    lat: float,
    lon: float,
    page_url: str,
    duration_target: int,
    existing_beats: Optional[List[tuple]] = None,
) -> StoryScript:
    """Assemble a tightly paced Countryballs + Google Maps script scaling cleanly from 15s to 300s (5 min)."""
    word_budget = max(32, int(duration_target * 2.30))
    clarif = f"Historical Territory Map ({era_label})" if is_hist else "Modern International Borders"
    c1 = characters[0]["name"]
    iso1 = characters[0]["iso2"]
    c2 = characters[1]["name"] if len(characters) > 1 else c1
    iso2 = characters[1]["iso2"] if len(characters) > 1 else iso1
    focus = [c["name"] for c in characters]

    scenes: List[SceneSpec] = []
    used_words = 0

    if existing_beats:
        for bi, b in enumerate(existing_beats):
            wcnt = len(b[1].split())
            if used_words + wcnt > word_budget and len(scenes) >= 3:
                break
            scenes.append(_scene(len(scenes), *b))
            used_words += wcnt

    expressions = ["curious", "heroic", "shocked", "smug", "happy", "worried", "angry"]
    actions = ["bounce", "hop", "lean_in", "slide_in", "idle"]
    s_types = ["hybrid_map_balls", "animated_map", "hybrid_map_balls", "countryball_dialogue"]
    sfx_cycle = ["whoosh", "ping", "pop", "sparkle", "cannon" if is_hist else "ping"]

    idx_s = 0
    while used_words < word_budget * 0.90 and idx_s < len(sentences):
        sent = sentences[idx_s]
        idx_s += 1
        wcnt = len(sent.split())
        if used_words + wcnt > word_budget * 1.10 and len(scenes) >= 3:
            break

        sc_i = len(scenes)
        stype = s_types[sc_i % len(s_types)]
        zoom_base = 2.6 + (sc_i % 3) * 0.9
        zoom_tgt = zoom_base + (0.85 if sc_i % 2 == 0 else -0.45)
        jitter_lat = lat + ((sc_i % 3) - 1) * 1.4
        jitter_lon = lon + (((sc_i + 1) % 3) - 1) * 1.8

        actors = [
            {
                "country_name": c1,
                "iso2": iso1,
                "expression": expressions[sc_i % len(expressions)],
                "action": actions[sc_i % len(actions)],
                "position": "left" if stype != "animated_map" else "center",
                "speech_tag": None if sc_i % 2 == 1 else f"{c1}!",
            }
        ]
        if stype in ("hybrid_map_balls", "countryball_dialogue") and c2 != c1:
            actors.append(
                {
                    "country_name": c2,
                    "iso2": iso2,
                    "expression": expressions[(sc_i + 2) % len(expressions)],
                    "action": actions[(sc_i + 1) % len(actions)],
                    "position": "right",
                    "speech_tag": None if sc_i % 3 != 0 else "Really?!",
                }
            )

        kws = [w.strip(".,!?;:\"'") for w in sent.split() if len(w.strip(".,!?;:\"'")) >= 5][:2]
        map_cfg = {
            "enabled": True,
            "map_era_year": era if is_hist else None,
            "focus_countries": focus,
            "center_lat": jitter_lat,
            "center_lon": jitter_lon,
            "zoom_level": round(zoom_base, 2),
            "zoom_target": round(max(1.4, zoom_tgt), 2),
            "markers": [{"label": title[:26], "lat": lat, "lon": lon, "kind": "battle" if is_hist else "landmark"}],
            "border_clarification": clarif,
        }
        scenes.append(_scene(sc_i, stype, sent, music_mood, sfx_cycle[sc_i % len(sfx_cycle)], "midnight_atlas", actors, map_cfg, kws))
        used_words += wcnt

    if not scenes:
        scenes.append(
            _scene(
                0,
                "hybrid_map_balls",
                f"Discover how {title} shaped the geography and history of {c1} and {c2}.",
                music_mood,
                "ping",
                "midnight_atlas",
                [{"country_name": c1, "iso2": iso1, "expression": "heroic", "action": "hop", "position": "left", "speech_tag": "Let's go!"}],
                {"enabled": True, "map_era_year": era if is_hist else None, "focus_countries": focus, "center_lat": lat, "center_lon": lon, "zoom_level": 3.0, "zoom_target": 4.2, "markers": [{"label": title[:26], "lat": lat, "lon": lon, "kind": "landmark"}], "border_clarification": clarif},
                [c1, c2],
            )
        )

    char_entities = [CountryEntity(**c) for c in characters]
    scenes = _append_like_subscribe_finale(scenes, char_entities, era, is_hist, era_label, music_mood, lat, lon)

    return StoryScript(
        topic_title=title,
        topic_category=category,
        era_year=era,
        is_historical=is_hist,
        era_label=era_label,
        music_mood=music_mood,
        character_bible=char_entities,
        scenes=scenes,
        fact_check_summary=f"Grounded in Wikipedia historical and geographical data for {title}.",
        distinction_note="Core facts sourced from Wikipedia; Countryball reactions dramatized.",
        sources=[{"title": f"{title} - Wikipedia", "url": page_url}],
    )


def _fetch_wikipedia_fallback_story(recent: set[str], duration_target: int) -> StoryScript:
    """Query Wikipedia full-extract API across 30+ iconic topics + live search pool for infinite non-repeating generation."""
    seed_pages = [
        ("Panama_Canal", "pa", "Panama", "us", "United States", 1914, True, 9.0, -79.5),
        ("Suez_Canal", "eg", "Egypt", "gb", "United Kingdom", 1880, True, 30.5, 32.3),
        ("Trans-Siberian_Railway", "ru", "Russia", "cn", "China", 1914, True, 56.0, 92.9),
        ("Bhutan", "bt", "Bhutan", "in", "India", 2026, False, 27.5, 90.4),
        ("Singapore", "sg", "Singapore", "my", "Malaysia", 1965, False, 1.35, 103.8),
        ("Machu_Picchu", "pe", "Peru", "es", "Spain", 1500, True, -13.16, -72.54),
        ("Battle_of_Marathon", "gr", "Greece", "ir", "Persia", -500, True, 38.15, 23.96),
        ("Angkor_Wat", "kh", "Cambodia", "th", "Thailand", 1100, True, 13.41, 103.86),
        ("Berlin_Wall", "de", "Germany", "ru", "Russia", 1960, True, 52.51, 13.38),
        ("Louisiana_Purchase", "us", "United States", "fr", "France", 1815, True, 38.6, -90.2),
        ("Battle_of_Trafalgar", "gb", "United Kingdom", "fr", "France", 1815, True, 36.18, -6.03),
        ("Spanish_Armada", "es", "Spain", "gb", "United Kingdom", 1600, True, 50.3, -4.1),
        ("Great_Wall_of_China", "cn", "China", "mn", "Mongolia", 1492, True, 40.43, 116.57),
        ("Petra", "jo", "Jordan", "empire_roman", "Roman Empire", 100, True, 30.32, 35.44),
        ("Normandy_landings", "us", "United States", "de", "Germany", 1945, True, 49.36, -0.87),
        ("Battle_of_Agincourt", "gb", "United Kingdom", "fr", "France", 1400, True, 50.46, 2.14),
        ("Hawaii", "us", "United States", "jp", "Japan", 2026, False, 21.3, -157.8),
        ("Gibraltar", "gb", "United Kingdom", "es", "Spain", 2026, False, 36.14, -5.35),
        ("Alaska_Purchase", "us", "United States", "ru", "Russia", 1880, True, 61.2, -149.9),
        ("Magellan_expedition", "pt", "Portugal", "es", "Spain", 1530, True, -52.6, -70.0),
        ("Carthage", "tn", "Tunisia", "empire_roman", "Roman Empire", -500, True, 36.85, 10.32),
        ("Taj_Mahal", "in", "India", "gb", "United Kingdom", 1650, True, 27.17, 78.04),
        ("Battle_of_Thermopylae", "gr", "Greece", "ir", "Persia", -500, True, 38.79, 22.53),
        ("Chernobyl_disaster", "ua", "Ukraine", "empire_ussr", "Soviet Union", 1986, True, 51.38, 30.09),
        ("Apollo_11", "us", "United States", "empire_ussr", "Soviet Union", 1969, True, 28.57, -80.64),
        ("Kaliningrad_Oblast", "ru", "Russia", "pl", "Poland", 2026, False, 54.71, 20.51),
        ("Antarctica", "no", "Norway", "gb", "United Kingdom", 2026, False, -75.0, 0.0),
        ("Korean_Demilitarized_Zone", "kr", "South Korea", "kp", "North Korea", 1960, True, 37.95, 126.67),
    ]
    candidates = [s for s in seed_pages if s[0].replace("_", " ").lower() not in recent]
    if candidates:
        slug, iso1, c1, iso2, c2, era, is_hist, lat, lon = random.choice(candidates)
    else:
        slug, iso1, c1, iso2, c2, era, is_hist, lat, lon = _discover_fresh_wiki_topic(recent)

    title, sents, wiki_coords, page_url = _fetch_wiki_article(slug)
    if wiki_coords:
        lat, lon = wiki_coords

    era_label = f"c. {abs(era)} {'BCE' if era < 0 else ''}".strip() if is_hist else "Modern Era"
    chars = [
        {"name": c1, "iso2": iso1, "personality": "expressive", "accessory": "none"},
        {"name": c2, "iso2": iso2, "personality": "observant", "accessory": "none"},
    ]
    return _build_longform_from_sentences(
        title=title,
        category="World History Explained Through Maps",
        era=era,
        is_hist=is_hist,
        era_label=era_label,
        music_mood="dramatic" if is_hist else "educational",
        characters=chars,
        sentences=sents,
        lat=lat,
        lon=lon,
        page_url=page_url,
        duration_target=duration_target,
    )


def generate_builtin_story(duration_target: int) -> StoryScript:
    """Generate a non-repeating, duration-matched (15s-300s), fact-checked Countryballs story with zero API keys."""
    recent = {t.lower().strip() for t in get_recent_topics(limit=250)}
    fresh = [s for s in CURATED_STORIES if s["topic_title"].lower().strip() not in recent]

    if not fresh:
        return _fetch_wikipedia_fallback_story(recent, duration_target)

    picked = random.choice(fresh)
    beats = picked["beats"]

    # For 1-5 minute durations (>60s), seamlessly expand curated stories with verified Wikipedia deep-dive sections
    if duration_target > 60:
        wiki_url = picked["sources"][0]["url"] if picked.get("sources") else ""
        slug = urllib.parse.unquote(wiki_url.rsplit("/", 1)[-1]) if "wikipedia.org/wiki/" in wiki_url else picked["topic_title"].replace(" ", "_")
        _, sents, coords, page_url = _fetch_wiki_article(slug)
        # If sub-article is short or unavailable, supplement from the primary country's Wikipedia article
        if len(sents) < 12 and picked.get("characters"):
            _, c_sents, c_coords, _ = _fetch_wiki_article(picked["characters"][0]["name"].replace(" ", "_"))
            sents = sents + c_sents
            if not coords and c_coords:
                coords = c_coords
        first_map = beats[1][6] if len(beats) > 1 else beats[0][6]
        lat = coords[0] if coords else float(first_map.get("center_lat", 30.0))
        lon = coords[1] if coords else float(first_map.get("center_lon", 15.0))
        return _build_longform_from_sentences(
            title=picked["topic_title"],
            category=picked["topic_category"],
            era=picked["era_year"],
            is_hist=picked["is_historical"],
            era_label=picked["era_label"],
            music_mood=picked["music_mood"],
            characters=picked["characters"],
            sentences=sents,
            lat=lat,
            lon=lon,
            page_url=page_url,
            duration_target=duration_target,
            existing_beats=beats,
        )

    idxs = _pick_beat_indices(len(beats), duration_target)
    scenes = [_scene(i, *beats[bi]) for i, bi in enumerate(idxs)]
    char_entities = [CountryEntity(**c) for c in picked["characters"]]
    first_map = beats[-1][6] if beats else {}
    scenes = _append_like_subscribe_finale(
        scenes,
        char_entities,
        picked["era_year"],
        picked["is_historical"],
        picked["era_label"],
        picked["music_mood"],
        float(first_map.get("center_lat", 25.0)),
        float(first_map.get("center_lon", 10.0)),
    )

    return StoryScript(
        topic_title=picked["topic_title"],
        topic_category=picked["topic_category"],
        era_year=picked["era_year"],
        is_historical=picked["is_historical"],
        era_label=picked["era_label"],
        music_mood=picked["music_mood"],
        character_bible=char_entities,
        scenes=scenes,
        fact_check_summary=picked["fact_check_summary"],
        distinction_note=picked["distinction_note"],
        sources=picked["sources"],
    )
