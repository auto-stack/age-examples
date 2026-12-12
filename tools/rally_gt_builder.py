#!/usr/bin/env python3
"""High-detail procedural GT supercars, multi-stage banked 3D circuits, boost chevrons & scenery."""

from __future__ import annotations

import hashlib
import json
import math
import struct
import zlib
from pathlib import Path

# ---------------------------------------------------------------------------
# Stage 1: Prism Coast (Beginner, ~721 m lap, 18 m tarmac width)
# Preserves exact F1.5/Wave 2 coordinates so verify_wave2_gate.py stays 100% green.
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

# ---------------------------------------------------------------------------
# Stage 2: Azure Canyon (Intermediate, ~860 m lap, 16.5 m width, 20 m climb)
# ---------------------------------------------------------------------------

STAGE2_CONTROL_POINTS = [
    (  0.0,  0.40, -64.0,  0.0),   # 00 Start straight entry
    (  0.0,  0.40, -24.0,  0.0),   # 01 Start Grid & Gantry
    (  0.0,  0.65,  10.0,  0.0),   # 02 Launch Boost -> Canyon ascent
    (  0.0,  5.20,  48.0,  0.0),   # 03 Steep climb ~7.2 deg
    (  8.0, 12.80,  92.0, -5.0),   # 04 Viaduct ascent
    ( 36.0, 18.80, 136.0,  9.0),   # 05 Turn 1 canyon overlook (banked left)
    ( 88.0, 20.60, 150.0,  4.0),   # 06 Summit ridge (cliff_zone ~20.6m)
    (142.0, 17.80, 134.0, 10.0),   # 07 Downhill canyon sweeper (boost_pad_2)
    (180.0, 12.20,  88.0,  6.0),   # 08 Canyon S-chicane entry
    (164.0,  7.60,  38.0, -9.0),   # 09 Canyon S-chicane apex (right bank)
    (180.0,  3.80, -12.0, -6.0),   # 10 Chicane exit boost straight (boost_pad_1)
    (182.0,  1.60, -56.0,  4.0),   # 11 Harbor descent (harbor_zone)
    (150.0,  0.70, -96.0, 10.0),   # 12 Fast banked harbor hairpin
    (102.0,  0.40, -116.0, 5.0),   # 13 South coastal straight
    ( 48.0,  0.40, -116.0, 4.0),   # 14 Final approach
    ( 14.0,  0.40, -96.0,  3.0),   # 15 Smooth merge to grid
]

# ---------------------------------------------------------------------------
# Stage 3: Skyway Coaster (Expert 3D, ~1100 m, 16 m width, 31 m helix + overpass)
# ---------------------------------------------------------------------------

STAGE3_CONTROL_POINTS = [
    (  0.0,  0.50, -72.0,  0.0),   # 00 Start straight entry
    (  0.0,  0.50, -24.0,  0.0),   # 01 Start Grid & Gantry
    (  0.0,  1.20,  16.0,  0.0),   # 02 Launch Boost -> Skyway helix ramp
    ( 16.0,  6.80,  66.0,  9.0),   # 03 Banked helix climb 1
    ( 62.0, 15.50, 114.0, 15.0),   # 04 Banked spiral climb 2
    (126.0, 23.80, 128.0, 16.0),   # 05 High cliff ascent
    (184.0, 29.80,  96.0, 14.0),   # 06 Spiral summit approach
    (204.0, 31.00,  52.0, 12.0),   # 07 Skyway Summit (~31m) -> cliff_zone
    (176.0, 28.00,  20.0,  6.0),   # 08 Overpass entry
    (126.0, 24.00,  14.0,  0.0),   # 09 HIGH OVERPASS CROSSING (y=24.0m)
    ( 84.0, 14.50,  -4.0, -8.0),   # 10 Coaster plunge! (boost_pad_2)
    ( 66.0,  5.20, -48.0, 12.0),   # 11 Valley pull-up banked bowl
    ( 94.0,  2.00, -88.0, 15.0),   # 12 Fast banked harbor bowl
    (148.0,  2.00, -96.0, 14.0),   # 13 East return underpass approach (boost_pad_1)
    (184.0,  2.20, -56.0, 14.0),   # 14 Outer harbor apex
    (164.0,  2.20, -10.0,  8.0),   # 15 Approaching underpass
    (126.0,  2.20,  14.0,  0.0),   # 16 LOW UNDERPASS CROSSING (y=2.2m, 21.8m below #09)
    ( 86.0,  1.80,  38.0, -6.0),   # 17 Clear NW exit (harbor_zone)
    ( 46.0,  1.20,  16.0, -6.0),   # 18 West return S-bend
    ( 44.0,  0.80, -48.0,  0.0),   # 19 Down-bay return
    ( 46.0,  0.50, -98.0,  8.0),   # 20 Final coaster bend
    ( 38.0,  0.50, -124.0, 10.0),  # 21 Wide sweeping south hairpin entry
    ( 16.0,  0.50, -130.0, 10.0),  # 22 Hairpin apex
    (  1.0,  0.50, -112.0, 4.0),   # 23 Align cleanly onto start straight
]

ROAD_HALF_WIDTH = 9.0  # Stage 1 default 18.0 m total tarmac width


def _catmull_rom_4(p0, p1, p2, p3, t: float):
    t2 = t * t
    t3 = t2 * t
    out = []
    for k in range(4):
        v = 0.5 * (
            (2.0 * p1[k])
            + (-p0[k] + p2[k]) * t
            + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
            + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3
        )
        out.append(v)
    return tuple(out)


def _normalize_pts(control_points):
    return [(p[0], p[1], p[2], p[3] if len(p) >= 4 else 0.0) for p in control_points]


def sample_circuit_spline(num_rings: int = 200, control_points=CIRCUIT_CONTROL_POINTS):
    """Return uniformly arc-length-parameterized 3D banked frames: (pos, fwd, right, up, dist, total_len)."""
    pts = _normalize_pts(control_points)
    n = len(pts)
    dense = []
    sub = 24
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(sub):
            dense.append(_catmull_rom_4(p0, p1, p2, p3, s / sub))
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
        bank_deg = a[3] + (b[3] - a[3]) * alpha
        rings.append((pos, bank_deg, target))

    frames = []
    for i, (pos, bank_deg, dist) in enumerate(rings):
        prev_p = rings[(i - 1) % num_rings][0]
        next_p = rings[(i + 1) % num_rings][0]
        tx, ty, tz = next_p[0] - prev_p[0], next_p[1] - prev_p[1], next_p[2] - prev_p[2]
        t_len = math.sqrt(tx * tx + ty * ty + tz * tz) + 1e-8
        fwd = (tx / t_len, ty / t_len, tz / t_len)
        rx, rz = -fwd[2], fwd[0]
        r_len = math.hypot(rx, rz) + 1e-8
        right_flat = (rx / r_len, 0.0, rz / r_len)
        up_flat = (
            right_flat[1] * fwd[2] - right_flat[2] * fwd[1],
            right_flat[2] * fwd[0] - right_flat[0] * fwd[2],
            right_flat[0] * fwd[1] - right_flat[1] * fwd[0],
        )
        u_len = math.sqrt(up_flat[0] ** 2 + up_flat[1] ** 2 + up_flat[2] ** 2) + 1e-8
        up_flat = (up_flat[0] / u_len, up_flat[1] / u_len, up_flat[2] / u_len)

        b = math.radians(bank_deg)
        cb, sb = math.cos(b), math.sin(b)
        right = (
            right_flat[0] * cb + up_flat[0] * sb,
            right_flat[1] * cb + up_flat[1] * sb,
            right_flat[2] * cb + up_flat[2] * sb,
        )
        up = (
            -right_flat[0] * sb + up_flat[0] * cb,
            -right_flat[1] * sb + up_flat[1] * cb,
            -right_flat[2] * sb + up_flat[2] * cb,
        )
        frames.append((pos, fwd, right, up, dist, total_len))
    return frames


def verify_stage_geometry(
    control_points,
    *,
    half_width: float = ROAD_HALF_WIDTH,
    min_radius_req: float = 24.0,
    max_slope_req: float = 13.5,
    min_elev_span_req: float = 4.0,
):
    """Assert smooth grades, curve radius, vertical span, and safe overpass clearance."""
    frames = sample_circuit_spline(180, control_points)
    n = len(frames)
    total_len = frames[0][5]
    ds = total_len / n
    min_r = 1e9
    max_slope_deg = 0.0
    ys = [f[0][1] for f in frames]
    elev_span = max(ys) - min(ys)

    for i in range(n):
        f0 = frames[i][1]
        f1 = frames[(i + 1) % n][1]
        h0 = math.hypot(f0[0], f0[2]) + 1e-8
        h1 = math.hypot(f1[0], f1[2]) + 1e-8
        dot = max(-1.0, min(1.0, (f0[0] * f1[0] + f0[2] * f1[2]) / (h0 * h1)))
        dtheta = math.acos(dot)
        if dtheta > 1e-4:
            min_r = min(min_r, (ds * h0) / dtheta)
        slope_deg = math.degrees(math.asin(max(-1.0, min(1.0, abs(f0[1])))))
        max_slope_deg = max(max_slope_deg, slope_deg)

    for i in range(n):
        pi = frames[i][0]
        for j in range(i + 18, n):
            circ_diff = min(j - i, n - (j - i))
            if circ_diff < 18:
                continue
            pj = frames[j][0]
            dxz = math.hypot(pi[0] - pj[0], pi[2] - pj[2])
            dy = abs(pi[1] - pj[1])
            if dxz < (half_width * 2.0 + 4.0):
                assert dy >= 10.0, f"Insufficient overpass clearance at rings ({i},{j}): dxz={dxz:.1f}m, dy={dy:.1f}m"
            elif dy < 8.0:
                assert dxz >= (half_width * 2.0 + 4.0), f"Same-level corridor overlap ({i},{j}): dxz={dxz:.1f}m, dy={dy:.1f}m"

    assert min_r >= min_radius_req, f"Corner too tight: min_radius={min_r:.1f}m < {min_radius_req}"
    assert max_slope_deg <= max_slope_req, f"Slope too steep: max_slope={max_slope_deg:.1f} deg > {max_slope_req}"
    assert elev_span >= min_elev_span_req, f"Elevation span too small: {elev_span:.1f}m < {min_elev_span_req}"
    return total_len, min_r, max_slope_deg, elev_span


def verify_circuit_geometry():
    """Backwards-compatible Stage 1 geometry verification returning (total_len, min_r, max_slope)."""
    total_len, min_r, max_slope_deg, _ = verify_stage_geometry(
        CIRCUIT_CONTROL_POINTS,
        half_width=ROAD_HALF_WIDTH,
        min_radius_req=30.0,
        max_slope_req=9.0,
        min_elev_span_req=5.0,
    )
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


def tarmac_texture_png(width: int = 512, height: int = 512, stripe_rgb=(242, 194, 58)) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        grain = ((x * 97 ^ y * 173 ^ x * y * 19) % 18) - 9
        g1 = math.exp(-((u - 0.30) / 0.11) ** 2)
        g2 = math.exp(-((u - 0.70) / 0.11) ** 2)
        groove = round(10 * max(g1, g2))
        base = 52 + grain - groove

        if 0.025 <= u <= 0.050 or 0.950 <= u <= 0.975:
            return (234, 238, 244)
        if 0.008 <= u < 0.025 or 0.975 < u <= 0.992:
            return (195, 72, 64) if (y // 64) % 2 == 0 else (232, 236, 240)
        if 0.491 <= u <= 0.509 and (y // 48) % 2 == 0:
            return stripe_rgb
        return (
            max(18, min(255, base)),
            max(20, min(255, base + 4)),
            max(24, min(255, base + 10)),
        )

    return encode_opaque_png(width, height, px)


def gantry_banner_png(width: int = 512, height: int = 128, accent_rgb=(64, 220, 245)) -> bytes:
    def px(x: int, y: int):
        u = x / (width - 1)
        v = y / (height - 1)
        if v < 0.16 or v > 0.84:
            sq = ((x // 16) + (y // 16)) % 2
            return (245, 249, 252) if sq == 0 else (24, 34, 52)
        if u < 0.22 or u > 0.78:
            stripe = int((u * 18 + v * 3)) % 3
            return ((238, 72, 56), accent_rgb, (248, 202, 68))[stripe]
        if 0.42 <= v <= 0.58 and (x // 8) % 3 != 0:
            return accent_rgb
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

    def add_oriented_prism(self, o, vx, vy, vz, hw, hh, hd):
        """Add an oriented box around origin `o` with local basis axes `(vx, vy, vz)` and half-extents `(hw, hh, hd)`."""
        pts = []
        for sx in (-1.0, 1.0):
            for sy in (-1.0, 1.0):
                for sz in (-1.0, 1.0):
                    pts.append((
                        o[0] + vx[0] * sx * hw + vy[0] * sy * hh + vz[0] * sz * hd,
                        o[1] + vx[1] * sx * hw + vy[1] * sy * hh + vz[1] * sz * hd,
                        o[2] + vx[2] * sx * hw + vy[2] * sy * hh + vz[2] * sz * hd,
                    ))
        for i0, i1, i2, i3 in (
            (0, 1, 3, 2), (4, 6, 7, 5), (0, 2, 6, 4),
            (1, 5, 7, 3), (0, 4, 5, 1), (2, 3, 7, 6),
        ):
            self.add_flat_quad(pts[i0], pts[i1], pts[i2], pts[i3])

    def add_flat_box(self, center, size, rx=0.0, ry=0.0, rz=0.0):
        cx, cy, cz = center
        hx, hy, hz = size[0] * 0.5, size[1] * 0.5, size[2] * 0.5
        crx, srx = math.cos(rx), math.sin(rx)
        cry, sry = math.cos(ry), math.sin(ry)
        crz, srz = math.cos(rz), math.sin(rz)

        def xform(x, y, z):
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

    assert len(primitives) <= 16, f"{mesh_name}: primitive count {len(primitives)} exceeds GLB budget 16"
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


# ---------------------------------------------------------------------------
# 3. Seamless Multi-Stage Banked Circuit GLB Builder (`*-circuit.glb`)
# ---------------------------------------------------------------------------

def _add_boost_chevron_gate(cyan_part: MeshPart, gold_part: MeshPart, frame, half_width: float):
    """Build bold 3D forward-pointing >>> chevrons + twin boost pylons at a boost ring."""
    pos, fwd, right, up, _, _ = frame
    span_w = min(half_width - 1.4, 6.8)
    for k, back_off in enumerate((-3.8, 0.0, 3.8)):
        target = cyan_part if k != 1 else gold_part
        # Apex leads forward in +fwd, wings sweep backward in -fwd, raised clearly above tarmac
        tip = (
            pos[0] + fwd[0] * (back_off + 2.6) + up[0] * 0.075,
            pos[1] + fwd[1] * (back_off + 2.6) + up[1] * 0.075,
            pos[2] + fwd[2] * (back_off + 2.6) + up[2] * 0.075,
        )
        for side in (-1.0, 1.0):
            wing = (
                pos[0] + fwd[0] * (back_off - 0.8) + right[0] * (side * span_w) + up[0] * 0.075,
                pos[1] + fwd[1] * (back_off - 0.8) + right[1] * (side * span_w) + up[1] * 0.075,
                pos[2] + fwd[2] * (back_off - 0.8) + right[2] * (side * span_w) + up[2] * 0.075,
            )
            mid = (0.5 * (tip[0] + wing[0]), 0.5 * (tip[1] + wing[1]), 0.5 * (tip[2] + wing[2]))
            dx, dy, dz = wing[0] - tip[0], wing[1] - tip[1], wing[2] - tip[2]
            seg_len = math.sqrt(dx * dx + dy * dy + dz * dz) + 1e-8
            vx = (dx / seg_len, dy / seg_len, dz / seg_len)
            vz = (
                up[1] * vx[2] - up[2] * vx[1],
                up[2] * vx[0] - up[0] * vx[2],
                up[0] * vx[1] - up[1] * vx[0],
            )
            target.add_oriented_prism(mid, vx, up, vz, seg_len * 0.52, 0.04, 0.58)

    # Twin high-visibility neon-cyan & gold boost gate side pylons pointing forward
    for side in (-1.0, 1.0):
        lat = side * (half_width + 0.35)
        pylon_pos = (
            pos[0] + right[0] * lat + up[0] * 2.2,
            pos[1] + right[1] * lat + up[1] * 2.2,
            pos[2] + right[2] * lat + up[2] * 2.2,
        )
        cyan_part.add_oriented_prism(pylon_pos, right, up, fwd, 0.24, 2.2, 0.34)
        cap_pos = (
            pos[0] + right[0] * (lat - side * 0.3) + up[0] * 4.5 + fwd[0] * 0.4,
            pos[1] + right[1] * (lat - side * 0.3) + up[1] * 4.5 + fwd[1] * 0.4,
            pos[2] + right[2] * (lat - side * 0.3) + up[2] * 4.5 + fwd[2] * 0.4,
        )
        gold_part.add_oriented_prism(cap_pos, right, up, fwd, 0.55, 0.22, 0.85)


def build_stage_circuit_glb(
    glb_cls,
    *,
    mesh_name: str,
    control_points,
    half_width: float,
    grid_pos: tuple[float, float, float],
    boost_indices: list[int],
    arch_indices: list[int],
    stripe_rgb=(242, 194, 58),
    arch_warm_rgb=(0.96, 0.58, 0.18),
    arch_cool_rgb=(0.16, 0.78, 0.88),
) -> bytes:
    """Watertight 200-ring banked 3D track with glowing >>> boost chevrons, curbs, rails, arches & piers."""
    frames = sample_circuit_spline(200, control_points)
    n_rings = len(frames)
    hw = half_width
    curb_w = 0.85
    wall_w = 0.55

    parts = [MeshPart(i) for i in range(11)]
    # 0: Textured Asphalt Deck, 1: Concrete Underdeck & Piers, 2: Coral Curbs, 3: Ivory Curbs,
    # 4: Barrier Concrete, 5: Steel Guardrail, 6: Arch Warm, 7: Arch Cool, 8: Gantry Banner,
    # 9: Electric Cyan >>> Boost Chevrons, 10: Radiant Gold >>> Boost Chevrons

    road_grid, road_uvs = [], []
    under_grid = []
    bar_l_grid, bar_r_grid = [], []
    rail_l_grid, rail_r_grid = [], []

    for i in range(n_rings + 1):
        pos, _, right, up, dist, total_len = frames[i % n_rings]
        if i == n_rings:
            dist = total_len
        v_coord = dist / 14.0
        px, py, pz = pos

        def pt(lat, dy):
            return (
                px + right[0] * lat + up[0] * dy,
                py + right[1] * lat + up[1] * dy,
                pz + right[2] * lat + up[2] * dy,
            )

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
            pt(-hw - curb_w - 0.14, 0.92),
            pt(-hw - curb_w - wall_w, 0.92),
            pt(-hw - curb_w - wall_w, -0.05),
        ])
        bar_r_grid.append([
            pt(hw + curb_w + wall_w, -0.05),
            pt(hw + curb_w + wall_w, 0.92),
            pt(hw + curb_w + 0.14, 0.92),
            pt(hw + curb_w, 0.05),
        ])
        rail_l_grid.append([
            pt(-hw - curb_w - 0.10, 0.94),
            pt(-hw - curb_w - 0.10, 1.28),
            pt(-hw - curb_w - 0.36, 1.28),
            pt(-hw - curb_w - 0.36, 0.94),
        ])
        rail_r_grid.append([
            pt(hw + curb_w + 0.36, 0.94),
            pt(hw + curb_w + 0.36, 1.28),
            pt(hw + curb_w + 0.10, 1.28),
            pt(hw + curb_w + 0.10, 0.94),
        ])

    parts[0].add_smooth_grid(road_grid, road_uvs, closed_u=False, closed_v=False, flip=True)
    parts[1].add_smooth_grid(under_grid, closed_u=False, closed_v=False, flip=False)
    parts[4].add_smooth_grid(bar_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[4].add_smooth_grid(bar_r_grid, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_r_grid, closed_u=False, closed_v=True, flip=False)
    assert sum(n[1] for n in parts[0].normals) / max(1, len(parts[0].normals)) > 0.7, "road normal must point upward"

    for i in range(n_rings):
        p0, _, r0, u0, _, _ = frames[i]
        p1, _, r1, u1, _, _ = frames[(i + 1) % n_rings]
        target = parts[2] if (i // 2) % 2 == 0 else parts[3]
        for side in (-1.0, 1.0):
            in_lat = side * hw
            out_lat = side * (hw + curb_w)
            a0 = (p0[0] + r0[0] * in_lat, p0[1] + r0[1] * in_lat, p0[2] + r0[2] * in_lat)
            b0 = (p0[0] + r0[0] * out_lat + u0[0] * 0.08, p0[1] + r0[1] * out_lat + u0[1] * 0.08, p0[2] + r0[2] * out_lat + u0[2] * 0.08)
            a1 = (p1[0] + r1[0] * in_lat, p1[1] + r1[1] * in_lat, p1[2] + r1[2] * in_lat)
            b1 = (p1[0] + r1[0] * out_lat + u1[0] * 0.08, p1[1] + r1[1] * out_lat + u1[1] * 0.08, p1[2] + r1[2] * out_lat + u1[2] * 0.08)
            if side < 0:
                target.add_flat_quad(a0, a1, b1, b0)
            else:
                target.add_flat_quad(a0, b0, b1, a1)

    # Concrete viaduct support piers (straddle outside underpass zones cleanly!)
    for i in range(0, n_rings, 7):
        pos, fwd, right, _, _, _ = frames[i]
        if pos[1] <= 1.05:
            continue
        yaw = math.atan2(fwd[0], fwd[2])
        # Check if a lower track passes near either pier position; push piers wide if crossing!
        near_lower = any(
            abs(frames[j][0][1] - pos[1]) > 5.0
            and math.hypot(frames[j][0][0] - pos[0], frames[j][0][2] - pos[2]) < (hw * 2.0 + 6.0)
            for j in range(n_rings)
        )
        lat_off = hw + 3.2 if near_lower else hw * 0.62
        bank_drop = abs(right[1]) * (lat_off + 1.4) if abs(right[1]) > 0.01 else 0.0
        pier_top = pos[1] - 0.35 - bank_drop
        pier_bot = -3.4
        if pier_top - pier_bot <= 0.6:
            continue
        h = pier_top - pier_bot
        cy = 0.5 * (pier_top + pier_bot)
        for lat in (-lat_off, lat_off):
            parts[1].add_flat_box((pos[0] + right[0] * lat, cy, pos[2] + right[2] * lat), (1.35, h, 1.55), ry=yaw)
        parts[1].add_flat_box((pos[0], pier_top - 0.45, pos[2]), (lat_off * 2.0 + 2.0, 0.90, 1.75), ry=yaw)

    # Tubular Skybridge / Coaster Arches
    for idx, ri in enumerate(arch_indices):
        pos, _, right, up, _, _ = frames[ri % n_rings]
        part_idx = 6 if idx % 2 == 0 else 7
        span_pts = []
        n_arc = 14
        span_half = hw + 1.3
        for a in range(n_arc + 1):
            t = a / n_arc
            lat = -span_half + (span_half * 2.0) * t
            arch_h = math.sin(math.pi * t) * 8.2 - 0.2
            span_pts.append((
                pos[0] + right[0] * lat + up[0] * arch_h,
                pos[1] + right[1] * lat + up[1] * arch_h,
                pos[2] + right[2] * lat + up[2] * arch_h,
            ))
        for p_a, p_b in zip(span_pts, span_pts[1:]):
            parts[part_idx].add_tube_segment(p_a, p_b, 0.34, 0.34, sides=10)

    # Glowing Forward >>> Boost Chevrons & Gate Pylons
    for ri in boost_indices:
        _add_boost_chevron_gate(parts[9], parts[10], frames[ri % n_rings], hw)

    # Sculpted Start/Finish Gantry at grid_pos
    gx, gy, gz = grid_pos
    post_x = hw + 1.6
    for sx in (-post_x, post_x):
        parts[5].add_flat_box((gx + sx, gy + 3.4, gz), (0.85, 7.2, 1.05))
        parts[4].add_flat_box((gx + sx, gy + 0.9, gz), (1.15, 2.0, 1.35))
    parts[5].add_flat_box((gx, gy + 6.95, gz), (post_x * 2.0 + 1.4, 0.55, 1.10))
    bw = hw + 0.6
    parts[8].add_flat_quad(
        (gx - bw, gy + 5.15, gz - 0.58), (gx + bw, gy + 5.15, gz - 0.58),
        (gx + bw, gy + 6.90, gz - 0.58), (gx - bw, gy + 6.90, gz - 0.58),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )
    parts[8].add_flat_quad(
        (gx + bw, gy + 5.15, gz + 0.58), (gx - bw, gy + 5.15, gz + 0.58),
        (gx - bw, gy + 6.90, gz + 0.58), (gx + bw, gy + 6.90, gz + 0.58),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )

    asphalt_png = tarmac_texture_png(512, 512, stripe_rgb=stripe_rgb)
    banner_png = gantry_banner_png(512, 128)
    materials = [
        {"name": "Textured Coastal Asphalt", "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1], "baseColorTexture": {"index": 0}, "metallicFactor": 0.04, "roughnessFactor": 0.84}},
        {"name": "Viaduct Concrete",         "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.53, 0.58, 1], "metallicFactor": 0.05, "roughnessFactor": 0.82}},
        {"name": "Coral Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.22, 0.20, 1], "metallicFactor": 0.05, "roughnessFactor": 0.58}},
        {"name": "Ivory Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [0.94, 0.95, 0.97, 1], "metallicFactor": 0.05, "roughnessFactor": 0.55}},
        {"name": "Jersey Barrier",           "pbrMetallicRoughness": {"baseColorFactor": [0.76, 0.80, 0.84, 1], "metallicFactor": 0.12, "roughnessFactor": 0.68}},
        {"name": "Steel Guardrail",          "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.30, 0.42, 1], "metallicFactor": 0.65, "roughnessFactor": 0.34}},
        {"name": "Sky Arch Warm",            "pbrMetallicRoughness": {"baseColorFactor": [*arch_warm_rgb, 1], "metallicFactor": 0.35, "roughnessFactor": 0.32}},
        {"name": "Sky Arch Cool",            "pbrMetallicRoughness": {"baseColorFactor": [*arch_cool_rgb, 1], "metallicFactor": 0.35, "roughnessFactor": 0.32}},
        {"name": "Gantry Banner",            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1], "baseColorTexture": {"index": 1}, "metallicFactor": 0.18, "roughnessFactor": 0.42}},
        {"name": "Electric Cyan Boost Chevron", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.96, 1.0, 1], "metallicFactor": 0.12, "roughnessFactor": 0.14}},
        {"name": "Radiant Gold Boost Chevron",  "pbrMetallicRoughness": {"baseColorFactor": [1.0, 0.86, 0.14, 1], "metallicFactor": 0.16, "roughnessFactor": 0.14}},
    ]
    return dump_parts_glb(glb_cls, mesh_name, parts, materials, embedded_pngs=[asphalt_png, banner_png])


def build_coast_circuit_glb(glb_cls) -> bytes:
    """Stage 1 Prism Coast seamless circuit GLB."""
    frames = sample_circuit_spline(200, CIRCUIT_CONTROL_POINTS)
    arch_rings = [i for i, f in enumerate(frames) if 22.0 <= f[0][2] <= 98.0 and f[0][0] < 24.0][::5][:6]
    # Locate boost rings nearest boost_zone (0, 0.3, 4), boost_pad_2 (158.3, 1.85, 88.3), boost_pad_1 (176.0, 0.3, 0.9)
    def nearest_ring(tx, tz):
        return min(range(len(frames)), key=lambda i: (frames[i][0][0] - tx) ** 2 + (frames[i][0][2] - tz) ** 2)
    boost_rings = [nearest_ring(0.0, 4.0), nearest_ring(158.257, 88.290), nearest_ring(175.974, 0.879)]
    return build_stage_circuit_glb(
        glb_cls,
        mesh_name="Prism Coast Circuit",
        control_points=CIRCUIT_CONTROL_POINTS,
        half_width=ROAD_HALF_WIDTH,
        grid_pos=(0.0, 0.30, -26.0),
        boost_indices=boost_rings,
        arch_indices=arch_rings,
    )


# ---------------------------------------------------------------------------
# 4. Rich Multi-Stage Coastal, Skyline, Yachts & Canyon Scenery GLBs (`*-scenery.glb`)
# ---------------------------------------------------------------------------

def _add_skyline_and_bridge_backdrop(parts: list[MeshPart], mountain_mat: int, tower_mat: int, accent_mat: int, white_mat: int, steel_mat: int):
    """Populate distant horizon with layered coastal mountains, bay resort skyline, suspension bridge & sailboats."""
    # Layered Distant Coastal Mountains encircling far horizon (r = 255..320m)
    peaks = [
        (-135.0, 225.0, 75.0, 48.0, 38.0),
        ( -45.0, 265.0, 92.0, 56.0, 46.0),
        (  80.0, 285.0, 95.0, 55.0, 54.0),
        ( 225.0, 245.0, 88.0, 54.0, 44.0),
        ( 295.0, 120.0, 68.0, 85.0, 42.0),
        ( 285.0, -75.0, 72.0, 78.0, 36.0),
        (-155.0, -65.0, 64.0, 74.0, 34.0),
    ]
    for cx, cz, rx, rz, h in peaks:
        n_ang = 12
        rings = []
        for frac, yy in ((1.0, -4.0), (0.68, h * 0.42), (0.34, h * 0.82), (0.04, h)):
            row = []
            for k in range(n_ang):
                ang = math.tau * k / n_ang
                wob = 1.0 + 0.16 * math.sin(3.0 * ang + cx * 0.1)
                row.append((cx + rx * frac * wob * math.cos(ang), yy, cz + rz * frac * wob * math.sin(ang)))
            rings.append(row)
        parts[mountain_mat].add_smooth_grid(rings, closed_u=False, closed_v=True)

    # Distant Coastal Bay Resort City Skyline (North-West & North-East horizons)
    towers = [
        (-102.0, 178.0, 14.0, 42.0, 14.0, 0.1),
        ( -82.0, 192.0, 16.0, 58.0, 16.0, -0.2),
        ( -60.0, 186.0, 12.0, 36.0, 12.0, 0.0),
        ( -42.0, 196.0, 15.0, 48.0, 15.0, 0.3),
        ( 240.0, 156.0, 16.0, 52.0, 16.0, -0.2),
        ( 262.0, 138.0, 14.0, 38.0, 14.0, 0.15),
        ( 248.0, 114.0, 13.0, 44.0, 13.0, 0.0),
    ]
    for tx, tz, w, h, d, ry in towers:
        parts[white_mat].add_flat_box((tx, h * 0.5 - 3.0, tz), (w, h, d), ry=ry)
        parts[tower_mat].add_flat_box((tx, h * 0.52 - 3.0, tz), (w * 1.02, h * 0.14, d * 1.02), ry=ry)
        parts[accent_mat].add_flat_box((tx, h - 2.2, tz), (w * 0.65, 1.8, d * 0.65), ry=ry)

    # Grand Cable-Stayed Bay Bridge on Northern Horizon (z = 228, x = 40..220)
    bx0, bx1, bz, deck_y = 35.0, 225.0, 228.0, 18.0
    parts[white_mat].add_flat_box((0.5 * (bx0 + bx1), deck_y, bz), (bx1 - bx0, 2.2, 10.5))
    for px in (92.0, 168.0):
        parts[white_mat].add_flat_box((px, 24.0, bz - 5.2), (3.2, 54.0, 3.2))
        parts[white_mat].add_flat_box((px, 24.0, bz + 5.2), (3.2, 54.0, 3.2))
        parts[steel_mat].add_flat_box((px, 49.0, bz), (3.6, 2.4, 13.5))
        for dx in (-42.0, -24.0, 24.0, 42.0):
            parts[steel_mat].add_tube_segment((px, 48.0, bz - 4.8), (px + dx, deck_y + 1.0, bz - 4.8), 0.24, 0.24, sides=6)
            parts[steel_mat].add_tube_segment((px, 48.0, bz + 4.8), (px + dx, deck_y + 1.0, bz + 4.8), 0.24, 0.24, sides=6)

    # Crisp White-Sailed Racing Yachts & Boats on the Turquoise Bay
    yachts = [
        ( 42.0, -16.0, 0.4),
        (112.0, -24.0, -0.5),
        (-28.0,  72.0, 0.9),
        (118.0,  78.0, 2.4),
        (218.0,  26.0, 1.5),
        (-44.0, 148.0, -0.8),
    ]
    for yx, yz, yrot in yachts:
        ca, sa = math.cos(yrot), math.sin(yrot)
        parts[white_mat].add_flat_box((yx, -2.35, yz), (2.4, 1.1, 7.6), ry=yrot)
        parts[accent_mat].add_flat_box((yx, -1.75, yz), (2.2, 0.25, 6.2), ry=yrot)
        # Mast & Triangular Sail
        parts[steel_mat].add_tube_segment((yx, -1.8, yz), (yx, 8.6, yz), 0.14, 0.08, sides=6)
        mast_top = (yx, 8.3, yz)
        mast_bot = (yx, -0.6, yz)
        boom_end = (yx - sa * 4.4, -0.4, yz - ca * 4.4)
        parts[white_mat].add_flat_tri(mast_top, mast_bot, boom_end)
        parts[white_mat].add_flat_tri(mast_top, boom_end, mast_bot)


def build_stage_scenery_glb(glb_cls, *, mesh_name: str, control_points, theme: str = "coast", half_width: float = ROAD_HALF_WIDTH) -> bytes:
    """Rich scenery GLB tailored to each stage (islands, palms, lighthouse, skyline, bridge, yachts & track props)."""
    parts = [MeshPart(i) for i in range(10)]
    # 0: Sand/Rock, 1: Foliage, 2: Bark, 3: Fronds, 4: Architectural White,
    # 5: Coral/Terracotta Accent, 6: Amber/Steel Trims, 7: Distant Mountain Green-Slate,
    # 8: Skyline Teal Glass, 9: Steel Cable/Masts

    def add_island(cx, cz, rx, rz, h, rock_only: bool = False):
        n_ang = 20
        rings = []
        for frac, yy in ((1.0, -3.2), (0.86, -1.6), (0.68, -0.4), (0.48, h * 0.45), (0.24, h * 0.88), (0.04, h)):
            row = []
            for k in range(n_ang):
                ang = math.tau * k / n_ang
                wob = 1.0 + 0.12 * math.sin(3.0 * ang + cx) + 0.07 * math.cos(5.0 * ang - cz)
                row.append((cx + rx * frac * wob * math.cos(ang), yy, cz + rz * frac * wob * math.sin(ang)))
            rings.append(row)
        parts[0].add_smooth_grid(rings[:3], closed_u=False, closed_v=True)
        parts[0 if rock_only else 1].add_smooth_grid(rings[2:], closed_u=False, closed_v=True)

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
            f3 = (top[0] + ca * 3.8, top[1] - 0.62, top[2] - sa * 3.8)
            perp = (-sa * 0.42, 0.0, ca * 0.42)
            for p_a, p_b, w_a, w_b in ((f0, f1, 0.55, 0.95), (f1, f2, 0.95, 0.72), (f2, f3, 0.72, 0.18)):
                l_a = (p_a[0] - perp[0] * w_a, p_a[1], p_a[2] - perp[2] * w_a)
                r_a = (p_a[0] + perp[0] * w_a, p_a[1], p_a[2] + perp[2] * w_a)
                l_b = (p_b[0] - perp[0] * w_b, p_b[1], p_b[2] - perp[2] * w_b)
                r_b = (p_b[0] + perp[0] * w_b, p_b[1], p_b[2] + perp[2] * w_b)
                parts[3].add_flat_quad(l_a, l_b, r_b, r_a)
                parts[3].add_flat_quad(l_a, r_a, r_b, l_b)

    islands = [
        (-42.0,  28.0, 22.0, 24.0, 4.2),
        (-48.0, 118.0, 28.0, 26.0, 6.0),
        ( 78.0,  36.0, 34.0, 38.0, 7.5) if theme == "coast" else (-62.0, -32.0, 24.0, 24.0, 6.2),
        (218.0,  96.0, 26.0, 28.0, 5.5),
        (215.0, -48.0, 24.0, 24.0, 4.5),
        ( 76.0,-134.0, 30.0, 22.0, 4.8),
        (-36.0, -78.0, 20.0, 18.0, 3.6),
    ]
    for cx, cz, rx, rz, h in islands:
        add_island(cx, cz, rx, rz, h)

    if theme == "canyon":
        # Towering coastal sandstone canyon mesas framing the elevated road!
        add_island(38.0, 194.0, 42.0, 26.0, 28.0, rock_only=True)
        add_island(148.0, 188.0, 40.0, 28.0, 26.0, rock_only=True)
        add_island(236.0, 38.0, 32.0, 44.0, 24.0, rock_only=True)

    palms = [
        (-38.0, 0.2, 22.0, 7.2, 1.3, 0.6), (-46.0, 0.8, 34.0, 8.0, -1.1, 0.9),
        (-42.0, 1.2, 112.0, 8.4, 1.2, -1.0), ( 70.0, 0.6, -128.0, 7.5, -1.3, 0.8),
        (208.0, 0.8, -44.0, 7.8, 1.0, 1.2),  (-33.0, 0.4, -74.0, 6.8, 0.9, -0.8),
    ]
    if theme == "coast":
        palms += [
            ( 66.0, 2.2, 28.0, 8.5, 1.5, -0.8), ( 88.0, 2.8, 44.0, 9.2, -1.2, 1.1),
            ( 74.0, 2.0, 52.0, 7.6, 0.8, 1.4),  ( 92.0, 1.4, 18.0, 7.8, 1.6, 0.5),
        ]
    for p in palms:
        add_palm(*p)

    # Tall Coastal Lighthouse on Cape (216, 94)
    lhx, lhz = 216.0, 94.0
    parts[4].add_tube_segment((lhx, -1.5, lhz), (lhx,  6.5, lhz), 3.6, 2.9, sides=14)
    parts[5].add_tube_segment((lhx,  6.5, lhz), (lhx, 12.5, lhz), 2.9, 2.3, sides=14)
    parts[4].add_tube_segment((lhx, 12.5, lhz), (lhx, 18.5, lhz), 2.3, 1.9, sides=14)
    parts[6].add_tube_segment((lhx, 18.5, lhz), (lhx, 19.6, lhz), 2.6, 2.6, sides=14)
    parts[6].add_tube_segment((lhx, 19.6, lhz), (lhx, 22.2, lhz), 1.5, 1.5, sides=12)
    parts[5].add_tube_segment((lhx, 22.2, lhz), (lhx, 25.0, lhz), 1.9, 0.1, sides=12)

    # Multi-tier Spectator Grandstand along West side of Start/Finish straight
    for tier in range(5):
        tx = -16.8 - tier * 1.4
        ty = 0.6 + tier * 0.95
        parts[4].add_flat_box((tx, ty, -18.0), (1.6, 0.9, 34.0))
        parts[5 if tier % 2 == 0 else 6].add_flat_box((tx + 0.15, ty + 0.55, -18.0), (0.85, 0.25, 32.5))
    parts[6].add_flat_box((-19.2, 7.6, -18.0), (8.6, 0.35, 35.6), rz=-0.16)
    for cz in (-33.0, -23.0, -13.0, -3.0):
        parts[6].add_flat_box((-22.8, 3.8, cz), (0.55, 7.6, 0.55))

    # Distant Horizon Mountains, Resort Skyline, Cable-Stayed Bay Bridge & Sailboats
    _add_skyline_and_bridge_backdrop(parts, mountain_mat=7, tower_mat=8, accent_mat=5, white_mat=4, steel_mat=9)

    # Track-following Roadside Floodlight Poles & Corner Chevrons
    frames = sample_circuit_spline(200, control_points)
    for i in range(0, 200, 12):
        pos, fwd, right, up, _, _ = frames[i]
        yaw = math.atan2(fwd[0], fwd[2])
        # Corner chevrons on high-curvature rings
        f_next = frames[(i + 2) % 200][1]
        turn_dot = fwd[0] * f_next[0] + fwd[2] * f_next[2]
        if turn_dot < 0.996:
            sign = 1.0 if (fwd[0] * f_next[2] - fwd[2] * f_next[0]) > 0 else -1.0
            lat = sign * (half_width + 2.2)
            sx = pos[0] + right[0] * lat
            sy = pos[1] + right[1] * lat + 2.2
            sz = pos[2] + right[2] * lat
            parts[6].add_flat_box((sx, sy, sz), (0.28, 1.65, 3.8), ry=yaw)
            parts[5].add_flat_box((sx - right[0] * sign * 0.18, sy, sz - right[2] * sign * 0.18), (0.12, 1.05, 3.0), ry=yaw)
        else:
            lat = -(half_width + 1.8)
            px = pos[0] + right[0] * lat
            py = pos[1] + right[1] * lat
            pz = pos[2] + right[2] * lat
            parts[9].add_flat_box((px, py + 3.2, pz), (0.28, 6.4, 0.28), ry=yaw)
            parts[4].add_flat_box((px + right[0] * 1.1, py + 6.3, pz + right[2] * 1.1), (2.2, 0.25, 0.85), ry=yaw)

    if theme == "skyway":
        # Glowing Skyway Coaster Portal Rings around steep 3D plunge (rings 80..120)
        for ri in range(88, 120, 8):
            pos, fwd, right, up, _, _ = frames[ri]
            n_seg = 12
            rad = half_width + 2.4
            pts_arc = [
                (
                    pos[0] + right[0] * rad * math.cos(math.pi * k / n_seg) + up[0] * rad * math.sin(math.pi * k / n_seg),
                    pos[1] + right[1] * rad * math.cos(math.pi * k / n_seg) + up[1] * rad * math.sin(math.pi * k / n_seg),
                    pos[2] + right[2] * rad * math.cos(math.pi * k / n_seg) + up[2] * rad * math.sin(math.pi * k / n_seg),
                )
                for k in range(n_seg + 1)
            ]
            ring_part = parts[8 if (ri // 8) % 2 == 0 else 5]
            for a, b in zip(pts_arc, pts_arc[1:]):
                ring_part.add_tube_segment(a, b, 0.32, 0.32, sides=8)

    sand_rgb = [0.87, 0.76, 0.48] if theme != "canyon" else [0.84, 0.50, 0.28]
    accent_rgb = [0.90, 0.22, 0.20] if theme != "skyway" else [0.98, 0.30, 0.56]
    materials = [
        {"name": "Golden Coastal Sand & Rock", "pbrMetallicRoughness": {"baseColorFactor": [*sand_rgb, 1], "metallicFactor": 0.02, "roughnessFactor": 0.88}},
        {"name": "Lush Foliage",      "pbrMetallicRoughness": {"baseColorFactor": [0.16, 0.56, 0.34, 1], "metallicFactor": 0.02, "roughnessFactor": 0.90}},
        {"name": "Palm Bark",         "pbrMetallicRoughness": {"baseColorFactor": [0.46, 0.32, 0.20, 1], "metallicFactor": 0.02, "roughnessFactor": 0.92}},
        {"name": "Palm Fronds",       "pbrMetallicRoughness": {"baseColorFactor": [0.18, 0.66, 0.30, 1], "metallicFactor": 0.04, "roughnessFactor": 0.72}},
        {"name": "Architectural White", "pbrMetallicRoughness": {"baseColorFactor": [0.92, 0.94, 0.96, 1], "metallicFactor": 0.12, "roughnessFactor": 0.52}},
        {"name": "Coastal Accent",    "pbrMetallicRoughness": {"baseColorFactor": [*accent_rgb, 1], "metallicFactor": 0.18, "roughnessFactor": 0.42}},
        {"name": "Harbor Steel & Amber", "pbrMetallicRoughness": {"baseColorFactor": [0.96, 0.66, 0.14, 1], "metallicFactor": 0.35, "roughnessFactor": 0.38}},
        {"name": "Horizon Coastal Peaks", "pbrMetallicRoughness": {"baseColorFactor": [0.22, 0.44, 0.48, 1], "metallicFactor": 0.04, "roughnessFactor": 0.86}},
        {"name": "Skyline Aqua Glass",   "pbrMetallicRoughness": {"baseColorFactor": [0.18, 0.74, 0.88, 1], "metallicFactor": 0.55, "roughnessFactor": 0.22}},
        {"name": "Bridge Steel Cables",  "pbrMetallicRoughness": {"baseColorFactor": [0.28, 0.34, 0.44, 1], "metallicFactor": 0.72, "roughnessFactor": 0.32}},
    ]
    return dump_parts_glb(glb_cls, mesh_name, parts, materials)


def build_coast_scenery_glb(glb_cls) -> bytes:
    """Backwards-compatible Stage 1 Prism Coast scenery GLB."""
    return build_stage_scenery_glb(
        glb_cls,
        mesh_name="Prism Coast Scenery",
        control_points=CIRCUIT_CONTROL_POINTS,
        theme="coast",
        half_width=ROAD_HALF_WIDTH,
    )


# ---------------------------------------------------------------------------
# 5. Banked 3D Physics Trimesh & Stage Scene Emitter
# ---------------------------------------------------------------------------

def build_physics_trimesh(num_rings: int = 80, control_points=CIRCUIT_CONTROL_POINTS, half_width: float = ROAD_HALF_WIDTH):
    """Build closed 3D banked trimesh split into high-grip floor_tris and vertical low-friction wall_tris."""
    frames = sample_circuit_spline(num_rings, control_points)
    verts = []
    floor_w = half_width + 0.70
    wall_w = floor_w
    for pos, _, right, up, _, _ in frames:
        px, py, pz = pos
        def pt(lat, dy):
            return (
                round(px + right[0] * lat + up[0] * dy, 4),
                round(py + right[1] * lat + up[1] * dy, 4),
                round(pz + right[2] * lat + up[2] * dy, 4),
            )
        verts.append(pt(-wall_w, 3.6))
        verts.append(pt(-floor_w, 0.0))
        verts.append(pt( floor_w, 0.0))
        verts.append(pt( wall_w, 3.6))

    floor_tris = []
    wall_tris = []
    for i in range(num_rings):
        j = (i + 1) % num_rings
        b0 = i * 4
        b1 = j * 4
        floor_tris.append((b0 + 1, b0 + 2, b1 + 1))
        floor_tris.append((b0 + 2, b1 + 2, b1 + 1))
        wall_tris.append((b0 + 0, b0 + 1, b1 + 0))
        wall_tris.append((b0 + 1, b1 + 1, b1 + 0))
        wall_tris.append((b0 + 2, b0 + 3, b1 + 2))
        wall_tris.append((b0 + 3, b1 + 3, b1 + 2))
    return verts, floor_tris, wall_tris


def _yaw_pitch_from_fwd(fwd):
    yaw = math.atan2(fwd[0], fwd[2])
    pitch = -math.asin(max(-1.0, min(1.0, fwd[1])))
    return yaw, pitch


def _emit_single_stage(
    *,
    stage_dir: Path,
    circuit_glb: str,
    scenery_glb: str,
    node_name: str,
    control_points,
    half_width: float,
    ring_count_mesh: int,
    boost_specs: list[dict],
    checkpoints_spec: list[dict],
    rival_kmh: tuple[float, float, float],
    spawn_pos: tuple[float, float, float],
    grid_pos: tuple[float, float, float],
):
    """Emit main.at and resources.at for a stage and return its RallyManifest dictionary."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    wp_frames = sample_circuit_spline(32, control_points)
    hud_waypoints = [
        [round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)]
        for f in sample_circuit_spline(96, control_points)
    ]
    waypoints = [[round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)] for f in wp_frames]
    lap_len_m = wp_frames[0][5]
    wp_m = lap_len_m / 32.0
    rival_speeds = tuple((kmh / 3.6) / wp_m / 60.0 for kmh in rival_kmh)
    verts, floor_tris, wall_tris = build_physics_trimesh(140, control_points, half_width)
    frames = sample_circuit_spline(ring_count_mesh, control_points)

    def nearest_frame(tx, tz):
        idx = min(range(len(frames)), key=lambda i: (frames[i][0][0] - tx) ** 2 + (frames[i][0][2] - tz) ** 2)
        return frames[idx]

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
    floor_tris_lines = ",\n".join(
        "                " + ", ".join(f"({t[0]}, {t[1]}, {t[2]})" for t in floor_tris[i : i + 6])
        for i in range(0, len(floor_tris), 6)
    )
    wall_tris_lines = ",\n".join(
        "                " + ", ".join(f"({t[0]}, {t[1]}, {t[2]})" for t in wall_tris[i : i + 6])
        for i in range(0, len(wall_tris), 6)
    )

    # Build pulsing >>> emissive boost stripe + chevron bars and checkpoint sensors
    sensor_blocks = []
    manifest_checkpoints = []

    for bspec in boost_specs:
        frame = nearest_frame(bspec["x"], bspec["z"])
        pos, fwd, right, up, _, _ = frame
        yaw, pitch = _yaw_pitch_from_fwd(fwd)
        sx_pos = bspec["x"] if math.hypot(pos[0] - bspec["x"], pos[2] - bspec["z"]) < 3.5 else pos[0]
        sz_pos = bspec["z"] if math.hypot(pos[0] - bspec["x"], pos[2] - bspec["z"]) < 3.5 else pos[2]
        tv = (round(fwd[0] * 10.5, 2), round(max(fwd[1] * 10.5, 0.2), 2), round(fwd[2] * 10.5, 2))
        sname = bspec["stripe"]
        bname = bspec["body"]
        col_name = bspec["collider"]
        bw = round(half_width * 2.0 - 0.6, 2)
        bhx = round(half_width - 0.3, 2)
        sensor_blocks.append(f"""        primitive3d {sname} {{
            kind: "box"
            position: ({sx_pos:.4f}, {pos[1] + 0.015:.4f}, {sz_pos:.4f})
            rotation: ({pitch:.4f}, {yaw:.4f}, 0.0)
            width: {bw}
            height: 0.025
            depth: 0.65
            color: (0.06, 0.96, 1.00)
            emissive: (0.08, 0.78 + 0.42 * math3d.sin((.clock as float) * 0.14), 1.00)
        }}
        rigidBody3d {bname} {{
            target_node: "{sname}"
            body_type: "fixed"
            trigger_velocity: ({tv[0]}, {tv[1]}, {tv[2]})
        }}
        collider3d {col_name} {{
            body: "{bname}"
            shape: "box"
            half_extents: ({bhx}, 1.50, 1.30)
            is_sensor: true
        }}""")
        if bspec.get("is_checkpoint"):
            manifest_checkpoints.append({"sensor": bname, "position": [round(sx_pos, 3), round(pos[1] + 0.5, 3), round(sz_pos, 3)], "yaw": round(yaw, 4)})

    for cspec in checkpoints_spec:
        frame = nearest_frame(cspec["x"], cspec["z"])
        pos, fwd, _, _, _, _ = frame
        yaw, pitch = _yaw_pitch_from_fwd(fwd)
        cx_pos = cspec["x"] if math.hypot(pos[0] - cspec["x"], pos[2] - cspec["z"]) < 3.5 else pos[0]
        cz_pos = cspec["z"] if math.hypot(pos[0] - cspec["x"], pos[2] - cspec["z"]) < 3.5 else pos[2]
        sname = cspec["stripe"]
        bname = cspec["body"]
        col_name = cspec["collider"]
        bw = round(half_width * 2.0 - 0.4, 2)
        bhx = round(half_width - 0.2, 2)
        extra_props = (
            'albedo_map: "assets/grid-marking.png"'
            if cspec.get("grid")
            else f'emissive: ({cspec["emissive"][0]}, {cspec["emissive"][1]}, {cspec["emissive"][2]})'
        )
        sensor_blocks.append(f"""        primitive3d {sname} {{
            kind: "box"
            position: ({cx_pos:.4f}, {pos[1] + 0.02:.4f}, {cz_pos:.4f})
            rotation: ({pitch:.4f}, {yaw:.4f}, 0.0)
            width: {bw}
            height: 0.045
            depth: 2.00
            color: ({cspec["color"][0]}, {cspec["color"][1]}, {cspec["color"][2]})
            {extra_props}
        }}
        rigidBody3d {bname} {{
            target_node: "{sname}"
            body_type: "fixed"
        }}
        collider3d {col_name} {{
            body: "{bname}"
            shape: "box"
            half_extents: ({bhx}, 1.60, 2.00)
            is_sensor: true
        }}""")
        manifest_checkpoints.append({"sensor": bname, "position": [round(cx_pos, 3), round(pos[1] + 0.5, 3), round(cz_pos, 3)], "yaw": round(yaw, 4)})

    sx, sy, sz = spawn_pos
    rs1, rs2, rs3 = rival_speeds
    sensors_at = "\n".join(sensor_blocks)

    resources_at = f"""let racer = model3d.glb("assets/coral-arrow.glb")
let rival_azure = model3d.glb("assets/rival-azure.glb")
let rival_gold = model3d.glb("assets/rival-gold.glb")
let rival_emerald = model3d.glb("assets/rival-emerald.glb")
let wheel_mesh = model3d.glb("assets/wheel.glb")
let coast_circuit = model3d.glb("assets/{circuit_glb}")
let coast_scenery = model3d.glb("assets/{scenery_glb}")
"""
    (stage_dir / "resources.at").write_text(resources_at, encoding="utf-8", newline="\n")

    # Note: Keep Stage 1 sensor world positions and trigger velocities compatible with verify_wave2_gate.py!
    # Also attach kinematic rigidBody3d + collider3d to rival_1..3 so car-to-car collisions are solid!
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

node {node_name} {{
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
            near: 190.0
            far: 480.0
        }}
        postfx3d bright_day {{
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.14 + .boost * 0.28
            bloom_threshold: 0.92
            bloom_radius: 0.46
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
            width: 820.0
            height: 0.30
            depth: 820.0
            color: (0.035, 0.58, 0.74)
            metallic: 0.18
            roughness: 0.30
        }}

        model3d chassis {{
            model: racer
            position: ({sx:.4f}, {sy:.4f}, {sz:.4f})
        }}
        rigidBody3d car {{
            target_node: "chassis"
            body_type: "dynamic"
            linear_damping: 0.11
            angular_damping: 2.0
            ccd_enabled: true
        }}
        collider3d coachwork {{
            body: "car"
            shape: "box"
            half_extents: (0.84, 0.22, 1.85)
            mass: 160.0
            friction: 0.04
        }}
        model3d left_front {{
            model: wheel_mesh
            position: (0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d right_front {{
            model: wheel_mesh
            position: (-0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d left_rear {{
            model: wheel_mesh
            position: (0.88, {sy - 0.13:.4f}, {sz - 1.32:.4f})
        }}
        model3d right_rear {{
            model: wheel_mesh
            position: (-0.88, {sy - 0.13:.4f}, {sz - 1.32:.4f})
        }}
        vehicleController3d driver {{
            body: "car"
            wheel_nodes: ["left_front", "right_front", "left_rear", "right_rear"]
            wheel_radius: 0.35
            rest_length: 0.45
            suspension_travel: 0.20
            suspension_stiffness: 46.0
            suspension_damping: 6.5
            max_steer_deg: 28.0
            max_engine_force: 680.0
            max_brake_force: 1800.0
        }}

        model3d rival_1 {{
            model: rival_azure
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85, 4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85, 4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85)
        }}
        rigidBody3d rival_1_body {{
            target_node: "rival_1"
            body_type: "kinematic"
        }}
        collider3d rival_1_col {{
            body: "rival_1_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}
        model3d rival_2 {{
            model: rival_gold
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95, -4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95, -4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95)
        }}
        rigidBody3d rival_2_body {{
            target_node: "rival_2"
            body_type: "kinematic"
        }}
        collider3d rival_2_col {{
            body: "rival_2_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}
        model3d rival_3 {{
            model: rival_emerald
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05, 4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05, 4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05)
        }}
        rigidBody3d rival_3_body {{
            target_node: "rival_3"
            body_type: "kinematic"
        }}
        collider3d rival_3_col {{
            body: "rival_3_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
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
            friction: 0.85
            vertices: [
{verts_lines}
            ]
            triangles: [
{floor_tris_lines}
            ]
        }}
        collider3d guardrail_mesh {{
            body: "roadway"
            shape: "trimesh"
            friction: 0.0
            restitution: 0.08
            vertices: [
{verts_lines}
            ]
            triangles: [
{wall_tris_lines}
            ]
        }}

{sensors_at}

        primitive3d jumbotron_post {{
            kind: "cylinder"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 1.5:.2f}, -0.8)
            radius: 0.42
            height: 6.8
            color: (0.16, 0.24, 0.34)
        }}
        primitive3d jumbotron_frame {{
            kind: "box"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 4.5:.2f}, -0.8)
            width: 4.60
            height: 2.10
            depth: 0.34
            color: (0.12, 0.20, 0.30)
        }}
        primitive3d lap_indicator {{
            kind: "box"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 4.5:.2f}, -1.02)
            width: 4.20
            height: 1.75
            depth: 0.22
            color: (0.04, 0.05, 0.07)
            emissive: (lap_signal(.laps, .best), 0.018, lap_signal(.laps, .best) * 0.55)
        }}

        pointLight boost_glow {{
            position: (0.0, {sy + 0.6:.2f}, {boost_specs[0]['z']:.2f})
            color: (0.18, 1.0, 0.86)
            energy: 3.5 + .boost * 8.0
            distance: 14.0
        }}
        particleEmitter3d boost_mist {{
            position: (0.0, {sy - 0.1:.2f}, {boost_specs[0]['z']:.2f})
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
    (stage_dir / "main.at").write_text(main_at, encoding="utf-8", newline="\n")

    return {
        "total_laps": 3,
        "spawn_position": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "spawn_yaw": 0.0,
        "rival_nodes": ["rival_1", "rival_2", "rival_3"],
        "waypoints": hud_waypoints,
        "checkpoints": manifest_checkpoints,
    }


def emit_rally_scene(repo_root: Path):
    """Build Stage 1, 2, 3 GLBs + stage .at sources + game.json + showcase.json."""
    import sys
    sys.path.insert(0, str(repo_root / "tools"))
    from generate_wave2_showcase_assets import Glb

    rally_dir = repo_root / "showcases" / "ai-3d-games" / "arcade_rally_3d"
    assets_dir = rally_dir / "assets"

    # Verify all 3 stage geometries upfront
    s1_len, s1_r, s1_slope, s1_elev = verify_stage_geometry(
        CIRCUIT_CONTROL_POINTS, half_width=9.0, min_radius_req=28.0, max_slope_req=9.0, min_elev_span_req=5.0
    )
    s2_len, s2_r, s2_slope, s2_elev = verify_stage_geometry(
        STAGE2_CONTROL_POINTS, half_width=8.25, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=18.0
    )
    s3_len, s3_r, s3_slope, s3_elev = verify_stage_geometry(
        STAGE3_CONTROL_POINTS, half_width=8.0, min_radius_req=16.0, max_slope_req=14.5, min_elev_span_req=28.0
    )
    print(f"Stage 1 (Prism Coast):    lap={s1_len:.1f}m minR={s1_r:.1f}m slope={s1_slope:.1f}deg elev={s1_elev:.1f}m")
    print(f"Stage 2 (Azure Canyon):   lap={s2_len:.1f}m minR={s2_r:.1f}m slope={s2_slope:.1f}deg elev={s2_elev:.1f}m")
    print(f"Stage 3 (Skyway Coaster): lap={s3_len:.1f}m minR={s3_r:.1f}m slope={s3_slope:.1f}deg elev={s3_elev:.1f}m")

    # Stage 1 GLBs
    (assets_dir / "coast-circuit.glb").write_bytes(build_coast_circuit_glb(Glb))
    (assets_dir / "coast-scenery.glb").write_bytes(build_coast_scenery_glb(Glb))

    # Stage 2 GLBs
    s2_frames = sample_circuit_spline(200, STAGE2_CONTROL_POINTS)
    def nearest_ring(fr, tx, tz):
        return min(range(len(fr)), key=lambda i: (fr[i][0][0] - tx) ** 2 + (fr[i][0][2] - tz) ** 2)
    s2_boosts = [nearest_ring(s2_frames, 0.0, 4.0), nearest_ring(s2_frames, 142.0, 134.0), nearest_ring(s2_frames, 180.0, -12.0)]
    s2_arches = [i for i, f in enumerate(s2_frames) if f[0][1] > 10.0][::7][:6]
    (assets_dir / "canyon-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Azure Canyon Circuit",
            control_points=STAGE2_CONTROL_POINTS,
            half_width=8.25,
            grid_pos=(0.0, 0.40, -24.0),
            boost_indices=s2_boosts,
            arch_indices=s2_arches,
            stripe_rgb=(255, 168, 52),
            arch_warm_rgb=(0.95, 0.36, 0.16),
            arch_cool_rgb=(0.98, 0.72, 0.22),
        )
    )
    (assets_dir / "canyon-scenery.glb").write_bytes(
        build_stage_scenery_glb(
            Glb, mesh_name="Azure Canyon Scenery", control_points=STAGE2_CONTROL_POINTS, theme="canyon", half_width=8.25
        )
    )

    # Stage 3 GLBs
    s3_frames = sample_circuit_spline(200, STAGE3_CONTROL_POINTS)
    s3_boosts = [nearest_ring(s3_frames, 0.0, 6.0), nearest_ring(s3_frames, 84.0, -4.0), nearest_ring(s3_frames, 148.0, -96.0)]
    s3_arches = [i for i, f in enumerate(s3_frames) if f[0][1] > 18.0][::7][:6]
    (assets_dir / "skyway-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Skyway Coaster Circuit",
            control_points=STAGE3_CONTROL_POINTS,
            half_width=8.0,
            grid_pos=(0.0, 0.50, -24.0),
            boost_indices=s3_boosts,
            arch_indices=s3_arches,
            stripe_rgb=(96, 232, 255),
            arch_warm_rgb=(0.98, 0.24, 0.54),
            arch_cool_rgb=(0.14, 0.88, 1.0),
        )
    )
    (assets_dir / "skyway-scenery.glb").write_bytes(
        build_stage_scenery_glb(
            Glb, mesh_name="Skyway Coaster Scenery", control_points=STAGE3_CONTROL_POINTS, theme="skyway", half_width=8.0
        )
    )

    # Emit Stage 1 (src/main.at)
    s1_manifest = _emit_single_stage(
        stage_dir=rally_dir / "src",
        circuit_glb="coast-circuit.glb",
        scenery_glb="coast-scenery.glb",
        node_name="PrismCoast",
        control_points=CIRCUIT_CONTROL_POINTS,
        half_width=9.0,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 4.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 158.257, "z": 88.290, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 175.974, "z": 0.879, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 66.764, "z": 146.415, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 174.577, "z": -21.603, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -26.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        rival_kmh=(84.0, 78.0, 72.0),
        spawn_pos=(0.0, 0.78, -22.0),
        grid_pos=(0.0, 0.30, -26.0),
    )

    # Emit Stage 2 (stages/azure_canyon/main.at)
    s2_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "azure_canyon",
        circuit_glb="canyon-circuit.glb",
        scenery_glb="canyon-scenery.glb",
        node_name="AzureCanyon",
        control_points=STAGE2_CONTROL_POINTS,
        half_width=8.25,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 4.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 142.0, "z": 134.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 180.0, "z": -12.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 88.0, "z": 150.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 182.0, "z": -56.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -24.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        rival_kmh=(98.0, 92.0, 86.0),
        spawn_pos=(0.0, 0.88, -20.0),
        grid_pos=(0.0, 0.40, -24.0),
    )

    # Emit Stage 3 (stages/skyway_coaster/main.at)
    s3_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "skyway_coaster",
        circuit_glb="skyway-circuit.glb",
        scenery_glb="skyway-scenery.glb",
        node_name="SkywayCoaster",
        control_points=STAGE3_CONTROL_POINTS,
        half_width=8.0,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 6.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 84.0, "z": -4.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 148.0, "z": -96.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 204.0, "z": 52.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 86.0, "z": 38.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -24.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        rival_kmh=(106.0, 100.0, 94.0),
        spawn_pos=(0.0, 0.98, -20.0),
        grid_pos=(0.0, 0.50, -24.0),
    )

    game_json = {
        "project": "src",
        "profile": "wave2",
        "backend": "av",
        "size": "1280x720",
        "title": "Prism Coast Rally",
        "game": "none",
        "hud": "rally",
        "rally": s1_manifest,
        "stages": [
            {
                "id": "prism-coast",
                "name": "Prism Coast",
                "difficulty": "Beginner",
                "project": "src",
                "rally": s1_manifest,
            },
            {
                "id": "azure-canyon",
                "name": "Azure Canyon",
                "difficulty": "Intermediate",
                "project": "stages/azure_canyon",
                "rally": s2_manifest,
            },
            {
                "id": "skyway-coaster",
                "name": "Skyway Coaster",
                "difficulty": "Expert 3D",
                "project": "stages/skyway_coaster",
                "rally": s3_manifest,
            },
        ],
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
    (rally_dir / "game.json").write_text(json.dumps(game_json, indent=2) + "\n", encoding="utf-8", newline="\n")

    origins = {
        "assets/boost-burst.wav": "Original synthesized nitro boost turbo sweep.",
        "assets/canyon-circuit.glb": "Original 200-segment banked 3D Azure Canyon circuit GLB with glowing chevron boost pads, viaduct piers, and canyon arches.",
        "assets/canyon-scenery.glb": "Original sculpted canyon mesas, coastal islands, lighthouse, skyline, suspension bridge, and yachts GLB.",
        "assets/checkpoint-chime.wav": "Original synthesized two-tone sector checkpoint chime.",
        "assets/coast-circuit.glb": "Original 200-segment seamless spline coastal circuit GLB with glowing chevron boost pads, embedded textures, curbs, rails, arches, and viaduct piers.",
        "assets/coast-scenery.glb": "Original sculpted bay islands, palm trees, lighthouse, skyline, suspension bridge, yachts, grandstands, and chevrons GLB.",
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
        "assets/skyway-circuit.glb": "Original 200-segment banked 3D rollercoaster figure-8 overpass circuit GLB with glowing chevron boost pads and straddle piers.",
        "assets/skyway-scenery.glb": "Original skyway coaster rings, coastal city skyline, suspension bridge, mountains, yachts, and lighthouse GLB.",
        "assets/throttle-flare.png": "Original 128x128 additive spark sprite for the boost trail.",
        "assets/tire-dust.png": "Original 128x128 granular tire dust sprite.",
        "assets/wall-thud.wav": "Original synthesized guardrail collision thud.",
        "assets/wheel.glb": "Original forged 5-spoke Y-split alloy wheel GLB with tire, rotor, and caliper.",
    }
    local_files = []
    for p in sorted(assets_dir.iterdir()):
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
    sc["plan"] = "PLAN-052"
    sc["wave"] = "F1.7-GT"
    sc["upstream_contracts"] = [
        "auto-ui/PLAN-175", "auto-ui/PLAN-176", "auto-ui/PLAN-177",
        "auto-ui/PLAN-178", "auto-ui/PLAN-191", "auto-ui/PLAN-192",
        "auto-ui/PLAN-193", "auto-ui/PLAN-194",
    ]
    sc["assets"]["local_files"] = local_files
    showcase_path.write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--emit-scene", action="store_true")
    args = parser.parse_args()
    if args.emit_scene:
        emit_rally_scene(Path(__file__).resolve().parents[1])
        print("Emitted multi-stage Rally scene files and 3D assets successfully.")
