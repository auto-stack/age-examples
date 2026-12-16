#!/usr/bin/env python3
"""Automated P7-B Gate: Living Town (NPC Schedules, Portrait Dialogue, Gifting, General Store & Quests)."""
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

    print("[1/3] Checking deterministic P7-B Pure-Auto project & zones...")
    proc_sync = subprocess.run(
        [sys.executable, str(sync_py), "--project", str(WINDREST_ROOT), "--check"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_sync.returncode != 0:
        raise AssertionError(f"sync_auto_zones.py --check failed:\n{proc_sync.stdout}\n{proc_sync.stderr}")

    with tempfile.TemporaryDirectory(prefix="p7b_gate_") as tmp:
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
        assert len(at_scripts) >= 5, f"Expected >= 5 .at scripts, found: {at_scripts}"

        print("[3/3] Booting isolated age-2d-window.exe --pck...")
        isolated = tmp_path / "isolated_p7b"
        isolated.mkdir(parents=True, exist_ok=True)
        iso_pck = isolated / "WindRestHavenAuto.pck"
        shutil.copy2(pck_out, iso_pck)

        actions = [
            # Travel to QingXi Town and let villagers patrol along A* schedules
            {"op": "dispatch_ui_action", "action": "travel_qingxi_town"},
            {"op": "move", "dx": 1.0, "dy": 0.0, "steps": 24, "dt": 0.05},
            {"op": "step", "steps": 20, "dt": 0.05},
            {"op": "capture", "label": "p7b_01_town_npcs_walking"},
            # Talk with Elder Li (portrait dialogue UI)
            {"op": "dispatch_ui_action", "action": "talk_elder"},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7b_02_dialogue_portrait"},
            # Choose dialogue story option (flag + friendship) and give loved Tea Leaf gift
            {"op": "dispatch_ui_action", "action": "dlg_choose_0"},
            {"op": "dispatch_ui_action", "action": "gift_elder"},
            {"op": "step", "steps": 4, "dt": 0.016},
            {"op": "capture", "label": "p7b_03_gifting_hearts"},
            # Close dialogue, visit Shop Interior & trade
            {"op": "dispatch_ui_action", "action": "key_esc"},
            {"op": "dispatch_ui_action", "action": "travel_shop_interior"},
            {"op": "dispatch_ui_action", "action": "key_shop"},
            {"op": "dispatch_ui_action", "action": "buy_rice_seed"},
            {"op": "dispatch_ui_action", "action": "sell_pumpkin"},
            {"op": "step", "steps": 30, "dt": 0.05},
            {"op": "capture", "label": "p7b_04_general_store"},
            # Open Village Notice Board & claim quests
            {"op": "dispatch_ui_action", "action": "key_quests"},
            {"op": "dispatch_ui_action", "action": "quest_claim_harvest"},
            {"op": "dispatch_ui_action", "action": "quest_claim_elder"},
            {"op": "step", "steps": 30, "dt": 0.05},
            {"op": "capture", "label": "p7b_05_notice_board_quests"},
        ]
        script_file = isolated / "actions_p7b.json"
        script_file.write_text(json.dumps(actions, indent=2), encoding="utf-8")
        out_dir = isolated / "out"
        report_file = isolated / "report_p7b.json"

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
        elder_pos = rep.get("npc_positions", {}).get("elder_li", [11.5, 10.2])
        assert elder_pos[0] < 11.2, f"expected Elder Li patrolling west toward [8,11], got {elder_pos}"
        assert rep.get("dialogue_lines_shown", 0) >= 2, f"expected dialogue shown >= 2: {rep.get('dialogue_lines_shown')}"
        assert "elder_befriended" in rep.get("dialogue_flags", []), f"missing dialogue flag: {rep.get('dialogue_flags')}"
        assert rep.get("npc_hearts", {}).get("elder_li", 0) >= 1, f"expected Elder Li >= 1 heart: {rep.get('npc_hearts')}"
        assert rep.get("shop_transactions", 0) >= 2, f"expected >= 2 shop transactions: {rep.get('shop_transactions')}"
        assert rep.get("quests_completed", 0) >= 2, f"expected >= 2 quests done: {rep.get('quests_completed')}"
        assert rep.get("quests_claimed", 0) >= 2, f"expected >= 2 quests claimed: {rep.get('quests_claimed')}"
        assert rep.get("gold") == 720, f"expected gold == 720 (250 - 40 + 210 + 180 + 120): {rep.get('gold')}"

        expected_shots = [
            ("p7b_01_town_npcs_walking.png", (1280, 720)),
            ("p7b_02_dialogue_portrait.png", (1280, 720)),
            ("p7b_03_gifting_hearts.png", (1280, 720)),
            ("p7b_04_general_store.png", (1280, 720)),
            ("p7b_05_notice_board_quests.png", (1280, 720)),
        ]
        hashes = {_check_png(out_dir / f, d) for f, d in expected_shots}
        assert len(hashes) == len(expected_shots), "expected all 5 P7-B screenshots distinct"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for fname, _ in expected_shots:
                shutil.copy2(out_dir / fname, args.save_shots / fname)

        print(
            f"[PASS] P7-B Living Town (elder_pos={elder_pos}, dlg={rep['dialogue_lines_shown']}, "
            f"hearts={rep['npc_hearts']['elder_li']}, shop={rep['shop_transactions']}, "
            f"quests={rep['quests_claimed']}/3, gold={rep['gold']})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_p7a.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_p7a.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(f"chained verify_p7a.py failed:\n{proc_prev.stdout}\n{proc_prev.stderr}")
            print("[PASS] chained verify_p7a.py")

    print("ALL P7-B PURE-AUTO GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
