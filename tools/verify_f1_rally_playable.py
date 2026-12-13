#!/usr/bin/env python3
"""Gameplay-level playable verification for F1 Prism Coast Rally (PLAN-049)."""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import tempfile
from pathlib import Path
from time import perf_counter

ROOT = Path(__file__).resolve().parents[1]
RALLY_DIR = ROOT / "showcases" / "ai-3d-games" / "arcade_rally_3d"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _verify_stage_grid(stage_name: str, rally_cfg: dict, expected_field: int) -> None:
    field_size = rally_cfg.get("field_size")
    assert field_size == expected_field, (stage_name, field_size, expected_field)
    rivals = rally_cfg.get("rival_nodes", [])
    assert len(rivals) == field_size - 1, (stage_name, rivals, field_size)
    assert rally_cfg.get("ai_rivals") is True, (stage_name, rally_cfg.get("ai_rivals"))
    samples = rally_cfg.get("track", {}).get("samples", [])
    assert len(samples) == 256, (stage_name, len(samples))

    grid = rally_cfg.get("grid", {})
    anchor_s = grid["anchor_s"]
    first_row_gap = grid.get("first_row_gap", 0.0)
    row_spacing = grid.get("row_spacing", 7.0)
    stagger = grid.get("stagger", 3.5)

    n = len(samples)
    cum = [0.0]
    for i in range(n):
        a = samples[i]
        b = samples[(i + 1) % n]
        cum.append(cum[-1] + math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2))

    boost_cp = next((cp for cp in rally_cfg.get("checkpoints", []) if cp.get("sensor") == "boost_zone"), None)
    assert boost_cp is not None, (stage_name, "missing boost_zone checkpoint")
    bx, _, bz = boost_cp["position"]
    i_boost = min(range(n), key=lambda i: (samples[i][0] - bx) ** 2 + (samples[i][2] - bz) ** 2)
    s_boost = cum[i_boost]

    slots_s = [
        anchor_s - (first_row_gap + (k // 2) * row_spacing + (k % 2) * stagger)
        for k in range(field_size)
    ]
    s_min, s_max = min(slots_s), max(slots_s)
    assert s_min >= 3.0, f"{stage_name}: grid min s={s_min:.2f} < 3.0m"
    assert s_max <= s_boost - 6.0, f"{stage_name}: grid max s={s_max:.2f} > boost_s-6 ({s_boost - 6.0:.2f})"

    tangents = []
    for i in range(n):
        if s_min <= cum[i] <= s_max:
            p_prev = samples[(i - 1) % n]
            p_next = samples[(i + 1) % n]
            dx, dz = p_next[0] - p_prev[0], p_next[2] - p_prev[2]
            ln = math.hypot(dx, dz) + 1e-8
            tangents.append((dx / ln, dz / ln))
    assert len(tangents) >= 2, (stage_name, tangents)
    ref = tangents[0]
    max_deg = max(
        math.degrees(math.acos(max(-1.0, min(1.0, ref[0] * t[0] + ref[1] * t[1]))))
        for t in tangents
    )
    assert max_deg < 5.0, f"{stage_name}: grid heading change {max_deg:.2f}deg >= 5.0deg"


STAGE_SPECS = (
    (1, "stage1", "Prism Coast", "Coast", 6, "02_stage1_prism_coast.png"),
    (2, "stage2", "Azure Canyon", "Canyon", 6, "03_stage2_azure_canyon.png"),
    (3, "stage3", "Skyway Coaster", "Skyway", 4, "04_stage3_skyway_coaster.png"),
    (4, "stage4", "Dune Sea", "Desert", 8, "04b_stage4_dune_sea.png"),
    (5, "stage5", "Neon Metropolis", "Neon City", 10, "04c_stage5_neon_metropolis.png"),
    (6, "stage6", "Verdant Plains", "Plains", 7, "04d_stage6_verdant_plains.png"),
    (7, "stage7", "Sky Isles", "Sky Isles", 5, "04e_stage7_sky_isles.png"),
)


def verify_manifest_and_assets() -> dict:
    showcase = json.loads((RALLY_DIR / "showcase.json").read_text(encoding="utf-8"))
    game = json.loads((RALLY_DIR / "game.json").read_text(encoding="utf-8"))
    assert game.get("hud") == "rally", game
    drivers = game.get("drivers", [])
    assert len(drivers) == 9, len(drivers)
    garage = game.get("garage", {})
    assert garage.get("project") == "garage", garage
    assert float(garage.get("turntable_speed", 0.0)) > 0.0, garage
    assert (RALLY_DIR / "garage" / "main.at").is_file(), "missing garage/main.at"
    assert (RALLY_DIR / "garage" / "resources.at").is_file(), "missing garage/resources.at"
    assert (RALLY_DIR / "assets" / "garage-studio.glb").is_file(), "missing assets/garage-studio.glb"
    assert game.get("rally", {}).get("total_laps", 0) >= 3, game
    assert len(game.get("rally", {}).get("waypoints", [])) >= 12, game
    assert len(game.get("rally", {}).get("checkpoints", [])) == 4, game
    stages = game.get("stages", [])
    assert len(stages) == len(STAGE_SPECS), game
    expected_fields = tuple(spec[4] for spec in STAGE_SPECS)
    _verify_stage_grid("top-rally", game["rally"], expected_fields[0])
    for stage, (_, _, exp_name, exp_biome, exp_f, _) in zip(stages, STAGE_SPECS):
        assert stage.get("name") == exp_name, stage
        assert stage.get("biome") == exp_biome, stage
        assert float(stage.get("rally", {}).get("respawn_drop", 0.0)) >= 4.0, stage
        assert (RALLY_DIR / stage["project"] / "main.at").is_file(), stage
        _verify_stage_grid(stage["name"], stage["rally"], exp_f)

    audio = game.get("audio", {})
    for key in ("drive_loop", "drift_loop", "boost", "countdown", "checkpoint", "collision", "finish"):
        rel = audio.get(key)
        assert rel and (RALLY_DIR / rel).is_file(), f"missing audio.{key}: {rel}"

    local_files = showcase["assets"]["local_files"]
    actual = {
        p.relative_to(RALLY_DIR).as_posix()
        for p in (RALLY_DIR / "assets").rglob("*")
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
        # 12000-frame autopilot runs take ~80s; headroom for shared-machine load
        timeout=420,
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

    garage_png = work / "00a_garage.png"
    cycle_png = work / "00b_garage_cycle.png"
    flow_png = work / "00c_garage_flow.png"

    garage_report = run_exe(exe, ["--smoke-garage", "--smoke-frames", "180"], garage_png)
    assert garage_report.get("hud_kind") == "garage", garage_report
    assert garage_report.get("flow_state") == "garage", garage_report
    assert garage_report.get("garage_cars_count") == 9, garage_report
    assert garage_report.get("avg_frame_ms", 999.0) < 16.6, garage_report

    cycle_report = run_exe(exe, ["--smoke-garage-cycle", "--smoke-frames", "30"], cycle_png)
    assert cycle_report.get("hud_kind") == "garage", cycle_report
    cycle_cars = cycle_report.get("garage_cycle_cars", [])
    cycle_hashes = cycle_report.get("garage_cycle_hashes", [])
    assert len(cycle_cars) == 9 and len(cycle_hashes) == 9, cycle_report
    assert len(set(cycle_hashes)) == 9, f"expected 9 distinct car renders, got {cycle_hashes}"
    assert cycle_report.get("garage_rotation_changed") is True, cycle_report

    flow_report = run_exe(exe, ["--smoke-flow", "--smoke-frames", "30"], flow_png)
    assert flow_report.get("flow_transitions") == ["garage", "track_select", "racing", "garage"], flow_report
    assert flow_report.get("flow_state") == "garage", flow_report
    assert flow_report.get("rally_car") == flow_report.get("garage_car") == "laferrari", flow_report
    assert flow_report.get("rally_stage") == "Azure Canyon", flow_report

    countdown_png = work / "01_countdown.png"
    stage1_png = work / "02_stage1_prism_coast.png"
    stage2_png = work / "03_stage2_azure_canyon.png"
    stage3_png = work / "04_stage3_skyway_coaster.png"
    ac_png = work / "05_stage1_ac.png"

    countdown_report = run_exe(exe, ["--stage", "1", "--seed", "7", "--smoke-frames", "20"], countdown_png)
    assert countdown_report["hud_kind"] == "rally", countdown_report
    assert countdown_report["hud_active"] is True, countdown_report
    assert countdown_report["rally_countdown"] is False, countdown_report
    assert countdown_report["rally_laps"] == 1 and countdown_report["rally_sector"] == 0, countdown_report
    assert countdown_report.get("rally_field_size") == 6, countdown_report

    drive_report = run_exe(exe, ["--stage", "1", "--seed", "7", "--smoke-frames", "240", "--smoke-rally-drive"], stage1_png)
    assert drive_report["hud_kind"] == "rally", drive_report
    assert drive_report["rally_countdown"] is True, drive_report
    assert drive_report["rally_peak_speed"] >= 125.0, drive_report
    assert drive_report["rally_drift_peak"] > 0.05, drive_report
    assert drive_report["rally_sector"] >= 1 or drive_report["rally_laps"] >= 2, drive_report
    assert drive_report.get("avg_frame_ms", 999.0) < 16.6, drive_report
    assert drive_report["sha256"] != countdown_report["sha256"], "frame hash did not advance"

    stage_drive_reports = {}
    for idx, tag, exp_name, exp_biome, exp_field, png_name in STAGE_SPECS[1:]:
        srep = run_exe(exe, ["--stage", str(idx), "--seed", "7", "--smoke-frames", "180", "--smoke-rally-drive"], work / png_name)
        assert srep["hud_kind"] == "rally", srep
        assert srep.get("rally_stage") == exp_name, srep
        assert srep.get("rally_biome") == exp_biome, srep
        assert srep.get("rally_field_size") == exp_field, srep
        assert srep["rally_peak_speed"] >= 115.0, srep
        assert srep.get("avg_frame_ms", 999.0) < 16.6, srep
        stage_drive_reports[tag] = srep

    ac_report = run_exe(exe, ["--stage", "1", "--seed", "7", "--backend", "ac", "--smoke-frames", "120", "--smoke-rally-drive"], ac_png)
    assert ac_report["backend"] == "ac", ac_report
    assert ac_report.get("avg_frame_ms", 999.0) < 16.6, ac_report

    # Mid-race pack capture for visual inspection
    midrace_png = work / "05b_midrace_pack.png"
    midrace_rep = run_exe(
        exe,
        ["--stage", "1", "--difficulty", "normal", "--seed", "7", "--smoke-frames", "160", "--smoke-rally-autopilot"],
        midrace_png,
    )
    assert midrace_rep["rally_countdown"] is True, midrace_rep

    # Grid slot randomization check across seeds 1..6
    seed_slots = []
    for seed in range(1, 7):
        srep = run_exe(exe, ["--stage", "1", "--seed", str(seed), "--smoke-frames", "10"], work / f"_seed_{seed}.png")
        slot = srep.get("rally_grid_slot")
        assert isinstance(slot, int) and 1 <= slot <= 6, srep
        seed_slots.append(slot)
    assert len(set(seed_slots)) >= 2, f"expected >=2 distinct grid slots across seeds 1..6, got {seed_slots}"

    # Easy difficulty full 3-lap autopilot across all 7 stages: must finish 1ST with 0 respawns!
    easy_reports = {}
    for idx, tag, _, _, _, _ in STAGE_SPECS:
        win_png = work / f"0{5 + idx}_{tag}_easy_podium.png"
        rep = run_exe(
            exe,
            ["--stage", str(idx), "--difficulty", "easy", "--seed", "7", "--smoke-frames", "12000", "--smoke-rally-autopilot"],
            win_png,
        )
        assert rep.get("rally_finished") is True, f"Easy Stage {idx} did not finish: {rep}"
        assert rep.get("rally_place") == 1, f"Easy Stage {idx} did not win 1ST: {rep}"
        assert rep.get("rally_respawns", 99) == 0, f"Easy Stage {idx} went offtrack: {rep}"
        assert rep.get("rally_min_up_y", 0.0) >= 0.70, f"Easy Stage {idx} unstable flip: {rep}"
        easy_reports[tag] = rep

    # Normal difficulty (--seed 7) full 3-lap autopilot across all 7 stages: front half + all AI finish in bounds + >=3% time spread!
    normal_reports = {}
    for idx, tag, _, _, field_sz, _ in STAGE_SPECS:
        res_png = work / f"1{idx}_{tag}_normal_results.png"
        rep = run_exe(
            exe,
            ["--stage", str(idx), "--difficulty", "normal", "--seed", "7", "--smoke-frames", "12000", "--smoke-rally-autopilot"],
            res_png,
        )
        assert rep.get("rally_finished") is True, f"Normal Stage {idx} did not finish: {rep}"
        assert rep.get("rally_respawns", 99) == 0, f"Normal Stage {idx} went offtrack: {rep}"
        assert rep.get("rally_min_up_y", 0.0) >= 0.70, f"Normal Stage {idx} unstable flip: {rep}"
        assert rep.get("rally_field_size") == field_sz, rep
        assert rep.get("rally_place", 99) <= field_sz // 2, f"Normal Stage {idx} not front half: {rep}"
        ai_rows = rep.get("rally_ai", [])
        assert len(ai_rows) == field_sz - 1, (idx, ai_rows)
        for ai in ai_rows:
            assert ai["finished"] is True, f"Normal Stage {idx} AI did not finish: {ai}"
            assert ai["max_abs_d"] <= ai["half_width"], f"Normal Stage {idx} AI offtrack: {ai}"
            assert ai["time"] is not None, ai
        times = [ai["time"] for ai in ai_rows] + [rep["rally_total_time"]]
        spread = (max(times) - min(times)) / min(times)
        assert spread >= 0.03, f"Normal Stage {idx} finish spread {spread:.4f} < 3%: {times}"
        normal_reports[tag] = rep

    summary = {
        "schema": "ag-examples.f1-rally-playable/6",
        "ok": True,
        "manifest": manifest_info,
        "garage": garage_report,
        "garage_cycle": cycle_report,
        "garage_flow": flow_report,
        "seed_slots_1_to_6": seed_slots,
        "countdown": countdown_report,
        "drive_stage1": drive_report,
        **{f"drive_{tag}": rep for tag, rep in stage_drive_reports.items()},
        "drive_ac": ac_report,
        "easy_wins": easy_reports,
        "normal_results": normal_reports,
        "seconds": round(perf_counter() - start, 3),
    }
    (work / "report.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    fps_list = [1000.0 / max(drive_report["avg_frame_ms"], 0.001)] + [
        1000.0 / max(stage_drive_reports[tag]["avg_frame_ms"], 0.001)
        for _, tag, _, _, _, _ in STAGE_SPECS[1:]
    ]
    easy_str = ", ".join(f"{easy_reports[tag]['rally_total_time']:.2f}s" for _, tag, _, _, _, _ in STAGE_SPECS)
    norm_str = ", ".join(
        f"P{normal_reports[tag]['rally_place']}/{field_sz} {normal_reports[tag]['rally_total_time']:.2f}s"
        for _, tag, _, _, field_sz, _ in STAGE_SPECS
    )
    fps_str = ", ".join(f"{fps:.1f}" for fps in fps_list)
    print(
        f"PASS F1.12 World Tour (7 Biome Circuits, 4..10 cars): "
        f"Garage=[9cars, {garage_report['avg_frame_ms']:.2f}ms/f, flow=OK] "
        f"Easy(1ST)=[{easy_str}] "
        f"Normal=[{norm_str}] "
        f"FPS=[{fps_str}] Slots={seed_slots} AC={1000.0 / max(ac_report['avg_frame_ms'], 0.001):.1f}fps ({summary['seconds']:.3f}s)"
    )


if __name__ == "__main__":
    main()
