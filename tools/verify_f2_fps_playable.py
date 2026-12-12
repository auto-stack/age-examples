#!/usr/bin/env python3
"""Closed-loop playability verifier for Dust2 Tactical Strike 4-stage CS FPS (Milestone F2)."""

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
    for key, req in (
        ("fps_scoped_frames", 1),
        ("fps_crouch_frames", 1),
        ("fps_peek_frames", 1),
        ("fps_third_person_frames", 1),
        ("fps_turns_180", 1),
        ("fps_weapons_used", 2),
        ("fps_grenades_thrown", 1),
    ):
        if int(report.get(key, 0)) < req:
            raise AssertionError(f"{label}: expected {key} >= {req}, got {report.get(key)}")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def check_shooting_range(report: dict, label: str, *, min_fps: float = 60.0) -> None:
    if report.get("hud_kind") != "fps":
        raise AssertionError(f"{label}: expected hud_kind=='fps', got {report.get('hud_kind')}")
    if not report.get("fps_practice_range"):
        raise AssertionError(f"{label}: expected fps_practice_range==True")
    if report.get("fps_defeated"):
        raise AssertionError(f"{label}: fps_defeated was True in shooting range")
    for key, req in (
        ("fps_range_static_hits", 3),
        ("fps_range_moving_hits", 3),
        ("fps_reloads_completed", 1),
        ("fps_weapons_dropped", 1),
        ("fps_weapons_picked_up", 1),
        ("fps_third_person_frames", 1),
        ("fps_peek_frames", 1),
        ("fps_crouch_frames", 1),
        ("fps_ads_frames", 1),
        ("fps_grenades_thrown", 1),
    ):
        if int(report.get(key, 0)) < req:
            raise AssertionError(f"{label}: expected {key} >= {req}, got {report.get(key)}")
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

    # Visual showcase captures: 3P CT Police on Dust2 + 1P Combat on Dust2
    dust2_3p = run_case(
        args.window_bin,
        args.out,
        "combat_dust2_3p",
        ["--backend", "av", "--smoke-frames", "44", "--smoke-fps-autopilot"],
    )
    print(
        f"combat_dust2_3p: 3p_frames={dust2_3p.get('fps_third_person_frames')} "
        f"kills={dust2_3p.get('fps_kills')} avg_ms={dust2_3p.get('avg_frame_ms'):.2f}"
    )

    combat = run_case(
        args.window_bin,
        args.out,
        "combat_stage1",
        ["--backend", "av", "--smoke-frames", "180", "--smoke-fps-autopilot"],
    )
    print(
        f"combat_stage1: kills={combat.get('fps_kills')} hp={combat.get('fps_hp'):.0f} "
        f"shield={combat.get('fps_shield'):.0f} yaw={combat.get('fps_yaw_span_deg', 0.0):.1f}deg "
        f"pitch={combat.get('fps_pitch_span_deg', 0.0):.1f}deg avg_ms={combat.get('avg_frame_ms'):.2f}"
    )

    # Stage 1 (Default launch, Dust2 Long A) AV & AC
    s1_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage1_av",
        ["--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s1_av, "Stage 1 Dust2 Long A AV", 3, min_pitch_deg=3.0)
    print(
        f"Stage 1 AV PASS: waves={s1_av['fps_waves_cleared']}/{s1_av['fps_total_waves']} kills={s1_av['fps_kills']} "
        f"headshots={s1_av['fps_headshots']} acc={s1_av['fps_accuracy']:.1f}% yaw={s1_av['fps_yaw_span_deg']:.1f} "
        f"pitch={s1_av['fps_pitch_span_deg']:.1f} ({s1_av['avg_frame_ms']:.2f}ms)"
    )

    s1_ac = run_case(
        args.window_bin,
        args.out,
        "victory_stage1_ac",
        ["--stage", "1", "--backend", "ac", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s1_ac, "Stage 1 Dust2 Long A AC", 3, min_pitch_deg=3.0)
    print(
        f"Stage 1 AC PASS: waves={s1_ac['fps_waves_cleared']}/{s1_ac['fps_total_waves']} kills={s1_ac['fps_kills']} "
        f"headshots={s1_ac['fps_headshots']} acc={s1_ac['fps_accuracy']:.1f}% ({s1_ac['avg_frame_ms']:.2f}ms)"
    )

    # Stage 2 (CS Shooting Range) preview + AV & AC
    range_preview = run_case(
        args.window_bin,
        args.out,
        "range_stage2_preview",
        ["--stage", "2", "--backend", "av", "--smoke-frames", "12", "--smoke-fps-autopilot"],
    )
    print(f"range_stage2_preview: avg_ms={range_preview.get('avg_frame_ms'):.2f}")

    s2_av = run_case(
        args.window_bin,
        args.out,
        "range_stage2_av",
        ["--stage", "2", "--backend", "av", "--smoke-frames", "1200", "--smoke-fps-autopilot"],
    )
    check_shooting_range(s2_av, "Stage 2 Shooting Range AV")
    print(
        f"Stage 2 Range AV PASS: static={s2_av['fps_range_static_hits']} moving={s2_av['fps_range_moving_hits']} "
        f"streak={s2_av['fps_range_best_streak']} drop={s2_av['fps_weapons_dropped']} "
        f"pick={s2_av['fps_weapons_picked_up']} reload={s2_av['fps_reloads_completed']} ({s2_av['avg_frame_ms']:.2f}ms)"
    )

    s2_ac = run_case(
        args.window_bin,
        args.out,
        "range_stage2_ac",
        ["--stage", "2", "--backend", "ac", "--smoke-frames", "1200", "--smoke-fps-autopilot"],
    )
    check_shooting_range(s2_ac, "Stage 2 Shooting Range AC")
    print(
        f"Stage 2 Range AC PASS: static={s2_ac['fps_range_static_hits']} moving={s2_ac['fps_range_moving_hits']} "
        f"({s2_ac['avg_frame_ms']:.2f}ms)"
    )

    # Stage 3 (Dust2 B Tunnels) AV
    s3_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage3_av",
        ["--stage", "3", "--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s3_av, "Stage 3 Dust2 B Tunnels AV", 4, min_pitch_deg=4.0)
    print(
        f"Stage 3 AV PASS: waves={s3_av['fps_waves_cleared']}/{s3_av['fps_total_waves']} kills={s3_av['fps_kills']} "
        f"headshots={s3_av['fps_headshots']} acc={s3_av['fps_accuracy']:.1f}% ({s3_av['avg_frame_ms']:.2f}ms)"
    )

    # Stage 4 (Dust2 Mid Citadel Boss) AV
    s4_av = run_case(
        args.window_bin,
        args.out,
        "victory_stage4_av",
        ["--stage", "4", "--backend", "av", "--smoke-frames", "5400", "--smoke-fps-autopilot"],
    )
    check_victory(s4_av, "Stage 4 Dust2 Mid Citadel AV", 5, min_pitch_deg=4.0)
    print(
        f"Stage 4 AV PASS: waves={s4_av['fps_waves_cleared']}/{s4_av['fps_total_waves']} kills={s4_av['fps_kills']} "
        f"headshots={s4_av['fps_headshots']} acc={s4_av['fps_accuracy']:.1f}% ({s4_av['avg_frame_ms']:.2f}ms)"
    )

    print("PASS F2 Dust2 Tactical Strike 4-stage + Shooting Range playable verification (all >= 60 FPS)")


if __name__ == "__main__":
    main()
