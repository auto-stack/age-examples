"""Blender 5.3.1 High-Precision 2K PBR Automotive Generator (Body + Sculpted Forged Wheel)."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.rally.car_specs import CAR_SPECS, CAR_SPEC_BY_ID, CarSpec  # noqa: E402

CONCEPT_DIR = REPO_ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d" / "concept_art"
WHEEL_HUBS_GLTF = (
    (0.88, -0.13, 1.32),
    (-0.88, -0.13, 1.32),
    (0.88, -0.13, -1.32),
    (-0.88, -0.13, -1.32),
)
MIN_BODY_TRIS = 8000
MAX_BODY_TRIS = 60000
MIN_WHEEL_TRIS = 1500
MAX_WHEEL_TRIS = 16000


def to_b(x: float, y: float, z: float) -> Vector:
    """Convert glTF (+X left, +Y up, +Z forward) to Blender (+X, -Z, +Y) for export_yup=True."""
    return Vector((x, -z, y))


def from_b(v: Vector) -> tuple[float, float, float]:
    """Convert Blender local vertex back to glTF (+X, +Y up, +Z forward)."""
    return (v.x, v.z, -v.y)


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _load_image_cached(path: Path, colorspace: str) -> bpy.types.Image:
    name = path.name
    img = bpy.data.images.get(name)
    if img is None:
        img = bpy.data.images.load(str(path), check_existing=True)
    img.colorspace_settings.name = colorspace
    try:
        img.pack()
    except Exception:
        pass
    return img


def _resolve_tex_path(raw: str) -> Path:
    """Resolve repo-relative or legacy texture paths against REPO_ROOT."""
    p = Path(raw)
    resolved = p if p.is_absolute() else (REPO_ROOT / p)
    if not resolved.is_file():
        raise FileNotFoundError(
            f"Missing PBR texture {resolved}. Run `python -m tools.rally.extract_blueprints` first."
        )
    return resolved


def make_pbr_atlas_material(name: str, tex_paths: dict[str, str], *, is_wheel: bool = False) -> bpy.types.Material:
    """Build Principled BSDF wired cleanly to 2K Albedo, Normal, ORM, and optional Emissive maps."""
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Keep glTF scalar defaults clean so no extra scalar distortion applies
    bsdf.inputs["Metallic"].default_value = 1.0
    bsdf.inputs["Roughness"].default_value = 1.0

    alb_node = nt.nodes.new("ShaderNodeTexImage")
    alb_node.image = _load_image_cached(_resolve_tex_path(tex_paths["albedo"]), "sRGB")
    nt.links.new(alb_node.outputs["Color"], bsdf.inputs["Base Color"])

    orm_node = nt.nodes.new("ShaderNodeTexImage")
    orm_node.image = _load_image_cached(_resolve_tex_path(tex_paths["orm"]), "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(orm_node.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    # Hook ORM Red -> glTF Material Output Occlusion if shader group exists
    gltf_out = nt.nodes.new("ShaderNodeGroup")
    gltf_tree = bpy.data.node_groups.get("glTF Material Output")
    if gltf_tree is None:
        gltf_tree = bpy.data.node_groups.new("glTF Material Output", "ShaderNodeTree")
        gltf_tree.interface.new_socket(name="Occlusion", in_out="INPUT", socket_type="NodeSocketFloat")
    gltf_out.node_tree = gltf_tree
    nt.links.new(sep.outputs["Red"], gltf_out.inputs["Occlusion"])

    nrm_tex = nt.nodes.new("ShaderNodeTexImage")
    nrm_tex.image = _load_image_cached(_resolve_tex_path(tex_paths["normal"]), "Non-Color")
    nrm_map = nt.nodes.new("ShaderNodeNormalMap")
    nrm_map.inputs["Strength"].default_value = 0.85 if is_wheel else 0.72
    nt.links.new(nrm_tex.outputs["Color"], nrm_map.inputs["Color"])
    nt.links.new(nrm_map.outputs["Normal"], bsdf.inputs["Normal"])

    if "emissive" in tex_paths:
        em_tex = nt.nodes.new("ShaderNodeTexImage")
        em_tex.image = _load_image_cached(_resolve_tex_path(tex_paths["emissive"]), "sRGB")
        if "Emission Color" in bsdf.inputs:
            nt.links.new(em_tex.outputs["Color"], bsdf.inputs["Emission Color"])
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = 1.0

    return mat


def _px_to_uv(x_px: float, y_px: float, size: float = 2048.0) -> tuple[float, float]:
    return (x_px / size, 1.0 - (y_px / size))


def _clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


# Zone 4 fixed swatch centers in 2048x2048 UV space (with small safe interior radius)
SWATCH_BOXES = {
    "carbon": (1044.0, 1044.0, 1516.0, 1516.0),
    "glass": (1560.0, 1044.0, 2024.0, 1380.0),
    "interior": (1560.0, 1420.0, 2024.0, 1516.0),
    "exhaust": (1044.0, 1556.0, 1516.0, 1772.0),
    "liner": (1044.0, 1812.0, 1516.0, 2028.0),
    "paint_swatch": (1560.0, 1556.0, 2024.0, 1772.0),
    "accent": (1560.0, 1812.0, 1772.0, 2028.0),
    "headlight": (1808.0, 1812.0, 1904.0, 2028.0),
    "taillight": (1936.0, 1812.0, 2032.0, 2028.0),
}


def _sample_blueprint_station(stations: list[dict], u: float) -> tuple[float, float, float, float]:
    if u <= stations[0]["u"]:
        s = stations[0]
        return s["half_width"], s["bottom_y"], s["top_y"], s["squareness"]
    if u >= stations[-1]["u"]:
        s = stations[-1]
        return s["half_width"], s["bottom_y"], s["top_y"], s["squareness"]
    for i in range(len(stations) - 1):
        s0, s1 = stations[i], stations[i + 1]
        if s0["u"] <= u <= s1["u"]:
            t = (u - s0["u"]) / max(1e-6, s1["u"] - s0["u"])
            # Catmull-Rom over 4 neighbors
            p0 = stations[max(0, i - 1)]
            p3 = stations[min(len(stations) - 1, i + 2)]
            t2, t3 = t * t, t * t * t
            def cr(key: str) -> float:
                return 0.5 * (
                    2.0 * s0[key]
                    + (-p0[key] + s1[key]) * t
                    + (2.0 * p0[key] - 5.0 * s0[key] + 4.0 * s1[key] - p3[key]) * t2
                    + (-p0[key] + 3.0 * s0[key] - 3.0 * s1[key] + p3[key]) * t3
                )
            return (
                max(0.32, cr("half_width")),
                max(-0.405, min(-0.24, cr("bottom_y"))),
                min(0.815, max(0.0, cr("top_y"))),
                max(1.8, min(4.2, cr("squareness"))),
            )
    s = stations[-1]
    return s["half_width"], s["bottom_y"], s["top_y"], s["squareness"]


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _signed_pow(v: float, p: float) -> float:
    return math.copysign(abs(v) ** p, v)


def _section_params(spec: CarSpec, stations: list[dict], u: float, half_len: float):
    z_g = u * half_len
    hw, bot_y, top_y, sq = _sample_blueprint_station(stations, u)
    has_haunch = "four_door" not in spec.features
    front_fender = math.exp(-((z_g - 1.32) / 0.42) ** 2)
    rear_fender = math.exp(-((z_g + 1.32) / 0.46) ** 2)
    fender_swell = (
        (0.048 * front_fender + 0.058 * rear_fender)
        if has_haunch
        else (0.022 * (front_fender + rear_fender))
    )
    mid_coke = 1.0 - (0.045 * math.exp(-(u / 0.25) ** 2) if "shrink_wrap_sides" in spec.features else 0.0)
    eff_hw = min(spec.max_half_width - 0.008, hw * mid_coke + fender_swell * 0.55)
    u_rear, u_front, belt_y, roof_w_frac = spec.canopy
    canopy_mask = _smoothstep(u_rear - 0.14, u_rear + 0.12, u) * (
        1.0 - _smoothstep(u_front - 0.12, u_front + 0.14, u)
    )
    return eff_hw, bot_y, top_y, sq, belt_y, roof_w_frac, canopy_mask, front_fender, rear_fender


def _upper_surface_xy(spec: CarSpec, ex: float, ey: float, params) -> tuple[float, float]:
    eff_hw, _, top_y, _, belt_y, roof_w_frac, canopy_mask, front_fender, rear_fender = params
    y_raw = belt_y + (top_y - belt_y) * max(0.0, ey)
    if y_raw <= belt_y:
        return ex * eff_hw, y_raw
    h_frac = max(0.0, min(1.0, (y_raw - belt_y) / max(0.04, top_y - belt_y)))
    target_w = roof_w_frac + (1.0 - roof_w_frac) * (1.0 - h_frac ** 0.78)
    w_scale = 1.0 * (1.0 - canopy_mask) + target_w * canopy_mask
    shoulder = math.exp(-((abs(ex) - 0.72) / 0.24) ** 2)
    hood_channel = (1.0 - canopy_mask) * (front_fender * 0.042 + rear_fender * 0.048)
    center_dip = (
        (0.024 if "angular_hood" in spec.features else 0.016)
        * (1.0 - canopy_mask)
        * max(0.0, 1.0 - (abs(ex) / 0.55) ** 2)
    )
    y_g = min(0.815, y_raw + hood_channel * shoulder - center_dip)
    return ex * eff_hw * w_scale, y_g


def _body_top_y(spec: CarSpec, stations: list[dict], x: float, z_g: float, half_len: float) -> float:
    u = max(-1.0, min(1.0, z_g / max(1e-5, half_len)))
    params = _section_params(spec, stations, u, half_len)
    eff_hw, _, top_y, sq, belt_y, roof_w_frac, canopy_mask, _, _ = params
    w_scale = 1.0
    ex = 0.0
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


def _merge_tagged_bmesh(dst: bmesh.types.BMesh, src: bmesh.types.BMesh, zone_layer, zone_tag: int) -> None:
    dst_layer = dst.faces.layers.int.get("uv_zone") or dst.faces.layers.int.new("uv_zone")
    vmap = {v: dst.verts.new(v.co) for v in src.verts}
    for f in src.faces:
        nf = dst.faces.new([vmap[v] for v in f.verts])
        nf.material_index = 0
        nf.smooth = f.smooth
        nf[dst_layer] = zone_tag


def _add_beveled_box(
    bm: bmesh.types.BMesh,
    center_gltf: tuple[float, float, float],
    half_ext_gltf: tuple[float, float, float],
    zone_tag: int,
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
    rot_z_deg: float = 0.0,
    taper_z: float = 1.0,
    bevel_frac: float = 0.22,
) -> None:
    hx, hy, hz = half_ext_gltf
    sub = bmesh.new()
    bmesh.ops.create_cube(sub, size=2.0)
    b_amt = min(hx, hy, hz) * bevel_frac
    for v in sub.verts:
        vx, vy, vz = v.co.x * hx, v.co.y * hy, v.co.z * hz
        if v.co.z > 0.0:
            vx *= taper_z
        v.co = to_b(vx, vy, vz)
    if b_amt > 1e-4:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=b_amt, segments=2, affect="EDGES")
    rot = (
        Matrix.Rotation(math.radians(rot_y_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(-rot_z_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    )
    trans = Matrix.Translation(to_b(*center_gltf))
    bmesh.ops.transform(sub, matrix=trans @ rot, verts=sub.verts)
    for f in sub.faces:
        f.smooth = True
    _merge_tagged_bmesh(bm, sub, None, zone_tag)
    sub.free()


def _add_cyl(
    bm: bmesh.types.BMesh,
    center_gltf: tuple[float, float, float],
    r1: float,
    r2: float,
    depth: float,
    segments: int,
    axis: str,
    zone_tag: int,
) -> None:
    sub = bmesh.new()
    bmesh.ops.create_cone(
        sub, cap_ends=True, cap_tris=True, segments=segments, radius1=r1, radius2=r2, depth=depth
    )
    if axis == "X":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Z":
        rot = Matrix.Rotation(math.pi * 0.5, 4, "X")
    else:
        rot = Matrix.Identity(4)
    bmesh.ops.transform(sub, matrix=Matrix.Translation(to_b(*center_gltf)) @ rot, verts=sub.verts)
    for f in sub.faces:
        f.smooth = True
    _merge_tagged_bmesh(bm, sub, None, zone_tag)
    sub.free()


def _add_airfoil_wing(
    bm: bmesh.types.BMesh,
    center_gltf: tuple[float, float, float],
    half_span: float,
    chord: float,
    thickness: float,
    aoa_deg: float,
    dihedral_y: float,
    sweep_z: float,
    zone_tag: int,
) -> None:
    """Build smooth cambered 10-point NACA-like airfoil wing with center & tip stations."""
    # Airfoil profile in local (z_chord, y_thick): nose=+0.5 chord, tail=-0.5 chord
    prof = (
        ( 0.50,  0.00),
        ( 0.36,  0.46),
        ( 0.12,  0.56),
        (-0.18,  0.44),
        (-0.50,  0.14),
        (-0.50, -0.06),
        (-0.18, -0.26),
        ( 0.12, -0.34),
        ( 0.36, -0.28),
    )
    cx, cy, cz = center_gltf
    aoa = math.radians(aoa_deg)
    ca, sa = math.cos(aoa), math.sin(aoa)
    sub = bmesh.new()
    x_stations = (-1.0, -0.55, 0.0, 0.55, 1.0)
    rings = []
    for xs in x_stations:
        ax = abs(xs)
        px = cx + xs * half_span
        py = cy + dihedral_y * (ax ** 1.4)
        pz = cz + sweep_z * (ax ** 1.4)
        ch = chord * (1.0 - 0.14 * ax)
        th = thickness * (1.0 - 0.12 * ax)
        ring = []
        for uz, uy in prof:
            lz = uz * ch
            ly = uy * th
            rz = lz * ca - ly * sa
            ry = lz * sa + ly * ca
            ring.append(sub.verts.new(to_b(px, py + ry, pz + rz)))
        rings.append(ring)
    n_p = len(prof)
    for si in range(len(x_stations) - 1):
        for pi in range(n_p):
            pj = (pi + 1) % n_p
            f = sub.faces.new((rings[si][pi], rings[si + 1][pi], rings[si + 1][pj], rings[si][pj]))
            f.smooth = True
    sub.faces.new(tuple(reversed(rings[0]))).smooth = True
    sub.faces.new(tuple(rings[-1])).smooth = True
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_tagged_bmesh(bm, sub, None, zone_tag)
    sub.free()


def _add_conforming_strip(
    bm: bmesh.types.BMesh,
    spec: CarSpec,
    stations: list[dict],
    half_len: float,
    path_xz: list[tuple[float, float]],
    half_widths: list[float],
    y_bot_off: float,
    y_top_off: float,
    zone_tag: int,
) -> None:
    n = len(path_xz)
    if n < 2:
        return
    sub = bmesh.new()
    rings = []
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
        yl = _body_top_y(spec, stations, lx, lz, half_len)
        yc = _body_top_y(spec, stations, cx, cz, half_len)
        yr = _body_top_y(spec, stations, rx, rz, half_len)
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
            f.smooth = True
    sub.faces.new(tuple(reversed(rings[0]))).smooth = True
    sub.faces.new(tuple(rings[-1])).smooth = True
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_tagged_bmesh(bm, sub, None, zone_tag)
    sub.free()


def _loft_hd_body(spec: CarSpec, profile: dict) -> bpy.types.Object:
    stations = profile["stations"]
    half_len = (spec.length - 0.12) * 0.5
    n_u = 46
    ring_angles = [2.0 * math.pi * i / 36.0 for i in range(36)]
    n_ring = len(ring_angles)

    bm = bmesh.new()
    zone_layer = bm.faces.layers.int.new("uv_zone")
    rings = []

    for si in range(n_u):
        u = -1.0 + 2.0 * (si / (n_u - 1))
        z_g = u * half_len
        params = _section_params(spec, stations, u, half_len)
        eff_hw, bot_y, top_y, sq, belt_y, _, _, _, _ = params
        end_scale = 0.94 if (si == 0 or si == n_u - 1) else 1.0
        ring = []
        for ang in ring_angles:
            ey_raw = math.cos(ang)
            if ey_raw >= 0.0:
                ex = _signed_pow(math.sin(ang), 2.0 / sq)
                ey = _signed_pow(ey_raw, 2.0 / sq)
                x_g, y_g = _upper_surface_xy(spec, ex, ey, params)
            else:
                # Flat-bottom supercar rocker profile (high squareness below beltline so lower doors & skirts sit flush)
                ex_b = _signed_pow(math.sin(ang), 2.0 / 4.8)
                ey_b = _signed_pow(ey_raw, 2.0 / 4.8)
                y_g = belt_y + (belt_y - bot_y) * ey_b
                w_scale = 0.93 + 0.07 * (1.0 - abs(ey_b) ** 2.6)
                x_g = ex_b * eff_hw * w_scale
            ring.append(bm.verts.new(to_b(x_g * end_scale, y_g, z_g)))
        rings.append(ring)

    # Zone tags: 1 = photo-projected shell (top/side/front/rear chosen per normal during UV pass!)
    # Underbody flat bottom faces get zone 5 (matte liner)
    for si in range(n_u - 1):
        r0, r1 = rings[si], rings[si + 1]
        for ri in range(n_ring):
            rj = (ri + 1) % n_ring
            a_mid = 0.5 * (ring_angles[ri] + (ring_angles[rj] if rj > ri else 2.0 * math.pi))
            sym_a = a_mid if a_mid <= math.pi else (2.0 * math.pi - a_mid)
            f = bm.faces.new((r0[ri], r1[ri], r1[rj], r0[rj]))
            f.smooth = True
            f[zone_layer] = 5 if sym_a >= 2.48 else 1

    # Tapered front & rear caps (tag 1 so Front/Rear fascia textures project cleanly onto bumper planes!)
    s_rear = _sample_blueprint_station(stations, -1.0)
    s_front = _sample_blueprint_station(stations, 1.0)
    rc0 = to_b(0.0, 0.46 * s_rear[1] + 0.54 * s_rear[2], -half_len - 0.004)
    fc0 = to_b(0.0, 0.56 * s_front[1] + 0.44 * s_front[2], half_len + 0.006)
    rear_bevel = [bm.verts.new(v.co.lerp(rc0, 0.52) + Vector((0.0, 0.008, 0.0))) for v in rings[0]]
    front_bevel = [bm.verts.new(v.co.lerp(fc0, 0.52) + Vector((0.0, -0.014, 0.0))) for v in rings[-1]]
    rear_center = bm.verts.new(rc0 + Vector((0.0, 0.012, 0.0)))
    front_center = bm.verts.new(fc0 + Vector((0.0, -0.020, 0.0)))
    for ri in range(n_ring):
        rj = (ri + 1) % n_ring
        for quad in (
            (rear_bevel[ri], rings[0][ri], rings[0][rj], rear_bevel[rj]),
            (rings[-1][ri], front_bevel[ri], front_bevel[rj], rings[-1][rj]),
        ):
            fq = bm.faces.new(quad)
            fq.smooth = True
            fq[zone_layer] = 1
        fr = bm.faces.new((rear_center, rear_bevel[rj], rear_bevel[ri]))
        fr.smooth = True
        fr[zone_layer] = 1
        ff = bm.faces.new((front_center, front_bevel[ri], front_bevel[rj]))
        ff.smooth = True
        ff[zone_layer] = 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{spec.id}_Shell")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"{spec.id}_Shell", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    # Catmull-Clark SubD smoothing (`levels=1`) gives true silky curved coachwork (~12k smooth tris)
    subsurf = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=subsurf.name)

    # Boolean clean wheel wells (keep tag 5 on cut interior liner faces!)
    for idx, (hx, hy, hz) in enumerate(WHEEL_HUBS_GLTF):
        cbm = bmesh.new()
        c_zone = cbm.faces.layers.int.new("uv_zone")
        bmesh.ops.create_cone(
            cbm, cap_ends=True, cap_tris=True, segments=40, radius1=0.388, radius2=0.388, depth=0.50
        )
        for f in cbm.faces:
            f.smooth = True
            f[c_zone] = 5  # liner zone
        x_center = math.copysign(0.88, hx)
        mat_x = Matrix.Translation(to_b(x_center, hy, hz)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y")
        bmesh.ops.transform(cbm, matrix=mat_x, verts=cbm.verts)
        cmesh = bpy.data.meshes.new(f"Cut_{idx}")
        cbm.to_mesh(cmesh)
        cbm.free()
        cutter = bpy.data.objects.new(f"Cut_{idx}", cmesh)
        bpy.context.collection.objects.link(cutter)

        mod = obj.modifiers.new(name=f"Arch_{idx}", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.object = cutter
        if hasattr(mod, "solver"):
            mod.solver = "EXACT"
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(cutter, do_unlink=True)
        bpy.data.meshes.remove(cmesh)

    return obj


def _build_hd_details(spec: CarSpec, profile: dict) -> bmesh.types.BMesh:
    """Zone codes: 2=carbon, 3=glass, 4=interior, 5=liner, 6=exhaust, 7=paint_swatch, 8=accent, 9=headlight, 10=taillight."""
    bm = bmesh.new()
    bm.faces.layers.int.new("uv_zone")
    stations = profile["stations"]
    half_len = (spec.length - 0.12) * 0.5
    front_hw, front_bot, _, _ = _sample_blueprint_station(stations, 0.90)
    nose_hw, nose_bot, nose_top, _ = _sample_blueprint_station(stations, 0.98)
    mid_hw, _, _, _ = _sample_blueprint_station(stations, 0.0)
    rear_hw, _, deck_y, _ = _sample_blueprint_station(stations, -0.88)
    tail_hw, tail_bot, tail_top, _ = _sample_blueprint_station(stations, -0.97)
    u_rear, _, belt_y, roof_w_frac = spec.canopy

    # 1. Sculpted beveled carbon front splitter + endplates + canards/vanes
    split_z0 = max(1.55, half_len - 0.50)
    split_z1 = half_len + (0.042 if "large_splitter" in spec.features else 0.026)
    sub = bmesh.new()
    s_rings = []
    for k in range(11):
        frac = k / 10.0
        sz = split_z0 + (split_z1 - split_z0) * frac
        shw, sbot, _, _ = _sample_blueprint_station(stations, min(1.0, sz / max(1e-5, half_len)))
        w = shw * (0.64 - 0.10 * frac)
        y_lo = max(-0.395, sbot + 0.015)
        y_hi = sbot + 0.062
        s_rings.append([
            sub.verts.new(to_b(-w, y_lo, sz)),
            sub.verts.new(to_b(w, y_lo, sz)),
            sub.verts.new(to_b(w * 0.94, y_hi, sz)),
            sub.verts.new(to_b(-w * 0.94, y_hi, sz)),
        ])
    for k in range(10):
        for i in range(4):
            j = (i + 1) % 4
            sub.faces.new((s_rings[k][i], s_rings[k + 1][i], s_rings[k + 1][j], s_rings[k][j])).smooth = True
    sub.faces.new(tuple(reversed(s_rings[0])))
    sub.faces.new(tuple(s_rings[-1]))
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_tagged_bmesh(bm, sub, None, 2)
    sub.free()

    if "front_canards" in spec.features:
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * (front_hw * 0.77), front_bot + 0.14, half_len - 0.22), (0.045, 0.011, 0.11), 2, rot_y_deg=-sx * 16.0, rot_x_deg=12.0)
    if "nose_splitter_vane" in spec.features:
        for sx in (-0.25, 0.25):
            _add_beveled_box(bm, (sx, nose_bot + 0.06, half_len - 0.005), (0.014, 0.058, 0.048), 2)

    # 2. Rocker side skirts + side blades / aero vents
    for sx in (-1.0, 1.0):
        sk_sub = bmesh.new()
        sk_rings = []
        for k in range(8):
            sz = -0.84 + 1.68 * (k / 7.0)
            lhw, lbot, _, _ = _sample_blueprint_station(stations, sz / max(1e-5, half_len))
            x_in, x_out = sx * lhw * 0.58, sx * lhw * 0.86
            y_lo, y_hi = max(-0.395, lbot + 0.022), lbot + 0.096
            pts = [(x_in, y_lo), (x_out, y_lo), (x_out * 0.98, y_hi), (x_in, y_hi)]
            if sx < 0.0:
                pts = [pts[1], pts[0], pts[3], pts[2]]
            sk_rings.append([sk_sub.verts.new(to_b(px, py, sz)) for px, py in pts])
        for k in range(7):
            for i in range(4):
                j = (i + 1) % 4
                sk_sub.faces.new((sk_rings[k][i], sk_rings[k + 1][i], sk_rings[k + 1][j], sk_rings[k][j])).smooth = True
        sk_sub.faces.new(tuple(reversed(sk_rings[0])))
        sk_sub.faces.new(tuple(sk_rings[-1]))
        bmesh.ops.recalc_face_normals(sk_sub, faces=sk_sub.faces)
        _merge_tagged_bmesh(bm, sk_sub, None, 2)
        sk_sub.free()
        if "side_blades" in spec.features:
            _add_beveled_box(bm, (sx * (mid_hw * 0.87), -0.10, -0.34), (0.016, 0.14, 0.28), 2, rot_y_deg=sx * 6.0)
        elif "c_side_line" in spec.features:
            _add_beveled_box(bm, (sx * (mid_hw * 0.86), 0.10, -0.22), (0.014, 0.025, 0.28), 8, rot_x_deg=-8.0)
            _add_beveled_box(bm, (sx * (mid_hw * 0.87), -0.02, -0.50), (0.014, 0.14, 0.026), 8)
            _add_beveled_box(bm, (sx * (mid_hw * 0.84), -0.14, -0.24), (0.014, 0.025, 0.26), 8)

    # 3. Rear diffuser + 6 vertical aero strakes
    dz0, dz1 = -half_len + 0.04, -half_len + 0.28
    diff_z = 0.5 * (dz0 + dz1)
    diff_top, diff_bot = tail_bot + 0.045, max(-0.405, tail_bot - 0.002)
    diff_cy = 0.5 * (diff_top + diff_bot)
    diff_hy = max(0.012, 0.5 * (diff_top - diff_bot))
    _add_beveled_box(bm, (0.0, diff_cy, diff_z), (tail_hw * 0.66, diff_hy, 0.5 * (dz1 - dz0)), 2)
    fin_count = 6 if "wide_diffuser" in spec.features else 4
    fin_hy = min(0.024, diff_hy + 0.004)
    fin_cy = max(-0.398 + fin_hy, tail_bot + 0.014)
    for i in range(fin_count):
        fx = -tail_hw * 0.50 + (2.0 * tail_hw * 0.50) * (i / max(1, fin_count - 1))
        _add_beveled_box(bm, (fx, fin_cy, diff_z), (0.011, fin_hy, 0.11), 2)

    # 4. Cambered Airfoil Rear Wing + Struts + Beveled Endplates
    wing_z = -half_len + 0.18
    _, _, wing_deck_y, _ = _sample_blueprint_station(stations, wing_z / max(1e-5, half_len))
    wing_y = min(0.76, max(deck_y, wing_deck_y) + 0.22)
    w_span = rear_hw * 0.92
    strut_bot = wing_deck_y - 0.03
    if spec.wing_type == "twin_blade":
        _add_airfoil_wing(bm, (0.0, wing_y, wing_z), w_span, 0.26, 0.034, -8.0, 0.02, -0.03, 2)
        _add_airfoil_wing(bm, (0.0, wing_y + 0.048, wing_z - 0.04), w_span * 0.92, 0.16, 0.026, -14.0, 0.02, -0.02, 2)
        for sx in (-0.38, 0.38):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.02), (0.016, 0.5 * (wing_y - strut_bot) + 0.01, 0.065), 2)
        for sx in (-w_span, w_span):
            _add_beveled_box(bm, (sx, wing_y + 0.01, wing_z), (0.013, 0.075, 0.16), 2)
    elif spec.wing_type == "swan_neck":
        sy = min(0.79, max(deck_y, wing_deck_y) + 0.26)
        _add_airfoil_wing(bm, (0.0, sy, wing_z - 0.02), w_span * 1.01, 0.30, 0.040, -10.0, 0.03, -0.05, 2)
        for sx in (-w_span * 1.00, w_span * 1.00):
            _add_beveled_box(bm, (sx, sy - 0.01, wing_z - 0.02), (0.014, 0.085, 0.19), 7)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + sy) + 0.01, wing_z + 0.05), (0.018, 0.5 * (sy - strut_bot) + 0.02, 0.080), 2, rot_x_deg=15.0)
    elif spec.wing_type == "pylon":
        py = wing_y + 0.02
        _add_airfoil_wing(bm, (0.0, py, wing_z), w_span * 0.96, 0.28, 0.036, -9.0, 0.02, -0.03, 2)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + py), wing_z + 0.02), (0.018, 0.5 * (py - strut_bot) + 0.01, 0.075), 2)
        for sx in (-w_span * 0.96, w_span * 0.96):
            _add_beveled_box(bm, (sx, py - 0.01, wing_z), (0.013, 0.08, 0.17), 2)
    elif spec.wing_type == "active_high":
        _add_airfoil_wing(bm, (0.0, wing_y, wing_z + 0.02), w_span * 0.90, 0.26, 0.036, -12.0, 0.03, -0.04, 2)
        for sx in (-0.36, 0.36):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.04), (0.020, 0.5 * (wing_y - strut_bot) + 0.01, 0.06), 2)
    else:
        ly = wing_deck_y + 0.06
        _add_airfoil_wing(bm, (0.0, ly, wing_z + 0.05), rear_hw * 0.80, 0.24, 0.032, -8.0, 0.01, -0.02, 2)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + ly), wing_z + 0.06), (0.018, 0.5 * (ly - strut_bot) + 0.01, 0.045), 2)

    # 5. Sculpted Teardrop Side Mirrors inside |x| <= 0.99
    mirror_z = 0.52
    mirror_y = belt_y + 0.04
    mirror_hw, _, _, _ = _sample_blueprint_station(stations, mirror_z / max(1e-5, half_len))
    for sx in (-1.0, 1.0):
        mx = sx * min(0.955, mirror_hw * 0.90 + 0.055)
        _add_beveled_box(bm, (mx - sx * 0.04, mirror_y - 0.015, mirror_z), (0.05, 0.012, 0.02), 2, rot_y_deg=-sx * 16.0)
        _add_beveled_box(bm, (mx, mirror_y, mirror_z - 0.01), (0.054, 0.030, 0.050), 2 if spec.id in ("laferrari", "koenigsegg_jesko", "mclaren_p1") else 7, rot_y_deg=-sx * 10.0, taper_z=0.72, bevel_frac=0.35)

    # 6. Horseshoe chrome bezel (Veyron)
    grille_y = 0.5 * (nose_bot + nose_top) - 0.045
    if "horseshoe_grille" in spec.features:
        _add_beveled_box(bm, (0.0, grille_y + 0.03, half_len + 0.012), (0.20, 0.095, 0.020), 5)
        _add_beveled_box(bm, (0.0, grille_y + 0.03, half_len + 0.004), (0.23, 0.115, 0.018), 6)

    # 7. Glowing Taillights + Bezel + Machined Exhaust Tips
    tl_z = -half_len - 0.005
    tl_y = tail_top - 0.045
    _add_beveled_box(bm, (0.0, tl_y, tl_z + 0.008), (tail_hw * 0.80, 0.032, 0.020), 2)
    if spec.taillight_style in ("bar", "aero_bar", "boomerang_arc"):
        _add_beveled_box(bm, (0.0, tl_y, tl_z - 0.004), (tail_hw * 0.74, 0.016, 0.016), 10)
    elif spec.taillight_style == "quad_round":
        for sx in (-1.0, 1.0):
            for ox in (0.44, 0.65):
                _add_cyl(bm, (sx * tail_hw * ox, tl_y, tl_z - 0.004), 0.046, 0.046, 0.024, 24, "Z", 10)
    else:
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * tail_hw * 0.56, tl_y, tl_z - 0.004), (0.16, 0.018, 0.016), 10, rot_y_deg=sx * 8.0)

    ex_z = -half_len - 0.005
    ex_y = tail_bot + 0.09
    if spec.exhaust_type in ("quad_outer", "quad_round"):
        for sx in (-1.0, 1.0):
            for ox in (0.40, 0.54):
                _add_cyl(bm, (sx * ox, ex_y, ex_z), 0.042, 0.042, 0.08, 20, "Z", 6)
                _add_cyl(bm, (sx * ox, ex_y, ex_z - 0.01), 0.030, 0.030, 0.08, 16, "Z", 5)
    elif spec.exhaust_type == "high_center_hex":
        _add_beveled_box(bm, (0.0, ex_y + 0.08, ex_z), (0.13, 0.055, 0.05), 6)
    elif spec.exhaust_type == "center_mono":
        _add_cyl(bm, (0.0, ex_y + 0.03, ex_z), 0.070, 0.070, 0.08, 24, "Z", 6)
        _add_cyl(bm, (0.0, ex_y + 0.03, ex_z - 0.01), 0.054, 0.054, 0.08, 20, "Z", 5)
    elif spec.exhaust_type == "dual_oval":
        for sx in (-0.34, 0.34):
            _add_cyl(bm, (sx, ex_y + 0.02, ex_z), 0.050, 0.050, 0.08, 20, "Z", 6)
    elif spec.exhaust_type == "top_exit":
        for sx in (-0.16, 0.16):
            ty = _body_top_y(spec, stations, sx, -1.02, half_len)
            _add_cyl(bm, (sx, ty + 0.004, -1.02), 0.044, 0.044, 0.024, 20, "Y", 6)

    # 8. Car-specific superstructure features (flying buttresses, roof scoops, targa rollbar, EV fin)
    if "flying_buttress" in spec.features:
        z_start, z_end = u_rear * half_len, -half_len + 0.55
        roof_hw_rear, _, _, _ = _sample_blueprint_station(stations, u_rear)
        deck_hw_rear, _, _, _ = _sample_blueprint_station(stations, z_end / max(1e-5, half_len))
        x_start, x_end = roof_hw_rear * roof_w_frac * 0.90, deck_hw_rear * 0.60
        for sx in (-1.0, 1.0):
            fb_path = [(sx * (x_start + (x_end - x_start) * (k / 7.0)), z_start + (z_end - z_start) * (k / 7.0)) for k in range(8)]
            _add_conforming_strip(bm, spec, stations, half_len, fb_path, [0.026] * 8, -0.005, 0.036, 7)
    if "twin_roof_scoops" in spec.features:
        for sx in (-0.13, 0.13):
            sc_path = [(sx, -0.22 + 0.30 * (k / 6.0)) for k in range(7)]
            _add_conforming_strip(bm, spec, stations, half_len, sc_path, [0.040] * 7, -0.003, 0.015, 6)
    if "targa_rollbar" in spec.features:
        tg_hw, _, _, _ = _sample_blueprint_station(stations, -0.35 / max(1e-5, half_len))
        rw = tg_hw * roof_w_frac * 0.88
        tg_path = [(-rw + (2.0 * rw) * (k / 11.0), -0.35) for k in range(12)]
        _add_conforming_strip(bm, spec, stations, half_len, tg_path, [0.055] * 12, 0.002, 0.012, 8)
    if "ev_fin" in spec.features:
        fin_path = [(0.0, -0.52 + 0.18 * (k / 5.0)) for k in range(6)]
        _add_conforming_strip(bm, spec, stations, half_len, fin_path, [0.012] * 6, -0.003, 0.028, 2)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def _assign_atlas_uvs(obj: bpy.types.Object, spec: CarSpec, profile: dict) -> None:
    """Project each polygon face cleanly into the exact 2048x2048 4-zone PBR atlas."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    zone_layer = bm.faces.layers.int.get("uv_zone")

    half_len = (spec.length - 0.12) * 0.5
    max_hw = max(0.75, spec.max_half_width)
    min_y = -0.45
    max_y = max(0.50, -0.48 + spec.roof_height)

    swatch_by_tag = {
        2: SWATCH_BOXES["carbon"],
        3: SWATCH_BOXES["glass"],
        4: SWATCH_BOXES["interior"],
        5: SWATCH_BOXES["liner"],
        6: SWATCH_BOXES["exhaust"],
        7: SWATCH_BOXES["paint_swatch"],
        8: SWATCH_BOXES["accent"],
        9: SWATCH_BOXES["headlight"],
        10: SWATCH_BOXES["taillight"],
    }

    for f in bm.faces:
        tag = f[zone_layer] if zone_layer is not None else 7
        if tag in swatch_by_tag:
            x0, y0, x1, y1 = swatch_by_tag[tag]
            cx = 0.5 * (x0 + x1)
            cy = 0.5 * (y0 + y1)
            hw_px = 0.36 * (x1 - x0)
            hh_px = 0.36 * (y1 - y0)
            for loop in f.loops:
                gx, gy, gz = from_b(loop.vert.co)
                if tag == 2:
                    # World-scaled carbon weave repeat inside carbon quadrant [1044..1516]^2
                    tx = ((gx + gz) * 0.85) % 1.0
                    ty = ((gy + gz * 0.4) * 0.85) % 1.0
                    px = x0 + 20.0 + tx * (x1 - x0 - 40.0)
                    py = y0 + 20.0 + ty * (y1 - y0 - 40.0)
                else:
                    px = cx + math.sin(gx * 4.0 + gz * 2.0) * hw_px * 0.25
                    py = cy + math.cos(gy * 4.0 + gz * 2.0) * hh_px * 0.25
                loop[uv_layer].uv = _px_to_uv(px, py)
            continue

        # Photo-projected Body Shell (tag == 1): choose projection face-by-face so pixels never stretch!
        fnx, fny, fnz = from_b(f.normal)
        c_gx, c_gy, c_gz = from_b(f.calc_center_median())
        u_c = c_gz / max(1e-5, half_len)

        belt_y = spec.canopy[2]
        if u_c > 0.84 and fnz > 0.42:
            mode = "front"
        elif u_c < -0.84 and fnz < -0.42:
            mode = "rear"
        elif abs(fnx) > (0.64 if c_gy > belt_y else max(0.48, fny * 1.30)):
            mode = "side"
        elif fny < -0.35:
            mode = "liner"
        else:
            mode = "top"

        for loop in f.loops:
            gx, gy, gz = from_b(loop.vert.co)
            t_len = _clamp01((gz + half_len) / max(1e-5, 2.0 * half_len))
            t_x = _clamp01((gx / max_hw) * 0.5 + 0.5)
            t_y = _clamp01((gy - min_y) / max(1e-5, max_y - min_y))

            if mode == "top":
                px = 36.0 + t_len * (988.0 - 36.0)
                py = 988.0 - t_x * (988.0 - 36.0)
            elif mode == "side":
                px = 1060.0 + t_len * (2012.0 - 1060.0)
                py = 956.0 - t_y * (956.0 - 68.0)
            elif mode == "front":
                # Front view: looking at front -> driver left (+X) is on RIGHT of front image
                px = 68.0 + t_x * (956.0 - 68.0)
                py = 1500.0 - t_y * (1500.0 - 1060.0)
            elif mode == "rear":
                # Rear view: looking from behind -> driver left (+X) is on LEFT of rear image
                px = 956.0 - t_x * (956.0 - 68.0)
                py = 2012.0 - t_y * (2012.0 - 1572.0)
            else:
                px, py = 1280.0, 1920.0
            loop[uv_layer].uv = _px_to_uv(px, py)

    bm.to_mesh(mesh)
    bm.free()


def build_hd_car_body(spec: CarSpec, profile: dict, out_dir: Path, preview: bool = False) -> Path:
    clear_scene()
    mat = make_pbr_atlas_material(f"PBR_{spec.id}", profile["body_textures"], is_wheel=False)

    shell_obj = _loft_hd_body(spec, profile)
    det_bm = _build_hd_details(spec, profile)
    det_mesh = bpy.data.meshes.new(f"{spec.id}_Details")
    det_bm.to_mesh(det_mesh)
    det_bm.free()
    det_obj = bpy.data.objects.new(f"{spec.id}_Details", det_mesh)
    bpy.context.collection.objects.link(det_obj)

    bpy.ops.object.select_all(action="DESELECT")
    shell_obj.select_set(True)
    det_obj.select_set(True)
    bpy.context.view_layer.objects.active = shell_obj
    bpy.ops.object.join()

    shell_obj.data.materials.clear()
    shell_obj.data.materials.append(mat)
    _assign_atlas_uvs(shell_obj, spec, profile)

    edge_split = shell_obj.modifiers.new(name="CrispEdges", type="EDGE_SPLIT")
    edge_split.split_angle = math.radians(38.0)
    edge_split.use_edge_angle = True
    bpy.ops.object.modifier_apply(modifier=edge_split.name)

    tri_count = sum(max(1, len(p.vertices) - 2) for p in shell_obj.data.polygons)
    if not (MIN_BODY_TRIS <= tri_count <= MAX_BODY_TRIS):
        raise RuntimeError(f"{spec.id}: body tris {tri_count} outside [{MIN_BODY_TRIS}, {MAX_BODY_TRIS}]")

    shell_obj.name = spec.id
    out_path = out_dir / f"{spec.id}.glb"
    bpy.ops.object.select_all(action="DESELECT")
    shell_obj.select_set(True)
    bpy.context.view_layer.objects.active = shell_obj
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

    if preview:
        _render_studio_preview(shell_obj, CONCEPT_DIR / spec.id / "blender_preview.png")

    print(f"Exported HD Car GLB: {out_path.name} ({tri_count} tris, {out_path.stat().st_size // 1024} KB)")
    return out_path


def build_hd_car_wheel(spec: CarSpec, profile: dict, out_dir: Path) -> Path:
    clear_scene()
    mat = make_pbr_atlas_material(f"WheelPBR_{spec.id}", profile["wheel_textures"], is_wheel=True)
    bm = bmesh.new()
    wzone = bm.faces.layers.int.new("w_zone")

    # 1. Tire (48-seg sculpted lathe, w_zone=0 -> top half 0..1024, 0..512)
    tire_prof = (
        (-0.130, 0.275), (-0.130, 0.332), (-0.112, 0.350), (-0.055, 0.350),
        (-0.042, 0.340), (-0.028, 0.350), (0.028, 0.350), (0.042, 0.340),
        (0.055, 0.350), (0.112, 0.350), (0.130, 0.332), (0.130, 0.275),
        (0.118, 0.245), (-0.118, 0.245),
    )
    n_seg = 48
    t_rings = []
    for si in range(n_seg):
        ang = 2.0 * math.pi * si / n_seg
        ca, sa = math.cos(ang), math.sin(ang)
        t_rings.append([bm.verts.new(to_b(px, pr * ca, pr * sa)) for px, pr in tire_prof])
    for si in range(n_seg):
        sj = (si + 1) % n_seg
        for pi in range(len(tire_prof)):
            pj = (pi + 1) % len(tire_prof)
            f = bm.faces.new((t_rings[si][pi], t_rings[sj][pi], t_rings[sj][pj], t_rings[si][pj]))
            f.smooth = True
            f[wzone] = 0

    # 2. Rim barrel + hub + beveled spokes (w_zone=2 -> 512..1024, 512..768)
    barrel = ((-0.118, 0.245), (-0.118, 0.256), (0.118, 0.256), (0.118, 0.245), (0.105, 0.232), (-0.105, 0.232))
    r_rings = []
    for si in range(40):
        ang = 2.0 * math.pi * si / 40
        ca, sa = math.cos(ang), math.sin(ang)
        r_rings.append([bm.verts.new(to_b(px, pr * ca, pr * sa)) for px, pr in barrel])
    for si in range(40):
        sj = (si + 1) % 40
        for pi in range(len(barrel)):
            pj = (pi + 1) % len(barrel)
            f = bm.faces.new((r_rings[si][pi], r_rings[sj][pi], r_rings[sj][pj], r_rings[si][pj]))
            f.smooth = True
            f[wzone] = 2

    def add_wheel_part(sub: bmesh.types.BMesh, zone_val: int) -> None:
        vmap = {v: bm.verts.new(v.co) for v in sub.verts}
        for f in sub.faces:
            nf = bm.faces.new([vmap[v] for v in f.verts])
            nf.smooth = f.smooth
            nf[wzone] = zone_val
        sub.free()

    # Hub + centerlock cap (w_zone=3 caliper/cap accent)
    sub_h = bmesh.new()
    bmesh.ops.create_cone(sub_h, cap_ends=True, cap_tris=True, segments=24, radius1=0.064, radius2=0.064, depth=0.20)
    bmesh.ops.transform(sub_h, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_h.verts)
    add_wheel_part(sub_h, 2)
    for sx in (-1.0, 1.0):
        sub_c = bmesh.new()
        bmesh.ops.create_cone(sub_c, cap_ends=True, cap_tris=True, segments=6, radius1=0.036, radius2=0.030, depth=0.022)
        bmesh.ops.transform(sub_c, matrix=Matrix.Translation(to_b(sx * 0.105, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_c.verts)
        add_wheel_part(sub_c, 3)

    # Spokes tailored to wheel_style
    style = spec.wheel_style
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

    def add_spoke(x_c: float, ang_rad: float, r_in: float, r_out: float, w_in: float, w_out: float, skew: float = 0.0) -> None:
        cy, sz = math.cos(ang_rad), math.sin(ang_rad)
        ty, tz = -sz, cy
        p_in = (r_in * cy, r_in * sz)
        p_out = (r_out * cy + skew * ty, r_out * sz + skew * tz)
        pts_2d = (
            (p_in[0] - w_in * ty, p_in[1] - w_in * tz),
            (p_in[0] + w_in * ty, p_in[1] + w_in * tz),
            (p_out[0] + w_out * ty, p_out[1] + w_out * tz),
            (p_out[0] - w_out * ty, p_out[1] - w_out * tz),
        )
        s = bmesh.new()
        v_lo = [s.verts.new(to_b(x_c - 0.015, py, pz)) for py, pz in pts_2d]
        v_hi = [s.verts.new(to_b(x_c + 0.015, py, pz)) for py, pz in pts_2d]
        s.faces.new((v_lo[0], v_lo[3], v_lo[2], v_lo[1]))
        s.faces.new((v_hi[0], v_hi[1], v_hi[2], v_hi[3]))
        for i in range(4):
            j = (i + 1) % 4
            s.faces.new((v_lo[i], v_hi[i], v_hi[j], v_lo[j]))
        bmesh.ops.bevel(s, geom=list(s.edges), offset=0.003, segments=1, affect="EDGES")
        add_wheel_part(s, 2)

    for x_off in (-0.080, 0.080):
        for i in range(n_arms):
            base_ang = 2.0 * math.pi * i / n_arms
            if split_ang > 0.0:
                add_spoke(x_off, base_ang, 0.055, 0.125, 0.018, 0.016)
                for delta in (-split_ang * 0.5, split_ang * 0.5):
                    add_spoke(x_off, base_ang + delta * 0.45, 0.112, 0.238, 0.012, 0.010, skew=math.copysign(0.016, delta))
            else:
                skew = 0.036 if "turbine" in style else 0.0
                w_out = 0.026 if style == "blade" else 0.013
                add_spoke(x_off, base_ang, 0.055, 0.238, 0.018, w_out, skew=skew)

    # 3. Cross-Drilled Brake Rotor (w_zone=1 -> bottom-left 0..512, 512..1024)
    sub_r = bmesh.new()
    bmesh.ops.create_cone(sub_r, cap_ends=True, cap_tris=True, segments=36, radius1=0.215, radius2=0.215, depth=0.030)
    bmesh.ops.transform(sub_r, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_r.verts)
    add_wheel_part(sub_r, 1)

    # 4. Sculpted Caliper (w_zone=3 -> 512..1024, 768..1024)
    sub_cal = bmesh.new()
    bmesh.ops.create_cube(sub_cal, size=2.0)
    for v in sub_cal.verts:
        v.co = to_b(v.co.x * 0.044, v.co.y * 0.09, v.co.z * 0.062)
    bmesh.ops.bevel(sub_cal, geom=list(sub_cal.edges), offset=0.010, segments=2, affect="EDGES")
    rot_cal = Matrix.Translation(to_b(0.0, 0.08, -0.155)) @ Matrix.Rotation(math.radians(26.0), 4, "X")
    bmesh.ops.transform(sub_cal, matrix=rot_cal, verts=sub_cal.verts)
    add_wheel_part(sub_cal, 3)

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_l = bm.loops.layers.uv.verify()
    for f in bm.faces:
        z_t = f[wzone]
        for loop in f.loops:
            gx, gy, gz = from_b(loop.vert.co)
            if z_t == 0:
                ang = (math.atan2(gz, gy) / (2.0 * math.pi)) % 1.0
                lat = _clamp01((gx + 0.135) / 0.270)
                px = 16.0 + lat * 992.0
                py = 16.0 + ang * 480.0
            elif z_t == 1:
                px = 256.0 + (gz / 0.218) * 236.0
                py = 768.0 - (gy / 0.218) * 236.0
            elif z_t == 2:
                px, py = 768.0, 640.0
            else:
                px, py = 768.0, 896.0
            loop[uv_l].uv = _px_to_uv(px, py, size=1024.0)

    mesh = bpy.data.meshes.new(f"{spec.id}_Wheel")
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    wheel_obj = bpy.data.objects.new(f"{spec.id}_wheel", mesh)
    bpy.context.collection.objects.link(wheel_obj)
    bpy.context.view_layer.objects.active = wheel_obj

    edge_split = wheel_obj.modifiers.new(name="CrispEdges", type="EDGE_SPLIT")
    edge_split.split_angle = math.radians(38.0)
    edge_split.use_edge_angle = True
    bpy.ops.object.modifier_apply(modifier=edge_split.name)

    tri_count = sum(max(1, len(p.vertices) - 2) for p in wheel_obj.data.polygons)
    if not (MIN_WHEEL_TRIS <= tri_count <= MAX_WHEEL_TRIS):
        raise RuntimeError(f"{spec.id}: wheel tris {tri_count} outside [{MIN_WHEEL_TRIS}, {MAX_WHEEL_TRIS}]")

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
    print(f"Exported HD Wheel GLB: {out_path.name} ({tri_count} tris, {out_path.stat().st_size // 1024} KB)")
    return out_path


def _render_studio_preview(obj: bpy.types.Object, out_png: Path) -> None:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.render.resolution_x = 960
    sc.render.resolution_y = 540
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam_obj)
    cam_obj.location = Vector((3.8, -3.9, 1.35))
    direction = Vector((0.0, 0.0, 0.05)) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam_obj
    sc.render.filepath = str(out_png)
    bpy.ops.render.render(write_still=True)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--car", type=str, default=None)
    parser.add_argument("--preview", action="store_true")
    options = parser.parse_args(argv)
    options.out.mkdir(parents=True, exist_ok=True)

    specs = [CAR_SPEC_BY_ID[options.car]] if options.car else list(CAR_SPECS)
    for spec in specs:
        prof_path = CONCEPT_DIR / spec.id / "blueprint_profile.json"
        profile = json.loads(prof_path.read_text(encoding="utf-8"))
        build_hd_car_body(spec, profile, options.out, preview=options.preview)
        build_hd_car_wheel(spec, profile, options.out)


if __name__ == "__main__":
    main()
