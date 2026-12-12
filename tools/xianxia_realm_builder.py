#!/usr/bin/env python3
"""Procedural PBR Xianxia models, CC0 SFX, and 3-stage Wave 3 scene builder for F3."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import struct
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "xianxia_cloud_realm"
ASSETS_DIR = GAME_DIR / "assets"
STAGES_DIR = GAME_DIR / "stages"
BLENDER_SCRIPT = Path(__file__).resolve().parent / "blender_xianxia_assets.py"


def find_blender_exe(explicit: str | None = None) -> Path | None:
    candidates = [explicit, os.environ.get("BLENDER_BIN"), shutil.which("blender")]
    for root in (Path("E:/soft"), Path("C:/Program Files/Blender Foundation")):
        if root.is_dir():
            for child in sorted(root.glob("Blender*"), reverse=True):
                exe = child / "blender.exe"
                if exe.is_file():
                    candidates.append(str(exe))
    for item in candidates:
        if item:
            p = Path(item)
            if p.is_file():
                return p
    return None


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_audio(path: Path, duration: float, waveform) -> None:
    rate = 24_000
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        frames = bytearray()
        total = round(duration * rate)
        for index in range(total):
            sample = max(-1.0, min(1.0, float(waveform(index / rate, index))))
            frames.extend(struct.pack("<h", round(sample * 30_000)))
        stream.writeframes(bytes(frames))


def sword_slash(t: float, index: int) -> float:
    noise = (((index * 73 ^ index * index * 131) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 420.0)) * math.exp(-t * 18.0)
    whoosh = 0.36 * noise * math.exp(-t * 14.0)
    ring = 0.44 * math.sin(math.tau * (980.0 * t - 1100.0 * t * t))
    edge = 0.22 * math.sin(math.tau * 2340.0 * t) * math.exp(-t * 28.0)
    return env * (whoosh + ring + edge)


def qi_wave_sfx(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 160.0)) * math.exp(-t * 7.5)
    sweep = math.sin(math.tau * (420.0 * t + 680.0 * t * t))
    harmonic = math.sin(math.tau * (840.0 * t + 1020.0 * t * t))
    bell = math.sin(math.tau * 1567.98 * t) * math.exp(-t * 11.0)
    return env * (0.42 * sweep + 0.30 * harmonic + 0.28 * bell)


def spirit_dash(t: float, index: int) -> float:
    noise = (((index * 97 ^ index * 41) % 251) - 125) / 125.0
    env = (1.0 - math.exp(-t * 500.0)) * math.exp(-t * 16.0)
    return env * (
        0.48 * noise * math.exp(-t * 10.0)
        + 0.34 * math.sin(math.tau * (740.0 * t + 900.0 * t * t))
        + 0.22 * math.sin(math.tau * 1760.0 * t) * math.exp(-t * 20.0)
    )


def hit_clang(t: float, index: int) -> float:
    noise = (((index * 67 ^ index * index * 53) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 1200.0)) * math.exp(-t * 24.0)
    return env * (
        0.46 * math.sin(math.tau * 1174.66 * t)
        + 0.34 * math.sin(math.tau * 1950.0 * t)
        + 0.24 * noise * math.exp(-t * 42.0)
    )


def boss_roar(t: float, index: int) -> float:
    noise = (((index * 43 ^ index * index * 29) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 45.0)) * math.exp(-t * 4.2)
    gong = math.sin(math.tau * (110.0 * t - 48.0 * t * t))
    overtone = math.sin(math.tau * (164.81 * t - 65.0 * t * t))
    return env * (0.58 * gong + 0.30 * overtone + 0.24 * noise * math.exp(-t * 6.0))


def lotus_chime(t: float, _index: int) -> float:
    notes = (587.33, 739.99, 880.00, 1174.66)
    step = min(3, int(t / 0.08))
    freq = notes[step]
    local_t = t - step * 0.08
    env = (1.0 - math.exp(-local_t * 360.0)) * math.exp(-t * 6.5)
    return env * (0.54 * math.sin(math.tau * freq * t) + 0.22 * math.sin(math.tau * freq * 2.0 * t))


def damage_hit(t: float, index: int) -> float:
    noise = (((index * 61 ^ index * index * 19) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 320.0)) * math.exp(-t * 18.0)
    return env * (0.68 * math.sin(math.tau * (96.0 * t - 115.0 * t * t)) + 0.28 * noise)


def victory_chime(t: float, _index: int) -> float:
    if t < 0.13:
        freq, local_t = 587.33, t
    elif t < 0.26:
        freq, local_t = 739.99, t - 0.13
    elif t < 0.40:
        freq, local_t = 880.00, t - 0.26
    else:
        freq, local_t = 1174.66, t - 0.40
    env = (1.0 - math.exp(-local_t * 250.0)) * math.exp(-local_t * 4.2)
    return env * (
        0.50 * math.sin(math.tau * freq * t)
        + 0.26 * math.sin(math.tau * freq * 1.5 * t)
        + 0.14 * math.sin(math.tau * freq * 2.0 * t)
    )


class Glb:
    def __init__(self) -> None:
        self.binary = bytearray()
        self.views: list[dict] = []
        self.accessors: list[dict] = []

    def rows(self, rows, fmt: str, kind: str, component_type: int, bounds: bool = False) -> int:
        offset = len(self.binary)
        for row in rows:
            self.binary.extend(struct.pack("<" + fmt * len(row), *row))
        byte_len = len(self.binary) - offset
        self.binary.extend(bytes((-len(self.binary)) % 4))
        self.views.append({"buffer": 0, "byteOffset": offset, "byteLength": byte_len})
        entry: dict = {
            "bufferView": len(self.views) - 1,
            "componentType": component_type,
            "count": len(rows),
            "type": kind,
        }
        if bounds:
            cols = list(zip(*rows))
            entry["min"] = [min(col) for col in cols]
            entry["max"] = [max(col) for col in cols]
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def dump(self, scene: dict) -> bytes:
        self.binary.extend(bytes((-len(self.binary)) % 4))
        scene.update({
            "asset": {"version": "2.0", "generator": "AGE F3 Xianxia Cloud Realm Builder"},
            "accessors": self.accessors,
            "bufferViews": self.views,
            "buffers": [{"byteLength": len(self.binary)}],
        })
        doc = json.dumps(scene, separators=(",", ":")).encode("utf-8")
        doc += b" " * ((-len(doc)) % 4)
        chunks = struct.pack("<I4s", len(doc), b"JSON") + doc
        chunks += struct.pack("<I4s", len(self.binary), b"BIN\0") + self.binary
        return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def box_tris(center, size):
    points = [
        tuple(center[i] + sign[i] * size[i] / 2.0 for i in range(3))
        for sign in (
            (-1, -1, -1), (1, -1, -1), (-1, 1, -1), (1, 1, -1),
            (-1, -1, 1), (1, -1, 1), (-1, 1, 1), (1, 1, 1),
        )
    ]
    for corners, normal in (
        ((0, 2, 3, 1), (0.0, 0.0, -1.0)),
        ((4, 5, 7, 6), (0.0, 0.0, 1.0)),
        ((0, 4, 6, 2), (-1.0, 0.0, 0.0)),
        ((1, 3, 7, 5), (1.0, 0.0, 0.0)),
        ((0, 1, 5, 4), (0.0, -1.0, 0.0)),
        ((2, 6, 7, 3), (0.0, 1.0, 0.0)),
    ):
        for index in (0, 1, 2, 0, 2, 3):
            yield points[corners[index]], normal


def oct_bevel_box(center, size, bevel=0.14):
    sx, sy, sz = size
    bx = max(sx * (1.0 - bevel), sx - 0.08)
    by = max(sy * (1.0 - bevel), sy - 0.08)
    bz = max(sz * (1.0 - bevel), sz - 0.08)
    yield from box_tris(center, (bx, sy, bz))
    yield from box_tris(center, (sx, by, bz))
    yield from box_tris(center, (bx, by, sz))


def build_static_glb(name: str, parts: list[tuple[int, tuple, tuple, bool]], palette) -> bytes:
    """Build opaque PBR glTF 2.0 model (strictly pbrMetallicRoughness only, no emissiveFactor)."""
    glb = Glb()
    buckets: dict[int, list] = {}
    for slot, center, size, bevel in parts:
        gen = oct_bevel_box(center, size, bevel=0.12) if bevel else box_tris(center, size)
        buckets.setdefault(slot, []).extend(gen)

    primitives = []
    materials = []
    for slot, (mat_name, rgba, metal, rough) in enumerate(palette):
        materials.append({
            "name": mat_name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        })
        tris = buckets.get(slot, [])
        if not tris:
            continue
        positions = [p for p, _ in tris]
        normals = [n for _, n in tris]
        idx_fmt = "H" if len(tris) < 65536 else "I"
        idx_type = 5123 if len(tris) < 65536 else 5125
        primitives.append({
            "attributes": {
                "POSITION": glb.rows(positions, "f", "VEC3", 5126, bounds=True),
                "NORMAL": glb.rows(normals, "f", "VEC3", 5126),
            },
            "indices": glb.rows([(i,) for i in range(len(tris))], idx_fmt, "SCALAR", idx_type),
            "material": slot,
        })

    return glb.dump({
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": primitives}],
        "materials": materials,
    })


def build_sword_immortal_glb() -> bytes:
    """Xianxia sword cultivator facing -Z (white/azure robes, jade sash, gilded crown & boots)."""
    palette = [
        ("Cloud Robe", [0.88, 0.92, 0.97, 1.0], 0.08, 0.55),
        ("Azure Silk", [0.16, 0.52, 0.68, 1.0], 0.16, 0.42),
        ("Jade Ornament", [0.18, 0.86, 0.66, 1.0], 0.25, 0.24),
        ("Celestial Gold", [0.92, 0.74, 0.28, 1.0], 0.85, 0.22),
        ("Ink Hair", [0.10, 0.11, 0.15, 1.0], 0.12, 0.65),
    ]
    parts = [
        # Lower robe & twin boots
        (0, (0.0, 0.45, 0.0), (0.62, 0.72, 0.46), True),
        (1, (0.0, 0.34, -0.02), (0.50, 0.68, 0.49), False),
        (4, (-0.16, 0.12, -0.06), (0.18, 0.22, 0.30), True),
        (4, (0.16, 0.12, -0.06), (0.18, 0.22, 0.30), True),
        # Upper tunic, jade sash & gold belt clasp
        (0, (0.0, 1.08, 0.0), (0.68, 0.62, 0.38), True),
        (1, (0.0, 0.95, 0.0), (0.70, 0.18, 0.41), True),
        (2, (0.0, 0.88, -0.20), (0.20, 0.16, 0.08), False),
        (3, (0.0, 0.88, -0.22), (0.12, 0.10, 0.06), False),
        # Flowing sleeves & shoulder pauldrons
        (1, (-0.44, 1.04, -0.04), (0.24, 0.46, 0.28), True),
        (1, (0.44, 1.04, -0.04), (0.24, 0.46, 0.28), True),
        (3, (-0.42, 1.30, 0.0), (0.28, 0.14, 0.32), True),
        (3, (0.42, 1.30, 0.0), (0.28, 0.14, 0.32), True),
        # Floating rear silk ribbons (+Z behind hero)
        (1, (-0.18, 0.88, 0.28), (0.16, 0.92, 0.08), False),
        (1, (0.18, 0.88, 0.28), (0.16, 0.92, 0.08), False),
        (2, (0.0, 0.72, 0.30), (0.14, 0.78, 0.06), False),
        # Head, ink hair topknot & golden guan crown + front hairline
        (0, (0.0, 1.56, -0.02), (0.34, 0.34, 0.32), True),
        (4, (0.0, 1.66, 0.04), (0.37, 0.24, 0.36), True),
        (4, (0.0, 1.84, 0.04), (0.16, 0.18, 0.16), True),
        (3, (0.0, 1.84, 0.04), (0.22, 0.08, 0.22), True),
        (2, (0.0, 1.88, -0.06), (0.08, 0.12, 0.08), False),
    ]
    return build_static_glb("SwordImmortal", parts, palette)


def build_flying_sword_glb() -> bytes:
    """Jade-and-gold spirit sword oriented tip toward -Z, pommel toward +Z."""
    palette = [
        ("Jade Blade", [0.22, 0.92, 0.78, 1.0], 0.55, 0.18),
        ("Celestial Gold", [0.95, 0.76, 0.26, 1.0], 0.88, 0.20),
        ("Obsidian Hilt", [0.12, 0.15, 0.20, 1.0], 0.45, 0.45),
    ]
    parts = [
        # Long tapered blade extending toward -Z
        (0, (0.0, 0.0, -0.45), (0.15, 0.045, 1.28), True),
        (0, (0.0, 0.0, -1.12), (0.09, 0.032, 0.28), True),
        (0, (0.0, 0.0, -1.28), (0.04, 0.020, 0.16), True),
        # Raised fuller ridge along center of blade
        (1, (0.0, 0.0, -0.30), (0.055, 0.062, 0.85), False),
        # Lotus crossguard & grip & pommel (+Z)
        (1, (0.0, 0.0, 0.20), (0.52, 0.09, 0.12), True),
        (2, (0.0, 0.0, 0.44), (0.08, 0.075, 0.42), True),
        (1, (0.0, 0.0, 0.68), (0.14, 0.12, 0.12), True),
    ]
    return build_static_glb("FlyingSword", parts, palette)


def build_spirit_wisp_glb() -> bytes:
    """Corrupted shadow wisp spirit facing -Z (obsidian armor + crimson eye core)."""
    palette = [
        ("Shadow Shell", [0.14, 0.11, 0.22, 1.0], 0.35, 0.48),
        ("Crimson Core", [0.96, 0.22, 0.28, 1.0], 0.22, 0.25),
        ("Void Gold", [0.76, 0.54, 0.24, 1.0], 0.78, 0.32),
    ]
    parts = [
        (0, (0.0, 0.90, 0.0), (0.72, 0.92, 0.68), True),
        (1, (0.0, 0.98, -0.34), (0.34, 0.24, 0.12), False),
        (1, (-0.36, 1.38, -0.05), (0.14, 0.42, 0.14), True),
        (1, (0.36, 1.38, -0.05), (0.14, 0.42, 0.14), True),
        # Orbital shards
        (2, (-0.64, 0.95, 0.08), (0.16, 0.46, 0.16), True),
        (2, (0.64, 0.95, 0.08), (0.16, 0.46, 0.16), True),
        (0, (0.0, 0.28, 0.14), (0.38, 0.40, 0.32), True),
    ]
    return build_static_glb("SpiritWisp", parts, palette)


def build_realm_boss_glb() -> bytes:
    """Imposing ~2.9m Crimson Demon Guardian facing -Z."""
    palette = [
        ("Demon Obsidian", [0.16, 0.13, 0.19, 1.0], 0.58, 0.42),
        ("Crimson Plate", [0.84, 0.14, 0.18, 1.0], 0.42, 0.32),
        ("Magma Bronze", [0.88, 0.56, 0.20, 1.0], 0.82, 0.28),
        ("Hellfire Eye", [1.00, 0.34, 0.14, 1.0], 0.15, 0.20),
    ]
    parts = [
        # Heavy greaves & armored skirt
        (0, (-0.38, 0.45, 0.0), (0.42, 0.90, 0.46), True),
        (0, (0.38, 0.45, 0.0), (0.42, 0.90, 0.46), True),
        (1, (0.0, 0.92, 0.0), (1.10, 0.38, 0.72), True),
        # Broad plated torso & crimson chest core
        (0, (0.0, 1.56, 0.0), (1.42, 1.06, 0.88), True),
        (1, (0.0, 1.60, -0.44), (0.86, 0.58, 0.16), True),
        (3, (0.0, 1.62, -0.52), (0.34, 0.32, 0.08), False),
        # Giant horned shoulder pauldrons & clawed arms
        (1, (-0.98, 1.88, 0.0), (0.62, 0.62, 0.68), True),
        (1, (0.98, 1.88, 0.0), (0.62, 0.62, 0.68), True),
        (2, (-1.10, 2.28, -0.05), (0.18, 0.44, 0.18), True),
        (2, (1.10, 2.28, -0.05), (0.18, 0.44, 0.18), True),
        (0, (-1.04, 1.24, -0.18), (0.44, 0.78, 0.52), True),
        (0, (1.04, 1.24, -0.18), (0.44, 0.78, 0.52), True),
        # Horned helm & dorsal halo spikes
        (0, (0.0, 2.34, -0.04), (0.62, 0.54, 0.60), True),
        (3, (0.0, 2.34, -0.35), (0.44, 0.14, 0.08), False),
        (1, (-0.42, 2.74, 0.04), (0.16, 0.64, 0.18), True),
        (1, (0.42, 2.74, 0.04), (0.16, 0.64, 0.18), True),
        (2, (0.0, 2.20, 0.58), (1.65, 0.14, 0.12), False),
        (2, (-0.75, 2.50, 0.58), (0.14, 0.85, 0.12), False),
        (2, (0.75, 2.50, 0.58), (0.14, 0.85, 0.12), False),
    ]
    return build_static_glb("RealmBoss", parts, palette)


def build_jade_pagoda_glb() -> bytes:
    """Three-tier Xianxia jade-and-vermilion pavilion landmark."""
    palette = [
        ("White Jade Stone", [0.80, 0.84, 0.82, 1.0], 0.08, 0.68),
        ("Vermilion Pillar", [0.68, 0.18, 0.16, 1.0], 0.12, 0.45),
        ("Emerald Tile", [0.16, 0.56, 0.48, 1.0], 0.24, 0.34),
        ("Gilded Bronze", [0.90, 0.72, 0.28, 1.0], 0.84, 0.24),
    ]
    parts = [
        # Stepped white stone foundation plinth
        (0, (0.0, 0.45, 0.0), (6.4, 0.90, 6.4), True),
        (0, (0.0, 1.15, 0.0), (5.2, 0.50, 5.2), True),
        # 4 vermilion corner columns + inner shrine core
        (1, (-1.9, 2.8, -1.9), (0.38, 2.9, 0.38), True),
        (1, (1.9, 2.8, -1.9), (0.38, 2.9, 0.38), True),
        (1, (-1.9, 2.8, 1.9), (0.38, 2.9, 0.38), True),
        (1, (1.9, 2.8, 1.9), (0.38, 2.9, 0.38), True),
        (0, (0.0, 2.7, 0.0), (2.6, 2.6, 2.6), True),
        # Tier 1 roof + Tier 2 gallery + roof
        (2, (0.0, 4.35, 0.0), (6.8, 0.52, 6.8), True),
        (1, (0.0, 5.45, 0.0), (3.4, 1.75, 3.4), True),
        (2, (0.0, 6.50, 0.0), (5.4, 0.46, 5.4), True),
        # Tier 3 sanctuary + roof + golden spire finial
        (0, (0.0, 7.45, 0.0), (2.3, 1.45, 2.3), True),
        (2, (0.0, 8.35, 0.0), (4.0, 0.42, 4.0), True),
        (3, (0.0, 9.45, 0.0), (0.48, 1.85, 0.48), True),
        (3, (0.0, 10.6, 0.0), (0.24, 0.65, 0.24), True),
    ]
    return build_static_glb("JadePagoda", parts, palette)


def build_spirit_deer_glb() -> bytes:
    """Gentle white-jade Spirit Deer neutral creature facing -Z."""
    palette = [
        ("White Jade Coat", [0.92, 0.96, 0.94, 1.0], 0.08, 0.48),
        ("Celestial Gold Antler", [0.96, 0.80, 0.30, 1.0], 0.82, 0.24),
        ("Emerald Spirit", [0.22, 0.90, 0.74, 1.0], 0.25, 0.22),
    ]
    parts = [
        # Torso & chest
        (0, (0.0, 0.88, 0.02), (0.48, 0.44, 0.98), True),
        (2, (0.0, 0.96, 0.02), (0.50, 0.14, 0.56), False),
        # 4 slender legs
        (0, (-0.16, 0.36, -0.34), (0.12, 0.72, 0.12), True),
        (0, (0.16, 0.36, -0.34), (0.12, 0.72, 0.12), True),
        (0, (-0.16, 0.36, 0.34), (0.12, 0.72, 0.12), True),
        (0, (0.16, 0.36, 0.34), (0.12, 0.72, 0.12), True),
        # Arched neck, head & muzzle facing -Z
        (0, (0.0, 1.24, -0.40), (0.22, 0.52, 0.24), True),
        (0, (0.0, 1.48, -0.56), (0.26, 0.24, 0.36), True),
        (0, (0.0, 1.44, -0.76), (0.16, 0.14, 0.18), True),
        # Jade eyes & tail
        (2, (-0.13, 1.51, -0.62), (0.05, 0.06, 0.06), False),
        (2, (0.13, 1.51, -0.62), (0.05, 0.06, 0.06), False),
        (0, (0.0, 0.98, 0.54), (0.14, 0.18, 0.16), True),
        # Branching golden antlers
        (1, (-0.12, 1.78, -0.46), (0.06, 0.42, 0.06), True),
        (1, (0.12, 1.78, -0.46), (0.06, 0.42, 0.06), True),
        (1, (-0.22, 1.92, -0.50), (0.18, 0.06, 0.06), True),
        (1, (0.22, 1.92, -0.50), (0.18, 0.06, 0.06), True),
        (1, (-0.24, 2.06, -0.52), (0.05, 0.24, 0.05), True),
        (1, (0.24, 2.06, -0.52), (0.05, 0.24, 0.05), True),
    ]
    return build_static_glb("SpiritDeer", parts, palette)


def build_practice_target_glb() -> bytes:
    """Grounded Xianxia training target stand with bullseye rings (front & back)."""
    palette = [
        ("Cedar Frame", [0.46, 0.28, 0.18, 1.0], 0.08, 0.72),
        ("Vermilion Ring", [0.88, 0.20, 0.20, 1.0], 0.14, 0.38),
        ("Ivory Board", [0.94, 0.92, 0.86, 1.0], 0.08, 0.46),
        ("Gilded Bullseye", [0.98, 0.78, 0.22, 1.0], 0.86, 0.22),
    ]
    parts = [
        # Heavy wooden base & central post
        (0, (0.0, 0.10, 0.0), (1.35, 0.20, 0.78), True),
        (0, (0.0, 1.00, 0.0), (0.24, 1.75, 0.24), True),
        (0, (-0.42, 0.45, 0.0), (0.18, 0.72, 0.18), True),
        (0, (0.42, 0.45, 0.0), (0.18, 0.72, 0.18), True),
        # Outer cedar board & concentric vermilion / ivory / gold bullseye
        (0, (0.0, 1.85, 0.0), (1.76, 1.76, 0.24), True),
        (1, (0.0, 1.85, 0.0), (1.52, 1.52, 0.28), True),
        (2, (0.0, 1.85, 0.0), (1.06, 1.06, 0.32), True),
        (1, (0.0, 1.85, 0.0), (0.64, 0.64, 0.35), True),
        (3, (0.0, 1.85, 0.0), (0.34, 0.34, 0.39), False),
    ]
    return build_static_glb("PracticeTarget", parts, palette)


def build_sky_target_glb() -> bytes:
    """Floating jade-and-gold celestial target ring for 3D aerial aiming & Sword Flight."""
    palette = [
        ("Celestial Jade", [0.22, 0.92, 0.76, 1.0], 0.32, 0.22),
        ("Sky Gold", [0.98, 0.80, 0.26, 1.0], 0.88, 0.20),
        ("Obsidian Rim", [0.16, 0.20, 0.28, 1.0], 0.55, 0.35),
    ]
    parts = [
        # Outer square-octagonal ring arms
        (2, (0.0, 0.88, 0.0), (1.68, 0.22, 0.26), True),
        (2, (0.0, -0.88, 0.0), (1.68, 0.22, 0.26), True),
        (2, (-0.88, 0.0, 0.0), (0.22, 1.68, 0.26), True),
        (2, (0.88, 0.0, 0.0), (0.22, 1.68, 0.26), True),
        # Inner jade inner-ring brackets
        (0, (0.0, 0.58, 0.0), (1.04, 0.16, 0.30), True),
        (0, (0.0, -0.58, 0.0), (1.04, 0.16, 0.30), True),
        (0, (-0.58, 0.0, 0.0), (0.16, 1.04, 0.30), True),
        (0, (0.58, 0.0, 0.0), (0.16, 1.04, 0.30), True),
        # Bright golden bullseye core diamond
        (1, (0.0, 0.0, 0.0), (0.56, 0.56, 0.40), True),
        (0, (0.0, 1.18, 0.0), (0.22, 0.38, 0.22), True),
        (0, (0.0, -1.18, 0.0), (0.22, 0.38, 0.22), True),
    ]
    return build_static_glb("SkyTarget", parts, palette)


STAGES = [
    {
        "dir": "training_sanctuary",
        "id": "training-sanctuary",
        "node": "TrainingSanctuaryRealm",
        "name": "Cloud Sanctuary Grounds",
        "difficulty": "Free Practice",
        "sandbox_mode": True,
        "boss_name": "",
        "boss_max_hp": 100.0,
        "minion_hp": 100.0,
        "water_level": 1.25,
        "terrain_height": 2.6,
        "terrain_seed": 211,
        "grove_seed": 64,
        "sun_dir": "(0.48, 0.78, -0.40)",
        "sun_color": "(1.0, 0.97, 0.90)",
        "sky_color": "(0.76, 0.90, 0.98)",
        "ground_color": "(0.22, 0.38, 0.30)",
        "fog_color": "(0.78, 0.90, 0.94)",
        "terrain_low": "(0.18, 0.54, 0.38)",
        "terrain_high": "(0.64, 0.88, 0.74)",
        "grove_color": "(0.22, 0.72, 0.48)",
        "lake_color": "[0.22, 0.70, 0.82, 0.86]",
        "qi_a": "[0.38, 0.98, 0.88]",
        "qi_b": "[0.98, 0.86, 0.42]",
        "spawn_position": [0.0, 2.8, 15.5],
        "boss_spawn": [0.0, 3.0, -9.0],
        "arena_radius": 25.0,
        "lotus_positions": [[-13.0, 2.6, 8.5], [13.0, 2.6, 8.5]],
        "neutral_nodes": ["deer_1", "deer_2", "deer_3"],
        "neutral_positions": [[-11.0, 2.6, 7.0], [11.5, 2.6, 4.5], [-5.0, 2.6, -11.0]],
        "target_nodes": [
            "target_ground_1",
            "target_ground_2",
            "target_ground_3",
            "target_sky_1",
            "target_sky_2",
            "target_sky_3",
        ],
        "target_positions": [
            [-7.5, 2.6, 5.5],
            [0.0, 2.6, 2.0],
            [7.5, 2.6, 5.5],
            [-8.5, 7.2, -3.0],
            [0.0, 9.6, -6.5],
            [8.5, 7.8, -2.5],
        ],
    },
    {
        "dir": "jade_peaks",
        "id": "jade-peaks",
        "node": "JadePeaksRealm",
        "name": "Emerald Cloud Peaks",
        "difficulty": "Trial",
        "boss_name": "CORRUPTED MOUNTAIN GOLEM",
        "boss_max_hp": 720.0,
        "minion_hp": 120.0,
        "water_level": 1.55,
        "terrain_height": 4.2,
        "terrain_seed": 301,
        "grove_seed": 88,
        "sun_dir": "(0.46, 0.72, -0.45)",
        "sun_color": "(1.0, 0.96, 0.88)",
        "sky_color": "(0.74, 0.88, 0.96)",
        "ground_color": "(0.18, 0.32, 0.26)",
        "fog_color": "(0.72, 0.86, 0.90)",
        "terrain_low": "(0.14, 0.48, 0.34)",
        "terrain_high": "(0.58, 0.84, 0.74)",
        "grove_color": "(0.18, 0.68, 0.44)",
        "lake_color": "[0.18, 0.66, 0.78, 0.86]",
        "qi_a": "[0.35, 0.95, 0.85]",
        "qi_b": "[0.98, 0.82, 0.32]",
        "spawn_position": [0.0, 3.0, 15.5],
        "boss_spawn": [0.0, 3.2, -9.0],
        "arena_radius": 24.0,
        "lotus_positions": [[-11.5, 2.8, 5.5], [11.5, 2.8, -2.5]],
    },
    {
        "dir": "lotus_temple",
        "id": "lotus-temple",
        "node": "LotusTempleRealm",
        "name": "Jade Lotus Temple",
        "difficulty": "Adepts",
        "boss_name": "VOID LOTUS WARDEN",
        "boss_max_hp": 960.0,
        "minion_hp": 150.0,
        "water_level": 1.45,
        "terrain_height": 4.8,
        "terrain_seed": 409,
        "grove_seed": 117,
        "sun_dir": "(-0.42, 0.64, -0.52)",
        "sun_color": "(1.0, 0.89, 0.74)",
        "sky_color": "(0.86, 0.78, 0.66)",
        "ground_color": "(0.22, 0.28, 0.24)",
        "fog_color": "(0.82, 0.78, 0.72)",
        "terrain_low": "(0.20, 0.44, 0.38)",
        "terrain_high": "(0.72, 0.78, 0.64)",
        "grove_color": "(0.24, 0.62, 0.50)",
        "lake_color": "[0.22, 0.62, 0.76, 0.88]",
        "qi_a": "[0.98, 0.84, 0.36]",
        "qi_b": "[0.32, 0.96, 0.80]",
        "spawn_position": [0.0, 3.0, 16.5],
        "boss_spawn": [0.0, 3.2, -10.5],
        "arena_radius": 25.0,
        "lotus_positions": [[-12.0, 2.8, 6.0], [12.0, 2.8, -3.0]],
    },
    {
        "dir": "celestial_spire",
        "id": "celestial-spire",
        "node": "CelestialSpireRealm",
        "name": "Celestial Demon Spire",
        "difficulty": "Demon Lord",
        "boss_name": "CRIMSON DEMON LORD",
        "boss_max_hp": 1220.0,
        "minion_hp": 180.0,
        "water_level": 1.35,
        "terrain_height": 5.4,
        "terrain_seed": 521,
        "grove_seed": 149,
        "sun_dir": "(0.35, 0.48, -0.68)",
        "sun_color": "(1.0, 0.76, 0.64)",
        "sky_color": "(0.66, 0.48, 0.56)",
        "ground_color": "(0.22, 0.16, 0.20)",
        "fog_color": "(0.48, 0.34, 0.42)",
        "terrain_low": "(0.24, 0.22, 0.30)",
        "terrain_high": "(0.58, 0.46, 0.52)",
        "grove_color": "(0.48, 0.22, 0.36)",
        "lake_color": "[0.36, 0.32, 0.56, 0.88]",
        "qi_a": "[1.00, 0.38, 0.32]",
        "qi_b": "[0.98, 0.82, 0.36]",
        "spawn_position": [0.0, 3.0, 17.0],
        "boss_spawn": [0.0, 3.2, -11.5],
        "arena_radius": 26.0,
        "lotus_positions": [[-12.5, 2.8, 6.5], [12.5, 2.8, -3.5]],
    },
]


def render_resources_at() -> str:
    return (
        'let hero_model = model3d.glb("assets/sword-immortal.glb")\n'
        'let sword_model = model3d.glb("assets/flying-sword.glb")\n'
        'let wisp_model = model3d.glb("assets/spirit-wisp.glb")\n'
        'let boss_model = model3d.glb("assets/realm-boss.glb")\n'
        'let pagoda_model = model3d.glb("assets/jade-pagoda.glb")\n'
        'let deer_model = model3d.glb("assets/spirit-deer.glb")\n'
        'let target_model = model3d.glb("assets/practice-target.glb")\n'
        'let sky_target_model = model3d.glb("assets/sky-target.glb")\n'
    )


def render_stage_main_at(stage: dict) -> str:
    sx, sy, sz = stage["spawn_position"]
    bx, by, bz = stage["boss_spawn"]
    l1x, l1y, l1z = stage["lotus_positions"][0]
    l2x, l2y, l2z = stage["lotus_positions"][1]
    sandbox = stage.get("sandbox_mode", False)
    if sandbox:
        use_res = "use resources: hero_model, sword_model, pagoda_model, deer_model, target_model, sky_target_model"
        actors = []
        for node, (nx, ny, nz) in zip(stage["neutral_nodes"], stage["neutral_positions"]):
            actors.append(
                f'        model3d {node} {{\n'
                f'            model: deer_model\n'
                f'            position: ({nx:.2f}, {ny:.2f}, {nz:.2f})\n'
                f'        }}'
            )
        for node, (tx, ty, tz) in zip(stage["target_nodes"], stage["target_positions"]):
            mdl = "sky_target_model" if "sky" in node else "target_model"
            actors.append(
                f'        model3d {node} {{\n'
                f'            model: {mdl}\n'
                f'            position: ({tx:.2f}, {ty:.2f}, {tz:.2f})\n'
                f'        }}'
            )
        actors_block = "\n".join(actors)
    else:
        use_res = "use resources: hero_model, sword_model, wisp_model, boss_model, pagoda_model"
        actors_block = f"""        model3d realm_boss {{
            model: boss_model
            position: ({bx:.2f}, {by:.2f}, {bz:.2f})
        }}
        model3d wisp_1 {{
            model: wisp_model
            position: (-8.0, 3.0, 2.0)
        }}
        model3d wisp_2 {{
            model: wisp_model
            position: (8.0, 3.0, 1.0)
        }}
        model3d wisp_3 {{
            model: wisp_model
            position: (0.0, 3.0, -3.5)
        }}"""
    return f"""{use_res}

node {stage["node"]} {{
    msg {{
        Restart
    }}
    model {{
        var clock int = 0
    }}
    on {{
        .Restart -> {{
            .clock = 0
        }}
    }}
    view-3d {{
        cameraController3d cam {{
            mode: "orbit"
            target: ({sx:.2f}, {sy + 1.4:.2f}, {sz:.2f})
            distance: 11.5
            yaw: 0.0
            pitch: -0.32
            look_sensitivity: 0.0025
        }}
        sky3d daylight {{
            sun_direction: {stage["sun_dir"]}
            turbidity: 2.8
            exposure: 0.72
        }}
        fog3d mist {{
            mode: "linear"
            color: {stage["fog_color"]}
            near: 30.0
            far: 98.0
        }}
        hemisphereLight sky_fill {{
            sky_color: {stage["sky_color"]}
            ground_color: {stage["ground_color"]}
            energy: 1.05
        }}
        directionalLight sun {{
            direction: {stage["sun_dir"]}
            color: {stage["sun_color"]}
            energy: 1.48
        }}
        terrain3d emerald_peaks {{
            width: 68.0
            depth: 68.0
            segments_x: 48
            segments_z: 48
            height_scale: {stage["terrain_height"]:.2f}
            noise_freq: 0.055
            octaves: 4
            seed: {stage["terrain_seed"]}
            color_low: {stage["terrain_low"]}
            color_high: {stage["terrain_high"]}
            roughness: 0.82
            metallic: 0.04
            pickable: true
        }}
        batchedMesh3d jade_grove {{
            kind: "sphere"
            count: 48
            spread: 58.0
            scale: 0.20
            lod_distances: [18.0, 34.0]
            frustum_culling: true
            use_lod: true
            use_bvh: true
            pickable: false
            seed: {stage["grove_seed"]}
            color: {stage["grove_color"]}
            metallic: 0.35
            roughness: 0.32
        }}
        customMaterial3d cloud_lake {{
            kind: "plane"
            position: (0.0, {stage["water_level"]:.2f}, 0.0)
            scale: [78.0, 1.0, 78.0]
            preset: "water"
            color: {stage["lake_color"]}
            u0: [0.45, 0.88, 0.95, 1.0]
            transparent: true
        }}
        computeParticles3d spirit_qi {{
            count: 1400
            mode: "points"
            position: (0.0, 5.2, -4.0)
            spread: 22.0
            particle_size: 0.038
            speed: 1.15
            curl_strength: 1.8
            color_a: {stage["qi_a"]}
            color_b: {stage["qi_b"]}
            alpha: 0.36
            blending: "additive"
            playing: true
            seed: 31
        }}
        postfxAdvanced3d realm_fx {{
            ssao_enabled: true
            ssao_radius: 0.65
            ssao_intensity: 0.90
            dof_enabled: false
            dof_focus_distance: 24.0
        }}

        model3d pagoda_north {{
            model: pagoda_model
            position: (0.0, 1.6, -38.0)
        }}
        model3d pagoda_west {{
            model: pagoda_model
            position: (-38.0, 1.6, -8.0)
        }}
        model3d pagoda_east {{
            model: pagoda_model
            position: (38.0, 1.6, -8.0)
        }}

        model3d hero {{
            model: hero_model
            position: ({sx:.2f}, {sy:.2f}, {sz:.2f})
        }}
        model3d flying_sword {{
            model: sword_model
            position: ({sx + 0.85:.2f}, {sy + 1.35:.2f}, {sz + 0.25:.2f})
        }}
{actors_block}

        primitive3d slash_arc {{
            kind: "box"
            position: (0.0, -40.0, 0.0)
            width: 3.4
            height: 0.14
            depth: 0.85
            color: (0.28, 0.98, 0.86)
            emissive: (0.35, 1.65, 1.40)
            opacity: 0.86
            transparent: true
        }}
        primitive3d qi_wave {{
            kind: "box"
            position: (0.0, -40.0, 0.0)
            width: 2.8
            height: 0.18
            depth: 0.90
            color: (0.45, 1.00, 0.92)
            emissive: (0.55, 1.85, 1.55)
            opacity: 0.90
            transparent: true
        }}
        primitive3d boss_ring {{
            kind: "cylinder"
            position: (0.0, -40.0, 0.0)
            radius: 1.0
            height: 0.12
            color: (1.0, 0.16, 0.12)
            emissive: (2.2, 0.25, 0.15)
            opacity: 0.42
            transparent: true
        }}
        primitive3d lotus_1 {{
            kind: "sphere"
            position: ({l1x:.2f}, {l1y:.2f}, {l1z:.2f})
            radius: 0.55
            color: (0.98, 0.84, 0.30)
            emissive: (1.45, 1.15, 0.30)
            opacity: 0.92
            transparent: true
        }}
        primitive3d lotus_2 {{
            kind: "sphere"
            position: ({l2x:.2f}, {l2y:.2f}, {l2z:.2f})
            radius: 0.55
            color: (0.30, 0.96, 0.76)
            emissive: (0.35, 1.45, 1.05)
            opacity: 0.92
            transparent: true
        }}
    }}
}}
"""


def action_entry(stage: dict) -> dict:
    sandbox = stage.get("sandbox_mode", False)
    return {
        "hero_node": "hero",
        "sword_node": "flying_sword",
        "slash_arc_node": "slash_arc",
        "qi_wave_node": "qi_wave",
        "boss_node": "realm_boss",
        "telegraph_node": "boss_ring",
        "minion_nodes": [] if sandbox else ["wisp_1", "wisp_2", "wisp_3"],
        "lotus_nodes": ["lotus_1", "lotus_2"],
        "boss_name": stage["boss_name"],
        "boss_max_hp": stage["boss_max_hp"],
        "minion_hp": stage["minion_hp"],
        "spawn_position": stage["spawn_position"],
        "boss_spawn": stage["boss_spawn"],
        "arena_radius": stage["arena_radius"],
        "water_level": stage["water_level"],
        "lotus_positions": stage["lotus_positions"],
        "sandbox_mode": sandbox,
        "neutral_nodes": stage.get("neutral_nodes", []),
        "neutral_positions": stage.get("neutral_positions", []),
        "target_nodes": stage.get("target_nodes", []),
        "target_positions": stage.get("target_positions", []),
    }


def emit_assets(use_blender: bool = True, blender_path: str | None = None) -> dict[str, str]:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    hashes: dict[str, str] = {}

    sfx_specs = {
        "sword-slash.wav": (0.24, sword_slash),
        "qi-wave.wav": (0.42, qi_wave_sfx),
        "spirit-dash.wav": (0.26, spirit_dash),
        "hit-clang.wav": (0.18, hit_clang),
        "boss-roar.wav": (0.72, boss_roar),
        "lotus-chime.wav": (0.45, lotus_chime),
        "damage-hit.wav": (0.24, damage_hit),
        "victory-chime.wav": (0.85, victory_chime),
    }
    for fname, (dur, fn) in sfx_specs.items():
        path = ASSETS_DIR / fname
        write_audio(path, dur, fn)
        hashes[fname] = sha256_file(path)

    glb_names = (
        "sword-immortal.glb",
        "flying-sword.glb",
        "spirit-wisp.glb",
        "realm-boss.glb",
        "jade-pagoda.glb",
        "spirit-deer.glb",
        "practice-target.glb",
        "sky-target.glb",
    )
    blender_exe = find_blender_exe(blender_path) if use_blender else None
    used_blender = False
    if blender_exe is not None and BLENDER_SCRIPT.is_file():
        cmd = [
            str(blender_exe),
            "--background",
            "--python-exit-code",
            "1",
            "--python",
            str(BLENDER_SCRIPT),
            "--",
            "--out-dir",
            str(ASSETS_DIR),
        ]
        subprocess.run(cmd, check=True)
        for fname in glb_names:
            hashes[fname] = sha256_file(ASSETS_DIR / fname)
        used_blender = True
    else:
        glb_specs = {
            "sword-immortal.glb": build_sword_immortal_glb(),
            "flying-sword.glb": build_flying_sword_glb(),
            "spirit-wisp.glb": build_spirit_wisp_glb(),
            "realm-boss.glb": build_realm_boss_glb(),
            "jade-pagoda.glb": build_jade_pagoda_glb(),
            "spirit-deer.glb": build_spirit_deer_glb(),
            "practice-target.glb": build_practice_target_glb(),
            "sky-target.glb": build_sky_target_glb(),
        }
        for fname, blob in glb_specs.items():
            path = ASSETS_DIR / fname
            path.write_bytes(blob)
            hashes[fname] = sha256_file(path)

    mesh_src = (
        "`tools/blender_xianxia_assets.py` (Blender 5.3)"
        if used_blender
        else "`tools/xianxia_realm_builder.py`"
    )
    license_md = [
        "# CC0 Procedural Assets for Xianxia Cloud Realm (Milestone F3)\n",
        f"\nAll `.glb` meshes ({mesh_src}) and `.wav` sound effects (`tools/xianxia_realm_builder.py`) in this directory were procedurally",
        " synthesized and are dedicated to the public domain (CC0 1.0).\n\n",
        "| Asset | SHA-256 |\n|---|---|\n",
    ]
    for fname, digest in sorted(hashes.items()):
        license_md.append(f"| `{fname}` | `{digest}` |\n")
    (ASSETS_DIR / "LICENSE.md").write_text("".join(license_md), encoding="utf-8")
    return hashes


def emit_scenes_and_manifest() -> None:
    STAGES_DIR.mkdir(parents=True, exist_ok=True)
    for stage in STAGES:
        sdir = STAGES_DIR / stage["dir"]
        sdir.mkdir(parents=True, exist_ok=True)
        (sdir / "resources.at").write_text(render_resources_at(), encoding="utf-8")
        (sdir / "main.at").write_text(render_stage_main_at(stage), encoding="utf-8")

    manifest = {
        "project": f"stages/{STAGES[0]['dir']}",
        "profile": "wave3",
        "backend": "av",
        "size": "1280x720",
        "title": "Xianxia Cloud Realm — Celestial Sword Action",
        "game": "none",
        "hud": "action",
        "audio": {
            "primary": "assets/sword-slash.wav",
            "secondary": "assets/qi-wave.wav",
            "slash": "assets/sword-slash.wav",
            "qi_wave": "assets/qi-wave.wav",
            "dash": "assets/spirit-dash.wav",
            "hit": "assets/hit-clang.wav",
            "crit": "assets/hit-clang.wav",
            "boss_warn": "assets/boss-roar.wav",
            "pickup": "assets/lotus-chime.wav",
            "damage": "assets/damage-hit.wav",
            "victory": "assets/victory-chime.wav",
        },
        "action": action_entry(STAGES[0]),
        "stages": [
            {
                "id": stage["id"],
                "name": stage["name"],
                "difficulty": stage["difficulty"],
                "project": f"stages/{stage['dir']}",
                "action": action_entry(stage),
            }
            for stage in STAGES
        ],
    }
    (GAME_DIR / "game.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true")
    parser.add_argument("--no-blender", action="store_true")
    parser.add_argument("--blender", type=str, default=None)
    args = parser.parse_args()
    hashes = emit_assets(use_blender=not args.no_blender, blender_path=args.blender)
    if args.emit_scene:
        emit_scenes_and_manifest()
    print(f"Generated {len(hashes)} procedural assets in {ASSETS_DIR}")
    if args.emit_scene:
        print(f"Emitted {len(STAGES)} Wave 3 stages and {GAME_DIR / 'game.json'}")


if __name__ == "__main__":
    main()
