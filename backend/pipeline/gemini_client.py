"""Resilient Gemini Interactions API client wrapper."""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional, Tuple

from google import genai
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from backend.config import get_gemini_api_key


class GeminiNotConfiguredError(RuntimeError):
    """Raised when Gemini API key is missing."""


class GeminiGenerationError(RuntimeError):
    """Raised when Gemini API fails after retries."""


def get_client(api_version: Optional[str] = None, timeout_ms: int = 120_000) -> genai.Client:
    api_key = get_gemini_api_key()
    if not api_key:
        raise GeminiNotConfiguredError(
            "Gemini API key is not configured. Open Settings and enter your GEMINI_API_KEY (or set it in .env)."
        )
    http_opts: Dict[str, Any] = {"timeout": timeout_ms}
    if api_version:
        http_opts["api_version"] = api_version
    return genai.Client(api_key=api_key, http_options=http_opts)


def _extract_json_block(text: str) -> Dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _extract_search_sources(interaction: Any) -> List[Dict[str, str]]:
    sources: List[Dict[str, str]] = []
    seen = set()
    for step in getattr(interaction, "steps", None) or []:
        stype = getattr(step, "type", "")
        if stype == "google_search_result":
            results = getattr(step, "result", None) or getattr(step, "results", None) or []
            if isinstance(results, list):
                for item in results:
                    url = getattr(item, "url", None) or (item.get("url") if isinstance(item, dict) else None)
                    title = getattr(item, "title", None) or (item.get("title") if isinstance(item, dict) else None)
                    if url and url not in seen:
                        seen.add(url)
                        sources.append({"title": title or url, "url": url})
        for c in getattr(step, "content", None) or []:
            for ann in getattr(c, "annotations", None) or []:
                url = getattr(ann, "url", None) or (ann.get("url") if isinstance(ann, dict) else None)
                title = getattr(ann, "title", None) or (ann.get("title") if isinstance(ann, dict) else None)
                if url and url not in seen:
                    seen.add(url)
                    sources.append({"title": title or url, "url": url})
    return sources


@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1.5, min=2, max=10),
    retry=retry_if_exception_type((TimeoutError, ConnectionError)),
    reraise=True,
)
def run_text_interaction(
    prompt: str,
    *,
    system_instruction: Optional[str] = None,
    model: str = "gemini-helium",
    use_google_search: bool = False,
    json_schema: Optional[Dict[str, Any]] = None,
    thinking_level: str = "medium",
) -> Tuple[str, List[Dict[str, str]]]:
    """Execute a Gemini Interactions API call and return (output_text, grounded_sources)."""
    client = get_client()
    kwargs: Dict[str, Any] = {
        "model": model,
        "input": prompt,
        "generation_config": {"thinking_level": thinking_level, "max_output_tokens": 16384},
    }
    if system_instruction:
        kwargs["system_instruction"] = system_instruction
    if use_google_search:
        kwargs["tools"] = [{"type": "google_search"}]
    if json_schema is not None:
        kwargs["response_mime_type"] = "application/json"
        kwargs["response_format"] = json_schema

    try:
        interaction = client.interactions.create(**kwargs)
    except Exception as exc:
        # If model unavailable on user's tier, try gemini-3.5-flash-lite once
        if model != "gemini-3.5-flash-lite" and ("not found" in str(exc).lower() or "404" in str(exc)):
            kwargs["model"] = "gemini-3.5-flash-lite"
            if thinking_level == "xhigh":
                kwargs["generation_config"]["thinking_level"] = "high"
            interaction = client.interactions.create(**kwargs)
        else:
            raise GeminiGenerationError(f"Gemini API error ({model}): {exc}") from exc

    text = getattr(interaction, "output_text", None) or ""
    if not text and getattr(interaction, "steps", None):
        parts: List[str] = []
        for step in interaction.steps:
            if getattr(step, "type", "") == "model_output":
                for c in getattr(step, "content", None) or []:
                    t = getattr(c, "text", None)
                    if t:
                        parts.append(t)
        text = "\n".join(parts)

    if not text.strip():
        raise GeminiGenerationError("Gemini returned an empty response.")

    sources = _extract_search_sources(interaction)
    return text.strip(), sources


def run_json_interaction(
    prompt: str,
    schema: Dict[str, Any],
    *,
    system_instruction: Optional[str] = None,
    model: str = "gemini-helium",
    thinking_level: str = "medium",
) -> Dict[str, Any]:
    """Run a structured JSON Gemini interaction and validate JSON output."""
    text, _ = run_text_interaction(
        prompt,
        system_instruction=system_instruction,
        model=model,
        json_schema=schema,
        thinking_level=thinking_level,
    )
    return _extract_json_block(text)
