#!/usr/bin/env python3
"""Automated W2D-6A verification gate:
  1) Runs age-2d-window on examples/2d/lighting_shadows_normal_2d
  2) Verifies shadow_occluder_count >= 3, lit_normal_sprites_drawn >= 2,
     3 distinct non-blank captures, and real pixel luminance shadow contrast
  3) Optionally chains verify_w2d_5b.py unless --skip-5b is passed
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
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def find_win2d(auto_ui_root: Path) -> Path:
    for p in (
        auto_ui_root / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "target" / "debug" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-2d-window.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver --bin age-2d-window --release")


def sample_luma(im: Image.Image, wx: float, wy: float, cam_w: float = 12.0, cam_h: float = 7.0) -> float:
    px = max(0, min(im.width - 1, int(round(wx / cam_w * im.width))))
    py = max(0, min(im.height - 1, int(round(wy / cam_h * im.height))))
    r, g, b, _ = im.getpixel((px, py))
    return 0.299 * r + 0.587 * g + 0.114 * b


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-5b", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "lighting_shadows_normal_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_6a_") as tmp:
        out_dir = args.save_shots if args.save_shots else Path(tmp) / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        rep_path = out_dir / "report.json"

        proc = subprocess.run(
            [str(exe), "--project", str(proj), "--out-dir", str(out_dir), "--report", str(rep_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"lighting_shadows_normal_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["shadow_occluder_count"] >= 3, f"expected >= 3 occluders, got {rep['shadow_occluder_count']}"
        assert rep["lit_normal_sprites_drawn"] >= 2, f"expected >= 2 lit normal sprites, got {rep['lit_normal_sprites_drawn']}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = ("hard_shadow_left", "soft_shadow_right", "golden_hour_curve")
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        ims = {}
        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"
            ims[lbl] = im

        # Verify directional shadow contrast on hard_shadow_left (light at [2.2, 3.5], pillar at [4.2, 2.2]):
        # Open floor near light (3.2, 3.5) vs floor shadowed behind crystal_mid (7.1, 3.5)
        lit_luma = sample_luma(ims["hard_shadow_left"], 3.2, 3.5)
        shadow_luma = sample_luma(ims["hard_shadow_left"], 7.1, 3.5)
        assert lit_luma > shadow_luma + 35.0, (
            f"expected clear hard shadow contrast (lit={lit_luma:.1f}, shadow={shadow_luma:.1f})"
        )

        # Verify soft_shadow_right flips illumination: floor right of pillar_east (9.3, 3.5) near light (9.8, 3.5)
        # is much brighter than in hard_shadow_left (where it was behind crystal_mid + pillar_east).
        right_floor_when_left = sample_luma(ims["hard_shadow_left"], 9.3, 3.5)
        right_floor_when_right = sample_luma(ims["soft_shadow_right"], 9.3, 3.5)
        assert right_floor_when_right > right_floor_when_left + 25.0, (
            f"expected flipping light right to brighten east floor ({right_floor_when_right:.1f} vs {right_floor_when_left:.1f})"
        )

        print(
            f"[PASS] lighting_shadows_normal_2d (occluders={rep['shadow_occluder_count']}, "
            f"lit_sprites={rep['lit_normal_sprites_drawn']}, "
            f"lit_vs_shadow={lit_luma:.1f}/{shadow_luma:.1f})"
        )

    if not args.skip_5b:
        v5b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_5b.py"
        proc = subprocess.run(
            [sys.executable, str(v5b), "--auto-ui", str(args.auto_ui)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_5b chain failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] W2D-5B regression chain verified")

    print("W2D-6A GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
