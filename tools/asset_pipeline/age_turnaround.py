#!/usr/bin/env python3
"""Headless Blender 5.3 2x2 Studio Turnaround Sheet Renderer (`age_turnaround.py`).

Imports a .glb/.blend asset, frames its bounding box in a 3-point studio rig, renders
Front / Right / Back / 3/4 Hero angles via headless BLENDER_EEVEE, and composites a labeled
2x2 inspection PNG using Blender's built-in numpy + bpy.data.images (no Pillow required).

Usage:
  blender --background --factory-startup --python tools/asset_pipeline/age_turnaround.py -- \
    --in model.glb --out turnaround.png [--size 1280]
"""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

# Compact 5x7 uppercase/symbol bitmap glyphs for pure-numpy HUD stamps
_GLYPHS_5X7: dict[str, tuple[str, ...]] = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "11110", "10001", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    ",": ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _draw_label(canvas: np.ndarray, x: int, y: int, text: str, fg=(0.94, 0.96, 0.99, 1.0), bg=(0.06, 0.08, 0.11, 1.0), scale: int = 2) -> None:
    s = text.upper()
    pad = 6
    tw = len(s) * 6 * scale
    th = 7 * scale
    h, w, _ = canvas.shape
    x0, y0 = max(0, x - pad), max(0, y - pad)
    x1, y1 = min(w, x + tw + pad), min(h, y + th + pad)
    canvas[y0:y1, x0:x1] = bg
    cx = x
    for ch in s:
        glyph = _GLYPHS_5X7.get(ch, _GLYPHS_5X7[" "])
        for row_i, row in enumerate(glyph):
            for col_i, bit in enumerate(row):
                if bit == "1":
                    px = cx + col_i * scale
                    py = y + row_i * scale
                    if px + scale <= w and py + scale <= h:
                        canvas[py : py + scale, px : px + scale] = fg
        cx += 6 * scale


def _scene_bounds() -> tuple[Vector, float, int]:
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    pts: list[Vector] = []
    tris = 0
    for obj in meshes:
        tris += sum(max(1, len(p.vertices) - 2) for p in obj.data.polygons)
        for corner in obj.bound_box:
            pts.append(obj.matrix_world @ Vector(corner))
    if not pts:
        return Vector((0, 0, 0)), 1.0, 0
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    center = (lo + hi) * 0.5
    radius = max(0.05, (hi - lo).length * 0.5)
    return center, radius, tris


def _setup_studio_lights(center: Vector, radius: float) -> bpy.types.Object:
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    if not sc.world:
        sc.world = bpy.data.worlds.new("StudioWorld")
    sc.world.use_nodes = True
    bg = sc.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.14, 0.16, 0.19, 1.0)
        bg.inputs["Strength"].default_value = 0.9

    def add_area(name: str, offset: tuple[float, float, float], energy: float, col: tuple[float, float, float]):
        data = bpy.data.lights.new(name=name, type="AREA")
        data.energy = energy * (radius * radius * 16.0)
        data.color = col
        data.size = radius * 1.8
        light = bpy.data.objects.new(name, data)
        sc.collection.objects.link(light)
        light.location = center + Vector(offset) * radius
        direction = (center - light.location).normalized()
        light.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    add_area("KeyLight", (2.4, -2.6, 2.2), 4.5, (1.0, 0.95, 0.88))
    add_area("FillLight", (-2.8, -1.8, 1.0), 2.0, (0.72, 0.84, 1.0))
    add_area("RimLight", (0.4, 2.8, 1.8), 3.6, (0.92, 0.96, 1.0))

    cam_data = bpy.data.cameras.new("TurnaroundCam")
    cam_data.lens = 50.0
    cam_data.clip_start = max(0.01, radius * 0.02)
    cam_data.clip_end = radius * 30.0
    cam = bpy.data.objects.new("TurnaroundCam", cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def render_turnaround(in_path: Path, out_path: Path, total_size: int = 1280) -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if in_path.suffix.lower() == ".blend":
        bpy.ops.wm.open_mainfile(filepath=str(in_path))
    else:
        bpy.ops.import_scene.gltf(filepath=str(in_path))

    center, radius, tris = _scene_bounds()
    cam = _setup_studio_lights(center, radius)

    sc = bpy.context.scene
    quad = max(256, total_size // 2)
    sc.render.resolution_x = quad
    sc.render.resolution_y = quad
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"

    dist = radius * 2.85
    views = [
        ("FRONT", Vector((0.0, -dist, radius * 0.12))),
        ("RIGHT PROFILE", Vector((dist, 0.0, radius * 0.12))),
        ("BACK", Vector((0.0, dist, radius * 0.12))),
        ("3/4 HERO", Vector((dist * 0.72, -dist * 0.72, radius * 0.52))),
    ]

    canvas = np.zeros((quad * 2, quad * 2, 4), dtype=np.float32)
    canvas[:] = (0.09, 0.11, 0.13, 1.0)

    with tempfile.TemporaryDirectory() as tmp:
        for idx, (label, offset) in enumerate(views):
            cam.location = center + offset
            cam.rotation_euler = (center - cam.location).normalized().to_track_quat("-Z", "Y").to_euler()
            q_path = Path(tmp) / f"q{idx}.png"
            sc.render.filepath = str(q_path)
            bpy.ops.render.render(write_still=True)

            q_img = bpy.data.images.load(str(q_path))
            flat = np.empty(quad * quad * 4, dtype=np.float32)
            q_img.pixels.foreach_get(flat)
            bpy.data.images.remove(q_img)
            # Flip vertically from Blender's bottom-up pixel order to top-down canvas coordinates
            q_arr = np.flipud(flat.reshape((quad, quad, 4)))

            qx = (idx % 2) * quad
            qy = (idx // 2) * quad
            canvas[qy : qy + quad, qx : qx + quad] = q_arr
            _draw_label(canvas, qx + 16, qy + 16, label, scale=2)

    canvas[:, quad - 1 : quad + 1] = (0.28, 0.34, 0.42, 1.0)
    canvas[quad - 1 : quad + 1, :] = (0.28, 0.34, 0.42, 1.0)
    _draw_label(
        canvas,
        24,
        quad * 2 - 28,
        f"{in_path.name} | {tris} TRIS",
        fg=(0.52, 0.88, 0.96, 1.0),
        scale=2,
    )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_img = bpy.data.images.new("TurnaroundOut", width=quad * 2, height=quad * 2, alpha=True)
    out_img.pixels.foreach_set(np.flipud(canvas).ravel())
    out_img.filepath_raw = str(out_path)
    out_img.file_format = "PNG"
    out_img.save()
    bpy.data.images.remove(out_img)
    print(f"age_turnaround: wrote {out_path} ({quad*2}x{quad*2}, {tris} tris)")


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description="Headless Blender 5.3 2x2 turnaround renderer")
    parser.add_argument("--in", dest="in_path", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", type=int, default=1280)
    args = parser.parse_args(argv)
    render_turnaround(args.in_path, args.out, args.size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
