#!/usr/bin/env python3
"""Deterministic 5-zone Stardew-style map builder for 《风栖桃源》 (WindRest Haven).

Builds both `assets/village_map.json` (farm zone compatibility) and `assets/world_maps.json`
containing 5 interconnected maps (`farm`, `cottage`, `qingxi_town`, `shop_interior`, `spirit_cave`)
designed for live Blob47 AutoTile blending, front-facing 3/4 buildings/bridges, and multi-crop beds.
"""
from __future__ import annotations

import json
from pathlib import Path

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"
VILLAGE_OUT = ASSETS_DIR / "village_map.json"
WORLD_OUT = ASSETS_DIR / "world_maps.json"


def hash_tile(x: int, y: int, mod: int) -> int:
    return ((x * 73856093) ^ (y * 19349663) ^ 0x9E3779B9) % mod


def make_grass_grid(w: int, h: int) -> list[list[str]]:
    return [
        [
            f"grass_{hash_tile(x, y, 6)}"
            for x in range(w)
        ]
        for y in range(h)
    ]


def build_farm_map() -> dict:
    w, h = 36, 26
    under = make_grass_grid(w, h)
    ground = [row[:] for row in under]

    # East jade creek (x=24..26)
    creek_x_by_y: dict[int, tuple[int, int]] = {}
    for y in range(h):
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

    def paint(x0: int, y0: int, x1: int, y1: int, prefix: str, mod: int = 1) -> None:
        for y in range(max(0, y0), min(h, y1 + 1)):
            for x in range(max(0, x0), min(w, x1 + 1)):
                ground[y][x] = f"{prefix}_{hash_tile(x, y, mod)}"

    # Stone forecourt, main E-W village road, plaza & east bank path
    paint(7, 8, 12, 10, "stone", 4)
    paint(9, 11, 10, 14, "stone", 4)
    paint(10, 12, 23, 13, "stone", 4)
    paint(15, 10, 19, 14, "stone", 4)
    paint(5, 12, 12, 12, "dirt", 2)
    paint(5, 13, 5, 17, "dirt", 2)
    paint(27, 12, 35, 13, "stone", 4)
    paint(29, 9, 32, 11, "stone", 4)

    # Interactive farmland plots: keep plots[0..11] on exact canonical coords for existing tests,
    # while showcasing all 4 crops (Rice, Tea, Radish, Berry)!
    plots = []
    initial_states = [
        # Bed 1 (y=14): rice, tea, radish, berry showcase (plots[0] at (6,14) is ripe Rice!)
        (6, 14, 3, True, "rice"),
        (7, 14, 3, True, "tea"),
        (8, 14, 3, True, "radish"),
        (9, 14, 2, True, "berry"),
        (10, 14, 2, False, "tea"),
        (11, 14, 1, True, "radish"),
        # Bed 2 (y=16): plots[9] at (9,16) is empty (stage=0) ready for planting tests!
        (6, 16, 1, True, "berry"),
        (7, 16, 1, False, "rice"),
        (8, 16, 0, True, "rice"),
        (9, 16, 0, False, "rice"),
        (10, 16, 0, False, "rice"),
        (11, 16, 2, True, "berry"),
    ]
    for idx, (px, py, stage, watered, crop_kind) in enumerate(initial_states):
        ground[py][px] = (
            f"soil_wet_{(px + py) % 2}" if watered else f"soil_dry_{(px + py) % 2}"
        )
        plots.append(
            {
                "id": idx,
                "tx": px,
                "ty": py,
                "stage": stage,
                "watered": watered,
                "age": 0.0,
                "crop_kind": crop_kind,
            }
        )

    entities = [
        # Front-facing Farmhouse with open central doorway around x=9.0..10.5 -> enters Cottage!
        {
            "id": "farmhouse",
            "sprite": "farmhouse",
            "x": 9.8,
            "foot_y": 8.9,
            "w": 7.0,
            "h": 6.5,
            "coll": [6.7, 5.8, 8.2, 8.7],
            "shadow": [6.5, 2.0],
        },
        # Right wing & roof backstop colliders so doorway gap [8.3..10.3] enters cleanly without walling door
        {
            "id": "farmhouse_wing_r",
            "sprite": "",
            "x": 11.7,
            "foot_y": 8.7,
            "w": 0.0,
            "h": 0.0,
            "coll": [10.4, 5.8, 12.9, 8.7],
        },
        {
            "id": "farmhouse_roof_back",
            "sprite": "",
            "x": 9.8,
            "foot_y": 7.6,
            "w": 0.0,
            "h": 0.0,
            "coll": [8.1, 5.8, 10.5, 7.9],
        },
        # East bank pavilion / Tea shop outpost -> Qingxi Town portal is right east along path!
        {
            "id": "east_shop_outpost",
            "sprite": "shop_building",
            "x": 31.0,
            "foot_y": 9.6,
            "w": 6.4,
            "h": 5.9,
            "coll": [28.2, 6.8, 33.8, 9.4],
            "shadow": [5.8, 1.9],
        },
        # Wooden Shipping Bin next to Farmhouse
        {
            "id": "shipping_bin",
            "sprite": "shipping_bin",
            "x": 14.3,
            "foot_y": 9.3,
            "w": 1.75,
            "h": 1.625,
            "coll": [13.5, 8.4, 15.1, 9.3],
            "shadow": [1.6, 0.55],
        },
        # Straight horizontal wooden footbridge across the jade creek
        {
            "id": "bridge",
            "sprite": "bridge_wood",
            "x": 25.5,
            "foot_y": 14.1,
            "w": 4.4,
            "h": 2.65,
            "coll": None,
            "is_bridge": True,
            "shadow": None,
        },
        # Central plaza ancient well & Village Elder Lin Bo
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
        {
            "id": "lantern_home_l",
            "sprite": "lantern_post",
            "x": 6.4,
            "foot_y": 9.0,
            "w": 1.35,
            "h": 2.25,
            "coll": [6.15, 8.6, 6.65, 9.0],
            "lantern": [6.4, 7.4],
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
            "id": "lantern_east",
            "sprite": "lantern_post",
            "x": 28.0,
            "foot_y": 10.2,
            "w": 1.35,
            "h": 2.25,
            "coll": [27.75, 9.8, 28.25, 10.2],
            "lantern": [28.0, 8.6],
            "shadow": [0.9, 0.4],
        },
        {
            "id": "jars_home",
            "sprite": "jars_bucket",
            "x": 13.0,
            "foot_y": 9.0,
            "w": 1.5,
            "h": 1.4,
            "coll": [12.5, 8.4, 13.4, 9.0],
            "shadow": [1.3, 0.5],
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

    for fx, fy in [(6.0, 18.0), (8.0, 18.0), (10.0, 18.0), (12.0, 18.0)]:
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

    for i, (tx, ty) in enumerate([(4.2, 10.6), (20.6, 8.8), (29.8, 16.2), (32.8, 15.8), (28.5, 18.4), (18.5, 19.2), (3.5, 20.5)]):
        entities.append(
            {
                "id": f"peach_{i}",
                "sprite": "peach_tree",
                "x": tx,
                "foot_y": ty,
                "w": 3.8,
                "h": 4.25,
                "coll": [tx - 0.5, ty - 0.65, tx + 0.5, ty - 0.05],
                "shadow": [3.0, 1.0],
            }
        )

    for i, (tx, ty) in enumerate([(22.5, 6.8), (22.2, 16.6), (22.4, 21.5), (28.4, 5.2), (2.5, 5.8), (13.5, 4.2)]):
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

    for i, (tx, ty) in enumerate([(5.2, 5.6), (7.8, 4.5), (10.8, 4.3), (16.2, 5.2), (33.5, 5.8), (33.8, 19.8), (8.0, 22.8), (15.0, 22.6)]):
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

    for i, (tx, ty) in enumerate([(4.5, 13.5), (4.2, 16.8), (19.6, 15.6), (21.2, 10.6), (27.6, 15.8), (32.6, 18.6), (12.2, 20.5), (21.0, 22.2)]):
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

    water_colliders = []
    for y in range(h):
        if 12 <= y <= 14:
            continue
        cx0, cx1 = creek_x_by_y[y]
        water_colliders.append([float(cx0), float(y), float(cx1 + 1), float(y + 1)])

    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 风栖农场",
        "width": w,
        "height": h,
        "spawn": {"x": 9.8, "y": 10.6},
        "under_ground": under,
        "ground": ground,
        "plots": plots,
        "entities": entities,
        "water_colliders": water_colliders,
    }


def build_cottage_map() -> dict:
    w, h = 16, 12
    under = [["interior_wall" for _ in range(w)] for _ in range(h)]
    ground = [["interior_wall" for _ in range(w)] for _ in range(h)]
    for y in range(2, h - 1):
        for x in range(1, w - 1):
            ground[y][x] = "wood_floor_0"
    ground[h - 1][7] = "door_mat"
    ground[h - 1][8] = "door_mat"

    wall_colls = [
        [0.0, 0.0, float(w), 2.0],
        [0.0, 0.0, 1.0, float(h)],
        [float(w - 1), 0.0, float(w), float(h)],
        [0.0, float(h - 1), 7.0, float(h)],
        [9.0, float(h - 1), float(w), float(h)],
    ]
    entities = [
        {
            "id": "cottage_bed",
            "sprite": "bed",
            "x": 2.6,
            "foot_y": 4.2,
            "w": 2.0,
            "h": 2.5,
            "coll": [1.7, 2.5, 3.5, 4.1],
            "shadow": [1.8, 0.6],
        },
        {
            "id": "cottage_rice_mill",
            "sprite": "rice_mill",
            "x": 5.6,
            "foot_y": 3.8,
            "w": 2.25,
            "h": 2.25,
            "coll": [4.6, 2.3, 6.6, 3.7],
            "shadow": [2.0, 0.6],
        },
        {
            "id": "cottage_shelf",
            "sprite": "shelf",
            "x": 9.0,
            "foot_y": 3.4,
            "w": 1.75,
            "h": 2.25,
            "coll": [8.1, 2.0, 9.9, 3.3],
            "shadow": [1.7, 0.5],
        },
        {
            "id": "cottage_chest",
            "sprite": "chest",
            "x": 12.8,
            "foot_y": 3.5,
            "w": 1.3,
            "h": 1.3,
            "coll": [12.1, 2.4, 13.5, 3.4],
            "shadow": [1.2, 0.45],
        },
        {
            "id": "cottage_table",
            "sprite": "table_rug",
            "x": 8.0,
            "foot_y": 7.0,
            "w": 2.5,
            "h": 2.0,
            "coll": [7.0, 5.6, 9.0, 6.7],
            "lantern": [8.0, 5.7],
            "shadow": [2.2, 0.8],
        },
        {
            "id": "cottage_hearth",
            "sprite": "kitchen_hearth",
            "x": 11.0,
            "foot_y": 3.5,
            "w": 1.85,
            "h": 1.85,
            "coll": [10.2, 2.2, 11.8, 3.4],
            "lantern": [11.0, 2.8],
            "shadow": [1.7, 0.5],
        },
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 温暖农舍",
        "width": w,
        "height": h,
        "spawn": {"x": 8.0, "y": 9.4},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": wall_colls,
    }


def build_qingxi_town_map() -> dict:
    w, h = 30, 22
    under = make_grass_grid(w, h)
    ground = [row[:] for row in under]

    # Town stone avenue & central plaza + river along x=13..15
    for y in range(h):
        for x in range(13, 16):
            ground[y][x] = f"water_{(x + y) % 3}"

    for y in range(9, 13):
        for x in range(0, w - 1):
            if not (13 <= x <= 15):
                ground[y][x] = f"stone_{hash_tile(x, y, 4)}"
    # Shop plaza (x=4..10, y=5..9) & Forge courtyard (x=17..23, y=5..10) & Cave trail (x=22..26, y=3..9)
    for y in range(6, 10):
        for x in range(4, 11):
            ground[y][x] = f"stone_{hash_tile(x, y, 4)}"
    for y in range(6, 11):
        for x in range(17, 25):
            ground[y][x] = f"stone_{hash_tile(x, y, 4)}"
    for y in range(3, 10):
        for x in range(24, 27):
            ground[y][x] = f"dirt_{hash_tile(x, y, 2)}"

    water_colls = []
    for y in range(h):
        if 9 <= y <= 12:
            continue
        water_colls.append([13.0, float(y), 16.0, float(y + 1)])

    entities = [
        # Enterable Qingxi General Store (front door around x=7.0, foot_y=6.9)
        {
            "id": "town_shop",
            "sprite": "shop_building",
            "x": 7.5,
            "foot_y": 7.0,
            "w": 7.0,
            "h": 6.5,
            "coll": [4.2, 4.0, 6.2, 6.8],
            "shadow": [6.5, 2.0],
        },
        {"id": "town_shop_wing_r", "sprite": "", "x": 9.8, "foot_y": 6.8, "w": 0.0, "h": 0.0, "coll": [8.6, 4.0, 10.8, 6.8]},
        {"id": "town_shop_back", "sprite": "", "x": 7.5, "foot_y": 5.8, "w": 0.0, "h": 0.0, "coll": [6.1, 4.0, 8.7, 5.9]},
        # Blacksmith Forge
        {
            "id": "town_forge",
            "sprite": "forge_building",
            "x": 19.8,
            "foot_y": 7.2,
            "w": 6.0,
            "h": 5.5,
            "coll": [17.0, 4.2, 22.6, 7.0],
            "lantern": [18.5, 6.2],
            "shadow": [5.6, 1.8],
        },
        # Enterable Spirit Cave Cliff Entrance (mouth centered at x=25.5, y=4.8)
        {
            "id": "town_cave_entrance",
            "sprite": "cave_entrance",
            "x": 25.5,
            "foot_y": 5.0,
            "w": 6.8,
            "h": 5.8,
            "coll": [22.2, 1.8, 24.4, 4.8],
            "lantern": [25.5, 3.8],
            "shadow": [6.2, 1.6],
        },
        {"id": "town_cave_wing_r", "sprite": "", "x": 27.5, "foot_y": 4.8, "w": 0.0, "h": 0.0, "coll": [26.6, 1.8, 28.8, 4.8]},
        # Horizontal stone town bridge spanning canal
        {
            "id": "town_bridge",
            "sprite": "bridge_stone",
            "x": 14.5,
            "foot_y": 12.1,
            "w": 4.4,
            "h": 2.65,
            "coll": None,
            "is_bridge": True,
        },
        {"id": "town_lantern_1", "sprite": "lantern_post", "x": 11.4, "foot_y": 8.6, "w": 1.35, "h": 2.25, "coll": [11.1, 8.2, 11.7, 8.6], "lantern": [11.4, 7.0], "shadow": [0.9, 0.4]},
        {"id": "town_lantern_2", "sprite": "lantern_post", "x": 17.5, "foot_y": 8.8, "w": 1.35, "h": 2.25, "coll": [17.2, 8.4, 17.8, 8.8], "lantern": [17.5, 7.2], "shadow": [0.9, 0.4]},
        {"id": "town_well", "sprite": "well", "x": 9.5, "foot_y": 14.8, "w": 2.1, "h": 2.45, "coll": [8.6, 13.8, 10.4, 14.8], "shadow": [2.0, 0.85]},
        {"id": "town_peach_1", "sprite": "peach_tree", "x": 3.0, "foot_y": 15.5, "w": 3.8, "h": 4.25, "coll": [2.5, 14.9, 3.5, 15.5], "shadow": [3.0, 1.0]},
        {"id": "town_willow_1", "sprite": "willow", "x": 21.0, "foot_y": 16.5, "w": 4.0, "h": 4.5, "coll": [20.4, 15.8, 21.6, 16.5], "shadow": [3.3, 1.1]},
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 青溪镇",
        "width": w,
        "height": h,
        "spawn": {"x": 3.2, "y": 11.0},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": water_colls,
    }


def build_shop_interior_map() -> dict:
    w, h = 16, 12
    under = [["interior_wall" for _ in range(w)] for _ in range(h)]
    ground = [["interior_wall" for _ in range(w)] for _ in range(h)]
    for y in range(2, h - 1):
        for x in range(1, w - 1):
            ground[y][x] = "wood_floor_0"
    ground[h - 1][7] = "door_mat"
    ground[h - 1][8] = "door_mat"

    wall_colls = [
        [0.0, 0.0, float(w), 2.0],
        [0.0, 0.0, 1.0, float(h)],
        [float(w - 1), 0.0, float(w), float(h)],
        [0.0, float(h - 1), 7.0, float(h)],
        [9.0, float(h - 1), float(w), float(h)],
    ]
    entities = [
        {
            "id": "shop_counter",
            "sprite": "shop_counter",
            "x": 8.0,
            "foot_y": 5.5,
            "w": 3.2,
            "h": 1.85,
            "coll": [6.5, 4.4, 9.5, 5.5],
            "lantern": [8.0, 4.3],
            "shadow": [3.0, 0.8],
        },
        {
            "id": "shop_shelf_l",
            "sprite": "shelf",
            "x": 3.0,
            "foot_y": 3.5,
            "w": 1.75,
            "h": 2.25,
            "coll": [2.1, 2.1, 3.9, 3.4],
            "shadow": [1.7, 0.5],
        },
        {
            "id": "shop_shelf_r",
            "sprite": "shelf",
            "x": 13.0,
            "foot_y": 3.5,
            "w": 1.75,
            "h": 2.25,
            "coll": [12.1, 2.1, 13.9, 3.4],
            "shadow": [1.7, 0.5],
        },
        {
            "id": "shop_table",
            "sprite": "table_rug",
            "x": 12.2,
            "foot_y": 8.5,
            "w": 2.4,
            "h": 1.9,
            "coll": [11.2, 7.2, 13.2, 8.2],
            "shadow": [2.2, 0.8],
        },
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 青溪杂货铺",
        "width": w,
        "height": h,
        "spawn": {"x": 8.0, "y": 9.4},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": wall_colls,
    }


def build_spirit_cave_map() -> dict:
    w, h = 26, 18
    under = [["cave_wall" for _ in range(w)] for _ in range(h)]
    ground = [["cave_wall" for _ in range(w)] for _ in range(h)]
    for y in range(2, h - 1):
        for x in range(1, w - 1):
            if 11 <= x <= 12:
                ground[y][x] = "cave_pit"
            else:
                ground[y][x] = "cave_floor_0"
    ground[h - 1][5] = "door_mat"
    ground[h - 1][6] = "door_mat"

    wall_colls = [
        [0.0, 0.0, float(w), 2.0],
        [0.0, 0.0, 1.0, float(h)],
        [float(w - 1), 0.0, float(w), float(h)],
        [0.0, float(h - 1), 5.0, float(h)],
        [7.0, float(h - 1), float(w), float(h)],
    ]
    entities = [
        {"id": "cave_chest", "sprite": "chest", "x": 20.5, "foot_y": 4.5, "w": 1.3, "h": 1.3, "coll": [19.9, 3.6, 21.1, 4.5], "shadow": [1.2, 0.45]},
        {"id": "cave_lantern_w", "sprite": "lantern_post", "x": 6.0, "foot_y": 4.2, "w": 1.35, "h": 2.25, "coll": [5.7, 3.8, 6.3, 4.2], "lantern": [6.0, 3.0], "shadow": [0.9, 0.4]},
        {"id": "cave_lantern_e", "sprite": "lantern_post", "x": 15.0, "foot_y": 4.2, "w": 1.35, "h": 2.25, "coll": [14.7, 3.8, 15.3, 4.2], "lantern": [15.0, 3.0], "shadow": [0.9, 0.4]},
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 灵石矿洞",
        "width": w,
        "height": h,
        "spawn": {"x": 6.0, "y": 14.5},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": wall_colls,
    }


def build_bamboo_pasture_map() -> dict:
    w, h = 30, 22
    under = make_grass_grid(w, h)
    ground = [row[:] for row in under]

    # Pasture pond (east) & dirt paddock + north path to farm
    for y in range(6, 12):
        for x in range(22, 26):
            ground[y][x] = f"water_{(x + y) % 3}"
    for y in range(2, 15):
        for x in range(13, 16):
            ground[y][x] = f"stone_{hash_tile(x, y, 4)}"
    for y in range(9, 17):
        for x in range(6, 20):
            if not (13 <= x <= 15):
                ground[y][x] = f"dirt_{hash_tile(x, y, 2)}"

    water_colls = [[22.0, 6.0, 26.0, 12.0]]
    entities = [
        {
            "id": "pasture_barn",
            "sprite": "pasture_barn",
            "x": 8.5,
            "foot_y": 7.2,
            "w": 6.4,
            "h": 5.3,
            "coll": [5.6, 3.6, 11.4, 7.0],
            "shadow": [6.0, 1.8],
        },
        {
            "id": "pasture_trough_1",
            "sprite": "hay_trough",
            "x": 8.5,
            "foot_y": 10.2,
            "w": 2.4,
            "h": 1.6,
            "coll": [7.4, 9.3, 9.6, 10.2],
            "shadow": [2.1, 0.6],
        },
        {
            "id": "pasture_cheese_press",
            "sprite": "machine_cheese_press",
            "x": 16.5,
            "foot_y": 8.2,
            "w": 1.6,
            "h": 1.6,
            "coll": [15.9, 7.4, 17.1, 8.2],
            "shadow": [1.3, 0.45],
        },
        {
            "id": "pasture_tea_roaster",
            "sprite": "machine_tea_roaster",
            "x": 18.6,
            "foot_y": 8.2,
            "w": 1.6,
            "h": 1.6,
            "coll": [18.0, 7.4, 19.2, 8.2],
            "lantern": [18.6, 7.6],
            "shadow": [1.3, 0.45],
        },
        {
            "id": "pasture_mayo_maker",
            "sprite": "machine_mayo_maker",
            "x": 20.6,
            "foot_y": 8.2,
            "w": 1.6,
            "h": 1.6,
            "coll": [20.0, 7.4, 21.2, 8.2],
            "shadow": [1.3, 0.45],
        },
        {"id": "pasture_lantern_1", "sprite": "lantern_post", "x": 12.2, "foot_y": 8.6, "w": 1.35, "h": 2.25, "coll": [11.9, 8.2, 12.5, 8.6], "lantern": [12.2, 7.0], "shadow": [0.9, 0.4]},
        {"id": "pasture_bamboo_1", "sprite": "bamboo", "x": 3.2, "foot_y": 6.4, "w": 2.9, "h": 3.85, "coll": [2.5, 5.8, 3.9, 6.4], "shadow": [2.4, 0.85]},
        {"id": "pasture_bamboo_2", "sprite": "bamboo", "x": 27.2, "foot_y": 15.8, "w": 2.9, "h": 3.85, "coll": [26.5, 15.2, 27.9, 15.8], "shadow": [2.4, 0.85]},
        {"id": "pasture_hay_1", "sprite": "haystack", "x": 4.8, "foot_y": 13.6, "w": 2.0, "h": 1.85, "coll": [3.9, 12.6, 5.7, 13.6], "shadow": [1.8, 0.6]},
        {"id": "pasture_fence_w", "sprite": "fence_h", "x": 7.0, "foot_y": 17.6, "w": 2.0, "h": 1.1, "coll": [6.0, 17.0, 8.0, 17.6], "shadow": [1.8, 0.45]},
        {"id": "pasture_fence_e", "sprite": "fence_h", "x": 18.0, "foot_y": 17.6, "w": 2.0, "h": 1.1, "coll": [17.0, 17.0, 19.0, 17.6], "shadow": [1.8, 0.45]},
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 翠竹牧场",
        "width": w,
        "height": h,
        "spawn": {"x": 14.5, "y": 4.0},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": water_colls,
    }


def build_moon_festival_map() -> dict:
    w, h = 28, 20
    under = make_grass_grid(w, h)
    ground = [row[:] for row in under]

    # Moonlit stone festival plaza & north avenue back to Qingxi Town
    for y in range(1, 16):
        for x in range(12, 16):
            ground[y][x] = f"stone_{hash_tile(x, y, 4)}"
    for y in range(6, 15):
        for x in range(5, 23):
            ground[y][x] = f"stone_{hash_tile(x, y, 4)}"

    entities = [
        {
            "id": "fest_arch",
            "sprite": "festival_arch",
            "x": 14.0,
            "foot_y": 5.2,
            "w": 6.4,
            "h": 3.6,
            "coll": None,
            "lantern": [14.0, 3.6],
            "shadow": [5.8, 1.2],
        },
        {
            "id": "fest_fair_table",
            "sprite": "festival_fair_table",
            "x": 14.0,
            "foot_y": 11.4,
            "w": 4.4,
            "h": 3.5,
            "coll": [12.0, 9.2, 16.0, 11.2],
            "lantern": [14.0, 9.8],
            "shadow": [4.2, 1.2],
        },
        {
            "id": "fest_stall_w",
            "sprite": "festival_stall",
            "x": 6.6,
            "foot_y": 9.4,
            "w": 3.4,
            "h": 3.4,
            "coll": [5.1, 7.2, 8.1, 9.3],
            "lantern": [6.6, 7.4],
            "shadow": [3.2, 1.0],
        },
        {
            "id": "fest_stall_e",
            "sprite": "festival_stall",
            "x": 21.4,
            "foot_y": 9.4,
            "w": 3.4,
            "h": 3.4,
            "coll": [19.9, 7.2, 22.9, 9.3],
            "lantern": [21.4, 7.4],
            "shadow": [3.2, 1.0],
        },
        {"id": "fest_lantern_nw", "sprite": "lantern_post", "x": 8.8, "foot_y": 7.0, "w": 1.35, "h": 2.25, "coll": [8.5, 6.6, 9.1, 7.0], "lantern": [8.8, 5.4], "shadow": [0.9, 0.4]},
        {"id": "fest_lantern_ne", "sprite": "lantern_post", "x": 19.2, "foot_y": 7.0, "w": 1.35, "h": 2.25, "coll": [18.9, 6.6, 19.5, 7.0], "lantern": [19.2, 5.4], "shadow": [0.9, 0.4]},
        {"id": "fest_lantern_sw", "sprite": "lantern_post", "x": 8.8, "foot_y": 14.5, "w": 1.35, "h": 2.25, "coll": [8.5, 14.1, 9.1, 14.5], "lantern": [8.8, 12.9], "shadow": [0.9, 0.4]},
        {"id": "fest_lantern_se", "sprite": "lantern_post", "x": 19.2, "foot_y": 14.5, "w": 1.35, "h": 2.25, "coll": [18.9, 14.1, 19.5, 14.5], "lantern": [19.2, 12.9], "shadow": [0.9, 0.4]},
        {"id": "fest_peach_1", "sprite": "peach_tree", "x": 3.4, "foot_y": 6.2, "w": 3.8, "h": 4.25, "coll": [2.8, 5.6, 4.0, 6.2], "shadow": [3.0, 1.0]},
        {"id": "fest_willow_1", "sprite": "willow", "x": 24.8, "foot_y": 15.8, "w": 4.0, "h": 4.5, "coll": [24.2, 15.1, 25.4, 15.8], "shadow": [3.3, 1.1]},
    ]
    return {
        "schema": "windrest-haven.village-map/1",
        "title": "风栖桃源 · 月华灯会",
        "width": w,
        "height": h,
        "spawn": {"x": 14.0, "y": 14.2},
        "under_ground": under,
        "ground": ground,
        "plots": [],
        "entities": entities,
        "water_colliders": [],
    }


def main() -> int:
    farm = build_farm_map()
    cottage = build_cottage_map()
    town = build_qingxi_town_map()
    shop = build_shop_interior_map()
    cave = build_spirit_cave_map()
    pasture = build_bamboo_pasture_map()
    festival = build_moon_festival_map()

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    VILLAGE_OUT.write_text(json.dumps(farm, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    world_bundle = {
        "schema": "windrest-haven.world-maps/1",
        "zones": {
            "farm": farm,
            "cottage": cottage,
            "qingxi_town": town,
            "shop_interior": shop,
            "spirit_cave": cave,
            "bamboo_pasture": pasture,
            "moon_festival": festival,
        },
    }
    WORLD_OUT.write_text(json.dumps(world_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(
        f"Wrote {VILLAGE_OUT.name} + {WORLD_OUT.name} across 7 zones: "
        + ", ".join(f"{k}({v['width']}x{v['height']})" for k, v in world_bundle["zones"].items())
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
