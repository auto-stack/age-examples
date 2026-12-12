#!/usr/bin/env python3
"""Automated W2D-3B verification gate:
  1) age-2d-studio AI prompt-to-animation generation + ChromaKey + foot alignment + AutoBump + notifies/sockets + onion-skin + StudioUi capture
  2) WindRest Haven studio-generated village_duckling.sprite.json & all windrest-haven-runner unit + --release checks
  3) Full regression chain: verify_w2d_3a.py -> 2b -> 2a -> 1b -> 1a
"""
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
    parser.add_argument("--skip-3a", action="store_true")
    args = parser.parse_args()

    studio_exe = find_bin(args.auto_ui, "age-2d-studio.exe")
    script_path = AGE_EXAMPLES / "examples" / "2d" / "sprite_anim_prompt_roundtrip" / "prompt_anim_script.json"
    print(f"Using studio2d: {studio_exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_3b_") as tmp:
        work = Path(tmp) / "work"
        work.mkdir(parents=True, exist_ok=True)
        out = Path(tmp) / "out"
        rep_path = out / "report.json"

        proc = subprocess.run(
            [
                str(studio_exe),
                "--work-dir", str(work),
                "--script", str(script_path),
                "--out-dir", str(out),
                "--report", str(rep_path),
            ],
            capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-studio (prompt-anim) failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["sprite_frames"] == 16, rep
        assert rep["sprite_clips"] == 5, rep
        assert rep["sprite_max_foot_jitter_px"] <= 1.0, rep
        assert rep["sprite_notifies"] >= 9, rep
        assert rep["sprite_sockets"] >= 3, rep
        assert rep["validation_issues"] == [], rep
        assert len(rep["onion_skin_captures"]) == 1, rep
        assert len(rep["ui_captures"]) == 1, rep
        assert_non_blank(Path(rep["onion_skin_captures"][0]))
        assert_non_blank(Path(rep["ui_captures"][0]))

        sprite_json = work / "village_duckling.sprite.json"
        sprite_png = work / "village_duckling.png"
        assert sprite_json.is_file() and sprite_png.is_file()
        sheet = json.loads(sprite_json.read_text(encoding="utf-8"))
        assert sheet["schema"] == "age.sprite/1"
        assert all(f.get("bump") is not None for f in sheet["frames"])
        im = Image.open(sprite_png).convert("RGBA")
        assert im.size == (128, 128)
        assert im.getextrema()[3][0] == 0, "expected chroma key transparent corners"
        print("[PASS] studio2d AI prompt-to-anim + chroma/foot align + AutoBump + onion-skin + StudioUi")

    if not args.skip_3a:
        v3a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_3a.py"
        proc = subprocess.run([sys.executable, str(v3a), "--auto-ui", str(args.auto_ui)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_3a regression failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] verify_w2d_3a + 2b + 2a + 1b + 1a + windrest regression")

    print("ALL W2D-3B GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
