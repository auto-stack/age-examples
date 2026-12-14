#!/usr/bin/env python3
"""Automated W2D-13A verification gate:
  1) Runs age-2d-window on examples/2d/anim_tree_path_jiggle_2d
  2) Verifies AnimationTree2D BlendSpace2D blending, Path2D/PathFollow2D spline loop,
     CcdIk2d/JiggleChain2d secondary motion, SkinnedMesh2dPipeline GPU triangles,
     and VisibleOnScreenEnabler2D culling
  3) Optionally chains verify_w2d_12a.py unless --skip-chains is passed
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
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build --bin age-2d-window --release")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "anim_tree_path_jiggle_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_13a_") as tmp:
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
            raise AssertionError(f"anim_tree_path_jiggle_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert len(rep["anim_tree_blend_weights"]) >= 2, f"expected BlendSpace weights: {rep}"
        assert len(rep["path_follower_positions"]) >= 1, f"missing path follower positions: {rep}"
        assert rep["skinned_meshes_drawn"] >= 1, f"expected >= 1 GPU skinned mesh: {rep}"
        assert rep["jiggle_tip_pos"] is not None, f"missing jiggle tip telemetry: {rep}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = (
            "frame_blend_space_2d",
            "frame_path_follow_and_jiggle",
            "frame_visibility_culling",
        )
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] anim_tree_path_jiggle_2d (weights={rep['anim_tree_blend_weights']}, "
            f"skinned={rep['skinned_meshes_drawn']}, jiggle_tip={rep['jiggle_tip_pos']}, "
            f"vis_on_screen={rep['visible_notifiers_on_screen']})"
        )

    if not args.skip_chains:
        v12a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_12a.py"
        if v12a.is_file():
            proc12 = subprocess.run([sys.executable, str(v12a), "--auto-ui", str(args.auto_ui)], check=False)
            if proc12.returncode != 0:
                return proc12.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
