#!/usr/bin/env python3
"""Automated W2D-18 (Phase 4C) Commercial Polish & Single-PCK Release Gate:
  1) Builds WindRestHaven.pck into a clean temporary directory via build_pck.py
  2) Copies ONLY WindRestHaven.exe + WindRestHaven.pck into an empty isolated dir (zero loose assets!)
  3) Boots WindRestHaven.exe --pck WindRestHaven.pck, exercises Title Screen -> Save Slots ->
     Autumn Creek Fishing Mini-Game (catching golden_koi) -> Elder Gifting (hearts +1) ->
     Quest Log Claim (+150g), capturing 5 distinct 1280x720 PNGs
  4) Optionally chains verify_w2d_17.py --skip-chains unless --skip-chains is passed
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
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


def _check_hd_png(path: Path, min_colors: int = 12) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert img.size == (1280, 720), f"expected 1280x720, got {img.size} ({path})"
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

    with tempfile.TemporaryDirectory(prefix="w2d_18_") as tmp:
        tmp_path = Path(tmp)
        pck_out = tmp_path / "pck_build" / "WindRestHaven.pck"
        man_out = tmp_path / "pck_build" / "WindRestHaven.manifest.json"

        print("[1/2] Packing WindRestHaven.pck via age-2d-studio...")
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

        print("[2/2] Booting WindRestHaven.exe --pck WindRestHaven.pck in empty isolated dir...")
        isolated = tmp_path / "isolated_release"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_exe = isolated / "WindRestHaven.exe"
        iso_pck = isolated / "WindRestHaven.pck"
        shutil.copy2(exe_src, iso_exe)
        shutil.copy2(pck_out, iso_pck)

        shots_json = isolated / "w2d18_shots.json"
        shots_json.write_text(
            json.dumps(
                [
                    {
                        "name": "frame_title_screen.png",
                        "x": 18.0,
                        "foot_y": 12.2,
                        "facing": "south",
                        "screen": "title",
                        "menu_move": [0, 0],
                    },
                    {
                        "name": "frame_save_slots.png",
                        "x": 18.0,
                        "foot_y": 12.2,
                        "facing": "south",
                        "save_slot": 1,
                        "screen": "save_slots",
                    },
                    {
                        "name": "frame_fishing_minigame.png",
                        "x": 24.2,
                        "foot_y": 10.6,
                        "facing": "east",
                        "season": "autumn",
                        "screen": "in_game",
                        "start_fishing": True,
                        "fish_steps": 28,
                        "fish_auto_reel": True,
                    },
                    {
                        "name": "frame_npc_gift_hearts.png",
                        "x": 18.2,
                        "foot_y": 12.1,
                        "facing": "north",
                        "fish_steps": 75,
                        "fish_auto_reel": True,
                        "screen": "in_game",
                        "gift_item": "golden_koi",
                    },
                    {
                        "name": "frame_shop_craft_quests.png",
                        "x": 18.2,
                        "foot_y": 12.1,
                        "facing": "south",
                        "screen": "quest_log",
                        "menu_move": [0, 1],
                        "menu_confirm": True,
                    },
                ],
                indent=2,
            ),
            encoding="utf-8",
        )

        out_dir = isolated / "shots"
        rep_path = isolated / "release_report.json"
        proc_game = subprocess.run(
            [
                str(iso_exe),
                "--pck",
                str(iso_pck),
                "--capture-dir",
                str(out_dir),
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
        if proc_game.returncode != 0:
            raise AssertionError(
                f"WindRestHaven --pck failed ({proc_game.returncode}):\n{proc_game.stdout}\n{proc_game.stderr}"
            )

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep}"
        assert rep.get("vfs_entry_count", 0) >= 25, f"expected >= 25 pck entries: {rep}"
        assert rep.get("shots_written") == 5, f"expected 5 shots: {rep}"
        assert rep.get("fish_caught", 0) >= 1, f"expected >= 1 fish caught: {rep}"
        assert rep.get("elder_hearts", 0) >= 1, f"expected >= 1 elder heart: {rep}"
        assert rep.get("quests_completed", 0) >= 2, f"expected >= 2 completed quests: {rep}"
        assert rep.get("save_slots_populated", 0) >= 1, f"expected >= 1 save slot: {rep}"

        shot_names = [
            "frame_title_screen.png",
            "frame_save_slots.png",
            "frame_fishing_minigame.png",
            "frame_npc_gift_hearts.png",
            "frame_shop_craft_quests.png",
        ]
        hashes = [_check_hd_png(out_dir / n) for n in shot_names]
        assert len(set(hashes)) == 5, f"expected 5 unique HD screenshots: {hashes}"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for n in shot_names:
                shutil.copy2(out_dir / n, args.save_shots / n)

        print(
            f"[PASS] Isolated WindRestHaven.pck Verified "
            f"(entries={rep['vfs_entry_count']}, fish={rep['fish_caught']}, "
            f"elder_hearts={rep['elder_hearts']}, quests={rep['quests_completed']}, "
            f"gold={rep['gold']})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_17.py"
        if prev_gate.is_file():
            env = os.environ.copy()
            print("[CHAIN] Running verify_w2d_17.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_17 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_17")

    print("ALL W2D-18 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
