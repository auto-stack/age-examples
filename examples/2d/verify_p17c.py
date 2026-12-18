#!/usr/bin/env python3
"""Automated P17-C Gate: WindRest Haven 4-Bone Rig + Sword-Art Action + Zero-Rust PCK & Full 30-Gate P7-P17 Regression."""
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
WINDREST_ROOT = AGE_EXAMPLES / "games" / "windrest-haven"
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)

CHAIN_SCRIPTS = [
    "verify_p17b.py",
    "verify_p17a.py",
    "verify_p16c.py",
    "verify_p16b.py",
    "verify_p16a.py",
    "verify_p15c.py",
    "verify_p15b.py",
    "verify_p15a.py",
    "verify_p14c.py",
    "verify_p14b.py",
    "verify_p14a.py",
    "verify_p13c.py",
    "verify_p13b.py",
    "verify_p13a.py",
    "verify_p12c.py",
    "verify_p12b.py",
    "verify_p12a.py",
    "verify_p11c.py",
    "verify_p11b.py",
    "verify_p11a.py",
    "verify_p10c.py",
    "verify_p10b.py",
    "verify_p10a.py",
    "verify_p9c.py",
    "verify_p9b.py",
    "verify_p9a.py",
    "verify_p8c.py",
    "verify_p8b.py",
    "verify_p8a.py",
    "verify_p7c.py",
]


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


def _augment_staged_windrest_p17(proj_path: Path) -> None:
    doc = json.loads(proj_path.read_text(encoding="utf-8"))
    doc["skeletons"] = [
        {
            "id": "windrest_scarf_rig",
            "root_pos": [9.8, 10.4],
            "bones": [
                {"name": "collar", "parent": None, "local_pos": [0.0, 0.0], "local_angle_rad": 0.0, "length": 0.75, "rest_pos": [0.0, 0.0], "rest_angle_rad": 0.0, "min_angle": -1.3, "max_angle": 1.3},
                {"name": "mid_scarf", "parent": 0, "local_pos": [0.75, 0.0], "local_angle_rad": 0.0, "length": 0.70, "rest_pos": [0.75, 0.0], "rest_angle_rad": 0.0, "min_angle": -1.2, "max_angle": 1.2},
                {"name": "tail_upper", "parent": 1, "local_pos": [0.70, 0.0], "local_angle_rad": 0.0, "length": 0.65, "rest_pos": [0.70, 0.0], "rest_angle_rad": 0.0, "min_angle": -1.1, "max_angle": 1.1},
                {"name": "tail_tip", "parent": 2, "local_pos": [0.65, 0.0], "local_angle_rad": 0.0, "length": 0.60, "rest_pos": [0.65, 0.0], "rest_angle_rad": 0.0, "min_angle": -1.0, "max_angle": 1.0},
            ],
        }
    ]
    doc["skinned_meshes"] = [
        {
            "id": "windrest_ribbon_4b",
            "skeleton_id": "windrest_scarf_rig",
            "atlas": "actors",
            "auto_grid": {
                "origin": [9.8, 9.9],
                "size": [2.7, 0.9],
                "cols": 5,
                "rows": 3,
                "uv_rect": [0.0, 0.0, 0.2, 0.25],
                "falloff": 2.0,
            },
        }
    ]
    doc["ik_stacks"] = [
        {
            "skeleton_id": "windrest_scarf_rig",
            "enabled": True,
            "strength": 1.0,
            "constraints": [
                {
                    "id": "scarf_flow",
                    "solver": "fabrik",
                    "chain_indices": [0, 1, 2, 3],
                    "max_iters": 20,
                    "target": [12.3, 10.4],
                    "enabled": True,
                    "weight": 1.0,
                    "respect_limits": True,
                }
            ],
        }
    ]
    doc["action_clips"] = [
        {
            "id": "windrest_blade_art",
            "skeleton_id": "windrest_scarf_rig",
            "fps": 20.0,
            "total_frames": 12,
            "looping": False,
            "box_tracks": [
                {
                    "id": "guardian_hurt",
                    "kind": "hurtbox",
                    "keyframes": [{"frame": 0, "active": True, "offset": [0.0, 0.0], "size": [0.9, 1.0]}],
                },
                {
                    "id": "hoe_arc_hb",
                    "kind": "hitbox",
                    "keyframes": [
                        {"frame": 0, "active": False, "offset": [0.4, 0.0], "size": [0.8, 0.8]},
                        {"frame": 4, "active": True, "offset": [1.0, 0.0], "size": [1.5, 1.2], "damage": 30, "knockback": 0.4, "hitstop_sec": 0.05, "posture_damage": 18.0},
                        {"frame": 9, "active": false if False else False, "offset": [0.4, 0.0], "size": [0.8, 0.8]},
                    ],
                },
            ],
            "bone_tracks": [
                {
                    "bone_idx": 0,
                    "keyframes": [{"frame": 0, "angle_rad": -0.6}, {"frame": 6, "angle_rad": 0.55}],
                }
            ],
            "root_motion": {
                "keyframes": [
                    {"frame": 0, "pos": [0.0, 0.0]},
                    {"frame": 5, "pos": [1.1, 0.0]},
                    {"frame": 12, "pos": [1.8, 0.0]},
                ]
            },
            "vfx_cues": [
                {"id": "petal_afterimage", "start_frame": 1, "end_frame": 8, "type": "afterimage", "interval_sec": 0.05, "tint": [0.98, 0.78, 0.36, 0.65], "max_age": 0.25},
                {"id": "wind_slash", "start_frame": 4, "end_frame": 7, "type": "slash_ribbon", "inner_radius": 0.55, "outer_radius": 1.65, "start_rad": -0.85, "end_rad": 0.85, "color": [1.0, 0.84, 0.34, 0.92], "bone_idx": 3},
                {"id": "scarf_trail", "start_frame": 1, "end_frame": 10, "type": "weapon_trail", "bone_idx": 3, "width": 0.14, "color": [0.42, 0.94, 0.98, 0.88], "max_points": 8},
            ],
        }
    ]
    proj_path.write_text(json.dumps(doc, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (WINDREST_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p17c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "windrest_stage"
        shutil.copytree(
            WINDREST_ROOT,
            stage,
            ignore=shutil.ignore_patterns("runner", "saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        _augment_staged_windrest_p17(stage / "project.json")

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
                        "mesh_id": "windrest_ribbon_4b",
                        "skeleton_id": "windrest_scarf_rig",
                        "origin": [9.8, 9.9],
                        "size": [2.7, 0.9],
                        "cols": 5,
                        "rows": 3,
                        "falloff": 2.0,
                    },
                    {
                        "op": "rig_solve_ik",
                        "skeleton_id": "windrest_scarf_rig",
                        "constraint_id": "scarf_flow",
                        "target": [11.9, 9.5],
                        "weight": 1.0,
                    },
                    {"op": "capture_workbench", "label": "p17c_01_windrest_rig_heatmap", "width": 1280, "height": 760},
                    {"op": "action_scrub_frame", "clip_id": "windrest_blade_art", "frame": 5},
                    {"op": "action_save_clip", "rel_path": "actions/windrest_blade_art.action.json"},
                    {"op": "capture_workbench", "label": "p17c_02_windrest_action_framedata", "width": 1280, "height": 760},
                    {"op": "export_web_bundle", "out_dir": "out_web"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        print("[1/3] Exercising AGE Studio 9.5 Rig/Action Workbench & Web+PCK export on WindRest Haven...")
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
        assert srep.get("rig_mesh_vert_count", 0) >= 16, srep
        assert srep.get("action_scrub_frame") == 5, srep
        assert srep.get("action_active_boxes", 0) >= 2, srep
        assert "actions/windrest_blade_art.action.json" in srep.get("action_saved_files", []), srep

        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in manifest.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Web+PCK bundle, found {rust_hits}"

        print("[2/3] Booting WindRest out_web/game.pck & running 4-bone Rig IK + Sword-Art Root Motion...")
        play_out = tmp_path / "play_out"
        play_out.mkdir(parents=True, exist_ok=True)
        play_rep = tmp_path / "play_rep.json"
        play_scr = tmp_path / "play_script.json"
        play_scr.write_text(
            json.dumps(
                [
                    {
                        "op": "set_ik_target",
                        "skeleton_id": "windrest_scarf_rig",
                        "constraint_id": "scarf_flow",
                        "target": [11.9, 9.4],
                        "weight": 1.0,
                    },
                    {"op": "play_action_clip", "clip_id": "windrest_blade_art", "facing_x": 1.0},
                    {"op": "move", "dx": 0.0, "dy": 0.0, "steps": 6, "dt": 0.05},
                    {"op": "capture", "label": "p17c_03_windrest_pck_rootmotion"},
                    {"op": "move", "dx": 0.0, "dy": 0.0, "steps": 6, "dt": 0.05},
                    {"op": "dispatch_ui_action", "action": "farm_harvest"},
                    {"op": "capture", "label": "p17c_04_windrest_pck_harvest"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pck_cwd = tmp_path / "pck_cwd"
        pck_cwd.mkdir(parents=True, exist_ok=True)
        pw = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(play_scr),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep),
            ],
            cwd=str(pck_cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window --pck failed:\n{pw.stdout}\n{pw.stderr}"
        wrep = json.loads(play_rep.read_text(encoding="utf-8"))
        assert wrep.get("skinned_4bone_verts", 0) >= 16, wrep
        assert wrep.get("ik_stacks_solved", 0) >= 1, wrep
        assert wrep.get("root_motion_distance", 0.0) >= 1.0, wrep
        assert wrep.get("action_vfx_cues_fired", 0) >= 1, wrep

        studio_shots = [
            studio_out / "p17c_01_windrest_rig_heatmap.png",
            studio_out / "p17c_02_windrest_action_framedata.png",
        ]
        play_shots = [
            play_out / "p17c_03_windrest_pck_rootmotion.png",
            play_out / "p17c_04_windrest_pck_harvest.png",
        ]
        hashes = [_check_png(s, (1280, 760), check_docks=True) for s in studio_shots]
        hashes.extend(_check_png(s, (1280, 720), check_docks=False) for s in play_shots)
        assert len(set(hashes)) == 4, f"All 4 P17-C PNGs must be distinct, got {hashes}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in studio_shots + play_shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: bones={srep['rig_bone_count']}, studio_verts={srep['rig_mesh_vert_count']}, "
            f"win_verts={wrep['skinned_4bone_verts']}, rm_dist={wrep['root_motion_distance']:.2f}, "
            f"vfx={wrep['action_vfx_cues_fired']}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print(f"[3/3] Chaining Phase 17 + Phase 16 + ... + Phase 7 full regression suite ({len(CHAIN_SCRIPTS)} gates)...")
        for script_name in CHAIN_SCRIPTS:
            sp = AGE_EXAMPLES / "examples" / "2d" / script_name
            assert sp.is_file(), f"missing chained verification script: {sp}"
            cmd = [sys.executable, str(sp), "--auto-ui", str(args.auto_ui)]
            if script_name not in ("verify_p14a.py", "verify_p14b.py"):
                cmd.append("--skip-chains")
            cp = subprocess.run(cmd, capture_output=True, text=True, check=False)
            assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
            print(f"  -> [CHAIN PASS] {script_name}")
    else:
        print("[3/3] --skip-chains passed.")

    print("verify_p17c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
