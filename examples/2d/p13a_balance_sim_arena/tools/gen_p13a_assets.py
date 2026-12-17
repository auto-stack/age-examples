#!/usr/bin/env python3
"""Procedural Pixel-Art, CSV Balance Table, Map & Audio Generator for P13-A Aegis Balance Lab."""
from __future__ import annotations

import json
import math
import struct
import wave
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
DATA = ROOT / "data"


def write_wav(path: Path, freq_hz: float, dur_sec: float, vol: float = 0.35) -> None:
    sr = 22050
    n = int(sr * dur_sec)
    frames = bytearray()
    for i in range(n):
        t = i / sr
        env = min(1.0, t / 0.01) * max(0.0, 1.0 - t / dur_sec)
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
    img = Image.new("RGBA", (256, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Tile 1: Dark slate lab tile
    px(d, 0, 0, 64, 64, (34, 42, 58, 255))
    px(d, 2, 2, 60, 60, (42, 52, 72, 255))
    px(d, 14, 14, 4, 4, (78, 96, 134, 255))
    # Tile 2: Illuminated arena grid
    px(d, 64, 0, 64, 64, (48, 62, 86, 255))
    px(d, 66, 2, 60, 60, (58, 76, 106, 255))
    px(d, 94, 30, 4, 4, (112, 214, 255, 255))
    # Tile 3: Gold/emerald trim
    px(d, 128, 0, 64, 64, (36, 68, 76, 255))
    px(d, 130, 4, 60, 4, (242, 200, 74, 255))
    px(d, 130, 56, 60, 4, (242, 200, 74, 255))
    # Tile 4: Lab obsidian barrier (solid)
    px(d, 192, 0, 64, 64, (22, 26, 36, 255))
    px(d, 198, 6, 52, 52, (46, 54, 76, 255))
    img.save(ASSETS / "terrain.png")


def gen_actors() -> None:
    img = Image.new("RGBA", (192, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # Hero [0,0,64,64]
    px(d, 18, 6, 28, 10, (74, 198, 242, 255))
    px(d, 22, 16, 20, 14, (242, 210, 180, 255))
    px(d, 26, 20, 4, 4, (26, 30, 48, 255))
    px(d, 35, 20, 4, 4, (26, 30, 48, 255))
    px(d, 16, 30, 32, 22, (48, 86, 132, 255))
    px(d, 16, 40, 32, 4, (242, 202, 82, 255))
    px(d, 48, 24, 10, 6, (120, 240, 255, 255))
    px(d, 20, 52, 9, 10, (30, 36, 56, 255))
    px(d, 35, 52, 9, 10, (30, 36, 56, 255))
    # Guardian Target Dummy [64,0,64,64]
    px(d, 76, 10, 40, 20, (118, 128, 158, 255))
    px(d, 86, 16, 6, 6, (255, 196, 72, 255))
    px(d, 100, 16, 6, 6, (255, 196, 72, 255))
    px(d, 74, 30, 44, 24, (84, 92, 118, 255))
    px(d, 86, 36, 20, 12, (255, 132, 68, 255))
    px(d, 80, 54, 10, 8, (54, 60, 78, 255))
    px(d, 102, 54, 10, 8, (54, 60, 78, 255))
    # Chrono Console [128,0,64,64]
    px(d, 142, 18, 36, 24, (64, 178, 226, 255))
    px(d, 146, 22, 28, 16, (24, 48, 76, 255))
    px(d, 152, 42, 16, 18, (88, 96, 120, 255))
    img.save(ASSETS / "actors.png")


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


def gen_csv() -> None:
    DATA.mkdir(parents=True, exist_ok=True)
    csv_body = "\n".join(
        [
            "id,tier,rarity,sell_price,attack_bonus",
            "aegis_blade,2,rare,180.0,14",
            "iron_buckler,1,common,65.0,2",
            "chrono_core,4,epic,540.0,28",
        ]
    ) + "\n"
    (DATA / "items_balance.csv").write_text(csv_body, encoding="utf-8")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    gen_terrain()
    gen_actors()
    gen_map()
    gen_csv()
    write_wav(ASSETS / "sfx_sim_ok.wav", 660.0, 0.20, 0.35)
    write_wav(ASSETS / "sfx_alert.wav", 240.0, 0.28, 0.40)


if __name__ == "__main__":
    main()
