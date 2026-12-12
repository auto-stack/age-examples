#!/usr/bin/env python3
"""Gameplay-level playable verification for F1 Prism Coast Rally (PLAN-049)."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
RALLY_DIR = ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_manifest_and_assets() -> dict:
    showcase = json.loads((RALLY_DIR / "showcase.json").read_text(encoding="utf-8"))
    game = json.loads((RALLY_DIR / "game.json").read_text(encoding="utf-8"))
    assert game.get("hud") == "rally", game
    assert game.get("rally", {}).get("total_laps", 0) >= 3, game
    assert len(game.get("rally", {}).get("waypoints", [])) >= 12, game
    assert len(game.get("rally", {}).get("checkpoints", [])) == 4, game
    assert game.get("rally", {}).get("rival_nodes") == ["rival_1", "rival_2", "rival_3"], game
    stages = game.get("stages", [])
    assert len(stages) == 3, game
    for stage in stages:
        assert (RALLY_DIR / stage["project"] / "main.at").is_file(), stage

    audio = game.get("audio", {})
    for key in ("drive_loop", "drift_loop", "boost", "countdown", "checkpoint", "collision", "finish"):
        rel = audio.get(key)
        assert rel and (RALLY_DIR / rel).is_file(), f"missing audio.{key}: {rel}"

    local_files = showcase["assets"]["local_files"]
    actual = {
        p.relative_to(RALLY_DIR).as_posix()
        for p in (RALLY_DIR / "assets").iterdir()
        if p.is_file() and p.name != "LICENSE.md"
    }
    assert {row["path"] for row in local_files} == actual, (local_files, actual)
    for row in local_files:
        assert row["license"] == "CC0-1.0"
        assert sha256_file(RALLY_DIR / row["path"]) == row["sha256"], row["path"]

    return {"asset_count": len(actual), "audio_channels": len(audio), "stages": len(stages)}


def run_exe(exe: Path, args: list[str], out_png: Path) -> dict:
    proc = subprocess.run(
        [str(exe), str(RALLY_DIR), *args, "--smoke-out", str(out_png)],
        cwd=RALLY_DIR,
        capture_output=True,
        text=True,
        timeout=180,
    )
    if proc.returncode != 0:
        raise AssertionError(f"{exe.name} failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
    assert out_png.is_file() and out_png.stat().st_size > 10_000, out_png
    lines = [line.strip() for line in proc.stdout.splitlines() if line.strip().startswith("{")]
    assert lines, proc.stdout
    return json.loads(lines[-1])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--exe", "--window-bin", type=Path, default=RALLY_DIR / "arcade-rally-3d.exe")
    options = parser.parse_args()

    work = options.out.resolve() if options.out else Path(tempfile.mkdtemp(prefix="age-f1-rally-"))
    work.mkdir(parents=True, exist_ok=True)
    exe = options.exe.resolve(strict=True)

    start = perf_counter()
    manifest_info = verify_manifest_and_assets()

    countdown_png = work / "01_countdown.png"
    stage1_png = work / "02_stage1_prism_coast.png"
    stage2_png = work / "03_stage2_azure_canyon.png"
    stage3_png = work / "04_stage3_skyway_coaster.png"
    ac_png = work / "05_stage1_ac.png"

    countdown_report = run_exe(exe, ["--smoke-frames", "20"], countdown_png)
    assert countdown_report["hud_kind"] == "rally", countdown_report
    assert countdown_report["hud_active"] is True, countdown_report
    assert countdown_report["rally_countdown"] is False, countdown_report

    drive_report = run_exe(exe, ["--stage", "1", "--smoke-frames", "240", "--smoke-rally-drive"], stage1_png)
    assert drive_report["hud_kind"] == "rally", drive_report
    assert drive_report["rally_countdown"] is True, drive_report
    assert drive_report["rally_peak_speed"] >= 125.0, drive_report
    assert drive_report["rally_drift_peak"] > 0.05, drive_report
    assert drive_report["rally_sector"] >= 1 or drive_report["rally_laps"] >= 2, drive_report
    assert drive_report.get("avg_frame_ms", 999.0) < 16.6, drive_report
    assert drive_report["sha256"] != countdown_report["sha256"], "frame hash did not advance"

    stage2_report = run_exe(exe, ["--stage", "2", "--smoke-frames", "180", "--smoke-rally-drive"], stage2_png)
    assert stage2_report["hud_kind"] == "rally", stage2_report
    assert stage2_report.get("rally_stage") == "Azure Canyon", stage2_report
    assert stage2_report["rally_peak_speed"] >= 115.0, stage2_report
    assert stage2_report.get("avg_frame_ms", 999.0) < 16.6, stage2_report

    stage3_report = run_exe(exe, ["--stage", "3", "--smoke-frames", "180", "--smoke-rally-drive"], stage3_png)
    assert stage3_report["hud_kind"] == "rally", stage3_report
    assert stage3_report.get("rally_stage") == "Skyway Coaster", stage3_report
    assert stage3_report["rally_peak_speed"] >= 115.0, stage3_report
    assert stage3_report.get("avg_frame_ms", 999.0) < 16.6, stage3_report

    ac_report = run_exe(exe, ["--stage", "1", "--backend", "ac", "--smoke-frames", "120", "--smoke-rally-drive"], ac_png)
    assert ac_report["backend"] == "ac", ac_report
    assert ac_report.get("avg_frame_ms", 999.0) < 16.6, ac_report

    # Full 3-lap digital-keyboard autopilot self-play proof across all 3 stages: must finish 1st / 4!
    win_reports = {}
    for idx, tag in ((1, "stage1"), (2, "stage2"), (3, "stage3")):
        win_png = work / f"0{5 + idx}_{tag}_podium.png"
        rep = run_exe(exe, ["--stage", str(idx), "--smoke-frames", "9000", "--smoke-rally-autopilot"], win_png)
        assert rep.get("rally_finished") is True, f"Stage {idx} did not finish 3 laps: {rep}"
        assert rep.get("rally_place") == 1, f"Stage {idx} did not win 1st place: {rep}"
        assert rep.get("rally_respawns", 99) == 0, f"Stage {idx} went offtrack: {rep}"
        win_reports[tag] = rep

    summary = {
        "schema": "ag-examples.f1-rally-playable/3",
        "ok": True,
        "manifest": manifest_info,
        "countdown": countdown_report,
        "drive_stage1": drive_report,
        "drive_stage2": stage2_report,
        "drive_stage3": stage3_report,
        "drive_ac": ac_report,
        "autopilot_wins": win_reports,
        "seconds": round(perf_counter() - start, 3),
    }
    (work / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    fps1 = 1000.0 / max(drive_report["avg_frame_ms"], 0.001)
    fps2 = 1000.0 / max(stage2_report["avg_frame_ms"], 0.001)
    fps3 = 1000.0 / max(stage3_report["avg_frame_ms"], 0.001)
    w1, w2, w3 = win_reports["stage1"], win_reports["stage2"], win_reports["stage3"]
    print(
        f"PASS F1.7 Rally (3 stages + 1ST wins): "
        f"S1={fps1:.1f}fps/{w1['rally_total_time']:.2f}s(1ST), "
        f"S2={fps2:.1f}fps/{w2['rally_total_time']:.2f}s(1ST), "
        f"S3={fps3:.1f}fps/{w3['rally_total_time']:.2f}s(1ST), "
        f"AC={1000.0 / max(ac_report['avg_frame_ms'], 0.001):.1f}fps ({summary['seconds']:.3f}s)"
    )


if __name__ == "__main__":
    main()
