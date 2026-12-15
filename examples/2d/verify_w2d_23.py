#!/usr/bin/env python3
"""Automated W2D-23/W2D-24 (Phase 5 P2) Commercial Stardew Complete-Game & 7-Scene Gate:
  1) Packs WindRestHaven.pck (7 interconnected zones, pasture_festival atlas, 5 .at modules)
     into a clean temp directory via build_pck.py.
  2) Copies ONLY WindRestHaven.exe + WindRestHaven.pck into an empty isolated dir.
  3) Executes the end-to-end 7-zone gameplay loop under `--pck`:
     - Harvests ripe Rice & Tea on Farm -> tends & pets Hen/Duck/Cow in Bamboo Pasture
     - Sleeps overnight -> collects fresh eggs/milk -> processes Artisan Cheese & Osmanthus Tea
     - Cooks Osmanthus Rice Cake at Cottage Kitchen Hearth (+SpeedBoost food buff)
     - Judges 9-slot Moon Harvest Fair in Moon Festival plaza (`First` rank, >= 90 pts)
     - Opens adaptive `PastureBoard`, `Cooking`, `FestivalFair`, and 7-zone `WorldMap` UIs
     - Verifies `CanvasBatcher2d` batching, `ChunkStreamer2d`, `LayeredBgmMixer`, and `1600x720` Keep pillarbox
  4) Captures and validates 6 distinct screenshots (`5x 1280x720`, `1x 1600x720`).
  5) Optionally chains `verify_w2d_22.py --skip-chains` and `verify_w2d_18.py --skip-chains`.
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

    exe_src = WINDREST_ROOT / "WindRestHaven.exe"
    if not exe_src.is_file():
        exe_src = WINDREST_ROOT / "runner" / "target" / "release" / "windrest-haven-runner.exe"
    assert exe_src.is_file(), f"missing WindRestHaven.exe at {exe_src}"

    build_pck_py = WINDREST_ROOT / "tools" / "build_pck.py"
    assert build_pck_py.is_file(), f"missing {build_pck_py}"

    with tempfile.TemporaryDirectory(prefix="w2d_23_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pck_build" / "WindRestHaven.pck"
        man_out = tmp_path / "pck_build" / "WindRestHaven.manifest.json"

        print("[1/2] Packing 7-zone WindRestHaven.pck via age-2d-studio...")
        proc_pack = subprocess.run(
            [
                sys.executable,
                str(build_pck_py),
                "--project",
                str(WINDREST_ROOT),
                "--auto-ui",
                str(args.auto_ui),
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
                f"build_pck.py failed ({proc_pack.returncode}):\n{proc_pack.stdout}\n{proc_pack.stderr}"
            )
        print(proc_pack.stdout.strip())

        print("[2/2] Running isolated 7-zone Stardew complete loop (--pck)...")
        isolated = tmp_path / "isolated_release"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_exe = isolated / "WindRestHaven.exe"
        iso_pck = isolated / "WindRestHaven.pck"
        shutil.copy2(exe_src, iso_exe)
        shutil.copy2(pck_out, iso_pck)

        shots = [
            {
                "name": "_warmup_harvest_rice.png",
                "x": 6.5,
                "foot_y": 13.3,
                "facing": "south",
                "interact": True,
                "steps": 1,
                "dt": 0.05,
            },
            {
                "name": "_warmup_harvest_tea.png",
                "x": 7.5,
                "foot_y": 13.3,
                "facing": "south",
                "interact": True,
                "steps": 1,
                "dt": 0.05,
            },
            {
                "name": "w2d23_01_bamboo_pasture.png",
                "zone": "bamboo_pasture",
                "x": 12.6,
                "foot_y": 11.4,
                "facing": "west",
                "feed_pet_animals": True,
                "post_interact_steps": 4,
                "post_interact_dt": 0.05,
            },
            {
                "name": "w2d23_02_pasture_board.png",
                "zone": "bamboo_pasture",
                "x": 16.5,
                "foot_y": 9.8,
                "facing": "north",
                "sleep_night": True,
                "collect_animals": True,
                "artisan_demo": True,
                "screen": "pasture_board",
                "steps": 2,
                "dt": 0.05,
            },
            {
                "name": "w2d23_03_cottage_cooking.png",
                "zone": "cottage",
                "x": 10.6,
                "foot_y": 5.1,
                "facing": "north",
                "cook_recipe": "osmanthus_cake",
                "screen": "cooking",
                "steps": 2,
                "dt": 0.05,
            },
            {
                "name": "w2d23_04_moon_festival_fair.png",
                "zone": "moon_festival",
                "season": "autumn",
                "x": 14.0,
                "foot_y": 12.2,
                "facing": "north",
                "judge_fair": True,
                "bgm_step_sec": 1.6,
                "screen": "festival_fair",
                "steps": 2,
                "dt": 0.05,
            },
            {
                "name": "w2d23_05_world_map_7zones.png",
                "zone": "qingxi_town",
                "x": 12.2,
                "foot_y": 11.2,
                "facing": "east",
                "screen": "world_map",
                "menu_move": [0, 5],
                "steps": 2,
                "dt": 0.05,
            },
            {
                "name": "w2d23_06_ultrawide_keep_1600x720.png",
                "zone": "moon_festival",
                "season": "autumn",
                "x": 14.0,
                "foot_y": 11.8,
                "facing": "north",
                "screen": "in_game",
                "viewport": [1600, 720],
                "bgm_step_sec": 1.6,
                "steps": 3,
                "dt": 0.05,
            },
        ]

        shots_json = isolated / "w2d23_shots.json"
        shots_json.write_text(json.dumps(shots, indent=2), encoding="utf-8")
        cap_dir = isolated / "captures"
        rep_path = isolated / "w2d23_report.json"

        proc = subprocess.run(
            [
                str(iso_exe),
                "--pck",
                str(iso_pck),
                "--capture-dir",
                str(cap_dir),
                "--script",
                str(shots_json),
                "--report",
                str(rep_path),
            ],
            cwd=str(isolated),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"WindRestHaven.exe failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}"
            )

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected pck vfs: {rep}"
        assert rep.get("world_zones") == 7, f"expected 7 zones: {rep}"
        assert rep.get("batch_items_submitted", 0) >= 100, f"expected batched items: {rep}"
        assert rep.get("batch_savings_ratio", 0.0) >= 0.85, f"expected high batch savings: {rep}"
        assert rep.get("active_streamed_chunks", 0) >= 4, f"expected chunk streamer active: {rep}"
        assert rep.get("animals_petted", 0) >= 3, f"expected >= 3 petted animals: {rep}"
        assert rep.get("animal_produce_collected", 0) >= 3, f"expected >= 3 collected produce: {rep}"
        assert rep.get("artisan_collected", 0) >= 2, f"expected >= 2 artisan goods: {rep}"
        assert rep.get("dishes_cooked", 0) >= 1, f"expected >= 1 cooked dish: {rep}"
        assert rep.get("active_buffs", 0) >= 1, f"expected >= 1 active food buff: {rep}"
        assert rep.get("fair_score", 0) >= 90, f"expected fair score >= 90: {rep}"
        assert rep.get("fair_rank") == "First", f"expected First fair rank: {rep}"
        assert rep.get("stretch_letterboxed") is True, f"expected ultrawide letterboxed: {rep}"
        bgm = rep.get("bgm_layers", {})
        assert bgm.get("festival", 0.0) >= 0.95, f"expected festival layered BGM: {bgm}"

        expected_shots = [
            ("w2d23_01_bamboo_pasture.png", (1280, 720)),
            ("w2d23_02_pasture_board.png", (1280, 720)),
            ("w2d23_03_cottage_cooking.png", (1280, 720)),
            ("w2d23_04_moon_festival_fair.png", (1280, 720)),
            ("w2d23_05_world_map_7zones.png", (1280, 720)),
            ("w2d23_06_ultrawide_keep_1600x720.png", (1600, 720)),
        ]
        hashes = set()
        for fname, sz in expected_shots:
            p = cap_dir / fname
            hashes.add(_check_png(p, sz, min_colors=24))
        assert len(hashes) == len(expected_shots), "expected 6 visually distinct screenshots"

        # Check Keep pillarboxing black bars on left/right edges of 1600x720 capture
        with Image.open(cap_dir / "w2d23_06_ultrawide_keep_1600x720.png") as uw:
            px_l = uw.convert("RGB").getpixel((40, 360))
            px_r = uw.convert("RGB").getpixel((1560, 360))
            px_c = uw.convert("RGB").getpixel((800, 360))
            assert px_l == (0, 0, 0) and px_r == (0, 0, 0), f"expected black Keep bars: {px_l}, {px_r}"
            assert max(px_c) > 25, f"expected live center scene in Keep capture: {px_c}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for fname, _ in expected_shots:
                shutil.copy2(cap_dir / fname, args.save_shots / fname)

        print(
            f"[PASS] Isolated 7-zone WindRestHaven .pck verified (zones={rep['world_zones']}, "
            f"batch={rep['batch_items_submitted']}->{rep['batch_draw_calls']} ({rep['batch_savings_ratio']:.3f}), "
            f"animals={rep['animal_produce_collected']}, artisan={rep['artisan_collected']}, "
            f"cooked={rep['dishes_cooked']}, fair={rep['fair_score']} {rep['fair_rank']}, "
            f"bgm_fest={bgm['festival']:.2f})"
        )

    if not args.skip_chains:
        for chain in ["verify_w2d_22.py", "verify_w2d_18.py"]:
            prev_gate = Path(__file__).resolve().parent / chain
            if prev_gate.is_file():
                print(f"[CHAIN] Running {chain} --skip-chains...")
                proc_prev = subprocess.run(
                    [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                if proc_prev.returncode != 0:
                    raise AssertionError(
                        f"chained {chain} failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                    )
                print(f"[PASS] chained {chain}")

    print("ALL W2D-23 / W2D-24 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
