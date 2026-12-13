#!/usr/bin/env python3
"""Generate W2D-9A courtyard tileset & map for Skeleton/IK + NavMesh/RVO + RichText showcase."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parents[1]
TILE = 64
COLS = 4


def main() -> None:
    im = Image.new("RGBA", (TILE * COLS, TILE), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Tile 0: Slate courtyard floor
    d.rectangle([0, 0, TILE - 1, TILE - 1], fill=(24, 30, 44, 255))
    d.rectangle([2, 2, TILE - 3, TILE - 3], outline=(34, 42, 60, 255), width=2)

    # Tile 1: Subtle rune tile
    x0 = TILE
    d.rectangle([x0, 0, x0 + TILE - 1, TILE - 1], fill=(28, 36, 54, 255))
    d.rectangle([x0 + 18, 18, x0 + 46, 46], outline=(48, 72, 108, 255), width=2)

    # Tile 2: Dark stone wall edge
    x0 = TILE * 2
    d.rectangle([x0, 0, x0 + TILE - 1, TILE - 1], fill=(16, 20, 30, 255))

    # Tile 3: Crisp surveyor character token
    x0 = TILE * 3
    d.ellipse([x0 + 16, 12, x0 + 48, 44], fill=(92, 198, 246, 255), outline=(228, 246, 255, 255), width=2)
    d.rectangle([x0 + 24, 42, x0 + 40, 56], fill=(54, 96, 168, 255))

    im.save(OUT_DIR / "tiles.png")

    tileset = {
        "schema": "age.tileset/2",
        "atlases": [{"id": "w2d9", "path": "tiles.png", "width": TILE * COLS, "height": TILE}],
        "tiles": [
            {"id": 1, "name": "floor", "atlas": "w2d9", "rect": [0, 0, TILE, TILE], "solid": False},
            {"id": 2, "name": "rune", "atlas": "w2d9", "rect": [TILE, 0, TILE, TILE], "solid": False},
            {"id": 3, "name": "wall", "atlas": "w2d9", "rect": [TILE * 2, 0, TILE, TILE], "solid": False},
        ],
    }
    (OUT_DIR / "tileset.json").write_text(json.dumps(tileset, indent=2), encoding="utf-8")

    cells = []
    for y in range(8):
        for x in range(14):
            if x == 0 or y == 0 or (x >= 6 and y >= 4):
                tid = 3
            elif (x + y) % 3 == 0:
                tid = 2
            else:
                tid = 1
            cells.append({"x": x, "y": y, "tile_id": tid})

    tilemap = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [{"name": "floor", "pass": "ground", "cells": cells}],
    }
    (OUT_DIR / "map.json").write_text(json.dumps(tilemap, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
