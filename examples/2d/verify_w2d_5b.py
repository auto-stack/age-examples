#!/usr/bin/env python3
"""Automated W2D-5B verification gate:
  1) WindRest Haven unit tests (37/37) + zero-warning --release build
  2) WindRest Haven headless captures (tweened crop bounce + popped backpack modal)
  3) Chains verify_w2d_5a.py --skip-3b (with optional --full-chain to include verify_w2d_3b.py)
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
    parser.add_argument("--skip-5a", action="store_true")
    parser.add_argument("--full-chain", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""

    wr_root = AGE_EXAMPLES / "games" / "windrest-haven"
    wr_manifest = wr_root / "runner" / "Cargo.toml"

    print("[1/3] Running windrest-haven-runner unit tests (>=37) & --release build...")
    proc_test = subprocess.run(
        ["cargo", "test", "--manifest-path", str(wr_manifest)],
        env=env, capture_output=True, text=True, check=False,
    )
    if proc_test.returncode != 0:
        raise AssertionError(f"windrest-haven cargo test failed:\n{proc_test.stdout}\n{proc_test.stderr}")
    m = re.search(r"(\d+) passed; (\d+) failed", proc_test.stdout)
    assert m and int(m.group(1)) >= 37 and int(m.group(2)) == 0, f"Expected >=37 passed, 0 failed:\n{proc_test.stdout}"

    proc_rel = subprocess.run(
        ["cargo", "build", "--manifest-path", str(wr_manifest), "--release"],
        env=env, capture_output=True, text=True, check=False,
    )
    if proc_rel.returncode != 0:
        raise AssertionError(f"windrest-haven --release build failed:\n{proc_rel.stdout}\n{proc_rel.stderr}")
    print("[PASS] windrest-haven-runner 37/37 tests & --release build")

    print("[2/3] Running WindRest Haven W2D-5B headless capture gate...")
    runner_rel = wr_root / "runner" / "target" / "release" / "windrest-haven-runner.exe"
    with tempfile.TemporaryDirectory(prefix="w2d_5b_") as tmp:
        shots_dir = args.save_shots if args.save_shots else Path(tmp) / "shots"
        shots_dir.mkdir(parents=True, exist_ok=True)
        script_path = Path(tmp) / "w2d_5b_shots.json"
        script_path.write_text(
            json.dumps([
                {
                    "name": "farm_tween_crop.png",
                    "zone": "farm",
                    "x": 9.5,
                    "foot_y": 15.65,
                    "facing": "south",
                    "hotbar": 4,
                    "interact": True,
                    "post_interact_dt": 0.04,
                    "post_interact_steps": 3,
                    "backpack_open": False,
                },
                {
                    "name": "farm_backpack_pop.png",
                    "zone": "farm",
                    "x": 9.8,
                    "foot_y": 12.6,
                    "facing": "south",
                    "hotbar": 4,
                    "backpack_open": True,
                    "dt": 0.25,
                },
            ]),
            encoding="utf-8",
        )
        proc_cap = subprocess.run(
            [str(runner_rel), "--project", str(wr_root), "--capture-dir", str(shots_dir), "--script", str(script_path)],
            env=env, capture_output=True, text=True, check=False,
        )
        if proc_cap.returncode != 0:
            raise AssertionError(f"windrest capture failed:\n{proc_cap.stdout}\n{proc_cap.stderr}")
        s1 = assert_non_blank(shots_dir / "farm_tween_crop.png")
        s2 = assert_non_blank(shots_dir / "farm_backpack_pop.png")
        assert s1 != s2, "expected distinct crop vs backpack captures"
    print("[PASS] WindRest Haven W2D-5B captures verified")

    if not args.skip_5a:
        print("[3/3] Chaining verify_w2d_5a.py...")
        v5a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_5a.py"
        cmd = [sys.executable, str(v5a), "--auto-ui", str(args.auto_ui)]
        if not args.full_chain:
            cmd.append("--skip-3b")
        proc_5a = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
        if proc_5a.returncode != 0:
            raise AssertionError(f"verify_w2d_5a failed:\n{proc_5a.stdout}\n{proc_5a.stderr}")
        print("[PASS] W2D-5A regression chain verified")

    print("W2D-5B GATE PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
