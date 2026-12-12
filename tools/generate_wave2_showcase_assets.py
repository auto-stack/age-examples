#!/usr/bin/env python3
"""Generate the original offline art used by the two Wave 2 games."""

from __future__ import annotations

import json
import math
import struct
import wave
import zlib
from pathlib import Path

GAMES = Path(__file__).resolve().parents[1] / "showcases" / "ai-3d-games"


def rgba_png(size, pixel):
    def chunk(tag, payload):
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


def spark(x, y):
    u, v = (x - 31.5) / 31.5, (y - 31.5) / 31.5
    center = max(0, 1 - math.hypot(u, v)) ** 1.7
    rays = max(0, 1 - max(abs(u), abs(v))) * math.exp(-20 * min(abs(u), abs(v)))
    return 255, 241, 193, round(255 * min(1, 0.8 * center + 0.52 * rays))


def dust(x, y):
    u, v = (x - 31.5) / 31.5, (y - 31.5) / 31.5
    grains = ((x * 73 + y * 149 + x * y * 17) % 41) / 120
    falloff = max(0, 1 - math.hypot(u, v)) ** 1.3
    return 255, 238, 214, round(255 * falloff * (0.57 + grains))


def asphalt(x, y):
    value = 67 + ((x * 79 ^ y * 151 ^ x * y * 13) % 24)
    return value, value + 4, value + 12, 255


def checker(x, y):
    return (239, 249, 252, 255) if (x // 16 + y // 16) % 2 == 0 else (33, 49, 70, 255)


def write_audio(path, duration, waveform):
    rate = 24_000
    with wave.open(str(path), "wb") as stream:
        stream.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        stream.writeframes(b"".join(
            struct.pack("<h", round(waveform(index / rate, index) * 30_000))
            for index in range(round(duration * rate))
        ))


def motor(t, _index):
    return sum(amplitude * math.sin(math.tau * frequency * t) for frequency, amplitude in
               ((46, 0.43), (92, 0.22), (138, 0.12), (184, 0.07), (276, 0.035)))


def ion_pulse(t, index):
    noise = (((index * 79 ^ index * index * 137) % 257) - 128) / 128
    return (1 - math.exp(-t * 850)) * math.exp(-t * 23) * (
        0.46 * math.sin(math.tau * (210 * t - 470 * t * t))
        + 0.25 * math.sin(math.tau * (590 * t - 870 * t * t))
        + 0.22 * noise * math.exp(-t * 33)
    )


def plasma_pulse(t, _index):
    return (1 - math.exp(-t * 110)) * math.exp(-t * 13) * (
        0.39 * math.sin(math.tau * (350 * t + 335 * t * t))
        + 0.31 * math.sin(math.tau * (830 * t - 510 * t * t))
    )


class Glb:
    def __init__(self):
        self.binary = bytearray()
        self.views = []
        self.accessors = []

    def rows(self, rows, word, kind, component, bounds=False):
        self.binary.extend(bytes((-len(self.binary)) % 4))
        offset = len(self.binary)
        data = b"".join(struct.pack("<" + word * len(row), *row) for row in rows)
        self.binary.extend(data)
        self.views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(data)})
        entry = {"bufferView": len(self.views) - 1, "componentType": component, "count": len(rows), "type": kind}
        if bounds:
            values = list(zip(*rows))
            entry["min"] = [min(column) for column in values]
            entry["max"] = [max(column) for column in values]
        self.accessors.append(entry)
        return len(self.accessors) - 1

    def dump(self, scene):
        self.binary.extend(bytes((-len(self.binary)) % 4))
        scene.update({
            "asset": {"version": "2.0", "generator": "AGE Wave 2 original art"},
            "accessors": self.accessors,
            "bufferViews": self.views,
            "buffers": [{"byteLength": len(self.binary)}],
        })
        doc = json.dumps(scene, separators=(",", ":")).encode("utf-8")
        doc += b" " * ((-len(doc)) % 4)
        chunks = struct.pack("<I4s", len(doc), b"JSON") + doc
        chunks += struct.pack("<I4s", len(self.binary), b"BIN\0") + self.binary
        return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def box(center, size):
    points = [
        tuple(center[i] + sign[i] * size[i] / 2 for i in range(3))
        for sign in ((-1, -1, -1), (1, -1, -1), (-1, 1, -1), (1, 1, -1),
                     (-1, -1, 1), (1, -1, 1), (-1, 1, 1), (1, 1, 1))
    ]
    for corners, normal in (
        ((0, 2, 3, 1), (0, 0, -1)), ((4, 5, 7, 6), (0, 0, 1)),
        ((0, 4, 6, 2), (-1, 0, 0)), ((1, 3, 7, 5), (1, 0, 0)),
        ((0, 1, 5, 4), (0, -1, 0)), ((2, 6, 7, 3), (0, 1, 0)),
    ):
        for index in (0, 1, 2, 0, 2, 3):
            yield points[corners[index]], normal


def robot():
    glb = Glb()
    joints = (
        ("Core", None, (0, 0.99, 0)), ("Optic", 0, (0, 0.57, 0)),
        ("Left arm", 0, (-0.44, 0.32, 0)), ("Left tool", 2, (0, -0.34, 0)),
        ("Right arm", 0, (0.44, 0.32, 0)), ("Right tool", 4, (0, -0.34, 0)),
        ("Left leg", 0, (-0.21, -0.23, 0)), ("Right leg", 0, (0.21, -0.23, 0)),
    )
    nodes, world = [], []
    for index, (name, parent, offset) in enumerate(joints):
        nodes.append({"name": name, "translation": offset})
        world.append(offset if parent is None else tuple(a + b for a, b in zip(world[parent], offset)))
        if parent is not None:
            nodes[parent].setdefault("children", []).append(index)
    parts = (
        (0, 0, (0, 0.17, 0), (0.69, 0.53, 0.39)),
        (0, 1, (0, 0.12, 0.23), (0.45, 0.29, 0.09)),
        (0, 2, (0, 0.12, 0.288), (0.22, 0.064, 0.035)),
        (0, 3, (0, -0.14, 0), (0.51, 0.18, 0.30)),
        (1, 0, (0, 0.08, 0), (0.45, 0.32, 0.31)),
        (1, 3, (0, 0.08, 0.17), (0.33, 0.13, 0.055)),
        (1, 2, (-0.083, 0.08, 0.205), (0.105, 0.056, 0.025)),
        (1, 2, (0.083, 0.08, 0.205), (0.105, 0.056, 0.025)),
        (1, 1, (0.18, 0.25, 0.025), (0.045, 0.18, 0.047)),
        (2, 1, (-0.031, -0.075, 0), (0.245, 0.25, 0.31)),
        (3, 3, (-0.012, -0.09, 0.095), (0.18, 0.30, 0.37)),
        (3, 2, (-0.012, -0.09, 0.292), (0.11, 0.12, 0.033)),
        (4, 1, (0.031, -0.075, 0), (0.245, 0.25, 0.31)),
        (5, 3, (0.012, -0.09, 0.095), (0.18, 0.30, 0.37)),
        (5, 2, (0.012, -0.09, 0.292), (0.11, 0.12, 0.033)),
        (6, 0, (0, -0.21, 0), (0.24, 0.49, 0.26)),
        (6, 3, (0, -0.65, 0.10), (0.29, 0.18, 0.46)),
        (7, 0, (0, -0.21, 0), (0.24, 0.49, 0.26)),
        (7, 3, (0, -0.65, 0.10), (0.29, 0.18, 0.46)),
    )
    primitives = []
    for material in range(4):
        vertices = []
        for joint, slot, offset, size in parts:
            if slot == material:
                center = tuple(a + b for a, b in zip(world[joint], offset))
                vertices.extend((p, n, (joint, 0, 0, 0)) for p, n in box(center, size))
        positions, normals, joint_ids = map(list, zip(*vertices))
        primitives.append({
            "attributes": {
                "POSITION": glb.rows(positions, "f", "VEC3", 5126, bounds=True),
                "NORMAL": glb.rows(normals, "f", "VEC3", 5126),
                "JOINTS_0": glb.rows(joint_ids, "H", "VEC4", 5123),
                "WEIGHTS_0": glb.rows([(1, 0, 0, 0)] * len(vertices), "f", "VEC4", 5126),
            },
            "indices": glb.rows([(i,) for i in range(len(vertices))], "H", "SCALAR", 5123),
            "material": material,
        })
    inverse_bind = glb.rows(
        [(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1) for x, y, z in world],
        "f", "MAT4", 5126,
    )
    skins = [{"name": "Sentinel rig", "inverseBindMatrices": inverse_bind, "skeleton": 0, "joints": list(range(len(joints)))}]
    nodes.append({"name": "Harbor sentinel", "mesh": 0, "skin": 0})

    def clip(name, duration, tracks):
        times = glb.rows([(t * duration / 4,) for t in range(5)], "f", "SCALAR", 5126, bounds=True)
        channels, samplers = [], []
        for joint, axis, angles in tracks:
            rotations = [
                tuple(math.sin(value / 2) if i == axis else 0 for i in range(3)) + (math.cos(value / 2),)
                for value in angles
            ]
            out = glb.rows(rotations, "f", "VEC4", 5126)
            channels.append({"sampler": len(samplers), "target": {"node": joint, "path": "rotation"}})
            samplers.append({"input": times, "output": out, "interpolation": "LINEAR"})
        return {"name": name, "channels": channels, "samplers": samplers}

    animations = [
        clip("Idle", 2.4, [(1, 1, (0, 0.17, 0, -0.17, 0)), (2, 0, (0, -0.1, 0, 0.1, 0))]),
        clip("Patrol", 1.0, [
            (2, 0, (0, 0.34, 0, -0.34, 0)), (4, 0, (0, -0.34, 0, 0.34, 0)),
            (6, 0, (0, -0.28, 0, 0.28, 0)), (7, 0, (0, 0.28, 0, -0.28, 0)),
        ]),
        clip("Stagger", 0.48, [(0, 0, (0, -0.33, -0.17, 0.06, 0)), (1, 2, (0, 0.24, -0.12, 0.05, 0))]),
    ]
    colors = [
        ("Cobalt ceramics", [0.027, 0.19, 0.36, 1], 0.48, 0.39),
        ("Amber plates", [0.8, 0.28, 0.045, 1], 0.42, 0.42),
        ("Ion light", [0.03, 0.77, 0.64, 1], 0.08, 0.26),
        ("Graphite frame", [0.044, 0.063, 0.093, 1], 0.63, 0.5),
    ]
    materials = []
    for name, rgba, metal, rough in colors:
        material = {
            "name": name,
            "pbrMetallicRoughness": {"baseColorFactor": rgba, "metallicFactor": metal, "roughnessFactor": rough},
        }
        materials.append(material)
    return glb.dump({
        "scene": 0, "scenes": [{"nodes": [0, len(joints)]}], "nodes": nodes, "skins": skins,
        "meshes": [{"name": "Harbor sentinel", "primitives": primitives}],
        "materials": materials, "animations": animations,
    })


def shell(sections):
    """Connect chamfered cross-sections in local vehicle coordinates."""
    rings = []
    for z, width, bottom, top in sections:
        rings.append([
            (x * width, bottom + y * (top - bottom), z)
            for x, y in ((-0.76, 0), (0.76, 0), (1, 0.27), (1, 0.73),
                         (0.75, 1), (-0.75, 1), (-1, 0.73), (-1, 0.27))
        ])

    def triangle(a, b, c):
        u, v = [b[i] - a[i] for i in range(3)], [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        length = math.hypot(*n)
        if length > 0:
            normal = tuple(value / length for value in n)
            for point in (a, b, c):
                yield point, normal

    for current, nxt in zip(rings, rings[1:]):
        for i, a in enumerate(current):
            side = (i + 1) % len(current)
            yield from triangle(a, nxt[side], current[side])
            yield from triangle(a, nxt[i], nxt[side])
    for i in range(1, len(rings[0]) - 1):
        yield from triangle(rings[0][0], rings[0][i + 1], rings[0][i])
        yield from triangle(rings[-1][0], rings[-1][i], rings[-1][i + 1])


def drift_spark_png(x, y):
    u, v = (x - 63.5) / 63.5, (y - 63.5) / 63.5
    core = max(0.0, 1.0 - math.hypot(u * 1.4, v * 0.85)) ** 1.4
    streak = math.exp(-16.0 * abs(u)) * max(0.0, 1.0 - abs(v))
    val = min(1.0, 0.9 * core + 0.75 * streak)
    return 255, 198, 86, round(255 * val)


def asphalt_hires(x, y):
    grain = ((x * 79 ^ y * 151 ^ x * y * 13) % 24) - 12
    stripe = 0
    if x < 12 or x >= 244:
        return 228, 232, 236, 255
    if 124 <= x <= 132 and (y // 32) % 2 == 0:
        stripe = 148
    base = 56 + grain
    return (
        min(255, max(0, base + stripe)),
        min(255, max(0, base + 4 + stripe)),
        min(255, max(0, base + 12 + (stripe // 2))),
        255,
    )


def checker_hires(x, y):
    return (242, 249, 252, 255) if (x // 32 + y // 32) % 2 == 0 else (28, 44, 66, 255)


def dust_hires(x, y):
    u, v = (x - 63.5) / 63.5, (y - 63.5) / 63.5
    grains = ((x * 73 + y * 149 + x * y * 17) % 41) / 120
    falloff = max(0, 1 - math.hypot(u, v)) ** 1.3
    return 255, 240, 220, round(255 * falloff * (0.58 + grains))


def spark_hires(x, y):
    u, v = (x - 63.5) / 63.5, (y - 63.5) / 63.5
    center = max(0, 1 - math.hypot(u, v)) ** 1.65
    rays = max(0, 1 - max(abs(u), abs(v))) * math.exp(-18 * min(abs(u), abs(v)))
    return 185, 244, 255, round(255 * min(1, 0.85 * center + 0.55 * rays))


def drift_loop_wave(t, index):
    # Seamless phase-aligned tire screech loop over 1.0s
    noise = (((index * 97 ^ index * index * 53) % 257) - 128) / 128.0
    squeal = (
        0.38 * math.sin(math.tau * 740.0 * t)
        + 0.24 * math.sin(math.tau * 1110.0 * t + 0.4)
        + 0.14 * math.sin(math.tau * 1480.0 * t)
    )
    return 0.65 * squeal + 0.25 * noise


def boost_burst_wave(t, index):
    noise = (((index * 71 ^ index * index * 113) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 45.0)) * math.exp(-t * 3.4)
    sweep = math.sin(math.tau * (160.0 * t + 420.0 * t * t))
    return env * (0.62 * sweep + 0.35 * noise)


def countdown_beep_wave(t, _index):
    env = (1.0 - math.exp(-t * 180.0)) * math.exp(-t * 12.0)
    return env * (0.72 * math.sin(math.tau * 523.25 * t) + 0.20 * math.sin(math.tau * 1046.5 * t))


def checkpoint_chime_wave(t, _index):
    freq = 659.25 if t < 0.10 else 880.0
    env = (1.0 - math.exp(-t * 140.0)) * math.exp(-t * 7.5)
    return env * (0.65 * math.sin(math.tau * freq * t) + 0.25 * math.sin(math.tau * freq * 2.0 * t))


def wall_thud_wave(t, index):
    noise = (((index * 89 ^ index * index * 193) % 257) - 128) / 128.0
    env = (1.0 - math.exp(-t * 320.0)) * math.exp(-t * 19.0)
    return env * (0.70 * math.sin(math.tau * (120.0 * t - 180.0 * t * t)) + 0.30 * noise)


def finish_fanfare_wave(t, _index):
    notes = (523.25, 659.25, 783.99, 1046.50)
    idx = min(3, int(t / 0.14))
    local_t = t - idx * 0.14
    freq = notes[idx]
    env = (1.0 - math.exp(-local_t * 110.0)) * math.exp(-t * 2.6)
    return env * (0.60 * math.sin(math.tau * freq * t) + 0.25 * math.sin(math.tau * freq * 1.5 * t))


def racer_livery(body_name, body_rgb, stripe_rgb, accent_name="Stripes"):
    glb = Glb()
    main_shell = list(shell([
        (-1.18, 0.50, -0.15, 0.18), (-0.92, 0.68, -0.22, 0.27),
        (-0.36, 0.72, -0.23, 0.28), (0.42, 0.69, -0.20, 0.23),
        (0.92, 0.61, -0.17, 0.15), (1.12, 0.45, -0.12, 0.09),
    ]))
    # Wheel arch flares & front splitter
    trim = list(box((0, 0.38, -0.98), (1.38, 0.08, 0.31)))
    trim.extend(box((0, -0.15, 1.04), (1.16, 0.055, 0.22)))
    trim.extend(box((0, -0.14, -1.10), (1.12, 0.07, 0.16)))
    glass = list(shell([
        (-0.62, 0.44, 0.22, 0.26), (-0.32, 0.45, 0.25, 0.53),
        (0.24, 0.40, 0.22, 0.49), (0.58, 0.32, 0.18, 0.21),
    ]))
    headlights = []
    taillights = []
    for side in (-1, 1):
        trim.extend(box((side * 0.44, 0.27, -0.96), (0.06, 0.18, 0.13)))
        trim.extend(box((side * 0.67, -0.05, 0.72), (0.09, 0.15, 0.42)))
        trim.extend(box((side * 0.67, -0.04, -0.74), (0.09, 0.16, 0.44)))
        trim.extend(box((side * 0.24, -0.11, -1.16), (0.11, 0.08, 0.12)))
        headlights.extend(box((side * 0.40, 0.035, 1.05), (0.28, 0.065, 0.08)))
        taillights.extend(box((side * 0.44, 0.065, -1.16), (0.26, 0.068, 0.06)))
    stripes = list(box((0.14, 0.235, 0.66), (0.10, 0.024, 0.62)))
    stripes.extend(box((-0.14, 0.235, 0.66), (0.10, 0.024, 0.62)))
    stripes.extend(box((0.0, 0.275, -0.68), (0.22, 0.024, 0.36)))
    primitives, materials = [], []
    for name, geometry, rgb, metal, rough in (
        (body_name, main_shell, body_rgb, 0.58, 0.24),
        ("Midnight canopy", glass, [0.05, 0.16, 0.24], 0.65, 0.18),
        ("Carbon aero", trim, [0.045, 0.052, 0.068], 0.52, 0.36),
        ("Frost LED headlights", headlights, [0.78, 0.97, 1.0], 0.15, 0.22),
        ("Ruby brake lights", taillights, [0.98, 0.14, 0.16], 0.15, 0.22),
        (accent_name, stripes, stripe_rgb, 0.28, 0.35),
    ):
        positions, normals = map(list, zip(*geometry))
        primitives.append({
            "attributes": {
                "POSITION": glb.rows(positions, "f", "VEC3", 5126, bounds=True),
                "NORMAL": glb.rows(normals, "f", "VEC3", 5126),
            },
            "indices": glb.rows([(i,) for i in range(len(geometry))], "H", "SCALAR", 5123),
            "material": len(materials),
        })
        materials.append({
            "name": name,
            "pbrMetallicRoughness": {
                "baseColorFactor": [*rgb, 1],
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        })
    return glb.dump({
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": body_name, "mesh": 0}],
        "meshes": [{"name": body_name, "primitives": primitives}],
        "materials": materials,
    })


def racer():
    from rally_gt_builder import build_gt_supercar_glb
    return build_gt_supercar_glb(
        Glb, "Coral Arrow", [0.94, 0.16, 0.08], [0.97, 0.93, 0.78], "Ivory stripes", include_wheels=False
    )


def main():
    from rally_gt_builder import (
        build_coast_circuit_glb,
        build_coast_scenery_glb,
        build_gt_supercar_glb,
        build_wheel_glb,
        verify_circuit_geometry,
    )

    fps = GAMES / "arena_fps_bot" / "assets"
    rally = GAMES / "arcade_rally_3d" / "assets"
    for folder in (fps, rally):
        folder.mkdir(parents=True, exist_ok=True)
    (fps / "sentinel.glb").write_bytes(robot())
    (fps / "ion-spark.png").write_bytes(rgba_png(64, spark))
    write_audio(fps / "ion-pulse.wav", 0.19, ion_pulse)
    write_audio(fps / "plasma-pulse.wav", 0.35, plasma_pulse)

    total_len, min_r, max_slope = verify_circuit_geometry()
    print(f"Verified circuit: lap={total_len:.1f}m, min_radius={min_r:.1f}m, max_slope={max_slope:.1f}deg")

    # Remove superseded discrete road texture if present (tarmac is embedded in coast-circuit.glb)
    old_asphalt = rally / "coastal-asphalt.png"
    if old_asphalt.is_file():
        old_asphalt.unlink()

    (rally / "coast-circuit.glb").write_bytes(build_coast_circuit_glb(Glb))
    (rally / "coast-scenery.glb").write_bytes(build_coast_scenery_glb(Glb))
    (rally / "wheel.glb").write_bytes(build_wheel_glb(Glb))
    (rally / "coral-arrow.glb").write_bytes(racer())
    (rally / "rival-azure.glb").write_bytes(
        build_gt_supercar_glb(
            Glb, "Azure Rival", [0.10, 0.56, 0.96], [0.95, 0.98, 1.0], "White stripes", include_wheels=True
        )
    )
    (rally / "rival-gold.glb").write_bytes(
        build_gt_supercar_glb(
            Glb, "Gold Rival", [0.98, 0.74, 0.10], [0.14, 0.18, 0.24], "Carbon stripes", include_wheels=True
        )
    )
    (rally / "rival-emerald.glb").write_bytes(
        build_gt_supercar_glb(
            Glb, "Emerald Rival", [0.10, 0.80, 0.54], [0.90, 0.98, 0.42], "Lime stripes", include_wheels=True
        )
    )
    (rally / "grid-marking.png").write_bytes(rgba_png(256, checker_hires))
    (rally / "throttle-flare.png").write_bytes(rgba_png(128, spark_hires))
    (rally / "tire-dust.png").write_bytes(rgba_png(128, dust_hires))
    (rally / "drift-spark.png").write_bytes(rgba_png(128, drift_spark_png))
    write_audio(rally / "motor-loop.wav", 1.0, motor)
    write_audio(rally / "drift-loop.wav", 1.0, drift_loop_wave)
    write_audio(rally / "boost-burst.wav", 0.52, boost_burst_wave)
    write_audio(rally / "countdown-beep.wav", 0.22, countdown_beep_wave)
    write_audio(rally / "checkpoint-chime.wav", 0.32, checkpoint_chime_wave)
    write_audio(rally / "wall-thud.wav", 0.20, wall_thud_wave)
    write_audio(rally / "finish-fanfare.wav", 0.75, finish_fanfare_wave)


if __name__ == "__main__":
    main()
