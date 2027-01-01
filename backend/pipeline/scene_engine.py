"""Fast High-FPS Native Multi-Layer Scene Compositor (Mouths, Battle Clashes, Google Maps, Finale CTA)."""

from __future__ import annotations

import base64
import math
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.config import get_ffmpeg_path
from backend.pipeline.character_engine import (
    build_clash_badge_sprite,
    build_countryball_bodies,
    build_like_subscribe_sprite,
    render_character_frame,
)
from backend.pipeline.gemini_client import get_client
from backend.pipeline.map_engine import render_animated_map_frame, render_map_plate
from backend.pipeline.story_engine import SceneSpec, StoryScript


def _alpha_composite_bgr(dst_bgr: np.ndarray, src_bgra: np.ndarray, x: int, y: int) -> None:
    """Fast in-place alpha composite of BGRA sprite onto BGR frame with clipping."""
    fh, fw = dst_bgr.shape[:2]
    sh, sw = src_bgra.shape[:2]
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(fw, x + sw), min(fh, y + sh)
    if x0 >= x1 or y0 >= y1:
        return
    sx0, sy0 = x0 - x, y0 - y
    sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)
    roi_dst = dst_bgr[y0:y1, x0:x1]
    roi_src = src_bgra[sy0:sy1, sx0:sx1]
    alpha = roi_src[:, :, 3:4].astype(np.float32) / 255.0
    dst_bgr[y0:y1, x0:x1] = (roi_src[:, :, :3].astype(np.float32) * alpha + roi_dst.astype(np.float32) * (1.0 - alpha)).astype(np.uint8)


def _try_generate_ai_backdrop(theme: str, topic: str, out_path: Path, width: int, height: int) -> Optional[np.ndarray]:
    if out_path.exists():
        img = cv2.imread(str(out_path))
        if img is not None:
            return cv2.resize(img, (width, height), interpolation=cv2.INTER_CUBIC)
    try:
        client = get_client(api_version="v1beta", timeout_ms=120_000)
        img_size = "2K" if width >= 1440 else "1K"
        resp = client.interactions.create(
            model="gemini-nano-banana-3",
            input=(
                f"Atmospheric cinematic editorial documentary background texture for '{topic}', "
                f"theme '{theme}', subtle dark cartographic lighting, no text, no flags, no characters, clean negative space."
            ),
            response_modalities=["image"],
            generation_config={"thinking_level": "minimal"},
            response_format={"type": "image", "mime_type": "image/png", "aspect_ratio": "9:16", "image_size": img_size},
        )
        if getattr(resp, "output_image", None) and resp.output_image.data:
            out_path.write_bytes(base64.b64decode(resp.output_image.data))
            img = cv2.imread(str(out_path))
            if img is not None:
                return cv2.resize(img, (width, height), interpolation=cv2.INTER_CUBIC)
    except Exception:
        return None
    return None


def _build_procedural_backdrop(theme: str, width: int, height: int) -> np.ndarray:
    palettes = {
        "parchment_war_room": ((24, 30, 42), (48, 60, 82)),
        "midnight_atlas": ((12, 18, 34), (26, 44, 78)),
        "golden_empire": ((14, 18, 28), (38, 52, 74)),
        "cyber_geopolitics": ((10, 14, 24), (24, 48, 66)),
        "sunset_frontier": ((20, 16, 36), (52, 34, 68)),
        "deep_ocean_mystery": ((8, 16, 26), (18, 46, 68)),
    }
    c0, c1 = palettes.get(theme, palettes["midnight_atlas"])
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float32)
    dx = (xx - width * 0.5) / max(1.0, width * 0.5)
    dy = (yy - height * 0.42) / max(1.0, height * 0.55)
    dist = np.clip(np.sqrt(dx * dx + dy * dy), 0.0, 1.0)
    pure = np.zeros((height, width, 3), dtype=np.uint8)
    for ch in range(3):
        pure[:, :, ch] = np.clip(c1[ch] * (1.0 - dist) + c0[ch] * dist, 0, 255).astype(np.uint8)
    return pure


def _build_top_hud_sprite(topic_title: str, era_label: str, width: int) -> np.ndarray:
    """Pre-render top topic HUD pill once per job for zero per-frame PIL cost."""
    fs = max(20, width // 36)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", fs)
    except Exception:
        font = ImageFont.load_default()
    label = f"{era_label}  •  {topic_title}"
    if len(label) > 50:
        label = label[:47] + "..."
    dummy = Image.new("RGBA", (10, 10))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bw, bh = tw + 44, th + 24
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([2, 2, bw - 2, bh - 2], radius=14, fill=(10, 15, 28, 215), outline=(56, 189, 248, 185), width=2)
    draw.text((22, 11 - bbox[1] * 0.2), label, font=font, fill=(241, 245, 249, 255))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)


def _audio_rms_envelope(wav_path: Path, total_frames: int, fps: int) -> np.ndarray:
    import soundfile as sf

    data, sr = sf.read(str(wav_path), dtype="float32")
    if data.ndim > 1:
        data = data.mean(axis=1)
    env = np.zeros(total_frames, dtype=np.float32)
    samples_per_frame = max(1, int(sr / fps))
    for i in range(total_frames):
        s0 = i * samples_per_frame
        s1 = min(len(data), s0 + samples_per_frame)
        if s1 > s0:
            env[i] = float(np.sqrt(np.mean(data[s0:s1] ** 2)))
    peak = max(1e-5, float(np.percentile(env, 95)))
    return np.clip(env / peak, 0.0, 1.0)


def render_scenes_to_raw_mp4(
    script: StoryScript,
    scene_timings: List[Tuple[float, float]],
    narration_wav: Path,
    work_dir: Path,
    width: int,
    height: int,
    render_fps: int,
    enable_ai_backdrops: bool = False,
    progress_cb: Optional[Callable[[int, str], None]] = None,
) -> Path:
    """Fast native-resolution Countryball + Google-Maps-style scene compositor streaming directly to FFmpeg."""
    assets_dir = work_dir / "render_cache"
    assets_dir.mkdir(parents=True, exist_ok=True)

    ball_px = max(220, int(width * 0.34))
    all_isos = [e.iso2 for e in script.character_bible] + [a.iso2 for s in script.scenes for a in s.actors]
    bodies = build_countryball_bodies(all_isos, assets_dir, ball_px)

    backdrops: Dict[str, np.ndarray] = {}
    map_plates: Dict[int, Tuple[Any, ...]] = {}

    for sc in script.scenes:
        if sc.backdrop_theme not in backdrops:
            ai_bg = None
            if enable_ai_backdrops:
                ai_bg = _try_generate_ai_backdrop(
                    sc.backdrop_theme,
                    script.topic_title,
                    assets_dir / f"ai_bg_{sc.backdrop_theme}.png",
                    width,
                    height,
                )
            backdrops[sc.backdrop_theme] = ai_bg if ai_bg is not None else _build_procedural_backdrop(sc.backdrop_theme, width, height)

        map_plates[sc.scene_index] = render_map_plate(
            sc.map_spec,
            script.is_historical,
            width,
            height,
            theme=sc.backdrop_theme,
            scene_type=sc.scene_type,
        )

    hud_sprite = _build_top_hud_sprite(script.topic_title, script.era_label, width)
    clash_sprite = build_clash_badge_sprite(max(130, int(width * 0.22)), "CLASH!")
    boom_sprite = build_clash_badge_sprite(max(140, int(width * 0.24)), "BOOM!")
    like_sub_sprite = build_like_subscribe_sprite(width)

    total_duration = scene_timings[-1][1]
    total_frames = max(1, int(math.ceil(total_duration * render_fps)))
    energy_env = _audio_rms_envelope(narration_wav, total_frames, render_fps)

    raw_video_path = work_dir / "video_silent_native.mp4"
    ffmpeg_exe = get_ffmpeg_path()
    cmd = [
        ffmpeg_exe,
        "-y",
        "-f", "rawvideo",
        "-vcodec", "rawvideo",
        "-pix_fmt", "bgr24",
        "-s", f"{width}x{height}",
        "-r", str(render_fps),
        "-i", "-",
        "-c:v", "libx264",
        "-preset", "ultrafast",
        "-crf", "15",
        "-pix_fmt", "yuv420p",
        str(raw_video_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    prev_frame: Optional[np.ndarray] = None
    last_scene_idx = -1
    transition_frames = max(1, int(render_fps * 0.22))
    trans_left = 0
    sprite_cache: Dict[tuple, np.ndarray] = {}

    try:
        for frame_idx in range(total_frames):
            t = frame_idx / float(render_fps)
            scene_pos = 0
            for idx, (s0, s1) in enumerate(scene_timings):
                if s0 <= t < s1 or idx == len(scene_timings) - 1:
                    scene_pos = idx
                    break
            sc: SceneSpec = script.scenes[scene_pos]
            s0, s1 = scene_timings[scene_pos]
            sc_dur = max(0.2, s1 - s0)
            sc_prog = max(0.0, min(1.0, (t - s0) / sc_dur))

            if scene_pos != last_scene_idx:
                if last_scene_idx != -1:
                    trans_left = transition_frames
                last_scene_idx = scene_pos

            if sc.scene_index in map_plates:
                plate_bundle = map_plates[sc.scene_index]
                clarif = plate_bundle[1]
                frame = render_animated_map_frame(plate_bundle, sc.map_spec, clarif, sc_prog, width, height)
                if sc.scene_type != "animated_map":
                    stage_top = int(height * 0.56)
                    grad_h = height - stage_top
                    alpha_grad = np.linspace(0.0, 0.42, grad_h, dtype=np.float32)[:, None, None]
                    stage_tint = np.array([22, 16, 12], dtype=np.float32)[None, None, :]
                    roi = frame[stage_top:height, :].astype(np.float32)
                    frame[stage_top:height, :] = np.clip(roi * (1.0 - alpha_grad) + stage_tint * alpha_grad, 0, 255).astype(np.uint8)
            else:
                frame = backdrops[sc.backdrop_theme].copy()

            is_fight = sc.scene_type == "battle_clash" or (
                len(sc.actors) >= 2 and (sc.sfx_cue == "cannon" or any(a.expression == "angry" for a in sc.actors))
            )

            stage_y = int(height * (0.72 if sc.scene_type != "animated_map" else 0.75))
            speak_energy = float(energy_env[frame_idx])
            mouth_bucket = round(min(1.0, speak_energy * 1.15), 1)
            if mouth_bucket < 0.2:
                mouth_bucket = 0.0
            elif mouth_bucket < 0.5:
                mouth_bucket = 0.4
            else:
                mouth_bucket = 0.85

            n_actors = len(sc.actors)
            for a_i, actor in enumerate(sc.actors):
                body = bodies.get(actor.iso2)
                if body is None:
                    body = next(iter(bodies.values()))

                if actor.position == "left" or (n_actors == 2 and a_i == 0 and actor.position == "center"):
                    ax = int(width * 0.27)
                    look = 0.65
                    side_sign = 1
                elif actor.position == "right" or (n_actors == 2 and a_i == 1 and actor.position == "center"):
                    ax = int(width * 0.73)
                    look = -0.65
                    side_sign = -1
                else:
                    ax = int(width * 0.50)
                    look = math.sin(t * 1.4) * 0.35
                    side_sign = 0

                enter_t = min(1.0, (t - s0) / 0.32)
                enter_ease = 1.0 - (1.0 - enter_t) ** 3
                offset_x = 0
                if actor.action == "slide_in":
                    offset_x = int((1.0 - enter_ease) * (-width * 0.35 if ax < width * 0.5 else width * 0.35))

                # Fight lunge & clash recoil physics!
                if is_fight and side_sign != 0:
                    clash_wave = max(0.0, math.sin(sc_prog * math.pi * 2.0))
                    offset_x += int(side_sign * clash_wave * (width * 0.13))

                bounce_amp = int(ball_px * (0.045 + 0.085 * speak_energy))
                if actor.action == "hop":
                    hop = abs(math.sin(t * 6.5 + a_i)) * bounce_amp * 1.4
                elif actor.action == "shake" or is_fight:
                    hop = abs(math.sin(t * 9.0 + a_i)) * bounce_amp + math.sin(t * 26.0) * ball_px * 0.02
                    offset_x += int(math.cos(t * 28.0) * ball_px * 0.02)
                else:
                    hop = abs(math.sin(t * 5.2 + a_i * 0.8)) * bounce_amp

                sy_scale = 1.0 + 0.06 * speak_energy * math.sin(t * 12.0)
                sx_scale = 1.0 / math.sqrt(max(0.75, sy_scale))
                target_scale = actor.scale * (0.76 if sc.scene_type == "animated_map" else 1.0)

                is_blinking = 2.95 < ((t + a_i * 0.7) % 3.2) < 3.09
                show_tag = actor.speech_tag if sc_prog > 0.18 else None
                look_bucket = round(look, 1)
                cache_key = (actor.iso2, actor.expression, actor.accessory, is_blinking, look_bucket, mouth_bucket, show_tag)
                sprite = sprite_cache.get(cache_key)
                if sprite is None:
                    sprite = render_character_frame(
                        body,
                        expression=actor.expression,
                        accessory=actor.accessory,
                        t_sec=3.0 if is_blinking else 0.5,
                        look_dir=look_bucket,
                        speech_tag=show_tag,
                        mouth_open=mouth_bucket,
                    )
                    if len(sprite_cache) > 512:
                        sprite_cache.clear()
                    sprite_cache[cache_key] = sprite

                sw = max(32, int(sprite.shape[1] * target_scale * sx_scale))
                sh = max(32, int(sprite.shape[0] * target_scale * sy_scale))
                sprite_resized = cv2.resize(sprite, (sw, sh), interpolation=cv2.INTER_LINEAR)

                sh_rx = max(20, int(ball_px * 0.42 * target_scale))
                sh_ry = max(8, int(sh_rx * 0.22))
                cv2.ellipse(frame, (ax + offset_x, stage_y + int(ball_px * 0.06)), (sh_rx, sh_ry), 0, 0, 360, (14, 18, 28), -1, cv2.LINE_AA)

                draw_x = ax + offset_x - sw // 2
                draw_y = stage_y - sh + int(ball_px * 0.05) - int(hop)
                _alpha_composite_bgr(frame, sprite_resized, draw_x, draw_y)

            # Battle impact shockwave + comic clash starburst during fights
            if is_fight:
                pulse_hit = abs(math.sin(sc_prog * math.pi * 2.0))
                if pulse_hit > 0.35:
                    cx_hit = width // 2
                    cy_hit = stage_y - int(ball_px * 0.48)
                    ring_r = int(ball_px * (0.25 + 0.45 * pulse_hit))
                    cv2.circle(frame, (cx_hit, cy_hit), ring_r, (35, 165, 255), max(3, width // 220), cv2.LINE_AA)
                    badge = boom_sprite if sc.sfx_cue == "cannon" else clash_sprite
                    _alpha_composite_bgr(frame, badge, cx_hit - badge.shape[1] // 2, cy_hit - badge.shape[0] // 2)

            # Top HUD (cached sprite)
            _alpha_composite_bgr(frame, hud_sprite, (width - hud_sprite.shape[1]) // 2, int(height * 0.025))

            # Final 2.8 seconds: animated LIKE & SUBSCRIBE pill callout!
            if (total_duration - t) <= 2.8:
                pop_t = min(1.0, (t - max(0.0, total_duration - 2.8)) / 0.25)
                pop_scale = 0.85 + 0.15 * math.sin(pop_t * math.pi * 0.5)
                lw_s = max(60, int(like_sub_sprite.shape[1] * pop_scale))
                lh_s = max(24, int(like_sub_sprite.shape[0] * pop_scale))
                ls_resized = cv2.resize(like_sub_sprite, (lw_s, lh_s), interpolation=cv2.INTER_LINEAR)
                _alpha_composite_bgr(frame, ls_resized, (width - lw_s) // 2, int(height * 0.145))

            if trans_left > 0 and prev_frame is not None:
                alpha = 1.0 - (trans_left / float(transition_frames))
                frame = cv2.addWeighted(frame, alpha, prev_frame, 1.0 - alpha, 0)
                trans_left -= 1

            prev_frame = frame
            proc.stdin.write(frame.tobytes())

            if progress_cb and frame_idx % max(1, total_frames // 20) == 0:
                pct = int((frame_idx / float(total_frames)) * 100)
                progress_cb(pct, f"Rendering scene frame {frame_idx}/{total_frames} ({width}x{height} @ {render_fps} FPS)")

        proc.stdin.close()
        stderr_out = proc.stderr.read().decode("utf-8", errors="replace") if proc.stderr else ""
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg raw frame encoding failed (code {ret}): {stderr_out[-600:]}")
    finally:
        if proc.stdin and not proc.stdin.closed:
            proc.stdin.close()

    return raw_video_path
