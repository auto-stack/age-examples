#!/usr/bin/env python3
"""Procedural PBR CC0 Counter-Strike models, Dust2 backdrops, Shooting Range, and SFX."""

from __future__ import annotations

import math
import struct


def grenade_boom(t: float, index: int) -> float:
    noise = (((index * 97 ^ index * index * 53) % 257) - 128) / 128.0
    sub = math.exp(-t * 4.8) * math.sin(math.tau * (78.0 * t - 42.0 * t * t))
    crack = math.exp(-t * 14.0) * noise
    rumble = math.exp(-t * 3.2) * noise * 0.45
    return (1.0 - math.exp(-t * 400.0)) * (0.58 * sub + 0.34 * crack + 0.25 * rumble)


def knife_slash(t: float, index: int) -> float:
    noise = (((index * 131 ^ index * 43) % 251) - 125) / 125.0
    env = (1.0 - math.exp(-t * 600.0)) * math.exp(-t * 28.0)
    return env * (0.45 * noise + 0.42 * math.sin(math.tau * (1100.0 * t - 2600.0 * t * t)))


def weapon_drop(t: float, index: int) -> float:
    noise = (((index * 71 ^ index * 29) % 251) - 125) / 125.0
    b1 = math.exp(-((t - 0.015) ** 2) / 0.00014) * (0.65 * math.sin(math.tau * 390.0 * t) + 0.3 * noise)
    b2 = math.exp(-((t - 0.095) ** 2) / 0.00018) * (0.45 * math.sin(math.tau * 510.0 * t) + 0.25 * noise)
    return b1 + b2


def _build_unrigged_glb(glb_cls, box_fn, bevel_fn, name: str, parts: list[tuple[int, tuple, tuple, bool]], palette) -> bytes:
    glb = glb_cls()
    buckets: dict[int, list] = {}
    for slot, center, size, bevel in parts:
        gen = bevel_fn(center, size, bevel=0.12) if bevel else box_fn(center, size)
        buckets.setdefault(slot, []).extend(gen)

    primitives = []
    materials = []
    for slot, mat_spec in enumerate(palette):
        mat_name, rgba, metal, rough, emissive = mat_spec
        mat: dict = {
            "name": mat_name,
            "pbrMetallicRoughness": {
                "baseColorFactor": rgba,
                "metallicFactor": metal,
                "roughnessFactor": rough,
            },
        }
        if emissive is not None:
            mat["emissiveFactor"] = [max(0.0, min(1.0, float(c))) for c in emissive]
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
            "indices": glb.rows(
                [(i,) for i in range(len(tris))],
                "H" if len(tris) < 65536 else "I",
                "SCALAR",
                5123 if len(tris) < 65536 else 5125,
            ),
            "material": slot,
        })

    return glb.dump({
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": name, "mesh": 0}],
        "meshes": [{"name": name, "primitives": primitives}],
        "materials": materials,
    })


def build_ct_police_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Articulated CT SWAT Police operator facing -Z with feet at y=0."""
    palette = [
        ("CT Navy Uniform", [0.11, 0.19, 0.34, 1.0], 0.12, 0.64, None),
        ("Kevlar Vest & Helmet", [0.14, 0.16, 0.21, 1.0], 0.38, 0.45, None),
        ("Ballistic Visor", [0.14, 0.82, 0.96, 1.0], 0.15, 0.18, [0.10, 0.72, 0.95]),
        ("Gear Tan & Gloves", [0.68, 0.54, 0.42, 1.0], 0.05, 0.70, None),
    ]
    parts = [
        # Boots & Legs (feet at y=0.0)
        (1, (-0.15, 0.09, -0.04), (0.19, 0.18, 0.34), True),
        (1, (0.15, 0.09, -0.04), (0.19, 0.18, 0.34), True),
        (0, (-0.15, 0.45, 0.0), (0.20, 0.56, 0.22), True),
        (0, (0.15, 0.45, 0.0), (0.20, 0.56, 0.22), True),
        (1, (-0.15, 0.44, -0.11), (0.14, 0.13, 0.05), False),
        (1, (0.15, 0.44, -0.11), (0.14, 0.13, 0.05), False),
        # Belt & Holster
        (1, (0.0, 0.76, 0.0), (0.50, 0.12, 0.30), True),
        (1, (-0.26, 0.72, 0.0), (0.08, 0.14, 0.16), False),
        (1, (0.26, 0.72, 0.0), (0.08, 0.14, 0.16), False),
        # Torso & Kevlar Plate Carrier
        (0, (0.0, 1.06, 0.0), (0.50, 0.50, 0.30), True),
        (1, (0.0, 1.07, -0.02), (0.52, 0.42, 0.34), True),
        (1, (0.0, 1.02, -0.20), (0.34, 0.22, 0.07), False),
        (2, (0.0, 1.21, -0.205), (0.22, 0.06, 0.02), False),
        (1, (0.0, 1.08, 0.18), (0.36, 0.36, 0.12), True),
        # Arms (weapon-ready pose forward toward -Z)
        (0, (-0.33, 1.12, -0.06), (0.16, 0.32, 0.18), True),
        (3, (-0.28, 0.98, -0.22), (0.13, 0.13, 0.24), True),
        (0, (0.33, 1.12, -0.06), (0.16, 0.32, 0.18), True),
        (3, (0.28, 0.98, -0.22), (0.13, 0.13, 0.24), True),
        # Head, Balaclava & Tactical Helmet with Cyan Goggles facing -Z
        (3, (0.0, 1.44, 0.0), (0.28, 0.28, 0.28), True),
        (1, (0.0, 1.54, 0.02), (0.34, 0.20, 0.36), True),
        (1, (0.0, 1.48, 0.16), (0.32, 0.22, 0.08), True),
        (2, (0.0, 1.48, -0.155), (0.24, 0.08, 0.05), False),
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "CT Police", parts, palette)


def build_terrorist_glb(glb_cls, box_fn, bevel_fn, *, heavy: bool = False) -> bytes:
    """8-joint skinned Terrorist / Heavy Commander with Idle, Patrol, and Stagger clips."""
    glb = glb_cls()
    s = 1.22 if heavy else 1.0
    joints = (
        ("Core", None, (0.0, 0.99 * s, 0.0)),
        ("Optic", 0, (0.0, 0.56 * s, 0.0)),
        ("Left arm", 0, (-0.42 * s, 0.28 * s, 0.0)),
        ("Left tool", 2, (0.0, -0.32 * s, 0.0)),
        ("Right arm", 0, (0.42 * s, 0.28 * s, 0.0)),
        ("Right tool", 4, (0.0, -0.32 * s, 0.0)),
        ("Left leg", 0, (-0.19 * s, -0.24 * s, 0.0)),
        ("Right leg", 0, (0.19 * s, -0.24 * s, 0.0)),
    )
    nodes, world = [], []
    for index, (name, parent, offset) in enumerate(joints):
        nodes.append({"name": name, "translation": offset})
        world.append(offset if parent is None else tuple(a + b for a, b in zip(world[parent], offset)))
        if parent is not None:
            nodes[parent].setdefault("children", []).append(index)

    # 0=Jacket, 1=Cargo/Vest, 2=Bandana/Accent, 3=Charcoal Rifle/Boots
    parts = [
        # Torso + tactical chest rig + slung rifle
        (0, 0, (0.0, 0.12 * s, 0.0), (0.58 * s, 0.54 * s, 0.34 * s), True),
        (0, 1, (0.0, 0.10 * s, 0.18 * s), (0.42 * s, 0.28 * s, 0.08 * s), True),
        (0, 1, (0.0, -0.16 * s, 0.0), (0.48 * s, 0.16 * s, 0.29 * s), False),
        (0, 3, (0.0, 0.10 * s, 0.26 * s), (0.56 * s, 0.09 * s, 0.08 * s), False),
        (0, 2, (0.0, 0.26 * s, 0.22 * s), (0.18 * s, 0.08 * s, 0.05 * s), False),
        # Head + balaclava + bandana/goggles
        (1, 3, (0.0, 0.06 * s, 0.0), (0.34 * s, 0.32 * s, 0.32 * s), True),
        (1, 2, (0.0, 0.13 * s, 0.01 * s), (0.36 * s, 0.11 * s, 0.34 * s), False),
        (1, 2, (0.0, 0.05 * s, 0.17 * s), (0.24 * s, 0.07 * s, 0.04 * s), False),
        # Arms & hands
        (2, 0, (-0.03 * s, -0.05 * s, 0.0), (0.20 * s, 0.28 * s, 0.22 * s), True),
        (3, 3, (0.0, -0.10 * s, 0.14 * s), (0.15 * s, 0.22 * s, 0.30 * s), True),
        (4, 0, (0.03 * s, -0.05 * s, 0.0), (0.20 * s, 0.28 * s, 0.22 * s), True),
        (5, 3, (0.0, -0.10 * s, 0.14 * s), (0.15 * s, 0.22 * s, 0.30 * s), True),
        # Legs + boots
        (6, 1, (0.0, -0.22 * s, 0.0), (0.22 * s, 0.50 * s, 0.24 * s), True),
        (6, 3, (0.0, -0.62 * s, 0.08 * s), (0.24 * s, 0.18 * s, 0.38 * s), True),
        (7, 1, (0.0, -0.22 * s, 0.0), (0.22 * s, 0.50 * s, 0.24 * s), True),
        (7, 3, (0.0, -0.62 * s, 0.08 * s), (0.24 * s, 0.18 * s, 0.38 * s), True),
    ]
    if heavy:
        parts.extend([
            (0, 1, (0.0, 0.16 * s, -0.22 * s), (0.34 * s, 0.36 * s, 0.16 * s), True),
            (0, 2, (0.0, 0.24 * s, -0.31 * s), (0.16 * s, 0.12 * s, 0.04 * s), False),
            (2, 1, (-0.06 * s, 0.14 * s, 0.0), (0.24 * s, 0.18 * s, 0.30 * s), True),
            (4, 1, (0.06 * s, 0.14 * s, 0.0), (0.24 * s, 0.18 * s, 0.30 * s), True),
        ])

    primitives = []
    for material in range(4):
        vertices = []
        for joint, slot, offset, size, bevel in parts:
            if slot != material:
                continue
            center = tuple(a + b for a, b in zip(world[joint], offset))
            gen = bevel_fn(center, size) if bevel else box_fn(center, size)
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
        "name": "Terrorist rig",
        "inverseBindMatrices": inverse_bind,
        "skeleton": 0,
        "joints": list(range(len(joints))),
    }]
    mesh_name = "Terrorist Commander" if heavy else "Desert Terrorist"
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
        clip("Idle", 2.2, [(1, 1, (0.0, 0.16, 0.0, -0.16, 0.0)), (2, 0, (0.0, -0.10, 0.0, 0.10, 0.0))]),
        clip("Patrol", 0.9, [
            (2, 0, (0.0, 0.32, 0.0, -0.32, 0.0)),
            (4, 0, (0.0, -0.32, 0.0, 0.32, 0.0)),
            (6, 0, (0.0, -0.28, 0.0, 0.28, 0.0)),
            (7, 0, (0.0, 0.28, 0.0, -0.28, 0.0)),
        ]),
        clip("Stagger", 0.45, [(0, 0, (0.0, -0.30, -0.15, 0.06, 0.0))]),
    ]

    if heavy:
        colors = [
            ("Commander Armor", [0.46, 0.13, 0.12, 1.0], 0.32, 0.52, None),
            ("Obsidian Rig", [0.16, 0.17, 0.20, 1.0], 0.40, 0.48, None),
            ("Red Visor", [0.95, 0.22, 0.12, 1.0], 0.08, 0.24, [1.6, 0.35, 0.12]),
            ("Gunmetal Frame", [0.06, 0.07, 0.09, 1.0], 0.62, 0.46, None),
        ]
    else:
        colors = [
            ("Desert Olive", [0.56, 0.46, 0.30, 1.0], 0.10, 0.72, None),
            ("Cargo Khaki", [0.24, 0.26, 0.21, 1.0], 0.14, 0.68, None),
            ("Crimson Bandana", [0.80, 0.16, 0.14, 1.0], 0.08, 0.52, [0.9, 0.12, 0.10]),
            ("Charcoal Gear", [0.07, 0.08, 0.10, 1.0], 0.56, 0.48, None),
        ]

    materials = [
        {
            "name": mname,
            "pbrMetallicRoughness": {"baseColorFactor": rgba, "metallicFactor": metal, "roughnessFactor": rough},
        }
        for mname, rgba, metal, rough, _em in colors
    ]

    return glb.dump({
        "scene": 0,
        "scenes": [{"nodes": [0, len(joints)]}],
        "nodes": nodes,
        "skins": skins,
        "meshes": [{"name": mesh_name, "primitives": primitives}],
        "materials": materials,
        "animations": animations,
    })


def build_weapon_rifle_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """AK-47 Carbine pointing along -Z."""
    palette = [
        ("Steel Receiver", [0.14, 0.16, 0.20, 1.0], 0.80, 0.32, None),
        ("Walnut Wood", [0.46, 0.23, 0.11, 1.0], 0.05, 0.66, None),
        ("Bakelite Mag", [0.58, 0.24, 0.11, 1.0], 0.12, 0.48, None),
        ("Sight Tip", [0.15, 0.90, 0.45, 1.0], 0.10, 0.25, [0.2, 1.1, 0.4]),
    ]
    parts = [
        (0, (0.0, 0.0, -0.05), (0.055, 0.068, 0.34), True),     # receiver
        (0, (0.0, 0.014, -0.44), (0.024, 0.024, 0.46), False),  # barrel
        (0, (0.0, 0.036, -0.32), (0.022, 0.020, 0.22), False),  # gas tube
        (0, (0.0, 0.055, -0.58), (0.014, 0.032, 0.022), False), # front sight post
        (3, (0.0, 0.068, -0.58), (0.008, 0.010, 0.014), False), # glowing sight dot
        (0, (0.0, 0.048, 0.06), (0.022, 0.018, 0.040), False),  # rear sight
        (1, (0.0, -0.025, 0.24), (0.046, 0.088, 0.24), True),   # stock
        (1, (0.0, -0.004, -0.28), (0.050, 0.054, 0.18), True),  # handguard
        (1, (0.0, -0.072, 0.06), (0.038, 0.095, 0.048), True),  # pistol grip
        (2, (0.0, -0.105, -0.11), (0.038, 0.145, 0.068), True), # magazine
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "AK47", parts, palette)


def build_weapon_awp_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """AWP Magnum Sniper pointing along -Z."""
    palette = [
        ("AWP Olive Chassis", [0.18, 0.29, 0.17, 1.0], 0.20, 0.56, None),
        ("Fluted Steel Barrel", [0.10, 0.12, 0.15, 1.0], 0.85, 0.28, None),
        ("Optic Lens", [0.16, 0.76, 0.96, 1.0], 0.20, 0.15, [0.15, 0.85, 1.15]),
    ]
    parts = [
        (0, (0.0, -0.01, 0.02), (0.060, 0.080, 0.48), True),    # chassis
        (0, (0.0, -0.02, 0.30), (0.052, 0.095, 0.24), True),    # stock
        (1, (0.0, 0.022, -0.48), (0.028, 0.028, 0.58), False),  # long barrel
        (1, (0.0, 0.022, -0.78), (0.042, 0.038, 0.075), True),  # muzzle brake
        (1, (0.0, 0.078, -0.06), (0.044, 0.044, 0.30), True),   # scope body
        (1, (0.0, 0.046, -0.02), (0.028, 0.030, 0.04), False),  # scope ring 1
        (1, (0.0, 0.046, -0.14), (0.028, 0.030, 0.04), False),  # scope ring 2
        (2, (0.0, 0.078, -0.215), (0.032, 0.032, 0.015), False),
        (1, (0.0, -0.085, -0.10), (0.042, 0.085, 0.072), True), # magazine
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "AWP", parts, palette)


def build_weapon_deagle_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Desert Eagle sidearm pointing along -Z."""
    palette = [
        ("Brushed Chrome", [0.74, 0.77, 0.82, 1.0], 0.88, 0.24, None),
        ("Polymer Grip", [0.09, 0.10, 0.12, 1.0], 0.25, 0.68, None),
        ("Tritium Sight", [0.22, 0.96, 0.52, 1.0], 0.10, 0.20, [0.2, 1.2, 0.4]),
    ]
    parts = [
        (0, (0.0, 0.02, -0.09), (0.046, 0.052, 0.28), True),     # heavy slide
        (0, (0.0, -0.015, -0.05), (0.042, 0.028, 0.22), False), # lower frame
        (1, (0.0, -0.075, 0.02), (0.038, 0.110, 0.058), True),  # grip
        (2, (0.0, 0.052, -0.21), (0.010, 0.012, 0.016), False), # front sight
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Deagle", parts, palette)


def build_weapon_knife_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Tactical combat knife pointing along -Z."""
    palette = [
        ("Tempered Steel", [0.78, 0.82, 0.88, 1.0], 0.90, 0.22, None),
        ("Wrapped Grip", [0.11, 0.13, 0.16, 1.0], 0.30, 0.65, None),
    ]
    parts = [
        (0, (0.0, 0.008, -0.15), (0.012, 0.042, 0.22), True),   # blade
        (0, (0.0, 0.016, -0.27), (0.008, 0.024, 0.06), False),  # point
        (1, (0.0, 0.0, -0.03), (0.042, 0.072, 0.018), True),    # crossguard
        (1, (0.0, 0.0, 0.05), (0.028, 0.036, 0.13), True),      # grip
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Knife", parts, palette)


def build_he_grenade_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """HE Frag Grenade."""
    palette = [
        ("Olive Shell", [0.22, 0.31, 0.18, 1.0], 0.25, 0.56, None),
        ("Warning Stripe", [0.88, 0.24, 0.14, 1.0], 0.15, 0.40, [0.8, 0.18, 0.10]),
        ("Steel Fuse", [0.64, 0.68, 0.72, 1.0], 0.85, 0.28, None),
    ]
    parts = [
        (0, (0.0, 0.0, 0.0), (0.11, 0.14, 0.11), True),
        (1, (0.0, 0.02, 0.0), (0.116, 0.025, 0.116), False),
        (2, (0.0, 0.09, 0.0), (0.045, 0.045, 0.045), False),
        (2, (0.042, 0.04, 0.0), (0.018, 0.11, 0.028), False),
    ]
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "HE Grenade", parts, palette)


def build_range_target_glb(glb_cls, box_fn, bevel_fn, *, moving: bool = False) -> bytes:
    """Shooting range humanoid target with high-contrast concentric bullseye (feet at y=0, facing +Z)."""
    palette = [
        ("Stand Frame", [0.20, 0.22, 0.25, 1.0], 0.60, 0.45, None),
        ("Target Board", [0.90, 0.86, 0.78, 1.0] if not moving else [0.96, 0.68, 0.16, 1.0], 0.08, 0.62, None),
        ("Silhouette Dark", [0.12, 0.14, 0.18, 1.0], 0.12, 0.72, None),
        ("Bullseye Crimson", [0.92, 0.16, 0.16, 1.0], 0.10, 0.35, [0.95, 0.12, 0.12]),
    ]
    parts = [
        (0, (0.0, 0.05, 0.0), (0.85, 0.10, 0.62), True),        # base stand
        (0, (0.0, 0.48, -0.02), (0.12, 0.82, 0.12), False),     # post
        # Torso silhouette
        (1, (0.0, 1.02, 0.0), (0.76, 0.78, 0.09), True),
        (2, (0.0, 1.04, 0.048), (0.52, 0.56, 0.02), False),
        (3, (0.0, 1.06, 0.062), (0.24, 0.26, 0.02), False),     # chest bullseye
        # Head silhouette
        (1, (0.0, 1.54, 0.0), (0.34, 0.34, 0.09), True),
        (2, (0.0, 1.54, 0.048), (0.24, 0.24, 0.02), False),
        (3, (0.0, 1.54, 0.062), (0.12, 0.12, 0.02), False),     # head bullseye
    ]
    if moving:
        parts.extend([
            (0, (-0.34, 0.05, 0.22), (0.14, 0.12, 0.14), False),
            (0, (0.34, 0.05, 0.22), (0.14, 0.12, 0.14), False),
        ])
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Range Target", parts, palette)


def build_dust2_long_a_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Dust2 Long A, A-Site colonnade, sandstone arches & desert minaret skyline."""
    palette = [
        ("Dust2 Sandstone", [0.76, 0.63, 0.45, 1.0], 0.04, 0.84, None),
        ("Weathered Trim", [0.56, 0.44, 0.30, 1.0], 0.06, 0.80, None),
        ("Timber Pergola", [0.38, 0.25, 0.14, 1.0], 0.04, 0.78, None),
        ("Distant Skyline", [0.64, 0.53, 0.39, 1.0], 0.02, 0.90, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    # Overhead market pergola beams above A-Approach / Long
    for z in (-10.0, -3.5, 3.0, 9.5):
        parts.append((1, (-13.2, 4.8, z), (0.9, 5.2, 0.9), True))
        parts.append((1, (13.2, 4.8, z), (0.9, 5.2, 0.9), True))
        parts.append((2, (0.0, 7.2, z), (26.4, 0.45, 0.55), True))
    # Sandstone parapet arches along west & north A-site skyline
    for x in (-10.0, -4.5, 1.0, 6.5):
        parts.append((0, (x, 5.6, -15.8), (2.2, 3.2, 1.1), True))
        parts.append((1, (x, 7.3, -15.8), (2.6, 0.45, 1.3), True))
    # Iconic Dust2 Minaret Tower beyond A-site
    parts.append((0, (-22.0, 9.0, -28.0), (5.5, 22.0, 5.5), True))
    parts.append((1, (-22.0, 20.5, -28.0), (6.4, 1.1, 6.4), True))
    parts.append((0, (-22.0, 23.0, -28.0), (3.6, 4.5, 3.6), True))
    # Distant desert city skyline blocks
    for x, z, h, w in (
        (-34.0, -36.0, 16.0, 9.0), (-8.0, -42.0, 19.0, 11.0),
        (16.0, -38.0, 22.0, 8.5), (32.0, -28.0, 15.0, 8.0),
        (-36.0, -6.0, 14.0, 7.5), (36.0, -4.0, 16.0, 7.5),
    ):
        parts.append((3, (x, h * 0.5 - 2.0, z), (w, h, w), True))
        parts.append((1, (x, h - 2.2, z), (w + 0.6, 0.55, w + 0.6), False))
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Dust2 Long A", parts, palette)


def build_dust2_b_tunnels_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Dust2 B-Site courtyard, Upper Tunnels archway & B-Window rafters."""
    palette = [
        ("Fortress Sandstone", [0.70, 0.57, 0.41, 1.0], 0.04, 0.84, None),
        ("Tunnel Stone", [0.46, 0.40, 0.33, 1.0], 0.08, 0.80, None),
        ("B-Site Timber", [0.34, 0.22, 0.13, 1.0], 0.05, 0.76, None),
        ("Desert Tower", [0.58, 0.48, 0.36, 1.0], 0.02, 0.88, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    # Upper Tunnels archway canopy along west flank
    for z in (-8.0, -2.0, 4.0):
        parts.append((1, (-11.0, 3.8, z), (4.8, 0.6, 1.1), True))
        parts.append((1, (-13.0, 2.2, z), (0.9, 3.6, 1.1), True))
    # Overhead B-site wooden rafters
    for z in (-11.0, -4.5, 2.0, 8.5):
        parts.append((2, (0.0, 7.4, z), (26.5, 0.48, 0.55), True))
    # B-Window frame trim on east wall
    parts.append((0, (12.8, 5.4, -6.0), (1.4, 2.2, 5.2), True))
    # Distant desert fortress skyline
    for x, z, h, w in ((-28.0, -34.0, 18.0, 9.0), (0.0, -40.0, 24.0, 12.0), (28.0, -34.0, 19.0, 9.0)):
        parts.append((3, (x, h * 0.5 - 2.0, z), (w, h, w), True))
        parts.append((1, (x, h - 2.2, z), (w + 0.8, 0.6, w + 0.8), False))
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Dust2 B Tunnels", parts, palette)


def build_dust2_citadel_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Dust2 Mid Courtyard, Twin Balconies & Minaret Skyline."""
    palette = [
        ("Sunlit Sandstone", [0.78, 0.64, 0.46, 1.0], 0.05, 0.82, None),
        ("Mid Arch Stone", [0.50, 0.39, 0.28, 1.0], 0.08, 0.78, None),
        ("Timber Beam", [0.36, 0.23, 0.13, 1.0], 0.05, 0.76, None),
        ("Sunset Citadel", [0.56, 0.44, 0.34, 1.0], 0.04, 0.88, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    for z in (-11.5, -4.5, 2.5, 9.5):
        parts.append((1, (-13.4, 5.2, z), (1.0, 6.0, 1.0), True))
        parts.append((1, (13.4, 5.2, z), (1.0, 6.0, 1.0), True))
        parts.append((2, (0.0, 8.0, z), (27.4, 0.55, 0.65), True))
    # Mid arch lintel over double doors
    parts.append((0, (0.0, 4.6, 1.5), (9.5, 1.6, 1.4), True))
    # Distant twin minarets
    for x in (-24.0, 24.0):
        parts.append((3, (x, 12.0, -38.0), (6.5, 28.0, 6.5), True))
        parts.append((1, (x, 26.5, -38.0), (7.4, 1.2, 7.4), True))
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Dust2 Citadel", parts, palette)


def build_shooting_range_glb(glb_cls, box_fn, bevel_fn) -> bytes:
    """Sunlit tactical CS Shooting Range overhead canopy, distance posts, and berm."""
    palette = [
        ("Range Concrete", [0.62, 0.56, 0.48, 1.0], 0.06, 0.82, None),
        ("Range Timber", [0.40, 0.27, 0.16, 1.0], 0.05, 0.74, None),
        ("Safety Stripe", [0.94, 0.58, 0.12, 1.0], 0.12, 0.42, [0.45, 0.22, 0.04]),
        ("Target Rail", [0.22, 0.25, 0.30, 1.0], 0.72, 0.36, None),
    ]
    parts: list[tuple[int, tuple, tuple, bool]] = []
    # Firing booth shade canopy over player line (z = 6..13)
    for x in (-10.0, -3.5, 3.5, 10.0):
        parts.append((1, (x, 2.4, 11.5), (0.35, 4.8, 0.35), True))
        parts.append((1, (x, 2.4, 6.5), (0.35, 4.8, 0.35), True))
    parts.append((1, (0.0, 4.85, 9.0), (22.0, 0.28, 6.2), True))
    parts.append((2, (0.0, 4.65, 6.0), (21.6, 0.12, 0.20), False))
    # Target rail tracks on floor
    parts.append((3, (-3.0, 0.04, -6.5), (6.8, 0.08, 0.26), False))
    parts.append((3, (3.5, 0.04, -10.5), (7.6, 0.08, 0.26), False))
    # Lane distance markers along side walls
    for z in (0.0, -6.5, -13.0):
        parts.append((2, (-11.6, 1.6, z), (0.25, 0.32, 1.4), False))
        parts.append((2, (11.6, 1.6, z), (0.25, 0.32, 1.4), False))
    # Backstop desert ridge beyond north wall
    parts.append((0, (0.0, 5.5, -24.0), (36.0, 11.0, 5.0), True))
    return _build_unrigged_glb(glb_cls, box_fn, bevel_fn, "Shooting Range", parts, palette)
