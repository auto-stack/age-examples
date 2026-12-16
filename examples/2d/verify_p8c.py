#!/usr/bin/env python3
"""Automated P8-C Gate: AGE Studio 5.0 WYSIWYG Workflow (Assets -> Overlays -> UI Editor -> Web+PCK -> Runtime Launch)."""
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
                ("top_bar", (160, 8, 1120, 74)),
                ("left_dock", (8, 90, 200, 580)),
                ("right_dock", (1078, 90, 1272, 580)),
                ("bottom_dock", (160, 600, 1120, 712)),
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
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (WINDREST_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p8c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        stage.mkdir(parents=True, exist_ok=True)
        shutil.copy2(WINDREST_ROOT / "project.json", stage / "project.json")
        for sub in ["assets", "zones", "scripts", "ui"]:
            shutil.copytree(WINDREST_ROOT / sub, stage / sub)

        print("[1/4] Driving age-2d-studio.exe 5.0 WYSIWYG pipeline...")
        studio_actions = [
            {"op": "open_project"},
            {"op": "scan_assets"},
            {"op": "switch_tab", "tab": "assets"},
            {"op": "capture_workbench", "label": "p8c_01_assets_browser", "width": 1280, "height": 720},
            {
                "op": "set_live_debugger",
                "colliders": True,
                "navmesh": True,
                "lights": True,
                "gizmos": True,
                "draw_calls": 4,
                "batch_savings": 0.96,
                "active_chunks": 4,
            },
            {"op": "switch_tab", "tab": "scene2d"},
            {"op": "capture_workbench", "label": "p8c_02_debug_overlays", "width": 1280, "height": 720},
            {"op": "switch_tab", "tab": "ui_layout"},
            {"op": "load_ui_tree", "rel_path": "ui/windrest_hud.json"},
            {
                "op": "add_ui_child",
                "parent_id": "top_row",
                "id": "studio5_badge",
                "kind": "label",
                "label": "[color=#7DFF9B]S5[/color]",
            },
            {"op": "move_ui_node", "id": "top_bar", "dx": 0.0, "dy": 2.0},
            {"op": "save_ui_tree", "rel_path": "ui/windrest_hud.json"},
            {"op": "capture_workbench", "label": "p8c_03_ui_wysiwyg_editor", "width": 1280, "height": 720},
            {"op": "export_web_bundle", "out_dir": "out_web"},
        ]
        studio_script = tmp_path / "studio5.json"
        studio_script.write_text(json.dumps(studio_actions, indent=2), encoding="utf-8")
        studio_out = tmp_path / "studio_out"
        studio_rep_file = tmp_path / "studio_report.json"

        ps = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(studio_script),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep_file),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert ps.returncode == 0, f"age-2d-studio failed:\n{ps.stdout}\n{ps.stderr}"
        srep = json.loads(studio_rep_file.read_text(encoding="utf-8"))

        assert srep.get("assets_scanned", 0) >= 15, f"expected >= 15 scanned assets, got {srep}"
        assert srep.get("ui_nodes_count", 0) >= 20, f"expected >= 20 UI nodes, got {srep}"
        assert srep.get("selected_ui_node") == "studio5_badge", f"expected selected studio5_badge, got {srep}"
        wb_files = srep.get("web_bundle_files", [])
        assert len(wb_files) == 3, f"expected 3 web bundle files, got {wb_files}"

        pck_path = stage / "out_web" / "game.pck"
        manifest_path = stage / "out_web" / "manifest.json"
        html_path = stage / "out_web" / "index.html"
        assert pck_path.is_file() and manifest_path.is_file() and html_path.is_file()

        web_man = json.loads(manifest_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust files in Web+PCK bundle, found: {rust_hits}"

        print("[2/4] Booting Studio-exported out_web/game.pck in age-2d-window.exe...")
        play_actions = [
            {"op": "step", "move_x": 0.25, "move_y": 0.15, "dt": 0.02, "steps": 5},
            {"op": "capture", "label": "p8c_04_exported_pck_play"},
        ]
        play_script = tmp_path / "play_p8c.json"
        play_script.write_text(json.dumps(play_actions, indent=2), encoding="utf-8")
        play_out = tmp_path / "play_out"
        play_rep_file = tmp_path / "play_report.json"

        pw = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pck_path),
                "--script",
                str(play_script),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep_file),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window --pck on Studio bundle failed:\n{pw.stdout}\n{pw.stderr}"
        prep = json.loads(play_rep_file.read_text(encoding="utf-8"))
        assert prep.get("minimap_rendered"), "expected minimap rendered in exported .pck"

        print("[3/4] Checking 4x 1280x720 Studio + Runtime PNG captures...")
        studio_labels = ["p8c_01_assets_browser", "p8c_02_debug_overlays", "p8c_03_ui_wysiwyg_editor"]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 720), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p8c_04_exported_pck_play.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(play_out / "p8c_04_exported_pck_play.png", args.save_shots / "p8c_04_exported_pck_play.png")

        print(
            f"  -> OK: assets_scanned={srep.get('assets_scanned')}, "
            f"ui_nodes={srep.get('ui_nodes_count')}, web_bundle=3 files, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining full Phase 8 + Phase 7 regression suite (verify_p8b, verify_p8a, verify_p7c)...")
        for script_name in ["verify_p8b.py", "verify_p8a.py", "verify_p7c.py"]:
            sp = AGE_EXAMPLES / "examples" / "2d" / script_name
            if sp.is_file():
                cp = subprocess.run(
                    [sys.executable, str(sp), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[4/4] --skip-chains passed.")

    print("verify_p8c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
