#!/usr/bin/env python3
"""Automated W2D-8B verification gate:
  1) WindRest Haven unit tests (>= 49/49) + zero-warning --release build
  2) Chains verify_w2d_8a.py --skip-7b and verify_w2d_7b.py --skip-chains
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

AGE_EXAMPLES = Path(__file__).resolve().parents[2]
_BASE_ROOT = AGE_EXAMPLES.parent
DEFAULT_AUTO_UI = (
    _BASE_ROOT / "auto-ui"
    if (_BASE_ROOT / "auto-ui").is_dir()
    else AGE_EXAMPLES.parents[2] / "auto-ui"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    args = parser.parse_args()

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""

    wr_manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
    print("[1/3] Running windrest-haven-runner >= 49 unit tests & --release build...")
    proc_test = subprocess.run(
        ["cargo", "test", "--jobs", "4", "--manifest-path", str(wr_manifest)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_test.returncode != 0:
        raise AssertionError(f"windrest-haven cargo test failed:\n{proc_test.stdout}\n{proc_test.stderr}")
    m = re.search(r"(\d+) passed; (\d+) failed", proc_test.stdout)
    assert m and int(m.group(1)) >= 49 and int(m.group(2)) == 0, (
        f"Expected >= 49 passed, 0 failed:\n{proc_test.stdout}"
    )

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
    print(f"[PASS] windrest-haven-runner {m.group(1)}/{m.group(1)} tests & zero-warning --release build")

    if not args.skip_chains:
        print("[2/3] Chaining W2D-8A gate (--skip-7b)...")
        v8a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_8a.py"
        p8a = subprocess.run([sys.executable, str(v8a), "--auto-ui", str(args.auto_ui), "--skip-7b"], env=env, check=False)
        if p8a.returncode != 0:
            return p8a.returncode

        print("[3/3] Chaining W2D-7B gate (--skip-chains)...")
        v7b = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_7b.py"
        p7b = subprocess.run([sys.executable, str(v7b), "--auto-ui", str(args.auto_ui), "--skip-chains"], env=env, check=False)
        if p7b.returncode != 0:
            return p7b.returncode

    print("W2D-8B GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
