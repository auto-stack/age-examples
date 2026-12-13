#!/usr/bin/env python3
"""Procedural Seamless PBR Texture & Industrial Stencil Generator (`age_pbr_painter.py`).

Generates tileable glTF-ready PBR texture triplets up to 2048x2048:
  - <name>_albedo.png  (sRGB RGBA)
  - <name>_normal.png  (Tangent-space +Y OpenGL RGB)
  - <name>_orm.png     (Linear RGB: R=AO, G=Roughness, B=Metallic)

Usage:
  python tools/asset_pipeline/age_pbr_painter.py --preset gunmetal_worn --size 1024 --out ./tex
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

PRESETS = (
    "gunmetal_worn",
    "polymer_tactical",
    "wood_rifle",
    "olive_drab_metal",
    "kevlar_weave",
    "desert_camo_cloth",
    "tactical_leather",
    "sandstone_plaster",
    "dust2_asphalt_ground",
    "military_crate_wood",
    "corrugated_steel",
    "sandbag_burlap",
)


def _tile_noise(rng: np.random.Generator, size: int, grid: int) -> np.ndarray:
    """Periodic bilinear-upsampled noise guaranteed seamless at UV borders."""
    base = rng.random((grid, grid), dtype=np.float32)
    coords = np.linspace(0.0, float(grid), size, endpoint=False, dtype=np.float32)
    x0 = np.floor(coords).astype(np.int32) % grid
    x1 = (x0 + 1) % grid
    tx = (coords - np.floor(coords)).astype(np.float32)
    sx = tx * tx * (3.0 - 2.0 * tx)
    row = base[x0, :] * (1.0 - sx[:, None]) + base[x1, :] * sx[:, None]
    out = row[:, x0] * (1.0 - sx[None, :]) + row[:, x1] * sx[None, :]
    return out.astype(np.float32)


def _fbm(rng: np.random.Generator, size: int, octaves: tuple[tuple[int, float], ...]) -> np.ndarray:
    acc = np.zeros((size, size), dtype=np.float32)
    norm = 0.0
    for grid, weight in octaves:
        g = max(2, min(grid, size))
        acc += _tile_noise(rng, size, g) * weight
        norm += weight
    return (acc / max(norm, 1e-6)).astype(np.float32)


def _directional_streak(rng: np.random.Generator, size: int, rows: int, sigma_x: float) -> np.ndarray:
    grid = _tile_noise(rng, size, max(4, rows))
    fine = rng.normal(0.0, 0.25, (size, size)).astype(np.float32)
    combined = 0.65 * grid + 0.35 * fine
    streaked = gaussian_filter(combined, sigma=(0.6, sigma_x), mode="wrap")
    lo, hi = float(streaked.min()), float(streaked.max())
    return ((streaked - lo) / max(hi - lo, 1e-5)).astype(np.float32)


def _height_to_normal(height: np.ndarray, strength: float = 2.4) -> np.ndarray:
    """Convert periodic [0,1] heightmap to tangent-space +Y RGB uint8 normal map."""
    h = height.astype(np.float32)
    # Periodic Sobel-style derivatives
    dx = (
        np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), -1, axis=1) - np.roll(np.roll(h, -1, axis=0), 1, axis=1))
        + 0.5 * (np.roll(np.roll(h, 1, axis=0), -1, axis=1) - np.roll(np.roll(h, 1, axis=0), 1, axis=1))
    ) * 0.5
    dy = (
        np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), -1, axis=1) - np.roll(np.roll(h, 1, axis=0), -1, axis=1))
        + 0.5 * (np.roll(np.roll(h, -1, axis=0), 1, axis=1) - np.roll(np.roll(h, 1, axis=0), 1, axis=1))
    ) * 0.5
    nx = -dx * strength
    ny = dy * strength  # +Y points upward in OpenGL/glTF tangent space
    nz = np.ones_like(h, dtype=np.float32)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    rgb = np.stack(
        [
            np.clip((nx * inv_len * 0.5 + 0.5) * 255.0, 0.0, 255.0),
            np.clip((ny * inv_len * 0.5 + 0.5) * 255.0, 0.0, 255.0),
            np.clip((nz * inv_len * 0.5 + 0.5) * 255.0, 0.0, 255.0),
        ],
        axis=-1,
    ).astype(np.uint8)
    return rgb


def _mix_rgb(a: tuple[float, float, float], b: tuple[float, float, float], t: np.ndarray) -> np.ndarray:
    t3 = np.clip(t, 0.0, 1.0)[..., None]
    ca = np.array(a, dtype=np.float32)[None, None, :]
    cb = np.array(b, dtype=np.float32)[None, None, :]
    return ca * (1.0 - t3) + cb * t3


def _build_preset_arrays(preset: str, size: int, seed: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset {preset!r}. Expected one of {PRESETS}")

    rng = np.random.default_rng(seed)
    u = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[None, :]
    v = np.linspace(0.0, 1.0, size, endpoint=False, dtype=np.float32)[:, None]

    n_macro = _fbm(rng, size, ((4, 0.5), (8, 0.3), (16, 0.2)))
    n_med = _fbm(rng, size, ((16, 0.45), (32, 0.35), (64, 0.20)))
    n_fine = _fbm(rng, size, ((64, 0.4), (128, 0.35), (min(size, 256), 0.25)))

    alpha = np.full((size, size), 1.0, dtype=np.float32)

    if preset == "gunmetal_worn":
        brush = _directional_streak(rng, size, max(16, size // 8), sigma_x=max(6.0, size / 48.0))
        wear = np.clip((n_macro - 0.56) * 2.4, 0.0, 1.0)
        albedo = _mix_rgb((0.11, 0.12, 0.135), (0.20, 0.21, 0.23), 0.55 * brush + 0.45 * n_med)
        albedo = albedo * (1.0 - 0.18 * wear[..., None]) + np.array([0.42, 0.44, 0.47], dtype=np.float32) * wear[..., None] * 0.42
        height = 0.5 * brush + 0.3 * n_fine + 0.2 * (1.0 - wear)
        ao = np.clip(0.84 + 0.16 * brush - 0.10 * (1.0 - n_med), 0.5, 1.0)
        roughness = np.clip(0.38 - 0.16 * wear + 0.10 * (1.0 - brush) + 0.06 * n_fine, 0.16, 0.62)
        metallic = np.clip(0.88 + 0.08 * wear - 0.04 * (1.0 - brush), 0.72, 0.98)
        nrm_strength = 1.6

    elif preset == "polymer_tactical":
        dimples = 0.5 + 0.5 * np.sin(u * np.pi * max(40, size // 8)) * np.sin(v * np.pi * max(40, size // 8))
        stipple = np.clip(0.55 * dimples + 0.45 * n_fine, 0.0, 1.0)
        albedo = _mix_rgb((0.065, 0.070, 0.078), (0.115, 0.122, 0.132), 0.6 * stipple + 0.4 * n_macro)
        height = stipple * 0.75 + n_med * 0.25
        ao = np.clip(0.75 + 0.25 * dimples, 0.5, 1.0)
        roughness = np.clip(0.68 - 0.18 * n_macro + 0.14 * (1.0 - dimples), 0.44, 0.88)
        metallic = np.full((size, size), 0.03, dtype=np.float32)
        nrm_strength = 2.6

    elif preset == "wood_rifle":
        ring_phase = (v * 9.0 + n_macro * 2.2 + n_med * 0.55) * np.pi * 2.0
        grain = 0.5 + 0.5 * np.sin(ring_phase)
        pores = _directional_streak(rng, size, max(12, size // 12), sigma_x=max(8.0, size / 32.0))
        t = 0.62 * grain + 0.23 * pores + 0.15 * n_macro
        albedo = _mix_rgb((0.18, 0.075, 0.032), (0.44, 0.21, 0.092), t)
        height = 0.45 * grain + 0.35 * pores + 0.20 * n_fine
        ao = np.clip(0.82 + 0.18 * pores, 0.6, 1.0)
        roughness = np.clip(0.32 + 0.22 * (1.0 - grain) + 0.10 * n_fine, 0.22, 0.65)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 2.0

    elif preset == "olive_drab_metal":
        chip = np.clip((n_med - 0.64) * 3.5, 0.0, 1.0)
        rust = np.clip((n_macro - 0.68) * 3.0, 0.0, 1.0) * (1.0 - 0.4 * chip)
        paint = _mix_rgb((0.17, 0.21, 0.13), (0.25, 0.30, 0.18), n_macro)
        steel = _mix_rgb((0.36, 0.38, 0.40), (0.50, 0.52, 0.55), n_fine)
        rust_col = _mix_rgb((0.34, 0.15, 0.07), (0.48, 0.22, 0.09), n_med)
        albedo = paint * (1.0 - chip[..., None]) + steel * chip[..., None]
        albedo = albedo * (1.0 - rust[..., None] * 0.75) + rust_col * (rust[..., None] * 0.75)
        height = 0.55 * (1.0 - chip) + 0.25 * n_med + 0.20 * n_fine
        ao = np.clip(0.85 - 0.20 * chip - 0.15 * rust, 0.45, 1.0)
        roughness = np.clip(0.54 - 0.24 * chip + 0.26 * rust + 0.08 * n_fine, 0.24, 0.90)
        metallic = np.clip(0.18 + 0.72 * chip * (1.0 - rust), 0.05, 0.92)
        nrm_strength = 2.5

    elif preset == "kevlar_weave":
        kx = np.floor(u * max(48, size // 8)).astype(np.int32)
        ky = np.floor(v * max(48, size // 8)).astype(np.int32)
        warp = (((kx + ky) & 1) == 0).astype(np.float32)
        fx = np.sin((u * max(48, size // 8)) * np.pi) ** 2
        fy = np.sin((v * max(48, size // 8)) * np.pi) ** 2
        weave = np.where(warp > 0.5, fx, fy).astype(np.float32)
        albedo = _mix_rgb((0.08, 0.095, 0.115), (0.15, 0.175, 0.205), 0.65 * weave + 0.35 * n_macro)
        height = 0.75 * weave + 0.25 * n_fine
        ao = np.clip(0.68 + 0.32 * weave, 0.45, 1.0)
        roughness = np.clip(0.62 - 0.16 * weave + 0.10 * n_macro, 0.40, 0.85)
        metallic = np.full((size, size), 0.02, dtype=np.float32)
        nrm_strength = 2.8

    elif preset == "desert_camo_cloth":
        twill = 0.5 + 0.5 * np.sin((u * 96.0 + v * 48.0) * np.pi * 2.0)
        camo_a = np.clip((n_macro - 0.44) * 3.0, 0.0, 1.0)
        camo_b = np.clip((_fbm(rng, size, ((3, 0.6), (6, 0.4))) - 0.58) * 3.6, 0.0, 1.0)
        base = _mix_rgb((0.52, 0.45, 0.34), (0.37, 0.31, 0.22), camo_a)
        base = base * (1.0 - camo_b[..., None]) + np.array([0.28, 0.30, 0.22], dtype=np.float32) * camo_b[..., None]
        albedo = base * (0.88 + 0.16 * twill[..., None])
        height = 0.50 * twill + 0.30 * n_fine + 0.20 * n_med
        ao = np.clip(0.78 + 0.22 * twill - 0.10 * (1.0 - n_macro), 0.55, 1.0)
        roughness = np.clip(0.84 - 0.10 * twill + 0.08 * n_med, 0.65, 0.96)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 2.0

    elif preset == "tactical_leather":
        cells = _fbm(rng, size, ((32, 0.55), (64, 0.45)))
        pores = np.clip((cells - 0.38) * 2.2, 0.0, 1.0)
        albedo = _mix_rgb((0.09, 0.075, 0.068), (0.19, 0.16, 0.145), 0.6 * pores + 0.4 * n_macro)
        height = 0.68 * pores + 0.32 * n_fine
        ao = np.clip(0.72 + 0.28 * pores, 0.5, 1.0)
        roughness = np.clip(0.62 - 0.20 * pores + 0.10 * n_macro, 0.34, 0.82)
        metallic = np.full((size, size), 0.02, dtype=np.float32)
        nrm_strength = 2.6

    elif preset == "sandstone_plaster":
        # Masonry courses with subtle mortar grooves & plaster peel
        row_idx = np.floor(v * 6.0)
        u_shift = (u + (row_idx % 2) * 0.5) % 1.0
        joint_v = np.minimum(np.mod(v * 6.0, 1.0), 1.0 - np.mod(v * 6.0, 1.0))
        joint_u = np.minimum(np.mod(u_shift * 3.0, 1.0), 1.0 - np.mod(u_shift * 3.0, 1.0))
        mortar = np.clip((0.032 - np.minimum(joint_u, joint_v)) / 0.032, 0.0, 1.0)
        peel = np.clip((n_macro - 0.62) * 2.8, 0.0, 1.0) * (1.0 - mortar)
        stone = _mix_rgb((0.68, 0.58, 0.44), (0.79, 0.70, 0.56), 0.55 * n_macro + 0.45 * n_med)
        under_brick = _mix_rgb((0.46, 0.32, 0.23), (0.58, 0.42, 0.30), n_fine)
        albedo = stone * (1.0 - peel[..., None] * 0.72) + under_brick * (peel[..., None] * 0.72)
        albedo *= (1.0 - mortar[..., None] * 0.28)
        height = 0.62 * (1.0 - mortar) * (1.0 - 0.35 * peel) + 0.22 * n_med + 0.16 * n_fine
        ao = np.clip(0.90 - 0.36 * mortar - 0.16 * peel - 0.08 * (1.0 - n_med), 0.40, 1.0)
        roughness = np.clip(0.78 + 0.14 * mortar + 0.10 * peel - 0.08 * n_macro, 0.58, 0.96)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 3.2

    elif preset == "dust2_asphalt_ground":
        # Saltline-inspired concrete/asphalt apron with expansion joints, grit, tire darks & oil dampness
        ju = np.minimum(u, 1.0 - u)
        jv = np.minimum(v, 1.0 - v)
        joint = np.clip((0.014 - np.minimum(ju, jv)) / 0.014, 0.0, 1.0)
        sand_drift = np.clip((n_macro - 0.54) * 2.5, 0.0, 1.0)
        oil_patch = np.clip((_fbm(rng, size, ((3, 0.6), (6, 0.4))) - 0.66) * 3.4, 0.0, 1.0)
        asphalt = _mix_rgb((0.26, 0.25, 0.24), (0.37, 0.35, 0.33), 0.55 * n_med + 0.45 * n_fine)
        sand = _mix_rgb((0.56, 0.49, 0.38), (0.64, 0.57, 0.45), n_med)
        albedo = asphalt * (1.0 - sand_drift[..., None] * 0.52) + sand * (sand_drift[..., None] * 0.52)
        albedo *= (1.0 - 0.42 * joint[..., None]) * (1.0 - 0.26 * oil_patch[..., None])
        height = 0.50 * n_fine + 0.30 * n_med + 0.20 * (1.0 - joint)
        ao = np.clip(0.88 - 0.35 * joint - 0.10 * (1.0 - n_med), 0.45, 1.0)
        roughness = np.clip(0.82 - 0.45 * oil_patch + 0.10 * sand_drift - 0.08 * n_fine, 0.22, 0.96)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 2.6

    elif preset == "military_crate_wood":
        plank_seam = np.clip((0.022 - np.minimum(np.mod(v * 5.0, 1.0), 1.0 - np.mod(v * 5.0, 1.0))) / 0.022, 0.0, 1.0)
        plank_id = (np.floor(v * 5.0) * 0.37) % 1.0
        fibers = _directional_streak(rng, size, max(16, size // 10), sigma_x=max(8.0, size / 36.0))
        wood = _mix_rgb((0.36, 0.26, 0.15), (0.56, 0.42, 0.25), 0.60 * fibers + 0.25 * n_macro + 0.15 * plank_id)
        albedo = wood * (1.0 - 0.45 * plank_seam[..., None])
        height = 0.55 * (1.0 - plank_seam) + 0.30 * fibers + 0.15 * n_fine
        ao = np.clip(0.88 - 0.42 * plank_seam - 0.12 * (1.0 - fibers), 0.38, 1.0)
        roughness = np.clip(0.76 - 0.14 * fibers + 0.14 * plank_seam, 0.52, 0.94)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 2.8

    elif preset == "corrugated_steel":
        rib = 0.5 + 0.5 * np.sin(u * np.pi * 2.0 * 14.0)
        rust = np.clip((n_macro - 0.62) * 3.0, 0.0, 1.0)
        albedo = _mix_rgb((0.28, 0.31, 0.34), (0.44, 0.47, 0.50), 0.65 * rib + 0.35 * n_med)
        rust_col = _mix_rgb((0.36, 0.16, 0.08), (0.48, 0.23, 0.10), n_fine)
        albedo = albedo * (1.0 - rust[..., None] * 0.72) + rust_col * (rust[..., None] * 0.72)
        height = 0.78 * rib + 0.22 * n_fine
        ao = np.clip(0.68 + 0.32 * rib - 0.14 * rust, 0.42, 1.0)
        roughness = np.clip(0.42 + 0.36 * rust + 0.12 * (1.0 - rib), 0.28, 0.92)
        metallic = np.clip(0.82 * (1.0 - 0.85 * rust), 0.08, 0.88)
        nrm_strength = 3.6

    else:  # sandbag_burlap
        burlap_u = 0.5 + 0.5 * np.sin(u * np.pi * 2.0 * max(28, size // 12))
        burlap_v = 0.5 + 0.5 * np.sin(v * np.pi * 2.0 * max(28, size // 12))
        weave = 0.5 * (burlap_u + burlap_v)
        albedo = _mix_rgb((0.46, 0.39, 0.28), (0.64, 0.56, 0.42), 0.55 * weave + 0.45 * n_macro)
        height = 0.65 * weave + 0.25 * n_med + 0.10 * n_fine
        ao = np.clip(0.72 + 0.28 * weave - 0.10 * (1.0 - n_macro), 0.45, 1.0)
        roughness = np.clip(0.88 - 0.12 * weave + 0.06 * n_fine, 0.68, 0.98)
        metallic = np.zeros((size, size), dtype=np.float32)
        nrm_strength = 3.0

    alb_u8 = np.concatenate(
        [
            np.clip(albedo * 255.0, 0.0, 255.0).astype(np.uint8),
            np.clip(alpha * 255.0, 0.0, 255.0)[..., None].astype(np.uint8),
        ],
        axis=-1,
    )
    nrm_u8 = _height_to_normal(height, strength=nrm_strength)
    orm_u8 = np.stack(
        [
            np.clip(ao * 255.0, 0.0, 255.0),
            np.clip(roughness * 255.0, 0.0, 255.0),
            np.clip(metallic * 255.0, 0.0, 255.0),
        ],
        axis=-1,
    ).astype(np.uint8)
    return alb_u8, nrm_u8, orm_u8


def stamp_stencil(
    alb_u8: np.ndarray,
    orm_u8: np.ndarray,
    text: str,
    color: tuple[int, int, int] = (232, 184, 52),
    hazard_bars: bool = False,
    seed: int = 77,
) -> tuple[np.ndarray, np.ndarray]:
    """Burn crisp weathered industrial lettering & hazard stripes onto albedo + ORM arrays."""
    h, w, _ = alb_u8.shape
    mask = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(mask)
    font_size = max(18, h // 9)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/arialbd.ttf", font_size)
    except OSError:
        font = ImageFont.load_default()

    if hazard_bars:
        stripe_h = max(10, h // 12)
        step = max(16, w // 10)
        for x in range(-h, w + h, step):
            draw.polygon(
                [(x, h - stripe_h), (x + step // 2, h - stripe_h), (x + step // 2 - stripe_h, h), (x - stripe_h, h)],
                fill=220,
            )

    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((w - tw) // 2, (h - th) // 2 - h // 12), text, fill=240, font=font)

    rng = np.random.default_rng(seed)
    chip_noise = _fbm(rng, max(w, h), ((8, 0.4), (24, 0.35), (64, 0.25)))[:h, :w]
    paint_mask = (np.asarray(mask, dtype=np.float32) / 255.0) * np.clip((chip_noise - 0.22) * 1.9, 0.0, 1.0)

    alb_out = alb_u8.astype(np.float32).copy()
    paint_col = np.array([color[0], color[1], color[2]], dtype=np.float32)[None, None, :]
    m3 = paint_mask[..., None]
    alb_out[..., :3] = alb_out[..., :3] * (1.0 - m3) + paint_col * m3

    orm_out = orm_u8.astype(np.float32).copy()
    orm_out[..., 1] = orm_out[..., 1] * (1.0 - paint_mask * 0.7) + 178.0 * (paint_mask * 0.7)
    orm_out[..., 2] = orm_out[..., 2] * (1.0 - paint_mask * 0.85)
    return np.clip(alb_out, 0, 255).astype(np.uint8), np.clip(orm_out, 0, 255).astype(np.uint8)


def generate_pbr_triplet(
    preset: str,
    out_dir: Path,
    name: str | None = None,
    size: int = 1024,
    seed: int = 42,
    stencil: str | None = None,
    hazard_bars: bool = False,
) -> dict[str, Path]:
    if not (64 <= size <= 2048):
        raise ValueError(f"size {size} outside AGE limit [64, 2048]")
    out_dir.mkdir(parents=True, exist_ok=True)
    stem = name or preset
    alb_u8, nrm_u8, orm_u8 = _build_preset_arrays(preset, size, seed)
    if stencil or hazard_bars:
        alb_u8, orm_u8 = stamp_stencil(alb_u8, orm_u8, stencil or "", hazard_bars=hazard_bars, seed=seed + 13)

    paths = {
        "albedo": out_dir / f"{stem}_albedo.png",
        "normal": out_dir / f"{stem}_normal.png",
        "orm": out_dir / f"{stem}_orm.png",
    }
    Image.fromarray(alb_u8, mode="RGBA").save(paths["albedo"], optimize=True)
    Image.fromarray(nrm_u8, mode="RGB").save(paths["normal"], optimize=True)
    Image.fromarray(orm_u8, mode="RGB").save(paths["orm"], optimize=True)
    return paths


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate tileable AGE-compliant PBR maps")
    parser.add_argument("--preset", choices=PRESETS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--name", default=None)
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--stencil", default=None)
    parser.add_argument("--hazard-bars", action="store_true")
    args = parser.parse_args(argv)

    paths = generate_pbr_triplet(
        args.preset,
        args.out,
        name=args.name,
        size=args.size,
        seed=args.seed,
        stencil=args.stencil,
        hazard_bars=args.hazard_bars,
    )
    for k, p in paths.items():
        print(f"wrote {k}: {p} ({p.stat().st_size / 1024:.1f} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
