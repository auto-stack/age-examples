#!/usr/bin/env python3
"""AGE Engine Headless Blender 5.3 Auto-LOD & Texture Clamp Tool (`age_auto_lod.py`).

Decimates high-poly meshes into AGE-compliant real-time triangle budgets while preserving
normals, UVs, skins/armatures, and animations, and clamps textures to <= 2048px.

Usage:
  blender --background --factory-startup --python tools/asset_pipeline/age_auto_lod.py -- \
    --in high_poly.glb --out game_lod0.glb --target-tris 20000 --max-tex 2048
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import bpy


def _mesh_tri_count(obj) -> int:
    return sum(max(1, len(poly.vertices) - 2) for poly in obj.data.polygons)


def _clamp_images(max_tex: int) -> None:
    for img in bpy.data.images:
        if img.source != "FILE" and not img.packed_file:
            continue
        w, h = img.size[0], img.size[1]
        if w <= 0 or h <= 0:
            continue
        if max(w, h) > max_tex:
            scale = max_tex / float(max(w, h))
            nw = max(4, int(round(w * scale)))
            nh = max(4, int(round(h * scale)))
            img.scale(nw, nh)


def _decimate_scene(target_tris: int) -> tuple[int, int]:
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    before = sum(_mesh_tri_count(o) for o in meshes)
    if before <= target_tris or before == 0:
        return before, before

    ratio = max(0.01, min(0.99, target_tris / float(before)))
    for obj in meshes:
        if len(obj.data.polygons) < 12:
            continue
        bpy.context.view_layer.objects.active = obj
        mod = obj.modifiers.new(name="AGE_LOD_Decimate", type="DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
        wn = obj.modifiers.new(name="AGE_WeightedNormal", type="WEIGHTED_NORMAL")
        wn.keep_sharp = True
        bpy.ops.object.modifier_apply(modifier=wn.name)

    after = sum(_mesh_tri_count(o) for o in meshes)
    return before, after


def process_lod(in_path: Path, out_path: Path, target_tris: int, max_tex: int) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if in_path.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(in_path))
    else:
        bpy.ops.import_scene.gltf(filepath=str(in_path))

    _clamp_images(max_tex)
    before, after = _decimate_scene(target_tris)
    has_skins = any(o.type == "ARMATURE" for o in bpy.data.objects)
    has_anims = bool(bpy.data.actions)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
        export_skins=has_skins,
        export_all_influences=False,
        export_influence_nb=4,
        export_animations=has_anims,
        export_animation_mode="NLA_TRACKS" if has_anims else "ACTIONS",
        export_force_sampling=False,
        export_optimize_animation_size=True,
        export_optimize_animation_keep_anim_armature=False,
    )
    print(f"age_auto_lod: {in_path.name} tris {before} -> {after} (target={target_tris}) -> {out_path}")


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Headless Blender 5.3 Auto-LOD & Texture Clamper")
    parser.add_argument("--in", dest="in_path", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--target-tris", type=int, default=20000)
    parser.add_argument("--max-tex", type=int, default=2048)
    args = parser.parse_args(argv)
    process_lod(args.in_path, args.out, args.target_tris, args.max_tex)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
