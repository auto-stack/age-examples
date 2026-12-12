#!/usr/bin/env python3
"""Headless Blender 5.3 generator for high-fidelity CS PBR GLB models & Dust2 architecture.

Usage:
  blender --background --factory-startup --python tools/blender_cs_models.py -- --out <assets_dir>
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Euler, Vector


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0


def make_mat(name: str, rgba: tuple[float, float, float, float], metallic: float, roughness: float, emissive=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    _ = emissive
    return mat


def _finish_obj(obj, mat, bevel_width: float = 0.0, smooth: bool = False):
    obj.data.materials.append(mat)
    if bevel_width > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_width
        mod.segments = 2
        mod.limit_method = "ANGLE"
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    bpy.ops.object.select_all(action="DESELECT")
    return obj


def add_box(name: str, center: tuple[float, float, float], size: tuple[float, float, float], mat, rot=(0.0, 0.0, 0.0), bevel: float = 0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish_obj(obj, mat, bevel_width=bevel)


def add_cyl(name: str, center: tuple[float, float, float], radius: float, depth: float, mat, rot=(0.0, 0.0, 0.0), verts: int = 16, smooth: bool = True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=center, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    return _finish_obj(obj, mat, smooth=smooth)


def add_sphere(name: str, center: tuple[float, float, float], radius: float, mat, scale=(1.0, 1.0, 1.0), segs: int = 16, rings: int = 10, smooth: bool = True):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=radius, location=center)
    obj = bpy.context.active_object
    obj.name = name
    if scale != (1.0, 1.0, 1.0):
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _finish_obj(obj, mat, smooth=smooth)


def add_archway(name: str, center: tuple[float, float, float], span_x: float, pillar_h: float, thickness: float, depth: float, mat, rot_z: float = 0.0):
    """Build a true curved semicircular sandstone archway using bmesh extrusions."""
    objs = []
    half_x = span_x * 0.5
    inner_r = max(0.4, half_x - thickness)
    outer_r = half_x
    objs.append(add_box(f"{name}_L", (-half_x + thickness * 0.5, 0.0, pillar_h * 0.5), (thickness, depth, pillar_h), mat, bevel=0.04))
    objs.append(add_box(f"{name}_R", (half_x - thickness * 0.5, 0.0, pillar_h * 0.5), (thickness, depth, pillar_h), mat, bevel=0.04))

    mesh = bpy.data.meshes.new(f"{name}_arch")
    bm = bmesh.new()
    segs = 10
    y0, y1 = -depth * 0.5, depth * 0.5
    front_in, front_out, back_in, back_out = [], [], [], []
    for i in range(segs + 1):
        ang = math.pi * (i / segs)
        ca, sa = math.cos(ang), math.sin(ang)
        front_in.append(bm.verts.new((ca * inner_r, y0, pillar_h + sa * inner_r)))
        front_out.append(bm.verts.new((ca * outer_r, y0, pillar_h + sa * outer_r)))
        back_in.append(bm.verts.new((ca * inner_r, y1, pillar_h + sa * inner_r)))
        back_out.append(bm.verts.new((ca * outer_r, y1, pillar_h + sa * outer_r)))
    for i in range(segs):
        bm.faces.new((front_in[i], front_out[i], front_out[i + 1], front_in[i + 1]))
        bm.faces.new((back_in[i + 1], back_out[i + 1], back_out[i], back_in[i]))
        bm.faces.new((front_out[i], back_out[i], back_out[i + 1], front_out[i + 1]))
        bm.faces.new((back_in[i], front_in[i], front_in[i + 1], back_in[i + 1]))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    arch_obj = bpy.data.objects.new(f"{name}_arch", mesh)
    bpy.context.collection.objects.link(arch_obj)
    arch_obj.data.materials.append(mat)
    objs.append(arch_obj)

    parent = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(parent)
    for o in objs:
        o.parent = parent
    parent.location = center
    parent.rotation_euler = (0.0, 0.0, rot_z)
    bpy.context.view_layer.update()
    return objs


def export_glb(out_path: Path) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    for obj in meshes:
        obj.select_set(True)
    if meshes:
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
        if len(meshes) > 1:
            bpy.ops.object.join()
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH":
            obj.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        use_selection=True,
    )


def build_ct_police(out_path: Path) -> None:
    """CT SWAT Police operator facing glTF -Z (Blender +Y), feet at Z=0 (glTF Y=0)."""
    clear_scene()
    m_navy = make_mat("CT Navy", (0.11, 0.19, 0.36, 1.0), 0.12, 0.62)
    m_kevlar = make_mat("Kevlar", (0.14, 0.16, 0.21, 1.0), 0.35, 0.45)
    m_visor = make_mat("Visor", (0.14, 0.84, 0.96, 1.0), 0.15, 0.15, emissive=(0.12, 0.68, 0.90))
    m_tan = make_mat("Tan Gear", (0.64, 0.50, 0.38, 1.0), 0.05, 0.72)

    # Boots + Legs + Knee pads
    for sx in (-0.14, 0.14):
        add_box("Boot", (sx, 0.05, 0.09), (0.17, 0.32, 0.18), m_kevlar, bevel=0.025)
        add_cyl("Leg", (sx, 0.0, 0.44), 0.095, 0.56, m_navy, verts=14)
        add_sphere("KneePad", (sx, 0.09, 0.43), 0.065, m_kevlar, scale=(1.0, 0.65, 1.15), segs=12, rings=8)

    # Belt, Pouches, Torso & Kevlar Plate Carrier
    add_cyl("Belt", (0.0, 0.0, 0.75), 0.22, 0.11, m_kevlar, verts=16)
    add_box("Torso", (0.0, 0.0, 1.06), (0.44, 0.28, 0.50), m_navy, bevel=0.04)
    add_box("PlateCarrier", (0.0, 0.02, 1.08), (0.46, 0.33, 0.40), m_kevlar, bevel=0.035)
    add_box("ChestMagPouches", (0.0, 0.18, 0.99), (0.30, 0.07, 0.16), m_kevlar, bevel=0.015)
    add_box("CTBadge", (0.0, 0.19, 1.18), (0.18, 0.02, 0.055), m_visor)
    add_box("Backpack", (0.0, -0.18, 1.08), (0.30, 0.12, 0.34), m_kevlar, bevel=0.03)
    add_cyl("RadioAnt", (-0.14, -0.20, 1.32), 0.012, 0.22, m_kevlar, verts=8)

    # Arms (weapon-ready forward toward +Y)
    for sx in (-0.28, 0.28):
        add_cyl("Shoulder", (sx, 0.04, 1.16), 0.075, 0.28, m_navy, rot=(math.radians(32), 0.0, 0.0), verts=12)
        add_cyl("Forearm", (sx * 0.85, 0.20, 1.02), 0.058, 0.26, m_navy, rot=(math.radians(78), 0.0, 0.0), verts=12)
        add_sphere("Glove", (sx * 0.78, 0.33, 0.99), 0.055, m_tan, segs=10, rings=8)

    # Head, Balaclava, Rounded Tactical Helmet & Curved Visor Goggles (facing +Y)
    add_sphere("Head", (0.0, 0.0, 1.45), 0.145, m_tan, segs=16, rings=10)
    add_sphere("Helmet", (0.0, -0.01, 1.50), 0.172, m_kevlar, scale=(1.02, 1.08, 0.96), segs=18, rings=12)
    add_box("HelmetRim", (0.0, 0.03, 1.46), (0.34, 0.30, 0.07), m_kevlar, bevel=0.015)
    add_cyl("Goggles", (0.0, 0.12, 1.47), 0.115, 0.065, m_visor, verts=16)

    export_glb(out_path)


def build_weapon_rifle(out_path: Path) -> None:
    """AK-47 Carbine pointing Blender +Y (glTF -Z)."""
    clear_scene()
    m_steel = make_mat("Steel", (0.14, 0.16, 0.20, 1.0), 0.85, 0.30)
    m_wood = make_mat("Walnut", (0.46, 0.22, 0.10, 1.0), 0.04, 0.62)
    m_bakelite = make_mat("Bakelite", (0.58, 0.23, 0.10, 1.0), 0.10, 0.45)
    m_sight = make_mat("Tritium", (0.18, 0.95, 0.45, 1.0), 0.10, 0.20, emissive=(0.18, 0.90, 0.42))

    add_box("Receiver", (0.0, 0.05, 0.0), (0.054, 0.34, 0.068), m_steel, bevel=0.008)
    add_cyl("Barrel", (0.0, 0.44, 0.014), 0.013, 0.48, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=14)
    add_cyl("MuzzleBrake", (0.0, 0.70, 0.014), 0.018, 0.06, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=14)
    add_cyl("GasTube", (0.0, 0.32, 0.038), 0.011, 0.24, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=12)
    add_box("FrontSightPost", (0.0, 0.60, 0.052), (0.012, 0.022, 0.034), m_steel)
    add_sphere("FrontSightDot", (0.0, 0.60, 0.066), 0.0055, m_sight, segs=8, rings=6)
    add_box("RearSight", (0.0, -0.06, 0.046), (0.022, 0.042, 0.018), m_steel)

    add_box("Stock", (0.0, -0.24, -0.025), (0.044, 0.24, 0.088), m_wood, rot=(-0.08, 0.0, 0.0), bevel=0.010)
    add_box("Handguard", (0.0, 0.28, -0.004), (0.052, 0.18, 0.052), m_wood, bevel=0.010)
    add_box("PistolGrip", (0.0, -0.06, -0.072), (0.036, 0.048, 0.095), m_wood, rot=(0.24, 0.0, 0.0), bevel=0.008)
    # Curved AK banana mag
    add_box("MagTop", (0.0, 0.11, -0.085), (0.036, 0.066, 0.095), m_bakelite, rot=(-0.18, 0.0, 0.0), bevel=0.006)
    add_box("MagBot", (0.0, 0.14, -0.165), (0.035, 0.062, 0.085), m_bakelite, rot=(-0.42, 0.0, 0.0), bevel=0.006)

    export_glb(out_path)


def build_weapon_awp(out_path: Path) -> None:
    """AWP Magnum Sniper pointing Blender +Y (glTF -Z)."""
    clear_scene()
    m_olive = make_mat("AWP Olive", (0.18, 0.29, 0.17, 1.0), 0.18, 0.54)
    m_steel = make_mat("Fluted Steel", (0.10, 0.12, 0.15, 1.0), 0.88, 0.26)
    m_lens = make_mat("Optic Lens", (0.14, 0.78, 0.98, 1.0), 0.20, 0.10, emissive=(0.12, 0.75, 0.95))

    add_box("Chassis", (0.0, -0.02, -0.01), (0.058, 0.48, 0.078), m_olive, bevel=0.010)
    add_box("Stock", (0.0, -0.30, -0.02), (0.050, 0.24, 0.092), m_olive, bevel=0.010)
    add_box("CheekRest", (0.0, -0.28, 0.032), (0.046, 0.14, 0.026), m_steel, bevel=0.006)
    add_cyl("Barrel", (0.0, 0.48, 0.022), 0.015, 0.60, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)
    add_box("MuzzleBrake", (0.0, 0.80, 0.022), (0.042, 0.075, 0.036), m_steel, bevel=0.006)
    # Scope tube + flared front bell + rings + lens
    add_cyl("ScopeTube", (0.0, 0.05, 0.078), 0.021, 0.28, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)
    add_cyl("ScopeBell", (0.0, 0.20, 0.078), 0.028, 0.07, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)
    add_cyl("ScopeEye", (0.0, -0.10, 0.078), 0.025, 0.05, m_steel, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)
    add_cyl("OpticFront", (0.0, 0.236, 0.078), 0.023, 0.008, m_lens, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)
    add_box("Ring1", (0.0, 0.01, 0.046), (0.026, 0.036, 0.032), m_steel)
    add_box("Ring2", (0.0, 0.13, 0.046), (0.026, 0.036, 0.032), m_steel)
    add_box("Mag", (0.0, 0.10, -0.082), (0.040, 0.072, 0.085), m_steel, bevel=0.006)

    export_glb(out_path)


def build_weapon_deagle(out_path: Path) -> None:
    """Desert Eagle pointing Blender +Y (glTF -Z)."""
    clear_scene()
    m_chrome = make_mat("Brushed Chrome", (0.76, 0.79, 0.84, 1.0), 0.90, 0.22)
    m_grip = make_mat("Polymer Grip", (0.09, 0.10, 0.12, 1.0), 0.20, 0.68)
    m_sight = make_mat("Tritium", (0.20, 0.96, 0.50, 1.0), 0.10, 0.20, emissive=(0.18, 0.92, 0.45))

    add_box("Slide", (0.0, 0.09, 0.020), (0.044, 0.28, 0.050), m_chrome, bevel=0.007)
    add_cyl("Bore", (0.0, 0.232, 0.022), 0.011, 0.016, m_grip, rot=(math.pi * 0.5, 0.0, 0.0), verts=12)
    add_box("Frame", (0.0, 0.05, -0.016), (0.040, 0.22, 0.026), m_chrome, bevel=0.004)
    add_box("Grip", (0.0, -0.02, -0.076), (0.036, 0.056, 0.110), m_grip, rot=(0.24, 0.0, 0.0), bevel=0.008)
    add_sphere("FrontSight", (0.0, 0.21, 0.050), 0.006, m_sight, segs=8, rings=6)

    export_glb(out_path)


def build_weapon_knife(out_path: Path) -> None:
    """Tactical Combat Knife pointing Blender +Y (glTF -Z)."""
    clear_scene()
    m_blade = make_mat("Tempered Steel", (0.80, 0.84, 0.90, 1.0), 0.92, 0.20)
    m_grip = make_mat("Wrapped Grip", (0.11, 0.13, 0.16, 1.0), 0.25, 0.64)

    add_box("Blade", (0.0, 0.15, 0.008), (0.010, 0.22, 0.040), m_blade, bevel=0.003)
    add_box("Tip", (0.0, 0.28, 0.014), (0.008, 0.06, 0.022), m_blade, rot=(-0.22, 0.0, 0.0), bevel=0.002)
    add_box("Guard", (0.0, 0.03, 0.0), (0.040, 0.018, 0.072), m_grip, bevel=0.004)
    add_cyl("Handle", (0.0, -0.05, 0.0), 0.018, 0.13, m_grip, rot=(math.pi * 0.5, 0.0, 0.0), verts=12)

    export_glb(out_path)


def build_range_target(out_path: Path, *, moving: bool) -> None:
    """Shooting range humanoid target facing Blender -Y (glTF +Z), feet at Z=0."""
    clear_scene()
    m_frame = make_mat("Frame", (0.20, 0.22, 0.26, 1.0), 0.65, 0.42)
    m_board = make_mat(
        "Board",
        (0.96, 0.70, 0.18, 1.0) if moving else (0.90, 0.87, 0.80, 1.0),
        0.08,
        0.58,
    )
    m_sil = make_mat("Silhouette", (0.12, 0.14, 0.18, 1.0), 0.10, 0.72)
    m_red = make_mat("Bullseye", (0.92, 0.15, 0.15, 1.0), 0.08, 0.35, emissive=(0.88, 0.12, 0.12))

    add_box("Base", (0.0, 0.0, 0.05), (0.86, 0.60, 0.10), m_frame, bevel=0.02)
    add_cyl("Post", (0.0, 0.02, 0.48), 0.055, 0.82, m_frame, verts=12)
    if moving:
        for sx in (-0.34, 0.34):
            add_cyl("Wheel", (sx, -0.22, 0.08), 0.08, 0.06, m_frame, rot=(0.0, math.pi * 0.5, 0.0), verts=12)

    # Torso & Head boards + circular concentric bullseyes facing -Y
    add_box("TorsoBoard", (0.0, 0.0, 1.02), (0.76, 0.08, 0.78), m_board, bevel=0.025)
    add_cyl("TorsoOuter", (0.0, -0.044, 1.05), 0.27, 0.015, m_sil, rot=(math.pi * 0.5, 0.0, 0.0), verts=20)
    add_cyl("TorsoInner", (0.0, -0.052, 1.05), 0.13, 0.015, m_red, rot=(math.pi * 0.5, 0.0, 0.0), verts=20)

    add_cyl("HeadBoard", (0.0, 0.0, 1.54), 0.19, 0.08, m_board, rot=(math.pi * 0.5, 0.0, 0.0), verts=18)
    add_cyl("HeadOuter", (0.0, -0.044, 1.54), 0.13, 0.015, m_sil, rot=(math.pi * 0.5, 0.0, 0.0), verts=18)
    add_cyl("HeadBull", (0.0, -0.052, 1.54), 0.065, 0.015, m_red, rot=(math.pi * 0.5, 0.0, 0.0), verts=16)

    export_glb(out_path)


def build_dust2_long_a(out_path: Path) -> None:
    """Dust2 Long A sandstone arches, minaret tower, pergolas & desert skyline."""
    clear_scene()
    m_sand = make_mat("Dust2 Sandstone", (0.76, 0.63, 0.45, 1.0), 0.04, 0.84)
    m_trim = make_mat("Sand Trim", (0.56, 0.44, 0.30, 1.0), 0.06, 0.80)
    m_wood = make_mat("Pergola Timber", (0.38, 0.25, 0.14, 1.0), 0.04, 0.76)
    m_sky = make_mat("Distant Skyline", (0.65, 0.54, 0.40, 1.0), 0.02, 0.90)

    # Overhead market pergola trusses (remember Blender Y = -glTF Z, Blender Z = glTF Y)
    for z_g in (-10.0, -3.5, 3.0, 9.5):
        y_b = -z_g
        add_box("ColL", (-13.2, y_b, 2.6), (0.9, 0.9, 5.2), m_trim, bevel=0.05)
        add_box("ColR", (13.2, y_b, 2.6), (0.9, 0.9, 5.2), m_trim, bevel=0.05)
        add_box("Beam", (0.0, y_b, 7.2), (26.4, 0.55, 0.45), m_wood, bevel=0.03)

    # Curved Moroccan arches along A-site north wall (glTF Z=-15.8 -> Blender Y=15.8)
    for x in (-9.0, -3.0, 3.0, 9.0):
        add_archway("ArchA", (x, 15.8, 3.2), 4.6, 2.2, 0.9, 1.2, m_sand)

    # Cylindrical Dust2 Minaret Tower beyond A-site
    add_cyl("MinaretBase", (-22.0, 28.0, 10.5), 2.8, 21.0, m_sand, verts=16)
    add_cyl("MinaretRing", (-22.0, 28.0, 19.5), 3.4, 0.9, m_trim, verts=16)
    add_sphere("MinaretDome", (-22.0, 28.0, 22.8), 2.3, m_sand, segs=16, rings=10)

    # Distant desert skyline
    for x, z_g, h, w in (
        (-34.0, -36.0, 16.0, 9.0), (-8.0, -42.0, 19.0, 11.0),
        (16.0, -38.0, 22.0, 8.5), (32.0, -28.0, 15.0, 8.0),
        (-36.0, -6.0, 14.0, 7.5), (36.0, -4.0, 16.0, 7.5),
    ):
        add_box("SkyBlock", (x, -z_g, h * 0.5 - 2.0), (w, w, h), m_sky, bevel=0.1)

    export_glb(out_path)


def build_dust2_b_tunnels(out_path: Path) -> None:
    """Dust2 B-Site courtyard, curved Upper Tunnels archways & desert towers."""
    clear_scene()
    m_sand = make_mat("B Sandstone", (0.70, 0.57, 0.41, 1.0), 0.04, 0.84)
    m_tunnel = make_mat("Tunnel Stone", (0.46, 0.40, 0.33, 1.0), 0.08, 0.80)
    m_wood = make_mat("B Timber", (0.34, 0.22, 0.13, 1.0), 0.05, 0.76)
    m_sky = make_mat("Desert Tower", (0.58, 0.48, 0.36, 1.0), 0.02, 0.88)

    # Curved Upper Tunnels arches on west flank
    for z_g in (-8.0, -2.0, 4.0):
        add_archway("TunnelArch", (-10.5, -z_g, 0.0), 5.2, 2.4, 0.95, 1.4, m_tunnel, rot_z=math.pi * 0.5)
    for z_g in (-11.0, -4.5, 2.0, 8.5):
        add_box("Rafter", (0.0, -z_g, 7.4), (26.5, 0.55, 0.48), m_wood, bevel=0.03)
    add_box("BWindowFrame", (12.8, 6.0, 5.4), (1.4, 5.2, 2.2), m_sand, bevel=0.05)

    for x, z_g, h, w in ((-28.0, -34.0, 18.0, 9.0), (0.0, -40.0, 24.0, 12.0), (28.0, -34.0, 19.0, 9.0)):
        add_box("Fortress", (x, -z_g, h * 0.5 - 2.0), (w, w, h), m_sky, bevel=0.1)
    add_cyl("BTower", (22.0, 26.0, 10.0), 2.6, 20.0, m_sand, verts=16)
    add_sphere("BTowerDome", (22.0, 26.0, 20.5), 2.2, m_sand, segs=16, rings=10)

    export_glb(out_path)


def build_dust2_citadel(out_path: Path) -> None:
    """Dust2 Mid Courtyard central archway & twin minarets."""
    clear_scene()
    m_sand = make_mat("Mid Sandstone", (0.78, 0.64, 0.46, 1.0), 0.05, 0.82)
    m_trim = make_mat("Mid Trim", (0.50, 0.39, 0.28, 1.0), 0.08, 0.78)
    m_wood = make_mat("Mid Timber", (0.36, 0.23, 0.13, 1.0), 0.05, 0.76)
    m_sky = make_mat("Sunset Citadel", (0.56, 0.44, 0.34, 1.0), 0.04, 0.88)

    for z_g in (-11.5, -4.5, 2.5, 9.5):
        y_b = -z_g
        add_box("ColL", (-13.4, y_b, 3.0), (1.0, 1.0, 6.0), m_trim, bevel=0.05)
        add_box("ColR", (13.4, y_b, 3.0), (1.0, 1.0, 6.0), m_trim, bevel=0.05)
        add_box("Beam", (0.0, y_b, 8.0), (27.4, 0.65, 0.55), m_wood, bevel=0.03)
    add_archway("MidArch", (0.0, -1.5, 2.2), 8.2, 2.2, 1.1, 1.4, m_sand)

    for x in (-24.0, 24.0):
        add_cyl("CitadelMinaret", (x, 38.0, 13.0), 3.2, 26.0, m_sky, verts=16)
        add_sphere("CitadelDome", (x, 38.0, 26.5), 2.8, m_sand, segs=16, rings=10)

    export_glb(out_path)


def build_shooting_range(out_path: Path) -> None:
    """Sunlit tactical CS Shooting Range canopy, steel rails & distance markers."""
    clear_scene()
    m_conc = make_mat("Range Concrete", (0.62, 0.56, 0.48, 1.0), 0.06, 0.82)
    m_wood = make_mat("Range Timber", (0.40, 0.27, 0.16, 1.0), 0.05, 0.74)
    m_stripe = make_mat("Safety Stripe", (0.94, 0.58, 0.12, 1.0), 0.12, 0.40, emissive=(0.45, 0.22, 0.04))
    m_rail = make_mat("Target Rail", (0.22, 0.25, 0.30, 1.0), 0.78, 0.32)

    for x in (-10.0, -3.5, 3.5, 10.0):
        add_cyl("PostBack", (x, -11.5, 2.4), 0.18, 4.8, m_wood, verts=12)
        add_cyl("PostFront", (x, -6.5, 2.4), 0.18, 4.8, m_wood, verts=12)
    add_box("Canopy", (0.0, -9.0, 4.85), (22.0, 6.2, 0.28), m_wood, bevel=0.03)
    add_box("CanopyTrim", (0.0, -6.0, 4.65), (21.6, 0.20, 0.12), m_stripe)

    add_cyl("Rail1", (-3.0, 6.5, 0.04), 0.07, 6.8, m_rail, rot=(0.0, math.pi * 0.5, 0.0), verts=12)
    add_cyl("Rail2", (3.5, 10.5, 0.04), 0.07, 7.6, m_rail, rot=(0.0, math.pi * 0.5, 0.0), verts=12)
    for z_g in (0.0, -6.5, -13.0):
        add_box("DistL", (-11.6, -z_g, 1.6), (0.24, 1.4, 0.30), m_stripe)
        add_box("DistR", (11.6, -z_g, 1.6), (0.24, 1.4, 0.30), m_stripe)
    add_box("Berm", (0.0, 24.0, 5.5), (36.0, 5.0, 11.0), m_conc, bevel=0.2)

    export_glb(out_path)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    out_dir = Path(argv[argv.index("--out") + 1]) if "--out" in argv else Path(".")
    out_dir.mkdir(parents=True, exist_ok=True)

    jobs = [
        ("ct-police.glb", lambda p: build_ct_police(p)),
        ("weapon-rifle.glb", lambda p: build_weapon_rifle(p)),
        ("weapon-awp.glb", lambda p: build_weapon_awp(p)),
        ("weapon-deagle.glb", lambda p: build_weapon_deagle(p)),
        ("weapon-knife.glb", lambda p: build_weapon_knife(p)),
        ("range-target-static.glb", lambda p: build_range_target(p, moving=False)),
        ("range-target-moving.glb", lambda p: build_range_target(p, moving=True)),
        ("dust2-long-a.glb", lambda p: build_dust2_long_a(p)),
        ("dust2-b-tunnels.glb", lambda p: build_dust2_b_tunnels(p)),
        ("dust2-citadel.glb", lambda p: build_dust2_citadel(p)),
        ("shooting-range.glb", lambda p: build_shooting_range(p)),
    ]
    for fname, fn in jobs:
        dest = out_dir / fname
        fn(dest)
        print(f"[blender] exported {fname} ({dest.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
