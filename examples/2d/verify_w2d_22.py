#!/usr/bin/env python3
"""Automated W2D-22 (Phase 5 P1 Wave 2) Studio 4.0 Four-Pane Docked IDE Gate:
  1) Runs `age-2d-studio.exe` headless script exercising:
     - Four-pane docked IDE (`SceneTree + TileSet` Left Dock, live split-blit
       `Viewport` Center, `Inspector + @export + Live Debugger` Right Dock,
       `Animation Timeline + Profiler` Bottom Dock)
     - Interactive Polygon layers (`collision`, `nav_mesh`, `occluder`), vertex edits
     - `Path2D` Bezier route creation & waypoint move
     - Animation Timeline keyframe authoring & playhead scrubbing
     - Script `@export` Inspector properties & Live Debugger batch/chunk telemetry
  2) Captures 1280x720 `w2d22_studio4_dock_overview.png` and
     `w2d22_studio4_polygon_path_timeline.png`, asserting JSON metrics,
     distinct hashes, and non-black pixels in all 4 panes + center viewport.
  3) Optionally chains `verify_w2d_21.py --skip-chains` unless `--skip-chains` is passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    candidates = [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} in {candidates}")


def _build_atlas(path: Path) -> None:
    img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
    # Tile 1 (0..16, 0..16): Meadow grass
    for y in range(16):
        for x in range(16):
            shade = 10 if (x + y) % 3 == 0 else 0
            img.putpixel((x, y), (46 + shade, 134 + shade, 72, 255))
    # Tile 2 (16..32, 0..16): Brick stone
    for y in range(16):
        for x in range(16, 32):
            mortar = y % 8 == 0 or (x + (y // 8) * 4) % 8 == 0
            img.putpixel((x, y), (92, 96, 108, 255) if mortar else (164, 146, 128, 255))
    # Tile 3 (32..48, 0..16): Water tile
    for y in range(16):
        for x in range(32, 48):
            wave = 16 if (x + y * 2) % 7 == 0 else 0
            img.putpixel((x, y), (38, 102 + wave, 178 + wave, 255))
    # Tile 4 (48..64, 0..32): Tall shrine pillar / tree
    for y in range(18):
        for x in range(49, 63):
            img.putpixel((x, y), (44, 142, 68, 255))
    for y in range(18, 32):
        for x in range(53, 59):
            img.putpixel((x, y), (126, 82, 50, 255))
    img.save(path)


def _check_png(path: Path, expected_size: tuple[int, int]) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks too uniform ({n_colors} colors)"
        # Ensure non-black signal across Top/Left/Right/Bottom docks and Center viewport
        for label, box in [
            ("top_bar", (200, 10, 1080, 72)),
            ("left_dock", (8, 90, 200, 580)),
            ("right_dock", (1078, 90, 1272, 580)),
            ("bottom_dock", (200, 600, 1080, 712)),
            ("center_viewport", (220, 90, 1060, 580)),
        ]:
            crop = rgb.crop(box)
            extrema = crop.getextrema()
            max_chan = max(hi for _, hi in extrema)
            assert max_chan >= 35, f"pane {label} appears blank in {path}: extrema={extrema}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")

    with tempfile.TemporaryDirectory(prefix="w2d_22_") as tmp:
        tmp_path = Path(tmp)
        work_dir = tmp_path / "studio_work"
        out_dir = tmp_path / "studio_out"
        work_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        _build_atlas(work_dir / "studio_atlas.png")
        script = [
            {"op": "add_atlas", "id": "main", "path": "studio_atlas.png", "width": 64, "height": 32},
            {"op": "slice_grid", "atlas_id": "main", "cell_w": 16, "cell_h": 16, "start_id": 1},
            {"op": "ensure_layer", "name": "ground", "pass": "ground", "order": 0, "elevation": 0},
        ]
        for y in range(1, 5):
            for x in range(1, 9):
                tid = 2 if (x == 5 and y in (2, 3)) else 1
                script.append({"op": "paint_tile", "layer": 0, "x": x, "y": y, "tile_id": tid})
        script.extend(
            [
                {"op": "set_camera", "left": 0.0, "top": 0.0, "width": 10.0, "height": 6.0},
                {
                    "op": "scene_add_node",
                    "name": "BossCtrl",
                    "parent": None,
                    "pos": [5.0, 3.0],
                    "kind": {"kind": "node2d"},
                },
                {
                    "op": "scene_add_node",
                    "name": "ArenaLight",
                    "parent": "Root/BossCtrl",
                    "pos": [1.4, -0.8],
                    "kind": {"kind": "point_light2d"},
                },
                {"op": "scene_select_node", "path": "Root/BossCtrl"},
                {
                    "op": "add_polygon",
                    "id": "col_arena",
                    "kind": "collision",
                    "vertices": [[1.6, 1.4], [3.8, 1.4], [3.8, 3.8], [1.6, 3.8]],
                },
                {
                    "op": "add_polygon",
                    "id": "nav_bridge",
                    "kind": "nav_mesh",
                    "vertices": [[5.5, 1.2], [8.5, 1.2], [8.5, 3.6], [5.5, 3.6]],
                },
                {
                    "op": "add_polygon",
                    "id": "occ_wall",
                    "kind": "occluder",
                    "vertices": [[4.3, 4.1], [6.2, 4.1], [6.2, 4.8], [4.3, 4.8]],
                },
                {
                    "op": "add_path2d",
                    "id": "patrol_route",
                    "points": [[2.0, 4.6], [5.0, 2.2], [8.2, 4.5]],
                    "closed": False,
                },
                {"op": "add_timeline_keyframe", "target": "BossCtrl", "prop": "x", "time": 0.0, "value": 2.0},
                {"op": "add_timeline_keyframe", "target": "BossCtrl", "prop": "x", "time": 0.5, "value": 5.2},
                {"op": "add_timeline_keyframe", "target": "BossCtrl", "prop": "x", "time": 1.0, "value": 8.0},
                {"op": "scrub_timeline", "time": 0.5},
                {"op": "set_inspector_export", "node": "BossCtrl", "key": "boss_hp", "value": 80.0},
                {"op": "set_inspector_export", "node": "BossCtrl", "key": "move_speed", "value": 4.5},
                {
                    "op": "set_live_debugger",
                    "colliders": True,
                    "navmesh": True,
                    "lights": True,
                    "gizmos": True,
                    "draw_calls": 3,
                    "batch_savings": 0.9997,
                    "active_chunks": 9,
                },
                {
                    "op": "capture_workbench",
                    "label": "w2d22_studio4_dock_overview",
                    "width": 1280,
                    "height": 720,
                },
                {"op": "workbench_tool", "tool": "edit_polygon"},
                {"op": "move_polygon_vertex", "id": "col_arena", "index": 1, "pos": [4.5, 1.9]},
                {"op": "workbench_tool", "tool": "edit_path2d"},
                {"op": "move_path_point", "id": "patrol_route", "index": 1, "pos": [5.1, 2.9]},
                {"op": "scrub_timeline", "time": 0.75},
                {"op": "set_inspector_export", "node": "BossCtrl", "key": "boss_hp", "value": 95.0},
                {
                    "op": "capture_workbench",
                    "label": "w2d22_studio4_polygon_path_timeline",
                    "width": 1280,
                    "height": 720,
                },
            ]
        )

        script_path = work_dir / "studio4_script.json"
        rep_path = tmp_path / "studio4_report.json"
        script_path.write_text(json.dumps(script, indent=2), encoding="utf-8")

        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(work_dir),
                "--script",
                str(script_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"age-2d-studio failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("polygon_count") == 3, f"expected 3 polygons, got {rep}"
        assert rep.get("path_count") == 1, f"expected 1 path, got {rep}"
        assert rep.get("timeline_key_count") == 3, f"expected 3 timeline keys, got {rep}"
        assert abs(rep.get("timeline_playhead", -1.0) - 0.75) < 1e-4, f"unexpected playhead: {rep}"
        assert rep.get("inspector_exports", {}).get("BossCtrl", {}).get("boss_hp") == 95.0, (
            f"unexpected exports: {rep.get('inspector_exports')}"
        )
        assert len(rep.get("workbench_captures", [])) == 2, f"expected 2 workbench captures: {rep}"

        p1 = out_dir / "w2d22_studio4_dock_overview.png"
        p2 = out_dir / "w2d22_studio4_polygon_path_timeline.png"
        h1 = _check_png(p1, (1280, 720))
        h2 = _check_png(p2, (1280, 720))
        assert h1 != h2, "overview and edited polygon/path/timeline captures must differ"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p1, args.save_shots / p1.name)
            shutil.copy2(p2, args.save_shots / p2.name)

        print(
            f"[PASS] Studio 4.0 IDE verified (polys={rep['polygon_count']}, paths={rep['path_count']}, "
            f"keys={rep['timeline_key_count']}, playhead={rep['timeline_playhead']:.2f}, "
            f"boss_hp={rep['inspector_exports']['BossCtrl']['boss_hp']})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_21.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_21.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_21 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_21")

    print("ALL W2D-22 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
