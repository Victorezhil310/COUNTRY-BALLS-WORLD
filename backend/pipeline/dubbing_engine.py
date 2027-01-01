"""Multilingual translation and dubbing script generator (Gemini or key-free MyMemory fallback)."""

from __future__ import annotations

import json
from typing import List

from pydantic import BaseModel

from backend.config import SUPPORTED_DUB_LANGUAGES, get_gemini_api_key
from backend.pipeline.gemini_client import run_json_interaction
from backend.pipeline.story_engine import StoryScript


class TranslatedSceneText(BaseModel):
    scene_index: int
    narration: str
    highlight_keywords: List[str]


class TranslatedScript(BaseModel):
    language_code: str
    language_name: str
    title: str
    description: str
    scenes: List[TranslatedSceneText]


def _translate_free(text: str, target_bcp47: str) -> str:
    try:
        from deep_translator import MyMemoryTranslator

        return MyMemoryTranslator(source="en-US", target=target_bcp47).translate(text)
    except Exception:
        return text


def translate_script_for_dubbing(
    script: StoryScript,
    target_lang: str,
    title_en: str,
    description_en: str,
) -> TranslatedScript:
    """Translate verified narration and metadata into target language preserving historical accuracy."""
    lang_info = SUPPORTED_DUB_LANGUAGES.get(target_lang)
    if not lang_info:
        raise ValueError(f"Unsupported dubbing language: {target_lang}")

    if target_lang == "en":
        return TranslatedScript(
            language_code="en",
            language_name="English",
            title=title_en,
            description=description_en,
            scenes=[
                TranslatedSceneText(
                    scene_index=s.scene_index,
                    narration=s.narration,
                    highlight_keywords=s.highlight_keywords,
                )
                for s in script.scenes
            ],
        )

    if get_gemini_api_key():
        try:
            source_scenes = [
                {"scene_index": s.scene_index, "narration": s.narration}
                for s in script.scenes
            ]
            schema = TranslatedScript.model_json_schema()
            prompt = f"""Translate this historical Countryballs YouTube Shorts script into natural, engaging {lang_info['name']} ({target_lang}).

RULES:
- Maintain 100% of the historical accuracy, dates, numbers, and proper country names.
- Match the concise spoken timing of the English narration so it fits the exact same scene durations.
- Translate `title` and `description` naturally for YouTube viewers in {lang_info['name']}.
- Provide 1-3 `highlight_keywords` per scene in {lang_info['name']} that actually appear in that scene's translated `narration`.

SOURCE TITLE: {title_en}
SOURCE DESCRIPTION: {description_en}
SOURCE SCENES:
{json.dumps(source_scenes, indent=2)}
"""
            raw = run_json_interaction(
                prompt,
                schema,
                system_instruction="You are an expert multilingual documentary dubbing translator.",
                model="gemini-helium",
                thinking_level="low",
            )
            raw["language_code"] = target_lang
            raw["language_name"] = lang_info["name"]
            return TranslatedScript.model_validate(raw)
        except Exception:
            pass

    bcp = lang_info["bcp47"]
    translated_scenes = []
    for s in script.scenes:
        tr_nar = _translate_free(s.narration, bcp)
        kws = [w.strip(".,!?") for w in tr_nar.split() if len(w) > 3][:2]
        translated_scenes.append(
            TranslatedSceneText(
                scene_index=s.scene_index,
                narration=tr_nar,
                highlight_keywords=kws,
            )
        )
    return TranslatedScript(
        language_code=target_lang,
        language_name=lang_info["name"],
        title=_translate_free(title_en, bcp),
        description=_translate_free(description_en[:400], bcp),
        scenes=translated_scenes,
    )
