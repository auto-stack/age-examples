#!/usr/bin/env python3
"""Automated P14-C Gate: WindRest Haven in AGE Studio 8.0 + Zero-Rust Web/PCK Playback & Full P7-P14 Regression."""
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


def _run_studio(studio_exe: Path, stage: Path, actions: list[dict], out_dir: Path, rep_path: Path) -> dict:
    scr_path = out_dir.parent / f"{rep_path.stem}_script.json"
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
    return json.loads(rep_path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (WINDREST_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p14c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "windrest_stage"
        shutil.copytree(
            WINDREST_ROOT,
            stage,
            ignore=shutil.ignore_patterns(
                "runner", "saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"
            ),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)

        print("[1/5] Opening WindRest Haven in AGE Studio 8.0 (Inspector + Timeline 2.0)...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "set_dock_sizes", "left_w": 224, "right_w": 256, "bottom_h": 154},
                {"op": "scene_add_node", "name": "Lantern_West", "pos": [6.0, 4.5]},
                {"op": "scene_select_node", "path": "Root/Lantern_West"},
                {
                    "op": "inspector_edit_node",
                    "visible": True,
                    "position": [7.5, 4.8],
                    "color_hex": "#FFD266FF",
                },
                {
                    "op": "timeline_add_keyframe_eased",
                    "target": "Lantern_West",
                    "prop": "position.x",
                    "time": 0.0,
                    "value": 5.5,
                    "easing": "ease_in_out",
                },
                {
                    "op": "timeline_add_keyframe_eased",
                    "target": "Lantern_West",
                    "prop": "position.x",
                    "time": 1.0,
                    "value": 9.5,
                    "easing": "bezier",
                },
                {"op": "scrub_timeline", "time": 0.5},
                {"op": "timeline_apply_playhead"},
                {"op": "save_timeline_anim", "rel_path": "anims/windrest_lantern.anim.json"},
                {"op": "capture_workbench", "label": "p14c_01_windrest_studio8_timeline", "width": 1280, "height": 760},
            ],
            studio_out,
            tmp_path / "rep1.json",
        )
        assert rep1.get("timeline_key_count", 0) == 2, rep1
        assert rep1.get("timeline_applied_samples", 0) >= 1, rep1
        assert (stage / "anims" / "windrest_lantern.anim.json").is_file()

        print("[2/5] Opening WindRest Haven Dialogue Graph in NodeGraph canvas...")
        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "open_node_graph", "domain": "dialogue"},
                {"op": "graph_auto_layout"},
                {"op": "capture_workbench", "label": "p14c_02_windrest_dialogue_graph", "width": 1280, "height": 760},
            ],
            studio_out,
            tmp_path / "rep2.json",
        )
        assert rep2.get("graph_domain") == "dialogue", rep2
        assert rep2.get("graph_node_count", 0) >= 1, rep2

        print("[3/5] Compiling WindRest VisualShader WGSL & exporting Zero-Rust Web+PCK bundle...")
        rep3 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "open_node_graph", "domain": "visual_shader"},
                {"op": "graph_set_param", "node_id": "pulse", "key": "freq", "value": "2.8"},
                {"op": "graph_auto_layout"},
                {"op": "graph_sync_or_export", "out_rel_path": "out/windrest_water_glow.wgsl"},
                {"op": "capture_workbench", "label": "p14c_03_windrest_visual_shader", "width": 1280, "height": 760},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep3.json",
        )
        assert rep3.get("compiled_wgsl_bytes", 0) >= 150, rep3
        assert (stage / "out" / "windrest_water_glow.wgsl").is_file()
        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        web_man = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Web+PCK bundle, found {rust_hits}"

        print("[4/5] Booting Studio-exported WindRest out_web/game.pck via age-2d-window.exe...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "farm_harvest"},
                    {"op": "dispatch_ui_action", "action": "run_windrest_econ_30d"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
                    {"op": "capture", "label": "p14c_04_windrest_pck_runtime"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(play_script_path),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window --pck failed:\n{pw.stdout}\n{pw.stderr}"
        prep = json.loads(play_rep_path.read_text(encoding="utf-8"))
        assert prep.get("balance_curves_evaluated", 0) >= 1, prep
        assert prep.get("economy_sim_days_run") == 30, prep

        studio_labels = [
            "p14c_01_windrest_studio8_timeline",
            "p14c_02_windrest_dialogue_graph",
            "p14c_03_windrest_visual_shader",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 760), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p14c_04_windrest_pck_runtime.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(
                play_out / "p14c_04_windrest_pck_runtime.png",
                args.save_shots / "p14c_04_windrest_pck_runtime.png",
            )

        print(
            f"  -> OK: windrest timeline_keys={rep1.get('timeline_key_count')}, "
            f"dlg_nodes={rep2.get('graph_node_count')}, wgsl={rep3.get('compiled_wgsl_bytes')}B, "
            f"econ30d={prep.get('economy_sim_days_run')}d, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[5/5] Chaining Phase 14 + Phase 13 + ... + Phase 7 full commercial regression suite (21 gates)...")
        for script_name in [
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
        ]:
            sp = AGE_EXAMPLES / "examples" / "2d" / script_name
            assert sp.is_file(), f"missing chained verification script: {sp}"
            cmd = [sys.executable, str(sp), "--auto-ui", str(args.auto_ui)]
            if script_name not in ("verify_p14a.py", "verify_p14b.py"):
                cmd.append("--skip-chains")
            cp = subprocess.run(cmd, capture_output=True, text=True, check=False)
            assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
            print(f"  -> [CHAIN PASS] {script_name}")
    else:
        print("[5/5] --skip-chains passed.")

    print("verify_p14c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
