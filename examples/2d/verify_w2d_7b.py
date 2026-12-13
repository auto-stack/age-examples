#!/usr/bin/env python3
"""Automated W2D-7B verification gate:
  1) WindRest Haven unit tests (45/45) + zero-warning --release build
  2) WindRest Haven headless captures:
     - farm_creek_reflection_petals.png (creek water reflection + bridge + seasonal GPU petals)
     - dusk_bloom_vignette.png (dusk lantern bloom + vignette + OutlineGlow shipping bin)
  3) Chains verify_w2d_7a.py --skip-6b and verify_w2d_6b.py --skip-chains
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

    print("[1/4] Running windrest-haven-runner 45 unit tests & --release build...")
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
    assert m and int(m.group(1)) >= 45 and int(m.group(2)) == 0, f"Expected >=45 passed, 0 failed:\n{proc_test.stdout}"

    proc_rel = subprocess.run(
        ["cargo", "build", "--jobs", "4", "--manifest-path", str(wr_manifest), "--release"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_rel.returncode != 0:
        raise AssertionError(f"windrest-haven --release build failed:\n{proc_rel.stdout}\n{proc_rel.stderr}")
    runner_warns = [
        ln for ln in proc_rel.stderr.splitlines()
        if "warning: `windrest-haven-runner`" in ln or ("warning:" in ln and "games\\windrest-haven\\runner" in ln)
    ]
    assert not runner_warns, f"unexpected warnings in windrest-haven-runner:\n{runner_warns}"
    print("[PASS] windrest-haven-runner 45/45 tests & zero-warning --release build")

    print("[2/4] Capturing WindRest Haven W2D-7B creek reflection/petals & dusk bloom/OutlineGlow...")
    target_dir = Path(env["CARGO_TARGET_DIR"]) if env.get("CARGO_TARGET_DIR") else (wr_root / "runner" / "target")
    runner_rel = target_dir / "release" / "windrest-haven-runner.exe"
    with tempfile.TemporaryDirectory(prefix="w2d_7b_") as tmp:
        shots_dir = args.save_shots if args.save_shots else Path(tmp) / "shots"
        shots_dir.mkdir(parents=True, exist_ok=True)
        script_path = Path(tmp) / "w2d_7b_shots.json"
        script_path.write_text(
            json.dumps([
                {
                    "name": "farm_creek_reflection_petals.png",
                    "zone": "farm",
                    "x": 24.4,
                    "foot_y": 13.5,
                    "facing": "east",
                    "dusk": False,
                    "steps": 6,
                    "dt": 0.05,
                },
                {
                    "name": "dusk_bloom_vignette.png",
                    "zone": "farm",
                    "x": 15.6,
                    "foot_y": 9.8,
                    "facing": "west",
                    "dusk": True,
                    "steps": 6,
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

        sha1 = assert_non_blank(shots_dir / "farm_creek_reflection_petals.png")
        sha2 = assert_non_blank(shots_dir / "dusk_bloom_vignette.png")
        assert sha1 != sha2, "expected distinct farm_creek_reflection_petals and dusk_bloom_vignette frames"
        print("[PASS] farm_creek_reflection_petals.png & dusk_bloom_vignette.png captured and distinct")

    if not args.skip_chains:
        print("[3/4] Running W2D-7A gate (--skip-6b)...")
        v7a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_7a.py"
        p7a = subprocess.run(
            [sys.executable, str(v7a), "--auto-ui", str(args.auto_ui), "--skip-6b"],
            capture_output=True,
            text=True,
            check=False,
        )
        if p7a.returncode != 0:
            raise AssertionError(f"verify_w2d_7a failed:\n{p7a.stdout}\n{p7a.stderr}")
        print("[PASS] W2D-7A gate verified")

        print("[4/4] Running W2D-6B gate (--skip-chains)...")
        v6b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_6b.py"
        p6b = subprocess.run(
            [sys.executable, str(v6b), "--auto-ui", str(args.auto_ui), "--skip-chains"],
            capture_output=True,
            text=True,
            check=False,
        )
        if p6b.returncode != 0:
            raise AssertionError(f"verify_w2d_6b failed:\n{p6b.stdout}\n{p6b.stderr}")
        print("[PASS] W2D-6B regression verified")

    print("W2D-7B GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
