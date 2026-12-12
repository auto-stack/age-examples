#!/usr/bin/env python3
"""Procedural PBR arena/mech/weapon builder and CC0 SFX generator for Signal Bastion (F2)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import wave
import zlib
from pathlib import Path

from fps_cs_assets import (
    build_ct_police_glb,
    build_dust2_b_tunnels_glb,
    build_dust2_citadel_glb,
    build_dust2_long_a_glb,
    build_he_grenade_glb,
    build_range_target_glb,
    build_shooting_range_glb,
    build_terrorist_glb,
    build_weapon_awp_glb,
    build_weapon_deagle_glb,
    build_weapon_knife_glb,
    build_weapon_rifle_glb,
    grenade_boom,
    knife_slash,
    weapon_drop,
)

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "arena_fps_bot"
ASSETS_DIR = GAME_DIR / "assets"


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


def ion_pulse(t: float, index: int) -> float:
    noise = (((index * 79 ^ index * index * 137) % 257) - 128) / 128.0
    return (1.0 - math.exp(-t * 850.0)) * math.exp(-t * 23.0) * (
        0.46 * math.sin(math.tau * (210.0 * t - 470.0 * t * t))
        + 0.25 * math.sin(math.tau * (590.0 * t - 870.0 * t * t))
        + 0.22 * noise * math.exp(-t * 33.0)
    )


def plasma_pulse(t: float, _index: int) -> float:
    return (1.0 - math.exp(-t * 110.0)) * math.exp(-t * 13.0) * (
        0.39 * math.sin(math.tau * (350.0 * t + 335.0 * t * t))
        + 0.31 * math.sin(math.tau * (830.0 * t - 510.0 * t * t))
    )


def hit_tick(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 1100.0)) * math.exp(-t * 48.0)
    return env * (
        0.55 * math.sin(math.tau * 1350.0 * t)
        + 0.35 * math.sin(math.tau * 2040.0 * t)
    )


def crit_chime(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 750.0)) * math.exp(-t * 16.0)
    return env * (
        0.45 * math.sin(math.tau * 1046.5 * t)
        + 0.42 * math.sin(math.tau * 1568.0 * t)
        + 0.22 * math.sin(math.tau * 2093.0 * t)
    )


def reload_click(t: float, index: int) -> float:
    burst1 = math.exp(-((t - 0.025) ** 2) / 0.00018) * math.sin(math.tau * 520.0 * t)
    burst2 = math.exp(-((t - 0.145) ** 2) / 0.00022) * math.sin(math.tau * 840.0 * t)
    noise = (((index * 113 ^ index * 37) % 251) - 125) / 125.0
    clack = math.exp(-((t - 0.145) ** 2) / 0.00012) * noise * 0.35
    return 0.65 * burst1 + 0.72 * burst2 + clack


def damage_thud(t: float, index: int) -> float:
    noise = (((index * 61 ^ index * index * 19) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 300.0)) * math.exp(-t * 19.0)
    return env * (0.68 * math.sin(math.tau * (98.0 * t - 120.0 * t * t)) + 0.28 * noise)


def pickup_chime(t: float, _index: int) -> float:
    step = 0.0 if t < 0.09 else (1.0 if t < 0.18 else 2.0)
    freq = 587.33 if step == 0.0 else (783.99 if step == 1.0 else 1174.66)
    local_t = t - step * 0.09
    env = (1.0 - math.exp(-local_t * 320.0)) * math.exp(-t * 8.5)
    return env * 0.56 * math.sin(math.tau * freq * t)


def enemy_shot(t: float, _index: int) -> float:
    env = (1.0 - math.exp(-t * 500.0)) * math.exp(-t * 20.0)
    return env * (
        0.48 * math.sin(math.tau * (440.0 * t - 650.0 * t * t))
        + 0.26 * math.sin(math.tau * (680.0 * t - 900.0 * t * t))
    )


def victory_fanfare(t: float, _index: int) -> float:
    if t < 0.14:
        freq = 523.25
        local_t = t
    elif t < 0.28:
        freq = 659.25
        local_t = t - 0.14
    elif t < 0.44:
        freq = 783.99
        local_t = t - 0.28
    else:
        freq = 1046.50
        local_t = t - 0.44
    env = (1.0 - math.exp(-local_t * 240.0)) * math.exp(-local_t * 4.5)
    return env * (
        0.52 * math.sin(math.tau * freq * t)
        + 0.24 * math.sin(math.tau * freq * 1.5 * t)
    )


def rgba_png(size: int, pixel) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))

    rows = b"".join(
        b"\0" + bytes(channel for x in range(size) for channel in pixel(x, y))
        for y in range(size)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


def spark_png(x: int, y: int) -> tuple[int, int, int, int]:
    u, v = (x - 31.5) / 31.5, (y - 31.5) / 31.5
    center = max(0.0, 1.0 - math.hypot(u, v)) ** 1.7
    rays = max(0.0, 1.0 - max(abs(u), abs(v))) * math.exp(-20.0 * min(abs(u), abs(v)))
    return 255, 241, 193, round(255 * min(1.0, 0.8 * center + 0.52 * rays))


class Glb:
    def __init__(self) -> None:
        self.binary = bytearray()
        self.views: list[dict] = []
        self.accessors: list[dict] = []

    def rows(self, rows, word: str, kind: str, component: int, bounds: bool = False) -> int:
        self.binary.extend(bytes((-len(self.binary)) % 4))
        offset = len(self.binary)
        data = b"".join(struct.pack("<" + word * len(row), *row) for row in rows)
        self.binary.extend(data)
        self.views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data)})
        entry: dict = {
            "bufferView": len(self.views) - 1,
            "componentType": component,
            "count": len(rows),
            "type": kind,
        }
        if bounds:
            values = list(zip(*rows))
            entry["min"] = [min(col) for col in values]
            entry["max"] = [max(col) for col in values]
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def dump(self, scene: dict) -> bytes:
        self.binary.extend(bytes((-len(self.binary)) % 4))
        scene.update({
            "asset": {"version": "2.0", "generator": "AGE F2 Signal Bastion Procedural Builder"},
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
    """Add beveled armor plate (core box + chamfered top/side bevel caps) for richer PBR silhouette."""
    sx, sy, sz = size
    bx = max(sx * (1.0 - bevel), sx - 0.09)
    by = max(sy * (1.0 - bevel), sy - 0.09)
    bz = max(sz * (1.0 - bevel), sz - 0.09)
    yield from box_tris(center, (bx, sy, bz))
    yield from box_tris(center, (sx, by, bz))
    yield from box_tris(center, (bx, by, sz))


def build_sentinel_glb(*, heavy: bool = False) -> bytes:
    """Build articulated tactical combat sentinel with 8-joint rig and Idle/Patrol/Stagger clips."""
    glb = Glb()
    s = 1.24 if heavy else 1.0
    joints = (
        ("Core", None, (0.0, 0.99 * s, 0.0)),
        ("Optic", 0, (0.0, 0.57 * s, 0.0)),
        ("Left arm", 0, (-0.47 * s, 0.32 * s, 0.0)),
        ("Left tool", 2, (0.0, -0.34 * s, 0.0)),
        ("Right arm", 0, (0.47 * s, 0.32 * s, 0.0)),
        ("Right tool", 4, (0.0, -0.34 * s, 0.0)),
        ("Left leg", 0, (-0.22 * s, -0.23 * s, 0.0)),
        ("Right leg", 0, (0.22 * s, -0.23 * s, 0.0)),
    )
    nodes, world = [], []
    for index, (name, parent, offset) in enumerate(joints):
        nodes.append({"name": name, "translation": offset})
        world.append(offset if parent is None else tuple(a + b for a, b in zip(world[parent], offset)))
        if parent is not None:
            nodes[parent].setdefault("children", []).append(index)

    # Material slots: 0=Primary Armor, 1=Accent Pauldron, 2=Optic/Reactor Glow, 3=Graphite Frame
    parts = [
        # Torso & pelvis & thruster pack
        (0, 0, (0.0, 0.16 * s, 0.0), (0.72 * s, 0.52 * s, 0.42 * s), True),
        (0, 1, (0.0, 0.13 * s, 0.22 * s), (0.48 * s, 0.28 * s, 0.10 * s), True),
        (0, 2, (0.0, 0.13 * s, 0.28 * s), (0.24 * s, 0.07 * s, 0.04 * s), False),
        (0, 3, (0.0, -0.15 * s, 0.0), (0.50 * s, 0.19 * s, 0.31 * s), False),
        (0, 3, (-0.16 * s, 0.18 * s, -0.25 * s), (0.19 * s, 0.36 * s, 0.16 * s), True),
        (0, 3, (0.16 * s, 0.18 * s, -0.25 * s), (0.19 * s, 0.36 * s, 0.16 * s), True),
        (0, 2, (-0.16 * s, 0.08 * s, -0.33 * s), (0.10 * s, 0.10 * s, 0.03 * s), False),
        (0, 2, (0.16 * s, 0.08 * s, -0.33 * s), (0.10 * s, 0.10 * s, 0.03 * s), False),
        # Head / Optic visor + twin antennae / crest
        (1, 0, (0.0, 0.09 * s, 0.0), (0.44 * s, 0.30 * s, 0.34 * s), True),
        (1, 3, (0.0, 0.08 * s, 0.18 * s), (0.36 * s, 0.13 * s, 0.06 * s), False),
        (1, 2, (0.0, 0.08 * s, 0.215 * s), (0.27 * s, 0.055 * s, 0.025 * s), False),
        (1, 1, (0.18 * s, 0.26 * s, 0.02 * s), (0.045 * s, 0.19 * s, 0.045 * s), False),
        (1, 1, (-0.18 * s, 0.23 * s, 0.02 * s), (0.040 * s, 0.13 * s, 0.040 * s), False),
        # Left Shoulder / Arm Blaster
        (2, 1, (-0.04 * s, -0.05 * s, 0.0), (0.26 * s, 0.27 * s, 0.33 * s), True),
        (3, 3, (-0.01 * s, -0.09 * s, 0.11 * s), (0.18 * s, 0.26 * s, 0.42 * s), True),
        (3, 2, (-0.01 * s, -0.09 * s, 0.33 * s), (0.11 * s, 0.11 * s, 0.04 * s), False),
        # Right Shoulder / Arm Blaster
        (4, 1, (0.04 * s, -0.05 * s, 0.0), (0.26 * s, 0.27 * s, 0.33 * s), True),
        (5, 3, (0.01 * s, -0.09 * s, 0.11 * s), (0.18 * s, 0.26 * s, 0.42 * s), True),
        (5, 2, (0.01 * s, -0.09 * s, 0.33 * s), (0.11 * s, 0.11 * s, 0.04 * s), False),
        # Legs + Knee guards + Armored boots
        (6, 0, (0.0, -0.22 * s, 0.0), (0.25 * s, 0.50 * s, 0.27 * s), True),
        (6, 1, (0.0, -0.18 * s, 0.15 * s), (0.19 * s, 0.15 * s, 0.06 * s), False),
        (6, 3, (0.0, -0.64 * s, 0.10 * s), (0.31 * s, 0.18 * s, 0.47 * s), True),
        (7, 0, (0.0, -0.22 * s, 0.0), (0.25 * s, 0.50 * s, 0.27 * s), True),
        (7, 1, (0.0, -0.18 * s, 0.15 * s), (0.19 * s, 0.15 * s, 0.06 * s), False),
        (7, 3, (0.0, -0.64 * s, 0.10 * s), (0.31 * s, 0.18 * s, 0.47 * s), True),
    ]
    if heavy:
        parts.extend([
            (2, 0, (-0.06 * s, 0.16 * s, -0.02 * s), (0.24 * s, 0.20 * s, 0.36 * s), True),
            (4, 0, (0.06 * s, 0.16 * s, -0.02 * s), (0.24 * s, 0.20 * s, 0.36 * s), True),
            (2, 2, (-0.06 * s, 0.17 * s, 0.17 * s), (0.14 * s, 0.08 * s, 0.03 * s), False),
            (4, 2, (0.06 * s, 0.17 * s, 0.17 * s), (0.14 * s, 0.08 * s, 0.03 * s), False),
        ])

    primitives = []
    for material in range(4):
        vertices = []
        for joint, slot, offset, size, bevel in parts:
            if slot != material:
                continue
            center = tuple(a + b for a, b in zip(world[joint], offset))
            gen = oct_bevel_box(center, size) if bevel else box_tris(center, size)
            vertices.extend((p, n, (joint, 0, 0, 0)) for p, n in gen)
        positions, normals, joint_ids = map(list, zip(*vertices))
        primitives.append({
            "attributes": {
                "POSITION": glb.rows(positions, "f", "VEC3", 5126, bounds=True),
                "NORMAL": glb.rows(normals, "f", "VEC3", 5126),
                "JOINTS_0": glb.rows(joint_ids, "H", "VEC4", 5123),
                "WEIGHTS_0": glb.rows([(1.0, 0.0, 0.0, 0.0)] * len(vertices), "f", "VEC4", 5126),
            },
            "indices": glb.rows([(i,) for i in range(len(vertices))], "H", "SCALAR", 5123),
            "material": material,
        })

    inverse_bind = glb.rows(
        [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1) for x, y, z in world],
        "f",
        "MAT4",
        5126,
    )
    skins = [{
        "name": "Sentinel rig",
        "inverseBindMatrices": inverse_bind,
        "skeleton": 0,
        "joints": list(range(len(joints))),
    }]
    mesh_name = "Juggernaut Sentinel" if heavy else "Harbor Sentinel"
    nodes.append({"name": mesh_name, "mesh": 0, "skin": 0})

    def clip(name: str, duration: float, tracks) -> dict:
        times = glb.rows([(t * duration / 4.0,) for t in range(5)], "f", "SCALAR", 5126, bounds=True)
        channels, samplers = [], []
        for joint, axis, angles in tracks:
            rotations = [
                tuple(math.sin(value / 2.0) if i == axis else 0.0 for i in range(3))
                + (math.cos(value / 2.0),)
                for value in angles
            ]
            out = glb.rows(rotations, "f", "VEC4", 5126)
            channels.append({"sampler": len(samplers), "target": {"node": joint, "path": "rotation"}})
            samplers.append({"input": times, "output": out, "interpolation": "LINEAR"})
        return {"name": name, "channels": channels, "samplers": samplers}

    animations = [
        clip("Idle", 2.4, [(1, 1, (0.0, 0.17, 0.0, -0.17, 0.0)), (2, 0, (0.0, -0.1, 0.0, 0.1, 0.0))]),
        clip("Patrol", 1.0, [
            (2, 0, (0.0, 0.34, 0.0, -0.34, 0.0)),
            (4, 0, (0.0, -0.34, 0.0, 0.34, 0.0)),
            (6, 0, (0.0, -0.28, 0.0, 0.28, 0.0)),
            (7, 0, (0.0, 0.28, 0.0, -0.28, 0.0)),
        ]),
        clip("Stagger", 0.48, [
            (0, 0, (0.0, -0.33, -0.17, 0.06, 0.0)),
            (1, 2, (0.0, 0.24, -0.12, 0.05, 0.0)),
        ]),
    ]

    if heavy:
        colors = [
            ("Crimson titanium", [0.56, 0.09, 0.12, 1.0], 0.58, 0.34, None),
            ("Solar gold", [0.88, 0.62, 0.12, 1.0], 0.65, 0.30, None),
            ("Plasma core", [1.0, 0.36, 0.10, 1.0], 0.05, 0.22, [2.2, 0.72, 0.16]),
            ("Obsidian frame", [0.05, 0.06, 0.09, 1.0], 0.68, 0.46, None),
        ]
    else:
        colors = [
            ("Cobalt ceramics", [0.035, 0.21, 0.40, 1.0], 0.50, 0.36, None),
            ("Amber plates", [0.84, 0.30, 0.05, 1.0], 0.44, 0.38, None),
            ("Ion light", [0.05, 0.85, 0.76, 1.0], 0.08, 0.24, [0.16, 1.85, 1.55]),
            ("Graphite frame", [0.048, 0.068, 0.10, 1.0], 0.66, 0.46, None),
        ]

    materials = []
    for name, rgba, metal, rough, _emissive in colors:
        mat: dict = {
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        }
        materials.append(mat)

    return glb.dump({
        "scene": 0,
        "scenes": [{"nodes": [0, len(joints)]}],
        "nodes": nodes,
        "skins": skins,
        "meshes": [{"name": mesh_name, "primitives": primitives}],
        "materials": materials,
        "animations": animations,
    })


def build_static_arena_glb(name: str, parts: list[tuple[int, tuple, tuple, bool]], palette) -> bytes:
    """Build multi-material modular PBR architectural backdrop GLB (overhead trusses, conduits, skyline)."""
    glb = Glb()
    buckets: dict[int, list] = {}
    for slot, center, size, bevel in parts:
        gen = oct_bevel_box(center, size, bevel=0.10) if bevel else box_tris(center, size)
        buckets.setdefault(slot, []).extend(gen)

    primitives = []
    materials = []
    for slot, mat_spec in enumerate(palette):
        mat_name, rgba, metal, rough, _emissive = mat_spec
        mat: dict = {
            "name": mat_name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        }
        materials.append(mat)
        tris = buckets.get(slot, [])
        if not tris:
            continue
        positions = [p for p, _ in tris]
        normals = [n for _, n in tris]
        primitives.append({
            "attributes": {
                "POSITION": glb.rows(positions, "f", "VEC3", 5126, bounds=True),
                "NORMAL": glb.rows(normals, "f", "VEC3", 5126),
            },
            "indices": glb.rows([(i,) for i in range(len(tris))], "H" if len(tris) < 65536 else "I", "SCALAR", 5123 if len(tris) < 65536 else 5125),
            "material": slot,
        })

    return glb.dump({
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": primitives}],
        "materials": materials,
    })


def build_bastion_arena_glb() -> bytes:
    # Slot 0: brushed gunmetal steel, 1: sand concrete trim, 2: cyan energy strip, 3: distant skyline
    palette = [
        ("Bastion Steel", [0.16, 0.20, 0.25, 1.0], 0.62, 0.42, None),
        ("Bastion Trim", [0.46, 0.43, 0.37, 1.0], 0.14, 0.72, None),
        ("Ion Conduit", [0.08, 0.88, 0.96, 1.0], 0.10, 0.25, [0.16, 1.45, 1.65]),
        ("Skyline Silo", [0.09, 0.12, 0.17, 1.0], 0.35, 0.78, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    # Overhead steel arch trusses spanning across x=[-12.2, 12.2] well above sightlines (y >= 5.9)
    for z in (-10.5, -4.5, 1.5, 7.5):
        parts.append((0, (-11.6, 4.9, z), (0.75, 3.6, 0.75), True))
        parts.append((0, (11.6, 4.9, z), (0.75, 3.6, 0.75), True))
        parts.append((0, (0.0, 6.75, z), (23.8, 0.55, 0.68), True))
        parts.append((2, (0.0, 6.42, z), (16.0, 0.11, 0.16), False))
    # Side floor conduit trims (kept outside main walkways & clear of Wave 2 spawns)
    for x in (-10.6, 10.6):
        parts.append((2, (x, 0.06, -1.5), (0.14, 0.06, 22.0), False))
        parts.append((1, (x, 0.12, 11.4), (1.1, 0.24, 1.2), True))
    # South rear perimeter rail behind spawn (player at z=8.4 faces -Z; behind at z=12.9)
    parts.append((0, (0.0, 1.25, 13.0), (24.0, 2.5, 0.75), True))
    parts.append((2, (0.0, 2.20, 12.6), (18.0, 0.10, 0.12), False))
    # Distant outer bastion skyline towers beyond walls (gives depth without blocking sightlines)
    for x, z, h, w in (
        (-28.0, -34.0, 24.0, 7.0), (-14.0, -40.0, 32.0, 8.5), (15.0, -42.0, 29.0, 8.0),
        (30.0, -33.0, 21.0, 6.5), (-32.0, -8.0, 18.0, 6.0), (32.0, -10.0, 19.0, 6.2),
    ):
        parts.append((3, (x, h * 0.5 - 4.0, z), (w, h, w), True))
        parts.append((2, (x, h - 5.2, z), (w * 0.72, 0.35, w * 0.72), False))
    return build_static_arena_glb("Bastion Arena", parts, palette)


def build_foundry_arena_glb() -> bytes:
    palette = [
        ("Foundry Iron", [0.15, 0.16, 0.19, 1.0], 0.72, 0.44, None),
        ("Rust Plating", [0.42, 0.24, 0.16, 1.0], 0.38, 0.62, None),
        ("Molten Ember", [1.0, 0.42, 0.08, 1.0], 0.06, 0.22, [2.1, 0.78, 0.12]),
        ("Refinery Silhouette", [0.10, 0.09, 0.11, 1.0], 0.40, 0.75, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    for z in (-11.0, -3.5, 4.0, 10.5):
        parts.append((0, (-12.5, 5.2, z), (0.85, 4.2, 0.85), True))
        parts.append((0, (12.5, 5.2, z), (0.85, 4.2, 0.85), True))
        parts.append((0, (0.0, 7.3, z), (25.6, 0.65, 0.80), True))
        parts.append((2, (0.0, 6.9, z), (18.0, 0.14, 0.20), False))
    # Molten side channels + glowing vents outside arena walls
    for x in (-15.5, 15.5):
        parts.append((2, (x, -0.35, -1.0), (2.4, 0.18, 26.0), False))
        parts.append((1, (x, 0.25, -1.0), (0.5, 0.7, 26.0), True))
    # Distant smokestacks & gantries
    for x, z, h in ((-26.0, -38.0, 30.0), (-9.0, -44.0, 36.0), (11.0, -44.0, 34.0), (27.0, -36.0, 28.0)):
        parts.append((3, (x, h * 0.5 - 4.0, z), (6.5, h, 6.5), True))
        parts.append((2, (x, h - 4.6, z), (5.2, 0.55, 5.2), False))
    return build_static_arena_glb("Foundry Arena", parts, palette)


def build_citadel_arena_glb() -> bytes:
    palette = [
        ("Orbital Alloy", [0.22, 0.26, 0.34, 1.0], 0.74, 0.32, None),
        ("Titanium Rib", [0.64, 0.69, 0.78, 1.0], 0.58, 0.36, None),
        ("Citadel Beacon", [0.28, 0.78, 1.0, 1.0], 0.08, 0.20, [0.42, 1.55, 2.2]),
        ("Orbital Ring", [0.12, 0.16, 0.24, 1.0], 0.52, 0.65, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    for z in (-12.5, -5.0, 2.5, 10.0):
        parts.append((0, (-13.2, 5.6, z), (0.85, 5.4, 0.85), True))
        parts.append((0, (13.2, 5.6, z), (0.85, 5.4, 0.85), True))
        parts.append((1, (0.0, 8.2, z), (27.2, 0.55, 0.70), True))
        parts.append((2, (0.0, 7.82, z), (20.0, 0.14, 0.18), False))
    # Orbital station horizon ring pylons
    for x, z, h in ((-30.0, -42.0, 34.0), (-12.0, -48.0, 42.0), (12.0, -48.0, 42.0), (30.0, -42.0, 34.0)):
        parts.append((3, (x, h * 0.5 - 6.0, z), (7.5, h, 7.5), True))
        parts.append((2, (x, h - 6.8, z), (5.8, 0.48, 5.8), False))
    parts.append((3, (0.0, 18.0, -56.0), (96.0, 2.4, 4.0), True))
    parts.append((2, (0.0, 16.6, -55.2), (88.0, 0.45, 0.8), False))
    return build_static_arena_glb("Citadel Arena", parts, palette)


def common_weapon_viewspace_block() -> str:
    return """        // Camera-space dual-mode ion carbine / railgun (2D HUD renders crosshair & bars cleanly).
        primitive3d weapon_receiver {
            kind: "box"
            position: (0.227, -0.175 - .recoil * 0.011, -0.49 + .recoil * 0.056)
            width: 0.07200
            height: 0.07800
            depth: 0.34000
            color: (0.14000, 0.18000, 0.24000)
            metallic: 0.72
            roughness: 0.34
            view_space: true
        }
        primitive3d weapon_shroud {
            kind: "box"
            position: (0.227, -0.155 - .recoil * 0.010, -0.68 + .recoil * 0.056)
            width: 0.05800
            height: 0.05800
            depth: 0.22 + (.weapon_mode as float) * 0.10
            color: (0.19 + (.weapon_mode as float) * 0.05, 0.24 + (.weapon_mode as float) * 0.04, 0.30 + (.weapon_mode as float) * 0.08)
            metallic: 0.78
            roughness: 0.30
            view_space: true
        }
        primitive3d weapon_rail {
            kind: "box"
            position: (0.227, -0.125 - .recoil * 0.010, -0.54 + .recoil * 0.056)
            width: 0.02400
            height: 0.01500
            depth: 0.36000
            color: (0.08000, 0.10000, 0.13000)
            metallic: 0.82
            roughness: 0.28
            view_space: true
        }
        primitive3d weapon_charge_strip {
            kind: "box"
            position: (0.200, -0.149 - .recoil * 0.010, -0.56 + .recoil * 0.056)
            width: 0.00800
            height: 0.01300
            depth: 0.26000
            color: (0.14 + (.weapon_mode as float) * 0.81, 0.88 - (.weapon_mode as float) * 0.16, 0.96 - (.weapon_mode as float) * 0.78)
            roughness: 0.25
            view_space: true
            emissive: (0.18 + (.weapon_mode as float) * 1.17, 1.15 - (.weapon_mode as float) * 0.30, 1.35 - (.weapon_mode as float) * 1.13)
        }
        primitive3d weapon_grip {
            kind: "box"
            position: (0.227, -0.225 - .recoil * 0.011, -0.37 + .recoil * 0.056)
            width: 0.04600
            height: 0.08800
            depth: 0.05800
            color: (0.11000, 0.13000, 0.16000)
            roughness: 0.65
            view_space: true
        }
        primitive3d weapon_muzzle {
            kind: "sphere"
            position: (0.227, -0.153 - .recoil * 0.010, -0.86 + .recoil * 0.056)
            radius: 0.026 + .recoil * 0.022
            segments: 12
            color: (0.34 + (.weapon_mode as float) * 0.66, 0.96 - (.weapon_mode as float) * 0.18, 1.00 - (.weapon_mode as float) * 0.72)
            opacity: .recoil * 0.86
            emissive: (0.45 + (.weapon_mode as float) * 1.35, 1.35 - (.weapon_mode as float) * 0.25, 1.65 - (.weapon_mode as float) * 1.33)
            transparent: true
            blending: "additive"
            view_space: true
        }"""


def emit_stage1_main_at() -> str:
    """Signal Bastion Stage 1 preserving every Wave 2 control parity witness."""
    ribs = []
    for i, x in enumerate((-7.30, -6.75, -6.20, 6.20, 6.75, 7.30)):
        ribs.append(
            f"""        primitive3d slat_{i} {{
            kind: "box"
            position: ({x:.5f}, 3.17000, -12.52000)
            width: 0.20000
            height: 0.94000
            depth: 0.09000
            color: (0.23000, 0.37000, 0.41000)
            roughness: 0.72
        }}"""
        )
    for i, z in enumerate((6.80, 4.00, 1.20, -1.60, -4.40, -7.20)):
        ribs.append(
            f"""        primitive3d floor_stripe_{i} {{
            kind: "box"
            position: (-2.45000, 0.01900, {z:.5f})
            width: 0.08000
            height: 0.02800
            depth: 1.40000
            color: (0.79000, 0.66000, 0.41000)
            roughness: 0.72
        }}"""
        )

    return f"""use std.age_math3d.Vec3
use resources: sentinel, bastion_arena

node SignalBastion {{
    msg {{
        RaycastDown(bool, str, int, Vec3, Vec3, float)
        TriggerEnter(str, int, str, int)
        ProjectileLaunch
        KillBot1
        KillBot2
        KillBot3
        RespawnWave
        WeaponPulse
        WeaponRail
        BotFire
        Restart
    }}
    model {{
        var clock int = 0
        var auto_kill_hits int = 3
        var shots int = 0
        var hits int = 0
        var faults int = 0
        var charge int = 6
        var lockout int = 0
        var completed bool = false
        var bolt_hit bool = false
        var bot1_dead bool = false
        var bot2_dead bool = false
        var bot3_dead bool = false
        var weapon_mode int = 0
        var pad_pulse float = 0.0
        var hit_x float = 0.0
        var hit_y float = 0.0
        var hit_z float = 0.0
        var impact float = 0.0
        var recoil float = 0.0
        var muzzle float = 0.0
        var bolt_glow float = 0.0
        var bot_x float = 0.0
        var bot_y float = 0.0
        var bot2_x float = -6.8
        var bot2_z float = -5.8
        var bot3_x float = 6.8
        var bot3_z float = -5.8
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            if .lockout > 0 {{ .lockout = .lockout - 1 }}
            if .charge == 0 && .lockout == 0 {{ .charge = 6 }}
            .impact = math3d.damp(.impact, 0.0, 8.0, 0.016666667)
            .recoil = math3d.damp(.recoil, 0.0, 12.0, 0.016666667)
            .muzzle = math3d.damp(.muzzle, 0.0, 22.0, 0.016666667)
            .pad_pulse = math3d.damp(.pad_pulse, 0.12, 5.0, 0.016666667)
            .bolt_glow = math3d.damp(.bolt_glow, 0.0, 2.4, 0.016666667)
            if !.completed && !.bot1_dead {{
                let amp = if .auto_kill_hits <= 3 {{ 1.25 }} else {{ 3.2 }}
                .bot_x = math3d.sin((.clock as float) * 0.021) * amp
            }}
            if !.bot2_dead {{
                let ph2 = (.clock as float) * 0.024 + 1.1
                .bot2_x = -6.6 + math3d.sin(ph2) * 2.1
                .bot2_z = -5.6 + math3d.cos(ph2 * 0.7) * 2.4
            }}
            if !.bot3_dead {{
                let ph3 = (.clock as float) * 0.024 + 2.5
                .bot3_x = 6.6 + math3d.sin(ph3) * 2.1
                .bot3_z = -5.6 + math3d.cos(ph3 * 0.7) * 2.4
            }}
        }}
        .ProjectileLaunch -> {{
            .bolt_glow = 1.0
            .bolt_hit = false
            .recoil = 0.80
        }}
        .WeaponPulse -> {{
            .weapon_mode = 0
        }}
        .WeaponRail -> {{
            .weapon_mode = 1
        }}
        .BotFire -> {{
            .faults = .faults
        }}
        .KillBot1 -> {{
            .bot1_dead = true
            .completed = true
            .bot_y = -6.0
        }}
        .KillBot2 -> {{
            .bot2_dead = true
        }}
        .KillBot3 -> {{
            .bot3_dead = true
        }}
        .RespawnWave -> {{
            .auto_kill_hits = 99
            .completed = false
            .bot_y = 0.0
            .bot_x = 0.0
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
            .hits = 0
            .bolt_hit = false
        }}
        .Restart -> {{
            .clock = 0
            .auto_kill_hits = 3
            .shots = 0
            .hits = 0
            .faults = 0
            .charge = 6
            .lockout = 0
            .completed = false
            .bolt_hit = false
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
            .weapon_mode = 0
            .pad_pulse = 0.0
            .impact = 0.0
            .recoil = 0.0
            .muzzle = 0.0
            .bolt_glow = 0.0
            .bot_x = 0.0
            .bot_y = 0.0
            .bot2_x = -6.8
            .bot2_z = -5.8
            .bot3_x = 6.8
            .bot3_z = -5.8
        }}
        .RaycastDown(hit bool, id str, index int, point Vec3, normal Vec3, range float) -> {{
            if .auto_kill_hits <= 3 {{
                if !.completed && .charge > 0 && .lockout == 0 {{
                    .shots = .shots + 1
                    .charge = .charge - 1
                    .lockout = 12
                    .recoil = 1.0
                    .muzzle = 1.0
                    if .charge == 0 {{ .lockout = 55 }}
                    if hit && range < 35.0 {{
                        .hit_x = point.x
                        .hit_y = point.y
                        .hit_z = point.z
                        .impact = 1.0
                        if id == "target_proxy" {{
                            .hits = .hits + 1
                            .completed = .hits >= .auto_kill_hits
                            if .completed {{
                                .bot_y = -6.0
                                .bot1_dead = true
                            }}
                        }} else {{
                            .faults = .faults + 1
                        }}
                    }}
                }}
            }} else {{
                .shots = .shots + 1
                .recoil = 1.0
                .muzzle = 1.0
                if hit && range < 48.0 {{
                    .hit_x = point.x
                    .hit_y = point.y
                    .hit_z = point.z
                    .impact = 1.0
                }}
            }}
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            if sensor == "launch_zone" && body == "player" {{
                .pad_pulse = 2.7
            }}
            if sensor == "plasma_bolt" && body == "sentinel_target" && !.completed && !.bolt_hit && .auto_kill_hits <= 3 {{
                .bolt_hit = true
                .hits = .hits + 1
                .completed = .hits >= .auto_kill_hits
                if .completed {{
                    .bot_y = -6.0
                    .bot1_dead = true
                }}
            }}
        }}
    }}
    view-3d {{
        sky3d daylight {{
            sun_direction: (0.48, 0.78, 0.34)
            turbidity: 2.3
            rayleigh: 1.5
            mie_coefficient: 0.005
            mie_directional_g: 0.76
            exposure: 1.08
        }}
        camera3d lens {{
            fov: 71.0 + .recoil * 1.1
        }}
        cameraController3d pilot {{
            mode: "first_person"
            target_node: "player_proxy"
            target: (0.0, 0.56, 0.0)
            pointer_lock: true
            look_sensitivity: 0.0029
            damping: 0.0
        }}
        hemisphereLight fill {{
            sky_color: (0.53, 0.73, 0.91)
            ground_color: (0.37, 0.28, 0.19)
            energy: 0.94
        }}
        directionalLight sun {{
            direction: (-0.42, -0.78, -0.45)
            color: (1.0, 0.94, 0.85)
            energy: 2.55
        }}
        envLight sky {{
            kind: "sky"
            intensity: 0.92
            sky_color: (0.36, 0.62, 0.92)
            horizon_color: (0.81, 0.78, 0.71)
            ground_color: (0.28, 0.25, 0.21)
        }}
        postfx3d bastion_grade {{
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.24
            bloom_threshold: 0.90
            bloom_radius: 0.42
        }}
        physicsWorld3d training {{ max_substeps: 8 }}

        model3d bastion_arch {{
            model: bastion_arena
            position: (0.0, 0.0, 0.0)
        }}

        primitive3d terrace {{
            kind: "box"
            position: (0.0, -0.28, -0.5)
            width: 25.0
            height: 0.56
            depth: 31.0
            color: (0.48, 0.45, 0.40)
            roughness: 0.84
            pickable: true
        }}
        rigidBody3d ground_body {{
            target_node: "terrace"
            body_type: "fixed"
        }}
        collider3d ground {{
            body: "ground_body"
            shape: "box"
            half_extents: (12.5, 0.28, 15.5)
        }}

        primitive3d north_wall {{
            kind: "box"
            position: (0.0, 2.8, -13.3)
            width: 25.0
            height: 5.6
            depth: 1.5
            color: (0.76, 0.62, 0.44)
            pickable: true
        }}
        rigidBody3d north_body {{
            target_node: "north_wall"
            body_type: "fixed"
        }}
        collider3d north_shape {{
            body: "north_body"
            shape: "box"
            half_extents: (12.5, 2.8, 0.75)
        }}

        primitive3d south_wall {{
            kind: "box"
            position: (0.0, 2.0, 14.3)
            width: 25.0
            height: 4.0
            depth: 1.2
            color: (0.38, 0.36, 0.34)
            roughness: 0.78
        }}
        rigidBody3d south_body {{
            target_node: "south_wall"
            body_type: "fixed"
        }}
        collider3d south_shape {{
            body: "south_body"
            shape: "box"
            half_extents: (12.5, 2.0, 0.60)
        }}

        primitive3d west_bulkhead {{
            kind: "box"
            position: (-11.80, 1.75, -1.50)
            width: 1.25
            height: 3.50
            depth: 24.70
            color: (0.65, 0.54, 0.43)
            roughness: 0.72
            pickable: true
        }}
        rigidBody3d west_edge {{
            target_node: "west_bulkhead"
            body_type: "fixed"
        }}
        collider3d west_shape {{
            body: "west_edge"
            shape: "box"
            half_extents: (0.625, 1.75, 12.35)
        }}

        primitive3d east_bulkhead {{
            kind: "box"
            position: (11.80, 1.75, -1.50)
            width: 1.25
            height: 3.50
            depth: 24.70
            color: (0.65, 0.54, 0.43)
            roughness: 0.72
            pickable: true
        }}
        rigidBody3d east_edge {{
            target_node: "east_bulkhead"
            body_type: "fixed"
        }}
        collider3d east_shape {{
            body: "east_edge"
            shape: "box"
            half_extents: (0.625, 1.75, 12.35)
        }}

        // Tactical flanking cover (kept off the center Wave 2 lane)
        primitive3d freight {{
            kind: "box"
            position: (-4.25, 0.85, 2.1)
            width: 2.30
            height: 1.70
            depth: 1.85
            color: (0.28, 0.39, 0.47)
            roughness: 0.55
            pickable: true
        }}
        rigidBody3d freight_body {{
            target_node: "freight"
            body_type: "fixed"
        }}
        collider3d freight_shape {{
            body: "freight_body"
            shape: "box"
            half_extents: (1.15, 0.85, 0.925)
        }}

        primitive3d east_cover {{
            kind: "box"
            position: (4.45, 0.85, -3.9)
            width: 2.30
            height: 1.70
            depth: 1.65
            color: (0.31, 0.40, 0.46)
            roughness: 0.55
            pickable: true
        }}
        rigidBody3d east_cover_body {{
            target_node: "east_cover"
            body_type: "fixed"
        }}
        collider3d east_cover_shape {{
            body: "east_cover_body"
            shape: "box"
            half_extents: (1.15, 0.85, 0.825)
        }}

        // Overlook high-ground platform + ramp on west flank
        primitive3d overlook {{
            kind: "box"
            position: (0.0, 2.15, -9.85)
            width: 8.40
            height: 0.45
            depth: 4.20
            color: (0.36, 0.42, 0.48)
            roughness: 0.60
            pickable: true
        }}
        rigidBody3d overlook_body {{
            target_node: "overlook"
            body_type: "fixed"
        }}
        collider3d overlook_shape {{
            body: "overlook_body"
            shape: "box"
            half_extents: (4.20, 0.225, 2.10)
        }}

        // Jump Pad (Wave 2 witness FPS_PAD exact)
        primitive3d launch_pad {{
            kind: "box"
            position: (4.65, 0.07, 4.4)
            width: 2.2
            height: 0.14
            depth: 2.2
            color: (0.12, 0.42, 0.64)
            emissive: (0.18 + .pad_pulse * 0.2, 0.84 + .pad_pulse * 0.3, 1.0)
        }}
        rigidBody3d launch_zone {{
            target_node: "launch_pad"
            body_type: "fixed"
            trigger_velocity: (0.0, 11.2, -3.8)
        }}
        collider3d launch_sensor {{
            body: "launch_zone"
            shape: "box"
            half_extents: (1.04, 0.58, 1.04)
            is_sensor: true
        }}

        // Pickup beacons matching medkit_pos [-7.5, 0.9, 6.2] and shield_pos [7.5, 0.9, 6.2]
        primitive3d medkit_pad {{
            kind: "box"
            position: (-7.5, 0.14, 6.2)
            width: 1.15
            height: 0.12
            depth: 1.15
            color: (0.14, 0.88, 0.44)
            emissive: (0.18, 1.15, 0.52)
        }}
        primitive3d medkit_core {{
            kind: "box"
            position: (-7.5, 0.68, 6.2)
            rotation: (0.0, (.clock as float) * 0.04, 0.0)
            width: 0.46
            height: 0.46
            depth: 0.46
            color: (0.20, 0.96, 0.52)
            emissive: (0.22, 1.25, 0.60)
        }}
        primitive3d shield_pad {{
            kind: "box"
            position: (7.5, 0.14, 6.2)
            width: 1.15
            height: 0.12
            depth: 1.15
            color: (0.16, 0.72, 0.96)
            emissive: (0.20, 0.98, 1.35)
        }}
        primitive3d shield_core {{
            kind: "box"
            position: (7.5, 0.68, 6.2)
            rotation: (0.0, -(.clock as float) * 0.04, 0.0)
            width: 0.44
            height: 0.48
            depth: 0.44
            color: (0.22, 0.88, 1.0)
            emissive: (0.25, 1.12, 1.48)
        }}

        // Player Character Capsule & Controller (exact Wave 2 spawns)
        primitive3d player_proxy {{
            kind: "capsule"
            position: (0.0, 0.90, 8.4)
            radius: 0.31
            height: 0.98
            opacity: 0.0
            transparent: true
        }}
        rigidBody3d player {{
            target_node: "player_proxy"
            body_type: "kinematic"
        }}
        collider3d capsule {{
            body: "player"
            shape: "capsule"
            half_height: 0.49
            radius: 0.31
        }}
        characterController3d controls {{
            body: "player"
            half_height: 0.49
            radius: 0.31
            jump_speed: 8.8
        }}

        // Primary Sentinel (target_proxy + sentinel_target Wave 2 parity)
        primitive3d target_proxy {{
            kind: "box"
            position: (.bot_x, 1.0 + .bot_y, -1.5)
            width: 1.14
            height: 1.78
            depth: 0.60
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target {{
            target_node: "target_proxy"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape {{
            body: "sentinel_target"
            shape: "box"
            half_extents: (0.57, 0.89, 0.30)
        }}
        model3d harbor_sentinel {{
            model: sentinel
            deform: true
            position: (.bot_x, .bot_y + 0.05, -1.5)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.18
        }}

        // Flank Sentinels #2 & #3 (clear of initial center ray)
        primitive3d target_proxy_2 {{
            kind: "box"
            position: (.bot2_x, 1.0 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_2 {{
            target_node: "target_proxy_2"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_2 {{
            body: "sentinel_target_2"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d harbor_sentinel_2 {{
            model: sentinel
            deform: true
            position: (.bot2_x, 0.05 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.25
        }}

        primitive3d target_proxy_3 {{
            kind: "box"
            position: (.bot3_x, 1.0 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_3 {{
            target_node: "target_proxy_3"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_3 {{
            body: "sentinel_target_3"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d harbor_sentinel_3 {{
            model: sentinel
            deform: true
            position: (.bot3_x, 0.05 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.22
        }}

        // Plasma Bolt Launcher
        primitive3d plasma_mesh {{
            kind: "sphere"
            position: (0.0, -15.0, 8.4)
            radius: 0.13
            segments: 12
            color: (0.24, 0.89, 1.0)
            emissive: (0.19, 0.95, 1.4)
            opacity: .bolt_glow
            transparent: true
        }}
        rigidBody3d plasma_bolt {{
            target_node: "plasma_mesh"
            body_type: "dynamic"
            ccd_enabled: true
        }}
        collider3d plasma_trigger {{
            body: "plasma_bolt"
            shape: "sphere"
            radius: 0.16
            mass: 0.12
            is_sensor: true
        }}

{chr(10).join(ribs)}

        primitive3d blue_door {{
            kind: "box"
            position: (0.00000, 1.43000, -12.48000)
            width: 3.16000
            height: 2.86000
            depth: 0.16000
            color: (0.13000, 0.25000, 0.33000)
            roughness: 0.72
        }}
        primitive3d door_signal {{
            kind: "box"
            position: (0.00000, 2.99000, -12.37000)
            width: 2.20000
            height: 0.09000
            depth: 0.11000
            color: (0.14000, 0.80000, 0.75000)
            roughness: 0.72
            emissive: (0.13000, 0.55000, 0.46000)
        }}

        pointLight impact_light {{
            position: (.hit_x, .hit_y, .hit_z + 0.16)
            color: (0.2, 0.73, 1.0)
            energy: .impact * 8.0
            distance: 5.5
        }}
        primitive3d impact_ring {{
            kind: "torus"
            position: (.hit_x, .hit_y, .hit_z + 0.1)
            radius: 0.24
            opacity: .impact * 0.84
            emissive: (0.34, 0.9, 1.0)
            transparent: true
            blending: "additive"
        }}
        particleEmitter3d pad_ions {{
            position: (4.65, 0.24, 4.4)
            emit_shape: "sphere"
            emit_radius: 0.85
            rate: 28.0
            max_particles: 64
            lifetime_min: 0.64
            lifetime_max: 1.16
            velocity_min: (-0.18, 0.55, -0.18)
            velocity_max: (0.18, 1.30, 0.18)
            size_start: 0.065
            size_end: 0.012
            color_start: (0.21, 0.72, 1.0)
            albedo_map: "assets/ion-spark.png"
            seed: 59
        }}
        particleEmitter3d muzzle_ions {{
            position: (0.227, -0.153, -0.83)
            view_space: true
            burst_event: "RaycastDown"
            burst_event_count: 9
            max_particles: 36
            lifetime_min: 0.10
            lifetime_max: 0.22
            velocity_min: (-0.42, -0.28, -0.8)
            velocity_max: (0.44, 0.53, 0.3)
            size_start: 0.032
            size_end: 0.008
            color_start: (0.55, 1.24, 1.55)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 103
        }}
        particleEmitter3d contact_sparks {{
            position: (0.0, 0.0, 0.04)
            burst_event: "RaycastHit"
            burst_event_count: 16
            max_particles: 96
            lifetime_min: 0.22
            lifetime_max: 0.48
            velocity_min: (-2.4, -0.5, 0.2)
            velocity_max: (2.4, 2.6, 1.7)
            gravity: (0.0, -7.0, 0.0)
            size_start: 0.074
            size_end: 0.014
            color_start: (0.22, 1.05, 1.46)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 157
        }}
        particleEmitter3d bolt_sparks {{
            target_node: "plasma_mesh"
            burst_event: "TriggerEnter"
            burst_source: "plasma_bolt"
            burst_event_count: 24
            max_particles: 72
            lifetime_min: 0.24
            lifetime_max: 0.52
            velocity_min: (-2.0, -0.9, -1.4)
            velocity_max: (2.0, 2.4, 1.7)
            gravity: (0.0, -4.0, 0.0)
            size_start: 0.095
            size_end: 0.012
            color_start: (0.24, 0.71, 1.53)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 229
        }}

{common_weapon_viewspace_block()}
    }}
}}
"""


def emit_arena_stage_main_at(
    *,
    node_name: str,
    arena_res: str,
    boss_heavy: bool,
    sky_tint: tuple,
    sun_color: tuple,
    deck_color: tuple,
    wall_color: tuple,
    cover_defs: list[tuple[str, tuple, tuple, tuple]],
    jump_pads: list[tuple[str, tuple]],
    medkit_pos: tuple[float, float, float],
    shield_pos: tuple[float, float, float],
    patrol_origins: list[tuple[float, float, float]],
    spawn_z: float = 9.4,
) -> str:
    extra_res = f"{arena_res}, sentinel_heavy" if boss_heavy else arena_res
    primary_model = "sentinel_heavy" if boss_heavy else "sentinel"
    blocks = []
    for cname, cpos, csize, ccol in cover_defs:
        hx, hy, hz = csize[0] * 0.5, csize[1] * 0.5, csize[2] * 0.5
        blocks.append(
            f"""        primitive3d {cname} {{
            kind: "box"
            position: ({cpos[0]:.3f}, {cpos[1]:.3f}, {cpos[2]:.3f})
            width: {csize[0]:.3f}
            height: {csize[1]:.3f}
            depth: {csize[2]:.3f}
            color: ({ccol[0]:.3f}, {ccol[1]:.3f}, {ccol[2]:.3f})
            roughness: 0.52
            pickable: true
        }}
        rigidBody3d {cname}_body {{
            target_node: "{cname}"
            body_type: "fixed"
        }}
        collider3d {cname}_shape {{
            body: "{cname}_body"
            shape: "box"
            half_extents: ({hx:.3f}, {hy:.3f}, {hz:.3f})
        }}"""
        )

    for jidx, (jname, jpos) in enumerate(jump_pads):
        tx = -jpos[0] * 0.35
        blocks.append(
            f"""        primitive3d {jname}_pad {{
            kind: "box"
            position: ({jpos[0]:.3f}, {jpos[1]:.3f}, {jpos[2]:.3f})
            width: 2.2
            height: 0.14
            depth: 2.2
            color: (0.14, 0.45, 0.72)
            emissive: (0.20, 0.88, 1.15)
        }}
        rigidBody3d launch_zone_{jidx + 1} {{
            target_node: "{jname}_pad"
            body_type: "fixed"
            trigger_velocity: ({tx:.2f}, 11.4, -3.5)
        }}
        collider3d {jname}_sensor {{
            body: "launch_zone_{jidx + 1}"
            shape: "box"
            half_extents: (1.05, 0.58, 1.05)
            is_sensor: true
        }}"""
        )

    p1, p2, p3 = patrol_origins
    return f"""use std.age_math3d.Vec3
use resources: sentinel, {extra_res}

node {node_name} {{
    msg {{
        RaycastDown(bool, str, int, Vec3, Vec3, float)
        TriggerEnter(str, int, str, int)
        ProjectileLaunch
        KillBot1
        KillBot2
        KillBot3
        RespawnWave
        WeaponPulse
        WeaponRail
        BotFire
        Restart
    }}
    model {{
        var clock int = 0
        var weapon_mode int = 0
        var recoil float = 0.0
        var impact float = 0.0
        var hit_x float = 0.0
        var hit_y float = 0.0
        var hit_z float = 0.0
        var bot1_dead bool = false
        var bot2_dead bool = false
        var bot3_dead bool = false
        var bot1_x float = {p1[0]:.3f}
        var bot1_y float = {p1[1]:.3f}
        var bot1_z float = {p1[2]:.3f}
        var bot2_x float = {p2[0]:.3f}
        var bot2_y float = {p2[1]:.3f}
        var bot2_z float = {p2[2]:.3f}
        var bot3_x float = {p3[0]:.3f}
        var bot3_y float = {p3[1]:.3f}
        var bot3_z float = {p3[2]:.3f}
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            .recoil = math3d.damp(.recoil, 0.0, 14.0, 0.016666667)
            .impact = math3d.damp(.impact, 0.0, 7.0, 0.016666667)
            let t = (.clock as float) * 0.024
            if !.bot1_dead {{
                .bot1_x = {p1[0]:.3f} + math3d.sin(t) * 3.8
                .bot1_z = {p1[2]:.3f} + math3d.cos(t * 0.65) * 1.8
            }}
            if !.bot2_dead {{
                .bot2_x = {p2[0]:.3f} + math3d.sin(t + 1.4) * 2.4
                .bot2_z = {p2[2]:.3f} + math3d.cos(t * 0.8 + 1.4) * 2.4
            }}
            if !.bot3_dead {{
                .bot3_x = {p3[0]:.3f} + math3d.sin(t + 2.8) * 2.4
                .bot3_z = {p3[2]:.3f} + math3d.cos(t * 0.8 + 2.8) * 2.4
            }}
        }}
        .WeaponPulse -> {{ .weapon_mode = 0 }}
        .WeaponRail -> {{ .weapon_mode = 1 }}
        .BotFire -> {{ .impact = .impact }}
        .KillBot1 -> {{ .bot1_dead = true }}
        .KillBot2 -> {{ .bot2_dead = true }}
        .KillBot3 -> {{ .bot3_dead = true }}
        .RespawnWave -> {{
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
        }}
        .Restart -> {{
            .clock = 0
            .weapon_mode = 0
            .recoil = 0.0
            .impact = 0.0
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
            .bot1_x = {p1[0]:.3f}
            .bot1_z = {p1[2]:.3f}
            .bot2_x = {p2[0]:.3f}
            .bot2_z = {p2[2]:.3f}
            .bot3_x = {p3[0]:.3f}
            .bot3_z = {p3[2]:.3f}
        }}
        .ProjectileLaunch -> {{
            .recoil = 0.80
        }}
        .RaycastDown(hit bool, id str, index int, point Vec3, normal Vec3, range float) -> {{
            .recoil = 1.0
            if hit && range < 48.0 {{
                .hit_x = point.x
                .hit_y = point.y
                .hit_z = point.z
                .impact = 1.0
            }}
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            .impact = .impact
        }}
    }}
    view-3d {{
        sky3d skyline {{
            sun_direction: (0.44, 0.72, 0.28)
            turbidity: 2.5
            rayleigh: 1.7
            mie_coefficient: 0.005
            mie_directional_g: 0.78
            exposure: 1.06
        }}
        camera3d lens {{
            fov: 72.0 + .recoil * 1.1
        }}
        cameraController3d pilot {{
            mode: "first_person"
            target_node: "player_proxy"
            target: (0.0, 0.56, 0.0)
            pointer_lock: true
            look_sensitivity: 0.0029
            damping: 0.0
        }}
        hemisphereLight fill {{
            sky_color: ({sky_tint[0]:.2f}, {sky_tint[1]:.2f}, {sky_tint[2]:.2f})
            ground_color: (0.28, 0.22, 0.20)
            energy: 0.96
        }}
        directionalLight sun {{
            direction: (-0.42, -0.78, -0.45)
            color: ({sun_color[0]:.2f}, {sun_color[1]:.2f}, {sun_color[2]:.2f})
            energy: 2.45
        }}
        envLight sky {{
            kind: "sky"
            intensity: 0.90
            sky_color: ({sky_tint[0]:.2f}, {sky_tint[1]:.2f}, {sky_tint[2]:.2f})
            horizon_color: (0.68, 0.72, 0.78)
            ground_color: (0.20, 0.20, 0.24)
        }}
        postfx3d grade {{
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.26
            bloom_threshold: 0.88
            bloom_radius: 0.44
        }}
        physicsWorld3d arena {{ max_substeps: 8 }}

        model3d stage_backdrop {{
            model: {arena_res}
            position: (0.0, 0.0, 0.0)
        }}

        primitive3d terrace {{
            kind: "box"
            position: (0.0, -0.28, -0.5)
            width: 27.0
            height: 0.56
            depth: 33.0
            color: ({deck_color[0]:.3f}, {deck_color[1]:.3f}, {deck_color[2]:.3f})
            roughness: 0.78
            pickable: true
        }}
        rigidBody3d ground_body {{
            target_node: "terrace"
            body_type: "fixed"
        }}
        collider3d ground {{
            body: "ground_body"
            shape: "box"
            half_extents: (13.5, 0.28, 16.5)
        }}

        primitive3d north_wall {{
            kind: "box"
            position: (0.0, 2.8, -14.2)
            width: 27.0
            height: 5.6
            depth: 1.5
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            pickable: true
        }}
        rigidBody3d north_body {{
            target_node: "north_wall"
            body_type: "fixed"
        }}
        collider3d north_shape {{
            body: "north_body"
            shape: "box"
            half_extents: (13.5, 2.8, 0.75)
        }}

        primitive3d south_wall {{
            kind: "box"
            position: (0.0, 2.0, 14.8)
            width: 27.0
            height: 4.0
            depth: 1.2
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
        }}
        rigidBody3d south_body {{
            target_node: "south_wall"
            body_type: "fixed"
        }}
        collider3d south_shape {{
            body: "south_body"
            shape: "box"
            half_extents: (13.5, 2.0, 0.60)
        }}

        primitive3d west_wall {{
            kind: "box"
            position: (-12.8, 2.1, -0.5)
            width: 1.3
            height: 4.2
            depth: 29.0
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            pickable: true
        }}
        rigidBody3d west_body {{
            target_node: "west_wall"
            body_type: "fixed"
        }}
        collider3d west_shape {{
            body: "west_body"
            shape: "box"
            half_extents: (0.65, 2.1, 14.5)
        }}

        primitive3d east_wall {{
            kind: "box"
            position: (12.8, 2.1, -0.5)
            width: 1.3
            height: 4.2
            depth: 29.0
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            pickable: true
        }}
        rigidBody3d east_body {{
            target_node: "east_wall"
            body_type: "fixed"
        }}
        collider3d east_shape {{
            body: "east_body"
            shape: "box"
            half_extents: (0.65, 2.1, 14.5)
        }}

{chr(10).join(blocks)}

        // Medkit & Shield pads
        primitive3d medkit_pad {{
            kind: "box"
            position: ({medkit_pos[0]:.3f}, 0.14, {medkit_pos[2]:.3f})
            width: 1.2
            height: 0.12
            depth: 1.2
            color: (0.14, 0.88, 0.44)
            emissive: (0.18, 1.15, 0.52)
        }}
        primitive3d medkit_core {{
            kind: "box"
            position: ({medkit_pos[0]:.3f}, 0.72, {medkit_pos[2]:.3f})
            rotation: (0.0, (.clock as float) * 0.04, 0.0)
            width: 0.46
            height: 0.46
            depth: 0.46
            color: (0.20, 0.96, 0.52)
            emissive: (0.22, 1.25, 0.60)
        }}
        primitive3d shield_pad {{
            kind: "box"
            position: ({shield_pos[0]:.3f}, 0.14, {shield_pos[2]:.3f})
            width: 1.2
            height: 0.12
            depth: 1.2
            color: (0.16, 0.72, 0.96)
            emissive: (0.20, 0.98, 1.35)
        }}
        primitive3d shield_core {{
            kind: "box"
            position: ({shield_pos[0]:.3f}, 0.72, {shield_pos[2]:.3f})
            rotation: (0.0, -(.clock as float) * 0.04, 0.0)
            width: 0.44
            height: 0.48
            depth: 0.44
            color: (0.22, 0.88, 1.0)
            emissive: (0.25, 1.12, 1.48)
        }}

        primitive3d player_proxy {{
            kind: "capsule"
            position: (0.0, 0.90, {spawn_z:.2f})
            radius: 0.31
            height: 0.98
            opacity: 0.0
            transparent: true
        }}
        rigidBody3d player {{
            target_node: "player_proxy"
            body_type: "kinematic"
        }}
        collider3d capsule {{
            body: "player"
            shape: "capsule"
            half_height: 0.49
            radius: 0.31
        }}
        characterController3d controls {{
            body: "player"
            half_height: 0.49
            radius: 0.31
            jump_speed: 8.8
        }}

        primitive3d target_proxy {{
            kind: "box"
            position: (.bot1_x, .bot1_y + 1.05 + (if .bot1_dead {{ -8.0 }} else {{ 0.0 }}), .bot1_z)
            width: {1.42 if boss_heavy else 1.18}
            height: {2.15 if boss_heavy else 1.82}
            depth: {0.82 if boss_heavy else 0.64}
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target {{
            target_node: "target_proxy"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape {{
            body: "sentinel_target"
            shape: "box"
            half_extents: ({0.71 if boss_heavy else 0.59}, {1.07 if boss_heavy else 0.91}, {0.41 if boss_heavy else 0.32})
        }}
        model3d harbor_sentinel {{
            model: {primary_model}
            deform: true
            position: (.bot1_x, .bot1_y + 0.05 + (if .bot1_dead {{ -8.0 }} else {{ 0.0 }}), .bot1_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.16
        }}

        primitive3d target_proxy_2 {{
            kind: "box"
            position: (.bot2_x, .bot2_y + 1.00 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_2 {{
            target_node: "target_proxy_2"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_2 {{
            body: "sentinel_target_2"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d harbor_sentinel_2 {{
            model: sentinel
            deform: true
            position: (.bot2_x, .bot2_y + 0.05 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.22
        }}

        primitive3d target_proxy_3 {{
            kind: "box"
            position: (.bot3_x, .bot3_y + 1.00 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_3 {{
            target_node: "target_proxy_3"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_3 {{
            body: "sentinel_target_3"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d harbor_sentinel_3 {{
            model: sentinel
            deform: true
            position: (.bot3_x, .bot3_y + 0.05 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.22
        }}

        primitive3d plasma_mesh {{
            kind: "sphere"
            position: (0.0, -15.0, {spawn_z:.2f})
            radius: 0.13
            segments: 12
            color: (0.24, 0.89, 1.0)
            emissive: (0.19, 0.95, 1.4)
            opacity: 0.95
            transparent: true
        }}
        rigidBody3d plasma_bolt {{
            target_node: "plasma_mesh"
            body_type: "dynamic"
            ccd_enabled: true
        }}
        collider3d plasma_trigger {{
            body: "plasma_bolt"
            shape: "sphere"
            radius: 0.16
            mass: 0.12
            is_sensor: true
        }}

        pointLight impact_light {{
            position: (.hit_x, .hit_y, .hit_z + 0.16)
            color: (0.2, 0.73, 1.0)
            energy: .impact * 8.0
            distance: 5.5
        }}
        particleEmitter3d muzzle_ions {{
            position: (0.227, -0.153, -0.83)
            view_space: true
            burst_event: "RaycastDown"
            burst_event_count: 9
            max_particles: 36
            lifetime_min: 0.10
            lifetime_max: 0.22
            velocity_min: (-0.42, -0.28, -0.8)
            velocity_max: (0.44, 0.53, 0.3)
            size_start: 0.032
            size_end: 0.008
            color_start: (0.55, 1.24, 1.55)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 103
        }}
        particleEmitter3d contact_sparks {{
            position: (0.0, 0.0, 0.04)
            burst_event: "RaycastHit"
            burst_event_count: 16
            max_particles: 96
            lifetime_min: 0.22
            lifetime_max: 0.48
            velocity_min: (-2.4, -0.5, 0.2)
            velocity_max: (2.4, 2.6, 1.7)
            gravity: (0.0, -7.0, 0.0)
            size_start: 0.074
            size_end: 0.014
            color_start: (0.22, 1.05, 1.46)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 157
        }}

{common_weapon_viewspace_block()}
    }}
}}
"""


def _common_cs_actor_nodes_block() -> str:
    return """        // 3P CT Police Avatar, 1P PBR Viewmodels, 3P Weapons, Grenades & Drop Pool
        model3d player_body {
            model: ct_police
            position: (0.0, -30.0, 0.0)
        }
        model3d vm_rifle {
            model: weapon_rifle
            position: (0.0, -30.0, 0.0)
        }
        model3d vm_awp {
            model: weapon_awp
            position: (0.0, -30.0, 0.0)
        }
        model3d vm_deagle {
            model: weapon_deagle
            position: (0.0, -30.0, 0.0)
        }
        model3d vm_knife {
            model: weapon_knife
            position: (0.0, -30.0, 0.0)
        }
        primitive3d vm_grenade {
            kind: "sphere"
            position: (0.0, -30.0, 0.0)
            radius: 0.065
            segments: 12
            color: (0.22, 0.34, 0.18)
            emissive: (0.55, 0.28, 0.08)
            roughness: 0.42
        }
        model3d tp_rifle {
            model: weapon_rifle
            position: (0.0, -30.0, 0.0)
        }
        model3d tp_awp {
            model: weapon_awp
            position: (0.0, -30.0, 0.0)
        }
        model3d tp_deagle {
            model: weapon_deagle
            position: (0.0, -30.0, 0.0)
        }
        model3d tp_knife {
            model: weapon_knife
            position: (0.0, -30.0, 0.0)
        }
        primitive3d he_grenade_1 {
            kind: "sphere"
            position: (0.0, -30.0, 0.0)
            radius: 0.085
            segments: 12
            color: (0.22, 0.34, 0.18)
            emissive: (0.65, 0.32, 0.10)
            roughness: 0.42
        }
        primitive3d he_grenade_2 {
            kind: "sphere"
            position: (0.0, -30.0, 0.0)
            radius: 0.085
            segments: 12
            color: (0.22, 0.34, 0.18)
            emissive: (0.65, 0.32, 0.10)
            roughness: 0.42
        }
        model3d drop_ak_1 {
            model: weapon_rifle
            position: (0.0, -30.0, 0.0)
        }
        model3d drop_ak_2 {
            model: weapon_rifle
            position: (0.0, -30.0, 0.0)
        }
        model3d drop_ak_3 {
            model: weapon_rifle
            position: (0.0, -30.0, 0.0)
        }
        model3d drop_awp_1 {
            model: weapon_awp
            position: (0.0, -30.0, 0.0)
        }
        model3d drop_deagle_1 {
            model: weapon_deagle
            position: (0.0, -30.0, 0.0)
        }"""


def emit_cs_stage_main_at(
    *,
    node_name: str,
    arena_res: str,
    boss_heavy: bool,
    sky_tint: tuple,
    sun_color: tuple,
    deck_color: tuple,
    wall_color: tuple,
    cover_defs: list[tuple[str, tuple, tuple, tuple]],
    jump_pads: list[tuple[str, tuple]],
    medkit_pos: tuple[float, float, float],
    shield_pos: tuple[float, float, float],
    patrol_origins: list[tuple[float, float, float]],
    spawn_z: float = 11.5,
) -> str:
    extra_res = f"{arena_res}, terrorist_heavy" if boss_heavy else arena_res
    primary_model = "terrorist_heavy" if boss_heavy else "terrorist"
    blocks = []
    for cname, cpos, csize, ccol in cover_defs:
        hx, hy, hz = csize[0] * 0.5, csize[1] * 0.5, csize[2] * 0.5
        blocks.append(
            f"""        primitive3d {cname} {{
            kind: "box"
            position: ({cpos[0]:.3f}, {cpos[1]:.3f}, {cpos[2]:.3f})
            width: {csize[0]:.3f}
            height: {csize[1]:.3f}
            depth: {csize[2]:.3f}
            color: ({ccol[0]:.3f}, {ccol[1]:.3f}, {ccol[2]:.3f})
            roughness: 0.72
            pickable: true
        }}
        rigidBody3d {cname}_body {{
            target_node: "{cname}"
            body_type: "fixed"
        }}
        collider3d {cname}_shape {{
            body: "{cname}_body"
            shape: "box"
            half_extents: ({hx:.3f}, {hy:.3f}, {hz:.3f})
        }}"""
        )

    for jidx, (jname, jpos) in enumerate(jump_pads):
        tx = -jpos[0] * 0.28
        blocks.append(
            f"""        primitive3d {jname}_pad {{
            kind: "box"
            position: ({jpos[0]:.3f}, {jpos[1]:.3f}, {jpos[2]:.3f})
            width: 2.2
            height: 0.14
            depth: 2.2
            color: (0.72, 0.52, 0.24)
            emissive: (0.45, 0.34, 0.12)
        }}
        rigidBody3d launch_zone_{jidx + 1} {{
            target_node: "{jname}_pad"
            body_type: "fixed"
            trigger_velocity: ({tx:.2f}, 11.2, -3.4)
        }}
        collider3d {jname}_sensor {{
            body: "launch_zone_{jidx + 1}"
            shape: "box"
            half_extents: (1.05, 0.58, 1.05)
            is_sensor: true
        }}"""
        )

    p1, p2, p3 = patrol_origins
    return f"""use std.age_math3d.Vec3
use resources: terrorist, ct_police, weapon_rifle, weapon_awp, weapon_deagle, weapon_knife, {extra_res}

node {node_name} {{
    msg {{
        RaycastDown(bool, str, int, Vec3, Vec3, float)
        TriggerEnter(str, int, str, int)
        ProjectileLaunch
        KillBot1
        KillBot2
        KillBot3
        RespawnWave
        WeaponPulse
        WeaponRail
        BotFire
        Restart
    }}
    model {{
        var clock int = 0
        var weapon_mode int = 0
        var recoil float = 0.0
        var impact float = 0.0
        var hit_x float = 0.0
        var hit_y float = 0.0
        var hit_z float = 0.0
        var bot1_dead bool = false
        var bot2_dead bool = false
        var bot3_dead bool = false
        var bot1_x float = {p1[0]:.3f}
        var bot1_y float = {p1[1]:.3f}
        var bot1_z float = {p1[2]:.3f}
        var bot2_x float = {p2[0]:.3f}
        var bot2_y float = {p2[1]:.3f}
        var bot2_z float = {p2[2]:.3f}
        var bot3_x float = {p3[0]:.3f}
        var bot3_y float = {p3[1]:.3f}
        var bot3_z float = {p3[2]:.3f}
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            .recoil = math3d.damp(.recoil, 0.0, 14.0, 0.016666667)
            .impact = math3d.damp(.impact, 0.0, 7.0, 0.016666667)
            let t = (.clock as float) * 0.024
            if !.bot1_dead {{
                .bot1_x = {p1[0]:.3f} + math3d.sin(t) * 2.6
                .bot1_z = {p1[2]:.3f} + math3d.cos(t * 0.65) * 1.4
            }}
            if !.bot2_dead {{
                .bot2_x = {p2[0]:.3f} + math3d.sin(t + 1.4) * 1.8
                .bot2_z = {p2[2]:.3f} + math3d.cos(t * 0.8 + 1.4) * 1.8
            }}
            if !.bot3_dead {{
                .bot3_x = {p3[0]:.3f} + math3d.sin(t + 2.8) * 1.8
                .bot3_z = {p3[2]:.3f} + math3d.cos(t * 0.8 + 2.8) * 1.8
            }}
        }}
        .WeaponPulse -> {{ .weapon_mode = 0 }}
        .WeaponRail -> {{ .weapon_mode = 1 }}
        .BotFire -> {{ .impact = .impact }}
        .KillBot1 -> {{ .bot1_dead = true }}
        .KillBot2 -> {{ .bot2_dead = true }}
        .KillBot3 -> {{ .bot3_dead = true }}
        .RespawnWave -> {{
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
        }}
        .Restart -> {{
            .clock = 0
            .weapon_mode = 0
            .recoil = 0.0
            .impact = 0.0
            .bot1_dead = false
            .bot2_dead = false
            .bot3_dead = false
            .bot1_x = {p1[0]:.3f}
            .bot1_z = {p1[2]:.3f}
            .bot2_x = {p2[0]:.3f}
            .bot2_z = {p2[2]:.3f}
            .bot3_x = {p3[0]:.3f}
            .bot3_z = {p3[2]:.3f}
        }}
        .ProjectileLaunch -> {{ .recoil = 0.80 }}
        .RaycastDown(hit bool, id str, index int, point Vec3, normal Vec3, range float) -> {{
            .recoil = 1.0
            if hit && range < 65.0 {{
                .hit_x = point.x
                .hit_y = point.y
                .hit_z = point.z
                .impact = 1.0
            }}
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            .impact = .impact
        }}
    }}
    view-3d {{
        sky3d skyline {{
            sun_direction: (0.46, 0.76, 0.32)
            turbidity: 2.2
            rayleigh: 1.4
            mie_coefficient: 0.005
            mie_directional_g: 0.78
            exposure: 1.08
        }}
        camera3d lens {{
            fov: 72.0 + .recoil * 0.9
        }}
        cameraController3d pilot {{
            mode: "first_person"
            target_node: "player_proxy"
            target: (0.0, 0.56, 0.0)
            pointer_lock: true
            look_sensitivity: 0.0029
            damping: 0.0
        }}
        hemisphereLight fill {{
            sky_color: ({sky_tint[0]:.2f}, {sky_tint[1]:.2f}, {sky_tint[2]:.2f})
            ground_color: (0.28, 0.22, 0.15)
            energy: 0.72
        }}
        directionalLight sun {{
            direction: (-0.42, -0.78, -0.45)
            color: ({sun_color[0]:.2f}, {sun_color[1]:.2f}, {sun_color[2]:.2f})
            energy: 2.35
        }}
        envLight sky {{
            kind: "sky"
            intensity: 0.68
            sky_color: ({sky_tint[0]:.2f}, {sky_tint[1]:.2f}, {sky_tint[2]:.2f})
            horizon_color: (0.76, 0.68, 0.56)
            ground_color: (0.24, 0.19, 0.14)
        }}
        postfx3d grade {{
            tonemapping: "aces"
            exposure: 1.04
            bloom_enabled: true
            bloom_strength: 0.20
            bloom_threshold: 0.92
            bloom_radius: 0.38
        }}
        physicsWorld3d arena {{ max_substeps: 8 }}

        model3d stage_backdrop {{
            model: {arena_res}
            position: (0.0, 0.0, 0.0)
        }}

        primitive3d terrace {{
            kind: "box"
            position: (0.0, -0.28, -0.5)
            width: 28.0
            height: 0.56
            depth: 35.0
            color: ({deck_color[0]:.3f}, {deck_color[1]:.3f}, {deck_color[2]:.3f})
            roughness: 0.84
            pickable: true
        }}
        rigidBody3d ground_body {{
            target_node: "terrace"
            body_type: "fixed"
        }}
        collider3d ground {{
            body: "ground_body"
            shape: "box"
            half_extents: (14.0, 0.28, 17.5)
        }}

        primitive3d north_wall {{
            kind: "box"
            position: (0.0, 2.8, -16.2)
            width: 28.0
            height: 5.6
            depth: 1.5
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            roughness: 0.82
            pickable: true
        }}
        rigidBody3d north_body {{
            target_node: "north_wall"
            body_type: "fixed"
        }}
        collider3d north_shape {{
            body: "north_body"
            shape: "box"
            half_extents: (14.0, 2.8, 0.75)
        }}

        primitive3d south_wall {{
            kind: "box"
            position: (0.0, 2.2, 16.0)
            width: 28.0
            height: 4.4
            depth: 1.2
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            roughness: 0.82
        }}
        rigidBody3d south_body {{
            target_node: "south_wall"
            body_type: "fixed"
        }}
        collider3d south_shape {{
            body: "south_body"
            shape: "box"
            half_extents: (14.0, 2.2, 0.60)
        }}

        primitive3d west_wall {{
            kind: "box"
            position: (-13.6, 2.4, -0.5)
            width: 1.3
            height: 4.8
            depth: 33.0
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            roughness: 0.82
            pickable: true
        }}
        rigidBody3d west_body {{
            target_node: "west_wall"
            body_type: "fixed"
        }}
        collider3d west_shape {{
            body: "west_body"
            shape: "box"
            half_extents: (0.65, 2.4, 16.5)
        }}

        primitive3d east_wall {{
            kind: "box"
            position: (13.6, 2.4, -0.5)
            width: 1.3
            height: 4.8
            depth: 33.0
            color: ({wall_color[0]:.3f}, {wall_color[1]:.3f}, {wall_color[2]:.3f})
            roughness: 0.82
            pickable: true
        }}
        rigidBody3d east_body {{
            target_node: "east_wall"
            body_type: "fixed"
        }}
        collider3d east_shape {{
            body: "east_body"
            shape: "box"
            half_extents: (0.65, 2.4, 16.5)
        }}

{chr(10).join(blocks)}

        // Medkit & Kevlar Supply Crates
        primitive3d medkit_pad {{
            kind: "box"
            position: ({medkit_pos[0]:.3f}, 0.14, {medkit_pos[2]:.3f})
            width: 1.2
            height: 0.12
            depth: 1.2
            color: (0.14, 0.88, 0.44)
            emissive: (0.16, 0.85, 0.42)
        }}
        primitive3d medkit_core {{
            kind: "box"
            position: ({medkit_pos[0]:.3f}, 0.66, {medkit_pos[2]:.3f})
            rotation: (0.0, (.clock as float) * 0.04, 0.0)
            width: 0.42
            height: 0.42
            depth: 0.42
            color: (0.20, 0.96, 0.52)
            emissive: (0.18, 0.92, 0.48)
        }}
        primitive3d shield_pad {{
            kind: "box"
            position: ({shield_pos[0]:.3f}, 0.14, {shield_pos[2]:.3f})
            width: 1.2
            height: 0.12
            depth: 1.2
            color: (0.16, 0.72, 0.96)
            emissive: (0.16, 0.75, 0.96)
        }}
        primitive3d shield_core {{
            kind: "box"
            position: ({shield_pos[0]:.3f}, 0.66, {shield_pos[2]:.3f})
            rotation: (0.0, -(.clock as float) * 0.04, 0.0)
            width: 0.40
            height: 0.44
            depth: 0.40
            color: (0.22, 0.88, 1.0)
            emissive: (0.20, 0.85, 1.0)
        }}

        primitive3d player_proxy {{
            kind: "capsule"
            position: (0.0, 0.90, {spawn_z:.2f})
            radius: 0.31
            height: 0.98
            opacity: 0.0
            transparent: true
        }}
        rigidBody3d player {{
            target_node: "player_proxy"
            body_type: "kinematic"
        }}
        collider3d capsule {{
            body: "player"
            shape: "capsule"
            half_height: 0.49
            radius: 0.31
        }}
        characterController3d controls {{
            body: "player"
            half_height: 0.49
            radius: 0.31
            jump_speed: 8.8
        }}

        primitive3d target_proxy {{
            kind: "box"
            position: (.bot1_x, .bot1_y + 1.05 + (if .bot1_dead {{ -8.0 }} else {{ 0.0 }}), .bot1_z)
            width: {1.42 if boss_heavy else 1.18}
            height: {2.15 if boss_heavy else 1.82}
            depth: {0.82 if boss_heavy else 0.64}
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target {{
            target_node: "target_proxy"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape {{
            body: "sentinel_target"
            shape: "box"
            half_extents: ({0.71 if boss_heavy else 0.59}, {1.07 if boss_heavy else 0.91}, {0.41 if boss_heavy else 0.32})
        }}
        model3d terrorist_1 {{
            model: {primary_model}
            deform: true
            position: (.bot1_x, .bot1_y + 0.05 + (if .bot1_dead {{ -8.0 }} else {{ 0.0 }}), .bot1_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.16
        }}

        primitive3d target_proxy_2 {{
            kind: "box"
            position: (.bot2_x, .bot2_y + 1.00 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_2 {{
            target_node: "target_proxy_2"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_2 {{
            body: "sentinel_target_2"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d terrorist_2 {{
            model: terrorist
            deform: true
            position: (.bot2_x, .bot2_y + 0.05 + (if .bot2_dead {{ -8.0 }} else {{ 0.0 }}), .bot2_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.22
        }}

        primitive3d target_proxy_3 {{
            kind: "box"
            position: (.bot3_x, .bot3_y + 1.00 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            width: 1.18
            height: 1.82
            depth: 0.64
            opacity: 0.0
            transparent: true
            pickable: true
        }}
        rigidBody3d sentinel_target_3 {{
            target_node: "target_proxy_3"
            body_type: "kinematic"
        }}
        collider3d sentinel_shape_3 {{
            body: "sentinel_target_3"
            shape: "box"
            half_extents: (0.59, 0.91, 0.32)
        }}
        model3d terrorist_3 {{
            model: terrorist
            deform: true
            position: (.bot3_x, .bot3_y + 0.05 + (if .bot3_dead {{ -8.0 }} else {{ 0.0 }}), .bot3_z)
            clip: "Patrol"
            blend_to: "Idle"
            blend_weight: 0.22
        }}

        primitive3d plasma_mesh {{
            kind: "sphere"
            position: (0.0, -15.0, {spawn_z:.2f})
            radius: 0.13
            segments: 12
            color: (1.0, 0.72, 0.25)
            emissive: (1.0, 0.68, 0.22)
            opacity: 0.95
            transparent: true
        }}
        rigidBody3d plasma_bolt {{
            target_node: "plasma_mesh"
            body_type: "dynamic"
            ccd_enabled: true
        }}
        collider3d plasma_trigger {{
            body: "plasma_bolt"
            shape: "sphere"
            radius: 0.16
            mass: 0.12
            is_sensor: true
        }}

        pointLight impact_light {{
            position: (.hit_x, .hit_y, .hit_z + 0.16)
            color: (1.0, 0.78, 0.34)
            energy: .impact * 7.5
            distance: 5.5
        }}
        particleEmitter3d muzzle_ions {{
            position: (0.22, -0.17, -0.88)
            view_space: true
            burst_event: "RaycastDown"
            burst_event_count: 8
            max_particles: 32
            lifetime_min: 0.08
            lifetime_max: 0.18
            velocity_min: (-0.35, -0.25, -0.8)
            velocity_max: (0.35, 0.45, 0.3)
            size_start: 0.036
            size_end: 0.008
            color_start: (1.45, 1.05, 0.38)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 103
        }}
        particleEmitter3d contact_sparks {{
            position: (0.0, 0.0, 0.04)
            burst_event: "RaycastHit"
            burst_event_count: 14
            max_particles: 80
            lifetime_min: 0.18
            lifetime_max: 0.42
            velocity_min: (-2.2, -0.4, 0.2)
            velocity_max: (2.2, 2.4, 1.5)
            gravity: (0.0, -7.0, 0.0)
            size_start: 0.070
            size_end: 0.012
            color_start: (1.45, 0.96, 0.35)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 157
        }}

{_common_cs_actor_nodes_block()}
    }}
}}
"""


def emit_shooting_range_main_at(range_targets: list[dict]) -> str:
    """Emit CS Shooting Range scene with zero enemies, cover walls, weapon rack, and static+dynamic targets."""
    cover_defs = [
        ("peek_wall_left", (-3.6, 1.25, 7.2), (1.8, 2.5, 0.75), (0.68, 0.56, 0.40)),
        ("peek_wall_right", (3.6, 1.25, 7.2), (1.8, 2.5, 0.75), (0.68, 0.56, 0.40)),
        ("crouch_jump_crate", (0.0, 0.58, 5.8), (1.6, 1.16, 1.4), (0.56, 0.41, 0.24)),
        ("weapon_bench", (3.2, 0.42, 9.2), (2.8, 0.84, 1.1), (0.42, 0.30, 0.18)),
        ("balcony_perch", (-7.5, 1.10, -11.0), (4.2, 2.20, 3.6), (0.62, 0.52, 0.38)),
        ("peek_pillar", (-7.5, 1.25, -3.5), (1.6, 2.50, 1.3), (0.66, 0.54, 0.38)),
        ("popup_barrier", (0.0, 0.52, -11.8), (3.4, 1.04, 0.65), (0.52, 0.44, 0.34)),
    ]
    blocks = []
    for cname, cpos, csize, ccol in cover_defs:
        hx, hy, hz = csize[0] * 0.5, csize[1] * 0.5, csize[2] * 0.5
        blocks.append(
            f"""        primitive3d {cname} {{
            kind: "box"
            position: ({cpos[0]:.3f}, {cpos[1]:.3f}, {cpos[2]:.3f})
            width: {csize[0]:.3f}
            height: {csize[1]:.3f}
            depth: {csize[2]:.3f}
            color: ({ccol[0]:.3f}, {ccol[1]:.3f}, {ccol[2]:.3f})
            roughness: 0.74
            pickable: true
        }}
        rigidBody3d {cname}_body {{
            target_node: "{cname}"
            body_type: "fixed"
        }}
        collider3d {cname}_shape {{
            body: "{cname}_body"
            shape: "box"
            half_extents: ({hx:.3f}, {hy:.3f}, {hz:.3f})
        }}"""
        )

    target_blocks = []
    for spec in range_targets:
        is_dyn = spec["motion"] != "static"
        res_name = "range_moving" if is_dyn else "range_static"
        px, py, pz = spec["position"]
        vnode = spec["visual_node"]
        hnode = spec["hitbox_node"]
        target_blocks.append(
            f"""        model3d {vnode} {{
            model: {res_name}
            position: ({px:.3f}, {py:.3f}, {pz:.3f})
        }}
        primitive3d {hnode} {{
            kind: "box"
            position: ({px:.3f}, {py + 0.95:.3f}, {pz:.3f})
            width: 0.92
            height: 1.78
            depth: 0.32
            opacity: 0.0
            transparent: true
            pickable: true
        }}"""
        )

    return f"""use std.age_math3d.Vec3
use resources: ct_police, weapon_rifle, weapon_awp, weapon_deagle, weapon_knife, range_static, range_moving, shooting_range

node ShootingRange {{
    msg {{
        RaycastDown(bool, str, int, Vec3, Vec3, float)
        TriggerEnter(str, int, str, int)
        ProjectileLaunch
        WeaponPulse
        WeaponRail
        Restart
    }}
    model {{
        var clock int = 0
        var weapon_mode int = 0
        var recoil float = 0.0
        var impact float = 0.0
        var hit_x float = 0.0
        var hit_y float = 0.0
        var hit_z float = 0.0
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            .recoil = math3d.damp(.recoil, 0.0, 14.0, 0.016666667)
            .impact = math3d.damp(.impact, 0.0, 7.0, 0.016666667)
        }}
        .WeaponPulse -> {{ .weapon_mode = 0 }}
        .WeaponRail -> {{ .weapon_mode = 1 }}
        .Restart -> {{
            .clock = 0
            .weapon_mode = 0
            .recoil = 0.0
            .impact = 0.0
        }}
        .ProjectileLaunch -> {{ .recoil = 0.80 }}
        .RaycastDown(hit bool, id str, index int, point Vec3, normal Vec3, range float) -> {{
            .recoil = 1.0
            if hit && range < 75.0 {{
                .hit_x = point.x
                .hit_y = point.y
                .hit_z = point.z
                .impact = 1.0
            }}
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            .impact = .impact
        }}
    }}
    view-3d {{
        sky3d skyline {{
            sun_direction: (0.45, 0.80, 0.30)
            turbidity: 2.0
            rayleigh: 1.3
            mie_coefficient: 0.004
            mie_directional_g: 0.78
            exposure: 1.08
        }}
        camera3d lens {{
            fov: 72.0 + .recoil * 0.9
        }}
        cameraController3d pilot {{
            mode: "first_person"
            target_node: "player_proxy"
            target: (0.0, 0.56, 0.0)
            pointer_lock: true
            look_sensitivity: 0.0029
            damping: 0.0
        }}
        hemisphereLight fill {{
            sky_color: (0.64, 0.80, 0.96)
            ground_color: (0.28, 0.22, 0.16)
            energy: 0.72
        }}
        directionalLight sun {{
            direction: (-0.42, -0.78, -0.45)
            color: (1.0, 0.95, 0.86)
            energy: 2.35
        }}
        envLight sky {{
            kind: "sky"
            intensity: 0.68
            sky_color: (0.60, 0.78, 0.96)
            horizon_color: (0.78, 0.71, 0.59)
            ground_color: (0.24, 0.20, 0.15)
        }}
        postfx3d grade {{
            tonemapping: "aces"
            exposure: 1.00
            bloom_enabled: true
            bloom_strength: 0.16
            bloom_threshold: 0.92
            bloom_radius: 0.36
        }}
        physicsWorld3d range_world {{ max_substeps: 8 }}

        model3d range_backdrop {{
            model: shooting_range
            position: (0.0, 0.0, 0.0)
        }}

        primitive3d terrace {{
            kind: "box"
            position: (0.0, -0.28, -2.0)
            width: 26.0
            height: 0.56
            depth: 36.0
            color: (0.48, 0.41, 0.31)
            roughness: 0.84
            pickable: true
        }}
        rigidBody3d ground_body {{
            target_node: "terrace"
            body_type: "fixed"
        }}
        collider3d ground {{
            body: "ground_body"
            shape: "box"
            half_extents: (13.0, 0.28, 18.0)
        }}

        primitive3d north_wall {{
            kind: "box"
            position: (0.0, 2.8, -19.2)
            width: 26.0
            height: 5.6
            depth: 1.4
            color: (0.68, 0.58, 0.44)
            roughness: 0.84
            pickable: true
        }}
        rigidBody3d north_body {{
            target_node: "north_wall"
            body_type: "fixed"
        }}
        collider3d north_shape {{
            body: "north_body"
            shape: "box"
            half_extents: (13.0, 2.8, 0.7)
        }}

        primitive3d south_wall {{
            kind: "box"
            position: (0.0, 2.0, 14.8)
            width: 26.0
            height: 4.0
            depth: 1.2
            color: (0.68, 0.58, 0.44)
        }}
        rigidBody3d south_body {{
            target_node: "south_wall"
            body_type: "fixed"
        }}
        collider3d south_shape {{
            body: "south_body"
            shape: "box"
            half_extents: (13.0, 2.0, 0.6)
        }}

        primitive3d west_wall {{
            kind: "box"
            position: (-12.4, 2.2, -2.0)
            width: 1.2
            height: 4.4
            depth: 35.0
            color: (0.68, 0.58, 0.44)
            pickable: true
        }}
        rigidBody3d west_body {{
            target_node: "west_wall"
            body_type: "fixed"
        }}
        collider3d west_shape {{
            body: "west_body"
            shape: "box"
            half_extents: (0.6, 2.2, 17.5)
        }}

        primitive3d east_wall {{
            kind: "box"
            position: (12.4, 2.2, -2.0)
            width: 1.2
            height: 4.4
            depth: 35.0
            color: (0.68, 0.58, 0.44)
            pickable: true
        }}
        rigidBody3d east_body {{
            target_node: "east_wall"
            body_type: "fixed"
        }}
        collider3d east_shape {{
            body: "east_body"
            shape: "box"
            half_extents: (0.6, 2.2, 17.5)
        }}

{chr(10).join(blocks)}

{chr(10).join(target_blocks)}

        primitive3d player_proxy {{
            kind: "capsule"
            position: (0.0, 0.90, 10.50)
            radius: 0.31
            height: 0.98
            opacity: 0.0
            transparent: true
        }}
        rigidBody3d player {{
            target_node: "player_proxy"
            body_type: "kinematic"
        }}
        collider3d capsule {{
            body: "player"
            shape: "capsule"
            half_height: 0.49
            radius: 0.31
        }}
        characterController3d controls {{
            body: "player"
            half_height: 0.49
            radius: 0.31
            jump_speed: 8.8
        }}

        pointLight impact_light {{
            position: (.hit_x, .hit_y, .hit_z + 0.16)
            color: (1.0, 0.80, 0.35)
            energy: .impact * 7.0
            distance: 5.0
        }}
        particleEmitter3d muzzle_ions {{
            position: (0.22, -0.17, -0.88)
            view_space: true
            burst_event: "RaycastDown"
            burst_event_count: 8
            max_particles: 32
            lifetime_min: 0.08
            lifetime_max: 0.18
            velocity_min: (-0.35, -0.25, -0.8)
            velocity_max: (0.35, 0.45, 0.3)
            size_start: 0.036
            size_end: 0.008
            color_start: (1.45, 1.05, 0.38)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 103
        }}
        particleEmitter3d contact_sparks {{
            position: (0.0, 0.0, 0.04)
            burst_event: "RaycastHit"
            burst_event_count: 14
            max_particles: 80
            lifetime_min: 0.18
            lifetime_max: 0.42
            velocity_min: (-2.2, -0.4, 0.2)
            velocity_max: (2.2, 2.4, 1.5)
            gravity: (0.0, -7.0, 0.0)
            size_start: 0.070
            size_end: 0.012
            color_start: (1.45, 0.96, 0.35)
            blending: "additive"
            albedo_map: "assets/ion-spark.png"
            seed: 157
        }}

{_common_cs_actor_nodes_block()}
    }}
}}
"""


def _common_cs_manifest_fields(
    *,
    practice_range: bool = False,
    initial_pickups: list[dict] | None = None,
    range_targets: list[dict] | None = None,
) -> dict:
    return {
        "practice_range": practice_range,
        "terrorist_theme": True,
        "player_body_node": "player_body",
        "vm_nodes": ["vm_rifle", "vm_awp", "vm_deagle", "vm_knife", "vm_grenade"],
        "tp_weapon_nodes": ["tp_rifle", "tp_awp", "tp_deagle", "tp_knife"],
        "grenade_nodes": ["he_grenade_1", "he_grenade_2"],
        "drop_pool_nodes": [
            {"kind": "ak", "node": "drop_ak_1"},
            {"kind": "ak", "node": "drop_ak_2"},
            {"kind": "ak", "node": "drop_ak_3"},
            {"kind": "awp", "node": "drop_awp_1"},
            {"kind": "deagle", "node": "drop_deagle_1"},
        ],
        "initial_pickups": initial_pickups or [],
        "range_targets": range_targets or [],
    }


def emit_assets_and_scenes() -> None:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    # Sound effects (24kHz mono CC0 WAV)
    write_audio(ASSETS_DIR / "ion-pulse.wav", 0.19, ion_pulse)
    write_audio(ASSETS_DIR / "plasma-pulse.wav", 0.35, plasma_pulse)
    write_audio(ASSETS_DIR / "hit-tick.wav", 0.09, hit_tick)
    write_audio(ASSETS_DIR / "crit-chime.wav", 0.24, crit_chime)
    write_audio(ASSETS_DIR / "reload-click.wav", 0.22, reload_click)
    write_audio(ASSETS_DIR / "damage-thud.wav", 0.20, damage_thud)
    write_audio(ASSETS_DIR / "pickup-chime.wav", 0.32, pickup_chime)
    write_audio(ASSETS_DIR / "enemy-shot.wav", 0.17, enemy_shot)
    write_audio(ASSETS_DIR / "victory-fanfare.wav", 0.85, victory_fanfare)
    write_audio(ASSETS_DIR / "grenade-boom.wav", 0.65, grenade_boom)
    write_audio(ASSETS_DIR / "knife-slash.wav", 0.14, knife_slash)
    write_audio(ASSETS_DIR / "weapon-drop.wav", 0.18, weapon_drop)

    # Sprites & Procedural PBR GLBs (keep sentinel/bastion untouched for Wave 2 parity)
    (ASSETS_DIR / "ion-spark.png").write_bytes(rgba_png(64, spark_png))
    (ASSETS_DIR / "sentinel.glb").write_bytes(build_sentinel_glb(heavy=False))
    (ASSETS_DIR / "sentinel-heavy.glb").write_bytes(build_sentinel_glb(heavy=True))
    (ASSETS_DIR / "bastion-arena.glb").write_bytes(build_bastion_arena_glb())
    (ASSETS_DIR / "foundry-arena.glb").write_bytes(build_foundry_arena_glb())
    (ASSETS_DIR / "citadel-arena.glb").write_bytes(build_citadel_arena_glb())

    # New CS characters, weapons, targets & Dust2/Range backdrops
    he_old = ASSETS_DIR / "he-grenade.glb"
    if he_old.exists():
        he_old.unlink()
    (ASSETS_DIR / "terrorist.glb").write_bytes(build_terrorist_glb(Glb, box_tris, oct_bevel_box, heavy=False))
    (ASSETS_DIR / "terrorist-heavy.glb").write_bytes(build_terrorist_glb(Glb, box_tris, oct_bevel_box, heavy=True))

    import shutil
    import subprocess
    blender_exe = shutil.which("blender") or r"E:\soft\Blender 5.3\blender.exe"
    if Path(blender_exe).is_file():
        subprocess.run(
            [
                str(blender_exe),
                "--background",
                "--factory-startup",
                "--python",
                str(ROOT / "tools" / "blender_cs_models.py"),
                "--",
                "--out",
                str(ASSETS_DIR),
            ],
            check=True,
        )
    else:
        (ASSETS_DIR / "ct-police.glb").write_bytes(build_ct_police_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "weapon-rifle.glb").write_bytes(build_weapon_rifle_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "weapon-awp.glb").write_bytes(build_weapon_awp_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "weapon-deagle.glb").write_bytes(build_weapon_deagle_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "weapon-knife.glb").write_bytes(build_weapon_knife_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "range-target-static.glb").write_bytes(build_range_target_glb(Glb, box_tris, oct_bevel_box, moving=False))
        (ASSETS_DIR / "range-target-moving.glb").write_bytes(build_range_target_glb(Glb, box_tris, oct_bevel_box, moving=True))
        (ASSETS_DIR / "dust2-long-a.glb").write_bytes(build_dust2_long_a_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "dust2-b-tunnels.glb").write_bytes(build_dust2_b_tunnels_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "dust2-citadel.glb").write_bytes(build_dust2_citadel_glb(Glb, box_tris, oct_bevel_box))
        (ASSETS_DIR / "shooting-range.glb").write_bytes(build_shooting_range_glb(Glb, box_tris, oct_bevel_box))

    # Wave 2 witness stage (src/) MUST stay 100% untouched!
    if not (GAME_DIR / "src" / "main.at").exists():
        (GAME_DIR / "src" / "resources.at").write_text(
            'let sentinel = model3d.glb("assets/sentinel.glb")\n'
            'let bastion_arena = model3d.glb("assets/bastion-arena.glb")\n',
            encoding="utf-8",
        )
        (GAME_DIR / "src" / "main.at").write_text(emit_stage1_main_at(), encoding="utf-8")

    cs_common_res = (
        'let terrorist = model3d.glb("assets/terrorist.glb")\n'
        'let ct_police = model3d.glb("assets/ct-police.glb")\n'
        'let weapon_rifle = model3d.glb("assets/weapon-rifle.glb")\n'
        'let weapon_awp = model3d.glb("assets/weapon-awp.glb")\n'
        'let weapon_deagle = model3d.glb("assets/weapon-deagle.glb")\n'
        'let weapon_knife = model3d.glb("assets/weapon-knife.glb")\n'
    )

    # Stage 1 (Default): Dust2 Long A & A Site
    dust2_a_dir = GAME_DIR / "stages" / "dust2_long_a"
    dust2_a_dir.mkdir(parents=True, exist_ok=True)
    (dust2_a_dir / "resources.at").write_text(
        cs_common_res + 'let dust2_long_a = model3d.glb("assets/dust2-long-a.glb")\n',
        encoding="utf-8",
    )
    (dust2_a_dir / "main.at").write_text(
        emit_cs_stage_main_at(
            node_name="Dust2LongA",
            arena_res="dust2_long_a",
            boss_heavy=False,
            sky_tint=(0.64, 0.78, 0.94),
            sun_color=(1.0, 0.92, 0.78),
            deck_color=(0.52, 0.42, 0.29),
            wall_color=(0.64, 0.51, 0.35),
            cover_defs=[
                ("a_site_platform", (-4.0, 0.50, -9.2), (9.6, 1.00, 7.2), (0.69, 0.58, 0.42)),
                ("a_ramp_step1", (-4.0, 0.18, -4.2), (4.8, 0.36, 2.0), (0.68, 0.57, 0.41)),
                ("a_ramp_step2", (-4.0, 0.36, -5.2), (4.8, 0.72, 1.4), (0.68, 0.57, 0.41)),
                ("a_default_crate", (-2.4, 1.65, -8.8), (1.55, 1.30, 1.55), (0.55, 0.38, 0.21)),
                ("a_goose_crate", (-4.2, 1.65, -9.5), (1.35, 1.30, 1.35), (0.52, 0.35, 0.19)),
                ("catwalk_deck", (7.4, 2.00, -7.8), (5.4, 0.44, 7.2), (0.66, 0.55, 0.40)),
                ("long_door_left", (6.2, 1.65, 1.8), (2.4, 3.30, 0.9), (0.48, 0.32, 0.18)),
                ("long_door_right", (11.2, 1.65, 1.8), (2.8, 3.30, 0.9), (0.48, 0.32, 0.18)),
                ("mid_xbox", (0.4, 0.62, 2.4), (1.75, 1.24, 1.75), (0.58, 0.48, 0.35)),
                ("ct_cover_left", (-3.4, 1.15, 7.2), (1.6, 2.30, 0.8), (0.66, 0.54, 0.39)),
                ("ct_cover_right", (3.4, 1.15, 7.2), (1.6, 2.30, 0.8), (0.66, 0.54, 0.39)),
            ],
            jump_pads=[("short_boost", (7.4, 0.07, 4.2))],
            medkit_pos=(-8.8, 0.90, 7.5),
            shield_pos=(8.8, 0.90, 7.5),
            patrol_origins=[(-2.5, 1.00, -10.8), (7.4, 2.25, -7.8), (6.8, 0.0, -2.5)],
            spawn_z=11.5,
        ),
        encoding="utf-8",
    )

    # Stage 2: CS Shooting Range (No enemies, Static & Dynamic Targets, Cover Peek Bays)
    range_targets_spec = [
        {"visual_node": "target_static_1", "hitbox_node": "target_hit_s1", "position": [-5.2, 0.0, 0.2], "motion": "static", "amplitude": 0.0, "speed": 1.0, "phase": 0.0},
        {"visual_node": "target_static_2", "hitbox_node": "target_hit_s2", "position": [0.0, 0.0, -3.5], "motion": "static", "amplitude": 0.0, "speed": 1.0, "phase": 0.0},
        {"visual_node": "target_static_3", "hitbox_node": "target_hit_s3", "position": [5.2, 0.0, -7.5], "motion": "static", "amplitude": 0.0, "speed": 1.0, "phase": 0.0},
        {"visual_node": "target_static_4", "hitbox_node": "target_hit_s4", "position": [-7.5, 2.20, -11.0], "motion": "static", "amplitude": 0.0, "speed": 1.0, "phase": 0.0},
        {"visual_node": "target_moving_1", "hitbox_node": "target_hit_m1", "position": [-3.0, 0.0, -6.5], "motion": "horizontal", "amplitude": 2.6, "speed": 1.6, "phase": 0.0},
        {"visual_node": "target_moving_2", "hitbox_node": "target_hit_m2", "position": [3.5, 0.0, -10.5], "motion": "horizontal", "amplitude": 3.0, "speed": 2.3, "phase": 1.2},
        {"visual_node": "target_moving_3", "hitbox_node": "target_hit_m3", "position": [-6.6, 0.0, -3.5], "motion": "peek", "amplitude": 2.1, "speed": 1.8, "phase": 0.5},
        {"visual_node": "target_moving_4", "hitbox_node": "target_hit_m4", "position": [0.0, 0.85, -13.0], "motion": "vertical", "amplitude": 1.2, "speed": 2.0, "phase": 0.9},
    ]
    range_dir = GAME_DIR / "stages" / "shooting_range"
    range_dir.mkdir(parents=True, exist_ok=True)
    (range_dir / "resources.at").write_text(
        'let ct_police = model3d.glb("assets/ct-police.glb")\n'
        'let weapon_rifle = model3d.glb("assets/weapon-rifle.glb")\n'
        'let weapon_awp = model3d.glb("assets/weapon-awp.glb")\n'
        'let weapon_deagle = model3d.glb("assets/weapon-deagle.glb")\n'
        'let weapon_knife = model3d.glb("assets/weapon-knife.glb")\n'
        'let range_static = model3d.glb("assets/range-target-static.glb")\n'
        'let range_moving = model3d.glb("assets/range-target-moving.glb")\n'
        'let shooting_range = model3d.glb("assets/shooting-range.glb")\n',
        encoding="utf-8",
    )
    (range_dir / "main.at").write_text(emit_shooting_range_main_at(range_targets_spec), encoding="utf-8")

    # Stage 3: Dust2 B Site & Upper Tunnels
    dust2_b_dir = GAME_DIR / "stages" / "dust2_b_tunnels"
    dust2_b_dir.mkdir(parents=True, exist_ok=True)
    (dust2_b_dir / "resources.at").write_text(
        cs_common_res + 'let dust2_b_tunnels = model3d.glb("assets/dust2-b-tunnels.glb")\n',
        encoding="utf-8",
    )
    (dust2_b_dir / "main.at").write_text(
        emit_cs_stage_main_at(
            node_name="Dust2BTunnels",
            arena_res="dust2_b_tunnels",
            boss_heavy=False,
            sky_tint=(0.62, 0.72, 0.86),
            sun_color=(1.0, 0.90, 0.76),
            deck_color=(0.48, 0.39, 0.28),
            wall_color=(0.60, 0.48, 0.34),
            cover_defs=[
                ("b_big_box", (0.0, 1.10, -2.5), (2.4, 2.20, 2.4), (0.45, 0.36, 0.24)),
                ("b_back_platform", (-4.2, 0.55, -10.8), (8.2, 1.10, 4.6), (0.64, 0.53, 0.39)),
                ("b_window_perch", (7.6, 2.50, -6.2), (5.2, 0.42, 5.4), (0.62, 0.52, 0.38)),
                ("upper_tunnel_wall", (-6.2, 1.35, 2.2), (3.8, 2.70, 1.2), (0.56, 0.47, 0.36)),
                ("b_door_cover", (4.8, 1.05, 4.2), (2.0, 2.10, 1.1), (0.50, 0.34, 0.19)),
            ],
            jump_pads=[("b_west_pad", (-6.8, 0.07, 5.8)), ("b_east_pad", (6.8, 0.07, 5.8))],
            medkit_pos=(-9.0, 0.90, 7.2),
            shield_pos=(9.0, 0.90, 7.2),
            patrol_origins=[(-3.5, 1.15, -10.5), (7.6, 2.75, -6.2), (-5.8, 0.0, -3.5)],
            spawn_z=11.5,
        ),
        encoding="utf-8",
    )

    # Stage 4: Dust2 Mid & Heavy Commander Assault
    dust2_mid_dir = GAME_DIR / "stages" / "dust2_citadel"
    dust2_mid_dir.mkdir(parents=True, exist_ok=True)
    (dust2_mid_dir / "resources.at").write_text(
        cs_common_res
        + 'let terrorist_heavy = model3d.glb("assets/terrorist-heavy.glb")\n'
        + 'let dust2_citadel = model3d.glb("assets/dust2-citadel.glb")\n',
        encoding="utf-8",
    )
    (dust2_mid_dir / "main.at").write_text(
        emit_cs_stage_main_at(
            node_name="Dust2Citadel",
            arena_res="dust2_citadel",
            boss_heavy=True,
            sky_tint=(0.74, 0.62, 0.48),
            sun_color=(1.0, 0.88, 0.70),
            deck_color=(0.50, 0.40, 0.28),
            wall_color=(0.62, 0.49, 0.34),
            cover_defs=[
                ("mid_door_left", (-2.4, 1.55, 1.5), (3.0, 3.10, 0.95), (0.48, 0.32, 0.18)),
                ("mid_door_right", (2.4, 1.55, 1.5), (3.0, 3.10, 0.95), (0.48, 0.32, 0.18)),
                ("mid_xbox_cover", (0.0, 0.64, 5.2), (2.2, 1.28, 1.4), (0.58, 0.48, 0.35)),
                ("west_sniper_balcony", (-7.6, 2.60, -5.2), (5.6, 0.42, 5.8), (0.64, 0.53, 0.39)),
                ("east_sniper_balcony", (7.6, 2.60, -5.2), (5.6, 0.42, 5.8), (0.64, 0.53, 0.39)),
            ],
            jump_pads=[("mid_west_pad", (-7.0, 0.07, 6.0)), ("mid_east_pad", (7.0, 0.07, 6.0))],
            medkit_pos=(-9.2, 0.90, 7.2),
            shield_pos=(9.2, 0.90, 7.2),
            patrol_origins=[(0.0, 0.0, -8.5), (-7.6, 2.85, -5.2), (7.6, 2.85, -5.2)],
            spawn_z=11.5,
        ),
        encoding="utf-8",
    )

    dust2_a_fps = {
        "total_waves": 3,
        "bot_nodes": ["target_proxy", "target_proxy_2", "target_proxy_3"],
        "bot_kill_msgs": ["KillBot1", "KillBot2", "KillBot3"],
        "respawn_wave_msg": "RespawnWave",
        "spawn_position": [0.0, 0.90, 11.5],
        "arena_bounds": [-12.8, 12.8, -15.2, 15.2],
        "jump_pads": [[7.4, 0.25, 4.2]],
        "medkit_pos": [-8.8, 0.90, 7.5],
        "shield_pos": [8.8, 0.90, 7.5],
        "boss_final_wave": False,
        **_common_cs_manifest_fields(
            initial_pickups=[
                {"kind": "ak", "position": [2.2, 0.16, 8.6], "ammo": 30},
                {"kind": "awp", "position": [-2.2, 0.16, 8.6], "ammo": 5},
            ],
        ),
    }

    shooting_range_fps = {
        "total_waves": 1,
        "bot_nodes": [],
        "bot_kill_msgs": [],
        "respawn_wave_msg": "Restart",
        "spawn_position": [0.0, 0.90, 10.5],
        "arena_bounds": [-11.5, 11.5, -18.0, 14.0],
        "jump_pads": [],
        "medkit_pos": None,
        "shield_pos": None,
        "boss_final_wave": False,
        **_common_cs_manifest_fields(
            practice_range=True,
            initial_pickups=[
                {"kind": "ak", "position": [2.3, 0.88, 9.2], "ammo": 30},
                {"kind": "awp", "position": [3.2, 0.88, 9.2], "ammo": 5},
                {"kind": "deagle", "position": [4.1, 0.88, 9.2], "ammo": 7},
            ],
            range_targets=range_targets_spec,
        ),
    }

    dust2_b_fps = {
        "total_waves": 4,
        "bot_nodes": ["target_proxy", "target_proxy_2", "target_proxy_3"],
        "bot_kill_msgs": ["KillBot1", "KillBot2", "KillBot3"],
        "respawn_wave_msg": "RespawnWave",
        "spawn_position": [0.0, 0.90, 11.5],
        "arena_bounds": [-12.8, 12.8, -15.2, 15.2],
        "jump_pads": [[-6.8, 0.25, 5.8], [6.8, 0.25, 5.8]],
        "medkit_pos": [-9.0, 0.90, 7.2],
        "shield_pos": [9.0, 0.90, 7.2],
        "boss_final_wave": False,
        **_common_cs_manifest_fields(
            initial_pickups=[{"kind": "deagle", "position": [1.8, 0.16, 9.0], "ammo": 7}],
        ),
    }

    dust2_mid_fps = {
        "total_waves": 5,
        "bot_nodes": ["target_proxy", "target_proxy_2", "target_proxy_3"],
        "bot_kill_msgs": ["KillBot1", "KillBot2", "KillBot3"],
        "respawn_wave_msg": "RespawnWave",
        "spawn_position": [0.0, 0.90, 11.5],
        "arena_bounds": [-12.8, 12.8, -15.2, 15.2],
        "jump_pads": [[-7.0, 0.25, 6.0], [7.0, 0.25, 6.0]],
        "medkit_pos": [-9.2, 0.90, 7.2],
        "shield_pos": [9.2, 0.90, 7.2],
        "boss_final_wave": True,
        **_common_cs_manifest_fields(
            initial_pickups=[{"kind": "awp", "position": [-1.8, 0.16, 9.0], "ammo": 5}],
        ),
    }

    game_json = {
        "project": "stages/dust2_long_a",
        "profile": "wave2",
        "backend": "av",
        "size": "1280x720",
        "title": "Dust2 Tactical Strike — Counter-Terrorist FPS",
        "game": "none",
        "hud": "fps",
        "projectile": {
            "body": "plasma_bolt",
            "speed": 34.0,
            "cooldown_seconds": 0.45,
        },
        "audio": {
            "fire": "assets/ion-pulse.wav",
            "secondary": "assets/plasma-pulse.wav",
            "hit": "assets/hit-tick.wav",
            "crit": "assets/crit-chime.wav",
            "reload": "assets/reload-click.wav",
            "damage": "assets/damage-thud.wav",
            "pickup": "assets/pickup-chime.wav",
            "enemy_fire": "assets/enemy-shot.wav",
            "victory": "assets/victory-fanfare.wav",
            "grenade": "assets/grenade-boom.wav",
            "knife": "assets/knife-slash.wav",
            "drop_weapon": "assets/weapon-drop.wav",
        },
        "fps": dust2_a_fps,
        "stages": [
            {
                "id": "dust2-long-a",
                "name": "Dust2: Long A",
                "difficulty": "Assault",
                "project": "stages/dust2_long_a",
                "fps": dust2_a_fps,
            },
            {
                "id": "shooting-range",
                "name": "CS Shooting Range",
                "difficulty": "Practice Range",
                "project": "stages/shooting_range",
                "fps": shooting_range_fps,
            },
            {
                "id": "dust2-b-tunnels",
                "name": "Dust2: B Tunnels",
                "difficulty": "Tactical",
                "project": "stages/dust2_b_tunnels",
                "fps": dust2_b_fps,
            },
            {
                "id": "dust2-citadel",
                "name": "Dust2: Mid Citadel",
                "difficulty": "Commander Raid",
                "project": "stages/dust2_citadel",
                "fps": dust2_mid_fps,
            },
        ],
    }
    (GAME_DIR / "game.json").write_text(json.dumps(game_json, indent=2) + "\n", encoding="utf-8")

    # Update showcase.json asset hashes & LICENSE.md (every file in assets/ MUST appear)
    asset_entries = [
        ("assets/ion-pulse.wav", "Original short tactical rifle shot SFX."),
        ("assets/plasma-pulse.wav", "Original synthesized heavy sniper rifle shot SFX."),
        ("assets/hit-tick.wav", "Original crisp hitmarker confirmation SFX."),
        ("assets/crit-chime.wav", "Original headshot/bullseye confirmation chime SFX."),
        ("assets/reload-click.wav", "Original mechanical magazine reload click SFX."),
        ("assets/damage-thud.wav", "Original armor hit impact thud SFX."),
        ("assets/pickup-chime.wav", "Original supply and weapon pickup chime SFX."),
        ("assets/enemy-shot.wav", "Original terrorist enemy return-fire SFX."),
        ("assets/victory-fanfare.wav", "Original round clear victory fanfare SFX."),
        ("assets/grenade-boom.wav", "Original HE frag grenade explosion SFX."),
        ("assets/knife-slash.wav", "Original tactical knife blade slash SFX."),
        ("assets/weapon-drop.wav", "Original metallic weapon drop clatter SFX."),
        ("assets/ion-spark.png", "Original muzzle/impact spark sprite."),
        ("assets/sentinel.glb", "Original Wave 2 parity tactical Sentinel mech."),
        ("assets/sentinel-heavy.glb", "Original Wave 2 parity heavy Juggernaut Sentinel mech."),
        ("assets/bastion-arena.glb", "Original Wave 2 parity Signal Bastion arena backdrop."),
        ("assets/foundry-arena.glb", "Original legacy Foundry Overpass industrial backdrop."),
        ("assets/citadel-arena.glb", "Original legacy Orbital Citadel backdrop."),
        ("assets/ct-police.glb", "Original Counter-Terrorist SWAT Police 3P operator model."),
        ("assets/terrorist.glb", "Original 8-joint skinned Desert Terrorist enemy with Idle, Patrol, and Stagger clips."),
        ("assets/terrorist-heavy.glb", "Original 8-joint skinned Terrorist Commander boss with Idle, Patrol, and Stagger clips."),
        ("assets/weapon-rifle.glb", "Original AK-47 carbine PBR model."),
        ("assets/weapon-awp.glb", "Original AWP magnum sniper PBR model."),
        ("assets/weapon-deagle.glb", "Original Desert Eagle sidearm PBR model."),
        ("assets/weapon-knife.glb", "Original tactical combat knife PBR model."),
        ("assets/range-target-static.glb", "Original static bullseye shooting range target."),
        ("assets/range-target-moving.glb", "Original dynamic moving shooting range target."),
        ("assets/dust2-long-a.glb", "Original Dust2 Long A & A-Site sandstone backdrop."),
        ("assets/dust2-b-tunnels.glb", "Original Dust2 B-Site & Upper Tunnels sandstone backdrop."),
        ("assets/dust2-citadel.glb", "Original Dust2 Mid Courtyard & twin minaret backdrop."),
        ("assets/shooting-range.glb", "Original sunlit CS shooting range canopy & berm backdrop."),
    ]
    showcase = json.loads((GAME_DIR / "showcase.json").read_text(encoding="utf-8"))
    showcase["assets"]["local_files"] = [
        {
            "path": rel,
            "license": "CC0-1.0",
            "sha256": sha256_file(GAME_DIR / rel),
            "origin": desc,
        }
        for rel, desc in asset_entries
    ]
    (GAME_DIR / "showcase.json").write_text(json.dumps(showcase, indent=2) + "\n", encoding="utf-8")

    (ASSETS_DIR / "LICENSE.md").write_text(
        "# Original art\n\n"
        "The files listed in the showcase manifest were created for this project and are dedicated to the public domain under CC0 1.0 Universal (SPDX: CC0-1.0).\n\n"
        "Regenerate these files from the repository root using `python tools/fps_arena_builder.py --emit-scene`.\n",
        encoding="utf-8",
    )
    print(f"Emitted 4 CS stages + {len(asset_entries)} CC0 assets under {GAME_DIR}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true", help="Emit Stage 1-3 scenes, assets, and manifests")
    args = parser.parse_args()
    if args.emit_scene:
        emit_assets_and_scenes()
    else:
        emit_assets_and_scenes()


if __name__ == "__main__":
    main()
