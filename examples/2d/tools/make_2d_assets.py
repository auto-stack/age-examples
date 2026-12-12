#!/usr/bin/env python3
"""Deterministic pixel-art atlas & example project generator for examples/2d/."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets"

BIT_N, BIT_NE, BIT_E, BIT_SE, BIT_S, BIT_SW, BIT_W, BIT_NW = (
    1 << 0,
    1 << 1,
    1 << 2,
    1 << 3,
    1 << 4,
    1 << 5,
    1 << 6,
    1 << 7,
)


def is_canonical_blob47(m: int) -> bool:
    n, e, s, w = bool(m & BIT_N), bool(m & BIT_E), bool(m & BIT_S), bool(m & BIT_W)
    if (m & BIT_NE) and not (n and e):
        return False
    if (m & BIT_SE) and not (s and e):
        return False
    if (m & BIT_SW) and not (s and w):
        return False
    if (m & BIT_NW) and not (n and w):
        return False
    return True


BLOB47_MASKS = [m for m in range(256) if is_canonical_blob47(m)]
assert len(BLOB47_MASKS) == 47


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_square_farm_atlas(out_path: Path) -> None:
    w, h = 512, 256
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def slot(col: int, row: int) -> tuple[int, int]:
        return col * 32, row * 32

    # Grass variants 0..2
    grass_colors = [(76, 152, 68, 255), (84, 162, 74, 255), (70, 144, 64, 255)]
    for i, base in enumerate(grass_colors):
        x0, y0 = slot(i, 0)
        d.rectangle([x0, y0, x0 + 31, y0 + 31], fill=base)
        for px in range(4, 28, 7):
            for py in range(4, 28, 8):
                if (px + py + i) % 2 == 0:
                    d.point((x0 + px, y0 + py), fill=(104, 184, 90, 255))
        if i == 2:
            d.rectangle([x0 + 10, y0 + 10, x0 + 13, y0 + 13], fill=(246, 224, 94, 255))
            d.rectangle([x0 + 21, y0 + 20, x0 + 23, y0 + 22], fill=(246, 240, 220, 255))

    # Animated water 0..2 (cols 3..5)
    for frame in range(3):
        x0, y0 = slot(3 + frame, 0)
        d.rectangle([x0, y0, x0 + 31, y0 + 31], fill=(42, 118, 186, 255))
        wy = 6 + frame * 8
        d.rectangle([x0 + 4, y0 + wy, x0 + 15, y0 + wy + 2], fill=(132, 208, 248, 255))
        d.rectangle([x0 + 16, y0 + ((wy + 12) % 24) + 3, x0 + 27, y0 + ((wy + 12) % 24) + 5], fill=(176, 232, 255, 255))

    # Sprout crop (col 6)
    x0, y0 = slot(6, 0)
    d.rectangle([x0 + 14, y0 + 16, x0 + 17, y0 + 27], fill=(72, 168, 64, 255))
    d.rectangle([x0 + 10, y0 + 13, x0 + 15, y0 + 18], fill=(116, 212, 88, 255))
    d.rectangle([x0 + 16, y0 + 12, x0 + 21, y0 + 17], fill=(116, 212, 88, 255))

    # Ripe rice crop (col 7)
    x0, y0 = slot(7, 0)
    for sx in (9, 15, 21):
        d.rectangle([x0 + sx, y0 + 11, x0 + sx + 2, y0 + 27], fill=(214, 178, 52, 255))
        d.rectangle([x0 + sx - 1, y0 + 6, x0 + sx + 3, y0 + 12], fill=(248, 214, 84, 255))

    # Tree trunk (col 8) & Canopy (col 9)
    x0, y0 = slot(8, 0)
    d.rectangle([x0 + 11, y0 + 10, x0 + 20, y0 + 30], fill=(112, 72, 42, 255))
    d.rectangle([x0 + 13, y0 + 12, x0 + 16, y0 + 29], fill=(138, 92, 56, 255))
    x0, y0 = slot(9, 0)
    d.ellipse([x0 + 2, y0 + 2, x0 + 29, y0 + 29], fill=(46, 128, 58, 255))
    d.ellipse([x0 + 6, y0 + 5, x0 + 24, y0 + 22], fill=(78, 170, 82, 255))

    # Farmer actor (col 10)
    x0, y0 = slot(10, 0)
    d.rectangle([x0 + 9, y0 + 4, x0 + 22, y0 + 13], fill=(238, 198, 156, 255))
    d.rectangle([x0 + 7, y0 + 2, x0 + 24, y0 + 7], fill=(210, 160, 74, 255))
    d.rectangle([x0 + 8, y0 + 14, x0 + 23, y0 + 25], fill=(56, 108, 184, 255))
    d.rectangle([x0 + 10, y0 + 25, x0 + 14, y0 + 30], fill=(74, 50, 34, 255))
    d.rectangle([x0 + 17, y0 + 25, x0 + 21, y0 + 30], fill=(74, 50, 34, 255))

    # Wet tint overlay (col 11)
    x0, y0 = slot(11, 0)
    d.rectangle([x0 + 3, y0 + 3, x0 + 28, y0 + 28], fill=(64, 42, 24, 150))

    # Stone path (col 12)
    x0, y0 = slot(12, 0)
    d.rectangle([x0, y0, x0 + 31, y0 + 31], fill=(142, 146, 150, 255))
    d.rectangle([x0 + 2, y0 + 2, x0 + 14, y0 + 14], fill=(164, 168, 172, 255))
    d.rectangle([x0 + 16, y0 + 15, x0 + 29, y0 + 29], fill=(158, 162, 166, 255))

    # Row 1: 16 Cardinal4 wooden fence tiles (masks 0..15)
    for mask in range(16):
        x0, y0 = slot(mask, 1)
        wood_dark = (118, 74, 38, 255)
        wood_lit = (168, 114, 62, 255)
        if mask & 1:  # N
            d.rectangle([x0 + 13, y0, x0 + 18, y0 + 14], fill=wood_dark)
            d.rectangle([x0 + 14, y0, x0 + 17, y0 + 14], fill=wood_lit)
        if mask & 2:  # E
            d.rectangle([x0 + 16, y0 + 13, x0 + 31, y0 + 18], fill=wood_dark)
            d.rectangle([x0 + 16, y0 + 14, x0 + 31, y0 + 16], fill=wood_lit)
        if mask & 4:  # S
            d.rectangle([x0 + 13, y0 + 16, x0 + 18, y0 + 31], fill=wood_dark)
            d.rectangle([x0 + 14, y0 + 16, x0 + 17, y0 + 31], fill=wood_lit)
        if mask & 8:  # W
            d.rectangle([x0, y0 + 13, x0 + 15, y0 + 18], fill=wood_dark)
            d.rectangle([x0, y0 + 14, x0 + 15, y0 + 16], fill=wood_lit)
        # Center post
        d.rectangle([x0 + 11, y0 + 9, x0 + 20, y0 + 22], fill=wood_dark)
        d.rectangle([x0 + 12, y0 + 10, x0 + 19, y0 + 19], fill=wood_lit)

    # Rows 2..4: 47-tile Blob47 tilled soil over grass
    for idx, mask in enumerate(BLOB47_MASKS):
        col = idx % 16
        row = 2 + idx // 16
        x0, y0 = slot(col, row)
        # Grass backdrop
        d.rectangle([x0, y0, x0 + 31, y0 + 31], fill=(76, 152, 68, 255))
        # Inner soil bounds expand to edge when neighbor matches
        l = 0 if (mask & BIT_W) else 5
        r = 31 if (mask & BIT_E) else 26
        t = 0 if (mask & BIT_N) else 5
        b = 31 if (mask & BIT_S) else 26
        soil = (138, 90, 50, 255)
        edge = (96, 60, 32, 255)
        d.rectangle([x0 + l, y0 + t, x0 + r, y0 + b], fill=soil)
        # Outer border strokes on exposed edges
        if not (mask & BIT_N):
            d.rectangle([x0 + l, y0 + t, x0 + r, y0 + t + 1], fill=edge)
        if not (mask & BIT_S):
            d.rectangle([x0 + l, y0 + b - 1, x0 + r, y0 + b], fill=edge)
        if not (mask & BIT_W):
            d.rectangle([x0 + l, y0 + t, x0 + l + 1, y0 + b], fill=edge)
        if not (mask & BIT_E):
            d.rectangle([x0 + r - 1, y0 + t, x0 + r, y0 + b], fill=edge)
        # Inner corner notches when cardinal neighbors exist without diagonal
        if (mask & BIT_N) and (mask & BIT_W) and not (mask & BIT_NW):
            d.rectangle([x0, y0, x0 + 4, y0 + 4], fill=(76, 152, 68, 255))
        if (mask & BIT_N) and (mask & BIT_E) and not (mask & BIT_NE):
            d.rectangle([x0 + 27, y0, x0 + 31, y0 + 4], fill=(76, 152, 68, 255))
        if (mask & BIT_S) and (mask & BIT_W) and not (mask & BIT_SW):
            d.rectangle([x0, y0 + 27, x0 + 4, y0 + 31], fill=(76, 152, 68, 255))
        if (mask & BIT_S) and (mask & BIT_E) and not (mask & BIT_SE):
            d.rectangle([x0 + 27, y0 + 27, x0 + 31, y0 + 31], fill=(76, 152, 68, 255))
        # Subtle furrow lines inside soil
        for fy in range(y0 + 8, y0 + 25, 6):
            d.rectangle([x0 + l + 2, fy, x0 + r - 2, fy + 1], fill=(118, 74, 38, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def build_iso_diamond_atlas(out_path: Path) -> None:
    w, h = 256, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    def diamond(ox: int, oy: int, fill: tuple[int, int, int, int], outline: tuple[int, int, int, int]) -> None:
        pts = [(ox + 32, oy + 0), (ox + 63, oy + 16), (ox + 32, oy + 31), (ox + 0, oy + 16)]
        d.polygon(pts, fill=fill, outline=outline)

    diamond(0, 0, (78, 158, 72, 255), (56, 120, 52, 255))
    diamond(64, 0, (150, 154, 162, 255), (108, 112, 120, 255))
    diamond(128, 0, (46, 126, 198, 255), (32, 92, 158, 255))
    # Highlight outline diamond (192, 0, 64, 32)
    pts = [(192 + 32, 1), (192 + 62, 16), (192 + 32, 30), (192 + 1, 16)]
    d.polygon(pts, fill=(250, 224, 72, 96), outline=(255, 232, 96, 255))

    # Tall isometric stone pillar at (0, 32, 64, 64)
    ox, oy = 0, 32
    # Top face
    diamond(ox, oy + 8, (196, 200, 208, 255), (140, 144, 152, 255))
    # Left & right extruded sides down to bottom diamond (oy+48)
    d.polygon([(ox, oy + 24), (ox + 32, oy + 39), (ox + 32, oy + 63), (ox, oy + 48)], fill=(140, 144, 154, 255))
    d.polygon([(ox + 32, oy + 39), (ox + 63, oy + 24), (ox + 63, oy + 48), (ox + 32, oy + 63)], fill=(110, 114, 124, 255))

    # Hero character at (64, 32, 32, 48)
    hx, hy = 64, 32
    d.rectangle([hx + 10, hy + 4, hx + 22, hy + 16], fill=(242, 202, 162, 255))
    d.rectangle([hx + 8, hy + 16, hx + 24, hy + 34], fill=(208, 56, 56, 255))
    d.rectangle([hx + 10, hy + 34, hx + 14, hy + 45], fill=(48, 54, 78, 255))
    d.rectangle([hx + 18, hy + 34, hx + 22, hy + 45], fill=(48, 54, 78, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def build_square_tileset(atlas_sha: str) -> dict:
    tiles = [
        {
            "id": 1,
            "name": "grass",
            "atlas": "farm",
            "rect": [0, 0, 32, 32],
            "variants": [
                {"rect": [0, 0, 32, 32], "weight": 6},
                {"rect": [32, 0, 32, 32], "weight": 3},
                {"rect": [64, 0, 32, 32], "weight": 1},
            ],
            "props": {"surface": "grass", "tillable": True},
        },
        {
            "id": 2,
            "name": "water",
            "atlas": "farm",
            "rect": [96, 0, 32, 32],
            "anim": {"frames": [[96, 0, 32, 32], [128, 0, 32, 32], [160, 0, 32, 32]], "fps": 3.0},
            "solid": True,
            "props": {"surface": "water", "tillable": False},
        },
        {
            "id": 3,
            "name": "sprout",
            "atlas": "farm",
            "rect": [192, 0, 32, 32],
            "y_sort_origin": 0.25,
        },
        {
            "id": 4,
            "name": "ripe_rice",
            "atlas": "farm",
            "rect": [224, 0, 32, 32],
            "y_sort_origin": 0.25,
        },
        {
            "id": 5,
            "name": "tree_trunk",
            "atlas": "farm",
            "rect": [256, 0, 32, 32],
            "solid": True,
            "y_sort_origin": 0.35,
        },
        {
            "id": 6,
            "name": "tree_canopy",
            "atlas": "farm",
            "rect": [288, 0, 32, 32],
        },
        {
            "id": 7,
            "name": "wet_overlay",
            "atlas": "farm",
            "rect": [352, 0, 32, 32],
            "props": {"watered": True},
        },
        {
            "id": 8,
            "name": "stone_path",
            "atlas": "farm",
            "rect": [384, 0, 32, 32],
            "props": {"surface": "stone", "tillable": False},
        },
    ]

    fence_rules = []
    for mask in range(16):
        tid = 100 + mask
        tiles.append(
            {
                "id": tid,
                "name": f"fence_{mask}",
                "atlas": "farm",
                "rect": [mask * 32, 32, 32, 32],
                "solid": True,
                "y_sort_origin": 0.25,
                "props": {"surface": "wood"},
            }
        )
        fence_rules.append({"terrain": 1, "mask": mask, "tile_id": tid})

    soil_rules = []
    for idx, mask in enumerate(BLOB47_MASKS):
        tid = 200 + idx
        col = idx % 16
        row = 2 + idx // 16
        tiles.append(
            {
                "id": tid,
                "name": f"soil_blob_{mask}",
                "atlas": "farm",
                "rect": [col * 32, row * 32, 32, 32],
                "props": {"surface": "soil", "tillable": True},
            }
        )
        soil_rules.append({"terrain": 1, "mask": mask, "tile_id": tid})

    return {
        "schema": "age.tileset/2",
        "tile_px": 32,
        "atlases": [
            {
                "id": "farm",
                "path": "assets/square_farm_atlas.png",
                "sha256": atlas_sha,
                "width": 512,
                "height": 256,
            }
        ],
        "tiles": tiles,
        "terrain_sets": [
            {
                "id": 1,
                "name": "wooden_fence",
                "mode": "cardinal4",
                "terrains": [{"id": 1, "name": "fence", "default_tile": 100}],
                "rules": fence_rules,
            },
            {
                "id": 2,
                "name": "tilled_soil",
                "mode": "blob47",
                "terrains": [{"id": 1, "name": "soil", "default_tile": 200}],
                "rules": soil_rules,
            },
        ],
    }


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate_examples() -> None:
    square_png = ASSETS_DIR / "square_farm_atlas.png"
    iso_png = ASSETS_DIR / "iso_diamond_atlas.png"
    build_square_farm_atlas(square_png)
    build_iso_diamond_atlas(iso_png)
    sq_sha = sha256_file(square_png)
    iso_sha = sha256_file(iso_png)
    sq_tileset = build_square_tileset(sq_sha)

    # 1. tilemap_square_dynamic
    d1 = ROOT / "tilemap_square_dynamic"
    (d1 / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(square_png, d1 / "assets" / "square_farm_atlas.png")
    write_json(d1 / "tileset.json", sq_tileset)
    ground_cells = []
    for y in range(9):
        for x in range(14):
            tid = 2 if x in (11, 12) else (8 if y == 2 else 1)
            ground_cells.append({"x": x, "y": y, "tile_id": tid})
    ysort_cells = [{"x": 5, "y": 4, "tile_id": 5}, {"x": 8, "y": 5, "tile_id": 4}]
    canopy_cells = [{"x": 5, "y": 3, "tile_id": 6}]
    write_json(
        d1 / "map.json",
        {
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [
                {"name": "ground", "pass": "ground", "order": 0, "cells": ground_cells},
                {"name": "overlay", "pass": "overlay", "order": 1, "cells": []},
                {"name": "ysort", "pass": "y_sort", "order": 2, "cells": ysort_cells},
                {"name": "canopy", "pass": "canopy", "order": 3, "cells": canopy_cells},
            ],
        },
    )
    write_json(
        d1 / "project.json",
        {
            "schema": "age.tilemap2d-project/1",
            "title": "Square Dynamic Multi-Layer TileMap",
            "tilemap": "map.json",
            "camera": {"left": 0.0, "top": 0.0, "width": 14.0, "height": 9.0, "clear_color": [0.09, 0.14, 0.11, 1.0]},
            "viewport": [640, 416],
            "entities": [
                {"atlas": "farm", "rect": [320, 0, 32, 32], "world_pos": [5.5, 3.6], "size": [1.0, 1.0], "foot_y": 3.8}
            ],
        },
    )
    write_json(
        d1 / "actions.json",
        [
            {"op": "query_prop", "layer": "ground", "x": 3, "y": 4, "key": "tillable"},
            {"op": "capture", "label": "before"},
            {"op": "paint_terrain", "layer": "ground", "x": 3, "y": 4, "terrain_set": 2, "terrain_id": 1},
            {"op": "paint_terrain", "layer": "ground", "x": 4, "y": 4, "terrain_set": 2, "terrain_id": 1},
            {"op": "set_tile", "layer": "overlay", "x": 3, "y": 4, "tile_id": 7},
            {"op": "set_tile", "layer": "ysort", "x": 3, "y": 4, "tile_id": 3},
            {"op": "move_entity", "index": 0, "world_pos": [5.5, 4.7], "foot_y": 4.9},
            {"op": "advance_time", "seconds": 0.4},
            {"op": "capture", "label": "after"},
        ],
    )

    # 2. tilemap_isometric
    d2 = ROOT / "tilemap_isometric"
    (d2 / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(iso_png, d2 / "assets" / "iso_diamond_atlas.png")
    iso_tileset = {
        "schema": "age.tileset/2",
        "atlases": [
            {"id": "iso", "path": "assets/iso_diamond_atlas.png", "sha256": iso_sha, "width": 256, "height": 128}
        ],
        "tiles": [
            {"id": 1, "name": "iso_grass", "atlas": "iso", "rect": [0, 0, 64, 32], "props": {"surface": "grass"}},
            {"id": 2, "name": "iso_stone", "atlas": "iso", "rect": [64, 0, 64, 32], "props": {"surface": "stone"}},
            {"id": 3, "name": "iso_water", "atlas": "iso", "rect": [128, 0, 64, 32], "solid": True},
            {"id": 4, "name": "iso_highlight", "atlas": "iso", "rect": [192, 0, 64, 32]},
            {
                "id": 5,
                "name": "iso_pillar",
                "atlas": "iso",
                "rect": [0, 32, 64, 64],
                "size_world": [2.0, 2.0],
                "anchor": [0.5, 0.75],
                "solid": True,
                "y_sort_origin": 0.0,
            },
        ],
    }
    write_json(d2 / "tileset.json", iso_tileset)
    iso_ground = []
    for cy in range(6):
        for cx in range(6):
            tid = 3 if cx == 5 else (2 if cx == 2 or cy == 2 else 1)
            iso_ground.append({"x": cx, "y": cy, "tile_id": tid})
    write_json(
        d2 / "map.json",
        {
            "schema": "age.tilemap/2",
            "projection": {"layout": "isometric_diamond", "tile_w": 2.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [
                {"name": "ground", "pass": "ground", "order": 0, "cells": iso_ground},
                {"name": "overlay", "pass": "overlay", "order": 1, "cells": []},
                {"name": "ysort", "pass": "y_sort", "order": 2, "cells": [{"x": 2, "y": 2, "tile_id": 5}]},
            ],
        },
    )
    write_json(
        d2 / "project.json",
        {
            "schema": "age.tilemap2d-project/1",
            "title": "Isometric 2:1 Diamond TileMap",
            "tilemap": "map.json",
            "camera": {"left": -6.0, "top": -1.5, "width": 12.0, "height": 7.5, "clear_color": [0.08, 0.1, 0.15, 1.0]},
            "viewport": [640, 400],
            "entities": [
                {"atlas": "iso", "rect": [64, 32, 32, 48], "world_pos": [0.0, 1.2], "size": [1.0, 1.5], "foot_y": 1.5}
            ],
        },
    )
    write_json(
        d2 / "actions.json",
        [
            {"op": "pick_cell", "world_x": 0.25, "world_y": 1.9},
            {"op": "capture", "label": "before"},
            {"op": "set_tile", "layer": "overlay", "x": 2, "y": 2, "tile_id": 4},
            {"op": "set_tile", "layer": "overlay", "x": 3, "y": 1, "tile_id": 4},
            {"op": "move_entity", "index": 0, "world_pos": [0.0, 2.5], "foot_y": 2.8},
            {"op": "capture", "label": "after"},
        ],
    )

    # 3. autotile_terrain
    d3 = ROOT / "autotile_terrain"
    (d3 / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(square_png, d3 / "assets" / "square_farm_atlas.png")
    write_json(d3 / "tileset.json", sq_tileset)
    g3 = [{"x": x, "y": y, "tile_id": 1} for y in range(8) for x in range(12)]
    write_json(
        d3 / "map.json",
        {
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [
                {"name": "ground", "pass": "ground", "order": 0, "cells": g3},
                {"name": "ysort", "pass": "y_sort", "order": 1, "cells": []},
            ],
        },
    )
    write_json(
        d3 / "project.json",
        {
            "schema": "age.tilemap2d-project/1",
            "title": "AutoTile 4-bit Fence & 47-tile Blob Soil",
            "tilemap": "map.json",
            "camera": {"left": 0.0, "top": 0.0, "width": 12.0, "height": 8.0, "clear_color": [0.1, 0.13, 0.1, 1.0]},
            "viewport": [600, 400],
            "entities": [],
        },
    )
    actions3 = [{"op": "capture", "label": "before"}]
    # Paint 3x3 Blob47 soil patch at (2..4, 2..4)
    for py in range(2, 5):
        for px in range(2, 5):
            actions3.append({"op": "paint_terrain", "layer": "ground", "x": px, "y": py, "terrain_set": 2, "terrain_id": 1})
    # Paint L-shaped Cardinal4 wooden fence at (7,2)-(9,2)-(9,4)
    for fx, fy in [(7, 2), (8, 2), (9, 2), (9, 3), (9, 4)]:
        actions3.append({"op": "paint_terrain", "layer": "ysort", "x": fx, "y": fy, "terrain_set": 1, "terrain_id": 1})
    actions3.append({"op": "capture", "label": "after"})
    write_json(d3 / "actions.json", actions3)


if __name__ == "__main__":
    generate_examples()
    print("Generated examples/2d assets and projects.")
