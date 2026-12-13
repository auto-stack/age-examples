"""Deterministic Blender 5.3.x procedural generator for 9 high-detail rally cars and wheels."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.rally.car_specs import CAR_SPECS, CarSpec  # noqa: E402

WHEEL_HUBS_GLTF = (
    (0.88, -0.13, 1.32),
    (-0.88, -0.13, 1.32),
    (0.88, -0.13, -1.32),
    (-0.88, -0.13, -1.32),
)
MAX_BODY_TRIS = 15800
MIN_BODY_TRIS = 6000


def to_b(x: float, y: float, z: float) -> Vector:
    """Convert glTF (+X right, +Y up, +Z nose) to Blender (+X, -Z, +Y) for export_yup=True."""
    return Vector((x, -z, y))


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    color: tuple[float, float, float],
    metallic: float = 0.0,
    roughness: float = 0.5,
    emission: tuple[float, float, float] | None = None,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.diffuse_color = (*color, 1.0)
    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf is not None:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        bsdf.inputs["Metallic"].default_value = metallic
        bsdf.inputs["Roughness"].default_value = roughness
        if emission is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (
                min(1.0, max(0.0, emission[0])),
                min(1.0, max(0.0, emission[1])),
                min(1.0, max(0.0, emission[2])),
                1.0,
            )
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


def _catmull_rom(p0: float, p1: float, p2: float, p3: float, t: float) -> float:
    t2 = t * t
    t3 = t2 * t
    return 0.5 * (
        (2.0 * p1)
        + (-p0 + p2) * t
        + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
        + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
    )


def _sample_stations(spec: CarSpec, u: float) -> tuple[float, float, float, float]:
    st = spec.stations
    if u <= st[0][0]:
        return st[0][1], st[0][2], st[0][3], st[0][4]
    if u >= st[-1][0]:
        return st[-1][1], st[-1][2], st[-1][3], st[-1][4]
    idx = 0
    for i in range(len(st) - 1):
        if st[i][0] <= u <= st[i + 1][0]:
            idx = i
            break
    u1, u2 = st[idx][0], st[idx + 1][0]
    t = (u - u1) / max(1e-6, u2 - u1)
    i0 = max(0, idx - 1)
    i3 = min(len(st) - 1, idx + 2)
    hw = _catmull_rom(st[i0][1], st[idx][1], st[idx + 1][1], st[i3][1], t)
    bot = _catmull_rom(st[i0][2], st[idx][2], st[idx + 1][2], st[i3][2], t)
    top = _catmull_rom(st[i0][3], st[idx][3], st[idx + 1][3], st[i3][3], t)
    sq = _catmull_rom(st[i0][4], st[idx][4], st[idx + 1][4], st[i3][4], t)
    return (
        min(spec.max_half_width, max(0.32, hw)),
        max(-0.405, min(-0.24, bot)),
        min(0.815, max(0.0, top)),
        max(1.8, min(4.0, sq)),
    )


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _signed_pow(v: float, p: float) -> float:
    return math.copysign(abs(v) ** p, v)


def _section_params(spec: CarSpec, u: float, half_len: float) -> tuple[float, float, float, float, float, float, float, float, float]:
    """Shared section parameters used by both `_loft_main_body` and `_body_top_y`."""
    z_g = u * half_len
    hw, bot_y, top_y, sq = _sample_stations(spec, u)
    has_haunch = "four_door" not in spec.features
    front_fender = math.exp(-((z_g - 1.32) / 0.42) ** 2)
    rear_fender = math.exp(-((z_g + 1.32) / 0.46) ** 2)
    fender_swell = (
        (0.045 * front_fender + 0.055 * rear_fender)
        if has_haunch
        else (0.02 * (front_fender + rear_fender))
    )
    mid_coke = 1.0 - (0.045 * math.exp(-(u / 0.25) ** 2) if "shrink_wrap_sides" in spec.features else 0.0)
    eff_hw = min(spec.max_half_width - 0.01, hw * mid_coke + fender_swell * 0.55)
    u_rear, u_front, belt_y, roof_w_frac = spec.canopy
    canopy_mask = _smoothstep(u_rear - 0.14, u_rear + 0.12, u) * (
        1.0 - _smoothstep(u_front - 0.12, u_front + 0.14, u)
    )
    return eff_hw, bot_y, top_y, sq, belt_y, roof_w_frac, canopy_mask, front_fender, rear_fender


def _upper_surface_xy(
    spec: CarSpec,
    ex: float,
    ey: float,
    params: tuple[float, float, float, float, float, float, float, float, float],
) -> tuple[float, float]:
    eff_hw, _, top_y, _, belt_y, roof_w_frac, canopy_mask, front_fender, rear_fender = params
    y_raw = belt_y + (top_y - belt_y) * max(0.0, ey)
    if y_raw <= belt_y:
        return ex * eff_hw, y_raw
    h_frac = max(0.0, min(1.0, (y_raw - belt_y) / max(0.04, top_y - belt_y)))
    target_w = roof_w_frac + (1.0 - roof_w_frac) * (1.0 - h_frac ** 0.78)
    w_scale = 1.0 * (1.0 - canopy_mask) + target_w * canopy_mask
    shoulder = math.exp(-((abs(ex) - 0.72) / 0.24) ** 2)
    hood_channel = (1.0 - canopy_mask) * (front_fender * 0.04 + rear_fender * 0.045)
    center_dip = (
        (0.025 if "angular_hood" in spec.features else 0.018)
        * (1.0 - canopy_mask)
        * max(0.0, 1.0 - (abs(ex) / 0.55) ** 2)
    )
    y_g = min(0.815, y_raw + hood_channel * shoulder - center_dip)
    return ex * eff_hw * w_scale, y_g


def _body_top_y(spec: CarSpec, x: float, z_g: float, half_len: float) -> float:
    """Evaluate exact upper-surface glTF Y at `(x, z_g)` matching the loft cross-section."""
    u = max(-1.0, min(1.0, z_g / max(1e-5, half_len)))
    params = _section_params(spec, u, half_len)
    eff_hw, _, top_y, sq, belt_y, roof_w_frac, canopy_mask, _, _ = params
    w_scale = 1.0
    ex = 0.0
    # 4 fixed-point steps invert canopy horizontal taper accurately for roof/buttress decals.
    for _ in range(4):
        ex = min(0.999, abs(x) / max(1e-4, eff_hw * w_scale))
        ey = max(0.0, 1.0 - ex ** sq) ** (1.0 / sq)
        h_frac = max(0.0, min(1.0, ((belt_y + (top_y - belt_y) * ey) - belt_y) / max(0.04, top_y - belt_y)))
        target_w = roof_w_frac + (1.0 - roof_w_frac) * (1.0 - h_frac ** 0.78)
        w_scale = 1.0 * (1.0 - canopy_mask) + target_w * canopy_mask
    ex = min(0.999, abs(x) / max(1e-4, eff_hw * w_scale))
    ey = max(0.0, 1.0 - ex ** sq) ** (1.0 / sq)
    _, y_g = _upper_surface_xy(spec, ex, ey, params)
    return y_g


def _create_car_materials(spec: CarSpec) -> dict[str, bpy.types.Material]:
    return {
        "paint": make_mat("Body Paint", spec.color, metallic=0.55, roughness=0.22),
        "accent": make_mat("Accent Trim", spec.accent, metallic=0.45, roughness=0.25),
        "carbon": make_mat("Carbon Aero", (0.045, 0.05, 0.055), metallic=0.22, roughness=0.34),
        "grille": make_mat("Dark Grille", (0.018, 0.02, 0.024), metallic=0.12, roughness=0.58),
        "liner": make_mat("Arch Liner", (0.022, 0.022, 0.026), metallic=0.0, roughness=0.80),
        "glass": make_mat("Tinted Canopy Glass", (0.03, 0.04, 0.055), metallic=0.18, roughness=0.07),
        "headlight": make_mat(
            "Headlight LED", (0.94, 0.97, 1.0), metallic=0.10, roughness=0.08, emission=(0.88, 0.94, 1.0)
        ),
        "taillight": make_mat(
            "Taillight LED", (0.90, 0.07, 0.07), metallic=0.10, roughness=0.10, emission=(0.90, 0.07, 0.06)
        ),
        "exhaust": make_mat("Titanium Exhaust", (0.50, 0.46, 0.42), metallic=0.90, roughness=0.24),
        "badge": make_mat("Chrome Badge", (0.85, 0.87, 0.90), metallic=0.95, roughness=0.14),
    }


def _new_mesh_obj(name: str, bm: bmesh.types.BMesh, mats: list[bpy.types.Material]) -> bpy.types.Object:
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    uv_layer = mesh.uv_layers.new(name="UVMap")
    if mesh.loops:
        for poly in mesh.polygons:
            for li in poly.loop_indices:
                v = mesh.vertices[mesh.loops[li].vertex_index].co
                uv_layer.data[li].uv = (v.x * 0.4 + 0.5, v.y * 0.22 + 0.5)
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def _merge_bmesh(dst: bmesh.types.BMesh, src: bmesh.types.BMesh) -> None:
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf.material_index = f.material_index
        nf.smooth = f.smooth


def _add_box_bmesh(
    bm: bmesh.types.BMesh,
    center_gltf: tuple[float, float, float],
    half_ext_gltf: tuple[float, float, float],
    mat_idx: int,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    rot_z_deg: float = 0.0,
    taper_z: float = 1.0,
) -> None:
    hx, hy, hz = half_ext_gltf
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=2.0)
    for v in sub.verts:
        vx = v.co.x * hx
        vy = v.co.y * hy
        vz = v.co.z * hz
        if v.co.z > 0.0:
            vx *= taper_z
        v.co = to_b(vx, vy, vz)
    rot = (
        Matrix.Rotation(math.radians(rot_y_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(-rot_z_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    )
    trans = Matrix.Translation(to_b(*center_gltf))
    bmesh.ops.transform(sub, matrix=trans @ rot, verts=sub.verts)
    for f in sub.faces:
        f.material_index = mat_idx
    _merge_bmesh(bm, sub)
    sub.free()


def _add_cyl_bmesh(
    bm: bmesh.types.BMesh,
    center_gltf: tuple[float, float, float],
    radius1: float,
    radius2: float,
    depth: float,
    segments: int,
    axis: str,
    mat_idx: int,
    cap_ends: bool = True,
) -> None:
    sub = bmesh.new()
    bmesh.ops.create_cone(
        sub,
        cap_ends=cap_ends,
        cap_tris=cap_ends,
        segments=segments,
        radius1=radius1,
        radius2=radius2,
        depth=depth,
    )
    if axis == "X":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Z":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    else:
        rot = Matrix.Identity(4)
    trans = Matrix.Translation(to_b(*center_gltf))
    bmesh.ops.transform(sub, matrix=trans @ rot, verts=sub.verts)
    for f in sub.faces:
        f.material_index = mat_idx
    _merge_bmesh(bm, sub)
    sub.free()


def _add_conforming_strip(
    bm: bmesh.types.BMesh,
    spec: CarSpec,
    half_len: float,
    path_xz: list[tuple[float, float]],
    half_widths: list[float],
    y_bot_off: float,
    y_top_off: float,
    mat_idx: int,
) -> None:
    """Build a surface-hugging 3D strip following `_body_top_y` across `(x, z)` waypoints."""
    n = len(path_xz)
    if n < 2:
        return
    sub = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for i, (cx, cz) in enumerate(path_xz):
        if i == 0:
            dx, dz = path_xz[1][0] - cx, path_xz[1][1] - cz
        elif i == n - 1:
            dx, dz = cx - path_xz[-2][0], cz - path_xz[-2][1]
        else:
            dx, dz = path_xz[i + 1][0] - path_xz[i - 1][0], path_xz[i + 1][1] - path_xz[i - 1][1]
        dlen = max(1e-5, math.hypot(dx, dz))
        nx_p, nz_p = -dz / dlen, dx / dlen
        hw = half_widths[i]
        lx, lz = cx - hw * nx_p, cz - hw * nz_p
        rx, rz = cx + hw * nx_p, cz + hw * nz_p
        yl = _body_top_y(spec, lx, lz, half_len)
        yc = _body_top_y(spec, cx, cz, half_len)
        yr = _body_top_y(spec, rx, rz, half_len)
        # 6-point closed section (left-top, center-top, right-top, right-bot, center-bot, left-bot)
        rings.append([
            sub.verts.new(to_b(lx, yl + y_top_off, lz)),
            sub.verts.new(to_b(cx, yc + y_top_off, cz)),
            sub.verts.new(to_b(rx, yr + y_top_off, rz)),
            sub.verts.new(to_b(rx, yr + y_bot_off, rz)),
            sub.verts.new(to_b(cx, yc + y_bot_off, cz)),
            sub.verts.new(to_b(lx, yl + y_bot_off, lz)),
        ])
    for i in range(n - 1):
        for p in range(6):
            q = (p + 1) % 6
            f = sub.faces.new((rings[i][p], rings[i + 1][p], rings[i + 1][q], rings[i][q]))
            f.material_index = mat_idx
            f.smooth = True
    f0 = sub.faces.new(tuple(reversed(rings[0])))
    f0.material_index = mat_idx
    f1 = sub.faces.new(tuple(rings[-1]))
    f1.material_index = mat_idx
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_bmesh(bm, sub)
    sub.free()


def _add_radial_spoke(
    bm: bmesh.types.BMesh,
    x_center: float,
    x_half: float,
    ang_rad: float,
    r_inner: float,
    r_outer: float,
    w_inner: float,
    w_outer: float,
    mat_idx: int,
    tangential_skew: float = 0.0,
) -> None:
    """Build a radial spoke directly in glTF Y-Z wheel plane (zero rotation ambiguity)."""
    cy, sz = math.cos(ang_rad), math.sin(ang_rad)
    ty, tz = -sz, cy
    p_in = (r_inner * cy, r_inner * sz)
    p_out = (r_outer * cy + tangential_skew * ty, r_outer * sz + tangential_skew * tz)
    pts_2d = (
        (p_in[0] - w_inner * ty, p_in[1] - w_inner * tz),
        (p_in[0] + w_inner * ty, p_in[1] + w_inner * tz),
        (p_out[0] + w_outer * ty, p_out[1] + w_outer * tz),
        (p_out[0] - w_outer * ty, p_out[1] - w_outer * tz),
    )
    sub = bmesh.new()
    v_lo = [sub.verts.new(to_b(x_center - x_half, py, pz)) for py, pz in pts_2d]
    v_hi = [sub.verts.new(to_b(x_center + x_half, py, pz)) for py, pz in pts_2d]
    sub.faces.new((v_lo[0], v_lo[3], v_lo[2], v_lo[1]))
    sub.faces.new((v_hi[0], v_hi[1], v_hi[2], v_hi[3]))
    for i in range(4):
        j = (i + 1) % 4
        sub.faces.new((v_lo[i], v_hi[i], v_hi[j], v_lo[j]))
    for f in sub.faces:
        f.material_index = mat_idx
    _merge_bmesh(bm, sub)
    sub.free()


def _build_aligned_u_samples(spec: CarSpec) -> list[float]:
    u_rear, u_front, _, _ = spec.canopy
    base = [-1.0 + 2.0 * i / 87.0 for i in range(88)]
    anchors = [
        max(-0.96, min(0.96, u_rear + 0.04)),
        max(-0.96, min(0.96, u_rear + 0.22)),
        max(-0.96, min(0.96, u_front - 0.24)),
        max(-0.96, min(0.96, u_front - 0.04)),
    ]
    kept = list(anchors)
    for u in base:
        if all(abs(u - a) > 0.010 for a in anchors):
            kept.append(u)
    kept.sort()
    if kept[0] > -1.0:
        kept[0] = -1.0
    if kept[-1] < 1.0:
        kept[-1] = 1.0
    return kept


def _build_aligned_ring_angles() -> list[float]:
    anchors = [
        0.0, 0.06, 0.19, 0.34, 0.48, 0.66, 0.85, 1.05, 1.25, 1.45,
        1.65, 1.88, 2.15, 2.45, 2.75, math.pi,
    ]
    full = list(anchors)
    for a in reversed(anchors[1:-1]):
        full.append(2.0 * math.pi - a)
    refined: list[float] = []
    for i, a in enumerate(full):
        refined.append(a)
        nxt = full[(i + 1) % len(full)]
        span = (nxt - a) if i + 1 < len(full) else (2.0 * math.pi - a)
        steps = max(1, int(round(span / 0.11)))
        for s in range(1, steps):
            refined.append(a + span * (s / steps))
    return refined


def _loft_main_body(spec: CarSpec, mat_indices: dict[str, int]) -> bmesh.types.BMesh:
    bm = bmesh.new()
    u_samples = _build_aligned_u_samples(spec)
    ring_angles = _build_aligned_ring_angles()
    n_sec = len(u_samples)
    n_ring = len(ring_angles)
    half_len = (spec.length - 0.09) * 0.5
    u_rear, u_front, _, _ = spec.canopy
    has_two_tone = "two_tone" in spec.features
    has_stripes = "dual_stripes" in spec.features

    rings: list[list[bmesh.types.BMVert]] = []
    ring_meta: list[tuple[float, float, float, float]] = []

    for si, u in enumerate(u_samples):
        z_g = u * half_len
        params = _section_params(spec, u, half_len)
        eff_hw, bot_y, top_y, sq, belt_y, _, _, _, _ = params
        end_scale = 0.94 if (si == 0 or si == n_sec - 1) else 1.0

        ring_verts: list[bmesh.types.BMVert] = []
        for ang in ring_angles:
            sx = math.sin(ang)
            sy = math.cos(ang)
            ex = _signed_pow(sx, 2.0 / sq)
            ey = _signed_pow(sy, 2.0 / sq)

            if ey >= 0.0:
                x_g, y_g = _upper_surface_xy(spec, ex, ey, params)
            else:
                y_g = belt_y + (belt_y - bot_y) * ey
                w_scale = 0.91 + 0.09 * (1.0 - abs(ey) ** 2.4)
                x_g = ex * eff_hw * w_scale

            ring_verts.append(bm.verts.new(to_b(x_g * end_scale, y_g, z_g)))
        rings.append(ring_verts)
        ring_meta.append((u, eff_hw, belt_y, top_y))

    bm.verts.ensure_lookup_table()
    w_rear_end = u_rear + 0.04
    w_rear_mid = u_rear + 0.22
    w_front_mid = u_front - 0.24
    w_front_end = u_front - 0.04

    for si in range(n_sec - 1):
        u_mid = 0.5 * (ring_meta[si][0] + ring_meta[si + 1][0])
        r0 = rings[si]
        r1 = rings[si + 1]
        for ri in range(n_ring):
            rj = (ri + 1) % n_ring
            a0 = ring_angles[ri]
            a1 = ring_angles[rj] if rj > ri else 2.0 * math.pi
            a_mid = 0.5 * (a0 + a1)
            sym_a = a_mid if a_mid <= math.pi else (2.0 * math.pi - a_mid)

            f = bm.faces.new((r0[ri], r1[ri], r1[rj], r0[rj]))
            f.smooth = True

            mat_idx = mat_indices["paint"]
            in_canopy_z = w_rear_end <= u_mid <= w_front_end
            is_windshield = w_front_mid <= u_mid <= w_front_end and sym_a < 0.85
            is_rear_glass = (w_rear_end + 0.06) <= u_mid <= w_rear_mid and sym_a < 0.48
            is_side_glass = (w_rear_end + 0.06) <= u_mid < w_front_mid and 0.48 <= sym_a < 0.85
            is_visor = "wrap_visor" in spec.features and in_canopy_z and sym_a < 0.85 and u_mid >= w_front_mid - 0.06

            if sym_a >= 1.88:
                mat_idx = mat_indices["carbon"]
            elif is_windshield or is_rear_glass or is_side_glass or is_visor:
                mat_idx = mat_indices["glass"]
            elif has_two_tone and sym_a < 0.34 and u_mid > -0.82:
                mat_idx = mat_indices["accent"]
            elif has_stripes and 0.06 <= sym_a < 0.19 and not (w_front_mid <= u_mid <= w_front_end):
                mat_idx = mat_indices["accent"]
            f.material_index = mat_idx

    rc0 = to_b(0.0, 0.46 * spec.stations[0][2] + 0.54 * spec.stations[0][3], -half_len - 0.002)
    fc0 = to_b(0.0, 0.58 * spec.stations[-1][2] + 0.42 * spec.stations[-1][3], half_len + 0.005)
    rear_bevel = [bm.verts.new(v.co.lerp(rc0, 0.50) + Vector((0.0, 0.008, 0.0))) for v in rings[0]]
    front_bevel = [bm.verts.new(v.co.lerp(fc0, 0.52) + Vector((0.0, -0.016, 0.0))) for v in rings[-1]]
    rear_center = bm.verts.new(rc0 + Vector((0.0, 0.012, 0.0)))
    front_center = bm.verts.new(fc0 + Vector((0.0, -0.024, 0.0)))
    for ri in range(n_ring):
        rj = (ri + 1) % n_ring
        for quad in (
            (rear_bevel[ri], rings[0][ri], rings[0][rj], rear_bevel[rj]),
            (rings[-1][ri], front_bevel[ri], front_bevel[rj], rings[-1][rj]),
        ):
            fq = bm.faces.new(quad)
            fq.material_index = mat_indices["paint"]
            fq.smooth = True
        fr = bm.faces.new((rear_center, rear_bevel[rj], rear_bevel[ri]))
        fr.material_index = mat_indices["paint"]
        fr.smooth = True
        ff = bm.faces.new((front_center, front_bevel[ri], front_bevel[rj]))
        ff.material_index = mat_indices["paint"]
        ff.smooth = True

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _cut_wheel_arches(body_obj: bpy.types.Object, liner_mat: bpy.types.Material) -> None:
    if liner_mat.name not in [m.name for m in body_obj.data.materials]:
        body_obj.data.materials.append(liner_mat)

    for idx, (hx, hy, hz) in enumerate(WHEEL_HUBS_GLTF):
        bm = bmesh.new()
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            cap_tris=True,
            segments=36,
            radius1=0.405,
            radius2=0.405,
            depth=0.52,
        )
        x_center = math.copysign(0.90, hx)
        mat = Matrix.Translation(to_b(x_center, hy, hz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.transform(bm, matrix=mat, verts=bm.verts)
        for f in bm.faces:
            f.material_index = 0
        mesh = bpy.data.meshes.new(f"ArchCutter_{idx}")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(liner_mat)
        cutter = bpy.data.objects.new(f"ArchCutter_{idx}", mesh)
        bpy.context.collection.objects.link(cutter)

        mod = body_obj.modifiers.new(name=f"ArchCut_{idx}", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        if hasattr(mod, "solver"):
            mod.solver = "EXACT"
        bpy.context.view_layer.objects.active = body_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(mesh)


def _add_surface_headlights(bm: bmesh.types.BMesh, spec: CarSpec, half_len: float, mi: dict[str, int]) -> None:
    nose_hw, _, _, _ = _sample_stations(spec, 0.88)
    n_seg = 9
    style = spec.headlight_style

    def make_path(sx: float, z0: float, z1: float, x0: float, x1: float) -> list[tuple[float, float]]:
        pts = []
        for k in range(n_seg):
            t = k / (n_seg - 1)
            # Subtle curved fender sweep
            tc = t ** 1.15
            px = sx * (x0 + (x1 - x0) * t)
            pz = z0 + (z1 - z0) * tc
            pts.append((px, pz))
        return pts

    if style in ("blade", "slash"):
        z0, z1 = half_len - 0.14, half_len - 0.44
        x0, x1 = nose_hw * 0.32, nose_hw * 0.72
        lens_hw = 0.024
    elif style == "quad_round":
        # Two wide rounded lamp pads inside a continuous nose bezel
        for sx in (-1.0, 1.0):
            base_path = make_path(sx, half_len - 0.14, half_len - 0.34, nose_hw * 0.34, nose_hw * 0.68)
            _add_conforming_strip(bm, spec, half_len, base_path, [0.050] * n_seg, -0.002, 0.004, mi["carbon"])
            for p0, p1 in ((0.36, 0.49), (0.55, 0.68)):
                pad_path = [
                    (sx * (nose_hw * (p0 + (p1 - p0) * (k / 5.0))), half_len - 0.15 - 0.18 * ((p0 + (p1 - p0) * (k / 5.0) - 0.34) / 0.34))
                    for k in range(6)
                ]
                _add_conforming_strip(bm, spec, half_len, pad_path, [0.036] * 6, 0.001, 0.009, mi["headlight"])
        return
    else:
        z0, z1 = half_len - 0.14, half_len - 0.38
        x0, x1 = nose_hw * 0.30, nose_hw * 0.68
        lens_hw = 0.034 if style != "water_drop" else 0.040

    bez_hw = lens_hw + 0.014
    for sx in (-1.0, 1.0):
        path = make_path(sx, z0, z1, x0, x1)
        _add_conforming_strip(bm, spec, half_len, path, [bez_hw] * n_seg, -0.002, 0.004, mi["carbon"])
        _add_conforming_strip(bm, spec, half_len, path[1:-1], [lens_hw] * (n_seg - 2), 0.002, 0.009, mi["headlight"])


def _add_aero_and_details(bm: bmesh.types.BMesh, spec: CarSpec, mi: dict[str, int]) -> None:
    half_len = (spec.length - 0.09) * 0.5
    front_hw, front_bot, _, _ = _sample_stations(spec, 0.90)
    nose_hw, nose_bot, nose_top, _ = _sample_stations(spec, 0.98)
    mid_hw, _, _, _ = _sample_stations(spec, 0.0)
    rear_hw, _, deck_y, _ = _sample_stations(spec, -0.88)
    tail_hw, tail_bot, tail_top, _ = _sample_stations(spec, -0.97)
    u_rear, _, _, roof_w_frac = spec.canopy

    # 1. Contour-matched flush front splitter (hugs tapered nose underside)
    split_z0 = max(1.78, half_len - 0.34)
    split_z1 = half_len + (0.036 if "large_splitter" in spec.features else 0.022)
    split_n = 7
    s_rings = []
    for k in range(split_n):
        frac = k / (split_n - 1)
        sz = split_z0 + (split_z1 - split_z0) * frac
        shw, sbot, _, _ = _sample_stations(spec, min(1.0, sz / max(1e-5, half_len)))
        w = shw * (0.62 - 0.10 * frac)
        y_lo = max(-0.405, sbot - 0.003)
        y_hi = sbot + 0.035
        s_rings.append([
            bm.verts.new(to_b(-w, y_lo, sz)),
            bm.verts.new(to_b(w, y_lo, sz)),
            bm.verts.new(to_b(w * 0.92, y_hi, sz)),
            bm.verts.new(to_b(-w * 0.92, y_hi, sz)),
        ])
    for k in range(split_n - 1):
        for i in range(4):
            j = (i + 1) % 4
            f = bm.faces.new((s_rings[k][i], s_rings[k + 1][i], s_rings[k + 1][j], s_rings[k][j]))
            f.material_index = mi["carbon"]
    for end_ring, rev in ((s_rings[0], True), (s_rings[-1], False)):
        f = bm.faces.new(tuple(reversed(end_ring)) if rev else tuple(end_ring))
        f.material_index = mi["carbon"]

    if "front_canards" in spec.features:
        # Clamped strictly inside 0.85 * front_hw so canards never protrude past nose outline
        for sx in (-1.0, 1.0):
            _add_box_bmesh(
                bm,
                (sx * (front_hw * 0.77), front_bot + 0.14, half_len - 0.22),
                (0.045, 0.010, 0.11),
                mi["carbon"],
                rot_y_deg=-sx * 16.0,
                rot_x_deg=12.0,
            )
    if "nose_splitter_vane" in spec.features:
        for sx in (-0.26, 0.26):
            _add_box_bmesh(bm, (sx, nose_bot + 0.06, half_len - 0.01), (0.014, 0.060, 0.050), mi["carbon"])

    # 2. Flush rocker side skirts strictly within lower sill contour (no protruding ground plates)
    for sx in (-1.0, 1.0):
        sk_rings = []
        for k in range(6):
            sz = -0.84 + 1.68 * (k / 5.0)
            lhw, lbot, _, _ = _sample_stations(spec, sz / max(1e-5, half_len))
            x_in = sx * lhw * 0.50
            x_out = sx * lhw * 0.65
            y_lo = max(-0.405, lbot + 0.004)
            y_hi = lbot + 0.052
            pts = [(x_in, y_lo), (x_out, y_lo), (x_out * 0.98, y_hi), (x_in, y_hi)]
            if sx < 0.0:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            sk_rings.append([bm.verts.new(to_b(px, py, sz)) for px, py in pts])
        for k in range(5):
            for i in range(4):
                j = (i + 1) % 4
                f = bm.faces.new((sk_rings[k][i], sk_rings[k + 1][i], sk_rings[k + 1][j], sk_rings[k][j]))
                f.material_index = mi["carbon"]
        for end_ring, rev in ((sk_rings[0], True), (sk_rings[-1], False)):
            f = bm.faces.new(tuple(reversed(end_ring)) if rev else tuple(end_ring))
            f.material_index = mi["carbon"]
        if "side_blades" in spec.features:
            _add_box_bmesh(bm, (sx * (mid_hw * 0.87), -0.10, -0.34), (0.016, 0.15, 0.28), mi["carbon"], rot_y_deg=sx * 6.0)
        elif "c_side_line" in spec.features:
            _add_box_bmesh(bm, (sx * (mid_hw * 0.86), 0.10, -0.22), (0.014, 0.025, 0.28), mi["accent"], rot_x_deg=-8.0)
            _add_box_bmesh(bm, (sx * (mid_hw * 0.87), -0.02, -0.50), (0.014, 0.14, 0.026), mi["accent"])
            _add_box_bmesh(bm, (sx * (mid_hw * 0.84), -0.14, -0.24), (0.014, 0.025, 0.26), mi["accent"])
        elif "side_scoops" in spec.features or "hex_intakes" in spec.features:
            _add_box_bmesh(bm, (sx * (mid_hw * 0.86), -0.02, -0.54), (0.036, 0.095, 0.18), mi["grille"])

    # 3. Tucked rear diffuser strictly inside tail underside (zero hanging teeth)
    dz0 = -half_len + 0.04
    dz1 = -half_len + 0.28
    diff_z = 0.5 * (dz0 + dz1)
    diff_top = tail_bot + 0.045
    diff_bot = max(-0.405, tail_bot - 0.002)
    diff_cy = 0.5 * (diff_top + diff_bot)
    diff_hy = max(0.012, 0.5 * (diff_top - diff_bot))
    _add_box_bmesh(bm, (0.0, diff_cy, diff_z), (tail_hw * 0.66, diff_hy, 0.5 * (dz1 - dz0)), mi["carbon"])
    fin_count = 6 if "wide_diffuser" in spec.features else 4
    fin_hy = min(0.024, diff_hy + 0.004)
    fin_cy = max(-0.398 + fin_hy, tail_bot + 0.014)
    for i in range(fin_count):
        fx = -tail_hw * 0.50 + (2.0 * tail_hw * 0.50) * (i / max(1, fin_count - 1))
        _add_box_bmesh(bm, (fx, fin_cy, diff_z), (0.011, fin_hy, 0.11), mi["carbon"])

    # 4. Rear wing variants anchored into sampled deck height
    wing_z = -half_len + 0.18
    _, _, wing_deck_y, _ = _sample_stations(spec, wing_z / max(1e-5, half_len))
    wing_y = min(0.76, max(deck_y, wing_deck_y) + 0.23)
    w_span = rear_hw * 0.92
    strut_bot = wing_deck_y - 0.03
    if spec.wing_type == "twin_blade":
        _add_box_bmesh(bm, (0.0, wing_y, wing_z), (w_span, 0.018, 0.13), mi["carbon"], rot_x_deg=-8.0)
        _add_box_bmesh(bm, (0.0, wing_y + 0.045, wing_z - 0.03), (w_span * 0.92, 0.015, 0.08), mi["accent"], rot_x_deg=-14.0)
        for sx in (-0.40, 0.40):
            _add_box_bmesh(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.02), (0.018, 0.5 * (wing_y - strut_bot) + 0.01, 0.065), mi["carbon"])
        for sx in (-w_span, w_span):
            _add_box_bmesh(bm, (sx, wing_y + 0.01, wing_z), (0.014, 0.075, 0.16), mi["carbon"])
    elif spec.wing_type == "swan_neck":
        sy = min(0.79, max(deck_y, wing_deck_y) + 0.27)
        _add_box_bmesh(bm, (0.0, sy, wing_z - 0.02), (w_span * 1.02, 0.022, 0.16), mi["carbon"], rot_x_deg=-10.0)
        for sx in (-w_span * 1.01, w_span * 1.01):
            _add_box_bmesh(bm, (sx, sy - 0.01, wing_z - 0.02), (0.015, 0.085, 0.19), mi["paint"])
        for sx in (-0.35, 0.35):
            _add_box_bmesh(bm, (sx, 0.5 * (strut_bot + sy) + 0.01, wing_z + 0.05), (0.020, 0.5 * (sy - strut_bot) + 0.02, 0.080), mi["carbon"], rot_x_deg=15.0)
    elif spec.wing_type == "pylon":
        py = wing_y + 0.02
        _add_box_bmesh(bm, (0.0, py, wing_z), (w_span * 0.96, 0.020, 0.15), mi["carbon"], rot_x_deg=-9.0)
        for sx in (-0.34, 0.34):
            _add_box_bmesh(bm, (sx, 0.5 * (strut_bot + py), wing_z + 0.02), (0.020, 0.5 * (py - strut_bot) + 0.01, 0.075), mi["carbon"])
        for sx in (-w_span * 0.96, w_span * 0.96):
            _add_box_bmesh(bm, (sx, py - 0.01, wing_z), (0.014, 0.08, 0.17), mi["carbon"])
    elif spec.wing_type == "active_high":
        _add_box_bmesh(bm, (0.0, wing_y, wing_z + 0.02), (w_span * 0.90, 0.020, 0.14), mi["carbon"], rot_x_deg=-12.0)
        for sx in (-0.36, 0.36):
            _add_box_bmesh(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.04), (0.022, 0.5 * (wing_y - strut_bot) + 0.01, 0.06), mi["carbon"])
    else:  # active_low
        ly = wing_deck_y + 0.06
        _add_box_bmesh(bm, (0.0, ly, wing_z + 0.05), (rear_hw * 0.80, 0.018, 0.13), mi["carbon"], rot_x_deg=-8.0)
        for sx in (-0.34, 0.34):
            _add_box_bmesh(bm, (sx, 0.5 * (strut_bot + ly), wing_z + 0.06), (0.020, 0.5 * (ly - strut_bot) + 0.01, 0.045), mi["carbon"])

    # 5. Aerodynamic side mirrors strictly inside |x| <= 1.00
    mirror_z = 0.52
    mirror_y = spec.canopy[2] + 0.04
    mirror_hw, _, _, _ = _sample_stations(spec, mirror_z / max(1e-5, half_len))
    for sx in (-1.0, 1.0):
        mx = sx * min(0.955, mirror_hw * 0.90 + 0.06)
        _add_box_bmesh(bm, (mx - sx * 0.04, mirror_y - 0.015, mirror_z), (0.05, 0.012, 0.02), mi["carbon"], rot_y_deg=-sx * 16.0)
        _add_box_bmesh(bm, (mx, mirror_y, mirror_z - 0.01), (0.055, 0.032, 0.050), mi["paint"], rot_y_deg=-sx * 10.0, taper_z=0.72)

    # 6. Front lower intake grille & surface-conforming LED headlights
    grille_y = 0.5 * (nose_bot + nose_top) - 0.045
    if "horseshoe_grille" in spec.features:
        _add_box_bmesh(bm, (0.0, grille_y + 0.03, half_len + 0.012), (0.21, 0.10, 0.022), mi["grille"])
        _add_box_bmesh(bm, (0.0, grille_y + 0.03, half_len + 0.004), (0.24, 0.12, 0.018), mi["accent"])
    else:
        _add_box_bmesh(bm, (0.0, grille_y - 0.02, half_len + 0.002), (nose_hw * 0.54, 0.048, 0.026), mi["grille"])

    _add_surface_headlights(bm, spec, half_len, mi)

    # 7. Taillights & bezel seated proudly on rear upper fascia
    tl_z = -half_len - 0.006
    tl_y = tail_top - 0.045
    _add_box_bmesh(bm, (0.0, tl_y, tl_z + 0.008), (tail_hw * 0.80, 0.034, 0.022), mi["carbon"])
    if spec.taillight_style in ("bar", "aero_bar", "boomerang_arc"):
        _add_box_bmesh(bm, (0.0, tl_y, tl_z - 0.004), (tail_hw * 0.74, 0.018, 0.018), mi["taillight"])
    elif spec.taillight_style == "quad_round":
        for sx in (-1.0, 1.0):
            for ox in (0.44, 0.65):
                _add_cyl_bmesh(bm, (sx * tail_hw * ox, tl_y, tl_z - 0.004), 0.048, 0.048, 0.026, 18, "Z", mi["taillight"])
    else:
        for sx in (-1.0, 1.0):
            _add_box_bmesh(bm, (sx * tail_hw * 0.56, tl_y, tl_z - 0.004), (0.16, 0.020, 0.018), mi["taillight"], rot_y_deg=sx * 8.0)

    # 8. Exhaust tips projecting out of rear fascia
    ex_z = -half_len - 0.005
    ex_y = tail_bot + 0.09
    if spec.exhaust_type in ("quad_outer", "quad_round"):
        for sx in (-1.0, 1.0):
            for ox in (0.40, 0.54):
                _add_cyl_bmesh(bm, (sx * ox, ex_y, ex_z), 0.042, 0.042, 0.08, 16, "Z", mi["exhaust"])
    elif spec.exhaust_type == "high_center_hex":
        _add_box_bmesh(bm, (0.0, ex_y + 0.08, ex_z), (0.13, 0.055, 0.05), mi["exhaust"])
    elif spec.exhaust_type == "center_mono":
        _add_cyl_bmesh(bm, (0.0, ex_y + 0.03, ex_z), 0.070, 0.070, 0.08, 18, "Z", mi["exhaust"])
    elif spec.exhaust_type == "dual_oval":
        for sx in (-0.34, 0.34):
            _add_cyl_bmesh(bm, (sx, ex_y + 0.02, ex_z), 0.050, 0.050, 0.08, 16, "Z", mi["exhaust"])
    elif spec.exhaust_type == "top_exit":
        for sx in (-0.16, 0.16):
            ty = _body_top_y(spec, sx, -1.02, half_len)
            _add_cyl_bmesh(bm, (sx, ty + 0.004, -1.02), 0.044, 0.044, 0.024, 16, "Y", mi["exhaust"])

    # 9. Surface-conforming superstructure features, badge, and flush vents/louvers
    if "flying_buttress" in spec.features:
        z_start = u_rear * half_len
        z_end = -half_len + 0.55
        roof_hw_rear, _, _, _ = _sample_stations(spec, u_rear)
        deck_hw_rear, _, _, _ = _sample_stations(spec, z_end / max(1e-5, half_len))
        x_start = roof_hw_rear * roof_w_frac * 0.90
        x_end = deck_hw_rear * 0.60
        for sx in (-1.0, 1.0):
            fb_path = [
                (sx * (x_start + (x_end - x_start) * (k / 7.0)), z_start + (z_end - z_start) * (k / 7.0))
                for k in range(8)
            ]
            _add_conforming_strip(bm, spec, half_len, fb_path, [0.025] * 8, -0.005, 0.035, mi["paint"])

    if "twin_roof_scoops" in spec.features:
        for sx in (-0.13, 0.13):
            sc_path = [(sx, -0.22 + 0.30 * (k / 6.0)) for k in range(7)]
            _add_conforming_strip(bm, spec, half_len, sc_path, [0.038] * 7, -0.003, 0.012, mi["carbon"])

    if "targa_rollbar" in spec.features:
        tg_hw, _, _, _ = _sample_stations(spec, -0.35 / max(1e-5, half_len))
        rw = tg_hw * roof_w_frac * 0.88
        tg_path = [(-rw + (2.0 * rw) * (k / 11.0), -0.35) for k in range(12)]
        _add_conforming_strip(bm, spec, half_len, tg_path, [0.055] * 12, 0.002, 0.012, mi["accent"])

    if "ev_fin" in spec.features:
        fin_path = [(0.0, -0.52 + 0.15 * (k / 4.0)) for k in range(5)]
        _add_conforming_strip(bm, spec, half_len, fin_path, [0.010] * 5, -0.003, 0.022, mi["carbon"])

    badge_z = half_len - 0.24
    badge_y = _body_top_y(spec, 0.0, badge_z, half_len)
    _add_cyl_bmesh(bm, (0.0, badge_y + 0.002, badge_z), 0.035, 0.035, 0.010, 16, "Y", mi["badge"])

    hood_z0 = half_len - 0.82
    hood_z1 = half_len - 0.56
    for i in range(4):
        vx = -0.18 + 0.12 * i
        v_path = [(vx, hood_z0 + (hood_z1 - hood_z0) * (k / 4.0)) for k in range(5)]
        _add_conforming_strip(bm, spec, half_len, v_path, [0.014] * 5, -0.003, 0.007, mi["grille"])

    if "four_door" not in spec.features:
        for i in range(5):
            lz = -0.68 - 0.13 * i
            lw = max(0.22, rear_hw * (0.34 - 0.02 * i))
            l_path = [(-lw + 2.0 * lw * (k / 6.0), lz) for k in range(7)]
            _add_conforming_strip(bm, spec, half_len, l_path, [0.022] * 7, -0.003, 0.007, mi["grille"])


def build_car_body(spec: CarSpec, out_dir: Path) -> Path:
    clear_scene()
    mats_map = _create_car_materials(spec)
    ordered_keys = list(mats_map.keys())
    mats = [mats_map[k] for k in ordered_keys]
    mi = {k: i for i, k in enumerate(ordered_keys)}

    bm_body = _loft_main_body(spec, mi)
    body_obj = _new_mesh_obj(f"{spec.id}_Body", bm_body, mats)
    _cut_wheel_arches(body_obj, mats_map["liner"])

    bm_details = bmesh.new()
    _add_aero_and_details(bm_details, spec, mi)
    det_obj = _new_mesh_obj(f"{spec.id}_Details", bm_details, mats)

    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    det_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.object.join()

    edge_split = body_obj.modifiers.new(name="CrispEdges", type="EDGE_SPLIT")
    edge_split.split_angle = math.radians(36.0)
    edge_split.use_edge_angle = True
    bpy.ops.object.modifier_apply(modifier=edge_split.name)

    tri_count = sum(max(1, len(p.vertices) - 2) for p in body_obj.data.polygons)
    if tri_count > MAX_BODY_TRIS:
        raise RuntimeError(f"{spec.id}: body tris {tri_count} exceeds {MAX_BODY_TRIS} (reduce loft density cleanly)")
    if tri_count < MIN_BODY_TRIS:
        raise RuntimeError(f"{spec.id}: body tris {tri_count} below minimum {MIN_BODY_TRIS}")

    body_obj.name = spec.id
    out_path = out_dir / f"{spec.id}.glb"
    bpy.ops.object.select_all(action="DESELECT")
    body_obj.select_set(True)
    bpy.context.view_layer.objects.active = body_obj
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_attributes=False,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        use_selection=True,
    )
    return out_path


def _add_tire_lathe(bm: bmesh.types.BMesh, mat_idx: int) -> None:
    profile = (
        (-0.130, 0.275),
        (-0.130, 0.332),
        (-0.112, 0.350),
        (-0.055, 0.350),
        (-0.042, 0.340),
        (-0.028, 0.350),
        ( 0.028, 0.350),
        ( 0.042, 0.340),
        ( 0.055, 0.350),
        ( 0.112, 0.350),
        ( 0.130, 0.332),
        ( 0.130, 0.275),
        ( 0.118, 0.245),
        (-0.118, 0.245),
    )
    n_seg = 48
    n_prof = len(profile)
    rings: list[list[bmesh.types.BMVert]] = []
    for si in range(n_seg):
        ang = 2.0 * math.pi * si / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new(to_b(px, pr * ca, pr * sa)) for px, pr in profile])
    for si in range(n_seg):
        sj = (si + 1) % n_seg
        for pi in range(n_prof):
            pj = (pi + 1) % n_prof
            f = bm.faces.new((rings[si][pi], rings[sj][pi], rings[sj][pj], rings[si][pj]))
            f.material_index = mat_idx
            f.smooth = True


def _add_rim_and_spokes(bm: bmesh.types.BMesh, style: str, rim_idx: int, cap_idx: int) -> None:
    barrel_profile = (
        (-0.118, 0.245),
        (-0.118, 0.256),
        ( 0.118, 0.256),
        ( 0.118, 0.245),
        ( 0.105, 0.232),
        (-0.105, 0.232),
    )
    n_seg = 36
    rings = []
    for si in range(n_seg):
        ang = 2.0 * math.pi * si / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        rings.append([bm.verts.new(to_b(px, pr * ca, pr * sa)) for px, pr in barrel_profile])
    for si in range(n_seg):
        sj = (si + 1) % n_seg
        for pi in range(len(barrel_profile)):
            pj = (pi + 1) % len(barrel_profile)
            f = bm.faces.new((rings[si][pi], rings[sj][pi], rings[sj][pj], rings[si][pj]))
            f.material_index = rim_idx
            f.smooth = True

    _add_cyl_bmesh(bm, (0.0, 0.0, 0.0), 0.064, 0.064, 0.20, 18, "X", rim_idx)
    for sx in (-1.0, 1.0):
        _add_cyl_bmesh(bm, (sx * 0.105, 0.0, 0.0), 0.036, 0.030, 0.022, 6, "X", cap_idx)

    spoke_x_offsets = (-0.080, 0.080)
    if style in ("y5", "y5_black", "y5_centerlock"):
        n_arms, split_ang = 5, 0.26
    elif style in ("turbine", "turbine_carbon"):
        n_arms, split_ang = 8, 0.0
    elif style == "mesh10":
        n_arms, split_ang = 10, 0.17
    elif style == "ten":
        n_arms, split_ang = 10, 0.0
    elif style == "twin5":
        n_arms, split_ang = 5, 0.18
    else:
        n_arms, split_ang = 5, 0.0

    for x_off in spoke_x_offsets:
        for i in range(n_arms):
            base_ang = 2.0 * math.pi * i / n_arms
            if split_ang > 0.0:
                _add_radial_spoke(bm, x_off, 0.015, base_ang, 0.055, 0.125, 0.018, 0.016, rim_idx)
                for delta in (-split_ang * 0.5, split_ang * 0.5):
                    _add_radial_spoke(
                        bm, x_off, 0.014, base_ang + delta * 0.45, 0.112, 0.238, 0.012, 0.010, rim_idx, tangential_skew=math.copysign(0.016, delta)
                    )
            else:
                skew = 0.036 if "turbine" in style else 0.0
                w_out = 0.026 if style == "blade" else 0.013
                _add_radial_spoke(bm, x_off, 0.015, base_ang, 0.055, 0.238, 0.018, w_out, rim_idx, tangential_skew=skew)


def build_car_wheel(spec: CarSpec, out_dir: Path) -> Path:
    clear_scene()
    is_dark_rim = spec.wheel_style in ("y5_black", "turbine_carbon", "blade")
    rim_col = (0.12, 0.13, 0.15) if is_dark_rim else (0.76, 0.78, 0.82)
    mats = [
        make_mat("Tire Rubber", (0.04, 0.04, 0.045), metallic=0.0, roughness=0.78),
        make_mat("Rim Alloy", rim_col, metallic=0.88, roughness=0.22),
        make_mat("Brake Rotor", (0.52, 0.54, 0.57), metallic=0.86, roughness=0.32),
        make_mat("Brake Caliper", spec.caliper_color, metallic=0.42, roughness=0.25),
        make_mat("Centerlock Cap", spec.caliper_color, metallic=0.82, roughness=0.20),
    ]
    bm = bmesh.new()
    _add_tire_lathe(bm, 0)
    _add_rim_and_spokes(bm, spec.wheel_style, 1, 4)
    _add_cyl_bmesh(bm, (0.0, 0.0, 0.0), 0.215, 0.215, 0.030, 32, "X", 2)
    _add_box_bmesh(bm, (0.0, 0.08, -0.155), (0.044, 0.09, 0.062), 3, rot_x_deg=26.0)

    wheel_obj = _new_mesh_obj(f"{spec.id}_wheel", bm, mats)
    bpy.context.view_layer.objects.active = wheel_obj
    edge_split = wheel_obj.modifiers.new(name="CrispEdges", type="EDGE_SPLIT")
    edge_split.split_angle = math.radians(38.0)
    edge_split.use_edge_angle = True
    bpy.ops.object.modifier_apply(modifier=edge_split.name)

    out_path = out_dir / f"{spec.id}-wheel.glb"
    bpy.ops.object.select_all(action="DESELECT")
    wheel_obj.select_set(True)
    bpy.context.view_layer.objects.active = wheel_obj
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_attributes=False,
        export_animations=False,
        export_cameras=False,
        export_lights=False,
        use_selection=True,
    )
    return out_path


def _setup_preview_camera(scene: bpy.types.Scene, name: str, pos_b: tuple[float, float, float]) -> bpy.types.Object:
    cam_data = bpy.data.cameras.new(name)
    cam_data.lens = 42.0
    cam = bpy.data.objects.new(name, cam_data)
    scene.collection.objects.link(cam)
    cam.location = Vector(pos_b)
    direction = Vector((0.0, 0.0, 0.08)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return cam


def render_car_previews(spec: CarSpec, cars_dir: Path, preview_dir: Path) -> tuple[Path, Path]:
    clear_scene()
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(cars_dir / f"{spec.id}.glb"))
    for idx, (hx, hy, hz) in enumerate(WHEEL_HUBS_GLTF):
        bpy.ops.import_scene.gltf(filepath=str(cars_dir / f"{spec.id}-wheel.glb"))
        imported = bpy.context.selected_objects
        for obj in imported:
            obj.name = f"PreviewWheel_{idx}_{obj.name}"
            obj.location = to_b(hx, hy, hz)

    for mat in bpy.data.materials:
        if mat.node_tree:
            bsdf = mat.node_tree.nodes.get("Principled BSDF")
            if bsdf is not None and "Base Color" in bsdf.inputs:
                mat.diffuse_color = bsdf.inputs["Base Color"].default_value

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.4, depth=0.04, location=(0.0, 0.0, -0.502))
    plinth = bpy.context.active_object
    plinth.data.materials.append(make_mat("Showroom Plinth", (0.14, 0.15, 0.18), metallic=0.1, roughness=0.72))

    scene.world = bpy.data.worlds.new("StudioWorld")
    if scene.world.node_tree:
        bg = scene.world.node_tree.nodes.get("Background")
        if bg is not None:
            bg.inputs[0].default_value = (0.18, 0.21, 0.26, 1.0)
            bg.inputs[1].default_value = 1.2
    for lname, loc, energy in (
        ("KeyLight", (4.5, -5.0, 4.5), 420.0),
        ("FillLight", (-4.8, 4.2, 3.4), 260.0),
    ):
        ld = bpy.data.lights.new(lname, type="AREA")
        ld.energy = energy
        ld.size = 3.5
        lo = bpy.data.objects.new(lname, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector((0.0, 0.0, 0.1)) - lo.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"

    if "BLENDER_WORKBENCH" in {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}:
        scene.render.engine = "BLENDER_WORKBENCH"
        scene.display.shading.light = "STUDIO"
        scene.display.shading.color_type = "MATERIAL"
        scene.display.shading.show_cavity = True
    else:
        scene.render.engine = "CYCLES"
        scene.cycles.device = "CPU"
        scene.cycles.samples = 16

    cam_front = _setup_preview_camera(scene, "CamFront", (3.8, -4.3, 1.45))
    cam_rear = _setup_preview_camera(scene, "CamRear", (-3.8, 4.3, 1.55))

    out_front = preview_dir / f"{spec.id}_front.png"
    out_rear = preview_dir / f"{spec.id}_rear.png"
    scene.camera = cam_front
    scene.render.filepath = str(out_front)
    bpy.ops.render.render(write_still=True)

    scene.camera = cam_rear
    scene.render.filepath = str(out_rear)
    bpy.ops.render.render(write_still=True)
    return out_front, out_rear


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True, help="Output directory for generated GLBs")
    parser.add_argument("--only", default=None, help="Generate only a single car spec id")
    parser.add_argument("--preview", default=None, help="Optional directory to render 3/4 front/rear PNG previews")
    return parser.parse_args(argv)


def main() -> int:
    args = parse_args()
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    preview_dir = Path(args.preview) if args.preview else None
    if preview_dir is not None:
        preview_dir.mkdir(parents=True, exist_ok=True)

    specs = [s for s in CAR_SPECS if args.only is None or s.id == args.only]
    if not specs:
        raise ValueError(f"No CarSpec matched --only={args.only!r}")

    for spec in specs:
        body_glb = build_car_body(spec, out_dir)
        wheel_glb = build_car_wheel(spec, out_dir)
        print(f"[blender_cars] exported {body_glb.name} ({body_glb.stat().st_size} B) & {wheel_glb.name} ({wheel_glb.stat().st_size} B)")
        if preview_dir is not None:
            pf, pr = render_car_previews(spec, out_dir, preview_dir)
            print(f"[blender_cars] previewed {pf.name} & {pr.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
