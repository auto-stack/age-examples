#!/usr/bin/env python3
"""Automated P14-A Gate: AGE Studio 8.0 Interactive Inspector, ColorPicker, Dock Splitters & Timeline 2.0."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p14a_studio8_inspector_timeline"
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
        assert n_colors >= 32, f"PNG {path} looks blank ({n_colors} colors)"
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
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p14a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "report.json"
        scr_path = tmp_path / "script.json"
        actions = [
            {"op": "open_project"},
            {"op": "set_dock_sizes", "left_w": 228, "right_w": 256, "bottom_h": 158},
            {"op": "scene_add_node", "name": "Beacon_A", "pos": [2.0, 2.5]},
            {"op": "scene_add_node", "name": "Beacon_B", "pos": [5.5, 3.2]},
            {"op": "scene_select_node", "path": "Root/Beacon_A"},
            {
                "op": "inspector_edit_node",
                "visible": True,
                "position": [3.5, 2.4],
                "color_hex": "#45E6FFFF",
            },
            {"op": "capture_workbench", "label": "p14a_01_studio8_inspector", "width": 1280, "height": 760},
            {"op": "set_inspector_filter", "filter": "color"},
            {
                "op": "inspector_edit_node",
                "scale": [1.5, 1.5],
                "modulate": [1.0, 0.62, 0.23, 1.0],
            },
            {"op": "set_atmosphere_preview", "lut": "WarmGolden", "fog_density": 0.28},
            {"op": "set_audio_bus_volume", "bus": "bgm", "volume": 0.95},
            {"op": "set_inspector_export", "node": "Beacon_A", "key": "glow_power", "value": 85.0},
            {"op": "capture_workbench", "label": "p14a_02_color_picker_sliders", "width": 1280, "height": 760},
            {"op": "set_inspector_filter", "filter": ""},
            {
                "op": "timeline_add_keyframe_eased",
                "target": "Beacon_A",
                "prop": "position.x",
                "time": 0.0,
                "value": 1.0,
                "easing": "ease_in_out",
            },
            {
                "op": "timeline_add_keyframe_eased",
                "target": "Beacon_A",
                "prop": "position.x",
                "time": 1.0,
                "value": 7.0,
                "easing": "bezier",
            },
            {
                "op": "timeline_add_keyframe_eased",
                "target": "Beacon_A",
                "prop": "position.y",
                "time": 0.0,
                "value": 1.8,
                "easing": "ease_out",
            },
            {
                "op": "timeline_add_keyframe_eased",
                "target": "Beacon_A",
                "prop": "position.y",
                "time": 1.0,
                "value": 4.2,
                "easing": "linear",
            },
            {"op": "scrub_timeline", "time": 0.5},
            {"op": "timeline_apply_playhead"},
            {"op": "capture_workbench", "label": "p14a_03_timeline_t05_eased", "width": 1280, "height": 760},
            {"op": "timeline_move_keyframe", "track_idx": 0, "key_idx": 1, "time": 1.4, "value": 8.2},
            {"op": "timeline_set_easing", "track_idx": 0, "key_idx": 0, "easing": "ease_in"},
            {"op": "scrub_timeline", "time": 1.4},
            {"op": "timeline_apply_playhead"},
            {"op": "save_timeline_anim", "rel_path": "anims/beacon_loop.anim.json"},
            {"op": "capture_workbench", "label": "p14a_04_timeline_t10_moved_key", "width": 1280, "height": 760},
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
        assert rep["timeline_key_count"] == 4, rep
        assert rep["timeline_applied_samples"] == 2, rep
        assert abs(rep["timeline_playhead"] - 1.4) < 1e-3, rep
        assert rep["workbench_dock_sizes"] == [80, 158, 228, 256], rep
        pos = rep.get("scene_selected_pos", [0.0, 0.0])
        assert abs(pos[0] - 8.2) < 0.05 and abs(pos[1] - 4.2) < 0.05, f"unexpected Beacon_A pos={pos}"
        anim_path = stage / "anims" / "beacon_loop.anim.json"
        assert anim_path.is_file(), "missing exported anim.json"
        anim_doc = json.loads(anim_path.read_text(encoding="utf-8"))
        assert len(anim_doc.get("tracks", [])) == 2, anim_doc

        shots = [Path(pth) for pth in rep["workbench_captures"]]
        assert len(shots) == 4, shots
        hashes = [_check_png(s, (1280, 760)) for s in shots]
        assert len(set(hashes)) == 4, "All 4 P14-A workbench screenshots must be visually distinct!"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for s in shots:
                shutil.copy2(s, args.save_shots / s.name)

        print(
            f"  -> OK: dock={rep['workbench_dock_sizes']}, keys={rep['timeline_key_count']}, "
            f"applied={rep['timeline_applied_samples']}, pos={pos}, PNGs={len(shots)} (distinct={len(set(hashes))})"
        )
    print("verify_p14a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
