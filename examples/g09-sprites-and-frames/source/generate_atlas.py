"""Generate the original three-cell G09 asymmetric atlas test texture."""

from __future__ import annotations

import argparse
from pathlib import Path

from png_writer import canvas, pixel, rect, write_png


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="destination PNG path")
    output = parser.parse_args().output
    width, height = 96, 32
    image = canvas(width, height)
    ruby = [(222, 44, 48, 255), (246, 104, 32, 255), (224, 52, 126, 255)]
    azure = [(32, 86, 222, 255), (28, 176, 204, 255), (132, 56, 214, 255)]
    outline = (24, 30, 54, 255)
    cream = (255, 230, 152, 255)
    for frame in range(3):
        x = frame * 32
        # Each frame uses the same asymmetric red/blue map, with a frame-local
        # rim and a different three-dot beacon so the selected cell is visible.
        rect(image, width, height, x + 2, 4, x + 30, 28, outline)
        rect(image, width, height, x + 4, 6, x + 15, 26, ruby[frame])
        rect(image, width, height, x + 16, 6, x + 28, 26, azure[frame])
        # Narrow offset spine breaks symmetry at the frame seam.
        rect(image, width, height, x + 14, 8 + frame, x + 17, 24 - frame, cream)
        for dot in range(frame + 1):
            pixel(image, width, height, x + 7 + dot * 3, 8, cream)
        # A translucent highlight strip provides a stable alpha-composite ROI.
        rect(image, width, height, x + 4, 20, x + 28, 24, (255, 255, 255, 128))
    write_png(output, width, height, image)
    print(f"{output} {output.stat().st_size} bytes; {width}x{height}; RGBA8; 3 frames")


if __name__ == "__main__":
    main()
