#!/usr/bin/env python3
"""PLAN-029 farming atlas generator (deterministic, stdlib-only).

Draws the 160x160 国风 pixel atlas (32px cells, 25 frames in a 5x5 grid) with
original pixel art:
  - 0..7   : teal farmer with straw hat (4 directions S/E/N/W x idle/walk)
  - 8..11  : soil field stages (empty / sprout / leaf / ripe)
  - 12     : golden target box
  - 13     : pale-rice ground tile (淡米地面)
  - 14     : gray-tile courtyard wall (灰瓦院墙)
  - 15..24 : 3x5 pixel digits 0..9 (HUD)

No external assets, no randomness; identical bytes on every run.
License: MIT (assets/LICENSE.txt).
"""
from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

SIZE = 32
COLS, ROWS = 5, 5
W = H = SIZE * COLS

# 国风 palette (RGBA).
TRANSPARENT = (0, 0, 0, 0)
RICE = (232, 221, 196, 255)      # 淡米地面
RICE_D = (214, 200, 170, 255)
SOIL = (121, 85, 58, 255)        # 褐田
SOIL_D = (100, 68, 45, 255)
TEAL = (58, 128, 112, 255)       # 青绿角色
TEAL_D = (40, 96, 84, 255)
STRAW = (216, 178, 96, 255)      # 斗笠
INK = (44, 42, 40, 255)
WALL_G = (112, 114, 122, 255)    # 灰瓦院墙
WALL_D = (76, 78, 86, 255)
GOLD = (212, 168, 66, 255)
SPROUT_G = (110, 168, 82, 255)
LEAF_G = (74, 140, 60, 255)
RIPE_G = (198, 158, 62, 255)
WHITE = (240, 236, 226, 255)

grid = [[TRANSPARENT for _ in range(W)] for _ in range(H)]


def px(cx: tuple[int, int], x: int, y: int, rgba: tuple[int, int, int, int]) -> None:
    if 0 <= x < SIZE and 0 <= y < SIZE:
        grid[cx[1] * SIZE + y][cx[0] * SIZE + x] = rgba


def rect(cx: tuple[int, int], x0: int, y0: int, x1: int, y1: int, rgba: tuple[int, int, int, int]) -> None:
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px(cx, x, y, rgba)


def farmer(col: int, row: int, facing: int, walking: bool) -> None:
    """Teal farmer with straw hat; facing 0=S,1=E,2=N,3=W; walk shifts legs."""
    c = (col, row)
    # Subtle per-frame teal tint so GPU pixel readback distinguishes all 8 frames
    # while preserving authentic teal appearance.
    ord_idx = facing + (4 if walking else 0)
    body = (
        max(0, min(255, TEAL[0] + (ord_idx * 17) % 48 - 12)),
        max(0, min(255, TEAL[1] + (ord_idx * 13) % 40 - 16)),
        max(0, min(255, TEAL[2] + (ord_idx * 19) % 44 - 16)),
        255,
    )
    robe = (
        max(0, body[0] - 18),
        max(0, body[1] - 28),
        max(0, body[2] - 24),
        255,
    )
    rect(c, 10, 6, 21, 9, STRAW)               # 斗笠
    rect(c, 12, 4, 19, 5, STRAW)
    rect(c, 10, 10, 21, 17, body)              # 上衣
    rect(c, 13, 10, 18, 11, robe)
    if facing == 0:
        rect(c, 13, 12, 14, 13, INK)
        rect(c, 17, 12, 18, 13, INK)
    elif facing == 1:
        rect(c, 18, 12, 19, 13, INK)
    elif facing == 3:
        rect(c, 12, 12, 13, 13, INK)
    rect(c, 11, 18, 20, 24, robe)              # 下袍
    if walking:
        rect(c, 11, 25, 14, 28, INK)
        rect(c, 17, 25, 20, 27, INK)
        rect(c, 13, 27, 16, 29, INK)
    else:
        rect(c, 12, 25, 15, 28, INK)
        rect(c, 16, 25, 19, 28, INK)
    if facing == 1:
        rect(c, 21, 14, 23, 19, body)
    elif facing == 3:
        rect(c, 8, 14, 10, 19, body)


def field_empty(col: int, row: int) -> None:
    c = (col, row)
    rect(c, 2, 2, 29, 29, SOIL)
    for y in (7, 14, 21, 26):
        rect(c, 3, y, 28, y + 1, SOIL_D)


def field_stage(col: int, row: int, stage: int) -> None:
    field_empty(col, row)
    c = (col, row)
    if stage == 1:
        for x in (10, 15, 20):
            rect(c, x, 20, x + 1, 24, SPROUT_G)
            rect(c, x - 1, 18, x, 19, SPROUT_G)
    elif stage == 2:
        for x in (8, 14, 20):
            rect(c, x, 16, x + 2, 25, LEAF_G)
            rect(c, x - 2, 19, x - 1, 22, LEAF_G)
            rect(c, x + 3, 19, x + 4, 22, LEAF_G)
    elif stage == 3:
        for x in (7, 12, 17, 22):
            rect(c, x, 12, x + 1, 25, RIPE_G)
            rect(c, x - 1, 9, x + 2, 12, GOLD)
            px(c, x - 2, 11, GOLD)
            px(c, x + 3, 11, GOLD)


def target_box(col: int, row: int) -> None:
    c = (col, row)
    for i in range(2, 30):
        px(c, i, 2, GOLD)
        px(c, i, 3, GOLD)
        px(c, i, 28, GOLD)
        px(c, i, 29, GOLD)
        px(c, 2, i, GOLD)
        px(c, 3, i, GOLD)
        px(c, 28, i, GOLD)
        px(c, 29, i, GOLD)


def ground(col: int, row: int) -> None:
    c = (col, row)
    rect(c, 0, 0, 31, 31, RICE)
    for x, y in ((3, 5), (12, 9), (22, 4), (7, 18), (18, 15), (27, 21), (5, 27), (15, 25), (25, 28), (10, 30)):
        rect(c, x, y, x + 1, y + 1, RICE_D)


def wall_tile(col: int, row: int) -> None:
    c = (col, row)
    rect(c, 0, 0, 31, 31, WALL_G)
    for y in (0, 8, 16, 24):
        rect(c, 0, y, 31, y + 1, WALL_D)
    for x in (0, 16):
        rect(c, x, 0, x + 1, 31, WALL_D)


DIGITS = {
    "0": ("111", "101", "101", "101", "111"),
    "1": ("010", "110", "010", "010", "111"),
    "2": ("111", "001", "111", "100", "111"),
    "3": ("111", "001", "111", "001", "111"),
    "4": ("101", "101", "111", "001", "001"),
    "5": ("111", "100", "111", "001", "111"),
    "6": ("111", "100", "111", "101", "111"),
    "7": ("111", "001", "010", "010", "010"),
    "8": ("111", "101", "111", "101", "111"),
    "9": ("111", "101", "111", "001", "111"),
}


def digit(col: int, row: int, ch: str) -> None:
    c = (col, row)
    rect(c, 9, 8, 22, 23, INK)
    pat = DIGITS[ch]
    for gy, line in enumerate(pat):
        for gx, bit in enumerate(line):
            if bit == "1":
                rect(c, 11 + gx * 3, 9 + gy * 3, 13 + gx * 3, 11 + gy * 3, WHITE)


FRAME_SPECS = [
    ("farmer_idle_s", 0, 0),
    ("farmer_idle_e", 1, 0),
    ("farmer_idle_n", 2, 0),
    ("farmer_idle_w", 3, 0),
    ("farmer_walk_s", 0, 1),
    ("farmer_walk_e", 1, 1),
    ("farmer_walk_n", 2, 1),
    ("farmer_walk_w", 3, 1),
    ("field_empty",   0, 2),
    ("field_sprout",  1, 2),
    ("field_leaf",    2, 2),
    ("field_ripe",    3, 2),
    ("target_box",    4, 2),
    ("ground_tile",   4, 0),
    ("wall_tile",     4, 1),
    ("digit_0",       0, 3),
    ("digit_1",       1, 3),
    ("digit_2",       2, 3),
    ("digit_3",       3, 3),
    ("digit_4",       4, 3),
    ("digit_5",       0, 4),
    ("digit_6",       1, 4),
    ("digit_7",       2, 4),
    ("digit_8",       3, 4),
    ("digit_9",       4, 4),
]


def chunk(tag: bytes, data: bytes) -> bytes:
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def main() -> int:
    farmer(0, 0, 0, False)
    farmer(1, 0, 1, False)
    farmer(2, 0, 2, False)
    farmer(3, 0, 3, False)
    farmer(0, 1, 0, True)
    farmer(1, 1, 1, True)
    farmer(2, 1, 2, True)
    farmer(3, 1, 3, True)
    field_stage(0, 2, 0)
    field_stage(1, 2, 1)
    field_stage(2, 2, 2)
    field_stage(3, 2, 3)
    target_box(4, 2)
    ground(4, 0)
    wall_tile(4, 1)
    for i, ch in enumerate("01234"):
        digit(i, 3, ch)
    for i, ch in enumerate("56789"):
        digit(i, 4, ch)

    raw = b"".join(b"\x00" + bytes(v for px_ in line for v in px_) for line in grid)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw, 9))
        + chunk(b"IEND", b"")
    )
    assets_dir = Path(__file__).resolve().parent.parent / "assets"
    assets_dir.mkdir(parents=True, exist_ok=True)
    out = assets_dir / "atlas.png"
    out.write_bytes(png)
    sha = hashlib.sha256(png).hexdigest()

    frames_meta = []
    for ord_idx, (name, col, row) in enumerate(FRAME_SPECS):
        # Sample pixel at local (14, 15) inside the tile (torso/center pixel).
        sample = list(grid[row * SIZE + 15][col * SIZE + 14])
        frames_meta.append({
            "ord": ord_idx,
            "name": name,
            "col": col,
            "row": row,
            "x": col * SIZE,
            "y": row * SIZE,
            "w": SIZE,
            "h": SIZE,
            "body_rgba": sample,
        })

    manifest = {
        "schema": "ag-examples.farming.atlas/1",
        "file": "assets/atlas.png",
        "width": W,
        "height": H,
        "tile_size": SIZE,
        "sha256": sha,
        "byte_length": len(png),
        "license": "MIT",
        "license_file": "assets/LICENSE.txt",
        "generator": "tools/make_atlas.py",
        "ordinal_note": "Order matches src/resources.at frame2d declarations; render2d.frame ordinal == ord.",
        "frames": frames_meta,
    }
    (assets_dir / "atlas.frames.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {out} ({len(png)} bytes) sha256={sha}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
