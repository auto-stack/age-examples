#!/usr/bin/env python3
"""Procedural HD Pixel-Art & Combat WAV Generator for P11-A Crimson Blade Dojo."""
from __future__ import annotations

import json
import math
import random
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"


def write_wav(path: Path, freq_hz: float, dur_sec: float, mode: str = "sine", vol: float = 0.40) -> None:
    sr = 22050
    n = int(sr * dur_sec)
    frames = bytearray()
    rng = random.Random(int(freq_hz * 100))
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.01) * max(0.0, 1.0 - t / dur_sec)
        if mode == "slash":
            f = freq_hz * (1.4 - t / dur_sec * 0.7)
            val = math.sin(2 * math.pi * f * t) * 0.45 + (rng.random() * 2.0 - 1.0) * 0.45
        elif mode == "parry":
            val = math.sin(2 * math.pi * 1046.5 * t) * 0.55 + math.sin(2 * math.pi * 1568.0 * t) * 0.45
        elif mode == "dash":
            val = (rng.random() * 2.0 - 1.0) * (1.0 - t / dur_sec) * 0.6
        else:
            val = math.sin(2 * math.pi * freq_hz * t) * 0.6 + math.sin(2 * math.pi * freq_hz * 1.5 * t) * 0.3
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
    img = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tile 1: Dark hardwood dojo plank
    px(d, 0, 0, 64, 64, (58, 38, 28, 255))
    for y in range(0, 64, 16):
        px(d, 0, y + 14, 64, 2, (36, 22, 16, 255))
        px(d, 4, y + 4, 20, 3, (74, 48, 36, 255))
    # Tile 2: Tatami combat mat (olive bamboo weave)
    px(d, 64, 0, 64, 64, (132, 138, 86, 255))
    px(d, 64, 0, 64, 4, (52, 42, 34, 255))
    px(d, 64, 60, 64, 4, (52, 42, 34, 255))
    for y in range(8, 56, 8):
        px(d, 68, y, 56, 2, (146, 152, 98, 255))
    # Tile 3: Crimson border carpet trim
    px(d, 128, 0, 64, 64, (136, 36, 42, 255))
    px(d, 132, 4, 56, 56, (164, 48, 54, 255))
    px(d, 136, 8, 48, 48, (118, 30, 36, 255))
    # Tile 4: Stone dojo wall pillar (solid)
    px(d, 192, 0, 64, 64, (44, 46, 58, 255))
    px(d, 196, 4, 56, 24, (74, 78, 94, 255))
    px(d, 196, 32, 56, 26, (62, 66, 82, 255))
    img.save(ASSETS / "terrain.png")


def gen_actors_props() -> None:
    img = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Hero [0,0,64,64]: Crimson Blade Samurai with ronin hat + katana
    px(d, 12, 8, 40, 8, (186, 54, 48, 255))
    px(d, 18, 2, 28, 8, (218, 74, 66, 255))
    px(d, 22, 16, 20, 14, (242, 208, 178, 255))
    px(d, 26, 20, 4, 4, (32, 28, 42, 255))
    px(d, 35, 20, 4, 4, (32, 28, 42, 255))
    px(d, 18, 30, 28, 22, (38, 48, 72, 255))
    px(d, 18, 40, 28, 4, (218, 54, 54, 255))
    px(d, 46, 26, 14, 4, (220, 236, 250, 255))  # katana blade
    px(d, 20, 52, 9, 10, (28, 32, 48, 255))
    px(d, 35, 52, 9, 10, (28, 32, 48, 255))

    # Oni Boss [64,0,96,96]: Horned Crimson Demon Armor
    px(d, 90, 4, 8, 14, (248, 212, 118, 255))
    px(d, 126, 4, 8, 14, (248, 212, 118, 255))
    px(d, 86, 16, 52, 28, (168, 34, 44, 255))
    px(d, 96, 26, 8, 6, (255, 228, 96, 255))
    px(d, 120, 26, 8, 6, (255, 228, 96, 255))
    px(d, 78, 44, 68, 34, (74, 30, 42, 255))
    px(d, 84, 48, 56, 12, (206, 54, 58, 255))
    px(d, 68, 36, 12, 46, (186, 198, 214, 255))  # kanabo club
    px(d, 92, 78, 14, 16, (48, 24, 34, 255))
    px(d, 118, 78, 14, 16, (48, 24, 34, 255))

    # Lantern [160,0,48,64]
    px(d, 174, 8, 20, 8, (54, 34, 28, 255))
    px(d, 172, 16, 24, 28, (255, 196, 88, 255))
    px(d, 174, 44, 20, 8, (54, 34, 28, 255))

    # Drop shadow [208,0,48,48]
    d.ellipse([212, 16, 252, 36], fill=(12, 10, 18, 150))
    img.save(ASSETS / "actors_props.png")


def gen_map() -> None:
    ts = {
        "schema": "age.tileset/2",
        "tile_px": 64,
        "atlases": [{"id": "t", "path": "assets/terrain.png", "width": 256, "height": 128}],
        "tiles": [
            {"id": 1, "name": "wood", "atlas": "t", "rect": [0, 0, 64, 64], "solid": False},
            {"id": 2, "name": "tatami", "atlas": "t", "rect": [64, 0, 64, 64], "solid": False},
            {"id": 3, "name": "trim", "atlas": "t", "rect": [128, 0, 64, 64], "solid": False},
            {"id": 4, "name": "wall", "atlas": "t", "rect": [192, 0, 64, 64], "solid": True},
        ],
    }
    (ROOT / "tileset.json").write_text(json.dumps(ts, indent=2), encoding="utf-8")

    cells = []
    for y in range(11):
        for x in range(18):
            if x == 0 or x == 17 or y == 0 or y == 10:
                tid = 4
            elif 4 <= x <= 13 and 3 <= y <= 7:
                tid = 2
            elif (x == 3 or x == 14) and 2 <= y <= 8 or (y == 2 or y == 8) and 3 <= x <= 14:
                tid = 3
            else:
                tid = 1
            cells.append({"x": x, "y": y, "tile_id": tid})
    tm = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [{"name": "ground", "pass": "ground", "cells": cells}],
    }
    (ROOT / "map.json").write_text(json.dumps(tm, indent=2), encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    gen_terrain()
    gen_actors_props()
    gen_map()
    write_wav(ASSETS / "sfx_slash.wav", 420.0, 0.16, "slash", 0.40)
    write_wav(ASSETS / "sfx_parry.wav", 1046.5, 0.35, "parry", 0.50)
    write_wav(ASSETS / "sfx_harvest.wav", 240.0, 0.18, "slash", 0.42)
    write_wav(ASSETS / "sfx_dash.wav", 320.0, 0.14, "dash", 0.35)
    write_wav(ASSETS / "bgm_dojo.wav", 196.0, 1.4, "chord", 0.18)
    print("Generated P11-A Crimson Blade Dojo assets.")


if __name__ == "__main__":
    main()
