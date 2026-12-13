#!/usr/bin/env python3
"""Automated W2D-11A verification gate:
  1) Runs age-2d-window on examples/2d/character_area_richtext_2d
  2) Verifies CharacterBody2d floor/wall contact, Area2D space/bus override & overlap event,
     and real GPU CJK+Latin DynamicTextRenderer output + [url] click hit testing
  3) Optionally chains verify_w2d_10.py unless --skip-chains is passed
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
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "character_area_richtext_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_11a_") as tmp:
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
            raise AssertionError(f"character_area_richtext_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["char_on_floor"], f"expected char_on_floor=True, got {rep}"
        assert rep["area_enter_events"] >= 1, f"expected area_enter_events >= 1, got {rep['area_enter_events']}"
        assert rep["char_active_area_bus"] == "CaveReverb", f"expected CaveReverb, got {rep['char_active_area_bus']}"
        assert rep["active_locale"] == "zh_CN", f"expected zh_CN, got {rep['active_locale']}"
        assert "风栖桃源" in rep["rich_text_rendered"], f"missing zh_CN text: {rep['rich_text_rendered']}"
        assert rep["rich_text_glyphs_drawn"] >= 40, f"expected >= 40 GPU glyph quads, got {rep['rich_text_glyphs_drawn']}"
        assert rep["rich_text_line_count"] >= 2, f"expected >= 2 wrapped lines, got {rep['rich_text_line_count']}"
        assert rep["clicked_url"] == "quest:elder", f"expected clicked_url='quest:elder', got {rep['clicked_url']}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = ("frame_slope_wall", "frame_water_area_override", "frame_richtext_cjk_url")
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] character_area_richtext_2d (floor={rep['char_on_floor']}, "
            f"bus={rep['char_active_area_bus']}, enters={rep['area_enter_events']}, "
            f"glyphs={rep['rich_text_glyphs_drawn']}, lines={rep['rich_text_line_count']}, "
            f"url={rep['clicked_url']})"
        )

    if not args.skip_chains:
        v10 = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_10.py"
        if v10.is_file():
            proc10 = subprocess.run([sys.executable, str(v10), "--auto-ui", str(args.auto_ui)], check=False)
            if proc10.returncode != 0:
                return proc10.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
