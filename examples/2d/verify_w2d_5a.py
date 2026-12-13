#!/usr/bin/env python3
"""Automated W2D-5A verification gate (SceneTree2D, Prefab2D, SignalBus2D, Tween2D, AnimationPlayer2D)."""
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
    for profile in ("release", "debug"):
        p = auto_ui_root / "crates" / "autographics-auto-driver" / "target" / profile / "age-2d-window.exe"
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver --bin age-2d-window first")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-3b", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_5a_") as tmp:
        out_dir = args.save_shots if args.save_shots else Path(tmp) / "out"
        out_dir.mkdir(parents=True, exist_ok=True)
        rep_path = out_dir / "report.json"
        proj = AGE_EXAMPLES / "examples" / "2d" / "scene_tween_anim"

        proc = subprocess.run(
            [str(exe), "--project", str(proj), "--out-dir", str(out_dir), "--report", str(rep_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"scene_tween_anim failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["scene_nodes"] >= 10, f"expected instantiated prefab nodes, got {rep['scene_nodes']}"
        assert rep["active_tweens"] == 0, f"expected tweens finished, got {rep['active_tweens']}"

        signals = [s["signal"] for s in rep["signals_dispatched"]]
        for expected in ("ready", "timeout", "area_entered", "ceremony_peak", "tween_finished", "animation_finished"):
            assert expected in signals, f"missing signal '{expected}' in {signals}"

        caps = {c["label"]: c for c in rep["captures"]}
        shas = {caps[k]["sha256"] for k in ("t0_initial", "t1_mid", "t2_final")}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"
        for lbl in ("t0_initial", "t1_mid", "t2_final"):
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] scene_tween_anim (nodes={rep['scene_nodes']}, signals={len(signals)}, "
            f"clip={rep['anim_player_clip']})"
        )

    if not args.skip_3b:
        v3b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_3b.py"
        proc = subprocess.run(
            [sys.executable, str(v3b), "--auto-ui", str(args.auto_ui)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_3b chain failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] W2D-3B regression chain verified")

    print("W2D-5A GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
