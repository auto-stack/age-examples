#!/usr/bin/env python3
"""Automated P13-A Gate: Aegis Balance Lab (Pure-Auto .pck Curves, 1000-Trial Combat Monte Carlo & 30d Economy Sim)."""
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

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    assert (DEMO_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p13a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            DEMO_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "out_web", "*.pck", "*.exe", "__pycache__"),
        )
        pack_script = tmp_path / "pack.json"
        pack_script.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "AegisBalanceLab",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "AegisBalanceLab.pck",
                        "out_manifest": "AegisBalanceLab.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pack_out = tmp_path / "pack"
        pack_rep = tmp_path / "pack_report.json"

        print("[1/3] Packing Zero-Rust AegisBalanceLab.pck via age-2d-studio...")
        p1 = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(stage),
                "--script",
                str(pack_script),
                "--out-dir",
                str(pack_out),
                "--report",
                str(pack_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p1.returncode == 0, f"pack failed:\n{p1.stdout}\n{p1.stderr}"
        pck_path = pack_out / "AegisBalanceLab.pck"
        manifest_path = pack_out / "AegisBalanceLab.manifest.json"
        assert pck_path.is_file() and manifest_path.is_file()
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in manifest.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"
        assert any(p.endswith(".at") for p in paths)

        print("[2/3] Booting AegisBalanceLab.pck and executing P13 Balance & Sim sequence...")
        out_dir = tmp_path / "out"
        rep_path = tmp_path / "rep.json"
        scr_path = tmp_path / "scr.json"
        scr_path.write_text(
            json.dumps(
                [
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "dispatch_ui_action", "action": "act_curve_eval"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "capture", "label": "p13a_01_curve_evaluated"},
                    {"op": "dispatch_ui_action", "action": "act_sim_balanced"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "capture", "label": "p13a_02_balanced_sim_chart"},
                    {"op": "dispatch_ui_action", "action": "act_sim_overtuned"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "capture", "label": "p13a_03_overtuned_boss_alert"},
                    {"op": "dispatch_ui_action", "action": "act_sim_hyper"},
                    {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.02, "steps": 2},
                    {"op": "capture", "label": "p13a_04_hyperinflation_alert"},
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
        assert pw.returncode == 0, f"age-2d-window --pck failed:\n{pw.stdout}\n{pw.stderr}"
        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("balance_curves_evaluated", 0) >= 1, f"expected curve eval >= 1, got {rep}"
        assert rep.get("script_kv", {}).get("yield_d15") == "1.30", f"expected yield_d15=1.30, got {rep}"
        assert rep.get("combat_sim_trials_run") == 1000, f"expected 1000 trials, got {rep}"
        assert rep.get("economy_sim_days_run") == 30, f"expected 30 days, got {rep}"
        assert any("INFLATION_ALERT" in a for a in rep.get("economy_sim_alerts", [])), f"expected INFLATION_ALERT, got {rep}"
        assert any("LOW_WIN_RATE_ALERT" in a for a in rep.get("combat_sim_alerts", [])), f"expected LOW_WIN_RATE_ALERT, got {rep}"

        labels = [
            "p13a_01_curve_evaluated",
            "p13a_02_balanced_sim_chart",
            "p13a_03_overtuned_boss_alert",
            "p13a_04_hyperinflation_alert",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) == 4, f"expected 4 distinct PNG captures, got {hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")

        print(
            f"  -> OK: curves={rep.get('balance_curves_evaluated')}, trials={rep.get('combat_sim_trials_run')}, "
            f"days={rep.get('economy_sim_days_run')}, final_gold={rep.get('economy_sim_final_gold'):.0f}g, "
            f"alerts={len(rep.get('combat_sim_alerts', [])) + len(rep.get('economy_sim_alerts', []))}, PNGs=4 (distinct=4)"
        )

    if not args.skip_chains:
        print("[3/3] Chaining verify_p12c.py --skip-chains...")
        cp = subprocess.run(
            [
                sys.executable,
                str(AGE_EXAMPLES / "examples" / "2d" / "verify_p12c.py"),
                "--auto-ui",
                str(args.auto_ui),
                "--skip-chains",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert cp.returncode == 0, f"chained verify_p12c.py failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[3/3] --skip-chains passed.")

    print("verify_p13a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
