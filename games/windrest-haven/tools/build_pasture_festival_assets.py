#!/usr/bin/env python3
"""High-craft Jiangnan HD pixel-art atlas generator for WindRest Haven W2D-24
(`bamboo_pasture` livestock & artisan workshop + `cottage` kitchen hearth +
`moon_festival` lantern fair plaza).

Outputs:
  - assets/pasture_festival.png (1024x512 RGBA)
  - assets/pasture_festival.json (sprite rects + atlas size)
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from PIL import Image, ImageDraw

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"


def _pbox(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, fill, outline=None) -> None:
    if outline is not None:
        draw.rectangle([x, y, x + w - 1, y + h - 1], fill=fill, outline=outline)
    else:
        draw.rectangle([x, y, x + w - 1, y + h - 1], fill=fill)


def _draw_hen(img: Image.Image, ox: int, oy: int, step: int) -> None:
    d = ImageDraw.Draw(img)
    out = (44, 30, 26, 255)
    cream = (248, 240, 224, 255)
    shade = (212, 198, 176, 255)
    comb = (218, 56, 52, 255)
    beak = (242, 178, 56, 255)
    dy = -2 if step else 0
    # Ground shadow
    d.ellipse([ox + 16, oy + 50, ox + 48, oy + 58], fill=(24, 28, 24, 110))
    # Tail feathers
    d.polygon([(ox + 14, oy + 32 + dy), (ox + 22, oy + 24 + dy), (ox + 24, oy + 38 + dy)], fill=shade, outline=out)
    # Round plump body
    d.ellipse([ox + 18, oy + 26 + dy, ox + 48, oy + 49 + dy], fill=cream, outline=out)
    d.arc([ox + 20, oy + 30 + dy, ox + 46, oy + 48 + dy], 10, 170, fill=shade, width=3)
    # Wing feather
    d.ellipse([ox + 23, oy + 31 + dy, ox + 37, oy + 42 + dy], fill=shade, outline=out)
    # Head & comb
    d.ellipse([ox + 34, oy + 14 + dy, ox + 50, oy + 30 + dy], fill=cream, outline=out)
    d.rectangle([ox + 39, oy + 9 + dy, ox + 46, oy + 15 + dy], fill=comb, outline=out)
    d.rectangle([ox + 42, oy + 12 + dy, ox + 48, oy + 16 + dy], fill=comb)
    # Eye & beak
    d.rectangle([ox + 44, oy + 19 + dy, ox + 46, oy + 21 + dy], fill=out)
    d.polygon([(ox + 49, oy + 20 + dy), (ox + 55, oy + 22 + dy), (ox + 49, oy + 25 + dy)], fill=beak, outline=out)
    # Legs
    lx_a = 28 - (2 if step else 0)
    lx_b = 38 + (2 if step else 0)
    d.line([(ox + lx_a, oy + 48 + dy), (ox + lx_a, oy + 54)], fill=beak, width=2)
    d.line([(ox + lx_b, oy + 48 + dy), (ox + lx_b, oy + 54)], fill=beak, width=2)


def _draw_duck(img: Image.Image, ox: int, oy: int, step: int) -> None:
    d = ImageDraw.Draw(img)
    out = (30, 42, 46, 255)
    body = (242, 245, 240, 255)
    wing = (196, 212, 214, 255)
    head_emerald = (42, 134, 108, 255)
    bill = (242, 166, 48, 255)
    dy = -2 if step else 0
    d.ellipse([ox + 15, oy + 50, ox + 49, oy + 58], fill=(24, 28, 24, 110))
    d.ellipse([ox + 15, oy + 28 + dy, ox + 46, oy + 49 + dy], fill=body, outline=out)
    d.ellipse([ox + 21, oy + 31 + dy, ox + 38, oy + 42 + dy], fill=wing, outline=out)
    # Neck ring + emerald head
    d.ellipse([ox + 34, oy + 13 + dy, ox + 50, oy + 29 + dy], fill=head_emerald, outline=out)
    d.rectangle([ox + 36, oy + 27 + dy, ox + 45, oy + 30 + dy], fill=body)
    d.rectangle([ox + 43, oy + 18 + dy, ox + 45, oy + 20 + dy], fill=(255, 255, 255, 255))
    d.rectangle([ox + 44, oy + 19 + dy, ox + 45, oy + 20 + dy], fill=out)
    # Duck flat bill
    d.rounded_rectangle([ox + 48, oy + 20 + dy, ox + 57, oy + 25 + dy], radius=2, fill=bill, outline=out)
    # Webbed feet
    d.rectangle([ox + 26, oy + 48 + dy, ox + 30, oy + 55], fill=bill, outline=out)
    d.rectangle([ox + 36 + (3 if step else 0), oy + 48 + dy, ox + 40 + (3 if step else 0), oy + 55], fill=bill, outline=out)


def _draw_cow(img: Image.Image, ox: int, oy: int, step: int) -> None:
    d = ImageDraw.Draw(img)
    out = (38, 28, 26, 255)
    white = (246, 242, 234, 255)
    spot = (56, 48, 46, 255)
    muzzle = (242, 186, 178, 255)
    horn = (224, 198, 138, 255)
    bell = (238, 196, 62, 255)
    dy = -2 if step else 0
    d.ellipse([ox + 10, oy + 52, ox + 54, oy + 60], fill=(24, 28, 24, 120))
    # Tail
    d.line([(ox + 12, oy + 30 + dy), (ox + 7, oy + 42 + dy)], fill=out, width=2)
    d.ellipse([ox + 5, oy + 41 + dy, ox + 10, oy + 46 + dy], fill=spot)
    # Torso
    d.rounded_rectangle([ox + 12, oy + 24 + dy, ox + 48, oy + 47 + dy], radius=7, fill=white, outline=out)
    # Spots
    d.ellipse([ox + 16, oy + 27 + dy, ox + 27, oy + 37 + dy], fill=spot)
    d.ellipse([ox + 30, oy + 33 + dy, ox + 41, oy + 43 + dy], fill=spot)
    # Head + horns + muzzle + gold collar bell
    d.rounded_rectangle([ox + 40, oy + 14 + dy, ox + 58, oy + 34 + dy], radius=5, fill=white, outline=out)
    d.polygon([(ox + 42, oy + 14 + dy), (ox + 39, oy + 8 + dy), (ox + 45, oy + 13 + dy)], fill=horn, outline=out)
    d.polygon([(ox + 55, oy + 14 + dy), (ox + 58, oy + 8 + dy), (ox + 52, oy + 13 + dy)], fill=horn, outline=out)
    d.rounded_rectangle([ox + 43, oy + 26 + dy, ox + 57, oy + 35 + dy], radius=4, fill=muzzle, outline=out)
    d.rectangle([ox + 45, oy + 19 + dy, ox + 47, oy + 21 + dy], fill=out)
    d.rectangle([ox + 53, oy + 19 + dy, ox + 55, oy + 21 + dy], fill=out)
    d.ellipse([ox + 41, oy + 34 + dy, ox + 46, oy + 39 + dy], fill=bell, outline=out)
    # 4 legs
    off = 2 if step else -1
    for lx, shift in [(16, off), (24, -off), (35, off), (43, -off)]:
        d.rectangle([ox + lx, oy + 46 + dy, ox + lx + 4, oy + 55 + shift // 2], fill=white, outline=out)
        d.rectangle([ox + lx, oy + 52 + shift // 2, ox + lx + 4, oy + 55 + shift // 2], fill=spot)


def _draw_cheese_press(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (44, 30, 22, 255)
    wood = (164, 110, 66, 255)
    wood_hi = (198, 144, 92, 255)
    iron = (94, 102, 114, 255)
    cheese = (248, 212, 86, 255)
    d.ellipse([ox + 12, oy + 52, ox + 52, oy + 60], fill=(20, 24, 20, 110))
    _pbox(d, ox + 16, oy + 24, 32, 32, wood, out)
    _pbox(d, ox + 18, oy + 26, 28, 6, wood_hi)
    # Cheese drum inside frame
    _pbox(d, ox + 21, oy + 34, 22, 14, cheese, out)
    # Iron screw & press wheel on top
    _pbox(d, ox + 29, oy + 12, 6, 14, iron, out)
    _pbox(d, ox + 18, oy + 8, 28, 5, iron, out)
    _pbox(d, ox + 16, oy + 50, 32, 6, (124, 78, 44, 255), out)


def _draw_tea_roaster(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (36, 28, 28, 255)
    stone = (122, 128, 136, 255)
    stone_dk = (86, 92, 100, 255)
    brass = (212, 166, 72, 255)
    tea = (72, 148, 86, 255)
    ember = (242, 118, 48, 255)
    d.ellipse([ox + 11, oy + 52, ox + 53, oy + 60], fill=(20, 24, 20, 110))
    _pbox(d, ox + 14, oy + 24, 36, 32, stone, out)
    _pbox(d, ox + 16, oy + 40, 32, 14, stone_dk)
    # Glowing ember firebox
    d.ellipse([ox + 24, oy + 42, ox + 40, oy + 53], fill=ember, outline=out)
    # Brass wok pan filled with green tea leaves
    d.ellipse([ox + 13, oy + 14, ox + 51, oy + 28], fill=brass, outline=out)
    d.ellipse([ox + 17, oy + 16, ox + 47, oy + 25], fill=tea)
    # Steam wisps
    d.arc([ox + 24, oy + 5, ox + 32, oy + 15], 90, 270, fill=(235, 244, 242, 210), width=2)
    d.arc([ox + 34, oy + 4, ox + 42, oy + 14], 90, 270, fill=(235, 244, 242, 210), width=2)


def _draw_mayo_maker(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (40, 32, 26, 255)
    copper = (198, 126, 78, 255)
    cream = (250, 234, 166, 255)
    slate = (92, 98, 110, 255)
    d.ellipse([ox + 13, oy + 52, ox + 51, oy + 60], fill=(20, 24, 20, 110))
    _pbox(d, ox + 18, oy + 22, 28, 34, copper, out)
    _pbox(d, ox + 22, oy + 26, 20, 14, cream, out)
    _pbox(d, ox + 16, oy + 16, 32, 6, slate, out)
    _pbox(d, ox + 28, oy + 8, 8, 8, (238, 196, 62, 255), out)


def _draw_kitchen_hearth(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (40, 26, 22, 255)
    brick = (168, 92, 74, 255)
    brick_hi = (196, 116, 94, 255)
    pot = (66, 72, 82, 255)
    soup = (238, 168, 62, 255)
    d.ellipse([ox + 6, oy + 52, ox + 58, oy + 60], fill=(18, 20, 22, 120))
    _pbox(d, ox + 8, oy + 22, 48, 34, brick, out)
    _pbox(d, ox + 8, oy + 19, 48, 5, brick_hi, out)
    # Chimney hood
    _pbox(d, ox + 18, oy + 4, 28, 15, (112, 114, 124, 255), out)
    # Firebox
    d.ellipse([ox + 22, oy + 39, ox + 42, oy + 53], fill=(244, 128, 44, 255), outline=out)
    # Simmering iron pot on top
    d.ellipse([ox + 21, oy + 14, ox + 43, oy + 26], fill=pot, outline=out)
    d.ellipse([ox + 24, oy + 16, ox + 40, oy + 22], fill=soup)


def _draw_pasture_barn(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (42, 24, 22, 255)
    barn_red = (166, 68, 54, 255)
    barn_shade = (128, 48, 40, 255)
    timber = (232, 212, 178, 255)
    roof = (74, 112, 82, 255)
    roof_hi = (98, 142, 102, 255)
    # Ground shadow
    d.ellipse([ox + 8, oy + 138, ox + 184, oy + 156], fill=(20, 24, 20, 120))
    # Main barn walls
    _pbox(d, ox + 20, oy + 64, 152, 84, barn_red, out)
    _pbox(d, ox + 20, oy + 132, 152, 16, barn_shade, out)
    # Roof tiers (Jiangnan bamboo tile roof)
    d.polygon([(ox + 8, oy + 68), (ox + 42, oy + 22), (ox + 150, oy + 22), (ox + 184, oy + 68)], fill=roof, outline=out)
    d.polygon([(ox + 20, oy + 58), (ox + 48, oy + 28), (ox + 144, oy + 28), (ox + 172, oy + 58)], fill=roof_hi)
    # Rib lines on roof
    for rx in range(28, 168, 14):
        d.line([(ox + rx, oy + 26), (ox + rx - 6 if rx < 96 else ox + rx + 6, oy + 64)], fill=(52, 84, 60, 255), width=2)
    # Hayloft circular window
    d.ellipse([ox + 80, oy + 36, ox + 112, oy + 60], fill=(238, 198, 96, 255), outline=out)
    d.line([(ox + 96, oy + 36), (ox + 96, oy + 60)], fill=out, width=2)
    d.line([(ox + 80, oy + 48), (ox + 112, oy + 48)], fill=out, width=2)
    # Timber framing & open double doors
    _pbox(d, ox + 66, oy + 82, 60, 66, timber, out)
    _pbox(d, ox + 72, oy + 88, 22, 60, (124, 78, 44, 255), out)
    _pbox(d, ox + 98, oy + 88, 22, 60, (124, 78, 44, 255), out)
    d.line([(ox + 72, oy + 88), (ox + 94, oy + 148)], fill=timber, width=2)
    d.line([(ox + 94, oy + 88), (ox + 72, oy + 148)], fill=timber, width=2)
    d.line([(ox + 98, oy + 88), (ox + 120, oy + 148)], fill=timber, width=2)
    d.line([(ox + 120, oy + 88), (ox + 98, oy + 148)], fill=timber, width=2)
    # Signboard
    _pbox(d, ox + 32, oy + 86, 24, 20, (244, 228, 184, 255), out)
    _pbox(d, ox + 136, oy + 86, 24, 20, (244, 228, 184, 255), out)


def _draw_hay_trough(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (44, 30, 20, 255)
    wood = (156, 102, 58, 255)
    hay = (236, 202, 82, 255)
    hay_hi = (248, 226, 128, 255)
    d.ellipse([ox + 8, oy + 48, ox + 88, oy + 58], fill=(20, 24, 20, 110))
    _pbox(d, ox + 10, oy + 24, 76, 28, wood, out)
    _pbox(d, ox + 14, oy + 18, 68, 14, hay, out)
    for hx in range(18, 76, 10):
        d.line([(ox + hx, oy + 18), (ox + hx + 5, oy + 29)], fill=hay_hi, width=2)


def _draw_festival_arch(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (42, 20, 20, 255)
    vermilion = (186, 46, 44, 255)
    gold = (244, 198, 72, 255)
    tile_roof = (58, 76, 98, 255)
    lantern = (248, 96, 48, 255)
    # Pillars
    _pbox(d, ox + 30, oy + 36, 18, 86, vermilion, out)
    _pbox(d, ox + 176, oy + 36, 18, 86, vermilion, out)
    _pbox(d, ox + 26, oy + 112, 26, 12, (124, 128, 138, 255), out)
    _pbox(d, ox + 172, oy + 112, 26, 12, (124, 128, 138, 255), out)
    # Crossbeam & gold plaque
    _pbox(d, ox + 22, oy + 32, 180, 16, vermilion, out)
    _pbox(d, ox + 78, oy + 30, 68, 20, (54, 34, 34, 255), gold)
    _pbox(d, ox + 84, oy + 35, 56, 10, gold)
    # Swept eaves roof
    d.polygon([(ox + 6, oy + 34), (ox + 28, oy + 10), (ox + 196, oy + 10), (ox + 218, oy + 34)], fill=tile_roof, outline=out)
    _pbox(d, ox + 52, oy + 4, 120, 8, gold, out)
    # Hanging lanterns
    for lx in [56, 112, 168]:
        d.line([(ox + lx, oy + 48), (ox + lx, oy + 58)], fill=gold, width=2)
        d.ellipse([ox + lx - 9, oy + 56, ox + lx + 9, oy + 76], fill=lantern, outline=out)
        d.ellipse([ox + lx - 4, oy + 60, ox + lx + 4, oy + 72], fill=(255, 224, 120, 255))


def _draw_festival_fair_table(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (44, 30, 22, 255)
    wood = (164, 108, 64, 255)
    cloth = (238, 222, 192, 255)
    d.ellipse([ox + 8, oy + 104, ox + 152, oy + 120], fill=(20, 24, 20, 120))
    _pbox(d, ox + 14, oy + 28, 132, 82, wood, out)
    _pbox(d, ox + 22, oy + 34, 116, 62, cloth, out)
    # 3x3 exhibition trays with colorful produce/fish/cheese/cakes
    colors = [
        (244, 196, 64, 255),
        (78, 184, 96, 255),
        (244, 244, 232, 255),
        (248, 166, 56, 255),
        (236, 94, 78, 255),
        (112, 196, 244, 255),
        (164, 112, 232, 255),
        (242, 212, 92, 255),
        (228, 118, 156, 255),
    ]
    idx = 0
    for gy in range(3):
        for gx in range(3):
            sx = ox + 30 + gx * 36
            sy = oy + 40 + gy * 18
            _pbox(d, sx, sy, 28, 14, (132, 88, 52, 255), out)
            d.ellipse([sx + 5, sy + 2, sx + 23, sy + 12], fill=colors[idx], outline=out)
            idx += 1


def _draw_festival_stall(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (44, 28, 22, 255)
    wood = (162, 108, 66, 255)
    d.ellipse([ox + 10, oy + 108, ox + 118, oy + 122], fill=(20, 24, 20, 115))
    # Canopy (red & cream stripes)
    for i in range(6):
        c = (212, 68, 56, 255) if i % 2 == 0 else (246, 234, 206, 255)
        _pbox(d, ox + 12 + i * 17, oy + 14, 18, 32, c, out)
    # Posts
    _pbox(d, ox + 16, oy + 46, 10, 66, wood, out)
    _pbox(d, ox + 102, oy + 46, 10, 66, wood, out)
    # Counter & goods
    _pbox(d, ox + 14, oy + 76, 100, 34, wood, out)
    for gx, col in [(28, (244, 198, 72, 255)), (54, (86, 182, 102, 255)), (80, (236, 98, 74, 255))]:
        d.ellipse([ox + gx, oy + 62, ox + gx + 18, oy + 78], fill=col, outline=out)


def _draw_fx_heart(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (92, 24, 42, 255)
    fill = (244, 88, 122, 255)
    d.polygon(
        [
            (ox + 16, oy + 27),
            (ox + 5, oy + 15),
            (ox + 7, oy + 8),
            (ox + 13, oy + 8),
            (ox + 16, oy + 12),
            (ox + 19, oy + 8),
            (ox + 25, oy + 8),
            (ox + 27, oy + 15),
        ],
        fill=fill,
        outline=out,
    )


def _draw_fx_buff_star(img: Image.Image, ox: int, oy: int) -> None:
    d = ImageDraw.Draw(img)
    out = (92, 68, 18, 255)
    fill = (250, 214, 78, 255)
    d.polygon(
        [
            (ox + 16, oy + 3),
            (ox + 20, oy + 12),
            (ox + 29, oy + 16),
            (ox + 20, oy + 20),
            (ox + 16, oy + 29),
            (ox + 12, oy + 20),
            (ox + 3, oy + 16),
            (ox + 12, oy + 12),
        ],
        fill=fill,
        outline=out,
    )


def main() -> int:
    img = Image.new("RGBA", (1024, 512), (0, 0, 0, 0))
    rects: dict[str, list[int]] = {}

    def put64(name: str, col: int, row: int, fn) -> None:
        ox, oy = col * 64, row * 64
        fn(img, ox, oy)
        rects[name] = [ox, oy, 64, 64]

    put64("animal_hen_0", 0, 0, lambda i, x, y: _draw_hen(i, x, y, 0))
    put64("animal_hen_1", 1, 0, lambda i, x, y: _draw_hen(i, x, y, 1))
    put64("animal_duck_0", 2, 0, lambda i, x, y: _draw_duck(i, x, y, 0))
    put64("animal_duck_1", 3, 0, lambda i, x, y: _draw_duck(i, x, y, 1))
    put64("animal_cow_0", 4, 0, lambda i, x, y: _draw_cow(i, x, y, 0))
    put64("animal_cow_1", 5, 0, lambda i, x, y: _draw_cow(i, x, y, 1))
    put64("machine_cheese_press", 6, 0, _draw_cheese_press)
    put64("machine_tea_roaster", 7, 0, _draw_tea_roaster)
    put64("machine_mayo_maker", 8, 0, _draw_mayo_maker)
    put64("kitchen_hearth", 9, 0, _draw_kitchen_hearth)

    _draw_fx_heart(img, 640, 0)
    rects["fx_heart"] = [640, 0, 32, 32]
    _draw_fx_buff_star(img, 672, 0)
    rects["fx_buff_star"] = [672, 0, 32, 32]

    _draw_hay_trough(img, 704, 0)
    rects["hay_trough"] = [704, 0, 96, 64]

    _draw_pasture_barn(img, 0, 96)
    rects["pasture_barn"] = [0, 96, 192, 160]

    _draw_festival_arch(img, 224, 96)
    rects["festival_arch"] = [224, 96, 224, 128]

    _draw_festival_fair_table(img, 480, 96)
    rects["festival_fair_table"] = [480, 96, 160, 128]

    _draw_festival_stall(img, 672, 96)
    rects["festival_stall"] = [672, 96, 128, 128]

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    out_png = ASSETS_DIR / "pasture_festival.png"
    out_json = ASSETS_DIR / "pasture_festival.json"
    img.save(out_png)
    png_bytes = out_png.read_bytes()
    out_json.write_text(
        json.dumps(
            {
                "schema": "windrest-haven.extra-atlas/1",
                "atlas": "pasture_festival.png",
                "sha256": hashlib.sha256(png_bytes).hexdigest(),
                "bytes": len(png_bytes),
                "width": 1024,
                "height": 512,
                "sprites": rects,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Generated {out_png.name} + {out_json.name} ({len(rects)} sprites)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
