"""World Tour biome tracks, scenery GLB builders, and atmosphere presets."""

from __future__ import annotations

import math

from .mesh import MeshPart, dump_parts_glb
from .spline import sample_circuit_spline

# Stage 4: Dune Sea (Desert, 8 cars)
# Long flat grid/boost straight along x=0, z=-72..48, sweeping across terraced dunes & mesas.
DUNE_SEA_CONTROL_POINTS = [
    (0.0, 0.4, -72.0),
    (0.0, 0.4, -34.0),
    (0.0, 0.4, 6.0),
    (0.0, 0.5, 48.0),
    (28.0, 3.2, 118.0),
    (96.0, 9.5, 168.0),
    (194.0, 14.0, 178.0),
    (278.0, 8.2, 132.0),
    (318.0, 2.8, 42.0),
    (286.0, 5.4, -56.0),
    (204.0, 10.6, -138.0),
    (108.0, 6.0, -158.0),
    (32.0, 1.4, -128.0),
]

# Stage 5: Neon Metropolis (Neon City, 10 cars)
# Wide urban expressway with 128m start straight along x=0, z=-76..52 for 10-car grid.
NEON_METROPOLIS_CONTROL_POINTS = [
    (0.0, 0.4, -76.0),
    (0.0, 0.4, -40.0),
    (0.0, 0.4, 6.0),
    (0.0, 0.5, 52.0),
    (22.0, 2.2, 124.0),
    (92.0, 7.6, 176.0),
    (186.0, 15.2, 172.0),
    (264.0, 11.4, 104.0),
    (288.0, 3.8, 12.0),
    (254.0, 1.8, -86.0),
    (176.0, 6.2, -154.0),
    (86.0, 3.4, -162.0),
    (20.0, 0.8, -130.0),
]

# Stage 6: Verdant Plains (Plains, 7 cars)
# Rolling highland meadows and lakeside sweepers.
VERDANT_PLAINS_CONTROL_POINTS = [
    (0.0, 0.5, -70.0),
    (0.0, 0.5, -30.0),
    (0.0, 0.5, 6.0),
    (0.0, 0.6, 46.0),
    (34.0, 4.0, 116.0),
    (112.0, 11.8, 154.0),
    (206.0, 12.6, 122.0),
    (266.0, 5.4, 44.0),
    (274.0, 1.4, -48.0),
    (212.0, 6.8, -132.0),
    (122.0, 9.4, -152.0),
    (36.0, 3.2, -124.0),
]

# Stage 7: Sky Isles (High-altitude floating circuit y=34..57, 5 cars)
SKY_ISLES_CONTROL_POINTS = [
    (0.0, 34.0, -68.0),
    (0.0, 34.0, -24.0),
    (0.0, 34.0, 4.0),
    (0.0, 34.2, 44.0),
    (28.0, 38.0, 112.0),
    (96.0, 47.5, 158.0),
    (184.0, 56.5, 146.0),
    (254.0, 53.0, 74.0),
    (268.0, 44.0, -18.0),
    (220.0, 38.0, -106.0),
    (128.0, 41.0, -144.0),
    (44.0, 36.2, -134.0),
    (8.0, 34.4, -106.0),
]


BIOME_ATMOSPHERES = {
    "desert": {
        "sky": {
            "sun_direction": (0.62, 0.54, 0.28),
            "turbidity": 3.4,
            "rayleigh": 1.35,
            "mie_coefficient": 0.008,
            "mie_directional_g": 0.82,
            "exposure": 1.18,
        },
        "env": {
            "name": "desert_sky",
            "intensity": 1.05,
            "sky_color": (0.48, 0.72, 0.96),
            "horizon_color": (0.98, 0.84, 0.62),
            "ground_color": (0.58, 0.42, 0.24),
        },
        "hemi": {
            "sky_color": (0.86, 0.88, 0.96),
            "ground_color": (0.64, 0.46, 0.26),
            "energy": 0.92,
        },
        "sun": {
            "direction": (0.56, 0.74, 0.36),
            "color": (1.0, 0.90, 0.72),
            "energy": 2.05,
        },
        "fog": {"color": (0.92, 0.80, 0.64), "near": 200.0, "far": 520.0},
        "postfx": {"exposure": 1.04, "bloom_base": 0.14, "bloom_threshold": 0.92, "bloom_radius": 0.46},
        "ground": {
            "name": "desert_sand",
            "pos": (140.0, -2.6, 12.0),
            "size": (980.0, 0.40, 980.0),
            "color": (0.84, 0.64, 0.38),
            "metallic": 0.04,
            "roughness": 0.92,
        },
        "dust_color": (0.92, 0.76, 0.50),
    },
    "neon_city": {
        "sky": {
            "sun_direction": (-0.34, 0.14, -0.88),
            "turbidity": 3.8,
            "rayleigh": 2.4,
            "mie_coefficient": 0.006,
            "mie_directional_g": 0.84,
            "exposure": 0.86,
        },
        "env": {
            "name": "neon_dusk",
            "intensity": 0.76,
            "sky_color": (0.10, 0.14, 0.32),
            "horizon_color": (0.28, 0.18, 0.44),
            "ground_color": (0.06, 0.07, 0.12),
        },
        "hemi": {
            "sky_color": (0.34, 0.48, 0.84),
            "ground_color": (0.16, 0.12, 0.24),
            "energy": 0.86,
        },
        "sun": {
            "direction": (0.42, 0.78, 0.38),
            "color": (0.86, 0.90, 1.0),
            "energy": 1.45,
        },
        "fog": {"color": (0.12, 0.14, 0.28), "near": 175.0, "far": 460.0},
        "postfx": {"exposure": 1.10, "bloom_base": 0.22, "bloom_threshold": 0.84, "bloom_radius": 0.54},
        "ground": {
            "name": "city_plaza",
            "pos": (135.0, -2.8, 8.0),
            "size": (960.0, 0.40, 960.0),
            "color": (0.07, 0.08, 0.13),
            "metallic": 0.28,
            "roughness": 0.42,
        },
        "dust_color": (0.46, 0.74, 0.94),
    },
    "plains": {
        "sky": {
            "sun_direction": (0.46, 0.76, 0.22),
            "turbidity": 1.8,
            "rayleigh": 1.8,
            "mie_coefficient": 0.004,
            "mie_directional_g": 0.76,
            "exposure": 1.12,
        },
        "env": {
            "name": "plains_sky",
            "intensity": 1.05,
            "sky_color": (0.32, 0.66, 0.96),
            "horizon_color": (0.78, 0.90, 0.88),
            "ground_color": (0.24, 0.44, 0.22),
        },
        "hemi": {
            "sky_color": (0.68, 0.86, 1.0),
            "ground_color": (0.28, 0.48, 0.24),
            "energy": 0.95,
        },
        "sun": {
            "direction": (0.48, 0.82, 0.32),
            "color": (1.0, 0.95, 0.84),
            "energy": 1.85,
        },
        "fog": {"color": (0.66, 0.84, 0.88), "near": 210.0, "far": 520.0},
        "postfx": {"exposure": 1.00, "bloom_base": 0.12, "bloom_threshold": 0.92, "bloom_radius": 0.44},
        "ground": {
            "name": "meadow_floor",
            "pos": (130.0, -2.5, 4.0),
            "size": (940.0, 0.40, 940.0),
            "color": (0.20, 0.46, 0.20),
            "metallic": 0.04,
            "roughness": 0.88,
        },
        "dust_color": (0.64, 0.56, 0.42),
    },
    "sky_isles": {
        "sky": {
            "sun_direction": (0.52, 0.68, 0.30),
            "turbidity": 1.6,
            "rayleigh": 1.65,
            "mie_coefficient": 0.003,
            "mie_directional_g": 0.78,
            "exposure": 1.18,
        },
        "env": {
            "name": "cloud_sanctum",
            "intensity": 1.12,
            "sky_color": (0.14, 0.50, 0.94),
            "horizon_color": (0.62, 0.84, 0.98),
            "ground_color": (0.34, 0.58, 0.84),
        },
        "hemi": {
            "sky_color": (0.72, 0.88, 1.0),
            "ground_color": (0.62, 0.76, 0.92),
            "energy": 1.04,
        },
        "sun": {
            "direction": (0.50, 0.82, 0.34),
            "color": (1.0, 0.96, 0.86),
            "energy": 1.92,
        },
        "fog": {"color": (0.56, 0.78, 0.96), "near": 260.0, "far": 640.0},
        "postfx": {"exposure": 1.02, "bloom_base": 0.16, "bloom_threshold": 0.90, "bloom_radius": 0.48},
        "ground": {
            "name": "cloud_sea",
            "pos": (125.0, -8.0, 8.0),
            "size": (1100.0, 0.50, 1100.0),
            "color": (0.64, 0.80, 0.94),
            "metallic": 0.05,
            "roughness": 0.72,
        },
        "dust_color": (0.82, 0.92, 0.98),
    },
}


def _track_clearance(frames, half_width: float):
    """Return helper checking whether an XZ point is safely clear of track deck."""
    min_d2 = (half_width + 7.5) ** 2

    def is_clear(px: float, pz: float) -> bool:
        return all((f[0][0] - px) ** 2 + (f[0][2] - pz) ** 2 >= min_d2 for f in frames)

    return is_clear


def build_desert_scenery_glb(glb_cls) -> bytes:
    """Dune Sea desert scenery: sandstone mesas, stepped dunes, cacti, solar masts."""
    frames = sample_circuit_spline(120, DUNE_SEA_CONTROL_POINTS)
    is_clear = _track_clearance(frames, 8.8)

    sandstone = MeshPart(0)
    terracotta = MeshPart(1)
    dune = MeshPart(2)
    cactus = MeshPart(3)
    solar_dark = MeshPart(4)
    steel = MeshPart(5)
    parts = [sandstone, terracotta, dune, cactus, solar_dark, steel]

    # Monumental desert mesas outside and inside the loop
    mesas = [
        (132.0, 32.0, 26.0, 36.0, 0.25),
        (170.0, -24.0, 22.0, 28.0, -0.40),
        (-68.0, 82.0, 34.0, 44.0, 0.52),
        (368.0, 152.0, 38.0, 48.0, -0.22),
        (356.0, -88.0, 30.0, 34.0, 0.35),
        (148.0, 232.0, 34.0, 38.0, 0.14),
        (94.0, -218.0, 32.0, 40.0, -0.30),
    ]
    for mx, mz, w, h, ry in mesas:
        if not is_clear(mx, mz):
            continue
        sandstone.add_flat_box((mx, h * 0.26 - 2.6, mz), (w, h * 0.54, w * 0.86), ry=ry)
        terracotta.add_flat_box((mx + 1.2, h * 0.64 - 2.6, mz - 0.8), (w * 0.68, h * 0.34, w * 0.62), ry=ry + 0.12)
        sandstone.add_flat_box((mx - 0.6, h * 0.90 - 2.6, mz + 0.5), (w * 0.42, h * 0.20, w * 0.40), ry=ry - 0.08)

    # Sweeping dune ridges and saguaro clusters along the straight & curves
    for i in range(0, len(frames), 6):
        pos, fwd, right, _, _, _ = frames[i]
        yaw = math.atan2(fwd[0], fwd[2])
        for side in (-1.0, 1.0):
            dx = pos[0] + right[0] * side * 26.0
            dz = pos[2] + right[2] * side * 26.0
            if is_clear(dx, dz):
                dune.add_flat_box((dx, pos[1] - 1.2, dz), (16.0, 3.6, 22.0), rx=0.14 * side, ry=yaw + 0.2)
            cx = pos[0] + right[0] * side * 16.5
            cz = pos[2] + right[2] * side * 16.5
            if i % 12 == 0 and is_clear(cx, cz):
                base_y = max(pos[1] - 1.8, -2.4)
                cactus.add_tube_segment((cx, base_y, cz), (cx, base_y + 4.8, cz), 0.36, 0.28, sides=8)
                cactus.add_tube_segment((cx, base_y + 2.5, cz), (cx + right[0] * 1.1, base_y + 3.8, cz + right[2] * 1.1), 0.22, 0.18, sides=7)
            if i % 18 == 6 and is_clear(dx, dz):
                by = max(pos[1] - 1.6, -2.4)
                steel.add_tube_segment((dx, by, dz), (dx, by + 6.4, dz), 0.28, 0.22, sides=8)
                solar_dark.add_flat_box((dx, by + 6.6, dz), (4.8, 0.22, 3.2), rx=0.45, ry=yaw)

    materials = [
        {"name": "Desert Sandstone",  "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.48, 0.28, 1], "metallicFactor": 0.04, "roughnessFactor": 0.88}},
        {"name": "Canyon Terracotta", "pbrMetallicRoughness": {"baseColorFactor": [0.64, 0.30, 0.18, 1], "metallicFactor": 0.05, "roughnessFactor": 0.86}},
        {"name": "Golden Dune Sand",  "pbrMetallicRoughness": {"baseColorFactor": [0.88, 0.70, 0.42, 1], "metallicFactor": 0.02, "roughnessFactor": 0.92}},
        {"name": "Saguaro Cactus",    "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.50, 0.24, 1], "metallicFactor": 0.02, "roughnessFactor": 0.76}},
        {"name": "Solar Collector",   "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.16, 0.30, 1], "metallicFactor": 0.72, "roughnessFactor": 0.22}},
        {"name": "Outpost Steel",     "pbrMetallicRoughness": {"baseColorFactor": [0.68, 0.72, 0.76, 1], "metallicFactor": 0.78, "roughnessFactor": 0.34}},
    ]
    return dump_parts_glb(glb_cls, "Dune Sea Scenery", parts, materials)


def build_neon_city_scenery_glb(glb_cls) -> bytes:
    """Neon Metropolis scenery: glass skyscrapers with emissive cyan/magenta/gold strips."""
    frames = sample_circuit_spline(120, NEON_METROPOLIS_CONTROL_POINTS)
    is_clear = _track_clearance(frames, 9.2)

    tower_dark = MeshPart(0)
    tower_slate = MeshPart(1)
    neon_cyan = MeshPart(2)
    neon_magenta = MeshPart(3)
    neon_amber = MeshPart(4)
    spire_chrome = MeshPart(5)
    parts = [tower_dark, tower_slate, neon_cyan, neon_magenta, neon_amber, spire_chrome]

    # City blocks inside and flanking the urban loop
    towers = [
        (124.0, 26.0, 24.0, 24.0, 74.0, 0),
        (168.0, -34.0, 22.0, 28.0, 92.0, 1),
        (96.0, -68.0, 20.0, 20.0, 56.0, 2),
        (194.0, 72.0, 26.0, 22.0, 64.0, 0),
        (-56.0, 28.0, 24.0, 26.0, 82.0, 1),
        (-62.0, 118.0, 28.0, 24.0, 68.0, 0),
        (-58.0, -78.0, 24.0, 24.0, 62.0, 2),
        (338.0, 86.0, 28.0, 28.0, 96.0, 0),
        (344.0, -24.0, 26.0, 24.0, 78.0, 1),
        (146.0, 228.0, 30.0, 24.0, 86.0, 2),
        (144.0, -214.0, 28.0, 26.0, 72.0, 0),
    ]
    strips = (neon_cyan, neon_magenta, neon_amber)
    for tx, tz, w, d, h, ci in towers:
        if not is_clear(tx, tz):
            continue
        tower_dark.add_flat_box((tx, h * 0.36 - 2.8, tz), (w, h * 0.72, d))
        tower_slate.add_flat_box((tx, h * 0.84 - 2.8, tz), (w * 0.74, h * 0.24, d * 0.74))
        spire_chrome.add_tube_segment((tx, h * 0.96 - 2.8, tz), (tx, h * 1.14 - 2.8, tz), 0.45, 0.14, sides=8)
        strip_part = strips[ci % 3]
        alt_part = strips[(ci + 1) % 3]
        for band_y in (h * 0.28, h * 0.56, h * 0.88):
            strip_part.add_flat_box((tx, band_y - 2.8, tz), (w + 0.55, 0.95, d + 0.55))
        alt_part.add_flat_box((tx, h * 0.96 - 2.8, tz), (w * 0.78, 0.85, d * 0.78))

    # Neon street light gantries hugging outer road shoulders
    for i in range(0, len(frames), 8):
        pos, fwd, right, up, _, _ = frames[i]
        yaw = math.atan2(fwd[0], fwd[2])
        accent = neon_cyan if (i // 8) % 2 == 0 else neon_magenta
        for side in (-1.0, 1.0):
            px = pos[0] + right[0] * side * 12.2
            pz = pos[2] + right[2] * side * 12.2
            if not is_clear(px, pz):
                continue
            by = pos[1] - 0.5
            spire_chrome.add_tube_segment((px, by, pz), (px, by + 6.8, pz), 0.22, 0.18, sides=8)
            accent.add_flat_box(
                (px - right[0] * side * 1.1, by + 6.6, pz - right[2] * side * 1.1),
                (2.6, 0.28, 0.55),
                ry=yaw,
            )

    materials = [
        {"name": "Obsidian Tower",   "pbrMetallicRoughness": {"baseColorFactor": [0.09, 0.11, 0.17, 1], "metallicFactor": 0.42, "roughnessFactor": 0.36}},
        {"name": "Slate Penthouse",  "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.20, 0.30, 1], "metallicFactor": 0.54, "roughnessFactor": 0.30}},
        {"name": "Neon Cyan Strip",  "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.94, 1.00, 1], "metallicFactor": 0.10, "roughnessFactor": 0.18}, "emissiveFactor": [0.10, 0.88, 1.00]},
        {"name": "Neon Rose Strip",  "pbrMetallicRoughness": {"baseColorFactor": [1.00, 0.20, 0.68, 1], "metallicFactor": 0.10, "roughnessFactor": 0.18}, "emissiveFactor": [0.96, 0.16, 0.62]},
        {"name": "Neon Amber Strip", "pbrMetallicRoughness": {"baseColorFactor": [1.00, 0.74, 0.14, 1], "metallicFactor": 0.10, "roughnessFactor": 0.18}, "emissiveFactor": [0.94, 0.64, 0.10]},
        {"name": "Skyline Chrome",   "pbrMetallicRoughness": {"baseColorFactor": [0.70, 0.76, 0.86, 1], "metallicFactor": 0.86, "roughnessFactor": 0.22}},
    ]
    return dump_parts_glb(glb_cls, "Neon Metropolis Scenery", parts, materials)


def build_plains_scenery_glb(glb_cls) -> bytes:
    """Verdant Plains scenery: rolling hills, azure lake, windmills, pine groves."""
    frames = sample_circuit_spline(120, VERDANT_PLAINS_CONTROL_POINTS)
    is_clear = _track_clearance(frames, 8.6)

    meadow = MeshPart(0)
    limestone = MeshPart(1)
    pine = MeshPart(2)
    timber = MeshPart(3)
    windmill_wall = MeshPart(4)
    windmill_roof = MeshPart(5)
    lake = MeshPart(6)
    parts = [meadow, limestone, pine, timber, windmill_wall, windmill_roof, lake]

    # Lakeside centerpiece inside the loop
    if is_clear(146.0, 2.0):
        lake.add_flat_box((146.0, -2.05, 2.0), (112.0, 0.35, 96.0), ry=0.28)
        meadow.add_flat_box((88.0, 0.8, 36.0), (42.0, 6.4, 34.0), ry=0.4)

    # Outer rolling hills + limestone outcrops
    hills = [
        (-74.0, 56.0, 44.0, 18.0, 0.30),
        (140.0, 208.0, 54.0, 22.0, -0.22),
        (332.0, 44.0, 48.0, 19.0, 0.45),
        (136.0, -206.0, 52.0, 21.0, 0.18),
    ]
    for hx, hz, w, h, ry in hills:
        if is_clear(hx, hz):
            meadow.add_flat_box((hx, h * 0.34 - 2.5, hz), (w, h * 0.68, w * 0.82), ry=ry)
            limestone.add_flat_box((hx + 3.0, h * 0.62 - 2.5, hz - 2.0), (w * 0.48, h * 0.42, w * 0.44), ry=ry + 0.18)

    # Country windmills
    for wx, wz, rot in ((76.0, -54.0, 0.4), (210.0, 68.0, -0.8), (-34.0, 102.0, 0.2)):
        if not is_clear(wx, wz):
            continue
        windmill_wall.add_tube_segment((wx, -2.4, wz), (wx, 12.6, wz), 2.5, 1.8, sides=10)
        windmill_roof.add_tube_segment((wx, 12.6, wz), (wx, 16.0, wz), 2.1, 0.2, sides=10)
        for ang in (0.4, 1.97, 3.54, 5.11):
            bx = wx + math.cos(rot) * 2.2 + math.sin(rot) * math.cos(ang) * 5.6
            by = 11.4 + math.sin(ang) * 5.6
            bz = wz + math.sin(rot) * 2.2 - math.cos(rot) * math.cos(ang) * 5.6
            timber.add_tube_segment((wx + math.cos(rot) * 2.0, 11.4, wz + math.sin(rot) * 2.0), (bx, by, bz), 0.24, 0.14, sides=6)

    # Conifer pines along shoulders
    for i in range(0, len(frames), 4):
        pos, _, right, _, _, _ = frames[i]
        for side in (-1.0, 1.0):
            dist = 15.0 + (i % 3) * 4.5
            tx = pos[0] + right[0] * side * dist
            tz = pos[2] + right[2] * side * dist
            if not is_clear(tx, tz):
                continue
            by = max(pos[1] - 1.5, -2.4)
            timber.add_tube_segment((tx, by, tz), (tx, by + 3.2, tz), 0.34, 0.24, sides=7)
            pine.add_tube_segment((tx, by + 2.4, tz), (tx, by + 7.2, tz), 2.2, 0.25, sides=8)
            pine.add_tube_segment((tx, by + 5.2, tz), (tx, by + 9.4, tz), 1.6, 0.15, sides=8)

    materials = [
        {"name": "Meadow Turf",    "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.56, 0.24, 1], "metallicFactor": 0.02, "roughnessFactor": 0.88}},
        {"name": "Chalk Cliff",    "pbrMetallicRoughness": {"baseColorFactor": [0.74, 0.72, 0.66, 1], "metallicFactor": 0.04, "roughnessFactor": 0.86}},
        {"name": "Alpine Pine",    "pbrMetallicRoughness": {"baseColorFactor": [0.11, 0.36, 0.16, 1], "metallicFactor": 0.02, "roughnessFactor": 0.82}},
        {"name": "Aged Timber",    "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.28, 0.16, 1], "metallicFactor": 0.04, "roughnessFactor": 0.84}},
        {"name": "Windmill Stone", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.90, 0.85, 1], "metallicFactor": 0.05, "roughnessFactor": 0.78}},
        {"name": "Terracotta Cap", "pbrMetallicRoughness": {"baseColorFactor": [0.80, 0.28, 0.20, 1], "metallicFactor": 0.06, "roughnessFactor": 0.68}},
        {"name": "Highland Lake",  "pbrMetallicRoughness": {"baseColorFactor": [0.10, 0.54, 0.76, 1], "metallicFactor": 0.20, "roughnessFactor": 0.24}},
    ]
    return dump_parts_glb(glb_cls, "Verdant Plains Scenery", parts, materials)


def build_sky_isles_scenery_glb(glb_cls) -> bytes:
    """Sky Isles scenery: floating grassy sanctuary islands, tapered stone roots, glow crystals."""
    frames = sample_circuit_spline(120, SKY_ISLES_CONTROL_POINTS)
    is_clear = _track_clearance(frames, 8.6)

    isle_rock = MeshPart(0)
    isle_grass = MeshPart(1)
    crystal_cyan = MeshPart(2)
    temple_marble = MeshPart(3)
    temple_gold = MeshPart(4)
    cloud_puff = MeshPart(5)
    parts = [isle_rock, isle_grass, crystal_cyan, temple_marble, temple_gold, cloud_puff]

    # Floating islands inside & around the high-altitude loop (y=32..62)
    islands = [
        (132.0, 46.0, 12.0, 28.0, 18.0, True),
        (68.0, 38.0, -56.0, 18.0, 12.0, False),
        (206.0, 52.0, 44.0, 20.0, 14.0, True),
        (-54.0, 36.0, 42.0, 24.0, 16.0, False),
        (138.0, 56.0, 204.0, 28.0, 18.0, True),
        (320.0, 48.0, 28.0, 26.0, 16.0, False),
        (142.0, 40.0, -190.0, 24.0, 16.0, True),
    ]
    for ix, iy, iz, radius, depth, has_spire in islands:
        if not is_clear(ix, iz):
            continue
        isle_grass.add_flat_box((ix, iy + 0.6, iz), (radius * 1.45, 1.6, radius * 1.30), ry=0.32)
        isle_rock.add_tube_segment((ix, iy - 0.2, iz), (ix, iy - depth, iz), radius * 0.72, 1.6, sides=9)
        crystal_cyan.add_tube_segment((ix, iy - depth + 2.0, iz), (ix, iy - depth - 5.2, iz), 1.8, 0.15, sides=6)
        if has_spire:
            temple_marble.add_flat_box((ix, iy + 4.4, iz), (5.2, 6.0, 5.2), ry=0.4)
            temple_gold.add_tube_segment((ix, iy + 7.4, iz), (ix, iy + 13.8, iz), 2.6, 0.25, sides=8)

    # Drifting cloud banks below the circuit (y=18..26) and floating crystal beacons along shoulders
    for i in range(0, len(frames), 6):
        pos, _, right, _, _, _ = frames[i]
        for side in (-1.0, 1.0):
            cx = pos[0] + right[0] * side * 18.0
            cz = pos[2] + right[2] * side * 18.0
            if i % 12 == 0 and is_clear(cx, cz):
                crystal_cyan.add_tube_segment((cx, pos[1] - 1.5, cz), (cx, pos[1] + 5.2, cz), 1.15, 0.18, sides=6)
            cloud_x = pos[0] + right[0] * side * 32.0
            cloud_z = pos[2] + right[2] * side * 32.0
            cloud_puff.add_flat_box((cloud_x, pos[1] - 14.0, cloud_z), (24.0, 5.0, 18.0), ry=0.2 * side)

    materials = [
        {"name": "Floating Granite", "pbrMetallicRoughness": {"baseColorFactor": [0.44, 0.46, 0.52, 1], "metallicFactor": 0.06, "roughnessFactor": 0.86}},
        {"name": "Sky Sanctuary Moss", "pbrMetallicRoughness": {"baseColorFactor": [0.24, 0.64, 0.34, 1], "metallicFactor": 0.04, "roughnessFactor": 0.80}},
        {"name": "Aether Crystal",   "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.92, 1.00, 1], "metallicFactor": 0.18, "roughnessFactor": 0.20}, "emissiveFactor": [0.14, 0.72, 0.94]},
        {"name": "Sanctum Marble",   "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.90, 0.86, 1], "metallicFactor": 0.10, "roughnessFactor": 0.46}},
        {"name": "Sunburst Gold",    "pbrMetallicRoughness": {"baseColorFactor": [0.96, 0.78, 0.24, 1], "metallicFactor": 0.78, "roughnessFactor": 0.24}},
        {"name": "Nimbus Cloud",     "pbrMetallicRoughness": {"baseColorFactor": [0.96, 0.98, 1.00, 1], "metallicFactor": 0.02, "roughnessFactor": 0.92}},
    ]
    return dump_parts_glb(glb_cls, "Sky Isles Scenery", parts, materials)
