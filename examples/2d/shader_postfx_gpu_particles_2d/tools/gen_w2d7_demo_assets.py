#!/usr/bin/env python3
"""Generate crisp pixel-art atlas for examples/2d/shader_postfx_gpu_particles_2d."""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image

OUT_DIR = Path(__file__).resolve().parents[1]


def clamp_u8(v: float) -> int:
    return max(0, min(255, int(round(v))))


def hash2(x: int, y: int) -> int:
    n = (x * 374761393 + y * 668265263) ^ 0x5BF03635
    n = (n ^ (n >> 13)) * 1274126177
    return (n ^ (n >> 16)) & 0xFF


def main() -> None:
    w, h = 512, 128
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = im.load()

    # Cell (0, 0): Twilight stone terrace / mossy bank tile
    for y in range(64):
        for x in range(64):
            row = y // 16
            lx = (x + (row % 2) * 16) % 32
            ly = y % 16
            j = (hash2(x // 2, y // 2) - 128) * 0.06
            if lx == 0 or ly == 0:
                px[x, y] = (54, 62, 76, 255)
            elif ly == 1 or lx == 1:
                px[x, y] = (clamp_u8(116 + j), clamp_u8(124 + j), clamp_u8(138 + j), 255)
            elif (hash2(x // 4 + 3, y // 4 + 7) & 15) == 0:
                px[x, y] = (72, 128, 92, 255)
            else:
                px[x, y] = (clamp_u8(92 + j), clamp_u8(100 + j), clamp_u8(114 + j), 255)

    # Cell (64, 0): Dark indigo lake water tile
    for y in range(64):
        for x in range(64):
            ripple = math.sin(x * 0.25 + y * 0.4) * 6.0
            px[64 + x, y] = (
                clamp_u8(22 + ripple * 0.3),
                clamp_u8(52 + ripple * 0.6),
                clamp_u8(94 + ripple),
                255,
            )

    # Cell (128, 0): Glowing Golden Spirit Shrine (strong bright colors for crisp water reflection + Bloom)
    for y in range(64):
        for x in range(64):
            gx = 128 + x
            # Curved tiered lantern roof (y=8..24)
            if 8 <= y <= 24:
                span = 6 + (y - 8) * 1.45
                if abs(x - 31.5) <= span:
                    trim = y in (8, 9, 23, 24) or abs(abs(x - 31.5) - span) < 1.8
                    px[gx, y] = (248, 206, 86, 255) if trim else (44, 72, 118, 255)
            # glowing core pillar (y=24..54)
            elif 24 < y <= 54 and 18 <= x <= 45:
                in_core = 25 <= x <= 38 and 29 <= y <= 46
                border = x in (18, 19, 44, 45) or y >= 51
                if in_core:
                    px[gx, y] = (255, 236, 130, 255)
                elif border:
                    px[gx, y] = (182, 138, 62, 255)
                else:
                    px[gx, y] = (122, 114, 108, 255)

    # Cell (192, 0): Carved Rune Monolith (cyan rune core + stone silhouette -> Dissolve target)
    for y in range(64):
        for x in range(64):
            gx = 192 + x
            in_stone = 14 <= x <= 49 and 6 <= y <= 58
            if not in_stone:
                continue
            dx = abs(x - 31.5)
            border = dx > 15.5 or y in (6, 7, 57, 58)
            rune = (abs(x - 31.5) < 3.5 and 16 <= y <= 46) or (
                abs(y - 28) < 3 and 22 <= x <= 41
            )
            if rune:
                px[gx, y] = (110, 245, 255, 255)
            elif border:
                px[gx, y] = (72, 78, 96, 255)
            else:
                n = hash2(x // 2, y // 2) % 14
                px[gx, y] = (126 + n, 130 + n, 146 + n, 255)

    # Cell (256, 0): Arcane Crystal Totem (HologramShimmer target)
    for y in range(64):
        for x in range(64):
            gx = 256 + x
            if 6 <= y <= 56:
                hw = (y - 6) * 0.7 if y < 26 else 14.0 - (y - 26) * 0.25
                if abs(x - 31.5) <= hw:
                    edge = abs(abs(x - 31.5) - hw) < 1.6
                    px[gx, y] = (210, 250, 255, 255) if edge else (68, 208, 248, 255)

    # Cell (320, 0): Interactive Ornate Chest Reliquary (OutlineGlow target)
    for y in range(64):
        for x in range(64):
            gx = 320 + x
            if 16 <= x <= 47 and 22 <= y <= 56:
                border = x in (16, 17, 46, 47) or y in (22, 23, 35, 36, 55, 56)
                lock = 28 <= x <= 35 and 32 <= y <= 42
                if lock:
                    px[gx, y] = (255, 224, 96, 255)
                elif border:
                    px[gx, y] = (92, 54, 30, 255)
                else:
                    px[gx, y] = (168, 102, 54, 255)

    # Cell (384, 0): Dusk Explorer Sprite (bamboo hat + teal tunic)
    for y in range(64):
        for x in range(64):
            gx = 384 + x
            dx = x - 31.5
            # Bamboo hat
            if 10 <= y <= 24 and abs(dx) <= (y - 8) * 1.45:
                px[gx, y] = (214, 172, 92, 255) if y % 4 != 0 else (164, 124, 58, 255)
            elif 24 < y <= 44 and abs(dx) <= 9.0:
                px[gx, y] = (54, 178, 168, 255)
            elif 44 < y <= 56 and (abs(x - 27) <= 3 or abs(x - 36) <= 3):
                px[gx, y] = (64, 48, 40, 255)

    # Cell (448, 0): Ornate Wood + Gold 9-Patch UI Panel Frame (16px border margins!)
    for y in range(64):
        for x in range(64):
            gx = 448 + x
            outer = x < 3 or x >= 61 or y < 3 or y >= 61
            trim = (3 <= x < 6 or 58 <= x < 61 or 3 <= y < 6 or 58 <= y < 61) and not outer
            corner_gem = (x < 10 and y < 10) or (x >= 54 and y < 10) or (x < 10 and y >= 54) or (x >= 54 and y >= 54)
            if outer:
                px[gx, y] = (58, 36, 20, 255)
            elif trim or corner_gem:
                px[gx, y] = (232, 188, 84, 255)
            else:
                px[gx, y] = (34, 42, 64, 224)

    # Bottom row (0..256, 64..128): Distant Twilight Mountains for ParallaxLayer2d
    for y in range(64):
        for x in range(256):
            peak = 24 + 14 * math.sin(x * math.pi * 2.0 / 128.0) + 7 * math.cos(x * math.pi * 4.0 / 256.0)
            if y >= peak:
                t = (y - peak) / max(64 - peak, 1.0)
                px[x, 64 + y] = (
                    clamp_u8(46 - 16 * t),
                    clamp_u8(54 - 16 * t),
                    clamp_u8(102 - 22 * t),
                    245,
                )

    # Bottom row (256..512, 64..128): Drifting Twilight Cloud Wisps for ParallaxLayer2d
    for y in range(64):
        for x in range(256):
            cx1 = math.exp(-((x - 64) ** 2) / 680.0 - ((y - 26) ** 2) / 90.0)
            cx2 = math.exp(-((x - 190) ** 2) / 820.0 - ((y - 34) ** 2) / 110.0)
            a = min(1.0, cx1 + cx2)
            if a > 0.25:
                px[256 + x, 64 + y] = (176, 154, 212, clamp_u8(150 * a))

    im.save(OUT_DIR / "w2d7_atlas.png")
    print(f"Generated {OUT_DIR / 'w2d7_atlas.png'}")


if __name__ == "__main__":
    main()
