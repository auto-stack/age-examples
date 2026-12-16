#!/usr/bin/env python3
"""Automated P8-A Gate: Non-Farming Pure-Auto Relic Dash Arena (.pck + Scripting 3.0 + Sandbox)."""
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
ARENA_ROOT = AGE_EXAMPLES / "examples" / "2d" / "p8a_pure_auto_arena"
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
    assert (ARENA_ROOT / "project.json").is_file()

    with tempfile.TemporaryDirectory(prefix="p8a_gate_") as tmp:
        tmp_path = Path(tmp)
        stage = tmp_path / "stage"
        shutil.copytree(
            ARENA_ROOT,
            stage,
            ignore=shutil.ignore_patterns("saves", "out", "*.pck", "*.exe"),
        )
        pack_script = tmp_path / "pack.json"
        pack_script.write_text(
            json.dumps(
                [
                    {
                        "op": "export_pck",
                        "title": "RelicDashArena",
                        "platform": "desktop_win64",
                        "entry_point": "project.json",
                        "out_pck": "RelicDashArena.pck",
                        "out_manifest": "RelicDashArena.manifest.json",
                    }
                ],
                indent=2,
            ),
            encoding="utf-8",
        )
        pack_out = tmp_path / "pack"
        pack_rep = tmp_path / "pack_report.json"

        print("[1/3] Packing Zero-Rust RelicDashArena.pck via age-2d-studio...")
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

        man_data = json.loads((pack_out / "RelicDashArena.manifest.json").read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"
        assert any(p.endswith(".at") for p in paths), f"missing .at script in manifest: {paths}"

        print("[2/3] Running headless Scripting 3.0 + Sandbox GPU sequence...")
        actions = [
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 2},
            {"op": "capture", "label": "p8a_01_arena_ready"},
            {"op": "dispatch_ui_action", "action": "pulse_scan"},
            {"op": "step", "move_x": 0.5, "move_y": 0.0, "dt": 0.025, "steps": 14},
            {"op": "capture", "label": "p8a_02_raycast_tween_shake"},
            {"op": "dispatch_ui_action", "action": "dash_relic"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 2},
            {"op": "dispatch_ui_action", "action": "reset_and_load"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 2},
            {"op": "capture", "label": "p8a_03_relic_kv_restored"},
            {"op": "dispatch_ui_action", "action": "test_sandbox"},
            {"op": "step", "move_x": 0.0, "move_y": 0.0, "dt": 0.016, "steps": 2},
            {"op": "capture", "label": "p8a_04_sandbox_caught"},
        ]
        script_file = tmp_path / "run_p8a.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = tmp_path / "out"
        rep_file = tmp_path / "report.json"

        p2 = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(pack_out / "RelicDashArena.pck"),
                "--script",
                str(script_file),
                "--out-dir",
                str(out_dir),
                "--report",
                str(rep_file),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        assert p2.returncode == 0, f"age-2d-window --pck failed:\n{p2.stdout}\n{p2.stderr}"
        rep = json.loads(rep_file.read_text(encoding="utf-8"))

        kv = rep.get("script_kv", {})
        assert kv.get("score") == "25", f"expected kv.score=25 after save/reload, got {kv}"
        assert kv.get("ray.laser.hit") == "1", f"expected ray.laser.hit=1, got {kv}"
        assert float(kv.get("ray.laser.x", "0")) >= 10.5, f"expected ray hit pillar ~11, got {kv}"
        assert rep.get("script_error_count", 0) >= 1, f"expected sandbox error count >=1, got {rep}"
        assert "DivByZero" in (rep.get("last_script_error") or ""), f"unexpected sandbox err: {rep.get('last_script_error')}"

        labels = [
            "p8a_01_arena_ready",
            "p8a_02_raycast_tween_shake",
            "p8a_03_relic_kv_restored",
            "p8a_04_sandbox_caught",
        ]
        hashes = [_check_png(out_dir / f"{lbl}.png", (1280, 720)) for lbl in labels]
        assert len(set(hashes)) >= 3, f"expected distinct visual states, got hashes={hashes}"

        if args.save_shots is not None:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for lbl in labels:
                shutil.copy2(out_dir / f"{lbl}.png", args.save_shots / f"{lbl}.png")
        print(
            f"  -> OK: kv.score={kv.get('score')}, ray.x={kv.get('ray.laser.x')}, "
            f"sandbox_errors={rep.get('script_error_count')}, PNGs={len(labels)} (distinct={len(set(hashes))})"
        )

    if not args.skip_chains:
        print("[3/3] Chaining verify_p7c.py --skip-chains...")
        p7c = AGE_EXAMPLES / "examples" / "2d" / "verify_p7c.py"
        if p7c.is_file():
            cp = subprocess.run(
                [sys.executable, str(p7c), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            assert cp.returncode == 0, f"chained verify_p7c.py failed:\n{cp.stdout}\n{cp.stderr}"
    else:
        print("[3/3] --skip-chains passed.")

    print("verify_p8a.py: ALL GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
