"""Procedural GT supercar body & wheel GLB builders."""

from __future__ import annotations

import math

from .mesh import MeshPart, dump_parts_glb

def build_wheel_glb(glb_cls) -> bytes:
    """Detailed X-axle wheel: symmetric smooth tire, metallic rim, 5 Y-spokes, hub & brake rotor."""
    parts = [MeshPart(i) for i in range(4)]
    R = 0.35
    HW = 0.13

    profile = [
        (-HW * 0.72, 0.215), (-HW * 0.98, 0.245), (-HW * 1.00, 0.315),
        (-HW * 0.84, 0.346), (-HW * 0.38, R),     (0.0,        R * 1.003),
        ( HW * 0.38, R),     ( HW * 0.84, 0.346), ( HW * 1.00, 0.315),
        ( HW * 0.98, 0.245), ( HW * 0.72, 0.215),
    ]
    n_ang = 32
    tire_grid = []
    for x, rad in profile:
        row = [(x, rad * math.cos(math.tau * k / n_ang), rad * math.sin(math.tau * k / n_ang)) for k in range(n_ang)]
        tire_grid.append(row)
    parts[0].add_smooth_grid(tire_grid, closed_u=False, closed_v=True, flip=True)

    rim_profile = [
        (-HW * 0.82, 0.222), (-HW * 0.76, 0.205), (-HW * 0.28, 0.190),
        ( HW * 0.28, 0.190), ( HW * 0.76, 0.205), ( HW * 0.82, 0.222),
    ]
    rim_grid = [[(x, rad * math.cos(math.tau * k / n_ang), rad * math.sin(math.tau * k / n_ang)) for k in range(n_ang)] for x, rad in rim_profile]
    parts[1].add_smooth_grid(rim_grid, closed_u=False, closed_v=True, flip=True)

    for side in (-1.0, 1.0):
        x_in = side * 0.055
        x_out = side * 0.095
        for sp in range(5):
            ang = math.tau * sp / 5.0
            for branch in (-0.17, 0.17):
                p0 = (x_out, 0.055 * math.cos(ang), 0.055 * math.sin(ang))
                p1 = (x_out * 0.88, 0.208 * math.cos(ang + branch), 0.208 * math.sin(ang + branch))
                parts[1].add_tube_segment(p0, p1, 0.017, 0.013, sides=8)
            lx = side * 0.105
            parts[1].add_flat_box((lx, 0.036 * math.cos(ang), 0.036 * math.sin(ang)), (0.018, 0.014, 0.014))
        parts[3].add_flat_box((side * 0.102, 0.0, 0.0), (0.022, 0.048, 0.048))
        parts[1].add_tube_segment((x_in, 0.0, 0.0), (x_out * 1.05, 0.0, 0.0), 0.052, 0.048, sides=16)

    rotor_prof = [(-0.024, 0.08), (-0.024, 0.165), (0.024, 0.165), (0.024, 0.08)]
    rotor_grid = [[(x, rad * math.cos(math.tau * k / 24), rad * math.sin(math.tau * k / 24)) for k in range(24)] for x, rad in rotor_prof]
    parts[2].add_smooth_grid(rotor_grid, closed_u=False, closed_v=True, flip=True)
    parts[3].add_flat_box((0.0, 0.095, -0.105), (0.068, 0.085, 0.052), rx=0.65)

    materials = [
        {"name": "Sport Tire Rubber", "pbrMetallicRoughness": {"baseColorFactor": [0.065, 0.072, 0.085, 1], "metallicFactor": 0.06, "roughnessFactor": 0.82}},
        {"name": "Forged Alloy",      "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.80, 0.86, 1],    "metallicFactor": 0.88, "roughnessFactor": 0.22}},
        {"name": "Steel Rotor",       "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.48, 0.52, 1],    "metallicFactor": 0.78, "roughnessFactor": 0.34}},
        {"name": "Coral Caliper",     "pbrMetallicRoughness": {"baseColorFactor": [0.94, 0.18, 0.14, 1],    "metallicFactor": 0.35, "roughnessFactor": 0.28}},
    ]
    return dump_parts_glb(glb_cls, "Forged GT Wheel", parts, materials)


# ---------------------------------------------------------------------------
# 2. High-Detail Sculpted GT Supercar GLB (`coral-arrow.glb` & rivals)
# ---------------------------------------------------------------------------

def build_gt_supercar_glb(glb_cls, body_name: str, body_rgb, stripe_rgb, accent_name: str, include_wheels: bool = False) -> bytes:
    """Generate ~4,200-tri sculpted GT supercar (facing +Z, wheel wells aligned to x=+-0.88, z=+1.34/-1.32)."""
    parts = [MeshPart(i) for i in range(7)]

    stations = [
        (-2.14, 0.72, -0.10, 0.08, 0.22, 0.00),
        (-1.95, 0.90, -0.14, 0.14, 0.28, 0.01),
        (-1.55, 0.96, -0.02, 0.20, 0.34, 0.02),
        (-1.08, 0.92, -0.16, 0.18, 0.33, 0.02),
        (-0.45, 0.86, -0.19, 0.15, 0.29, 0.04),
        ( 0.25, 0.88, -0.19, 0.14, 0.27, 0.03),
        ( 0.82, 0.92, -0.17, 0.15, 0.28, 0.02),
        ( 1.32, 0.95, -0.01, 0.18, 0.28, 0.03),
        ( 1.76, 0.89, -0.16, 0.10, 0.20, 0.02),
        ( 2.04, 0.76, -0.15, 0.04, 0.11, 0.01),
        ( 2.18, 0.56, -0.12, -0.02, 0.04, 0.00),
    ]

    body_grid = []
    for z, hw, by, wy, dy, dip in stations:
        prof = [
            ( 0.00 * hw, by), ( 0.68 * hw, by + 0.01), ( 0.96 * hw, by + 0.06), ( 1.00 * hw, wy),
            ( 0.90 * hw, dy - 0.02), ( 0.52 * hw, dy + 0.02), ( 0.18 * hw, dy - dip), ( 0.00 * hw, dy - dip * 1.1),
            (-0.18 * hw, dy - dip), (-0.52 * hw, dy + 0.02), (-0.90 * hw, dy - 0.02), (-1.00 * hw, wy),
            (-0.96 * hw, by + 0.06), (-0.68 * hw, by + 0.01),
        ]
        body_grid.append([(x, y, z) for x, y in prof])
    parts[0].add_smooth_grid(body_grid, closed_u=False, closed_v=True, flip=True)

    def cap_ring_center(ring, reverse: bool):
        cx = sum(p[0] for p in ring) / len(ring)
        cy = sum(p[1] for p in ring) / len(ring)
        cz = sum(p[2] for p in ring) / len(ring)
        center = (cx, cy, cz)
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            if reverse:
                parts[0].add_flat_tri(center, a, b)
            else:
                parts[0].add_flat_tri(center, b, a)

    cap_ring_center(body_grid[0], reverse=False)
    cap_ring_center(body_grid[-1], reverse=True)

    glass_stations = [
        (-1.35, 0.44, 0.24, 0.34),
        (-0.85, 0.56, 0.28, 0.56),
        (-0.22, 0.61, 0.27, 0.67),
        ( 0.24, 0.59, 0.26, 0.64),
        ( 0.72, 0.54, 0.23, 0.41),
        ( 1.05, 0.46, 0.19, 0.24),
    ]
    glass_grid = []
    for z, gw, gy0, gy1 in glass_stations:
        row = [
            ( 0.00 * gw, gy0), ( 0.92 * gw, gy0 + 0.01), ( 1.00 * gw, 0.5 * (gy0 + gy1)),
            ( 0.68 * gw, gy1), ( 0.00 * gw, gy1 + 0.02), (-0.68 * gw, gy1),
            (-1.00 * gw, 0.5 * (gy0 + gy1)), (-0.92 * gw, gy0 + 0.01),
        ]
        glass_grid.append([(x, y, z) for x, y in row])
    parts[1].add_smooth_grid(glass_grid, closed_u=False, closed_v=True, flip=True)
    cap_ring_center(glass_grid[0], reverse=False)
    cap_ring_center(glass_grid[-1], reverse=True)

    parts[2].add_flat_box((0.0, -0.175, 2.04), (1.72, 0.045, 0.42))
    parts[2].add_flat_box((0.0, -0.05, 2.13), (1.10, 0.09, 0.10))
    parts[2].add_flat_box((0.0, -0.15, -2.08), (1.64, 0.075, 0.28))
    parts[2].add_flat_box((0.0, 0.57, -1.94), (1.82, 0.045, 0.34), rx=0.14)
    parts[2].add_flat_box((0.0, 0.49, -1.91), (1.74, 0.032, 0.24), rx=0.06)
    for side in (-1.0, 1.0):
        parts[2].add_flat_box((side * 0.92, -0.18, 0.02), (0.14, 0.05, 1.95))
        parts[2].add_flat_box((side * 0.89, 0.04, -0.62), (0.09, 0.21, 0.44), ry=side * -0.12)
        parts[2].add_flat_box((side * 0.84, -0.06, 1.92), (0.18, 0.025, 0.22), rz=side * 0.22)
        parts[2].add_flat_box((side * 0.42, 0.44, -1.88), (0.04, 0.28, 0.24), rx=0.22)
        parts[2].add_flat_box((side * 0.92, 0.53, -1.94), (0.035, 0.24, 0.42))
        parts[2].add_flat_box((side * 0.67, 0.31, 0.52), (0.16, 0.035, 0.06), ry=side * -0.2)
        parts[0].add_flat_box((side * 0.77, 0.33, 0.50), (0.17, 0.08, 0.13), ry=side * -0.2)
        for fin in (0.18, 0.46):
            parts[2].add_flat_box((side * fin, -0.13, -2.14), (0.028, 0.13, 0.24))
        for ex in (0.28, 0.44):
            parts[6].add_tube_segment((side * ex, -0.08, -2.10), (side * ex, -0.08, -2.21), 0.046, 0.046, sides=12)
        parts[3].add_flat_box((side * 0.63, 0.06, 1.96), (0.34, 0.045, 0.14), ry=side * -0.28, rx=0.24)
        parts[3].add_flat_box((side * 0.66, 0.02, 2.02), (0.26, 0.028, 0.12), ry=side * -0.28, rx=0.24)
        parts[4].add_flat_box((side * 0.60, 0.14, -2.165), (0.36, 0.068, 0.05), ry=side * 0.06)
    parts[2].add_flat_box((0.0, 0.142, -2.132), (1.56, 0.135, 0.04))
    parts[4].add_flat_box((0.0, 0.145, -2.168), (1.32, 0.032, 0.04))

    for sx in (-0.18, 0.18):
        parts[5].add_flat_box((sx, 0.22, 1.48), (0.12, 0.03, 1.05), rx=0.14)
        parts[5].add_flat_box((sx, 0.68, 0.02), (0.11, 0.025, 0.62))
        parts[5].add_flat_box((sx, 0.34, -1.56), (0.12, 0.03, 0.68), rx=-0.09)

    if include_wheels:
        for wx in (-0.88, 0.88):
            for wz in (1.32, -1.32):
                prof = [(-0.11, 0.21), (-0.11, 0.34), (0.11, 0.34), (0.11, 0.21)]
                wgrid = [[(wx + x, -0.20 + rad * math.cos(math.tau * k / 20), wz + rad * math.sin(math.tau * k / 20)) for k in range(20)] for x, rad in prof]
                parts[2].add_smooth_grid(wgrid, closed_u=False, closed_v=True, flip=True)
                side_x = wx + (0.09 if wx > 0 else -0.09)
                for sp in range(5):
                    ang = math.tau * sp / 5.0
                    parts[6].add_tube_segment((side_x, -0.20, wz), (side_x, -0.20 + 0.22 * math.cos(ang), wz + 0.22 * math.sin(ang)), 0.022, 0.018, sides=6)

    materials = [
        {"name": body_name,               "pbrMetallicRoughness": {"baseColorFactor": [*body_rgb, 1],    "metallicFactor": 0.62, "roughnessFactor": 0.20}},
        {"name": "Tinted Canopy Glass",   "pbrMetallicRoughness": {"baseColorFactor": [0.05, 0.14, 0.22, 1], "metallicFactor": 0.72, "roughnessFactor": 0.12}},
        {"name": "Carbon Aero Kit",       "pbrMetallicRoughness": {"baseColorFactor": [0.04, 0.045, 0.06, 1], "metallicFactor": 0.42, "roughnessFactor": 0.38}},
        {"name": "Frost LED Beams",       "pbrMetallicRoughness": {"baseColorFactor": [0.88, 0.98, 1.0, 1],  "metallicFactor": 0.10, "roughnessFactor": 0.18}},
        {"name": "Ruby Tail Light Bar",   "pbrMetallicRoughness": {"baseColorFactor": [0.98, 0.12, 0.14, 1], "metallicFactor": 0.12, "roughnessFactor": 0.20}},
        {"name": accent_name,             "pbrMetallicRoughness": {"baseColorFactor": [*stripe_rgb, 1],  "metallicFactor": 0.30, "roughnessFactor": 0.30}},
        {"name": "Forged Trim & Exhaust", "pbrMetallicRoughness": {"baseColorFactor": [0.78, 0.82, 0.88, 1], "metallicFactor": 0.90, "roughnessFactor": 0.20}},
    ]
    return dump_parts_glb(glb_cls, body_name, parts, materials)

