#!/usr/bin/env python3
"""Automated W2D-6B verification gate:
  1) WindRest Haven unit tests (41/41) + zero-warning --release build
  2) WindRest Haven headless captures:
     - dusk_farm_shadows.png (DayNightCurve2D dusk + building/tree PCF5 shadows)
     - spirit_cave_shadows_normal.png (cave crystal/follow-lantern shadows + Sobel normal/specular ore veins)
  3) Chains verify_w2d_6a.py --skip-5b and verify_w2d_5b.py --skip-5a
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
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


def assert_non_blank(path: Path) -> str:
    im = Image.open(path).convert("RGBA")
    assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank image: {path}"
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""

    wr_root = AGE_EXAMPLES / "games" / "windrest-haven"
    wr_manifest = wr_root / "runner" / "Cargo.toml"

    print("[1/4] Running windrest-haven-runner 41 unit tests & --release build...")
    proc_test = subprocess.run(
        ["cargo", "test", "--manifest-path", str(wr_manifest)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_test.returncode != 0:
        raise AssertionError(f"windrest-haven cargo test failed:\n{proc_test.stdout}\n{proc_test.stderr}")
    m = re.search(r"(\d+) passed; (\d+) failed", proc_test.stdout)
    assert m and int(m.group(1)) >= 41 and int(m.group(2)) == 0, f"Expected >=41 passed, 0 failed:\n{proc_test.stdout}"

    proc_rel = subprocess.run(
        ["cargo", "build", "--manifest-path", str(wr_manifest), "--release"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_rel.returncode != 0:
        raise AssertionError(f"windrest-haven --release build failed:\n{proc_rel.stdout}\n{proc_rel.stderr}")
    # Ensure windrest-haven-runner itself has zero compiler warnings
    runner_warns = [
        ln for ln in proc_rel.stderr.splitlines()
        if "warning: `windrest-haven-runner`" in ln or ("warning:" in ln and "games\\windrest-haven\\runner" in ln)
    ]
    assert not runner_warns, f"unexpected warnings in windrest-haven-runner:\n{runner_warns}"
    print("[PASS] windrest-haven-runner 41/41 tests & zero-warning --release build")

    print("[2/4] Capturing WindRest Haven W2D-6B dusk shadows & spirit cave normal/specular ore...")
    target_dir = Path(env["CARGO_TARGET_DIR"]) if env.get("CARGO_TARGET_DIR") else (wr_root / "runner" / "target")
    runner_rel = target_dir / "release" / "windrest-haven-runner.exe"
    with tempfile.TemporaryDirectory(prefix="w2d_6b_") as tmp:
        shots_dir = args.save_shots if args.save_shots else Path(tmp) / "shots"
        shots_dir.mkdir(parents=True, exist_ok=True)
        script_path = Path(tmp) / "w2d_6b_shots.json"
        script_path.write_text(
            json.dumps([
                {
                    "name": "dusk_farm_shadows.png",
                    "zone": "farm",
                    "x": 9.8,
                    "foot_y": 11.2,
                    "facing": "south",
                    "dusk": True,
                    "dt": 0.05,
                },
                {
                    "name": "spirit_cave_shadows_normal.png",
                    "zone": "spirit_cave",
                    "x": 5.5,
                    "foot_y": 8.2,
                    "facing": "east",
                    "dusk": False,
                    "dt": 0.05,
                },
            ]),
            encoding="utf-8",
        )
        proc_cap = subprocess.run(
            [str(runner_rel), "--capture-dir", str(shots_dir), "--script", str(script_path)],
            cwd=str(wr_root),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_cap.returncode != 0:
            raise AssertionError(f"WindRest Haven capture failed:\n{proc_cap.stdout}\n{proc_cap.stderr}")

        sha1 = assert_non_blank(shots_dir / "dusk_farm_shadows.png")
        sha2 = assert_non_blank(shots_dir / "spirit_cave_shadows_normal.png")
        assert sha1 != sha2, "expected distinct dusk_farm_shadows and spirit_cave_shadows_normal frames"
        print("[PASS] dusk_farm_shadows.png & spirit_cave_shadows_normal.png captured and distinct")

    if not args.skip_chains:
        print("[3/4] Running W2D-6A gate (--skip-5b)...")
        v6a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_6a.py"
        p6a = subprocess.run(
            [sys.executable, str(v6a), "--auto-ui", str(args.auto_ui), "--skip-5b"],
            capture_output=True,
            text=True,
            check=False,
        )
        if p6a.returncode != 0:
            raise AssertionError(f"verify_w2d_6a failed:\n{p6a.stdout}\n{p6a.stderr}")
        print("[PASS] W2D-6A gate verified")

        print("[4/4] Running W2D-5B gate (--skip-5a)...")
        v5b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_5b.py"
        p5b = subprocess.run(
            [sys.executable, str(v5b), "--auto-ui", str(args.auto_ui), "--skip-5a"],
            capture_output=True,
            text=True,
            check=False,
        )
        if p5b.returncode != 0:
            raise AssertionError(f"verify_w2d_5b failed:\n{p5b.stdout}\n{p5b.stderr}")
        print("[PASS] W2D-5B regression verified")

    print("W2D-6B GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
