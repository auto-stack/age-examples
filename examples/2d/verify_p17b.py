#!/usr/bin/env python3
"""Automated P17-B Gate: Frame-Data Hitbox/Hurtbox Timeline, Root Motion & Unified Afterimage/SlashRibbon/Trail VFX."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p17b_action_framedata_rootmotion"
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

    with tempfile.TemporaryDirectory(prefix="p17b_gate_") as tmp:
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
                        "op": "action_add_box_key",
                        "clip_id": "dash_slash",
                        "track_id": "guard_aura",
                        "kind": "guardbox",
                        "key": {"frame": 1, "active": True, "offset": [0.45, 0.0], "size": [0.8, 1.1]},
                    },
                    {"op": "action_add_bone_key", "clip_id": "dash_slash", "bone_idx": 1, "key": {"frame": 5, "angle_rad": 0.45}},
                    {"op": "action_add_root_motion_key", "clip_id": "dash_slash", "key": {"frame": 10, "pos": [2.4, 0.0]}},
                    {"op": "action_scrub_frame", "clip_id": "dash_slash", "frame": 1},
                    {"op": "capture_workbench", "label": "p17b_01_studio_startup_frame", "width": 1280, "height": 760},
                    {"op": "action_scrub_frame", "clip_id": "dash_slash", "frame": 5},
                    {"op": "action_save_clip", "rel_path": "actions/dash_slash.action.json"},
                    {"op": "capture_workbench", "label": "p17b_02_studio_active_hitbox", "width": 1280, "height": 760},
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
        assert srep.get("action_scrub_frame") == 5, srep
        assert srep.get("action_active_boxes", 0) >= 2, srep
        assert srep.get("action_root_motion_pos", [0.0, 0.0])[0] >= 1.2, srep
        assert "slash_arc" in srep.get("action_active_vfx", []), srep
        assert "actions/dash_slash.action.json" in srep.get("action_saved_files", []), srep
        assert (stage / "actions" / "dash_slash.action.json").is_file()

        play_out = tmp_path / "play_out"
        play_out.mkdir(parents=True, exist_ok=True)
        play_rep = tmp_path / "play_rep.json"
        play_scr = tmp_path / "play_script.json"
        play_scr.write_text(
            json.dumps(
                [
                    {"op": "play_action_clip", "clip_id": "dash_slash", "facing_x": 1.0},
                    {"op": "move", "dx": 0.0, "dy": 0.0, "steps": 4, "dt": 0.05},
                    {"op": "capture", "label": "p17b_03_runtime_rootmotion_trail"},
                    {"op": "move", "dx": 0.0, "dy": 0.0, "steps": 8, "dt": 0.05},
                    {"op": "capture", "label": "p17b_04_runtime_hitbox_impact"},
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
        assert wrep.get("action_clips_played", 0) >= 1, wrep
        assert wrep.get("root_motion_distance", 0.0) >= 1.5, wrep
        assert wrep.get("action_vfx_cues_fired", 0) >= 2, wrep
        assert wrep.get("action_hitbox_hits", 0) >= 1, wrep
        assert wrep.get("afterimages_spawned", 0) >= 1, wrep
        assert wrep.get("slash_arcs_spawned", 0) >= 1, wrep

        studio_shots = [
            studio_out / "p17b_01_studio_startup_frame.png",
            studio_out / "p17b_02_studio_active_hitbox.png",
        ]
        play_shots = [
            play_out / "p17b_03_runtime_rootmotion_trail.png",
            play_out / "p17b_04_runtime_hitbox_impact.png",
        ]
        hashes = [_check_png(s, (1280, 760), check_docks=True) for s in studio_shots]
        hashes.extend(_check_png(s, (1280, 720), check_docks=False) for s in play_shots)
        assert len(set(hashes)) == 4, f"All 4 P17-B PNGs must be distinct, got {hashes}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in studio_shots + play_shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: scrub_f={srep['action_scrub_frame']}, boxes={srep['action_active_boxes']}, "
            f"rm_dist={wrep['root_motion_distance']:.2f}, vfx={wrep['action_vfx_cues_fired']}, "
            f"hits={wrep['action_hitbox_hits']}, afterimages={wrep['afterimages_spawned']}, "
            f"slash_arcs={wrep['slash_arcs_spawned']}, PNGs=4 (distinct=4)"
        )

    print("verify_p17b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
