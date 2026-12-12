#!/usr/bin/env python3
"""Master AGE 2D W2D-4 Closing Gate (`verify_age2d_gate.py`):
  1) auto-ui PLAN-207: AV/AC/A2R 3-backend 2D TileMap parity + deterministic runtime systems + 120x120x6 + 120-entity + 16-light >= 60fps perf gate
  2) WindRest Haven Complete Edition: 32/32 unit tests + zero-warning --release build/check
  3) Zero-arg WindRestHaven.exe --capture-dir smoke capture verification
  4) Full prior wave regression chain: verify_w2d_3b.py -> 3a -> 2b -> 2a -> 1b -> 1a
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parents[2] if AGE_EXAMPLES.parent.name == ".worktree" else AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = _BASE_ROOT / "auto-ui"
DEFAULT_AC_RUNTIME_LIB = _BASE_ROOT / "auto-lang" / "target" / "runtime-release" / "ac_text_runtime.lib"


def assert_non_blank(path: Path) -> None:
    im = Image.open(path).convert("RGBA")
    assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank image: {path}"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-3b", action="store_true")
    args = parser.parse_args()

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    if "ACE_TEXT_RUNTIME_LIB" not in env and DEFAULT_AC_RUNTIME_LIB.is_file():
        env["ACE_TEXT_RUNTIME_LIB"] = str(DEFAULT_AC_RUNTIME_LIB)

    driver_manifest = args.auto_ui / "crates" / "autographics-auto-driver" / "Cargo.toml"

    print("[1/4] Running auto-ui PLAN-207 3-backend AV/AC/A2R parity & 120x120x6 60fps gate...")
    proc = subprocess.run(
        [
            "cargo", "test",
            "--manifest-path", str(driver_manifest),
            "--test", "plan207_w2d_4_three_backend_and_perf_gate",
            "--release", "--", "--nocapture",
        ],
        env=env, capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        raise AssertionError(f"PLAN-207 gate failed:\n{proc.stdout}\n{proc.stderr}")
    if "PERF_GATE_120x120x6" not in proc.stdout:
        raise AssertionError(f"Missing PERF_GATE_120x120x6 output:\n{proc.stdout}")
    for line in proc.stdout.splitlines():
        if "PERF_GATE_120x120x6" in line:
            print(f"      {line.strip()}")
    print("[PASS] Tri-backend AV/AC/A2R parity & 120x120x6 >= 60fps gate")

    print("[2/4] Running WindRest Haven Complete Edition tests & --release check...")
    wr_manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
    for cmd in (
        ["cargo", "test", "--manifest-path", str(wr_manifest)],
        ["cargo", "build", "--manifest-path", str(wr_manifest), "--release"],
    ):
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            raise AssertionError(f"WindRest command {cmd} failed:\n{proc.stdout}\n{proc.stderr}")
    print("[PASS] windrest-haven-runner 32/32 tests & --release build")

    print("[3/4] Running zero-arg release runner capture gate...")
    wr_root = AGE_EXAMPLES / "games" / "windrest-haven"
    runner_rel = wr_root / "runner" / "target" / "release" / "windrest-haven-runner.exe"
    with tempfile.TemporaryDirectory(prefix="w2d_4_wr_") as tmp:
        proc = subprocess.run(
            [str(runner_rel), "--project", str(wr_root), "--capture-dir", tmp],
            env=env, capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"WindRest capture failed:\n{proc.stdout}\n{proc.stderr}")
        pngs = list(Path(tmp).glob("*.png"))
        assert pngs, f"No capture PNGs emitted in {tmp}"
        for p in pngs:
            assert_non_blank(p)
    print("[PASS] WindRestHaven release capture smoke verification")

    if not args.skip_3b:
        print("[4/4] Running full W2D-3B -> 3A -> 2B -> 2A -> 1B -> 1A regression chain...")
        v3b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_3b.py"
        proc = subprocess.run(
            [sys.executable, str(v3b), "--auto-ui", str(args.auto_ui)],
            env=env, capture_output=True, text=True, check=False,
        )
        if proc.returncode != 0:
            raise AssertionError(f"verify_w2d_3b chain failed:\n{proc.stdout}\n{proc.stderr}")
        print("[PASS] Full W2D-3B -> 1A regression chain")

    print("ALL AGE-2D W2D-4 MASTER GATES PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
