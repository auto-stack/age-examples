"""Generate the original CC0-1.0 GLB and PNG assets for W2-3 offline."""

import argparse
import json
import math
from pathlib import Path
import struct
import zlib


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def sprite(path, style):
    size = 48
    rows = bytearray()
    for iy in range(size):
        rows.append(0)
        for ix in range(size):
            x = (2 * ix + 1) / size - 1
            y = (2 * iy + 1) / size - 1
            radius = math.hypot(x, y)
            falloff = max(0.0, 1.0 - radius)
            if style == "star":
                lobes = max(0.0, math.cos(4 * math.atan2(y, x)))
                alpha = falloff**2 + falloff * lobes**8 * 0.52
            elif style == "halo":
                alpha = falloff**2.4 * 1.15
            else:
                opacity = 0.68 + 0.18 * math.cos(14 * x + 10 * y) * math.cos(8 * x - 13 * y)
                alpha = falloff**1.6 * opacity
            rows.extend((255, 255, 255, round(255 * min(1, alpha))))
    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header)
                     + png_chunk(b"IDAT", zlib.compress(rows, 9)) + png_chunk(b"IEND", b""))


class Glb:
    def __init__(self):
        self.buffer = bytearray()
        self.views = []
        self.accessors = []

    def accessor(self, items, shape, component="f", bounds=False):
        width = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[shape]
        kind = {"f": 5126, "B": 5121, "H": 5123}[component]
        self.buffer.extend(bytes((-len(self.buffer)) % 4))
        start = len(self.buffer)
        for item in items:
            self.buffer.extend(struct.pack("<" + component * width, *item))
        view = len(self.views)
        self.views.append({"buffer": 0, "byteOffset": start, "byteLength": len(self.buffer) - start})
        column = {"bufferView": view, "componentType": kind, "count": len(items), "type": shape}
        if bounds:
            column.update(min=[min(row[i] for row in items) for i in range(width)],
                          max=[max(row[i] for row in items) for i in range(width)])
        index = len(self.accessors)
        self.accessors.append(column)
        return index

    def save(self, path, document):
        document.update(asset={"version": "2.0", "generator": "AGE original CC0 probe generator"},
                        buffers=[{"byteLength": len(self.buffer)}], bufferViews=self.views,
                        accessors=self.accessors)
        payload = json.dumps(document, ensure_ascii=True, separators=(",", ":")).encode()
        payload += b" " * ((-len(payload)) % 4)
        raw = self.buffer + bytes((-len(self.buffer)) % 4)
        path.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(payload) + len(raw))
                         + struct.pack("<I4s", len(payload), b"JSON") + payload
                         + struct.pack("<I4s", len(raw), b"BIN\0") + raw)


FACES = (
    ((1, 0, 0), ((1, -1, 1), (1, -1, -1), (1, 1, -1), (1, 1, 1))),
    ((-1, 0, 0), ((-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1))),
    ((0, 1, 0), ((-1, 1, 1), (1, 1, 1), (1, 1, -1), (-1, 1, -1))),
    ((0, -1, 0), ((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1))),
    ((0, 0, 1), ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))),
    ((0, 0, -1), ((1, -1, -1), (-1, -1, -1), (-1, 1, -1), (1, 1, -1))),
)


def make_rig(path, robot):
    glb = Glb()
    joints = [
        ("Hips", None, (0., 1.03, 0.)),
        ("Chest", 0, (0., .39, 0.)),
        ("Head", 1, (0., .39, 0.)),
        ("LeftArm", 1, (-.38, .16, 0.)),
        ("RightArm", 1, (.38, .16, 0.)),
        ("LeftThigh", 0, (-.15, -.05, 0.)),
        ("RightThigh", 0, (.15, -.05, 0.)),
        ("LeftShin", 5, (0., -.47, 0.)),
        ("RightShin", 6, (0., -.47, 0.)),
    ]
    nodes = [{"name": "Sparring Robot" if robot else "Survey Pilot", "mesh": 0, "skin": 0}]
    origins = []
    inverse_binds = []
    for index, (name, parent, local) in enumerate(joints):
        origin = local if parent is None else tuple(a + b for a, b in zip(origins[parent], local))
        origins.append(origin)
        x, y, z = origin
        inverse_binds.append((1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1))
        nodes.append({"name": name, "translation": list(local)})
        if parent is not None:
            nodes[parent + 1].setdefault("children", []).append(index + 1)

    positions = []
    normals = []
    joint_ids = []
    morph = []
    indices = [[], [], []]

    def part(joint, local, radius, material, morph_strength=0.0):
        origin = origins[joint]
        for normal, corners in FACES:
            base = len(positions)
            for corner in corners:
                positions.append(tuple(p + q + r * k for p, q, r, k in zip(origin, local, radius, corner)))
                normals.append(normal)
                joint_ids.append((joint, 0, 0, 0))
                morph.append((corner[0] * morph_strength, max(0, corner[1]) * morph_strength,
                              max(0, corner[2]) * morph_strength * .7))
            indices[material].extend((base, base + 1, base + 2, base, base + 2, base + 3))

    part(0, (0., .025, 0.), (.23, .13, .15), 0)
    part(1, (0., -.07, 0.), (.27, .23, .16), 0, .060 if robot else 0.)
    part(1, (0., -.06, .179), (.15, .11, .032), 1, .060 if robot else 0.)
    part(2, (0., .04, 0.), (.17, .17, .145), 0, .13 if robot else 0.)
    part(2, (0., .065, .154), (.136, .052, .025), 1, .13 if robot else 0.)
    for joint in (3, 4):
        part(joint, (0., -.135, 0.), (.083, .196, .089), 0)
        part(joint, (0., -.36, 0.), (.068, .085, .076), 2)
    for joint in (5, 6):
        part(joint, (0., -.205, 0.), (.091, .255, .10), 0)
    for joint in (7, 8):
        part(joint, (0., -.186, 0.), (.075, .21, .082), 2)
        part(joint, (0., -.435, .065), (.095, .06, .158), 0)

    weight = (1., 0., 0., 0.)
    attributes = {"POSITION": glb.accessor(positions, "VEC3", bounds=True),
                  "NORMAL": glb.accessor(normals, "VEC3"),
                  "JOINTS_0": glb.accessor(joint_ids, "VEC4", "B"),
                  "WEIGHTS_0": glb.accessor([weight] * len(positions), "VEC4")}
    target = {"POSITION": glb.accessor(morph, "VEC3", bounds=True)} if robot else None
    meshes = []
    for material, faces in enumerate(indices):
        mesh = {"attributes": attributes, "indices": glb.accessor([(index,) for index in faces], "SCALAR", "H"),
                "material": material}
        if target is not None:
            mesh["targets"] = [target]
        meshes.append(mesh)

    clips = []
    for name, duration, amplitude in (("Idle", 1.6, .075), ("Walk", 1.0, .53), ("Run", .66, .97)):
        times = glb.accessor([(duration * i / 4,) for i in range(5)], "SCALAR", bounds=True)
        samplers = []
        channels = []
        for joint, direction, multiplier in ((3, -1, .7), (4, 1, .7), (5, 1, 1.), (6, -1, 1.),
                                             (7, -1, .46), (8, 1, .46)):
            rotation = [(math.sin(angle / 2), 0., 0., math.cos(angle / 2))
                        for angle in (0., amplitude * direction * multiplier, 0., -amplitude * direction * multiplier, 0.)]
            sampler = len(samplers)
            samplers.append({"input": times, "output": glb.accessor(rotation, "VEC4"), "interpolation": "LINEAR"})
            channels.append({"sampler": sampler, "target": {"node": joint + 1, "path": "rotation"}})
        clips.append({"name": name, "samplers": samplers, "channels": channels})

    colors = ((.15, .25, .43, 1.), (.1, .92, .56, 1.), (.28, .37, .48, 1.)) if robot else (
        (.08, .43, .63, 1.), (.95, .62, .14, 1.), (.13, .2, .3, 1.))
    materials = [{"pbrMetallicRoughness": {"baseColorFactor": color, "metallicFactor": .16,
                                            "roughnessFactor": .56}} for color in colors]
    mesh = {"primitives": meshes}
    if robot:
        mesh.update(weights=[0.0], extras={"targetNames": ["Expansion"]})
    glb.save(path, {"scene": 0, "scenes": [{"nodes": [0, 1]}], "nodes": nodes, "meshes": [mesh],
                    "skins": [{"skeleton": 1, "joints": list(range(1, len(nodes))),
                               "inverseBindMatrices": glb.accessor(inverse_binds, "MAT4")}],
                    "materials": materials, "animations": clips})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out", required=True, type=Path)
    output = cli.parse_args().out
    output.mkdir(parents=True, exist_ok=True)
    for style in ("star", "halo", "smoke"):
        sprite(output / f"{style}.png", style)
    make_rig(output / "survey-pilot.glb", robot=False)
    make_rig(output / "sparring-robot.glb", robot=True)
