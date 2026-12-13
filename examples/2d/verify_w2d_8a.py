#!/usr/bin/env python3
"""Automated W2D-8A verification gate:
  1) Runs age-2d-window on examples/2d/platformer_physics_audio_2d
  2) Verifies platformer_on_floor, platformer_carried_by == "ferry",
     opposite spatial pan signs for left_bell vs right_waterfall,
     and 3 distinct non-blank captures (frame_slope_climb, frame_oneway_jump, frame_moving_platform)
  3) Optionally chains verify_w2d_7b.py unless --skip-7b is passed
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
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-2d-window.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver --bin age-2d-window --release")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-7b", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "platformer_physics_audio_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_8a_") as tmp:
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
            raise AssertionError(f"platformer_physics_audio_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["platformer_on_floor"] is True, f"expected platformer_on_floor=True, got {rep}"
        assert rep["platformer_carried_by"] == "ferry", (
            f"expected platformer_carried_by=='ferry', got {rep.get('platformer_carried_by')}"
        )

        samples = {name: (gain, pan) for name, gain, pan in rep["spatial_audio_samples"]}
        assert "left_bell" in samples and "right_waterfall" in samples, f"missing spatial samples: {samples}"
        assert samples["left_bell"][1] < -0.2, f"expected left_bell negative pan, got {samples['left_bell']}"
        assert samples["right_waterfall"][1] > 0.05, f"expected right_waterfall positive pan, got {samples['right_waterfall']}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = ("frame_slope_climb", "frame_oneway_jump", "frame_moving_platform")
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] platformer_physics_audio_2d (floor={rep['platformer_on_floor']}, "
            f"carried_by={rep['platformer_carried_by']}, "
            f"left_pan={samples['left_bell'][1]:.3f}, right_pan={samples['right_waterfall'][1]:.3f})"
        )

    if not args.skip_7b:
        v7b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_7b.py"
        if v7b.is_file():
            proc7b = subprocess.run([sys.executable, str(v7b), "--auto-ui", str(args.auto_ui)], check=False)
            if proc7b.returncode != 0:
                return proc7b.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
