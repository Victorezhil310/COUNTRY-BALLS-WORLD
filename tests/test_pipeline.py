"""End-to-end verification tests for Country World AI Shorts Studio."""

from __future__ import annotations

import asyncio
import shutil
from pathlib import Path

import cv2
import httpx
import numpy as np
import pytest
import soundfile as sf

from backend.config import DATA_DIR, RESOLUTION_MAP
from backend.database import init_db
from backend.main import app
from backend.pipeline.audio_engine import mix_audio_tracks
from backend.pipeline.fact_checker import verify_and_normalize_script
from backend.pipeline.qa_engine import verify_final_video
from backend.pipeline.render_engine import generate_thumbnail, render_final_mp4
from backend.pipeline.scene_engine import render_scenes_to_raw_mp4
from backend.pipeline.story_engine import (
    CountryEntity,
    MapMarker,
    MapRoute,
    MapSpec,
    SceneActor,
    SceneSpec,
    StoryScript,
)
from backend.pipeline.subtitle_engine import generate_subtitles
from backend.pipeline.tts_engine import synthesize_narration_tracks


@pytest.fixture(scope="session")
def test_work_dir() -> Path:
    d = DATA_DIR / "test_e2e_run"
    if d.exists():
        shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True, exist_ok=True)
    yield d
    shutil.rmtree(d, ignore_errors=True)


def test_api_endpoints_and_honest_missing_key_error():
    init_db()

    async def _run():
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            r_health = await client.get("/api/health")
            assert r_health.status_code == 200
            assert r_health.json()["ok"] is True

            r_caps = await client.get("/api/capabilities")
            assert r_caps.status_code == 200
            caps = r_caps.json()
            assert caps["ffmpeg_available"] is True
            assert caps["geo_maps_ready"] is True
            assert caps["flag_svgs_count"] >= 200
            assert "ta" in caps["supported_dub_languages"]

            r_yt = await client.get("/api/youtube/status")
            assert r_yt.status_code == 200
            assert r_yt.json()["connected"] is False
            assert caps["zero_key_ready"] is True

            # Invalid resolution must still return an honest 400
            r_bad = await client.post(
                "/api/generate",
                json={"resolution": "8K_INVALID", "fps": 60, "duration_target": 30, "auto_upload": False},
            )
            assert r_bad.status_code == 400

    asyncio.run(_run())


def test_audio_mixer_pads_music_that_is_one_sample_short(tmp_path: Path, monkeypatch):
    from backend.pipeline import audio_engine

    sample_count = 12001
    narration_path = tmp_path / "narration.wav"
    sf.write(narration_path, np.zeros(sample_count, dtype=np.float32), 48000)
    monkeypatch.setattr(
        audio_engine,
        "_synthesize_procedural_music",
        lambda mood, duration_sec, sr: np.zeros((sample_count - 1, 2), dtype=np.float32),
    )

    mixed_path, engine = mix_audio_tracks(
        narration_path,
        [],
        [],
        "cinematic",
        "Test topic",
        tmp_path,
        enable_music=True,
        music_preference="procedural",
    )

    mixed_audio, sample_rate = sf.read(mixed_path, dtype="float32")
    assert engine == "procedural_studio_audio"
    assert sample_rate == 48000
    assert len(mixed_audio) == sample_count


def test_vercel_preview_serves_ui_and_explicitly_disables_generation(monkeypatch):
    from backend import config
    from backend import main as main_module

    monkeypatch.setattr(config, "IS_VERCEL", True)
    monkeypatch.setattr(main_module, "IS_VERCEL", True)

    async def _run():
        import httpx

        transport = httpx.ASGITransport(app=main_module.app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver") as client:
            assert (await client.get("/")).status_code == 200
            assert (await client.get("/static/app.js")).status_code == 200

            capabilities = (await client.get("/api/capabilities")).json()
            assert capabilities["generation_available"] is False
            assert capabilities["storage_persistent"] is False
            assert capabilities["story_engine"]["available"] is False

            response = await client.post("/api/generate", json={})
            assert response.status_code == 503
            assert "disabled on this Vercel UI deployment" in response.json()["detail"]

    asyncio.run(_run())


def test_builtin_zero_key_story_durations_and_metadata():
    from backend.pipeline.builtin_story_engine import generate_builtin_story
    from backend.pipeline.metadata_engine import generate_youtube_metadata

    for dur in (15, 30, 60, 120, 180, 300):
        sc = generate_builtin_story(dur)
        fc = verify_and_normalize_script(sc)
        assert fc.passed is True
        assert len(sc.scenes) >= 3
        assert "subscribe" in sc.scenes[-1].narration.lower()
        if dur >= 120:
            assert len(sc.scenes) >= 8
        meta = generate_youtube_metadata(sc)
        assert "#Shorts" in meta.title
        assert len(meta.title) <= 100


def test_full_av_countryball_historical_map_render_pipeline(test_work_dir: Path):
    """Test real rendering of Countryballs, 1815 historical map, TTS, SRT/ASS, music, MP4, thumbnail, and QA."""
    script = StoryScript(
        topic_title="Napoleon's 1815 Waterloo Gamble",
        topic_category="Famous Historical Battles",
        era_year=1815,
        is_historical=True,
        era_label="c. 1815 Napoleonic Era",
        music_mood="dramatic",
        character_bible=[
            CountryEntity(
                name="France",
                iso2="fr",
                historical_name="French Empire",
                personality="ambitious",
                accessory="beret",
            ),
            CountryEntity(
                name="United Kingdom",
                iso2="United Kingdom",  # intentionally test alias normalization -> gb
                personality="stoic",
                accessory="tophat",
            ),
        ],
        scenes=[
            SceneSpec(
                scene_index=0,
                scene_type="battle_clash",
                narration="In June 1815, France marched north toward Belgium for one final gamble!",
                mood="dramatic",
                sfx_cue="cannon",
                backdrop_theme="parchment_war_room",
                actors=[
                    SceneActor(
                        country_name="France",
                        iso2="fr",
                        expression="angry",
                        action="hop",
                        position="left",
                        speech_tag="Vive l'Empereur!",
                    ),
                    SceneActor(
                        country_name="United Kingdom",
                        iso2="gb",
                        expression="heroic",
                        action="idle",
                        position="right",
                        speech_tag="Hold the ridge!",
                    ),
                ],
                map_spec=MapSpec(
                    enabled=True,
                    map_era_year=1815,
                    focus_countries=["France", "United Kingdom"],
                    center_lat=50.5,
                    center_lon=4.3,
                    zoom_level=3.6,
                    zoom_target=4.6,
                    markers=[MapMarker(label="Waterloo", lat=50.68, lon=4.41, kind="battle")],
                    route=MapRoute(
                        from_lat=48.85,
                        from_lon=2.35,
                        to_lat=50.68,
                        to_lon=4.41,
                        label="1815 March",
                        style="battle",
                    ),
                    border_clarification="Historical Borders • c. 1815",
                ),
                highlight_keywords=["1815", "France", "gamble"],
            ),
            SceneSpec(
                scene_index=1,
                scene_type="countryball_dialogue",
                narration="Rain turned the battlefield to mud, slowing Napoleon's cannons and sealing Europe's borders.",
                mood="cinematic",
                sfx_cue="cannon",
                backdrop_theme="midnight_atlas",
                actors=[
                    SceneActor(
                        country_name="France",
                        iso2="fr",
                        expression="shocked",
                        action="shake",
                        position="center",
                        speech_tag="Mud?!",
                    )
                ],
                map_spec=MapSpec(
                    enabled=False,
                    map_era_year=1815,
                    border_clarification="Historical Borders • c. 1815",
                ),
                highlight_keywords=["mud", "Napoleon's", "borders"],
            ),
        ],
        fact_check_summary="Verified dates of Battle of Waterloo (18 June 1815) and 1815 Congress of Vienna era borders.",
        distinction_note="Historical events verified; Countryball dialogue dramatized for storytelling.",
        sources=[{"title": "Battle of Waterloo - Wikipedia", "url": "https://en.wikipedia.org/wiki/Battle_of_Waterloo"}],
    )

    fc = verify_and_normalize_script(script)
    assert fc.passed is True
    assert fc.normalized_flags["United Kingdom"] == "gb"

    # 1. TTS + WordBoundary
    scenes_text = [(s.scene_index, s.narration, s.mood) for s in script.scenes]
    nar_wav, timings, words = synthesize_narration_tracks(scenes_text, test_work_dir, language="en", tts_preference="edge")
    assert nar_wav.exists()
    assert len(timings) == 2
    assert len(words) > 5

    # 2. Captions (SRT + ASS)
    w, h = RESOLUTION_MAP["720p"]
    hl_map = {s.scene_index: s.highlight_keywords for s in script.scenes}
    srt_path, ass_path = generate_subtitles(
        nar_wav,
        [(s.scene_index, s.narration) for s in script.scenes],
        timings,
        hl_map,
        words,
        test_work_dir,
        w,
        h,
        language="en",
    )
    assert srt_path.exists() and ass_path.exists()

    # 3. Procedural Music + Foley SFX mix
    mixed_wav, m_engine = mix_audio_tracks(
        nar_wav,
        timings,
        [s.sfx_cue for s in script.scenes],
        script.music_mood,
        script.topic_title,
        test_work_dir,
        enable_music=True,
        music_preference="procedural",
    )
    assert mixed_wav.exists()
    assert m_engine == "procedural_studio_audio"

    # 4. Native Scene Render (720p @ 30 FPS)
    silent_mp4 = render_scenes_to_raw_mp4(
        script,
        timings,
        nar_wav,
        test_work_dir,
        w,
        h,
        render_fps=30,
        enable_ai_backdrops=False,
    )
    assert silent_mp4.exists()

    # 5. Final MP4 + Burned Captions
    final_mp4 = test_work_dir / "final_waterloo.mp4"
    render_final_mp4(
        silent_mp4,
        mixed_wav,
        ass_path,
        final_mp4,
        target_fps=30,
        native_render_fps=30,
        codec="h264",
        burn_captions=True,
    )
    assert final_mp4.exists()

    # 6. QA Check (verifies non-clipped audio + valid resolution/FPS/SRT)
    qa = verify_final_video(final_mp4, mixed_wav, srt_path, w, h, 30)
    assert qa["passed"] is True
    assert qa["width"] == 720
    assert qa["height"] == 1280
    assert qa["srt_entries"] >= 2
    assert 0.01 < qa["audio_rms"] < 0.45

    # Extract fight scene frame and finale frame for visual inspection
    cap = cv2.VideoCapture(str(final_mp4))
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(qa["frame_count"] * 0.22)))
    ok, sample_frm = cap.read()
    assert ok and sample_frm is not None
    cv2.imwrite(
        r"C:\Users\TAJ PC\.gemini\antigravity\brain\19eb61da-a426-48ea-bf1d-4e9f37880af9\scratch\fight_mouth_frame.png",
        sample_frm,
    )
    cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(qa["frame_count"] * 0.88)))
    ok2, finale_frm = cap.read()
    cap.release()
    assert ok2 and finale_frm is not None
    cv2.imwrite(
        r"C:\Users\TAJ PC\.gemini\antigravity\brain\19eb61da-a426-48ea-bf1d-4e9f37880af9\scratch\finale_like_sub_frame.png",
        finale_frm,
    )

    # 7. Thumbnail Generation
    thumb = test_work_dir / "thumb.png"
    generate_thumbnail(script, "Napoleon's 1815 Mistake #Shorts", thumb)
    assert thumb.exists()
    img = cv2.imread(str(thumb))
    assert img is not None and img.shape[0] == 1920 and img.shape[1] == 1080
