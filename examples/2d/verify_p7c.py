#!/usr/bin/env python3
"""Automated P7-C Gate: Fishing Mini-Game & Spirit Cave Real-Time Combat / Magnet Loot / Mine Descent."""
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

    print("[1/3] Checking deterministic P7-C Pure-Auto project & zones...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_sync.returncode != 0:
        raise AssertionError(f"sync_auto_zones.py --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}")

    with tempfile.TemporaryDirectory(prefix="p7c_gate_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pack" / "WindRestHavenAuto.pck"
        man_out = tmp_path / "pack" / "WindRestHavenAuto.manifest.json"

        print("[2/3] Packing Zero-Rust WindRestHavenAuto.pck...")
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
        if proc_pack.returncode != 0:
            raise AssertionError(f"build_pck.py failed:\n{proc_pack.stdout}\n{proc_pack.stderr}")

        man_data = json.loads(man_out.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Expected ZERO Rust entries in .pck, found: {rust_hits}"
        at_scripts = [p for p in paths if p.endswith(".at")]
        assert len(at_scripts) >= 6, f"Expected >= 6 .at scripts, found: {at_scripts}"

        print("[3/3] Booting isolated age-2d-window.exe --pck...")
        isolated = tmp_path / "isolated_p7c"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_pck = isolated / "WindRestHavenAuto.pck"
        shutil.copy2(pck_out, iso_pck)

        actions = [
            # Walk to QingXi River bank and cast fishing line
            {"op": "dispatch_ui_action", "action": "travel_qingxi_town"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 34, "dt": 0.05},
            {"op": "dispatch_ui_action", "action": "key_fish"},
            {"op": "step_fishing", "hold_reel": False, "steps": 19, "dt": 0.05},
            {"op": "step_fishing", "hold_reel": True, "steps": 1, "dt": 0.05},
        ]
        # Deterministic player-input pulse tracker (bar follows fish center)
        bar_pos, bar_vel, bar_h = 0.35, 0.0, 0.28
        fish_pos, fish_vel, rng = 0.45, 0.0, 15 * 13 + 7
        for step_idx in range(44):
            hold = bar_pos < fish_pos - 0.10
            accel = 2.4 if hold else -1.9
            bar_vel = max(-1.8, min(1.8, bar_vel + accel * 0.05))
            bar_pos += bar_vel * 0.05
            if bar_pos <= 0.0:
                bar_pos, bar_vel = 0.0, max(0.0, bar_vel)
            elif bar_pos >= 1.0 - bar_h:
                bar_pos, bar_vel = 1.0 - bar_h, min(0.0, bar_vel)
            rng = (rng * 6364136223846793005 + 1442695040888963407) & ((1 << 64) - 1)
            r = ((rng >> 40) / float(1 << 24)) - 0.5
            fish_vel = max(-0.65, min(0.65, fish_vel * 0.90 + (r * 0.9 + (0.45 - fish_pos) * 0.65) * 0.05))
            fish_pos = max(0.05, min(0.90, fish_pos + fish_vel * 0.05))
            actions.append({"op": "step_fishing", "hold_reel": hold, "steps": 1, "dt": 0.05})
            if step_idx == 14:
                actions.append({"op": "capture", "label": "p7c_01_fishing_tension_bar"})
        actions.extend([
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7c_02_fish_caught"},
            {"op": "step", "steps": 24, "dt": 0.05},
            # Enter Spirit Crystal Cave, fight Moss Slime (hit-flash + HP bar), collect magnet loot, descend to Floor 2
            {"op": "dispatch_ui_action", "action": "travel_spirit_cave"},
            {"op": "move", "dx": 1.0, "dy": -0.2, "steps": 5, "dt": 0.05},
            {"op": "dispatch_ui_action", "action": "key_attack"},
            {"op": "step", "steps": 1, "dt": 0.016},
            {"op": "capture", "label": "p7c_03_cave_combat_hpbar"},
            {"op": "dispatch_ui_action", "action": "key_attack"},
            {"op": "step", "steps": 28, "dt": 0.05},
            {"op": "capture", "label": "p7c_04_cave_loot_collected"},
            {"op": "dispatch_ui_action", "action": "key_descend"},
            {"op": "step", "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "p7c_05_mine_floor2"},
        ])

        script_file = isolated / "actions_p7c.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = isolated / "out"
        report_file = isolated / "report_p7c.json"

        proc_run = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(iso_pck),
                "--script",
                str(script_file),
                "--out-dir",
                str(out_dir),
                "--report",
                str(report_file),
            ],
            cwd=str(isolated),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_run.returncode != 0:
            raise AssertionError(f"age-2d-window --pck failed:\n{proc_run.stdout}\n{proc_run.stderr}")

        rep = json.loads(report_file.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck"
        assert rep.get("fish_caught_count", 0) >= 1, f"expected >= 1 fish caught: {rep.get('fish_caught_count')}, phase={rep.get('fishing_phase')}"
        assert rep.get("inventory_counts", {}).get("river_crucian", 0) >= 1, f"missing river_crucian in inv: {rep.get('inventory_counts')}"
        assert rep.get("enemies_defeated", 0) >= 1, f"expected >= 1 enemy defeated: {rep.get('enemies_defeated')}"
        assert rep.get("loot_collected_count", 0) >= 1, f"expected >= 1 magnet loot collected: {rep.get('loot_collected_count')}"
        assert rep.get("inventory_counts", {}).get("earth_crystal", 0) >= 1, f"missing earth_crystal loot: {rep.get('inventory_counts')}"
        assert rep.get("mine_floor") == 2, f"expected mine_floor == 2: {rep.get('mine_floor')}"
        assert rep.get("gold", 0) >= 275, f"expected gold >= 275 (+25 loot gold): {rep.get('gold')}"

        expected_shots = [
            ("p7c_01_fishing_tension_bar.png", (1280, 720)),
            ("p7c_02_fish_caught.png", (1280, 720)),
            ("p7c_03_cave_combat_hpbar.png", (1280, 720)),
            ("p7c_04_cave_loot_collected.png", (1280, 720)),
            ("p7c_05_mine_floor2.png", (1280, 720)),
        ]
        hashes = {_check_png(out_dir / f, d) for f, d in expected_shots}
        assert len(hashes) == len(expected_shots), "expected all 5 P7-C screenshots distinct"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for fname, _ in expected_shots:
                shutil.copy2(out_dir / fname, args.save_shots / fname)

        print(
            f"[PASS] P7-C Fishing & Cave Combat (fish={rep['fish_caught_count']}, "
            f"enemies={rep['enemies_defeated']}, loot={rep['loot_collected_count']}, "
            f"floor={rep['mine_floor']}, gold={rep['gold']})"
        )

    if not args.skip_chains:
        for script_name in ("verify_p7b.py", "verify_p7a.py", "verify_w2d_25.py"):
            prev_gate = Path(__file__).resolve().parent / script_name
            if prev_gate.is_file():
                print(f"[CHAIN] Running {script_name} --skip-chains...")
                proc_prev = subprocess.run(
                    [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc_prev.returncode != 0:
                    raise AssertionError(f"chained {script_name} failed:\n{proc_prev.stdout}\n{proc_prev.stderr}")
                print(f"[PASS] chained {script_name}")

    print("ALL P7-C PURE-AUTO GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
