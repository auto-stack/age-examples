#!/usr/bin/env python3
"""Automated P16-A Gate: AGE Studio 9.0 Marquee Multi-Select, Gizmo 2.0 Snap/Align, Multi-Doc Tabs & History Jump."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p16a_studio9_gizmo_tabs"
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    for cand in [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} under {auto_ui}")


def _check_png(path: Path, expected_size: tuple[int, int]) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks blank ({n_colors} colors)"
        for label, box in [
            ("top_bar", (180, 6, 1100, 74)),
            ("left_dock", (8, 90, 210, 560)),
            ("right_dock", (1040, 90, 1272, 560)),
            ("bottom_dock", (180, 610, 1100, 748)),
            ("center_viewport", (250, 90, 1000, 580)),
        ]:
            crop = rgb.crop(box)
            extrema = crop.getextrema()
            assert max(hi for _, hi in extrema) >= 35, f"pane {label} looks blank in {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p16a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "report.json"
        scr_path = tmp_path / "studio_script.json"

        actions = [
            {"op": "open_project"},
            {"op": "set_dock_sizes", "left_w": 236, "right_w": 268, "bottom_h": 162},
            {"op": "scene_add_node", "name": "Tower_NW", "pos": [4.0, 3.2]},
            {"op": "scene_add_node", "name": "Tower_Mid", "pos": [6.4, 4.4]},
            {"op": "scene_add_node", "name": "Tower_SE", "pos": [10.6, 5.8]},
            {"op": "scene_add_node", "name": "Outlier_E", "pos": [14.8, 8.5]},
            {"op": "scene_marquee_select", "min": [3.5, 2.8], "max": [11.5, 6.2], "additive": False},
            {"op": "capture_workbench", "label": "p16a_01_marquee_multiselect", "width": 1280, "height": 760},
            {"op": "set_gizmo_snap", "grid": 0.5, "rot_deg": 15.0, "scale_step": 0.25},
            {"op": "scene_set_gizmo", "mode": "rotate"},
            {"op": "scene_multi_transform", "delta_pos": [0.45, -0.35], "delta_rot_deg": 43.0, "scale_mul": [1.15, 1.15]},
            {"op": "scene_align_selected", "mode": "distribute_x"},
            {"op": "capture_workbench", "label": "p16a_02_rotate_snap_align", "width": 1280, "height": 760},
            {"op": "doc_tab_open", "id": "interior", "title": "Interior", "rel_path": "scenes/interior.scene2d.json"},
            {"op": "scene_select_multi", "paths": ["Root/HearthTable", "Root/WallLantern", "Root/Bookshelf"]},
            {"op": "scene_set_gizmo", "mode": "scale"},
            {"op": "capture_workbench", "label": "p16a_03_multidoc_interior_tab", "width": 1280, "height": 760},
            {"op": "doc_tab_switch", "id": "main"},
            {"op": "history_jump_to", "target_cursor": 1},
            {"op": "scene_set_gizmo", "mode": "translate"},
            {"op": "capture_workbench", "label": "p16a_04_history_jump_undo", "width": 1280, "height": 760},
        ]
        scr_path.write_text(json.dumps(actions, indent=2), encoding="utf-8")

        p = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(scr_path),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p.returncode == 0, f"age-2d-studio failed:\n{p.stdout}\n{p.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("multi_selected_count", 0) >= 3, rep
        assert rep.get("doc_tab_count") == 2, rep
        assert rep.get("active_doc_tab") == "main", rep
        assert rep.get("history_total") == 2 and rep.get("history_cursor") == 1, rep

        shots = [Path(pth) for pth in rep.get("workbench_captures", [])]
        assert len(shots) == 4, shots
        hashes = [_check_png(s, (1280, 760)) for s in shots]
        assert len(set(hashes)) == 4, "All 4 P16-A Studio 9.0 screenshots must be distinct!"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: multi_sel={rep['multi_selected_count']}, tabs={rep['doc_tab_count']} (active={rep['active_doc_tab']}), "
            f"history={rep['history_cursor']}/{rep['history_total']}, PNGs=4 (distinct=4)"
        )
    print("verify_p16a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
