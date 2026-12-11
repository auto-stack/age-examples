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


def racer():
    glb = Glb()
    main_shell = list(shell([
        (-1.13, 0.49, -0.15, 0.16), (-0.90, 0.65, -0.22, 0.25),
        (-0.38, 0.68, -0.23, 0.26), (0.40, 0.66, -0.20, 0.21),
        (0.87, 0.59, -0.17, 0.14), (1.06, 0.44, -0.12, 0.08),
    ]))
    glass = list(shell([
        (-0.59, 0.42, 0.21, 0.25), (-0.32, 0.43, 0.24, 0.51),
        (0.22, 0.38, 0.21, 0.47), (0.54, 0.30, 0.17, 0.20),
    ]))
    trim = list(box((0, 0.35, -0.95), (1.29, 0.075, 0.29)))
    lamps = []
    for side in (-1, 1):
        trim.extend(box((side * 0.41, 0.255, -0.93), (0.055, 0.16, 0.12)))
        lamps.extend(box((side * 0.39, 0.035, 0.99), (0.25, 0.062, 0.07)))
        lamps.extend(box((side * 0.43, 0.05, -1.11), (0.21, 0.059, 0.05)))
    stripes = list(box((0.13, 0.188, 0.69), (0.095, 0.022, 0.27)))
    stripes.extend(box((-0.01, 0.188, 0.69), (0.07, 0.022, 0.27)))
    primitives, materials = [], []
    for name, geometry, rgb, metal, rough in (
        ("Coral shell", main_shell, [0.91, 0.135, 0.055], 0.52, 0.29),
        ("Midnight canopy", glass, [0.047, 0.152, 0.22], 0.61, 0.22),
        ("Carbon wing", trim, [0.043, 0.049, 0.065], 0.50, 0.39),
        ("Frost optics", lamps, [0.55, 0.92, 1.0], 0.24, 0.36),
        ("Ivory stripes", stripes, [0.96, 0.9, 0.69], 0.25, 0.41),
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
            "name": name, "pbrMetallicRoughness": {
                "baseColorFactor": [*rgb, 1], "metallicFactor": metal, "roughnessFactor": rough,
            },
        })
    return glb.dump({
        "scene": 0, "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "Coral Arrow", "mesh": 0}],
        "meshes": [{"name": "Coral Arrow", "primitives": primitives}],
        "materials": materials,
    })


def main():
    fps = GAMES / "arena_fps_bot" / "assets"
    rally = GAMES / "arcade_rally_3d" / "assets"
    for folder in (fps, rally):
        folder.mkdir(parents=True, exist_ok=True)
    (fps / "sentinel.glb").write_bytes(robot())
    (fps / "ion-spark.png").write_bytes(rgba_png(64, spark))
    write_audio(fps / "ion-pulse.wav", 0.19, ion_pulse)
    write_audio(fps / "plasma-pulse.wav", 0.35, plasma_pulse)
    (rally / "coastal-asphalt.png").write_bytes(rgba_png(64, asphalt))
    (rally / "coral-arrow.glb").write_bytes(racer())
    (rally / "grid-marking.png").write_bytes(rgba_png(64, checker))
    (rally / "throttle-flare.png").write_bytes(rgba_png(64, spark))
    (rally / "tire-dust.png").write_bytes(rgba_png(64, dust))
    write_audio(rally / "motor-loop.wav", 1.0, motor)


if __name__ == "__main__":
    main()
