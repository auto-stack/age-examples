#!/usr/bin/env python3
"""Automated W2D-1A verification gate for examples/2d and windrest-haven."""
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


def find_player(auto_ui_root: Path) -> Path:
    candidates = [
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-tilemap2d-player.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "debug" / "age-tilemap2d-player.exe",
    ]
    for cand in candidates:
        if cand.is_file():
            return cand
    raise FileNotFoundError(
        "age-tilemap2d-player.exe not found; build autographics-auto-driver first"
    )


def run_example(player: Path, name: str, scratch: Path) -> dict:
    proj = AGE_EXAMPLES / "examples" / "2d" / name
    out_dir = scratch / name
    report_path = out_dir / "report.json"
    cmd = [
        str(player),
        "--project",
        str(proj),
        "--out-dir",
        str(out_dir),
        "--report",
        str(report_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise AssertionError(
            f"{name} failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    caps = {c["label"]: c for c in report["captures"]}
    assert "before" in caps and "after" in caps, f"{name} missing before/after captures"
    assert caps["before"]["sha256"] != caps["after"]["sha256"], (
        f"{name} before/after PNG hashes should differ after mutation"
    )
    for label, cap in caps.items():
        png = Path(cap["path"])
        assert png.is_file() and png.stat().st_size > 1000, f"{name}:{label} invalid PNG"
        im = Image.open(png).convert("RGBA")
        extrema = im.getextrema()
        assert any(lo != hi for lo, hi in extrema[:3]), f"{name}:{label} rendered blank image"
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-windrest", action="store_true")
    args = parser.parse_args()

    player = find_player(args.auto_ui)
    print(f"Using player: {player}")

    with tempfile.TemporaryDirectory(prefix="w2d_1a_") as tmp:
        scratch = Path(tmp)

        # 1. tilemap_square_dynamic
        r1 = run_example(player, "tilemap_square_dynamic", scratch)
        assert r1["layout"] == "square"
        assert r1["queried_props"][0]["value"] is True, f"expected tillable=true, got {r1['queried_props']}"
        assert 1 <= r1["captures"][1]["rebuilt_chunks_delta"] <= 3, (
            f"expected 1..=3 dirty chunk rebuilds (canopy untouched), got {r1['captures'][1]}"
        )
        print("[PASS] tilemap_square_dynamic")

        # 2. tilemap_isometric
        r2 = run_example(player, "tilemap_isometric", scratch)
        assert r2["layout"] == "isometric_diamond"
        assert r2["picked_cells"][0]["cell"] == [2, 2], (
            f"expected iso picked cell [2, 2], got {r2['picked_cells']}"
        )
        print("[PASS] tilemap_isometric")

        # 3. autotile_terrain
        r3 = run_example(player, "autotile_terrain", scratch)
        rt = r3["resolved_tiles"]
        # Center of 3x3 Blob47 soil at (3,3) has all 8 neighbors (mask 255 -> index 46 -> tile 246)
        assert rt.get("ground:3,3") == 246, f"expected Blob47 center 246, got {rt.get('ground:3,3')}"
        # Top-left corner (2,2) has E, SE, S (1+2? no: E=4, SE=8, S=16 -> mask 28 -> index 10? verify != 246 & != 200)
        assert rt.get("ground:2,2") not in (None, 200, 246), f"unexpected corner tile {rt.get('ground:2,2')}"
        # L-fence: (7,2) has E=2 -> 102; (8,2) has E|W=10 -> 110; (9,2) has S|W=12 -> 112; (9,3) has N|S=5 -> 105; (9,4) has N=1 -> 101
        assert rt.get("ysort:7,2") == 102, f"fence (7,2): {rt.get('ysort:7,2')}"
        assert rt.get("ysort:8,2") == 110, f"fence (8,2): {rt.get('ysort:8,2')}"
        assert rt.get("ysort:9,2") == 112, f"fence (9,2): {rt.get('ysort:9,2')}"
        assert rt.get("ysort:9,3") == 105, f"fence (9,3): {rt.get('ysort:9,3')}"
        assert rt.get("ysort:9,4") == 101, f"fence (9,4): {rt.get('ysort:9,4')}"
        print("[PASS] autotile_terrain")

    if not args.skip_windrest:
        manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
        proc = subprocess.run(
            ["cargo", "test", "--manifest-path", str(manifest)],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(
                f"windrest-haven cargo test failed:\n{proc.stdout}\n{proc.stderr}"
            )
        print("[PASS] windrest-haven cargo test")

    print("ALL W2D-1A GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
