#!/usr/bin/env python3
"""Independent CPU Lambert + analytical ray-AABB shadow oracle (PLAN-030).

NEVER reads expected pixel values from the GPU or runner.
Matches UI080's frozen formula:
  lit = ambient + max(dot(n, l), 0.0) * energy * shadow
  out_linear = base_color.rgb * light_color.rgb * lit
  out_srgb = IEC 61966-2-1 sRGB(clamp(out_linear, 0, 1))
with per-channel tolerance <= 3/255 on interior ROIs away from shadow edges.
"""
from __future__ import annotations

import math

AMBIENT = 0.25
BASE_COLOR = (0.4, 0.5, 0.6)
DEFAULT_TOLERANCE = 3

# Interior ROIs on a 128x128 orthographic [-1, 1]^2 viewport:
#   ndc_x = (px + 0.5) / size * 2 - 1
#   ndc_y = 1 - (py + 0.5) / size * 2
ROI_SHADOW = (83, 64)      # x ≈ +0.305, y ≈ 0.0 -> shadowed by caster at (0,0,0.7) under dir=(-1,0,1)
ROI_LIT = (25, 64)         # x ≈ -0.602, y ≈ 0.0 -> unoccluded lit point
ROI_ALT_SHADOW = (38, 64)  # x ≈ -0.402, y ≈ 0.0 -> shadowed when dir=(+1,0,1)
ROI_CENTER = (64, 64)      # x ≈ 0.0, y ≈ 0.0


def srgb_u8(linear: float) -> int:
    x = max(0.0, min(1.0, linear))
    if x <= 0.0031308:
        y = 12.92 * x
    else:
        y = 1.055 * (x ** (1.0 / 2.4)) - 0.055
    return int(round(max(0.0, min(1.0, y)) * 255.0))


def normalize3(v: tuple[float, float, float]) -> tuple[float, float, float]:
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    assert n > 1e-12, f"zero vector {v}"
    return (v[0] / n, v[1] / n, v[2] / n)


def inverse_transpose_normal(
    normal: tuple[float, float, float],
    scale: tuple[float, float, float],
) -> tuple[float, float, float]:
    """Independent inverse-transpose normal for diagonal non-uniform scale."""
    return normalize3((normal[0] / scale[0], normal[1] / scale[1], normal[2] / scale[2]))


def pixel_to_world_xy(px: int, py: int, size: int) -> tuple[float, float]:
    x = ((px + 0.5) / size) * 2.0 - 1.0
    y = 1.0 - ((py + 0.5) / size) * 2.0
    return (x, y)


def ray_hits_aabb(
    origin: tuple[float, float, float],
    direction: tuple[float, float, float],
    box_min: tuple[float, float, float],
    box_max: tuple[float, float, float],
) -> bool:
    """Slab intersection test for t > 0."""
    tmin = 0.0
    tmax = 1e9
    for i in range(3):
        o = origin[i]
        d = direction[i]
        bmin = box_min[i]
        bmax = box_max[i]
        if abs(d) < 1e-12:
            if o < bmin or o > bmax:
                return False
        else:
            inv_d = 1.0 / d
            t1 = (bmin - o) * inv_d
            t2 = (bmax - o) * inv_d
            if t1 > t2:
                t1, t2 = t2, t1
            tmin = max(tmin, t1)
            tmax = min(tmax, t2)
            if tmin > tmax:
                return False
    return tmax > 1e-6


def is_point_in_caster_shadow(
    px: int,
    py: int,
    size: int,
    receiver_z: float,
    caster_offset: tuple[float, float, float],
    dir_to_light: tuple[float, float, float],
    caster_base_center: tuple[float, float, float] = (0.0, 0.0, 0.7),
    caster_half: tuple[float, float, float] = (0.18, 0.18, 0.08),
) -> bool:
    wx, wy = pixel_to_world_xy(px, py, size)
    l = normalize3(dir_to_light)
    cx = caster_base_center[0] + caster_offset[0]
    cy = caster_base_center[1] + caster_offset[1]
    cz = caster_base_center[2] + caster_offset[2]
    bmin = (cx - caster_half[0], cy - caster_half[1], cz - caster_half[2])
    bmax = (cx + caster_half[0], cy + caster_half[1], cz + caster_half[2])
    return ray_hits_aabb((wx, wy, receiver_z), l, bmin, bmax)


def lambert_rgb(
    base_rgb: tuple[float, float, float],
    light_rgb: tuple[float, float, float],
    normal: tuple[float, float, float],
    dir_to_light: tuple[float, float, float],
    energy: float,
    in_shadow: bool,
    ambient: float = AMBIENT,
) -> tuple[int, int, int]:
    n = normalize3(normal)
    l = normalize3(dir_to_light)
    ndl = max(0.0, n[0] * l[0] + n[1] * l[1] + n[2] * l[2])
    shadow = 0.0 if in_shadow else 1.0
    lit = ambient + ndl * energy * shadow
    return (
        srgb_u8(base_rgb[0] * light_rgb[0] * lit),
        srgb_u8(base_rgb[1] * light_rgb[1] * lit),
        srgb_u8(base_rgb[2] * light_rgb[2] * lit),
    )


def expect_pixel_close(
    actual: list[int] | tuple[int, ...],
    expected: tuple[int, int, int],
    tol: int = DEFAULT_TOLERANCE,
    label: str = "",
) -> None:
    for ch in range(3):
        diff = abs(int(actual[ch]) - int(expected[ch]))
        if diff > tol:
            raise AssertionError(
                f"{label} channel {ch}: got {actual[:3]}, expected {expected} (tol={tol})"
            )
