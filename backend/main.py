"""FastAPI Backend Server for the Country World AI YouTube Shorts Production Studio."""

from __future__ import annotations

import asyncio
import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse, RedirectResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy import desc

from backend.config import (
    ALLOWED_FPS,
    FRONTEND_DIR,
    MAX_DURATION_SEC,
    MIN_DURATION_SEC,
    PROJECTS_DIR,
    RESOLUTION_MAP,
    SUPPORTED_DUB_LANGUAGES,
    IS_VERCEL,
    VERCEL_RENDER_UNAVAILABLE_MESSAGE,
    clear_gemini_api_key,
    get_capabilities,
    get_youtube_client_secrets_path,
    set_gemini_api_key,
)
from backend.database import Project, SessionLocal, get_all_settings, init_db, update_settings
from backend.pipeline.youtube_engine import (
    complete_oauth_flow,
    disconnect_youtube,
    get_youtube_status,
    start_oauth_flow,
    upload_video_to_youtube,
)

init_db()

app = FastAPI(title="Country World AI Shorts Studio", version="1.0.0")
app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")

_OAUTH_STATES: Dict[str, bool] = {}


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


@app.get("/api/capabilities")
def capabilities() -> Dict[str, Any]:
    caps = get_capabilities()
    caps["supported_dub_languages"] = {
        code: info["name"] for code, info in SUPPORTED_DUB_LANGUAGES.items()
    }
    caps["min_duration_sec"] = MIN_DURATION_SEC
    caps["max_duration_sec"] = MAX_DURATION_SEC
    caps["youtube_live"] = get_youtube_status()
    return caps


@app.get("/api/settings")
def read_settings() -> Dict[str, Any]:
    return get_all_settings()


@app.put("/api/settings")
def write_settings(payload: SettingsUpdateRequest) -> Dict[str, Any]:
    patch = {k: v for k, v in payload.model_dump().items() if v is not None}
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
    key = payload.api_key.strip()
    if len(key) < 12:
        raise HTTPException(400, "API key looks invalid (too short).")
    set_gemini_api_key(key)
    return get_capabilities()


@app.delete("/api/secrets/gemini")
def remove_gemini_key() -> Dict[str, Any]:
    clear_gemini_api_key()
    return get_capabilities()


@app.post("/api/generate")
def start_generation(payload: GenerateRequest) -> Dict[str, Any]:
    if IS_VERCEL:
        raise HTTPException(503, VERCEL_RENDER_UNAVAILABLE_MESSAGE)
    from backend.pipeline.orchestrator import enqueue_generation

    settings = get_all_settings()
    try:
        proj = enqueue_generation(
            resolution=payload.resolution,
            fps=payload.fps,
            duration_target=payload.duration_target,
            auto_upload=payload.auto_upload,
            dub_languages=payload.dub_languages if payload.dub_languages is not None else settings.get("dub_languages", []),
            codec=payload.codec or settings.get("codec", "h264"),
            youtube_visibility=payload.youtube_visibility or settings.get("youtube_visibility", "private"),
        )
        return proj
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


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
def retry_project(project_id: str) -> Dict[str, Any]:
    if IS_VERCEL:
        raise HTTPException(503, VERCEL_RENDER_UNAVAILABLE_MESSAGE)
    from backend.pipeline.orchestrator import retry_generation

    try:
        return retry_generation(project_id)
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.delete("/api/projects/{project_id}")
def delete_project(project_id: str) -> Dict[str, Any]:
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
    return get_youtube_status()


@app.post("/api/youtube/client-secrets")
async def upload_client_secrets(file: UploadFile = File(...)) -> Dict[str, Any]:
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
    try:
        url, state = start_oauth_flow()
        _OAUTH_STATES[state] = True
        return {"auth_url": url}
    except Exception as exc:
        raise HTTPException(400, str(exc)) from exc


@app.get("/api/youtube/oauth/callback")
def youtube_oauth_callback(code: str, state: Optional[str] = None) -> RedirectResponse:
    if state and state in _OAUTH_STATES:
        _OAUTH_STATES.pop(state, None)
    complete_oauth_flow(code, state=state)
    return RedirectResponse(url="/?youtube_connected=1")


@app.post("/api/youtube/disconnect")
def youtube_disconnect() -> Dict[str, Any]:
    disconnect_youtube()
    return get_youtube_status()
