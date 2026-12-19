"""Generate HD pixel-art Chinese Bamboo-Scroll / Xuan-Paper Carved-Wood UI atlas
(`assets/ui_bamboo_scroll.png`, 512x256 RGBA) for WindRest Haven.

NinePatch Atlas Layout:
  [0,   0, 96, 96]  Main carved rosewood & bamboo scroll panel (margins 20,20,20,20)
  [96,  0, 96, 96]  Inner xuan-paper item detail card with double ink line (margins 14,14,14,14)
  [192, 0, 96, 48]  Normal bamboo-slip button (margins 12,10,12,10)
  [192,48, 96, 48]  Active/focused cinnabar-gold seal button (margins 12,10,12,10)
  [288, 0, 64, 64]  Normal recessed carved-wood item slot (margins 10,10,10,10)
  [352, 0, 64, 64]  Selected gilded item slot with vermilion dots (margins 10,10,10,10)
  [416, 0, 48, 96]  Vertical bamboo-joint meter tube frame (margins 10,14,10,14)
"""
from pathlib import Path
from PIL import Image, ImageDraw

OUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "ui_bamboo_scroll.png"

# Palette — Rosewood carved frame, warm xuan paper, aged bamboo, antique gold, cinnabar seal
WOOD_DARK = (46, 28, 17, 255)
WOOD_MID = (92, 58, 34, 255)
WOOD_HI = (138, 92, 52, 255)
WOOD_RIM = (66, 41, 24, 255)

BAMBOO_DARK = (74, 92, 52, 255)
BAMBOO_MID = (118, 142, 82, 255)
BAMBOO_HI = (158, 180, 112, 255)
BAMBOO_NODE = (62, 74, 42, 255)

GOLD_DARK = (164, 120, 46, 255)
GOLD_MID = (218, 174, 78, 255)
GOLD_HI = (246, 218, 134, 255)

CINNABAR_DARK = (104, 34, 24, 255)
CINNABAR_MID = (156, 54, 36, 255)
CINNABAR_HI = (196, 82, 54, 255)

XUAN_BASE = (243, 231, 204, 255)
XUAN_CARD = (239, 224, 189, 255)
XUAN_EDGE = (216, 196, 158, 255)
XUAN_GRAIN = (232, 217, 186, 255)
SLOT_BG = (224, 206, 170, 255)
SLOT_INNER = (210, 190, 152, 255)

INK_DARK = (54, 38, 26, 255)
INK_SOFT = (112, 88, 62, 255)


def add_xuan_grain(draw: ImageDraw.ImageDraw, x0: int, y0: int, x1: int, y1: int, base, grain):
    for y in range(y0, y1):
        for x in range(x0, x1):
            h = ((x * 73856093) ^ (y * 19349663)) & 0xFF
            if h < 26:
                draw.point((x, y), fill=grain)
            elif h > 246:
                draw.point((x, y), fill=(min(255, base[0] + 6), min(255, base[1] + 5), min(255, base[2] + 4), 255))


def draw_huiwen_corner(draw: ImageDraw.ImageDraw, cx: int, cy: int, sx: int, sy: int):
    # Subtle golden Chinese key-fret (回纹) corner ornament
    pts = [
        (0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (6, 0),
        (0, 1), (6, 1),
        (0, 2), (2, 2), (3, 2), (4, 2), (6, 2),
        (0, 3), (2, 3), (4, 3), (6, 3),
        (0, 4), (2, 4), (3, 4), (6, 4),
        (0, 5), (6, 5),
        (0, 6), (1, 6), (2, 6), (3, 6), (4, 6), (5, 6), (6, 6),
    ]
    for dx, dy in pts:
        draw.point((cx + dx * sx, cy + dy * sy), fill=GOLD_MID)
    draw.point((cx, cy), fill=GOLD_HI)
    draw.point((cx + 3 * sx, cy + 3 * sy), fill=CINNABAR_MID)


def build_atlas() -> Image.Image:
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # 1. Main carved rosewood & bamboo scroll panel [0, 0, 96, 96]
    d.rectangle([0, 0, 95, 95], fill=WOOD_DARK)
    d.rectangle([2, 2, 93, 93], fill=WOOD_MID)
    d.rectangle([4, 4, 91, 91], outline=WOOD_HI, width=1)
    d.rectangle([6, 6, 89, 89], outline=GOLD_DARK, width=1)
    d.rectangle([8, 8, 87, 87], fill=WOOD_RIM)
    d.rectangle([10, 10, 85, 85], outline=GOLD_MID, width=1)
    d.rectangle([12, 12, 83, 83], fill=XUAN_EDGE)
    d.rectangle([14, 14, 81, 81], fill=XUAN_BASE)
    add_xuan_grain(d, 15, 15, 81, 81, XUAN_BASE, XUAN_GRAIN)
    # Fine wood grain notches along outer frame
    for i in range(16, 80, 8):
        d.line([(i, 3), (i + 3, 3)], fill=WOOD_HI)
        d.line([(i, 92), (i + 3, 92)], fill=WOOD_DARK)
        d.line([(3, i), (3, i + 3)], fill=WOOD_HI)
        d.line([(92, i), (92, i + 3)], fill=WOOD_DARK)
    # Corner huiwen ornaments
    draw_huiwen_corner(d, 4, 4, 1, 1)
    draw_huiwen_corner(d, 91, 4, -1, 1)
    draw_huiwen_corner(d, 4, 91, 1, -1)
    draw_huiwen_corner(d, 91, 91, -1, -1)
    # Scroll bamboo rod finials top/bottom edge accent
    for x in range(14, 82, 16):
        d.point((x, 10), fill=GOLD_HI)
        d.point((x, 85), fill=GOLD_HI)

    # 2. Inner xuan-paper item detail card [96, 0, 96, 96]
    ox = 96
    d.rectangle([ox + 0, 0, ox + 95, 95], fill=WOOD_RIM)
    d.rectangle([ox + 2, 2, ox + 93, 93], fill=GOLD_DARK)
    d.rectangle([ox + 4, 4, ox + 91, 91], fill=XUAN_EDGE)
    d.rectangle([ox + 6, 6, ox + 89, 89], fill=XUAN_CARD)
    add_xuan_grain(d, ox + 8, 8, ox + 88, 88, XUAN_CARD, XUAN_GRAIN)
    d.rectangle([ox + 8, 8, ox + 87, 87], outline=INK_SOFT, width=1)
    d.rectangle([ox + 10, 10, ox + 85, 85], outline=INK_DARK, width=1)
    # Vermilion seal corner accents
    for cx, cy in [(ox + 6, 6), (ox + 86, 6), (ox + 6, 86), (ox + 86, 86)]:
        d.rectangle([cx, cy, cx + 3, cy + 3], fill=CINNABAR_MID)
        d.point((cx + 1, cy + 1), fill=GOLD_HI)

    # 3. Normal bamboo-slip button [192, 0, 96, 48]
    ox = 192
    d.rectangle([ox + 0, 0, ox + 95, 47], fill=WOOD_DARK)
    d.rectangle([ox + 2, 2, ox + 93, 45], fill=WOOD_MID)
    d.line([(ox + 3, 3), (ox + 92, 3)], fill=WOOD_HI, width=2)
    d.line([(ox + 3, 44), (ox + 92, 44)], fill=WOOD_DARK, width=2)
    d.rectangle([ox + 4, 4, ox + 91, 43], outline=GOLD_DARK, width=1)
    d.rectangle([ox + 6, 6, ox + 89, 41], outline=(112, 74, 44, 255), width=1)
    for cx, cy in [(ox + 6, 6), (ox + 88, 6), (ox + 6, 40), (ox + 88, 40)]:
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=GOLD_MID)

    # 4. Focused/Active cinnabar-gold seal button [192, 48, 96, 48]
    oy = 48
    d.rectangle([ox + 0, oy + 0, ox + 95, oy + 47], fill=CINNABAR_DARK)
    d.rectangle([ox + 2, oy + 2, ox + 93, oy + 45], fill=CINNABAR_MID)
    d.line([(ox + 3, oy + 3), (ox + 92, oy + 3)], fill=CINNABAR_HI, width=2)
    d.line([(ox + 3, oy + 44), (ox + 92, oy + 44)], fill=CINNABAR_DARK, width=2)
    d.rectangle([ox + 4, oy + 4, ox + 91, oy + 43], outline=GOLD_MID, width=2)
    for cx, cy in [(ox + 6, oy + 6), (ox + 87, oy + 6), (ox + 6, oy + 39), (ox + 87, oy + 39)]:
        d.rectangle([cx, cy, cx + 2, cy + 2], fill=GOLD_HI)

    # 5. Normal recessed carved-wood item slot [288, 0, 64, 64]
    ox = 288
    d.rectangle([ox + 0, 0, ox + 63, 63], fill=WOOD_DARK)
    d.rectangle([ox + 2, 2, ox + 61, 61], fill=WOOD_RIM)
    d.rectangle([ox + 4, 4, ox + 59, 59], fill=SLOT_INNER)
    d.rectangle([ox + 6, 6, ox + 57, 57], fill=SLOT_BG)
    add_xuan_grain(d, ox + 7, 7, ox + 57, 57, SLOT_BG, (206, 186, 148, 255))
    d.line([(ox + 4, 4), (ox + 59, 4)], fill=INK_SOFT)
    d.line([(ox + 4, 4), (ox + 4, 59)], fill=INK_SOFT)
    d.line([(ox + 59, 5), (ox + 59, 59)], fill=XUAN_BASE)
    d.line([(ox + 5, 59), (ox + 59, 59)], fill=XUAN_BASE)

    # 6. Selected gilded item slot [352, 0, 64, 64]
    ox = 352
    d.rectangle([ox + 0, 0, ox + 63, 63], fill=CINNABAR_DARK)
    d.rectangle([ox + 2, 2, ox + 61, 61], fill=GOLD_MID)
    d.rectangle([ox + 5, 5, ox + 58, 58], fill=XUAN_BASE)
    add_xuan_grain(d, ox + 6, 6, ox + 58, 58, XUAN_BASE, XUAN_GRAIN)
    d.rectangle([ox + 6, 6, ox + 57, 57], outline=GOLD_HI, width=1)
    for cx, cy in [(ox + 2, 2), (ox + 58, 2), (ox + 2, 58), (ox + 58, 58)]:
        d.rectangle([cx, cy, cx + 3, cy + 3], fill=CINNABAR_MID)
        d.point((cx + 1, cy + 1), fill=GOLD_HI)

    # 7. Vertical bamboo-joint meter tube frame [416, 0, 48, 96] (HOLLOW transparent center!)
    ox = 416
    d.rectangle([ox + 0, 0, ox + 47, 95], fill=WOOD_DARK)
    d.rectangle([ox + 2, 2, ox + 45, 93], fill=BAMBOO_DARK)
    d.rectangle([ox + 4, 4, ox + 43, 91], fill=BAMBOO_MID)
    d.line([(ox + 6, 4), (ox + 6, 91)], fill=BAMBOO_HI, width=2)
    d.line([(ox + 41, 4), (ox + 41, 91)], fill=BAMBOO_NODE, width=2)
    # Hollow transparent groove so vertical polygon fill shines right inside the tube
    d.rectangle([ox + 8, 8, ox + 39, 87], fill=(0, 0, 0, 0))
    d.rectangle([ox + 8, 8, ox + 39, 87], outline=(48, 36, 26, 255), width=1)
    # Bamboo joint rings on the side stalks + top/bottom caps only (don't cover bar)
    for ry in [2, 91]:
        d.rectangle([ox + 1, ry, ox + 46, ry + 3], fill=BAMBOO_NODE)
        d.line([(ox + 3, ry + 1), (ox + 44, ry + 1)], fill=GOLD_DARK)
    for ry in [32, 62]:
        d.rectangle([ox + 1, ry, ox + 8, ry + 2], fill=BAMBOO_NODE)
        d.rectangle([ox + 39, ry, ox + 46, ry + 2], fill=BAMBOO_NODE)
        d.point((ox + 4, ry + 1), fill=GOLD_MID)
        d.point((ox + 43, ry + 1), fill=GOLD_MID)
    # Gold cap rivets
    for cx, cy in [(ox + 4, 4), (ox + 42, 4), (ox + 4, 90), (ox + 42, 90)]:
        d.rectangle([cx, cy, cx + 1, cy + 1], fill=GOLD_MID)

    # 8. Compact dark wood header strip [464, 0, 48, 48] (margins 10,10,10,10)
    ox = 464
    d.rectangle([ox + 0, 0, ox + 47, 47], fill=WOOD_DARK)
    d.rectangle([ox + 2, 2, ox + 45, 45], fill=(42, 28, 19, 244))
    d.rectangle([ox + 3, 3, ox + 44, 44], outline=GOLD_DARK, width=1)
    d.line([(ox + 4, 4), (ox + 43, 4)], fill=GOLD_MID)
    d.line([(ox + 4, 43), (ox + 43, 43)], fill=WOOD_MID)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT_PATH)
    print(f"Wrote {OUT_PATH} ({img.size[0]}x{img.size[1]})")


if __name__ == "__main__":
    build_atlas()
