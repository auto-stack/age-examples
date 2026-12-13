#!/usr/bin/env python3
"""Generate W2D-8A side-scrolling platformer backdrop tileset & map."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image, ImageDraw

OUT_DIR = Path(__file__).resolve().parents[1]
TILE = 64
COLS = 6
ROWS = 2


def make_tiles() -> None:
    im = Image.new("RGBA", (TILE * COLS, TILE * ROWS), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    # Tile 0 (col 0, row 0): Twilight sky gradient
    for y in range(TILE):
        t = y / (TILE - 1)
        r = int(28 + 26 * t)
        g = int(42 + 38 * t)
        b = int(78 + 54 * t)
        d.line([(0, y), (TILE - 1, y)], fill=(r, g, b, 255))

    # Tile 1 (col 1, row 0): Distant cloud sky
    x0 = TILE
    for y in range(TILE):
        t = y / (TILE - 1)
        r = int(34 + 28 * t)
        g = int(50 + 40 * t)
        b = int(90 + 52 * t)
        d.line([(x0, y), (x0 + TILE - 1, y)], fill=(r, g, b, 255))
    d.ellipse([x0 + 8, 18, x0 + 54, 42], fill=(210, 224, 246, 210))
    d.ellipse([x0 + 20, 12, x0 + 48, 36], fill=(235, 242, 255, 225))

    # Tile 2 (col 2, row 0): Deep cavern wall
    x0 = TILE * 2
    d.rectangle([x0, 0, x0 + TILE - 1, TILE - 1], fill=(32, 36, 52, 255))
    for bx in range(4, TILE, 16):
        d.line([(x0 + bx, 0), (x0 + bx, TILE - 1)], fill=(24, 27, 40, 255), width=2)
    for by in range(8, TILE, 16):
        d.line([(x0, by), (x0 + TILE - 1, by)], fill=(24, 27, 40, 255), width=2)

    # Tile 3 (col 3, row 0): Crisp platformer adventurer sprite (with cap & scarf)
    x0 = TILE * 3
    d.ellipse([x0 + 18, 4, x0 + 46, 28], fill=(235, 76, 62, 255))
    d.rectangle([x0 + 20, 22, x0 + 44, 34], fill=(248, 214, 178, 255))
    d.rectangle([x0 + 26, 26, x0 + 30, 30], fill=(32, 34, 48, 255))
    d.rectangle([x0 + 36, 26, x0 + 40, 30], fill=(32, 34, 48, 255))
    d.rectangle([x0 + 18, 34, x0 + 46, 50], fill=(64, 142, 232, 255))
    d.rectangle([x0 + 20, 50, x0 + 29, 62], fill=(68, 52, 48, 255))
    d.rectangle([x0 + 35, 50, x0 + 44, 62], fill=(68, 52, 48, 255))

    # Tile 4 (col 4, row 0): Brass bell prop
    x0 = TILE * 4
    d.polygon(
        [(x0 + 20, 48), (x0 + 44, 48), (x0 + 38, 16), (x0 + 26, 16)],
        fill=(242, 198, 68, 255),
        outline=(156, 108, 24, 255),
    )
    d.ellipse([x0 + 28, 46, x0 + 36, 54], fill=(168, 118, 28, 255))

    # Tile 5 (col 5, row 0): Waterfall glow crystal
    x0 = TILE * 5
    d.polygon(
        [(x0 + 32, 6), (x0 + 48, 32), (x0 + 32, 58), (x0 + 16, 32)],
        fill=(86, 214, 248, 255),
        outline=(210, 250, 255, 255),
    )

    im.save(OUT_DIR / "tiles.png")

    tileset = {
        "schema": "age.tileset/2",
        "atlases": [{"id": "plat", "path": "tiles.png", "width": TILE * COLS, "height": TILE * ROWS}],
        "tiles": [
            {"id": 1, "name": "sky", "atlas": "plat", "rect": [0, 0, TILE, TILE], "solid": False},
            {"id": 2, "name": "cloud", "atlas": "plat", "rect": [TILE, 0, TILE, TILE], "solid": False},
            {"id": 3, "name": "cave", "atlas": "plat", "rect": [TILE * 2, 0, TILE, TILE], "solid": False},
        ],
    }
    (OUT_DIR / "tileset.json").write_text(json.dumps(tileset, indent=2), encoding="utf-8")

    cells = []
    for y in range(8):
        for x in range(14):
            if x >= 11 and y >= 2:
                tile_id = 3
            elif y in (1, 2) and x % 3 == 1:
                tile_id = 2
            else:
                tile_id = 1
            cells.append({"x": x, "y": y, "tile_id": tile_id})

    tilemap = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [{"name": "backdrop", "pass": "ground", "cells": cells}],
    }
    (OUT_DIR / "map.json").write_text(json.dumps(tilemap, indent=2), encoding="utf-8")


if __name__ == "__main__":
    make_tiles()
