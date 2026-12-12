"""Generate offline W2D-2B pixel atlases for AStar NPC schedule and Inventory/Crafting UI."""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def build_town_atlas() -> Image.Image:
    img = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    px = img.load()
    d = ImageDraw.Draw(img)

    # (0,0,16,16): grass
    for y in range(16):
        for x in range(16):
            px[x, y] = (120, 188, 102, 255) if (x + y) % 3 else (106, 174, 88, 255)

    # (16,0,16,16): low-cost stone road
    for y in range(16):
        for x in range(16):
            px[16 + x, y] = (182, 180, 176, 255) if (x // 4 + y // 4) % 2 == 0 else (164, 162, 158, 255)

    # (32,0,16,16): solid stone wall
    d.rectangle([32, 0, 47, 15], fill=(92, 86, 98, 255))
    d.rectangle([34, 2, 45, 7], fill=(120, 114, 126, 255))

    # (48,0,16,16): warp portal pad
    d.rectangle([48, 0, 63, 15], fill=(64, 140, 210, 255))
    d.ellipse([51, 3, 60, 12], fill=(140, 230, 255, 255))

    # (64,0,16,16): player
    d.rectangle([69, 3, 74, 8], fill=(242, 204, 172, 255))
    d.rectangle([68, 8, 75, 14], fill=(75, 138, 215, 255))

    # (80,0,16,16): elder NPC
    d.rectangle([85, 3, 90, 8], fill=(238, 200, 168, 255))
    d.rectangle([84, 8, 91, 14], fill=(175, 92, 65, 255))
    d.rectangle([85, 1, 90, 3], fill=(228, 228, 232, 255))

    # (96,0,16,16): shadow
    d.ellipse([98, 5, 109, 12], fill=(0, 0, 0, 150))
    return img


def build_farm_ui_atlas() -> Image.Image:
    img = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    px = img.load()
    d = ImageDraw.Draw(img)

    # (0,0,16,16): soil
    for y in range(16):
        for x in range(16):
            px[x, y] = (146, 106, 72, 255) if (x + y) % 2 else (136, 96, 64, 255)

    # (16,0,16,16): timber deck
    for y in range(16):
        for x in range(16):
            px[16 + x, y] = (188, 152, 108, 255) if y % 4 else (154, 120, 82, 255)

    # (32,0,16,16): wheat item / player crate
    d.rectangle([35, 3, 44, 13], fill=(228, 194, 82, 255))

    # (48,0,16,16): rice mill machine
    d.rectangle([50, 2, 61, 14], fill=(140, 110, 84, 255))
    d.ellipse([52, 4, 59, 11], fill=(210, 215, 220, 255))

    # (64,0,16,16): farmer
    d.rectangle([69, 3, 74, 8], fill=(242, 204, 172, 255))
    d.rectangle([68, 8, 75, 14], fill=(80, 175, 105, 255))

    # (80,0,16,16): shipping bin
    d.rectangle([82, 4, 93, 14], fill=(132, 82, 42, 255))
    d.rectangle([82, 4, 93, 7], fill=(168, 108, 56, 255))
    return img


def main() -> None:
    d1 = ROOT / "astar_npc_schedule" / "assets"
    d1.mkdir(parents=True, exist_ok=True)
    build_town_atlas().save(d1 / "town_atlas.png")

    d2 = ROOT / "inventory_crafting_ui" / "assets"
    d2.mkdir(parents=True, exist_ok=True)
    build_farm_ui_atlas().save(d2 / "farm_ui_atlas.png")
    print("Generated W2D-2B atlases.")


if __name__ == "__main__":
    main()
