#!/usr/bin/env python3
"""Procedural pixel-art atlas, WAV SFX, tileset, and tilemap generator for Skyline Spire (P9-A)."""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def _write_wav(path: Path, freq_start: float, freq_end: float, dur_s: float, sample_rate: int = 22050) -> None:
    n = int(sample_rate * dur_s)
    frames = bytearray()
    for i in range(n):
        t = i / sample_rate
        u = i / max(1, n - 1)
        freq = freq_start + (freq_end - freq_start) * u
        env = math.sin(math.pi * min(1.0, u / 0.1)) * (1.0 - u) ** 1.4
        val = int(max(-1.0, min(1.0, math.sin(2.0 * math.pi * freq * t) * env * 0.5)) * 32767)
        frames.extend(struct.pack("<h", val))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


def _build_atlas(path: Path) -> None:
    tile = 32
    w, h = tile * 8, tile * 2
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # (0,0) Night sky masonry backdrop
    x0, y0 = 0, 0
    for py in range(tile):
        shade = 18 + py // 3
        d.line([(x0, y0 + py), (x0 + tile - 1, y0 + py)], fill=(shade, shade + 6, shade + 24, 255))
    for sy, sx in [(6, 7), (14, 23), (24, 12)]:
        d.point((x0 + sx, y0 + sy), fill=(195, 220, 255, 210))

    # (1,0) Stone brick solid ground/wall
    x0 = tile * 1
    d.rectangle([x0, 0, x0 + tile - 1, tile - 1], fill=(58, 66, 86, 255))
    d.rectangle([x0, 0, x0 + tile - 1, 5], fill=(82, 138, 96, 255))
    d.rectangle([x0, 5, x0 + tile - 1, 7], fill=(46, 92, 62, 255))
    for rx in [4, 18]:
        d.rectangle([x0 + rx, 10, x0 + rx + 10, 17], outline=(40, 46, 62, 255), fill=(72, 82, 104, 255))
    for rx in [0, 12, 24]:
        d.rectangle([x0 + rx, 20, x0 + min(tile - 1, rx + 9), 28], outline=(40, 46, 62, 255), fill=(66, 74, 96, 255))

    # (2,0) Timber ledge / deck plank
    x0 = tile * 2
    d.rectangle([x0, 4, x0 + tile - 1, 14], fill=(138, 86, 48, 255), outline=(74, 42, 22, 255))
    d.line([(x0 + 2, 8), (x0 + tile - 3, 8)], fill=(176, 118, 68, 255))
    d.rectangle([x0 + 5, 15, x0 + 9, 26], fill=(92, 56, 32, 255))
    d.rectangle([x0 + 22, 15, x0 + 26, 26], fill=(92, 56, 32, 255))

    # (3,0) Hero Explorer sprite (emerald cloak, gold visor, boots)
    x0 = tile * 3
    d.ellipse([x0 + 9, 3, x0 + 23, 15], fill=(242, 206, 174, 255), outline=(42, 32, 48, 255))
    d.rectangle([x0 + 8, 2, x0 + 24, 7], fill=(44, 152, 112, 255))
    d.rectangle([x0 + 13, 8, x0 + 21, 11], fill=(255, 212, 92, 255))
    d.rectangle([x0 + 8, 15, x0 + 24, 25], fill=(56, 182, 132, 255), outline=(30, 84, 62, 255))
    d.rectangle([x0 + 10, 25, x0 + 14, 30], fill=(74, 52, 42, 255))
    d.rectangle([x0 + 18, 25, x0 + 22, 30], fill=(74, 52, 42, 255))

    # (4,0) Sky Crystal collectible
    x0 = tile * 4
    d.polygon([(x0 + 16, 4), (x0 + 26, 16), (x0 + 16, 28), (x0 + 6, 16)], fill=(72, 232, 255, 255), outline=(220, 252, 255, 255))
    d.polygon([(x0 + 16, 8), (x0 + 21, 16), (x0 + 16, 22), (x0 + 12, 16)], fill=(182, 250, 255, 255))

    # (5,0) Brass Dart / Energy Bolt
    x0 = tile * 5
    d.polygon([(x0 + 4, 12), (x0 + 22, 12), (x0 + 29, 16), (x0 + 22, 20), (x0 + 4, 20)], fill=(255, 208, 72, 255), outline=(255, 248, 196, 255))
    d.rectangle([x0 + 6, 14, x0 + 18, 18], fill=(112, 245, 255, 255))

    # (6,0) Amber Beacon Lantern
    x0 = tile * 6
    d.rectangle([x0 + 12, 6, x0 + 20, 10], fill=(90, 96, 112, 255))
    d.ellipse([x0 + 9, 10, x0 + 23, 25], fill=(255, 198, 74, 255), outline=(255, 242, 168, 255))
    d.rectangle([x0 + 12, 25, x0 + 20, 29], fill=(74, 78, 92, 255))

    # (7,0) Spire Goal Flag
    x0 = tile * 7
    d.rectangle([x0 + 7, 3, x0 + 10, 30], fill=(216, 220, 234, 255))
    d.polygon([(x0 + 10, 5), (x0 + 28, 11), (x0 + 10, 18)], fill=(238, 76, 102, 255), outline=(255, 212, 122, 255))
    d.rectangle([x0 + 5, 27, x0 + 12, 30], fill=(255, 205, 86, 255))

    img.save(path)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    _build_atlas(ASSETS / "spire_atlas.png")
    _write_wav(ASSETS / "jump.wav", 320.0, 680.0, 0.16)
    _write_wav(ASSETS / "coin.wav", 660.0, 1120.0, 0.18)

    tileset = {
        "schema": "age.tileset/2",
        "tile_px": 32,
        "atlases": [
            {"id": "spire", "path": "assets/spire_atlas.png", "width": 256, "height": 64}
        ],
        "tiles": [
            {"id": 1, "name": "sky_brick", "atlas": "spire", "rect": [0, 0, 32, 32], "solid": False},
            {"id": 2, "name": "stone_wall", "atlas": "spire", "rect": [32, 0, 32, 32], "solid": True},
            {"id": 3, "name": "timber_ledge", "atlas": "spire", "rect": [64, 0, 32, 32], "solid": True},
        ],
    }
    (ROOT / "tileset.json").write_text(json.dumps(tileset, indent=2), encoding="utf-8")

    bg_cells = []
    fg_cells = []
    for y in range(11):
        for x in range(18):
            bg_cells.append({"x": x, "y": y, "tile_id": 1})
    # Ground floor y=8..10, left wall x=0, right wall x=17, mid step x=7..10 y=6
    for x in range(18):
        for y in (8, 9, 10):
            fg_cells.append({"x": x, "y": y, "tile_id": 2})
    for y in range(1, 8):
        fg_cells.append({"x": 0, "y": y, "tile_id": 2})
        fg_cells.append({"x": 17, "y": y, "tile_id": 2})
    for x in range(7, 11):
        fg_cells.append({"x": x, "y": 6, "tile_id": 3})

    tilemap = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [
            {"name": "backdrop", "pass": "ground", "order": 0, "cells": bg_cells},
            {"name": "terrain", "pass": "ground", "order": 1, "cells": fg_cells},
        ],
    }
    (ROOT / "spire.tilemap.json").write_text(json.dumps(tilemap, indent=2), encoding="utf-8")
    print("Generated P9-A assets & tilemap under", ROOT)


if __name__ == "__main__":
    main()
