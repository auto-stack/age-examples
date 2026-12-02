#!/usr/bin/env python3
"""Deterministic generator for examples/m3/topdown-2d/assets/atlas.png.

Creates a self-authored 128x64 RGBA PNG sprite atlas (4 columns x 2 rows of
32x32 tiles) using Python stdlib only (no external downloads, no third-party
image dependencies):
  Row 0 (y=0..31)  : Idle frames  - col 0=south, 1=east, 2=north, 3=west
  Row 1 (y=32..63) : Walk frames  - col 0=south, 1=east, 2=north, 3=west

Each tile has a distinct, crisp primary RGBA fill plus a directional chevron
accent so both human visual inspection and GPU pixel-readback oracles can
unambiguously distinguish every facing direction and idle/walk state.
"""
from __future__ import annotations

import hashlib
import json
import struct
import zlib
from pathlib import Path

WIDTH = 128
HEIGHT = 64
TILE = 32

# Distinct RGB signatures per (facing, state):
# facing: 0=south, 1=east, 2=north, 3=west
# row:    0=idle,  1=walk
FRAMES = [
    # Idle row (y = 0)
    {"name": "idle_south", "facing": 0, "state": "idle", "col": 0, "row": 0, "x": 0,  "y": 0,  "w": 32, "h": 32, "body_rgba": [48, 128, 224, 255], "accent_rgba": [240, 240, 255, 255]},
    {"name": "idle_east",  "facing": 1, "state": "idle", "col": 1, "row": 0, "x": 32, "y": 0,  "w": 32, "h": 32, "body_rgba": [48, 192, 112, 255], "accent_rgba": [240, 255, 240, 255]},
    {"name": "idle_north", "facing": 2, "state": "idle", "col": 2, "row": 0, "x": 64, "y": 0,  "w": 32, "h": 32, "body_rgba": [224, 160, 48, 255], "accent_rgba": [255, 248, 220, 255]},
    {"name": "idle_west",  "facing": 3, "state": "idle", "col": 3, "row": 0, "x": 96, "y": 0,  "w": 32, "h": 32, "body_rgba": [192, 80, 208, 255], "accent_rgba": [255, 232, 255, 255]},
    # Walk row (y = 32)
    {"name": "walk_south", "facing": 0, "state": "walk", "col": 0, "row": 1, "x": 0,  "y": 32, "w": 32, "h": 32, "body_rgba": [32, 88, 248, 255],  "accent_rgba": [255, 224, 64, 255]},
    {"name": "walk_east",  "facing": 1, "state": "walk", "col": 1, "row": 1, "x": 32, "y": 32, "w": 32, "h": 32, "body_rgba": [24, 224, 72, 255],  "accent_rgba": [255, 224, 64, 255]},
    {"name": "walk_north", "facing": 2, "state": "walk", "col": 2, "row": 1, "x": 64, "y": 32, "w": 32, "h": 32, "body_rgba": [248, 112, 32, 255], "accent_rgba": [255, 224, 64, 255]},
    {"name": "walk_west",  "facing": 3, "state": "walk", "col": 3, "row": 1, "x": 96, "y": 32, "w": 32, "h": 32, "body_rgba": [232, 48, 160, 255], "accent_rgba": [255, 224, 64, 255]},
]


def _chunk(tag: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(tag + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", crc)


def encode_rgba_png(width: int, height: int, pixels: bytearray) -> bytes:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0 (None)
        start = y * stride
        raw.extend(pixels[start : start + stride])
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", idat)
        + _chunk(b"IEND", b"")
    )


def _is_accent(lx: int, ly: int, facing: int, is_walk: bool) -> bool:
    # Draw a bold directional arrow in the tile center plus walk stride bars
    if facing == 0:  # south (down arrow)
        if 14 <= lx <= 17 and 6 <= ly <= 22:
            return True
        if 18 <= ly <= 25 and abs(lx - 15.5) <= (25 - ly) + 0.5:
            return True
    elif facing == 1:  # east (right arrow)
        if 6 <= lx <= 22 and 14 <= ly <= 17:
            return True
        if 18 <= lx <= 25 and abs(ly - 15.5) <= (25 - lx) + 0.5:
            return True
    elif facing == 2:  # north (up arrow)
        if 14 <= lx <= 17 and 9 <= ly <= 25:
            return True
        if 6 <= ly <= 13 and abs(lx - 15.5) <= (ly - 6) + 0.5:
            return True
    elif facing == 3:  # west (left arrow)
        if 9 <= lx <= 25 and 14 <= ly <= 17:
            return True
        if 6 <= lx <= 13 and abs(ly - 15.5) <= (lx - 6) + 0.5:
            return True
    if is_walk and ((lx in (4, 5, 26, 27)) and (24 <= ly <= 28)):
        return True
    return False


def build_atlas_bytes() -> bytes:
    pixels = bytearray(WIDTH * HEIGHT * 4)
    border = (20, 24, 32, 255)
    for frame in FRAMES:
        ox, oy = frame["x"], frame["y"]
        body = tuple(frame["body_rgba"])
        accent = tuple(frame["accent_rgba"])
        is_walk = frame["state"] == "walk"
        for ly in range(TILE):
            for lx in range(TILE):
                if lx < 2 or lx >= TILE - 2 or ly < 2 or ly >= TILE - 2:
                    color = border
                elif _is_accent(lx, ly, frame["facing"], is_walk):
                    color = accent
                else:
                    color = body
                idx = ((oy + ly) * WIDTH + (ox + lx)) * 4
                pixels[idx : idx + 4] = bytes(color)
    return encode_rgba_png(WIDTH, HEIGHT, pixels)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    png_bytes = build_atlas_bytes()
    atlas_path = assets / "atlas.png"
    atlas_path.write_bytes(png_bytes)
    digest = hashlib.sha256(png_bytes).hexdigest()

    manifest = {
        "schema": "ag-examples.topdown-2d.atlas/1",
        "file": "assets/atlas.png",
        "width": WIDTH,
        "height": HEIGHT,
        "tile_size": TILE,
        "sha256": digest,
        "byte_length": len(png_bytes),
        "license": "MIT",
        "license_file": "assets/LICENSE.txt",
        "generator": "tools/make_atlas.py",
        "frames": FRAMES,
    }
    (assets / "atlas.frames.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )
    print(f"wrote {atlas_path} ({len(png_bytes)} bytes, sha256={digest})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
