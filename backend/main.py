"""FastAPI Backend Server for the Country World AI YouTube Shorts Production Studio."""

from __future__ import annotations

import asyncio
import hmac
import json
import mimetypes
import os
import re

mimetypes.add_type("application/javascript", ".mjs")
import shutil
from threading import Lock
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, Query, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import desc

from backend.config import (
    ALLOWED_FPS,
    ASSETS_DIR,
    FRONTEND_DIR,
    MAX_DURATION_SEC,
    MIN_DURATION_SEC,
    IS_PUBLIC_DEPLOYMENT,
    IS_RENDER,
    PUBLIC_GENERATION_LIMITS,
    PROJECTS_DIR,
    RENDER_PROXY_TOKEN,
    RESOLUTION_MAP,
    SUPPORTED_DUB_LANGUAGES,
    IS_VERCEL,
    VERCEL_RENDER_UNAVAILABLE_MESSAGE,
    get_youtube_redirect_uri,
    clear_gemini_api_key,
    get_capabilities,
    get_youtube_client_secrets_path,
    set_gemini_api_key,
)
from backend.database import (
    Project,
    SessionLocal,
    get_all_settings,
    init_db,
    prune_expired_projects,
    reserve_public_generation,
    update_settings,
)
from backend.pipeline.youtube_engine import (
    complete_oauth_flow,
    disconnect_youtube,
    get_youtube_status,
    start_oauth_flow,
    upload_video_to_youtube,
)

if IS_RENDER and not RENDER_PROXY_TOKEN:
    raise RuntimeError("RENDER_PROXY_TOKEN must be configured before starting the Render service.")

init_db()

app = FastAPI(title="Country World AI Shorts Studio", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")
app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")

_OAUTH_STATES: Dict[str, bool] = {}
_PUBLIC_ADMISSION_LOCK = Lock()
_PUBLIC_MEDIA_PATH = re.compile(
    r"^/api/projects/[0-9a-f]{12}/(?:video|srt|vtt|thumbnail|dub/[a-z]{2}/(?:video|srt))$"
)


@app.middleware("http")
async def require_vercel_proxy(request: Request, call_next):
    public_media_request = (
        IS_PUBLIC_DEPLOYMENT
        and request.method == "GET"
        and _PUBLIC_MEDIA_PATH.fullmatch(request.url.path) is not None
    )
    if IS_RENDER and request.url.path != "/api/health" and not public_media_request:
        supplied = request.headers.get("x-render-proxy-token", "")
        if not RENDER_PROXY_TOKEN or not hmac.compare_digest(supplied, RENDER_PROXY_TOKEN):
            return JSONResponse(status_code=403, content={"detail": "Use the official studio URL."})
    return await call_next(request)


def _reject_public_integration_changes() -> None:
    if IS_PUBLIC_DEPLOYMENT:
        raise HTTPException(403, "Account integrations are disabled in public studio mode.")


def _validate_public_generation(payload: GenerateRequest) -> None:
    if payload.resolution not in PUBLIC_GENERATION_LIMITS["resolutions"]:
        raise HTTPException(400, "Public generation supports 720p or 1080p.")
    if payload.fps not in PUBLIC_GENERATION_LIMITS["fps"]:
        raise HTTPException(400, "Public generation supports 24 or 30 FPS.")
    if payload.duration_target > PUBLIC_GENERATION_LIMITS["max_duration_sec"]:
        raise HTTPException(400, "Public generation is limited to 60 seconds.")
    if payload.dub_languages:
        raise HTTPException(400, "Dubbing is unavailable in public mode.")


def _reserve_public_generation(request: Request) -> None:
    if not IS_PUBLIC_DEPLOYMENT:
        return
    client_ip = request.headers.get("x-studio-client-ip", "")
    if not client_ip or client_ip == "unknown":
        raise HTTPException(503, "The gateway did not provide a trusted client address.")
    fingerprint = hmac.new(
        RENDER_PROXY_TOKEN.encode("utf-8"),
        client_ip.encode("utf-8"),
        "sha256",
    ).hexdigest()
    prune_expired_projects()
    allowed, detail = reserve_public_generation(
        fingerprint,
        per_client_limit=PUBLIC_GENERATION_LIMITS["jobs_per_ip_per_24h"],
        global_limit=PUBLIC_GENERATION_LIMITS["jobs_total_per_24h"],
        active_limit=PUBLIC_GENERATION_LIMITS["max_queued_or_running"],
    )
    if not allowed:
        raise HTTPException(429, detail, headers={"Retry-After": "3600"})


class GenerateRequest(BaseModel):
    resolution: str = "1080p"
    fps: int = 60
    duration_target: int = 30
    auto_upload: bool = False
    dub_languages: Optional[List[str]] = None
    codec: Optional[str] = None
    youtube_visibility: Optional[str] = None


class SettingsUpdateRequest(BaseModel):
    resolution: Optional[str] = None
    fps: Optional[int] = None
    duration_target: Optional[int] = None
    codec: Optional[str] = None
    auto_download: Optional[bool] = None
    infinite_loop: Optional[bool] = None
    auto_upload: Optional[bool] = None
    youtube_visibility: Optional[str] = None
    dub_languages: Optional[List[str]] = None
    tts_preference: Optional[str] = None
    music_preference: Optional[str] = None
    enable_ai_backdrops: Optional[bool] = None


class GeminiKeyRequest(BaseModel):
    api_key: str


@app.get("/", response_class=HTMLResponse)
def serve_index() -> FileResponse:
    return FileResponse(str(FRONTEND_DIR / "index.html"))


@app.get("/api/health")
def health() -> Dict[str, Any]:
    return {"ok": True, "service": "Country World AI Shorts Studio"}


@app.get("/api/tts")
async def synthesize_tts_clip(
    text: str = Query(..., min_length=1, max_length=600),
    lang: str = Query("en"),
    voice: str = Query("en-US-GuyNeural"),
    tone: str = Query("excited"),
):
    """Synthesize a spoken MP3 clip (Male Edge Neural Voice with Google TTS fallback)."""
    import urllib.parse
    import urllib.request

    safe_lang = re.sub(r"[^a-zA-Z-]", "", lang)[:10] or "en"
    male_voices = {
        "en-US-GuyNeural",
        "en-US-AndrewNeural",
        "en-US-BrianNeural",
        "en-GB-RyanNeural",
        "en-AU-WilliamNeural",
    }
    if safe_lang.startswith("en"):
        try:
            import edge_tts

            v = voice if voice in male_voices else "en-US-GuyNeural"
            prosody = {
                "angry": ("+10%", "+6Hz"),
                "funny": ("+11%", "+8Hz"),
                "excited": ("+9%", "+5Hz"),
                "dramatic": ("-3%", "-6Hz"),
            }.get(tone, ("+4%", "+0Hz"))

            async def _run_edge():
                comm = edge_tts.Communicate(text.strip(), v, rate=prosody[0], pitch=prosody[1])
                buf = bytearray()
                async for chunk in comm.stream():
                    if chunk.get("type") == "audio":
                        buf.extend(chunk["data"])
                return buf

            buf = await asyncio.wait_for(_run_edge(), timeout=5.0)
            if len(buf) > 200:
                return Response(content=bytes(buf), media_type="audio/mpeg", headers={"X-TTS-Engine": "edge_male"})
        except Exception:
            pass

    words = text.strip().split()
    chunks: List[str] = []
    cur = ""
    for w in words:
        if len(cur) + len(w) + 1 <= 175:
            cur = f"{cur} {w}".strip()
        else:
            if cur:
                chunks.append(cur)
            cur = w[:175]
    if cur:
        chunks.append(cur)

    out = bytearray()
    for ch in chunks:
        url = f"https://translate.google.com/translate_tts?ie=UTF-8&client=tw-ob&tl={urllib.parse.quote(safe_lang)}&q={urllib.parse.quote(ch)}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://translate.google.com/"})
        with urllib.request.urlopen(req, timeout=8) as r:
            out.extend(r.read())
    return Response(content=bytes(out), media_type="audio/mpeg", headers={"X-TTS-Engine": "google_fallback"})


@app.get("/api/capabilities")
def capabilities() -> Dict[str, Any]:
    caps = get_capabilities()
    caps["supported_dub_languages"] = {
        code: info["name"] for code, info in SUPPORTED_DUB_LANGUAGES.items()
    }
    caps["min_duration_sec"] = MIN_DURATION_SEC
    caps["max_duration_sec"] = MAX_DURATION_SEC
    caps["youtube_live"] = (
        {
            "client_secrets_configured": False,
            "connected": False,
            "disabled": True,
            "redirect_uri": get_youtube_redirect_uri(),
        }
        if IS_PUBLIC_DEPLOYMENT
        else get_youtube_status()
    )
    return caps


@app.get("/api/settings")
def read_settings() -> Dict[str, Any]:
    settings = get_all_settings()
    if IS_PUBLIC_DEPLOYMENT:
        settings["auto_upload"] = False
        settings["infinite_loop"] = False
        settings["youtube_visibility"] = "private"
        settings["enable_ai_backdrops"] = False
        settings["dub_languages"] = []
        settings["codec"] = "h264"
        settings["tts_preference"] = "edge"
        settings["music_preference"] = "procedural"
        settings["resolution"] = "1080p"
        settings["fps"] = 30
        settings["duration_target"] = min(
            settings.get("duration_target", 30),
            PUBLIC_GENERATION_LIMITS["max_duration_sec"],
        )
    return settings


@app.put("/api/settings")
def write_settings(payload: SettingsUpdateRequest) -> Dict[str, Any]:
    patch = {k: v for k, v in payload.model_dump().items() if v is not None}
    if IS_PUBLIC_DEPLOYMENT:
        if any(patch.get(key) for key in ("auto_upload", "infinite_loop", "enable_ai_backdrops")):
            raise HTTPException(403, "Upload, loop, and paid AI settings are disabled in public mode.")
        if patch.get("youtube_visibility") not in (None, "private"):
            raise HTTPException(403, "Public mode does not allow YouTube uploads.")
        patch.pop("auto_upload", None)
        patch.pop("infinite_loop", None)
        patch.pop("enable_ai_backdrops", None)
        patch.pop("youtube_visibility", None)
        if "resolution" in patch and patch["resolution"] not in PUBLIC_GENERATION_LIMITS["resolutions"]:
            raise HTTPException(400, "Public generation supports 720p or 1080p.")
        if "fps" in patch and patch["fps"] not in PUBLIC_GENERATION_LIMITS["fps"]:
            raise HTTPException(400, "Public generation supports 24 or 30 FPS.")
        if "duration_target" in patch and patch["duration_target"] > PUBLIC_GENERATION_LIMITS["max_duration_sec"]:
            raise HTTPException(400, "Public generation is limited to 60 seconds.")
        if patch.get("dub_languages"):
            raise HTTPException(400, "Dubbing is unavailable in public mode.")
        if patch.get("codec") not in (None, "h264"):
            raise HTTPException(400, "Public generation only supports H.264.")
        if patch.get("tts_preference") not in (None, "auto", "edge"):
            raise HTTPException(400, "Paid voice engines are disabled in public mode.")
        if patch.get("music_preference") not in (None, "auto", "procedural"):
            raise HTTPException(400, "Paid music engines are disabled in public mode.")
    if "resolution" in patch and patch["resolution"] not in RESOLUTION_MAP:
        raise HTTPException(400, "Invalid resolution")
    if "fps" in patch and patch["fps"] not in ALLOWED_FPS:
        raise HTTPException(400, "Invalid FPS")
    if "duration_target" in patch and not (MIN_DURATION_SEC <= patch["duration_target"] <= MAX_DURATION_SEC):
        raise HTTPException(400, f"Duration must be between {MIN_DURATION_SEC}s and {MAX_DURATION_SEC}s")
    if "youtube_visibility" in patch and patch["youtube_visibility"] not in ("private", "unlisted", "public"):
        raise HTTPException(400, "Invalid visibility")
    return update_settings(patch)


@app.post("/api/secrets/gemini")
def save_gemini_key(payload: GeminiKeyRequest) -> Dict[str, Any]:
    _reject_public_integration_changes()
    key = payload.api_key.strip()
    if len(key) < 12:
        raise HTTPException(400, "API key looks invalid (too short).")
    set_gemini_api_key(key)
    return get_capabilities()


@app.delete("/api/secrets/gemini")
def remove_gemini_key() -> Dict[str, Any]:
    _reject_public_integration_changes()
    clear_gemini_api_key()
    return get_capabilities()


@app.post("/api/generate")
def start_generation(payload: GenerateRequest, request: Request) -> Dict[str, Any]:
    if IS_VERCEL:
        raise HTTPException(503, VERCEL_RENDER_UNAVAILABLE_MESSAGE)
    if IS_PUBLIC_DEPLOYMENT:
        _validate_public_generation(payload)

    from backend.pipeline.orchestrator import enqueue_generation

    settings = get_all_settings()

    def create_project() -> Dict[str, Any]:
        if IS_PUBLIC_DEPLOYMENT:
            _reserve_public_generation(request)
        try:
            return enqueue_generation(
                resolution=payload.resolution,
                fps=payload.fps,
                duration_target=payload.duration_target,
                auto_upload=False if IS_PUBLIC_DEPLOYMENT else payload.auto_upload,
                dub_languages=(
                    []
                    if IS_PUBLIC_DEPLOYMENT
                    else payload.dub_languages
                    if payload.dub_languages is not None
                    else settings.get("dub_languages", [])
                ),
                codec="h264" if IS_PUBLIC_DEPLOYMENT else payload.codec or settings.get("codec", "h264"),
                youtube_visibility=(
                    "private"
                    if IS_PUBLIC_DEPLOYMENT
                    else payload.youtube_visibility or settings.get("youtube_visibility", "private")
                ),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    if IS_PUBLIC_DEPLOYMENT:
        with _PUBLIC_ADMISSION_LOCK:
            return create_project()
    return create_project()


@app.get("/api/projects")
def list_projects() -> List[Dict[str, Any]]:
    with SessionLocal() as db:
        rows = db.query(Project).order_by(desc(Project.created_at)).limit(100).all()
        return [r.to_dict() for r in rows]


@app.get("/api/projects/{project_id}")
def get_project(project_id: str) -> Dict[str, Any]:
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            raise HTTPException(404, "Project not found")
        return proj.to_dict()


@app.get("/api/projects/{project_id}/events")
async def stream_project_events(project_id: str, request: Request) -> StreamingResponse:
    if IS_VERCEL:
        raise HTTPException(503, VERCEL_RENDER_UNAVAILABLE_MESSAGE)
    from backend.pipeline.orchestrator import subscribe_project_events, unsubscribe_project_events

    loop = asyncio.get_running_loop()
    queue = subscribe_project_events(project_id, loop)

    async def event_gen():
        try:
            # Emit initial snapshot immediately
            with SessionLocal() as db:
                proj = db.get(Project, project_id)
                if proj:
                    yield f"data: {json.dumps(proj.to_dict())}\n\n"
            while True:
                if await request.is_disconnected():
                    break
                try:
                    data = await asyncio.wait_for(queue.get(), timeout=15.0)
                    yield f"data: {json.dumps(data)}\n\n"
                    if data.get("status") in ("completed", "failed"):
                        break
                except asyncio.TimeoutError:
                    yield ": heartbeat\n\n"
        finally:
            unsubscribe_project_events(project_id, queue)

    return StreamingResponse(event_gen(), media_type="text/event-stream")


@app.post("/api/projects/{project_id}/retry")
def retry_project(project_id: str, request: Request) -> Dict[str, Any]:
    if IS_VERCEL:
        raise HTTPException(503, VERCEL_RENDER_UNAVAILABLE_MESSAGE)
    from backend.pipeline.orchestrator import retry_generation

    def retry() -> Dict[str, Any]:
        if IS_PUBLIC_DEPLOYMENT:
            with SessionLocal() as db:
                proj = db.get(Project, project_id)
                if not proj:
                    raise HTTPException(404, "Project not found")
                if proj.status in ("queued", "running"):
                    raise HTTPException(409, "Project is already queued or running.")
                _validate_public_generation(
                    GenerateRequest(
                        resolution=proj.resolution,
                        fps=proj.fps,
                        duration_target=proj.duration_target,
                        dub_languages=json.loads(proj.dub_languages_json or "[]"),
                    )
                )
            _reserve_public_generation(request)

        try:
            return retry_generation(project_id)
        except Exception as exc:
            raise HTTPException(400, str(exc)) from exc

    if IS_PUBLIC_DEPLOYMENT:
        with _PUBLIC_ADMISSION_LOCK:
            return retry()
    return retry()


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> Dict[str, Any]:
    _reject_public_integration_changes()
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            raise HTTPException(404, "Project not found")
        if proj.status == "running":
            raise HTTPException(409, "Cannot delete a project while rendering is active.")
        db.delete(proj)
        db.commit()
    pdir = PROJECTS_DIR / project_id
    if pdir.exists():
        shutil.rmtree(pdir, ignore_errors=True)
    return {"deleted": True, "id": project_id}


def _get_project_or_404(project_id: str) -> Project:
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            raise HTTPException(404, "Project not found")
        return proj


@app.get("/api/projects/{project_id}/video")
def download_video(project_id: str, download: int = 0) -> FileResponse:
    proj = _get_project_or_404(project_id)
    if not proj.video_path or not Path(proj.video_path).exists():
        raise HTTPException(404, "Video not found")
    headers = {}
    if download:
        headers["Content-Disposition"] = f'attachment; filename="{Path(proj.video_path).name}"'
    return FileResponse(proj.video_path, media_type="video/mp4", filename=Path(proj.video_path).name, headers=headers)


@app.get("/api/projects/{project_id}/srt")
def download_srt(project_id: str) -> FileResponse:
    proj = _get_project_or_404(project_id)
    if not proj.srt_path or not Path(proj.srt_path).exists():
        raise HTTPException(404, "SRT subtitles not found")
    return FileResponse(proj.srt_path, media_type="application/x-subrip", filename=f"{project_id}_en.srt")


@app.get("/api/projects/{project_id}/vtt")
def download_vtt(project_id: str) -> PlainTextResponse:
    proj = _get_project_or_404(project_id)
    if not proj.srt_path or not Path(proj.srt_path).exists():
        raise HTTPException(404, "Subtitles not found")
    raw = Path(proj.srt_path).read_text(encoding="utf-8")
    # Convert SRT timestamps (HH:MM:SS,mmm) to WebVTT (HH:MM:SS.mmm)
    lines = ["WEBVTT", ""]
    for ln in raw.splitlines():
        if "-->" in ln:
            lines.append(ln.replace(",", "."))
        else:
            lines.append(ln)
    return PlainTextResponse("\n".join(lines), media_type="text/vtt")


@app.get("/api/projects/{project_id}/thumbnail")
def get_thumbnail(project_id: str) -> FileResponse:
    proj = _get_project_or_404(project_id)
    if not proj.thumbnail_path or not Path(proj.thumbnail_path).exists():
        raise HTTPException(404, "Thumbnail not found")
    return FileResponse(proj.thumbnail_path, media_type="image/png", filename=f"{project_id}_thumbnail.png")


@app.get("/api/projects/{project_id}/dub/{lang}/video")
def download_dub_video(project_id: str, lang: str) -> FileResponse:
    proj = _get_project_or_404(project_id)
    dubs = json.loads(proj.dubbed_outputs_json or "{}")
    info = dubs.get(lang)
    if not info or not Path(info["video_path"]).exists():
        raise HTTPException(404, "Dubbed video not found")
    return FileResponse(info["video_path"], media_type="video/mp4", filename=Path(info["video_path"]).name)


@app.get("/api/projects/{project_id}/dub/{lang}/srt")
def download_dub_srt(project_id: str, lang: str) -> FileResponse:
    proj = _get_project_or_404(project_id)
    dubs = json.loads(proj.dubbed_outputs_json or "{}")
    info = dubs.get(lang)
    if not info or not Path(info["srt_path"]).exists():
        raise HTTPException(404, "Dubbed SRT not found")
    return FileResponse(info["srt_path"], media_type="application/x-subrip", filename=f"{project_id}_{lang}.srt")


@app.post("/api/projects/{project_id}/upload")
def upload_project_to_youtube(project_id: str) -> Dict[str, Any]:
    _reject_public_integration_changes()
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            raise HTTPException(404, "Project not found")
        if not proj.video_path or not Path(proj.video_path).exists():
            raise HTTPException(400, "No rendered video available to upload.")
        meta = json.loads(proj.metadata_json or "{}")
        settings = get_all_settings()
        visibility = settings.get("youtube_visibility", proj.youtube_visibility or "private")

        try:
            res = upload_video_to_youtube(
                video_path=Path(proj.video_path),
                thumbnail_path=Path(proj.thumbnail_path) if proj.thumbnail_path else None,
                title=meta.get("title") or proj.topic_title or "Countryballs History Short #Shorts",
                description=meta.get("description") or "",
                tags=meta.get("tags") or ["Shorts", "Countryballs", "History"],
                category_id=meta.get("category_id") or "27",
                visibility=visibility,
            )
            proj.upload_status = "uploaded"
            proj.youtube_video_id = res["video_id"]
            proj.youtube_url = res["url"]
            proj.youtube_visibility = res["visibility"]
            proj.upload_error = res.get("thumbnail_warning")
            db.commit()
            db.refresh(proj)
            return proj.to_dict()
        except Exception as exc:
            proj.upload_status = "upload_failed"
            proj.upload_error = str(exc)
            db.commit()
            raise HTTPException(400, str(exc)) from exc


@app.get("/api/youtube/status")
def youtube_status() -> Dict[str, Any]:
    if IS_PUBLIC_DEPLOYMENT:
        return {
            "client_secrets_configured": False,
            "connected": False,
            "disabled": True,
            "redirect_uri": get_youtube_redirect_uri(),
        }
    return get_youtube_status()


@app.post("/api/youtube/client-secrets")
async def upload_client_secrets(file: UploadFile = File(...)) -> Dict[str, Any]:
    _reject_public_integration_changes()
    raw = await file.read()
    try:
        parsed = json.loads(raw.decode("utf-8"))
        if "web" not in parsed and "installed" not in parsed:
            raise ValueError("Invalid Google OAuth client_secrets.json structure.")
    except Exception as exc:
        raise HTTPException(400, f"Invalid JSON file: {exc}") from exc
    dest = get_youtube_client_secrets_path()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(raw)
    return get_youtube_status()


@app.get("/api/youtube/oauth/start")
def youtube_oauth_start() -> Dict[str, Any]:
    _reject_public_integration_changes()
    try:
        url, state = start_oauth_flow()
        _OAUTH_STATES[state] = True
        return {"auth_url": url}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/youtube/oauth/callback")
def youtube_oauth_callback(code: str, state: Optional[str] = None) -> RedirectResponse:
    _reject_public_integration_changes()
    if state and state in _OAUTH_STATES:
        _OAUTH_STATES.pop(state, None)
    complete_oauth_flow(code, state=state)
    return RedirectResponse(url="/?youtube_connected=1")


@app.post("/api/youtube/disconnect")
def youtube_disconnect() -> Dict[str, Any]:
    _reject_public_integration_changes()
    disconnect_youtube()
    return get_youtube_status()
