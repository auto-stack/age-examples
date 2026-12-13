#!/usr/bin/env python3
"""Closed-loop playability verifier for Xianxia Cloud Realm 3-stage Action RPG (Milestone F3)."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GAME_DIR = ROOT / "showcases" / "ai-3d-games" / "xianxia_cloud_realm"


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


def check_sanctuary(report: dict, label: str, min_fps: float = 60.0) -> None:
    if report.get("hud_kind") != "action":
        raise AssertionError(f"{label}: expected hud_kind=='action', got {report.get('hud_kind')}")
    if report.get("shadow_enabled") is not True:
        raise AssertionError(f"{label}: expected shadow_enabled==True, got {report.get('shadow_enabled')}")
    if not report.get("action_sandbox_mode"):
        raise AssertionError(f"{label}: expected action_sandbox_mode==True, got {report.get('action_sandbox_mode')}")
    if report.get("action_stage") != "Cloud Sanctuary Grounds":
        raise AssertionError(f"{label}: expected default stage 'Cloud Sanctuary Grounds', got {report.get('action_stage')}")
    if report.get("action_defeated"):
        raise AssertionError(f"{label}: action_defeated must be False in sanctuary")
    if report.get("action_victory"):
        raise AssertionError(f"{label}: action_victory must remain False in sanctuary")
    if int(report.get("action_kills", -1)) != 0:
        raise AssertionError(f"{label}: expected 0 enemy kills in sanctuary, got {report.get('action_kills')}")
    if float(report.get("action_hp", 0.0)) < 100.0:
        raise AssertionError(f"{label}: expected hero HP 100.0 in sanctuary, got {report.get('action_hp')}")
    if float(report.get("action_neutral_distance", 0.0)) < 1.5:
        raise AssertionError(
            f"{label}: expected wandering neutral creatures (action_neutral_distance >= 1.5), "
            f"got {report.get('action_neutral_distance')}"
        )
    if int(report.get("action_target_hits", 0)) < 3:
        raise AssertionError(
            f"{label}: expected >= 3 practice target hits, got {report.get('action_target_hits')}"
        )
    if int(report.get("action_spells_cast", 0)) < 2:
        raise AssertionError(f"{label}: expected >= 2 spell casts, got {report.get('action_spells_cast')}")
    if int(report.get("action_flight_frames", 0)) < 1:
        raise AssertionError(f"{label}: expected sword flight frames >= 1")
    if int(report.get("action_aerial_hits", 0)) < 1:
        raise AssertionError(f"{label}: expected aerial target hits >= 1, got {report.get('action_aerial_hits')}")
    if float(report.get("action_yaw_span_deg", 0.0)) < 15.0:
        raise AssertionError(f"{label}: expected yaw span >= 15deg, got {report.get('action_yaw_span_deg')}")
    if float(report.get("action_pitch_span_deg", 0.0)) < 8.0:
        raise AssertionError(f"{label}: expected pitch span >= 8deg, got {report.get('action_pitch_span_deg')}")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def check_victory(report: dict, label: str, min_fps: float = 60.0) -> None:
    if report.get("hud_kind") != "action":
        raise AssertionError(f"{label}: expected hud_kind=='action', got {report.get('hud_kind')}")
    if report.get("shadow_enabled") is not True:
        raise AssertionError(f"{label}: expected shadow_enabled==True, got {report.get('shadow_enabled')}")
    if not report.get("action_victory"):
        raise AssertionError(
            f"{label}: autopilot did not achieve victory (boss_defeated={report.get('action_boss_defeated')}, "
            f"kills={report.get('action_kills')}, hp={report.get('action_hp')}, defeated={report.get('action_defeated')})"
        )
    if report.get("action_defeated"):
        raise AssertionError(f"{label}: action_defeated was True")
    if not report.get("action_boss_defeated"):
        raise AssertionError(f"{label}: action_boss_defeated was False")
    if int(report.get("action_kills", 0)) < 4:
        raise AssertionError(f"{label}: expected >= 4 kills, got {report.get('action_kills')}")
    if float(report.get("action_hp", 0.0)) <= 0.0:
        raise AssertionError(f"{label}: expected action_hp > 0, got {report.get('action_hp')}")
    yaw_span = float(report.get("action_yaw_span_deg", 0.0))
    pitch_span = float(report.get("action_pitch_span_deg", 0.0))
    if yaw_span < 15.0:
        raise AssertionError(f"{label}: expected action_yaw_span_deg >= 15.0, got {yaw_span:.2f}")
    if pitch_span < 8.0:
        raise AssertionError(f"{label}: expected action_pitch_span_deg >= 8.0, got {pitch_span:.2f}")
    if float(report.get("action_peak_altitude", 0.0)) < 5.5:
        raise AssertionError(f"{label}: expected peak_altitude >= 5.5m, got {report.get('action_peak_altitude')}")
    if int(report.get("action_flight_frames", 0)) < 1:
        raise AssertionError(f"{label}: expected sword flight usage (action_flight_frames >= 1)")
    if int(report.get("action_spells_cast", 0)) < 2:
        raise AssertionError(f"{label}: expected omnidirectional spell casts >= 2, got {report.get('action_spells_cast')}")
    if int(report.get("action_lockon_frames", 0)) < 1:
        raise AssertionError(f"{label}: expected 3D lock-on usage (action_lockon_frames >= 1)")
    if int(report.get("action_aerial_hits", 0)) < 1:
        raise AssertionError(f"{label}: expected aerial enemy hits >= 1, got {report.get('action_aerial_hits')}")
    avg_ms = float(report.get("avg_frame_ms", 999.0))
    if avg_ms >= 1000.0 / min_fps:
        raise AssertionError(f"{label}: avg_frame_ms={avg_ms:.2f}ms (< {min_fps} FPS)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--window-bin",
        type=Path,
        default=GAME_DIR / "xianxia-cloud-realm.exe",
        help="Path to age-3d-window executable",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("artifacts/f3_verify"),
        help="Directory for screenshots",
    )
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    # Default launch verification (no --stage flag -> Cloud Sanctuary Grounds on AV + AC)
    for label, name, backend in (
        ("Sanctuary Default AV", "sanctuary_default_av", "av"),
        ("Sanctuary Default AC", "sanctuary_default_ac", "ac"),
    ):
        sanctuary = run_case(
            args.window_bin,
            args.out,
            name,
            ["--backend", backend, "--smoke-frames", "360", "--smoke-action-autopilot"],
        )
        check_sanctuary(sanctuary, label)
        print(
            f"{label} PASS: stage='{sanctuary['action_stage']}' target_hits={sanctuary['action_target_hits']} "
            f"neutral_walk={sanctuary['action_neutral_distance']:.1f}m spells={sanctuary['action_spells_cast']} "
            f"air_hits={sanctuary['action_aerial_hits']} alt={sanctuary['action_peak_altitude']:.1f}m "
            f"hp={sanctuary['action_hp']:.0f} ({sanctuary['avg_frame_ms']:.2f}ms)"
        )

    # Active combat screenshot at 3.0s on Jade Peaks
    combat = run_case(
        args.window_bin,
        args.out,
        "combat_stage1",
        ["--stage", "jade-peaks", "--backend", "av", "--smoke-frames", "180", "--smoke-action-autopilot"],
    )
    print(
        f"combat_stage1: stage={combat.get('action_stage')} kills={combat.get('action_kills')} "
        f"hp={combat.get('action_hp'):.0f} qi={combat.get('action_qi'):.0f} "
        f"yaw={combat.get('action_yaw_span_deg', 0.0):.1f}deg pitch={combat.get('action_pitch_span_deg', 0.0):.1f}deg "
        f"alt={combat.get('action_peak_altitude', 0.0):.1f}m avg_ms={combat.get('avg_frame_ms'):.2f}"
    )

    # Full 3-stage closed-loop victory checks (Jade Peaks AV+AC, Lotus Temple AV, Celestial Spire AV)
    for label, name, stage_id, backend in (
        ("Stage 2 AV", "victory_stage1_av", "jade-peaks", "av"),
        ("Stage 2 AC", "victory_stage1_ac", "jade-peaks", "ac"),
        ("Stage 3 AV", "victory_stage2_av", "lotus-temple", "av"),
        ("Stage 4 AV", "victory_stage3_av", "celestial-spire", "av"),
    ):
        report = run_case(
            args.window_bin,
            args.out,
            name,
            ["--stage", stage_id, "--backend", backend, "--smoke-frames", "5400", "--smoke-action-autopilot"],
        )
        check_victory(report, label)
        print(
            f"{label} PASS: stage='{report['action_stage']}' kills={report['action_kills']} "
            f"yaw={report['action_yaw_span_deg']:.1f} pitch={report['action_pitch_span_deg']:.1f} "
            f"alt={report['action_peak_altitude']:.1f}m spells={report['action_spells_cast']} "
            f"air_hits={report['action_aerial_hits']} score={report['action_score']} "
            f"hp={report['action_hp']:.0f} time={report['action_time']:.1f}s ({report['avg_frame_ms']:.2f}ms)"
        )

    print("PASS F3 Xianxia Cloud Realm Sanctuary (AV+AC) & 3-stage combat verification (VICTORY, >= 60 FPS)")


if __name__ == "__main__":
    main()
