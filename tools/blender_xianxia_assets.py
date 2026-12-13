#!/usr/bin/env python3
"""Blender 5.3+ procedural Chinese Xianxia 3D asset generator for AGE Showcase (Phase 2).

Run via Blender CLI:
  blender --background --python tools/blender_xianxia_assets.py -- --out-dir showcases/ai-3d-games/xianxia_cloud_realm/assets

Conventions (matching autographics-auto-driver Wave3 / Action RPG + glTF Y-up):
  - Blender axes: +Y = Forward (maps to glTF -Z), +Z = Up (maps to glTF +Y), +X = Right.
  - Bases / feet rest cleanly at Z = 0.0 (except floating flying-sword & sky-target centered vertically).
  - Phase 2 AGE GLB admission rules (`crates/autographics-auto-driver/src/authoring/assets.rs` + `scene_assets.rs`):
      * glTF 2.0 binary (.glb), single scene, 1 embedded BIN buffer, JSON + BIN chunks only
      * Embedded PNG PBR textures (`baseColorTexture`, `normalTexture` + `scale`,
        `metallicRoughnessTexture` [G=roughness, B=metallic], optional `emissiveTexture`)
      * `doubleSided` supported for silk ribbons / cloaks / robes
      * Only benign KHR extensions (or zero extensions), <= 32 images, <= 64 primitives
      * POSITION + NORMAL + TEXCOORD_0 attributes, finite nonzero unit normals
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import struct
import sys
import tempfile
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector


_TEMP_TEX_DIRS: list[Path] = []
_ALLOWED_GLTF_EXTENSIONS = {
    "KHR_texture_transform",
    "KHR_materials_ior",
    "KHR_materials_specular",
    "KHR_materials_emissive_strength",
    "KHR_materials_unlit",
}


# ---------------------------------------------------------------------------
# Scene, Procedural PBR Texture Synthesis & Material Utilities
# ---------------------------------------------------------------------------

def clear_scene() -> None:
    for d in _TEMP_TEX_DIRS:
        shutil.rmtree(d, ignore_errors=True)
    _TEMP_TEX_DIRS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _clamp01(x: float) -> float:
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def _save_and_pack_png(name: str, width: int, height: int, rgba_pixels: list[float], non_color: bool = False):
    tmp_dir = Path(tempfile.mkdtemp(prefix="xianxia_pbr_"))
    _TEMP_TEX_DIRS.append(tmp_dir)
    img = bpy.data.images.new(name=name, width=width, height=height, alpha=True)
    img.pixels.foreach_set(rgba_pixels)
    out_png = tmp_dir / f"{name}.png"
    img.filepath_raw = str(out_png)
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)
    packed = bpy.data.images.load(str(out_png), check_existing=False)
    packed.name = name
    if non_color:
        packed.colorspace_settings.name = "Non-Color"
    packed.pack()
    return packed


def _pattern_height_and_tint(pattern: str, u: float, v: float) -> tuple[float, float, float, float]:
    """Return (height_[0..1], shade_mul, detail_accent, emissive_mask) at (u, v)."""
    tau = math.tau
    if pattern == "silk_cloud":
        wave = 0.5 + 0.5 * math.sin(u * tau * 3.0 + math.sin(v * tau * 2.0) * 1.3)
        twill = 0.5 + 0.5 * math.sin((u * 14.0 + v * 10.0) * tau)
        hem_band = max(0.0, 1.0 - abs(v - 0.14) / 0.11)
        filigree = max(0.0, wave - 0.62) * 2.2 * hem_band + max(0.0, 1.0 - abs(v - 0.05) / 0.03)
        h = 0.45 + 0.14 * twill + 0.22 * min(1.0, filigree)
        shade = 0.88 + 0.16 * v + 0.08 * wave - 0.05 * twill
        return h, shade, min(1.0, filigree), 0.0

    if pattern == "glaze_tile":
        cols = 10.0
        rows = 6.0
        tile_x = abs(math.sin(u * math.pi * cols))
        row_phase = (v * rows) % 1.0
        step = 0.85 if row_phase < 0.88 else 0.25
        h = 0.35 + 0.45 * (tile_x ** 0.7) * step
        shade = 0.80 + 0.24 * (tile_x ** 0.8) * step
        accent = max(0.0, 1.0 - row_phase / 0.14) * 0.35
        return h, shade, accent, 0.0

    if pattern == "jade_stone":
        bx = abs(((u * 4.0) % 1.0) - 0.5) * 2.0
        by = abs(((v * 4.0) % 1.0) - 0.5) * 2.0
        seam = min(1.0, max(0.0, (1.0 - max(bx, by)) * 12.0))
        vein = 0.5 + 0.5 * math.sin((u * 2.5 - v * 1.8) * tau + math.sin(u * tau * 2.0))
        h = 0.35 + 0.50 * seam + 0.08 * vein
        shade = 0.84 + 0.16 * seam - 0.06 * vein
        return h, shade, vein * 0.2, 0.0

    if pattern == "lacquer_wood":
        grain = 0.5 + 0.5 * math.sin(u * tau * 9.0 + math.sin(v * tau * 2.0) * 1.8)
        h = 0.45 + 0.24 * grain
        shade = 0.86 + 0.18 * grain
        return h, shade, grain * 0.18, 0.0

    if pattern == "hair_ink":
        strand = 0.5 + 0.5 * math.sin(u * tau * 18.0 + math.sin(v * tau * 3.0) * 0.5)
        shine = max(0.0, 1.0 - abs(v - 0.62) / 0.18) * (0.4 + 0.6 * strand)
        h = 0.35 + 0.45 * strand
        shade = 0.78 + 0.34 * shine
        return h, shade, shine * 0.45, 0.0

    if pattern == "jade_rune":
        cx, cy = abs(u - 0.5) * 2.0, abs(v - 0.5) * 2.0
        spine = max(0.0, 1.0 - cx * 4.5)
        glyph = max(0.0, math.sin(v * tau * 6.0) * math.cos(u * tau * 4.0)) * (1.0 - cx * 0.6)
        glow = _clamp01(spine * 0.65 + max(0.0, glyph) * 0.95)
        h = 0.50 + 0.30 * glow
        shade = 0.88 + 0.20 * glow + 0.08 * (1.0 - cy)
        return h, shade, glow * 0.5, glow

    if pattern == "demon_scale":
        su = (u * 8.0) % 1.0
        sv = (v * 6.0) % 1.0
        scale = _clamp01(1.0 - ((su - 0.5) ** 2 + (sv - 0.35) ** 2) * 3.2)
        h = 0.25 + 0.70 * scale
        shade = 0.76 + 0.32 * scale
        accent = max(0.0, scale - 0.65) * 1.8
        return h, shade, min(1.0, accent), 0.0

    if pattern == "hellfire":
        r = math.hypot(u - 0.5, v - 0.5) * 2.0
        swirl = 0.5 + 0.5 * math.sin(math.atan2(v - 0.5, u - 0.5) * 6.0 + r * 8.0)
        core = _clamp01(1.15 - r * 0.85 + 0.35 * swirl)
        h = 0.40 + 0.45 * swirl
        shade = 0.85 + 0.30 * core
        return h, shade, swirl * 0.4, core

    if pattern == "deer_coat":
        belly = _clamp01(1.0 - abs(v - 0.20) * 3.0)
        cloud = 0.5 + 0.5 * math.sin(u * tau * 4.0 + math.cos(v * tau * 3.0) * 2.0)
        spots = max(0.0, math.sin(u * tau * 7.0) * math.sin(v * tau * 5.0) - 0.48) * 2.2
        accent = _clamp01(spots + max(0.0, cloud - 0.72) * 1.4)
        h = 0.45 + 0.16 * cloud + 0.20 * accent
        shade = 0.90 + 0.12 * belly + 0.08 * cloud
        return h, shade, accent, accent * 0.28

    if pattern == "bullseye":
        r = math.hypot(u - 0.5, v - 0.5) * 2.0
        ring = 0.5 + 0.5 * math.cos(r * tau * 4.5)
        weave = 0.5 + 0.5 * math.sin(u * tau * 14.0) * math.cos(v * tau * 14.0)
        h = 0.42 + 0.32 * ring + 0.14 * weave
        shade = 0.88 + 0.16 * ring
        return h, shade, 0.0, 0.0

    # metal_filigree / skin_porcelain fallback
    if pattern == "metal_filigree":
        engr = 0.5 + 0.5 * math.sin(u * tau * 6.0) * math.sin(v * tau * 4.0)
        h = 0.40 + 0.40 * engr
        shade = 0.86 + 0.20 * engr
        return h, shade, engr * 0.3, 0.0

    soft = 0.5 + 0.5 * math.sin(u * tau * 2.0) * math.sin(v * tau * 2.0)
    return 0.5 + 0.06 * soft, 0.96 + 0.06 * soft, 0.0, 0.0


def _build_pbr_texture_bundle(
    name: str,
    rgba: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    pattern: str,
    accent_rgb: tuple[float, float, float] | None,
    emissive_rgb: tuple[float, float, float] | None,
    size: int = 64,
):
    """Synthesize baseColor, tangent-space normal, metallicRoughness, and optional emissive PNGs."""
    r0, g0, b0 = rgba[0], rgba[1], rgba[2]
    ar, ag, ab = accent_rgb if accent_rgb is not None else (min(1.0, r0 * 1.18 + 0.10), min(1.0, g0 * 1.12 + 0.08), min(1.0, b0 * 1.04 + 0.04))

    heights = [[0.5] * size for _ in range(size)]
    bc_pixels: list[float] = []
    mr_pixels: list[float] = []
    em_pixels: list[float] = []

    for y in range(size):
        v = y / max(1, size - 1)
        for x in range(size):
            u = x / max(1, size - 1)
            h, shade, accent, em_mask = _pattern_height_and_tint(pattern, u, v)
            heights[y][x] = h

            cr = _clamp01((r0 * (1.0 - accent) + ar * accent) * shade)
            cg = _clamp01((g0 * (1.0 - accent) + ag * accent) * shade)
            cb = _clamp01((b0 * (1.0 - accent) + ab * accent) * shade)
            bc_pixels.extend((cr, cg, cb, 1.0))

            local_rough = _clamp01(roughness - 0.12 * accent + 0.08 * (0.5 - h))
            local_metal = _clamp01(metallic + 0.25 * accent if metallic < 0.7 else metallic)
            # glTF metallicRoughnessTexture spec: G = roughness, B = metallic
            mr_pixels.extend((0.0, local_rough, local_metal, 1.0))

            if emissive_rgb is not None:
                em_pixels.extend((
                    _clamp01(emissive_rgb[0] * em_mask),
                    _clamp01(emissive_rgb[1] * em_mask),
                    _clamp01(emissive_rgb[2] * em_mask),
                    1.0,
                ))

    # Central-difference tangent-space normal map from height field
    nm_pixels: list[float] = []
    bump_gain = 2.6
    for y in range(size):
        ym = max(0, y - 1)
        yp = min(size - 1, y + 1)
        for x in range(size):
            xm = max(0, x - 1)
            xp = min(size - 1, x + 1)
            dx = (heights[y][xp] - heights[y][xm]) * bump_gain
            dy = (heights[yp][x] - heights[ym][x]) * bump_gain
            nx, ny, nz = -dx, -dy, 1.0
            inv_len = 1.0 / math.sqrt(nx * nx + ny * ny + nz * nz)
            nm_pixels.extend((
                0.5 + 0.5 * nx * inv_len,
                0.5 + 0.5 * ny * inv_len,
                0.5 + 0.5 * nz * inv_len,
                1.0,
            ))

    img_bc = _save_and_pack_png(f"{name}_bc", size, size, bc_pixels, non_color=False)
    img_nm = _save_and_pack_png(f"{name}_nm", size, size, nm_pixels, non_color=True)
    img_mr = _save_and_pack_png(f"{name}_mr", size, size, mr_pixels, non_color=True)
    img_em = _save_and_pack_png(f"{name}_em", size, size, em_pixels, non_color=False) if emissive_rgb is not None else None
    return img_bc, img_nm, img_mr, img_em


def make_mat(
    name: str,
    rgba: tuple[float, float, float, float],
    metallic: float,
    roughness: float,
    *,
    pattern: str = "metal_filigree",
    accent_rgb: tuple[float, float, float] | None = None,
    normal_strength: float = 0.65,
    emissive: tuple[float, float, float] | None = None,
    emissive_strength: float = 1.0,
    double_sided: bool = False,
):
    mat = bpy.data.materials.new(name=name)
    if getattr(mat, "node_tree", None) is None:
        mat.use_nodes = True
    mat.use_backface_culling = not double_sided
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

    img_bc, img_nm, img_mr, img_em = _build_pbr_texture_bundle(
        name, rgba, metallic, roughness, pattern, accent_rgb, emissive
    )

    tex_bc = nt.nodes.new("ShaderNodeTexImage")
    tex_bc.image = img_bc
    nt.links.new(tex_bc.outputs["Color"], bsdf.inputs["Base Color"])

    tex_mr = nt.nodes.new("ShaderNodeTexImage")
    tex_mr.image = img_mr
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(tex_mr.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    tex_nm = nt.nodes.new("ShaderNodeTexImage")
    tex_nm.image = img_nm
    nm_node = nt.nodes.new("ShaderNodeNormalMap")
    nm_node.inputs["Strength"].default_value = max(0.0, min(2.0, normal_strength))
    nt.links.new(tex_nm.outputs["Color"], nm_node.inputs["Color"])
    nt.links.new(nm_node.outputs["Normal"], bsdf.inputs["Normal"])

    if img_em is not None and "Emission Color" in bsdf.inputs:
        tex_em = nt.nodes.new("ShaderNodeTexImage")
        tex_em.image = img_em
        nt.links.new(tex_em.outputs["Color"], bsdf.inputs["Emission Color"])
        if "Emission Strength" in bsdf.inputs:
            bsdf.inputs["Emission Strength"].default_value = max(0.0, min(1.0, emissive_strength))

    if "Alpha" in bsdf.inputs:
        bsdf.inputs["Alpha"].default_value = 1.0
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.45
    return mat


def _ensure_mesh_uvs(obj: bpy.types.Object) -> None:
    """Populate clean seam-free dominant-axis box UVs in [0.02, 0.98] if no UV layer exists yet."""
    mesh = obj.data
    if len(mesh.uv_layers) > 0:
        return
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.verify()
    verts = bm.verts[:]
    if verts:
        xs = [v.co.x for v in verts]
        ys = [v.co.y for v in verts]
        zs = [v.co.z for v in verts]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
        min_z, max_z = min(zs), max(zs)
        dx = max(1e-4, max_x - min_x)
        dy = max(1e-4, max_y - min_y)
        dz = max(1e-4, max_z - min_z)
        for face in bm.faces:
            nx, ny, nz = abs(face.normal.x), abs(face.normal.y), abs(face.normal.z)
            for loop in face.loops:
                co = loop.vert.co
                if nz >= nx and nz >= ny:
                    u = (co.x - min_x) / dx
                    v = (co.y - min_y) / dy
                elif ny >= nx and ny >= nz:
                    u = (co.x - min_x) / dx
                    v = (co.z - min_z) / dz
                else:
                    u = (co.y - min_y) / dy
                    v = (co.z - min_z) / dz
                loop[uv_layer].uv = (0.02 + 0.96 * _clamp01(u), 0.02 + 0.96 * _clamp01(v))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def link_obj(obj) -> bpy.types.Object:
    bpy.context.scene.collection.objects.link(obj)
    return obj


def assign_mat_and_smooth(obj, mat, smooth: bool = True) -> bpy.types.Object:
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat
    for poly in obj.data.polygons:
        poly.material_index = 0
        poly.use_smooth = smooth
    _ensure_mesh_uvs(obj)
    return obj


# ---------------------------------------------------------------------------
# Reusable Organic & Architectural Geometry Builders
# ---------------------------------------------------------------------------

def make_lathe(
    name: str,
    profile_rz: list[tuple[float, float]],
    segments: int = 28,
    mat=None,
    wave_amp: float = 0.0,
    wave_freq: int = 0,
    wave_z_min: float = -1e9,
    wave_z_max: float = 1e9,
    scale_xy: tuple[float, float] = (1.0, 1.0),
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    cap_bottom: bool = True,
    cap_top: bool = True,
    smooth: bool = True,
) -> bpy.types.Object:
    """Revolve a (radius, z) profile around local Z with optional drapery waves."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    sx, sy = scale_xy
    for r, z in profile_rz:
        ring = []
        r_eff = max(0.002, r)
        for i in range(segments):
            ang = (i / segments) * math.tau
            wave = 0.0
            if wave_amp != 0.0 and wave_freq > 0 and wave_z_min <= z <= wave_z_max:
                t_z = (z - wave_z_min) / max(1e-4, wave_z_max - wave_z_min)
                wave = wave_amp * (1.0 - t_z * 0.65) * math.sin(ang * wave_freq)
            rad = max(0.002, r_eff + wave)
            v = bm.verts.new((rad * math.cos(ang) * sx, rad * math.sin(ang) * sy, z))
            ring.append(v)
        rings.append(ring)

    for r_i in range(len(rings) - 1):
        a = rings[r_i]
        b = rings[r_i + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((a[s], a[sn], b[sn], b[s]))

    if cap_bottom and profile_rz[0][0] > 0.005:
        c0 = bm.verts.new((0.0, 0.0, profile_rz[0][1]))
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((c0, rings[0][sn], rings[0][s]))
    if cap_top and profile_rz[-1][0] > 0.005:
        c1 = bm.verts.new((0.0, 0.0, profile_rz[-1][1]))
        for s in range(segments):
            sn = (s + 1) % segments
            bm.faces.new((c1, rings[-1][s], rings[-1][sn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_tube_curve(
    name: str,
    points_xyz: list[tuple[float, float, float]],
    radii: list[float],
    bevel_res: int = 4,
    res_u: int = 10,
    mat=None,
    smooth: bool = True,
    cap_ends: bool = True,
) -> bpy.types.Object:
    """Create a smooth tapered 3D tube mesh swept along control points with per-point radius."""
    # Interpolate Catmull-Rom / NURBS curve cleanly into rings via bmesh for exact caps & zero curve-conversion surprises
    pts = [Vector(p) for p in points_xyz]
    n_pts = len(pts)
    if n_pts < 2:
        raise ValueError("make_tube_curve requires at least 2 points")

    # Build dense smooth samples along a cubic/cosine spline
    sub_pts: list[Vector] = []
    sub_rad: list[float] = []
    steps_per_seg = max(3, res_u // max(1, n_pts - 1))
    for i in range(n_pts - 1):
        p0 = pts[max(0, i - 1)]
        p1 = pts[i]
        p2 = pts[i + 1]
        p3 = pts[min(n_pts - 1, i + 2)]
        r1 = radii[i]
        r2 = radii[i + 1]
        count = steps_per_seg + (1 if i == n_pts - 2 else 0)
        for s in range(count):
            t = s / steps_per_seg
            t2 = t * t
            t3 = t2 * t
            # Catmull-Rom spline
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            rad = max(0.002, r1 + (r2 - r1) * t)
            sub_pts.append(pos)
            sub_rad.append(rad)

    sides = max(6, bevel_res * 2 + 4)
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    prev_up = Vector((0.0, 0.0, 1.0))

    for idx, (p, r) in enumerate(zip(sub_pts, sub_rad)):
        if idx == 0:
            tan = (sub_pts[1] - p).normalized()
        elif idx == len(sub_pts) - 1:
            tan = (p - sub_pts[-2]).normalized()
        else:
            tan = (sub_pts[idx + 1] - sub_pts[idx - 1]).normalized()
        if tan.length_squared < 1e-8:
            tan = Vector((0.0, 0.0, 1.0))

        # Parallel-transport frame to avoid twist artifacts
        right = tan.cross(prev_up)
        if right.length_squared < 1e-6:
            fallback = Vector((1.0, 0.0, 0.0)) if abs(tan.x) < 0.8 else Vector((0.0, 1.0, 0.0))
            right = tan.cross(fallback)
        right.normalize()
        up = right.cross(tan).normalized()
        prev_up = up

        ring = []
        for s in range(sides):
            ang = (s / sides) * math.tau
            offset = (right * math.cos(ang) + up * math.sin(ang)) * r
            ring.append(bm.verts.new(p + offset))
        rings.append(ring)

    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((a[s], a[sn], b[sn], b[s]))

    if cap_ends:
        c0 = bm.verts.new(sub_pts[0])
        c1 = bm.verts.new(sub_pts[-1])
        for s in range(sides):
            sn = (s + 1) % sides
            bm.faces.new((c0, rings[0][sn], rings[0][s]))
            bm.faces.new((c1, rings[-1][s], rings[-1][sn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_uv_ellipsoid(
    name: str,
    center: tuple[float, float, float],
    scale: tuple[float, float, float],
    u_seg: int = 20,
    v_seg: int = 12,
    mat=None,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = True,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u_seg, v_segments=v_seg, radius=1.0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    obj.location = center
    obj.scale = scale
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_bevel_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat=None,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.02,
    smooth: bool = False,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_tapered_prism(
    name: str,
    bottom_r: float,
    top_r: float,
    height: float,
    sides: int,
    center: tuple[float, float, float],
    mat=None,
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    smooth: bool = True,
) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=sides,
        radius1=max(0.002, bottom_r),
        radius2=max(0.002, top_r),
        depth=height,
    )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_torus_ring(
    name: str,
    major_r: float,
    minor_r: float,
    major_seg: int = 36,
    minor_seg: int = 14,
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    rot_deg: tuple[float, float, float] = (0.0, 0.0, 0.0),
    mat=None,
    smooth: bool = True,
) -> bpy.types.Object:
    """Create a ring around local Z axis (tilted by rot_deg)."""
    bm = bmesh.new()
    rings = []
    for i in range(major_seg):
        u = (i / major_seg) * math.tau
        cu, su = math.cos(u), math.sin(u)
        ring = []
        for j in range(minor_seg):
            v = (j / minor_seg) * math.tau
            r = major_r + minor_r * math.cos(v)
            z = minor_r * math.sin(v)
            ring.append(bm.verts.new((r * cu, r * su, z)))
        rings.append(ring)

    for i in range(major_seg):
        inext = (i + 1) % major_seg
        a, b = rings[i], rings[inext]
        for j in range(minor_seg):
            jn = (j + 1) % minor_seg
            bm.faces.new((a[j], b[j], b[jn], a[jn]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()

    obj = link_obj(bpy.data.objects.new(name, mesh))
    obj.location = center
    obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
    if mat is not None:
        assign_mat_and_smooth(obj, mat, smooth=smooth)
    return obj


def make_curved_roof_tier(
    name: str,
    top_r: float,
    outer_r: float,
    z_base: float,
    height: float,
    eave_lift: float,
    sides: int = 8,
    mat_tile=None,
    mat_ridge=None,
    mat_gold=None,
) -> list[bpy.types.Object]:
    """Build true concave curved Chinese octagonal flying-eave roof (飞檐翘角)."""
    bm = bmesh.new()
    # Profile from outer upturned eave -> concave sag -> upper collar
    radial_steps = 5
    rings: list[list[bmesh.types.BMVert]] = []
    for s_idx in range(radial_steps + 1):
        t = s_idx / radial_steps  # 0 at outer eave, 1 at top collar
        r_mid = outer_r * (1.0 - t) + top_r * t
        # Concave swoop: lowest middle sag, upturned outer tip at t=0
        z_curve = z_base + height * (t ** 1.35) + eave_lift * ((1.0 - t) ** 3.2)
        ring = []
        for k in range(sides):
            ang = (k + 0.5) * (math.tau / sides)
            # Slightly push corner tips outward for authentic upturned eaves
            corner_flare = 1.0 + 0.14 * ((1.0 - t) ** 2.4)
            z_tip = z_curve + eave_lift * 0.45 * ((1.0 - t) ** 2.6)
            ring.append(bm.verts.new((r_mid * corner_flare * math.cos(ang), r_mid * corner_flare * math.sin(ang), z_tip)))
        rings.append(ring)

    # Outer upper roof surface + thick underside soffit so roof is watertight
    under_rings: list[list[bmesh.types.BMVert]] = []
    thickness = 0.24
    for s_idx, r_list in enumerate(rings):
        u_ring = []
        for v in r_list:
            u_ring.append(bm.verts.new((v.co.x * 0.99, v.co.y * 0.99, v.co.z - thickness)))
        under_rings.append(u_ring)

    uv_layer = bm.loops.layers.uv.verify()
    for s_idx in range(radial_steps):
        a, b = rings[s_idx], rings[s_idx + 1]
        ua, ub = under_rings[s_idx], under_rings[s_idx + 1]
        v0 = 0.02 + 0.96 * (s_idx / radial_steps)
        v1 = 0.02 + 0.96 * ((s_idx + 1) / radial_steps)
        for k in range(sides):
            kn = (k + 1) % sides
            f_top = bm.faces.new((a[k], a[kn], b[kn], b[k]))
            for loop, uv in zip(f_top.loops, ((0.04, v0), (0.96, v0), (0.96, v1), (0.04, v1))):
                loop[uv_layer].uv = uv
            f_bot = bm.faces.new((ua[kn], ua[k], ub[k], ub[kn]))
            for loop, uv in zip(f_bot.loops, ((0.96, v0), (0.04, v0), (0.04, v1), (0.96, v1))):
                loop[uv_layer].uv = uv

    # Close outer eave rim & inner top collar
    for k in range(sides):
        kn = (k + 1) % sides
        f_out = bm.faces.new((rings[0][kn], rings[0][k], under_rings[0][k], under_rings[0][kn]))
        for loop, uv in zip(f_out.loops, ((0.96, 0.02), (0.04, 0.02), (0.04, 0.08), (0.96, 0.08))):
            loop[uv_layer].uv = uv
        f_in = bm.faces.new((rings[-1][k], rings[-1][kn], under_rings[-1][kn], under_rings[-1][k]))
        for loop, uv in zip(f_in.loops, ((0.04, 0.92), (0.96, 0.92), (0.96, 0.98), (0.04, 0.98))):
            loop[uv_layer].uv = uv

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_roof")
    bm.to_mesh(mesh)
    bm.free()

    objs: list[bpy.types.Object] = []
    roof_obj = link_obj(bpy.data.objects.new(name + "_roof", mesh))
    if mat_tile is not None:
        assign_mat_and_smooth(roof_obj, mat_tile, smooth=False)
    objs.append(roof_obj)

    # Curved ridge ribs along the 8 roof corners + golden upturned finial tips
    for k in range(sides):
        ang = (k + 0.5) * (math.tau / sides)
        ca, sa = math.cos(ang), math.sin(ang)
        pts = []
        rads = []
        for s_idx in range(radial_steps + 1):
            t = s_idx / radial_steps
            r_mid = outer_r * (1.0 - t) + top_r * t
            corner_flare = 1.0 + 0.14 * ((1.0 - t) ** 2.4)
            z_curve = z_base + height * (t ** 1.35) + eave_lift * ((1.0 - t) ** 3.2)
            z_tip = z_curve + eave_lift * 0.45 * ((1.0 - t) ** 2.6) + 0.08
            pts.append((r_mid * corner_flare * ca, r_mid * corner_flare * sa, z_tip))
            rads.append(0.11 - 0.03 * t)
        objs.append(make_tube_curve(f"{name}_ridge_{k}", pts, rads, bevel_res=3, res_u=8, mat=mat_ridge, smooth=True))
        if mat_gold is not None:
            tip = pts[0]
            fin = (tip[0] * 1.06, tip[1] * 1.06, tip[2] + 0.28)
            objs.append(make_tube_curve(f"{name}_tip_{k}", [tip, fin], [0.11, 0.02], bevel_res=3, res_u=4, mat=mat_gold, smooth=True))

    return objs


def finalize_and_export_glb(objects: list[bpy.types.Object], model_name: str, out_path: Path) -> None:
    """Join parts, triangulate, fix normals, export textured PBR GLB, and validate for AGE driver."""
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    if len(objects) > 1:
        bpy.ops.object.join()

    active = bpy.context.view_layer.objects.active
    active.name = model_name
    active.data.name = model_name

    # Apply all transforms so exported node transform is identity
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Clean up mesh in bmesh: remove degenerate faces, triangulate, recalculate outward normals
    bm = bmesh.new()
    bm.from_mesh(active.data)
    bmesh.ops.dissolve_degenerate(bm, dist=1e-5, edges=bm.edges[:])
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(active.data)
    bm.free()

    _ensure_mesh_uvs(active)
    active.data.update()

    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_normals=True,
        export_texcoords=True,
        export_image_format="AUTO",
        export_materials="EXPORT",
        export_cameras=False,
        export_lights=False,
    )
    info = validate_phase2_glb_for_age(out_path)
    print(
        f"  [Blender 5.3 PBR] {out_path.name}: verts={info['vertices']}, tris={info['triangles']}, "
        f"prims={info['primitives']}, imgs={info['images']}, bytes={info['bytes']}"
    )


def _filter_extensions(node) -> None:
    if isinstance(node, dict):
        if "extensionsUsed" in node and isinstance(node["extensionsUsed"], list):
            kept = [e for e in node["extensionsUsed"] if e in _ALLOWED_GLTF_EXTENSIONS]
            if kept:
                node["extensionsUsed"] = kept
            else:
                node.pop("extensionsUsed", None)
        if "extensionsRequired" in node and isinstance(node["extensionsRequired"], list):
            kept = [e for e in node["extensionsRequired"] if e in _ALLOWED_GLTF_EXTENSIONS]
            if kept:
                node["extensionsRequired"] = kept
            else:
                node.pop("extensionsRequired", None)
        if "extensions" in node and isinstance(node["extensions"], dict):
            kept_ext = {k: v for k, v in node["extensions"].items() if k in _ALLOWED_GLTF_EXTENSIONS}
            if kept_ext:
                node["extensions"] = kept_ext
            else:
                node.pop("extensions", None)
        for k, v in list(node.items()):
            if k != "extras":
                _filter_extensions(v)
    elif isinstance(node, list):
        for v in node:
            _filter_extensions(v)


def validate_phase2_glb_for_age(path: Path) -> dict:
    """Validate & preserve Phase 2 PBR GLB against AGE scene_assets admission rules."""
    raw = path.read_bytes()
    magic, version, total_len = struct.unpack_from("<III", raw, 0)
    if magic != 0x46546C67 or version != 2 or total_len != len(raw):
        raise ValueError(f"{path}: invalid GLB v2 header")

    jlen, jtype = struct.unpack_from("<II", raw, 12)
    if jtype != 0x4E4F534A:
        raise ValueError(f"{path}: first chunk must be JSON")
    doc = json.loads(raw[20 : 20 + jlen].decode("utf-8"))

    b_off = 20 + jlen
    blen, btype = struct.unpack_from("<II", raw, b_off)
    if btype != 0x004E4942:
        raise ValueError(f"{path}: second chunk must be BIN")
    bin_mut = bytearray(raw[b_off + 8 : b_off + 8 + blen])

    _filter_extensions(doc)
    doc["scene"] = 0
    for forbidden in ("animations", "skins"):
        doc.pop(forbidden, None)

    images = doc.get("images", [])
    if len(images) > 32:
        raise ValueError(f"{path}: image count {len(images)} exceeds engine scene_asset limit 32")

    materials = doc.get("materials", [])
    for mat in materials:
        pbr = mat.get("pbrMetallicRoughness", {})
        if "baseColorFactor" in pbr:
            bcf = [max(0.0, min(1.0, float(x))) for x in pbr["baseColorFactor"][:3]]
            bcf.append(max(0.0, min(1.0, float(pbr["baseColorFactor"][3]) if len(pbr["baseColorFactor"]) > 3 else 1.0)))
            pbr["baseColorFactor"] = bcf
        if "metallicFactor" in pbr:
            pbr["metallicFactor"] = max(0.0, min(1.0, float(pbr["metallicFactor"])))
        if "roughnessFactor" in pbr:
            pbr["roughnessFactor"] = max(0.0, min(1.0, float(pbr["roughnessFactor"])))
        if "emissiveFactor" in mat:
            mat["emissiveFactor"] = [max(0.0, min(1.0, float(x))) for x in mat["emissiveFactor"][:3]]

    # Ensure nodes have clean identity transforms
    for node in doc.get("nodes", []):
        node.pop("matrix", None)
        node.pop("translation", None)
        node.pop("rotation", None)
        node.pop("scale", None)

    verts_total = 0
    tris_total = 0
    prims_total = 0
    accessors = doc.get("accessors", [])
    buffer_views = doc.get("bufferViews", [])

    for mesh in doc.get("meshes", []):
        prims = mesh.get("primitives", [])
        if len(prims) > 64:
            raise ValueError(f"{path}: primitive count {len(prims)} exceeds engine scene_asset limit 64")
        for p in prims:
            prims_total += 1
            attrs = p.get("attributes", {})
            for sem in list(attrs.keys()):
                if sem not in ("POSITION", "NORMAL", "TEXCOORD_0"):
                    attrs.pop(sem)
            if "POSITION" not in attrs or "NORMAL" not in attrs or "TEXCOORD_0" not in attrs:
                raise ValueError(f"{path}: primitive missing required POSITION/NORMAL/TEXCOORD_0")

            pos_acc = accessors[attrs["POSITION"]]
            norm_acc = accessors[attrs["NORMAL"]]
            verts_total += int(pos_acc["count"])
            if "indices" in p:
                tris_total += int(accessors[p["indices"]]["count"]) // 3
            else:
                tris_total += int(pos_acc["count"]) // 3

            # Repair zero or non-finite normals in place without touching image bufferViews
            bv = buffer_views[norm_acc["bufferView"]]
            n_off = int(bv.get("byteOffset", 0)) + int(norm_acc.get("byteOffset", 0))
            stride = int(bv.get("byteStride", 12))
            for vi in range(int(norm_acc["count"])):
                at = n_off + vi * stride
                nx, ny, nz = struct.unpack_from("<fff", bin_mut, at)
                l2 = nx * nx + ny * ny + nz * nz
                if not math.isfinite(l2) or l2 < 1e-8:
                    struct.pack_into("<fff", bin_mut, at, 0.0, 1.0, 0.0)

    bin_bytes = bytes(bin_mut)
    bin_pad = (-len(bin_bytes)) % 4
    bin_bytes = bin_bytes + (b"\x00" * bin_pad)
    if doc.get("buffers"):
        doc["buffers"][0]["byteLength"] = len(bin_bytes)

    json_bytes = json.dumps(doc, separators=(",", ":")).encode("utf-8")
    json_bytes += b" " * ((-len(json_bytes)) % 4)
    out_total = 12 + 8 + len(json_bytes) + 8 + len(bin_bytes)
    repacked = (
        struct.pack("<III", 0x46546C67, 2, out_total)
        + struct.pack("<II", len(json_bytes), 0x4E4F534A)
        + json_bytes
        + struct.pack("<II", len(bin_bytes), 0x004E4942)
        + bin_bytes
    )
    path.write_bytes(repacked)
    return {
        "vertices": verts_total,
        "triangles": tris_total,
        "primitives": prims_total,
        "images": len(images),
        "bytes": len(repacked),
    }


# ---------------------------------------------------------------------------
# 8 Chinese Xianxia Asset Builders (Model in Blender +Y=Forward, +Z=Up)
# ---------------------------------------------------------------------------

def build_sword_immortal(out_path: Path) -> None:
    """青莲剑修 Sword Cultivator (~1.88m tall, +Y forward, curved robes & floating ribbons)."""
    clear_scene()
    m_robe = make_mat("CloudSilk", (0.90, 0.94, 0.98, 1.0), 0.05, 0.50, pattern="silk_cloud", accent_rgb=(0.76, 0.88, 0.96))
    m_azure = make_mat("AzureSilk", (0.14, 0.54, 0.72, 1.0), 0.14, 0.38, pattern="silk_cloud", accent_rgb=(0.94, 0.80, 0.36), double_sided=True)
    m_jade = make_mat("CeladonJade", (0.18, 0.88, 0.68, 1.0), 0.24, 0.24, pattern="jade_rune", emissive=(0.15, 0.95, 0.78), emissive_strength=0.65, double_sided=True)
    m_gold = make_mat("ImmortalGold", (0.95, 0.76, 0.28, 1.0), 0.86, 0.22, pattern="metal_filigree")
    m_skin = make_mat("WarmPorcelain", (0.96, 0.84, 0.76, 1.0), 0.02, 0.56, pattern="skin_porcelain", normal_strength=0.18)
    m_hair = make_mat("InkHair", (0.09, 0.10, 0.14, 1.0), 0.12, 0.58, pattern="hair_ink", accent_rgb=(0.18, 0.24, 0.34), normal_strength=0.75)

    objs: list[bpy.types.Object] = []

    # Flared pleated Hanfu lower skirt + inner white silk hem
    objs.append(
        make_lathe(
            "inner_skirt",
            [(0.34, 0.03), (0.31, 0.24), (0.26, 0.52), (0.21, 0.84), (0.20, 0.94)],
            segments=28,
            mat=m_robe,
            wave_amp=0.024,
            wave_freq=8,
            wave_z_min=0.03,
            wave_z_max=0.65,
            scale_xy=(1.05, 0.86),
        )
    )
    # Outer azure draped tunic panels & flared waist skirt
    objs.append(
        make_lathe(
            "outer_coat",
            [(0.37, 0.14), (0.34, 0.36), (0.25, 0.72), (0.21, 0.94), (0.26, 1.24), (0.23, 1.38)],
            segments=26,
            mat=m_azure,
            wave_amp=0.022,
            wave_freq=6,
            wave_z_min=0.14,
            wave_z_max=0.80,
            scale_xy=(1.06, 0.84),
        )
    )
    # Sculpted chest wrap & standing collar
    objs.append(make_uv_ellipsoid("chest_wrap", (0.0, 0.03, 1.18), (0.25, 0.18, 0.24), mat=m_robe))
    objs.append(make_tapered_prism("collar", 0.14, 0.12, 0.10, 18, (0.0, 0.0, 1.41), mat=m_jade))
    # Fitted waist jade belt + golden buckle & hanging jade pendant
    objs.append(make_lathe("belt", [(0.225, 0.87), (0.220, 0.96)], segments=24, mat=m_azure, scale_xy=(1.04, 0.84)))
    objs.append(make_uv_ellipsoid("belt_clasp", (0.0, 0.185, 0.91), (0.075, 0.035, 0.06), mat=m_gold))
    objs.append(make_uv_ellipsoid("jade_tassel", (0.05, 0.21, 0.78), (0.035, 0.025, 0.09), mat=m_jade))

    # Boots peaking below hem
    for sx in (-1.0, 1.0):
        objs.append(make_uv_ellipsoid(f"boot_{sx}", (sx * 0.12, 0.06, 0.07), (0.065, 0.13, 0.07), mat=m_hair))

    # Curved shoulder mantles (cloud pauldrons) & wide flowing sleeves
    for sx in (-1.0, 1.0):
        objs.append(
            make_uv_ellipsoid(
                f"pauldron_{sx}",
                (sx * 0.29, 0.0, 1.33),
                (0.14, 0.13, 0.075),
                mat=m_gold,
                rot_deg=(0.0, -sx * 18.0, 0.0),
            )
        )
        objs.append(
            make_tube_curve(
                f"sleeve_{sx}",
                [(sx * 0.26, 0.0, 1.29), (sx * 0.37, 0.04, 1.08), (sx * 0.41, 0.10, 0.88)],
                [0.095, 0.13, 0.155],
                bevel_res=4,
                res_u=8,
                mat=m_azure,
            )
        )
        objs.append(make_uv_ellipsoid(f"hand_{sx}", (sx * 0.39, 0.12, 0.84), (0.045, 0.055, 0.05), mat=m_skin))

    # Sculpted neck & face/head
    objs.append(make_tapered_prism("neck", 0.065, 0.058, 0.12, 16, (0.0, 0.01, 1.44), mat=m_skin))
    objs.append(make_uv_ellipsoid("head", (0.0, 0.02, 1.59), (0.125, 0.132, 0.145), u_seg=22, v_seg=14, mat=m_skin))

    # Ink hair dome, flowing rear hair curtain & Daoist topknot + Lotus Gold Crown + Jade Hairpin
    objs.append(make_uv_ellipsoid("hair_cap", (0.0, -0.015, 1.62), (0.134, 0.140, 0.138), u_seg=20, v_seg=12, mat=m_hair))
    objs.append(
        make_tube_curve(
            "back_hair",
            [(0.0, -0.11, 1.60), (0.0, -0.17, 1.34), (0.0, -0.22, 1.02), (0.0, -0.25, 0.74)],
            [0.125, 0.135, 0.115, 0.05],
            bevel_res=4,
            res_u=10,
            mat=m_hair,
        )
    )
    objs.append(make_uv_ellipsoid("topknot", (0.0, -0.01, 1.78), (0.062, 0.062, 0.082), mat=m_hair))
    objs.append(make_lathe("lotus_crown", [(0.085, 1.73), (0.105, 1.80), (0.070, 1.84)], segments=16, mat=m_gold, wave_amp=0.016, wave_freq=6, wave_z_min=1.73, wave_z_max=1.84))
    objs.append(make_tube_curve("hairpin", [(-0.14, -0.01, 1.79), (0.14, -0.01, 1.79)], [0.012, 0.012], bevel_res=3, res_u=4, mat=m_jade))

    # Dynamic twin floating Xianxia celestial silk ribbons (飞天仙带) arcing smoothly behind hero
    for sx in (-1.0, 1.0):
        objs.append(
            make_tube_curve(
                f"ribbon_{sx}",
                [
                    (sx * 0.22, -0.04, 1.32),
                    (sx * 0.48, -0.26, 1.54),
                    (sx * 0.56, -0.34, 1.18),
                    (sx * 0.38, -0.28, 0.72),
                    (sx * 0.44, -0.36, 0.34),
                ],
                [0.032, 0.046, 0.042, 0.032, 0.012],
                bevel_res=4,
                res_u=14,
                mat=m_jade if sx > 0 else m_azure,
            )
        )

    finalize_and_export_glb(objs, "SwordImmortal", out_path)


def build_flying_sword(out_path: Path) -> None:
    """青霜仙剑 Celestial Jian Sword (~2.2m, tip at +Y, horizontal lotus guard & sweeping tassel)."""
    clear_scene()
    m_blade = make_mat("JadeSpiritBlade", (0.24, 0.92, 0.78, 1.0), 0.56, 0.16, pattern="jade_rune", emissive=(0.20, 0.98, 0.84), emissive_strength=0.85)
    m_gold = make_mat("LotusGold", (0.96, 0.78, 0.28, 1.0), 0.88, 0.18, pattern="metal_filigree")
    m_hilt = make_mat("RosewoodHilt", (0.14, 0.16, 0.22, 1.0), 0.42, 0.44, pattern="lacquer_wood")
    m_tassel = make_mat("CrimsonSilk", (0.92, 0.20, 0.22, 1.0), 0.12, 0.42, pattern="silk_cloud", double_sided=True)

    objs: list[bpy.types.Object] = []

    # True diamond-section double-edged Chinese Jian blade tapering toward +Y
    bm = bmesh.new()
    slices = [
        (-0.22, 0.088, 0.026),
        (0.45, 0.076, 0.022),
        (1.05, 0.058, 0.017),
        (1.30, 0.034, 0.010),
        (1.46, 0.002, 0.002),
    ]
    rings = []
    for y, hw, ht in slices:
        v_r = bm.verts.new((hw, y, 0.0))
        v_u = bm.verts.new((0.0, y, ht))
        v_l = bm.verts.new((-hw, y, 0.0))
        v_d = bm.verts.new((0.0, y, -ht))
        rings.append([v_r, v_u, v_l, v_d])
    for i in range(len(rings) - 1):
        a, b = rings[i], rings[i + 1]
        for s in range(4):
            sn = (s + 1) % 4
            bm.faces.new((a[s], a[sn], b[sn], b[s]))
    # Back cap at hilt
    bm.faces.new((rings[0][3], rings[0][2], rings[0][1], rings[0][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("jian_blade")
    bm.to_mesh(mesh)
    bm.free()
    blade = link_obj(bpy.data.objects.new("jian_blade", mesh))
    assign_mat_and_smooth(blade, m_blade, smooth=False)
    objs.append(blade)

    # Raised golden spine ridge (剑脊)
    objs.append(
        make_tube_curve(
            "blade_ridge",
            [(0.0, -0.22, 0.0), (0.0, 0.45, 0.0), (0.0, 1.18, 0.0)],
            [0.024, 0.018, 0.006],
            bevel_res=3,
            res_u=6,
            mat=m_gold,
            smooth=False,
        )
    )
    # Upturned curved lotus-petal crossguard (莲花剑格)
    objs.append(
        make_tube_curve(
            "lotus_guard",
            [
                (-0.28, -0.14, 0.0),
                (-0.16, -0.23, 0.015),
                (0.0, -0.26, 0.0),
                (0.16, -0.23, 0.015),
                (0.28, -0.14, 0.0),
            ],
            [0.016, 0.042, 0.056, 0.042, 0.016],
            bevel_res=4,
            res_u=12,
            mat=m_gold,
        )
    )
    objs.append(make_uv_ellipsoid("guard_gem", (0.0, -0.26, 0.0), (0.045, 0.036, 0.036), mat=m_blade))

    # Ergonomic tapered hilt & lotus pommel
    objs.append(make_tube_curve("hilt", [(0.0, -0.28, 0.0), (0.0, -0.66, 0.0)], [0.034, 0.030], bevel_res=4, res_u=5, mat=m_hilt))
    objs.append(make_uv_ellipsoid("pommel", (0.0, -0.71, 0.0), (0.056, 0.068, 0.048), mat=m_gold))

    # Graceful flowing vermilion tassel (剑穗) trailing behind
    objs.append(
        make_tube_curve(
            "sword_tassel",
            [(0.0, -0.76, 0.0), (0.04, -0.92, -0.02), (-0.03, -1.08, -0.04), (0.02, -1.24, -0.02)],
            [0.024, 0.032, 0.024, 0.006],
            bevel_res=3,
            res_u=8,
            mat=m_tassel,
        )
    )

    finalize_and_export_glb(objs, "FlyingSword", out_path)


def build_spirit_wisp(out_path: Path) -> None:
    """魔教幽魅 Chinese Demonic Cult Phantom (~1.95m tall, +Y forward — NO robot!)."""
    clear_scene()
    m_robe = make_mat("AbyssalCultRobe", (0.11, 0.08, 0.18, 1.0), 0.16, 0.54, pattern="silk_cloud", accent_rgb=(0.38, 0.10, 0.22), double_sided=True)
    m_crimson = make_mat("BloodSilk", (0.86, 0.12, 0.18, 1.0), 0.18, 0.34, pattern="hellfire", emissive=(0.95, 0.14, 0.16), emissive_strength=0.85)
    m_mask = make_mat("PaleFoxMask", (0.94, 0.90, 0.84, 1.0), 0.06, 0.42, pattern="skin_porcelain", normal_strength=0.25)
    m_gold = make_mat("CursedGold", (0.88, 0.64, 0.22, 1.0), 0.82, 0.26, pattern="metal_filigree")
    m_horn = make_mat("ObsidianHorn", (0.18, 0.12, 0.16, 1.0), 0.45, 0.32, pattern="demon_scale")

    objs: list[bpy.types.Object] = []

    # Hovering tattered Demonic Cultist Taoist robe tapering upward to waist & wide cowl shoulders
    objs.append(
        make_lathe(
            "cult_robe",
            [(0.34, 0.26), (0.40, 0.48), (0.28, 0.82), (0.19, 1.08), (0.28, 1.38), (0.20, 1.54)],
            segments=26,
            mat=m_robe,
            wave_amp=0.055,
            wave_freq=7,
            wave_z_min=0.26,
            wave_z_max=0.92,
            cap_bottom=False,
        )
    )
    # Crimson chest sigil sash
    objs.append(make_lathe("crimson_sash", [(0.215, 1.02), (0.205, 1.13)], segments=20, mat=m_crimson))
    objs.append(make_uv_ellipsoid("blood_seal", (0.0, 0.21, 1.24), (0.075, 0.032, 0.095), mat=m_crimson))

    # 3 swirling phantom tail tendrils trailing beneath hovering skirt
    for idx, (ox, oy) in enumerate(((0.0, -0.14), (-0.18, 0.08), (0.18, 0.08))):
        objs.append(
            make_tube_curve(
                f"ghost_tail_{idx}",
                [
                    (ox, oy, 0.45),
                    (ox * 1.4, oy - 0.14, 0.28),
                    (ox * 0.6, oy - 0.28, 0.12),
                    (0.0, oy - 0.40, 0.03),
                ],
                [0.095, 0.070, 0.042, 0.010],
                bevel_res=4,
                res_u=10,
                mat=m_robe if idx != 0 else m_crimson,
            )
        )

    # Wide clawed sleeves & spectral clawed hands
    for sx in (-1.0, 1.0):
        objs.append(
            make_tube_curve(
                f"phantom_sleeve_{sx}",
                [(sx * 0.24, 0.0, 1.36), (sx * 0.38, 0.14, 1.18), (sx * 0.34, 0.30, 1.04)],
                [0.095, 0.135, 0.115],
                bevel_res=4,
                res_u=8,
                mat=m_robe,
            )
        )
        objs.append(make_uv_ellipsoid(f"claw_hand_{sx}", (sx * 0.32, 0.36, 1.02), (0.048, 0.085, 0.042), mat=m_crimson))

    # Hooded dark cowl & pale sculpted Fox/Oni Demon Mask facing +Y
    objs.append(make_uv_ellipsoid("hood_cowl", (0.0, -0.04, 1.62), (0.20, 0.21, 0.22), u_seg=20, v_seg=12, mat=m_robe))
    objs.append(make_uv_ellipsoid("fox_mask", (0.0, 0.12, 1.59), (0.145, 0.095, 0.175), u_seg=18, v_seg=12, mat=m_mask))
    # Pointed mask fox-ears & glowing crimson eyes
    for sx in (-1.0, 1.0):
        objs.append(make_tapered_prism(f"mask_ear_{sx}", 0.055, 0.008, 0.17, 10, (sx * 0.10, 0.12, 1.80), mat=m_mask, rot_deg=(0.0, sx * 12.0, 0.0)))
        objs.append(make_uv_ellipsoid(f"demon_eye_{sx}", (sx * 0.056, 0.205, 1.62), (0.036, 0.018, 0.018), mat=m_crimson, rot_deg=(0.0, -sx * 16.0, 0.0)))
        # Swept-back curved obsidian-gold demon horns (魔角)
        objs.append(
            make_tube_curve(
                f"phantom_horn_{sx}",
                [
                    (sx * 0.08, 0.08, 1.72),
                    (sx * 0.18, -0.04, 1.86),
                    (sx * 0.24, -0.22, 1.92),
                    (sx * 0.20, -0.36, 1.86),
                ],
                [0.038, 0.030, 0.018, 0.005],
                bevel_res=4,
                res_u=10,
                mat=m_horn if sx < 0 else m_gold,
            )
        )

    # Orbiting halo of 4 beveled blood-jade demonic talisman blades behind shoulders
    for k in range(4):
        ang = math.radians(45.0 + k * 90.0)
        hx = math.cos(ang) * 0.46
        hz = 1.44 + math.sin(ang) * 0.42
        objs.append(make_bevel_box(f"talisman_{k}", (hx, -0.22, hz), (0.10, 0.035, 0.28), mat=m_crimson if k % 2 == 0 else m_gold, rot_deg=(0.0, math.degrees(ang), 0.0), bevel=0.012))

    finalize_and_export_glb(objs, "SpiritWisp", out_path)


def build_realm_boss(out_path: Path) -> None:
    """血煞魔尊 Towering Crimson Demon Overlord (~3.45m tall, +Y forward — Chinese Xianxia Boss)."""
    clear_scene()
    m_obsidian = make_mat("DemonObsidian", (0.13, 0.10, 0.16, 1.0), 0.56, 0.36, pattern="demon_scale", accent_rgb=(0.28, 0.18, 0.26), normal_strength=0.85)
    m_crimson = make_mat("BloodArmor", (0.86, 0.12, 0.16, 1.0), 0.44, 0.28, pattern="demon_scale", accent_rgb=(0.98, 0.42, 0.18), double_sided=True)
    m_bronze = make_mat("ImperialBronze", (0.90, 0.62, 0.22, 1.0), 0.86, 0.24, pattern="metal_filigree")
    m_fire = make_mat("HellfireCore", (1.00, 0.36, 0.12, 1.0), 0.20, 0.22, pattern="hellfire", emissive=(1.0, 0.36, 0.10), emissive_strength=1.0)
    m_mane = make_mat("SilverDemonMane", (0.18, 0.17, 0.22, 1.0), 0.15, 0.52, pattern="hair_ink")

    objs: list[bpy.types.Object] = []

    # Wide-stance armored war-boots + greaves + scalloped layered Demon War-Skirt
    for sx in (-1.0, 1.0):
        objs.append(make_tapered_prism(f"greave_{sx}", 0.22, 0.19, 0.92, 14, (sx * 0.34, 0.04, 0.46), mat=m_obsidian))
        objs.append(make_uv_ellipsoid(f"sabaton_{sx}", (sx * 0.34, 0.15, 0.12), (0.16, 0.26, 0.13), mat=m_bronze))
    objs.append(
        make_lathe(
            "war_skirt",
            [(0.78, 0.44), (0.72, 0.72), (0.54, 1.05), (0.44, 1.24)],
            segments=28,
            mat=m_obsidian,
            wave_amp=0.06,
            wave_freq=8,
            wave_z_min=0.44,
            wave_z_max=1.10,
            scale_xy=(1.08, 0.85),
            cap_bottom=False,
        )
    )
    # Waist beast-buckle belt & crimson tassets
    objs.append(make_lathe("war_belt", [(0.48, 1.16), (0.47, 1.32)], segments=24, mat=m_crimson, scale_xy=(1.08, 0.86)))
    objs.append(make_uv_ellipsoid("belt_skull", (0.0, 0.42, 1.24), (0.20, 0.10, 0.16), mat=m_bronze))

    # Broad sculpted Demon Lord chest plate + glowing hellfire core
    objs.append(make_uv_ellipsoid("torso_armor", (0.0, 0.0, 1.72), (0.64, 0.42, 0.52), u_seg=22, v_seg=14, mat=m_obsidian))
    objs.append(make_uv_ellipsoid("chest_plate", (0.0, 0.28, 1.74), (0.44, 0.22, 0.34), mat=m_crimson))
    objs.append(make_uv_ellipsoid("hell_core", (0.0, 0.46, 1.76), (0.18, 0.10, 0.18), mat=m_fire))

    # Massive Taotie horned pauldrons + muscular arms & spiked gauntlets
    for sx in (-1.0, 1.0):
        objs.append(
            make_uv_ellipsoid(
                f"pauldron_{sx}",
                (sx * 0.78, 0.02, 2.04),
                (0.32, 0.30, 0.22),
                mat=m_crimson,
                rot_deg=(0.0, -sx * 16.0, 0.0),
            )
        )
        # Upturned curved spikes on pauldrons
        objs.append(
            make_tube_curve(
                f"pauldron_horn_{sx}",
                [(sx * 0.84, 0.02, 2.16), (sx * 1.05, 0.0, 2.38), (sx * 1.12, -0.06, 2.64)],
                [0.095, 0.065, 0.015],
                bevel_res=4,
                res_u=8,
                mat=m_bronze,
            )
        )
        # Muscular upper + lower arms & clawed gauntlets
        objs.append(
            make_tube_curve(
                f"arm_{sx}",
                [(sx * 0.78, 0.02, 1.94), (sx * 0.90, 0.12, 1.56), (sx * 0.84, 0.36, 1.24)],
                [0.18, 0.16, 0.19],
                bevel_res=4,
                res_u=10,
                mat=m_obsidian,
            )
        )
        objs.append(make_uv_ellipsoid(f"gauntlet_{sx}", (sx * 0.83, 0.42, 1.20), (0.16, 0.20, 0.17), mat=m_bronze))

    # Sweeping crimson demon war-cloak billowing behind (-Y)
    objs.append(
        make_tube_curve(
            "cloak_center",
            [(0.0, -0.32, 2.02), (0.0, -0.58, 1.42), (0.0, -0.78, 0.74), (0.0, -0.92, 0.24)],
            [0.44, 0.56, 0.62, 0.28],
            bevel_res=4,
            res_u=10,
            mat=m_crimson,
        )
    )

    # Fierce Demon Lord Head, glowing eyes, silver-dark mane, gold crown & curved Dragon Horns
    objs.append(make_uv_ellipsoid("boss_head", (0.0, 0.08, 2.42), (0.28, 0.29, 0.32), u_seg=22, v_seg=14, mat=m_obsidian))
    objs.append(make_uv_ellipsoid("boss_jaw", (0.0, 0.20, 2.30), (0.20, 0.20, 0.16), mat=m_crimson))
    objs.append(make_uv_ellipsoid("boss_mane", (0.0, -0.14, 2.34), (0.34, 0.26, 0.44), mat=m_mane))
    objs.append(make_lathe("demon_crown", [(0.24, 2.62), (0.30, 2.82), (0.20, 2.86)], segments=16, mat=m_bronze, wave_amp=0.05, wave_freq=5, wave_z_min=2.62, wave_z_max=2.86))

    for sx in (-1.0, 1.0):
        objs.append(make_uv_ellipsoid(f"boss_eye_{sx}", (sx * 0.11, 0.34, 2.46), (0.065, 0.032, 0.030), mat=m_fire, rot_deg=(0.0, -sx * 18.0, 0.0)))
        objs.append(
            make_tube_curve(
                f"dragon_horn_{sx}",
                [
                    (sx * 0.18, 0.12, 2.64),
                    (sx * 0.44, 0.06, 2.90),
                    (sx * 0.62, -0.06, 3.24),
                    (sx * 0.52, -0.16, 3.52),
                ],
                [0.105, 0.082, 0.050, 0.012],
                bevel_res=4,
                res_u=12,
                mat=m_bronze,
            )
        )

    # Giant Iconic Floating Demonic Flame Dharma Halo (业火血轮) behind shoulders
    objs.append(
        make_torus_ring(
            "dharma_wheel",
            major_r=1.18,
            minor_r=0.075,
            major_seg=36,
            minor_seg=12,
            center=(0.0, -0.58, 2.30),
            rot_deg=(90.0, 0.0, 0.0),
            mat=m_bronze,
        )
    )
    for k in range(8):
        ang = (k / 8.0) * math.tau
        ca, sa = math.cos(ang), math.sin(ang)
        p0 = (ca * 1.18, -0.58, 2.30 + sa * 1.18)
        p1 = (ca * 1.42, -0.56, 2.30 + sa * 1.42)
        p2 = (ca * 1.62 + sa * 0.12, -0.54, 2.30 + sa * 1.62 - ca * 0.12)
        objs.append(
            make_tube_curve(
                f"flame_prong_{k}",
                [p0, p1, p2],
                [0.075, 0.055, 0.010],
                bevel_res=3,
                res_u=6,
                mat=m_fire if k % 2 == 0 else m_crimson,
            )
        )

    finalize_and_export_glb(objs, "RealmBoss", out_path)


def build_spirit_deer(out_path: Path) -> None:
    """九色仙鹿 Celestial Spirit Deer (~1.95m tall with golden antlers, +Y forward)."""
    clear_scene()
    m_coat = make_mat("PearlJadeCoat", (0.93, 0.96, 0.94, 1.0), 0.06, 0.44, pattern="deer_coat", accent_rgb=(0.26, 0.88, 0.76), emissive=(0.24, 0.90, 0.78), emissive_strength=0.35)
    m_gold = make_mat("AntlerGold", (0.96, 0.80, 0.28, 1.0), 0.84, 0.22, pattern="metal_filigree")
    m_jade = make_mat("SpiritJade", (0.20, 0.90, 0.72, 1.0), 0.26, 0.22, pattern="jade_rune", emissive=(0.18, 0.95, 0.76), emissive_strength=0.55)
    m_hoof = make_mat("ObsidianHoof", (0.16, 0.18, 0.22, 1.0), 0.45, 0.35, pattern="demon_scale")

    objs: list[bpy.types.Object] = []

    # Sculpted organic body + chest + haunches
    objs.append(make_uv_ellipsoid("torso", (0.0, 0.0, 0.92), (0.24, 0.54, 0.23), u_seg=22, v_seg=14, mat=m_coat))
    objs.append(make_uv_ellipsoid("chest", (0.0, 0.34, 0.96), (0.22, 0.22, 0.23), mat=m_coat))
    objs.append(make_uv_ellipsoid("spirit_saddle", (0.0, 0.02, 1.04), (0.245, 0.28, 0.14), mat=m_jade))
    objs.append(make_tube_curve("tail", [(0.0, -0.48, 0.98), (0.0, -0.62, 1.04), (0.0, -0.68, 0.92)], [0.065, 0.075, 0.020], bevel_res=3, res_u=6, mat=m_coat))

    # 4 slender bent-joint legs + hooves
    for sx in (-1.0, 1.0):
        for sy_tag, y_top, y_knee, y_foot in (("front", 0.34, 0.37, 0.34), ("rear", -0.34, -0.40, -0.36)):
            objs.append(
                make_tube_curve(
                    f"leg_{sx}_{sy_tag}",
                    [(sx * 0.14, y_top, 0.84), (sx * 0.15, y_knee, 0.44), (sx * 0.14, y_foot, 0.06)],
                    [0.082, 0.048, 0.036],
                    bevel_res=4,
                    res_u=8,
                    mat=m_coat,
                )
            )
            objs.append(make_tapered_prism(f"hoof_{sx}_{sy_tag}", 0.045, 0.038, 0.07, 12, (sx * 0.14, y_foot, 0.035), mat=m_hoof))

    # Graceful S-curved neck + sculpted deer head + muzzle + ears + jade eyes
    objs.append(
        make_tube_curve(
            "neck",
            [(0.0, 0.38, 0.98), (0.0, 0.46, 1.24), (0.0, 0.50, 1.46)],
            [0.145, 0.105, 0.088],
            bevel_res=4,
            res_u=8,
            mat=m_coat,
        )
    )
    objs.append(make_uv_ellipsoid("head", (0.0, 0.56, 1.52), (0.115, 0.18, 0.115), mat=m_coat, rot_deg=(-14.0, 0.0, 0.0)))
    objs.append(make_uv_ellipsoid("muzzle", (0.0, 0.72, 1.47), (0.062, 0.10, 0.062), mat=m_coat, rot_deg=(-18.0, 0.0, 0.0)))
    objs.append(make_uv_ellipsoid("nose", (0.0, 0.80, 1.45), (0.032, 0.030, 0.025), mat=m_hoof))

    for sx in (-1.0, 1.0):
        objs.append(make_uv_ellipsoid(f"eye_{sx}", (sx * 0.085, 0.62, 1.54), (0.024, 0.026, 0.024), mat=m_jade))
        objs.append(
            make_uv_ellipsoid(
                f"ear_{sx}",
                (sx * 0.13, 0.45, 1.61),
                (0.038, 0.095, 0.028),
                mat=m_coat,
                rot_deg=(28.0, 0.0, sx * 34.0),
            )
        )
        # Lush multi-tine curved golden antlers (仙鹿金角)
        objs.append(
            make_tube_curve(
                f"antler_main_{sx}",
                [
                    (sx * 0.06, 0.50, 1.60),
                    (sx * 0.16, 0.46, 1.78),
                    (sx * 0.24, 0.42, 1.96),
                    (sx * 0.22, 0.44, 2.12),
                ],
                [0.028, 0.022, 0.015, 0.005],
                bevel_res=4,
                res_u=10,
                mat=m_gold,
            )
        )
        objs.append(
            make_tube_curve(
                f"antler_tine1_{sx}",
                [(sx * 0.13, 0.48, 1.72), (sx * 0.18, 0.60, 1.84), (sx * 0.16, 0.66, 1.94)],
                [0.018, 0.012, 0.004],
                bevel_res=3,
                res_u=6,
                mat=m_gold,
            )
        )
        objs.append(
            make_tube_curve(
                f"antler_tine2_{sx}",
                [(sx * 0.20, 0.44, 1.88), (sx * 0.30, 0.50, 1.98), (sx * 0.33, 0.54, 2.08)],
                [0.015, 0.010, 0.004],
                bevel_res=3,
                res_u=6,
                mat=m_gold,
            )
        )

    finalize_and_export_glb(objs, "SpiritDeer", out_path)


def build_jade_pagoda(out_path: Path) -> None:
    """飞檐云阁 Three-Tier Octagonal Curved-Eave Chinese Cloud Pavilion (~11.8m tall)."""
    clear_scene()
    m_jade_stone = make_mat("WhiteJadeStone", (0.84, 0.88, 0.86, 1.0), 0.06, 0.66, pattern="jade_stone", normal_strength=0.75)
    m_vermilion = make_mat("VermilionLacquer", (0.72, 0.16, 0.15, 1.0), 0.16, 0.40, pattern="lacquer_wood", normal_strength=0.55)
    m_tile = make_mat("EmeraldGlazeTile", (0.14, 0.58, 0.48, 1.0), 0.26, 0.30, pattern="glaze_tile", accent_rgb=(0.24, 0.78, 0.62), normal_strength=0.90)
    m_gold = make_mat("PagodaGold", (0.94, 0.75, 0.26, 1.0), 0.86, 0.22, pattern="metal_filigree")

    objs: list[bpy.types.Object] = []

    # Two-tier octagonal Sumeru white-jade stone plinth
    objs.append(make_tapered_prism("plinth_1", 4.6, 4.4, 0.80, 8, (0.0, 0.0, 0.40), mat=m_jade_stone, smooth=False))
    objs.append(make_tapered_prism("plinth_2", 3.9, 3.8, 0.45, 8, (0.0, 1.02, 0.22), mat=m_jade_stone, smooth=False))

    # Three diminishing pavilion tiers with cylindrical vermilion pillars & curved flying eaves
    tiers = [
        # (z_floor, pillar_ring_r, height, core_r, roof_top_r, roof_outer_r, roof_h, eave_lift)
        (1.25, 2.95, 2.75, 1.95, 2.05, 4.25, 1.20, 0.68),
        (4.85, 2.25, 2.20, 1.48, 1.55, 3.35, 1.05, 0.58),
        (7.75, 1.58, 1.75, 1.02, 0.85, 2.55, 1.00, 0.52),
    ]
    for t_idx, (zf, pr, h, cr, r_top, r_out, rh, lift) in enumerate(tiers):
        # Inner sanctuary core & golden beam ring
        objs.append(make_tapered_prism(f"core_{t_idx}", cr, cr * 0.96, h, 8, (0.0, 0.0, zf + h * 0.5), mat=m_jade_stone if t_idx % 2 == 1 else m_vermilion, smooth=False))
        objs.append(make_tapered_prism(f"beam_{t_idx}", pr + 0.18, pr + 0.18, 0.22, 8, (0.0, 0.0, zf + h - 0.11), mat=m_gold, smooth=False))
        # 8 cylindrical vermilion lacquer pillars
        for k in range(8):
            ang = (k + 0.5) * (math.tau / 8.0)
            objs.append(make_tapered_prism(f"pillar_{t_idx}_{k}", 0.17, 0.15, h, 12, (pr * math.cos(ang), pr * math.sin(ang), zf + h * 0.5), mat=m_vermilion))
        # Concave curved octagonal flying-eave roof
        objs.extend(
            make_curved_roof_tier(
                f"tier_{t_idx}",
                top_r=r_top,
                outer_r=r_out,
                z_base=zf + h - 0.05,
                height=rh,
                eave_lift=lift,
                sides=8,
                mat_tile=m_tile,
                mat_ridge=m_gold,
                mat_gold=m_gold,
            )
        )

    # Golden lotus-gourd pagoda finial spire (金顶宝刹)
    objs.append(
        make_lathe(
            "lotus_spire",
            [
                (0.75, 9.80),
                (0.50, 10.05),
                (0.32, 10.25),
                (0.42, 10.48),
                (0.22, 10.75),
                (0.28, 10.95),
                (0.14, 11.20),
                (0.03, 11.75),
            ],
            segments=20,
            mat=m_gold,
        )
    )

    finalize_and_export_glb(objs, "JadePagoda", out_path)


def build_practice_target(out_path: Path) -> None:
    """演武圆靶 Traditional Round Martial-Arts Target on curved wooden easel (~2.25m tall)."""
    clear_scene()
    m_wood = make_mat("CedarEasel", (0.44, 0.26, 0.16, 1.0), 0.08, 0.68, pattern="lacquer_wood")
    m_red = make_mat("VermilionRing", (0.88, 0.18, 0.18, 1.0), 0.14, 0.36, pattern="bullseye")
    m_ivory = make_mat("IvoryFace", (0.95, 0.93, 0.87, 1.0), 0.08, 0.44, pattern="bullseye")
    m_gold = make_mat("BullseyeGold", (0.98, 0.78, 0.22, 1.0), 0.86, 0.22, pattern="metal_filigree")

    objs: list[bpy.types.Object] = []

    # Curved A-frame wooden easel stand + rear brace
    for sx in (-1.0, 1.0):
        objs.append(
            make_tube_curve(
                f"easel_leg_{sx}",
                [(sx * 0.62, 0.14, 0.04), (sx * 0.46, 0.04, 0.86), (sx * 0.18, 0.0, 1.65)],
                [0.068, 0.058, 0.048],
                bevel_res=4,
                res_u=8,
                mat=m_wood,
            )
        )
        objs.append(make_uv_ellipsoid(f"foot_{sx}", (sx * 0.63, 0.14, 0.05), (0.095, 0.18, 0.055), mat=m_wood))
    objs.append(make_tube_curve("rear_prop", [(0.0, -0.68, 0.05), (0.0, -0.28, 0.75), (0.0, -0.02, 1.48)], [0.062, 0.055, 0.045], bevel_res=4, res_u=6, mat=m_wood))
    objs.append(make_tube_curve("crossbar", [(-0.56, 0.06, 0.72), (0.0, 0.08, 0.75), (0.56, 0.06, 0.72)], [0.055, 0.062, 0.055], bevel_res=3, res_u=6, mat=m_wood))

    # Concentric round bullseye target facing +Y & -Y (rotated around X by 90 deg)
    center = (0.0, 0.04, 1.52)
    rot = (90.0, 0.0, 0.0)
    objs.append(make_torus_ring("rim_wood", 0.84, 0.08, major_seg=32, minor_seg=10, center=center, rot_deg=rot, mat=m_wood))
    objs.append(make_tapered_prism("disc_red_outer", 0.82, 0.82, 0.10, 32, center, mat=m_red, rot_deg=rot))
    objs.append(make_tapered_prism("disc_ivory", 0.58, 0.58, 0.125, 32, center, mat=m_ivory, rot_deg=rot))
    objs.append(make_tapered_prism("disc_red_inner", 0.36, 0.36, 0.145, 28, center, mat=m_red, rot_deg=rot))
    objs.append(make_tapered_prism("bullseye_gold", 0.18, 0.18, 0.17, 24, center, mat=m_gold, rot_deg=rot))

    finalize_and_export_glb(objs, "PracticeTarget", out_path)


def build_sky_target(out_path: Path) -> None:
    """悬浮八卦灵环 Celestial Bagua Sky Ring Target (~2.2m diameter)."""
    clear_scene()
    m_obsidian = make_mat("ObsidianBagua", (0.15, 0.18, 0.25, 1.0), 0.54, 0.30, pattern="demon_scale")
    m_jade = make_mat("BaguaJade", (0.20, 0.92, 0.76, 1.0), 0.30, 0.20, pattern="jade_rune", emissive=(0.18, 0.96, 0.80), emissive_strength=0.85)
    m_gold = make_mat("SpiritGold", (0.98, 0.80, 0.26, 1.0), 0.88, 0.18, pattern="metal_filigree", emissive=(1.0, 0.78, 0.24), emissive_strength=0.60)

    objs: list[bpy.types.Object] = []
    rot = (90.0, 0.0, 0.0)

    # Outer beveled obsidian ring + inner jade ring + golden filigree accent ring
    objs.append(make_torus_ring("outer_bagua", 0.98, 0.10, major_seg=36, minor_seg=12, rot_deg=rot, mat=m_obsidian))
    objs.append(make_torus_ring("inner_jade", 0.64, 0.075, major_seg=32, minor_seg=12, rot_deg=rot, mat=m_jade))
    objs.append(make_torus_ring("gold_trim", 0.82, 0.036, major_seg=32, minor_seg=10, rot_deg=rot, mat=m_gold))

    # 8 radial Bagua compass spoke brackets around ring
    for k in range(8):
        ang = (k / 8.0) * math.tau
        cx, cz = math.cos(ang) * 0.98, math.sin(ang) * 0.98
        objs.append(make_bevel_box(f"bagua_tab_{k}", (cx, 0.0, cz), (0.14, 0.14, 0.24), mat=m_gold if k % 2 == 0 else m_jade, rot_deg=(0.0, -math.degrees(ang), 0.0), bevel=0.018))

    # Central faceted floating golden Spirit Crystal diamond core
    objs.append(make_tapered_prism("crystal_top", 0.28, 0.01, 0.34, 6, (0.0, 0.0, 0.17), mat=m_gold, smooth=False))
    objs.append(make_tapered_prism("crystal_bot", 0.01, 0.28, 0.34, 6, (0.0, 0.0, -0.17), mat=m_gold, smooth=False))

    finalize_and_export_glb(objs, "SkyTarget", out_path)


def generate_all(out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    builders = [
        ("sword-immortal.glb", build_sword_immortal),
        ("flying-sword.glb", build_flying_sword),
        ("spirit-wisp.glb", build_spirit_wisp),
        ("realm-boss.glb", build_realm_boss),
        ("spirit-deer.glb", build_spirit_deer),
        ("jade-pagoda.glb", build_jade_pagoda),
        ("practice-target.glb", build_practice_target),
        ("sky-target.glb", build_sky_target),
    ]
    print(f"Generating {len(builders)} Xianxia GLB models via Blender {bpy.app.version_string}...")
    try:
        for fname, fn in builders:
            fn(out_dir / fname)
    finally:
        clear_scene()


def parse_args() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "showcases" / "ai-3d-games" / "xianxia_cloud_realm" / "assets",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    generate_all(args.out_dir)
