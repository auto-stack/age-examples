#!/usr/bin/env python3
"""High-detail procedural GT supercar, seamless coastal circuit, and scenery builders for Prism Coast Rally."""

from __future__ import annotations

import json
import math
import struct
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Closed Catmull-Rom Coastal Circuit Spline (~760 m lap, 18 m tarmac width)
# ---------------------------------------------------------------------------

CIRCUIT_CONTROL_POINTS = [
    (0.0, 0.30, -60.0),     # 00 Start/Finish straight entry
    (0.0, 0.30, -26.0),     # 01 Start Grid & Grandstand straight
    (0.0, 0.30, 8.0),       # 02 Boost Zone -> Ramp transition
    (0.0, 2.00, 42.0),      # 03 Skybridge gentle climb (~3.0 deg)
    (0.0, 4.90, 74.0),      # 04 Skybridge crest
    (4.0, 5.90, 108.0),     # 05 Turn 1 entry (smooth panoramic view)
    (28.0, 5.45, 138.0),    # 06 Turn 1 wide coastal sweeper
    (74.0, 4.40, 146.0),    # 07 Cliff crest straight/arc
    (120.0, 3.25, 128.0),   # 08 Turn 2 descending sweeper
    (156.0, 1.95, 92.0),    # 09 Ocean Boulevard north
    (172.0, 0.95, 48.0),    # 10 Ocean Boulevard mid
    (176.0, 0.30, 2.0),     # 11 East straightaway
    (170.0, 0.30, -40.0),   # 12 Harbor Sweeper entry
    (144.0, 0.30, -82.0),   # 13 Harbor wide sweeper apex
    (98.0, 0.30, -108.0),   # 14 South return straight
    (48.0, 0.30, -110.0),   # 15 Final sweeper approach
    (14.0, 0.30, -94.0),    # 16 Gentle sweeping transition back to X=0
]

ROAD_HALF_WIDTH = 9.0  # 18.0 m total tarmac width


def _catmull_rom(p0, p1, p2, p3, t: float):
    t2 = t * t
    t3 = t2 * t
    out = []
    for k in range(3):
        v = 0.5 * (
            (2.0 * p1[k])
            + (-p0[k] + p2[k]) * t
            + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
            + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
        )
        out.append(v)
    return tuple(out)


def sample_circuit_spline(num_rings: int = 200):
    """Return uniformly arc-length-parameterized circuit frames: (pos, forward, right, dist)."""
    pts = CIRCUIT_CONTROL_POINTS
    n = len(pts)
    dense = []
    sub = 24
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(sub):
            dense.append(_catmull_rom(p0, p1, p2, p3, s / sub))
    cum = [0.0]
    for i in range(len(dense)):
        a = dense[i]
        b = dense[(i + 1) % len(dense)]
        cum.append(cum[-1] + math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2))
    total_len = cum[-1]

    rings = []
    j = 0
    for r in range(num_rings):
        target = (r / num_rings) * total_len
        while j + 1 < len(cum) - 1 and cum[j + 1] < target:
            j += 1
        span = max(cum[j + 1] - cum[j], 1e-6)
        alpha = (target - cum[j]) / span
        a = dense[j]
        b = dense[(j + 1) % len(dense)]
        pos = tuple(a[k] + (b[k] - a[k]) * alpha for k in range(3))
        rings.append((pos, target))

    frames = []
    for i, (pos, dist) in enumerate(rings):
        prev_p = rings[(i - 1) % num_rings][0]
        next_p = rings[(i + 1) % num_rings][0]
        tx, ty, tz = next_p[0] - prev_p[0], next_p[1] - prev_p[1], next_p[2] - prev_p[2]
        t_len = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-8
        fwd = (tx / t_len, ty / t_len, tz / t_len)
        # Right vector on XZ plane: fwd x Y = (-fz, 0, fx) -> Wait:
        # For +Z forward, (-1, 0, 0) is screen-right from chase camera behind -Z.
        # Compute normalized cross(fwd, (0, 1, 0)) = (-fz, 0, fx)
        rx, rz = -fwd[2], fwd[0]
        r_len = math.hypot(rx, rz) + 1e-8
        right = (rx / r_len, 0.0, rz / r_len)
        frames.append((pos, fwd, right, dist, total_len))
    return frames


def verify_circuit_geometry():
    """Assert smooth grades and wide minimum corner radius."""
    frames = sample_circuit_spline(160)
    total_len = frames[0][4]
    ds = total_len / len(frames)
    min_r = 1e9
    max_slope_deg = 0.0
    for i in range(len(frames)):
        f0 = frames[i][1]
        f1 = frames[(i + 1) % len(frames)][1]
        dot = max(-1.0, min(1.0, f0[0] * f1[0] + f0[2] * f1[2]))
        dtheta = math.acos(dot)
        if dtheta > 1e-4:
            min_r = min(min_r, ds / dtheta)
        slope_deg = math.degrees(math.asin(max(-1.0, min(1.0, abs(f0[1])))))
        max_slope_deg = max(max_slope_deg, slope_deg)
    assert min_r >= 30.0, f"Corner too tight: min_radius={min_r:.1f}m"
    assert max_slope_deg <= 9.0, f"Slope too steep: max_slope={max_slope_deg:.1f} deg"
    return total_len, min_r, max_slope_deg


# ---------------------------------------------------------------------------
# Helpers: Opaque PNG encoder & Smooth Mesh Builder
# ---------------------------------------------------------------------------

def encode_opaque_png(width: int, height: int, pixel_fn) -> bytes:
    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload))

    rows = b"".join(
        b"\0" + bytes(c for x in range(width) for c in (*pixel_fn(x, y), 255))
        for y in range(height)
    )
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows, 6))
        + chunk(b"IEND", b"")
    )


def tarmac_texture_png(width: int = 512, height: int = 512) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        grain = ((x * 97 ^ y * 173 ^ x * y * 19) % 18) - 9
        # Dual racing groove darkening around u = 0.30 and u = 0.70
        g1 = math.exp(-((u - 0.30) / 0.11) ** 2)
        g2 = math.exp(-((u - 0.70) / 0.11) ** 2)
        groove = round(10 * max(g1, g2))
        base = 52 + grain - groove

        # Crisp white shoulder edge lines (outer edges of the 18m asphalt)
        if 0.025 <= u <= 0.050 or 0.950 <= u <= 0.975:
            return (234, 238, 244)
        # Subtle red-amber rumble strip inner trim
        if 0.008 <= u < 0.025 or 0.975 < u <= 0.992:
            return (195, 72, 64) if (y // 64) % 2 == 0 else (232, 236, 240)
        # Dashed golden center divider
        if 0.491 <= u <= 0.509 and (y // 48) % 2 == 0:
            return (242, 194, 58)
        return (
            max(18, min(255, base)),
            max(20, min(255, base + 4)),
            max(24, min(255, base + 10)),
        )

    return encode_opaque_png(width, height, px)


def gantry_banner_png(width: int = 512, height: int = 128) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        v = y / (height - 1)
        if v < 0.16 or v > 0.84:
            # Top/bottom checkered trim
            sq = ((x // 16) + (y // 16)) % 2
            return (245, 249, 252) if sq == 0 else (24, 34, 52)
        if u < 0.22 or u > 0.78:
            # Coral/Cyan coastal racing stripes
            stripe = int((u * 18 + v * 3)) % 3
            return ((238, 72, 56), (54, 198, 232), (248, 202, 68))[stripe]
        # Center crisp emblem band ("PRISM COAST")
        if 0.42 <= v <= 0.58 and (x // 8) % 3 != 0:
            return (64, 220, 245)
        return (18, 28, 44)

    return encode_opaque_png(width, height, px)


class MeshPart:
    """Indexed triangle mesh supporting either flat or smooth vertex normals + UVs."""

    def __init__(self, material_idx: int):
        self.material = material_idx
        self.positions: list[tuple[float, float, float]] = []
        self.normals: list[tuple[float, float, float]] = []
        self.uvs: list[tuple[float, float]] = []
        self.indices: list[int] = []

    def add_smooth_grid(self, grid_pts, grid_uvs=None, closed_u: bool = False, closed_v: bool = False, flip: bool = False):
        """Add a UV vertex grid with smooth averaged normals across shared vertices."""
        rows = len(grid_pts)
        cols = len(grid_pts[0])
        base_idx = len(self.positions)
        acc_n = [[0.0, 0.0, 0.0] for _ in range(rows * cols)]
        tris = []

        def tri_n(a, b, c):
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)

        r_limit = rows if closed_u else rows - 1
        c_limit = cols if closed_v else cols - 1
        for r in range(r_limit):
            r1 = (r + 1) % rows
            for c in range(c_limit):
                c1 = (c + 1) % cols
                i00 = r * cols + c
                i10 = r1 * cols + c
                i01 = r * cols + c1
                i11 = r1 * cols + c1
                p00 = grid_pts[r][c]
                p10 = grid_pts[r1][c]
                p01 = grid_pts[r][c1]
                p11 = grid_pts[r1][c1]
                pair = ((i00, i01, i10), (i01, i11, i10)) if flip else ((i00, i10, i01), (i01, i10, i11))
                pts_map = {i00: p00, i10: p10, i01: p01, i11: p11}
                for ia, ib, ic in pair:
                    nx, ny, nz = tri_n(pts_map[ia], pts_map[ib], pts_map[ic])
                    for idx in (ia, ib, ic):
                        acc_n[idx][0] += nx
                        acc_n[idx][1] += ny
                        acc_n[idx][2] += nz
                    tris.append((base_idx + ia, base_idx + ib, base_idx + ic))

        for r in range(rows):
            for c in range(cols):
                idx = r * cols + c
                self.positions.append(grid_pts[r][c])
                nx, ny, nz = acc_n[idx]
                ln = math.sqrt(nx * nx + ny * ny + nz * nz)
                if ln < 1e-8:
                    self.normals.append((0.0, 1.0, 0.0))
                else:
                    self.normals.append((nx / ln, ny / ln, nz / ln))
                if grid_uvs is not None:
                    self.uvs.append(grid_uvs[r][c])
                else:
                    self.uvs.append((0.0, 0.0))
        for ia, ib, ic in tris:
            self.indices.extend((ia, ib, ic))

    def add_flat_tri(self, a, b, c, uv=(0.0, 0.0)):
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.positions)
        for pt in (a, b, c):
            self.positions.append(pt)
            self.normals.append(n)
            self.uvs.append(uv)
        self.indices.extend((base, base + 1, base + 2))

    def add_flat_quad(self, a, b, c, d, uv=(0.0, 0.0), uvs=None):
        """Flat-shaded quad (a -> b -> c -> d CCW)."""
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
        vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz)
        if ln < 1e-8:
            return
        n = (nx / ln, ny / ln, nz / ln)
        base = len(self.positions)
        quad_uvs = uvs if uvs is not None else [uv, uv, uv, uv]
        for pt, tex in zip((a, b, c, d), quad_uvs):
            self.positions.append(pt)
            self.normals.append(n)
            self.uvs.append(tex)
        self.indices.extend((base, base + 1, base + 2, base, base + 2, base + 3))

    def add_flat_box(self, center, size, rx=0.0, ry=0.0, rz=0.0):
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        crx, srx = math.cos(rx), math.sin(rx)
        cry, sry = math.cos(ry), math.sin(ry)
        crz, srz = math.cos(rz), math.sin(rz)

        def xform(x, y, z):
            # XYZ rotation + translate
            y1, z1 = y * crx - z * srx, y * srx + z * crx
            x2, z2 = x * cry + z1 * sry, -x * sry + z1 * cry
            x3, y3 = x2 * crz - y1 * srz, x2 * srz + y1 * crz
            return (cx + x3, cy + y3, cz + z2)

        pts = [
            xform(sx * hx, sy * hy, sz * hz)
            for sx, sy, sz in (
                (-1, -1, -1), (1, -1, -1), (-1, 1, -1), (1, 1, -1),
                (-1, -1, 1), (1, -1, 1), (-1, 1, 1), (1, 1, 1),
            )
        ]
        for i0, i1, i2, i3 in (
            (0, 2, 3, 1), (4, 5, 7, 6), (0, 4, 6, 2),
            (1, 3, 7, 5), (0, 1, 5, 4), (2, 6, 7, 3),
        ):
            self.add_flat_quad(pts[i0], pts[i1], pts[i2], pts[i3])

    def add_tube_segment(self, p0, p1, r0, r1, sides=12):
        dx, dy, dz = p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        if ln < 1e-6:
            return
        tx, ty, tz = dx / ln, dy / ln, dz / ln
        up = (0.0, 1.0, 0.0) if abs(ty) < 0.92 else (1.0, 0.0, 0.0)
        bx = up[1] * tz - up[2] * ty
        by = up[2] * tx - up[0] * tz
        bz = up[0] * ty - up[1] * tx
        bl = math.sqrt(bx * bx + by * by + bz * bz) + 1e-8
        u = (bx / bl, by / bl, bz / bl)
        v = (ty * u[2] - tz * u[1], tz * u[0] - tx * u[2], tx * u[1] - ty * u[0])
        ring0, ring1 = [], []
        for s in range(sides):
            ang = math.tau * s / sides
            ca, sa = math.cos(ang), math.sin(ang)
            off = (u[0] * ca + v[0] * sa, u[1] * ca + v[1] * sa, u[2] * ca + v[2] * sa)
            ring0.append((p0[0] + off[0] * r0, p0[1] + off[1] * r0, p0[2] + off[2] * r0))
            ring1.append((p1[0] + off[0] * r1, p1[1] + off[1] * r1, p1[2] + off[2] * r1))
        self.add_smooth_grid([ring0, ring1], closed_u=False, closed_v=True, flip=True)


def dump_parts_glb(glb_cls, mesh_name: str, parts: list[MeshPart], materials_meta: list[dict], embedded_pngs=None) -> bytes:
    """Serialize MeshParts + materials (+ optional embedded opaque PNG images) to GLB."""
    glb = glb_cls()
    primitives = []
    for part in parts:
        if not part.indices:
            continue
        pos_acc = glb.rows(part.positions, "f", "VEC3", 5126, bounds=True)
        nrm_acc = glb.rows(part.normals, "f", "VEC3", 5126)
        uv_acc = glb.rows(part.uvs, "f", "VEC2", 5126)
        max_idx = len(part.positions) - 1
        use_u32 = max_idx > 65535
        idx_acc = glb.rows([(i,) for i in part.indices], "I" if use_u32 else "H", "SCALAR", 5125 if use_u32 else 5123)
        primitives.append({
            "attributes": {
                "POSITION": pos_acc,
                "NORMAL": nrm_acc,
                "TEXCOORD_0": uv_acc,
            },
            "indices": idx_acc,
            "material": part.material,
        })

    doc: dict = {
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": mesh_name, "mesh": 0}],
        "meshes": [{"name": mesh_name, "primitives": primitives}],
        "materials": materials_meta,
    }
    if embedded_pngs:
        images = []
        textures = []
        for png_bytes in embedded_pngs:
            glb.binary.extend(bytes((-len(glb.binary)) % 4))
            offset = len(glb.binary)
            glb.binary.extend(png_bytes)
            glb.views.append({"buffer": 0, "byteOffset": offset, "byteLength": len(png_bytes)})
            images.append({"bufferView": len(glb.views) - 1, "mimeType": "image/png"})
            textures.append({"sampler": 0, "source": len(images) - 1})
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9729, "wrapS": 10497, "wrapT": 10497}]
        doc["images"] = images
        doc["textures"] = textures
    return glb.dump(doc)


# ---------------------------------------------------------------------------
# 1. High-Detail Sculpted Alloy Wheel GLB (`wheel.glb`)
# ---------------------------------------------------------------------------

def build_wheel_glb(glb_cls) -> bytes:
    """Detailed X-axle wheel: symmetric smooth tire, metallic rim, 5 Y-spokes, hub & brake rotor."""
    parts = [MeshPart(i) for i in range(4)]
    # 0: Rubber tire, 1: Alloy spokes & rim, 2: Brake rotor steel, 3: Red brake caliper/hub accent
    R = 0.35
    HW = 0.13

    # Symmetrical rounded-shoulder tire profile revolved around X axis
    profile = [
        (-HW * 0.72, 0.215), (-HW * 0.98, 0.245), (-HW * 1.00, 0.315),
        (-HW * 0.84, 0.346), (-HW * 0.38, R),     (0.0,        R * 1.003),
        ( HW * 0.38, R),     ( HW * 0.84, 0.346), ( HW * 1.00, 0.315),
        ( HW * 0.98, 0.245), ( HW * 0.72, 0.215),
    ]
    n_ang = 32
    tire_grid = []
    for x, rad in profile:
        row = []
        for k in range(n_ang):
            ang = math.tau * k / n_ang
            row.append((x, rad * math.cos(ang), rad * math.sin(ang)))
        tire_grid.append(row)
    parts[0].add_smooth_grid(tire_grid, closed_u=False, closed_v=True, flip=True)

    # Alloy rim barrel (both lips + inner stepped dish)
    rim_profile = [
        (-HW * 0.82, 0.222), (-HW * 0.76, 0.205), (-HW * 0.28, 0.190),
        ( HW * 0.28, 0.190), ( HW * 0.76, 0.205), ( HW * 0.82, 0.222),
    ]
    rim_grid = []
    for x, rad in rim_profile:
        row = []
        for k in range(n_ang):
            ang = math.tau * k / n_ang
            row.append((x, rad * math.cos(ang), rad * math.sin(ang)))
        rim_grid.append(row)
    parts[1].add_smooth_grid(rim_grid, closed_u=False, closed_v=True, flip=True)

    # Twin-sided 5 split Y-spokes + central hub
    for side in (-1.0, 1.0):
        x_in = side * 0.055
        x_out = side * 0.095
        for sp in range(5):
            ang = math.tau * sp / 5.0
            for branch in (-0.17, 0.17):
                p0 = (x_out, 0.055 * math.cos(ang), 0.055 * math.sin(ang))
                p1 = (x_out * 0.88, 0.208 * math.cos(ang + branch), 0.208 * math.sin(ang + branch))
                parts[1].add_tube_segment(p0, p1, 0.017, 0.013, sides=8)
            # Lug nut stud
            lx = side * 0.105
            parts[1].add_flat_box((lx, 0.036 * math.cos(ang), 0.036 * math.sin(ang)), (0.018, 0.014, 0.014))
        parts[3].add_flat_box((side * 0.102, 0.0, 0.0), (0.022, 0.048, 0.048))
        parts[1].add_tube_segment((x_in, 0.0, 0.0), (x_out * 1.05, 0.0, 0.0), 0.052, 0.048, sides=16)

    # Central ventilated brake rotor disc & twin calipers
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
    # 0: Paint body, 1: Midnight glass, 2: Carbon aero/trim, 3: LED headlights, 4: LED taillights, 5: Livery stripes, 6: Chrome exhaust/accents

    # Sculpted widebody stations: (z, half_width, bottom_y, waist_y, deck_y, shoulder_dip)
    stations = [
        (-2.14, 0.72, -0.10, 0.08, 0.22, 0.00),  # Rear fascia
        (-1.95, 0.90, -0.14, 0.14, 0.28, 0.01),  # Rear diffuser flare
        (-1.55, 0.96, -0.02, 0.20, 0.34, 0.02),  # Rear wheel arch flare
        (-1.08, 0.92, -0.16, 0.18, 0.33, 0.02),  # Rear haunch crest
        (-0.45, 0.86, -0.19, 0.15, 0.29, 0.04),  # Side aero intake waist
        ( 0.25, 0.88, -0.19, 0.14, 0.27, 0.03),  # Door mid
        ( 0.82, 0.92, -0.17, 0.15, 0.28, 0.02),  # Front fender behind wheel
        ( 1.32, 0.95, -0.01, 0.18, 0.28, 0.03),  # Front wheel arch peak
        ( 1.76, 0.89, -0.16, 0.10, 0.20, 0.02),  # Hood dive
        ( 2.04, 0.76, -0.15, 0.04, 0.11, 0.01),  # Nose aero cone
        ( 2.18, 0.56, -0.12, -0.02, 0.04, 0.00), # Front bumper tip
    ]

    # 14 radial cross-section samples around each longitudinal station (from bottom center counter-clockwise)
    body_grid = []
    for z, hw, by, wy, dy, dip in stations:
        prof = [
            ( 0.00 * hw, by),
            ( 0.68 * hw, by + 0.01),
            ( 0.96 * hw, by + 0.06),
            ( 1.00 * hw, wy),
            ( 0.90 * hw, dy - 0.02),
            ( 0.52 * hw, dy + 0.02),
            ( 0.18 * hw, dy - dip),
            ( 0.00 * hw, dy - dip * 1.1),
            (-0.18 * hw, dy - dip),
            (-0.52 * hw, dy + 0.02),
            (-0.90 * hw, dy - 0.02),
            (-1.00 * hw, wy),
            (-0.96 * hw, by + 0.06),
            (-0.68 * hw, by + 0.01),
        ]
        body_grid.append([(x, y, z) for x, y in prof])
    parts[0].add_smooth_grid(body_grid, closed_u=False, closed_v=True, flip=True)

    # Cap rear and nose tips smoothly facing outward (-Z rear, +Z front)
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

    # Curved aerodynamic glass greenhouse (windshield -> roof -> fastback louvers)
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

    # Carbon-fiber aero package: front chin splitter, side skirts, rear diffuser strakes, swan-neck GT wing
    parts[2].add_flat_box((0.0, -0.175, 2.04), (1.72, 0.045, 0.42))       # Front splitter
    parts[2].add_flat_box((0.0, -0.05, 2.13), (1.10, 0.09, 0.10))         # Front grille mesh recess
    parts[2].add_flat_box((0.0, -0.15, -2.08), (1.64, 0.075, 0.28))       # Rear diffuser tray
    parts[2].add_flat_box((0.0, 0.57, -1.94), (1.82, 0.045, 0.34), rx=0.14)  # Top wing element
    parts[2].add_flat_box((0.0, 0.49, -1.91), (1.74, 0.032, 0.24), rx=0.06)  # Dual-plane lower flap
    for side in (-1.0, 1.0):
        # Side skirt + aero bargeboard + fender intake scoop
        parts[2].add_flat_box((side * 0.92, -0.18, 0.02), (0.14, 0.05, 1.95))
        parts[2].add_flat_box((side * 0.89, 0.04, -0.62), (0.09, 0.21, 0.44), ry=side * -0.12)
        # Front dive plane (canard)
        parts[2].add_flat_box((side * 0.84, -0.06, 1.92), (0.18, 0.025, 0.22), rz=side * 0.22)
        # Swan-neck wing pylons & shaped endplates
        parts[2].add_flat_box((side * 0.42, 0.44, -1.88), (0.04, 0.28, 0.24), rx=0.22)
        parts[2].add_flat_box((side * 0.92, 0.53, -1.94), (0.035, 0.24, 0.42))
        # Aero wing mirror on stalk
        parts[2].add_flat_box((side * 0.67, 0.31, 0.52), (0.16, 0.035, 0.06), ry=side * -0.2)
        parts[0].add_flat_box((side * 0.77, 0.33, 0.50), (0.17, 0.08, 0.13), ry=side * -0.2)
        # Rear diffuser vertical aero fins
        for fin in (0.18, 0.46):
            parts[2].add_flat_box((side * fin, -0.13, -2.14), (0.028, 0.13, 0.24))
        # Twin circular chrome exhausts
        for ex in (0.28, 0.44):
            parts[6].add_tube_segment((side * ex, -0.08, -2.10), (side * ex, -0.08, -2.21), 0.046, 0.046, sides=12)
        # Dual-blade LED headlights
        parts[3].add_flat_box((side * 0.63, 0.06, 1.96), (0.34, 0.045, 0.14), ry=side * -0.28, rx=0.24)
        parts[3].add_flat_box((side * 0.66, 0.02, 2.02), (0.26, 0.028, 0.12), ry=side * -0.28, rx=0.24)
        # Ruby LED tail light clusters
        parts[4].add_flat_box((side * 0.60, 0.14, -2.165), (0.36, 0.068, 0.05), ry=side * 0.06)
    # Dark carbon taillight bezel + full-width LED rear light bar
    parts[2].add_flat_box((0.0, 0.142, -2.132), (1.56, 0.135, 0.04))
    parts[4].add_flat_box((0.0, 0.145, -2.168), (1.32, 0.032, 0.04))

    # Twin hood & roof racing stripes
    for sx in (-0.18, 0.18):
        parts[5].add_flat_box((sx, 0.22, 1.48), (0.12, 0.03, 1.05), rx=0.14)
        parts[5].add_flat_box((sx, 0.68, 0.02), (0.11, 0.025, 0.62))
        parts[5].add_flat_box((sx, 0.34, -1.56), (0.12, 0.03, 0.68), rx=-0.09)

    if include_wheels:
        # Bake simple detailed wheels into rival GLBs so they roll with real tires/rims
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
        {"name": body_name,             "pbrMetallicRoughness": {"baseColorFactor": [*body_rgb, 1],    "metallicFactor": 0.62, "roughnessFactor": 0.20}},
        {"name": "Tinted Canopy Glass", "pbrMetallicRoughness": {"baseColorFactor": [0.05, 0.14, 0.22, 1], "metallicFactor": 0.72, "roughnessFactor": 0.12}},
        {"name": "Carbon Aero Kit",     "pbrMetallicRoughness": {"baseColorFactor": [0.04, 0.045, 0.06, 1], "metallicFactor": 0.42, "roughnessFactor": 0.38}},
        {"name": "Frost LED Beams",     "pbrMetallicRoughness": {"baseColorFactor": [0.88, 0.98, 1.0, 1],  "metallicFactor": 0.10, "roughnessFactor": 0.18}},
        {"name": "Ruby Tail Light Bar", "pbrMetallicRoughness": {"baseColorFactor": [0.98, 0.12, 0.14, 1], "metallicFactor": 0.12, "roughnessFactor": 0.20}},
        {"name": accent_name,           "pbrMetallicRoughness": {"baseColorFactor": [*stripe_rgb, 1],  "metallicFactor": 0.30, "roughnessFactor": 0.30}},
        {"name": "Forged Trim & Exhaust", "pbrMetallicRoughness": {"baseColorFactor": [0.78, 0.82, 0.88, 1], "metallicFactor": 0.90, "roughnessFactor": 0.20}},
    ]
    return dump_parts_glb(glb_cls, body_name, parts, materials)


# ---------------------------------------------------------------------------
# 3. Seamless 200-Segment Coastal Circuit GLB (`coast-circuit.glb`)
# ---------------------------------------------------------------------------

def build_coast_circuit_glb(glb_cls) -> bytes:
    """Watertight 200-ring swept track with embedded asphalt + gantry textures, curbs, rails, arches & piers."""
    frames = sample_circuit_spline(200)
    n_rings = len(frames)
    hw = ROAD_HALF_WIDTH  # 9.0 m
    curb_w = 0.85
    wall_w = 0.55

    parts = [MeshPart(i) for i in range(9)]
    # 0: Textured Asphalt Deck (embedded 512x512 PNG)
    # 1: Concrete Underdeck & Piers
    # 2: Coral Curbs
    # 3: White Curbs
    # 4: Barrier Concrete Base
    # 5: Metallic Blue-Grey Top Crash Rail
    # 6: Skybridge Steel Arches (coral/gold alternating)
    # 7: Skybridge Cyan/Mint Arches
    # 8: Textured Start/Finish Gantry Banner (embedded 512x128 PNG)

    # Smooth continuous asphalt surface (u across road [0..1], v tiled every 14m)
    road_grid, road_uvs = [], []
    # Underneath bridge slab
    under_grid = []
    # Left and Right concrete barriers + top steel rails
    bar_l_grid, bar_r_grid = [], []
    rail_l_grid, rail_r_grid = [], []

    for i in range(n_rings + 1):
        pos, fwd, right, dist, total_len = frames[i % n_rings]
        if i == n_rings:
            dist = total_len
        v_coord = dist / 14.0
        px, py, pz = pos
        rx, _, rz = right

        def pt(lat, dy):
            return (px + rx * lat, py + dy, pz + rz * lat)

        road_grid.append([pt(-hw, 0.0), pt(0.0, 0.0), pt(hw, 0.0)])
        road_uvs.append([(0.0, v_coord), (0.5, v_coord), (1.0, v_coord)])

        under_grid.append([
            pt(-hw - curb_w - wall_w, -0.05),
            pt(-hw - curb_w, -0.45),
            pt( hw + curb_w, -0.45),
            pt( hw + curb_w + wall_w, -0.05),
        ])

        bar_l_grid.append([
            pt(-hw - curb_w, 0.05),
            pt(-hw - curb_w - 0.14, 0.88),
            pt(-hw - curb_w - wall_w, 0.88),
            pt(-hw - curb_w - wall_w, -0.05),
        ])
        bar_r_grid.append([
            pt(hw + curb_w + wall_w, -0.05),
            pt(hw + curb_w + wall_w, 0.88),
            pt(hw + curb_w + 0.14, 0.88),
            pt(hw + curb_w, 0.05),
        ])
        rail_l_grid.append([
            pt(-hw - curb_w - 0.10, 0.90),
            pt(-hw - curb_w - 0.10, 1.24),
            pt(-hw - curb_w - 0.36, 1.24),
            pt(-hw - curb_w - 0.36, 0.90),
        ])
        rail_r_grid.append([
            pt(hw + curb_w + 0.36, 0.90),
            pt(hw + curb_w + 0.36, 1.24),
            pt(hw + curb_w + 0.10, 1.24),
            pt(hw + curb_w + 0.10, 0.90),
        ])

    parts[0].add_smooth_grid(road_grid, road_uvs, closed_u=False, closed_v=False, flip=True)
    parts[1].add_smooth_grid(under_grid, closed_u=False, closed_v=False, flip=False)
    parts[4].add_smooth_grid(bar_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[4].add_smooth_grid(bar_r_grid, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_r_grid, closed_u=False, closed_v=True, flip=False)
    assert sum(n[1] for n in parts[0].normals) / max(1, len(parts[0].normals)) > 0.9, "road normal must point +Y"

    # Alternating red & white beveled curbs (watertight between every ring)
    for i in range(n_rings):
        p0, _, r0, _, _ = frames[i]
        p1, _, r1, _, _ = frames[(i + 1) % n_rings]
        target = parts[2] if (i // 2) % 2 == 0 else parts[3]
        for side in (-1.0, 1.0):
            in_lat = side * hw
            out_lat = side * (hw + curb_w)
            a0 = (p0[0] + r0[0] * in_lat, p0[1], p0[2] + r0[2] * in_lat)
            b0 = (p0[0] + r0[0] * out_lat, p0[1] + 0.08, p0[2] + r0[2] * out_lat)
            a1 = (p1[0] + r1[0] * in_lat, p1[1], p1[2] + r1[2] * in_lat)
            b1 = (p1[0] + r1[0] * out_lat, p1[1] + 0.08, p1[2] + r1[2] * out_lat)
            if side < 0:
                target.add_flat_quad(a0, a1, b1, b0)
            else:
                target.add_flat_quad(a0, b0, b1, a1)

    # Concrete viaduct support piers along elevated sections (every 7th ring where py > 1.1)
    for i in range(0, n_rings, 7):
        pos, fwd, right, _, _ = frames[i]
        if pos[1] > 1.05:
            yaw = math.atan2(fwd[0], fwd[2])
            pier_top = pos[1] - 0.35
            pier_bot = -3.4
            h = pier_top - pier_bot
            cy = 0.5 * (pier_top + pier_bot)
            for lat in (-5.6, 5.6):
                parts[1].add_flat_box((pos[0] + right[0] * lat, cy, pos[2] + right[2] * lat), (1.35, h, 1.55), ry=yaw)
            parts[1].add_flat_box((pos[0], pier_top - 0.45, pos[2]), (14.5, 0.90, 1.75), ry=yaw)

    # Curved Rainbow Skybridge tubular arches spanning elevated straight/crest (z in [24, 96])
    arch_rings = [i for i, f in enumerate(frames) if 22.0 <= f[0][2] <= 98.0 and f[0][0] < 24.0]
    for idx, ri in enumerate(arch_rings[::5][:6]):
        pos, _, right, _, _ = frames[ri]
        part_idx = 6 if idx % 2 == 0 else 7
        span_pts = []
        n_arc = 14
        for a in range(n_arc + 1):
            t = a / n_arc
            lat = -10.3 + 20.6 * t
            arch_y = pos[1] + math.sin(math.pi * t) * 8.2 - 0.2
            span_pts.append((pos[0] + right[0] * lat, arch_y, pos[2] + right[2] * lat))
        for p_a, p_b in zip(span_pts, span_pts[1:]):
            parts[part_idx].add_tube_segment(p_a, p_b, 0.34, 0.34, sides=10)

    # Sculpted Start/Finish Gantry at z = -26.0 (centered cleanly on grid_zone)
    gz = -26.0
    gy = 0.30
    for sx in (-10.6, 10.6):
        parts[5].add_flat_box((sx, gy + 3.4, gz), (0.85, 7.2, 1.05))
        parts[4].add_flat_box((sx, gy + 0.9, gz), (1.15, 2.0, 1.35))
    parts[5].add_flat_box((0.0, gy + 6.95, gz), (22.4, 0.55, 1.10))
    # Front/back textured gantry banner faces
    parts[8].add_flat_quad(
        (-9.6, gy + 5.15, gz - 0.58), ( 9.6, gy + 5.15, gz - 0.58),
        ( 9.6, gy + 6.90, gz - 0.58), (-9.6, gy + 6.90, gz - 0.58),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )
    parts[8].add_flat_quad(
        ( 9.6, gy + 5.15, gz + 0.58), (-9.6, gy + 5.15, gz + 0.58),
        (-9.6, gy + 6.90, gz + 0.58), ( 9.6, gy + 6.90, gz + 0.58),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )

    asphalt_png = tarmac_texture_png(512, 512)
    banner_png = gantry_banner_png(512, 128)
    materials = [
        {"name": "Textured Coastal Asphalt", "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1], "baseColorTexture": {"index": 0}, "metallicFactor": 0.04, "roughnessFactor": 0.84}},
        {"name": "Viaduct Concrete",         "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.53, 0.58, 1], "metallicFactor": 0.05, "roughnessFactor": 0.82}},
        {"name": "Coral Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.22, 0.20, 1], "metallicFactor": 0.05, "roughnessFactor": 0.58}},
        {"name": "Ivory Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [0.94, 0.95, 0.97, 1], "metallicFactor": 0.05, "roughnessFactor": 0.55}},
        {"name": "Jersey Barrier",           "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.80, 0.84, 1], "metallicFactor": 0.12, "roughnessFactor": 0.68}},
        {"name": "Steel Guardrail",          "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.30, 0.42, 1], "metallicFactor": 0.65, "roughnessFactor": 0.34}},
        {"name": "Sky Arch Warm",            "pbrMetallicRoughness": {"baseColorFactor": [0.96, 0.58, 0.18, 1], "metallicFactor": 0.35, "roughnessFactor": 0.32}},
        {"name": "Sky Arch Cyan",            "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.78, 0.88, 1], "metallicFactor": 0.35, "roughnessFactor": 0.32}},
        {"name": "Gantry Banner",            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1], "baseColorTexture": {"index": 1}, "metallicFactor": 0.18, "roughnessFactor": 0.42}},
    ]
    return dump_parts_glb(glb_cls, "Prism Coast Circuit", parts, materials, embedded_pngs=[asphalt_png, banner_png])


# ---------------------------------------------------------------------------
# 4. High-Detail Coastal Scenery GLB (`coast-scenery.glb`)
# ---------------------------------------------------------------------------

def build_coast_scenery_glb(glb_cls) -> bytes:
    """Coastal islands, curved multi-frond palms, lighthouse, grandstands & corner chevrons."""
    parts = [MeshPart(i) for i in range(7)]
    # 0: Warm beach sand, 1: Coastal hillside grass, 2: Palm wood/bark,
    # 3: Palm foliage, 4: Lighthouse white & roofs, 5: Coral/red accents, 6: Amber corner chevrons & grandstand steel

    def add_island(cx, cz, rx, rz, h):
        # Sculpted coastal island dome (smooth organic rings)
        n_ang = 20
        rings = []
        for ir, (frac, yy) in enumerate(((1.0, -3.2), (0.86, -1.6), (0.68, -0.4), (0.48, h * 0.45), (0.24, h * 0.88), (0.04, h))):
            row = []
            for k in range(n_ang):
                ang = math.tau * k / n_ang
                wob = 1.0 + 0.12 * math.sin(3.0 * ang + cx) + 0.07 * math.cos(5.0 * ang - cz)
                row.append((cx + rx * frac * wob * math.cos(ang), yy, cz + rz * frac * wob * math.sin(ang)))
            rings.append(row)
        parts[0].add_smooth_grid(rings[:3], closed_u=False, closed_v=True)
        parts[1].add_smooth_grid(rings[2:], closed_u=False, closed_v=True)

    def add_palm(bx, by, bz, height, lean_x, lean_z):
        pts = [
            (bx + lean_x * (t ** 1.4), by + height * t, bz + lean_z * (t ** 1.4), 0.34 * (1.0 - 0.58 * t))
            for t in (0.0, 0.25, 0.55, 0.82, 1.0)
        ]
        for a, b in zip(pts, pts[1:]):
            parts[2].add_tube_segment(a[:3], b[:3], a[3], b[3], sides=7)
        top = pts[-1][:3]
        for f in range(7):
            ang = math.tau * f / 7.0 + bx * 0.2
            ca, sa = math.cos(ang), math.sin(ang)
            f0 = top
            f1 = (top[0] + ca * 1.4, top[1] + 0.65, top[2] + sa * 1.4)
            f2 = (top[0] + ca * 2.8, top[1] + 0.18, top[2] + sa * 2.8)
            f3 = (top[0] + ca * 3.8, top[1] - 0.62, top[2] + sa * 3.8)
            perp = (-sa * 0.42, 0.0, ca * 0.42)
            for p_a, p_b, w_a, w_b in ((f0, f1, 0.55, 0.95), (f1, f2, 0.95, 0.72), (f2, f3, 0.72, 0.18)):
                l_a = (p_a[0] - perp[0] * w_a, p_a[1], p_a[2] - perp[2] * w_a)
                r_a = (p_a[0] + perp[0] * w_a, p_a[1], p_a[2] + perp[2] * w_a)
                l_b = (p_b[0] - perp[0] * w_b, p_b[1], p_b[2] - perp[2] * w_b)
                r_b = (p_b[0] + perp[0] * w_b, p_b[1], p_b[2] + perp[2] * w_b)
                parts[3].add_flat_quad(l_a, l_b, r_b, r_a)
                parts[3].add_flat_quad(l_a, r_a, r_b, l_b)

    # Bayside & Outer Coastal Islands (kept safely outside the 18m circuit!)
    islands = [
        (-42.0,  28.0, 22.0, 24.0, 4.2),
        (-48.0, 118.0, 28.0, 26.0, 6.0),
        ( 78.0,  36.0, 34.0, 38.0, 7.5),   # Central lagoon island inside circuit loop
        (215.0,  96.0, 26.0, 28.0, 5.5),   # Lighthouse cape
        (212.0, -48.0, 24.0, 24.0, 4.5),
        ( 76.0,-128.0, 30.0, 22.0, 4.8),
        (-36.0, -78.0, 20.0, 18.0, 3.6),
    ]
    for cx, cz, rx, rz, h in islands:
        add_island(cx, cz, rx, rz, h)

    palms = [
        (-38.0, 0.2, 22.0, 7.2, 1.3, 0.6), (-46.0, 0.8, 34.0, 8.0, -1.1, 0.9),
        ( 66.0, 2.2, 28.0, 8.5, 1.5, -0.8), ( 88.0, 2.8, 44.0, 9.2, -1.2, 1.1),
        ( 74.0, 2.0, 52.0, 7.6, 0.8, 1.4),  ( 92.0, 1.4, 18.0, 7.8, 1.6, 0.5),
        (-42.0, 1.2, 112.0, 8.4, 1.2, -1.0), ( 70.0, 0.6, -124.0, 7.5, -1.3, 0.8),
        (206.0, 0.8, -44.0, 7.8, 1.0, 1.2),  (-33.0, 0.4, -74.0, 6.8, 0.9, -0.8),
    ]
    for p in palms:
        add_palm(*p)

    # Tall Coastal Lighthouse on Cape (212, 94)
    lhx, lhz = 212.0, 94.0
    parts[4].add_tube_segment((lhx, -1.5, lhz), (lhx,  6.5, lhz), 3.6, 2.9, sides=14)
    parts[5].add_tube_segment((lhx,  6.5, lhz), (lhx, 12.5, lhz), 2.9, 2.3, sides=14)
    parts[4].add_tube_segment((lhx, 12.5, lhz), (lhx, 18.5, lhz), 2.3, 1.9, sides=14)
    parts[6].add_tube_segment((lhx, 18.5, lhz), (lhx, 19.6, lhz), 2.6, 2.6, sides=14)  # Balcony
    parts[6].add_tube_segment((lhx, 19.6, lhz), (lhx, 22.2, lhz), 1.5, 1.5, sides=12)  # Beacon housing
    parts[5].add_tube_segment((lhx, 22.2, lhz), (lhx, 25.0, lhz), 1.9, 0.1, sides=12)  # Red conical cap

    # Multi-tier Spectator Grandstand along West side of Start/Finish straight (x = -19.5, z = -34..+2)
    for tier in range(5):
        tx = -16.8 - tier * 1.4
        ty = 0.6 + tier * 0.95
        parts[4].add_flat_box((tx, ty, -18.0), (1.6, 0.9, 34.0))
        parts[5 if tier % 2 == 0 else 6].add_flat_box((tx + 0.15, ty + 0.55, -18.0), (0.85, 0.25, 32.5))
    parts[6].add_flat_box((-19.2, 7.6, -18.0), (8.6, 0.35, 35.6), rz=-0.16)
    for cz in (-33.0, -23.0, -13.0, -3.0):
        parts[6].add_flat_box((-22.8, 3.8, cz), (0.55, 7.6, 0.55))

    # Corner Directional Chevron Signboards along Turn 1 outer wall and Harbor Sweeper
    frames = sample_circuit_spline(200)
    for i in list(range(38, 72, 6)) + list(range(148, 178, 6)):
        pos, fwd, right, _, _ = frames[i]
        yaw = math.atan2(fwd[0], fwd[2])
        sx = pos[0] - right[0] * 11.4
        sz = pos[2] - right[2] * 11.4
        parts[6].add_flat_box((sx, pos[1] + 2.35, sz), (0.28, 1.65, 3.8), ry=yaw)
        parts[5].add_flat_box((sx + right[0] * 0.18, pos[1] + 2.35, sz + right[2] * 0.18), (0.12, 1.05, 3.0), ry=yaw)

    materials = [
        {"name": "Golden Sand",       "pbrMetallicRoughness": {"baseColorFactor": [0.87, 0.76, 0.48, 1], "metallicFactor": 0.02, "roughnessFactor": 0.88}},
        {"name": "Lush Foliage",      "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.56, 0.34, 1], "metallicFactor": 0.02, "roughnessFactor": 0.90}},
        {"name": "Palm Bark",         "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.32, 0.20, 1], "metallicFactor": 0.02, "roughnessFactor": 0.92}},
        {"name": "Palm Fronds",       "pbrMetallicRoughness": {"baseColorFactor": [0.18, 0.66, 0.30, 1], "metallicFactor": 0.04, "roughnessFactor": 0.72}},
        {"name": "Architectural White", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.94, 0.96, 1], "metallicFactor": 0.12, "roughnessFactor": 0.55}},
        {"name": "Coastal Coral",     "pbrMetallicRoughness": {"baseColorFactor": [0.90, 0.22, 0.20, 1], "metallicFactor": 0.18, "roughnessFactor": 0.45}},
        {"name": "Harbor Steel & Amber", "pbrMetallicRoughness": {"baseColorFactor": [0.96, 0.66, 0.14, 1], "metallicFactor": 0.35, "roughnessFactor": 0.38}},
    ]
    return dump_parts_glb(glb_cls, "Prism Coast Scenery", parts, materials)


# ---------------------------------------------------------------------------
# 5. Physics Trimesh & Waypoint Export Helper
# ---------------------------------------------------------------------------

def build_physics_trimesh(num_rings: int = 80):
    """Build closed, watertight 80-ring trimesh road + 2.6m walls from the exact same spline."""
    frames = sample_circuit_spline(num_rings)
    verts = []
    # 4 verts per ring: left wall top (-10.0), left floor (-9.15), right floor (+9.15), right wall top (+10.0)
    for pos, _, right, _, _ in frames:
        px, py, pz = pos
        rx, _, rz = right
        verts.append((round(px - rx * 10.0, 4), round(py + 2.6, 4), round(pz - rz * 10.0, 4)))
        verts.append((round(px - rx * 9.15, 4), round(py, 4),       round(pz - rz * 9.15, 4)))
        verts.append((round(px + rx * 9.15, 4), round(py, 4),       round(pz + rz * 9.15, 4)))
        verts.append((round(px + rx * 10.0, 4), round(py + 2.6, 4), round(pz + rz * 10.0, 4)))

    tris = []
    for i in range(num_rings):
        j = (i + 1) % num_rings
        b0 = i * 4
        b1 = j * 4
        # Road floor: (left_i, right_i, left_j) & (right_i, right_j, left_j) -> +Y normal
        tris.append((b0 + 1, b0 + 2, b1 + 1))
        tris.append((b0 + 2, b1 + 2, b1 + 1))
        # Left guardrail wall facing inward (+right)
        tris.append((b0 + 0, b0 + 1, b1 + 0))
        tris.append((b0 + 1, b1 + 1, b1 + 0))
        # Right guardrail wall facing inward (-right)
        tris.append((b0 + 2, b0 + 3, b1 + 2))
        tris.append((b0 + 3, b1 + 3, b1 + 2))
    return verts, tris


def write_circuit_data_summary(out_path: Path):
    """Dump spline waypoints (32) and physics trimesh (80 rings) to JSON for scene generation."""
    total_len, min_r, max_slope = verify_circuit_geometry()
    wp_frames = sample_circuit_spline(32)
    waypoints = [[round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)] for f in wp_frames]
    verts, tris = build_physics_trimesh(80)
    data = {
        "lap_length_m": round(total_len, 2),
        "min_curve_radius_m": round(min_r, 2),
        "max_slope_deg": round(max_slope, 2),
        "waypoints_32": waypoints,
        "trimesh_vertices": verts,
        "trimesh_triangles": tris,
    }
    out_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def emit_rally_scene(repo_root: Path):
    """Write src/main.at, game.json, and showcase.json synchronized to the spline."""
    import hashlib

    rally_dir = repo_root / "showcases" / "ai-3d-games" / "arcade_rally_3d"
    wp_frames = sample_circuit_spline(32)
    waypoints = [[round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)] for f in wp_frames]
    verts, tris = build_physics_trimesh(80)

    def table_fn(name: str, vals: list[float]) -> str:
        lines = [f"fn {name}(idx int) float {{", "    let i = idx % 32"]
        for idx, v in enumerate(vals):
            lines.append(f"    if i == {idx} {{ return {v:.4f} }}")
        lines.append("    return 0.0\n}")
        return "\n".join(lines)

    verts_lines = ",\n".join(
        "                " + ", ".join(f"({v[0]:.4f}, {v[1]:.4f}, {v[2]:.4f})" for v in verts[i : i + 4])
        for i in range(0, len(verts), 4)
    )
    tris_lines = ",\n".join(
        "                " + ", ".join(f"({t[0]}, {t[1]}, {t[2]})" for t in tris[i : i + 6])
        for i in range(0, len(tris), 6)
    )

    main_at = f"""use resources: racer, rival_azure, rival_gold, rival_emerald, wheel_mesh, coast_circuit, coast_scenery

fn lap_signal(laps int, best int) float {{
    if laps > 0 && best > 0 {{ return 1.55 }}
    return 0.018
}}

{table_fn('pt_x', [w[0] for w in waypoints])}

{table_fn('pt_y', [w[1] for w in waypoints])}

{table_fn('pt_z', [w[2] for w in waypoints])}

fn rival_u(drive int, speed float, offset float) float {{
    let raw = (drive as float * speed + offset) % 32.0
    if raw < 0.0 {{ return raw + 32.0 }}
    return raw
}}

fn rival_x(drive int, speed float, offset float, lane float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let cx = math3d.lerp(pt_x(i0), pt_x(i0 + 1), f)
    let dx = pt_x(i0 + 1) - pt_x(i0)
    let dz = pt_z(i0 + 1) - pt_z(i0)
    let len = math3d.sqrt(dx * dx + dz * dz) + 0.0001
    let rx = (0.0 - dz) / len
    return cx + rx * lane
}}

fn rival_y(drive int, speed float, offset float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    return math3d.lerp(pt_y(i0), pt_y(i0 + 1), f) + 0.54
}}

fn rival_z(drive int, speed float, offset float, lane float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let cz = math3d.lerp(pt_z(i0), pt_z(i0 + 1), f)
    let dx = pt_x(i0 + 1) - pt_x(i0)
    let dz = pt_z(i0 + 1) - pt_z(i0)
    let len = math3d.sqrt(dx * dx + dz * dz) + 0.0001
    let rz = dx / len
    return cz + rz * lane
}}

fn rival_yaw(drive int, speed float, offset float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let dx0 = pt_x(i0 + 1) - pt_x(i0)
    let dz0 = pt_z(i0 + 1) - pt_z(i0)
    let dx1 = pt_x(i0 + 2) - pt_x(i0 + 1)
    let dz1 = pt_z(i0 + 2) - pt_z(i0 + 1)
    let dx = math3d.lerp(dx0, dx1, f)
    let dz = math3d.lerp(dz0, dz1, f)
    return math3d.atan2(dx, dz)
}}

node PrismCoast {{
    msg {{ TriggerEnter(str, int, str, int), CollisionStart(str, int, str, int) }}
    model {{
        var clock int = 0
        var last_split int = 0
        var best int = 0
        var laps int = 0
        var sector int = 0
        var boost float = 0.0
        var contact float = 0.0
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            .boost = math3d.damp(.boost, 0.0, 1.9, 0.016666667)
            .contact = math3d.damp(.contact, 0.0, 5.0, 0.016666667)
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            if body == "car" {{
                if sensor == "boost_zone" {{
                    .boost = 1.0
                    if .sector == 0 {{
                        .last_split = .clock
                        .sector = 1
                    }}
                }}
                if sensor == "boost_pad_1" || sensor == "boost_pad_2" {{
                    .boost = 1.0
                }}
                if sensor == "cliff_zone" && .sector == 1 {{
                    .sector = 2
                }}
                if sensor == "harbor_zone" && .sector == 2 {{
                    .sector = 3
                }}
                if sensor == "grid_zone" && .sector == 3 {{
                    let split = .clock - .last_split
                    if .best == 0 || split < .best {{ .best = split }}
                    .laps = .laps + 1
                    .sector = 0
                }}
            }}
        }}
        .CollisionStart(first str, first_index int, second str, second_index int) -> {{
            if first == "car" || second == "car" {{ .contact = 1.0 }}
        }}
    }}
    view-3d {{
        sky3d horizon {{
            sun_direction: (0.42, 0.72, 0.14)
            turbidity: 2.0
            rayleigh: 1.9
            mie_coefficient: 0.004
            mie_directional_g: 0.78
            exposure: 1.15
        }}
        envLight coast {{
            kind: "sky"
            intensity: 1.05
            sky_color: (0.28, 0.62, 0.94)
            horizon_color: (0.76, 0.89, 0.92)
            ground_color: (0.28, 0.40, 0.40)
        }}
        hemisphereLight fill {{
            sky_color: (0.62, 0.82, 1.0)
            ground_color: (0.31, 0.45, 0.42)
            energy: 0.95
        }}
        directionalLight sun {{
            direction: (0.46, 0.82, 0.35)
            color: (1.0, 0.93, 0.78)
            energy: 1.85
        }}
        fog3d sea_air {{
            mode: "linear"
            color: (0.50, 0.76, 0.90)
            near: 160.0
            far: 440.0
        }}
        postfx3d bright_day {{
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.14 + .boost * 0.28
            bloom_threshold: 0.95
            bloom_radius: 0.44
        }}
        camera3d lens {{ fov: 60.0 + .boost * 18.0 }}
        cameraController3d chase {{
            mode: "follow"
            target_node: "chassis"
            target: (0.0, 1.15, 0.0)
            distance: 7.4
            min_distance: 4.5
            max_distance: 13.0
            yaw: 0.0
            pitch: -0.26
            damping: 8.5
            follow_heading: true
        }}
        physicsWorld3d course {{ max_substeps: 8 }}

        model3d circuit {{
            model: coast_circuit
            position: (0.0, 0.0, 0.0)
        }}
        model3d scenery {{
            model: coast_scenery
            position: (0.0, 0.0, 0.0)
        }}
        primitive3d turquoise_sea {{
            kind: "box"
            position: (85.0, -2.85, 22.0)
            width: 720.0
            height: 0.30
            depth: 720.0
            color: (0.035, 0.58, 0.74)
            metallic: 0.18
            roughness: 0.30
        }}

        model3d chassis {{
            model: racer
            position: (0.0, 0.78, -22.0)
        }}
        rigidBody3d car {{
            target_node: "chassis"
            body_type: "dynamic"
            linear_damping: 0.32
            angular_damping: 2.2
            ccd_enabled: true
        }}
        collider3d coachwork {{
            body: "car"
            shape: "box"
            half_extents: (0.86, 0.28, 2.05)
            mass: 160.0
            friction: 0.48
        }}
        model3d left_front {{
            model: wheel_mesh
            position: (0.88, 0.65, -20.68)
        }}
        model3d right_front {{
            model: wheel_mesh
            position: (-0.88, 0.65, -20.68)
        }}
        model3d left_rear {{
            model: wheel_mesh
            position: (0.88, 0.65, -23.32)
        }}
        model3d right_rear {{
            model: wheel_mesh
            position: (-0.88, 0.65, -23.32)
        }}
        vehicleController3d driver {{
            body: "car"
            wheel_nodes: ["left_front", "right_front", "left_rear", "right_rear"]
            wheel_radius: 0.35
            rest_length: 0.42
            suspension_travel: 0.22
            suspension_stiffness: 34.0
            suspension_damping: 5.5
            max_steer_deg: 30.0
            max_engine_force: 460.0
            max_brake_force: 1800.0
        }}

        model3d rival_1 {{
            model: rival_azure
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0225, 2.15, 3.6), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0225, 2.15), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0225, 2.15, 3.6))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0225, 2.15)
        }}
        model3d rival_2 {{
            model: rival_gold
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0210, 2.55, -3.6), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0210, 2.55), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0210, 2.55, -3.6))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0210, 2.55)
        }}
        model3d rival_3 {{
            model: rival_emerald
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0195, 2.95, 0.0), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0195, 2.95), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0195, 2.95, 0.0))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, 0.0195, 2.95)
        }}

        primitive3d roadway_reference {{
            kind: "box"
            width: 0.1
            height: 0.1
            depth: 0.1
            transparent: true
            opacity: 0.0
        }}
        rigidBody3d roadway {{
            target_node: "roadway_reference"
            body_type: "fixed"
        }}
        collider3d roadway_mesh {{
            body: "roadway"
            shape: "trimesh"
            friction: 0.78
            vertices: [
{verts_lines}
            ]
            triangles: [
{tris_lines}
            ]
        }}

        primitive3d boost_stripe {{
            kind: "box"
            position: (0.0000, 0.3200, 4.0000)
            width: 17.60
            height: 0.045
            depth: 2.60
            color: (0.20, 0.94, 0.85)
            emissive: (0.05, 0.65, 0.55)
        }}
        rigidBody3d boost_zone {{
            target_node: "boost_stripe"
            body_type: "fixed"
            trigger_velocity: (0.0, 0.0, 8.5)
        }}
        collider3d boost_sensor {{
            body: "boost_zone"
            shape: "box"
            half_extents: (8.80, 1.50, 1.30)
            is_sensor: true
        }}
        primitive3d cliff_stripe {{
            kind: "box"
            position: (66.7640, 4.6000, 146.4150)
            rotation: (0.0, 1.48, 0.0)
            width: 17.60
            height: 0.045
            depth: 1.60
            color: (0.29, 0.54, 0.98)
            emissive: (0.06, 0.18, 0.45)
        }}
        rigidBody3d cliff_zone {{
            target_node: "cliff_stripe"
            body_type: "fixed"
        }}
        collider3d cliff_sensor {{
            body: "cliff_zone"
            shape: "box"
            half_extents: (8.80, 1.60, 1.80)
            is_sensor: true
        }}
        primitive3d boost_stripe_2 {{
            kind: "box"
            position: (158.2570, 1.8700, 88.2900)
            rotation: (-0.03, 2.65, 0.0)
            width: 16.00
            height: 0.045
            depth: 2.40
            color: (0.20, 0.94, 0.85)
            emissive: (0.05, 0.58, 0.50)
        }}
        rigidBody3d boost_pad_2 {{
            target_node: "boost_stripe_2"
            body_type: "fixed"
            trigger_velocity: (4.0, 0.0, -7.2)
        }}
        collider3d boost_sensor_2 {{
            body: "boost_pad_2"
            shape: "box"
            half_extents: (8.00, 1.50, 1.40)
            is_sensor: true
        }}
        primitive3d boost_stripe_1 {{
            kind: "box"
            position: (175.9740, 0.3200, 0.8790)
            width: 16.80
            height: 0.045
            depth: 2.40
            color: (0.20, 0.94, 0.85)
            emissive: (0.05, 0.58, 0.50)
        }}
        rigidBody3d boost_pad_1 {{
            target_node: "boost_stripe_1"
            body_type: "fixed"
            trigger_velocity: (0.0, 0.0, -8.5)
        }}
        collider3d boost_sensor_1 {{
            body: "boost_pad_1"
            shape: "box"
            half_extents: (8.40, 1.50, 1.40)
            is_sensor: true
        }}
        primitive3d harbor_stripe {{
            kind: "box"
            position: (174.5770, 0.2900, -21.6030)
            width: 17.60
            height: 0.045
            depth: 1.80
            color: (0.94, 0.62, 0.16)
            emissive: (0.35, 0.18, 0.02)
        }}
        rigidBody3d harbor_zone {{
            target_node: "harbor_stripe"
            body_type: "fixed"
        }}
        collider3d harbor_sensor {{
            body: "harbor_zone"
            shape: "box"
            half_extents: (8.80, 1.50, 1.60)
            is_sensor: true
        }}
        primitive3d grid_stripe {{
            kind: "box"
            position: (0.0000, 0.3200, -26.0000)
            width: 17.80
            height: 0.045
            depth: 2.20
            color: (0.92, 0.96, 0.98)
            albedo_map: "assets/grid-marking.png"
        }}
        rigidBody3d grid_zone {{
            target_node: "grid_stripe"
            body_type: "fixed"
        }}
        collider3d grid_sensor {{
            body: "grid_zone"
            shape: "box"
            half_extents: (8.90, 1.50, 1.20)
            is_sensor: true
        }}

        primitive3d jumbotron_post {{
            kind: "cylinder"
            position: (11.2, 1.8, -0.8)
            radius: 0.42
            height: 6.8
            color: (0.16, 0.24, 0.34)
        }}
        primitive3d jumbotron_frame {{
            kind: "box"
            position: (11.2, 4.8, -0.8)
            width: 4.60
            height: 2.10
            depth: 0.34
            color: (0.12, 0.20, 0.30)
        }}
        primitive3d lap_indicator {{
            kind: "box"
            position: (11.2, 4.8, -1.02)
            width: 4.20
            height: 1.75
            depth: 0.22
            color: (0.04, 0.05, 0.07)
            emissive: (lap_signal(.laps, .best), 0.018, lap_signal(.laps, .best) * 0.55)
        }}

        pointLight boost_glow {{
            position: (0.0, 1.2, 4.0)
            color: (0.18, 1.0, 0.76)
            energy: 2.5 + .boost * 8.0
            distance: 10.0
        }}
        particleEmitter3d boost_mist {{
            position: (0.0, 0.5, 4.0)
            emit_shape: "sphere"
            emit_radius: 3.4
            rate: 24.0
            max_particles: 48
            lifetime_min: 0.32
            lifetime_max: 0.75
            velocity_min: (-0.4, 0.24, -0.25)
            velocity_max: (0.4, 0.92, 0.25)
            size_start: 0.09
            size_end: 0.03
            color_start: (0.16, 1.0, 0.84)
            albedo_map: "assets/throttle-flare.png"
            seed: 67
        }}
        particleEmitter3d surf_dust {{
            position: (-11.0, 0.12, 18.0)
            emit_shape: "sphere"
            emit_radius: 1.2
            rate: 16.0
            max_particles: 32
            lifetime_min: 0.55
            lifetime_max: 0.95
            velocity_min: (-0.25, 0.15, -0.35)
            velocity_max: (0.25, 0.62, 0.10)
            size_start: 0.11
            size_end: 0.28
            color_start: (0.87, 0.73, 0.55)
            albedo_map: "assets/tire-dust.png"
            seed: 187
        }}
        particleEmitter3d tail_flare {{
            target_node: "chassis"
            position: (0.0, -0.05, -2.18)
            burst_event: "TriggerEnter"
            burst_source: "boost_zone"
            burst_event_count: 36
            max_particles: 96
            lifetime_min: 0.38
            lifetime_max: 0.88
            velocity_min: (-0.55, 0.05, -4.8)
            velocity_max: (0.55, 0.55, -2.6)
            size_start: 0.24
            size_end: 0.06
            color_start: (0.15, 1.10, 1.33)
            blending: "additive"
            albedo_map: "assets/throttle-flare.png"
            seed: 101
        }}
        particleEmitter3d drift_sparks {{
            target_node: "chassis"
            position: (0.0, -0.30, -1.32)
            rate: 14.0
            max_particles: 64
            lifetime_min: 0.16
            lifetime_max: 0.38
            velocity_min: (-1.1, 0.22, -2.8)
            velocity_max: (1.1, 0.85, -1.2)
            size_start: 0.09
            size_end: 0.02
            color_start: (1.1, 0.72, 0.22)
            blending: "additive"
            albedo_map: "assets/drift-spark.png"
            seed: 211
        }}
        particleEmitter3d suspension_dust {{
            target_node: "chassis"
            position: (0.0, -0.38, -1.32)
            burst_event: "CollisionStart"
            burst_source: "car"
            burst_event_count: 14
            max_particles: 76
            lifetime_min: 0.46
            lifetime_max: 0.80
            velocity_min: (-0.72, 0.18, -0.85)
            velocity_max: (0.72, 0.71, 0.43)
            size_start: 0.10
            size_end: 0.30
            color_start: (0.82, 0.75, 0.65)
            albedo_map: "assets/tire-dust.png"
            seed: 137
        }}
    }}
}}
"""
    (rally_dir / "src" / "main.at").write_text(main_at, encoding="utf-8")

    game_json = {
        "project": "src",
        "profile": "wave2",
        "backend": "av",
        "size": "1280x720",
        "title": "Prism Coast Rally",
        "game": "none",
        "hud": "rally",
        "rally": {
            "total_laps": 3,
            "spawn_position": [0.0, 0.78, -22.0],
            "spawn_yaw": 0.0,
            "rival_nodes": ["rival_1", "rival_2", "rival_3"],
            "waypoints": waypoints,
            "checkpoints": [
                {"sensor": "boost_zone", "position": [0.0, 0.80, 4.0], "yaw": 0.0},
                {"sensor": "cliff_zone", "position": [66.764, 5.10, 146.415], "yaw": 1.48},
                {"sensor": "harbor_zone", "position": [174.577, 0.80, -21.603], "yaw": 3.1416},
                {"sensor": "grid_zone", "position": [0.0, 0.80, -26.0], "yaw": 0.0},
            ],
        },
        "audio": {
            "drive_loop": "assets/motor-loop.wav",
            "drift_loop": "assets/drift-loop.wav",
            "boost": "assets/boost-burst.wav",
            "countdown": "assets/countdown-beep.wav",
            "checkpoint": "assets/checkpoint-chime.wav",
            "collision": "assets/wall-thud.wav",
            "finish": "assets/finish-fanfare.wav",
        },
    }
    (rally_dir / "game.json").write_text(json.dumps(game_json, indent=2) + "\n", encoding="utf-8")

    origins = {
        "assets/boost-burst.wav": "Original synthesized nitro boost turbo sweep.",
        "assets/checkpoint-chime.wav": "Original synthesized two-tone sector checkpoint chime.",
        "assets/coast-circuit.glb": "Original 200-segment seamless spline coastal circuit GLB with embedded tarmac/gantry textures, curbs, rails, arches, and viaduct piers.",
        "assets/coast-scenery.glb": "Original sculpted bay islands, palm trees, lighthouse, grandstands, and corner chevrons GLB.",
        "assets/coral-arrow.glb": "Original sculpted Coral Arrow GT supercar GLB with aero wing, glass canopy, LED lamps, and racing stripes.",
        "assets/countdown-beep.wav": "Original synthesized race start countdown beep.",
        "assets/drift-loop.wav": "Original synthesized seamless tire drift screech loop.",
        "assets/drift-spark.png": "Original 128x128 additive drift spark streak sprite.",
        "assets/finish-fanfare.wav": "Original synthesized finish line major triad fanfare.",
        "assets/grid-marking.png": "Original 256x256 finish line checker texture.",
        "assets/motor-loop.wav": "Original phase-aligned harmonic engine loop.",
        "assets/rival-azure.glb": "Original sculpted Azure Rival GT supercar GLB with baked wheels.",
        "assets/rival-emerald.glb": "Original sculpted Emerald Rival GT supercar GLB with baked wheels.",
        "assets/rival-gold.glb": "Original sculpted Gold Rival GT supercar GLB with baked wheels.",
        "assets/throttle-flare.png": "Original 128x128 additive spark sprite for the boost trail.",
        "assets/tire-dust.png": "Original 128x128 granular tire dust sprite.",
        "assets/wall-thud.wav": "Original synthesized guardrail collision thud.",
        "assets/wheel.glb": "Original forged 5-spoke Y-split alloy wheel GLB with tire, rotor, and caliper.",
    }
    local_files = []
    for p in sorted((rally_dir / "assets").iterdir()):
        if p.is_file() and p.name != "LICENSE.md":
            rel = p.relative_to(rally_dir).as_posix()
            local_files.append({
                "path": rel,
                "license": "CC0-1.0",
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "origin": origins[rel],
            })
    showcase_path = rally_dir / "showcase.json"
    sc = json.loads(showcase_path.read_text(encoding="utf-8"))
    sc["plan"] = "PLAN-050"
    sc["wave"] = "F1.5-GT"
    sc["upstream_contracts"] = [
        "auto-ui/PLAN-175", "auto-ui/PLAN-176", "auto-ui/PLAN-177",
        "auto-ui/PLAN-178", "auto-ui/PLAN-191", "auto-ui/PLAN-192",
    ]
    sc["assets"]["local_files"] = local_files
    showcase_path.write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true")
    args = parser.parse_args()
    if args.emit_scene:
        emit_rally_scene(Path(__file__).resolve().parents[1])
        print("Emitted Rally scene files successfully.")
