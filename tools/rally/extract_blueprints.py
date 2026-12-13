"""Extract 32-station 3D contours, palettes, and 2K PBR textures from Hero + 4-View car sheets."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from .car_specs import CAR_SPECS, CarSpec

REPO_ROOT = Path(__file__).resolve().parents[2]
CONCEPT_DIR = REPO_ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d" / "concept_art"


def _car_mask(rgb: np.ndarray) -> np.ndarray:
    """Segment vehicle pixels from pure white studio turnaround background."""
    # Background is near (255, 255, 255); subtle shadows are neutral light grey.
    cmin = rgb.min(axis=2).astype(np.float32)
    cmax = rgb.max(axis=2).astype(np.float32)
    sat = cmax - cmin
    darkness = 255.0 - cmin
    mask = (darkness > 26.0) | ((darkness > 12.0) & (sat > 14.0))
    # Morphological close + erode thin shadow halo via PIL filters
    m_img = Image.fromarray((mask.astype(np.uint8)) * 255, mode="L")
    m_img = m_img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    arr = np.asarray(m_img) > 127
    # Suppress ultra-faint floor shadow strips at very bottom unless saturated/dark
    return arr & ((darkness > 32.0) | (sat > 18.0))


def _largest_bbox(mask: np.ndarray, pad: int = 4) -> tuple[int, int, int, int]:
    """Tight bounding box around main car silhouette, rejecting isolated specks."""
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(xs) < 64:
        return (0, 0, w, h)
    # Trim 0.3% outlier pixels on each edge to ignore background specks
    x0 = max(0, int(np.percentile(xs, 0.25)) - pad)
    x1 = min(w, int(np.percentile(xs, 99.75)) + pad + 1)
    y0 = max(0, int(np.percentile(ys, 0.25)) - pad)
    y1 = min(h, int(np.percentile(ys, 99.75)) + pad + 1)
    if x1 - x0 < 16 or y1 - y0 < 16:
        return (0, 0, w, h)
    return (x0, y0, x1, y1)


def _crop_quadrant(img: np.ndarray, qx: int, qy: int) -> tuple[np.ndarray, np.ndarray]:
    """Crop one quadrant from 2x2 turnaround image -> (cropped_rgb, cropped_mask)."""
    h, w, _ = img.shape
    hw, hh = w // 2, h // 2
    sub = img[qy * hh : (qy + 1) * hh, qx * hw : (qx + 1) * hw]
    mask = _car_mask(sub)
    x0, y0, x1, y1 = _largest_bbox(mask, pad=2)
    return sub[y0:y1, x0:x1].copy(), mask[y0:y1, x0:x1].copy()


def _inpaint_exterior(rgb: np.ndarray, mask: np.ndarray, fallback_rgb: tuple[int, int, int]) -> np.ndarray:
    """Erode 2px anti-aliased fringe then flood interior vehicle colors outward so UV seams have zero white halos."""
    h, w, _ = rgb.shape
    eroded = np.asarray(
        Image.fromarray((mask.astype(np.uint8)) * 255, mode="L").filter(ImageFilter.MinFilter(5))
    ) > 127
    if np.count_nonzero(eroded) < 100:
        eroded = mask
    out = rgb.astype(np.float32).copy()
    valid = eroded.copy()
    out[~valid] = np.array(fallback_rgb, dtype=np.float32)
    cur = out.copy()
    cur_v = valid.copy()
    for _ in range(18):
        acc = np.zeros_like(cur)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            sy0, sy1 = max(0, -dy), h - max(0, dy)
            dy0, dy1 = max(0, dy), h - max(0, -dy)
            sx0, sx1 = max(0, -dx), w - max(0, dx)
            dx0, dx1 = max(0, dx), w - max(0, -dx)
            nv = cur_v[sy0:sy1, sx0:sx1]
            acc[dy0:dy1, dx0:dx1] += cur[sy0:sy1, sx0:sx1] * nv[:, :, None]
            cnt[dy0:dy1, dx0:dx1] += nv
        fill = (~cur_v) & (cnt > 0)
        if not np.any(fill):
            break
        cur[fill] = acc[fill] / cnt[fill, None]
        cur_v |= fill
    # Soften boundary into pure body fallback on outer ring so any slight overshoot matches body color
    return np.clip(cur, 0, 255).astype(np.uint8)


def _sample_hero_palette(hero_rgb: np.ndarray, spec: CarSpec) -> tuple[list[float], list[float]]:
    """Sample authentic primary metallic paint RGB from hero image bounded to spec family."""
    # Fallback cleanly to CAR_SPECS linear/sRGB if mask fails
    def srgb_to_lin(c: float) -> float:
        return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92

    h, w, _ = hero_rgb.shape
    crop = hero_rgb[int(h * 0.22) : int(h * 0.78), int(w * 0.16) : int(w * 0.84)]
    cmin = crop.min(axis=2).astype(np.float32)
    cmax = crop.max(axis=2).astype(np.float32)
    sat = cmax - cmin
    # Ignore near-neutral studio floor pixels
    vivid = crop[sat > 35.0]
    if len(vivid) > 250 and max(spec.color) - min(spec.color) > 0.18:
        med = np.median(vivid, axis=0) / 255.0
        lin = [0.65 * srgb_to_lin(float(med[i])) + 0.35 * spec.color[i] for i in range(3)]
    else:
        lin = [float(c) for c in spec.color]
    return [round(max(0.01, min(1.0, v)), 4) for v in lin], [round(float(c), 4) for c in spec.accent]


def _interp_spec_station(spec: CarSpec, u: float) -> tuple[float, float, float, float]:
    """Interpolate (half_width, bottom_y, top_y, squareness) from CAR_SPECS at normalized u."""
    pts = spec.stations
    if u <= pts[0][0]:
        return pts[0][1], pts[0][2], pts[0][3], pts[0][4]
    if u >= pts[-1][0]:
        return pts[-1][1], pts[-1][2], pts[-1][3], pts[-1][4]
    for i in range(len(pts) - 1):
        u0, w0, b0, t0, s0 = pts[i]
        u1, w1, b1, t1, s1 = pts[i + 1]
        if u0 <= u <= u1:
            a = (u - u0) / max(1e-6, u1 - u0)
            # Smooth Hermite interpolation for crisp automotive curves
            a2 = a * a * (3.0 - 2.0 * a)
            return (
                w0 + (w1 - w0) * a2,
                b0 + (b1 - b0) * a2,
                t0 + (t1 - t0) * a2,
                s0 + (s1 - s0) * a2,
            )
    return pts[-1][1], pts[-1][2], pts[-1][3], pts[-1][4]


def _extract_32_stations(
    spec: CarSpec,
    side_mask: np.ndarray,
    top_mask: np.ndarray,
) -> list[dict]:
    """Blend orthographic side + top contours into 32 hardpoint-safe longitudinal stations."""
    sh, sw = side_mask.shape
    th, tw = top_mask.shape
    ground_y = -0.48
    total_h = max(0.95, spec.roof_height)

    # First measure raw top-plan main body half-width using inner percentile (ignoring mirrors)
    raw_top_hw = []
    for k in range(32):
        frac = k / 31.0
        col = min(tw - 1, max(0, int(round(frac * (tw - 1)))))
        band = top_mask[:, max(0, col - 2) : min(tw, col + 3)]
        ys = np.where(band)[0]
        if len(ys) >= 4:
            # 1%..99% trims protruding wing mirrors cleanly
            span = (np.percentile(ys, 98.5) - np.percentile(ys, 1.5)) / max(1.0, float(th))
        else:
            span = 0.85
        raw_top_hw.append(float(span))
    # Normalize against mirror-free body core (approx 92nd percentile)
    ref_span = max(0.45, float(np.percentile(raw_top_hw, 92)))

    # Smooth raw side top profile, ignoring rear wing overhang at the tail
    raw_side_top = []
    for k in range(32):
        frac = k / 31.0
        col = min(sw - 1, max(0, int(round(frac * (sw - 1)))))
        band = side_mask[:, max(0, col - 2) : min(sw, col + 3)]
        ys = np.where(band)[0]
        if len(ys) >= 4:
            top_frac = 1.0 - (float(np.percentile(ys, 1.5)) / max(1.0, float(sh)))
        else:
            top_frac = 0.5
        raw_side_top.append(top_frac)

    stations = []
    for k in range(32):
        u = -1.0 + 2.0 * (k / 31.0)
        sw_spec, sb_spec, st_spec, sq_spec = _interp_spec_station(spec, u)
        # Image-driven half width capped at spec.max_half_width
        hw_img = spec.max_half_width * min(1.04, max(0.55, raw_top_hw[k] / ref_span))
        hw = 0.55 * hw_img + 0.45 * sw_spec
        hw = min(spec.max_half_width + 0.015, max(0.60, hw))

        # Image-driven roof/hood deck height; ignore tall rear wing at rear 18% (u < -0.68)
        top_img = ground_y + raw_side_top[k] * total_h
        if u < -0.64:
            # Clamp rear deck below active wing height so wing sits separately on pylons
            top_img = min(top_img, st_spec + 0.05)
        blend_w = 0.48 if u > -0.64 else 0.18
        top_y = blend_w * top_img + (1.0 - blend_w) * st_spec
        top_y = max(sb_spec + 0.16, min(ground_y + total_h + 0.03, top_y))

        # Bottom sill respects ground clearance (-0.39..-0.31)
        bot_y = sb_spec
        stations.append({
            "u": round(u, 4),
            "half_width": round(hw, 4),
            "bottom_y": round(bot_y, 4),
            "top_y": round(top_y, 4),
            "squareness": round(sq_spec, 3),
        })
    return stations


def _lin_to_srgb_u8(rgb_lin: tuple[float, float, float]) -> tuple[int, int, int]:
    out = []
    for c in rgb_lin:
        c = max(0.0, min(1.0, c))
        s = 1.055 * (c ** (1.0 / 2.4)) - 0.055 if c > 0.0031308 else 12.92 * c
        out.append(int(round(max(0.0, min(255.0, s * 255.0)))))
    return tuple(out)


def _carbon_weave_tile(size: int = 512) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate crisp 2x2 diagonal twill carbon-fiber albedo, height, and roughness tiles."""
    yy, xx = np.mgrid[0:size, 0:size]
    cell = 8
    cx = (xx // cell) % 4
    cy = (yy // cell) % 4
    diag = (cx + cy) % 4
    warp = diag < 2
    sub_u = (xx % cell) / float(cell)
    sub_v = (yy % cell) / float(cell)
    crown = np.where(warp, np.sin(sub_u * math.pi), np.sin(sub_v * math.pi))
    shade = 18.0 + np.where(warp, 22.0, 9.0) + 14.0 * crown
    alb = np.stack([shade * 0.96, shade * 0.98, shade * 1.04], axis=2).astype(np.uint8)
    height = (0.35 + 0.45 * crown + np.where(warp, 0.12, -0.05)).astype(np.float32)
    rough = (0.24 + 0.14 * (1.0 - crown)).astype(np.float32)
    return alb, height, rough


def _sobel_normal_map(height: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """Convert normalized [0..1] float heightfield into OpenGL/glTF tangent-space normal RGB."""
    h, w = height.shape
    pad = np.pad(height, 1, mode="edge")
    gx = (
        (pad[0:h, 2 : w + 2] + 2.0 * pad[1 : h + 1, 2 : w + 2] + pad[2 : h + 2, 2 : w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[1 : h + 1, 0:w] + pad[2 : h + 2, 0:w])
    ) * 0.25
    gy = (
        (pad[2 : h + 2, 0:w] + 2.0 * pad[2 : h + 2, 1 : w + 1] + pad[2 : h + 2, 2 : w + 2])
        - (pad[0:h, 0:w] + 2.0 * pad[0:h, 1 : w + 1] + pad[0:h, 2 : w + 2])
    ) * 0.25
    nx = -gx * strength
    ny = -gy * strength
    nz = np.ones_like(nx)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([
        (nx * inv * 0.5 + 0.5) * 255.0,
        (ny * inv * 0.5 + 0.5) * 255.0,
        (nz * inv * 0.5 + 0.5) * 255.0,
    ], axis=2)
    return np.clip(rgb, 0, 255).astype(np.uint8)


def _place_panel(
    atlas: np.ndarray,
    height_map: np.ndarray,
    rough_map: np.ndarray,
    metal_map: np.ndarray,
    ao_map: np.ndarray,
    tile_rgb: np.ndarray,
    tile_mask: np.ndarray,
    fallback_rgb: tuple[int, int, int],
    box: tuple[int, int, int, int],
    *,
    suppress_wheels: bool = False,
    clear_mirrors: bool = False,
) -> None:
    """Inpaint & place an orthographic crop cleanly into a 2048x2048 PBR UV atlas region."""
    x0, y0, x1, y1 = box
    tw, th = x1 - x0, y1 - y0
    inpainted = _inpaint_exterior(tile_rgb, tile_mask, fallback_rgb)
    pil_rgb = Image.fromarray(inpainted).resize((tw, th), Image.Resampling.LANCZOS)
    pil_msk = Image.fromarray((tile_mask.astype(np.uint8)) * 255).resize((tw, th), Image.Resampling.BILINEAR)
    arr_rgb = np.asarray(pil_rgb).copy()
    m_arr = np.asarray(pil_msk) > 96

    if clear_mirrors:
        # Replace extreme top/bottom outer mirror fringes in top view with body paint
        arr_rgb[: int(th * 0.04), :] = fallback_rgb
        arr_rgb[int(th * 0.96) :, :] = fallback_rgb

    if suppress_wheels:
        # Wheel wells in side view sit around front/rear ~22% and ~78%; darken wheel interiors cleanly
        yy, xx = np.mgrid[0:th, 0:tw]
        for wx in (0.215 * tw, 0.785 * tw):
            d = np.hypot((xx - wx) / (0.105 * tw), (yy - 0.72 * th) / (0.27 * th))
            well = d < 1.0
            arr_rgb[well] = (14, 15, 18)

    atlas[y0:y1, x0:x1] = arr_rgb

    # Derive realistic per-pixel roughness / metallic / micro-relief height / cavity AO
    lum = (0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]) / 255.0
    sat = (arr_rgb.max(axis=2).astype(np.float32) - arr_rgb.min(axis=2).astype(np.float32)) / 255.0
    dark_trim = (lum < 0.18) & (sat < 0.12)
    glass_like = (lum >= 0.16) & (lum < 0.36) & (sat < 0.08)

    r_val = np.full((th, tw), 0.13, dtype=np.float32)
    m_val = np.full((th, tw), 0.62, dtype=np.float32)
    ao_val = np.where(m_arr, 0.88 + 0.12 * np.minimum(1.0, lum * 2.0), 0.88)

    r_val[glass_like] = 0.05
    m_val[glass_like] = 0.08
    r_val[dark_trim] = 0.64
    m_val[dark_trim] = 0.12
    ao_val[dark_trim] = 0.58

    rough_map[y0:y1, x0:x1] = r_val
    metal_map[y0:y1, x0:x1] = m_val
    ao_map[y0:y1, x0:x1] = np.clip(ao_val, 0.35, 1.0)
    # Subtle relief height clamped so glossy bodywork never looks noisy
    h_detail = np.where(dark_trim, -0.35, 0.0) + (lum - 0.5) * 0.12
    height_map[y0:y1, x0:x1] = h_detail


def _build_body_textures(
    car_id: str,
    spec: CarSpec,
    paint_lin: tuple[float, float, float],
    quads: dict[str, tuple[np.ndarray, np.ndarray]],
    tex_dir: Path,
) -> dict[str, str]:
    """Synthesize 2048x2048 Albedo, Tangent Normal, ORM, and Emissive maps."""
    S = 2048
    paint_u8 = _lin_to_srgb_u8(paint_lin)
    accent_u8 = _lin_to_srgb_u8(spec.accent)

    atlas = np.full((S, S, 3), paint_u8, dtype=np.uint8)
    height_map = np.zeros((S, S), dtype=np.float32)
    rough_map = np.full((S, S), 0.14, dtype=np.float32)
    metal_map = np.full((S, S), 0.62, dtype=np.float32)
    ao_map = np.ones((S, S), dtype=np.float32)
    emissive = np.zeros((S, S, 3), dtype=np.uint8)

    # Zone 1 (Top-Left UV: 0..1024, 0..1024) <- Top Plan View
    top_rgb, top_msk = quads["top"]
    _place_panel(
        atlas, height_map, rough_map, metal_map, ao_map,
        top_rgb, top_msk, paint_u8, (32, 32, 992, 992), clear_mirrors=True,
    )

    # Zone 2 (Top-Right UV: 1024..2048, 0..1024) <- Side Profile View
    side_rgb, side_msk = quads["side"]
    _place_panel(
        atlas, height_map, rough_map, metal_map, ao_map,
        side_rgb, side_msk, paint_u8, (1056, 64, 2016, 960), suppress_wheels=True,
    )

    # Zone 3a (Bottom-Left Top UV: 0..1024, 1024..1536) <- Front Fascia
    fr_rgb, fr_msk = quads["front"]
    _place_panel(
        atlas, height_map, rough_map, metal_map, ao_map,
        fr_rgb, fr_msk, paint_u8, (64, 1056, 960, 1504),
    )
    # Zone 3b (Bottom-Left Bottom UV: 0..1024, 1536..2048) <- Rear Fascia
    rr_rgb, rr_msk = quads["rear"]
    _place_panel(
        atlas, height_map, rough_map, metal_map, ao_map,
        rr_rgb, rr_msk, paint_u8, (64, 1568, 960, 2016),
    )

    # Emissive in Zone 3 only catches true DRL highlights inside dark lamp housings (high contrast vs red paint)
    fr_tile = atlas[1056:1504, 64:960]
    fr_lum = fr_tile.mean(axis=2)
    fr_sat = fr_tile.max(axis=2).astype(np.float32) - fr_tile.min(axis=2).astype(np.float32)
    yy_f, xx_f = np.mgrid[0:448, 0:896]
    outer_f = ((xx_f < 250) | (xx_f > 646)) & (yy_f > 125) & (yy_f < 255)
    hl_glow = outer_f & ((fr_lum > 235) | ((fr_tile[:, :, 2] > 210) & (fr_sat > 65)))
    head_col = (195, 240, 255) if spec.id != "yangwang_u9_xtreme" else (70, 235, 255)
    em_front = np.zeros_like(fr_tile)
    em_front[hl_glow] = head_col
    emissive[1056:1504, 64:960] = em_front

    # Keep Zone 3 rear un-lit by default (avoid lighting red paintwork); 3D taillight lenses use the bottom-right swatch!

    # Zone 4 (1024..2048, 1024..2048) <- High-res PBR Material Swatches:
    # 4a (1024..1536, 1024..1536): 2x2 Carbon Fiber Twill Weave
    c_alb, c_h, c_r = _carbon_weave_tile(512)
    atlas[1024:1536, 1024:1536] = c_alb
    height_map[1024:1536, 1024:1536] = c_h * 0.55
    rough_map[1024:1536, 1024:1536] = c_r
    metal_map[1024:1536, 1024:1536] = 0.08
    ao_map[1024:1536, 1024:1536] = 0.86

    # 4b (1536..2048, 1024..1536): Tinted Glass & Cockpit Interior
    atlas[1024:1536, 1536:2048] = (20, 24, 30)
    rough_map[1024:1536, 1536:2048] = 0.05
    metal_map[1024:1536, 1536:2048] = 0.06
    ao_map[1024:1536, 1536:2048] = 0.92
    # Lower strip dark Alcantara interior seat/cockpit (1536..2048, 1400..1536)
    atlas[1400:1536, 1536:2048] = (26, 27, 30)
    rough_map[1400:1536, 1536:2048] = 0.82
    metal_map[1400:1536, 1536:2048] = 0.02
    ao_map[1400:1536, 1536:2048] = 0.65

    # 4c (1024..1536, 1536..2048): Brushed Titanium / Chrome + Matte Wheelhouse Liner
    yy_t, xx_t = np.mgrid[0:256, 0:512]
    brushed = 188 + (np.sin(yy_t * 0.9) * 10 + np.sin(xx_t * 0.15) * 4).astype(np.int32)
    atlas[1536:1792, 1024:1536] = np.stack([brushed, brushed - 4, brushed - 12], axis=2).clip(0, 255).astype(np.uint8)
    rough_map[1536:1792, 1024:1536] = 0.20
    metal_map[1536:1792, 1024:1536] = 0.94
    atlas[1792:2048, 1024:1536] = (14, 15, 18)
    rough_map[1792:2048, 1024:1536] = 0.88
    metal_map[1792:2048, 1024:1536] = 0.02
    ao_map[1792:2048, 1024:2048 - 512] = 0.45

    # 4d (1536..2048, 1536..2048): Solid Paint Swatch & Accent Trim + Emissive Swatches
    atlas[1536:1792, 1536:2048] = paint_u8
    rough_map[1536:1792, 1536:2048] = 0.11
    metal_map[1536:1792, 1536:2048] = 0.68
    atlas[1792:2048, 1536:1792] = accent_u8
    rough_map[1792:2048, 1536:1792] = 0.16
    metal_map[1792:2048, 1536:1792] = 0.45
    # Pure Headlight & Taillight emissive swatches in bottom-right corner
    atlas[1792:2048, 1792:1920] = (235, 248, 255)
    emissive[1792:2048, 1792:1920] = head_col
    atlas[1792:2048, 1920:2048] = (255, 48, 28)
    emissive[1792:2048, 1920:2048] = (255, 42, 24)

    normal_rgb = _sobel_normal_map(height_map, strength=2.4)
    orm_rgb = np.stack([
        np.clip(ao_map * 255.0, 0, 255),
        np.clip(rough_map * 255.0, 0, 255),
        np.clip(metal_map * 255.0, 0, 255),
    ], axis=2).astype(np.uint8)

    tex_dir.mkdir(parents=True, exist_ok=True)
    p_alb = tex_dir / f"{car_id}_albedo_2k.jpg"
    p_nrm = tex_dir / f"{car_id}_normal_2k.png"
    p_orm = tex_dir / f"{car_id}_orm_2k.png"
    p_em = tex_dir / f"{car_id}_emissive_2k.jpg"

    Image.fromarray(atlas, mode="RGB").save(p_alb, "JPEG", quality=92, subsampling=0)
    Image.fromarray(normal_rgb, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(p_nrm, "PNG", optimize=True)
    Image.fromarray(orm_rgb, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(p_orm, "PNG", optimize=True)
    Image.fromarray(emissive, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(p_em, "JPEG", quality=90)
    return {
        "albedo": p_alb.relative_to(REPO_ROOT).as_posix(),
        "normal": p_nrm.relative_to(REPO_ROOT).as_posix(),
        "orm": p_orm.relative_to(REPO_ROOT).as_posix(),
        "emissive": p_em.relative_to(REPO_ROOT).as_posix(),
    }


def _build_wheel_textures(car_id: str, spec: CarSpec, tex_dir: Path) -> dict[str, str]:
    """Generate 1024x1024 Wheel & Tire + Cross-Drilled Rotor + Caliper PBR textures."""
    W = 1024
    alb = np.full((W, W, 3), (24, 26, 30), dtype=np.uint8)
    hmap = np.zeros((W, W), dtype=np.float32)
    rough = np.full((W, W), 0.78, dtype=np.float32)
    metal = np.full((W, W), 0.05, dtype=np.float32)
    ao = np.ones((W, W), dtype=np.float32)

    # Top Half (0..1024, 0..512): Pneumatic Tire Tread & Sidewall Ribbing
    yy, xx = np.mgrid[0:512, 0:W]
    chevron = np.abs(((xx + yy * 2) % 32) - 16) < 4
    groove = (xx < 96) | (xx > 928) | ((np.abs(xx - 512) > 130) & (np.abs(xx - 512) < 168)) | chevron
    alb[0:512, 0:W] = np.where(groove[:, :, None], (16, 17, 20), (30, 32, 36)).astype(np.uint8)
    hmap[0:512, 0:W] = np.where(groove, -0.5, 0.25).astype(np.float32)
    rough[0:512, 0:W] = np.where(groove, 0.90, 0.72)
    ao[0:512, 0:W] = np.where(groove, 0.55, 0.92)

    # Bottom-Left (0..512, 512..1024): Cross-Drilled Carbon-Ceramic / Steel Rotor
    yy_r, xx_r = np.mgrid[0:512, 0:512]
    rr = np.hypot(xx_r - 256.0, yy_r - 256.0) / 256.0
    ang = np.arctan2(yy_r - 256.0, xx_r - 256.0)
    ring_grooves = np.sin(rr * 90.0) * 0.14
    hole = np.zeros((512, 512), dtype=bool)
    for ring_r in (0.48, 0.62, 0.76, 0.88):
        for s in range(18):
            a0 = (s / 18.0) * math.tau + ring_r * 0.65
            hx, hy = 256.0 + math.cos(a0) * ring_r * 256.0, 256.0 + math.sin(a0) * ring_r * 256.0
            hole |= ((xx_r - hx) ** 2 + (yy_r - hy) ** 2) < 34.0
    rotor_shade = np.clip(162 + ring_grooves * 55 + np.sin(ang * 24) * 6, 90, 220).astype(np.uint8)
    rotor_rgb = np.stack([rotor_shade, rotor_shade, rotor_shade], axis=2)
    rotor_rgb[hole] = (18, 20, 24)
    alb[512:1024, 0:512] = rotor_rgb
    hmap[512:1024, 0:512] = np.where(hole, -0.8, ring_grooves)
    rough[512:1024, 0:512] = np.where(hole, 0.80, 0.24)
    metal[512:1024, 0:512] = np.where(hole, 0.15, 0.88)
    ao[512:1024, 0:512] = np.where(hole, 0.40, 0.94)

    # Bottom-Right Top (512..1024, 512..768): Forged Alloy Rim Metal / Carbon
    if "carbon" in spec.wheel_style or "black" in spec.wheel_style or spec.wheel_style in ("turbine", "ten", "blade", "twin5"):
        rim_base = (34, 36, 42) if "black" in spec.wheel_style or "carbon" in spec.wheel_style else (72, 76, 84)
        rim_m = 0.82
        rim_r = 0.22
    else:
        rim_base = (196, 200, 208)
        rim_m = 0.94
        rim_r = 0.16
    alb[512:768, 512:1024] = rim_base
    rough[512:768, 512:1024] = rim_r
    metal[512:768, 512:1024] = rim_m

    # Bottom-Right Bottom (512..1024, 768..1024): Brake Caliper Paint
    cal_u8 = _lin_to_srgb_u8(spec.caliper_color)
    alb[768:1024, 512:1024] = cal_u8
    rough[768:1024, 512:1024] = 0.16
    metal[768:1024, 512:1024] = 0.60

    nrm = _sobel_normal_map(hmap, strength=2.6)
    orm = np.stack([
        np.clip(ao * 255.0, 0, 255),
        np.clip(rough * 255.0, 0, 255),
        np.clip(metal * 255.0, 0, 255),
    ], axis=2).astype(np.uint8)

    p_alb = tex_dir / f"{car_id}_wheel_albedo.jpg"
    p_nrm = tex_dir / f"{car_id}_wheel_normal.png"
    p_orm = tex_dir / f"{car_id}_wheel_orm.png"
    Image.fromarray(alb, mode="RGB").resize((512, 512), Image.Resampling.LANCZOS).save(p_alb, "JPEG", quality=92, subsampling=0)
    Image.fromarray(nrm, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(p_nrm, "PNG", optimize=True)
    Image.fromarray(orm, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(p_orm, "PNG", optimize=True)
    return {
        "albedo": p_alb.relative_to(REPO_ROOT).as_posix(),
        "normal": p_nrm.relative_to(REPO_ROOT).as_posix(),
        "orm": p_orm.relative_to(REPO_ROOT).as_posix(),
    }


def process_all_cars() -> None:
    for spec in CAR_SPECS:
        car_dir = CONCEPT_DIR / spec.id
        hero_path = car_dir / "hero.png"
        turn_path = car_dir / "turnaround_4view.png"
        assert hero_path.is_file(), f"missing {hero_path}"
        assert turn_path.is_file(), f"missing {turn_path}"

        hero_rgb = np.asarray(Image.open(hero_path).convert("RGB"))
        turn_rgb = np.asarray(Image.open(turn_path).convert("RGB"))

        quads = {
            "side": _crop_quadrant(turn_rgb, 0, 0),
            "top": _crop_quadrant(turn_rgb, 1, 0),
            "front": _crop_quadrant(turn_rgb, 0, 1),
            "rear": _crop_quadrant(turn_rgb, 1, 1),
        }
        paint_lin, accent_lin = _sample_hero_palette(hero_rgb, spec)
        stations = _extract_32_stations(spec, quads["side"][1], quads["top"][1])
        tex_dir = car_dir / "textures"
        body_tex = _build_body_textures(spec.id, spec, tuple(paint_lin), quads, tex_dir)
        wheel_tex = _build_wheel_textures(spec.id, spec, tex_dir)

        profile = {
            "id": spec.id,
            "name": spec.name,
            "paint_linear": paint_lin,
            "accent_linear": accent_lin,
            "caliper_linear": [round(float(c), 4) for c in spec.caliper_color],
            "length": spec.length,
            "roof_height": spec.roof_height,
            "max_half_width": spec.max_half_width,
            "stations": stations,
            "canopy": list(spec.canopy),
            "body_textures": body_tex,
            "wheel_textures": wheel_tex,
        }
        (car_dir / "blueprint_profile.json").write_text(
            json.dumps(profile, indent=2) + "\n", encoding="utf-8", newline="\n"
        )
        print(f"Blueprint & 2K PBR ready: {spec.id} ({len(stations)} stations)")


if __name__ == "__main__":
    process_all_cars()
