"""Extract 8-angle contours, delit palettes, and pure-albedo 2K PBR atlases from matte car sheets."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .car_specs import CAR_SPEC_BY_ID, CAR_SPECS, CarSpec

REPO_ROOT = Path(__file__).resolve().parents[2]
CONCEPT_DIR = REPO_ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d" / "concept_art"


def _car_mask(rgb: np.ndarray) -> np.ndarray:
    """Segment vehicle pixels from pure white matte studio turnaround background."""
    cmin = rgb.min(axis=2).astype(np.float32)
    cmax = rgb.max(axis=2).astype(np.float32)
    sat = cmax - cmin
    darkness = 255.0 - cmin
    mask = (darkness > 24.0) | ((darkness > 10.0) & (sat > 14.0))
    m_img = Image.fromarray((mask.astype(np.uint8)) * 255, mode="L")
    m_img = m_img.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    arr = np.asarray(m_img) > 127
    return arr & ((darkness > 28.0) | (sat > 16.0))


def _largest_bbox(mask: np.ndarray, pad: int = 4) -> tuple[int, int, int, int]:
    """Tight bounding box around main car silhouette, rejecting isolated specks."""
    h, w = mask.shape
    ys, xs = np.where(mask)
    if len(xs) < 64:
        return (0, 0, w, h)
    x0 = max(0, int(np.percentile(xs, 0.25)) - pad)
    x1 = min(w, int(np.percentile(xs, 99.75)) + pad + 1)
    y0 = max(0, int(np.percentile(ys, 0.25)) - pad)
    y1 = min(h, int(np.percentile(ys, 99.75)) + pad + 1)
    if x1 - x0 < 16 or y1 - y0 < 16:
        return (0, 0, w, h)
    return (x0, y0, x1, y1)


def _crop_quadrant(img: np.ndarray, qx: int, qy: int) -> tuple[np.ndarray, np.ndarray]:
    """Crop one quadrant from 2x2 sheet -> (cropped_rgb, cropped_mask)."""
    h, w, _ = img.shape
    hw, hh = w // 2, h // 2
    sub = img[qy * hh : (qy + 1) * hh, qx * hw : (qx + 1) * hw]
    mask = _car_mask(sub)
    x0, y0, x1, y1 = _largest_bbox(mask, pad=2)
    return sub[y0:y1, x0:x1].copy(), mask[y0:y1, x0:x1].copy()


def _srgb_to_lin(c: float) -> float:
    return ((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92


def _lin_to_srgb_u8(rgb_lin: tuple[float, float, float]) -> tuple[int, int, int]:
    out = []
    for c in rgb_lin:
        c = max(0.0, min(1.0, c))
        s = 1.055 * (c ** (1.0 / 2.4)) - 0.055 if c > 0.0031308 else 12.92 * c
        out.append(int(round(max(0.0, min(255.0, s * 255.0)))))
    return tuple(out)


def _sample_delit_palette(
    ortho_rgb: np.ndarray,
    persp_rgb: np.ndarray | None,
    spec: CarSpec,
) -> tuple[list[float], list[float]]:
    """Sample specular-free basecoat paint color from matte reference sheets."""
    is_chromatic_paint = (max(spec.color) - min(spec.color)) > 0.16
    if not is_chromatic_paint:
        # White/silver/black metallic basecoats preserve exact spec intent without grey cast
        return [round(float(c), 4) for c in spec.color], [round(float(c), 4) for c in spec.accent]

    samples = []
    sources = [ortho_rgb] + ([persp_rgb] if persp_rgb is not None else [])
    for src in sources:
        h, w, _ = src.shape
        # Sample upper two quadrants & lower-left (skipping any white background / dark tire pixels)
        crop = src[int(h * 0.05) : int(h * 0.92), int(w * 0.04) : int(w * 0.96)]
        cmin = crop.min(axis=2).astype(np.float32) / 255.0
        cmax = crop.max(axis=2).astype(np.float32) / 255.0
        lum = (0.299 * crop[:, :, 0] + 0.587 * crop[:, :, 1] + 0.114 * crop[:, :, 2]) / 255.0
        sat = cmax - cmin
        # Reject background, black tires/glass, and any residual specular blowout
        keep = (cmin < 0.92) & (lum > 0.08) & (sat > 0.14) & ~((lum > 0.88) & (sat < 0.20))
        pts = crop[keep]
        if len(pts) > 120:
            samples.append(pts)

    if samples:
        merged = np.concatenate(samples, axis=0)
        med = np.median(merged, axis=0) / 255.0
        lin = [0.50 * _srgb_to_lin(float(med[i])) + 0.50 * spec.color[i] for i in range(3)]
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
    front_mask: np.ndarray,
    rear_mask: np.ndarray,
) -> tuple[list[dict], float]:
    """Blend orthographic side/top/front/rear silhouettes into 32 hardpoint-safe stations."""
    sh, sw = side_mask.shape
    th, tw = top_mask.shape
    ground_y = -0.48
    total_h = max(0.95, spec.roof_height)

    # Measure mirror-trimmed width curve from top plan view
    raw_top_hw = []
    for k in range(32):
        frac = k / 31.0
        col = min(tw - 1, max(0, int(round(frac * (tw - 1)))))
        band = top_mask[:, max(0, col - 2) : min(tw, col + 3)]
        ys = np.where(band)[0]
        if len(ys) >= 4:
            span = (np.percentile(ys, 98.5) - np.percentile(ys, 1.5)) / max(1.0, float(th))
        else:
            span = 0.85
        raw_top_hw.append(float(span))
    ref_span = max(0.45, float(np.percentile(raw_top_hw, 92)))

    # Measure roofline / hood deck height from side profile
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

    # Measure cabin-to-shoulder width ratio from upper 22% of front & rear elevations
    def _upper_width_ratio(mask: np.ndarray) -> float | None:
        mh, mw = mask.shape
        body_ys, body_xs = np.where(mask)
        if len(body_xs) < 60:
            return None
        full_w = max(1.0, float(np.percentile(body_xs, 97.5) - np.percentile(body_xs, 2.5)))
        y_top = int(np.percentile(body_ys, 2.0))
        y_band = mask[y_top : min(mh, y_top + max(6, int(mh * 0.22))), :]
        _, uxs = np.where(y_band)
        if len(uxs) < 12:
            return None
        roof_w = float(np.percentile(uxs, 96.0) - np.percentile(uxs, 4.0))
        return max(0.54, min(0.76, roof_w / full_w))

    ratios = [r for r in (_upper_width_ratio(front_mask), _upper_width_ratio(rear_mask)) if r is not None]
    greenhouse_hw_frac = spec.canopy[3]
    if ratios:
        greenhouse_hw_frac = 0.45 * float(np.mean(ratios)) + 0.55 * spec.canopy[3]

    half_len = (spec.length - 0.12) * 0.5
    is_four_door = "four_door" in spec.features
    u_rear, u_front, base_belt_y, _ = spec.canopy

    stations = []
    for k in range(32):
        u = -1.0 + 2.0 * (k / 31.0)
        z_g = u * half_len
        sw_spec, sb_spec, st_spec, sq_spec = _interp_spec_station(spec, u)

        hw_img = spec.max_half_width * min(1.04, max(0.55, raw_top_hw[k] / ref_span))
        hw = 0.50 * hw_img + 0.50 * sw_spec
        hw = min(spec.max_half_width + 0.012, max(0.58, hw))

        top_img = ground_y + raw_side_top[k] * total_h
        # Strip rear wing overhang at tail (u < -0.60) so wing stands cleanly on pylons
        if u < -0.60:
            top_img = min(top_img, st_spec + 0.04)
        blend_w = 0.44 if u > -0.60 else 0.18
        top_y = blend_w * top_img + (1.0 - blend_w) * st_spec
        top_y = max(sb_spec + 0.16, min(ground_y + total_h + 0.02, top_y))

        # Beltline rises smoothly toward rear haunches and dips softly toward front bumper
        front_fender = math.exp(-((z_g - 1.32) / 0.44) ** 2)
        rear_fender = math.exp(-((z_g + 1.32) / 0.48) ** 2)
        fender_crown = (0.046 * front_fender + 0.056 * rear_fender) if not is_four_door else (0.022 * front_fender + 0.026 * rear_fender)
        belt_y = base_belt_y + 0.032 * max(0.0, -u) - 0.055 * max(0.0, u - 0.55)
        belt_y = min(top_y - 0.04, max(sb_spec + 0.22, belt_y))
        hood_dip = 0.026 if (u > 0.35 and not is_four_door) else (0.018 if u > 0.40 else 0.0)

        stations.append({
            "u": round(u, 4),
            "half_width": round(hw, 4),
            "bottom_y": round(sb_spec, 4),
            "top_y": round(top_y, 4),
            "belt_y": round(belt_y, 4),
            "fender_crown": round(fender_crown, 4),
            "hood_dip": round(hood_dip, 4),
            "squareness": round(sq_spec, 3),
        })
    return stations, round(greenhouse_hw_frac, 4)


def _carbon_weave_tile(size: int = 480) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Generate crisp 2x2 diagonal twill carbon-fiber albedo, height, and roughness tiles."""
    yy, xx = np.mgrid[0:size, 0:size]
    cell = 7
    cx = (xx // cell) % 4
    cy = (yy // cell) % 4
    diag = (cx + cy) % 4
    warp = diag < 2
    sub_u = (xx % cell) / float(cell)
    sub_v = (yy % cell) / float(cell)
    crown = np.where(warp, np.sin(sub_u * math.pi), np.sin(sub_v * math.pi))
    shade = 16.0 + np.where(warp, 24.0, 9.0) + 16.0 * crown
    alb = np.stack([shade * 0.96, shade * 0.98, shade * 1.05], axis=2).astype(np.uint8)
    height = (0.35 + 0.50 * crown + np.where(warp, 0.14, -0.06)).astype(np.float32)
    rough = (0.22 + 0.14 * (1.0 - crown)).astype(np.float32)
    return alb, height, rough


def _hex_grille_tile(size: int = 480) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generate crisp deep hexagonal honeycomb air-intake grille PBR swatch."""
    yy, xx = np.mgrid[0:size, 0:size]
    sx = 18.0
    sy = 18.0 * math.sqrt(3.0) * 0.5
    gx = xx / sx
    gy = yy / sy
    # Brick/hex cell distance to nearest two candidate centers
    row = np.floor(gy)
    col = np.floor(gx - 0.5 * (row % 2))
    best_d2 = np.full((size, size), 99.0, dtype=np.float32)
    for dr in (-1, 0, 1):
        rr = row + dr
        x_off = 0.5 * (rr % 2)
        for dc in (-1, 0, 1):
            cc = col + dc
            cx = (cc + x_off + 0.5) * sx
            cy = (rr + 0.5) * sy
            d2 = ((xx - cx) ** 2 + (yy - cy) ** 2) / (sx * 0.5) ** 2
            best_d2 = np.minimum(best_d2, d2)
    dist = np.sqrt(best_d2)
    is_rib = dist > 0.72
    alb = np.where(is_rib[:, :, None], (28, 30, 34), (6, 7, 9)).astype(np.uint8)
    height = np.where(is_rib, 0.45, -0.85).astype(np.float32)
    rough = np.where(is_rib, 0.42, 0.90).astype(np.float32)
    metal = np.where(is_rib, 0.48, 0.04).astype(np.float32)
    ao = np.where(is_rib, 0.90, 0.28).astype(np.float32)
    return alb, height, rough, metal, ao


def _sobel_normal_map(height: np.ndarray, strength: float = 2.6) -> np.ndarray:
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
    rgb = np.stack(
        [
            (nx * inv * 0.5 + 0.5) * 255.0,
            (ny * inv * 0.5 + 0.5) * 255.0,
            (nz * inv * 0.5 + 0.5) * 255.0,
        ],
        axis=2,
    )
    return np.clip(rgb, 0, 255).astype(np.uint8)


def _draw_paint_livery_and_gaps(
    spec: CarSpec,
    paint_u8: tuple[int, int, int],
    accent_u8: tuple[int, int, int],
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Build reflection-free 1024x2048 metallic paint sheet with vector livery & CAD panel shutlines.

    UV mapping for painted coachwork (x in [0..1024], y in [0..2048]):
      px = 512 + 496 * (gx / max_hw)   (x_norm in [-1, 1])
      py = 1024 - 1008 * u             (u = +1 nose at py=16 top, u = -1 tail at py=2032 bottom)
    """
    W, H = 1024, 2048
    img = Image.new("RGB", (W, H), paint_u8)
    draw = ImageDraw.Draw(img)

    # Coordinate helpers: x_norm in [-1..1] lateral, u in [-1..1] tail->nose
    def pt(x_norm: float, u: float) -> tuple[float, float]:
        return (512.0 + 496.0 * x_norm, 1024.0 - 1008.0 * u)

    def poly_sym(pts_pos: list[tuple[float, float]], fill: tuple[int, int, int]) -> None:
        # Left (+x) & right (-x) symmetric shapes or full mirrored outline
        draw.polygon([pt(x, u) for x, u in pts_pos], fill=fill)

    dark_carbon = (20, 22, 26)
    pinstripe_red = (210, 28, 22)

    if spec.id == "coral_arrow":
        # Twin crisp cream racing stripes along entire center spine
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.04, -0.98), (sx * 0.14, -0.98), (sx * 0.14, 0.98), (sx * 0.04, 0.98)],
                accent_u8,
            )
    elif spec.id == "bugatti_veyron":
        # Iconic Veyron two-tone: outer silver flanks + deep sapphire blue central horseshoe spine
        for sx in (-1.0, 1.0):
            poly_sym(
                [
                    (sx * 0.36, -0.98),
                    (sx * 1.02, -0.98),
                    (sx * 1.02, 0.62),
                    (sx * 0.72, 0.42),
                    (sx * 0.56, 0.05),
                    (sx * 0.46, -0.45),
                ],
                accent_u8,
            )
    elif spec.id == "xiaomi_su7_ultra":
        # Dual crisp carbon-slate track stripes down hood/deck
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.03, -0.96), (sx * 0.12, -0.96), (sx * 0.12, 0.97), (sx * 0.03, 0.97)],
                (34, 36, 40),
            )
    elif spec.id == "laferrari":
        # Clean full-crimson bodywork (3D carbon splitter/skirts provide lower black contrast!)
        pass
    elif spec.id == "lambo_aventador_svj":
        # Crisp SVJ Y-hood / front chin contrast accents (keep side flanks pure lime green)
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.24, 0.85), (sx * 0.42, 0.85), (sx * 0.52, 1.00), (sx * 0.18, 1.00)],
                dark_carbon,
            )
    elif spec.id == "yangwang_u9_xtreme":
        # Razor electric-cyan aero pinstripes framing hood ridges
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.24, 0.36), (sx * 0.265, 0.36), (sx * 0.20, 0.96), (sx * 0.175, 0.96)],
                accent_u8,
            )
    elif spec.id == "porsche_918":
        # Acid-green Spyder subtle hood accent pinstripe
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.16, 0.38), (sx * 0.185, 0.38), (sx * 0.14, 0.96), (sx * 0.115, 0.96)],
                accent_u8,
            )
    elif spec.id == "mclaren_p1":
        # Dark carbon hood nostril insert
        poly_sym([(-0.28, 0.54), (0.28, 0.54), (0.22, 0.84), (-0.22, 0.84)], dark_carbon)
    elif spec.id == "koenigsegg_jesko":
        # Full-length central exposed-carbon spine with razor red Attack pinstripe
        poly_sym([(-0.15, -0.98), (0.15, -0.98), (0.15, 0.98), (-0.15, 0.98)], dark_carbon)
        for sx in (-1.0, 1.0):
            poly_sym(
                [(sx * 0.15, -0.98), (sx * 0.175, -0.98), (sx * 0.175, 0.98), (sx * 0.15, 0.98)],
                pinstripe_red,
            )

    alb = np.asarray(img, dtype=np.int16)
    # Tiny deterministic metallic micro-flake texture (+/- 2 RGB levels, ZERO glare streaks!)
    rng = np.random.default_rng(abs(hash(spec.id)) % (2**31))
    flake = rng.integers(-2, 3, size=(H, W, 1), dtype=np.int16)
    alb = np.clip(alb + flake, 0, 255).astype(np.uint8)

    rough = np.full((H, W), 0.13, dtype=np.float32)
    metal = np.full((H, W), 0.68, dtype=np.float32)
    ao = np.full((H, W), 0.98, dtype=np.float32)
    height = np.zeros((H, W), dtype=np.float32)

    # Crisp CAD Panel-Gap Shutlines (mask image -> engraved into height + AO + subtle darkened crease)
    gap_img = Image.new("L", (W, H), 0)
    gdraw = ImageDraw.Draw(gap_img)
    gw = 3

    def line_sym(pts_list: list[tuple[float, float]]) -> None:
        gdraw.line([pt(x, u) for x, u in pts_list], fill=255, width=gw)
        gdraw.line([pt(-x, u) for x, u in pts_list], fill=255, width=gw)

    # Front bumper cutline & hood shutlines
    gdraw.line([pt(-0.88, 0.72), pt(-0.34, 0.80), pt(0.34, 0.80), pt(0.88, 0.72)], fill=255, width=gw)
    line_sym([(0.34, 0.80), (0.48, 0.64), (0.58, 0.42)])
    # Door vertical cutlines + rocker horizontal seam
    u_rear, u_front, _, _ = spec.canopy
    door_f = min(0.45, u_front - 0.02)
    door_r = max(-0.55, u_rear - 0.06)
    line_sym([(0.56, door_f), (0.86, door_f - 0.05), (0.94, door_f - 0.08)])
    if "four_door" in spec.features:
        door_m = 0.5 * (door_f + door_r) - 0.04
        line_sym([(0.64, door_m), (0.90, door_m), (0.94, door_m)])
    line_sym([(0.62, door_r), (0.88, door_r - 0.06), (0.94, door_r - 0.10)])
    # Rear bumper & deck shutlines
    gdraw.line([pt(-0.86, -0.78), pt(-0.42, -0.84), pt(0.42, -0.84), pt(0.86, -0.78)], fill=255, width=gw)
    line_sym([(0.56, -0.44), (0.52, -0.78)])

    gap_mask = (np.asarray(gap_img, dtype=np.float32) / 255.0)
    gap_smooth = np.asarray(gap_img.filter(ImageFilter.GaussianBlur(radius=1.1)), dtype=np.float32) / 255.0
    alb_f = alb.astype(np.float32) * (1.0 - 0.58 * gap_mask[:, :, None])
    alb = np.clip(alb_f, 0, 255).astype(np.uint8)
    height -= 0.82 * gap_smooth
    ao = np.clip(ao - 0.52 * gap_smooth, 0.35, 1.0)
    rough = np.clip(rough + 0.35 * gap_mask, 0.10, 0.85)
    return alb, height, rough, metal, ao


def _build_body_textures(
    car_id: str,
    spec: CarSpec,
    paint_lin: tuple[float, float, float],
    tex_dir: Path,
) -> dict[str, str]:
    """Synthesize pure-albedo 2048x2048 PBR atlas (ZERO baked glare, sharp CAD seams + swatches)."""
    S = 2048
    paint_u8 = _lin_to_srgb_u8(paint_lin)
    accent_u8 = _lin_to_srgb_u8(spec.accent)

    atlas = np.full((S, S, 3), paint_u8, dtype=np.uint8)
    height_map = np.zeros((S, S), dtype=np.float32)
    rough_map = np.full((S, S), 0.14, dtype=np.float32)
    metal_map = np.full((S, S), 0.68, dtype=np.float32)
    ao_map = np.ones((S, S), dtype=np.float32)
    emissive = np.zeros((S, S, 3), dtype=np.uint8)

    # Left half (0..1024, 0..2048): Pure metallic paint + crisp vector livery + CAD panel seams
    p_alb, p_h, p_r, p_m, p_ao = _draw_paint_livery_and_gaps(spec, paint_u8, accent_u8)
    atlas[:, 0:1024] = p_alb
    height_map[:, 0:1024] = p_h
    rough_map[:, 0:1024] = p_r
    metal_map[:, 0:1024] = p_m
    ao_map[:, 0:1024] = p_ao

    # Right half top-left (1024..1536, 0..512): 2x2 Carbon Fiber Twill
    c_alb, c_h, c_r = _carbon_weave_tile(512)
    atlas[0:512, 1024:1536] = c_alb
    height_map[0:512, 1024:1536] = c_h * 0.65
    rough_map[0:512, 1024:1536] = c_r
    metal_map[0:512, 1024:1536] = 0.08
    ao_map[0:512, 1024:1536] = 0.88

    # Right half top-right (1536..2048, 0..512): Hexagonal Honeycomb Air-Intake Grille Mesh
    g_alb, g_h, g_r, g_m, g_ao = _hex_grille_tile(512)
    atlas[0:512, 1536:2048] = g_alb
    height_map[0:512, 1536:2048] = g_h
    rough_map[0:512, 1536:2048] = g_r
    metal_map[0:512, 1536:2048] = g_m
    ao_map[0:512, 1536:2048] = g_ao

    # (1024..1536, 512..896): Deep Smoked Automotive Glass
    atlas[512:896, 1024:1536] = (15, 20, 27)
    rough_map[512:896, 1024:1536] = 0.04
    metal_map[512:896, 1024:1536] = 0.10
    ao_map[512:896, 1024:1536] = 0.96

    # (1536..2048, 512..896): Satin Anodized Black Pillar & Window Trim
    atlas[512:896, 1536:2048] = (20, 22, 26)
    rough_map[512:896, 1536:2048] = 0.34
    metal_map[512:896, 1536:2048] = 0.22
    ao_map[512:896, 1536:2048] = 0.85

    # (1024..1536, 896..1152): Matte Charcoal Alcantara Cockpit Interior
    atlas[896:1152, 1024:1536] = (32, 34, 38)
    rough_map[896:1152, 1024:1536] = 0.86
    metal_map[896:1152, 1024:1536] = 0.02
    ao_map[896:1152, 1024:1536] = 0.62

    # (1536..2048, 896..1152): Accent Trim Metallic Paint
    atlas[896:1152, 1536:2048] = accent_u8
    rough_map[896:1152, 1536:2048] = 0.14
    metal_map[896:1152, 1536:2048] = 0.62
    ao_map[896:1152, 1536:2048] = 0.96

    # (1024..1536, 1152..1536): Brushed Titanium / Chrome
    yy_t, xx_t = np.mgrid[0:384, 0:512]
    brushed = 202 + (np.sin(yy_t * 0.9) * 8 + np.sin(xx_t * 0.15) * 4).astype(np.int32)
    atlas[1152:1536, 1024:1536] = np.stack([brushed, brushed - 3, brushed - 8], axis=2).clip(0, 255).astype(np.uint8)
    rough_map[1152:1536, 1024:1536] = 0.15
    metal_map[1152:1536, 1024:1536] = 0.95

    # (1536..2048, 1152..1536): Matte Black Underbody / Wheelhouse / Lamp Bucket Liner
    atlas[1152:1536, 1536:2048] = (12, 13, 16)
    rough_map[1152:1536, 1536:2048] = 0.88
    metal_map[1152:1536, 1536:2048] = 0.02
    ao_map[1152:1536, 1536:2048] = 0.42

    # (1024..2048, 1536..2048): Pure LED Emissive Swatches (Headlight DRL, Taillight LED, Amber Turn)
    head_col = (232, 246, 255) if spec.id != "yangwang_u9_xtreme" else (78, 236, 255)
    atlas[1536:2048, 1024:1536] = (242, 248, 255)
    emissive[1536:2048, 1024:1536] = head_col
    rough_map[1536:2048, 1024:1536] = 0.08
    metal_map[1536:2048, 1024:1536] = 0.10

    atlas[1536:2048, 1536:1792] = (255, 44, 24)
    emissive[1536:2048, 1536:1792] = (255, 34, 18)
    rough_map[1536:2048, 1536:1792] = 0.10
    metal_map[1536:2048, 1536:1792] = 0.10

    atlas[1536:2048, 1792:2048] = (255, 148, 24)
    emissive[1536:2048, 1792:2048] = (215, 105, 12)
    rough_map[1536:2048, 1792:2048] = 0.12
    metal_map[1536:2048, 1792:2048] = 0.10

    normal_rgb = _sobel_normal_map(height_map, strength=2.6)
    orm_rgb = np.stack(
        [
            np.clip(ao_map * 255.0, 0, 255),
            np.clip(rough_map * 255.0, 0, 255),
            np.clip(metal_map * 255.0, 0, 255),
        ],
        axis=2,
    ).astype(np.uint8)

    tex_dir.mkdir(parents=True, exist_ok=True)
    p_alb = tex_dir / f"{car_id}_albedo_2k.jpg"
    p_nrm = tex_dir / f"{car_id}_normal_2k.png"
    p_orm = tex_dir / f"{car_id}_orm_2k.png"
    p_em = tex_dir / f"{car_id}_emissive_2k.jpg"

    Image.fromarray(atlas, mode="RGB").save(p_alb, "JPEG", quality=93, subsampling=0)
    Image.fromarray(normal_rgb, mode="RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(
        p_nrm, "PNG", optimize=True
    )
    Image.fromarray(orm_rgb, mode="RGB").resize((1024, 1024), Image.Resampling.BILINEAR).save(
        p_orm, "PNG", optimize=True
    )
    Image.fromarray(emissive, mode="RGB").resize((512, 512), Image.Resampling.BILINEAR).save(
        p_em, "JPEG", quality=92
    )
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

    yy, xx = np.mgrid[0:512, 0:W]
    chevron = np.abs(((xx + yy * 2) % 32) - 16) < 4
    groove = (xx < 96) | (xx > 928) | ((np.abs(xx - 512) > 130) & (np.abs(xx - 512) < 168)) | chevron
    alb[0:512, 0:W] = np.where(groove[:, :, None], (16, 17, 20), (30, 32, 36)).astype(np.uint8)
    hmap[0:512, 0:W] = np.where(groove, -0.5, 0.25).astype(np.float32)
    rough[0:512, 0:W] = np.where(groove, 0.90, 0.72)
    ao[0:512, 0:W] = np.where(groove, 0.55, 0.92)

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

    cal_u8 = _lin_to_srgb_u8(spec.caliper_color)
    alb[768:1024, 512:1024] = cal_u8
    rough[768:1024, 512:1024] = 0.16
    metal[768:1024, 512:1024] = 0.60

    nrm = _sobel_normal_map(hmap, strength=2.6)
    orm = np.stack(
        [
            np.clip(ao * 255.0, 0, 255),
            np.clip(rough * 255.0, 0, 255),
            np.clip(metal * 255.0, 0, 255),
        ],
        axis=2,
    ).astype(np.uint8)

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


def process_car(spec: CarSpec) -> None:
    car_dir = CONCEPT_DIR / spec.id
    ortho_matte = car_dir / "ortho_4view_matte.png"
    persp_matte = car_dir / "perspective_4view_matte.png"
    ortho_path = ortho_matte if ortho_matte.is_file() else (car_dir / "turnaround_4view.png")
    assert ortho_path.is_file(), f"missing orthographic turnaround sheet in {car_dir}"

    ortho_rgb = np.asarray(Image.open(ortho_path).convert("RGB"))
    persp_rgb = (
        np.asarray(Image.open(persp_matte).convert("RGB"))
        if persp_matte.is_file()
        else (
            np.asarray(Image.open(car_dir / "hero.png").convert("RGB"))
            if (car_dir / "hero.png").is_file()
            else None
        )
    )

    quads = {
        "side": _crop_quadrant(ortho_rgb, 0, 0),
        "top": _crop_quadrant(ortho_rgb, 1, 0),
        "front": _crop_quadrant(ortho_rgb, 0, 1),
        "rear": _crop_quadrant(ortho_rgb, 1, 1),
    }
    paint_lin, accent_lin = _sample_delit_palette(ortho_rgb, persp_rgb, spec)
    stations, gh_hw_frac = _extract_32_stations(
        spec,
        quads["side"][1],
        quads["top"][1],
        quads["front"][1],
        quads["rear"][1],
    )
    tex_dir = car_dir / "textures"
    body_tex = _build_body_textures(spec.id, spec, tuple(paint_lin), tex_dir)
    wheel_tex = _build_wheel_textures(spec.id, spec, tex_dir)

    profile = {
        "id": spec.id,
        "name": spec.name,
        "sheet_mode": "matte_8view" if ortho_matte.is_file() else "legacy_4view",
        "paint_linear": paint_lin,
        "accent_linear": accent_lin,
        "caliper_linear": [round(float(c), 4) for c in spec.caliper_color],
        "length": spec.length,
        "roof_height": spec.roof_height,
        "max_half_width": spec.max_half_width,
        "greenhouse_hw_frac": gh_hw_frac,
        "stations": stations,
        "canopy": list(spec.canopy),
        "body_textures": body_tex,
        "wheel_textures": wheel_tex,
    }
    (car_dir / "blueprint_profile.json").write_text(
        json.dumps(profile, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Blueprint v2 & pure-albedo 2K PBR ready: {spec.id} ({len(stations)} stations, {profile['sheet_mode']})")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--car", action="append", default=None, help="Specific car ID(s) to process")
    args = parser.parse_args()
    specs = [CAR_SPEC_BY_ID[cid] for cid in args.car] if args.car else list(CAR_SPECS)
    for spec in specs:
        process_car(spec)


if __name__ == "__main__":
    main()
