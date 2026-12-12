#!/usr/bin/env python3
"""Closed-loop playability verifier for Signal Bastion 3-stage FPS (Milestone F2)."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "arena_fps_bot"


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
    expected_waves: int,
    *,
    min_fps: float = 60.0,
    min_pitch_deg: float = 2.0,
) -> None:
    if report.get("hud_kind") != "fps":
        raise AssertionError(f"{label}: expected hud_kind=='fps', got {report.get('hud_kind')}")
    if not report.get("fps_victory"):
        raise AssertionError(
            f"{label}: autopilot did not achieve victory (waves={report.get('fps_waves_cleared')}/{report.get('fps_total_waves')}, "
            f"kills={report.get('fps_kills')}, hp={report.get('fps_hp')}, defeated={report.get('fps_defeated')})"
        )
    if report.get("fps_defeated"):
        raise AssertionError(f"{label}: fps_defeated was True")
    if report.get("fps_waves_cleared") != expected_waves or report.get("fps_total_waves") != expected_waves:
        raise AssertionError(
            f"{label}: expected {expected_waves}/{expected_waves} waves cleared, got "
            f"{report.get('fps_waves_cleared')}/{report.get('fps_total_waves')}"
        )
    if int(report.get("fps_kills", 0)) < expected_waves * 3:
        raise AssertionError(f"{label}: expected >= {expected_waves * 3} kills, got {report.get('fps_kills')}")
    if float(report.get("fps_hp", 0.0)) <= 0.0:
        raise AssertionError(f"{label}: expected fps_hp > 0, got {report.get('fps_hp')}")
    yaw_span = float(report.get("fps_yaw_span_deg", 0.0))
    pitch_span = float(report.get("fps_pitch_span_deg", 0.0))
    if yaw_span < 12.0:
        raise AssertionError(f"{label}: expected yaw_span >= 12.0 deg, got {yaw_span:.2f}")
    if pitch_span < min_pitch_deg:
        raise AssertionError(f"{label}: expected pitch_span >= {min_pitch_deg:.1f} deg, got {pitch_span:.2f}")
    if int(report.get("fps_scoped_frames", 0)) < 1:
        raise AssertionError(f"{label}: expected AWP scope usage (fps_scoped_frames >= 1)")
    if int(report.get("fps_crouch_frames", 0)) < 1:
        raise AssertionError(f"{label}: expected CS crouch usage (fps_crouch_frames >= 1)")
    if int(report.get("fps_weapons_used", 0)) < 2:
        raise AssertionError(f"{label}: expected multi-weapon usage (fps_weapons_used >= 2)")
    if int(report.get("fps_grenades_thrown", 0)) < 1:
        raise AssertionError(f"{label}: expected HE grenade usage (fps_grenades_thrown >= 1)")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--window-bin",
        type=Path,
        default=GAME_DIR / "arena-fps-bot.exe",
        help="Path to age-3d-window executable",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("artifacts/f2_verify"),
        help="Directory for screenshots",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    # Active combat screenshot at ~3s on Stage 1
    combat = run_case(
        args.window_bin,
        args.out,
        "combat_stage1",
        ["--stage", "1", "--backend", "av", "--smoke-frames", "180", "--smoke-fps-autopilot"],
    )
    print(
        f"combat_stage1: kills={combat.get('fps_kills')} hp={combat.get('fps_hp'):.0f} "
        f"shield={combat.get('fps_shield'):.0f} yaw={combat.get('fps_yaw_span_deg', 0.0):.1f}deg "
        f"pitch={combat.get('fps_pitch_span_deg', 0.0):.1f}deg avg_ms={combat.get('avg_frame_ms'):.2f}"
    )

    # Full 3-stage closed-loop victory checks (Stage 1 AV+AC, Stage 2 AV, Stage 3 AV)
    s1_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage1_av",
        ["--stage", "1", "--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s1_av, "Stage 1 AV", 3, min_pitch_deg=1.5)
    print(
        f"Stage 1 AV PASS: waves={s1_av['fps_waves_cleared']}/{s1_av['fps_total_waves']} kills={s1_av['fps_kills']} "
        f"headshots={s1_av['fps_headshots']} acc={s1_av['fps_accuracy']:.1f}% yaw={s1_av['fps_yaw_span_deg']:.1f} "
        f"pitch={s1_av['fps_pitch_span_deg']:.1f} time={s1_av['fps_time']:.1f}s ({s1_av['avg_frame_ms']:.2f}ms)"
    )

    s1_ac = run_case(
        args.window_bin,
        args.out,
        "victory_stage1_ac",
        ["--stage", "1", "--backend", "ac", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s1_ac, "Stage 1 AC", 3, min_pitch_deg=1.5)
    print(
        f"Stage 1 AC PASS: waves={s1_ac['fps_waves_cleared']}/{s1_ac['fps_total_waves']} kills={s1_ac['fps_kills']} "
        f"headshots={s1_ac['fps_headshots']} acc={s1_ac['fps_accuracy']:.1f}% yaw={s1_ac['fps_yaw_span_deg']:.1f} "
        f"pitch={s1_ac['fps_pitch_span_deg']:.1f} time={s1_ac['fps_time']:.1f}s ({s1_ac['avg_frame_ms']:.2f}ms)"
    )

    s2_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage2_av",
        ["--stage", "2", "--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s2_av, "Stage 2 AV", 4, min_pitch_deg=4.0)
    print(
        f"Stage 2 AV PASS: waves={s2_av['fps_waves_cleared']}/{s2_av['fps_total_waves']} kills={s2_av['fps_kills']} "
        f"headshots={s2_av['fps_headshots']} acc={s2_av['fps_accuracy']:.1f}% yaw={s2_av['fps_yaw_span_deg']:.1f} "
        f"pitch={s2_av['fps_pitch_span_deg']:.1f} time={s2_av['fps_time']:.1f}s ({s2_av['avg_frame_ms']:.2f}ms)"
    )

    s3_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage3_av",
        ["--stage", "3", "--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s3_av, "Stage 3 AV", 5, min_pitch_deg=4.0)
    print(
        f"Stage 3 AV PASS: waves={s3_av['fps_waves_cleared']}/{s3_av['fps_total_waves']} kills={s3_av['fps_kills']} "
        f"headshots={s3_av['fps_headshots']} acc={s3_av['fps_accuracy']:.1f}% yaw={s3_av['fps_yaw_span_deg']:.1f} "
        f"pitch={s3_av['fps_pitch_span_deg']:.1f} time={s3_av['fps_time']:.1f}s ({s3_av['avg_frame_ms']:.2f}ms)"
    )

    print("PASS F2 Signal Bastion 3-stage playable verification (all stages VICTORY, >= 60 FPS)")


if __name__ == "__main__":
    main()
