#!/usr/bin/env python3
"""Deterministic pixel atlas & project generator for examples/2d/autobump_jump_physics."""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = ROOT / "assets"
PROJ_DIR = ROOT / "autobump_jump_physics"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_autobump_atlas(out_path: Path) -> None:
    w, h = 256, 128
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # (0,0,32,32): grass
    d.rectangle([0, 0, 31, 31], fill=(78, 156, 70, 255))
    for px in range(4, 28, 7):
        for py in range(4, 28, 8):
            d.point((px, py), fill=(108, 190, 96, 255))

    # (32,0,32,32): low wooden fence (jumpable)
    d.rectangle([32 + 12, 6, 32 + 19, 28], fill=(138, 86, 44, 255))
    d.rectangle([32 + 13, 7, 32 + 18, 25], fill=(182, 122, 66, 255))
    d.rectangle([32 + 2, 12, 32 + 29, 16], fill=(166, 108, 56, 255))
    d.rectangle([32 + 2, 20, 32 + 29, 24], fill=(148, 94, 46, 255))

    # (64,0,32,32): tall stone wall (impassable)
    d.rectangle([64 + 1, 1, 64 + 30, 30], fill=(116, 122, 134, 255))
    d.rectangle([64 + 3, 3, 64 + 14, 14], fill=(154, 160, 174, 255))
    d.rectangle([64 + 16, 3, 64 + 28, 14], fill=(144, 150, 164, 255))
    d.rectangle([64 + 3, 17, 64 + 28, 28], fill=(132, 138, 152, 255))

    # (96,0,32,32): farmer hero
    fx = 96
    d.rectangle([fx + 9, 4, fx + 22, 13], fill=(242, 202, 162, 255))
    d.rectangle([fx + 7, 2, fx + 24, 7], fill=(214, 164, 72, 255))
    d.rectangle([fx + 8, 14, fx + 23, 25], fill=(56, 114, 192, 255))
    d.rectangle([fx + 10, 25, fx + 14, 30], fill=(74, 50, 34, 255))
    d.rectangle([fx + 17, 25, fx + 21, 30], fill=(74, 50, 34, 255))

    # (128,0,32,32): soft shadow oval
    d.ellipse([128 + 3, 8, 128 + 28, 23], fill=(20, 24, 28, 160))

    # (160,0,32,32): golden rice drop
    d.ellipse([160 + 8, 8, 160 + 23, 23], fill=(248, 208, 64, 255))
    d.ellipse([160 + 11, 11, 160 + 20, 20], fill=(255, 240, 132, 255))

    # (0,64,64,64): wide-canopy, narrow-trunk oak tree
    d.rectangle([26, 64 + 44, 37, 64 + 61], fill=(112, 72, 40, 255))
    d.rectangle([28, 64 + 46, 33, 64 + 60], fill=(142, 94, 54, 255))
    d.ellipse([4, 64 + 2, 59, 64 + 43], fill=(38, 124, 52, 255))
    d.ellipse([10, 64 + 6, 52, 64 + 34], fill=(68, 166, 78, 255))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")


def write_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    atlas_src = ASSETS_DIR / "autobump_atlas.png"
    build_autobump_atlas(atlas_src)
    sha = sha256_file(atlas_src)

    (PROJ_DIR / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copy2(atlas_src, PROJ_DIR / "assets" / "autobump_atlas.png")

    write_json(
        PROJ_DIR / "tileset.json",
        {
            "schema": "age.tileset/2",
            "tile_px": 32,
            "atlases": [
                {
                    "id": "ab",
                    "path": "assets/autobump_atlas.png",
                    "sha256": sha,
                    "width": 256,
                    "height": 128,
                }
            ],
            "tiles": [
                {"id": 1, "name": "grass", "atlas": "ab", "rect": [0, 0, 32, 32]},
                {
                    "id": 2,
                    "name": "low_fence",
                    "atlas": "ab",
                    "rect": [32, 0, 32, 32],
                    "solid": True,
                    "collider_height": 0.6,
                    "y_sort_origin": 0.25,
                },
                {
                    "id": 3,
                    "name": "stone_wall",
                    "atlas": "ab",
                    "rect": [64, 0, 32, 32],
                    "solid": True,
                    "collider_height": 0.0,
                    "y_sort_origin": 0.25,
                },
            ],
        },
    )

    ground_cells = [{"x": x, "y": y, "tile_id": 1} for y in range(9) for x in range(14)]
    ysort_cells = []
    for y in range(2, 7):
        ysort_cells.append({"x": 5, "y": y, "tile_id": 2})
        ysort_cells.append({"x": 10, "y": y, "tile_id": 3})

    write_json(
        PROJ_DIR / "map.json",
        {
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0, "elev_scale": 0.75},
            "tileset": "tileset.json",
            "layers": [
                {"name": "ground", "pass": "ground", "order": 0, "cells": ground_cells},
                {"name": "ysort", "pass": "y_sort", "order": 1, "cells": ysort_cells},
            ],
        },
    )

    write_json(
        PROJ_DIR / "project.json",
        {
            "schema": "age.game2d/1",
            "title": "AutoBump, 2.5D Jump & Rapier2D Physics",
            "tilemap": "map.json",
            "camera": {"left": 0.0, "top": 0.0, "width": 14.0, "height": 9.0, "clear_color": [0.09, 0.13, 0.10, 1.0]},
            "viewport": [640, 416],
            "player": {
                "atlas": "ab",
                "rect": [96, 0, 32, 32],
                "spawn": [3.2, 4.5],
                "size": [1.0, 1.0],
                "radius": 0.30,
                "speed": 4.5,
                "jump_impulse": 9.5,
                "shadow_atlas": "ab",
                "shadow_rect": [128, 0, 32, 32],
            },
            "props": [
                {
                    "id": "oak_tree",
                    "atlas": "ab",
                    "rect": [0, 64, 64, 64],
                    "world_pos": [3.0, 2.2],
                    "size": [2.0, 2.0],
                    "foot_y": 3.1,
                    "autobump": "footprint",
                    "foot_ratio": 0.30,
                    "collider_height": 0.0,
                }
            ],
            "triggers": [
                {
                    "id": "pasture_sensor",
                    "min": [6.0, 3.0],
                    "max": [8.2, 6.0],
                    "base_elevation": 0.0,
                    "height": 2.0,
                }
            ],
            "drops": [
                {
                    "id": "harvest_rice",
                    "atlas": "ab",
                    "rect": [160, 0, 32, 32],
                    "world_pos": [7.5, 4.0],
                    "size": [0.65, 0.65],
                    "initial_vz": 6.0,
                    "restitution": 0.55,
                }
            ],
        },
    )

    write_json(
        PROJ_DIR / "actions.json",
        [
            {"op": "capture", "label": "before"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 30, "dt": 1.0 / 60.0},
            {"op": "raycast", "origin": [3.2, 4.5], "dir": [1.0, 0.0], "max_toi": 10.0},
            {"op": "jump"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 18, "dt": 1.0 / 60.0},
            {"op": "capture", "label": "mid_jump"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 35, "dt": 1.0 / 60.0},
            {"op": "capture", "label": "after_clear"},
        ],
    )
    print("Generated examples/2d/autobump_jump_physics.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
