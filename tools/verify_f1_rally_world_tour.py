#!/usr/bin/env python3
"""Master closing verification gate for Prism Coast Rally World Tour (PLAN-073 / PLAN-215)."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.verify_f1_rally_playable import (
    RALLY_DIR,
    STAGE_SPECS,
    run_exe,
    verify_manifest_and_assets,
)

CAMERA_MODES = ("chase", "far", "hood", "cinematic")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--exe", "--window-bin", type=Path, default=RALLY_DIR / "arcade-rally-3d.exe")
    options = parser.parse_args()

    work = options.out.resolve() if options.out else Path(tempfile.mkdtemp(prefix="age-f1-world-tour-"))
    work.mkdir(parents=True, exist_ok=True)
    exe = options.exe.resolve()
    assert exe.is_file(), f"missing built executable: {exe}"

    start = perf_counter()

    # 1. Verify car & studio GLBs + manifest & SHA-256 provenance
    cars_proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "rally" / "verify_cars.py")],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if cars_proc.returncode != 0:
        raise AssertionError(f"verify_cars.py failed:\n{cars_proc.stdout}\n{cars_proc.stderr}")
    cars_info = json.loads(cars_proc.stdout)
    assert cars_info.get("ok") is True and cars_info.get("count") == 9, cars_info
    manifest_info = verify_manifest_and_assets()

    # 2. Garage showroom, 9-car turntable cycle & TrackSelect -> Racing -> Garage flow
    garage_report = run_exe(exe, ["--smoke-garage", "--smoke-frames", "180"], work / "00_garage.png")
    assert garage_report.get("hud_kind") == "garage", garage_report
    assert garage_report.get("garage_cars_count") == 9, garage_report
    assert garage_report.get("avg_frame_ms", 999.0) < 16.6, garage_report

    cycle_report = run_exe(exe, ["--smoke-garage-cycle", "--smoke-frames", "30"], work / "00b_cycle.png")
    cycle_hashes = cycle_report.get("garage_cycle_hashes", [])
    assert len(cycle_hashes) == 9 and len(set(cycle_hashes)) == 9, cycle_report
    assert cycle_report.get("garage_rotation_changed") is True, cycle_report

    flow_report = run_exe(exe, ["--smoke-flow", "--smoke-frames", "30"], work / "00c_flow.png")
    assert flow_report.get("flow_transitions") == ["garage", "track_select", "racing", "garage"], flow_report

    # 3. 4 Camera Modes (--camera chase|far|hood|cinematic): verify distinct renders & 60fps
    camera_reports = {}
    camera_hashes = []
    for mode in CAMERA_MODES:
        crep = run_exe(
            exe,
            ["--stage", "1", "--camera", mode, "--seed", "7", "--smoke-frames", "90", "--smoke-rally-drive"],
            work / f"cam_{mode}.png",
        )
        assert crep.get("rally_camera") == mode, crep
        assert crep.get("avg_frame_ms", 999.0) < 16.6, crep
        camera_reports[mode] = crep
        camera_hashes.append(crep["sha256"])
    assert len(set(camera_hashes)) == len(CAMERA_MODES), (
        f"expected {len(CAMERA_MODES)} distinct camera renders, got {camera_hashes}"
    )

    # 4. F1 Start Lights countdown + randomized grid slots + 7-stage manual drive + AC parity
    countdown_report = run_exe(exe, ["--stage", "1", "--seed", "7", "--smoke-frames", "20"], work / "01_countdown.png")
    assert countdown_report["rally_countdown"] is False and countdown_report.get("rally_camera") == "chase", countdown_report

    seed_slots = []
    for seed in range(1, 7):
        srep = run_exe(exe, ["--stage", "1", "--seed", str(seed), "--smoke-frames", "10"], work / f"_seed_{seed}.png")
        seed_slots.append(srep["rally_grid_slot"])
    assert len(set(seed_slots)) >= 2, seed_slots

    drive_reports = {}
    for idx, tag, exp_name, exp_biome, exp_field, png_name in STAGE_SPECS:
        frames = "240" if idx == 1 else "180"
        rep = run_exe(
            exe,
            ["--stage", str(idx), "--seed", "7", "--smoke-frames", frames, "--smoke-rally-drive"],
            work / png_name,
        )
        assert rep.get("rally_stage") == exp_name and rep.get("rally_biome") == exp_biome, rep
        assert rep.get("rally_field_size") == exp_field, rep
        assert rep["rally_peak_speed"] >= 115.0, rep
        assert rep.get("avg_frame_ms", 999.0) < 16.6, rep
        drive_reports[tag] = rep

    ac_report = run_exe(
        exe,
        ["--stage", "1", "--seed", "7", "--backend", "ac", "--smoke-frames", "120", "--smoke-rally-drive"],
        work / "05_stage1_ac.png",
    )
    assert ac_report["backend"] == "ac" and ac_report.get("avg_frame_ms", 999.0) < 16.6, ac_report

    # 5. Full 7-stage Easy (1ST, 0 respawns) & Normal (front half, all AI finish in bounds, >=3% spread)
    easy_reports = {}
    normal_reports = {}
    for idx, tag, _, _, field_sz, _ in STAGE_SPECS:
        e_rep = run_exe(
            exe,
            ["--stage", str(idx), "--difficulty", "easy", "--seed", "7", "--smoke-frames", "12000", "--smoke-rally-autopilot"],
            work / f"0{5 + idx}_{tag}_easy_podium.png",
        )
        assert e_rep.get("rally_finished") is True and e_rep.get("rally_place") == 1, e_rep
        assert e_rep.get("rally_respawns", 99) == 0 and e_rep.get("rally_min_up_y", 0.0) >= 0.70, e_rep
        easy_reports[tag] = e_rep

        n_rep = run_exe(
            exe,
            ["--stage", str(idx), "--difficulty", "normal", "--seed", "7", "--smoke-frames", "12000", "--smoke-rally-autopilot"],
            work / f"1{idx}_{tag}_normal_results.png",
        )
        assert n_rep.get("rally_finished") is True and n_rep.get("rally_respawns", 99) == 0, n_rep
        assert n_rep.get("rally_min_up_y", 0.0) >= 0.70 and n_rep.get("rally_field_size") == field_sz, n_rep
        assert n_rep.get("rally_place", 99) <= field_sz // 2, n_rep
        ai_rows = n_rep.get("rally_ai", [])
        assert len(ai_rows) == field_sz - 1, (idx, ai_rows)
        for ai in ai_rows:
            assert ai["finished"] is True and ai["max_abs_d"] <= ai["half_width"], (idx, ai)
        times = [ai["time"] for ai in ai_rows] + [n_rep["rally_total_time"]]
        spread = (max(times) - min(times)) / min(times)
        assert spread >= 0.03, (idx, spread, times)
        normal_reports[tag] = n_rep

    summary = {
        "schema": "ag-examples.f1-rally-world-tour/1",
        "ok": True,
        "manifest": manifest_info,
        "cars": {"count": cars_info["count"], "total_mb": cars_info["total_mb"]},
        "garage": garage_report,
        "garage_flow": flow_report,
        "cameras": camera_reports,
        "seed_slots_1_to_6": seed_slots,
        "countdown": countdown_report,
        "drive_stages": drive_reports,
        "drive_ac": ac_report,
        "easy_wins": easy_reports,
        "normal_results": normal_reports,
        "seconds": round(perf_counter() - start, 3),
    }
    (work / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    fps_str = ", ".join(
        f"{1000.0 / max(drive_reports[tag]['avg_frame_ms'], 0.001):.1f}"
        for _, tag, _, _, _, _ in STAGE_SPECS
    )
    easy_str = ", ".join(f"{easy_reports[tag]['rally_total_time']:.2f}s" for _, tag, _, _, _, _ in STAGE_SPECS)
    norm_str = ", ".join(
        f"P{normal_reports[tag]['rally_place']}/{field_sz} {normal_reports[tag]['rally_total_time']:.2f}s"
        for _, tag, _, _, field_sz, _ in STAGE_SPECS
    )
    print(
        f"PASS F1.13 World Tour (9 Cars + 7 Biomes + 4 Cameras): "
        f"Garage=[9cars, {garage_report['avg_frame_ms']:.2f}ms/f] Cams=4 "
        f"Easy(1ST)=[{easy_str}] Normal=[{norm_str}] "
        f"FPS=[{fps_str}] AC={1000.0 / max(ac_report['avg_frame_ms'], 0.001):.1f}fps ({summary['seconds']:.3f}s)"
    )


if __name__ == "__main__":
    main()
