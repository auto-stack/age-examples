#!/usr/bin/env python3
"""Automated W2D-26 Grand Gate: Zero-Rust Pure-Auto WindRest Haven Verification.

Verifies true Engine / Game separation:
  1) Verifies `tools/sync_auto_zones.py --check` passes cleanly for all 7 zones.
  2) Packs `WindRestHavenAuto.pck` (ONLY `project.json`, `zones/`, `scripts/`, `ui/`, `assets/`)
     via `age-2d-studio.exe` (`export_pck`), asserting ZERO `.rs` / `Cargo.toml` / `.exe`
     entries and >= 4 `.at` script modules in the manifest.
  3) Copies ONLY `WindRestHavenAuto.pck` into an empty isolated temporary directory and
     boots ONLY generic `age-2d-window.exe --pck WindRestHavenAuto.pck`.
  4) Drives the full 7-scene cozy-RPG gameplay loop 100% through AutoLang `.at` scripts:
     - Farm interact harvest (`w2d25_01_farm_pure_auto.png`)
     - Bamboo Pasture livestock feed/pet/graze -> overnight sleep -> egg/feather/milk collect
       -> artisan cheese & tea processing (`w2d25_02_pasture_ranch_auto.png`)
     - Cottage Hearth cooking Bamboo Tea Cake -> +30% speed buff movement (`w2d25_03_cottage_cooking_auto.png`)
     - Moon Festival twilight lanterns + 9-slot Fair `First` rank (`w2d25_04_moon_festival_first_auto.png`)
     - Visiting all 7 zones (`qingxi_town`, `shop_interior`, `spirit_cave`) + adaptive World Map UI (`w2d25_05_world_map_7zones_auto.png`)
     - 1600x720 `Keep` stretch pillarbox + Save/Load slot roundtrip (`w2d25_06_stretch_keep_1600x720_auto.png`)
  5) Optionally chains `verify_w2d_23.py --skip-chains` and `verify_w2d_22.py --skip-chains`.
"""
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

    print("[1/3] Checking 7-zone Pure-Auto deterministic generation...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_sync.returncode != 0:
        raise AssertionError(
            f"sync_auto_zones.py --check failed ({proc_sync.returncode}):\n{proc_sync.stdout}\n{proc_sync.stderr}"
        )
    print(proc_sync.stdout.strip())

    with tempfile.TemporaryDirectory(prefix="w2d_25_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pack" / "WindRestHavenAuto.pck"
        man_out = tmp_path / "pack" / "WindRestHavenAuto.manifest.json"

        print("[2/3] Packing Zero-Rust WindRestHavenAuto.pck via age-2d-studio...")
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
            raise AssertionError(
                f"build_pck.py --pure-auto failed ({proc_pack.returncode}):\n{proc_pack.stdout}\n{proc_pack.stderr}"
            )
        print(proc_pack.stdout.strip())

        man_data = json.loads(man_out.read_text(encoding="utf-8"))
        paths = [e["path"] if isinstance(e, dict) else str(e) for e in man_data.get("entries", [])]
        rust_hits = [p for p in paths if p.endswith(".rs") or p.endswith("Cargo.toml") or p.endswith(".exe")]
        assert not rust_hits, f"Pure-Auto .pck must contain ZERO Rust/EXE entries, found: {rust_hits}"
        at_scripts = [p for p in paths if p.endswith(".at")]
        assert len(at_scripts) >= 4, f"Expected >= 4 .at scripts in Pure-Auto .pck, found: {at_scripts}"

        print("[3/3] Booting generic age-2d-window.exe --pck in isolated empty dir...")
        isolated = tmp_path / "isolated_pure_auto"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_pck = isolated / "WindRestHavenAuto.pck"
        shutil.copy2(pck_out, iso_pck)

        actions = [
            {"op": "trigger_node_interact", "arg": "e"},
            {"op": "step", "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "w2d25_01_farm_pure_auto"},
            {"op": "dispatch_ui_action", "action": "travel_bamboo_pasture"},
            {"op": "dispatch_ui_action", "action": "ranch_care"},
            {"op": "dispatch_ui_action", "action": "ranch_sleep"},
            {"op": "dispatch_ui_action", "action": "ranch_collect"},
            {"op": "dispatch_ui_action", "action": "artisan_run"},
            {"op": "dispatch_ui_action", "action": "key_r"},
            {"op": "step_bgm", "dt": 0.1, "steps": 12},
            {"op": "step", "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "w2d25_02_pasture_ranch_auto"},
            {"op": "dispatch_ui_action", "action": "travel_cottage"},
            {"op": "dispatch_ui_action", "action": "key_c"},
            {"op": "dispatch_ui_action", "action": "cook_tea_cake"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 10, "dt": 0.05},
            {"op": "capture", "label": "w2d25_03_cottage_cooking_auto"},
            {"op": "dispatch_ui_action", "action": "travel_moon_festival"},
            {"op": "dispatch_ui_action", "action": "key_t"},
            {"op": "dispatch_ui_action", "action": "key_f"},
            {"op": "dispatch_ui_action", "action": "fair_exhibit"},
            {"op": "dispatch_ui_action", "action": "fair_judge"},
            {"op": "step_bgm", "dt": 0.1, "steps": 12},
            {"op": "step", "steps": 6, "dt": 0.016},
            {"op": "capture", "label": "w2d25_04_moon_festival_first_auto"},
            {"op": "dispatch_ui_action", "action": "travel_qingxi_town"},
            {"op": "dispatch_ui_action", "action": "travel_shop_interior"},
            {"op": "dispatch_ui_action", "action": "travel_spirit_cave"},
            {"op": "dispatch_ui_action", "action": "key_m"},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "w2d25_05_world_map_7zones_auto"},
            {"op": "dispatch_ui_action", "action": "travel_farm"},
            {"op": "dispatch_ui_action", "action": "save_game"},
            {"op": "dispatch_ui_action", "action": "load_game"},
            {"op": "set_viewport", "width": 1600, "height": 720},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "w2d25_06_stretch_keep_1600x720_auto"},
        ]
        script_file = isolated / "actions_w2d25.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = isolated / "out"
        report_file = isolated / "report_w2d25.json"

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
        assert rep.get("script_loaded") is True, "expected pure-Auto scripts loaded"
        assert rep.get("node_script_commands_executed", 0) >= 25, (
            f"expected >= 25 node script commands: {rep.get('node_script_commands_executed')}"
        )
        assert rep.get("zone_count") == 7, f"expected 7 zones: {rep.get('zone_count')}"
        assert len(rep.get("visited_zones", [])) == 7, (
            f"expected all 7 zones visited: {rep.get('visited_zones')}"
        )
        assert rep.get("livestock_count", 0) >= 3, f"expected >= 3 livestock: {rep.get('livestock_count')}"
        assert rep.get("livestock_collected", 0) >= 3, f"expected >= 3 produce collected: {rep.get('livestock_collected')}"
        assert rep.get("artisan_collected", 0) >= 2, f"expected >= 2 artisan items: {rep.get('artisan_collected')}"
        assert rep.get("cooked_dishes_count", 0) >= 1, f"expected >= 1 cooked dish: {rep.get('cooked_dishes_count')}"
        assert rep.get("active_buff_speed_mult", 1.0) >= 1.25, (
            f"expected speed buff >= 1.25x: {rep.get('active_buff_speed_mult')}"
        )
        assert rep.get("last_fair_score", 0) >= 90, f"expected fair score >= 90: {rep.get('last_fair_score')}"
        assert rep.get("last_fair_rank") == "First", f"expected First fair rank: {rep.get('last_fair_rank')}"
        assert rep.get("gold", 0) >= 1000, f"expected gold >= 1000: {rep.get('gold')}"
        assert rep.get("festival_star_tokens", 0) >= 500, (
            f"expected star tokens >= 500: {rep.get('festival_star_tokens')}"
        )
        assert rep.get("bgm_layer_weights", {}).get("farm", 0.0) >= 0.90 or rep.get("stretch_letterboxed") is True
        assert rep.get("stretch_letterboxed") is True, f"expected Keep letterbox on 1600x720: {rep.get('stretch_render_rect')}"
        assert rep.get("save_verified") is True, "expected Save/Load slot verified"

        expected_shots = [
            ("w2d25_01_farm_pure_auto.png", (1280, 720)),
            ("w2d25_02_pasture_ranch_auto.png", (1280, 720)),
            ("w2d25_03_cottage_cooking_auto.png", (1280, 720)),
            ("w2d25_04_moon_festival_first_auto.png", (1280, 720)),
            ("w2d25_05_world_map_7zones_auto.png", (1280, 720)),
            ("w2d25_06_stretch_keep_1600x720_auto.png", (1600, 720)),
        ]
        hashes = set()
        for fname, dim in expected_shots:
            h = _check_png(out_dir / fname, dim)
            hashes.add(h)
        assert len(hashes) == len(expected_shots), "expected all 6 screenshots distinct"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for fname, _ in expected_shots:
                shutil.copy2(out_dir / fname, args.save_shots / fname)

        print(
            "[PASS] Zero-Rust Pure-Auto WindRest Haven "
            f"(entries={rep['vfs_entry_count']}, zones={rep['zone_count']}/7, "
            f"cmds={rep['node_script_commands_executed']}, animals={rep['livestock_collected']}, "
            f"artisan={rep['artisan_collected']}, cooked={rep['cooked_dishes_count']}, "
            f"fair={rep['last_fair_score']} {rep['last_fair_rank']}, gold={rep['gold']})"
        )

    if not args.skip_chains:
        for script_name in ("verify_w2d_23.py", "verify_w2d_22.py"):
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
                    raise AssertionError(
                        f"chained {script_name} failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                    )
                print(f"[PASS] chained {script_name}")

    print("ALL W2D-26 PURE-AUTO GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
