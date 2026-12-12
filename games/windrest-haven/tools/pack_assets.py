#!/usr/bin/env python3
"""Deterministic pixel-art cutout and atlas packer for 《风栖桃源》 (Windrest Haven).

Reads raw 1024x1024 AI-generated sheets from `--raw-dir` and produces 4 crisp
RGBA8 PNG atlases + `atlas.manifest.json` under `games/windrest-haven/assets/`:
  - terrain.png    (512x512)  32x32 seamless ground tiles + FX + pixel HUD
  - structures.png (1024x1024) farmhouse, teahouse, willow, peach tree, bamboo, bush
  - props.png      (512x512)  bridge, well, lantern post, haystack, jars, fence, 3 rice stages
  - actors.png     (512x256)  protagonist 4-dir + walk variants, village elder NPC
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

DEFAULT_RAW = Path(__file__).resolve().parents[1] / "raw"
ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_magenta_bg(r: int, g: int, b: int, bg_rgb: tuple[int, int, int]) -> bool:
    dr = abs(r - bg_rgb[0])
    dg = abs(g - bg_rgb[1])
    db = abs(b - bg_rgb[2])
    # Close to sampled corner magenta OR unmistakable magenta chroma-key hue
    if dr + dg + db < 135:
        return True
    if r > 175 and b > 145 and g < 115 and (r - g) > 75 and (b - g) > 50:
        return True
    return False


def is_vivid_magenta(r: int, g: int, b: int) -> bool:
    """Strictly vivid magenta chroma-key hue (never matches warm coral peach or red lanterns)."""
    return r > 155 and b > 120 and g < 110 and (r - g) > 60 and (b - g) > 40 and (b > 0.62 * r)


def chroma_cutout(crop_img: Image.Image, drop_purple_shadows: bool = False) -> Image.Image:
    """Border-connected flood-fill + enclosed vivid-magenta removal + edge despill."""
    rgba = np.array(crop_img.convert("RGBA"), dtype=np.uint8)
    h, w, _ = rgba.shape

    corners = [
        rgba[0, 0, :3],
        rgba[0, w - 1, :3],
        rgba[h - 1, 0, :3],
        rgba[h - 1, w - 1, :3],
    ]
    bg_rgb = tuple(int(np.median([c[i] for c in corners])) for i in range(3))

    visited = np.zeros((h, w), dtype=bool)
    bg_mask = np.zeros((h, w), dtype=bool)
    q: deque[tuple[int, int]] = deque()

    for x in range(w):
        q.append((0, x))
        q.append((h - 1, x))
    for y in range(1, h - 1):
        q.append((y, 0))
        q.append((y, w - 1))

    while q:
        y, x = q.popleft()
        if visited[y, x]:
            continue
        visited[y, x] = True
        r, g, b, a = int(rgba[y, x, 0]), int(rgba[y, x, 1]), int(rgba[y, x, 2]), int(rgba[y, x, 3])
        if a < 16 or is_magenta_bg(r, g, b, bg_rgb):
            bg_mask[y, x] = True
            if y > 0 and not visited[y - 1, x]:
                q.append((y - 1, x))
            if y + 1 < h and not visited[y + 1, x]:
                q.append((y + 1, x))
            if x > 0 and not visited[y, x - 1]:
                q.append((y, x - 1))
            if x + 1 < w and not visited[y, x + 1]:
                q.append((y, x + 1))

    # Also remove enclosed vivid-magenta pockets (under bridge rails, hoe gap, pergolas, stalks)
    r_arr = rgba[:, :, 0].astype(np.int32)
    g_arr = rgba[:, :, 1].astype(np.int32)
    b_arr = rgba[:, :, 2].astype(np.int32)
    enclosed_magenta = (
        (r_arr > 155)
        & (b_arr > 120)
        & (g_arr < 110)
        & ((r_arr - g_arr) > 60)
        & ((b_arr - g_arr) > 40)
        & (b_arr > (r_arr * 62) // 100)
    )
    if drop_purple_shadows:
        enclosed_magenta |= (
            (b_arr > g_arr + 10)
            & (r_arr > g_arr + 14)
            & (b_arr > 55)
            & (r_arr > 65)
        )
    bg_mask |= enclosed_magenta
    rgba[bg_mask, 3] = 0

    # 2px edge despill around ALL transparent pixels
    for _ in range(2):
        fg = ~bg_mask
        adj_bg = np.zeros((h, w), dtype=bool)
        adj_bg[1:, :] |= bg_mask[:-1, :]
        adj_bg[:-1, :] |= bg_mask[1:, :]
        adj_bg[:, 1:] |= bg_mask[:, :-1]
        adj_bg[:, :-1] |= bg_mask[:, 1:]
        edge = fg & adj_bg

        ys, xs = np.where(edge)
        for y, x in zip(ys, xs):
            r, g, b = int(rgba[y, x, 0]), int(rgba[y, x, 1]), int(rgba[y, x, 2])
            if is_vivid_magenta(r, g, b) or (b > g + 35 and r > g + 45 and b > 100):
                rgba[y, x, 3] = 0
                bg_mask[y, x] = True
            elif b > g + 18 and r > g + 22:
                rgba[y, x, 2] = min(b, g + 12)
                rgba[y, x, 0] = min(r, g + 28)

    out = Image.fromarray(rgba, "RGBA")
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    return out


def fit_pixel_sprite(sprite: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Downsample cleanly into target_w x target_h keeping crisp pixel-art alpha."""
    sw, sh = sprite.size
    scale = min(target_w / sw, target_h / sh)
    nw = max(1, int(round(sw * scale)))
    nh = max(1, int(round(sh * scale)))
    resized = sprite.resize((nw, nh), Image.Resampling.BILINEAR)
    arr = np.array(resized, dtype=np.uint8)
    # Crisp pixel-art alpha cutoff
    alpha = arr[:, :, 3]
    arr[:, :, 3] = np.where(alpha >= 112, 255, 0).astype(np.uint8)
    clean = Image.fromarray(arr, "RGBA")
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    # Anchor bottom-center so foot_y aligns with bottom of sprite rect
    ox = (target_w - nw) // 2
    oy = target_h - nh
    canvas.paste(clean, (ox, oy))
    return canvas


def make_seamless_tile(patch: Image.Image, size: int = 32) -> Image.Image:
    """Resize patch and cross-blend 4px wrap-around margin so tiles repeat seamlessly."""
    sq = patch.resize((size, size), Image.Resampling.BILINEAR).convert("RGBA")
    arr = np.array(sq, dtype=np.float32)
    out = arr.copy()
    m = 4
    for i in range(m):
        t = (i + 1) / (m + 1) * 0.5
        out[:, i, :3] = arr[:, i, :3] * (1 - t) + arr[:, size - 1 - i, :3] * t
        out[:, size - 1 - i, :3] = arr[:, size - 1 - i, :3] * (1 - t) + arr[:, i, :3] * t
    arr2 = out.copy()
    for i in range(m):
        t = (i + 1) / (m + 1) * 0.5
        out[i, :, :3] = arr2[i, :, :3] * (1 - t) + arr2[size - 1 - i, :, :3] * t
        out[size - 1 - i, :, :3] = arr2[size - 1 - i, :, :3] * (1 - t) + arr2[i, :, :3] * t
    out[:, :, 3] = 255
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def make_seamless_macro(patch: Image.Image, tile_size: int = 32, grid: int = 2) -> list[Image.Image]:
    """Create a grid x grid seamless macro-texture and slice into tile_size x tile_size sub-tiles."""
    macro = tile_size * grid
    sq = patch.resize((macro, macro), Image.Resampling.BILINEAR).convert("RGBA")
    arr = np.array(sq, dtype=np.float32)
    # Normalize slight global brightness gradient across the macro patch so tiling is uniform
    mean_rgb = arr[:, :, :3].mean(axis=(0, 1), keepdims=True)
    local_y = arr[:, :, :3].mean(axis=1, keepdims=True)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + (mean_rgb - local_y) * 0.65, 0, 255)
    local_x = arr[:, :, :3].mean(axis=0, keepdims=True)
    arr[:, :, :3] = np.clip(arr[:, :, :3] + (mean_rgb - local_x) * 0.45, 0, 255)

    # 8px wrap-around cross-blend on macro edges
    out = arr.copy()
    m = 8
    for i in range(m):
        t = (i + 1) / (m + 1) * 0.5
        out[:, i, :3] = arr[:, i, :3] * (1 - t) + arr[:, macro - 1 - i, :3] * t
        out[:, macro - 1 - i, :3] = arr[:, macro - 1 - i, :3] * (1 - t) + arr[:, i, :3] * t
    arr2 = out.copy()
    for i in range(m):
        t = (i + 1) / (m + 1) * 0.5
        out[i, :, :3] = arr2[i, :, :3] * (1 - t) + arr2[macro - 1 - i, :, :3] * t
        out[macro - 1 - i, :, :3] = arr2[macro - 1 - i, :, :3] * (1 - t) + arr2[i, :, :3] * t
    out[:, :, 3] = 255
    macro_img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")

    tiles = []
    for ry in range(grid):
        for rx in range(grid):
            tiles.append(macro_img.crop((rx * tile_size, ry * tile_size, (rx + 1) * tile_size, (ry + 1) * tile_size)))
    return tiles


def build_terrain_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    raw = Image.open(raw_dir / "raw_terrain.png").convert("RGBA")
    w, h = raw.size
    hw, hh = w // 2, h // 2

    # Sample evenly-lit central sub-regions of each quadrant to avoid shadows/rocks
    q_grass = raw.crop((80, 90, hw - 50, hh - 70))
    q_stone = raw.crop((hw + 60, 120, w - 40, hh - 40))
    q_soil = raw.crop((40, hh + 40, hw - 40, h - 40))
    q_water = raw.crop((hw + 24, hh + 120, hw + 300, h - 40))

    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    def put_tile(name: str, col: int, row: int, tile: Image.Image) -> None:
        x, y = col * 32, row * 32
        atlas.paste(tile, (x, y))
        rects[name] = {"atlas": "terrain.png", "rect": [x, y, 32, 32], "world_size": [1.0, 1.0]}

    # Row 0: Seamless 2x2 grass macro-tiles (0..3) + 2 subtle wildflower grass tiles (4..5)
    grass_tiles = make_seamless_macro(q_grass, 32, grid=2)
    for i, gt in enumerate(grass_tiles):
        put_tile(f"grass_{i}", i, 0, gt)
    # Wildflower variants built on grass_0/grass_1 base so edges match seamlessly!
    for i in range(2):
        wf = grass_tiles[i].copy()
        wd = ImageDraw.Draw(wf)
        spots = [(7, 9), (22, 18), (13, 25)] if i == 0 else [(18, 7), (9, 21), (25, 13)]
        for sx, sy in spots:
            wd.point((sx, sy), fill=(255, 245, 160, 255))
            wd.point((sx - 1, sy), fill=(255, 255, 248, 255))
            wd.point((sx + 1, sy), fill=(255, 255, 248, 255))
            wd.point((sx, sy - 1), fill=(255, 255, 248, 255))
            wd.point((sx, sy + 1), fill=(255, 255, 248, 255))
        put_tile(f"grass_{4 + i}", 4 + i, 0, wf)

    # Row 1: Seamless 2x2 flagstone macro-tiles (0..3) + warm ochre dirt path (4..5)
    stone_tiles = make_seamless_macro(q_stone, 32, grid=2)
    for i, st in enumerate(stone_tiles):
        put_tile(f"stone_{i}", i, 1, st)

    # Warm ochre dirt path derived from seamless soil
    soil_tiles = make_seamless_macro(q_soil, 32, grid=2)
    for i in range(2):
        s_arr = np.array(soil_tiles[i], dtype=np.float32)
        s_arr[:, :, 0] = np.clip(s_arr[:, :, 0] * 1.48 + 26, 0, 255)
        s_arr[:, :, 1] = np.clip(s_arr[:, :, 1] * 1.45 + 22, 0, 255)
        s_arr[:, :, 2] = np.clip(s_arr[:, :, 2] * 1.30 + 12, 0, 255)
        put_tile(f"dirt_{i}", 4 + i, 1, Image.fromarray(s_arr.astype(np.uint8), "RGBA"))

    # Row 2: Dry tilled soil (0..1) + wet watered soil (2..3)
    for i in range(2):
        put_tile(f"soil_dry_{i}", i, 2, soil_tiles[i])
        warr = np.array(soil_tiles[i], dtype=np.float32)
        warr[:, :, 0] *= 0.62
        warr[:, :, 1] *= 0.58
        warr[:, :, 2] *= 0.64
        put_tile(f"soil_wet_{i}", 2 + i, 2, Image.fromarray(np.clip(warr, 0, 255).astype(np.uint8), "RGBA"))

    # Row 3: Seamless animated jade water (0..2)
    w0 = make_seamless_macro(q_water, 32, grid=1)[0]
    w_arr = np.array(w0, dtype=np.uint8)
    w1 = Image.fromarray(np.roll(w_arr, 10, axis=1), "RGBA")
    w2 = Image.fromarray(np.roll(w_arr, 21, axis=1), "RGBA")
    put_tile("water_0", 0, 3, w0)
    put_tile("water_1", 1, 3, w1)
    put_tile("water_2", 2, 3, w2)

    # FX & UI sprites on Row 4..5
    # Contact shadow oval (32x32)
    sh_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    draw = ImageDraw.Draw(sh_img)
    draw.ellipse((3, 8, 29, 24), fill=(22, 28, 18, 95))
    draw.ellipse((6, 10, 26, 22), fill=(18, 24, 15, 120))
    put_tile("shadow_oval", 0, 4, sh_img)

    # Lantern warm amber glow (64x64 at (32, 128))
    glow = np.zeros((64, 64, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:64, 0:64]
    dist = np.sqrt((xx - 31.5) ** 2 + (yy - 31.5) ** 2) / 31.5
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1
    glow[:, :, 0] = 255
    glow[:, :, 1] = 175
    glow[:, :, 2] = 75
    glow[:, :, 3] = np.clip(falloff * 145, 0, 255).astype(np.uint8)
    atlas.paste(Image.fromarray(glow, "RGBA"), (32, 128))
    rects["lantern_glow"] = {"atlas": "terrain.png", "rect": [32, 128, 64, 64], "world_size": [2.2, 2.2]}

    # Golden 4-corner selection reticle (32x32)
    ret = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ret)
    gold = (255, 224, 96, 235)
    outline = (92, 54, 16, 220)
    for cx, cy, sx, sy in [(1, 1, 1, 1), (30, 1, -1, 1), (1, 30, 1, -1), (30, 30, -1, -1)]:
        for dx in range(8):
            rd.point((cx + sx * dx, cy), fill=gold)
            rd.point((cx + sx * dx, cy + sy), fill=gold)
            rd.point((cx + sx * dx, cy + 2 * sy), fill=outline)
        for dy in range(8):
            rd.point((cx, cy + sy * dy), fill=gold)
            rd.point((cx + sx, cy + sy * dy), fill=gold)
            rd.point((cx + 2 * sx, cy + sy * dy), fill=outline)
    put_tile("target_reticle", 3, 4, ret)

    # Falling peach petal (16x16 at (128, 128))
    pet = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pet)
    pd.ellipse((4, 5, 11, 10), fill=(255, 188, 188, 220))
    pd.ellipse((5, 6, 9, 9), fill=(255, 225, 225, 240))
    atlas.paste(pet, (128, 128))
    rects["petal"] = {"atlas": "terrain.png", "rect": [128, 128, 16, 16], "world_size": [0.28, 0.28]}

    # Solid 1x1 tint pixel for dusk atmosphere / HUD backdrop (at 160, 128)
    solid = Image.new("RGBA", (16, 16), (255, 255, 255, 255))
    atlas.paste(solid, (160, 128))
    rects["solid_white"] = {"atlas": "terrain.png", "rect": [160, 128, 16, 16], "world_size": [1.0, 1.0]}

    # Pixel digits 0..9 on Row 6 (16x16 each)
    font_5x7 = {
        "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
        "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
        "2": ["01110", "10001", "00001", "00110", "01000", "10000", "11111"],
        "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
        "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
        "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
        "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
        "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
        "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
        "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    }
    for d in range(10):
        glyph = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        pat = font_5x7[str(d)]
        for ry, row_s in enumerate(pat):
            for rx, ch in enumerate(row_s):
                if ch == "1":
                    gd.rectangle((3 + rx * 2, 1 + ry * 2, 4 + rx * 2, 2 + ry * 2), fill=(255, 248, 225, 255))
        gx = d * 16
        gy = 192
        atlas.paste(glyph, (gx, gy))
        rects[f"digit_{d}"] = {"atlas": "terrain.png", "rect": [gx, gy, 16, 16], "world_size": [0.35, 0.35]}

    out_path = out_dir / "terrain.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def build_structures_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    farmhouse = fit_pixel_sprite(chroma_cutout(Image.open(raw_dir / "raw_farmhouse.png")), 224, 208)
    teahouse = fit_pixel_sprite(chroma_cutout(Image.open(raw_dir / "raw_teahouse.png")), 192, 176)

    nat = Image.open(raw_dir / "raw_nature.png").convert("RGBA")
    nw, nh = nat.size
    willow = fit_pixel_sprite(chroma_cutout(nat.crop((0, 0, nw // 2, nh // 2))), 128, 144)
    peach = fit_pixel_sprite(chroma_cutout(nat.crop((nw // 2, 0, nw, nh // 2))), 128, 144)
    bamboo = fit_pixel_sprite(chroma_cutout(nat.crop((0, nh // 2, nw // 2, nh))), 96, 128)
    bush = fit_pixel_sprite(chroma_cutout(nat.crop((nw // 2, nh // 2, nw, nh))), 64, 52)

    placements = [
        ("farmhouse", farmhouse, 0, 0, [7.0, 6.5]),
        ("teahouse", teahouse, 240, 0, [6.0, 5.5]),
        ("willow", willow, 0, 224, [4.0, 4.5]),
        ("peach_tree", peach, 144, 224, [4.0, 4.5]),
        ("bamboo", bamboo, 288, 224, [3.0, 4.0]),
        ("bush", bush, 400, 224, [2.0, 1.625]),
    ]
    for name, img, x, y, wsize in placements:
        atlas.paste(img, (x, y))
        rects[name] = {
            "atlas": "structures.png",
            "rect": [x, y, img.width, img.height],
            "world_size": wsize,
        }

    out_path = out_dir / "structures.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def build_props_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}
    sheet = Image.open(raw_dir / "raw_props_crops.png").convert("RGBA")
    sw, sh = sheet.size
    cw, ch = sw // 3, sh // 3

    items = [
        ("bridge", 0, 0, 128, 84, [4.0, 2.625]),
        ("well", 1, 0, 72, 84, [2.25, 2.625]),
        ("lantern_post", 2, 0, 48, 80, [1.5, 2.5]),
        ("haystack", 0, 1, 64, 56, [2.0, 1.75]),
        ("jars_bucket", 1, 1, 56, 52, [1.75, 1.625]),
        ("fence_h", 2, 1, 64, 48, [2.0, 1.5]),
        ("crop_sprout", 0, 2, 40, 40, [1.25, 1.25]),
        ("crop_leaf", 1, 2, 44, 48, [1.375, 1.5]),
        ("crop_ripe", 2, 2, 48, 52, [1.5, 1.625]),
    ]

    x_cursor = 0
    y_cursor = 0
    row_h = 0
    for name, gx, gy, tw, th, wsize in items:
        cell = sheet.crop((gx * cw, gy * ch, (gx + 1) * cw, (gy + 1) * ch))
        sprite = fit_pixel_sprite(chroma_cutout(cell, drop_purple_shadows=(name != "lantern_post")), tw, th)
        if x_cursor + tw > 512:
            x_cursor = 0
            y_cursor += row_h + 8
            row_h = 0
        atlas.paste(sprite, (x_cursor, y_cursor))
        rects[name] = {
            "atlas": "props.png",
            "rect": [x_cursor, y_cursor, tw, th],
            "world_size": wsize,
        }
        x_cursor += tw + 8
        row_h = max(row_h, th)

    out_path = out_dir / "props.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def fit_walk_frames(
    cells: list[Image.Image],
    target_w: int = 52,
    target_h: int = 60,
    bob_offsets: list[int] | None = None,
) -> list[Image.Image]:
    """Scale a list of walk cutouts with ONE shared scale and lock hat center horizontally."""
    cutouts = [chroma_cutout(c, drop_purple_shadows=True) for c in cells]
    max_w = max(im.width for im in cutouts)
    max_h = max(im.height for im in cutouts)
    scale = min(target_w / max_w, (target_h - 2) / max_h)
    if bob_offsets is None:
        bob_offsets = [0] * len(cutouts)

    out_frames: list[Image.Image] = []
    for im, bob in zip(cutouts, bob_offsets):
        nw = max(1, int(round(im.width * scale)))
        nh = max(1, int(round(im.height * scale)))
        resized = im.resize((nw, nh), Image.Resampling.BILINEAR)
        arr = np.array(resized, dtype=np.uint8)
        arr[:, :, 3] = np.where(arr[:, :, 3] >= 112, 255, 0).astype(np.uint8)
        clean = Image.fromarray(arr, "RGBA")

        # Align top 42% (hat/head) horizontal centroid to target_w / 2 so head never wobbles
        head_band = arr[: max(1, int(nh * 0.42)), :, 3] > 0
        xs = np.where(head_band)[1]
        hat_cx = float(xs.mean()) if len(xs) > 0 else nw * 0.5
        ox = int(round(target_w * 0.5 - hat_cx))
        ox = max(min(ox, target_w - 1), 1 - nw)
        oy = target_h - nh - bob

        canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
        canvas.paste(clean, (ox, oy), clean)
        out_frames.append(canvas)
    return out_frames


def make_talk_nod(img: Image.Image) -> Image.Image:
    """Create a subtle lively 1px head/arm nod variant for farmer_talk_1."""
    arr = np.array(img, dtype=np.uint8)
    h, w, _ = arr.shape
    out = np.zeros_like(arr)
    split_y = int(h * 0.56)
    out[1:split_y, :] = arr[0 : split_y - 1, :]
    out[split_y:, :] = arr[split_y:, :]
    return Image.fromarray(out, "RGBA")


def make_east_opposite_stride(e0: Image.Image, e1: Image.Image) -> Image.Image:
    """Create relaxed opposite-phase East stride: neutral waist-level arm (from e0) + far-leg lead."""
    a0 = np.array(e0, dtype=np.float32)
    a1 = np.array(e1, dtype=np.float32)
    out = a1.copy()
    # Keep head/hat from e1 (1px forward nod), take torso+waist-level relaxed arm (rows 33..47) from e0
    # so the arm gently swings back toward the hip between e1 (forward) and e2 (relaxed/back).
    out[33:47] = a0[33:47]
    # In legs (rows 47..60): shade forward/far leg slightly darker and brighten near trailing leg
    # and lift trailing heel 1px so both legs clearly alternate foreground/background depth.
    cx = 26
    far_leg = out[47:, cx:].copy()
    far_leg[:, :, :3] *= 0.78
    out[47:, cx:] = far_leg
    near_leg = out[47:, :cx].copy()
    near_leg[:, :, :3] = np.clip(near_leg[:, :, :3] * 1.12, 0, 255)
    out[47:, :cx] = near_leg
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGBA")


def build_actors_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}
    walk_sheet = Image.open(raw_dir / "raw_farmer_walk_v2.png").convert("RGBA")
    ww, wh = walk_sheet.size
    cw, ch = ww // 3, wh // 3

    # Order: s0, s1, s2(mirror s1), n0, n1, n2(mirror n1), e0, e1, e2
    walk_cells = [
        walk_sheet.crop((0 * cw, 0 * ch, 1 * cw, 1 * ch)),
        walk_sheet.crop((1 * cw, 0 * ch, 2 * cw, 1 * ch)),
        ImageOps.mirror(walk_sheet.crop((1 * cw, 0 * ch, 2 * cw, 1 * ch))),
        walk_sheet.crop((0 * cw, 1 * ch, 1 * cw, 2 * ch)),
        walk_sheet.crop((1 * cw, 1 * ch, 2 * cw, 2 * ch)),
        ImageOps.mirror(walk_sheet.crop((1 * cw, 1 * ch, 2 * cw, 2 * ch))),
        walk_sheet.crop((0 * cw, 2 * ch, 1 * cw, 3 * ch)),
        walk_sheet.crop((1 * cw, 2 * ch, 2 * cw, 3 * ch)),
        walk_sheet.crop((2 * cw, 2 * ch, 3 * cw, 3 * ch)),
    ]
    walk_scaled = fit_walk_frames(
        walk_cells,
        52,
        60,
        bob_offsets=[0, 1, 1, 0, 1, 1, 0, 1, 1],
    )
    (
        farmer_s0,
        farmer_s1,
        farmer_s2,
        farmer_n0,
        farmer_n1,
        farmer_n2,
        farmer_e0,
        farmer_e1,
        _farmer_e2_raw,
    ) = walk_scaled
    farmer_e2 = make_east_opposite_stride(farmer_e0, farmer_e1)

    char_sheet = Image.open(raw_dir / "raw_characters.png").convert("RGBA")
    sw, sh = char_sheet.size
    elder_s = fit_pixel_sprite(
        chroma_cutout(char_sheet.crop((sw // 2, sh // 2, sw, sh)), drop_purple_shadows=True),
        52,
        60,
    )

    act_sheet = Image.open(raw_dir / "raw_farmer_actions.png").convert("RGBA")
    aw, ah = act_sheet.size
    acw, ach = aw // 3, ah // 3

    def cut_act(gx: int, gy: int) -> Image.Image:
        cell = act_sheet.crop((gx * acw, gy * ach, (gx + 1) * acw, (gy + 1) * ach))
        return fit_pixel_sprite(chroma_cutout(cell, drop_purple_shadows=True), 52, 60)

    farmer_plant_0 = cut_act(0, 0)
    farmer_plant_1 = cut_act(1, 0)
    farmer_water_0 = cut_act(2, 0)
    farmer_water_1 = cut_act(0, 1)
    farmer_harvest_0 = cut_act(1, 1)
    farmer_harvest_1 = cut_act(2, 1)
    farmer_talk_0 = cut_act(0, 2)
    farmer_talk_1 = make_talk_nod(farmer_talk_0)
    elder_talk_0 = cut_act(1, 2)
    elder_talk_1 = cut_act(2, 2)

    frames = [
        ("farmer_s_0", farmer_s0),
        ("farmer_s_1", farmer_s1),
        ("farmer_s_2", farmer_s2),
        ("farmer_n_0", farmer_n0),
        ("farmer_n_1", farmer_n1),
        ("farmer_n_2", farmer_n2),
        ("farmer_e_0", farmer_e0),
        ("farmer_e_1", farmer_e1),
        ("farmer_e_2", farmer_e2),
        ("elder_s_0", elder_s),
        ("farmer_plant_0", farmer_plant_0),
        ("farmer_plant_1", farmer_plant_1),
        ("farmer_water_0", farmer_water_0),
        ("farmer_water_1", farmer_water_1),
        ("farmer_harvest_0", farmer_harvest_0),
        ("farmer_harvest_1", farmer_harvest_1),
        ("farmer_talk_0", farmer_talk_0),
        ("farmer_talk_1", farmer_talk_1),
        ("elder_talk_0", elder_talk_0),
        ("elder_talk_1", elder_talk_1),
    ]

    for i, (name, img) in enumerate(frames):
        col = i % 8
        row = i // 8
        x, y = col * 56, row * 64
        atlas.paste(img, (x, y))
        rects[name] = {
            "atlas": "actors.png",
            "rect": [x, y, 52, 60],
            "world_size": [1.625, 1.875],
        }

    out_path = out_dir / "actors.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def _load_cjk_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in (r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simsun.ttc"):
        if Path(p).is_file():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def build_ui_atlas(out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    # 1. fx_seed (16x16 at 0,0)
    seed_img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seed_img)
    sd.ellipse((4, 3, 12, 13), fill=(116, 68, 22, 255))
    sd.ellipse((5, 4, 11, 12), fill=(245, 200, 72, 255))
    sd.ellipse((6, 5, 9, 8), fill=(255, 240, 165, 255))
    atlas.paste(seed_img, (0, 0))
    rects["fx_seed"] = {"atlas": "ui.png", "rect": [0, 0, 16, 16], "world_size": [0.30, 0.30]}

    # 2. fx_water_drop (16x16 at 24,0)
    drop_img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    dd = ImageDraw.Draw(drop_img)
    dd.polygon([(8, 2), (13, 9), (8, 14), (3, 9)], fill=(38, 128, 188, 255))
    dd.ellipse((4, 6, 12, 14), fill=(96, 198, 245, 255))
    dd.ellipse((6, 8, 9, 11), fill=(232, 252, 255, 255))
    atlas.paste(drop_img, (24, 0))
    rects["fx_water_drop"] = {"atlas": "ui.png", "rect": [24, 0, 16, 16], "world_size": [0.32, 0.32]}

    # 3. fx_harvest_sparkle (16x16 at 48,0)
    sp_img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    spd = ImageDraw.Draw(sp_img)
    spd.polygon([(8, 1), (10, 6), (15, 8), (10, 10), (8, 15), (6, 10), (1, 8), (6, 6)], fill=(255, 215, 85, 255))
    spd.ellipse((6, 6, 10, 10), fill=(255, 252, 224, 255))
    atlas.paste(sp_img, (48, 0))
    rects["fx_harvest_sparkle"] = {"atlas": "ui.png", "rect": [48, 0, 16, 16], "world_size": [0.38, 0.38]}

    # 4. fx_rice_popup (32x32 at 72,0)
    rp_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    rpd = ImageDraw.Draw(rp_img)
    rpd.ellipse((3, 3, 29, 29), fill=(255, 232, 145, 110))
    for ox, oy in [(-4, 0), (0, -2), (4, 0)]:
        rpd.line((16 + ox, 24, 16 + ox * 2, 10 + oy), fill=(196, 144, 34, 255), width=3)
        rpd.ellipse((13 + ox * 2, 7 + oy, 19 + ox * 2, 14 + oy), fill=(250, 210, 72, 255))
    rpd.rectangle((11, 18, 21, 21), fill=(168, 86, 42, 255))
    atlas.paste(rp_img, (72, 0))
    rects["fx_rice_popup"] = {"atlas": "ui.png", "rect": [72, 0, 32, 32], "world_size": [0.75, 0.75]}

    # 5. bubble_talk_0..2 (32x28 at x=120, 160, 200)
    for dots in range(3):
        bx = 120 + dots * 40
        bub = Image.new("RGBA", (32, 28), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bub)
        bd.rounded_rectangle((2, 2, 30, 22), radius=6, fill=(248, 238, 210, 248), outline=(72, 46, 28, 255), width=2)
        bd.polygon([(13, 21), (19, 21), (16, 27)], fill=(248, 238, 210, 248))
        bd.line((13, 22, 16, 27), fill=(72, 46, 28, 255), width=2)
        bd.line((19, 22, 16, 27), fill=(72, 46, 28, 255), width=2)
        for d in range(dots + 1):
            dx = 9 + d * 6
            bd.ellipse((dx, 10, dx + 3, 13), fill=(88, 56, 32, 255))
        atlas.paste(bub, (bx, 0))
        rects[f"bubble_talk_{dots}"] = {"atlas": "ui.png", "rect": [bx, 0, 32, 28], "world_size": [0.95, 0.84]}

    # 6. Jiangnan parchment dialogue_box (480x96 at 16,48)
    dbox = Image.new("RGBA", (480, 96), (0, 0, 0, 0))
    dbd = ImageDraw.Draw(dbox)
    dbd.rounded_rectangle((0, 0, 479, 95), radius=8, fill=(62, 39, 25, 245))
    dbd.rounded_rectangle((3, 3, 476, 92), radius=6, fill=(201, 154, 73, 255))
    dbd.rounded_rectangle((6, 6, 473, 89), radius=4, fill=(245, 233, 206, 252))
    # Portrait recess on left
    dbd.rounded_rectangle((14, 14, 82, 82), radius=5, fill=(92, 60, 38, 255))
    dbd.rounded_rectangle((17, 17, 79, 79), radius=3, fill=(228, 212, 176, 255))
    # Speaker nameplate
    dbd.rounded_rectangle((96, 10, 156, 34), radius=4, fill=(112, 68, 38, 255), outline=(201, 154, 73, 255), width=1)
    f_name = _load_cjk_font(17)
    dbd.text((109, 13), "村长", font=f_name, fill=(255, 244, 214, 255))
    f_hint = _load_cjk_font(13)
    dbd.text((346, 70), "按 Space / E 继续", font=f_hint, fill=(138, 98, 56, 235))
    atlas.paste(dbox, (16, 48))
    rects["dialogue_box"] = {"atlas": "ui.png", "rect": [16, 48, 480, 96], "world_size": [15.0, 3.0]}

    # 7. Pre-rendered Chinese dialogue text strips (360x36 at y=168, 212, 256)
    lines = [
        "风栖村今春水暖，稻秧长势正旺，记得常来浇水呀！",
        "过了东边木桥便是茶亭，桃花正开得热闹，去歇歇脚吧。",
        "金黄稻穗垂下时就能挥镰采摘，丰收的滋味最甜哩！",
    ]
    for idx, text in enumerate(lines):
        strip = Image.new("RGBA", (360, 36), (0, 0, 0, 0))
        sd2 = ImageDraw.Draw(strip)
        font_sz = 19
        font = _load_cjk_font(font_sz)
        bbox = sd2.textbbox((0, 0), text, font=font)
        while bbox[2] - bbox[0] > 352 and font_sz > 13:
            font_sz -= 1
            font = _load_cjk_font(font_sz)
            bbox = sd2.textbbox((0, 0), text, font=font)
        ty = max(2, (36 - (bbox[3] - bbox[1])) // 2 - 2)
        sd2.text((5, ty + 1), text, font=font, fill=(255, 248, 232, 180))
        sd2.text((4, ty), text, font=font, fill=(51, 33, 20, 255))
        sy = 168 + idx * 44
        atlas.paste(strip, (16, sy))
        rects[f"dialogue_line_{idx}"] = {
            "atlas": "ui.png",
            "rect": [16, sy, 360, 36],
            "world_size": [11.25, 1.125],
        }

    out_path = out_dir / "ui.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def main() -> int:
    ap = argparse.ArgumentParser(description="Pack 风栖桃源 pixel-art atlases")
    ap.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    p_terrain, r_terrain = build_terrain_atlas(args.raw_dir, args.out_dir)
    p_struct, r_struct = build_structures_atlas(args.raw_dir, args.out_dir)
    p_props, r_props = build_props_atlas(args.raw_dir, args.out_dir)
    p_actors, r_actors = build_actors_atlas(args.raw_dir, args.out_dir)
    p_ui, r_ui = build_ui_atlas(args.out_dir)

    all_sprites = {}
    all_sprites.update(r_terrain)
    all_sprites.update(r_struct)
    all_sprites.update(r_props)
    all_sprites.update(r_actors)
    all_sprites.update(r_ui)

    manifest = {
        "schema": "windrest-haven.atlas-manifest/1",
        "tile_px": 32,
        "atlases": {
            p.name: {
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
                "size": list(Image.open(p).size),
            }
            for p in (p_terrain, p_struct, p_props, p_actors, p_ui)
        },
        "sprites": all_sprites,
    }
    mpath = args.out_dir / "atlas.manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Packed {len(all_sprites)} sprites into {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
