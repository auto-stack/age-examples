#!/usr/bin/env python3
"""HD (64x64 tile) pixel-art cutout and atlas packer for 《风栖桃源》 (WindRest Haven).

Combines deterministic Blob47 HD AutoTile terrains (`build_hd_autotiles.py`) with
front-facing 3/4 Nano Banana pixel sheets in `raw/` and preserved actor/nature sprites
into crisp RGBA8 PNG atlases + `atlas.manifest.json` under `games/windrest-haven/assets/`:
  - terrain_autotile.png (1536x2048) 64x64 12x4 Blob47 terrains + meadow/interior/cave tiles
  - terrain.png          (512x512)   HD shadows, lantern glow, reticle, petals, pixel digits
  - structures.png       (2048x1024) Front-facing 3/4 farmhouse, shop, forge, cave entrance & trees
  - props.png            (1024x1024) Horizontal bridges, interiors, 4 crops x 3 stages, monsters
  - actors.png           (1024x512)  Protagonist 4-dir + actions, Elder, Su, Shi, Liu NPCs
  - ui.png               (1024x1024) Dialogue chrome, 1-9 Hotbar, 27-slot Backpack & 16 HD item icons
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import deque
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import build_hd_autotiles

DEFAULT_RAW = Path(__file__).resolve().parents[1] / "raw"
ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _is_magenta_bg(r: int, g: int, b: int, bg_rgb: tuple[int, int, int]) -> bool:
    dr = abs(r - bg_rgb[0])
    dg = abs(g - bg_rgb[1])
    db = abs(b - bg_rgb[2])
    if dr + dg + db < 150:
        return True
    # Catch JPEG-compressed bright magenta & lavender halo near lantern/smoke edges
    if r > 155 and b > 140 and g < 120 and (r - g) > 55 and (b - g) > 40:
        return True
    return False


def chroma_cutout(crop_img: Image.Image) -> Image.Image:
    """Flood-fill magenta removal + enclosed hole cleanup + magenta edge despill."""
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
        if a < 16 or _is_magenta_bg(r, g, b, bg_rgb):
            bg_mask[y, x] = True
            if y > 0 and not visited[y - 1, x]:
                q.append((y - 1, x))
            if y + 1 < h and not visited[y + 1, x]:
                q.append((y + 1, x))
            if x > 0 and not visited[y, x - 1]:
                q.append((y, x - 1))
            if x + 1 < w and not visited[y, x + 1]:
                q.append((y, x + 1))

    r_arr = rgba[:, :, 0].astype(np.int32)
    g_arr = rgba[:, :, 1].astype(np.int32)
    b_arr = rgba[:, :, 2].astype(np.int32)
    enclosed_magenta = (
        (r_arr > 155)
        & (b_arr > 130)
        & (g_arr < 115)
        & ((r_arr - g_arr) > 60)
        & ((b_arr - g_arr) > 45)
        & (b_arr > 0.62 * r_arr)
    )
    bg_mask |= enclosed_magenta
    rgba[bg_mask] = (0, 0, 0, 0)

    # Clear residual magenta fringe on silhouette pixels bordering transparent background
    fg = ~bg_mask
    fringe = (
        fg
        & (r_arr > g_arr + 26)
        & (b_arr > g_arr + 22)
        & (r_arr > 110)
        & (b_arr > 100)
    )
    if np.any(fringe):
        # Despill: pull R and B down toward green + dark warm outline tone on fringe
        adj = np.where(fringe)
        rgba[adj[0], adj[1], 0] = np.minimum(rgba[adj[0], adj[1], 0], np.clip(g_arr[adj] + 18, 0, 255)).astype(np.uint8)
        rgba[adj[0], adj[1], 2] = np.minimum(rgba[adj[0], adj[1], 2], np.clip(g_arr[adj] + 14, 0, 255)).astype(np.uint8)

    ys, xs = np.where(rgba[:, :, 3] > 0)
    if len(xs) == 0:
        return Image.new("RGBA", (8, 8), (0, 0, 0, 0))
    return Image.fromarray(rgba[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1], "RGBA")


def fit_pixel_sprite(cutout: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Scale cutout to target pixel size (preserving hard pixel edges) bottom-centered."""
    scale = min(target_w / max(1, cutout.width), target_h / max(1, cutout.height))
    nw = max(1, int(round(cutout.width * scale)))
    nh = max(1, int(round(cutout.height * scale)))
    resized = cutout.resize((nw, nh), Image.Resampling.BILINEAR)
    arr = np.array(resized, dtype=np.uint8)
    arr[:, :, 3] = np.where(arr[:, :, 3] >= 112, 255, 0).astype(np.uint8)
    clean = Image.fromarray(arr, "RGBA")
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    canvas.paste(clean, ((target_w - nw) // 2, target_h - nh), clean)
    return canvas


def load_preserved(raw_dir: Path, name: str, scale2x: bool = True) -> Image.Image:
    im = Image.open(raw_dir / "preserved" / f"{name}.png").convert("RGBA")
    if scale2x:
        return im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST)
    return im


def make_unripe_berry_stage2(ripe_img: Image.Image) -> Image.Image:
    """Turn pink ripe berries on `crop_berry_3` into green leaf-buds for stage 2."""
    arr = np.array(ripe_img, dtype=np.uint8)
    r, g, b, a = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2], arr[:, :, 3]
    is_pink = (a > 0) & (r > g + 25) & (r > 165)
    arr[is_pink, 0] = 112
    arr[is_pink, 1] = 178
    arr[is_pink, 2] = 74
    return Image.fromarray(arr, "RGBA")


def build_terrain_fx_atlas(out_dir: Path) -> tuple[Path, dict]:
    """512x512 FX & pixel digit atlas paired with `terrain_autotile.png`."""
    atlas = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    # 1. Contact shadow_oval (64x64)
    sh = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse((6, 16, 58, 48), fill=(22, 28, 18, 95))
    sd.ellipse((12, 20, 52, 44), fill=(18, 24, 15, 125))
    atlas.paste(sh, (0, 0))
    rects["shadow_oval"] = {"atlas": "terrain.png", "rect": [0, 0, 64, 64], "world_size": [1.0, 1.0]}

    # 2. Lantern warm amber glow (128x128 at 64,0)
    glow = np.zeros((128, 128, 4), dtype=np.uint8)
    yy, xx = np.mgrid[0:128, 0:128]
    dist = np.sqrt((xx - 63.5) ** 2 + (yy - 63.5) ** 2) / 63.5
    falloff = np.clip(1.0 - dist, 0.0, 1.0) ** 2.1
    glow[:, :, 0] = 255
    glow[:, :, 1] = 178
    glow[:, :, 2] = 78
    glow[:, :, 3] = np.clip(falloff * 150, 0, 255).astype(np.uint8)
    atlas.paste(Image.fromarray(glow, "RGBA"), (64, 0))
    rects["lantern_glow"] = {"atlas": "terrain.png", "rect": [64, 0, 128, 128], "world_size": [2.2, 2.2]}

    # 3. Golden 4-corner selection reticle (64x64 at 192,0)
    ret = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    rd = ImageDraw.Draw(ret)
    gold = (255, 224, 96, 240)
    outline = (92, 54, 16, 225)
    for cx, cy, sx, sy in [(2, 2, 1, 1), (61, 2, -1, 1), (2, 61, 1, -1), (61, 61, -1, -1)]:
        for d in range(16):
            for t in range(4):
                col = gold if t < 3 else outline
                rd.point((cx + sx * d, cy + sy * t), fill=col)
                rd.point((cx + sx * t, cy + sy * d), fill=col)
    atlas.paste(ret, (192, 0))
    rects["target_reticle"] = {"atlas": "terrain.png", "rect": [192, 0, 64, 64], "world_size": [1.0, 1.0]}

    # 4. Falling peach petal (24x24 at 264,0)
    pet = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    pd = ImageDraw.Draw(pet)
    pd.ellipse((5, 7, 18, 16), fill=(255, 188, 188, 225))
    pd.ellipse((7, 9, 14, 14), fill=(255, 228, 228, 245))
    atlas.paste(pet, (264, 0))
    rects["petal"] = {"atlas": "terrain.png", "rect": [264, 0, 24, 24], "world_size": [0.28, 0.28]}

    # 5. Solid tint pixel (16x16 at 296,0)
    solid = Image.new("RGBA", (16, 16), (255, 255, 255, 255))
    atlas.paste(solid, (296, 0))
    rects["solid_white"] = {"atlas": "terrain.png", "rect": [296, 0, 16, 16], "world_size": [1.0, 1.0]}

    # 6. Pixel digits 0..9 (24x24 at row y=144)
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
        glyph = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
        gd = ImageDraw.Draw(glyph)
        pat = font_5x7[str(d)]
        # Dark outline pass
        for ry, row_s in enumerate(pat):
            for rx, ch in enumerate(row_s):
                if ch == "1":
                    for ox, oy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
                        gd.rectangle(
                            (4 + rx * 3 + ox, 2 + ry * 3 + oy, 6 + rx * 3 + ox, 4 + ry * 3 + oy),
                            fill=(44, 26, 16, 235),
                        )
        for ry, row_s in enumerate(pat):
            for rx, ch in enumerate(row_s):
                if ch == "1":
                    gd.rectangle((4 + rx * 3, 2 + ry * 3, 6 + rx * 3, 4 + ry * 3), fill=(255, 248, 224, 255))
        gx = d * 24
        gy = 144
        atlas.paste(glyph, (gx, gy))
        rects[f"digit_{d}"] = {"atlas": "terrain.png", "rect": [gx, gy, 24, 24], "world_size": [0.32, 0.32]}

    out_path = out_dir / "terrain.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def build_structures_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (2048, 1024), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    bs = Image.open(raw_dir / "buildings_front_3q.png").convert("RGBA")
    bw, bh = bs.size
    hw, hh = bw // 2, bh // 2

    farmhouse = fit_pixel_sprite(chroma_cutout(bs.crop((0, 0, hw, hh))), 448, 416)
    shop_building = fit_pixel_sprite(chroma_cutout(bs.crop((hw, 0, bw, hh))), 448, 416)
    forge_building = fit_pixel_sprite(chroma_cutout(bs.crop((0, hh, hw, bh))), 384, 352)
    cave_entrance = fit_pixel_sprite(chroma_cutout(bs.crop((hw, hh, bw, bh))), 448, 384)

    willow = load_preserved(raw_dir, "willow", scale2x=True)
    peach = load_preserved(raw_dir, "peach_tree", scale2x=True)
    bamboo = load_preserved(raw_dir, "bamboo", scale2x=True)
    bush = load_preserved(raw_dir, "bush", scale2x=True)

    placements = [
        ("farmhouse", farmhouse, 0, 0, [7.0, 6.5]),
        ("shop_building", shop_building, 464, 0, [7.0, 6.5]),
        ("forge_building", forge_building, 928, 0, [6.0, 5.5]),
        ("cave_entrance", cave_entrance, 1328, 0, [7.0, 6.0]),
        ("willow", willow, 0, 448, [4.0, 4.5]),
        ("peach_tree", peach, 272, 448, [4.0, 4.5]),
        ("bamboo", bamboo, 544, 448, [3.0, 4.0]),
        ("bush", bush, 752, 448, [2.0, 1.625]),
    ]
    for name, img, x, y, wsize in placements:
        atlas.paste(img, (x, y))
        rects[name] = {
            "atlas": "structures.png",
            "rect": [x, y, img.width, img.height],
            "world_size": wsize,
        }
    rects["teahouse"] = dict(rects["shop_building"])

    out_path = out_dir / "structures.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def build_props_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    b_sheet = Image.open(raw_dir / "bridges_interior_front_3q.png").convert("RGBA")
    bw, bh = b_sheet.size
    bcw, bch = bw // 3, bh // 3

    def cut_b(gx: int, gy: int, tw: int, th: int) -> Image.Image:
        cell = b_sheet.crop((gx * bcw, gy * bch, (gx + 1) * bcw, (gy + 1) * bch))
        return fit_pixel_sprite(chroma_cutout(cell), tw, th)

    c_sheet = Image.open(raw_dir / "crops_npcs_enemies_icons_hd.png").convert("RGBA")
    cw, ch = c_sheet.size
    ccw, cch = cw // 4, ch // 4

    def cut_c(gx: int, gy: int, tw: int, th: int) -> Image.Image:
        cell = c_sheet.crop((gx * ccw, gy * cch, (gx + 1) * ccw, (gy + 1) * cch))
        return fit_pixel_sprite(chroma_cutout(cell), tw, th)

    crop_berry_3 = cut_c(3, 1, 96, 104)
    crop_berry_2 = make_unripe_berry_stage2(crop_berry_3)

    items = [
        ("bridge_wood", cut_b(0, 0, 256, 160), [4.0, 2.5]),
        ("bridge_stone", cut_b(1, 0, 256, 160), [4.0, 2.5]),
        ("shipping_bin", cut_b(2, 0, 112, 104), [1.75, 1.625]),
        ("bed", cut_b(0, 1, 128, 160), [2.0, 2.5]),
        ("rice_mill", cut_b(1, 1, 144, 144), [2.25, 2.25]),
        ("shop_counter", cut_b(2, 1, 192, 112), [3.0, 1.75]),
        ("table_rug", cut_b(0, 2, 160, 128), [2.5, 2.0]),
        ("shelf", cut_b(1, 2, 112, 144), [1.75, 2.25]),
        ("ore_vein", cut_b(2, 2, 96, 96), [1.5, 1.5]),
        ("fence_h", cut_c(0, 2, 96, 72), [1.5, 1.125]),
        ("chest", cut_c(3, 3, 84, 84), [1.3, 1.3]),
        ("well", load_preserved(raw_dir, "well", scale2x=True), [2.25, 2.625]),
        ("lantern_post", load_preserved(raw_dir, "lantern_post", scale2x=True), [1.5, 2.5]),
        ("haystack", load_preserved(raw_dir, "haystack", scale2x=True), [2.0, 1.75]),
        ("jars_bucket", load_preserved(raw_dir, "jars_bucket", scale2x=True), [1.75, 1.625]),
        ("crop_rice_1", load_preserved(raw_dir, "crop_sprout", scale2x=True), [1.25, 1.25]),
        ("crop_rice_2", load_preserved(raw_dir, "crop_leaf", scale2x=True), [1.375, 1.5]),
        ("crop_rice_3", load_preserved(raw_dir, "crop_ripe", scale2x=True), [1.5, 1.625]),
        ("crop_tea_1", cut_c(0, 0, 80, 80), [1.25, 1.25]),
        ("crop_tea_2", cut_c(1, 0, 88, 96), [1.375, 1.5]),
        ("crop_tea_3", cut_c(2, 0, 96, 104), [1.5, 1.625]),
        ("crop_radish_1", cut_c(3, 0, 80, 80), [1.25, 1.25]),
        ("crop_radish_2", cut_c(0, 1, 88, 96), [1.375, 1.5]),
        ("crop_radish_3", cut_c(1, 1, 96, 104), [1.5, 1.625]),
        ("crop_berry_1", cut_c(2, 1, 80, 80), [1.25, 1.25]),
        ("crop_berry_2", crop_berry_2, [1.5, 1.625]),
        ("crop_berry_3", crop_berry_3, [1.5, 1.625]),
        ("enemy_moss_slime", cut_c(0, 3, 84, 84), [1.3, 1.3]),
        ("enemy_crystal_slime", cut_c(1, 3, 84, 84), [1.3, 1.3]),
        ("enemy_cave_bat", cut_c(2, 3, 88, 88), [1.375, 1.375]),
    ]

    x_cursor = 0
    y_cursor = 0
    row_h = 0
    for name, img, wsize in items:
        tw, th = img.width, img.height
        if x_cursor + tw > 1024:
            x_cursor = 0
            y_cursor += row_h + 10
            row_h = 0
        atlas.paste(img, (x_cursor, y_cursor))
        rects[name] = {
            "atlas": "props.png",
            "rect": [x_cursor, y_cursor, tw, th],
            "world_size": wsize,
        }
        x_cursor += tw + 10
        row_h = max(row_h, th)

    # Compatibility aliases
    rects["bridge"] = dict(rects["bridge_wood"])
    rects["crop_sprout"] = dict(rects["crop_rice_1"])
    rects["crop_leaf"] = dict(rects["crop_rice_2"])
    rects["crop_ripe"] = dict(rects["crop_rice_3"])

    out_path = out_dir / "props.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def build_actors_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (1024, 512), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    actor_keys = [
        "farmer_s_0", "farmer_s_1", "farmer_s_2",
        "farmer_n_0", "farmer_n_1", "farmer_n_2",
        "farmer_e_0", "farmer_e_1", "farmer_e_2",
        "elder_s_0",
        "farmer_plant_0", "farmer_plant_1",
        "farmer_water_0", "farmer_water_1",
        "farmer_harvest_0", "farmer_harvest_1",
        "farmer_talk_0", "farmer_talk_1",
        "elder_talk_0", "elder_talk_1",
    ]
    frames: list[tuple[str, Image.Image]] = [
        (k, load_preserved(raw_dir, k, scale2x=True)) for k in actor_keys
    ]

    c_sheet = Image.open(raw_dir / "crops_npcs_enemies_icons_hd.png").convert("RGBA")
    cw, ch = c_sheet.size
    ccw, cch = cw // 4, ch // 4
    for name, gx, gy in [
        ("npc_merchant_su", 1, 2),
        ("npc_blacksmith_shi", 2, 2),
        ("npc_herbalist_liu", 3, 2),
    ]:
        cell = c_sheet.crop((gx * ccw, gy * cch, (gx + 1) * ccw, (gy + 1) * cch))
        img = fit_pixel_sprite(chroma_cutout(cell), 104, 120)
        frames.append((name, img))

    for i, (name, img) in enumerate(frames):
        col = i % 9
        row = i // 9
        x, y = col * 112, row * 128
        atlas.paste(img, (x, y))
        rects[name] = {
            "atlas": "actors.png",
            "rect": [x, y, img.width, img.height],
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


def build_ui_atlas(raw_dir: Path, out_dir: Path) -> tuple[Path, dict]:
    atlas = Image.new("RGBA", (1024, 1024), (0, 0, 0, 0))
    rects: dict[str, dict] = {}

    # 1. FX sprites (2x HD)
    seed_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    sd = ImageDraw.Draw(seed_img)
    sd.ellipse((8, 6, 24, 26), fill=(116, 68, 22, 255))
    sd.ellipse((10, 8, 22, 24), fill=(245, 200, 72, 255))
    sd.ellipse((12, 10, 18, 16), fill=(255, 240, 165, 255))
    atlas.paste(seed_img, (0, 0))
    rects["fx_seed"] = {"atlas": "ui.png", "rect": [0, 0, 32, 32], "world_size": [0.30, 0.30]}

    drop_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    dd = ImageDraw.Draw(drop_img)
    dd.polygon([(16, 4), (26, 18), (16, 28), (6, 18)], fill=(38, 128, 188, 255))
    dd.ellipse((8, 12, 24, 28), fill=(96, 198, 245, 255))
    dd.ellipse((12, 16, 18, 22), fill=(232, 252, 255, 255))
    atlas.paste(drop_img, (40, 0))
    rects["fx_water_drop"] = {"atlas": "ui.png", "rect": [40, 0, 32, 32], "world_size": [0.32, 0.32]}

    sp_img = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    spd = ImageDraw.Draw(sp_img)
    spd.polygon([(16, 2), (20, 12), (30, 16), (20, 20), (16, 30), (12, 20), (2, 16), (12, 12)], fill=(255, 215, 85, 255))
    spd.ellipse((12, 12, 20, 20), fill=(255, 252, 224, 255))
    atlas.paste(sp_img, (80, 0))
    rects["fx_harvest_sparkle"] = {"atlas": "ui.png", "rect": [80, 0, 32, 32], "world_size": [0.38, 0.38]}

    rp_img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    rpd = ImageDraw.Draw(rp_img)
    rpd.ellipse((6, 6, 58, 58), fill=(255, 232, 145, 110))
    for ox, oy in [(-8, 0), (0, -4), (8, 0)]:
        rpd.line((32 + ox, 48, 32 + ox * 2, 20 + oy), fill=(196, 144, 34, 255), width=5)
        rpd.ellipse((26 + ox * 2, 14 + oy, 38 + ox * 2, 28 + oy), fill=(250, 210, 72, 255))
    rpd.rectangle((22, 36, 42, 42), fill=(168, 86, 42, 255))
    atlas.paste(rp_img, (120, 0))
    rects["fx_rice_popup"] = {"atlas": "ui.png", "rect": [120, 0, 64, 64], "world_size": [0.75, 0.75]}

    # 2. Talk bubbles (64x56)
    for dots in range(3):
        bx = 200 + dots * 72
        bub = Image.new("RGBA", (64, 56), (0, 0, 0, 0))
        bd = ImageDraw.Draw(bub)
        bd.rounded_rectangle((4, 4, 60, 44), radius=12, fill=(248, 238, 210, 248), outline=(72, 46, 28, 255), width=4)
        bd.polygon([(26, 42), (38, 42), (32, 54)], fill=(248, 238, 210, 248))
        bd.line((26, 43, 32, 54), fill=(72, 46, 28, 255), width=3)
        bd.line((38, 43, 32, 54), fill=(72, 46, 28, 255), width=3)
        for d in range(dots + 1):
            dx = 18 + d * 12
            bd.ellipse((dx, 20, dx + 6, 26), fill=(88, 56, 32, 255))
        atlas.paste(bub, (bx, 0))
        rects[f"bubble_talk_{dots}"] = {"atlas": "ui.png", "rect": [bx, 0, 64, 56], "world_size": [0.95, 0.84]}

    # 3. Dialogue box (960x192 at 16,64)
    dbox = Image.new("RGBA", (960, 192), (0, 0, 0, 0))
    dbd = ImageDraw.Draw(dbox)
    dbd.rounded_rectangle((0, 0, 959, 191), radius=16, fill=(62, 39, 25, 246))
    dbd.rounded_rectangle((6, 6, 953, 185), radius=12, fill=(201, 154, 73, 255))
    dbd.rounded_rectangle((12, 12, 947, 179), radius=8, fill=(245, 233, 206, 252))
    dbd.rounded_rectangle((28, 28, 164, 164), radius=10, fill=(92, 60, 38, 255))
    dbd.rounded_rectangle((34, 34, 158, 158), radius=6, fill=(228, 212, 176, 255))
    dbd.rounded_rectangle((192, 20, 328, 68), radius=8, fill=(112, 68, 38, 255), outline=(201, 154, 73, 255), width=2)
    dbd.text((220, 26), "村长", font=_load_cjk_font(34), fill=(255, 244, 214, 255))
    dbd.text((680, 140), "按 Space / E 继续", font=_load_cjk_font(26), fill=(138, 98, 56, 240))
    atlas.paste(dbox, (16, 64))
    rects["dialogue_box"] = {"atlas": "ui.png", "rect": [16, 64, 960, 192], "world_size": [15.0, 3.0]}

    # 4. Dialogue strips (720x72 at y=268, 348, 428)
    lines = [
        "风栖村今春水暖，稻秧与茶苗长势正旺，记得常来浇水呀！",
        "过东边木桥便是青溪镇，杂货铺与铁匠铺里能买种子、打精矿呢。",
        "按数字键 1-9 切换随手栏，Tab 打开行囊，多栽几种作物试试看！",
    ]
    for idx, text in enumerate(lines):
        strip = Image.new("RGBA", (720, 72), (0, 0, 0, 0))
        sd2 = ImageDraw.Draw(strip)
        font_sz = 34
        font = _load_cjk_font(font_sz)
        bbox = sd2.textbbox((0, 0), text, font=font)
        while bbox[2] - bbox[0] > 704 and font_sz > 24:
            font_sz -= 2
            font = _load_cjk_font(font_sz)
            bbox = sd2.textbbox((0, 0), text, font=font)
        ty = max(4, (72 - (bbox[3] - bbox[1])) // 2 - 4)
        sd2.text((10, ty + 2), text, font=font, fill=(255, 248, 232, 180))
        sd2.text((8, ty), text, font=font, fill=(51, 33, 20, 255))
        sy = 268 + idx * 78
        atlas.paste(strip, (16, sy))
        rects[f"dialogue_line_{idx}"] = {
            "atlas": "ui.png",
            "rect": [16, sy, 720, 72],
            "world_size": [11.25, 1.125],
        }

    # 5. Stardew 1-9 Hotbar background (756x84 at 16, 512)
    hb = Image.new("RGBA", (756, 84), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hb)
    hd.rounded_rectangle((0, 0, 755, 83), radius=10, fill=(68, 40, 24, 242), outline=(36, 20, 12, 255), width=3)
    hd.rounded_rectangle((4, 4, 751, 79), radius=8, fill=(198, 144, 76, 255))
    hd.rounded_rectangle((8, 8, 747, 75), radius=6, fill=(138, 92, 48, 255))
    for s in range(9):
        sx = 14 + s * 81
        hd.rounded_rectangle((sx, 12, sx + 74, 72), radius=5, fill=(232, 204, 158, 245), outline=(104, 66, 36, 255), width=2)
    atlas.paste(hb, (16, 512))
    rects["hud_hotbar_bar"] = {"atlas": "ui.png", "rect": [16, 512, 756, 84], "world_size": [11.8, 1.31]}

    # 6. Hotbar active golden frame & swap cyan frame (82x82 at 780, 512 & 870, 512)
    for key, xoff, col_o, col_i in [
        ("hud_slot_active", 780, (255, 204, 48, 255), (255, 246, 176, 255)),
        ("hud_slot_cursor", 870, (64, 232, 224, 255), (205, 255, 250, 255)),
    ]:
        fr = Image.new("RGBA", (82, 82), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fr)
        fd.rounded_rectangle((2, 2, 79, 79), radius=7, outline=col_o, width=5)
        fd.rounded_rectangle((6, 6, 75, 75), radius=5, outline=col_i, width=2)
        atlas.paste(fr, (xoff, 512))
        rects[key] = {"atlas": "ui.png", "rect": [xoff, 512, 82, 82], "world_size": [1.28, 1.28]}

    # 7. Stardew 27-slot (3x9) Backpack Modal Panel (756x304 at 16, 610)
    bp = Image.new("RGBA", (756, 304), (0, 0, 0, 0))
    bpd = ImageDraw.Draw(bp)
    bpd.rounded_rectangle((0, 0, 755, 303), radius=14, fill=(64, 38, 22, 246), outline=(32, 18, 10, 255), width=3)
    bpd.rounded_rectangle((5, 5, 750, 298), radius=10, fill=(214, 166, 94, 255))
    bpd.rounded_rectangle((10, 10, 745, 293), radius=8, fill=(242, 226, 192, 252))
    bpd.rounded_rectangle((18, 16, 737, 52), radius=6, fill=(116, 72, 40, 255))
    bpd.text((34, 22), "行囊 BACKPACK (Tab 关闭 | 点击格子整理到 1-9 随手栏)", font=_load_cjk_font(22), fill=(255, 244, 212, 255))
    for r_idx in range(3):
        for s in range(9):
            sx = 14 + s * 81
            sy = 64 + r_idx * 74
            bpd.rounded_rectangle(
                (sx, sy, sx + 74, sy + 66),
                radius=5,
                fill=(226, 196, 148, 255),
                outline=(108, 68, 36, 255),
                width=2,
            )
    atlas.paste(bp, (16, 610))
    rects["hud_backpack_panel"] = {"atlas": "ui.png", "rect": [16, 610, 756, 304], "world_size": [11.8, 4.75]}

    # 8. Top-right HUD status badge (220x56 at 780, 610)
    badge = Image.new("RGBA", (220, 56), (0, 0, 0, 0))
    bgd = ImageDraw.Draw(badge)
    bgd.rounded_rectangle((0, 0, 219, 55), radius=10, fill=(62, 38, 22, 238), outline=(212, 166, 92, 255), width=3)
    bgd.rounded_rectangle((6, 6, 213, 49), radius=7, fill=(242, 226, 190, 248))
    bgd.ellipse((14, 14, 42, 42), fill=(242, 194, 48, 255), outline=(146, 96, 18, 255), width=2)
    bgd.text((22, 19), "G", font=_load_cjk_font(18), fill=(112, 66, 12, 255))
    atlas.paste(badge, (780, 610))
    rects["hud_top_badge"] = {"atlas": "ui.png", "rect": [780, 610, 220, 56], "world_size": [3.4, 0.88]}

    # 9. 16 HD 64x64 Inventory Item Icons from `icons_hd_16.png`
    icon_sheet = Image.open(raw_dir / "icons_hd_16.png").convert("RGBA")
    iw, ih = icon_sheet.size
    icw, ich = iw // 4, ih // 4
    icon_names = [
        ("icon_hoe", 0, 0),
        ("icon_watering_can", 1, 0),
        ("icon_pickaxe", 2, 0),
        ("icon_rice_seed", 3, 0),
        ("icon_tea_seed", 0, 1),
        ("icon_radish_seed", 1, 1),
        ("icon_berry_seed", 2, 1),
        ("icon_fresh_rice", 3, 1),
        ("icon_tea_leaf", 0, 2),
        ("icon_jade_radish", 1, 2),
        ("icon_peach_berry", 2, 2),
        ("icon_rice_cake", 3, 2),
        ("icon_spirit_ore", 0, 3),
        ("icon_spirit_ingot", 1, 3),
        ("icon_slime_gel", 2, 3),
        ("icon_milled_rice", 3, 3),
    ]
    for i, (name, gx, gy) in enumerate(icon_names):
        cell = icon_sheet.crop((gx * icw, gy * ich, (gx + 1) * icw, (gy + 1) * ich))
        icon = fit_pixel_sprite(chroma_cutout(cell), 64, 64)
        ix = (i % 16) * 64
        iy = 936
        atlas.paste(icon, (ix, iy))
        rects[name] = {"atlas": "ui.png", "rect": [ix, iy, 64, 64], "world_size": [0.9, 0.9]}

    out_path = out_dir / "ui.png"
    atlas.save(out_path, "PNG")
    return out_path, rects


def main() -> int:
    ap = argparse.ArgumentParser(description="Pack 风栖桃源 HD pixel-art atlases")
    ap.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW)
    ap.add_argument("--out-dir", type=Path, default=ASSETS_DIR)
    args = ap.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    auto_out = build_hd_autotiles.build_all()
    p_terrain_auto = args.out_dir / "terrain_autotile.png"
    p_terrain, r_terrain = build_terrain_fx_atlas(args.out_dir)
    p_struct, r_struct = build_structures_atlas(args.raw_dir, args.out_dir)
    p_props, r_props = build_props_atlas(args.raw_dir, args.out_dir)
    p_actors, r_actors = build_actors_atlas(args.raw_dir, args.out_dir)
    p_ui, r_ui = build_ui_atlas(args.raw_dir, args.out_dir)

    all_sprites = {}
    all_sprites.update(auto_out["sprites"])
    all_sprites.update(r_terrain)
    all_sprites.update(r_struct)
    all_sprites.update(r_props)
    all_sprites.update(r_actors)
    all_sprites.update(r_ui)

    manifest = {
        "schema": "windrest-haven.atlas-manifest/1",
        "tile_px": 64,
        "atlases": {
            p.name: {
                "sha256": sha256_file(p),
                "bytes": p.stat().st_size,
                "size": list(Image.open(p).size),
            }
            for p in (p_terrain_auto, p_terrain, p_struct, p_props, p_actors, p_ui)
        },
        "sprites": all_sprites,
    }
    mpath = args.out_dir / "atlas.manifest.json"
    mpath.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Packed {len(all_sprites)} sprites into {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
