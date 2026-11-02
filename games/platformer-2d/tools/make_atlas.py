#!/usr/bin/env python3
"""Derivation recipe for the platformer-2d hero atlas (original art).

Draws the four 32x32 pose frames (idle/run/rise/fall, left-to-right) of the
original "Sprout" hero into a 128x32 RGBA PNG with a pure-stdlib encoder.
Deterministic: same inputs, same bytes. Run from anywhere:

  python games/platformer-2d/tools/make_atlas.py [--out src/assets/hero-atlas.png]

The output feeds the components2d `atlas` row (frame_size 32x32; idle x=0,
run x=32, rise x=64, fall x=96). The art is original to this game (no third
party source), so the license note in manifest.json records authorship.
"""
from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

W, H, FRAMES = 32, 32, 4

# palette (RGBA)
OUT = (16, 42, 44, 255)      # outline dark teal
BODY = (38, 166, 154, 255)   # teal body
LITE = (88, 214, 196, 255)   # light teal highlight
EYE = (240, 245, 245, 255)   # eye white
PUP = (18, 34, 40, 255)      # pupil
BELT = (240, 180, 60, 255)   # amber belt
BOOT = (118, 82, 50, 255)    # boots
CLEAR = (0, 0, 0, 0)


def blank():
    return [[CLEAR for _ in range(W)] for _ in range(H)]


def rect(px, x0, y0, x1, y1, color):
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            px[y][x] = color


def frame_idle():
    px = blank()
    # head
    rect(px, 11, 6, 20, 14, BODY)
    rect(px, 11, 6, 20, 6, OUT)
    rect(px, 11, 14, 20, 14, OUT)
    rect(px, 11, 6, 11, 14, OUT)
    rect(px, 20, 6, 20, 14, OUT)
    rect(px, 12, 7, 19, 13, LITE)
    rect(px, 14, 8, 19, 10, BODY)
    # eyes (facing right)
    rect(px, 16, 9, 17, 11, EYE)
    rect(px, 19, 9, 19, 11, EYE)
    rect(px, 17, 10, 17, 11, PUP)
    rect(px, 19, 10, 19, 11, PUP)
    # torso + belt
    rect(px, 12, 15, 19, 21, BODY)
    rect(px, 12, 15, 12, 21, OUT)
    rect(px, 19, 15, 19, 21, OUT)
    rect(px, 12, 18, 19, 18, BELT)
    # arms down at the sides
    rect(px, 9, 15, 11, 20, BODY)
    rect(px, 9, 15, 11, 15, OUT)
    rect(px, 9, 20, 11, 20, OUT)
    rect(px, 20, 15, 22, 20, BODY)
    rect(px, 20, 15, 22, 15, OUT)
    rect(px, 20, 20, 22, 20, OUT)
    # legs together, boots
    rect(px, 13, 22, 15, 27, BODY)
    rect(px, 16, 22, 18, 27, BODY)
    rect(px, 12, 27, 15, 28, BOOT)
    rect(px, 16, 27, 19, 28, BOOT)
    return px


def frame_run():
    px = frame_idle()
    # lean: shift head/torso right one px by adding a leading edge and a
    # trailing gap
    for y in range(6, 22):
        if px[y][11] != CLEAR and px[y][12] == CLEAR:
            pass
    rect(px, 21, 8, 21, 13, BODY)   # extended face edge
    rect(px, 21, 8, 21, 8, OUT)
    rect(px, 21, 13, 21, 13, OUT)
    # arms swing: front arm forward, back arm back
    rect(px, 8, 14, 11, 17, CLEAR)
    rect(px, 20, 14, 23, 20, CLEAR)
    rect(px, 21, 14, 24, 17, BODY)
    rect(px, 21, 14, 24, 14, OUT)
    rect(px, 24, 17, 24, 17, OUT)
    rect(px, 7, 18, 10, 21, BODY)
    rect(px, 7, 21, 10, 21, OUT)
    rect(px, 7, 18, 7, 18, OUT)
    # legs split: front leg forward, back leg bent
    rect(px, 13, 22, 18, 27, CLEAR)
    rect(px, 15, 22, 17, 25, BODY)
    rect(px, 17, 24, 20, 26, BODY)
    rect(px, 19, 26, 22, 27, BOOT)
    rect(px, 12, 22, 14, 24, BODY)
    rect(px, 10, 25, 13, 26, BODY)
    rect(px, 9, 26, 12, 27, BOOT)
    return px


def frame_rise():
    px = blank()
    # head (tucked, shifted up 1)
    rect(px, 11, 5, 20, 13, BODY)
    rect(px, 11, 5, 20, 5, OUT)
    rect(px, 11, 13, 20, 13, OUT)
    rect(px, 11, 5, 11, 13, OUT)
    rect(px, 20, 5, 20, 13, OUT)
    rect(px, 12, 6, 19, 12, LITE)
    rect(px, 14, 7, 19, 9, BODY)
    rect(px, 16, 8, 17, 10, EYE)
    rect(px, 19, 8, 19, 10, EYE)
    rect(px, 17, 9, 17, 10, PUP)
    rect(px, 19, 9, 19, 10, PUP)
    # torso + belt
    rect(px, 12, 14, 19, 20, BODY)
    rect(px, 12, 14, 12, 20, OUT)
    rect(px, 19, 14, 19, 20, OUT)
    rect(px, 12, 17, 19, 17, BELT)
    # both arms UP
    rect(px, 8, 3, 10, 14, BODY)
    rect(px, 8, 3, 10, 3, OUT)
    rect(px, 8, 14, 10, 14, OUT)
    rect(px, 21, 3, 23, 14, BODY)
    rect(px, 21, 3, 23, 3, OUT)
    rect(px, 21, 14, 23, 14, OUT)
    # legs tucked under
    rect(px, 13, 21, 18, 25, BODY)
    rect(px, 13, 25, 18, 25, OUT)
    rect(px, 12, 25, 14, 26, BOOT)
    rect(px, 17, 25, 19, 26, BOOT)
    return px


def frame_fall():
    px = blank()
    # head
    rect(px, 11, 5, 20, 13, BODY)
    rect(px, 11, 5, 20, 5, OUT)
    rect(px, 11, 13, 20, 13, OUT)
    rect(px, 11, 5, 11, 13, OUT)
    rect(px, 20, 5, 20, 13, OUT)
    rect(px, 12, 6, 19, 12, LITE)
    rect(px, 14, 7, 19, 9, BODY)
    rect(px, 16, 8, 17, 10, EYE)
    rect(px, 19, 8, 19, 10, EYE)
    rect(px, 17, 9, 17, 10, PUP)
    rect(px, 19, 9, 19, 10, PUP)
    # torso + belt
    rect(px, 12, 14, 19, 20, BODY)
    rect(px, 12, 14, 12, 20, OUT)
    rect(px, 19, 14, 19, 20, OUT)
    rect(px, 12, 17, 19, 17, BELT)
    # arms out to the sides
    rect(px, 6, 14, 11, 16, BODY)
    rect(px, 6, 14, 6, 16, OUT)
    rect(px, 6, 16, 11, 16, OUT)
    rect(px, 20, 14, 25, 16, BODY)
    rect(px, 25, 14, 25, 16, OUT)
    rect(px, 20, 16, 25, 16, OUT)
    # legs spread
    rect(px, 12, 21, 14, 26, BODY)
    rect(px, 17, 21, 19, 26, BODY)
    rect(px, 10, 26, 13, 27, BOOT)
    rect(px, 18, 26, 21, 27, BOOT)
    return px


def png_chunk(tag, data):
    return (struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))


def encode(frames):
    raw = bytearray()
    for y in range(H):
        raw.append(0)  # filter none
        for px in frames:  # the four frames sit side by side per scanline
            for x in range(W):
                raw.extend(px[y][x])
    ihdr = struct.pack(">IIBBBBB", W * FRAMES, H, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + png_chunk(b"IHDR", ihdr)
            + png_chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + png_chunk(b"IEND", b""))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "src" / "assets" / "hero-atlas.png"))
    args = ap.parse_args()
    blob = encode([frame_idle(), frame_run(), frame_rise(), frame_fall()])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    print(f"wrote {out} ({len(blob)} bytes)")


if __name__ == "__main__":
    main()
