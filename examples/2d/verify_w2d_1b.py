#!/usr/bin/env python3
"""Automated W2D-1B verification gate (AutoBump, 2.5D jump, rapier2d, windrest-haven, W2D-1A regression)."""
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


def find_win2d(auto_ui_root: Path) -> Path:
    for profile in ("release", "debug"):
        p = auto_ui_root / "crates" / "autographics-auto-driver" / "target" / profile / "age-2d-window.exe"
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build autographics-auto-driver first")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-windrest", action="store_true")
    parser.add_argument("--skip-1a", action="store_true")
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    with tempfile.TemporaryDirectory(prefix="w2d_1b_") as tmp:
        out_dir = Path(tmp) / "autobump_jump_physics"
        report_path = out_dir / "report.json"
        proj = AGE_EXAMPLES / "examples" / "2d" / "autobump_jump_physics"
        proc = subprocess.run(
            [str(exe), "--project", str(proj), "--out-dir", str(out_dir), "--report", str(report_path)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"age-2d-window failed:\n{proc.stdout}\n{proc.stderr}")
        rep = json.loads(report_path.read_text(encoding="utf-8"))

        assert rep["raw_solid_tiles"] == 10, f"expected 10 raw solid tiles, got {rep['raw_solid_tiles']}"
        assert rep["merged_collider_count"] == 2, f"expected 2 merged colliders, got {rep['merged_collider_count']}"
        oak_fp = rep["autobump_footprints"]["oak_tree"]
        assert oak_fp[0] <= 0.30 and oak_fp[1] <= 0.35, f"expected tight trunk footprint, got {oak_fp}"
        assert rep["peak_player_z"] >= 0.6, f"expected jump peak >= 0.6, got {rep['peak_player_z']}"
        assert rep["player_pos"][0] > 6.0, f"expected player crossed fence, got {rep['player_pos']}"
        assert "pasture_sensor" in rep["triggered_sensors"], f"missing sensor trigger: {rep['triggered_sensors']}"
        assert rep["raycast_hits"][0] and rep["raycast_hits"][0]["tag"] == "tile_solid", f"raycast: {rep['raycast_hits']}"

        caps = {c["label"]: c for c in rep["captures"]}
        assert len({caps["before"]["sha256"], caps["mid_jump"]["sha256"], caps["after_clear"]["sha256"]}) == 3
        for lbl in ("before", "mid_jump", "after_clear"):
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl} PNG"
        print("[PASS] autobump_jump_physics")

    if not args.skip_windrest:
        manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
        proc = subprocess.run(["cargo", "test", "--manifest-path", str(manifest)], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"windrest-haven cargo test failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] windrest-haven cargo test")

    if not args.skip_1a:
        v1a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_1a.py"
        proc = subprocess.run([sys.executable, str(v1a), "--auto-ui", str(args.auto_ui), "--skip-windrest"], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_1a regression failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] verify_w2d_1a regression")

    print("ALL W2D-1B GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
