#!/usr/bin/env python3
"""Closed-loop playability verifier for Voxel Sunlit Sandbox 3-island builder (Milestone F4)."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "voxel_sunlit_sandbox"


def run_case(window_bin: Path, out_dir: Path, name: str, extra_args: list[str]) -> dict:
    png_path = out_dir / f"{name}.png"
    cmd = [
        str(window_bin),
        str(GAME_DIR),
        "--size",
        "1280x720",
        "--smoke-out",
        str(png_path),
        *extra_args,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"{name} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith("{")]
    if not lines:
        raise RuntimeError(f"{name} emitted no JSON report:\n{proc.stdout}\n{proc.stderr}")
    report = json.loads(lines[-1])
    if not png_path.is_file() or png_path.stat().st_size < 10_000:
        raise RuntimeError(f"{name} PNG missing or too small: {png_path}")
    return report


def check_victory(
    report: dict,
    label: str,
    min_mined: int,
    min_placed: int,
    min_lanterns: int,
    expect_night: bool = False,
    min_fps: float = 60.0,
) -> None:
    if report.get("hud_kind") != "voxel":
        raise AssertionError(f"{label}: expected hud_kind=='voxel', got {report.get('hud_kind')}")
    if not report.get("voxel_victory"):
        raise AssertionError(
            f"{label}: autopilot did not complete sanctuary quest (mined={report.get('voxel_mined')}, "
            f"placed={report.get('voxel_placed')}, lanterns={report.get('voxel_lanterns')}, night={report.get('voxel_night_mode')})"
        )
    if int(report.get("voxel_mined", 0)) < min_mined:
        raise AssertionError(f"{label}: voxel_mined={report.get('voxel_mined')} < {min_mined}")
    if int(report.get("voxel_placed", 0)) < min_placed:
        raise AssertionError(f"{label}: voxel_placed={report.get('voxel_placed')} < {min_placed}")
    if int(report.get("voxel_lanterns", 0)) < min_lanterns:
        raise AssertionError(f"{label}: voxel_lanterns={report.get('voxel_lanterns')} < {min_lanterns}")
    if expect_night and not report.get("voxel_night_mode"):
        raise AssertionError(f"{label}: expected voxel_night_mode==True on Lantern Citadel")
    if int(report.get("voxel_quads", 0)) <= 0:
        raise AssertionError(f"{label}: expected voxel_quads > 0")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--window-bin",
        type=Path,
        default=GAME_DIR / "voxel-sunlit-sandbox.exe",
        help="Path to age-3d-window executable",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("artifacts/f4_verify"),
        help="Directory for screenshots",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    # Mid-build live DDA edit screenshot at 1.5s on Stage 1
    build = run_case(
        args.window_bin,
        args.out,
        "build_stage1",
        ["--stage", "1", "--backend", "av", "--smoke-frames", "90", "--smoke-voxel-autopilot"],
    )
    print(
        f"build_stage1: island={build.get('voxel_stage')} mined={build.get('voxel_mined')} "
        f"placed={build.get('voxel_placed')} quads={build.get('voxel_quads')} avg_ms={build.get('avg_frame_ms'):.2f}"
    )

    for label, name, stage_num, backend, m_min, p_min, l_min, night in (
        ("Stage 1 AV", "victory_stage1_av", "1", "av", 6, 8, 2, False),
        ("Stage 1 AC", "victory_stage1_ac", "1", "ac", 6, 8, 2, False),
        ("Stage 2 AV", "victory_stage2_av", "2", "av", 8, 10, 3, False),
        ("Stage 3 AV", "victory_stage3_av", "3", "av", 10, 12, 4, True),
    ):
        report = run_case(
            args.window_bin,
            args.out,
            name,
            ["--stage", stage_num, "--backend", backend, "--smoke-frames", "5400", "--smoke-voxel-autopilot"],
        )
        check_victory(report, label, m_min, p_min, l_min, expect_night=night)
        print(
            f"{label} PASS: island='{report['voxel_stage']}' mined={report['voxel_mined']} "
            f"placed={report['voxel_placed']} lanterns={report['voxel_lanterns']} "
            f"quads={report['voxel_quads']} night={report['voxel_night_mode']} "
            f"time={report['voxel_time']:.1f}s ({report['avg_frame_ms']:.2f}ms)"
        )

    print("PASS F4 Voxel Sunlit Sandbox 3-island playable verification (all islands COMPLETE, >= 60 FPS)")


if __name__ == "__main__":
    main()
