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

    return {"asset_count": len(actual), "audio_channels": len(audio)}


def run_exe(exe: Path, args: list[str], out_png: Path) -> dict:
    proc = subprocess.run(
        [str(exe), *args, "--smoke-out", str(out_png)],
        cwd=RALLY_DIR,
        capture_output=True,
        text=True,
        timeout=30,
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
    parser.add_argument("--exe", type=Path, default=RALLY_DIR / "arcade-rally-3d.exe")
    options = parser.parse_args()

    work = options.out.resolve() if options.out else Path(tempfile.mkdtemp(prefix="age-f1-rally-"))
    work.mkdir(parents=True, exist_ok=True)
    exe = options.exe.resolve(strict=True)

    start = perf_counter()
    manifest_info = verify_manifest_and_assets()

    countdown_png = work / "01_countdown.png"
    drive_png = work / "02_drive_drift_boost.png"

    countdown_report = run_exe(exe, ["--smoke-frames", "20"], countdown_png)
    assert countdown_report["hud_kind"] == "rally", countdown_report
    assert countdown_report["hud_active"] is True, countdown_report
    assert countdown_report["rally_countdown"] is False, countdown_report

    drive_report = run_exe(exe, ["--smoke-frames", "240", "--smoke-rally-drive"], drive_png)
    assert drive_report["hud_kind"] == "rally", drive_report
    assert drive_report["rally_countdown"] is True, drive_report
    assert drive_report["rally_peak_speed"] > 10.0, drive_report
    assert drive_report["rally_drift_peak"] > 0.05, drive_report
    assert drive_report["rally_sector"] >= 1 or drive_report["rally_laps"] >= 2, drive_report
    assert drive_report.get("avg_frame_ms", 999.0) < 16.6, drive_report
    assert drive_report["sha256"] != countdown_report["sha256"], "frame hash did not advance"

    summary = {
        "schema": "ag-examples.f1-rally-playable/1",
        "ok": True,
        "manifest": manifest_info,
        "countdown": countdown_report,
        "drive": drive_report,
        "seconds": round(perf_counter() - start, 3),
    }
    (work / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    fps = 1000.0 / max(drive_report["avg_frame_ms"], 0.001)
    print(
        f"PASS F1 Rally playable: backend={drive_report['backend']}, fps={fps:.1f} ({drive_report['avg_frame_ms']:.2f}ms/f), "
        f"peak={drive_report['rally_peak_speed']:.1f} km/h, drift_peak={drive_report['rally_drift_peak']:.2f}, "
        f"sector={drive_report['rally_sector']}, place={drive_report['rally_place']}/4 ({summary['seconds']:.3f}s)"
    )


if __name__ == "__main__":
    main()
