#!/usr/bin/env python3
"""Procedural HD Pixel-Art & WAV Asset Generator for P10-A Whispering Lake & Meadow."""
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


def write_wav(path: Path, freq_hz: float, dur_sec: float, wave_type: str = "sine", vol: float = 0.35) -> None:
    sr = 22050
    n = int(sr * dur_sec)
    frames = bytearray()
    rng = random.Random(int(freq_hz * 100))
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.02) * max(0.0, 1.0 - t / dur_sec)
        if wave_type == "noise_burst":
            val = (rng.random() * 2.0 - 1.0) * math.sin(2 * math.pi * freq_hz * t) * 0.65
        elif wave_type == "chord":
            val = (
                math.sin(2 * math.pi * freq_hz * t) * 0.5
                + math.sin(2 * math.pi * freq_hz * 1.25 * t) * 0.3
                + math.sin(2 * math.pi * freq_hz * 1.5 * t) * 0.25
            )
        else:
            val = math.sin(2 * math.pi * freq_hz * t)
        s = int(max(-1.0, min(1.0, val * env * vol)) * 32767)
        frames.extend(struct.pack("<h", s))
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(bytes(frames))


def px_rect(draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, color: tuple[int, int, int, int]) -> None:
    draw.rectangle([x, y, x + w - 1, y + h - 1], fill=color)


def gen_terrain() -> None:
    img = Image.new("RGBA", (256, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = random.Random(42)

    def fill_tile(tx: int, ty: int, base: tuple[int, int, int], acc1: tuple[int, int, int], acc2: tuple[int, int, int], mode: str) -> None:
        ox, oy = tx * 64, ty * 64
        px_rect(d, ox, oy, 64, 64, (*base, 255))
        for _ in range(95):
            px = ox + rng.randrange(0, 62, 2)
            py = oy + rng.randrange(0, 62, 2)
            col = acc1 if rng.random() < 0.6 else acc2
            if mode == "grass":
                px_rect(d, px, py, 2, 4, (*col, 255))
            elif mode == "water":
                px_rect(d, px, py, 6, 2, (*col, 255))
            elif mode == "stone":
                px_rect(d, px, py, 4, 4, (*col, 255))
            else:
                px_rect(d, px, py, 3, 2, (*col, 255))
        if mode == "flower":
            for fx, fy, fc in [(14, 18, (255, 226, 110)), (40, 14, (255, 160, 190)), (24, 44, (170, 230, 255)), (48, 46, (255, 240, 160))]:
                px_rect(d, ox + fx, oy + fy, 6, 6, (*fc, 255))
                px_rect(d, ox + fx + 2, oy + fy + 2, 2, 2, (255, 255, 255, 255))
        elif mode == "pier":
            for py in range(0, 64, 12):
                px_rect(d, ox, oy + py, 64, 10, (148, 98, 56, 255))
                px_rect(d, ox, oy + py + 9, 64, 2, (92, 58, 30, 255))
                px_rect(d, ox + 4, oy + py + 2, 3, 3, (176, 126, 76, 255))
                px_rect(d, ox + 56, oy + py + 2, 3, 3, (176, 126, 76, 255))
        elif mode == "stone":
            for sy in range(4, 60, 18):
                for sx in range(4, 60, 20):
                    px_rect(d, ox + sx, oy + sy, 16, 13, (174, 178, 172, 255))
                    px_rect(d, ox + sx, oy + sy, 16, 3, (206, 212, 204, 255))
                    px_rect(d, ox + sx + 1, oy + sy + 11, 14, 2, (124, 130, 126, 255))

    fill_tile(0, 0, (66, 142, 74), (84, 168, 86), (52, 118, 62), "grass")
    fill_tile(1, 0, (70, 148, 78), (94, 178, 94), (54, 122, 64), "flower")
    fill_tile(2, 0, (144, 148, 140), (168, 172, 164), (118, 122, 116), "stone")
    fill_tile(3, 0, (194, 176, 128), (212, 196, 148), (162, 144, 98), "sand")
    fill_tile(0, 1, (36, 118, 152), (48, 142, 176), (26, 94, 128), "water")
    fill_tile(1, 1, (120, 78, 44), (146, 98, 56), (92, 58, 30), "pier")
    fill_tile(2, 1, (112, 136, 124), (138, 164, 148), (88, 108, 98), "stone")
    fill_tile(3, 1, (108, 160, 118), (132, 184, 132), (82, 132, 92), "grass")
    img.save(ASSETS / "terrain.png")


def gen_props_hero() -> None:
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)

    # [0,0,128,160]: Ancient Willow Tree (tall shaded trunk + lush layered hanging canopy)
    px_rect(d, 50, 92, 28, 64, (104, 68, 42, 255))
    px_rect(d, 54, 96, 10, 56, (132, 88, 56, 255))
    px_rect(d, 44, 146, 40, 12, (86, 56, 34, 255))
    # Canopy tiers
    for cx, cy, rx, ry, col in [
        (64, 58, 56, 44, (34, 114, 64, 245)),
        (64, 52, 48, 36, (52, 148, 82, 245)),
        (56, 44, 34, 24, (84, 184, 102, 245)),
        (76, 48, 28, 22, (74, 172, 94, 245)),
    ]:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    # Hanging willow vines
    for vx in range(20, 110, 12):
        px_rect(d, vx, 78, 4, 32 + (vx % 16), (62, 156, 86, 230))

    # [128,0,128,160]: Sakura Blossom Tree
    px_rect(d, 180, 96, 24, 60, (112, 72, 54, 255))
    for cx, cy, rx, ry, col in [
        (192, 60, 52, 40, (216, 120, 152, 245)),
        (192, 50, 42, 30, (244, 158, 186, 245)),
        (184, 42, 28, 20, (255, 202, 220, 245)),
    ]:
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)

    # [256,0,64,96]: Stone Lantern
    px_rect(d, 276, 72, 24, 20, (130, 136, 142, 255))
    px_rect(d, 282, 38, 12, 34, (148, 154, 160, 255))
    px_rect(d, 274, 24, 28, 16, (255, 220, 118, 255))
    px_rect(d, 270, 14, 36, 12, (112, 120, 128, 255))

    # [320,0,64,64]: Pier Post
    px_rect(d, 344, 14, 16, 46, (138, 92, 54, 255))
    px_rect(d, 340, 10, 24, 10, (174, 120, 74, 255))
    px_rect(d, 346, 24, 12, 8, (242, 202, 92, 255))

    # [384,0,64,64]: Hero (traveler with straw hat + turquoise tunic)
    px_rect(d, 400, 10, 32, 10, (236, 198, 102, 255))
    px_rect(d, 406, 4, 20, 8, (218, 174, 82, 255))
    px_rect(d, 406, 20, 20, 14, (244, 206, 172, 255))
    px_rect(d, 410, 24, 3, 4, (38, 42, 58, 255))
    px_rect(d, 419, 24, 3, 4, (38, 42, 58, 255))
    px_rect(d, 404, 34, 24, 18, (48, 146, 168, 255))
    px_rect(d, 406, 52, 8, 10, (66, 56, 74, 255))
    px_rect(d, 418, 52, 8, 10, (66, 56, 74, 255))

    # [448,0,64,64]: Soft Shadow Blob
    d.ellipse([454, 20, 506, 46], fill=(14, 20, 34, 140))

    # [0,160,128,64]: Background Sky Cloud Drift
    d.ellipse([12, 172, 116, 214], fill=(224, 244, 255, 115))
    d.ellipse([32, 166, 98, 202], fill=(246, 252, 255, 140))

    # [128,160,128,64]: Foreground Mist Veil
    d.ellipse([140, 172, 244, 214], fill=(196, 238, 224, 85))

    img.save(ASSETS / "props_hero.png")


def gen_map_and_tileset() -> None:
    tileset = {
        "schema": "age.tileset/2",
        "tile_px": 64,
        "atlases": [{"id": "terrain", "path": "assets/terrain.png", "width": 256, "height": 128}],
        "tiles": [
            {"id": 1, "name": "meadow", "atlas": "terrain", "rect": [0, 0, 64, 64], "solid": False},
            {"id": 2, "name": "wildflower", "atlas": "terrain", "rect": [64, 0, 64, 64], "solid": False},
            {"id": 3, "name": "path", "atlas": "terrain", "rect": [128, 0, 64, 64], "solid": False},
            {"id": 4, "name": "sand", "atlas": "terrain", "rect": [192, 0, 64, 64], "solid": False},
            {"id": 5, "name": "lake", "atlas": "terrain", "rect": [0, 64, 64, 64], "solid": False},
            {"id": 6, "name": "pier", "atlas": "terrain", "rect": [64, 64, 64, 64], "solid": False},
            {"id": 7, "name": "shrine_stone", "atlas": "terrain", "rect": [128, 64, 64, 64], "solid": False},
            {"id": 8, "name": "clover", "atlas": "terrain", "rect": [192, 64, 64, 64], "solid": False},
        ],
    }
    (ROOT / "tileset.json").write_text(json.dumps(tileset, indent=2), encoding="utf-8")

    cells = []
    for y in range(11):
        for x in range(18):
            if x >= 11 and 2 <= y <= 8:
                tid = 6 if (y == 5 and x <= 13) else 5
            elif x == 10 and 2 <= y <= 8:
                tid = 6 if y == 5 else 4
            elif y == 5 and 2 <= x <= 9:
                tid = 3
            elif (x + y * 3) % 7 == 0:
                tid = 2
            elif (x * 5 + y) % 9 == 0:
                tid = 8
            else:
                tid = 1
            cells.append({"x": x, "y": y, "tile_id": tid})
    tilemap = {
        "schema": "age.tilemap/2",
        "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
        "tileset": "tileset.json",
        "layers": [{"name": "ground", "pass": "ground", "cells": cells}],
    }
    (ROOT / "map.json").write_text(json.dumps(tilemap, indent=2), encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    gen_terrain()
    gen_props_hero()
    gen_map_and_tileset()
    write_wav(ASSETS / "sfx_leaf_1.wav", 520.0, 0.16, "noise_burst", 0.30)
    write_wav(ASSETS / "sfx_leaf_2.wav", 640.0, 0.15, "noise_burst", 0.28)
    write_wav(ASSETS / "sfx_leaf_3.wav", 440.0, 0.18, "noise_burst", 0.32)
    write_wav(ASSETS / "sfx_water_step.wav", 330.0, 0.22, "noise_burst", 0.35)
    write_wav(ASSETS / "sfx_grass_step.wav", 260.0, 0.14, "noise_burst", 0.25)
    write_wav(ASSETS / "sfx_stinger.wav", 523.25, 0.65, "chord", 0.45)
    write_wav(ASSETS / "bgm_meadow.wav", 220.0, 1.5, "chord", 0.20)
    print("Generated P10-A assets cleanly.")


if __name__ == "__main__":
    main()
