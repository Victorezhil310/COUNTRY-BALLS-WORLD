"""SQLite persistence layer for projects, topic history, and studio settings."""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Index,
    Integer,
    String,
    Text,
    create_engine,
    delete,
    desc,
    func,
    select,
)
from sqlalchemy.orm import declarative_base, sessionmaker

from backend.config import DATA_DIR, PROJECTS_DIR

DB_PATH = DATA_DIR / "studio.db"
ENGINE = create_engine(
    f"sqlite:///{DB_PATH.as_posix()}",
    connect_args={"check_same_thread": False},
    future=True,
)
SessionLocal = sessionmaker(bind=ENGINE, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Project(Base):
    __tablename__ = "projects"

    id = Column(String(64), primary_key=True, index=True)
    status = Column(String(32), nullable=False, default="queued", index=True)
    stage = Column(String(64), nullable=False, default="queued")
    progress = Column(Integer, nullable=False, default=0)
    stage_message = Column(Text, nullable=False, default="Queued for generation")

    # User options
    resolution = Column(String(16), nullable=False, default="1080p")
    width = Column(Integer, nullable=False, default=1080)
    height = Column(Integer, nullable=False, default=1920)
    fps = Column(Integer, nullable=False, default=60)
    duration_target = Column(Integer, nullable=False, default=30)
    orientation = Column(String(16), nullable=False, default="9:16")
    language = Column(String(16), nullable=False, default="en")
    codec = Column(String(16), nullable=False, default="h264")
    dub_languages_json = Column(Text, nullable=False, default="[]")
    auto_captions = Column(Boolean, nullable=False, default=True)
    auto_voiceover = Column(Boolean, nullable=False, default=True)
    auto_music = Column(Boolean, nullable=False, default=True)
    auto_upload = Column(Boolean, nullable=False, default=False)
    youtube_visibility = Column(String(16), nullable=False, default="private")

    # Generated content & artifacts
    topic_title = Column(String(256), nullable=True)
    topic_category = Column(String(128), nullable=True)
    era_year = Column(Integer, nullable=True)
    era_label = Column(String(128), nullable=True)
    countries_json = Column(Text, nullable=False, default="[]")
    story_json = Column(Text, nullable=True)
    fact_check_json = Column(Text, nullable=True)
    metadata_json = Column(Text, nullable=True)
    qa_report_json = Column(Text, nullable=True)
    dubbed_outputs_json = Column(Text, nullable=False, default="{}")
    stage_logs_json = Column(Text, nullable=False, default="[]")

    video_path = Column(Text, nullable=True)
    srt_path = Column(Text, nullable=True)
    thumbnail_path = Column(Text, nullable=True)

    # YouTube state
    upload_status = Column(String(32), nullable=False, default="not_uploaded")
    youtube_video_id = Column(String(64), nullable=True)
    youtube_url = Column(String(256), nullable=True)
    upload_error = Column(Text, nullable=True)

    # Error & recovery
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    def to_dict(self) -> Dict[str, Any]:
        def _loads(raw: Optional[str], default: Any) -> Any:
            if not raw:
                return default
            try:
                return json.loads(raw)
            except Exception:
                return default

        media_base_url = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")

        def _media_url(path: Optional[str]) -> Optional[str]:
            if not path:
                return None
            relative = f"/api/projects/{self.id}/{path}"
            return f"{media_base_url}{relative}" if media_base_url else relative

        dubbed_outputs = _loads(self.dubbed_outputs_json, {})
        if media_base_url:
            for output in dubbed_outputs.values():
                if not isinstance(output, dict):
                    continue
                for key in ("video_url", "srt_url"):
                    if output.get(key, "").startswith("/"):
                        output[key] = f"{media_base_url}{output[key]}"

        return {
            "id": self.id,
            "status": self.status,
            "stage": self.stage,
            "progress": self.progress,
            "stage_message": self.stage_message,
            "resolution": self.resolution,
            "width": self.width,
            "height": self.height,
            "fps": self.fps,
            "duration_target": self.duration_target,
            "orientation": self.orientation,
            "language": self.language,
            "codec": self.codec,
            "dub_languages": _loads(self.dub_languages_json, []),
            "auto_captions": self.auto_captions,
            "auto_voiceover": self.auto_voiceover,
            "auto_music": self.auto_music,
            "auto_upload": self.auto_upload,
            "youtube_visibility": self.youtube_visibility,
            "topic_title": self.topic_title,
            "topic_category": self.topic_category,
            "era_year": self.era_year,
            "era_label": self.era_label,
            "countries": _loads(self.countries_json, []),
            "story": _loads(self.story_json, None),
            "fact_check": _loads(self.fact_check_json, None),
            "metadata": _loads(self.metadata_json, None),
            "qa_report": _loads(self.qa_report_json, None),
            "dubbed_outputs": dubbed_outputs,
            "stage_logs": _loads(self.stage_logs_json, []),
            "has_video": bool(self.video_path),
            "has_srt": bool(self.srt_path),
            "has_thumbnail": bool(self.thumbnail_path),
            "video_url": _media_url("video") if self.video_path else None,
            "srt_url": _media_url("srt") if self.srt_path else None,
            "thumbnail_url": _media_url("thumbnail") if self.thumbnail_path else None,
            "upload_status": self.upload_status,
            "youtube_video_id": self.youtube_video_id,
            "youtube_url": self.youtube_url,
            "upload_error": self.upload_error,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
        }


class PublicGenerationUsage(Base):
    __tablename__ = "public_generation_usage"
    __table_args__ = (
        Index("ix_public_generation_usage_created_at", "created_at"),
        Index("ix_public_generation_usage_fingerprint_created", "client_fingerprint", "created_at"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    client_fingerprint = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


def reserve_public_generation(
    client_fingerprint: str,
    *,
    per_client_limit: int,
    global_limit: int,
    active_limit: int,
) -> tuple[bool, str]:
    now = utcnow()
    cutoff = now - timedelta(hours=24)

    with ENGINE.connect() as conn:
        conn.exec_driver_sql("BEGIN IMMEDIATE")
        conn.execute(delete(PublicGenerationUsage).where(PublicGenerationUsage.created_at < cutoff))

        client_count = conn.scalar(
            select(func.count())
            .select_from(PublicGenerationUsage)
            .where(
                PublicGenerationUsage.client_fingerprint == client_fingerprint,
                PublicGenerationUsage.created_at >= cutoff,
            )
        ) or 0
        if client_count >= per_client_limit:
            conn.commit()
            return False, "This network has reached its daily video-generation limit. Try again later."

        global_count = conn.scalar(
            select(func.count())
            .select_from(PublicGenerationUsage)
            .where(PublicGenerationUsage.created_at >= cutoff)
        ) or 0
        if global_count >= global_limit:
            conn.commit()
            return False, "The studio has reached its daily public generation limit. Try again later."

        active_count = conn.scalar(
            select(func.count())
            .select_from(Project)
            .where(Project.status.in_(("queued", "running")))
        ) or 0
        if active_count >= active_limit:
            conn.commit()
            return False, "The public render queue is full. Try again when a video finishes."

        conn.execute(
            PublicGenerationUsage.__table__.insert().values(
                client_fingerprint=client_fingerprint,
                created_at=now,
            )
        )
        conn.commit()
    return True, ""


def prune_expired_projects(retention_days: int = 7) -> int:
    cutoff = utcnow() - timedelta(days=retention_days)
    with SessionLocal() as db:
        rows = (
            db.query(Project)
            .filter(Project.created_at < cutoff, Project.status.notin_(("queued", "running")))
            .all()
        )
        project_ids = [row.id for row in rows]
        for row in rows:
            db.delete(row)
        db.commit()

    for project_id in project_ids:
        shutil.rmtree(PROJECTS_DIR / project_id, ignore_errors=True)
    return len(project_ids)


class TopicHistory(Base):
    __tablename__ = "topic_history"

    id = Column(Integer, primary_key=True, autoincrement=True)
    normalized_title = Column(String(256), nullable=False, index=True)
    topic_title = Column(String(256), nullable=False)
    category = Column(String(128), nullable=True)
    countries_json = Column(Text, nullable=False, default="[]")
    era_year = Column(Integer, nullable=True)
    project_id = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)


class AppSettings(Base):
    __tablename__ = "app_settings"

    key = Column(String(128), primary_key=True)
    value_json = Column(Text, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)


DEFAULT_SETTINGS: Dict[str, Any] = {
    "resolution": "1080p",
    "fps": 60,
    "duration_target": 30,
    "codec": "h264",
    "auto_download": True,
    "infinite_loop": False,
    "auto_upload": False,
    "youtube_visibility": "private",
    "youtube_category_id": "27",
    "dub_languages": [],
    "tts_preference": "auto",  # auto (gemini if paid/working else edge-tts), edge, gemini
    "music_preference": "auto",  # auto (lyria-4 if paid/working else procedural), procedural, lyria
    "enable_ai_backdrops": True,
}


def init_db() -> None:
    Base.metadata.create_all(bind=ENGINE)
    with SessionLocal() as db:
        for k, v in DEFAULT_SETTINGS.items():
            if not db.get(AppSettings, k):
                db.add(AppSettings(key=k, value_json=json.dumps(v)))
        # Recover any interrupted jobs from an unexpected crash on startup
        interrupted = db.query(Project).filter(Project.status == "running").all()
        for proj in interrupted:
            proj.status = "failed"
            proj.error_message = "Server restarted while generation was in progress. Click Retry to resume/regenerate."
        db.commit()


def get_all_settings() -> Dict[str, Any]:
    with SessionLocal() as db:
        rows = db.query(AppSettings).all()
        out = dict(DEFAULT_SETTINGS)
        for r in rows:
            try:
                out[r.key] = json.loads(r.value_json)
            except Exception:
                pass
        return out


def update_settings(patch: Dict[str, Any]) -> Dict[str, Any]:
    with SessionLocal() as db:
        for k, v in patch.items():
            if k not in DEFAULT_SETTINGS:
                continue
            row = db.get(AppSettings, k)
            if row:
                row.value_json = json.dumps(v)
            else:
                db.add(AppSettings(key=k, value_json=json.dumps(v)))
        db.commit()
    return get_all_settings()


def get_recent_topics(limit: int = 100) -> List[str]:
    with SessionLocal() as db:
        rows = db.query(TopicHistory).order_by(desc(TopicHistory.created_at)).limit(limit).all()
        return [r.topic_title for r in rows]


def record_topic(
    topic_title: str,
    category: str,
    countries: List[str],
    era_year: Optional[int],
    project_id: str,
) -> None:
    norm = " ".join(topic_title.lower().split())
    with SessionLocal() as db:
        db.add(
            TopicHistory(
                normalized_title=norm,
                topic_title=topic_title,
                category=category,
                countries_json=json.dumps(countries),
                era_year=era_year,
                project_id=project_id,
            )
        )
        db.commit()
