#!/usr/bin/env python3
"""Procedural Pixel-Art & Audio Asset Generator for P12-A Chronicle of the Starforge."""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def write_wav(path: Path, freq_hz: float, dur_sec: float, mode: str = "chime", vol: float = 0.38) -> None:
    sr = 22050
    n = int(sr * dur_sec)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.01) * max(0.0, 1.0 - t / dur_sec)
        if mode == "voice":
            val = math.sin(2 * math.pi * (freq_hz + 30.0 * math.sin(t * 14.0)) * t) * 0.65
        elif mode == "cast":
            val = math.sin(2 * math.pi * (freq_hz * (1.0 + t * 1.4)) * t) * 0.6 + math.sin(4 * math.pi * freq_hz * t) * 0.3
        else:
            val = math.sin(2 * math.pi * freq_hz * t) * 0.55 + math.sin(2 * math.pi * freq_hz * 1.5 * t) * 0.35
        s = int(max(-1.0, min(1.0, val * env * vol)) * 32767)
        frames.extend(struct.pack("<h", s))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def px(d: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, col: tuple[int, int, int, int]) -> None:
    d.rectangle([x, y, x + w - 1, y + h - 1], fill=col)


def gen_terrain() -> None:
    img = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tile 1: Starlit slate floor
    px(d, 0, 0, 64, 64, (38, 42, 62, 255))
    px(d, 2, 2, 60, 60, (46, 52, 76, 255))
    px(d, 10, 10, 4, 4, (74, 86, 122, 255))
    px(d, 44, 42, 4, 4, (74, 86, 122, 255))
    # Tile 2: Runic forge marble
    px(d, 64, 0, 64, 64, (62, 68, 96, 255))
    px(d, 68, 4, 56, 56, (78, 88, 124, 255))
    px(d, 90, 26, 12, 12, (108, 194, 242, 255))
    # Tile 3: Royal indigo & gold trim
    px(d, 128, 0, 64, 64, (44, 34, 84, 255))
    px(d, 132, 4, 56, 56, (62, 48, 114, 255))
    px(d, 132, 4, 56, 4, (238, 194, 82, 255))
    px(d, 132, 56, 56, 4, (238, 194, 82, 255))
    # Tile 4: Obsidian pillar (solid)
    px(d, 192, 0, 64, 64, (24, 26, 38, 255))
    px(d, 198, 6, 52, 24, (54, 62, 86, 255))
    px(d, 198, 34, 52, 24, (42, 48, 68, 255))
    img.save(ASSETS / "terrain.png")


def gen_actors_props() -> None:
    img = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Hero [0,0,64,64]: Starforge Vanguard
    px(d, 18, 8, 28, 10, (74, 152, 232, 255))  # crest helm
    px(d, 22, 18, 20, 14, (242, 210, 180, 255))  # face
    px(d, 26, 22, 4, 4, (28, 32, 52, 255))
    px(d, 35, 22, 4, 4, (28, 32, 52, 255))
    px(d, 16, 32, 32, 20, (54, 72, 118, 255))  # tunic
    px(d, 16, 42, 32, 4, (240, 198, 76, 255))  # gold belt
    px(d, 48, 26, 12, 5, (148, 228, 255, 255))  # starblade
    px(d, 20, 52, 9, 10, (34, 40, 62, 255))
    px(d, 35, 52, 9, 10, (34, 40, 62, 255))

    # PaperDoll Overlay Plate [0,64,64,64]: Bright Astral Crown/Cloak Overlay
    px(d, 14, 68, 36, 10, (255, 218, 82, 255))
    px(d, 28, 64, 8, 6, (124, 236, 255, 255))
    px(d, 14, 96, 36, 22, (74, 182, 242, 210))

    # Starforge Golem Boss [64,0,96,96]
    px(d, 82, 14, 60, 32, (94, 102, 134, 255))
    px(d, 96, 22, 10, 8, (112, 238, 255, 255))
    px(d, 118, 22, 10, 8, (112, 238, 255, 255))
    px(d, 74, 46, 76, 34, (68, 76, 108, 255))
    px(d, 98, 52, 28, 18, (255, 168, 64, 255))  # glowing core
    px(d, 84, 80, 18, 14, (44, 48, 72, 255))
    px(d, 122, 80, 18, 14, (44, 48, 72, 255))

    # Rune Lantern [160,0,48,64]
    px(d, 178, 10, 12, 20, (255, 216, 112, 255))
    px(d, 174, 30, 20, 28, (64, 52, 48, 255))

    # Starforge Anvil [208,0,48,64]
    px(d, 212, 24, 40, 14, (132, 148, 182, 255))
    px(d, 222, 38, 20, 18, (92, 104, 134, 255))
    img.save(ASSETS / "actors_props.png")


def gen_map() -> None:
    cells = []
    w, h = 18, 11
    for y in range(h):
        for x in range(w):
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                tid = 4
            elif 4 <= x <= 13 and 3 <= y <= 7:
                tid = 2
            elif 3 <= x <= 14 and 2 <= y <= 8:
                tid = 3
            else:
                tid = 1
            cells.append({"x": x, "y": y, "tile_id": tid})
    doc = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [{"name": "ground", "pass": "ground", "cells": cells}],
    }
    (ROOT / "map.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    gen_terrain()
    gen_actors_props()
    gen_map()
    write_wav(ASSETS / "sfx_voice_lin.wav", 330.0, 0.25, "voice", 0.35)
    write_wav(ASSETS / "sfx_cast.wav", 520.0, 0.22, "cast", 0.40)
    write_wav(ASSETS / "sfx_loot.wav", 780.0, 0.28, "chime", 0.40)
    write_wav(ASSETS / "sfx_harvest.wav", 660.0, 0.18, "chime", 0.35)
    write_wav(ASSETS / "bgm_starforge.wav", 220.0, 1.20, "chime", 0.18)


if __name__ == "__main__":
    main()
