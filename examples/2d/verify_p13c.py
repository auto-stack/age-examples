#!/usr/bin/env python3
"""Automated P13-C Gate: AGE Studio 7.5 Balance Curves, CSV<>JSON Sync, 1k Monte Carlo, 30d Economy & Full P7-P13 Regression."""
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
DEMO_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p13a_balance_sim_arena"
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
    assert (DEMO_ROOT / "project.json").is_file()

    item_schema = {
        "primary_key": "id",
        "columns": [
            {"name": "id", "field_type": "str", "required": True},
            {"name": "tier", "field_type": "int", "required": True, "min": 1.0, "max": 5.0},
            {"name": "rarity", "field_type": "str", "required": True, "allowed_values": ["common", "rare", "epic", "legendary"]},
            {"name": "sell_price", "field_type": "float", "required": True, "min": 1.0, "max": 9999.0},
            {"name": "attack_bonus", "field_type": "int", "required": True, "min": 0.0, "max": 999.0},
        ],
    }

    curve_action = {
        "op": "set_balance_curve",
        "curve": {
            "id": "boss_hp_scale",
            "name": "Boss HP Progression",
            "x_min": 1.0,
            "x_max": 30.0,
            "formula": {"kind": "power", "base": 120.0, "coeff": 18.0, "exponent": 1.35},
            "monotonic_non_decreasing": True,
        },
    }

    sync_actions = [
        curve_action,
        {
            "op": "sync_balance_csv_json",
            "table_id": "items_balance",
            "csv_rel_path": "data/items_balance.csv",
            "json_rel_path": "data/items_balance.json",
            "schema": item_schema,
            "direction": "csv_to_json",
        },
        {
            "op": "sync_balance_csv_json",
            "table_id": "items_balance",
            "csv_rel_path": "data/items_roundtrip.csv",
            "json_rel_path": "data/items_balance.json",
            "schema": item_schema,
            "direction": "json_to_csv",
        },
    ]

    mc_action = {
        "op": "run_combat_monte_carlo",
        "config": {
            "id": "studio_mc_1k",
            "player": {
                "name": "Aegis Hero",
                "stats": {"max_hp": 160, "attack": 18, "defense": 5, "crit_rate": 0.25, "crit_mult": 1.7, "armor_pen": 0.15, "poise_max": 50.0, "element_res": 0.0},
                "base_damage": 14,
                "attack_interval_sec": 0.85,
                "posture_damage": 18.0,
            },
            "enemy": {
                "name": "Test Guardian",
                "stats": {"max_hp": 210, "attack": 17, "defense": 5, "crit_rate": 0.22, "crit_mult": 1.75, "armor_pen": 0.15, "poise_max": 60.0, "element_res": 0.0},
                "base_damage": 16,
                "attack_interval_sec": 0.90,
                "posture_damage": 16.0,
            },
            "trials": 1000,
            "seed": 42,
            "max_duration_sec": 60.0,
            "target_win_rate_range": [0.40, 0.95],
            "target_ttk_range": [3.0, 20.0],
        },
        "save_report_rel": "reports/combat_1k.json",
    }

    econ_action = {
        "op": "run_economy_sim",
        "config": {
            "id": "studio_econ_30d",
            "days": 30,
            "starting_gold": 500.0,
            "flows": [
                {"id": "crops", "label": "Harvest Sales", "is_inflow": True, "daily_base": 160.0, "daily_linear_growth": 4.0, "curve_id": "yield_curve"},
                {"id": "upkeep", "label": "Upkeep Sink", "is_inflow": False, "daily_base": 170.0, "daily_linear_growth": 4.5},
            ],
            "inflation_peak_multiplier": 10.0,
            "deflation_floor_gold": 10.0,
            "min_sink_ratio": 0.45,
        },
        "save_report_rel": "reports/economy_30d.json",
    }

    with tempfile.TemporaryDirectory(prefix="p13c_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        studio_out = tmp_path / "studio_out"
        studio_out.mkdir(parents=True, exist_ok=True)

        print("[1/5] Opening P13-A Aegis Balance Lab in AGE Studio 7.5...")
        rep1 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                {"op": "capture_workbench", "label": "p13c_01_studio75_loaded", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep1.json",
        )
        assert rep1.get("balance_curve_count", 0) >= 2, f"expected preloaded curves >= 2, got {rep1}"

        print("[2/5] Authoring progression curve & bidirectional CSV<>JSON schema roundtrip...")
        rep2 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *sync_actions,
                {"op": "capture_workbench", "label": "p13c_02_studio75_curves_csv", "width": 1280, "height": 720},
            ],
            studio_out,
            tmp_path / "rep2.json",
        )
        assert rep2.get("balance_curve_count", 0) >= 3, f"expected >= 3 curves, got {rep2}"
        assert rep2.get("balance_table_rows") == 3, f"expected 3 rows, got {rep2}"
        assert rep2.get("balance_schema_errors", ["err"]) == [], f"expected 0 schema errors, got {rep2}"
        assert (stage / "data" / "items_balance.json").is_file()
        assert (stage / "data" / "items_roundtrip.csv").is_file()

        print("[3/5] Running 1k Combat Monte Carlo + 30d Economy Sim & Zero-Rust Web+PCK export...")
        rep3 = _run_studio(
            studio_exe,
            stage,
            [
                {"op": "open_project"},
                *sync_actions,
                mc_action,
                econ_action,
                {"op": "capture_workbench", "label": "p13c_03_studio75_sim_charts", "width": 1280, "height": 720},
                {"op": "export_web_bundle", "out_dir": "out_web"},
            ],
            studio_out,
            tmp_path / "rep3.json",
        )
        assert rep3.get("combat_sim_trials") == 1000, f"expected 1000 trials, got {rep3}"
        assert rep3.get("economy_sim_days") == 30, f"expected 30 days, got {rep3}"
        assert rep3.get("combat_sim_alerts", ["err"]) == []
        assert rep3.get("economy_sim_alerts", ["err"]) == []
        assert (stage / "reports" / "combat_1k.json").is_file()
        assert (stage / "reports" / "economy_30d.json").is_file()

        pck_path = stage / "out_web" / "game.pck"
        man_path = stage / "out_web" / "manifest.json"
        assert pck_path.is_file() and man_path.is_file()
        web_man = json.loads(man_path.read_text(encoding="utf-8"))
        asset_paths = [a["rel_path"] for a in web_man.get("assets", [])]
        rust_hits = [p for p in asset_paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in Studio 7.5 Web+PCK bundle, found {rust_hits}"

        print("[4/5] Booting Studio-exported out_web/game.pck via age-2d-window.exe...")
        play_out = tmp_path / "play_out"
        play_rep_path = tmp_path / "play_rep.json"
        play_script_path = tmp_path / "play_script.json"
        play_script_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "act_curve_eval"},
                    {"op": "dispatch_ui_action", "action": "act_sim_balanced"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 3},
                    {"op": "capture", "label": "p13c_04_exported_pck_sim"},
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
        assert prep.get("balance_curves_evaluated", 0) >= 1
        assert prep.get("combat_sim_trials_run") == 1000
        assert prep.get("economy_sim_days_run") == 30

        studio_labels = [
            "p13c_01_studio75_loaded",
            "p13c_02_studio75_curves_csv",
            "p13c_03_studio75_sim_charts",
        ]
        hashes = [_check_png(studio_out / f"{lbl}.png", (1280, 720), check_docks=True) for lbl in studio_labels]
        hashes.append(_check_png(play_out / "p13c_04_exported_pck_sim.png", (1280, 720), check_docks=False))
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in studio_labels:
                shutil.copy2(studio_out / f"{lbl}.png", args.save_shots / f"{lbl}.png")
            shutil.copy2(
                play_out / "p13c_04_exported_pck_sim.png",
                args.save_shots / "p13c_04_exported_pck_sim.png",
            )

        print(
            f"  -> OK: curves={rep3.get('balance_curve_count')}, rows={rep3.get('balance_table_rows')}, "
            f"trials={rep3.get('combat_sim_trials')}, win={rep3.get('combat_sim_win_rate'):.2f}, "
            f"econ30d={rep3.get('economy_sim_final_gold'):.0f}g, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[5/5] Chaining Phase 13 + Phase 12 + Phase 11 + Phase 10 + Phase 9 + Phase 8 + Phase 7 commercial regression suite...")
        for script_name in [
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
            cp = subprocess.run(
                [sys.executable, str(sp), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            assert cp.returncode == 0, f"chained {script_name} failed:\n{cp.stdout}\n{cp.stderr}"
            print(f"  -> [CHAIN PASS] {script_name}")
    else:
        print("[5/5] --skip-chains passed.")

    print("verify_p13c.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
