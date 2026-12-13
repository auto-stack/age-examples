"""Blender 5.3.1 Multi-Part Hard-Surface 2K PBR Automotive Generator (v2)."""

from __future__ import annotations

import argparse
import json
import math
import sys
import tempfile
from pathlib import Path

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools.rally.car_specs import CAR_SPEC_BY_ID, CAR_SPECS, CarSpec  # noqa: E402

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

# UV Zone Codes mapped into 2048x2048 Pure-Albedo PBR Atlas:
# 1 = Continuous symmetric paint + vector livery + CAD seams (left half 0..1024, 0..2048)
ZONE_PAINT = 1
ZONE_CARBON = 2
ZONE_GRILLE = 3
ZONE_GLASS = 4
ZONE_PILLAR = 5
ZONE_INTERIOR = 6
ZONE_SECONDARY = 7
ZONE_CHROME = 8
ZONE_LINER = 9
ZONE_HEADLIGHT = 10
ZONE_TAILLIGHT = 11
ZONE_AMBER = 12

SWATCH_BOXES = {
    ZONE_CARBON: (1040.0, 16.0, 1520.0, 496.0),
    ZONE_GRILLE: (1552.0, 16.0, 2032.0, 496.0),
    ZONE_GLASS: (1040.0, 528.0, 1520.0, 880.0),
    ZONE_PILLAR: (1552.0, 528.0, 2032.0, 880.0),
    ZONE_INTERIOR: (1040.0, 912.0, 1520.0, 1136.0),
    ZONE_SECONDARY: (1552.0, 912.0, 2032.0, 1136.0),
    ZONE_CHROME: (1040.0, 1168.0, 1520.0, 1520.0),
    ZONE_LINER: (1552.0, 1168.0, 2032.0, 1520.0),
    ZONE_HEADLIGHT: (1040.0, 1552.0, 1520.0, 2032.0),
    ZONE_TAILLIGHT: (1552.0, 1552.0, 1784.0, 2032.0),
    ZONE_AMBER: (1808.0, 1552.0, 2032.0, 2032.0),
}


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
    p = Path(raw)
    resolved = p if p.is_absolute() else (REPO_ROOT / p)
    if not resolved.is_file():
        raise FileNotFoundError(
            f"Missing PBR texture {resolved}. Run `python -m tools.rally.extract_blueprints` first."
        )
    return resolved


def make_pbr_atlas_material(name: str, tex_paths: dict[str, str], *, is_wheel: bool = False) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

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
    nrm_map.inputs["Strength"].default_value = 0.85 if is_wheel else 0.78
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


def _smoothstep(edge0: float, edge1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - edge0) / max(1e-6, edge1 - edge0)))
    return t * t * (3.0 - 2.0 * t)


def _signed_pow(v: float, p: float) -> float:
    return math.copysign(abs(v) ** p, v)


def _sample_station(stations: list[dict], u: float) -> dict[str, float]:
    if u <= stations[0]["u"]:
        return dict(stations[0])
    if u >= stations[-1]["u"]:
        return dict(stations[-1])
    for i in range(len(stations) - 1):
        s0, s1 = stations[i], stations[i + 1]
        if s0["u"] <= u <= s1["u"]:
            t = (u - s0["u"]) / max(1e-6, s1["u"] - s0["u"])
            p0 = stations[max(0, i - 1)]
            p3 = stations[min(len(stations) - 1, i + 2)]
            t2, t3 = t * t, t * t * t

            def cr(key: str, default: float = 0.0) -> float:
                v0 = s0.get(key, default)
                v1 = s1.get(key, default)
                vp0 = p0.get(key, default)
                vp3 = p3.get(key, default)
                return 0.5 * (
                    2.0 * v0
                    + (-vp0 + v1) * t
                    + (2.0 * vp0 - 5.0 * v0 + 4.0 * v1 - vp3) * t2
                    + (-vp0 + 3.0 * v0 - 3.0 * v1 + vp3) * t3
                )

            return {
                "half_width": max(0.32, cr("half_width")),
                "bottom_y": max(-0.405, min(-0.24, cr("bottom_y"))),
                "top_y": min(0.810, max(0.0, cr("top_y"))),
                "belt_y": min(0.45, max(0.02, cr("belt_y", 0.23))),
                "fender_crown": max(0.0, cr("fender_crown", 0.0)),
                "hood_dip": max(0.0, cr("hood_dip", 0.0)),
                "squareness": max(1.8, min(4.2, cr("squareness"))),
            }
    return dict(stations[-1])


def _lower_deck_params(spec: CarSpec, stations: list[dict], u: float, half_len: float):
    z_g = u * half_len
    st = _sample_station(stations, u)
    hw = st["half_width"]
    bot_y = st["bottom_y"]
    top_y = st["top_y"]
    belt_y = st.get("belt_y", spec.canopy[2])
    crown = st.get("fender_crown", 0.0)
    hood_dip = st.get("hood_dip", 0.0)
    sq = st["squareness"]

    has_haunch = "four_door" not in spec.features
    front_fender = math.exp(-((z_g - 1.32) / 0.42) ** 2)
    rear_fender = math.exp(-((z_g + 1.32) / 0.46) ** 2)

    # Scalloped mid-door intake cove between axles for supercars/hypercars
    door_scoop = (
        (0.075 if "shrink_wrap_sides" in spec.features else 0.052)
        if has_haunch
        else 0.015
    ) * math.exp(-((z_g + 0.06) / 0.56) ** 2)

    swell = (0.044 * front_fender + 0.054 * rear_fender) if has_haunch else (0.020 * (front_fender + rear_fender))
    eff_hw = min(spec.max_half_width - 0.015, max(0.48, hw + swell - door_scoop))

    u_rear, u_front, _, _ = spec.canopy
    in_cabin = _smoothstep(u_rear - 0.08, u_rear + 0.06, u) * (
        1.0 - _smoothstep(u_front - 0.06, u_front + 0.08, u)
    )
    # Lower body deck stops cleanly at beltline inside cabin span, rises over fenders outside cabin
    deck_y = top_y * (1.0 - in_cabin) + min(top_y, belt_y + 0.045) * in_cabin
    return eff_hw, bot_y, deck_y, top_y, belt_y, crown, hood_dip, sq, in_cabin, front_fender, rear_fender, z_g


def _lower_upper_xy(spec: CarSpec, ex: float, ey: float, params) -> tuple[float, float]:
    eff_hw, _, deck_y, _, belt_y, crown, hood_dip, _, in_cabin, _, _, z_g = params
    # Lower deck rises from outer shoulder toward subtle hood/fender crown
    y_base = min(belt_y, deck_y) - 0.05 + (deck_y - (min(belt_y, deck_y) - 0.05)) * max(0.0, ey)
    # Prominent outer fender shoulder ridge peaking near |ex| ~ 0.72
    shoulder = math.exp(-((abs(ex) - 0.74) / 0.22) ** 2)
    fender_arch_lift = crown * shoulder * (0.45 + 0.55 * max(0.0, ey))
    # Central hood valley (S-duct / vented nose dip)
    center_valley = hood_dip * (1.0 - in_cabin) * max(0.0, 1.0 - (abs(ex) / 0.52) ** 2)
    y_g = min(0.56, y_base + fender_arch_lift - center_valley)
    # Prevent wheel-well cutout (radius 0.390 around y=-0.13, z=+-1.32) from ever piercing top of outer fender lip
    z_g = params[-1]
    d_wheel_z = min(abs(z_g - 1.32), abs(z_g + 1.32))
    if d_wheel_z < 0.415 and abs(ex) > 0.45:
        circle_top = -0.13 + math.sqrt(max(0.0, 0.396 * 0.396 - d_wheel_z * d_wheel_z))
        lip_blend = _smoothstep(0.45, 0.70, abs(ex)) * min(1.0, max(0.0, ey * 1.8 + 0.15))
        y_g = max(y_g, y_g * (1.0 - lip_blend) + (circle_top + 0.045) * lip_blend)
    return ex * eff_hw, y_g


def _deck_top_y(spec: CarSpec, stations: list[dict], x: float, z_g: float, half_len: float) -> float:
    u = max(-1.0, min(1.0, z_g / max(1e-5, half_len)))
    params = _lower_deck_params(spec, stations, u, half_len)
    eff_hw, _, _, _, _, _, _, sq, _, _, _, _ = params
    ex = min(0.999, abs(x) / max(1e-4, eff_hw))
    ey = max(0.0, 1.0 - ex ** sq) ** (1.0 / sq)
    _, y_g = _lower_upper_xy(spec, ex, ey, params)
    return y_g


def _canopy_roof_y(spec: CarSpec, stations: list[dict], z_g: float, half_len: float) -> float:
    u = max(-1.0, min(1.0, z_g / max(1e-5, half_len)))
    st = _sample_station(stations, u)
    return min(0.808, st["top_y"])


def _merge_bmesh(dst: bmesh.types.BMesh, src: bmesh.types.BMesh, zone_tag: int) -> None:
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
    segments: int = 2,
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
    if b_amt > 1e-4 and segments > 0:
        bmesh.ops.bevel(sub, geom=list(sub.edges), offset=b_amt, segments=segments, affect="EDGES")
    rot = (
        Matrix.Rotation(math.radians(rot_y_deg), 4, "Z")
        @ Matrix.Rotation(math.radians(-rot_z_deg), 4, "Y")
        @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    )
    trans = Matrix.Translation(to_b(*center_gltf))
    bmesh.ops.transform(sub, matrix=trans @ rot, verts=sub.verts)
    for f in sub.faces:
        f.smooth = True
    _merge_bmesh(bm, sub, zone_tag)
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
    rot_x_deg: float = 0.0,
    rot_y_deg: float = 0.0,
) -> None:
    sub = bmesh.new()
    bmesh.ops.create_cone(
        sub, cap_ends=True, cap_tris=True, segments=segments, radius1=r1, radius2=r2, depth=depth
    )
    if axis == "X":
        base = Matrix.Rotation(math.pi * 0.5, 4, "Y")
    elif axis == "Z":
        base = Matrix.Rotation(math.pi * 0.5, 4, "X")
    else:
        base = Matrix.Identity(4)
    extra = Matrix.Rotation(math.radians(rot_y_deg), 4, "Z") @ Matrix.Rotation(math.radians(rot_x_deg), 4, "X")
    bmesh.ops.transform(sub, matrix=Matrix.Translation(to_b(*center_gltf)) @ extra @ base, verts=sub.verts)
    for f in sub.faces:
        f.smooth = True
    _merge_bmesh(bm, sub, zone_tag)
    sub.free()


def _add_tube_beam(
    bm: bmesh.types.BMesh,
    p0: tuple[float, float, float],
    p1: tuple[float, float, float],
    rx: float,
    ry: float,
    zone_tag: int,
    n_steps: int = 5,
) -> None:
    """Create a smooth rectangular-beveled structural beam (A/B/C pillar, rollbar, intake frame)."""
    sub = bmesh.new()
    v0 = Vector(p0)
    v1 = Vector(p1)
    prof = ((-rx, -ry), (rx, -ry), (rx, ry), (-rx, ry))
    # Build tangent frame orthogonal to beam direction
    d = (v1 - v0).normalized()
    up = Vector((0.0, 1.0, 0.0)) if abs(d.y) < 0.92 else Vector((0.0, 0.0, 1.0))
    side_x = d.cross(up).normalized()
    side_y = side_x.cross(d).normalized()
    rings = []
    for k in range(n_steps + 1):
        t = k / float(n_steps)
        c = v0.lerp(v1, t)
        ring = []
        for ox, oy in prof:
            pt = c + side_x * ox + side_y * oy
            ring.append(sub.verts.new(to_b(pt.x, pt.y, pt.z)))
        rings.append(ring)
    for k in range(n_steps):
        for i in range(4):
            j = (i + 1) % 4
            f = sub.faces.new((rings[k][i], rings[k + 1][i], rings[k + 1][j], rings[k][j]))
            f.smooth = True
    sub.faces.new(tuple(reversed(rings[0]))).smooth = True
    sub.faces.new(tuple(rings[-1])).smooth = True
    bmesh.ops.bevel(sub, geom=list(sub.edges), offset=min(rx, ry) * 0.28, segments=1, affect="EDGES")
    bmesh.ops.recalc_face_normals(sub, faces=sub.faces)
    _merge_bmesh(bm, sub, zone_tag)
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
    prof = (
        (0.50, 0.00),
        (0.36, 0.46),
        (0.12, 0.56),
        (-0.18, 0.44),
        (-0.50, 0.14),
        (-0.50, -0.06),
        (-0.18, -0.26),
        (0.12, -0.34),
        (0.36, -0.28),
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
    _merge_bmesh(bm, sub, zone_tag)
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
        yl = _deck_top_y(spec, stations, lx, lz, half_len)
        yc = _deck_top_y(spec, stations, cx, cz, half_len)
        yr = _deck_top_y(spec, stations, rx, rz, half_len)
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
    _merge_bmesh(bm, sub, zone_tag)
    sub.free()


def _build_lower_coachwork(spec: CarSpec, profile: dict) -> bpy.types.Object:
    """Loft sculpted lower coachwork (fenders, hood valley, door coves, beltline deck) + wheel wells."""
    stations = profile["stations"]
    half_len = (spec.length - 0.15) * 0.5
    n_u = 46
    ring_angles = [2.0 * math.pi * i / 36.0 for i in range(36)]
    n_ring = len(ring_angles)

    bm = bmesh.new()
    zone_layer = bm.faces.layers.int.new("uv_zone")
    crease_layer = bm.edges.layers.float.get("crease_edge") or bm.edges.layers.float.new("crease_edge")
    rings = []

    for si in range(n_u):
        u = -1.0 + 2.0 * (si / (n_u - 1))
        z_g = u * half_len
        params = _lower_deck_params(spec, stations, u, half_len)
        eff_hw, bot_y, deck_y, _, belt_y, _, _, sq, _, _, _, _ = params
        end_scale = 0.93 if (si == 0 or si == n_u - 1) else 1.0
        ring = []
        for ang in ring_angles:
            ey_raw = math.cos(ang)
            if ey_raw >= 0.0:
                ex = _signed_pow(math.sin(ang), 2.0 / sq)
                ey = _signed_pow(ey_raw, 2.0 / sq)
                x_g, y_g = _lower_upper_xy(spec, ex, ey, params)
            else:
                ex_b = _signed_pow(math.sin(ang), 2.0 / 4.8)
                ey_b = _signed_pow(ey_raw, 2.0 / 4.8)
                base_b = min(belt_y, deck_y) - 0.05
                y_g = base_b + (base_b - bot_y) * ey_b
                w_scale = 0.92 + 0.08 * (1.0 - abs(ey_b) ** 2.6)
                x_g = ex_b * eff_hw * w_scale
            ring.append(bm.verts.new(to_b(x_g * end_scale, y_g, z_g)))
        rings.append(ring)

    for si in range(n_u - 1):
        r0, r1 = rings[si], rings[si + 1]
        for ri in range(n_ring):
            rj = (ri + 1) % n_ring
            a_mid = 0.5 * (ring_angles[ri] + (ring_angles[rj] if rj > ri else 2.0 * math.pi))
            sym_a = a_mid if a_mid <= math.pi else (2.0 * math.pi - a_mid)
            f = bm.faces.new((r0[ri], r1[ri], r1[rj], r0[rj]))
            f.smooth = True
            f[zone_layer] = ZONE_LINER if sym_a >= 2.68 else ZONE_PAINT

    # Crease shoulder beltline & rocker character lines along longitudinal edge loops
    for si in range(n_u - 1):
        for ri in (4, 8, 13, 23, 28, 32):
            e = bm.edges.get((rings[si][ri], rings[si + 1][ri]))
            if e is not None:
                e[crease_layer] = 0.72

    # Crisp beveled front & rear fascia closure (low wedge chin at front so splitter sits flush underneath)
    s_rear = _sample_station(stations, -1.0)
    s_front = _sample_station(stations, 1.0)
    rc0 = to_b(0.0, 0.48 * s_rear["bottom_y"] + 0.52 * s_rear["top_y"], -half_len - 0.005)
    fc0 = to_b(0.0, s_front["bottom_y"] + 0.085, half_len + 0.022)
    rear_bevel = [bm.verts.new(v.co.lerp(rc0, 0.50)) for v in rings[0]]
    front_bevel = [bm.verts.new(v.co.lerp(fc0, 0.48) + Vector((0.0, -0.015, 0.0))) for v in rings[-1]]
    rear_center = bm.verts.new(rc0)
    front_center = bm.verts.new(fc0 + Vector((0.0, -0.022, 0.0)))
    for ri in range(n_ring):
        rj = (ri + 1) % n_ring
        for quad in (
            (rear_bevel[ri], rings[0][ri], rings[0][rj], rear_bevel[rj]),
            (rings[-1][ri], front_bevel[ri], front_bevel[rj], rings[-1][rj]),
        ):
            fq = bm.faces.new(quad)
            fq.smooth = True
            fq[zone_layer] = ZONE_PAINT
        fr = bm.faces.new((rear_center, rear_bevel[rj], rear_bevel[ri]))
        fr.smooth = True
        fr[zone_layer] = ZONE_PAINT
        ff = bm.faces.new((front_center, front_bevel[ri], front_bevel[rj]))
        ff.smooth = True
        ff[zone_layer] = ZONE_PAINT

    # Crease bumper perimeter rings so front/rear fascias hold sharp edges through SubD
    for ring in (rings[0], rings[-1]):
        for ri in range(n_ring):
            e = bm.edges.get((ring[ri], ring[(ri + 1) % n_ring]))
            if e is not None:
                e[crease_layer] = 0.85

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{spec.id}_Shell")
    bm.to_mesh(mesh)
    bm.free()

    obj = bpy.data.objects.new(f"{spec.id}_Shell", mesh)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj

    subsurf = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    subsurf.levels = 1
    subsurf.render_levels = 1
    bpy.ops.object.modifier_apply(modifier=subsurf.name)

    # Boolean carve crisp cylindrical wheel arches + dark wheelhouse liners
    for idx, (hx, hy, hz) in enumerate(WHEEL_HUBS_GLTF):
        cbm = bmesh.new()
        c_zone = cbm.faces.layers.int.new("uv_zone")
        bmesh.ops.create_cone(
            cbm, cap_ends=True, cap_tris=True, segments=40, radius1=0.390, radius2=0.390, depth=0.52
        )
        for f in cbm.faces:
            f.smooth = True
            f[c_zone] = ZONE_LINER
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


def _build_greenhouse_and_interior(bm: bmesh.types.BMesh, spec: CarSpec, profile: dict) -> None:
    """Build sleek dome-conforming smoked glass canopy, flush A/B/C pillars, arched roof cap, and interior."""
    stations = profile["stations"]
    half_len = (spec.length - 0.15) * 0.5
    u_rear, u_front, base_belt_y, spec_roof_w = spec.canopy
    gh_w_frac = float(profile.get("greenhouse_hw_frac", spec_roof_w))
    is_four_door = "four_door" in spec.features
    is_spyder = "targa_rollbar" in spec.features

    z_front_base = u_front * half_len
    z_rear_base = u_rear * half_len
    mid_u = 0.5 * (u_rear + u_front)
    mid_st = _sample_station(stations, mid_u)
    roof_top_y = min(0.802, max(0.56, mid_st["top_y"]))
    base_hw_mid = mid_st["half_width"] * min(0.85, gh_w_frac + 0.15)
    roof_hw_mid = mid_st["half_width"] * min(0.68, gh_w_frac)

    def _canopy_profile_at(frac: float) -> tuple[float, float, float, float, float]:
        z0 = z_rear_base if not is_spyder else -0.10
        z_g = z0 + (z_front_base - z0) * frac
        st = _sample_station(stations, z_g / max(1e-5, half_len))
        long_taper = 1.0 - ((0.14 if is_four_door else 0.24) * ((2.0 * frac - 1.0) ** 2))
        hw_bot = min(st["half_width"] * 0.87, base_hw_mid * long_taper)
        y_bot = st.get("belt_y", base_belt_y) - 0.035
        # Sleek fastback roofline plateau peaking softly in middle 42% (longer for 4-door EV sedan)
        p_s = 0.28 if is_four_door else 0.36
        p_e = 0.70 if is_four_door else 0.62
        win_slope = _smoothstep(0.0, p_s, frac) * (1.0 - _smoothstep(p_e, 1.0, frac))
        y_roof = y_bot + 0.045 + (roof_top_y - y_bot - 0.04) * (0.22 + 0.78 * win_slope)
        if is_spyder:
            y_roof = min(roof_top_y - 0.03, y_bot + 0.05 + 0.28 * (1.0 - abs(frac - 0.48)))
        return z_g, hw_bot, roof_hw_mid * long_taper, y_bot, y_roof

    def _canopy_surface_pt(frac: float, t_x: float) -> tuple[float, float, float]:
        z_g, hw_bot, _, y_bot, y_roof = _canopy_profile_at(frac)
        # Smooth tumblehome inward lean from beltline toward roof edge
        arch_h = max(0.0, 1.0 - (abs(t_x) ** 2.6)) ** 0.50
        y_g = y_bot + (y_roof - y_bot) * arch_h
        tumble = 1.0 - 0.19 * arch_h
        x_g = math.copysign(abs(t_x) ** 0.90, t_x) * hw_bot * tumble
        return x_g, y_g, z_g

    # 1. Tumbled-in Smoked Glass Canopy Dome
    glass_bm = bmesh.new()
    n_k = 16
    n_arc = 17
    g_rings = []
    for k in range(n_k + 1):
        frac = k / float(n_k)
        _, _, _, y_bot, _ = _canopy_profile_at(frac)
        ring = []
        for ai in range(n_arc):
            t_x = -1.0 + 2.0 * (ai / float(n_arc - 1))
            xg, yg, zg = _canopy_surface_pt(frac, t_x)
            ring.append(glass_bm.verts.new(to_b(xg, yg, zg)))
        ring.append(glass_bm.verts.new(to_b(0.0, y_bot - 0.02, zg)))
        g_rings.append(ring)

    n_pts = len(g_rings[0])
    for ri in range(len(g_rings) - 1):
        for ai in range(n_pts):
            aj = (ai + 1) % n_pts
            f = glass_bm.faces.new((g_rings[ri][ai], g_rings[ri + 1][ai], g_rings[ri + 1][aj], g_rings[ri][aj]))
            f.smooth = True
    glass_bm.faces.new(tuple(reversed(g_rings[0]))).smooth = True
    glass_bm.faces.new(tuple(g_rings[-1])).smooth = True
    bmesh.ops.recalc_face_normals(glass_bm, faces=glass_bm.faces)
    _merge_bmesh(bm, glass_bm, ZONE_GLASS)
    glass_bm.free()

    # 2. Dome-Conforming Arched Roof Skin + Flush Curved A/B/C Pillars (ZERO floating roof gap!)
    def _add_curved_pillar(frac_list: list[float], tx_list: list[float], rx: float, ry: float, zone_tag: int) -> None:
        for i in range(len(frac_list) - 1):
            p0 = _canopy_surface_pt(frac_list[i], tx_list[i])
            p1 = _canopy_surface_pt(frac_list[i + 1], tx_list[i + 1])
            _add_tube_beam(bm, (p0[0], p0[1] + 0.004, p0[2]), (p1[0], p1[1] + 0.004, p1[2]), rx, ry, zone_tag, n_steps=2)

    # Windshield base cowl seal
    cowl_pts = [_canopy_surface_pt(0.97, -0.92 + 1.84 * (i / 6.0)) for i in range(7)]
    for i in range(6):
        _add_tube_beam(bm, cowl_pts[i], cowl_pts[i + 1], 0.016, 0.018, ZONE_PILLAR, n_steps=1)

    if not is_spyder:
        # Curved flush Roof Cap following exact top of canopy dome (frac 0.30..0.68, t_x -0.62..+0.62)
        roof_bm = bmesh.new()
        r_fracs = [0.28 + 0.40 * (k / 7.0) for k in range(8)]
        r_txs = [-0.62 + 1.24 * (a / 8.0) for a in range(9)]
        roof_zone = ZONE_PAINT if spec.id in ("coral_arrow", "bugatti_veyron") else ZONE_CARBON
        top_grid = []
        bot_grid = []
        for fr in r_fracs:
            row_t, row_b = [], []
            for tx in r_txs:
                xg, yg, zg = _canopy_surface_pt(fr, tx)
                row_t.append(roof_bm.verts.new(to_b(xg * 1.01, yg + 0.010, zg)))
                row_b.append(roof_bm.verts.new(to_b(xg * 0.99, yg - 0.008, zg)))
            top_grid.append(row_t)
            bot_grid.append(row_b)
        nr, nc = len(r_fracs), len(r_txs)
        for ri in range(nr - 1):
            for ci in range(nc - 1):
                roof_bm.faces.new((top_grid[ri][ci], top_grid[ri + 1][ci], top_grid[ri + 1][ci + 1], top_grid[ri][ci + 1])).smooth = True
                roof_bm.faces.new((bot_grid[ri][ci], bot_grid[ri][ci + 1], bot_grid[ri + 1][ci + 1], bot_grid[ri + 1][ci])).smooth = True
        for ci in range(nc - 1):
            roof_bm.faces.new((bot_grid[0][ci], top_grid[0][ci], top_grid[0][ci + 1], bot_grid[0][ci + 1])).smooth = True
            roof_bm.faces.new((top_grid[-1][ci], bot_grid[-1][ci], bot_grid[-1][ci + 1], top_grid[-1][ci + 1])).smooth = True
        for ri in range(nr - 1):
            roof_bm.faces.new((top_grid[ri][0], bot_grid[ri][0], bot_grid[ri + 1][0], top_grid[ri + 1][0])).smooth = True
            roof_bm.faces.new((bot_grid[ri][-1], top_grid[ri][-1], top_grid[ri + 1][-1], bot_grid[ri + 1][-1])).smooth = True
        bmesh.ops.recalc_face_normals(roof_bm, faces=roof_bm.faces)
        _merge_bmesh(bm, roof_bm, roof_zone)
        roof_bm.free()

        # Curved A-pillars, side rails, B-pillars, C-pillars flush along canopy curve!
        for sx in (-1.0, 1.0):
            # A-pillar (bottom corner of windshield -> front corner of roof)
            _add_curved_pillar([0.97, 0.87, 0.77, 0.67], [sx * 0.92, sx * 0.82, sx * 0.72, sx * 0.62], 0.022, 0.018, ZONE_PILLAR)
            # Side roof cantrail
            _add_curved_pillar([0.67, 0.54, 0.41, 0.28], [sx * 0.62, sx * 0.63, sx * 0.63, sx * 0.62], 0.022, 0.016, ZONE_PILLAR)
            # C-pillar sweeping smoothly along rear quarter glass
            c_zone = ZONE_PILLAR if spec.id in ("xiaomi_su7_ultra", "koenigsegg_jesko") else ZONE_PAINT
            _add_curved_pillar([0.28, 0.19, 0.10, 0.02], [sx * 0.62, sx * 0.72, sx * 0.82, sx * 0.91], 0.028, 0.020, c_zone)
            # B-pillar vertical divider hugging side window curve
            b_frac = 0.48 if is_four_door else 0.44
            b_rx = 0.024 if is_four_door else 0.015
            _add_curved_pillar([b_frac, b_frac - 0.01, b_frac - 0.02], [sx * 0.96, sx * 0.80, sx * 0.63], b_rx, 0.014, ZONE_PILLAR)

        # SU7 Ultra roof LiDAR sensor pod cleanly flush on windshield header (<= 0.812 max_y)
        if spec.id == "xiaomi_su7_ultra":
            lx, ly, lz = _canopy_surface_pt(0.68, 0.0)
            lidar_y = min(0.794, ly + 0.010)
            _add_beveled_box(bm, (0.0, lidar_y, lz + 0.01), (0.082, 0.012, 0.048), ZONE_PILLAR, rot_x_deg=-8.0, taper_z=0.70, bevel_frac=0.38)
            _add_beveled_box(bm, (0.0, lidar_y - 0.001, lz + 0.046), (0.058, 0.008, 0.015), ZONE_GLASS, bevel_frac=0.20)
    else:
        # Open Spyder Cockpit (Porsche 918): Twin Alcantara Sport Bucket Seats, Dash, Steering Wheel, Twin Targa Nacelles
        for sx in (-1.0, 1.0):
            _add_curved_pillar([0.96, 0.72, 0.45, 0.18], [sx * 0.90, sx * 0.82, sx * 0.74, sx * 0.66], 0.020, 0.016, ZONE_PILLAR)
        for sx in (-0.30, 0.30):
            _add_beveled_box(bm, (sx, base_belt_y - 0.02, -0.34), (0.14, 0.16, 0.06), ZONE_INTERIOR, rot_x_deg=-18.0, bevel_frac=0.28)
            _add_beveled_box(bm, (sx, base_belt_y + 0.14, -0.40), (0.085, 0.075, 0.045), ZONE_INTERIOR, bevel_frac=0.32)
            _add_beveled_box(bm, (sx, base_belt_y + 0.14, -0.58), (0.12, 0.08, 0.24), ZONE_PAINT, taper_z=0.65, bevel_frac=0.35)
            _add_beveled_box(bm, (sx, base_belt_y + 0.16, -0.52), (0.065, 0.065, 0.045), ZONE_SECONDARY, bevel_frac=0.30)
        _add_beveled_box(bm, (0.0, base_belt_y - 0.04, 0.34), (base_hw_mid * 0.72, 0.07, 0.14), ZONE_INTERIOR, bevel_frac=0.25)
        _add_cyl(bm, (0.30, base_belt_y + 0.04, 0.18), 0.11, 0.11, 0.024, 20, "Z", ZONE_INTERIOR, rot_x_deg=-18.0)

    # 3. Rear Mid-Engine Louvered Bay (LaFerrari, Aventador SVJ, McLaren P1, Koenigsegg Jesko)
    if spec.id in ("laferrari", "lambo_aventador_svj", "mclaren_p1", "koenigsegg_jesko"):
        z_bay = 0.5 * (z_rear_base + (-half_len + 0.42))
        hz_bay = max(0.18, 0.5 * (z_rear_base - (-half_len + 0.42)))
        bay_y = _deck_top_y(spec, stations, 0.0, z_bay, half_len) + 0.008
        _add_beveled_box(bm, (0.0, bay_y, z_bay), (0.30, 0.016, hz_bay), ZONE_GLASS, taper_z=0.72, bevel_frac=0.25)
        for li in range(4):
            lz = z_bay - hz_bay * 0.55 + (li / 3.0) * (hz_bay * 1.1)
            ly = _deck_top_y(spec, stations, 0.0, lz, half_len) + 0.016
            _add_beveled_box(bm, (0.0, ly, lz), (0.24 - li * 0.02, 0.009, 0.020), ZONE_CARBON, rot_x_deg=14.0, bevel_frac=0.20)


def _build_front_fascia_and_lamps(bm: bmesh.types.BMesh, spec: CarSpec, profile: dict) -> None:
    """Build recessed front radiator honeycomb intakes, hood air vents & car-specific 3D LED headlamps."""
    stations = profile["stations"]
    half_len = (spec.length - 0.15) * 0.5
    front_hw, front_bot, front_top, _ = (
        _sample_station(stations, 0.90)["half_width"],
        _sample_station(stations, 0.90)["bottom_y"],
        _sample_station(stations, 0.90)["top_y"],
        0,
    )
    nose_st = _sample_station(stations, 0.98)
    nose_hw, nose_bot, nose_top = nose_st["half_width"], nose_st["bottom_y"], nose_st["top_y"]

    # 1. Recessed Front Splitter + Dual/Triple Honeycomb Air Intakes
    split_z0 = max(1.55, half_len - 0.50)
    split_z1 = half_len + (0.044 if "large_splitter" in spec.features else 0.028)
    sub = bmesh.new()
    s_rings = []
    for k in range(11):
        frac = k / 10.0
        sz = split_z0 + (split_z1 - split_z0) * frac
        shw = _sample_station(stations, min(1.0, sz / max(1e-5, half_len)))["half_width"]
        sbot = _sample_station(stations, min(1.0, sz / max(1e-5, half_len)))["bottom_y"]
        w = shw * (0.66 - 0.10 * frac)
        y_lo = max(-0.395, sbot + 0.014)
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
    _merge_bmesh(bm, sub, ZONE_CARBON)
    sub.free()

    # Full-width unified lower bumper valance & recessed honeycomb intakes cleanly seated above carbon splitter
    dam_z = half_len - 0.045
    dam_y = max(-0.28, nose_bot + 0.092)
    if "horseshoe_grille" in spec.features:
        _add_beveled_box(bm, (0.0, dam_y + 0.025, half_len + 0.008), (nose_hw * 0.68, 0.052, 0.045), ZONE_LINER, taper_z=0.84, bevel_frac=0.22)
        _add_beveled_box(bm, (0.0, dam_y + 0.040, half_len + 0.022), (0.20, 0.095, 0.020), ZONE_CHROME, taper_z=0.92, bevel_frac=0.30)
        _add_beveled_box(bm, (0.0, dam_y + 0.040, half_len + 0.028), (0.168, 0.078, 0.014), ZONE_GRILLE, taper_z=0.92, bevel_frac=0.22)
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * nose_hw * 0.46, dam_y + 0.018, half_len + 0.002), (0.145, 0.040, 0.022), ZONE_GRILLE, rot_y_deg=-sx * 16.0, bevel_frac=0.18)
    else:
        _add_beveled_box(bm, (0.0, dam_y + 0.012, half_len - 0.006), (nose_hw * 0.66, 0.048, 0.048), ZONE_LINER, taper_z=0.82, bevel_frac=0.22)
        _add_beveled_box(bm, (0.0, dam_y + 0.014, half_len + 0.020), (nose_hw * 0.36, 0.036, 0.020), ZONE_GRILLE, bevel_frac=0.18)
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * nose_hw * 0.46, dam_y + 0.014, half_len + 0.006), (0.140, 0.036, 0.020), ZONE_GRILLE, rot_y_deg=-sx * 18.0, bevel_frac=0.18)
            _add_beveled_box(bm, (sx * nose_hw * 0.28, dam_y + 0.014, half_len + 0.022), (0.012, 0.042, 0.022), ZONE_CARBON)

    if "nose_splitter_vane" in spec.features:
        _add_beveled_box(bm, (0.0, dam_y + 0.022, half_len + 0.026), (0.036, 0.056, 0.024), ZONE_PAINT, taper_z=0.80, bevel_frac=0.22)

    if "front_canards" in spec.features:
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * (front_hw * 0.78), front_bot + 0.14, half_len - 0.22), (0.046, 0.010, 0.11), ZONE_CARBON, rot_y_deg=-sx * 16.0, rot_x_deg=12.0)

    # 2. Hood Air Extractor Vents / Ducts (LaFerrari S-duct, SU7 Ultra twin ducts, P1 nostril vents)
    if spec.id == "laferrari":
        hy = _deck_top_y(spec, stations, 0.0, half_len - 0.62, half_len) + 0.005
        _add_beveled_box(bm, (0.0, hy, half_len - 0.62), (0.24, 0.012, 0.10), ZONE_LINER, rot_x_deg=-12.0, bevel_frac=0.22)
        _add_beveled_box(bm, (0.0, hy + 0.012, half_len - 0.56), (0.21, 0.005, 0.028), ZONE_CARBON, rot_x_deg=-12.0)
    elif spec.id in ("xiaomi_su7_ultra", "koenigsegg_jesko", "mclaren_p1"):
        for sx in (-0.23, 0.23):
            hz = half_len - 0.66
            hy = _deck_top_y(spec, stations, sx, hz, half_len) + 0.005
            _add_beveled_box(bm, (sx, hy, hz), (0.105, 0.012, 0.13), ZONE_LINER, rot_x_deg=-12.0, bevel_frac=0.25)
            _add_beveled_box(bm, (sx, hy + 0.010, hz), (0.090, 0.006, 0.11), ZONE_GRILLE, rot_x_deg=-12.0)

    # 3. Car-Specific 3D Headlamp Housings + Bright Proud Glowing LED DRLs on Front Fender Corners!
    hl_z = half_len - 0.28
    hl_hw = _sample_station(stations, hl_z / max(1e-5, half_len))["half_width"]
    for sx in (-1.0, 1.0):
        hx = sx * hl_hw * 0.72
        hy = _deck_top_y(spec, stations, hx, hl_z, half_len) + 0.003
        yaw = -sx * 16.0

        if spec.headlight_style == "droop_slit":
            _add_beveled_box(bm, (hx, hy, hl_z), (0.078, 0.014, 0.195), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-18.0, bevel_frac=0.30)
            _add_beveled_box(bm, (hx, hy + 0.016, hl_z), (0.026, 0.007, 0.175), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-18.0)
            _add_cyl(bm, (hx, hy + 0.016, hl_z + 0.060), 0.018, 0.018, 0.016, 16, "Z", ZONE_CHROME)
        elif spec.headlight_style == "water_drop":
            _add_beveled_box(bm, (hx, hy - 0.002, hl_z + 0.04), (0.118, 0.018, 0.090), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-16.0, bevel_frac=0.32)
            _add_beveled_box(bm, (hx, hy + 0.017, hl_z + 0.056), (0.104, 0.007, 0.036), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-16.0)
            _add_beveled_box(bm, (hx, hy + 0.004, hl_z + 0.068), (0.096, 0.007, 0.032), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-16.0)
            for ox in (-0.028, 0.028):
                _add_beveled_box(bm, (hx + ox, hy + 0.018, hl_z + 0.060), (0.012, 0.008, 0.020), ZONE_CHROME)
        elif spec.headlight_style == "y_shape":
            _add_beveled_box(bm, (hx, hy, hl_z + 0.02), (0.098, 0.016, 0.135), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-16.0)
            _add_beveled_box(bm, (hx, hy + 0.017, hl_z + 0.02), (0.024, 0.007, 0.120), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-16.0)
            _add_beveled_box(bm, (hx + sx * 0.028, hy + 0.018, hl_z + 0.04), (0.050, 0.007, 0.018), ZONE_HEADLIGHT, rot_y_deg=yaw + sx * 30.0, rot_x_deg=-16.0)
        elif spec.headlight_style == "quad_round":
            _add_beveled_box(bm, (hx, hy, hl_z + 0.05), (0.112, 0.018, 0.062), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-12.0)
            for ox in (-0.034, 0.034):
                _add_cyl(bm, (hx + ox, hy + 0.014, hl_z + 0.068), 0.021, 0.021, 0.018, 18, "Z", ZONE_CHROME)
                _add_cyl(bm, (hx + ox, hy + 0.018, hl_z + 0.075), 0.014, 0.014, 0.014, 16, "Z", ZONE_HEADLIGHT)
        elif spec.headlight_style == "x_bar":
            _add_beveled_box(bm, (hx, hy, hl_z), (0.098, 0.018, 0.155), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-15.0)
            _add_beveled_box(bm, (hx + sx * 0.012, hy + 0.019, hl_z), (0.028, 0.008, 0.145), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-15.0)
        elif spec.headlight_style == "quad_led":
            _add_beveled_box(bm, (hx, hy, hl_z), (0.092, 0.016, 0.125), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-16.0, bevel_frac=0.36)
            for dx, dz in ((-0.024, 0.026), (0.024, 0.026), (-0.024, -0.024), (0.024, -0.024)):
                _add_cyl(bm, (hx + dx, hy + 0.018, hl_z + dz), 0.012, 0.012, 0.018, 14, "Z", ZONE_HEADLIGHT)
        elif spec.headlight_style == "boomerang":
            _add_beveled_box(bm, (hx, hy, hl_z + 0.01), (0.105, 0.016, 0.125), ZONE_CARBON, rot_y_deg=yaw, rot_x_deg=-14.0)
            _add_beveled_box(bm, (hx, hy + 0.017, hl_z + 0.01), (0.026, 0.008, 0.11), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-14.0)
        else:
            _add_beveled_box(bm, (hx, hy, hl_z), (0.088, 0.016, 0.145), ZONE_LINER, rot_y_deg=yaw, rot_x_deg=-15.0)
            _add_beveled_box(bm, (hx, hy + 0.017, hl_z), (0.024, 0.008, 0.13), ZONE_HEADLIGHT, rot_y_deg=yaw, rot_x_deg=-15.0)


def _build_rear_fascia_and_aero(bm: bmesh.types.BMesh, spec: CarSpec, profile: dict) -> None:
    """Build rocker skirts, side intake grilles, rear honeycomb fascia, iconic taillights, exhausts & aero wings."""
    stations = profile["stations"]
    half_len = (spec.length - 0.15) * 0.5
    mid_hw = _sample_station(stations, 0.0)["half_width"]
    rear_st = _sample_station(stations, -0.88)
    rear_hw, deck_y = rear_st["half_width"], rear_st["top_y"]
    tail_st = _sample_station(stations, -0.97)
    tail_hw, tail_bot, tail_top = tail_st["half_width"], tail_st["bottom_y"], tail_st["top_y"]
    u_rear, _, belt_y, _ = spec.canopy

    # 1. Rocker Side Skirts + Carved Side Intake Scoops + Honeycomb Mesh
    for sx in (-1.0, 1.0):
        sk_sub = bmesh.new()
        sk_rings = []
        for k in range(8):
            sz = -0.84 + 1.68 * (k / 7.0)
            lst = _sample_station(stations, sz / max(1e-5, half_len))
            lhw, lbot = lst["half_width"], lst["bottom_y"]
            x_in, x_out = sx * lhw * 0.56, sx * lhw * 0.90
            y_lo, y_hi = max(-0.395, lbot + 0.024), lbot + 0.086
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
        _merge_bmesh(bm, sk_sub, ZONE_CARBON)
        sk_sub.free()

        # Side intake cavity + honeycomb grille behind door waist (flush/proud of scalloped door flank)
        if "four_door" not in spec.features:
            sc_hw = min(0.945, _lower_deck_params(spec, stations, -0.52 / max(1e-5, half_len), half_len)[0])
            _add_beveled_box(bm, (sx * (sc_hw + 0.004), 0.02, -0.52), (0.022, 0.120, 0.130), ZONE_LINER, rot_y_deg=sx * 8.0, bevel_frac=0.22)
            _add_beveled_box(bm, (sx * (sc_hw + 0.010), 0.02, -0.54), (0.014, 0.100, 0.100), ZONE_GRILLE, rot_y_deg=sx * 9.0, bevel_frac=0.15)
        if "side_blades" in spec.features:
            _add_beveled_box(bm, (sx * (mid_hw * 0.88), -0.08, -0.34), (0.016, 0.14, 0.28), ZONE_CARBON, rot_y_deg=sx * 6.0)
        elif "c_side_line" in spec.features:
            _add_beveled_box(bm, (sx * (mid_hw * 0.88), 0.12, -0.22), (0.014, 0.026, 0.30), ZONE_CHROME, rot_x_deg=-8.0)
            _add_beveled_box(bm, (sx * (mid_hw * 0.89), -0.02, -0.52), (0.014, 0.15, 0.028), ZONE_CHROME)
            _add_beveled_box(bm, (sx * (mid_hw * 0.86), -0.15, -0.24), (0.014, 0.026, 0.28), ZONE_CHROME)

    # 2. Rear Kamm-Tail Recessed Honeycomb Heat Grille + Center Spine + Diffuser Strakes
    tl_z = -half_len - 0.005
    tl_y = tail_top - 0.048
    _add_beveled_box(bm, (0.0, tl_y - 0.025, tl_z + 0.012), (tail_hw * 0.82, 0.068, 0.022), ZONE_LINER, bevel_frac=0.22)
    _add_beveled_box(bm, (0.0, tl_y - 0.032, tl_z + 0.006), (tail_hw * 0.72, 0.052, 0.016), ZONE_GRILLE, bevel_frac=0.15)
    if spec.id == "laferrari":
        # Signature crimson vertical spine + low F1 rain lamp
        _add_beveled_box(bm, (0.0, tl_y - 0.075, tl_z - 0.004), (0.048, 0.095, 0.026), ZONE_PAINT, bevel_frac=0.25)
        _add_beveled_box(bm, (0.0, tail_bot + 0.065, tl_z - 0.012), (0.028, 0.024, 0.014), ZONE_TAILLIGHT)

    dz0, dz1 = -half_len + 0.04, -half_len + 0.30
    diff_z = 0.5 * (dz0 + dz1)
    diff_top, diff_bot = tail_bot + 0.048, max(-0.405, tail_bot - 0.002)
    diff_cy = 0.5 * (diff_top + diff_bot)
    diff_hy = max(0.012, 0.5 * (diff_top - diff_bot))
    _add_beveled_box(bm, (0.0, diff_cy, diff_z), (tail_hw * 0.68, diff_hy, 0.5 * (dz1 - dz0)), ZONE_CARBON)
    fin_count = 6 if "wide_diffuser" in spec.features else 4
    fin_hy = min(0.026, diff_hy + 0.006)
    fin_cy = max(-0.398 + fin_hy, tail_bot + 0.016)
    for i in range(fin_count):
        fx = -tail_hw * 0.52 + (2.0 * tail_hw * 0.52) * (i / max(1, fin_count - 1))
        _add_beveled_box(bm, (fx, fin_cy, diff_z), (0.011, fin_hy, 0.12), ZONE_CARBON)

    # 3. Iconic 3D Taillight Clusters (distinct per car!)
    if spec.taillight_style in ("bar", "aero_bar", "boomerang_arc", "split_sedan"):
        _add_beveled_box(bm, (0.0, tl_y, tl_z - 0.005), (tail_hw * 0.76, 0.014, 0.016), ZONE_TAILLIGHT)
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * tail_hw * 0.68, tl_y + 0.014, tl_z - 0.005), (0.12, 0.012, 0.016), ZONE_TAILLIGHT, rot_y_deg=sx * 8.0)
    elif spec.taillight_style == "quad_round":
        # LaFerrari signature recessed circular ring tail lamps + inner chrome bezel
        for sx in (-1.0, 1.0):
            _add_cyl(bm, (sx * tail_hw * 0.64, tl_y, tl_z - 0.004), 0.062, 0.062, 0.022, 24, "Z", ZONE_LINER)
            _add_cyl(bm, (sx * tail_hw * 0.64, tl_y, tl_z - 0.009), 0.052, 0.052, 0.018, 24, "Z", ZONE_TAILLIGHT)
            _add_cyl(bm, (sx * tail_hw * 0.64, tl_y, tl_z - 0.013), 0.030, 0.030, 0.016, 20, "Z", ZONE_LINER)
    elif spec.taillight_style == "y_hex":
        for sx in (-1.0, 1.0):
            cx = sx * tail_hw * 0.58
            for dy in (-0.016, 0.0, 0.016):
                _add_beveled_box(bm, (cx, tl_y + dy * 0.5, tl_z - 0.005), (0.12, 0.008, 0.014), ZONE_TAILLIGHT, rot_z_deg=sx * dy * 400.0)
    else:
        for sx in (-1.0, 1.0):
            _add_beveled_box(bm, (sx * tail_hw * 0.58, tl_y, tl_z - 0.005), (0.17, 0.018, 0.016), ZONE_TAILLIGHT, rot_y_deg=sx * 8.0)

    # 4. Machined Titanium Exhaust Tips
    ex_z = -half_len - 0.006
    ex_y = tail_bot + 0.095
    if spec.exhaust_type in ("quad_outer", "quad_round"):
        for sx in (-1.0, 1.0):
            for ox in (0.42, 0.55):
                _add_cyl(bm, (sx * ox, ex_y, ex_z), 0.040, 0.040, 0.08, 20, "Z", ZONE_CHROME)
                _add_cyl(bm, (sx * ox, ex_y, ex_z - 0.012), 0.028, 0.028, 0.08, 16, "Z", ZONE_LINER)
    elif spec.exhaust_type == "high_center_hex":
        _add_beveled_box(bm, (0.0, ex_y + 0.085, ex_z), (0.135, 0.056, 0.052), ZONE_CHROME)
        _add_beveled_box(bm, (0.0, ex_y + 0.085, ex_z - 0.012), (0.11, 0.038, 0.048), ZONE_LINER)
    elif spec.exhaust_type == "center_mono":
        _add_cyl(bm, (0.0, ex_y + 0.035, ex_z), 0.070, 0.070, 0.08, 24, "Z", ZONE_CHROME)
        _add_cyl(bm, (0.0, ex_y + 0.035, ex_z - 0.012), 0.054, 0.054, 0.08, 20, "Z", ZONE_LINER)
    elif spec.exhaust_type == "dual_oval":
        for sx in (-0.34, 0.34):
            _add_cyl(bm, (sx, ex_y + 0.025, ex_z), 0.050, 0.050, 0.08, 20, "Z", ZONE_CHROME)
            _add_cyl(bm, (sx, ex_y + 0.025, ex_z - 0.012), 0.038, 0.038, 0.08, 16, "Z", ZONE_LINER)
    elif spec.exhaust_type == "top_exit":
        for sx in (-0.16, 0.16):
            ty = _deck_top_y(spec, stations, sx, -1.02, half_len)
            _add_cyl(bm, (sx, ty + 0.008, -1.02), 0.044, 0.044, 0.028, 20, "Y", ZONE_CHROME)
            _add_cyl(bm, (sx, ty + 0.012, -1.02), 0.032, 0.032, 0.028, 16, "Y", ZONE_LINER)

    # 5. Cambered Airfoil Rear Wing + Pylons + Beveled Endplates (strictly max_y <= 0.805)
    wing_z = -half_len + 0.18
    wing_deck_y = _sample_station(stations, wing_z / max(1e-5, half_len))["top_y"]
    wing_y = min(0.75, max(deck_y, wing_deck_y) + 0.21)
    w_span = rear_hw * 0.92
    strut_bot = wing_deck_y - 0.03
    if spec.wing_type == "twin_blade":
        _add_airfoil_wing(bm, (0.0, wing_y, wing_z), w_span, 0.26, 0.034, -8.0, 0.02, -0.03, ZONE_CARBON)
        _add_airfoil_wing(bm, (0.0, wing_y + 0.046, wing_z - 0.04), w_span * 0.92, 0.16, 0.026, -14.0, 0.02, -0.02, ZONE_CARBON)
        for sx in (-0.38, 0.38):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.02), (0.016, 0.5 * (wing_y - strut_bot) + 0.01, 0.065), ZONE_CARBON)
        for sx in (-w_span, w_span):
            _add_beveled_box(bm, (sx, wing_y + 0.01, wing_z), (0.013, 0.075, 0.16), ZONE_CARBON)
    elif spec.wing_type == "swan_neck":
        sy = min(0.78, max(deck_y, wing_deck_y) + 0.25)
        _add_airfoil_wing(bm, (0.0, sy, wing_z - 0.02), w_span * 1.00, 0.29, 0.038, -10.0, 0.025, -0.05, ZONE_CARBON)
        for sx in (-w_span * 0.99, w_span * 0.99):
            _add_beveled_box(bm, (sx, sy - 0.01, wing_z - 0.02), (0.014, 0.082, 0.18), ZONE_SECONDARY if spec.id != "koenigsegg_jesko" else ZONE_CARBON)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + sy) + 0.01, wing_z + 0.05), (0.018, 0.5 * (sy - strut_bot) + 0.02, 0.075), ZONE_CARBON, rot_x_deg=15.0)
    elif spec.wing_type == "pylon":
        py = min(0.75, wing_y + 0.02)
        _add_airfoil_wing(bm, (0.0, py, wing_z), w_span * 0.96, 0.27, 0.034, -9.0, 0.02, -0.03, ZONE_CARBON)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + py), wing_z + 0.02), (0.018, 0.5 * (py - strut_bot) + 0.01, 0.075), ZONE_CARBON)
        for sx in (-w_span * 0.96, w_span * 0.96):
            _add_beveled_box(bm, (sx, py - 0.01, wing_z), (0.013, 0.08, 0.17), ZONE_CARBON)
    elif spec.wing_type == "active_high":
        _add_airfoil_wing(bm, (0.0, wing_y, wing_z + 0.02), w_span * 0.90, 0.26, 0.034, -12.0, 0.025, -0.04, ZONE_CARBON)
        for sx in (-0.36, 0.36):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + wing_y), wing_z + 0.04), (0.020, 0.5 * (wing_y - strut_bot) + 0.01, 0.06), ZONE_CARBON)
    else:
        ly = wing_deck_y + 0.055
        _add_airfoil_wing(bm, (0.0, ly, wing_z + 0.05), rear_hw * 0.80, 0.23, 0.030, -8.0, 0.01, -0.02, ZONE_CARBON)
        for sx in (-0.34, 0.34):
            _add_beveled_box(bm, (sx, 0.5 * (strut_bot + ly), wing_z + 0.06), (0.018, 0.5 * (ly - strut_bot) + 0.01, 0.045), ZONE_CARBON)

    # 6. Sculpted Teardrop Side Mirrors (strictly inside |x| <= 0.99)
    mirror_z = 0.52
    mirror_st = _sample_station(stations, mirror_z / max(1e-5, half_len))
    mirror_y = mirror_st.get("belt_y", belt_y) + 0.055
    for sx in (-1.0, 1.0):
        mx = sx * min(0.945, mirror_st["half_width"] * 0.89 + 0.048)
        _add_beveled_box(bm, (mx - sx * 0.04, mirror_y - 0.015, mirror_z), (0.048, 0.012, 0.018), ZONE_PILLAR, rot_y_deg=-sx * 16.0)
        m_zone = ZONE_CARBON if spec.id in ("laferrari", "koenigsegg_jesko", "mclaren_p1", "xiaomi_su7_ultra") else ZONE_PAINT
        _add_beveled_box(bm, (mx, mirror_y, mirror_z - 0.01), (0.052, 0.028, 0.048), m_zone, rot_y_deg=-sx * 10.0, taper_z=0.72, bevel_frac=0.35)

    # 7. Car-specific Superstructure Trim (LaFerrari flying buttresses, Veyron scoops, U9 dorsal fin)
    if "flying_buttress" in spec.features:
        z_start, z_end = u_rear * half_len + 0.06, -half_len + 0.52
        roof_hw_r = _sample_station(stations, u_rear)["half_width"] * spec.canopy[3] * 0.92
        deck_hw_r = _sample_station(stations, z_end / max(1e-5, half_len))["half_width"] * 0.62
        for sx in (-1.0, 1.0):
            fb_path = [(sx * (roof_hw_r + (deck_hw_r - roof_hw_r) * (k / 7.0)), z_start + (z_end - z_start) * (k / 7.0)) for k in range(8)]
            _add_conforming_strip(bm, spec, stations, half_len, fb_path, [0.028] * 8, -0.004, 0.042, ZONE_PAINT)
    if "twin_roof_scoops" in spec.features:
        for sx in (-0.13, 0.13):
            ry = _canopy_roof_y(spec, stations, -0.08, half_len)
            _add_beveled_box(bm, (sx, ry - 0.004, -0.08), (0.042, 0.018, 0.16), ZONE_CHROME, bevel_frac=0.35)
    if "ev_fin" in spec.features:
        fin_path = [(0.0, -0.52 + 0.22 * (k / 5.0)) for k in range(6)]
        _add_conforming_strip(bm, spec, stations, half_len, fin_path, [0.012] * 6, -0.003, 0.032, ZONE_CARBON)


def _assign_atlas_uvs(obj: bpy.types.Object, spec: CarSpec, profile: dict) -> None:
    """Map coated bodywork cleanly into pure-albedo metallic paint map (no photo seams!) and right-half swatches."""
    mesh = obj.data
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    zone_layer = bm.faces.layers.int.get("uv_zone")

    half_len = (spec.length - 0.15) * 0.5
    max_hw = max(0.75, spec.max_half_width)

    for f in bm.faces:
        tag = f[zone_layer] if zone_layer is not None else ZONE_PAINT
        if tag in SWATCH_BOXES:
            x0, y0, x1, y1 = SWATCH_BOXES[tag]
            cx = 0.5 * (x0 + x1)
            cy = 0.5 * (y0 + y1)
            hw_px = 0.34 * (x1 - x0)
            hh_px = 0.34 * (y1 - y0)
            for loop in f.loops:
                gx, gy, gz = from_b(loop.vert.co)
                if tag in (ZONE_CARBON, ZONE_GRILLE):
                    # Realistic fine micro-weave carbon & hex honeycomb UV scale
                    scale = 4.6 if tag == ZONE_CARBON else 3.8
                    tx = ((gx + gz * 0.72) * scale) % 1.0
                    ty = ((gy + gz * 0.45) * scale) % 1.0
                    px = x0 + tx * (x1 - x0)
                    py = y0 + ty * (y1 - y0)
                else:
                    px = cx + math.sin(gx * 3.5 + gz * 2.0) * hw_px * 0.22
                    py = cy + math.cos(gy * 3.5 + gz * 2.0) * hh_px * 0.22
                loop[uv_layer].uv = _px_to_uv(px, py)
            continue

        # Continuous symmetric paint surface (Left half 16..1008, 16..2032): zero UV seams!
        for loop in f.loops:
            gx, _, gz = from_b(loop.vert.co)
            x_norm = max(-1.0, min(1.0, gx / max_hw))
            u_norm = max(-1.0, min(1.0, gz / max(1e-5, half_len)))
            px = 512.0 + 492.0 * x_norm
            py = 1024.0 - 1004.0 * u_norm
            loop[uv_layer].uv = _px_to_uv(px, py)

    bm.to_mesh(mesh)
    bm.free()


def build_hd_car_body(spec: CarSpec, profile: dict, out_dir: Path, preview: bool = False) -> Path:
    clear_scene()
    mat = make_pbr_atlas_material(f"PBR_{spec.id}", profile["body_textures"], is_wheel=False)

    shell_obj = _build_lower_coachwork(spec, profile)

    det_bm = bmesh.new()
    det_bm.faces.layers.int.new("uv_zone")
    _build_greenhouse_and_interior(det_bm, spec, profile)
    _build_front_fascia_and_lamps(det_bm, spec, profile)
    _build_rear_fascia_and_aero(det_bm, spec, profile)
    bmesh.ops.recalc_face_normals(det_bm, faces=det_bm.faces)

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
    edge_split.split_angle = math.radians(36.0)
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

    print(f"Exported HD Car v2 GLB: {out_path.name} ({tri_count} tris, {out_path.stat().st_size // 1024} KB)")
    return out_path


def build_hd_car_wheel(spec: CarSpec, profile: dict, out_dir: Path) -> Path:
    clear_scene()
    mat = make_pbr_atlas_material(f"WheelPBR_{spec.id}", profile["wheel_textures"], is_wheel=True)
    bm = bmesh.new()
    wzone = bm.faces.layers.int.new("w_zone")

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

    sub_h = bmesh.new()
    bmesh.ops.create_cone(sub_h, cap_ends=True, cap_tris=True, segments=24, radius1=0.064, radius2=0.064, depth=0.20)
    bmesh.ops.transform(sub_h, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_h.verts)
    add_wheel_part(sub_h, 2)
    for sx in (-1.0, 1.0):
        sub_c = bmesh.new()
        bmesh.ops.create_cone(sub_c, cap_ends=True, cap_tris=True, segments=6, radius1=0.036, radius2=0.030, depth=0.022)
        bmesh.ops.transform(sub_c, matrix=Matrix.Translation(to_b(sx * 0.105, 0.0, 0.0)) @ Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_c.verts)
        add_wheel_part(sub_c, 3)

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

    sub_r = bmesh.new()
    bmesh.ops.create_cone(sub_r, cap_ends=True, cap_tris=True, segments=36, radius1=0.215, radius2=0.215, depth=0.030)
    bmesh.ops.transform(sub_r, matrix=Matrix.Rotation(math.pi * 0.5, 4, "Y"), verts=sub_r.verts)
    add_wheel_part(sub_r, 1)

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
    """Render a 2x2 studio inspection contact sheet (Front-3/4, Rear-3/4, Side Profile, High-3/4)."""
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    tw, th = 640, 360
    sc.render.resolution_x = tw
    sc.render.resolution_y = th
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    sc.collection.objects.link(cam_obj)
    sc.camera = cam_obj

    views = (
        (0, 1, Vector((3.4, -3.8, 1.15))),   # Top-Left: Front-Left 3/4
        (1, 1, Vector((-3.4, 3.8, 1.25))),   # Top-Right: Rear-Right 3/4
        (0, 0, Vector((5.2, 0.0, 0.40))),    # Bottom-Left: Side Profile
        (1, 0, Vector((3.1, -3.2, 2.55))),   # Bottom-Right: High 3/4 Over-Roof
    )
    sheet = bpy.data.images.new("PreviewSheet", width=tw * 2, height=th * 2, alpha=False)
    sheet_buf = [0.0] * (tw * 2 * th * 2 * 4)

    with tempfile.TemporaryDirectory(prefix="bpy-preview-") as tmp:
        for gx, gy, loc in views:
            cam_obj.location = loc
            direction = Vector((0.0, 0.0, 0.12)) - loc
            cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
            tile_path = Path(tmp) / f"v_{gx}_{gy}.png"
            sc.render.filepath = str(tile_path)
            bpy.ops.render.render(write_still=True)
            img = bpy.data.images.load(str(tile_path))
            px = list(img.pixels[:])
            bpy.data.images.remove(img)
            for row in range(th):
                src_off = row * tw * 4
                dst_row = gy * th + row
                dst_off = (dst_row * (tw * 2) + gx * tw) * 4
                sheet_buf[dst_off : dst_off + tw * 4] = px[src_off : src_off + tw * 4]

    sheet.pixels[:] = sheet_buf
    sheet.filepath_raw = str(out_png)
    sheet.file_format = "PNG"
    sheet.save()
    bpy.data.images.remove(sheet)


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
