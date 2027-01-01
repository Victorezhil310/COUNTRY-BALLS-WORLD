"""Final MP4 Video Rendering (H.264/H.265, Frame Interpolation 90/120 FPS, Burned Captions) & Thumbnail Engine."""

from __future__ import annotations

import base64
import subprocess
from pathlib import Path
from typing import Optional

from playwright.sync_api import sync_playwright

from backend.config import FLAGS_DIR, get_ffmpeg_path
from backend.pipeline.character_engine import HISTORICAL_FLAG_SVGS
from backend.pipeline.story_engine import StoryScript


def render_final_mp4(
    silent_video: Path,
    mixed_audio: Path,
    ass_captions: Optional[Path],
    output_mp4: Path,
    target_fps: int,
    native_render_fps: int,
    codec: str = "h264",
    burn_captions: bool = True,
) -> Path:
    """Assemble final MP4 with optional optical-flow interpolation (90/120 FPS) and burned-in ASS captions."""
    ffmpeg = get_ffmpeg_path()

    filters = []
    if target_fps > native_render_fps:
        # True motion-compensated frame interpolation for 90 / 120 FPS
        filters.append(f"minterpolate=fps={target_fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")

    if burn_captions and ass_captions and ass_captions.exists():
        # Escape Windows path for FFmpeg libass filter: C\:/path/to/file.ass
        ass_escaped = ass_captions.resolve().as_posix().replace(":", r"\:")
        filters.append(f"ass='{ass_escaped}'")

    cmd = [ffmpeg, "-y", "-i", str(silent_video), "-i", str(mixed_audio)]
    if filters:
        cmd.extend(["-vf", ",".join(filters)])

    if codec.lower() == "h265":
        cmd.extend(["-c:v", "libx265", "-preset", "fast", "-crf", "20", "-tag:v", "hvc1"])
    else:
        cmd.extend(["-c:v", "libx264", "-profile:v", "high", "-level", "4.1", "-preset", "fast", "-crf", "18"])

    cmd.extend([
        "-r", str(target_fps),
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        "-b:a", "192k",
        "-ar", "48000",
        "-shortest",
        "-movflags", "+faststart",
        str(output_mp4),
    ])

    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg final render failed: {res.stderr[-800:]}")
    return output_mp4


def generate_thumbnail(
    script: StoryScript,
    seo_title: str,
    out_png: Path,
) -> Path:
    """Render a crisp 1080x1920 high-CTR YouTube Shorts thumbnail via Playwright Chromium."""
    primary = script.character_bible[0] if script.character_bible else None
    secondary = script.character_bible[1] if len(script.character_bible) > 1 else None

    def flag_uri(iso2: str) -> str:
        c = (iso2 or "un").lower()
        if c in HISTORICAL_FLAG_SVGS:
            raw = HISTORICAL_FLAG_SVGS[c].encode("utf-8")
        else:
            p = FLAGS_DIR / f"{c}.svg"
            if not p.exists():
                p = FLAGS_DIR / "un.svg"
            raw = p.read_bytes()
        return f"data:image/svg+xml;base64,{base64.b64encode(raw).decode('ascii')}"

    ball1_html = ""
    if primary:
        ball1_html = f"""
        <div class="ball main-ball">
          <img src="{flag_uri(primary.iso2)}" alt="{primary.name}"/>
          <div class="shade"></div>
          <div class="eyes"><span class="eye"></span><span class="eye"></span></div>
        </div>"""

    ball2_html = ""
    if secondary:
        ball2_html = f"""
        <div class="ball side-ball">
          <img src="{flag_uri(secondary.iso2)}" alt="{secondary.name}"/>
          <div class="shade"></div>
          <div class="eyes"><span class="eye"></span><span class="eye"></span></div>
        </div>"""

    headline = seo_title.replace("#Shorts", "").strip()
    if len(headline) > 58:
        headline = headline[:55] + "..."

    html = f"""<!doctype html>
    <html><head><meta charset="utf-8"><style>
      *{{box-sizing:border-box;margin:0;padding:0}}
      body{{
        width:1080px;height:1920px;overflow:hidden;
        background:radial-gradient(circle at 50% 38%, #1e3a8a 0%, #0b1224 62%, #050814 100%);
        font-family:'Segoe UI',Arial,sans-serif;color:#fff;position:relative;
      }}
      .grid{{
        position:absolute;inset:0;
        background-image:linear-gradient(rgba(56,189,248,0.10) 2px, transparent 2px),linear-gradient(90deg, rgba(56,189,248,0.10) 2px, transparent 2px);
        background-size:90px 90px;
      }}
      .era{{
        position:absolute;top:110px;left:50%;transform:translateX(-50%);
        background:rgba(15,23,42,0.88);border:3px solid #facc15;border-radius:999px;
        padding:18px 44px;font-size:36px;font-weight:800;color:#fef08a;letter-spacing:1.5px;text-transform:uppercase;
        box-shadow:0 12px 40px rgba(0,0,0,0.55);white-space:nowrap;
      }}
      .title{{
        position:absolute;top:250px;left:70px;right:70px;text-align:center;
        font-size:88px;font-weight:900;line-height:1.08;letter-spacing:-1px;
        text-shadow:0 8px 0 #020617, 0 18px 40px rgba(0,0,0,0.8);
        color:#ffffff;
      }}
      .stage{{position:absolute;left:0;right:0;bottom:290px;height:760px;display:flex;align-items:center;justify-content:center;gap:50px;}}
      .ball{{position:relative;border-radius:50%;overflow:hidden;border:12px solid #090d16;box-shadow:0 36px 90px rgba(0,0,0,0.75);}}
      .main-ball{{width:520px;height:520px;}}
      .side-ball{{width:380px;height:380px;transform:translateY(50px);}}
      .ball img{{width:100%;height:100%;object-fit:fill;}}
      .shade{{position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle at 30% 26%, rgba(255,255,255,0.34), rgba(0,0,0,0) 56%), radial-gradient(circle at 68% 72%, rgba(0,0,0,0) 48%, rgba(0,0,0,0.55) 100%);}}
      .eyes{{position:absolute;top:34%;left:50%;transform:translateX(-50%);display:flex;gap:54px;}}
      .eye{{width:72px;height:96px;border-radius:50%;background:#fff;border:9px solid #090d16;position:relative;}}
      .side-ball .eyes{{gap:36px;}}
      .side-ball .eye{{width:54px;height:72px;border-width:7px;}}
      .eye::after{{content:'';position:absolute;width:24px;height:24px;border-radius:50%;background:#090d16;top:38%;left:38%;}}
      .badge{{
        position:absolute;bottom:110px;left:50%;transform:translateX(-50%);
        background:linear-gradient(135deg,#06b6d4,#3b82f6);color:#fff;
        font-size:40px;font-weight:900;padding:22px 56px;border-radius:24px;
        box-shadow:0 16px 45px rgba(6,182,212,0.45);letter-spacing:1px;
      }}
    </style></head><body>
      <div class="grid"></div>
      <div class="era">{script.era_label}</div>
      <div class="title">{headline}</div>
      <div class="stage">{ball1_html}{ball2_html}</div>
      <div class="badge">{script.topic_category.upper()}</div>
    </body></html>"""

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1920}, device_scale_factor=1)
        page.set_content(html, wait_until="load")
        page.screenshot(path=str(out_png))
        browser.close()

    return out_png
