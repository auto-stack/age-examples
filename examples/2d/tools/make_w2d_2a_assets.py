"""Generate offline W2D-2A pixel atlases and example projects."""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def build_scene_atlas() -> Image.Image:
    img = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    px = img.load()

    # (0,0,16,16): bright grass albedo so dusk/pointlight contrast reads clearly
    for y in range(16):
        for x in range(16):
            shade = ((x * 7 + y * 13) % 5) * 4
            px[x, y] = (140 + shade, 210 + shade, 130 + shade, 255)
            if (x + y * 3) % 11 == 0:
                px[x, y] = (115, 190, 105, 255)

    # (16,0,16,16): stone plaza
    for y in range(16):
        for x in range(16):
            px[16 + x, y] = (195, 190, 180, 255) if (x + y) % 2 == 0 else (182, 178, 170, 255)

    # (32,0,16,16): water tile
    for y in range(16):
        for x in range(16):
            px[32 + x, y] = (64, 148, 224, 255)
            if y in (4, 11) and 2 <= x <= 12:
                px[32 + x, y] = (145, 215, 255, 255)

    # (48,0,16,16): wind-swaying reed clump
    d = ImageDraw.Draw(img)
    d.line([(53, 15), (51, 3)], fill=(120, 210, 95, 255), width=2)
    d.line([(56, 15), (56, 2)], fill=(140, 230, 110, 255), width=2)
    d.line([(60, 15), (62, 4)], fill=(110, 195, 88, 255), width=2)

    # (64,0,16,16): warm paper lantern on wooden post
    d.rectangle([71, 8, 72, 15], fill=(95, 62, 38, 255))
    d.rectangle([68, 2, 75, 8], fill=(255, 215, 110, 255))
    d.rectangle([69, 1, 74, 2], fill=(80, 50, 30, 255))

    # (80,0,16,16): soft white particle dot
    for y in range(16):
        for x in range(16):
            dx = (x - 7.5) / 6.5
            dy = (y - 7.5) / 6.5
            r2 = dx * dx + dy * dy
            if r2 < 1.0:
                a = int((1.0 - r2) * 255)
                px[80 + x, y] = (255, 255, 255, a)

    # (96,0,16,16): simple farmer sprite
    d.rectangle([101, 4, 106, 9], fill=(240, 200, 170, 255))
    d.rectangle([100, 9, 107, 15], fill=(85, 145, 210, 255))
    d.rectangle([100, 2, 107, 4], fill=(220, 180, 90, 255))

    # (112,0,16,16): shadow
    d.ellipse([114, 5, 125, 12], fill=(0, 0, 0, 165))
    return img


def build_paperdoll_atlas() -> Image.Image:
    # 128x192:
    # y=0..32: floor + white particle + shadow
    # y=32..56: Body (white/peach base)
    # y=56..80: Pants
    # y=80..104: Shirt
    # y=104..128: Hair
    # y=128..152: Hat
    # y=152..176: Tool
    # Cols (16px wide): x=0 idle, x=16 walk0, x=32 walk1, x=48 tool_strike
    img = Image.new("RGBA", (128, 192), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    px = img.load()

    # Floor (0,0,16,16)
    for y in range(16):
        for x in range(16):
            px[x, y] = (202, 188, 164, 255) if (x + y) % 2 == 0 else (190, 176, 152, 255)
    # Particle dot (16,0,8,8)
    d.ellipse([17, 1, 22, 6], fill=(255, 255, 255, 255))
    # Shadow (32,0,16,16)
    d.ellipse([34, 6, 45, 13], fill=(0, 0, 0, 160))

    cols = [0, 16, 32, 48]
    for ci, bx in enumerate(cols):
        bob = -1 if ci == 1 else (1 if ci == 2 else 0)
        # Body (y=32..56)
        d.ellipse([bx + 5, 36 + bob, bx + 11, 42 + bob], fill=(248, 210, 182, 255))
        d.rectangle([bx + 6, 42 + bob, bx + 10, 49 + bob], fill=(240, 200, 172, 255))
        px[bx + 9, 39 + bob] = (35, 30, 40, 255)

        # Pants (y=56..80) - white tintable
        leg_l = -1 if ci == 1 else 0
        leg_r = -1 if ci == 2 else 0
        d.rectangle([bx + 5, 72 + bob + leg_l, bx + 7, 78 + bob], fill=(245, 245, 245, 255))
        d.rectangle([bx + 9, 72 + bob + leg_r, bx + 11, 78 + bob], fill=(230, 230, 230, 255))

        # Shirt (y=80..104) - white tintable
        d.rectangle([bx + 4, 89 + bob, bx + 11, 97 + bob], fill=(250, 250, 250, 255))

        # Hair (y=104..128) - white tintable
        d.rectangle([bx + 4, 108 + bob, bx + 11, 113 + bob], fill=(245, 245, 245, 255))

        # Hat (y=128..152) - bright straw-white tintable
        d.rectangle([bx + 2, 132 + bob, bx + 13, 134 + bob], fill=(250, 250, 250, 255))
        d.rectangle([bx + 5, 130 + bob, bx + 10, 132 + bob], fill=(245, 245, 245, 255))

        # Tool (y=152..176) - hoe extended on col 3 (tool_strike)
        if ci == 3:
            d.line([(bx + 10, 164), (bx + 15, 172)], fill=(155, 105, 65, 255), width=2)
            d.rectangle([bx + 13, 171, bx + 15, 174], fill=(195, 205, 220, 255))
        else:
            d.line([(bx + 11, 160 + bob), (bx + 12, 170 + bob)], fill=(155, 105, 65, 255), width=1)
    return img


def main() -> None:
    lp_assets = ROOT / "lighting_particles_2d" / "assets"
    lp_assets.mkdir(parents=True, exist_ok=True)
    build_scene_atlas().save(lp_assets / "scene_atlas.png")

    pd_assets = ROOT / "paperdoll_anim_notify" / "assets"
    pd_assets.mkdir(parents=True, exist_ok=True)
    build_paperdoll_atlas().save(pd_assets / "paperdoll_atlas.png")
    print("Generated W2D-2A atlases.")


if __name__ == "__main__":
    main()
