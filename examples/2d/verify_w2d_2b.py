#!/usr/bin/env python3
"""Automated W2D-2B verification gate (AStar NPC schedule, Dialogue, Warp, Inventory/Craft/Machine/SaveV2, WindRest Haven, W2D-2A/1B/1A regression)."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parents[2] if AGE_EXAMPLES.parent.name == ".worktree" else AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = _BASE_ROOT / "auto-ui"


def find_win2d(auto_ui_root: Path) -> Path:
    for profile in ("release", "debug"):
        p = auto_ui_root / "crates" / "autographics-auto-driver" / "target" / profile / "age-2d-window.exe"
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver first")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-windrest", action="store_true")
    parser.add_argument("--skip-2a", action="store_true")
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_2b_") as tmp:
        # 1. astar_npc_schedule
        a_out = Path(tmp) / "astar_npc_schedule"
        a_rep = a_out / "report.json"
        a_proj = AGE_EXAMPLES / "examples" / "2d" / "astar_npc_schedule"
        proc = subprocess.run(
            [str(exe), "--project", str(a_proj), "--out-dir", str(a_out), "--report", str(a_rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"astar_npc_schedule failed:\n{proc.stdout}\n{proc.stderr}")
        rep_a = json.loads(a_rep.read_text(encoding="utf-8"))
        assert rep_a["current_map"] == "teahouse", f"expected warped map teahouse, got {rep_a['current_map']}"
        assert "greeted_elder" in rep_a["dialogue_flags"], f"missing dialogue flag: {rep_a['dialogue_flags']}"
        assert rep_a["inventory_counts"].get("peach_seed", 0) == 5, f"expected 5 peach_seed, got {rep_a['inventory_counts']}"
        assert rep_a["npc_positions"]["elder"][0] > 7.5, f"expected elder walked around wall east: {rep_a['npc_positions']}"
        caps_a = {c["label"]: c for c in rep_a["captures"]}
        assert len({caps_a["before"]["sha256"], caps_a["npc_arrived"]["sha256"], caps_a["after_warp"]["sha256"]}) == 3
        for lbl in ("before", "npc_arrived", "after_warp"):
            im = Image.open(caps_a[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"
        print(f"[PASS] astar_npc_schedule (elder_pos={rep_a['npc_positions']['elder']}, map={rep_a['current_map']})")

        # 2. inventory_crafting_ui
        i_out = Path(tmp) / "inventory_crafting_ui"
        i_rep = i_out / "report.json"
        i_proj = AGE_EXAMPLES / "examples" / "2d" / "inventory_crafting_ui"
        proc = subprocess.run(
            [str(exe), "--project", str(i_proj), "--out-dir", str(i_out), "--report", str(i_rep)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"inventory_crafting_ui failed:\n{proc.stdout}\n{proc.stderr}")
        rep_i = json.loads(i_rep.read_text(encoding="utf-8"))
        assert rep_i["gold"] == 260, f"expected gold=260 after overnight shipping settlement, got {rep_i['gold']}"
        assert rep_i["save_verified"] is True, f"save v2 verification failed: {rep_i['save_verified']}"
        assert "Y1 Spring D02 06:00" in rep_i["clock_text"], f"expected D02 clock, got {rep_i['clock_text']}"
        assert rep_i["inventory_counts"].get("milled_rice", 0) == 2, f"expected collected machine output milled_rice=2, got {rep_i['inventory_counts']}"
        assert (i_out / "slot1.json").is_file(), "Save v2 file missing"
        print(f"[PASS] inventory_crafting_ui (gold={rep_i['gold']}, clock={rep_i['clock_text']}, save_verified={rep_i['save_verified']})")

    if not args.skip_windrest:
        manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
        proc = subprocess.run(["cargo", "test", "--manifest-path", str(manifest)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"windrest-haven cargo test failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] windrest-haven cargo test")

    if not args.skip_2a:
        v2a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_2a.py"
        proc = subprocess.run([sys.executable, str(v2a), "--auto-ui", str(args.auto_ui), "--skip-windrest"], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_2a regression failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] verify_w2d_2a + 1b + 1a regression")

    print("ALL W2D-2B GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
