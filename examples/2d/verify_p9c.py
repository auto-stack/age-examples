#!/usr/bin/env python3
"""Automated P9-C Gate: AGE Studio 5.5 Live Script Diagnostics, Reload, Layer Visibility, Prefabs & Web+PCK Launch."""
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
SPIRE_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p9a_pure_auto_platformer"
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
    assert (SPIRE_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p9c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            SPIRE_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)
        script_path = stage / "scripts" / "spire_ctrl.at"
        valid_src = script_path.read_text(encoding="utf-8")

        print("[1/5] Studio 5.5 clean script check + Prefab save/instantiate...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "validate_scripts"},
                {"op": "save_prefab", "node_name": "Player", "rel_path": "prefabs/hero.prefab.json"},
                {"op": "instantiate_prefab", "rel_path": "prefabs/hero.prefab.json", "instance_name": "HeroClone", "offset": [5.0, 6.5]},
                {"op": "capture_workbench", "label": "p9c_01_studio55_clean", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep1.json",
        )
        assert rep1.get("script_error_count") == 0, f"expected clean scripts, got {rep1}"
        assert rep1.get("prefab_count", 0) == 2, f"expected prefab_count=2, got {rep1}"
        assert rep1.get("scene_nodes", 0) >= 3, f"expected >=3 scene nodes after prefab clone, got {rep1}"
        assert (stage / "prefabs" / "hero.prefab.json").is_file()

        print("[2/5] Injecting syntax fault -> verifying Studio 5.5 live script error detection...")
        script_path.write_text("pub fn broken( { ???", encoding="utf-8")
        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "validate_scripts"},
                {"op": "capture_workbench", "label": "p9c_02_script_error", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep2.json",
        )
        assert rep2.get("script_error_count", 0) >= 1, f"expected syntax error flagged, got {rep2}"
        diags2 = rep2.get("script_diagnostics", [])
        assert any(not d.get("ok", True) for d in diags2), f"expected failing script diag, got {diags2}"

        print("[3/5] Restoring script -> ReloadProject + SetLayerVisible(terrain, false) + Web/PCK Export...")
        script_path.write_text(valid_src, encoding="utf-8")
        rep3 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "reload_project"},
                {"op": "set_layer_visible", "layer": 1, "visible": False},
                {"op": "capture_workbench", "label": "p9c_03_layer_hidden_reload", "width": 1280, "height": 720},
                {"op": "set_layer_visible", "layer": 1, "visible": True},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep3.json",
        )
        assert rep3.get("script_error_count") == 0, f"expected fixed scripts on reload, got {rep3}"
        assert rep3.get("reload_count", 0) >= 1, f"expected reload_count>=1, got {rep3}"
        assert rep3.get("hidden_layer_count") == 0, f"expected layer 1 restored visible before export, got {rep3}"
        wb_files = rep3.get("web_bundle_files", [])
        assert len(wb_files) == 3, f"expected 3 web bundle files, got {wb_files}"

        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        web_man = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Studio Web+PCK bundle, found {rust_hits}"

        print("[4/5] Booting Studio-exported out_web/game.pck via age-2d-window.exe...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 15},
                    {"op": "capture", "label": "p9c_04_exported_pck_run"},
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
        assert prep.get("platformer_active") is True
        assert prep.get("timers_fired", 0) >= 1

        studio_labels = [
            "p9c_01_studio55_clean",
            "p9c_02_script_error",
            "p9c_03_layer_hidden_reload",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 720), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p9c_04_exported_pck_run.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(play_out / "p9c_04_exported_pck_run.png", args.save_shots / "p9c_04_exported_pck_run.png")

        print(
            f"  -> OK: diags_err={rep2.get('script_error_count')}, reloads={rep3.get('reload_count')}, "
            f"prefabs={rep1.get('prefab_count')}, bundle_files={len(wb_files)}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[5/5] Chaining Phase 9 + Phase 8 + Phase 7 regression suite...")
        for script_name in [
            "verify_p9b.py",
            "verify_p9a.py",
            "verify_p8c.py",
            "verify_p8b.py",
            "verify_p8a.py",
            "verify_p7c.py",
        ]:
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
        print("[5/5] --skip-chains passed.")

    print("verify_p9c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
