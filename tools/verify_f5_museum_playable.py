#!/usr/bin/env python3
"""Closed-loop playability verifier for Splat Museum Hybrid 3-gallery 3DGS tour (Milestone F5)."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "splat_museum_hybrid"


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
    expect_night: bool = False,
    min_fps: float = 60.0,
) -> None:
    if report.get("hud_kind") != "museum":
        raise AssertionError(f"{label}: expected hud_kind=='museum', got {report.get('hud_kind')}")
    if not report.get("museum_victory"):
        raise AssertionError(
            f"{label}: autopilot did not complete tour (inspected={report.get('museum_inspected')}/{report.get('museum_total_exhibits')}, "
            f"tuned={report.get('museum_tuned')}, night={report.get('museum_night_mode')})"
        )
    if int(report.get("museum_inspected", 0)) != 3:
        raise AssertionError(f"{label}: expected 3 exhibits inspected, got {report.get('museum_inspected')}")
    if not report.get("museum_tuned"):
        raise AssertionError(f"{label}: expected museum_tuned==True")
    if int(report.get("museum_splat_count", 0)) != 32768:
        raise AssertionError(f"{label}: expected splat_count==32768, got {report.get('museum_splat_count')}")
    if expect_night and not report.get("museum_night_mode"):
        raise AssertionError(f"{label}: expected museum_night_mode==True on Celestial Ring Vault")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--window-bin",
        type=Path,
        default=GAME_DIR / "splat-museum-hybrid.exe",
        help="Path to age-3d-window executable",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("artifacts/f5_verify"),
        help="Directory for screenshots",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    # Mid-tour interactive 3DGS screenshot at ~0.55s on Gallery 1
    tour = run_case(
        args.window_bin,
        args.out,
        "tour_stage1",
        ["--stage", "1", "--backend", "av", "--smoke-frames", "32", "--smoke-museum-autopilot"],
    )
    print(
        f"tour_stage1: gallery={tour.get('museum_stage')} inspected={tour.get('museum_inspected')}/3 "
        f"splats={tour.get('museum_splat_count')} scale={tour.get('museum_splat_scale'):.2f} avg_ms={tour.get('avg_frame_ms'):.2f}"
    )

    for label, name, stage_num, backend, night in (
        ("Stage 1 AV", "victory_stage1_av", "1", "av", False),
        ("Stage 1 AC", "victory_stage1_ac", "1", "ac", False),
        ("Stage 2 AV", "victory_stage2_av", "2", "av", False),
        ("Stage 3 AV", "victory_stage3_av", "3", "av", True),
    ):
        report = run_case(
            args.window_bin,
            args.out,
            name,
            ["--stage", stage_num, "--backend", backend, "--smoke-frames", "5400", "--smoke-museum-autopilot"],
        )
        check_victory(report, label, expect_night=night)
        print(
            f"{label} PASS: gallery='{report['museum_stage']}' inspected={report['museum_inspected']}/3 "
            f"splats={report['museum_splat_count']} scale={report['museum_splat_scale']:.2f} "
            f"night={report['museum_night_mode']} score={report['museum_score']} "
            f"time={report['museum_time']:.1f}s ({report['avg_frame_ms']:.2f}ms)"
        )

    print("PASS F5 Splat Museum Hybrid 3-gallery playable verification (all galleries COMPLETE, >= 60 FPS)")


if __name__ == "__main__":
    main()
