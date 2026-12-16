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

    for y, row in enumerate(zone.get("under_ground", [])):
        for x, name in enumerate(row):
            if name:
                under_cells.append({"x": x, "y": y, "tile_id": _resolve_tile_id(name, by_name)})

    for y, row in enumerate(zone.get("ground", [])):
        for x, name in enumerate(row):
            if name:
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
        props.append(
            {
                "id": ent.get("id") or f"{zone_id}_prop_{idx}",
                "atlas": atlas_id,
                "rect": rect,
                "world_pos": [x, round(foot_y - h * 0.5, 4)],
                "size": [w, h],
                "foot_y": foot_y,
            }
        )

    for plot in zone.get("plots", []):
        stage = int(plot.get("stage", 0))
        if stage <= 0:
            continue
        crop_kind = plot.get("crop_kind", "rice")
        sp_name = CROP_SPRITE_BY_KIND.get(crop_kind, "crop_ripe")
        resolved = _lookup_sprite(sp_name, std_sprites, pf_sprites)
        if resolved is None:
            continue
        atlas_id, rect = resolved
        tx = float(plot["tx"]) + 0.5
        ty = float(plot["ty"]) + 0.5
        props.append(
            {
                "id": f"crop_{plot['id']}",
                "atlas": atlas_id,
                "rect": rect,
                "world_pos": [tx, ty - 0.15],
                "size": [1.25, 1.35],
                "foot_y": ty + 0.4,
            }
        )

    if zone_id == "qingxi_town":
        for npc_id, sp_name, nx, ny in [
            ("npc_elder", "elder_s_0", 12.0, 10.2),
            ("npc_blacksmith", "npc_blacksmith_shi", 19.8, 9.8),
            ("npc_herbalist", "npc_herbalist_liu", 22.8, 12.6),
        ]:
            resolved = _lookup_sprite(sp_name, std_sprites, pf_sprites)
            if resolved:
                atlas_id, rect = resolved
                props.append(
                    {
                        "id": npc_id,
                        "atlas": atlas_id,
                        "rect": rect,
                        "world_pos": [nx, ny - 0.85],
                        "size": [1.5, 1.75],
                        "foot_y": ny,
                    }
                )
    elif zone_id == "shop_interior":
        resolved = _lookup_sprite("npc_merchant_su", std_sprites, pf_sprites)
        if resolved:
            atlas_id, rect = resolved
            props.append(
                {
                    "id": "npc_merchant",
                    "atlas": atlas_id,
                    "rect": rect,
                    "world_pos": [8.0, 3.6],
                    "size": [1.5, 1.75],
                    "foot_y": 4.4,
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
            "ambient": meta["ambient"],
            "clear_color": meta["clear_color"],
            "bgm_layer": meta["bgm_layer"],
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
            "walk": {
                "fps": 7.0,
                "looping": True,
                "frames": [[0, 0, 104, 120], [112, 0, 104, 120], [224, 0, 104, 120]],
            },
        },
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
            {"id": "fresh_rice", "name": "Fresh Rice", "max_stack": 99, "sell_price": 45, "edible": False, "tool_kind": None},
            {"id": "tea_leaf", "name": "Tea Leaf", "max_stack": 99, "sell_price": 55, "edible": False, "tool_kind": None},
            {"id": "golden_pumpkin", "name": "Golden Pumpkin", "max_stack": 99, "sell_price": 210, "edible": False, "tool_kind": None},
            {"id": "fresh_egg", "name": "Fresh Egg", "max_stack": 99, "sell_price": 65, "edible": True, "tool_kind": None},
            {"id": "fresh_milk", "name": "Fresh Milk", "max_stack": 99, "sell_price": 120, "edible": True, "tool_kind": None},
            {"id": "duck_feather", "name": "Jade Feather", "max_stack": 99, "sell_price": 140, "edible": False, "tool_kind": None},
            {"id": "artisan_cheese", "name": "Artisan Cheese", "max_stack": 99, "sell_price": 240, "edible": True, "tool_kind": None},
            {"id": "osmanthus_tea", "name": "Osmanthus Tea", "max_stack": 99, "sell_price": 215, "edible": True, "tool_kind": None},
            {"id": "bamboo_tea_cake", "name": "Bamboo Tea Cake", "max_stack": 99, "sell_price": 230, "edible": True, "tool_kind": None},
            {"id": "river_carp", "name": "River Carp", "max_stack": 99, "sell_price": 185, "edible": False, "tool_kind": None},
            {"id": "spirit_crystal", "name": "Spirit Crystal", "max_stack": 99, "sell_price": 260, "edible": False, "tool_kind": None},
        ],
        "item_categories": {
            "fresh_rice": "crop",
            "tea_leaf": "crop",
            "golden_pumpkin": "crop",
            "fresh_egg": "animal_product",
            "fresh_milk": "animal_product",
            "duck_feather": "animal_product",
            "artisan_cheese": "artisan",
            "osmanthus_tea": "artisan",
            "bamboo_tea_cake": "cooking",
            "river_carp": "fish",
            "spirit_crystal": "mineral",
        },
        "initial_inventory": [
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
        "ui_tree_file": "ui/windrest_hud.json",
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
                    "node_name": "UiCtrl",
                    "script": "scripts/ui_ctrl.at",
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
