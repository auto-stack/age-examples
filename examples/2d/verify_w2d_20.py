#!/usr/bin/env python3
"""Automated W2D-20 (Phase 5 P0 Wave 2) AutoLang Scripting 2.0 Gate:
  1) Packs `examples/2d/autolang_scripting2_ui_rpg` (zero project Rust code!)
     into `scripting2_rpg.pck` via `age-2d-studio.exe`.
  2) Boots ONLY `scripting2_rpg.pck` in an empty isolated directory via
     `age-2d-window.exe --pck`, exercising node-attached `(ctx str) str` hooks,
     `@export` boss_hp state transitions, bidirectional `UiTree2d` updates,
     `boss_defeated` signal cascade, tile mutation, SFX recording, and
     responsive `1280x720` -> `800x480` capture.
  3) Modifies `scripts/controller.at` in a temporary directory copy and runs
     `age-2d-window.exe --project` to prove instant zero-Rust `.at` iteration.
  4) Optionally chains `verify_w2d_19.py --skip-chains` unless `--skip-chains` is passed.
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


def _check_png(path: Path, expected_size: tuple[int, int], min_colors: int = 8) -> str:
    assert path.is_file(), f"missing PNG: {path}"
    with Image.open(path) as img:
        assert (
            img.size == expected_size
        ), f"expected {expected_size}, got {img.size} ({path})"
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
    demo_dir = AGE_EXAMPLES / "examples" / "2d" / "autolang_scripting2_ui_rpg"
    assert demo_dir.is_dir(), f"missing demo dir: {demo_dir}"

    with tempfile.TemporaryDirectory(prefix="w2d_20_") as tmp:
        tmp_path = Path(tmp)
        work_copy = tmp_path / "studio_work"
        shutil.copytree(demo_dir, work_copy)
        studio_out = tmp_path / "studio_out"
        studio_rep = tmp_path / "studio_report.json"

        print("[1/2] Packing zero-Rust Scripting 2.0 demo into scripting2_rpg.pck...")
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
        pck_src = studio_out / "scripting2_rpg.pck"
        assert pck_src.is_file(), f"missing {pck_src}"
        studio_rep_json = json.loads(studio_rep.read_text(encoding="utf-8"))
        assert studio_rep_json.get("pck_verified_entries", 0) >= 6, (
            f"unexpected pck entries: {studio_rep_json}"
        )

        iso_dir = tmp_path / "isolated_pck"
        iso_dir.mkdir(parents=True, exist_ok=True)
        iso_pck = iso_dir / "scripting2_rpg.pck"
        shutil.copy2(pck_src, iso_pck)

        win_out = iso_dir / "out"
        win_rep = iso_dir / "report.json"
        proc_win = subprocess.run(
            [
                str(window_exe),
                "--pck",
                str(iso_pck),
                "--out-dir",
                str(win_out),
                "--report",
                str(win_rep),
            ],
            cwd=str(iso_dir),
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
        exports = rep.get("node_script_exports", {}).get("BossCtrl", {})
        assert exports.get("boss_hp") == 0.0, f"expected boss_hp == 0.0: {exports}"
        assert rep.get("gold") == 50, f"expected gold == 50: {rep}"
        assert rep.get("node_script_banner") == "Guardian Defeated (+50g)", (
            f"unexpected banner: {rep.get('node_script_banner')}"
        )
        assert rep.get("node_script_commands_executed", 0) >= 15, (
            f"expected >= 15 node script commands: {rep}"
        )
        sfx = rep.get("node_script_sfx_played", [])
        assert {"sword_hit", "potion_sip", "victory_fanfare"}.issubset(set(sfx)), (
            f"missing sfx in {sfx}"
        )
        sigs = {s.get("signal") for s in rep.get("signals_dispatched", [])}
        assert "boss_defeated" in sigs, f"missing boss_defeated signal in {sigs}"

        p1 = win_out / "w2d20_start_1280.png"
        p2 = win_out / "w2d20_combat_ui_1280.png"
        p3 = win_out / "w2d20_victory_800x480.png"
        h1 = _check_png(p1, (1280, 720), min_colors=12)
        h2 = _check_png(p2, (1280, 720), min_colors=12)
        h3 = _check_png(p3, (800, 480), min_colors=12)
        assert len({h1, h2, h3}) == 3, "expected 3 distinct W2D-20 screenshots"

        if args.save_shots:
            args.save_shots.mkdir(parents=True, exist_ok=True)
            for src in (p1, p2, p3):
                shutil.copy2(src, args.save_shots / src.name)

        print(
            f"[PASS] Isolated zero-Rust .pck verified "
            f"(cmds={rep['node_script_commands_executed']}, gold={rep['gold']}, sfx={sfx})"
        )

        print("[2/2] Verifying instant zero-Rust `.at` iteration on project copy...")
        mod_dir = tmp_path / "mod_project"
        shutil.copytree(demo_dir, mod_dir)
        ctrl_path = mod_dir / "scripts" / "controller.at"
        ctrl_src = ctrl_path.read_text(encoding="utf-8")
        ctrl_src = ctrl_src.replace("add_gold|50", "add_gold|75").replace(
            "Guardian Defeated (+50g)", "Modded Victory (+75g)"
        )
        ctrl_path.write_text(ctrl_src, encoding="utf-8")

        mod_out = tmp_path / "mod_out"
        mod_rep = tmp_path / "mod_report.json"
        proc_mod = subprocess.run(
            [
                str(window_exe),
                "--project",
                str(mod_dir),
                "--script",
                str(mod_dir / "actions.json"),
                "--out-dir",
                str(mod_out),
                "--report",
                str(mod_rep),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_mod.returncode != 0:
            raise AssertionError(
                f"modded project run failed ({proc_mod.returncode}):\n{proc_mod.stdout}\n{proc_mod.stderr}"
            )
        rep2 = json.loads(mod_rep.read_text(encoding="utf-8"))
        assert rep2.get("gold") == 75, f"expected modded gold == 75: {rep2}"
        assert rep2.get("node_script_banner") == "Modded Victory (+75g)", (
            f"unexpected modded banner: {rep2.get('node_script_banner')}"
        )
        print(
            f"[PASS] Zero-Rust .at edit iteration verified "
            f"(gold={rep2['gold']}, banner={rep2['node_script_banner']!r})"
        )

    if not args.skip_chains:
        prev_gate = Path(__file__).resolve().parent / "verify_w2d_19.py"
        if prev_gate.is_file():
            print("[CHAIN] Running verify_w2d_19.py --skip-chains...")
            proc_prev = subprocess.run(
                [sys.executable, str(prev_gate), "--auto-ui", str(args.auto_ui), "--skip-chains"],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc_prev.returncode != 0:
                raise AssertionError(
                    f"chained verify_w2d_19 failed:\n{proc_prev.stdout}\n{proc_prev.stderr}"
                )
            print("[PASS] chained verify_w2d_19")

    print("ALL W2D-20 GATES PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
