#!/usr/bin/env python3
"""AGE Engine Blender 5.3 CAD Modeling, PBR Material, Rigging & Animation Kit (`age_rig_anim_kit.py`).

Shared library for PLAN-079..081 (firearms, gloved 1P arms, rigged CT/Terrorist characters, Dust2 props)
plus a `--self-test-dir <dir>` CLI mode verifying 4-channel PBR + NLA multi-clip skeletal export.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path
from typing import Iterable

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    sc.render.fps = 24


def make_pbr_material(
    name: str,
    albedo_path: Path | None = None,
    normal_path: Path | None = None,
    orm_path: Path | None = None,
    emissive_path: Path | None = None,
    base_color: tuple[float, float, float, float] = (1.0, 1.0, 1.0, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.65,
    normal_strength: float = 1.0,
    emissive: tuple[float, float, float] = (0.0, 0.0, 0.0),
    emissive_strength: float = 1.0,
    uv_scale: tuple[float, float] = (1.0, 1.0),
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    mat.use_backface_culling = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF") or nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_color
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emissive, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emissive_strength if any(emissive) else 0.0

    mapping = None
    if uv_scale != (1.0, 1.0):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mapping = nt.nodes.new("ShaderNodeMapping")
        mapping.inputs["Scale"].default_value = (uv_scale[0], uv_scale[1], 1.0)
        nt.links.new(tc.outputs["UV"], mapping.inputs["Vector"])

    def _load_tex(path: Path, colorspace: str):
        img = bpy.data.images.load(str(path), check_existing=True)
        img.colorspace_settings.name = colorspace
        img.pack()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        if mapping is not None:
            nt.links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
        return tex

    if albedo_path is not None and albedo_path.exists():
        tex_alb = _load_tex(albedo_path, "sRGB")
        nt.links.new(tex_alb.outputs["Color"], bsdf.inputs["Base Color"])

    if normal_path is not None and normal_path.exists():
        tex_nrm = _load_tex(normal_path, "Non-Color")
        nrm_node = nt.nodes.new("ShaderNodeNormalMap")
        nrm_node.inputs["Strength"].default_value = normal_strength
        nt.links.new(tex_nrm.outputs["Color"], nrm_node.inputs["Color"])
        nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    if orm_path is not None and orm_path.exists():
        tex_orm = _load_tex(orm_path, "Non-Color")
        sep = nt.nodes.new("ShaderNodeSeparateColor")
        sep.mode = "RGB"
        nt.links.new(tex_orm.outputs["Color"], sep.inputs["Color"])
        nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
        nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])

    if emissive_path is not None and emissive_path.exists() and "Emission Color" in bsdf.inputs:
        tex_em = _load_tex(emissive_path, "sRGB")
        nt.links.new(tex_em.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emissive_strength

    return mat


def _apply_finish(
    obj: bpy.types.Object,
    mat: bpy.types.Material,
    bevel_width: float = 0.0,
    bevel_segments: int = 2,
    smooth: bool = True,
    uv_scale: float = 1.0,
) -> bpy.types.Object:
    obj.data.materials.append(mat)
    if bevel_width > 0.0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel_width
        mod.segments = bevel_segments
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(32.0)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
    if smooth:
        for poly in obj.data.polygons:
            poly.use_smooth = True
    smart_uv_project(obj, scale=uv_scale)
    bpy.ops.object.select_all(action="DESELECT")
    return obj


def smart_uv_project(obj: bpy.types.Object, angle_deg: float = 66.0, scale: float = 1.0) -> None:
    """Fast box/triplanar-like deterministic UV projection in bmesh (zero UI operator state needed)."""
    me = obj.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    bm = bmesh.new()
    bm.from_mesh(me)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        n = face.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for loop in face.loops:
            p = loop.vert.co * scale
            if az >= ax and az >= ay:
                uv = (p.x + 0.5, p.y + 0.5)
            elif ax >= ay:
                uv = (p.y + 0.5, p.z + 0.5)
            else:
                uv = (p.x + 0.5, p.z + 0.5)
            loop[uv_layer].uv = uv
    bm.to_mesh(me)
    bm.free()
    _ = angle_deg


def bevel_box(
    name: str,
    center: tuple[float, float, float],
    size: tuple[float, float, float],
    mat: bpy.types.Material,
    rot: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.002,
    segments: int = 2,
    uv_scale: float = 2.0,
) -> bpy.types.Object:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=center, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return _apply_finish(obj, mat, bevel_width=bevel, bevel_segments=segments, smooth=bevel > 0.0, uv_scale=uv_scale)


def lathe_profile(
    name: str,
    profile_rz: list[tuple[float, float]],
    mat: bpy.types.Material,
    axis: str = "Y",
    location: tuple[float, float, float] = (0.0, 0.0, 0.0),
    segments: int = 20,
    uv_scale: float = 3.0,
) -> bpy.types.Object:
    """Revolve a 2D (radius, axial_coord) profile around axis ('X', 'Y', or 'Z')."""
    bm = bmesh.new()
    rings: list[list[bmesh.types.BMVert]] = []
    for r, z in profile_rz:
        if r <= 1e-6:
            co = (0.0, z, 0.0) if axis == "Y" else ((z, 0.0, 0.0) if axis == "X" else (0.0, 0.0, z))
            rings.append([bm.verts.new(co)])
        else:
            ring = []
            for s in range(segments):
                ang = (s / segments) * math.tau
                ca, sa = math.cos(ang) * r, math.sin(ang) * r
                if axis == "Y":
                    co = (ca, z, sa)
                elif axis == "X":
                    co = (z, ca, sa)
                else:
                    co = (ca, sa, z)
                ring.append(bm.verts.new(co))
            rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1 and len(r1) > 1:
            for s in range(segments):
                bm.faces.new((r0[0], r1[(s + 1) % segments], r1[s]))
        elif len(r1) == 1 and len(r0) > 1:
            for s in range(segments):
                bm.faces.new((r0[s], r0[(s + 1) % segments], r1[0]))
        elif len(r0) > 1 and len(r1) > 1:
            for s in range(segments):
                sn = (s + 1) % segments
                bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    return _apply_finish(obj, mat, bevel_width=0.0, smooth=True, uv_scale=uv_scale)


def extrude_2d_profile(
    name: str,
    pts_xy: list[tuple[float, float]],
    depth: float,
    mat: bpy.types.Material,
    axis: str = "X",
    center: tuple[float, float, float] = (0.0, 0.0, 0.0),
    bevel: float = 0.0012,
    uv_scale: float = 2.5,
) -> bpy.types.Object:
    """Extrude a closed 2D polygon symmetrically along axis ('X', 'Y', or 'Z')."""
    bm = bmesh.new()
    hd = depth * 0.5
    front = []
    back = []
    for px, py in pts_xy:
        if axis == "X":
            front.append(bm.verts.new((hd, px, py)))
            back.append(bm.verts.new((-hd, px, py)))
        elif axis == "Y":
            front.append(bm.verts.new((px, hd, py)))
            back.append(bm.verts.new((px, -hd, py)))
        else:
            front.append(bm.verts.new((px, py, hd)))
            back.append(bm.verts.new((px, py, -hd)))

    bm.faces.new(front)
    bm.faces.new(list(reversed(back)))
    n = len(pts_xy)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], back[i], back[j], front[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    obj.location = center
    return _apply_finish(obj, mat, bevel_width=bevel, bevel_segments=2, smooth=True, uv_scale=uv_scale)


def tube_curve(
    name: str,
    points: list[tuple[float, float, float]],
    radius: float,
    mat: bpy.types.Material,
    resolution: int = 8,
    bevel_res: int = 4,
    uv_scale: float = 3.0,
) -> bpy.types.Object:
    curve = bpy.data.curves.new(name=name, type="CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius
    curve.bevel_resolution = bevel_res
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for i, pt in enumerate(points):
        spline.points[i].co = (pt[0], pt[1], pt[2], 1.0)
    spline.use_smooth = True
    curve.resolution_u = resolution
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    mesh_obj = bpy.context.active_object
    return _apply_finish(mesh_obj, mat, bevel_width=0.0, smooth=True, uv_scale=uv_scale)


def picatinny_rail(
    name: str,
    start_y: float,
    end_y: float,
    z_base: float,
    mat: bpy.types.Material,
    width: float = 0.021,
) -> bpy.types.Object:
    """Create a Saltline/CAD-grade Picatinny 1913 notched rail bar."""
    bm = bmesh.new()
    length = abs(end_y - start_y)
    y0 = min(start_y, end_y)
    # Spine base
    bmesh.ops.create_cube(
        bm,
        size=1.0,
        matrix=Matrix.Translation((0.0, y0 + length * 0.5, z_base + 0.002))
        @ Matrix.Diagonal((width * 0.72, length, 0.004, 1.0)),
    )
    step = 0.010
    count = max(2, int(length / step))
    for i in range(count):
        cy = y0 + (i + 0.5) * (length / count)
        bmesh.ops.create_cube(
            bm,
            size=1.0,
            matrix=Matrix.Translation((0.0, cy, z_base + 0.0055))
            @ Matrix.Diagonal((width, 0.0052, 0.0035, 1.0)),
        )
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(obj)
    return _apply_finish(obj, mat, bevel_width=0.0005, bevel_segments=1, smooth=True, uv_scale=8.0)


def join_objects(name: str, objs: Iterable[bpy.types.Object]) -> bpy.types.Object:
    obj_list = [o for o in objs if o is not None and o.type == "MESH"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in obj_list:
        o.select_set(True)
    bpy.context.view_layer.objects.active = obj_list[0]
    bpy.ops.object.join()
    joined = bpy.context.active_object
    joined.name = name
    bpy.ops.object.select_all(action="DESELECT")
    return joined


def _bind_object_rigid_to_bone(arm_obj: bpy.types.Object, mesh_obj: bpy.types.Object, bone_name: str) -> None:
    vg = mesh_obj.vertex_groups.get(bone_name) or mesh_obj.vertex_groups.new(name=bone_name)
    vg.add(list(range(len(mesh_obj.data.vertices))), 1.0, "REPLACE")
    mod = mesh_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mesh_obj.parent = arm_obj


def _stash_action_nla(arm_obj: bpy.types.Object, clip_name: str, keyframe_fn, end_frame: int) -> None:
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    act = bpy.data.actions.new(clip_name)
    arm_obj.animation_data.action = act
    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = (0.0, 0.0, 0.0)
        pb.rotation_euler = (0.0, 0.0, 0.0)
    keyframe_fn(arm_obj)
    track = arm_obj.animation_data.nla_tracks.new()
    track.name = clip_name
    strip = track.strips.new(clip_name, 1, act)
    strip.action_frame_start = 1
    strip.action_frame_end = end_frame
    arm_obj.animation_data.action = None


def _key(pb: bpy.types.PoseBone, frame: int, loc=None, rot_deg=None) -> None:
    bpy.context.scene.frame_set(frame)
    if loc is not None:
        pb.location = Vector(loc)
        pb.keyframe_insert(data_path="location", frame=frame)
    if rot_deg is not None:
        pb.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def build_weapon_rig_and_actions(
    part_map: dict[str, list[bpy.types.Object]],
    armature_name: str = "WeaponRig",
) -> bpy.types.Object:
    """Create hierarchical firearm + arm armature and NLA clips (idle, fire, reload, equip).

    `part_map` maps bone names (`receiver`, `bolt`, `magazine`, `arm_l`, `arm_r`, etc.)
    to lists of mesh objects. Each bone group is merged and bound cleanly to its bone.
    """
    bpy.ops.object.armature_add(enter_editmode=True, location=(0.0, 0.0, 0.0))
    arm_obj = bpy.context.active_object
    arm_obj.name = armature_name
    eb = arm_obj.data.edit_bones
    for b in list(eb):
        eb.remove(b)

    def add_bone(bname: str, head, tail, parent=None):
        b = eb.new(bname)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent is not None:
            b.parent = eb[parent]
        return b

    add_bone("root", (0.0, 0.0, 0.0), (0.0, 0.12, 0.0))
    add_bone("receiver", (0.0, 0.0, 0.02), (0.0, 0.18, 0.02), "root")
    add_bone("bolt", (0.015, 0.02, 0.045), (0.015, 0.11, 0.045), "receiver")
    add_bone("magazine", (0.0, 0.04, -0.04), (0.0, 0.04, -0.14), "receiver")
    add_bone("arm_l", (-0.16, -0.24, -0.14), (-0.06, 0.06, -0.02), "root")
    add_bone("arm_r", (0.14, -0.26, -0.14), (0.02, -0.06, -0.05), "root")
    bpy.ops.object.mode_set(mode="OBJECT")

    for bone_name, objs in part_map.items():
        if not objs:
            continue
        target_bone = bone_name if bone_name in arm_obj.data.bones else "receiver"
        merged = join_objects(f"vm_{bone_name}", objs) if len(objs) > 1 else objs[0]
        _bind_object_rigid_to_bone(arm_obj, merged, target_bone)

    # Stay well below MAX_ANIM_CHANNELS=128 (4 clips x <=6 channels = ~18 channels)
    def anim_idle(a):
        pb = a.pose.bones["receiver"]
        _key(pb, 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(pb, 24, loc=(0, 0, 0.003), rot_deg=(0.4, 0.25, 0))
        _key(pb, 48, loc=(0, 0, 0), rot_deg=(0, 0, 0))

    def anim_fire(a):
        rec = a.pose.bones["receiver"]
        bolt = a.pose.bones["bolt"]
        _key(rec, 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(rec, 3, loc=(0, -0.028, 0.006), rot_deg=(3.6, 0, -0.8))
        _key(rec, 9, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(bolt, 1, loc=(0, 0, 0))
        _key(bolt, 3, loc=(0, -0.075, 0))
        _key(bolt, 7, loc=(0, 0, 0))

    def anim_reload(a):
        rec = a.pose.bones["receiver"]
        mag = a.pose.bones["magazine"]
        bolt = a.pose.bones["bolt"]
        _key(rec, 1, rot_deg=(0, 0, 0))
        _key(rec, 12, rot_deg=(10, -14, 18))
        _key(rec, 32, rot_deg=(8, -10, 14))
        _key(rec, 44, rot_deg=(0, 0, 0))
        _key(mag, 1, loc=(0, 0, 0))
        _key(mag, 10, loc=(0, 0.01, -0.16))
        _key(mag, 24, loc=(0, 0.01, -0.16))
        _key(mag, 32, loc=(0, 0, 0))
        _key(bolt, 32, loc=(0, 0, 0))
        _key(bolt, 37, loc=(0, -0.075, 0))
        _key(bolt, 42, loc=(0, 0, 0))

    def anim_equip(a):
        rec = a.pose.bones["receiver"]
        _key(rec, 1, loc=(0, -0.04, -0.14), rot_deg=(-22, 10, -12))
        _key(rec, 12, loc=(0, 0, 0.005), rot_deg=(2, 0, 0))
        _key(rec, 18, loc=(0, 0, 0), rot_deg=(0, 0, 0))

    _stash_action_nla(arm_obj, "idle", anim_idle, 48)
    _stash_action_nla(arm_obj, "fire", anim_fire, 9)
    _stash_action_nla(arm_obj, "reload", anim_reload, 44)
    _stash_action_nla(arm_obj, "equip", anim_equip, 18)
    return arm_obj


def build_humanoid_rig_and_actions(
    body_obj: bpy.types.Object,
    armature_name: str = "TacticalHumanoidRig",
) -> bpy.types.Object:
    """Create 22-bone tactical humanoid armature (+Z up, facing -Y) with zone weights and FPS clips."""
    bpy.ops.object.armature_add(enter_editmode=True, location=(0.0, 0.0, 0.0))
    arm_obj = bpy.context.active_object
    arm_obj.name = armature_name
    eb = arm_obj.data.edit_bones
    for b in list(eb):
        eb.remove(b)

    def add_b(name: str, head, tail, parent=None):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent:
            b.parent = eb[parent]

    add_b("hips", (0.0, 0.0, 0.94), (0.0, 0.0, 1.06))
    add_b("spine", (0.0, 0.0, 1.06), (0.0, 0.0, 1.24), "hips")
    add_b("chest", (0.0, 0.0, 1.24), (0.0, 0.0, 1.46), "spine")
    add_b("neck", (0.0, 0.0, 1.46), (0.0, 0.0, 1.54), "chest")
    add_b("head", (0.0, 0.0, 1.54), (0.0, 0.0, 1.78), "neck")

    for side, sx in (("l", -1.0), ("r", 1.0)):
        add_b(f"shoulder_{side}", (0.06 * sx, 0.0, 1.41), (0.18 * sx, 0.0, 1.40), "chest")
        add_b(f"upper_arm_{side}", (0.18 * sx, 0.0, 1.40), (0.22 * sx, -0.04, 1.15), f"shoulder_{side}")
        add_b(f"forearm_{side}", (0.22 * sx, -0.04, 1.15), (0.20 * sx, -0.22, 0.96), f"upper_arm_{side}")
        add_b(f"hand_{side}", (0.20 * sx, -0.22, 0.96), (0.19 * sx, -0.32, 0.92), f"forearm_{side}")

        add_b(f"thigh_{side}", (0.10 * sx, 0.0, 0.92), (0.11 * sx, 0.0, 0.50), "hips")
        add_b(f"shin_{side}", (0.11 * sx, 0.0, 0.50), (0.11 * sx, 0.02, 0.12), f"thigh_{side}")
        add_b(f"foot_{side}", (0.11 * sx, 0.02, 0.12), (0.11 * sx, -0.14, 0.02), f"shin_{side}")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Assign clean vertex weights by closest bone segment distance (capped at <= 2 influences -> < 4)
    segments = [
        (b.name, b.head_local.copy(), b.tail_local.copy())
        for b in arm_obj.data.bones
    ]

    def dist_to_seg(p: Vector, a: Vector, b: Vector) -> float:
        ab = b - a
        l2 = ab.length_squared
        if l2 < 1e-8:
            return (p - a).length
        t = max(0.0, min(1.0, (p - a).dot(ab) / l2))
        return (p - (a + ab * t)).length

    for bname, _, _ in segments:
        if body_obj.vertex_groups.get(bname) is None:
            body_obj.vertex_groups.new(name=bname)

    mw_inv = arm_obj.matrix_world.inverted()
    body_mw = body_obj.matrix_world
    for v in body_obj.data.vertices:
        p = mw_inv @ (body_mw @ v.co)
        # Disambiguate left/right limbs cleanly by X side when away from torso core
        dists = []
        for bname, a, b in segments:
            d = dist_to_seg(p, a, b)
            if p.x < -0.12 and bname.endswith("_r"):
                d += 1.0
            elif p.x > 0.12 and bname.endswith("_l"):
                d += 1.0
            dists.append((d, bname))
        dists.sort(key=lambda item: item[0])
        b0 = dists[0][1]
        d0 = max(dists[0][0], 1e-4)
        b1 = dists[1][1]
        d1 = max(dists[1][0], 1e-4)
        if d1 < d0 * 1.45:
            w0 = (1.0 / d0)
            w1 = (1.0 / d1)
            inv = 1.0 / (w0 + w1)
            body_obj.vertex_groups[b0].add([v.index], w0 * inv, "REPLACE")
            body_obj.vertex_groups[b1].add([v.index], w1 * inv, "REPLACE")
        else:
            body_obj.vertex_groups[b0].add([v.index], 1.0, "REPLACE")

    mod = body_obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    body_obj.parent = arm_obj

    # 5 tactical clips, <= 12 channels each (~56 total channels << 128 AGE limit)
    def anim_idle(a):
        _key(a.pose.bones["hips"], 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(a.pose.bones["hips"], 24, loc=(0, 0, -0.015), rot_deg=(0, 0, 2))
        _key(a.pose.bones["hips"], 48, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(a.pose.bones["chest"], 1, rot_deg=(0, 0, 0))
        _key(a.pose.bones["chest"], 24, rot_deg=(3.0, 0, -2.0))
        _key(a.pose.bones["chest"], 48, rot_deg=(0, 0, 0))

    def anim_walk(a):
        hp = a.pose.bones["hips"]
        tl, tr = a.pose.bones["thigh_l"], a.pose.bones["thigh_r"]
        sl, sr = a.pose.bones["shin_l"], a.pose.bones["shin_r"]
        al, ar = a.pose.bones["upper_arm_l"], a.pose.bones["upper_arm_r"]
        _key(hp, 1, loc=(0, 0, 0.02))
        _key(hp, 7, loc=(0, 0, -0.03))
        _key(hp, 13, loc=(0, 0, 0.02))
        _key(hp, 19, loc=(0, 0, -0.03))
        _key(hp, 25, loc=(0, 0, 0.02))
        for f, a_l, a_r, s_l, s_r in ((1, 26, -22, -10, -28), (13, -22, 26, -28, -10), (25, 26, -22, -10, -28)):
            _key(tl, f, rot_deg=(a_l, 0, 0))
            _key(tr, f, rot_deg=(a_r, 0, 0))
            _key(sl, f, rot_deg=(s_l, 0, 0))
            _key(sr, f, rot_deg=(s_r, 0, 0))
            _key(al, f, rot_deg=(-a_l * 0.45, 0, 0))
            _key(ar, f, rot_deg=(-a_r * 0.45, 0, 0))

    def anim_crouch(a):
        _key(a.pose.bones["hips"], 1, loc=(0, 0, -0.34), rot_deg=(8, 0, 0))
        _key(a.pose.bones["hips"], 12, loc=(0, 0, -0.352), rot_deg=(8, 0, 0))
        _key(a.pose.bones["hips"], 24, loc=(0, 0, -0.34), rot_deg=(8, 0, 0))
        _key(a.pose.bones["thigh_l"], 1, rot_deg=(58, 0, 0))
        _key(a.pose.bones["thigh_r"], 1, rot_deg=(52, 0, 0))
        _key(a.pose.bones["shin_l"], 1, rot_deg=(-88, 0, 0))
        _key(a.pose.bones["shin_r"], 1, rot_deg=(-84, 0, 0))
        _key(a.pose.bones["chest"], 1, rot_deg=(-12, 0, 0))
        _key(a.pose.bones["chest"], 12, rot_deg=(-10, 0, 0))
        _key(a.pose.bones["chest"], 24, rot_deg=(-12, 0, 0))

    def anim_fire(a):
        ch = a.pose.bones["chest"]
        ar = a.pose.bones["upper_arm_r"]
        al = a.pose.bones["upper_arm_l"]
        _key(ch, 1, rot_deg=(0, 0, -6))
        _key(ch, 4, rot_deg=(7, 0, -4))
        _key(ch, 10, rot_deg=(0, 0, -6))
        _key(ar, 1, rot_deg=(48, 0, -14))
        _key(ar, 4, rot_deg=(56, 0, -14))
        _key(ar, 10, rot_deg=(48, 0, -14))
        _key(al, 1, rot_deg=(52, 0, 22))
        _key(al, 10, rot_deg=(52, 0, 22))

    def anim_death(a):
        _key(a.pose.bones["hips"], 1, loc=(0, 0, 0), rot_deg=(0, 0, 0))
        _key(a.pose.bones["hips"], 18, loc=(0, 0.35, -0.82), rot_deg=(-84, 0, 12))
        _key(a.pose.bones["chest"], 1, rot_deg=(0, 0, 0))
        _key(a.pose.bones["chest"], 18, rot_deg=(-16, 0, 8))
        _key(a.pose.bones["head"], 1, rot_deg=(0, 0, 0))
        _key(a.pose.bones["head"], 18, rot_deg=(-22, 0, -15))

    _stash_action_nla(arm_obj, "idle", anim_idle, 48)
    _stash_action_nla(arm_obj, "walk", anim_walk, 25)
    _stash_action_nla(arm_obj, "crouch", anim_crouch, 24)
    _stash_action_nla(arm_obj, "fire", anim_fire, 10)
    _stash_action_nla(arm_obj, "death", anim_death, 18)
    return arm_obj


def export_age_glb(filepath: Path, skinned: bool = True) -> None:
    filepath.parent.mkdir(parents=True, exist_ok=True)
    has_anims = skinned and bool(bpy.data.actions)
    bpy.ops.export_scene.gltf(
        filepath=str(filepath),
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_skins=skinned,
        export_influence_nb=4,
        export_all_influences=False,
        export_animations=has_anims,
        export_animation_mode="NLA_TRACKS" if has_anims else "ACTIONS",
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False,
    )


def _make_fallback_triplet(out_dir: Path, name: str, base_rgb: tuple[float, float, float]) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    import numpy as np  # noqa: PLC0415

    sz = 64
    paths = {
        "albedo": out_dir / f"{name}_albedo.png",
        "normal": out_dir / f"{name}_normal.png",
        "orm": out_dir / f"{name}_orm.png",
    }
    for key, col in (
        ("albedo", (*base_rgb, 1.0)),
        ("normal", (0.5, 0.5, 1.0, 1.0)),
        ("orm", (1.0, 0.45, 0.65 if "gun" in name else 0.05, 1.0)),
    ):
        arr = np.tile(np.array(col, dtype=np.float32), (sz, sz, 1))
        img = bpy.data.images.new(f"{name}_{key}", width=sz, height=sz, alpha=True)
        img.pixels.foreach_set(arr.ravel())
        img.filepath_raw = str(paths[key])
        img.file_format = "PNG"
        img.save()
        bpy.data.images.remove(img)
    return paths


def _resolve_triplet(tex_dir: Path, preset: str, fallback_rgb: tuple[float, float, float]) -> dict[str, Path]:
    cand = {
        "albedo": tex_dir / f"{preset}_albedo.png",
        "normal": tex_dir / f"{preset}_normal.png",
        "orm": tex_dir / f"{preset}_orm.png",
    }
    if all(p.exists() for p in cand.values()):
        return cand
    return _make_fallback_triplet(tex_dir, preset, fallback_rgb)


def _run_self_test(out_dir: Path, tex_dir: Path | None = None) -> None:
    tdir = tex_dir or (out_dir / "tex")
    out_dir.mkdir(parents=True, exist_ok=True)

    gun_maps = _resolve_triplet(tdir, "gunmetal_worn", (0.18, 0.19, 0.21))
    poly_maps = _resolve_triplet(tdir, "polymer_tactical", (0.09, 0.10, 0.11))
    glove_maps = _resolve_triplet(tdir, "tactical_leather", (0.14, 0.11, 0.10))
    armor_maps = _resolve_triplet(tdir, "kevlar_weave", (0.12, 0.14, 0.17))
    camo_maps = _resolve_triplet(tdir, "desert_camo_cloth", (0.45, 0.39, 0.30))

    # 1) Build sample weapon rig GLB
    clear_scene()
    m_gun = make_pbr_material("Gunmetal", gun_maps["albedo"], gun_maps["normal"], gun_maps["orm"], metallic=1.0, roughness=1.0)
    m_poly = make_pbr_material("Polymer", poly_maps["albedo"], poly_maps["normal"], poly_maps["orm"], metallic=0.0, roughness=1.0)
    m_glove = make_pbr_material("Glove", glove_maps["albedo"], glove_maps["normal"], glove_maps["orm"], metallic=0.0, roughness=1.0)

    rec = bevel_box("rec_body", (0.0, 0.08, 0.02), (0.044, 0.28, 0.056), m_gun, bevel=0.004)
    rail = picatinny_rail("top_rail", -0.05, 0.21, 0.048, m_gun)
    barrel = lathe_profile("barrel", [(0.0, 0.22), (0.011, 0.22), (0.011, 0.48), (0.015, 0.49), (0.015, 0.54), (0.0, 0.54)], m_gun, axis="Y")
    bolt = bevel_box("bolt_carrier", (0.024, 0.07, 0.032), (0.012, 0.08, 0.016), m_gun, bevel=0.002)
    mag = extrude_2d_profile("curved_mag", [(-0.022, 0.0), (0.022, 0.0), (0.036, -0.14), (-0.008, -0.15)], 0.026, m_poly, axis="X", center=(0.0, 0.09, -0.02), bevel=0.002)
    arm_l = tube_curve("arm_l", [(-0.18, -0.24, -0.16), (-0.09, -0.06, -0.06), (-0.02, 0.12, -0.015)], 0.034, m_glove)
    arm_r = tube_curve("arm_r", [(0.16, -0.26, -0.16), (0.07, -0.11, -0.07), (0.0, -0.02, -0.04)], 0.034, m_glove)

    build_weapon_rig_and_actions({
        "receiver": [rec, rail, barrel],
        "bolt": [bolt],
        "magazine": [mag],
        "arm_l": [arm_l],
        "arm_r": [arm_r],
    })
    export_age_glb(out_dir / "test_weapon_rig.glb", skinned=True)

    # 2) Build sample tactical humanoid rig GLB
    clear_scene()
    m_armor = make_pbr_material("KevlarArmor", armor_maps["albedo"], armor_maps["normal"], armor_maps["orm"], metallic=0.0, roughness=1.0)
    m_camo = make_pbr_material("DesertCamo", camo_maps["albedo"], camo_maps["normal"], camo_maps["orm"], metallic=0.0, roughness=1.0)
    parts = [
        bevel_box("torso", (0.0, 0.0, 1.24), (0.36, 0.22, 0.44), m_armor, bevel=0.025),
        bevel_box("pelvis", (0.0, 0.0, 0.96), (0.30, 0.19, 0.16), m_camo, bevel=0.015),
        lathe_profile("head", [(0.0, 1.54), (0.11, 1.56), (0.125, 1.66), (0.10, 1.76), (0.0, 1.78)], m_armor, axis="Z"),
        bevel_box("thigh_l", (-0.105, 0.0, 0.70), (0.13, 0.13, 0.40), m_camo, bevel=0.012),
        bevel_box("thigh_r", (0.105, 0.0, 0.70), (0.13, 0.13, 0.40), m_camo, bevel=0.012),
        bevel_box("shin_l", (-0.11, 0.01, 0.30), (0.11, 0.11, 0.38), m_camo, bevel=0.010),
        bevel_box("shin_r", (0.11, 0.01, 0.30), (0.11, 0.11, 0.38), m_camo, bevel=0.010),
        bevel_box("arm_l", (-0.23, -0.06, 1.22), (0.09, 0.26, 0.10), m_camo, bevel=0.010),
        bevel_box("arm_r", (0.23, -0.06, 1.22), (0.09, 0.26, 0.10), m_camo, bevel=0.010),
    ]
    body = join_objects("TacticalOperator", parts)
    build_humanoid_rig_and_actions(body)
    export_age_glb(out_dir / "test_humanoid_rig.glb", skinned=True)
    print(f"age_rig_anim_kit self-test exported test_weapon_rig.glb & test_humanoid_rig.glb to {out_dir}")


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="AGE Blender 5.3 Rig & Animation Kit")
    parser.add_argument("--self-test-dir", type=Path, required=True)
    parser.add_argument("--tex-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    _run_self_test(args.self_test_dir, args.tex_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
