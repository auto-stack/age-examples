"""Generate the original five-pose side-view character sprite sheet."""

from __future__ import annotations

import argparse
from pathlib import Path

from png_writer import canvas, pixel, polygon, rect, write_png


OUTLINE = (22, 31, 55, 255)
TEAL = (38, 194, 187, 255)
MINT = (116, 244, 209, 255)
FACE = (255, 223, 160, 255)
ORANGE = (255, 126, 72, 255)
BOOT = (89, 67, 145, 255)


def shape(buf: bytearray, width: int, height: int, outer: list[tuple[int, int]],
          inner: list[tuple[int, int]], color: tuple[int, int, int, int]) -> None:
    polygon(buf, width, height, outer, OUTLINE)
    polygon(buf, width, height, inner, color)


def draw_pose(buf: bytearray, x: int, pose: str) -> None:
    # The pose drawings intentionally share one palette and head, so their
    # silhouette and limb placement carry the state change instead of labels.
    if pose == "idle":
        arms = [([(x + 9, 13), (x + 6, 16), (x + 7, 22), (x + 10, 22), (x + 11, 17)],
                 [(x + 9, 15), (x + 8, 17), (x + 9, 20), (x + 10, 20), (x + 10, 16)]),
                ([(x + 22, 13), (x + 25, 16), (x + 24, 22), (x + 21, 22), (x + 20, 17)],
                 [(x + 22, 15), (x + 23, 17), (x + 22, 20), (x + 21, 20), (x + 21, 16)])]
        legs = [([(x + 11, 21), (x + 16, 22), (x + 16, 28), (x + 9, 28), (x + 9, 26)],
                 [(x + 12, 22), (x + 15, 23), (x + 15, 26), (x + 10, 26), (x + 10, 25)]),
                ([(x + 17, 22), (x + 22, 21), (x + 23, 26), (x + 23, 28), (x + 16, 28)],
                 [(x + 18, 23), (x + 21, 22), (x + 22, 25), (x + 22, 26), (x + 17, 26)])]
        torso_outer = [(x + 10, 13), (x + 22, 13), (x + 23, 22), (x + 20, 24), (x + 12, 24), (x + 9, 21)]
        torso_inner = [(x + 12, 15), (x + 20, 15), (x + 21, 21), (x + 19, 22), (x + 13, 22), (x + 11, 20)]
        head_x = x
    elif pose == "run-a":
        arms = [([(x + 10, 13), (x + 5, 14), (x + 4, 19), (x + 7, 21), (x + 12, 17)],
                 [(x + 10, 15), (x + 7, 15), (x + 6, 18), (x + 8, 19), (x + 11, 17)]),
                ([(x + 21, 14), (x + 26, 13), (x + 28, 17), (x + 25, 20), (x + 20, 18)],
                 [(x + 22, 15), (x + 25, 14), (x + 26, 17), (x + 24, 18), (x + 21, 17)])]
        legs = [([(x + 12, 21), (x + 17, 22), (x + 14, 26), (x + 8, 28), (x + 5, 27), (x + 8, 24)],
                 [(x + 13, 23), (x + 15, 23), (x + 13, 25), (x + 9, 26), (x + 7, 26), (x + 9, 25)]),
                ([(x + 17, 21), (x + 22, 21), (x + 25, 24), (x + 28, 25), (x + 27, 28), (x + 22, 28), (x + 16, 25)],
                 [(x + 18, 23), (x + 21, 22), (x + 24, 25), (x + 26, 26), (x + 25, 27), (x + 22, 26), (x + 17, 25)])]
        torso_outer = [(x + 10, 13), (x + 22, 14), (x + 21, 23), (x + 18, 24), (x + 11, 22), (x + 8, 18)]
        torso_inner = [(x + 12, 15), (x + 20, 16), (x + 20, 21), (x + 18, 22), (x + 12, 20), (x + 10, 18)]
        head_x = x
    elif pose == "run-b":
        arms = [([(x + 10, 14), (x + 5, 16), (x + 4, 20), (x + 7, 22), (x + 12, 18)],
                 [(x + 10, 16), (x + 7, 17), (x + 6, 19), (x + 8, 20), (x + 11, 18)]),
                ([(x + 21, 13), (x + 26, 14), (x + 28, 19), (x + 25, 21), (x + 20, 17)],
                 [(x + 22, 15), (x + 25, 16), (x + 26, 19), (x + 24, 19), (x + 21, 16)])]
        # Opposite gait beat: one knee lifts forward while the other leg
        # extends back into a push-off, giving the second run frame a distinct
        # silhouette even when displayed at native sprite scale.
        legs = [([(x + 12, 21), (x + 16, 22), (x + 20, 24), (x + 25, 20), (x + 29, 21),
                  (x + 28, 24), (x + 21, 27), (x + 16, 25)],
                 [(x + 13, 23), (x + 15, 23), (x + 19, 24), (x + 25, 22), (x + 27, 22),
                  (x + 26, 23), (x + 20, 25), (x + 16, 24)]),
                ([(x + 17, 21), (x + 22, 21), (x + 20, 25), (x + 15, 28), (x + 9, 29),
                  (x + 6, 27), (x + 11, 24)],
                 [(x + 18, 23), (x + 21, 22), (x + 19, 25), (x + 15, 27), (x + 10, 27),
                  (x + 8, 27), (x + 12, 25)])]
        torso_outer = [(x + 10, 14), (x + 22, 13), (x + 23, 18), (x + 20, 23), (x + 12, 24), (x + 9, 19)]
        torso_inner = [(x + 12, 16), (x + 20, 15), (x + 21, 18), (x + 18, 21), (x + 13, 22), (x + 11, 19)]
        head_x = x
    elif pose == "jump":
        arms = [([(x + 10, 12), (x + 7, 7), (x + 4, 6), (x + 3, 9), (x + 8, 16), (x + 12, 17)],
                 [(x + 10, 13), (x + 8, 9), (x + 5, 8), (x + 5, 9), (x + 9, 15), (x + 11, 15)]),
                ([(x + 21, 12), (x + 24, 7), (x + 27, 6), (x + 28, 9), (x + 23, 16), (x + 19, 17)],
                 [(x + 21, 13), (x + 23, 9), (x + 26, 8), (x + 26, 9), (x + 22, 15), (x + 20, 15)])]
        legs = [([(x + 12, 21), (x + 16, 21), (x + 16, 25), (x + 12, 27), (x + 8, 26), (x + 9, 23)],
                 [(x + 13, 22), (x + 15, 22), (x + 15, 24), (x + 12, 25), (x + 10, 25), (x + 10, 23)]),
                ([(x + 16, 21), (x + 20, 21), (x + 23, 23), (x + 24, 26), (x + 20, 27), (x + 16, 25)],
                 [(x + 17, 22), (x + 19, 22), (x + 22, 24), (x + 22, 25), (x + 20, 25), (x + 17, 24)])]
        torso_outer = [(x + 10, 13), (x + 22, 13), (x + 23, 22), (x + 20, 24), (x + 12, 24), (x + 9, 21)]
        torso_inner = [(x + 12, 15), (x + 20, 15), (x + 21, 21), (x + 19, 22), (x + 13, 22), (x + 11, 20)]
        head_x = x
    else:  # fall
        arms = [([(x + 10, 14), (x + 7, 19), (x + 4, 23), (x + 6, 26), (x + 10, 23), (x + 13, 17)],
                 [(x + 10, 16), (x + 8, 20), (x + 6, 23), (x + 7, 24), (x + 9, 22), (x + 12, 17)]),
                ([(x + 21, 14), (x + 24, 19), (x + 27, 23), (x + 25, 26), (x + 21, 23), (x + 18, 17)],
                 [(x + 21, 16), (x + 23, 20), (x + 25, 23), (x + 24, 24), (x + 22, 22), (x + 19, 17)])]
        legs = [([(x + 12, 21), (x + 16, 22), (x + 15, 26), (x + 12, 29), (x + 9, 27), (x + 10, 23)],
                 [(x + 13, 23), (x + 15, 23), (x + 14, 26), (x + 12, 27), (x + 10, 26), (x + 11, 24)]),
                ([(x + 17, 21), (x + 21, 21), (x + 23, 24), (x + 24, 28), (x + 21, 29), (x + 17, 26)],
                 [(x + 18, 23), (x + 20, 22), (x + 22, 25), (x + 22, 27), (x + 21, 27), (x + 18, 25)])]
        torso_outer = [(x + 10, 13), (x + 22, 13), (x + 23, 22), (x + 20, 24), (x + 12, 24), (x + 9, 21)]
        torso_inner = [(x + 12, 15), (x + 20, 15), (x + 21, 21), (x + 19, 22), (x + 13, 22), (x + 11, 20)]
        head_x = x

    # Legs and arms sit behind the torso; all shapes are clipped to their cell.
    for outer, inner in legs:
        shape(buf, 160, 32, outer, inner, BOOT)
    for outer, inner in arms:
        shape(buf, 160, 32, outer, inner, TEAL)
    shape(buf, 160, 32, torso_outer, torso_inner, TEAL)
    # Bright scarf and glove details retain the same palette across poses.
    polygon(buf, 160, 32, [(x + 10, 15), (x + 21, 16), (x + 19, 19), (x + 11, 18)], ORANGE)
    # Helmet and face visor.
    polygon(buf, 160, 32,
            [(head_x + 10, 3), (head_x + 20, 3), (head_x + 24, 7), (head_x + 23, 12),
             (head_x + 20, 15), (head_x + 11, 14), (head_x + 8, 11), (head_x + 8, 7)], OUTLINE)
    polygon(buf, 160, 32,
            [(head_x + 12, 5), (head_x + 19, 5), (head_x + 22, 8), (head_x + 21, 11),
             (head_x + 19, 13), (head_x + 12, 12), (head_x + 10, 10), (head_x + 10, 7)], MINT)
    rect(buf, 160, 32, x + 15, 8, x + 21, 11, FACE)
    pixel(buf, 160, 32, x + 19, 9, OUTLINE)
    # A two-pixel antenna crest doubles as a compact sprite silhouette cue.
    rect(buf, 160, 32, x + 14, 1, x + 17, 4, ORANGE)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="destination PNG path")
    output = parser.parse_args().output
    width, height = 160, 32
    image = canvas(width, height)
    for index, pose in enumerate(("idle", "run-a", "run-b", "jump", "fall")):
        draw_pose(image, index * 32, pose)
    write_png(output, width, height, image)
    print(f"{output} {output.stat().st_size} bytes; {width}x{height}; RGBA8; 5 poses")


if __name__ == "__main__":
    main()
