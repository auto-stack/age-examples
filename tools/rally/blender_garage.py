"""Deterministic Blender 5.3 procedural generator for the Garage Showroom studio GLB."""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

TURNTABLE_TOP_Y = 0.14


def to_b(x: float, y: float, z: float) -> Vector:
    """Convert glTF (+X right, +Y up, +Z front) to Blender (+X, -Z, +Y) for export_yup=True."""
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
        # Keep IOR=1.5, Specular=0.5, Coat=0.0, Alpha=1.0, Emission Strength=1.0
        # so glTF export stays on base metallicRoughness without extensions.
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


def _ensure_mat(obj: bpy.types.Object, mat: bpy.types.Material) -> int:
    for idx, m in enumerate(obj.data.materials):
        if m == mat:
            return idx
    obj.data.materials.append(mat)
    return len(obj.data.materials) - 1


def _add_ring_band(
    bm: bmesh.types.BMesh,
    profiles: list[tuple[float, float]],
    segments: int,
    mat_idx: int,
    cap_center_top: float | None = None,
) -> None:
    """Revolve an open `(radius, y)` profile around Y and assign `mat_idx`."""
    rings: list[list[bmesh.types.BMVert]] = []
    for r, y in profiles:
        ring = []
        for s in range(segments):
            th = (2.0 * math.pi * s) / segments
            ring.append(bm.verts.new(to_b(r * math.cos(th), y, r * math.sin(th))))
        rings.append(ring)

    for p_idx in range(len(rings) - 1):
        r0 = rings[p_idx]
        r1 = rings[p_idx + 1]
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((r0[s], r0[sn], r1[sn], r1[s]))
            f.material_index = mat_idx
            f.smooth = True

    if cap_center_top is not None:
        center_v = bm.verts.new(to_b(0.0, cap_center_top, 0.0))
        top_ring = rings[-1]
        for s in range(segments):
            sn = (s + 1) % segments
            f = bm.faces.new((top_ring[s], top_ring[sn], center_v))
            f.material_index = mat_idx
            f.smooth = False


def _add_box_gltf(
    bm: bmesh.types.BMesh,
    center: tuple[float, float, float],
    half_extents: tuple[float, float, float],
    mat_idx: int,
    yaw_rad: float = 0.0,
    pitch_rad: float = 0.0,
) -> None:
    """Create an oriented box in glTF space and assign `mat_idx`."""
    cx, cy, cz = center
    hx, hy, hz = half_extents
    cy_cos, cy_sin = math.cos(yaw_rad), math.sin(yaw_rad)
    cp_cos, cp_sin = math.cos(pitch_rad), math.sin(pitch_rad)

    corners = [
        (-hx, -hy, -hz),
        ( hx, -hy, -hz),
        ( hx,  hy, -hz),
        (-hx,  hy, -hz),
        (-hx, -hy,  hz),
        ( hx, -hy,  hz),
        ( hx,  hy,  hz),
        (-hx,  hy,  hz),
    ]
    verts = []
    for lx, ly, lz in corners:
        # Pitch around X then yaw around Y in glTF space.
        py = ly * cp_cos - lz * cp_sin
        pz = ly * cp_sin + lz * cp_cos
        rx = lx * cy_cos + pz * cy_sin
        rz = -lx * cy_sin + pz * cy_cos
        verts.append(bm.verts.new(to_b(cx + rx, cy + py, cz + rz)))

    quads = (
        (0, 3, 2, 1),
        (4, 5, 6, 7),
        (0, 1, 5, 4),
        (2, 3, 7, 6),
        (1, 2, 6, 5),
        (3, 0, 4, 7),
    )
    for q in quads:
        f = bm.faces.new(tuple(verts[i] for i in q))
        f.material_index = mat_idx
        f.smooth = False


def build_garage_studio_obj() -> bpy.types.Object:
    clear_scene()
    mesh = bpy.data.meshes.new("GarageStudioMesh")
    obj = bpy.data.objects.new("GarageStudio", mesh)
    bpy.context.collection.objects.link(obj)

    mat_floor = make_mat("StudioFloor", (0.048, 0.058, 0.082), metallic=0.22, roughness=0.36)
    mat_cove = make_mat("StudioCove", (0.032, 0.040, 0.056), metallic=0.05, roughness=0.82)
    mat_gunmetal = make_mat("TurntableGunmetal", (0.16, 0.19, 0.24), metallic=0.78, roughness=0.28)
    mat_deck = make_mat("TurntableDeck", (0.072, 0.082, 0.104), metallic=0.24, roughness=0.30)
    mat_cyan = make_mat(
        "LedCyan", (0.14, 0.90, 1.00), metallic=0.0, roughness=0.20, emission=(0.14, 0.90, 1.00)
    )
    mat_amber = make_mat(
        "LedAmber", (1.00, 0.62, 0.16), metallic=0.0, roughness=0.25, emission=(0.95, 0.56, 0.14)
    )
    mat_softbox = make_mat(
        "SoftboxWhite", (0.95, 0.97, 1.00), metallic=0.0, roughness=0.20, emission=(0.92, 0.96, 1.00)
    )

    idx_floor = _ensure_mat(obj, mat_floor)
    idx_cove = _ensure_mat(obj, mat_cove)
    idx_gunmetal = _ensure_mat(obj, mat_gunmetal)
    idx_deck = _ensure_mat(obj, mat_deck)
    idx_cyan = _ensure_mat(obj, mat_cyan)
    idx_amber = _ensure_mat(obj, mat_amber)
    idx_softbox = _ensure_mat(obj, mat_softbox)

    bm = bmesh.new()

    # 1. Showroom floor disc (r=0..12.2m at y=0.0)
    _add_ring_band(bm, [(12.2, 0.0), (3.30, 0.0)], segments=48, mat_idx=idx_floor)

    # 2. Curved cyclorama cove + surround wall (r=12.2 -> 14.8, y=0.0 -> 9.2m)
    cove_profile = [
        (12.2, 0.00),
        (13.1, 0.18),
        (13.8, 0.62),
        (14.3, 1.35),
        (14.6, 2.30),
        (14.6, 9.20),
    ]
    _add_ring_band(bm, cove_profile, segments=48, mat_idx=idx_cove)

    # 3. 2-tier raised circular turntable plinth:
    # Outer chamfered gunmetal collar (r=3.32m -> 3.04m, y=0.0 -> 0.138m)
    _add_ring_band(
        bm,
        [(3.32, 0.00), (3.24, 0.095), (3.06, 0.138)],
        segments=64,
        mat_idx=idx_gunmetal,
    )
    # Recessed glowing cyan LED ring around turntable perimeter
    _add_ring_band(
        bm,
        [(3.06, 0.138), (3.04, 0.143), (2.98, 0.143), (2.97, 0.139)],
        segments=64,
        mat_idx=idx_cyan,
    )
    # Inner turntable platform deck flush at y = TURNTABLE_TOP_Y (0.14m)
    _add_ring_band(
        bm,
        [(2.97, TURNTABLE_TOP_Y), (2.22, TURNTABLE_TOP_Y)],
        segments=64,
        mat_idx=idx_deck,
    )
    # Subtle brushed metallic inner concentric ring
    _add_ring_band(
        bm,
        [(2.22, TURNTABLE_TOP_Y + 0.001), (2.15, TURNTABLE_TOP_Y + 0.001)],
        segments=64,
        mat_idx=idx_gunmetal,
    )
    # Center turntable cap flush at y = TURNTABLE_TOP_Y
    _add_ring_band(
        bm,
        [(2.15, TURNTABLE_TOP_Y)],
        segments=64,
        mat_idx=idx_deck,
        cap_center_top=TURNTABLE_TOP_Y,
    )

    # 4. Eight subtle radial floor rib strips radiating from plinth into studio floor
    for i in range(8):
        ang = (2.0 * math.pi * i) / 8.0 + math.pi / 8.0
        rm = 6.2
        _add_box_gltf(
            bm,
            center=(rm * math.sin(ang), 0.004, rm * math.cos(ang)),
            half_extents=(0.055, 0.004, 2.75),
            mat_idx=idx_gunmetal,
            yaw_rad=ang,
        )

    # 5. Three overhead studio softbox light panels + dark metal truss
    for z_off, pitch in ((-2.3, 0.18), (0.0, 0.0), (2.3, -0.18)):
        _add_box_gltf(
            bm,
            center=(0.0, 5.15, z_off),
            half_extents=(2.65, 0.075, 0.48),
            mat_idx=idx_gunmetal,
            pitch_rad=pitch,
        )
        _add_box_gltf(
            bm,
            center=(0.0, 5.06, z_off),
            half_extents=(2.48, 0.025, 0.38),
            mat_idx=idx_softbox,
            pitch_rad=pitch,
        )
    for x_rail in (-2.1, 2.1):
        _add_box_gltf(
            bm,
            center=(x_rail, 5.26, 0.0),
            half_extents=(0.06, 0.06, 3.05),
            mat_idx=idx_gunmetal,
        )

    # 6. Six sleek perimeter accent pylons at r=10.2m with alternating cyan/amber vertical light strips
    for idx, deg in enumerate((25, 85, 145, 205, 265, 325)):
        ang = math.radians(deg)
        px = 10.2 * math.sin(ang)
        pz = 10.2 * math.cos(ang)
        face_yaw = ang + math.pi
        _add_box_gltf(
            bm,
            center=(px, 2.55, pz),
            half_extents=(0.24, 2.55, 0.14),
            mat_idx=idx_gunmetal,
            yaw_rad=face_yaw,
        )
        strip_mat = idx_cyan if idx % 2 == 0 else idx_amber
        sx = 10.04 * math.sin(ang)
        sz = 10.04 * math.cos(ang)
        _add_box_gltf(
            bm,
            center=(sx, 2.55, sz),
            half_extents=(0.035, 2.15, 0.02),
            mat_idx=strip_mat,
            yaw_rad=face_yaw,
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv_layer = bm.loops.layers.uv.verify()
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            loop[uv_layer].uv = (co.x * 0.1 + 0.5, co.y * 0.1 + 0.5)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return obj


def export_studio_glb(out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    obj = build_garage_studio_obj()
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        use_selection=True,
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_tangents=False,
        export_attributes=False,
        export_materials="EXPORT",
        export_animations=False,
        export_lights=False,
        export_cameras=False,
    )


def render_preview(out_png: Path) -> None:
    out_png.parent.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = 960
    scene.render.resolution_y = 540
    scene.render.filepath = str(out_png)
    cam_data = bpy.data.cameras.new("PreviewCam")
    cam_obj = bpy.data.objects.new("PreviewCam", cam_data)
    scene.collection.objects.link(cam_obj)
    cam_obj.location = to_b(4.6, 2.2, 5.4)
    direction = to_b(0.0, 0.65, 0.0) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam_obj
    bpy.ops.render.render(write_still=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("showcases/ai-3d-games/arcade_rally_3d/assets/garage-studio.glb"),
    )
    parser.add_argument("--preview", type=Path, default=None)
    args = parser.parse_args(argv)
    export_studio_glb(args.out.resolve())
    if args.preview is not None:
        render_preview(args.preview.resolve())
    print(f"Wrote {args.out} ({args.out.stat().st_size} bytes)")


if __name__ == "__main__":
    if "--" in sys.argv:
        raw = sys.argv[sys.argv.index("--") + 1 :]
    else:
        raw = []
    main(raw)
