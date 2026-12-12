#!/usr/bin/env python3
"""Deterministic 36x26 Jiangnan village map builder for 《风栖桃源》 (Windrest Haven)."""
from __future__ import annotations

import json
from pathlib import Path

MAP_W = 36
MAP_H = 26
OUT_PATH = Path(__file__).resolve().parents[1] / "assets" / "village_map.json"


def hash_tile(x: int, y: int, mod: int) -> int:
    return ((x * 73856093) ^ (y * 19349663) ^ 0x9E3779B9) % mod


def build_map() -> dict:
    # 1. Base ground: lush grass + wildflowers
    ground: list[list[str]] = []
    for y in range(MAP_H):
        row = []
        for x in range(MAP_W):
            h = hash_tile(x, y, 16)
            if h < 11:
                row.append(f"grass_{h % 4}")
            elif h < 14:
                row.append("grass_4")
            else:
                row.append("grass_5")
        ground.append(row)

    # 2. Meandering east jade creek (x=24..26, slightly curving)
    creek_x_by_y: dict[int, tuple[int, int]] = {}
    for y in range(MAP_H):
        cx = 24
        if y < 6:
            cx = 25
        elif 10 <= y <= 16:
            cx = 24
        elif y > 19:
            cx = 23
        creek_x_by_y[y] = (cx, cx + 2)
        for x in range(cx, cx + 3):
            ground[y][x] = f"water_{(x + y) % 3}"

    # 3. Warm ochre dirt paths & flagstone plazas
    def paint_rect(x0: int, y0: int, x1: int, y1: int, prefix: str, mod: int) -> None:
        for y in range(max(0, y0), min(MAP_H, y1 + 1)):
            for x in range(max(0, x0), min(MAP_W, x1 + 1)):
                ground[y][x] = f"{prefix}_{hash_tile(x, y, mod)}"

    # Farmhouse forecourt (stone)
    paint_rect(7, 8, 12, 10, "stone", 4)
    # Main flagstone village road from farmhouse south & east to plaza & bridge
    paint_rect(9, 11, 10, 14, "stone", 4)
    paint_rect(10, 12, 23, 13, "stone", 4)
    # Central well plaza
    paint_rect(15, 10, 19, 14, "stone", 4)
    # Dirt path beside farmland
    paint_rect(5, 12, 12, 12, "dirt", 2)
    paint_rect(5, 13, 5, 17, "dirt", 2)
    # East bank flagstone path from bridge to teahouse
    paint_rect(27, 12, 31, 13, "stone", 4)
    paint_rect(29, 9, 32, 11, "stone", 4)

    # 4. Interactive 12-plot farmland (two 6-plot beds in SW: x=6..11, y=14 & y=16)
    plots = []
    initial_states = [
        # Bed 1 (y=14): ripe rice & leafy rice ready to admire/harvest
        (6, 14, 3, True),
        (7, 14, 3, True),
        (8, 14, 3, True),
        (9, 14, 2, True),
        (10, 14, 2, False),
        (11, 14, 1, True),
        # Bed 2 (y=16): sprouts, watered soil, and empty plots ready for planting
        (6, 16, 1, True),
        (7, 16, 1, False),
        (8, 16, 0, True),
        (9, 16, 0, False),
        (10, 16, 0, False),
        (11, 16, 2, True),
    ]
    for idx, (px, py, stage, watered) in enumerate(initial_states):
        ground[py][px] = (
            f"soil_wet_{(px + py) % 2}" if watered else f"soil_dry_{(px + py) % 2}"
        )
        plots.append(
            {
                "id": idx,
                "tx": px,
                "ty": py,
                "stage": stage,  # 0=empty, 1=sprout, 2=leaf, 3=ripe
                "watered": watered,
                "age": 0.0,
            }
        )

    # 5. World entities (props, structures, trees, NPC) with foot_y anchors & collision boxes
    # Coordinates are in tile units (1.0 = 32px). foot_y = bottom edge of sprite in world tiles.
    entities = [
        # Protagonist farmhouse (NW) — walkable behind roof eaves (y < 6.0)
        {
            "id": "farmhouse",
            "sprite": "farmhouse",
            "x": 9.8,
            "foot_y": 8.4,
            "w": 6.8,
            "h": 6.3,
            "coll": [6.7, 5.8, 12.9, 8.2],
            "shadow": [6.4, 2.2],
        },
        # East bank teahouse pavilion
        {
            "id": "teahouse",
            "sprite": "teahouse",
            "x": 31.0,
            "foot_y": 9.6,
            "w": 5.8,
            "h": 5.3,
            "coll": [28.4, 6.8, 33.6, 9.4],
            "shadow": [5.4, 1.9],
        },
        # Wooden arch bridge across creek (y=12.5..14.0, non-blocking walkable deck!)
        {
            "id": "bridge",
            "sprite": "bridge",
            "x": 25.5,
            "foot_y": 13.8,
            "w": 4.2,
            "h": 2.75,
            "coll": None,
            "is_bridge": True,
            "shadow": None,
        },
        # Central plaza ancient stone well
        {
            "id": "well",
            "sprite": "well",
            "x": 17.2,
            "foot_y": 11.6,
            "w": 2.1,
            "h": 2.45,
            "coll": [16.3, 10.6, 18.1, 11.6],
            "shadow": [2.0, 0.85],
        },
        # Village Elder NPC beside the well
        {
            "id": "elder",
            "sprite": "elder_s_0",
            "x": 18.7,
            "foot_y": 11.8,
            "w": 1.375,
            "h": 1.75,
            "coll": [18.3, 11.2, 19.1, 11.8],
            "shadow": [1.0, 0.45],
        },
        # Props around homestead, plaza & bridge
        {
            "id": "lantern_home_l",
            "sprite": "lantern_post",
            "x": 7.1,
            "foot_y": 8.9,
            "w": 1.35,
            "h": 2.25,
            "coll": [6.85, 8.5, 7.35, 8.9],
            "lantern": [7.1, 7.3],
            "shadow": [0.9, 0.4],
        },
        {
            "id": "lantern_plaza",
            "sprite": "lantern_post",
            "x": 15.2,
            "foot_y": 11.7,
            "w": 1.35,
            "h": 2.25,
            "coll": [14.95, 11.3, 15.45, 11.7],
            "lantern": [15.2, 10.1],
            "shadow": [0.9, 0.4],
        },
        {
            "id": "lantern_bridge",
            "sprite": "lantern_post",
            "x": 22.8,
            "foot_y": 11.9,
            "w": 1.35,
            "h": 2.25,
            "coll": [22.55, 11.5, 23.05, 11.9],
            "lantern": [22.8, 10.3],
            "shadow": [0.9, 0.4],
        },
        {
            "id": "lantern_tea",
            "sprite": "lantern_post",
            "x": 28.1,
            "foot_y": 10.2,
            "w": 1.35,
            "h": 2.25,
            "coll": [27.85, 9.8, 28.35, 10.2],
            "lantern": [28.1, 8.6],
            "shadow": [0.9, 0.4],
        },
        {
            "id": "jars_home",
            "sprite": "jars_bucket",
            "x": 12.6,
            "foot_y": 8.8,
            "w": 1.55,
            "h": 1.45,
            "coll": [12.0, 8.2, 13.2, 8.8],
            "shadow": [1.4, 0.55],
        },
        {
            "id": "haystack_1",
            "sprite": "haystack",
            "x": 13.8,
            "foot_y": 15.8,
            "w": 1.9,
            "h": 1.65,
            "coll": [13.0, 14.9, 14.6, 15.8],
            "shadow": [1.8, 0.65],
        },
        {
            "id": "haystack_2",
            "sprite": "haystack",
            "x": 15.3,
            "foot_y": 16.4,
            "w": 1.75,
            "h": 1.55,
            "coll": [14.6, 15.6, 16.0, 16.4],
            "shadow": [1.65, 0.6],
        },
    ]

    # Bamboo fences framing the farmland & courtyard
    for fx, fy in [(6.0, 18.0), (8.0, 18.0), (10.0, 18.0), (12.0, 18.0), (14.5, 8.6)]:
        entities.append(
            {
                "id": f"fence_{fx}_{fy}",
                "sprite": "fence_h",
                "x": fx,
                "foot_y": fy,
                "w": 2.0,
                "h": 1.5,
                "coll": [fx - 0.9, fy - 0.55, fx + 0.9, fy],
                "shadow": [1.8, 0.45],
            }
        )

    # Peach trees (great for Y-sort occlusion demo & east grove)
    peach_coords = [
        (4.2, 10.6),
        (20.6, 8.8),
        (29.8, 16.2),
        (32.8, 14.8),
        (28.5, 18.4),
        (18.5, 19.2),
        (3.5, 20.5),
    ]
    for i, (tx, ty) in enumerate(peach_coords):
        entities.append(
            {
                "id": f"peach_{i}",
                "sprite": "peach_tree",
                "x": tx,
                "foot_y": ty,
                "w": 3.8,
                "h": 4.25,
                # Only the trunk base blocks movement, so player walks freely behind canopy!
                "coll": [tx - 0.5, ty - 0.65, tx + 0.5, ty - 0.05],
                "shadow": [3.0, 1.0],
            }
        )

    # Weeping willows along creek & village border
    willow_coords = [
        (22.5, 6.8),
        (22.2, 16.6),
        (22.4, 21.5),
        (28.4, 5.2),
        (2.5, 5.8),
        (13.5, 4.2),
    ]
    for i, (tx, ty) in enumerate(willow_coords):
        entities.append(
            {
                "id": f"willow_{i}",
                "sprite": "willow",
                "x": tx,
                "foot_y": ty,
                "w": 4.0,
                "h": 4.5,
                "coll": [tx - 0.55, ty - 0.7, tx + 0.55, ty - 0.05],
                "shadow": [3.3, 1.1],
            }
        )

    # Bamboo groves behind farmhouse & border
    bamboo_coords = [
        (5.2, 5.6),
        (7.8, 4.5),
        (10.8, 4.3),
        (16.2, 5.2),
        (33.5, 5.8),
        (33.8, 19.8),
        (8.0, 22.8),
        (15.0, 22.6),
    ]
    for i, (tx, ty) in enumerate(bamboo_coords):
        entities.append(
            {
                "id": f"bamboo_{i}",
                "sprite": "bamboo",
                "x": tx,
                "foot_y": ty,
                "w": 2.9,
                "h": 3.85,
                "coll": [tx - 0.75, ty - 0.65, tx + 0.75, ty - 0.05],
                "shadow": [2.4, 0.85],
            }
        )

    # Garden bushes for organic village edges
    bush_coords = [
        (4.5, 13.5),
        (4.2, 16.8),
        (19.6, 15.6),
        (21.2, 10.6),
        (27.6, 15.8),
        (32.6, 18.6),
        (12.2, 20.5),
        (21.0, 22.2),
    ]
    for i, (tx, ty) in enumerate(bush_coords):
        entities.append(
            {
                "id": f"bush_{i}",
                "sprite": "bush",
                "x": tx,
                "foot_y": ty,
                "w": 1.85,
                "h": 1.5,
                "coll": [tx - 0.65, ty - 0.5, tx + 0.65, ty - 0.05],
                "shadow": [1.7, 0.6],
            }
        )

    # Water collision rectangles (entire creek EXCEPT bridge deck at y=12.1..14.0)
    water_colliders = []
    for y in range(MAP_H):
        if 12 <= y <= 14:
            continue
        cx0, cx1 = creek_x_by_y[y]
        water_colliders.append([float(cx0), float(y), float(cx1 + 1), float(y + 1)])

    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 青溪村",
        "width": MAP_W,
        "height": MAP_H,
        "spawn": {"x": 9.8, "y": 10.2},
        "ground": ground,
        "plots": plots,
        "entities": entities,
        "water_colliders": water_colliders,
    }


def main() -> int:
    data = build_map()
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUT_PATH} ({MAP_W}x{MAP_H}, {len(data['plots'])} plots, {len(data['entities'])} entities)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
