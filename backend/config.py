"""Server configuration, secure key vault, and capability diagnostics."""

from __future__ import annotations

import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

import imageio_ffmpeg
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
BACKEND_DIR = BASE_DIR / "backend"
ASSETS_DIR = BACKEND_DIR / "assets"
GEO_DIR = ASSETS_DIR / "geo"
HISTORICAL_GEO_DIR = GEO_DIR / "historical"
FLAGS_DIR = ASSETS_DIR / "flags"
IS_VERCEL = bool(os.getenv("VERCEL"))
IS_RENDER = bool(os.getenv("RENDER"))
IS_PUBLIC_DEPLOYMENT = os.getenv("PUBLIC_DEPLOYMENT", "").strip().lower() == "true"
RENDER_PROXY_TOKEN = os.getenv("RENDER_PROXY_TOKEN", "")
PUBLIC_GENERATION_LIMITS = {
    "resolutions": ["720p", "1080p"],
    "fps": [24, 30],
    "max_duration_sec": 60,
    "jobs_per_ip_per_24h": 3,
    "jobs_total_per_24h": 5,
    "max_queued_or_running": 2,
}
DATA_DIR = Path("/tmp/country-world") if IS_VERCEL else BASE_DIR / "data"
PROJECTS_DIR = DATA_DIR / "projects"
SECRETS_FILE = DATA_DIR / "secrets.json"
YOUTUBE_TOKEN_FILE = DATA_DIR / "youtube_token.json"
YOUTUBE_CLIENT_SECRETS_DEFAULT = DATA_DIR / "youtube_client_secrets.json"
FRONTEND_DIR = BASE_DIR / "frontend"
VERCEL_RENDER_UNAVAILABLE_MESSAGE = (
    "Video rendering is disabled on this Vercel UI deployment. "
    "Use a persistent backend with a render worker to generate videos."
)

# Load .env once on import
load_dotenv(BASE_DIR / ".env")

for _d in (DATA_DIR, PROJECTS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


RESOLUTION_MAP: Dict[str, tuple[int, int]] = {
    "720p": (720, 1280),
    "1080p": (1080, 1920),
    "1440p": (1440, 2560),
    "4K": (2160, 3840),
}

ALLOWED_FPS: List[int] = [24, 30, 60, 90, 120]
MIN_DURATION_SEC: int = 15
MAX_DURATION_SEC: int = 300
ALLOWED_DURATIONS: List[int] = [15, 30, 45, 60, 120, 180, 300]

SUPPORTED_DUB_LANGUAGES: Dict[str, Dict[str, str]] = {
    "en": {"name": "English", "edge_voice": "en-US-AndrewMultilingualNeural", "bcp47": "en-US"},
    "ta": {"name": "Tamil", "edge_voice": "ta-IN-ValluvarNeural", "bcp47": "ta-IN"},
    "hi": {"name": "Hindi", "edge_voice": "hi-IN-MadhurNeural", "bcp47": "hi-IN"},
    "es": {"name": "Spanish", "edge_voice": "es-ES-AlvaroNeural", "bcp47": "es-ES"},
    "fr": {"name": "French", "edge_voice": "fr-FR-HenriNeural", "bcp47": "fr-FR"},
    "de": {"name": "German", "edge_voice": "de-DE-ConradNeural", "bcp47": "de-DE"},
    "ja": {"name": "Japanese", "edge_voice": "ja-JP-KeitaNeural", "bcp47": "ja-JP"},
    "ko": {"name": "Korean", "edge_voice": "ko-KR-InJoonNeural", "bcp47": "ko-KR"},
    "pt": {"name": "Portuguese", "edge_voice": "pt-BR-AntonioNeural", "bcp47": "pt-BR"},
}


def get_ffmpeg_path() -> str:
    """Return FFmpeg executable path (prefers imageio-ffmpeg bundled v7.1 binary)."""
    env_ffmpeg = os.getenv("FFMPEG_PATH")
    if env_ffmpeg and Path(env_ffmpeg).exists():
        return env_ffmpeg
    sys_ffmpeg = shutil.which("ffmpeg")
    if sys_ffmpeg:
        return sys_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _read_secrets() -> Dict[str, Any]:
    if not SECRETS_FILE.exists():
        return {}
    try:
        return json.loads(SECRETS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_secrets(data: Dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    SECRETS_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def get_gemini_api_key() -> Optional[str]:
    """Retrieve Gemini API key from environment or server-side secrets vault."""
    env_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if env_key and env_key.strip():
        return env_key.strip()
    secrets = _read_secrets()
    stored = secrets.get("gemini_api_key", "")
    return stored.strip() or None


def set_gemini_api_key(api_key: str) -> None:
    """Persist Gemini API key strictly on backend."""
    secrets = _read_secrets()
    secrets["gemini_api_key"] = api_key.strip()
    _write_secrets(secrets)


def clear_gemini_api_key() -> None:
    secrets = _read_secrets()
    secrets.pop("gemini_api_key", None)
    _write_secrets(secrets)


def mask_key(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    if len(value) <= 8:
        return "••••" + value[-2:]
    return "••••••••" + value[-4:]


def get_youtube_client_secrets_path() -> Path:
    env_path = os.getenv("YOUTUBE_CLIENT_SECRETS_FILE")
    if env_path:
        p = Path(env_path)
        if not p.is_absolute():
            p = BASE_DIR / p
        return p
    return YOUTUBE_CLIENT_SECRETS_DEFAULT


def get_youtube_redirect_uri() -> str:
    return os.getenv("YOUTUBE_REDIRECT_URI", "http://localhost:8000/api/youtube/oauth/callback")


def get_capabilities() -> Dict[str, Any]:
    """Honest runtime diagnostics of available engines, resolutions, FPS, and API integrations."""
    ffmpeg_exe = get_ffmpeg_path()
    gemini_key = get_gemini_api_key()
    yt_secrets = get_youtube_client_secrets_path()
    yt_token = YOUTUBE_TOKEN_FILE

    flags_count = len(list(FLAGS_DIR.glob("*.svg"))) if FLAGS_DIR.exists() else 0
    ne_exists = (GEO_DIR / "ne_50m_admin_0_countries.geojson").exists()
    hist_count = len(list(HISTORICAL_GEO_DIR.glob("*.geojson"))) if HISTORICAL_GEO_DIR.exists() else 0

    return {
        "generation_available": not IS_VERCEL,
        "generation_message": VERCEL_RENDER_UNAVAILABLE_MESSAGE if IS_VERCEL else None,
        "storage_persistent": not IS_VERCEL,
        "public_mode": IS_PUBLIC_DEPLOYMENT,
        "public_generation_limits": PUBLIC_GENERATION_LIMITS if IS_PUBLIC_DEPLOYMENT else None,
        "zero_key_ready": not IS_VERCEL,
        "story_engine": {
            "active": (
                "Unavailable on Vercel UI deployment"
                if IS_VERCEL
                else "Built-in engine with public limits"
                if IS_PUBLIC_DEPLOYMENT
                else "Gemini + Built-in Hybrid"
                if gemini_key
                else "Built-in Countryballs & Wikipedia History Engine"
            ),
            "requires_api_key": False,
            "available": not IS_VERCEL,
        },
        "gemini_configured": bool(gemini_key) and not IS_PUBLIC_DEPLOYMENT,
        "gemini_key_masked": mask_key(gemini_key) if not IS_PUBLIC_DEPLOYMENT else None,
        "ffmpeg_available": bool(ffmpeg_exe and Path(ffmpeg_exe).exists()),
        "ffmpeg_path": ffmpeg_exe,
        "native_resolutions": list(RESOLUTION_MAP.keys()),
        "native_fps": [24, 30, 60],
        "interpolated_fps": [90, 120],
        "geo_maps_ready": ne_exists,
        "historical_basemaps_count": hist_count,
        "flag_svgs_count": flags_count,
        "tts_engines": {
            "gemini_tts": {
                "model": "gemini-3.8-flash-tts",
                "requires": "Gemini API Key (paid or quota-enabled)",
                "available": bool(gemini_key) and not IS_VERCEL and not IS_PUBLIC_DEPLOYMENT,
            },
            "edge_neural_tts": {
                "model": "Microsoft Edge Neural Voices",
                "requires": "Internet connectivity",
                "available": not IS_VERCEL,
            },
        },
        "music_engines": {
            "lyria_4": {
                "model": "lyria-4",
                "requires": "Gemini Paid Tier API Key ($0.10/song)",
                "available": bool(gemini_key) and not IS_VERCEL and not IS_PUBLIC_DEPLOYMENT,
            },
            "procedural_studio_audio": {
                "model": "Original Multi-Track Synth & Foley Engine",
                "requires": "Local NumPy/SciPy (Zero external cost)",
                "available": not IS_VERCEL,
            },
        },
        "image_enhancement": {
            "nano_banana_3": {
                "model": "gemini-nano-banana-3",
                "requires": "Gemini Paid Tier API Key",
                "available": bool(gemini_key) and not IS_VERCEL and not IS_PUBLIC_DEPLOYMENT,
            }
        },
        "youtube": {
            "client_secrets_configured": yt_secrets.exists() and not IS_PUBLIC_DEPLOYMENT,
            "oauth_connected": yt_token.exists() and not IS_PUBLIC_DEPLOYMENT,
            "default_visibility": "private",
        },
    }
