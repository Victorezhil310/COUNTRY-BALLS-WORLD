"""Focused tests for the Vercel gateway and public Render safeguards."""

from __future__ import annotations

import asyncio

import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import database


def test_proxy_fails_closed_without_a_valid_render_backend(monkeypatch):
    from backend.vercel_proxy import app

    monkeypatch.delenv("RENDER_BACKEND_URL", raising=False)
    monkeypatch.setenv("RENDER_PROXY_TOKEN", "test-token")

    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.get("/api/health")
            assert response.status_code == 503
            assert "RENDER_BACKEND_URL" in response.json()["detail"]

    asyncio.run(_run())


def test_public_generation_quota_is_atomic_and_enforces_both_limits(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'quota.db'}")
    database.Base.metadata.create_all(engine)
    monkeypatch.setattr(database, "ENGINE", engine)

    args = {"per_client_limit": 1, "global_limit": 2, "active_limit": 2}
    assert database.reserve_public_generation("network-a", **args)[0] is True
    assert database.reserve_public_generation("network-a", **args)[0] is False
    assert database.reserve_public_generation("network-b", **args)[0] is True
    assert database.reserve_public_generation("network-c", **args)[0] is False


def test_public_api_blocks_paid_settings_and_disables_youtube(monkeypatch):
    from backend import main

    monkeypatch.setattr(main, "IS_PUBLIC_DEPLOYMENT", True)

    async def _run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            paid_setting = await client.put(
                "/api/settings",
                json={"tts_preference": "gemini"},
            )
            assert paid_setting.status_code == 400

            youtube_status = await client.get("/api/youtube/status")
            assert youtube_status.status_code == 200
            assert youtube_status.json()["disabled"] is True
            assert youtube_status.json()["connected"] is False

    asyncio.run(_run())


def test_retry_does_not_enqueue_a_project_twice(monkeypatch, tmp_path):
    from backend.pipeline import orchestrator

    engine = create_engine(f"sqlite:///{tmp_path / 'retry.db'}")
    database.Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine)
    with test_sessions() as session:
        session.add(database.Project(id="0123456789ab", status="queued"))
        session.commit()
    monkeypatch.setattr(orchestrator, "SessionLocal", test_sessions)

    with pytest.raises(RuntimeError, match="already queued or running"):
        orchestrator.retry_generation("0123456789ab")


def test_startup_marks_queued_and_running_jobs_retryable(monkeypatch, tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'recovery.db'}")
    database.Base.metadata.create_all(engine)
    test_sessions = sessionmaker(bind=engine)
    with test_sessions() as session:
        session.add_all(
            [
                database.Project(id="0123456789ab", status="queued"),
                database.Project(id="abcdef012345", status="running"),
            ]
        )
        session.commit()

    monkeypatch.setattr(database, "ENGINE", engine)
    monkeypatch.setattr(database, "SessionLocal", test_sessions)
    database.init_db()

    with test_sessions() as session:
        projects = session.query(database.Project).order_by(database.Project.id).all()
        assert [project.status for project in projects] == ["failed", "failed"]
        assert all("Click Retry" in project.error_message for project in projects)


def test_render_api_requires_the_gateway_token(monkeypatch):
    from backend import main

    monkeypatch.setattr(main, "IS_RENDER", True)
    monkeypatch.setattr(main, "RENDER_PROXY_TOKEN", "test-token")

    async def _run():
        transport = httpx.ASGITransport(app=main.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            blocked = await client.get("/api/settings")
            assert blocked.status_code == 403

            allowed = await client.get(
                "/api/settings",
                headers={"x-render-proxy-token": "test-token"},
            )
            assert allowed.status_code == 200

            monkeypatch.setattr(main, "IS_PUBLIC_DEPLOYMENT", True)
            public_media = await client.get("/api/projects/0123456789ab/video")
            assert public_media.status_code == 404
            public_project_data = await client.get("/api/projects/0123456789ab")
            assert public_project_data.status_code == 403

    asyncio.run(_run())
