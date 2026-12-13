"""Track control-point definitions and circuit / scenery GLB generators."""

from __future__ import annotations

import math

from .mesh import MeshPart, concrete_pbr_maps, dump_parts_glb, gantry_banner_png, tarmac_pbr_maps
from .spline import ROAD_HALF_WIDTH, sample_circuit_spline, verify_stage_geometry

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
    asphalt_rgb=(1.0, 1.0, 1.0),
    asphalt_metallic: float = 0.04,
    asphalt_roughness: float = 0.84,
    pier_rgb=(0.46, 0.53, 0.58),
    curb_a_rgb=(0.92, 0.22, 0.20),
    curb_b_rgb=(0.94, 0.95, 0.97),
    barrier_rgb=(0.76, 0.80, 0.84),
    rail_rgb=(0.22, 0.30, 0.42),
    pier_style: str = "viaduct",
) -> bytes:
    """Watertight 200-ring banked 3D track with glowing >>> boost chevrons, curbs, rails, arches & piers."""
    frames = sample_circuit_spline(200, control_points)
    n_rings = len(frames)
    hw = half_width
    curb_w = 0.85
    wall_w = 0.55

    parts = [MeshPart(i) for i in range(12)]
    # 0: Textured PBR Asphalt Deck, 1: Concrete Underdeck & Piers, 2: Coral Curbs, 3: Ivory Curbs,
    # 4: Barrier Concrete, 5: Steel Guardrail & Posts, 6: Arch Warm, 7: Arch Cool, 8: Gantry Banner,
    # 9: Electric Cyan >>> Boost Chevrons, 10: Radiant Gold >>> Boost Chevrons, 11: Biome Rail LED Strip

    road_grid, road_uvs = [], []
    under_grid, under_uvs = [], []
    bar_l_grid, bar_r_grid, bar_uvs = [], [], []
    rail_l_grid, rail_r_grid = [], []
    led_l_grid, led_r_grid = [], []

    for i in range(n_rings + 1):
        pos, _, right, up, dist, total_len = frames[i % n_rings]
        if i == n_rings:
            dist = total_len
        v_coord = dist / 14.0
        c_v = dist / 6.0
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
        under_uvs.append([(0.0, c_v), (0.33, c_v), (0.66, c_v), (1.0, c_v)])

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
        bar_uvs.append([(0.0, c_v), (0.25, c_v), (0.50, c_v), (0.75, c_v)])

        rail_l_grid.append([
            pt(-hw - curb_w - 0.10, 0.94),
            pt(-hw - curb_w - 0.10, 1.30),
            pt(-hw - curb_w - 0.36, 1.30),
            pt(-hw - curb_w - 0.36, 0.94),
        ])
        rail_r_grid.append([
            pt(hw + curb_w + 0.36, 0.94),
            pt(hw + curb_w + 0.36, 1.30),
            pt(hw + curb_w + 0.10, 1.30),
            pt(hw + curb_w + 0.10, 0.94),
        ])
        led_l_grid.append([
            pt(-hw - curb_w - 0.085, 1.07),
            pt(-hw - curb_w - 0.085, 1.15),
            pt(-hw - curb_w - 0.125, 1.15),
            pt(-hw - curb_w - 0.125, 1.07),
        ])
        led_r_grid.append([
            pt(hw + curb_w + 0.125, 1.07),
            pt(hw + curb_w + 0.125, 1.15),
            pt(hw + curb_w + 0.085, 1.15),
            pt(hw + curb_w + 0.085, 1.07),
        ])

    parts[0].add_smooth_grid(road_grid, road_uvs, closed_u=False, closed_v=False, flip=True)
    parts[1].add_smooth_grid(under_grid, under_uvs, closed_u=False, closed_v=False, flip=False)
    parts[4].add_smooth_grid(bar_l_grid, bar_uvs, closed_u=False, closed_v=True, flip=False)
    parts[4].add_smooth_grid(bar_r_grid, bar_uvs, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[5].add_smooth_grid(rail_r_grid, closed_u=False, closed_v=True, flip=False)
    parts[11].add_smooth_grid(led_l_grid, closed_u=False, closed_v=True, flip=False)
    parts[11].add_smooth_grid(led_r_grid, closed_u=False, closed_v=True, flip=False)
    assert sum(n[1] for n in parts[0].normals) / max(1, len(parts[0].normals)) > 0.7, "road normal must point upward"

    # Guardrail Steel Support Posts every 3 rings along both left & right rails
    for i in range(0, n_rings, 3):
        pos, fwd, right, up, _, _ = frames[i]
        for side in (-1.0, 1.0):
            lat = side * (hw + curb_w + 0.24)
            p_c = (
                pos[0] + right[0] * lat + up[0] * 1.10,
                pos[1] + right[1] * lat + up[1] * 1.10,
                pos[2] + right[2] * lat + up[2] * 1.10,
            )
            parts[5].add_oriented_prism(p_c, right, up, fwd, 0.075, 0.26, 0.095)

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
        if pier_style == "floating":
            pier_bot = pier_top - 5.2
        else:
            pier_bot = -3.4
        if pier_top - pier_bot <= 0.6:
            continue
        h = pier_top - pier_bot
        cy = 0.5 * (pier_top + pier_bot)
        for lat in (-lat_off, lat_off):
            parts[1].add_flat_box((pos[0] + right[0] * lat, cy, pos[2] + right[2] * lat), (1.30, h, 1.50), ry=yaw)
            parts[1].add_flat_box((pos[0] + right[0] * lat, pier_bot + 0.45, pos[2] + right[2] * lat), (1.95, 0.90, 2.15), ry=yaw)
        parts[1].add_flat_box((pos[0], pier_top - 0.42, pos[2]), (lat_off * 2.0 + 2.2, 0.88, 1.85), ry=yaw)
        parts[5].add_flat_box((pos[0], pier_top - 0.95, pos[2]), (lat_off * 2.0 + 1.2, 0.28, 1.20), ry=yaw)
        if pier_style == "floating":
            parts[1].add_flat_box((pos[0], pier_bot - 0.45, pos[2]), (lat_off * 1.4 + 1.8, 0.95, 1.95), ry=yaw)

    # Double-chord Ribbed Truss Track Arches
    for idx, ri in enumerate(arch_indices):
        pos, fwd, right, up, _, _ = frames[ri % n_rings]
        part_idx = 6 if idx % 2 == 0 else 7
        span_pts_a, span_pts_b = [], []
        n_arc = 14
        span_half = hw + 1.3
        for a in range(n_arc + 1):
            t = a / n_arc
            lat = -span_half + (span_half * 2.0) * t
            arch_h = math.sin(math.pi * t) * 8.2 - 0.2
            bx = pos[0] + right[0] * lat + up[0] * arch_h
            by = pos[1] + right[1] * lat + up[1] * arch_h
            bz = pos[2] + right[2] * lat + up[2] * arch_h
            span_pts_a.append((bx - fwd[0] * 0.48, by - fwd[1] * 0.48, bz - fwd[2] * 0.48))
            span_pts_b.append((bx + fwd[0] * 0.48, by + fwd[1] * 0.48, bz + fwd[2] * 0.48))
        for p_a, p_b in zip(span_pts_a, span_pts_a[1:]):
            parts[part_idx].add_tube_segment(p_a, p_b, 0.24, 0.24, sides=10)
        for p_a, p_b in zip(span_pts_b, span_pts_b[1:]):
            parts[part_idx].add_tube_segment(p_a, p_b, 0.24, 0.24, sides=10)
        for p_a, p_b in zip(span_pts_a[::2], span_pts_b[::2]):
            parts[5].add_tube_segment(p_a, p_b, 0.14, 0.14, sides=8)

    # Glowing Forward >>> Boost Chevrons & Gate Pylons
    for ri in boost_indices:
        _add_boost_chevron_gate(parts[9], parts[10], frames[ri % n_rings], hw)

    # Architectural Truss Start/Finish Gantry + 5-Pod F1 Start Lights at grid_pos
    gx, gy, gz = grid_pos
    post_x = hw + 1.65
    for sx in (-post_x, post_x):
        parts[5].add_flat_box((sx + gx - 0.42, gy + 3.4, gz - 0.42), (0.36, 7.2, 0.36))
        parts[5].add_flat_box((sx + gx + 0.42, gy + 3.4, gz + 0.42), (0.36, 7.2, 0.36))
        parts[5].add_flat_box((sx + gx - 0.42, gy + 3.4, gz + 0.42), (0.36, 7.2, 0.36))
        parts[5].add_flat_box((sx + gx + 0.42, gy + 3.4, gz - 0.42), (0.36, 7.2, 0.36))
        parts[4].add_flat_box((gx + sx, gy + 0.9, gz), (1.28, 2.0, 1.40))
    parts[5].add_flat_box((gx, gy + 6.95, gz), (post_x * 2.0 + 1.6, 0.62, 1.18))
    parts[5].add_flat_box((gx, gy + 4.82, gz), (4.6, 0.34, 0.48))
    for pod in (-1.6, -0.8, 0.0, 0.8, 1.6):
        parts[5].add_flat_box((gx + pod, gy + 4.65, gz), (0.44, 0.46, 0.54))
        parts[2].add_flat_box((gx + pod, gy + 4.64, gz - 0.27), (0.28, 0.28, 0.06))
    bw = hw + 0.6
    parts[8].add_flat_quad(
        (gx - bw, gy + 5.15, gz - 0.62), (gx + bw, gy + 5.15, gz - 0.62),
        (gx + bw, gy + 6.90, gz - 0.62), (gx - bw, gy + 6.90, gz - 0.62),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )
    parts[8].add_flat_quad(
        (gx + bw, gy + 5.15, gz + 0.62), (gx - bw, gy + 5.15, gz + 0.62),
        (gx - bw, gy + 6.90, gz + 0.62), (gx + bw, gy + 6.90, gz + 0.62),
        uvs=[(0.0, 1.0), (1.0, 1.0), (1.0, 0.0), (0.0, 0.0)],
    )

    asphalt_alb, asphalt_nrm, asphalt_orm = tarmac_pbr_maps(
        512, 512, stripe_rgb=stripe_rgb, wet_factor=(0.65 if asphalt_roughness < 0.55 else 0.15)
    )
    banner_png = gantry_banner_png(512, 128)
    conc_alb, conc_nrm, conc_orm = concrete_pbr_maps(512, 512)
    materials = [
        {
            "name": "Textured Coastal Asphalt",
            "pbrMetallicRoughness": {
                "baseColorFactor": [*asphalt_rgb, 1],
                "baseColorTexture": {"index": 0},
                "metallicRoughnessTexture": {"index": 2},
                "metallicFactor": max(0.08, asphalt_metallic),
                "roughnessFactor": max(0.70, asphalt_roughness),
            },
            "normalTexture": {"index": 1, "scale": 1.15},
            "occlusionTexture": {"index": 2, "strength": 0.75},
        },
        {
            "name": "Viaduct Concrete",
            "pbrMetallicRoughness": {
                "baseColorFactor": [*pier_rgb, 1],
                "baseColorTexture": {"index": 4},
                "metallicRoughnessTexture": {"index": 6},
                "metallicFactor": 0.10,
                "roughnessFactor": 0.90,
            },
            "normalTexture": {"index": 5, "scale": 0.85},
            "occlusionTexture": {"index": 6, "strength": 0.70},
        },
        {"name": "Coral Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [*curb_a_rgb, 1], "metallicFactor": 0.05, "roughnessFactor": 0.58}},
        {"name": "Ivory Curbs",              "pbrMetallicRoughness": {"baseColorFactor": [*curb_b_rgb, 1], "metallicFactor": 0.05, "roughnessFactor": 0.55}},
        {
            "name": "Jersey Barrier",
            "pbrMetallicRoughness": {
                "baseColorFactor": [*barrier_rgb, 1],
                "baseColorTexture": {"index": 4},
                "metallicRoughnessTexture": {"index": 6},
                "metallicFactor": 0.12,
                "roughnessFactor": 0.82,
            },
            "normalTexture": {"index": 5, "scale": 0.80},
        },
        {"name": "Steel Guardrail",          "pbrMetallicRoughness": {"baseColorFactor": [*rail_rgb, 1], "metallicFactor": 0.76, "roughnessFactor": 0.30}},
        {"name": "Sky Arch Warm",            "pbrMetallicRoughness": {"baseColorFactor": [*arch_warm_rgb, 1], "metallicFactor": 0.42, "roughnessFactor": 0.28}},
        {"name": "Sky Arch Cool",            "pbrMetallicRoughness": {"baseColorFactor": [*arch_cool_rgb, 1], "metallicFactor": 0.42, "roughnessFactor": 0.28}},
        {"name": "Gantry Banner",            "pbrMetallicRoughness": {"baseColorFactor": [1.0, 1.0, 1.0, 1], "baseColorTexture": {"index": 3}, "metallicFactor": 0.18, "roughnessFactor": 0.42}},
        {"name": "Electric Cyan Boost Chevron", "pbrMetallicRoughness": {"baseColorFactor": [0.06, 0.96, 1.0, 1], "metallicFactor": 0.12, "roughnessFactor": 0.14}, "emissiveFactor": [0.06, 0.84, 0.95]},
        {"name": "Radiant Gold Boost Chevron",  "pbrMetallicRoughness": {"baseColorFactor": [1.0, 0.86, 0.14, 1], "metallicFactor": 0.16, "roughnessFactor": 0.14}, "emissiveFactor": [0.85, 0.68, 0.08]},
        {"name": "Safety Rail LED Guide",       "pbrMetallicRoughness": {"baseColorFactor": [*arch_cool_rgb, 1], "metallicFactor": 0.10, "roughnessFactor": 0.22}, "emissiveFactor": [c * 0.85 for c in arch_cool_rgb]},
    ]
    return dump_parts_glb(
        glb_cls,
        mesh_name,
        parts,
        materials,
        embedded_pngs=[asphalt_alb, asphalt_nrm, asphalt_orm, banner_png, conc_alb, conc_nrm, conc_orm],
    )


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

    # Coastal bay resort city towers & grandstand are now generated cleanly via AGE 3D procedural entities (`entities.age3d.json`).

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

    # Lighthouse & Start/Finish Spectator Grandstand are now powered by AGE 3D procedural recipes (`lighthouse.age3d.json`, `grandstand.age3d.json`).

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

