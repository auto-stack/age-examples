#!/usr/bin/env python3
"""Automated P17-A Gate: 4-Bone Skinned Mesh, Weight Heatmap & Clamped IK Constraint Stack."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p17a_skinned_ik_rig"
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


def _check_png(path: Path, expected_size: tuple[int, int], check_docks: bool = False) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= 24, f"PNG {path} looks blank ({n_colors} colors)"
        if check_docks:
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
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p17a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)
        studio_rep = tmp_path / "studio_rep.json"
        studio_scr = tmp_path / "studio_script.json"
        studio_scr.write_text(
            json.dumps(
                [
                    {"op": "open_project"},
                    {"op": "set_dock_sizes", "left_w": 236, "right_w": 268, "bottom_h": 162},
                    {"op": "open_rig_action_editor"},
                    {
                        "op": "rig_build_auto_mesh",
                        "mesh_id": "banner_ribbon_4b",
                        "skeleton_id": "cape_arm_rig",
                        "origin": [2.6, 2.3],
                        "size": [4.0, 1.4],
                        "cols": 6,
                        "rows": 3,
                        "falloff": 2.0,
                    },
                    {"op": "capture_workbench", "label": "p17a_01_studio_weight_heatmap", "width": 1280, "height": 760},
                    {"op": "rig_paint_weight", "mesh_id": "banner_ribbon_4b", "vert_idx": 10, "bone_idx": 2, "target_weight": 0.72},
                    {
                        "op": "rig_add_ik_constraint",
                        "skeleton_id": "cape_arm_rig",
                        "constraint": {
                            "id": "wrist_aim",
                            "solver": "look_at",
                            "bone_idx": 3,
                            "target": [5.8, 1.6],
                            "enabled": True,
                            "weight": 0.85,
                            "respect_limits": True,
                        },
                    },
                    {
                        "op": "rig_solve_ik",
                        "skeleton_id": "cape_arm_rig",
                        "constraint_id": "chain_reach",
                        "target": [5.6, 1.8],
                        "weight": 1.0,
                    },
                    {"op": "capture_workbench", "label": "p17a_02_studio_ik_deformed", "width": 1280, "height": 760},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        ps = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(studio_scr),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert ps.returncode == 0, f"age-2d-studio failed:\n{ps.stdout}\n{ps.stderr}"
        srep = json.loads(studio_rep.read_text(encoding="utf-8"))
        assert srep.get("rig_bone_count") == 4, srep
        assert srep.get("rig_mesh_vert_count", 0) >= 20, srep
        assert srep.get("rig_ik_constraint_count", 0) >= 2, srep
        assert srep.get("rig_ik_residual_err", 9.0) < 0.8, srep

        play_out = tmp_path / "play_out"
        play_out.mkdir(parents=True, exist_ok=True)
        play_rep = tmp_path / "play_rep.json"
        play_scr = tmp_path / "play_script.json"
        play_scr.write_text(
            json.dumps(
                [
                    {"op": "capture", "label": "p17a_03_runtime_rest_skin"},
                    {
                        "op": "set_ik_target",
                        "skeleton_id": "cape_arm_rig",
                        "constraint_id": "chain_reach",
                        "target": [5.4, 1.6],
                        "weight": 1.0,
                    },
                    {"op": "move", "dx": 0.0, "dy": 0.0, "steps": 3, "dt": 0.016},
                    {"op": "capture", "label": "p17a_04_runtime_ik_deformed"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw = subprocess.run(
            [
                str(window_exe),
                "--project",
                str(stage),
                "--script",
                str(play_scr),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window failed:\n{pw.stdout}\n{pw.stderr}"
        wrep = json.loads(play_rep.read_text(encoding="utf-8"))
        assert wrep.get("skinned_4bone_verts", 0) >= 16, wrep
        assert wrep.get("ik_stacks_solved", 0) >= 1, wrep
        assert wrep.get("ik_max_err", 9.0) < 0.25, wrep

        studio_shots = [
            studio_out / "p17a_01_studio_weight_heatmap.png",
            studio_out / "p17a_02_studio_ik_deformed.png",
        ]
        play_shots = [
            play_out / "p17a_03_runtime_rest_skin.png",
            play_out / "p17a_04_runtime_ik_deformed.png",
        ]
        hashes = [_check_png(s, (1280, 760), check_docks=True) for s in studio_shots]
        hashes.extend(_check_png(s, (1280, 720), check_docks=False) for s in play_shots)
        assert len(set(hashes)) == 4, f"All 4 P17-A PNGs must be distinct, got {hashes}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in studio_shots + play_shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: bones={srep['rig_bone_count']}, studio_verts={srep['rig_mesh_vert_count']}, "
            f"ik_constraints={srep['rig_ik_constraint_count']}, win_verts={wrep['skinned_4bone_verts']}, "
            f"ik_solved={wrep['ik_stacks_solved']}, ik_err={wrep['ik_max_err']:.4f}, PNGs=4 (distinct=4)"
        )

    print("verify_p17a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
