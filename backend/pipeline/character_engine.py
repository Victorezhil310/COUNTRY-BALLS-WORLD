"""Countryball Character Consistency, 3D Spherical Flags, Animated Mouths, and Fight VFX Engine."""

from __future__ import annotations

import base64
import math
from pathlib import Path
from typing import Dict, Optional

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

from backend.config import FLAGS_DIR

HISTORICAL_FLAG_SVGS: Dict[str, str] = {
    "empire_roman": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#8b0000"/>
      <rect x="24" y="24" width="592" height="432" fill="none" stroke="#d4af37" stroke-width="18"/>
      <circle cx="320" cy="240" r="128" fill="none" stroke="#d4af37" stroke-width="14"/>
      <text x="320" y="268" text-anchor="middle" font-family="Georgia,serif" font-weight="bold" font-size="96" fill="#f6d365">SPQR</text>
    </svg>""",
    "empire_ottoman": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#c8102e"/>
      <circle cx="290" cy="240" r="112" fill="#ffffff"/>
      <circle cx="322" cy="240" r="90" fill="#c8102e"/>
      <polygon points="445,240 410,252 422,286 392,262 362,284 374,248 344,226 381,226 392,190 404,226" fill="#ffffff"/>
    </svg>""",
    "empire_mongol": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#1e3a8a"/>
      <circle cx="320" cy="260" r="95" fill="#fbbf24"/>
      <circle cx="320" cy="145" r="42" fill="#fbbf24"/>
      <polygon points="320,65 345,112 295,112" fill="#ef4444"/>
    </svg>""",
    "empire_ussr": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#cc0000"/>
      <circle cx="170" cy="140" r="64" fill="none" stroke="#ffd700" stroke-width="20"/>
      <rect x="135" y="95" width="70" height="26" transform="rotate(-35 170 108)" fill="#ffd700"/>
      <polygon points="170,42 178,66 204,66 183,81 191,105 170,90 149,105 157,81 136,66 162,66" fill="#ffd700"/>
    </svg>""",
    "empire_byzantine": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#6b0f1a"/>
      <rect x="285" y="40" width="70" height="400" fill="#eab308"/>
      <rect x="120" y="205" width="400" height="70" fill="#eab308"/>
      <circle cx="195" cy="125" r="32" fill="none" stroke="#eab308" stroke-width="14"/>
      <circle cx="445" cy="125" r="32" fill="none" stroke="#eab308" stroke-width="14"/>
      <circle cx="195" cy="355" r="32" fill="none" stroke="#eab308" stroke-width="14"/>
      <circle cx="445" cy="355" r="32" fill="none" stroke="#eab308" stroke-width="14"/>
    </svg>""",
    "empire_qing": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 480">
      <rect width="640" height="480" fill="#facc15"/>
      <circle cx="140" cy="120" r="52" fill="#dc2626"/>
      <path d="M180,340 Q320,160 490,260 Q360,380 200,360 Z" fill="#1d4ed8"/>
    </svg>""",
}


def _get_flag_data_uri(iso2: str) -> str:
    clean = (iso2 or "un").strip().lower()
    if clean in HISTORICAL_FLAG_SVGS:
        svg_bytes = HISTORICAL_FLAG_SVGS[clean].encode("utf-8")
    else:
        svg_path = FLAGS_DIR / f"{clean}.svg"
        if not svg_path.exists():
            svg_path = FLAGS_DIR / "un.svg"
        svg_bytes = svg_path.read_bytes()
    b64 = base64.b64encode(svg_bytes).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def _apply_spherical_flag_wrap(flag_bgr: np.ndarray, ball_px: int) -> np.ndarray:
    """Project a crisp flat flag onto a 3D sphere with anti-aliased comic outline and studio specular shading."""
    fh, fw = flag_bgr.shape[:2]
    outline = max(5, int(ball_px * 0.026))
    r = (ball_px - outline * 2) * 0.5
    cx = cy = ball_px * 0.5

    yy, xx = np.mgrid[0:ball_px, 0:ball_px].astype(np.float32)
    nx = (xx - cx) / max(1.0, r)
    ny = (yy - cy) / max(1.0, r)
    dist2 = nx * nx + ny * ny
    dist = np.sqrt(dist2)

    z = np.sqrt(np.clip(1.0 - dist2, 0.0, 1.0))
    theta = np.arctan2(nx, np.maximum(0.18, z)) / (math.pi * 0.5)
    phi = np.arctan2(ny, np.maximum(0.18, np.sqrt(np.clip(1.0 - ny * ny, 0.05, 1.0)))) / (math.pi * 0.5)

    map_x = np.clip((0.5 + theta * 0.52) * (fw - 1), 0, fw - 1).astype(np.float32)
    map_y = np.clip((0.5 + phi * 0.52) * (fh - 1), 0, fh - 1).astype(np.float32)
    warped = cv2.remap(flag_bgr, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)

    light_dot = np.clip((-0.42 * nx - 0.46 * ny + 0.78 * z), -1.0, 1.0)
    diffuse = 0.74 + 0.34 * np.clip(light_dot, 0.0, 1.0) - 0.22 * np.clip(-light_dot, 0.0, 1.0)
    hx = nx + 0.36
    hy = ny + 0.38
    spec = np.exp(-(hx * hx + hy * hy) * 7.5) * 0.34
    rim_ao = np.clip(0.56 + 0.44 * (z ** 0.45), 0.46, 1.0)

    lit = np.clip(warped.astype(np.float32) * (diffuse * rim_ao)[:, :, None] + (spec * 255.0)[:, :, None], 0, 255).astype(np.uint8)

    out = np.zeros((ball_px, ball_px, 4), dtype=np.uint8)
    out[:, :, :3] = lit

    px_dist = dist * r
    inner_r = r - outline * 0.45
    outer_r = r + outline * 0.55

    ink_color = np.array([12, 16, 28], dtype=np.float32)
    ring_alpha = np.clip((px_dist - inner_r) / 1.5, 0.0, 1.0) * (1.0 - np.clip((px_dist - outer_r) / 1.5, 0.0, 1.0))
    for c in range(3):
        out[:, :, c] = np.clip(out[:, :, c].astype(np.float32) * (1.0 - ring_alpha) + ink_color[c] * ring_alpha, 0, 255).astype(np.uint8)

    alpha = np.clip(1.0 - (px_dist - outer_r) / 1.5, 0.0, 1.0)
    out[:, :, 3] = (alpha * 255.0).astype(np.uint8)
    return out


def build_countryball_bodies(
    iso_codes: list[str],
    cache_dir: Path,
    ball_px: int,
) -> Dict[str, np.ndarray]:
    """Rasterize authentic SVG flags via Chromium and project them onto 3D spherical Countryball bodies."""
    cache_dir.mkdir(parents=True, exist_ok=True)
    bodies: Dict[str, np.ndarray] = {}
    missing: list[str] = []

    for code in sorted(set(iso_codes)):
        out_png = cache_dir / f"ball_v2_{code}_{ball_px}.png"
        if out_png.exists():
            img = cv2.imread(str(out_png), cv2.IMREAD_UNCHANGED)
            if img is not None:
                bodies[code] = img
                continue
        missing.append(code)

    if not missing:
        return bodies

    tex_w = max(512, int(ball_px * 1.35))
    tex_h = int(tex_w * 0.75)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": tex_w, "height": tex_h}, device_scale_factor=1)
        for code in missing:
            flag_uri = _get_flag_data_uri(code)
            html = f"""<!doctype html>
            <html><body style="margin:0;padding:0;width:{tex_w}px;height:{tex_h}px;overflow:hidden;background:#ffffff;">
              <img src="{flag_uri}" style="width:100%;height:100%;object-fit:fill;display:block;" />
            </body></html>"""
            page.set_content(html, wait_until="load")
            raw_flag_bytes = page.screenshot(type="png")
            raw_arr = np.frombuffer(raw_flag_bytes, dtype=np.uint8)
            flag_bgr = cv2.imdecode(raw_arr, cv2.IMREAD_COLOR)

            sphere_bgra = _apply_spherical_flag_wrap(flag_bgr, ball_px)
            out_png = cache_dir / f"ball_v2_{code}_{ball_px}.png"
            cv2.imwrite(str(out_png), sphere_bgra)
            bodies[code] = sphere_bgra
        browser.close()

    return bodies


def _draw_mouth(
    draw: ImageDraw.ImageDraw,
    expression: str,
    cx: float,
    cy: float,
    r: float,
    mouth_open: float,
) -> None:
    """Draw expressive animated speaking/emotion mouth below the Countryball eyes."""
    my = cy + r * 0.28
    mw = r * 0.24
    lw = max(3, int(r * 0.042))
    ink = (15, 20, 32, 255)

    if mouth_open > 0.16:
        # Audio-reactive speaking mouth with tongue highlight
        mh = r * (0.08 + 0.16 * min(1.0, mouth_open))
        mx0, my0, mx1, my1 = cx - mw * 0.85, my - mh * 0.45, cx + mw * 0.85, my + mh * 0.95
        draw.ellipse([mx0, my0, mx1, my1], fill=(125, 24, 42, 255), outline=ink, width=lw)
        # Tongue
        draw.chord([mx0 + mw * 0.22, my + mh * 0.05, mx1 - mw * 0.22, my1 - 2], start=0, end=180, fill=(244, 114, 138, 255))
        return

    if expression in ("happy", "heroic"):
        draw.chord([cx - mw, my - r * 0.06, cx + mw, my + r * 0.18], start=0, end=180, fill=(255, 255, 255, 245), outline=ink, width=lw)
    elif expression == "angry":
        # Fierce shouting / gritted combat mouth
        draw.rounded_rectangle([cx - mw * 0.9, my - r * 0.04, cx + mw * 0.9, my + r * 0.14], radius=int(r * 0.05), fill=(255, 255, 255, 245), outline=ink, width=lw)
        draw.line([(cx - mw * 0.85, my + r * 0.05), (cx + mw * 0.85, my + r * 0.05)], fill=ink, width=max(2, lw // 2))
    elif expression == "shocked":
        draw.ellipse([cx - r * 0.10, my - r * 0.04, cx + r * 0.10, my + r * 0.18], fill=(115, 22, 38, 255), outline=ink, width=lw)
    elif expression in ("sad", "worried"):
        draw.arc([cx - mw * 0.8, my + r * 0.02, cx + mw * 0.8, my + r * 0.24], start=195, end=345, fill=ink, width=lw)
    elif expression == "smug":
        draw.arc([cx - mw * 0.5, my - r * 0.04, cx + mw * 0.9, my + r * 0.14], start=10, end=145, fill=ink, width=lw)
    else:
        draw.arc([cx - mw * 0.65, my - r * 0.02, cx + mw * 0.65, my + r * 0.12], start=15, end=165, fill=ink, width=lw)


def _draw_accessory(
    canvas: Image.Image,
    accessory: str,
    cx: float,
    cy: float,
    radius: float,
) -> None:
    if not accessory or accessory == "none":
        return
    draw = ImageDraw.Draw(canvas, "RGBA")
    lw = max(2, int(radius * 0.04))

    if accessory == "tophat":
        brim_w = radius * 1.15
        brim_y = cy - radius * 0.86
        draw.rounded_rectangle(
            [cx - brim_w * 0.55, brim_y - radius * 0.07, cx + brim_w * 0.55, brim_y + radius * 0.07],
            radius=int(radius * 0.05),
            fill=(22, 24, 32, 255),
            outline=(10, 12, 16, 255),
            width=lw,
        )
        draw.rectangle(
            [cx - radius * 0.38, brim_y - radius * 0.60, cx + radius * 0.38, brim_y],
            fill=(26, 29, 40, 255),
            outline=(10, 12, 16, 255),
            width=lw,
        )
        draw.rectangle(
            [cx - radius * 0.38, brim_y - radius * 0.16, cx + radius * 0.38, brim_y - radius * 0.04],
            fill=(200, 35, 55, 255),
        )
    elif accessory == "monocle":
        mx = cx + radius * 0.28
        my = cy - radius * 0.10
        mr = radius * 0.22
        draw.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(180, 235, 255, 55), outline=(235, 190, 65, 255), width=max(3, lw))
        draw.line([(mx + mr, my + mr * 0.2), (cx + radius * 0.68, cy + radius * 0.52)], fill=(235, 190, 65, 255), width=max(2, lw // 2))
    elif accessory == "crown":
        base_y = cy - radius * 0.85
        pts = [
            (cx - radius * 0.42, base_y),
            (cx - radius * 0.48, base_y - radius * 0.44),
            (cx - radius * 0.18, base_y - radius * 0.22),
            (cx, base_y - radius * 0.52),
            (cx + radius * 0.18, base_y - radius * 0.22),
            (cx + radius * 0.48, base_y - radius * 0.44),
            (cx + radius * 0.42, base_y),
        ]
        draw.polygon(pts, fill=(250, 204, 21, 255), outline=(120, 75, 10, 255), width=lw)
        draw.ellipse([cx - radius * 0.07, base_y - radius * 0.22, cx + radius * 0.07, base_y - radius * 0.08], fill=(220, 38, 38, 255))
    elif accessory == "sunglasses":
        gy = cy - radius * 0.12
        gh = radius * 0.20
        draw.rounded_rectangle([cx - radius * 0.46, gy - gh * 0.5, cx - radius * 0.06, gy + gh * 0.5], radius=6, fill=(12, 16, 26, 245), outline=(240, 245, 255, 220), width=lw)
        draw.rounded_rectangle([cx + radius * 0.06, gy - gh * 0.5, cx + radius * 0.46, gy + gh * 0.5], radius=6, fill=(12, 16, 26, 245), outline=(240, 245, 255, 220), width=lw)
        draw.line([(cx - radius * 0.06, gy - gh * 0.15), (cx + radius * 0.06, gy - gh * 0.15)], fill=(240, 245, 255, 220), width=lw)
    elif accessory == "helmet":
        draw.chord(
            [cx - radius * 1.02, cy - radius * 1.08, cx + radius * 1.02, cy + radius * 0.22],
            start=190,
            end=350,
            fill=(82, 96, 82, 255),
            outline=(22, 28, 22, 255),
            width=lw,
        )
    elif accessory == "beret":
        draw.ellipse(
            [cx - radius * 0.72, cy - radius * 1.14, cx + radius * 0.48, cy - radius * 0.62],
            fill=(30, 58, 138, 255),
            outline=(15, 23, 42, 255),
            width=lw,
        )
        draw.line([(cx - radius * 0.12, cy - radius * 1.14), (cx - radius * 0.05, cy - radius * 1.26)], fill=(15, 23, 42, 255), width=lw)


def render_character_frame(
    body_bgra: np.ndarray,
    expression: str,
    accessory: str,
    t_sec: float,
    look_dir: float = 0.0,
    speech_tag: Optional[str] = None,
    mouth_open: float = 0.0,
) -> np.ndarray:
    """Compose expressive animated eyes, animated speaking mouth, accessory, and reaction bubble onto 3D ball."""
    h, w = body_bgra.shape[:2]
    pad_top = int(h * 0.48)
    pad_side = int(w * 0.18)
    cw = w + pad_side * 2
    ch = h + pad_top

    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    body_rgba = Image.fromarray(cv2.cvtColor(body_bgra, cv2.COLOR_BGRA2RGBA))
    canvas.paste(body_rgba, (pad_side, pad_top), body_rgba)

    draw = ImageDraw.Draw(canvas, "RGBA")
    cx = pad_side + w * 0.5
    cy = pad_top + h * 0.5
    r = w * 0.46

    blink_phase = t_sec % 3.2
    is_blinking = 2.95 < blink_phase < 3.09

    eye_sep = r * 0.30
    eye_y = cy - r * 0.14
    eye_rx = r * 0.165
    eye_ry = r * (0.20 if expression != "shocked" else 0.25)
    if is_blinking:
        eye_ry = max(3.0, r * 0.025)

    lx = cx - eye_sep + look_dir * r * 0.06
    rx = cx + eye_sep + look_dir * r * 0.06
    outline_w = max(3, int(r * 0.04))

    if expression == "happy" and not is_blinking:
        for ex in (lx, rx):
            draw.arc(
                [ex - eye_rx, eye_y - eye_ry * 0.6, ex + eye_rx, eye_y + eye_ry * 0.8],
                start=195,
                end=345,
                fill=(15, 20, 32, 255),
                width=max(4, int(r * 0.065)),
            )
    elif expression in ("smug", "suspicious") and not is_blinking:
        for ex in (lx, rx):
            draw.chord(
                [ex - eye_rx, eye_y - eye_ry, ex + eye_rx, eye_y + eye_ry],
                start=355,
                end=185,
                fill=(252, 253, 255, 255),
                outline=(12, 16, 26, 255),
                width=outline_w,
            )
            pr = r * 0.072
            px = ex + look_dir * r * 0.055
            py = eye_y + r * 0.045
            draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(12, 16, 26, 255))
            sr = max(2.0, pr * 0.35)
            draw.ellipse([px - pr * 0.4 - sr, py - pr * 0.4 - sr, px - pr * 0.4 + sr, py - pr * 0.4 + sr], fill=(255, 255, 255, 230))
            draw.line([(ex - eye_rx * 1.05, eye_y), (ex + eye_rx * 1.05, eye_y)], fill=(12, 16, 26, 255), width=max(4, outline_w))
    else:
        for ex in (lx, rx):
            draw.ellipse(
                [ex - eye_rx, eye_y - eye_ry, ex + eye_rx, eye_y + eye_ry],
                fill=(252, 253, 255, 255),
                outline=(12, 16, 26, 255),
                width=outline_w,
            )
            if not is_blinking:
                pr = r * (0.045 if expression == "shocked" else 0.075)
                px = ex + look_dir * r * 0.055
                py = eye_y + (r * 0.02 if expression == "sad" else 0.0)
                draw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(12, 16, 26, 255))
                sr = max(2.0, pr * 0.36)
                draw.ellipse([px - pr * 0.45 - sr, py - pr * 0.45 - sr, px - pr * 0.45 + sr, py - pr * 0.45 + sr], fill=(255, 255, 255, 230))

        if expression == "angry":
            draw.line([(lx - eye_rx * 1.1, eye_y - eye_ry * 1.15), (lx + eye_rx * 0.9, eye_y - eye_ry * 0.35)], fill=(12, 16, 26, 255), width=max(4, outline_w + 2))
            draw.line([(rx + eye_rx * 1.1, eye_y - eye_ry * 1.15), (rx - eye_rx * 0.9, eye_y - eye_ry * 0.35)], fill=(12, 16, 26, 255), width=max(4, outline_w + 2))
        elif expression in ("worried", "sad"):
            draw.line([(lx - eye_rx, eye_y - eye_ry * 0.6), (lx + eye_rx * 0.8, eye_y - eye_ry * 1.15)], fill=(12, 16, 26, 255), width=max(3, outline_w))
            draw.line([(rx + eye_rx, eye_y - eye_ry * 0.6), (rx - eye_rx * 0.8, eye_y - eye_ry * 1.15)], fill=(12, 16, 26, 255), width=max(3, outline_w))
            if expression == "worried":
                sx = cx + r * 0.72
                sy = cy - r * 0.45 + math.sin(t_sec * 8.0) * r * 0.03
                draw.polygon([(sx, sy - r * 0.16), (sx - r * 0.08, sy), (sx + r * 0.08, sy)], fill=(96, 165, 250, 235))
                draw.ellipse([sx - r * 0.08, sy - r * 0.04, sx + r * 0.08, sy + r * 0.10], fill=(96, 165, 250, 235))
        elif expression == "curious":
            draw.arc([rx - eye_rx, eye_y - eye_ry * 1.6, rx + eye_rx, eye_y - eye_ry * 0.8], start=190, end=350, fill=(12, 16, 26, 255), width=max(3, outline_w))
        elif expression == "heroic":
            draw.line([(lx - eye_rx, eye_y - eye_ry * 1.0), (lx + eye_rx, eye_y - eye_ry * 0.75)], fill=(12, 16, 26, 255), width=max(4, outline_w))
            draw.line([(rx + eye_rx, eye_y - eye_ry * 1.0), (rx - eye_rx, eye_y - eye_ry * 0.75)], fill=(12, 16, 26, 255), width=max(4, outline_w))

    # Expressive speaking / emotion mouth
    _draw_mouth(draw, expression, cx, cy, r, mouth_open)

    _draw_accessory(canvas, accessory, cx, cy, r)

    if speech_tag:
        tag = speech_tag.strip()[:22]
        font_sz = max(18, int(r * 0.22))
        try:
            font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", font_sz)
        except Exception:
            font = ImageFont.load_default()
        bbox = draw.textbbox((0, 0), tag, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        px_pad = int(font_sz * 0.55)
        py_pad = int(font_sz * 0.35)
        bx0 = cx - tw * 0.5 - px_pad
        bx1 = cx + tw * 0.5 + px_pad
        headroom = 0.62 if accessory in ("tophat", "crown", "beret") else 0.14
        by1 = pad_top - r * headroom
        by0 = max(6, by1 - th - py_pad * 2)
        draw.rounded_rectangle([bx0, by0, bx1, by1], radius=int(font_sz * 0.5), fill=(255, 255, 255, 245), outline=(15, 23, 42, 255), width=max(2, outline_w // 2))
        draw.text((cx - tw * 0.5, by0 + py_pad - bbox[1] * 0.3), tag, font=font, fill=(15, 23, 42, 255))

    return cv2.cvtColor(np.array(canvas), cv2.COLOR_RGBA2BGRA)


def build_clash_badge_sprite(size_px: int, label: str = "CLASH!") -> np.ndarray:
    """Pre-render a comic starburst + crossed swords fight badge for battle scenes."""
    img = Image.new("RGBA", (size_px, size_px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    cx = cy = size_px * 0.5

    # Starburst polygon
    pts = []
    spikes = 14
    for i in range(spikes * 2):
        ang = (i * math.pi) / spikes
        rad = size_px * (0.46 if i % 2 == 0 else 0.30)
        pts.append((cx + math.cos(ang) * rad, cy + math.sin(ang) * rad))
    draw.polygon(pts, fill=(249, 115, 22, 245), outline=(124, 45, 18, 255), width=max(3, size_px // 45))

    # Crossed comic swords behind text
    sw = max(4, size_px // 26)
    draw.line([(cx - size_px * 0.30, cy + size_px * 0.28), (cx + size_px * 0.30, cy - size_px * 0.28)], fill=(226, 232, 240, 255), width=sw)
    draw.line([(cx + size_px * 0.30, cy + size_px * 0.28), (cx - size_px * 0.30, cy - size_px * 0.28)], fill=(226, 232, 240, 255), width=sw)

    font_sz = max(18, int(size_px * 0.22))
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", font_sz)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5, cy - th * 0.5 - bbox[1] * 0.3), label, font=font, fill=(255, 255, 255, 255), stroke_width=3, stroke_fill=(15, 23, 42, 255))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)


def build_like_subscribe_sprite(out_w: int) -> np.ndarray:
    """Pre-render a crisp YouTube Shorts LIKE & SUBSCRIBE finale callout pill."""
    font_sz = max(20, out_w // 34)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", font_sz)
    except Exception:
        font = ImageFont.load_default()
    text = "LIKE & SUBSCRIBE FOR MORE!"
    dummy = Image.new("RGBA", (10, 10))
    bbox = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    bw, bh = tw + 56, th + 28
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([2, 2, bw - 2, bh - 2], radius=bh // 2, fill=(220, 38, 38, 242), outline=(255, 255, 255, 240), width=3)
    draw.text((28, 12 - bbox[1] * 0.2), text, font=font, fill=(255, 255, 255, 255))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)
