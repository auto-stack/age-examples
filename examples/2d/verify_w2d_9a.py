#!/usr/bin/env python3
"""Automated W2D-9A verification gate:
  1) Runs age-2d-window on examples/2d/skeleton_navmesh_richtext_2d
  2) Verifies ik_end_effector_err < 1e-2, nav_path_len >= 2, rvo_min_clearance >= -0.02,
     active_locale == "zh_CN", bilingual rich_text_rendered, and 3 distinct non-blank captures
  3) Optionally chains verify_w2d_8b.py unless --skip-8b is passed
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
    parser.add_argument("--skip-8b", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "skeleton_navmesh_richtext_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_9a_") as tmp:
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
            raise AssertionError(f"skeleton_navmesh_richtext_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["ik_end_effector_err"] < 1e-2, f"ik err too high: {rep['ik_end_effector_err']}"
        assert rep["nav_path_len"] >= 2, f"expected nav_path_len >= 2, got {rep['nav_path_len']}"
        assert rep["rvo_min_clearance"] >= -0.02, f"rvo overlap: {rep['rvo_min_clearance']}"
        assert rep["active_locale"] == "zh_CN", f"expected zh_CN, got {rep['active_locale']}"
        assert "风栖桃源" in rep["rich_text_rendered"], f"missing zh_CN text: {rep['rich_text_rendered']}"
        assert rep["rich_text_visible"] >= 10

        caps = {c["label"]: c for c in rep["captures"]}
        labels = ("frame_ik_pose", "frame_nav_crowd", "frame_richtext_i18n")
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] skeleton_navmesh_richtext_2d (ik_err={rep['ik_end_effector_err']:.5f}, "
            f"nav_pts={rep['nav_path_len']}, rvo_clr={rep['rvo_min_clearance']:.3f}, "
            f"locale={rep['active_locale']}, visible={rep['rich_text_visible']})"
        )

    if not args.skip_8b:
        v8b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_8b.py"
        if v8b.is_file():
            proc8b = subprocess.run([sys.executable, str(v8b), "--auto-ui", str(args.auto_ui)], check=False)
            if proc8b.returncode != 0:
                return proc8b.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
