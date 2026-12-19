#!/usr/bin/env python3
"""Deterministic generator for Zero-Rust Pure-Auto WindRest Haven (W2D-26).

Reads `assets/world_maps.json`, `assets/terrain.tileset.json`,
`assets/atlas.manifest.json`, and `assets/pasture_festival.json` and emits:
  - `zones/<zone>.tilemap.json` for all 7 interconnected zones
  - `project.json` (`schema: age.game2d/2`) wiring pure AutoLang scripts,
    adaptive `ui/windrest_hud.json`, livestock, artisan stations, cooking,
    festivals, lighting, and layered BGM with zero project-specific Rust.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

WINDREST_ROOT = Path(__file__).resolve().parents[1]

ZONE_ORDER = [
    "farm",
    "cottage",
    "qingxi_town",
    "shop_interior",
    "spirit_cave",
    "bamboo_pasture",
    "moon_festival",
]

TILE_ALIAS = {
    "dirt_1": "dirt_0",
    "soil_dry_1": "soil_dry_0",
    "soil_wet_1": "soil_wet_0",
    "stone_1": "stone_0",
    "stone_2": "stone_0",
    "stone_3": "stone_0",
    "water_0": "water_f0_b0",
    "water_1": "water_f0_b0",
    "water_2": "water_f0_b0",
}

BIT_N, BIT_NE, BIT_E, BIT_SE, BIT_S, BIT_SW, BIT_W, BIT_NW = (1 << i for i in range(8))


def _is_canonical_blob47(m: int) -> bool:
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


BLOB47_MASKS: list[int] = [m for m in range(256) if _is_canonical_blob47(m)]
BLOB47_MASK_TO_IDX: dict[int, int] = {m: i for i, m in enumerate(BLOB47_MASKS)}

BRIDGE_WALKABLE_CELLS: dict[str, set[tuple[int, int]]] = {
    "farm": {(x, y) for x in (24, 25, 26) for y in (12, 13)},
    "qingxi_town": {(x, y) for x in (13, 14, 15) for y in (10, 11)},
}


def _water_shimmer(x0: float, y0: float, x1: float, y1: float) -> dict:
    return {
        "min": [x0, y0],
        "max": [x1, y1],
        "tint": [0.22, 0.6, 0.84, 0.16],
        "wave_amp": 0.007,
        "wave_freq": 36.0,
        "wave_speed": 2.8,
        "reflect_alpha": 0.2,
        "foam_width": 0.0,
        "caustic_strength": 0.18,
        "deep_tint": [0.06, 0.2, 0.36],
    }


ZONE_WATER_REGIONS: dict[str, list[dict]] = {
    "farm": [
        _water_shimmer(25.12, 0.0, 27.88, 6.0),
        _water_shimmer(24.12, 6.0, 26.88, 11.45),
        _water_shimmer(24.12, 14.10, 26.88, 20.0),
        _water_shimmer(23.12, 20.0, 25.88, 26.0),
    ],
    "qingxi_town": [
        _water_shimmer(13.12, 0.0, 15.88, 9.45),
        _water_shimmer(13.12, 12.10, 15.88, 22.0),
    ],
    "bamboo_pasture": [
        _water_shimmer(22.12, 6.12, 25.88, 11.88),
    ],
    "cottage": [],
    "shop_interior": [],
    "spirit_cave": [],
    "moon_festival": [],
}


def _canonicalize_blob47(m: int) -> int:
    n, e, s, w = bool(m & BIT_N), bool(m & BIT_E), bool(m & BIT_S), bool(m & BIT_W)
    if not (n and e):
        m &= ~BIT_NE
    if not (s and e):
        m &= ~BIT_SE
    if not (s and w):
        m &= ~BIT_SW
    if not (n and w):
        m &= ~BIT_NW
    return m


def _is_water_tile_name(name: str) -> bool:
    return bool(name) and name.startswith("water_")

CROP_SPRITE_BY_KIND = {
    "rice": "crop_rice_3",
    "tea": "crop_tea_3",
    "radish": "crop_radish_3",
    "berry": "crop_berry_3",
}

ZONE_META = {
    "farm": {
        "display_name": "WindRest Farm",
        "ambient": [1.0, 0.99, 0.97],
        "clear_color": [0.16, 0.25, 0.16, 1.0],
        "bgm_layer": "farm",
        "extra_lights": [
            {"position": [8.45, 7.1], "radius": 4.2, "color": [1.0, 0.80, 0.48], "intensity": 1.2},
            {"position": [9.9, 7.1], "radius": 4.2, "color": [1.0, 0.80, 0.48], "intensity": 1.2},
            {"position": [29.8, 7.6], "radius": 4.2, "color": [1.0, 0.80, 0.48], "intensity": 1.2},
        ],
    },
    "cottage": {
        "display_name": "Cottage Interior",
        "ambient": [0.98, 0.92, 0.84],
        "clear_color": [0.18, 0.13, 0.10, 1.0],
        "bgm_layer": "farm",
        "extra_lights": [
            {"position": [8.0, 4.2], "radius": 5.5, "color": [1.0, 0.78, 0.44], "intensity": 1.35},
        ],
    },
    "qingxi_town": {
        "display_name": "QingXi Town",
        "ambient": [1.0, 0.99, 0.97],
        "clear_color": [0.18, 0.24, 0.20, 1.0],
        "bgm_layer": "town",
        "extra_lights": [
            {"position": [7.5, 6.2], "radius": 4.6, "color": [1.0, 0.82, 0.48], "intensity": 1.2},
            {"position": [19.8, 6.4], "radius": 4.6, "color": [1.0, 0.76, 0.42], "intensity": 1.2},
        ],
    },
    "shop_interior": {
        "display_name": "General Store",
        "ambient": [0.98, 0.93, 0.86],
        "clear_color": [0.17, 0.13, 0.10, 1.0],
        "bgm_layer": "town",
        "extra_lights": [
            {"position": [8.0, 5.2], "radius": 5.2, "color": [1.0, 0.84, 0.56], "intensity": 1.25},
        ],
    },
    "spirit_cave": {
        "display_name": "Spirit Crystal Cave",
        "ambient": [0.32, 0.36, 0.52],
        "clear_color": [0.06, 0.08, 0.14, 1.0],
        "bgm_layer": "cave",
        "extra_lights": [
            {"position": [6.5, 7.2], "radius": 4.8, "color": [0.45, 0.88, 1.0], "intensity": 1.35},
            {"position": [14.2, 7.0], "radius": 5.4, "color": [0.95, 0.72, 0.35], "intensity": 1.4},
            {"position": [16.0, 8.2], "radius": 4.2, "color": [0.48, 0.92, 0.96], "intensity": 1.2},
        ],
    },
    "bamboo_pasture": {
        "display_name": "Bamboo Pasture",
        "ambient": [1.0, 0.99, 0.96],
        "clear_color": [0.14, 0.25, 0.16, 1.0],
        "bgm_layer": "pasture",
        "extra_lights": [
            {"position": [8.5, 6.5], "radius": 4.6, "color": [1.0, 0.84, 0.50], "intensity": 1.25},
        ],
    },
    "moon_festival": {
        "display_name": "Moon Festival Plaza",
        "ambient": [0.76, 0.78, 0.94],
        "clear_color": [0.10, 0.11, 0.20, 1.0],
        "bgm_layer": "festival",
        "extra_lights": [
            {"position": [14.0, 4.8], "radius": 5.2, "color": [1.0, 0.78, 0.38], "intensity": 1.4},
            {"position": [6.6, 8.5], "radius": 4.8, "color": [1.0, 0.82, 0.45], "intensity": 1.3},
            {"position": [21.4, 8.5], "radius": 4.8, "color": [1.0, 0.82, 0.45], "intensity": 1.3},
            {"position": [14.0, 10.6], "radius": 5.4, "color": [1.0, 0.86, 0.52], "intensity": 1.45},
        ],
    },
}


def _strip_png(atlas_file: str) -> str:
    return atlas_file[:-4] if atlas_file.endswith(".png") else atlas_file


def _resolve_tile_id(name: str, by_name: dict[str, int]) -> int:
    mapped = TILE_ALIAS.get(name, name)
    if mapped not in by_name:
        raise KeyError(f"Unknown tile {name!r} (mapped {mapped!r}) in terrain.tileset.json")
    return int(by_name[mapped])


def _build_zone_tilemap(zone_id: str, zone: dict, by_name: dict[str, int]) -> dict:
    under_cells = []
    ground_cells = []

    ground_rows = zone.get("ground", [])
    z_w = int(zone.get("width", max((len(r) for r in ground_rows), default=0)))
    z_h = int(zone.get("height", len(ground_rows)))
    water_set = {
        (x, y)
        for y, row in enumerate(ground_rows)
        for x, name in enumerate(row)
        if _is_water_tile_name(name)
    }
    walk_set = BRIDGE_WALKABLE_CELLS.get(zone_id, set())

    def _water_at(x: int, y: int) -> bool:
        if x < 0 or x >= z_w or y < 0 or y >= z_h:
            return True
        return (x, y) in water_set

    for y, row in enumerate(zone.get("under_ground", [])):
        g_row = ground_rows[y] if y < len(ground_rows) else []
        for x, name in enumerate(row):
            if not name:
                continue
            g_name = g_row[x] if x < len(g_row) else ""
            if name in ("interior_wall", "cave_wall") and g_name and g_name not in ("interior_wall", "cave_wall"):
                continue
            under_cells.append({"x": x, "y": y, "tile_id": _resolve_tile_id(name, by_name)})

    for y, row in enumerate(ground_rows):
        for x, name in enumerate(row):
            if not name:
                continue
            if (x, y) in water_set:
                raw = 0
                if _water_at(x, y - 1): raw |= BIT_N
                if _water_at(x + 1, y - 1): raw |= BIT_NE
                if _water_at(x + 1, y): raw |= BIT_E
                if _water_at(x + 1, y + 1): raw |= BIT_SE
                if _water_at(x, y + 1): raw |= BIT_S
                if _water_at(x - 1, y + 1): raw |= BIT_SW
                if _water_at(x - 1, y): raw |= BIT_W
                if _water_at(x - 1, y - 1): raw |= BIT_NW
                b_idx = BLOB47_MASK_TO_IDX[_canonicalize_blob47(raw)]
                prefix = "water_walk" if (x, y) in walk_set else "water_f0"
                ground_cells.append({"x": x, "y": y, "tile_id": _resolve_tile_id(f"{prefix}_b{b_idx}", by_name)})
            else:
                ground_cells.append({"x": x, "y": y, "tile_id": _resolve_tile_id(name, by_name)})

    for plot in zone.get("plots", []):
        tx = int(plot["tx"])
        ty = int(plot["ty"])
        tile_name = "soil_wet_0" if plot.get("watered") else "soil_dry_0"
        ground_cells.append({"x": tx, "y": ty, "tile_id": by_name[tile_name]})

    return {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0, "elev_scale": 1.0},
        "tileset": "assets/terrain.tileset.json",
        "layers": [
            {"name": "under_ground", "pass": "ground", "order": 0, "cells": under_cells},
            {"name": "ground", "pass": "ground", "order": 1, "cells": ground_cells},
        ],
    }


def _lookup_sprite(name: str, std_sprites: dict, pf_sprites: dict) -> tuple[str, list[int]] | None:
    if name in std_sprites:
        sp = std_sprites[name]
        return _strip_png(sp["atlas"]), [int(v) for v in sp["rect"]]
    if name in pf_sprites:
        return "pasture_festival", [int(v) for v in pf_sprites[name]]
    return None


def _build_zone_props(zone_id: str, zone: dict, std_sprites: dict, pf_sprites: dict) -> list[dict]:
    props = []
    for idx, ent in enumerate(zone.get("entities", [])):
        sp_name = ent.get("sprite", "")
        w = float(ent.get("w", 0.0))
        h = float(ent.get("h", 0.0))
        if not sp_name or w <= 0.0 or h <= 0.0:
            continue
        resolved = _lookup_sprite(sp_name, std_sprites, pf_sprites)
        if resolved is None:
            continue
        atlas_id, rect = resolved
        x = float(ent["x"])
        foot_y = float(ent["foot_y"])
        world_y = round(foot_y - h * 0.5, 4)
        # Bridges sort behind the player so the player walks visibly on top of the deck.
        sort_foot_y = round(foot_y - h - 0.05, 4) if ent.get("is_bridge") else foot_y
        can_fade = sp_name in ("farmhouse", "shop_building", "peach_tree", "willow", "bamboo")
        casts_shadow = can_fade or sp_name in ("well", "lantern_post")
        props.append(
            {
                "id": ent.get("id") or f"{zone_id}_prop_{idx}",
                "atlas": atlas_id,
                "rect": rect,
                "world_pos": [x, world_y],
                "size": [w, h],
                "foot_y": sort_foot_y,
                "occlusion_fade": can_fade,
                "cast_sun_shadow": casts_shadow,
            }
        )

    return props


def _build_zone_lights(zone_id: str, zone: dict) -> list[dict]:
    lights = []
    for ent in zone.get("entities", []):
        if ent.get("lantern"):
            lx, ly = float(ent["lantern"][0]), float(ent["lantern"][1])
            lights.append(
                {
                    "position": [lx, ly],
                    "radius": 4.6,
                    "color": [1.0, 0.82, 0.45],
                    "intensity": 1.3,
                    "height": 0.45,
                    "shadow_enabled": True,
                    "shadow_filter": "pcf5",
                    "shadow_smooth": 0.22,
                }
            )
    for raw in ZONE_META[zone_id]["extra_lights"]:
        lights.append(
            {
                "position": raw["position"],
                "radius": raw["radius"],
                "color": raw["color"],
                "intensity": raw["intensity"],
                "height": 0.45,
                "shadow_enabled": True,
                "shadow_filter": "pcf5",
                "shadow_smooth": 0.22,
            }
        )
    return lights


def generate(root: Path, check_only: bool = False) -> None:
    wm = json.loads((root / "assets" / "world_maps.json").read_text(encoding="utf-8"))
    ts = json.loads((root / "assets" / "terrain.tileset.json").read_text(encoding="utf-8"))
    man = json.loads((root / "assets" / "atlas.manifest.json").read_text(encoding="utf-8"))
    pf = json.loads((root / "assets" / "pasture_festival.json").read_text(encoding="utf-8"))

    by_name = {t["name"]: int(t["id"]) for t in ts["tiles"]}
    std_sprites = man["sprites"]
    pf_sprites = pf["sprites"]

    zones_dir = root / "zones"
    if not check_only:
        zones_dir.mkdir(parents=True, exist_ok=True)

    WARPS_BY_ZONE = {
        "farm": [
            {
                "id": "warp_farm_to_cottage",
                "from_map": "farm",
                "min": [9.0, 9.1],
                "max": [10.6, 9.8],
                "to_map": "cottage",
                "target_pos": [8.0, 9.2],
            },
            {
                "id": "warp_farm_to_town",
                "from_map": "farm",
                "min": [34.4, 12.0],
                "max": [35.8, 15.0],
                "to_map": "qingxi_town",
                "target_pos": [3.2, 11.0],
            },
        ],
        "cottage": [
            {
                "id": "warp_cottage_to_farm",
                "from_map": "cottage",
                "min": [7.0, 10.3],
                "max": [9.0, 11.5],
                "to_map": "farm",
                "target_pos": [9.8, 10.6],
            },
        ],
        "qingxi_town": [
            {
                "id": "warp_town_to_farm",
                "from_map": "qingxi_town",
                "min": [0.2, 10.0],
                "max": [1.5, 12.5],
                "to_map": "farm",
                "target_pos": [33.2, 13.5],
            },
            {
                "id": "warp_town_to_shop",
                "from_map": "qingxi_town",
                "min": [6.8, 7.1],
                "max": [8.2, 7.8],
                "to_map": "shop_interior",
                "target_pos": [8.0, 9.2],
            },
            {
                "id": "warp_town_to_cave",
                "from_map": "qingxi_town",
                "min": [24.8, 5.1],
                "max": [26.2, 5.8],
                "to_map": "spirit_cave",
                "target_pos": [6.0, 14.5],
            },
        ],
        "shop_interior": [
            {
                "id": "warp_shop_to_town",
                "from_map": "shop_interior",
                "min": [7.0, 10.3],
                "max": [9.0, 11.5],
                "to_map": "qingxi_town",
                "target_pos": [7.5, 8.6],
            },
        ],
        "spirit_cave": [
            {
                "id": "warp_cave_to_town",
                "from_map": "spirit_cave",
                "min": [5.0, 15.8],
                "max": [7.0, 17.2],
                "to_map": "qingxi_town",
                "target_pos": [25.5, 6.6],
            },
        ],
    }

    zones_doc = {}
    for zid in ZONE_ORDER:
        zdata = wm["zones"][zid]
        w = float(zdata["width"])
        h = float(zdata["height"])
        spawn = [float(zdata["spawn"]["x"]), float(zdata["spawn"]["y"])]
        meta = ZONE_META[zid]

        tilemap_doc = _build_zone_tilemap(zid, zdata, by_name)
        tm_path = zones_dir / f"{zid}.tilemap.json"
        tm_text = json.dumps(tilemap_doc, indent=2) + "\n"
        if check_only:
            assert tm_path.is_file() and tm_path.read_text(encoding="utf-8") == tm_text, (
                f"stale tilemap {tm_path}; run tools/sync_auto_zones.py"
            )
        else:
            tm_path.write_text(tm_text, encoding="utf-8")

        zones_doc[zid] = {
            "tilemap": f"zones/{zid}.tilemap.json",
            "display_name": meta["display_name"],
            "spawn": spawn,
            "props": _build_zone_props(zid, zdata, std_sprites, pf_sprites),
            "lights": _build_zone_lights(zid, zdata),
            "warps": WARPS_BY_ZONE.get(zid, []),
            "ambient": meta["ambient"],
            "clear_color": meta["clear_color"],
            "bgm_layer": meta["bgm_layer"],
            "indoor": zid in ("cottage", "shop_interior", "spirit_cave"),
            "water_regions": ZONE_WATER_REGIONS.get(zid, []),
            "camera_bounds": [0.0, 0.0, w, h],
            "camera_zoom": 1.0,
        }

    farm_z = wm["zones"]["farm"]
    project_doc = {
        "schema": "age.game2d/2",
        "title": "WindRest Haven (Pure AutoLang)",
        "tilemap": "zones/farm.tilemap.json",
        "initial_map": "farm",
        "viewport": [1280, 720],
        "base_viewport": [1280, 720],
        "stretch_mode": "canvas_items",
        "stretch_aspect": "keep",
        "camera": {
            "left": 0.0,
            "top": 0.0,
            "width": 20.0,
            "height": 11.25,
            "clear_color": ZONE_META["farm"]["clear_color"],
        },
        "camera_fx": {
            "deadzone": [1.5, 1.0],
            "smooth_speed": 9.0,
            "bounds": [0.0, 0.0, float(farm_z["width"]), float(farm_z["height"])],
            "pixels_per_unit": 64.0,
            "integer_zoom": False,
            "zoom": 1.0,
            "max_shake_offset": 0.25,
        },
        "lighting": {
            "enabled": True,
            "ambient": ZONE_META["farm"]["ambient"],
            "lights": zones_doc["farm"]["lights"],
        },
        "player": {
            "atlas": "actors",
            "rect": [0, 0, 104, 120],
            "spawn": [float(farm_z["spawn"]["x"]), float(farm_z["spawn"]["y"])],
            "size": [1.5, 1.75],
            "radius": 0.34,
            "speed": 5.2,
            "jump_impulse": 9.0,
            "shadow_atlas": "terrain",
            "shadow_rect": [0, 0, 64, 64],
        },
        "anim_clips": {
            "idle": {"fps": 2.0, "looping": True, "frames": [[0, 0, 104, 120]]},
            "idle:south": {"fps": 2.0, "looping": True, "frames": [[0, 0, 104, 120]]},
            "idle:north": {"fps": 2.0, "looping": True, "frames": [[336, 0, 104, 120]]},
            "idle:east": {"fps": 2.0, "looping": True, "frames": [[672, 0, 104, 120]]},
            "walk": {
                "fps": 7.0,
                "looping": True,
                "frames": [[0, 0, 104, 120], [112, 0, 104, 120], [224, 0, 104, 120]],
            },
            "walk:south": {
                "fps": 7.0,
                "looping": True,
                "frames": [[0, 0, 104, 120], [112, 0, 104, 120], [224, 0, 104, 120]],
            },
            "walk:north": {
                "fps": 7.0,
                "looping": True,
                "frames": [[336, 0, 104, 120], [448, 0, 104, 120], [560, 0, 104, 120]],
            },
            "walk:east": {
                "fps": 7.0,
                "looping": True,
                "frames": [[672, 0, 104, 120], [784, 0, 104, 120], [896, 0, 104, 120]],
            },
            "action_hoe": {"fps": 6.0, "looping": False, "frames": [[112, 128, 104, 120], [224, 128, 104, 120]]},
            "action_plant": {"fps": 6.0, "looping": False, "frames": [[112, 128, 104, 120], [224, 128, 104, 120]]},
            "action_water": {"fps": 6.0, "looping": False, "frames": [[336, 128, 104, 120], [448, 128, 104, 120]]},
            "action_harvest": {"fps": 6.0, "looping": False, "frames": [[560, 128, 104, 120], [672, 128, 104, 120]]},
        },
        "save_dir": "saves",
        "sun_shadow_dir": [0.45, 0.25],
        "player_stats": {
            "max_hp": 120,
            "attack": 14,
            "defense": 5,
            "crit_rate": 0.35,
            "crit_mult": 1.65,
            "armor_pen": 0.20,
            "poise_max": 50.0,
            "element_res": 0.0,
        },
        "combat_moves": {
            "cave_slash_1": {
                "id": "cave_slash_1",
                "duration_sec": 0.28,
                "active_window": [0.0, 0.20],
                "cancel_window": [0.10, 0.28],
                "next_combos": {"cave_slash_1": "cave_slash_2"},
                "lunge_vel": [0.35, 0.0],
                "arc_color": [0.45, 0.92, 1.0, 0.90],
                "hitboxes": [
                    {
                        "id": "hb_cave_1",
                        "kind": "hitbox",
                        "offset": [0.85, 0.0],
                        "size": [2.2, 1.8],
                        "start_frame": 0,
                        "end_frame": 8,
                        "damage": 12,
                        "knockback": 0.15,
                        "hitstop_sec": 0.05,
                        "posture_damage": 20.0,
                    }
                ],
            },
            "cave_slash_2": {
                "id": "cave_slash_2",
                "duration_sec": 0.32,
                "active_window": [0.0, 0.22],
                "cancel_window": [0.14, 0.32],
                "lunge_vel": [0.45, 0.0],
                "arc_color": [1.0, 0.56, 0.28, 0.92],
                "hitboxes": [
                    {
                        "id": "hb_cave_2",
                        "kind": "hitbox",
                        "offset": [0.95, 0.0],
                        "size": [2.5, 2.0],
                        "start_frame": 0,
                        "end_frame": 8,
                        "damage": 24,
                        "knockback": 0.22,
                        "hitstop_sec": 0.07,
                        "posture_damage": 30.0,
                    }
                ],
            },
        },
        "dialogue_graphs": {
            "elder_star_chronicle": {
                "id": "elder_star_chronicle",
                "entry_node": "n0",
                "nodes": {
                    "n0": {
                        "id": "n0",
                        "speaker": "Elder Li",
                        "emotion": "thinking",
                        "text": "Mist gathers inside Spirit Cave. Will you seek the WindRest Guardian Seal?",
                        "voice_clip": "sfx_talk_open",
                        "choices": [
                            {
                                "label": "Follow Spirit Trail",
                                "next_node": "n1",
                                "effects": [
                                    {"kind": "set_flag", "key": "relic_route", "value": "guardian"},
                                    {"kind": "start_quest", "quest_id": "q_windrest_relic_dag"},
                                    {"kind": "add_gold", "delta": 40},
                                ],
                            },
                            {"label": "Rest at Town", "next_node": None, "effects": []},
                        ],
                        "pos_hint": [11.5, 10.2],
                    },
                    "n1": {
                        "id": "n1",
                        "speaker": "Elder Li",
                        "emotion": "happy",
                        "text": "May the WindRest Guardian blade guide your steps into the cavern!",
                        "voice_clip": "sfx_talk_open",
                        "pos_hint": [14.0, 10.2],
                    },
                },
            }
        },
        "quest_dags": [
            {
                "id": "q_windrest_relic_dag",
                "title": "WindRest Guardian Seal",
                "entry_stage": "s_town",
                "stages": {
                    "s_town": {
                        "id": "s_town",
                        "title": "Consult Elder Li",
                        "objectives": [
                            {
                                "id": "talk_elder",
                                "label": "Hear Elder Li's Counsel",
                                "target_count": 1,
                                "waypoint_pos": [11.5, 10.2],
                            }
                        ],
                        "next_stage": "s_cave",
                        "waypoint_zone": "qingxi_town",
                        "waypoint_pos": [11.5, 10.2],
                    },
                    "s_cave": {
                        "id": "s_cave",
                        "title": "Purify Spirit Cave",
                        "objectives": [
                            {
                                "id": "purify_cave",
                                "label": "Break the Cave Seal",
                                "target_count": 1,
                                "waypoint_pos": [8.0, 13.8],
                            }
                        ],
                        "next_stage": "s_reward",
                        "branches": [
                            {
                                "flag_key": "relic_route",
                                "flag_value": "guardian",
                                "target_stage": "s_guardian_finale",
                            }
                        ],
                        "waypoint_zone": "spirit_cave",
                        "waypoint_pos": [8.0, 13.8],
                    },
                    "s_reward": {
                        "id": "s_reward",
                        "title": "Cavern Calmed",
                        "is_terminal": True,
                        "reward_gold": 120,
                    },
                    "s_guardian_finale": {
                        "id": "s_guardian_finale",
                        "title": "Guardian Seal Restored",
                        "is_terminal": True,
                        "reward_gold": 220,
                    },
                },
            }
        ],
        "skills": [
            {
                "id": "wind_crescent",
                "name": "Wind Crescent",
                "cooldown_sec": 0.6,
                "mana_cost": 18.0,
                "duration_sec": 0.42,
                "events": [
                    {
                        "at_sec": 0.02,
                        "kind": {
                            "kind": "spawn_slash_arc",
                            "radius": 2.6,
                            "start_deg": -70.0,
                            "end_deg": 70.0,
                            "color": [0.42, 0.96, 0.88, 0.92],
                            "damage": 26,
                        },
                    },
                    {
                        "at_sec": 0.05,
                        "kind": {
                            "kind": "aoe_burst",
                            "radius": 3.4,
                            "damage": 30,
                            "posture_damage": 24.0,
                            "color": [0.45, 0.92, 1.0, 0.90],
                        },
                    },
                    {"at_sec": 0.05, "kind": {"kind": "hitstop", "sec": 0.05}},
                ],
            }
        ],
        "equipment_catalog": [
            {
                "id": "bamboo_hat",
                "name": "Woven Bamboo Hat",
                "slot": "head",
                "rarity": "uncommon",
                "set_id": "windrest_guardian",
                "base_stats": {"defense": 4, "max_hp": 25},
                "paper_doll_tint": [0.55, 0.95, 0.72, 1.0],
            },
            {
                "id": "spirit_blade",
                "name": "Spirit Jade Blade",
                "slot": "weapon",
                "rarity": "rare",
                "set_id": "windrest_guardian",
                "base_stats": {"attack": 14, "crit_rate": 0.12},
            },
            {
                "id": "jade_tunic",
                "name": "Moss Jade Tunic",
                "slot": "chest",
                "rarity": "rare",
                "set_id": "windrest_guardian",
                "base_stats": {"defense": 6},
            },
        ],
        "equipment_sets": [
            {
                "set_id": "windrest_guardian",
                "name": "WindRest Guardian",
                "required_pieces": 2,
                "bonus_stats": {"attack": 10, "defense": 6},
                "bonus_tag": "WindRest Guardian 2pc (+10 ATK/+6 DEF)",
            }
        ],
        "loot_tables": [
            {
                "id": "cave_boss_loot",
                "pity_threshold": 3,
                "pity_min_rarity": "rare",
                "entries": [
                    {"item_id": "copper_ore", "weight": 100000, "rarity": "common", "affix_rolls": 0},
                    {"item_id": "spirit_crystal", "weight": 1, "rarity": "epic", "affix_rolls": 1},
                ],
            }
        ],
        "affix_pool": [
            {"id": "of_breeze", "label": "of Breeze", "attack_bonus": 4, "crit_rate_bonus": 0.05}
        ],
        "balance_curves": {
            "crop_yield_curve": {
                "id": "crop_yield_curve",
                "name": "Season Crop Yield Multiplier",
                "x_min": 1.0,
                "x_max": 30.0,
                "formula": {"kind": "linear", "base": 1.0, "slope": 0.02},
                "monotonic_non_decreasing": True,
            },
            "cave_scaling_curve": {
                "id": "cave_scaling_curve",
                "name": "Spirit Cave Depth Scaling",
                "x_min": 1.0,
                "x_max": 10.0,
                "formula": {"kind": "power", "base": 1.0, "coeff": 0.25, "exponent": 1.3},
                "monotonic_non_decreasing": True,
            },
        },
        "combat_sim_presets": {
            "spirit_cave_1k": {
                "id": "spirit_cave_1k",
                "player": {
                    "name": "WindRest Guardian",
                    "stats": {
                        "max_hp": 160,
                        "attack": 19,
                        "defense": 6,
                        "crit_rate": 0.28,
                        "crit_mult": 1.75,
                        "armor_pen": 0.20,
                        "poise_max": 55.0,
                        "element_res": 0.0,
                    },
                    "base_damage": 14,
                    "attack_interval_sec": 0.85,
                    "posture_damage": 18.0,
                },
                "enemy": {
                    "name": "Spirit Cave Warden",
                    "stats": {
                        "max_hp": 215,
                        "attack": 17,
                        "defense": 5,
                        "crit_rate": 0.20,
                        "crit_mult": 1.70,
                        "armor_pen": 0.15,
                        "poise_max": 60.0,
                        "element_res": 0.0,
                    },
                    "base_damage": 15,
                    "attack_interval_sec": 0.92,
                    "posture_damage": 16.0,
                },
                "trials": 1000,
                "seed": 131,
                "max_duration_sec": 60.0,
                "target_win_rate_range": [0.45, 0.96],
                "target_ttk_range": [3.0, 22.0],
            }
        },
        "economy_sim_presets": {
            "windrest_30d_economy": {
                "id": "windrest_30d_economy",
                "days": 30,
                "starting_gold": 500.0,
                "flows": [
                    {
                        "id": "farm_ship",
                        "label": "Shipping Bin & Ranch Sales",
                        "is_inflow": True,
                        "daily_base": 160.0,
                        "daily_linear_growth": 4.0,
                        "curve_id": "crop_yield_curve",
                    },
                    {
                        "id": "town_upkeep",
                        "label": "Seeds, Tools & Craft Sinks",
                        "is_inflow": False,
                        "daily_base": 170.0,
                        "daily_linear_growth": 4.5,
                    },
                ],
                "inflation_peak_multiplier": 10.0,
                "deflation_floor_gold": 10.0,
                "min_sink_ratio": 0.45,
            }
        },
        "sfx_pools": {
            "harvest_pool": {
                "variants": ["sfx_harvest", "sfx_plant", "sfx_gift"],
                "pitch_jitter": 0.12,
                "volume_jitter": 0.08,
            }
        },
        "surface_audio": {
            "grass": "sfx_plant",
            "water": "sfx_water",
        },
        "postfx": {
            "enabled": True,
            "bloom_enabled": True,
            "bloom_threshold": 0.72,
            "bloom_intensity": 0.35,
            "vignette_strength": 0.14,
            "lut_preset": "warm_golden",
            "fog_density": 0.08,
            "fog_height_falloff": 0.28,
            "water_regions": [],
        },
        "sound_assets": {
            "bgm_village": "assets/audio/bgm_village.wav",
            "sfx_harvest": "assets/audio/sfx_harvest.wav",
            "sfx_plant": "assets/audio/sfx_plant.wav",
            "sfx_water": "assets/audio/sfx_water.wav",
            "sfx_ui_move": "assets/audio/sfx_ui_move.wav",
            "sfx_dusk": "assets/audio/sfx_dusk.wav",
            "sfx_gift": "assets/audio/sfx_gift.wav",
            "sfx_talk_open": "assets/audio/sfx_talk_open.wav",
            "sfx_fish_cast": "assets/audio/sfx_fish_cast.wav",
            "sfx_fish_catch": "assets/audio/sfx_fish_catch.wav",
        },
        "item_icons": {
            "tool_hoe": {"atlas": "ui", "rect": [0, 936, 64, 64]},
            "tool_watering_can": {"atlas": "ui", "rect": [64, 936, 64, 64]},
            "tool_pickaxe": {"atlas": "ui", "rect": [128, 936, 64, 64]},
            "rice_seed": {"atlas": "ui", "rect": [192, 936, 64, 64]},
            "tea_seed": {"atlas": "ui", "rect": [256, 936, 64, 64]},
            "radish_seed": {"atlas": "ui", "rect": [320, 936, 64, 64]},
            "berry_seed": {"atlas": "ui", "rect": [384, 936, 64, 64]},
            "fresh_rice": {"atlas": "ui", "rect": [448, 936, 64, 64]},
            "tea_leaf": {"atlas": "ui", "rect": [512, 936, 64, 64]},
            "jade_radish": {"atlas": "ui", "rect": [576, 936, 64, 64]},
            "peach_berry": {"atlas": "ui", "rect": [640, 936, 64, 64]},
            "golden_pumpkin": {"atlas": "ui", "rect": [640, 936, 64, 64]},
            "bamboo_tea_cake": {"atlas": "ui", "rect": [704, 936, 64, 64]},
            "spirit_crystal": {"atlas": "ui", "rect": [768, 936, 64, 64]},
            "earth_crystal": {"atlas": "ui", "rect": [768, 936, 64, 64]},
            "fresh_egg": {"atlas": "ui", "rect": [960, 936, 64, 64]},
            "fresh_milk": {"atlas": "ui", "rect": [960, 936, 64, 64]},
            "duck_feather": {"atlas": "ui", "rect": [896, 936, 64, 64]},
            "artisan_cheese": {"atlas": "pasture_festival", "rect": [384, 0, 64, 64]},
            "osmanthus_tea": {"atlas": "ui", "rect": [512, 936, 64, 64]},
            "river_carp": {"atlas": "ui", "rect": [832, 936, 64, 64]},
            "river_crucian": {"atlas": "ui", "rect": [832, 936, 64, 64]},
        },
        "crop_defs": [
            {
                "id": "rice",
                "seed_item": "rice_seed",
                "harvest_item": "fresh_rice",
                "days_per_stage": 1,
                "atlas": "props",
                "stages": [[366, 348, 80, 80], [456, 348, 88, 96], [554, 348, 96, 104]],
                "sell_gold": 45,
            },
            {
                "id": "tea",
                "seed_item": "tea_seed",
                "harvest_item": "tea_leaf",
                "days_per_stage": 1,
                "atlas": "props",
                "stages": [[660, 348, 80, 80], [750, 348, 88, 96], [848, 348, 96, 104]],
                "sell_gold": 55,
            },
            {
                "id": "radish",
                "seed_item": "radish_seed",
                "harvest_item": "jade_radish",
                "days_per_stage": 1,
                "atlas": "props",
                "stages": [[0, 518, 80, 80], [90, 518, 88, 96], [188, 518, 96, 104]],
                "sell_gold": 85,
            },
            {
                "id": "berry",
                "seed_item": "berry_seed",
                "harvest_item": "peach_berry",
                "days_per_stage": 1,
                "atlas": "props",
                "stages": [[294, 518, 80, 80], [384, 518, 96, 104], [490, 518, 96, 104]],
                "sell_gold": 110,
            },
        ],
        "initial_plots": [
            {
                "zone": "farm",
                "tx": int(pl["tx"]),
                "ty": int(pl["ty"]),
                "crop_id": pl["crop_kind"] if int(pl.get("stage", 0)) > 0 else None,
                "stage": int(pl.get("stage", 0)),
                "watered": bool(pl.get("watered", False)),
            }
            for pl in farm_z.get("plots", [])
        ],
        "extra_atlases": {
            "terrain": "assets/terrain.png",
            "structures": "assets/structures.png",
            "props": "assets/props.png",
            "pasture_festival": "assets/pasture_festival.png",
            "actors": "assets/actors.png",
            "ui": "assets/ui.png",
        },
        "zones": zones_doc,
        "chunk_stream": {
            "chunk_edge_tiles": 16,
            "load_radius_chunks": 2,
            "evict_radius_chunks": 4,
            "max_loads_per_frame": 6,
        },
        "layered_bgm": [
            {"name": "farm", "sound_key": "bgm_village", "initial_weight": 1.0},
            {"name": "pasture", "sound_key": "bgm_village", "initial_weight": 0.0},
            {"name": "festival", "sound_key": "bgm_village", "initial_weight": 0.0},
            {"name": "cave", "sound_key": "bgm_village", "initial_weight": 0.0},
            {"name": "town", "sound_key": "bgm_village", "initial_weight": 0.0},
        ],
        "initial_gold": 250,
        "initial_stamina": 100.0,
        "initial_season": "autumn",
        "initial_day": 15,
        "items": [
            {"id": "tool_hoe", "name": "Iron Hoe", "max_stack": 1, "sell_price": 0, "edible": False, "tool_kind": "hoe"},
            {"id": "tool_watering_can", "name": "Copper Watering Can", "max_stack": 1, "sell_price": 0, "edible": False, "tool_kind": "watering_can"},
            {"id": "tool_pickaxe", "name": "Spirit Pickaxe", "max_stack": 1, "sell_price": 0, "edible": False, "tool_kind": "pickaxe"},
            {"id": "rice_seed", "name": "Rice Seed", "max_stack": 99, "sell_price": 15, "edible": False, "tool_kind": None},
            {"id": "tea_seed", "name": "Tea Seed", "max_stack": 99, "sell_price": 20, "edible": False, "tool_kind": None},
            {"id": "radish_seed", "name": "Jade Radish Seed", "max_stack": 99, "sell_price": 30, "edible": False, "tool_kind": None},
            {"id": "berry_seed", "name": "Peach Berry Seed", "max_stack": 99, "sell_price": 40, "edible": False, "tool_kind": None},
            {"id": "fresh_rice", "name": "Fresh Rice", "max_stack": 99, "sell_price": 45, "edible": False, "tool_kind": None},
            {"id": "tea_leaf", "name": "Tea Leaf", "max_stack": 99, "sell_price": 55, "edible": False, "tool_kind": None},
            {"id": "jade_radish", "name": "Jade Radish", "max_stack": 99, "sell_price": 85, "edible": True, "tool_kind": None},
            {"id": "peach_berry", "name": "Peach Berry", "max_stack": 99, "sell_price": 110, "edible": True, "tool_kind": None},
            {"id": "golden_pumpkin", "name": "Golden Pumpkin", "max_stack": 99, "sell_price": 210, "edible": False, "tool_kind": None},
            {"id": "fresh_egg", "name": "Fresh Egg", "max_stack": 99, "sell_price": 65, "edible": True, "tool_kind": None},
            {"id": "fresh_milk", "name": "Fresh Milk", "max_stack": 99, "sell_price": 120, "edible": True, "tool_kind": None},
            {"id": "duck_feather", "name": "Jade Feather", "max_stack": 99, "sell_price": 140, "edible": False, "tool_kind": None},
            {"id": "artisan_cheese", "name": "Artisan Cheese", "max_stack": 99, "sell_price": 240, "edible": True, "tool_kind": None},
            {"id": "osmanthus_tea", "name": "Osmanthus Tea", "max_stack": 99, "sell_price": 215, "edible": True, "tool_kind": None},
            {"id": "bamboo_tea_cake", "name": "Bamboo Tea Cake", "max_stack": 99, "sell_price": 230, "edible": True, "tool_kind": None},
            {"id": "river_carp", "name": "River Carp", "max_stack": 99, "sell_price": 185, "edible": False, "tool_kind": None},
            {"id": "river_crucian", "name": "River Crucian", "max_stack": 99, "sell_price": 95, "edible": False, "tool_kind": None},
            {"id": "spirit_crystal", "name": "Spirit Crystal", "max_stack": 99, "sell_price": 260, "edible": False, "tool_kind": None},
            {"id": "earth_crystal", "name": "Earth Crystal", "max_stack": 99, "sell_price": 125, "edible": False, "tool_kind": None},
        ],
        "item_categories": {
            "fresh_rice": "crop",
            "tea_leaf": "crop",
            "jade_radish": "crop",
            "peach_berry": "crop",
            "golden_pumpkin": "crop",
            "fresh_egg": "animal_product",
            "fresh_milk": "animal_product",
            "duck_feather": "animal_product",
            "artisan_cheese": "artisan",
            "osmanthus_tea": "artisan",
            "bamboo_tea_cake": "cooking",
            "river_carp": "fish",
            "river_crucian": "fish",
            "spirit_crystal": "mineral",
            "earth_crystal": "mineral",
        },
        "initial_inventory": [
            {"item_id": "tool_hoe", "count": 1, "quality": "normal"},
            {"item_id": "tool_watering_can", "count": 1, "quality": "normal"},
            {"item_id": "tool_pickaxe", "count": 1, "quality": "normal"},
            {"item_id": "rice_seed", "count": 6, "quality": "normal"},
            {"item_id": "tea_seed", "count": 4, "quality": "normal"},
            {"item_id": "radish_seed", "count": 4, "quality": "normal"},
            {"item_id": "berry_seed", "count": 3, "quality": "normal"},
            {"item_id": "fresh_rice", "count": 4, "quality": "gold"},
            {"item_id": "tea_leaf", "count": 4, "quality": "gold"},
            {"item_id": "golden_pumpkin", "count": 2, "quality": "gold"},
            {"item_id": "river_carp", "count": 2, "quality": "gold"},
            {"item_id": "spirit_crystal", "count": 2, "quality": "iridium"},
        ],
        "animal_defs": [
            {
                "id": "hen_white",
                "name": "Silkie Hen",
                "species": "hen",
                "produce_item": "fresh_egg",
                "deluxe_produce_item": "fresh_egg",
                "produce_interval_days": 1,
                "buy_price": 300,
            },
            {
                "id": "duck_jade",
                "name": "Jade Duck",
                "species": "duck",
                "produce_item": "duck_feather",
                "deluxe_produce_item": "duck_feather",
                "produce_interval_days": 1,
                "buy_price": 450,
            },
            {
                "id": "cow_milk",
                "name": "Meadow Cow",
                "species": "cow",
                "produce_item": "fresh_milk",
                "deluxe_produce_item": "fresh_milk",
                "produce_interval_days": 1,
                "buy_price": 650,
            },
        ],
        "livestock": [
            {"id": "hen_1", "def_id": "hen_white", "name": "Clover", "zone": "bamboo_pasture", "pos": [11.2, 8.6]},
            {"id": "duck_1", "def_id": "duck_jade", "name": "Pebble", "zone": "bamboo_pasture", "pos": [13.4, 9.2]},
            {"id": "cow_1", "def_id": "cow_milk", "name": "Breeze", "zone": "bamboo_pasture", "pos": [11.8, 11.4]},
        ],
        "artisan_stations": [
            {
                "id": "cheese_press",
                "label": "Cheese Press",
                "zone": "bamboo_pasture",
                "pos": [16.5, 8.2],
                "input_item": "fresh_milk",
                "output_item": "artisan_cheese",
                "process_hours": 4.0,
            },
            {
                "id": "tea_roaster",
                "label": "Tea Roaster",
                "zone": "bamboo_pasture",
                "pos": [18.6, 8.2],
                "input_item": "tea_leaf",
                "output_item": "osmanthus_tea",
                "process_hours": 3.0,
            },
        ],
        "cooking_recipes": [
            {
                "id": "bamboo_tea_cake",
                "name": "Bamboo Tea Cake",
                "ingredients": [
                    {"item_id": "fresh_rice", "count": 1},
                    {"item_id": "tea_leaf", "count": 1},
                ],
                "output_item": "bamboo_tea_cake",
                "stamina_restore": 30,
                "hp_restore": 15,
                "buff": ["speed_boost", 0.30, 120.0],
            }
        ],
        "festivals": [
            {
                "id": "moon_festival",
                "name": "Moon Harvest Fair",
                "season": "autumn",
                "day": 16,
                "zone": "moon_festival",
                "description": "Autumn Lantern & 9-Slot Grange Fair",
                "grand_prize_gold": 1000,
            }
        ],
        "npcs": [
            {
                "id": "elder_li",
                "name": "Elder Li",
                "atlas": "actors",
                "rect": [0, 128, 104, 120],
                "size": [1.5, 1.75],
                "map_id": "qingxi_town",
                "pos": [11.5, 10.2],
                "speed": 2.2,
                "schedule": [
                    {"start_minute": 360, "map_id": "qingxi_town", "target_cell": [8, 11]},
                    {"start_minute": 540, "map_id": "qingxi_town", "target_cell": [11, 13]},
                    {"start_minute": 1020, "map_id": "qingxi_town", "target_cell": [10, 10]},
                ],
            },
            {
                "id": "blacksmith_shi",
                "name": "Master Shi",
                "atlas": "actors",
                "rect": [336, 256, 104, 120],
                "size": [1.5, 1.75],
                "map_id": "qingxi_town",
                "pos": [19.5, 9.8],
                "speed": 2.0,
                "schedule": [
                    {"start_minute": 360, "map_id": "qingxi_town", "target_cell": [16, 10]},
                    {"start_minute": 720, "map_id": "qingxi_town", "target_cell": [20, 12]},
                ],
            },
            {
                "id": "herbalist_liu",
                "name": "Herbalist Liu",
                "atlas": "actors",
                "rect": [448, 256, 104, 120],
                "size": [1.5, 1.75],
                "map_id": "qingxi_town",
                "pos": [22.5, 12.6],
                "speed": 2.1,
                "schedule": [
                    {"start_minute": 360, "map_id": "qingxi_town", "target_cell": [18, 13]},
                    {"start_minute": 600, "map_id": "qingxi_town", "target_cell": [21, 10]},
                ],
            },
            {
                "id": "merchant_su",
                "name": "Merchant Su",
                "atlas": "actors",
                "rect": [224, 256, 104, 120],
                "size": [1.5, 1.75],
                "map_id": "shop_interior",
                "pos": [8.0, 4.2],
                "speed": 1.8,
                "schedule": [
                    {"start_minute": 360, "map_id": "shop_interior", "target_cell": [8, 4]},
                    {"start_minute": 1080, "map_id": "shop_interior", "target_cell": [7, 6]},
                ],
            },
        ],
        "npc_friendships": [
            {
                "npc_id": "elder_li",
                "display_name": "Elder Li",
                "loved": ["tea_leaf", "osmanthus_tea", "golden_pumpkin"],
                "liked": ["fresh_rice", "peach_berry"],
                "portrait_atlas": "actors",
                "portrait_rect": [0, 256, 104, 120],
            },
            {
                "npc_id": "merchant_su",
                "display_name": "Merchant Su",
                "loved": ["bamboo_tea_cake", "peach_berry"],
                "liked": ["fresh_rice", "fresh_egg"],
                "portrait_atlas": "actors",
                "portrait_rect": [224, 256, 104, 120],
            },
            {
                "npc_id": "blacksmith_shi",
                "display_name": "Master Shi",
                "loved": ["spirit_crystal", "earth_crystal"],
                "liked": ["jade_radish"],
                "portrait_atlas": "actors",
                "portrait_rect": [336, 256, 104, 120],
            },
            {
                "npc_id": "herbalist_liu",
                "display_name": "Herbalist Liu",
                "loved": ["jade_radish", "tea_leaf"],
                "liked": ["fresh_milk", "duck_feather"],
                "portrait_atlas": "actors",
                "portrait_rect": [448, 256, 104, 120],
            },
        ],
        "dialogues": {
            "elder_li": {
                "root": "greet",
                "nodes": {
                    "greet": {
                        "id": "greet",
                        "speaker": "Elder Li",
                        "text": "Welcome to QingXi Town! The autumn harvest looks bright this year.",
                        "choices": [
                            {
                                "text": "Share harvest news",
                                "next_node": "story",
                                "effects": [
                                    {"op": "set_flag", "flag": "elder_befriended"},
                                    {"op": "friendship_delta", "delta": 30},
                                ],
                            },
                            {
                                "text": "Ask about Spirit Cave",
                                "next_node": "lore",
                                "effects": [
                                    {"op": "set_flag", "flag": "cave_lore"},
                                    {"op": "give_item", "item_id": "rice_seed", "count": 2},
                                ],
                            },
                        ],
                    },
                    "story": {
                        "id": "story",
                        "speaker": "Elder Li",
                        "text": "Blessings upon WindRest Farm! Keep tending the soil with care.",
                        "choices": [],
                    },
                    "lore": {
                        "id": "lore",
                        "speaker": "Elder Li",
                        "text": "Spirit Crystal Cave glitters to the northeast. Take these extra seeds too!",
                        "choices": [],
                    },
                },
            },
            "merchant_su": {
                "root": "greet",
                "nodes": {
                    "greet": {
                        "id": "greet",
                        "speaker": "Merchant Su",
                        "text": "Finest seeds and produce in QingXi General Store! Press [P] anytime to trade.",
                        "choices": [
                            {
                                "text": "Happy to do business",
                                "next_node": "browse",
                                "effects": [
                                    {"op": "set_flag", "flag": "visited_shop"},
                                    {"op": "friendship_delta", "delta": 15},
                                ],
                            },
                            {"text": "See you later", "next_node": None, "effects": []},
                        ],
                    },
                    "browse": {
                        "id": "browse",
                        "speaker": "Merchant Su",
                        "text": "Golden Pumpkins and fresh crops always fetch top prices here!",
                        "choices": [],
                    },
                },
            },
            "blacksmith_shi": {
                "root": "greet",
                "nodes": {
                    "greet": {
                        "id": "greet",
                        "speaker": "Master Shi",
                        "text": "Keep your Spirit Pickaxe sharp if you venture down into the cave!",
                        "choices": [
                            {
                                "text": "Thank you, Master Shi",
                                "next_node": None,
                                "effects": [{"op": "friendship_delta", "delta": 20}],
                            }
                        ],
                    }
                },
            },
            "herbalist_liu": {
                "root": "greet",
                "nodes": {
                    "greet": {
                        "id": "greet",
                        "speaker": "Herbalist Liu",
                        "text": "Fresh Tea Leaf and Jade Radish make wonderful autumn tonics.",
                        "choices": [
                            {
                                "text": "Good advice!",
                                "next_node": None,
                                "effects": [{"op": "friendship_delta", "delta": 20}],
                            }
                        ],
                    }
                },
            },
        },
        "shop_catalog": [
            {"item_id": "rice_seed", "buy_price": 20, "sell_price": 10},
            {"item_id": "tea_seed", "buy_price": 25, "sell_price": 12},
            {"item_id": "radish_seed", "buy_price": 35, "sell_price": 18},
            {"item_id": "berry_seed", "buy_price": 50, "sell_price": 25},
            {"item_id": "fresh_rice", "buy_price": 80, "sell_price": 45},
            {"item_id": "golden_pumpkin", "buy_price": 350, "sell_price": 210},
            {"item_id": "bamboo_tea_cake", "buy_price": 300, "sell_price": 230},
        ],
        "quests": [
            {
                "id": "q_autumn_harvest",
                "title": "Autumn Pantry",
                "description": "Deliver fresh autumn rice for QingXi Village.",
                "goal_count": 1,
                "progress": 0,
                "reward_gold": 180,
                "claimed": False,
            },
            {
                "id": "q_friend_elder",
                "title": "Town Elder's Tea",
                "description": "Chat with Elder Li and share an autumn gift.",
                "goal_count": 1,
                "progress": 0,
                "reward_gold": 120,
                "claimed": False,
            },
            {
                "id": "q_cave_crystals",
                "title": "Crystal Collector",
                "description": "Mine glowing crystals inside Spirit Crystal Cave.",
                "goal_count": 2,
                "progress": 0,
                "reward_gold": 250,
                "claimed": False,
            },
        ],
        "enemies": [
            {
                "id": "cave_slime_1",
                "name": "Moss Slime",
                "zone": "spirit_cave",
                "pos": [8.0, 13.8],
                "atlas": "props",
                "rect": [596, 518, 84, 84],
                "size": [1.15, 1.15],
                "max_hp": 80,
                "speed": 0.7,
                "aggro_radius": 4.5,
                "loot_item": "earth_crystal",
                "loot_gold": 25,
                "floor": 1,
                "combat_profile": {
                    "windup_sec": 0.85,
                    "recover_sec": 0.65,
                    "stagger_sec": 1.6,
                    "attack_range": 1.9,
                    "attack_damage": 12,
                    "telegraph_radius": 1.75,
                },
                "stats": {
                    "max_hp": 80,
                    "attack": 12,
                    "defense": 3,
                    "crit_rate": 0.05,
                    "crit_mult": 1.5,
                    "armor_pen": 0.0,
                    "poise_max": 40.0,
                    "element_res": 0.0,
                },
            },
            {
                "id": "cave_slime_2",
                "name": "Crystal Slime",
                "zone": "spirit_cave",
                "pos": [12.5, 11.0],
                "atlas": "props",
                "rect": [690, 518, 84, 84],
                "size": [1.15, 1.15],
                "max_hp": 110,
                "speed": 0.8,
                "aggro_radius": 5.0,
                "loot_item": "spirit_crystal",
                "loot_gold": 40,
                "floor": 1,
                "combat_profile": {
                    "windup_sec": 0.80,
                    "recover_sec": 0.60,
                    "stagger_sec": 1.6,
                    "attack_range": 2.0,
                    "attack_damage": 16,
                    "telegraph_radius": 1.85,
                },
                "stats": {
                    "max_hp": 110,
                    "attack": 16,
                    "defense": 4,
                    "crit_rate": 0.1,
                    "crit_mult": 1.5,
                    "armor_pen": 0.1,
                    "poise_max": 55.0,
                    "element_res": 0.0,
                },
            },
            {
                "id": "cave_bat_1",
                "name": "Spirit Cave Bat",
                "zone": "spirit_cave",
                "pos": [7.8, 13.6],
                "atlas": "props",
                "rect": [784, 518, 88, 88],
                "size": [1.25, 1.25],
                "max_hp": 90,
                "speed": 1.0,
                "aggro_radius": 6.0,
                "loot_item": "spirit_crystal",
                "loot_gold": 60,
                "floor": 2,
                "combat_profile": {
                    "windup_sec": 0.70,
                    "recover_sec": 0.55,
                    "stagger_sec": 1.5,
                    "attack_range": 2.1,
                    "attack_damage": 18,
                    "telegraph_radius": 1.9,
                },
                "stats": {
                    "max_hp": 90,
                    "attack": 18,
                    "defense": 4,
                    "crit_rate": 0.1,
                    "crit_mult": 1.5,
                    "armor_pen": 0.1,
                    "poise_max": 45.0,
                    "element_res": 0.0,
                },
            },
            {
                "id": "cave_slime_3",
                "name": "Abyss Crystal Slime",
                "zone": "spirit_cave",
                "pos": [11.5, 10.5],
                "atlas": "props",
                "rect": [690, 518, 84, 84],
                "size": [1.25, 1.25],
                "max_hp": 90,
                "speed": 0.8,
                "aggro_radius": 6.0,
                "loot_item": "spirit_crystal",
                "loot_gold": 80,
                "floor": 2,
            },
        ],
        "ui_tree_file": "ui/windrest_hud.json",
        "i18n": {
            "default_locale": "en",
            "active_locale": "en",
            "tables": {
                "en": {
                    "btn_map": "Map",
                    "btn_ranch": "Ranch",
                    "btn_cook": "Cook",
                    "btn_fair": "Fair",
                    "btn_bag": "Bag",
                    "btn_opts": "Opts",
                    "btn_sleep": "Sleep",
                    "btn_lang": "EN/中文",
                    "settings_title": "WindRest Haven · Options",
                    "bgm_vol": "Music Bus Volume",
                    "chk_minimap": "Show Corner Minimap",
                    "btn_close": "Close [Esc]"
                },
                "zh_CN": {
                    "btn_map": "地图",
                    "btn_ranch": "牧场",
                    "btn_cook": "烹饪",
                    "btn_fair": "集市",
                    "btn_bag": "背包",
                    "btn_opts": "设置",
                    "btn_sleep": "休息",
                    "btn_lang": "中/EN",
                    "settings_title": "风栖桃源 · 系统设置",
                    "bgm_vol": "背景音乐总线音量",
                    "chk_minimap": "显示右上角小地图",
                    "btn_close": "关闭 [Esc]"
                }
            }
        },
        "sandbox_scripts": True,
        "minimap": {
            "enabled": True,
            "anchor_px": [1072.0, 62.0, 194.0, 134.0],
            "show_enemies": True,
            "show_npcs": True,
            "show_plots": True,
            "show_nodes": True,
        },
        "initial_kv": {
            "farm_name": "WindRest",
            "bgm_vol": "80",
            "minimap_on": "1",
        },
        "auto_scripts": {
            "node_scripts": [
                {
                    "node_name": "WorldCtrl",
                    "script": "scripts/world_ctrl.at",
                    "on_ready": "on_ready",
                    "on_interact": "on_interact",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "RanchCtrl",
                    "script": "scripts/ranch_ctrl.at",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "FestivalCtrl",
                    "script": "scripts/festival_ctrl.at",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "TownCtrl",
                    "script": "scripts/town_ctrl.at",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "AdventureCtrl",
                    "script": "scripts/adventure_ctrl.at",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "UiCtrl",
                    "script": "scripts/ui_ctrl.at",
                    "on_ui_action": "on_ui_action",
                },
                {
                    "node_name": "LanternSpirit",
                    "script": "scripts/lantern_spirit_s3.at",
                    "typed_ffi": True,
                    "on_ready": "on_ready",
                    "on_update": "on_update",
                    "on_ui_action": "on_ui_action",
                },
            ]
        },
    }

    proj_path = root / "project.json"
    proj_text = json.dumps(project_doc, indent=2) + "\n"
    if check_only:
        assert proj_path.is_file() and proj_path.read_text(encoding="utf-8") == proj_text, (
            f"stale {proj_path}; run tools/sync_auto_zones.py"
        )
    else:
        proj_path.write_text(proj_text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--project", type=Path, default=WINDREST_ROOT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    generate(args.project, check_only=args.check)
    print(f"[PASS] {'Verified' if args.check else 'Generated'} 7 Pure-Auto zones + project.json in {args.project}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
