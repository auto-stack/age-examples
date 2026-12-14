#!/usr/bin/env python3
"""Automated W2D-14B Grand Gate:
  1) WindRest Haven unit tests (>= 69/69) + zero-warning --release build
  2) Captures live GPU town plaza (holed NavMesh + ORCA villagers),
     farm creek (WaterDamp LPF + continuous SpatialStreamHandle),
     and spirit cave (CaveReverb DSP) PNGs from windrest-haven-runner.exe
  3) Optionally chains verify_w2d_14a.py unless --skip-chains is passed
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


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    env = os.environ.copy()
    env["CARGO_INCREMENTAL"] = "0"
    env["RUSTC_WRAPPER"] = ""
    env["CARGO_BUILD_JOBS"] = "2"
    env.setdefault(
        "CARGO_TARGET_DIR",
        str(AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "target"),
    )

    wr_manifest = AGE_EXAMPLES / "games" / "windrest-haven" / "runner" / "Cargo.toml"
    print("[1/3] Running windrest-haven-runner >= 69 unit tests & --release build...")
    proc_test = subprocess.run(
        ["cargo", "test", "--jobs", "2", "--manifest-path", str(wr_manifest), "--", "--test-threads=1"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc_test.returncode != 0:
        raise AssertionError(f"windrest-haven cargo test failed:\n{proc_test.stdout}\n{proc_test.stderr}")
    m = re.search(r"(\d+) passed; (\d+) failed", proc_test.stdout)
    assert m and int(m.group(1)) >= 69 and int(m.group(2)) == 0, (
        f"Expected >= 69 passed, 0 failed:\n{proc_test.stdout}"
    )

    proc_rel = subprocess.run(
        ["cargo", "build", "--jobs", "2", "--manifest-path", str(wr_manifest), "--release"],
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

    target_dir = Path(env["CARGO_TARGET_DIR"])
    wr_exe = target_dir / "release" / "windrest-haven-runner.exe"
    if not wr_exe.is_file():
        wr_exe = wr_manifest.parent / "target" / "release" / "windrest-haven-runner.exe"
    assert wr_exe.is_file(), f"missing {wr_exe}"

    print("[2/3] Capturing WindRest Haven holed plaza ORCA, creek DSP stream & cave reverb PNGs...")
    with tempfile.TemporaryDirectory(prefix="w2d_14b_") as tmp:
        out_dir = args.save_shots if args.save_shots else Path(tmp) / "shots"
        out_dir.mkdir(parents=True, exist_ok=True)
        script_path = out_dir / "capture_script.json"
        shots = [
            {
                "name": "windrest_town_holed_plaza.png",
                "zone": "qingxi_town",
                "x": 9.5,
                "foot_y": 8.0,
                "facing": "south",
                "steps": 24,
                "dt": 0.04,
                "locale": "zh_CN",
            },
            {
                "name": "windrest_creek_dsp_stream.png",
                "zone": "farm",
                "x": 22.8,
                "foot_y": 13.0,
                "facing": "east",
                "steps": 18,
                "dt": 0.05,
                "locale": "zh_CN",
            },
            {
                "name": "windrest_cave_reverb_dsp.png",
                "zone": "spirit_cave",
                "x": 10.5,
                "foot_y": 8.2,
                "facing": "north",
                "steps": 14,
                "dt": 0.05,
                "locale": "zh_CN",
            },
        ]
        script_path.write_text(json.dumps(shots, indent=2), encoding="utf-8")
        proc_cap = subprocess.run(
            [
                str(wr_exe),
                "--project",
                str(AGE_EXAMPLES / "games" / "windrest-haven"),
                "--capture-dir",
                str(out_dir),
                "--script",
                str(script_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc_cap.returncode != 0:
            raise AssertionError(f"windrest-haven capture failed:\n{proc_cap.stdout}\n{proc_cap.stderr}")

        shas = set()
        for shot in shots:
            p = out_dir / shot["name"]
            assert p.is_file(), f"missing {p}"
            shas.add(hashlib.sha256(p.read_bytes()).hexdigest())
            im = Image.open(p).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {p}"
        assert len(shas) == len(shots), f"expected distinct PNGs, got {shas}"
        print(f"[PASS] WindRest Haven GPU captures ({len(shots)} unique PNGs verified)")

    if not args.skip_chains:
        print("[3/3] Chaining W2D-14A -> W2D-13A -> W2D-12A -> W2D-11A verification...")
        v14a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_14a.py"
        p14a = subprocess.run([sys.executable, str(v14a), "--auto-ui", str(args.auto_ui)], env=env, check=False)
        if p14a.returncode != 0:
            return p14a.returncode

    print("W2D-14B GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
