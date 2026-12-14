#!/usr/bin/env python3
"""Automated W2D-17 (Phase 4B) Grand Gate:
  1) Opens autolang_scripted_rpg_2d in age-2d-studio.exe Studio2dWorkbench on a temp copy
  2) Captures initial 1024x640 composite workbench PNG (Iced chrome top + live TileMap/Gizmo viewport)
  3) Executes interactive workbench actions: Gizmo drag Player, wheel zoom, PaintTile click, save scene2d
  4) Captures edited 1024x640 workbench PNG, verifies distinct colors in chrome & canvas + visual delta + moved Player node
  5) Packs edited workspace to .pck and boots isolated age-2d-window.exe --pck in empty dir
  6) Optionally chains verify_w2d_16.py --skip-chains unless --skip-chains is passed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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


def _check_workbench_png(path: Path) -> str:
    assert path.is_file(), f"missing workbench PNG: {path}"
    with Image.open(path) as img:
        assert img.size == (1024, 640), f"expected 1024x640, got {img.size}"
        rgb = img.convert("RGB")
        chrome_crop = rgb.crop((8, 8, 1016, 146))
        canvas_crop = rgb.crop((8, 156, 1016, 636))
        chrome_colors = chrome_crop.getcolors(maxcolors=262144)
        canvas_colors = canvas_crop.getcolors(maxcolors=262144)
        n_chrome = len(chrome_colors) if chrome_colors is not None else 262144
        n_canvas = len(canvas_colors) if canvas_colors is not None else 262144
        assert n_chrome >= 6, f"top Iced chrome looks blank ({n_chrome} colors): {path}"
        assert n_canvas >= 6, f"bottom live viewport looks blank ({n_canvas} colors): {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    demo_dir = AGE_EXAMPLES / "examples" / "2d" / "autolang_scripted_rpg_2d"
    assert demo_dir.is_dir(), f"missing demo dir: {demo_dir}"

    with tempfile.TemporaryDirectory(prefix="w2d_17_") as tmp:
        tmp_path = Path(tmp)
        work_copy = tmp_path / "studio_work"
        shutil.copytree(demo_dir, work_copy)
        studio_out = tmp_path / "studio_out"
        studio_rep = tmp_path / "studio_report.json"

        gui_script = work_copy / "studio_gui_script.json"
        gui_script.write_text(
            json.dumps(
                [
                    {"op": "open_project"},
                    {
                        "op": "capture_workbench",
                        "label": "frame_studio_gui_initial",
                        "width": 1024,
                        "height": 640,
                    },
                    {
                        "op": "workbench_drag",
                        "start_px": [213.3, 404.1],
                        "end_px": [384.0, 450.0],
                    },
                    {"op": "workbench_wheel", "delta_y": 1.2},
                    {
                        "op": "workbench_tool",
                        "tool": "paint_tile",
                        "tile_id": 2,
                    },
                    {"op": "workbench_click", "px": [620.0, 340.0]},
                    {"op": "save_scene2d", "scene_file": "edited.scene2d.json"},
                    {
                        "op": "capture_workbench",
                        "label": "frame_studio_gui_edited",
                        "width": 1024,
                        "height": 640,
                    },
                    {
                        "op": "export_pck",
                        "title": "StudioGuiGate",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "dist/studio_gui.pck",
                        "out_manifest": "dist/studio_gui.manifest.json",
                    },
                ],
                indent=2,
            ),
            encoding="utf-8",
        )

        print("[1/2] Running Studio 3.0 desktop workbench interaction + composite PNG capture...")
        proc_studio = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(work_copy),
                "--script",
                str(gui_script),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_studio.returncode != 0:
            raise AssertionError(
                f"age-2d-studio failed ({proc_studio.returncode}):\n{proc_studio.stdout}\n{proc_studio.stderr}"
            )

        studio_json = json.loads(studio_rep.read_text(encoding="utf-8"))
        captures = [Path(p) for p in studio_json.get("workbench_captures", [])]
        assert len(captures) == 2, f"expected 2 workbench captures: {studio_json}"
        p_init = studio_out / "frame_studio_gui_initial.png"
        p_edit = studio_out / "frame_studio_gui_edited.png"
        h_init = _check_workbench_png(p_init)
        h_edit = _check_workbench_png(p_edit)
        assert h_init != h_edit, "initial and edited workbench PNGs must visibly differ"

        edited_scene = json.loads((work_copy / "edited.scene2d.json").read_text(encoding="utf-8"))
        player_nodes = [n for n in edited_scene.get("nodes", []) if n.get("name") == "Player"]
        assert player_nodes, f"missing Player node in edited.scene2d.json: {edited_scene}"
        px = player_nodes[0]["transform"]["position"][0]
        assert px > 3.5, f"expected Player x > 3.5 after gizmo drag, got {px}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src in (p_init, p_edit):
                shutil.copy2(src, args.save_shots / src.name)

        pck_src = studio_out / "dist" / "studio_gui.pck"
        assert pck_src.is_file(), f"missing {pck_src}"
        print(
            f"[PASS] Studio 3.0 Workbench GUI (2 PNGs 1024x640, Player x={px:.2f}, "
            f"pck_entries={studio_json.get('pck_verified_entries', 0)})"
        )

        print("[2/2] Booting exported dist/studio_gui.pck in isolated empty dir...")
        isolated_dir = tmp_path / "isolated_pck_only"
        isolated_dir.mkdir(parents=True, exist_ok=True)
        isolated_pck = isolated_dir / "studio_gui.pck"
        shutil.copy2(pck_src, isolated_pck)

        win_out = isolated_dir / "out"
        win_rep = isolated_dir / "window_report.json"
        proc_win = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(isolated_pck),
                "--out-dir",
                str(win_out),
                "--report",
                str(win_rep),
            ],
            cwd=str(isolated_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_win.returncode != 0:
            raise AssertionError(
                f"age-2d-window --pck failed ({proc_win.returncode}):\n{proc_win.stdout}\n{proc_win.stderr}"
            )
        rep = json.loads(win_rep.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep}"
        print(f"[PASS] Isolated PCK boot verified ({rep.get('title', 'ok')})")

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_16.py"
        if prev_gate.is_file():
            env = os.environ.copy()
            print("[CHAIN] Running verify_w2d_16.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_16 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_16")

    print("ALL W2D-17 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
