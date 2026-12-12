"""Generate offline W2D-3A Studio 2D authoring roundtrip atlas."""

from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def build_studio_atlas() -> Image.Image:
    # 64x32 (8 tiles of 16x16):
    # id=1 (0,0): meadow grass
    # id=2 (16,0): cardinal road generic
    # id=3 (32,0): cardinal road horizontal E+W
    # id=4 (48,0): fence/tree base for AutoBump
    # id=5 (0,16): diamond/player
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    px = img.load()
    d = ImageDraw.Draw(img)

    # (0,0,16,16) grass
    for y in range(16):
        for x in range(16):
            px[x, y] = (86, 178, 78, 255) if (x + y) % 3 else (74, 162, 68, 255)

    # (16,0,16,16) dirt road
    for y in range(16):
        for x in range(16):
            px[16 + x, y] = (176, 146, 108, 255)

    # (32,0,16,16) trimmed horizontal E+W road
    for y in range(16):
        for x in range(16):
            px[32 + x, y] = (86, 178, 78, 255)
    d.rectangle([32, 3, 47, 12], fill=(196, 168, 128, 255))

    # (48,0,16,16) tree with wide canopy top + narrow trunk foot
    d.ellipse([49, 0, 62, 10], fill=(38, 128, 52, 255))
    d.rectangle([54, 10, 57, 15], fill=(116, 72, 42, 255))

    # (0,16,16,16) player
    d.rectangle([5, 19, 10, 24], fill=(242, 204, 172, 255))
    d.rectangle([4, 24, 11, 31], fill=(72, 142, 218, 255))
    return img


def main() -> None:
    d = ROOT / "studio_authoring_roundtrip" / "assets"
    d.mkdir(parents=True, exist_ok=True)
    build_studio_atlas().save(d / "studio_atlas.png")
    print("Generated W2D-3A studio atlas.")


if __name__ == "__main__":
    main()
