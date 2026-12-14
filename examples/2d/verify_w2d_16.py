#!/usr/bin/env python3
"""Automated W2D-16 (Phase 4A) Grand Gate:
  1) Packs autolang_scripted_rpg_2d (including scripts/*.at) into scripted_rpg.pck via age-2d-studio.exe
  2) Boots ONLY scripted_rpg.pck in an empty isolated dir via age-2d-window.exe --pck (zero game Rust code!)
  3) Verifies pure-AutoLang hooks executed (sensor unlock, NPC patrol, chest tile mutation, signals, HUD call)
     and captures 3 distinct non-blank PNGs
  4) Optionally chains verify_w2d_15.py --skip-chains unless --skip-chains is passed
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
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def _find_bin(auto_ui: Path, name: str) -> Path:
    candidates = [
        auto_ui / "crates" / "autographics-auto-driver" / "target" / "release" / name,
        auto_ui / "target" / "release" / name,
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(f"missing release binary {name} in {candidates}")


def _check_png(path: Path, min_colors: int = 8) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        rgb = img.convert("RGB")
        colors = rgb.getcolors(maxcolors=262144)
        n_colors = len(colors) if colors is not None else 262144
        assert n_colors >= min_colors, f"PNG {path} looks blank ({n_colors} colors < {min_colors})"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    studio_exe = _find_bin(args.auto_ui, "age-2d-studio.exe")
    window_exe = _find_bin(args.auto_ui, "age-2d-window.exe")
    demo_dir = AGE_EXAMPLES / "examples" / "2d" / "autolang_scripted_rpg_2d"
    assert demo_dir.is_dir(), f"missing demo dir: {demo_dir}"

    with tempfile.TemporaryDirectory(prefix="w2d_16_") as tmp:
        tmp_path = Path(tmp)
        work_copy = tmp_path / "studio_work"
        shutil.copytree(demo_dir, work_copy)
        studio_out = tmp_path / "studio_out"
        studio_rep = tmp_path / "studio_report.json"

        print("[1/2] Packing pure-AutoLang 2D project into scripted_rpg.pck...")
        proc_studio = subprocess.run(
            [
                str(studio_exe),
                "--work-dir",
                str(work_copy),
                "--script",
                str(work_copy / "studio_script.json"),
                "--out-dir",
                str(studio_out),
                "--report",
                str(studio_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_studio.returncode != 0:
            raise AssertionError(
                f"age-2d-studio failed ({proc_studio.returncode}):\n{proc_studio.stdout}\n{proc_studio.stderr}"
            )
        pck_src = studio_out / "scripted_rpg.pck"
        assert pck_src.is_file(), f"missing {pck_src}"
        studio_json = json.loads(studio_rep.read_text(encoding="utf-8"))
        assert studio_json.get("pck_verified_entries", 0) >= 8, f"unexpected pck entries: {studio_json}"
        print(f"[PASS] Packed scripted_rpg.pck ({studio_json['pck_verified_entries']} entries)")

        print("[2/2] Booting pure-.at scripted_rpg.pck via age-2d-window.exe --pck in isolated empty dir...")
        isolated_dir = tmp_path / "isolated_pck_only"
        isolated_dir.mkdir(parents=True, exist_ok=True)
        isolated_pck = isolated_dir / "scripted_rpg.pck"
        shutil.copy2(pck_src, isolated_pck)

        win_out = isolated_dir / "out"
        win_rep = isolated_dir / "window_report.json"
        proc_win = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(isolated_pck),
                "--out-dir",
                str(win_out),
                "--report",
                str(win_rep),
            ],
            cwd=str(isolated_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_win.returncode != 0:
            raise AssertionError(
                f"age-2d-window --pck failed ({proc_win.returncode}):\n{proc_win.stdout}\n{proc_win.stderr}"
            )

        rep = json.loads(win_rep.read_text(encoding="utf-8"))
        assert rep.get("vfs_source_kind") == "pck", f"expected pck VFS: {rep}"
        assert rep.get("script_loaded") is True, f"expected script_loaded==True: {rep}"
        assert rep.get("script_module_count") == 2, f"expected 2 .at modules: {rep}"
        assert rep.get("script_entry_count", 0) >= 7, f"expected >= 7 entries: {rep}"
        assert rep.get("script_ticks", 0) >= 35, f"expected >= 35 ticks: {rep}"
        assert rep.get("script_commands_executed", 0) >= 2, f"expected >= 2 script commands: {rep}"
        st = rep.get("script_state", {})
        assert st.get("state0", 0.0) >= 1.0, f"expected state0 >= 1: {st}"
        assert st.get("score", 0.0) >= 10.0, f"expected score >= 10: {st}"
        calls = rep.get("script_call_results", {})
        assert calls.get("on_hud_score") == 110.0, f"expected on_hud_score==110.0: {calls}"
        sigs = {s.get("signal") for s in rep.get("signals_dispatched", [])}
        assert {"script_unlocked", "script_scored"}.issubset(sigs), f"missing signals: {sigs}"

        p1 = win_out / "frame_script_start.png"
        p2 = win_out / "frame_script_sensor_patrol.png"
        p3 = win_out / "frame_script_chest_interact.png"
        hashes = [_check_png(p, min_colors=8) for p in (p1, p2, p3)]
        assert len(set(hashes)) == 3, f"expected 3 distinct PNGs, got hashes={hashes}"
        print(
            f"[PASS] Pure-.at .pck execution (modules={rep['script_module_count']}, "
            f"entries={rep['script_entry_count']}, ticks={rep['script_ticks']}, "
            f"cmds={rep['script_commands_executed']}, score={st['score']})"
        )

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src in (p1, p2, p3):
                shutil.copy2(src, args.save_shots / src.name)

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_15.py"
        if prev_gate.is_file():
            env = os.environ.copy()
            env.setdefault(
                "CARGO_TARGET_DIR",
                str(AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "target"),
            )
            print("[CHAIN] Running verify_w2d_15.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                env=env,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_15 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_15")

    print("ALL W2D-16 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
