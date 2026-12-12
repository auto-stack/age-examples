#!/usr/bin/env python3
"""Deterministic HD (64x64) Blob47 (12x4) AutoTile atlas & tileset builder for WindRest Haven."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

TILE_PX = 64
OUT_DIR = Path(__file__).resolve().parents[1] / "assets"

BIT_N = 1 << 0
BIT_NE = 1 << 1
BIT_E = 1 << 2
BIT_SE = 1 << 3
BIT_S = 1 << 4
BIT_SW = 1 << 5
BIT_W = 1 << 6
BIT_NW = 1 << 7


def _is_canonical_blob47(m: int) -> bool:
    n = (m & BIT_N) != 0
    e = (m & BIT_E) != 0
    s = (m & BIT_S) != 0
    w = (m & BIT_W) != 0
    if (m & BIT_NE) != 0 and not (n and e):
        return False
    if (m & BIT_SE) != 0 and not (s and e):
        return False
    if (m & BIT_SW) != 0 and not (s and w):
        return False
    if (m & BIT_NW) != 0 and not (n and w):
        return False
    return True


BLOB47_CANONICAL_MASKS: list[int] = [m for m in range(256) if _is_canonical_blob47(m)]
assert len(BLOB47_CANONICAL_MASKS) == 47


def _hash2(x: int, y: int, seed: int = 0) -> int:
    v = ((x * 374761393) ^ (y * 668265263) ^ (seed * 1442695041)) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v ^ (v >> 16)) & 0xFFFFFFFF


def _snap_px(arr: np.ndarray, x: int, y: int, rgba: tuple[int, int, int, int], step: int = 2) -> None:
    """Paint a crisp HD pixel block (2x2 at 64x64)."""
    h, w, _ = arr.shape
    x0 = (x // step) * step
    y0 = (y // step) * step
    for dy in range(step):
        for dx in range(step):
            px, py = x0 + dx, y0 + dy
            if 0 <= px < w and 0 <= py < h:
                arr[py, px] = rgba


def _in_blob_shape(x: int, y: int, mask: int, margin: int = 10, corner_r: int = 12) -> tuple[bool, float]:
    """Signed distance-like check inside a 64x64 Blob47 tile shape.
    Returns `(inside, edge_dist_px)` so exposed sides & outer/inner corners curve smoothly.
    """
    n = (mask & BIT_N) != 0
    e = (mask & BIT_E) != 0
    s = (mask & BIT_S) != 0
    w = (mask & BIT_W) != 0
    ne = (mask & BIT_NE) != 0
    se = (mask & BIT_SE) != 0
    sw = (mask & BIT_SW) != 0
    nw = (mask & BIT_NW) != 0

    # Quantize on 2px pixel grid + tiny organic scallop
    gx = (x // 2) * 2
    gy = (y // 2) * 2
    wobble_n = (_hash2(gx // 2, 1, 11) % 3) - 1
    wobble_s = (_hash2(gx // 2, 2, 17) % 3) - 1
    wobble_w = (_hash2(1, gy // 2, 23) % 3) - 1
    wobble_e = (_hash2(2, gy // 2, 29) % 3) - 1

    top_lim = 0 if n else (margin + wobble_n * 2)
    bot_lim = 64 if s else (64 - margin + wobble_s * 2)
    left_lim = 0 if w else (margin + wobble_w * 2)
    right_lim = 64 if e else (64 - margin + wobble_e * 2)

    if gx < left_lim or gx >= right_lim or gy < top_lim or gy >= bot_lim:
        return False, 0.0

    # Round convex outer corners when both adjacent cardinals are absent
    if not n and not w and gx < left_lim + corner_r and gy < top_lim + corner_r:
        if (gx - (left_lim + corner_r)) ** 2 + (gy - (top_lim + corner_r)) ** 2 > corner_r ** 2:
            return False, 0.0
    if not n and not e and gx >= right_lim - corner_r and gy < top_lim + corner_r:
        if (gx - (right_lim - corner_r)) ** 2 + (gy - (top_lim + corner_r)) ** 2 > corner_r ** 2:
            return False, 0.0
    if not s and not w and gx < left_lim + corner_r and gy >= bot_lim - corner_r:
        if (gx - (left_lim + corner_r)) ** 2 + (gy - (bot_lim - corner_r)) ** 2 > corner_r ** 2:
            return False, 0.0
    if not s and not e and gx >= right_lim - corner_r and gy >= bot_lim - corner_r:
        if (gx - (right_lim - corner_r)) ** 2 + (gy - (bot_lim - corner_r)) ** 2 > corner_r ** 2:
            return False, 0.0

    # Carve concave inner corners when adjacent cardinals exist but diagonal doesn't
    notch = margin
    if n and w and not nw and gx < notch and gy < notch:
        if gx * gx + gy * gy < notch * notch:
            return False, 0.0
    if n and e and not ne and gx >= 64 - notch and gy < notch:
        dx = 63 - gx
        if dx * dx + gy * gy < notch * notch:
            return False, 0.0
    if s and w and not sw and gx < notch and gy >= 64 - notch:
        dy = 63 - gy
        if gx * gx + dy * dy < notch * notch:
            return False, 0.0
    if s and e and not se and gx >= 64 - notch and gy >= 64 - notch:
        dx, dy = 63 - gx, 63 - gy
        if dx * dx + dy * dy < notch * notch:
            return False, 0.0

    dists = [99.0]
    if not n:
        dists.append(float(gy - top_lim))
    if not s:
        dists.append(float(bot_lim - 2 - gy))
    if not w:
        dists.append(float(gx - left_lim))
    if not e:
        dists.append(float(right_lim - 2 - gx))
    if n and w and not nw:
        dists.append(float((gx * gx + gy * gy) ** 0.5 - notch))
    if n and e and not ne:
        dx = 63 - gx
        dists.append(float((dx * dx + gy * gy) ** 0.5 - notch))
    if s and w and not sw:
        dy = 63 - gy
        dists.append(float((gx * gx + dy * dy) ** 0.5 - notch))
    if s and e and not se:
        dx, dy = 63 - gx, 63 - gy
        dists.append(float((dx * dx + dy * dy) ** 0.5 - notch))

    return True, max(0.0, min(dists))


def make_grass_tile(variant: int) -> Image.Image:
    """Rich Stardew-inspired HD 64x64 Jiangnan meadow grass tile."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    base_pal = [
        (106, 174, 72, 255),
        (98, 166, 66, 255),
        (114, 182, 78, 255),
        (92, 154, 62, 255),
    ]
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            h = _hash2(x // 2, y // 2, 100 + variant)
            c = base_pal[h % len(base_pal)]
            arr[y : y + 2, x : x + 2] = c

    # Soft multi-pixel grass blades (2-3 tones)
    for k in range(28):
        bx = (_hash2(k, variant, 201) % 30) * 2 + 2
        by = (_hash2(k, variant, 202) % 28) * 2 + 4
        _snap_px(arr, bx, by, (74, 134, 48, 255))
        _snap_px(arr, bx - 2, by - 2, (132, 202, 92, 255))
        _snap_px(arr, bx + 2, by - 2, (124, 194, 86, 255))

    # Clover & pastel wildflowers on variants 3..5
    if variant >= 3:
        flower_cols = [
            (255, 244, 178, 255),
            (255, 198, 212, 255),
            (248, 250, 238, 255),
        ]
        n_flowers = 3 if variant == 3 else 5
        for f in range(n_flowers):
            fx = (_hash2(f, variant, 303) % 24) * 2 + 8
            fy = (_hash2(f, variant, 304) % 24) * 2 + 8
            fc = flower_cols[(f + variant) % len(flower_cols)]
            _snap_px(arr, fx - 2, fy, fc)
            _snap_px(arr, fx + 2, fy, fc)
            _snap_px(arr, fx, fy - 2, fc)
            _snap_px(arr, fx, fy + 2, fc)
            _snap_px(arr, fx, fy, (242, 184, 54, 255))
    return Image.fromarray(arr, "RGBA")


def make_dirt_tile(mask: int) -> Image.Image:
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=8, corner_r=10)
            if not inside:
                continue
            h = _hash2(x // 2, y // 2, 411)
            if ed < 2.2:
                col = (128, 86, 48, 255)
            elif ed < 4.5:
                col = (164, 114, 66, 255)
            elif h % 19 == 0:
                col = (170, 122, 74, 255)
            elif h % 11 == 0:
                col = (206, 158, 102, 255)
            else:
                col = (190, 140, 86, 255)
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_stone_tile(mask: int) -> Image.Image:
    """Jiangnan mossy dressed flagstone cobbles inside Blob47 silhouette."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=6, corner_r=10)
            if not inside:
                continue
            # Offset brick / flagstone pattern (32x16 slabs)
            row_id = y // 16
            sx = (x + (row_id % 2) * 16) % 32
            sy = y % 16
            is_mortar = sx < 2 or sy < 2
            slab_id = _hash2((x + (row_id % 2) * 16) // 32, row_id, 523) % 4
            slab_pal = [
                (176, 174, 162, 255),
                (164, 164, 154, 255),
                (186, 182, 168, 255),
                (154, 158, 148, 255),
            ]
            if ed < 2.2:
                col = (84, 116, 68, 255)  # mossy cobblestone rim
            elif is_mortar:
                col = (114, 120, 108, 255)
            elif sx <= 4 or sy <= 4:
                base = slab_pal[slab_id]
                col = (min(255, base[0] + 18), min(255, base[1] + 18), min(255, base[2] + 14), 255)
            else:
                base = slab_pal[slab_id]
                speck = (_hash2(x // 2, y // 2, 541) % 9) - 4
                col = (
                    max(0, min(255, base[0] + speck)),
                    max(0, min(255, base[1] + speck)),
                    max(0, min(255, base[2] + speck)),
                    255,
                )
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_water_tile(mask: int, phase: int) -> Image.Image:
    """Jade creek water with earthen banks + shoreline foam + animated shimmer."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=8, corner_r=12)
            if not inside:
                continue
            if ed < 2.2:
                col = (72, 108, 56, 255)  # overhanging grass edge
            elif ed < 5.0:
                col = (118, 96, 68, 255)  # warm mud bank drop-off
            elif ed < 7.2:
                col = (206, 242, 236, 255)  # white-aqua shoreline foam
            else:
                wave = (x + y * 2 + phase * 14) % 32
                h = _hash2(x // 2, (y + phase * 6) // 2, 607)
                if wave < 4 and (h % 3 == 0):
                    col = (132, 214, 198, 255)
                elif h % 17 == 0:
                    col = (182, 240, 224, 255)
                elif h % 5 == 0:
                    col = (62, 152, 148, 255)
                else:
                    col = (76, 174, 166, 255)
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_soil_tile(mask: int, wet: bool) -> Image.Image:
    """Tilled farmland soil with seamless fused horizontal furrows across adjacent cells."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    rim_dark = (58, 36, 22, 255) if wet else (92, 60, 38, 255)
    rim_hi = (98, 66, 44, 255) if wet else (154, 110, 74, 255)
    ridge = (84, 54, 34, 255) if wet else (138, 96, 62, 255)
    trough = (52, 32, 20, 255) if wet else (104, 70, 44, 255)
    specular = (112, 86, 68, 255) if wet else (162, 118, 82, 255)

    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=6, corner_r=8)
            if not inside:
                continue
            h = _hash2(x // 2, y // 2, 719 if wet else 713)
            if ed < 2.2:
                col = rim_dark
            elif ed < 4.4:
                col = rim_hi
            else:
                fy = y % 16
                if fy in (4, 6):
                    col = trough
                elif fy in (10, 12) and h % 4 == 0:
                    col = specular
                elif h % 7 == 0:
                    col = trough
                else:
                    col = ridge
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_wood_floor_tile(mask: int) -> Image.Image:
    """Warm Stardew cottage pine floorboards with dark timber trim along outer edges."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=2, corner_r=4)
            if not inside:
                continue
            plank_y = y % 16
            plank_row = y // 16
            plank_x = (x + (plank_row % 2) * 32) % 64
            if ed < 2.2:
                col = (88, 54, 32, 255)
            elif plank_y < 2 or plank_x < 2:
                col = (128, 82, 46, 255)
            elif plank_y < 4:
                col = (212, 162, 102, 255)
            else:
                grain = (_hash2((x + plank_row * 5) // 4, y // 2, 811) % 7) - 3
                col = (194 + grain, 144 + grain, 88 + grain, 255)
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_cave_floor_tile(mask: int) -> Image.Image:
    """Cool blue-slate cavern stone floor for Spirit Ore Cave."""
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    for y in range(0, TILE_PX, 2):
        for x in range(0, TILE_PX, 2):
            inside, ed = _in_blob_shape(x, y, mask, margin=6, corner_r=10)
            if not inside:
                continue
            h = _hash2(x // 2, y // 2, 907)
            if ed < 2.2:
                col = (34, 38, 54, 255)
            elif ed < 4.5:
                col = (56, 62, 84, 255)
            elif h % 29 == 0:
                col = (94, 148, 164, 255)  # subtle mineral fleck
            elif h % 7 == 0:
                col = (64, 70, 92, 255)
            else:
                col = (78, 84, 108, 255)
            arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def make_solid_block(kind: str) -> Image.Image:
    arr = np.zeros((TILE_PX, TILE_PX, 4), dtype=np.uint8)
    if kind == "interior_wall":
        for y in range(0, TILE_PX, 2):
            for x in range(0, TILE_PX, 2):
                if y < 10:
                    col = (82, 52, 34, 255)
                elif y < 38:
                    col = (228, 214, 186, 255) if (x % 32 >= 2) else (138, 96, 60, 255)
                elif y < 44:
                    col = (112, 72, 42, 255)
                else:
                    col = (146, 98, 58, 255) if (x % 16 >= 2) else (112, 72, 42, 255)
                arr[y : y + 2, x : x + 2] = col
    elif kind == "cave_wall":
        for y in range(0, TILE_PX, 2):
            for x in range(0, TILE_PX, 2):
                h = _hash2(x // 2, y // 2, 953)
                if y >= 54:
                    col = (36, 40, 56, 255)
                elif h % 11 == 0:
                    col = (74, 86, 108, 255)
                elif h % 5 == 0:
                    col = (52, 58, 78, 255)
                else:
                    col = (62, 68, 90, 255)
                arr[y : y + 2, x : x + 2] = col
    elif kind == "cave_pit":
        for y in range(0, TILE_PX, 2):
            for x in range(0, TILE_PX, 2):
                if x < 6 or x >= 58:
                    col = (44, 48, 66, 255)
                else:
                    col = (14, 16, 28, 255)
                arr[y : y + 2, x : x + 2] = col
    else:  # door_mat
        for y in range(0, TILE_PX, 2):
            for x in range(0, TILE_PX, 2):
                if 6 <= x < 58 and 14 <= y < 52:
                    if x < 10 or x >= 54 or y < 18 or y >= 48:
                        col = (176, 86, 52, 255)
                    else:
                        col = (218, 168, 86, 255)
                    arr[y : y + 2, x : x + 2] = col
    return Image.fromarray(arr, "RGBA")


def build_all() -> dict:
    # 1536 x 2048 HD Blob47 AutoTile Atlas
    atlas_w, atlas_h = 1536, 2048
    atlas = Image.new("RGBA", (atlas_w, atlas_h), (0, 0, 0, 0))
    sprites: dict[str, dict] = {}
    tiles_json: list[dict] = []
    terrain_sets: list[dict] = []
    next_tile_id = 1

    def paste_tile(name: str, im: Image.Image, px: int, py: int) -> int:
        nonlocal next_tile_id
        atlas.paste(im, (px, py))
        sprites[name] = {
            "atlas": "terrain_autotile.png",
            "rect": [px, py, TILE_PX, TILE_PX],
            "world_size": [1.0, 1.0],
        }
        tid = next_tile_id
        next_tile_id += 1
        return tid

    # 8 Blob47 terrain sheets stacked on left half (12x4 tiles = 768x256 each)
    left_specs = [
        ("dirt", 0, False, "sfx_step_grass", lambda m: make_dirt_tile(m)),
        ("stone", 256, False, "sfx_step_stone", lambda m: make_stone_tile(m)),
        ("water_f0", 512, True, "sfx_step_grass", lambda m: make_water_tile(m, 0)),
        ("water_f1", 768, True, "sfx_step_grass", lambda m: make_water_tile(m, 1)),
        ("water_f2", 1024, True, "sfx_step_grass", lambda m: make_water_tile(m, 2)),
        ("soil_dry", 1280, False, "sfx_step_grass", lambda m: make_soil_tile(m, False)),
        ("soil_wet", 1536, False, "sfx_step_grass", lambda m: make_soil_tile(m, True)),
        ("wood_floor", 1792, False, "sfx_step_wood", lambda m: make_wood_floor_tile(m)),
    ]

    terrain_set_ids: dict[str, tuple[int, list[dict]]] = {}
    set_counter = 1

    def add_blob47_sheet(
        prefix: str,
        x_base: int,
        y_base: int,
        solid: bool,
        step_sfx: str,
        maker,
        register_set: bool = True,
    ) -> None:
        nonlocal set_counter
        rules: list[dict] = []
        default_tid = 1
        for b_idx, mask in enumerate(BLOB47_CANONICAL_MASKS):
            col = b_idx % 12
            row = b_idx // 12
            px = x_base + col * TILE_PX
            py = y_base + row * TILE_PX
            tname = f"{prefix}_b{b_idx}"
            tid = paste_tile(tname, maker(mask), px, py)
            if mask == 255:
                default_tid = tid
            tiles_json.append(
                {
                    "id": tid,
                    "name": tname,
                    "atlas": "terrain_autotile",
                    "rect": [px, py, TILE_PX, TILE_PX],
                    "solid": solid,
                    "props": {"step_sfx": step_sfx, "blob_mask": mask},
                }
            )
            rules.append({"terrain": 1, "mask": mask, "tile_id": tid})
        # Also register canonical interior alias `stone_0`, `dirt_0`, `soil_dry_0`, `soil_wet_0`
        if prefix in ("dirt", "stone", "soil_dry", "soil_wet", "wood_floor", "cave_floor"):
            full_idx = BLOB47_CANONICAL_MASKS.index(255)
            fcol = full_idx % 12
            frow = full_idx // 12
            frect = [x_base + fcol * TILE_PX, y_base + frow * TILE_PX, TILE_PX, TILE_PX]
            sprites[f"{prefix}_0"] = {
                "atlas": "terrain_autotile.png",
                "rect": frect,
                "world_size": [1.0, 1.0],
            }
            alias_tid = next_tile_id + 5000 + len(tiles_json)
            extra_props = {"step_sfx": step_sfx}
            if prefix == "stone":
                extra_props["tillable"] = False
            tiles_json.append(
                {
                    "id": alias_tid,
                    "name": f"{prefix}_0",
                    "atlas": "terrain_autotile",
                    "rect": frect,
                    "solid": solid,
                    "props": extra_props,
                }
            )
        if register_set:
            # Reserve terrain_set id=1 for Cardinal4 soil compatibility, and shift Blob47 sets to 2..
            if prefix == "dirt":
                card_rules = [
                    {"terrain": 1, "mask": m, "tile_id": 5 if m == 10 else ((m % 15) + 1)}
                    for m in range(16)
                ]
                terrain_sets.append(
                    {
                        "id": 1,
                        "name": "soil_cardinal_compat",
                        "mode": "cardinal4",
                        "terrains": [{"id": 1, "name": "soil", "default_tile": 5}],
                        "rules": card_rules,
                    }
                )
                set_counter = 2
            terrain_set_ids[prefix] = (set_counter, rules)
            terrain_sets.append(
                {
                    "id": set_counter,
                    "name": prefix,
                    "mode": "blob47",
                    "terrains": [{"id": 1, "name": prefix, "default_tile": default_tid}],
                    "rules": rules,
                }
            )
            set_counter += 1

    for prefix, y_base, solid, sfx, maker in left_specs:
        add_blob47_sheet(prefix, 0, y_base, solid, sfx, maker, register_set=(prefix not in ("water_f1", "water_f2")))

    # Right half top: cave_floor (768..1536, 0..256)
    add_blob47_sheet("cave_floor", 768, 0, False, "sfx_step_stone", lambda m: make_cave_floor_tile(m), True)

    # Grass 0..5 + interior_wall + cave_wall + cave_pit + door_mat
    for g in range(6):
        px = 768 + g * TILE_PX
        py = 256
        tid = paste_tile(f"grass_{g}", make_grass_tile(g), px, py)
        tiles_json.append(
            {
                "id": tid,
                "name": f"grass_{g}",
                "atlas": "terrain_autotile",
                "rect": [px, py, TILE_PX, TILE_PX],
                "solid": False,
                "props": {"step_sfx": "sfx_step_grass", "nav_cost": 1.0},
            }
        )

    for idx, (k, solid, sfx) in enumerate(
        [
            ("interior_wall", True, "sfx_step_wood"),
            ("cave_wall", True, "sfx_step_stone"),
            ("cave_pit", False, "sfx_step_stone"),
            ("door_mat", False, "sfx_step_wood"),
        ]
    ):
        px = 768 + idx * TILE_PX
        py = 320
        tid = paste_tile(k, make_solid_block(k), px, py)
        tiles_json.append(
            {
                "id": tid,
                "name": k,
                "atlas": "terrain_autotile",
                "rect": [px, py, TILE_PX, TILE_PX],
                "solid": solid,
                "props": {"step_sfx": sfx},
            }
        )

    out_png = OUT_DIR / "terrain_autotile.png"
    atlas.save(out_png)
    h = hashlib.sha256(out_png.read_bytes()).hexdigest()

    tileset_doc = {
        "schema": "age.tileset/2",
        "atlases": [
            {
                "id": "terrain_autotile",
                "path": "assets/terrain_autotile.png",
                "sha256": h,
                "width": atlas_w,
                "height": atlas_h,
            }
        ],
        "tiles": tiles_json,
        "terrain_sets": terrain_sets,
    }
    (OUT_DIR / "terrain.tileset.json").write_text(
        json.dumps(tileset_doc, indent=2), encoding="utf-8"
    )
    print(f"Wrote {out_png} ({atlas_w}x{atlas_h}), {len(tiles_json)} tile defs, {len(terrain_sets)} Blob47 terrain sets")
    return {
        "atlas_info": {
            "sha256": h,
            "bytes": out_png.stat().st_size,
            "size": [atlas_w, atlas_h],
        },
        "sprites": sprites,
    }


if __name__ == "__main__":
    build_all()
