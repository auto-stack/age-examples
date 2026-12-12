#!/usr/bin/env python3
"""Automated W2D-3A verification gate (age-2d-studio TileSet + TileMap authoring -> save -> age-2d-window handoff, plus W2D-2B/2A/1B/1A regressions)."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parents[2] if AGE_EXAMPLES.parent.name == ".worktree" else AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = _BASE_ROOT / "auto-ui"


def find_bin(auto_ui_root: Path, name: str) -> Path:
    for profile in ("release", "debug"):
        p = auto_ui_root / "crates" / "autographics-auto-driver" / "target" / profile / name
        if p.is_file():
            return p
    raise FileNotFoundError(f"{name} not found under {auto_ui_root}")


def assert_non_blank(path: Path) -> None:
    im = Image.open(path).convert("RGBA")
    assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank image: {path}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-2b", action="store_true")
    args = parser.parse_args()

    studio_exe = find_bin(args.auto_ui, "age-2d-studio.exe")
    win2d_exe = find_bin(args.auto_ui, "age-2d-window.exe")
    print(f"Using studio2d: {studio_exe}")
    print(f"Using window2d: {win2d_exe}")

    src_assets = AGE_EXAMPLES / "examples" / "2d" / "studio_authoring_roundtrip" / "assets"
    scripts_dir = AGE_EXAMPLES / "examples" / "2d" / "studio_authoring_roundtrip"

    with tempfile.TemporaryDirectory(prefix="w2d_3a_") as tmp:
        # 1. Square roundtrip + handoff to age-2d-window
        sq_work = Path(tmp) / "sq_work"
        shutil.copytree(src_assets, sq_work / "assets")
        sq_out = Path(tmp) / "sq_out"
        sq_rep = sq_out / "report.json"
        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir", str(sq_work),
                "--script", str(scripts_dir / "square_script.json"),
                "--out-dir", str(sq_out),
                "--report", str(sq_rep),
            ],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-studio (square) failed:\n{proc.stdout}\n{proc.stderr}")
        rep_sq = json.loads(sq_rep.read_text(encoding="utf-8"))
        assert rep_sq["tile_count"] == 8
        assert rep_sq["autobump_skipped_locked"] == 1
        assert rep_sq["validation_issues"] == []
        assert len(rep_sq["viewport_captures"]) == 1
        assert len(rep_sq["ui_captures"]) == 1
        assert len(rep_sq["play_preview_captures"]) == 1
        assert_non_blank(Path(rep_sq["viewport_captures"][0]["path"]))
        assert_non_blank(Path(rep_sq["ui_captures"][0]))
        assert_non_blank(Path(rep_sq["play_preview_captures"][0]["path"]))

        # Handoff exported project directly to standalone age-2d-window.exe
        handoff_out = Path(tmp) / "handoff_out"
        handoff_rep = handoff_out / "report.json"
        proc = subprocess.run(
            [str(win2d_exe), "--project", str(sq_work), "--out-dir", str(handoff_out), "--report", str(handoff_rep)],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-window handoff failed:\n{proc.stdout}\n{proc.stderr}")
        rep_hand = json.loads(handoff_rep.read_text(encoding="utf-8"))
        assert_non_blank(Path(rep_hand["captures"][0]["path"]))
        print("[PASS] studio2d square authoring -> save -> age-2d-window handoff")

        # 2. Isometric roundtrip
        iso_work = Path(tmp) / "iso_work"
        shutil.copytree(src_assets, iso_work / "assets")
        iso_out = Path(tmp) / "iso_out"
        iso_rep = iso_out / "report.json"
        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir", str(iso_work),
                "--script", str(scripts_dir / "iso_script.json"),
                "--out-dir", str(iso_out),
                "--report", str(iso_rep),
            ],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-studio (iso) failed:\n{proc.stdout}\n{proc.stderr}")
        rep_iso = json.loads(iso_rep.read_text(encoding="utf-8"))
        assert rep_iso["layout"] == "isometric_diamond"
        assert_non_blank(Path(rep_iso["viewport_captures"][0]["path"]))
        assert_non_blank(Path(rep_iso["ui_captures"][0]))
        print("[PASS] studio2d isometric authoring & UI capture")

    if not args.skip_2b:
        v2b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_2b.py"
        proc = subprocess.run([sys.executable, str(v2b), "--auto-ui", str(args.auto_ui)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_2b regression failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] verify_w2d_2b + 2a + 1b + 1a + windrest regression")

    print("ALL W2D-3A GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
