#!/usr/bin/env python3
"""Generate crisp pixel-art 64x64 courtyard diffuse, analytical tangent-space normal,
and specular maps for examples/2d/lighting_shadows_normal_2d.
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[1]


def clamp_u8(v: float) -> int:
    return max(0, min(255, int(round(v))))


def encode_normal(nx: float, ny: float, nz: float) -> tuple[int, int, int, int]:
    ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nx, ny, nz = nx / ln, ny / ln, nz / ln
    return (
        clamp_u8((nx * 0.5 + 0.5) * 255.0),
        clamp_u8((ny * 0.5 + 0.5) * 255.0),
        clamp_u8((nz * 0.5 + 0.5) * 255.0),
        255,
    )


def hash2(x: int, y: int) -> int:
    n = (x * 374761393 + y * 668265263) ^ 0x5BF03635
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xFF


def main() -> None:
    w, h = 256, 64
    diff = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    norm = Image.new("RGBA", (w, h), (128, 128, 255, 255))
    spec = Image.new("RGBA", (w, h), (0, 0, 0, 255))

    dp = diff.load()
    np_ = norm.load()
    sp = spec.load()

    # Cell 0 (0..64, 0..64): Cobblestone courtyard floor (bright enough to clearly show shadow cones!)
    for y in range(64):
        for x in range(64):
            row = y // 16
            x_off = (row % 2) * 16
            lx = (x + x_off) % 32
            ly = y % 16
            is_mortar = lx == 0 or ly == 0
            is_bevel_top = ly == 1 or lx == 1
            is_bevel_bot = ly == 15 or lx == 31
            jitter = (hash2(x // 2, y // 2) - 128) * 0.08
            if is_mortar:
                c = (96, 102, 114, 255)
            elif is_bevel_top:
                c = (
                    clamp_u8(196 + jitter),
                    clamp_u8(194 + jitter),
                    clamp_u8(186 + jitter),
                    255,
                )
            elif is_bevel_bot:
                c = (
                    clamp_u8(142 + jitter),
                    clamp_u8(142 + jitter),
                    clamp_u8(148 + jitter),
                    255,
                )
            else:
                # Occasional warm moss speck
                if (hash2(x // 4 + 9, y // 4 + 3) & 31) == 0:
                    c = (132, 162, 124, 255)
                else:
                    c = (
                        clamp_u8(176 + jitter),
                        clamp_u8(174 + jitter),
                        clamp_u8(170 + jitter),
                        255,
                    )
            dp[x, y] = c
            np_[x, y] = (128, 128, 255, 255)
            sp[x, y] = (24, 24, 24, 255)

    # Cell 1 (64..128, 0..64): Beveled Carved Stone Pillar with strong 3D relief
    for y in range(64):
        for x in range(64):
            gx = 64 + x
            in_body = 10 <= x <= 53 and 4 <= y <= 59
            in_cap = 6 <= x <= 57 and (4 <= y <= 14 or 49 <= y <= 59)
            if not (in_body or in_cap):
                dp[gx, y] = (0, 0, 0, 0)
                np_[gx, y] = (128, 128, 255, 0)
                sp[gx, y] = (0, 0, 0, 0)
                continue

            min_x, max_x = (6, 57) if in_cap else (10, 53)
            cx = (min_x + max_x) * 0.5
            half_w = (max_x - min_x) * 0.5
            dx_norm = (x - cx) / max(half_w, 1.0)

            # Vertical flute ribs on shaft for high-contrast normal-mapped relief
            flute = math.sin(dx_norm * math.pi * 2.5) if not in_cap else 0.0
            nx = dx_norm * 0.85 + flute * 0.25
            ny = -0.35 if y < 10 else (0.35 if y > 54 else 0.0)
            nz = 0.55
            np_[gx, y] = encode_normal(nx, ny, nz)

            # Albedo: warm carved sandstone/limestone with dark trim lines
            border = x in (min_x, max_x) or y in (4, 14, 49, 59)
            if border:
                dp[gx, y] = (86, 82, 88, 255)
                sp[gx, y] = (40, 40, 40, 255)
            elif in_cap:
                base = 178 + (hash2(x // 2, y // 2) % 14)
                dp[gx, y] = (base + 12, base + 4, base - 6, 255)
                sp[gx, y] = (110, 110, 110, 255)
            else:
                stripe = 12 if abs(flute) > 0.5 else 0
                noise = hash2(x // 2, y // 2) % 12
                dp[gx, y] = (168 + stripe + noise, 160 + stripe + noise, 150 + noise, 255)
                sp[gx, y] = (95, 95, 95, 255)

    # Cell 2 (128..192, 0..64): Faceted Cyan Arcane Crystal Obelisk on Iron Plinth
    for y in range(64):
        for x in range(64):
            gx = 128 + x
            in_plinth = 12 <= x <= 51 and 46 <= y <= 60
            # Tapered diamond crystal spire above plinth (y = 6..48)
            in_crystal = False
            nx, ny, nz = 0.0, 0.0, 1.0
            if 6 <= y <= 48 and not in_plinth:
                if y < 22:
                    hw = 2.0 + (y - 6) * (15.0 / 16.0)
                else:
                    hw = 17.0 - (y - 22) * (3.0 / 26.0)
                if abs(x - 31.5) <= hw:
                    in_crystal = True
                    dx_n = (x - 31.5) / max(hw, 1.0)
                    # Crisp flat diamond facets (left, center-left, center-right, right)
                    if dx_n < -0.35:
                        nx, ny, nz = -0.82, -0.18, 0.54
                    elif dx_n < 0.0:
                        nx, ny, nz = -0.36, -0.22, 0.90
                    elif dx_n < 0.35:
                        nx, ny, nz = 0.36, -0.22, 0.90
                    else:
                        nx, ny, nz = 0.82, -0.18, 0.54
                    if y < 14:
                        ny -= 0.30

            if in_plinth:
                border = x in (12, 51) or y in (46, 60)
                dx_n = (x - 31.5) / 19.5
                np_[gx, y] = encode_normal(dx_n * 0.72, 0.25 if y > 54 else -0.15, 0.68)
                dp[gx, y] = (64, 70, 84, 255) if border else (98, 108, 128, 255)
                sp[gx, y] = (170, 170, 170, 255) if not border else (90, 90, 90, 255)
            elif in_crystal:
                np_[gx, y] = encode_normal(nx, ny, nz)
                edge = abs(abs(x - 31.5) - hw) < 1.3 or abs(x - 31.5) < 0.8
                if edge:
                    dp[gx, y] = (190, 245, 255, 255)
                    sp[gx, y] = (255, 255, 255, 255)
                else:
                    dp[gx, y] = (72, 204, 238, 255)
                    sp[gx, y] = (235, 235, 235, 255)
            else:
                dp[gx, y] = (0, 0, 0, 0)
                np_[gx, y] = (128, 128, 255, 0)
                sp[gx, y] = (0, 0, 0, 0)

    # Cell 3 (192..256, 0..64): Warm Glowing Brazier / Player Torchbearer stand-in
    for y in range(64):
        for x in range(64):
            gx = 192 + x
            dx = (x - 31.5) / 16.0
            dy = (y - 34.0) / 18.0
            r2 = dx * dx + dy * dy
            if r2 <= 1.0:
                dp[gx, y] = (224, 158, 72, 255) if dy < -0.1 else (110, 94, 82, 255)
                np_[gx, y] = encode_normal(dx * 0.7, dy * 0.7, 0.65)
                sp[gx, y] = (140, 140, 140, 255)
            else:
                dp[gx, y] = (0, 0, 0, 0)
                np_[gx, y] = (128, 128, 255, 0)
                sp[gx, y] = (0, 0, 0, 0)

    diff.save(OUT_DIR / "courtyard_atlas.png")
    norm.save(OUT_DIR / "courtyard_normal.png")
    spec.save(OUT_DIR / "courtyard_specular.png")
    print(f"Generated courtyard_atlas.png, courtyard_normal.png, courtyard_specular.png in {OUT_DIR}")


if __name__ == "__main__":
    main()
