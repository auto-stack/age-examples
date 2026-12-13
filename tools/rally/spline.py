"""Closed Catmull-Rom circuit splines, geometry validation, and physics trimesh builders."""

from __future__ import annotations

import math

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


def sample_circuit_spline(num_rings: int = 200, control_points=None):
    if control_points is None:
        from .tracks import CIRCUIT_CONTROL_POINTS
        control_points = CIRCUIT_CONTROL_POINTS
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


def sample_track_samples(
    control_points,
    half_width: float,
    grid_pos: tuple[float, float, float],
    num_samples: int = 256,
) -> list[list[float]]:
    """Sample closed Catmull-Rom spline into `[x, y, z, bank_rad, half_width]` anchored at grid_pos."""
    if control_points is None:
        from .tracks import CIRCUIT_CONTROL_POINTS

        control_points = CIRCUIT_CONTROL_POINTS
    pts = _normalize_pts(control_points)
    n = len(pts)
    dense = []
    sub = 32
    for i in range(n):
        p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        for s in range(sub):
            dense.append(_catmull_rom_4(p0, p1, p2, p3, s / sub))
    m = len(dense)
    cum = [0.0]
    for i in range(m):
        a = dense[i]
        b = dense[(i + 1) % m]
        cum.append(cum[-1] + math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2))
    total_len = cum[-1]

    # Locate exact arc-length s_grid closest to grid_pos in XZ plane.
    gx, _, gz = grid_pos
    best_i = min(range(m), key=lambda i: (dense[i][0] - gx) ** 2 + (dense[i][2] - gz) ** 2)
    best_s = cum[best_i]
    best_d2 = float("inf")
    for off in (-1, 0):
        idx = (best_i + off) % m
        a = dense[idx]
        b = dense[(idx + 1) % m]
        ax, az = b[0] - a[0], b[2] - a[2]
        len2 = ax * ax + az * az + 1e-12
        t = max(0.0, min(1.0, ((gx - a[0]) * ax + (gz - a[2]) * az) / len2))
        px = a[0] + ax * t
        pz = a[2] + az * t
        d2 = (px - gx) ** 2 + (pz - gz) ** 2
        if d2 < best_d2:
            best_d2 = d2
            seg_len = cum[idx + 1] - cum[idx]
            best_s = (cum[idx] + t * seg_len) % total_len

    samples = []
    j = 0
    for k in range(num_samples):
        target = (best_s + (k / num_samples) * total_len) % total_len
        while j + 1 < m and cum[j + 1] < target:
            j += 1
        if target < cum[j]:
            j = 0
            while j + 1 < m and cum[j + 1] < target:
                j += 1
        span = max(cum[j + 1] - cum[j], 1e-6)
        alpha = (target - cum[j]) / span
        a = dense[j]
        b = dense[(j + 1) % m]
        x = a[0] + (b[0] - a[0]) * alpha
        y = a[1] + (b[1] - a[1]) * alpha
        z = a[2] + (b[2] - a[2]) * alpha
        bank_deg = a[3] + (b[3] - a[3]) * alpha
        samples.append([
            round(x, 4),
            round(y, 4),
            round(z, 4),
            round(math.radians(bank_deg), 5),
            round(half_width, 3),
        ])
    return samples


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


def build_physics_trimesh(num_rings: int = 140, control_points=None, half_width: float = ROAD_HALF_WIDTH):
    if control_points is None:
        from .tracks import CIRCUIT_CONTROL_POINTS
        control_points = CIRCUIT_CONTROL_POINTS
    """Build closed 3D banked trimesh with wide extended floor under low-friction raised guardrails."""
    frames = sample_circuit_spline(num_rings, control_points)
    verts = []
    wall_w = half_width + 0.82
    floor_w = wall_w + 2.50
    for pos, _, right, up, _, _ in frames:
        px, py, pz = pos
        def pt(lat, dy):
            return (
                round(px + right[0] * lat + up[0] * dy, 4),
                round(py + right[1] * lat + up[1] * dy, 4),
                round(pz + right[2] * lat + up[2] * dy, 4),
            )
        verts.append(pt(-wall_w - 0.12, 3.6))  # +0: left wall top
        verts.append(pt(-wall_w, 0.14))        # +1: left wall base (floated above road so wheel raycasts never snag)
        verts.append(pt(-floor_w, 0.0))        # +2: extended left floor outer edge
        verts.append(pt( floor_w, 0.0))        # +3: extended right floor outer edge
        verts.append(pt( wall_w, 0.14))        # +4: right wall base
        verts.append(pt( wall_w + 0.12, 3.6))  # +5: right wall top

    floor_tris = []
    wall_tris = []
    for i in range(num_rings):
        j = (i + 1) % num_rings
        b0 = i * 6
        b1 = j * 6
        floor_tris.append((b0 + 2, b0 + 3, b1 + 2))
        floor_tris.append((b0 + 3, b1 + 3, b1 + 2))
        wall_tris.append((b0 + 0, b0 + 1, b1 + 0))
        wall_tris.append((b0 + 1, b1 + 1, b1 + 0))
        wall_tris.append((b0 + 4, b0 + 5, b1 + 4))
        wall_tris.append((b0 + 5, b1 + 5, b1 + 4))
    return verts, floor_tris, wall_tris


def _yaw_pitch_from_fwd(fwd):
    yaw = math.atan2(fwd[0], fwd[2])
    pitch = -math.asin(max(-1.0, min(1.0, fwd[1])))
    return yaw, pitch

