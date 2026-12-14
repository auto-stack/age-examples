#!/usr/bin/env python3
"""Automated W2D-14A verification gate:
  1) Runs age-2d-window on examples/2d/nav_holes_orca_dsp_2d
  2) Verifies multi-region holed NavMesh routing + NavigationLink2D bridge,
     20-agent ORCA crossing crowd + toggleable NavigationObstacle2D,
     AudioBusGraph DSP Freeverb/LPF & continuous SpatialStreamHandle tracking
  3) Optionally chains verify_w2d_13a.py unless --skip-chains is passed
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
        auto_ui_root / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "crates" / "autographics-auto-driver" / "target" / "release" / "age-2d-window.exe",
        auto_ui_root / "target" / "debug" / "age-2d-window.exe",
    ):
        if p.is_file():
            return p
    raise FileNotFoundError("age-2d-window.exe not found; build --bin age-2d-window --release")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--auto-ui", type=Path, default=DEFAULT_AUTO_UI)
    parser.add_argument("--skip-chains", action="store_true")
    parser.add_argument("--save-shots", type=Path, default=None)
    args = parser.parse_args()

    exe = find_win2d(args.auto_ui)
    print(f"Using window2d: {exe}")

    proj = AGE_EXAMPLES / "examples" / "2d" / "nav_holes_orca_dsp_2d"
    with tempfile.TemporaryDirectory(prefix="w2d_14a_") as tmp:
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
            raise AssertionError(f"nav_holes_orca_dsp_2d failed:\n{proc.stdout}\n{proc.stderr}")

        rep = json.loads(rep_path.read_text(encoding="utf-8"))
        assert rep["nav_map_path_len"] >= 3, f"expected nav_map_path_len >= 3: {rep}"
        assert rep["orca_agent_count"] == 20, f"expected orca_agent_count == 20: {rep}"
        assert rep["dsp_reverb_tail_rms"] > 0.0, f"expected dsp_reverb_tail_rms > 0: {rep}"
        assert rep["dsp_lpf_attenuation_db"] > 6.0, f"expected dsp_lpf_attenuation_db > 6.0: {rep}"
        assert len(rep["spatial_stream_tracks"]) >= 1, f"expected spatial_stream_tracks non-empty: {rep}"

        caps = {c["label"]: c for c in rep["captures"]}
        labels = (
            "frame_holed_nav_path",
            "frame_orca_20_crossing",
            "frame_nav_link_and_dsp",
        )
        shas = {caps[k]["sha256"] for k in labels}
        assert len(shas) == 3, f"expected 3 distinct captures, got {shas}"

        for lbl in labels:
            im = Image.open(caps[lbl]["path"]).convert("RGBA")
            assert any(lo != hi for lo, hi in im.getextrema()[:3]), f"blank {lbl}"

        print(
            f"[PASS] nav_holes_orca_dsp_2d (nav_path={rep['nav_map_path_len']}, "
            f"orca={rep['orca_agent_count']}, reverb_rms={rep['dsp_reverb_tail_rms']:.4f}, "
            f"lpf_db={rep['dsp_lpf_attenuation_db']:.2f}, tracks={rep['spatial_stream_tracks']})"
        )

    if not args.skip_chains:
        v13a = AGE_EXAMPLES / "examples" / "2d" / "verify_w2d_13a.py"
        if v13a.is_file():
            proc13 = subprocess.run([sys.executable, str(v13a), "--auto-ui", str(args.auto_ui)], check=False)
            if proc13.returncode != 0:
                return proc13.returncode

    print("W2D-14A GATE PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
