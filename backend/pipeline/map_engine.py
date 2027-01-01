"""Fast Google-Maps-Style Realistic Satellite/Topo/Physical Map Engine (Zero per-frame PIL)."""

from __future__ import annotations

import json
import math
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from backend.config import DATA_DIR, GEO_DIR, HISTORICAL_GEO_DIR
from backend.pipeline.fact_checker import nearest_historical_snapshot
from backend.pipeline.story_engine import MapSpec

TILE_CACHE_DIR = DATA_DIR / "tile_cache"
TILE_CACHE_DIR.mkdir(parents=True, exist_ok=True)


@lru_cache(maxsize=18)
def _load_geojson(path_str: str) -> List[Dict[str, Any]]:
    data = json.loads(Path(path_str).read_text(encoding="utf-8"))
    features = data.get("features", [])
    parsed = []
    for feat in features:
        props = feat.get("properties") or {}
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates")
        if not coords or gtype not in ("Polygon", "MultiPolygon"):
            continue
        rings_list: List[List[np.ndarray]] = []
        polys = [coords] if gtype == "Polygon" else coords
        for poly in polys:
            if not poly:
                continue
            outer = np.asarray(poly[0], dtype=np.float32)
            if outer.ndim == 2 and len(outer) >= 3:
                rings_list.append([outer])
        if not rings_list:
            continue
        name = str(props.get("NAME") or props.get("ADMIN") or props.get("NAME_LONG") or "").strip()
        iso2 = str(props.get("ISO_A2") or props.get("ISO_A2_EH") or "").strip().lower()
        parsed.append({"name": name, "iso2": iso2, "polys": rings_list})
    return parsed


def _get_map_features(map_era_year: Optional[int], is_historical: bool) -> Tuple[List[Dict[str, Any]], str]:
    if is_historical and map_era_year is not None:
        snap = nearest_historical_snapshot(map_era_year)
        tag = f"bc{abs(snap)}" if snap < 0 else str(snap)
        hist_path = HISTORICAL_GEO_DIR / f"world_{tag}.geojson"
        if hist_path.exists():
            era_label = f"{abs(snap)} BCE" if snap < 0 else f"c. {snap}"
            return _load_geojson(str(hist_path)), f"Historical Territory Map ({era_label})"
    modern_path = GEO_DIR / "ne_50m_admin_0_countries.geojson"
    return _load_geojson(str(modern_path)), "Modern International Borders"


def _lonlat_to_world_norm(lon: float, lat: float) -> Tuple[float, float]:
    x = (lon + 180.0) / 360.0
    lat_c = max(-84.0, min(84.0, lat))
    lat_r = math.radians(lat_c)
    y = (1.0 - math.log(math.tan(lat_r) + 1.0 / math.cos(lat_r)) / math.pi) / 2.0
    return x, y


def _coords_to_mercator_pixels(
    pts: np.ndarray,
    center_x_world: float,
    center_y_world: float,
    world_px: float,
    width: int,
    height: int,
) -> np.ndarray:
    xs = (pts[:, 0] + 180.0) / 360.0
    dx = xs - center_x_world
    dx = np.where(dx > 0.5, dx - 1.0, dx)
    dx = np.where(dx < -0.5, dx + 1.0, dx)
    px = width * 0.5 + dx * world_px

    lats = np.clip(pts[:, 1], -84.0, 84.0)
    lat_r = np.radians(lats)
    ys = (1.0 - np.log(np.tan(lat_r) + 1.0 / np.cos(lat_r)) / math.pi) / 2.0
    py = height * 0.5 + (ys - center_y_world) * world_px
    return np.stack([px, py], axis=1).astype(np.int32)


def _lonlat_to_pixel(
    lon: float,
    lat: float,
    center_lon: float,
    center_lat: float,
    world_px: float,
    width: int,
    height: int,
) -> Tuple[float, float]:
    cx, cy = _lonlat_to_world_norm(center_lon, center_lat)
    wx, wy = _lonlat_to_world_norm(lon, lat)
    dx = wx - cx
    if dx > 0.5:
        dx -= 1.0
    elif dx < -0.5:
        dx += 1.0
    return width * 0.5 + dx * world_px, height * 0.5 + (wy - cy) * world_px


def _feature_matches(feat: Dict[str, Any], focus_terms: List[str]) -> bool:
    if not focus_terms:
        return False
    fname = feat["name"].lower()
    fiso = feat["iso2"].lower()
    for term in focus_terms:
        t = term.strip().lower()
        if not t:
            continue
        if t == fiso or t == fname or (len(t) > 3 and t in fname):
            return True
    return False


def _fetch_single_tile(provider: str, z: int, x: int, y: int) -> Optional[np.ndarray]:
    n = 1 << z
    if y < 0 or y >= n:
        return None
    x_wrapped = x % n
    cache_path = TILE_CACHE_DIR / f"{provider}_{z}_{x_wrapped}_{y}.png"
    if cache_path.exists():
        img = cv2.imread(str(cache_path), cv2.IMREAD_COLOR)
        if img is not None and img.shape[:2] == (256, 256):
            return img

    if provider == "esri_physical":
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer/tile/{z}/{y}/{x_wrapped}"
    elif provider == "esri_imagery":
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x_wrapped}"
    elif provider == "esri_topo":
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x_wrapped}"
    else:
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Street_Map/MapServer/tile/{z}/{y}/{x_wrapped}"

    try:
        req = urllib.request.Request(url, headers={"User-Agent": "CountryWorldAIStudio/1.0"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            raw = resp.read()
        arr = np.frombuffer(raw, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is not None and img.shape[:2] == (256, 256):
            cv2.imwrite(str(cache_path), img)
            return img
    except Exception:
        return None
    return None


def _stitch_mercator_tiles(
    provider: str,
    center_lon: float,
    center_lat: float,
    world_px: float,
    pw: int,
    ph: int,
) -> Optional[np.ndarray]:
    z_float = math.log2(max(256.0, world_px) / 256.0)
    z = max(2, min(7, int(round(z_float))))
    tile_world_px = 256 * (1 << z)
    scale = world_px / float(tile_world_px)

    cx_norm, cy_norm = _lonlat_to_world_norm(center_lon, center_lat)
    cx_tile_px = cx_norm * tile_world_px
    cy_tile_px = cy_norm * tile_world_px

    half_w_t = (pw * 0.5) / scale
    half_h_t = (ph * 0.5) / scale

    tx0 = int(math.floor((cx_tile_px - half_w_t) / 256.0))
    tx1 = int(math.floor((cx_tile_px + half_w_t) / 256.0))
    ty0 = max(0, int(math.floor((cy_tile_px - half_h_t) / 256.0)))
    ty1 = min((1 << z) - 1, int(math.floor((cy_tile_px + half_h_t) / 256.0)))

    coords = [(tx, ty) for ty in range(ty0, ty1 + 1) for tx in range(tx0, tx1 + 1)]
    if not coords or len(coords) > 64:
        return None

    with ThreadPoolExecutor(max_workers=8) as ex:
        tiles = list(ex.map(lambda c: _fetch_single_tile(provider, z, c[0], c[1]), coords))

    if sum(1 for t in tiles if t is not None) < max(1, len(coords) // 2):
        return None

    mw = (tx1 - tx0 + 1) * 256
    mh = (ty1 - ty0 + 1) * 256
    mosaic = np.full((mh, mw, 3), (235, 198, 138), dtype=np.uint8)

    for (tx, ty), timg in zip(coords, tiles):
        if timg is None:
            continue
        ox = (tx - tx0) * 256
        oy = (ty - ty0) * 256
        mosaic[oy : oy + 256, ox : ox + 256] = timg

    src_x0 = cx_tile_px - half_w_t - tx0 * 256.0
    src_y0 = cy_tile_px - half_h_t - ty0 * 256.0
    src_w = pw / scale
    src_h = ph / scale

    M = np.float32([
        [pw / src_w, 0.0, -src_x0 * (pw / src_w)],
        [0.0, ph / src_h, -src_y0 * (ph / src_h)],
    ])
    return cv2.warpAffine(mosaic, M, (pw, ph), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _draw_google_pin_sprite(label: str, out_w: int, is_battle: bool) -> Tuple[np.ndarray, int, int]:
    """Pre-render a crisp Google Maps teardrop pin + white pill label once per marker (BGRA + anchor_x, anchor_y)."""
    pin_r = max(14, out_w // 52)
    font_sz = max(18, out_w // 42)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", font_sz)
    except Exception:
        font = ImageFont.load_default()

    dummy = Image.new("RGBA", (10, 10))
    ddraw = ImageDraw.Draw(dummy)
    bbox = ddraw.textbbox((0, 0), label, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]

    pill_w = tw + 24
    pill_h = th + 16
    pin_h = int(pin_r * 2.7)
    sw = max(pill_w + 8, pin_r * 3)
    sh = pill_h + pin_h + 16

    img = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")

    anchor_x = sw // 2
    anchor_y = sh - 6

    # White label pill above pin
    lx0 = (sw - pill_w) // 2
    ly0 = 4
    draw.rounded_rectangle([lx0, ly0, lx0 + pill_w, ly0 + pill_h], radius=10, fill=(255, 255, 255, 242), outline=(60, 64, 67, 175), width=2)
    draw.text((lx0 + 12, ly0 + 7 - bbox[1] * 0.2), label, font=font, fill=(32, 33, 36, 255))

    # Teardrop pin
    fill_col = (234, 67, 53, 255) if is_battle else (26, 115, 232, 255)
    border_col = (165, 28, 22, 255) if is_battle else (16, 72, 165, 255)
    cx = anchor_x
    cy = anchor_y - int(pin_r * 1.35)
    draw.ellipse([anchor_x - pin_r * 0.5, anchor_y - pin_r * 0.22, anchor_x + pin_r * 0.5, anchor_y + pin_r * 0.22], fill=(0, 0, 0, 95))
    draw.polygon([(cx - pin_r * 0.85, cy + pin_r * 0.25), (cx + pin_r * 0.85, cy + pin_r * 0.25), (anchor_x, anchor_y)], fill=fill_col)
    draw.ellipse([cx - pin_r, cy - pin_r, cx + pin_r, cy + pin_r], fill=fill_col, outline=border_col, width=max(2, pin_r // 7))
    ir = max(4, int(pin_r * 0.38))
    draw.ellipse([cx - ir, cy - ir, cx + ir, cy + ir], fill=(255, 255, 255, 255))

    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA), anchor_x, anchor_y


def _build_badge_sprite(text: str, out_w: int) -> np.ndarray:
    badge_sz = max(16, out_w // 52)
    try:
        badge_font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", badge_sz)
    except Exception:
        badge_font = ImageFont.load_default()
    dummy = Image.new("RGBA", (10, 10))
    cb = ImageDraw.Draw(dummy).textbbox((0, 0), text, font=badge_font)
    cw_txt, ch_txt = cb[2] - cb[0], cb[3] - cb[1]
    bw, bh = cw_txt + 34, ch_txt + 22
    img = Image.new("RGBA", (bw, bh), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    draw.rounded_rectangle([2, 2, bw - 2, bh - 2], radius=12, fill=(255, 255, 255, 238), outline=(26, 115, 232, 220), width=2)
    draw.text((16, 10 - cb[1] * 0.2), text, font=badge_font, fill=(32, 33, 36, 255))
    return cv2.cvtColor(np.array(img), cv2.COLOR_RGBA2BGRA)


def _blend_bgra(dst_bgr: np.ndarray, src_bgra: np.ndarray, x: int, y: int) -> None:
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


def render_map_plate(
    map_spec: MapSpec,
    is_historical: bool,
    width: int,
    height: int,
    theme: str = "midnight_atlas",
    scene_type: str = "hybrid_map_balls",
) -> Tuple[np.ndarray, str, float, Dict[str, Any]]:
    """Pre-render a realistic Google-Maps-style Satellite/Topo/Physical plate + cached pin & badge sprites."""
    oversample = 1.45
    pw = int(width * oversample)
    ph = int(height * oversample)

    features, source_era_label = _get_map_features(map_spec.map_era_year, is_historical)
    eff_zoom = max(1.1, min(8.5, map_spec.zoom_level))
    world_px = min(pw, ph) * (0.95 * (1.58 ** (eff_zoom - 1.0)))

    if is_historical:
        provider = "esri_physical"
    elif scene_type == "battle_clash" or theme == "deep_ocean_mystery":
        provider = "esri_imagery"
    else:
        provider = "esri_topo"

    tile_plate = _stitch_mercator_tiles(provider, map_spec.center_lon, map_spec.center_lat, world_px, pw, ph)
    if tile_plate is not None and provider == "esri_imagery":
        # Blend satellite imagery with vivid topo relief/labels for realistic Google Earth + Maps look
        topo_plate = _stitch_mercator_tiles("esri_topo", map_spec.center_lon, map_spec.center_lat, world_px, pw, ph)
        if topo_plate is not None:
            tile_plate = cv2.addWeighted(tile_plate, 0.72, topo_plate, 0.28, 0)

    cx_norm, cy_norm = _lonlat_to_world_norm(map_spec.center_lon, map_spec.center_lat)

    if tile_plate is not None:
        plate = tile_plate
        hsv = cv2.cvtColor(plate, cv2.COLOR_BGR2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.28, 0, 255)
        plate = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
    else:
        ocean_top, ocean_bot = (242, 198, 132), (218, 165, 92)
        land_col = (182, 228, 206)
        border_col = (245, 248, 252)
        y_grad = np.linspace(0.0, 1.0, ph, dtype=np.float32)[:, None]
        plate = np.zeros((ph, pw, 3), dtype=np.uint8)
        for c in range(3):
            plate[:, :, c] = np.clip(ocean_top[c] * (1.0 - y_grad) + ocean_bot[c] * y_grad, 0, 255).astype(np.uint8)
        for feat in features:
            for ring_group in feat["polys"]:
                for ring in ring_group:
                    pix = _coords_to_mercator_pixels(ring, cx_norm, cy_norm, world_px, pw, ph)
                    if pix[:, 0].max() < -80 or pix[:, 0].min() > pw + 80 or pix[:, 1].max() < -80 or pix[:, 1].min() > ph + 80:
                        continue
                    if (pix[:, 0].max() - pix[:, 0].min()) > pw * 1.4:
                        continue
                    cv2.fillPoly(plate, [pix], land_col, lineType=cv2.LINE_AA)
                    cv2.polylines(plate, [pix], True, border_col, max(1, int(pw / 750)), lineType=cv2.LINE_AA)

    focus_palette = [
        ((38, 138, 255), (0, 95, 235)),
        ((235, 118, 42), (195, 72, 15)),
        ((95, 65, 245), (55, 25, 210)),
        ((85, 195, 75), (35, 145, 30)),
    ]
    focus_polys_by_term: List[Tuple[List[np.ndarray], Tuple[int, int, int], Tuple[int, int, int]]] = []

    if is_historical and tile_plate is not None:
        for feat in features:
            for ring_group in feat["polys"]:
                for ring in ring_group:
                    pix = _coords_to_mercator_pixels(ring, cx_norm, cy_norm, world_px, pw, ph)
                    if pix[:, 0].max() < -80 or pix[:, 0].min() > pw + 80 or pix[:, 1].max() < -80 or pix[:, 1].min() > ph + 80:
                        continue
                    if (pix[:, 0].max() - pix[:, 0].min()) > pw * 1.4:
                        continue
                    cv2.polylines(plate, [pix], True, (82, 66, 48), max(2, int(pw / 650)), lineType=cv2.LINE_AA)

    for fi, term in enumerate(map_spec.focus_countries):
        matched_polys: List[np.ndarray] = []
        for feat in features:
            if _feature_matches(feat, [term]):
                for ring_group in feat["polys"]:
                    for ring in ring_group:
                        pix = _coords_to_mercator_pixels(ring, cx_norm, cy_norm, world_px, pw, ph)
                        if pix[:, 0].max() < -80 or pix[:, 0].min() > pw + 80 or pix[:, 1].max() < -80 or pix[:, 1].min() > ph + 80:
                            continue
                        if (pix[:, 0].max() - pix[:, 0].min()) > pw * 1.4:
                            continue
                        matched_polys.append(pix)
        if matched_polys:
            fill_c, edge_c = focus_palette[fi % len(focus_palette)]
            focus_polys_by_term.append((matched_polys, fill_c, edge_c))

    if focus_polys_by_term:
        overlay = plate.copy()
        for polys, fill_c, _ in focus_polys_by_term:
            for pix in polys:
                cv2.fillPoly(overlay, [pix], fill_c, lineType=cv2.LINE_AA)
        cv2.addWeighted(overlay, 0.34, plate, 0.66, 0, plate)
        for polys, _, edge_c in focus_polys_by_term:
            for pix in polys:
                cv2.polylines(plate, [pix], True, (255, 255, 255), max(4, int(pw / 280)), lineType=cv2.LINE_AA)
                cv2.polylines(plate, [pix], True, edge_c, max(2, int(pw / 440)), lineType=cv2.LINE_AA)

    clarification = map_spec.border_clarification or source_era_label
    # Pre-render pin & badge sprites ONCE per scene (eliminates per-frame PIL conversion!)
    pin_sprites = [
        _draw_google_pin_sprite(m.label, width, m.kind == "battle")
        for m in map_spec.markers
    ]
    badge_sprite = _build_badge_sprite(clarification, width)

    hud_cache = {
        "pin_sprites": pin_sprites,
        "badge_sprite": badge_sprite,
    }
    return plate, clarification, world_px, hud_cache


def render_animated_map_frame(
    plate_bundle: Tuple[Any, ...],
    map_spec: MapSpec,
    clarification: str,
    progress: float,
    out_w: int,
    out_h: int,
) -> np.ndarray:
    """Pure OpenCV/NumPy per-frame map animation (4x-6x faster than per-frame PIL)."""
    plate = plate_bundle[0]
    world_px = plate_bundle[2] if len(plate_bundle) >= 3 else min(plate.shape[1], plate.shape[0]) * 1.2
    hud_cache = plate_bundle[3] if len(plate_bundle) >= 4 else None

    ph, pw = plate.shape[:2]
    ease = 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, progress)))
    zoom_ratio = map_spec.zoom_target / max(1.0, map_spec.zoom_level)
    zoom_ratio = max(0.90, min(1.42, zoom_ratio))
    cur_zoom = (1.0 / 1.45) * (1.0 + (zoom_ratio - 1.0) * ease)

    crop_w = min(pw, max(64, int(out_w / cur_zoom)))
    crop_h = min(ph, max(64, int(out_h / cur_zoom)))
    x0 = max(0, (pw - crop_w) // 2)
    y0 = max(0, (ph - crop_h) // 2)

    cropped = plate[y0 : y0 + crop_h, x0 : x0 + crop_w]
    frame = cv2.resize(cropped, (out_w, out_h), interpolation=cv2.INTER_LINEAR)

    scale_x = out_w / float(crop_w)
    scale_y = out_h / float(crop_h)

    def to_out_xy(lat: float, lon: float) -> Tuple[int, int]:
        px, py = _lonlat_to_pixel(lon, lat, map_spec.center_lon, map_spec.center_lat, world_px, pw, ph)
        return int((px - x0) * scale_x), int((py - y0) * scale_y)

    # Glowing Google-Maps-style route ribbon
    if map_spec.route is not None:
        r = map_spec.route
        sx, sy = to_out_xy(r.from_lat, r.from_lon)
        ex, ey = to_out_xy(r.to_lat, r.to_lon)
        mx = (sx + ex) * 0.5
        my = (sy + ey) * 0.5 - max(30, abs(ex - sx) * 0.22)
        steps = 40
        route_prog = min(1.0, progress * 1.35)
        max_idx = max(2, int(steps * route_prog))
        pts = [
            (
                int((1 - t) ** 2 * sx + 2 * (1 - t) * t * mx + t ** 2 * ex),
                int((1 - t) ** 2 * sy + 2 * (1 - t) * t * my + t ** 2 * ey),
            )
            for i in range(max_idx + 1)
            for t in (i / float(steps),)
        ]
        route_col = (53, 67, 234) if r.style == "battle" else (244, 133, 66)
        pts_arr = np.array(pts, dtype=np.int32)
        cv2.polylines(frame, [pts_arr], False, (255, 255, 255), max(7, out_w // 125), cv2.LINE_AA)
        cv2.polylines(frame, [pts_arr], False, route_col, max(4, out_w // 200), cv2.LINE_AA)
        if len(pts) >= 2:
            cv2.circle(frame, pts[-1], max(7, out_w // 110), (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, pts[-1], max(10, out_w // 85), route_col, 3, cv2.LINE_AA)

    pulse = 0.5 + 0.5 * math.sin(progress * math.pi * 6.0)
    pin_sprites = hud_cache["pin_sprites"] if hud_cache else [
        _draw_google_pin_sprite(m.label, out_w, m.kind == "battle") for m in map_spec.markers
    ]
    badge_sprite = hud_cache["badge_sprite"] if hud_cache else _build_badge_sprite(clarification, out_w)

    for m, (pin_bgra, ax, ay) in zip(map_spec.markers, pin_sprites):
        mx, my = to_out_xy(m.lat, m.lon)
        if not (10 < mx < out_w - 10 and 10 < my < out_h - 10):
            continue
        ring_rx = int((out_w * 0.022) * (1.0 + 0.85 * pulse))
        ring_ry = max(6, int(ring_rx * 0.45))
        ring_col = (53, 67, 234) if m.kind == "battle" else (232, 115, 26)
        cv2.ellipse(frame, (mx, my), (ring_rx, ring_ry), 0, 0, 360, ring_col, max(2, out_w // 320), cv2.LINE_AA)
        _blend_bgra(frame, pin_bgra, mx - ax, my - ay)

    _blend_bgra(frame, badge_sprite, int(out_w * 0.05), int(out_h * 0.085))
    return frame
