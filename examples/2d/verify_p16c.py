#!/usr/bin/env python3
"""Automated P16-C Gate: WindRest Haven Studio 9.0 Productivity + Zero-Rust PCK & Full 27-Gate P7-P16 Regression."""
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
    lantern_path = WINDREST_ROOT / "scripts" / "lantern_spirit_s3.at"
    assert (WINDREST_ROOT / "project.json").is_file()
    assert lantern_path.is_file()

    orig_lantern = lantern_path.read_text(encoding="utf-8")
    target_snippet = '        let ok0 = state.set_str(me, "mood", "glowing")\n        if ok0 {'
    assert target_snippet in orig_lantern, "expected p15_lantern_activate snippet in lantern_spirit_s3.at"
    updated_lantern = orig_lantern.replace(
        target_snippet,
        '        let ok0 = state.set_str(me, "mood", "glowing")\n        let ok_hot = state.set_i32(me, "studio9_hot", 9)\n        if ok0 && ok_hot >= 0 {',
        1,
    )

    with tempfile.TemporaryDirectory(prefix="p16c_gate_") as tmp:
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

        print("[1/3] Exercising AGE Studio 9.0 (Marquee, Gizmo 2.0, Multi-Tab, History Jump, Thumbnails, Hot-Reload) on WindRest Haven...")
        rep_studio = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "set_dock_sizes", "left_w": 236, "right_w": 268, "bottom_h": 162},
                {"op": "scene_add_node", "name": "Studio9_LanternA", "pos": [6.0, 5.0]},
                {"op": "scene_add_node", "name": "Studio9_LanternB", "pos": [8.5, 6.2]},
                {"op": "scene_add_node", "name": "Studio9_LanternC", "pos": [11.8, 7.4]},
                {"op": "scene_marquee_select", "min": [5.5, 4.5], "max": [12.5, 8.0], "additive": False},
                {"op": "set_gizmo_snap", "grid": 0.5, "rot_deg": 15.0, "scale_step": 0.25},
                {"op": "scene_set_gizmo", "mode": "rotate"},
                {"op": "scene_multi_transform", "delta_pos": [0.4, -0.3], "delta_rot_deg": 42.0, "scale_mul": [1.1, 1.1]},
                {"op": "scene_align_selected", "mode": "distribute_x"},
                {"op": "doc_tab_new", "id": "cottage_layout", "title": "Cottage Layout"},
                {"op": "doc_tab_switch", "id": "main"},
                {"op": "history_jump_to", "target_cursor": 1},
                {"op": "capture_workbench", "label": "p16c_01_windrest_studio9_gizmo_tabs", "width": 1280, "height": 760},
                {"op": "build_asset_thumbnails", "open_assets_tab": False},
                {"op": "build_asset_thumbnails", "open_assets_tab": True},
                {"op": "capture_workbench", "label": "p16c_02_windrest_thumbs_gallery", "width": 1280, "height": 760},
                {"op": "open_script_ide", "script_path": "scripts/lantern_spirit_s3.at"},
                {"op": "save_script_file", "script_path": "scripts/lantern_spirit_s3.at", "content": updated_lantern},
                {"op": "hot_reload_check"},
                {"op": "capture_workbench", "label": "p16c_03_windrest_hotreload_ide", "width": 1280, "height": 760},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep_studio.json",
        )
        assert rep_studio.get("multi_selected_count", 0) >= 3, rep_studio
        assert rep_studio.get("doc_tab_count") == 2, rep_studio
        assert rep_studio.get("active_doc_tab") == "main", rep_studio
        assert rep_studio.get("history_cursor") == 1, rep_studio
        assert rep_studio.get("thumbnail_count", 0) >= 10, rep_studio
        assert rep_studio.get("thumbnail_cache_hits", 0) >= 10, rep_studio
        assert rep_studio.get("hot_reload_count", 0) >= 1, rep_studio
        assert any(p.endswith("scripts/lantern_spirit_s3.at") for p in rep_studio.get("hot_reloaded_scripts", [])), rep_studio
        assert rep_studio.get("lsp_diag_count") == 0, rep_studio

        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in manifest.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Web+PCK bundle, found {rust_hits}"
        assert "scripts/lantern_spirit_s3.at" in asset_paths, asset_paths

        print("[2/3] Booting hot-reloaded WindRest out_web/game.pck & exercising Script 3.0 patrol + harvest...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "p15_lantern_activate"},
                    {"op": "script_step", "dx": 0.0, "dy": 0.0, "steps": 6, "dt": 0.016},
                    {"op": "dispatch_ui_action", "action": "farm_harvest"},
                    {"op": "capture", "label": "p16c_04_windrest_pck_runtime"},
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
                str(play_script_path),
                "--out-dir",
                str(play_out),
                "--report",
                str(play_rep_path),
            ],
            cwd=str(pck_cwd),
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"age-2d-window --pck failed:\n{pw.stdout}\n{pw.stderr}"
        prep = json.loads(play_rep_path.read_text(encoding="utf-8"))
        assert prep.get("script3_calls_executed", 0) >= 6, prep
        assert prep.get("script3_state_keys", 0) >= 3, prep

        studio_labels = [
            "p16c_01_windrest_studio9_gizmo_tabs",
            "p16c_02_windrest_thumbs_gallery",
            "p16c_03_windrest_hotreload_ide",
        ]
        play_labels = [
            "p16c_04_windrest_pck_runtime",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 760), check_docks=True) for lbl in studio_labels]
        hashes.extend(_check_png(play_out / f"{lbl}.png", (1280, 720), check_docks=False) for lbl in play_labels)
        assert len(set(hashes)) == 4, f"Expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            for lbl in play_labels:
                shutil.copy2(play_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")

        print(
            f"  -> OK: multi_sel={rep_studio['multi_selected_count']}, tabs={rep_studio['doc_tab_count']}, "
            f"history={rep_studio['history_cursor']}/{rep_studio['history_total']}, "
            f"thumbs={rep_studio['thumbnail_count']} (hits={rep_studio['thumbnail_cache_hits']}), "
            f"hot_reloads={rep_studio['hot_reload_count']}, lsp_diags={rep_studio['lsp_diag_count']}, "
            f"s3_calls={prep['script3_calls_executed']}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print(f"[3/3] Chaining Phase 16 + Phase 15 + ... + Phase 7 full regression suite ({len(CHAIN_SCRIPTS)} gates)...")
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

    print("verify_p16c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
