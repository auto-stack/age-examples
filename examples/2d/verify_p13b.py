#!/usr/bin/env python3
"""Automated P13-B Gate: WindRest Haven Commercial Loop + 1k Cave Monte Carlo + 30d Economy Simulation (.pck)."""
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


def _check_png(path: Path, expected_size: tuple[int, int], min_colors: int = 24) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == expected_size, f"expected {expected_size}, got {img.size} ({path})"
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= min_colors, f"PNG {path} looks blank ({n_colors} colors)"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    sync_py = WINDREST_ROOT / "tools" / "sync_auto_zones.py"
    build_pck_py = WINDREST_ROOT / "tools" / "build_pck.py"
    assert sync_py.is_file() and build_pck_py.is_file()
    assert (WINDREST_ROOT / "data" / "windrest_economy.csv").is_file()

    print("[1/4] Verifying WindRest Haven Pure-Auto project & Phase 13 schema...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc_sync.returncode == 0, f"sync_auto_zones --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}"

    with tempfile.TemporaryDirectory(prefix="p13b_gate_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pack" / "WindRestHavenAuto.pck"
        man_out = tmp_path / "pack" / "WindRestHavenAuto.manifest.json"

        print("[2/4] Packing Zero-Rust WindRestHavenAuto.pck...")
        proc_pack = subprocess.run(
            [
                sys.executable,
                str(build_pck_py),
                "--project",
                str(WINDREST_ROOT),
                "--auto-ui",
                str(args.auto_ui),
                "--pure-auto",
                "--out-pck",
                str(pck_out),
                "--out-manifest",
                str(man_out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert proc_pack.returncode == 0, f"build_pck failed:\n{proc_pack.stdout}\n{proc_pack.stderr}"
        man_data = json.loads(man_out.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"

        print("[3/4] Running WindRest Haven Commercial Loop (Farm -> Town -> Cave + 1k Sim + 30d Econ)...")
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "rep.json"
        scr_path = tmp_path / "scr.json"
        scr_path.write_text(
            json.dumps(
                [
                    {"op": "dispatch_ui_action", "action": "farm_harvest"},
                    {"op": "dispatch_ui_action", "action": "run_windrest_econ_30d"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 3, "dt": 0.02},
                    {"op": "capture", "label": "p13b_01_farm_econ_30d"},
                    {"op": "dispatch_ui_action", "action": "travel_qingxi_town"},
                    {"op": "dispatch_ui_action", "action": "star_chronicle_start"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 2, "dt": 0.02},
                    {"op": "capture", "label": "p13b_02_town_dialogue_econ"},
                    {"op": "dispatch_ui_action", "action": "star_chronicle_accept"},
                    {"op": "dispatch_ui_action", "action": "travel_spirit_cave"},
                    {"op": "dispatch_ui_action", "action": "wind_guardian_equip"},
                    {"op": "dispatch_ui_action", "action": "run_windrest_cave_sim"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 3, "dt": 0.02},
                    {"op": "capture", "label": "p13b_03_cave_1k_monte_carlo"},
                    {"op": "move", "dx": 1.0, "dy": -0.25, "steps": 6, "dt": 0.04},
                    {"op": "dispatch_ui_action", "action": "cast_wind_crescent"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "steps": 4, "dt": 0.025},
                    {"op": "dispatch_ui_action", "action": "cave_pity_loot"},
                    {"op": "capture", "label": "p13b_04_cave_commercial_clear"},
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pw = subprocess.run(
            [str(window_exe), "--pck", str(pck_out), "--script", str(scr_path), "--out-dir", str(out_dir), "--report", str(rep_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        assert pw.returncode == 0, f"windrest p13b failed:\n{pw.stdout}\n{pw.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("balance_curves_evaluated", 0) >= 1, f"expected curve eval >= 1, got {rep}"
        assert rep.get("script_kv", {}).get("crop_y15") == "1.30", f"expected crop_y15=1.30, got {rep}"
        assert rep.get("combat_sim_trials_run") == 1000, f"expected 1000 cave trials, got {rep}"
        assert rep.get("combat_sim_alerts", ["err"]) == [], f"expected balanced cave alerts, got {rep}"
        assert rep.get("economy_sim_days_run") == 30, f"expected 30 econ days, got {rep}"
        assert rep.get("economy_sim_alerts", ["err"]) == [], f"expected balanced economy alerts, got {rep}"
        assert rep.get("quest_dag_completed_count", 0) >= 1
        assert rep.get("loot_pity_triggers", 0) >= 1

        labels = [
            "p13b_01_farm_econ_30d",
            "p13b_02_town_dialogue_econ",
            "p13b_03_cave_1k_monte_carlo",
            "p13b_04_cave_commercial_clear",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) == 4, f"expected 4 distinct visual states, got hashes={hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")

        print(
            f"  -> OK: curves={rep.get('balance_curves_evaluated')}, trials={rep.get('combat_sim_trials_run')}, "
            f"win_rate={rep.get('combat_sim_last_win_rate'):.2f}, econ30d={rep.get('economy_sim_final_gold'):.0f}g, "
            f"alerts=0, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[4/4] Chaining verify_p13a, verify_p12b, verify_p11b, verify_p10b, verify_p7c (--skip-chains)...")
        for script_name in ["verify_p13a.py", "verify_p12b.py", "verify_p11b.py", "verify_p10b.py", "verify_p7c.py"]:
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

    print("verify_p13b.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
