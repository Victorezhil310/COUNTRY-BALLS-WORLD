"""Automated 16-Stage Pipeline Orchestrator, Queue, SSE Broadcaster, and Recovery."""

from __future__ import annotations

import asyncio
import json
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.config import (
    ALLOWED_FPS,
    MAX_DURATION_SEC,
    MIN_DURATION_SEC,
    IS_PUBLIC_DEPLOYMENT,
    PROJECTS_DIR,
    RESOLUTION_MAP,
    SUPPORTED_DUB_LANGUAGES,
    get_gemini_api_key,
)
from backend.database import Project, SessionLocal, get_all_settings, record_topic
from backend.pipeline.audio_engine import mix_audio_tracks
from backend.pipeline.builtin_story_engine import generate_builtin_story
from backend.pipeline.dubbing_engine import translate_script_for_dubbing
from backend.pipeline.fact_checker import verify_and_normalize_script
from backend.pipeline.metadata_engine import generate_youtube_metadata
from backend.pipeline.qa_engine import verify_final_video
from backend.pipeline.render_engine import generate_thumbnail, render_final_mp4
from backend.pipeline.scene_engine import render_scenes_to_raw_mp4
from backend.pipeline.story_engine import (
    StoryScript,
    generate_story_script,
    select_and_research_topic,
)
from backend.pipeline.subtitle_engine import generate_subtitles
from backend.pipeline.tts_engine import synthesize_narration_tracks
from backend.pipeline.youtube_engine import get_youtube_status, upload_video_to_youtube

_EXECUTOR = ThreadPoolExecutor(max_workers=1, thread_name_prefix="studio-worker")
_SSE_LOCK = threading.Lock()
_SSE_SUBSCRIBERS: Dict[str, List[tuple[asyncio.AbstractEventLoop, asyncio.Queue]]] = {}


def subscribe_project_events(project_id: str, loop: asyncio.AbstractEventLoop) -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    with _SSE_LOCK:
        _SSE_SUBSCRIBERS.setdefault(project_id, []).append((loop, q))
    return q


def unsubscribe_project_events(project_id: str, q: asyncio.Queue) -> None:
    with _SSE_LOCK:
        subs = _SSE_SUBSCRIBERS.get(project_id, [])
        _SSE_SUBSCRIBERS[project_id] = [(lp, qq) for (lp, qq) in subs if qq is not q]


def _broadcast_project(project_dict: Dict[str, Any]) -> None:
    pid = project_dict["id"]
    with _SSE_LOCK:
        subs = list(_SSE_SUBSCRIBERS.get(pid, []))
    for lp, q in subs:
        try:
            lp.call_soon_threadsafe(q.put_nowait, project_dict)
        except Exception:
            pass


def _update_project_state(
    project_id: str,
    *,
    status: Optional[str] = None,
    stage: Optional[str] = None,
    progress: Optional[int] = None,
    stage_message: Optional[str] = None,
    log_entry: Optional[str] = None,
    extra_fields: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            return {}
        if status is not None:
            proj.status = status
        if stage is not None:
            proj.stage = stage
        if progress is not None:
            proj.progress = max(0, min(100, progress))
        if stage_message is not None:
            proj.stage_message = stage_message
        if log_entry:
            try:
                logs = json.loads(proj.stage_logs_json or "[]")
            except Exception:
                logs = []
            logs.append({"ts": datetime.now(timezone.utc).isoformat(), "msg": log_entry})
            proj.stage_logs_json = json.dumps(logs[-60:])
        if extra_fields:
            for k, v in extra_fields.items():
                setattr(proj, k, v)
        proj.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(proj)
        d = proj.to_dict()
    _broadcast_project(d)
    return d


def enqueue_generation(
    *,
    resolution: str,
    fps: int,
    duration_target: int,
    auto_upload: bool,
    dub_languages: Optional[List[str]] = None,
    codec: str = "h264",
    youtube_visibility: str = "private",
) -> Dict[str, Any]:
    if resolution not in RESOLUTION_MAP:
        raise ValueError(f"Unsupported resolution: {resolution}")
    if fps not in ALLOWED_FPS:
        raise ValueError(f"Unsupported FPS: {fps}")
    if not (MIN_DURATION_SEC <= duration_target <= MAX_DURATION_SEC):
        raise ValueError(f"Duration must be between {MIN_DURATION_SEC}s and {MAX_DURATION_SEC}s.")

    w, h = RESOLUTION_MAP[resolution]
    pid = uuid.uuid4().hex[:12]
    clean_dubs = [d for d in (dub_languages or []) if d in SUPPORTED_DUB_LANGUAGES and d != "en"]
    safe_vis = youtube_visibility if youtube_visibility in ("private", "unlisted", "public") else "private"

    with SessionLocal() as db:
        proj = Project(
            id=pid,
            status="queued",
            stage="queued",
            progress=2,
            stage_message="Queued for automated production...",
            resolution=resolution,
            width=w,
            height=h,
            fps=fps,
            duration_target=duration_target,
            orientation="9:16",
            language="en",
            codec=codec if codec in ("h264", "h265") else "h264",
            dub_languages_json=json.dumps(clean_dubs),
            auto_captions=True,
            auto_voiceover=True,
            auto_music=True,
            auto_upload=bool(auto_upload),
            youtube_visibility=safe_vis,
        )
        db.add(proj)
        db.commit()
        db.refresh(proj)
        data = proj.to_dict()

    _EXECUTOR.submit(_run_pipeline, pid)
    return data


def retry_generation(project_id: str) -> Dict[str, Any]:
    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            raise ValueError("Project not found.")
        if proj.status in ("queued", "running"):
            raise RuntimeError("Project is already queued or running.")
        proj.status = "queued"
        proj.stage = "queued"
        proj.progress = 2
        proj.error_message = None
        proj.stage_message = "Re-queued for retry..."
        proj.retry_count = (proj.retry_count or 0) + 1
        db.commit()
        db.refresh(proj)
        data = proj.to_dict()
    _EXECUTOR.submit(_run_pipeline, project_id)
    return data


def _run_pipeline(project_id: str) -> None:
    work_dir = PROJECTS_DIR / project_id
    work_dir.mkdir(parents=True, exist_ok=True)
    settings = get_all_settings()
    if IS_PUBLIC_DEPLOYMENT:
        settings["tts_preference"] = "edge"
        settings["music_preference"] = "procedural"
        settings["enable_ai_backdrops"] = False

    with SessionLocal() as db:
        proj = db.get(Project, project_id)
        if not proj:
            return
        width, height = proj.width, proj.height
        target_fps = proj.fps
        duration_target = proj.duration_target
        codec = "h264" if IS_PUBLIC_DEPLOYMENT else proj.codec
        auto_upload = False if IS_PUBLIC_DEPLOYMENT else proj.auto_upload
        visibility = "private" if IS_PUBLIC_DEPLOYMENT else proj.youtube_visibility
        dub_langs = [] if IS_PUBLIC_DEPLOYMENT else json.loads(proj.dub_languages_json or "[]")

    try:
        has_gemini = bool(get_gemini_api_key()) and not IS_PUBLIC_DEPLOYMENT
        script: Optional[StoryScript] = None

        if has_gemini:
            try:
                _update_project_state(
                    project_id,
                    status="running",
                    stage="researching",
                    progress=8,
                    stage_message="Gemini AI selecting a fresh topic & verifying facts via Google Search...",
                    log_entry="Stage 1-2: Gemini topic selection & Google Search research started.",
                )
                research = select_and_research_topic(duration_target)

                _update_project_state(
                    project_id,
                    stage="scripting",
                    progress=18,
                    stage_message="Writing engaging hook, Countryballs dialogue, and map choreography...",
                    log_entry=f"Stage 3: Research completed ({research['chosen_category']}); writing scene script.",
                )
                script = generate_story_script(research, duration_target)
            except Exception as gexc:
                _update_project_state(
                    project_id,
                    status="running",
                    stage="scripting",
                    progress=14,
                    stage_message="Gemini unavailable; switching seamlessly to Built-in Story & History Engine...",
                    log_entry=f"Gemini fallback triggered ({gexc}); using built-in story engine.",
                )

        if script is None:
            _update_project_state(
                project_id,
                status="running",
                stage="researching",
                progress=10,
                stage_message="Built-in AI Engine selecting a fresh topic & historical map script...",
                log_entry="Stage 1-3: Using Built-in Zero-Key Countryballs & Wikipedia History Engine.",
            )
            script = generate_builtin_story(duration_target)

        # 4. Fact-Check & Flag/Border Normalization
        _update_project_state(
            project_id,
            stage="fact_checking",
            progress=25,
            stage_message="Fact-checking dates, flags, coordinates, and historical borders...",
            log_entry=f"Stage 4: Fact-checking '{script.topic_title}'.",
        )
        fc_report = verify_and_normalize_script(script)
        countries_list = [c.name for c in script.character_bible]
        record_topic(script.topic_title, script.topic_category, countries_list, script.era_year, project_id)

        _update_project_state(
            project_id,
            stage="fact_checking",
            progress=28,
            stage_message=f"Verified topic: {script.topic_title}",
            extra_fields={
                "topic_title": script.topic_title,
                "topic_category": script.topic_category,
                "era_year": script.era_year,
                "era_label": script.era_label,
                "countries_json": json.dumps(countries_list),
                "story_json": script.model_dump_json(),
                "fact_check_json": json.dumps(fc_report.to_dict()),
            },
        )

        # 5. Voice-Over
        _update_project_state(
            project_id,
            stage="voiceover",
            progress=35,
            stage_message="Generating expressive English AI voice-over narration...",
            log_entry="Stage 5: Synthesizing English narration.",
        )
        scenes_text = [(s.scene_index, s.narration, s.mood) for s in script.scenes]
        nar_wav, scene_timings, word_timings = synthesize_narration_tracks(
            scenes_text,
            work_dir,
            language="en",
            tts_preference=settings.get("tts_preference", "auto"),
        )

        # 6. Subtitles & Captions
        _update_project_state(
            project_id,
            stage="captions",
            progress=44,
            stage_message="Synchronizing word-level SRT & animated keyword captions...",
            log_entry="Stage 6: Building SRT & ASS animated captions.",
        )
        highlight_map = {s.scene_index: s.highlight_keywords for s in script.scenes}
        srt_en, ass_en = generate_subtitles(
            nar_wav,
            [(s.scene_index, s.narration) for s in script.scenes],
            scene_timings,
            highlight_map,
            word_timings,
            work_dir,
            width,
            height,
            language="en",
        )

        # 7. Music & SFX Mix
        _update_project_state(
            project_id,
            stage="audio_mix",
            progress=52,
            stage_message="Composing mood-matched music, Foley SFX, and auto-ducked audio mix...",
            log_entry=f"Stage 7: Mixing {script.music_mood} music & SFX.",
        )
        sfx_cues = [s.sfx_cue for s in script.scenes]
        mixed_wav, music_engine = mix_audio_tracks(
            nar_wav,
            scene_timings,
            sfx_cues,
            script.music_mood,
            script.topic_title,
            work_dir,
            enable_music=True,
            music_preference=settings.get("music_preference", "auto"),
        )

        # 8. Render Countryballs, Maps & Scenes natively
        native_render_fps = 60 if target_fps >= 60 else target_fps
        _update_project_state(
            project_id,
            stage="rendering_scenes",
            progress=58,
            stage_message=f"Rendering Countryballs & historical maps natively at {width}x{height} @ {native_render_fps} FPS...",
            log_entry=f"Stage 8: Native scene compositor ({width}x{height}, render_fps={native_render_fps}, music={music_engine}).",
        )

        def _render_cb(pct: int, msg: str) -> None:
            mapped = 58 + int(pct * 0.22)
            _update_project_state(project_id, progress=mapped, stage_message=msg)

        silent_mp4 = render_scenes_to_raw_mp4(
            script,
            scene_timings,
            nar_wav,
            work_dir,
            width,
            height,
            native_render_fps,
            enable_ai_backdrops=bool(settings.get("enable_ai_backdrops", True)),
            progress_cb=_render_cb,
        )

        # 9. Final MP4 Assembly + Interpolation + Burned Captions
        _update_project_state(
            project_id,
            stage="encoding",
            progress=82,
            stage_message=(
                f"Encoding MP4 ({codec.upper()}) with motion-interpolated {target_fps} FPS & burned captions..."
                if target_fps > native_render_fps
                else f"Encoding final MP4 ({codec.upper()}) with burned-in captions..."
            ),
            log_entry=f"Stage 9: Final FFmpeg encode -> {target_fps} FPS.",
        )
        final_mp4 = work_dir / f"country_world_{project_id}_{width}x{height}_{target_fps}fps.mp4"
        render_final_mp4(
            silent_mp4,
            mixed_wav,
            ass_en,
            final_mp4,
            target_fps=target_fps,
            native_render_fps=native_render_fps,
            codec=codec,
            burn_captions=True,
        )

        # 10. QA Check
        _update_project_state(
            project_id,
            stage="qa_check",
            progress=88,
            stage_message="Running automated video, audio, and subtitle quality verification...",
            log_entry="Stage 10: Running post-render QA check.",
        )
        qa_report = verify_final_video(final_mp4, mixed_wav, srt_en, width, height, target_fps)

        # 11 & 12. SEO Metadata & Thumbnail
        _update_project_state(
            project_id,
            stage="metadata_thumbnail",
            progress=92,
            stage_message="Generating SEO title, source-cited description, tags, and thumbnail...",
            log_entry="Stage 11-12: Generating SEO metadata & thumbnail.",
        )
        yt_meta = generate_youtube_metadata(script)
        thumb_png = work_dir / "thumbnail.png"
        generate_thumbnail(script, yt_meta.title, thumb_png)

        # 13. Optional Multilingual Dubbing
        dubbed_outputs: Dict[str, Dict[str, Any]] = {}
        if dub_langs:
            for di, lang in enumerate(dub_langs):
                _update_project_state(
                    project_id,
                    stage="dubbing",
                    progress=94,
                    stage_message=f"Generating {SUPPORTED_DUB_LANGUAGES[lang]['name']} dubbing & subtitles...",
                    log_entry=f"Stage 13: Generating localized version for '{lang}'.",
                )
                tr = translate_script_for_dubbing(script, lang, yt_meta.title, yt_meta.description)
                d_scenes_text = [(s.scene_index, s.narration, script.scenes[i].mood) for i, s in enumerate(tr.scenes)]
                d_wav, d_timings, d_words = synthesize_narration_tracks(d_scenes_text, work_dir, language=lang, tts_preference="edge")
                d_hl = {s.scene_index: s.highlight_keywords for s in tr.scenes}
                d_srt, d_ass = generate_subtitles(
                    d_wav,
                    [(s.scene_index, s.narration) for s in tr.scenes],
                    d_timings,
                    d_hl,
                    d_words,
                    work_dir,
                    width,
                    height,
                    language=lang,
                )
                d_mix, _ = mix_audio_tracks(
                    d_wav, d_timings, sfx_cues, script.music_mood, script.topic_title, work_dir, enable_music=True, music_preference="procedural"
                )
                # Render localized silent/matched duration or re-time cleanly to d_timings
                d_silent = render_scenes_to_raw_mp4(
                    script, d_timings, d_wav, work_dir / f"dub_cache_{lang}", width, height, native_render_fps, enable_ai_backdrops=False
                )
                d_mp4 = work_dir / f"country_world_{project_id}_{lang}.mp4"
                render_final_mp4(
                    d_silent, d_mix, d_ass, d_mp4, target_fps=target_fps, native_render_fps=native_render_fps, codec=codec, burn_captions=True
                )
                dubbed_outputs[lang] = {
                    "language": SUPPORTED_DUB_LANGUAGES[lang]["name"],
                    "title": tr.title,
                    "video_path": str(d_mp4),
                    "srt_path": str(d_srt),
                    "video_url": f"/api/projects/{project_id}/dub/{lang}/video",
                    "srt_url": f"/api/projects/{project_id}/dub/{lang}/srt",
                }

        # 14. Optional YouTube Upload
        upload_status = "not_uploaded"
        yt_video_id = None
        yt_url = None
        upload_error = None
        if auto_upload:
            yt_stat = get_youtube_status()
            if not yt_stat.get("connected"):
                upload_status = "skipped_unauthorized"
                upload_error = "YouTube OAuth not connected. Video saved locally; connect YouTube in Settings to upload."
            else:
                _update_project_state(
                    project_id,
                    stage="uploading",
                    progress=97,
                    stage_message=f"Uploading video to YouTube ({visibility.upper()})...",
                    log_entry=f"Stage 14: Uploading to YouTube as {visibility}.",
                )
                try:
                    up = upload_video_to_youtube(
                        video_path=final_mp4,
                        thumbnail_path=thumb_png,
                        title=yt_meta.title,
                        description=yt_meta.description,
                        tags=yt_meta.tags,
                        category_id=yt_meta.category_id,
                        visibility=visibility,
                    )
                    upload_status = "uploaded"
                    yt_video_id = up["video_id"]
                    yt_url = up["url"]
                    upload_error = up.get("thumbnail_warning")
                except Exception as uexc:
                    upload_status = "upload_failed"
                    upload_error = str(uexc)

        # 15. Complete
        _update_project_state(
            project_id,
            status="completed",
            stage="completed",
            progress=100,
            stage_message="Production complete! Ready to preview, download, and share.",
            log_entry="Stage 15: Production complete.",
            extra_fields={
                "video_path": str(final_mp4),
                "srt_path": str(srt_en),
                "thumbnail_path": str(thumb_png),
                "metadata_json": yt_meta.model_dump_json(),
                "qa_report_json": json.dumps(qa_report),
                "dubbed_outputs_json": json.dumps(dubbed_outputs),
                "upload_status": upload_status,
                "youtube_video_id": yt_video_id,
                "youtube_url": yt_url,
                "upload_error": upload_error,
                "completed_at": datetime.now(timezone.utc),
            },
        )
    except Exception as exc:
        _update_project_state(
            project_id,
            status="failed",
            stage="failed",
            stage_message=f"Generation failed: {exc}",
            log_entry=f"ERROR: {exc}",
            extra_fields={"error_message": str(exc)},
        )
