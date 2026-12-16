#!/usr/bin/env python3
"""Automated P7-A Gate: WindRest Haven Visual HUD Icons, Grid Farming, Real Audio, Weather, Atomic Disk Save & Fade Warps."""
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
    assert sync_py.is_file(), f"missing {sync_py}"
    assert build_pck_py.is_file(), f"missing {build_pck_py}"

    print("[1/3] Checking deterministic P7-A Pure-Auto project & zones...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_sync.returncode != 0:
        raise AssertionError(f"sync_auto_zones.py --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}")

    with tempfile.TemporaryDirectory(prefix="p7a_gate_") as tmp:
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
        assert len(at_scripts) >= 4, f"Expected >= 4 .at scripts, found: {at_scripts}"

        print("[3/3] Booting isolated age-2d-window.exe --pck...")
        isolated = tmp_path / "isolated_p7a"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_pck = isolated / "WindRestHavenAuto.pck"
        shutil.copy2(pck_out, iso_pck)

        actions = [
            {"op": "step", "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "p7a_01_hud_hotbar_farm"},
            # Walk south to plot (9, 16) and hoe -> plant rice -> water
            {"op": "move", "dx": 0.0, "dy": 1.0, "steps": 18, "dt": 0.05},
            {"op": "select_hotbar", "slot": 3},
            {"op": "dispatch_ui_action", "action": "act_hoe"},
            {"op": "dispatch_ui_action", "action": "act_plant"},
            {"op": "dispatch_ui_action", "action": "act_water"},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7a_02_grid_farming_planted"},
            # Open 27-slot backpack UI
            {"op": "dispatch_ui_action", "action": "key_bag"},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7a_03_backpack_27slots"},
            {"op": "dispatch_ui_action", "action": "key_esc"},
            # Toggle rain weather & verify rain streaks
            {"op": "dispatch_ui_action", "action": "act_rain"},
            {"op": "step", "steps": 24, "dt": 0.025},
            {"op": "capture", "label": "p7a_04_rain_weather"},
            # Ship 1x fresh_rice, sleep 2 days so rain grows new rice to stage 3 & shipping pays +45g, then harvest
            {"op": "dispatch_ui_action", "action": "act_ship"},
            {"op": "dispatch_ui_action", "action": "key_n"},
            {"op": "dispatch_ui_action", "action": "key_n"},
            {"op": "dispatch_ui_action", "action": "act_harvest"},
            # Save & Load verified atomic disk save, then confirm Rain weather state
            {"op": "dispatch_ui_action", "action": "save_game"},
            {"op": "dispatch_ui_action", "action": "load_game"},
            {"op": "dispatch_ui_action", "action": "act_rain"},
            # Fade warp to cottage
            {"op": "trigger_fade_warp", "zone": "cottage", "spawn": [8.0, 9.2]},
            {"op": "step", "steps": 24, "dt": 0.05},
            {"op": "capture", "label": "p7a_05_cottage_fade_warp"},
            # Responsive 1600x720 stretch Keep check
            {"op": "set_viewport", "width": 1600, "height": 720},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7a_06_cottage_1600x720"},
        ]
        script_file = isolated / "actions_p7a.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = isolated / "out"
        report_file = isolated / "report_p7a.json"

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
            raise AssertionError(
                f"age-2d-window --pck failed ({proc_run.returncode}):\n{proc_run.stdout}\n{proc_run.stderr}"
            )

        rep = json.loads(report_file.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep.get('vfs_source_kind')}"
        assert rep.get("farm_plots_count") == 12, f"expected 12 farm plots: {rep.get('farm_plots_count')}"
        assert rep.get("farm_harvested_count", 0) >= 1, f"expected >= 1 harvest: {rep.get('farm_harvested_count')}"
        assert rep.get("gold", 0) >= 295, f"expected shipping payout gold >= 295: {rep.get('gold')}"
        assert rep.get("hotbar_slot") == 3, f"expected hotbar_slot == 3: {rep.get('hotbar_slot')}"
        assert rep.get("weather") == "Rain", f"expected weather == Rain: {rep.get('weather')}"
        assert rep.get("sounds_loaded", 0) >= 10, f"expected >= 10 sounds loaded: {rep.get('sounds_loaded')}"
        assert rep.get("floating_texts_spawned", 0) >= 4, f"expected >= 4 floating texts: {rep.get('floating_texts_spawned')}"
        assert rep.get("save_verified") is True, "expected disk save verified"
        save_path = rep.get("disk_save_path")
        assert save_path and (Path(save_path).is_file() or (isolated / save_path).is_file()), f"missing atomic disk save file: {save_path}"
        assert rep.get("current_map") == "cottage", f"expected fade warp to cottage: {rep.get('current_map')}"
        assert rep.get("stretch_letterboxed") is True, f"expected letterbox on 1600x720"

        expected_shots = [
            ("p7a_01_hud_hotbar_farm.png", (1280, 720)),
            ("p7a_02_grid_farming_planted.png", (1280, 720)),
            ("p7a_03_backpack_27slots.png", (1280, 720)),
            ("p7a_04_rain_weather.png", (1280, 720)),
            ("p7a_05_cottage_fade_warp.png", (1280, 720)),
            ("p7a_06_cottage_1600x720.png", (1600, 720)),
        ]
        hashes = {_check_png(out_dir / f, d) for f, d in expected_shots}
        assert len(hashes) == len(expected_shots), "expected all 6 P7-A screenshots distinct"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for fname, _ in expected_shots:
                shutil.copy2(out_dir / fname, args.save_shots / fname)

        print(
            f"[PASS] P7-A WindRest Haven (plots={rep['farm_plots_count']}, "
            f"harvested={rep['farm_harvested_count']}, gold={rep['gold']}, "
            f"weather={rep['weather']}, sounds={rep['sounds_loaded']}, "
            f"floats={rep['floating_texts_spawned']}, map={rep['current_map']})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_25.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_25.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(f"chained verify_w2d_25.py failed:\n{proc_prev.stdout}\n{proc_prev.stderr}")
            print("[PASS] chained verify_w2d_25.py")

    print("ALL P7-A PURE-AUTO GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
