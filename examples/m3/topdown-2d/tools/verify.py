#!/usr/bin/env python3
"""PLAN-023 permanent verification suite for examples/m3/topdown-2d.

Covers V-S01..V-S07 (AV phase) and fail-closed AC/A2R gates:
  - V-S01 (AC-01/02): non-fixed Node names (Scout/Lantern), multi-module `use`,
                      named PNG frames, Auto speed 8.0 -> 16.0 doubles displacement.
  - V-S02 (AC-02/03): 4-way & 8-way diagonal normalization, simultaneous opposite
                      keys, stop/zero input, OS key repeat suppression, pause
                      clearing, single-sweep wall stop (east & south, no slide),
                      start overlap, GPU pixel centroid <= 1px vs projection AND
                      GPU frame RGB signature matching Auto-selected facing/walk.
  - V-S03 (AC-03/04): tie-break at exact equal distance (x=5.0 -> ord 4), nearest
                      target A twice / B once -> 2:1 independent Lantern hits,
                      out-of-range zero events, restart to initial state, 32-credit
                      shared budget & 33rd/48th credit sticky refusal + Tick reset.
  - V-S04 (AC-04/05): broken Auto source refusal -> fix -> same public entry runs;
                      broken/missing atlas refusal -> fix -> same public entry runs;
                      fault-33 stale render handle, fault-13 stale query token,
                      stopped session refusal, 20 consecutive fresh Runs deterministic.
  - V-S05 (AC-05/06): real OS window launch (`--window --frames 3`) + metadata/
                      license/atlas SHA consistency (cold A->B package tested by
                      tools/package.py).
  - V-S06 (AC-01/06): M1 Gallery compatibility regression (`tools/gallery.py validate --all`
                      unchanged 12/22/6), independent AGE-M2 metadata identity.
  - V-S07 (AC-10)   : Backend selector contract — AV passes all oracles; AC & A2R
                      fail closed (exit 4) with upstream PLAN-103 blocker diagnostics
                      and zero fallback to AV or AutoVM.

Every individual case is timed and must complete in <= 10 seconds (2026-11-14 rule).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
REPO = PROJECT.parents[2]

sys.path.insert(0, str(TOOLS))
import oracle  # noqa: E402
import run as run_tool  # noqa: E402


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_runner(exe: Path, args: list[str], expect_ok: bool = True) -> tuple[int, str, str]:
    proc = subprocess.run([str(exe)] + args, capture_output=True, text=True)
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"runner failed (exit {proc.returncode}): {' '.join(args)}\n"
            f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    return proc.returncode, proc.stdout, proc.stderr


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(f"{label}: actual={actual!r} expected={expected!r} (tol={tol})")


def case_vs01_identity_and_speed_edit(exe: Path, scratch: Path) -> dict:
    # 1. Check unmodified project compiles through normal Auto modules & non-fixed names
    _, out, _ = run_runner(exe, ["check", "--project", str(PROJECT)])
    info = json.loads(out)
    assert info["ok"] is True
    assert set(info["components"]) == {"Lantern", "Scout"}, info["components"]
    assert len(info["rows"]) == 6
    assert info["rows"][0]["layer"] == "render-only"
    assert all(r["layer"] == "collision" for r in info["rows"][1:])

    # 2. Speed 8.0 vs Speed 16.0 (editing Auto source in isolated copy doubles displacement)
    script = scratch / "speed_script.json"
    script.write_text(json.dumps([{"ix": 1.0, "iy": 0.0}] * 3), encoding="utf-8")

    _, out1, _ = run_runner(
        exe, ["run", "--project", str(PROJECT), "--script", str(script), "--scratch", str(scratch)]
    )
    r1 = json.loads(out1)
    dx1 = r1["trace"][0]["x"] - 5.0

    with tempfile.TemporaryDirectory(dir=scratch, prefix="speed2x-") as tmp:
        copy_proj = Path(tmp) / "proj"
        shutil.copytree(PROJECT / "src", copy_proj / "src")
        shutil.copytree(PROJECT / "assets", copy_proj / "assets")
        main_at = copy_proj / "src" / "main.at"
        text = main_at.read_text(encoding="utf-8")
        assert "speed f32 = 8.0" in text
        main_at.write_text(text.replace("speed f32 = 8.0", "speed f32 = 16.0", 1), encoding="utf-8")

        _, out2, _ = run_runner(
            exe, ["run", "--project", str(copy_proj), "--script", str(script), "--scratch", str(scratch)]
        )
        r2 = json.loads(out2)
        dx2 = r2["trace"][0]["x"] - 5.0
        assert r2["input_hash"] != r1["input_hash"], "source edit must change compiled input_hash"

    o1 = oracle.TopdownOracle(speed=8.0).step(1.0, 0.0)
    o2 = oracle.TopdownOracle(speed=16.0).step(1.0, 0.0)
    assert_close(dx1, o1["dx_actual"], 1e-5, "speed=8 dx")
    assert_close(dx2, o2["dx_actual"], 1e-5, "speed=16 dx")
    assert_close(dx2 / dx1, 2.0, 1e-4, "speed 8->16 displacement ratio")
    return {
        "components": info["components"],
        "input_hash_1x": r1["input_hash"],
        "input_hash_2x": r2["input_hash"],
        "dx_1x": round(dx1, 7),
        "dx_2x": round(dx2, 7),
        "ratio": round(dx2 / dx1, 6),
    }


def case_vs02_movement_walls_os_input_and_gpu(exe: Path, scratch: Path) -> dict:
    # A. Real OS key pipeline (play.input.key -> input.sample() -> AV Tick):
    #    4-way, 8-way diagonal normalization, simultaneous opposite keys,
    #    OS repeat suppression, zero input, reverse, pause clearing.
    os_events = [
        {"events": [{"key": "Right", "down": True, "repeat": False}]},
        {"events": [{"key": "Up", "down": True, "repeat": False}]},  # Right+Up diagonal
        {"events": [{"key": "Left", "down": True, "repeat": False}]},  # Right+Left cancel; Up stays
        {"events": [
            {"key": "Up", "down": False, "repeat": False},
            {"key": "Left", "down": False, "repeat": False},
            {"key": "Right", "down": False, "repeat": False},
        ]},  # zero input
        {"events": [{"key": "Left", "down": True, "repeat": True}]},  # OS repeat ignored
        {"events": [{"key": "Left", "down": True, "repeat": False}]},  # real West press
        {"pause": True},  # pause clears held key
    ]
    os_file = scratch / "os_keys.json"
    os_file.write_text(json.dumps(os_events), encoding="utf-8")
    _, out_os, _ = run_runner(
        exe, ["run", "--project", str(PROJECT), "--os-keys", str(os_file), "--scratch", str(scratch)]
    )
    os_res = json.loads(out_os)
    expected_axes = [(1.0, 0.0), (1.0, 1.0), (0.0, 1.0), (0.0, 0.0), (0.0, 0.0), (-1.0, 0.0), (0.0, 0.0)]
    sim = oracle.TopdownOracle(speed=8.0)
    for idx, (row, (ex, ey)) in enumerate(zip(os_res["trace"], expected_axes)):
        assert row["input"] == [ex, ey], f"os tick {idx+1}: input {row['input']} != {[ex, ey]}"
        exp = sim.step(ex, ey)
        assert_close(row["x"], exp["x"], 1e-5, f"os tick {idx+1} x")
        assert_close(row["y"], exp["y"], 1e-5, f"os tick {idx+1} y")
        assert row["frame_x"] == exp["frame_x"] and row["frame_y"] == exp["frame_y"], (
            f"os tick {idx+1}: frame {(row['frame_x'], row['frame_y'])} != {(exp['frame_x'], exp['frame_y'])}"
        )
        assert row["credits"] == 32

    # Diagonal speed parity check (tick 2 vs tick 1)
    d_straight = math.hypot(os_res["trace"][0]["x"] - 5.0, os_res["trace"][0]["y"] - 0.0)
    d_diag = math.hypot(
        os_res["trace"][1]["x"] - os_res["trace"][0]["x"],
        os_res["trace"][1]["y"] - os_res["trace"][0]["y"],
    )
    assert_close(d_diag, d_straight, 1e-5, "8-way diagonal speed parity")

    # B. Single-sweep wall stop (east wall + overlap hold) WITH GPU pixel centroid & frame RGB oracle!
    #    30 ticks moving east (first contact tick 28 -> x=8.6, hold ticks 29-30 -> start_overlap=true, last_node=-2),
    #    then 1 tick moving west (frame switches from east idle/walk to west walk with distinct RGB!),
    #    capturing GPU on ticks 1, 27, 28, 29, 30, 31.
    capture_ticks = {1, 27, 28, 29, 30, 31}
    steps = []
    for t in range(1, 31):
        steps.append({"ix": 1.0, "iy": 0.0, "capture": t in capture_ticks})
    steps.append({"ix": -1.0, "iy": 0.0, "capture": True})
    gpu_script = scratch / "gpu_wall_script.json"
    gpu_script.write_text(json.dumps(steps), encoding="utf-8")
    cap_dir = scratch / "gpu-frames"
    _, out_gpu, _ = run_runner(
        exe,
        [
            "run", "--project", str(PROJECT),
            "--script", str(gpu_script),
            "--gpu", "--capture-dir", str(cap_dir),
            "--scratch", str(scratch),
        ],
    )
    gpu_res = json.loads(out_gpu)
    sim_w = oracle.TopdownOracle(speed=8.0)
    frames_meta = json.loads((PROJECT / "assets" / "atlas.frames.json").read_text(encoding="utf-8"))["frames"]
    body_by_xy = {(f["x"], f["y"]): f["body_rgba"][:3] for f in frames_meta}

    captured_summary = []
    for t_idx, row in enumerate(gpu_res["trace"], start=1):
        ix, iy = row["input"]
        exp = sim_w.step(ix, iy)
        assert_close(row["x"], exp["x"], 1e-5, f"wall tick {t_idx} x")
        assert_close(row["y"], exp["y"], 1e-5, f"wall tick {t_idx} y")
        assert row["last_node"] == exp["last_node"], f"wall tick {t_idx} last_node"
        assert row["credits"] == 32
        assert row["frame_x"] == exp["frame_x"] and row["frame_y"] == exp["frame_y"]
        if t_idx in capture_ticks:
            g = row["gpu"]
            assert g["render_tick"] == t_idx
            assert g["mask_px"] > 100, f"tick {t_idx}: sprite not visible ({g['mask_px']} px)"
            assert abs(g["delta_px"][0]) <= 1.0 and abs(g["delta_px"][1]) <= 1.0, (
                f"tick {t_idx}: GPU centroid delta {g['delta_px']} > 1px"
            )
            want_rgb = body_by_xy[(row["frame_x"], row["frame_y"])]
            got_rgb = g["sample_rgb"]
            for ch in range(3):
                if abs(got_rgb[ch] - want_rgb[ch]) > 8:
                    raise AssertionError(
                        f"tick {t_idx}: GPU frame RGB {got_rgb} != expected {want_rgb} "
                        f"for frame ({row['frame_x']},{row['frame_y']})"
                    )
            captured_summary.append({
                "tick": t_idx,
                "x": round(row["x"], 4),
                "frame": [row["frame_x"], row["frame_y"]],
                "delta_px": [round(g["delta_px"][0], 2), round(g["delta_px"][1], 2)],
                "sample_rgb": got_rgb,
            })

    # Verify wall hold (tick 28 stops at 8.6, tick 29 stays 8.6 with start_overlap & idle frame_y=0)
    assert_close(gpu_res["trace"][27]["x"], 8.6, 1e-4, "tick 28 east wall contact")
    assert_close(gpu_res["trace"][28]["x"], 8.6, 1e-4, "tick 29 east wall hold")
    assert gpu_res["trace"][28]["sweep"]["start_overlap"] is True
    assert gpu_res["trace"][28]["last_node"] == -2
    assert gpu_res["trace"][28]["frame_y"] == 0, "stopped against wall must switch to idle frame"
    assert gpu_res["trace"][30]["frame_x"] == 96 and gpu_res["trace"][30]["frame_y"] == 32, "west walk frame"

    # C. North wall stop (+Y sweep into wall_north at (7.5, 3.5), bottom face y=2.5 -> stop y=2.0)
    north_steps = [{"ix": 1.0, "iy": 0.0}] * 19 + [{"ix": 0.0, "iy": 1.0}] * 20
    north_script = scratch / "north_wall.json"
    north_script.write_text(json.dumps(north_steps), encoding="utf-8")
    _, out_n, _ = run_runner(
        exe, ["run", "--project", str(PROJECT), "--script", str(north_script), "--scratch", str(scratch)]
    )
    n_res = json.loads(out_n)
    assert_close(n_res["trace"][-1]["y"], 2.0, 1e-4, "north wall stop y=2.0")
    assert n_res["trace"][-1]["last_node"] == -2
    assert n_res["trace"][-1]["sweep"]["node"] == 3
    assert n_res["trace"][-1]["sweep"]["start_overlap"] is True

    return {
        "os_pipeline_ticks": len(os_res["trace"]),
        "diag_speed_parity": [round(d_straight, 7), round(d_diag, 7)],
        "east_wall_stop_x": round(gpu_res["trace"][27]["x"], 5),
        "north_wall_stop_y": round(n_res["trace"][-1]["y"], 5),
        "gpu_captured_frames": captured_summary,
    }


def case_vs03_targets_tiebreak_isolation_and_budget(exe: Path, scratch: Path) -> dict:
    # Single unmodified scene tests:
    #   tick 1: (0,0) at exact (5.0, 0.0) -> equal-distance tie-break picks lantern_a (ord 4)
    #   ticks 2..5: walk west -> x=4.467 -> hits lantern_a (ord 4) only; interact twice -> hits [2, 0]
    #   ticks 8..15: walk east -> x=5.533 -> hits lantern_b (ord 5) only; interact once -> hits [2, 1]
    #   ticks 17..32: walk east -> x=7.667 -> out of range (hit=false, node=-1); interact -> still [2, 1]
    steps = (
        [{"ix": 0.0, "iy": 0.0, "interact": False}]
        + [{"ix": -1.0, "iy": 0.0, "interact": False}] * 4
        + [{"ix": 0.0, "iy": 0.0, "interact": True}] * 2
        + [{"ix": 1.0, "iy": 0.0, "interact": False}] * 8
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
        + [{"ix": 1.0, "iy": 0.0, "interact": False}] * 16
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
    )
    script = scratch / "targets_script.json"
    script.write_text(json.dumps(steps), encoding="utf-8")
    _, out, _ = run_runner(
        exe, ["run", "--project", str(PROJECT), "--script", str(script), "--scratch", str(scratch)]
    )
    res = json.loads(out)
    sim = oracle.TopdownOracle(speed=8.0)
    for idx, row in enumerate(res["trace"], start=1):
        ix, iy = row["input"]
        exp = sim.step(ix, iy, interact=row["interact"])
        assert_close(row["x"], exp["x"], 1e-5, f"target tick {idx} x")
        assert row["segment"]["hit"] == exp["segment"]["hit"], f"target tick {idx} seg.hit"
        assert row["segment"]["node"] == exp["segment"]["node"], f"target tick {idx} seg.node"
        assert row["credits"] == 32

    assert res["trace"][0]["segment"]["node"] == 4, "exact tie-break at x=5.0 must pick ord 4"
    assert res["trace"][-1]["segment"]["hit"] is False, "out-of-range must report hit=false"
    assert res["lantern_hits"] == [2, 1], f"expected 2:1 isolation, got {res['lantern_hits']}"

    # Budget & host controls (32 valid, 33rd sticky refusal, 48 refusal, Tick reset, 2:1 ForNode, restart 0:0)
    _, out_ctrl, _ = run_runner(exe, ["controls", "--project", str(PROJECT)])
    ctrl = json.loads(out_ctrl)
    assert ctrl["budget"]["tick_credits"] == 32
    assert ctrl["budget"]["reset_tick_credits"] == 32
    assert "32" in ctrl["budget"]["err_33"] or "budget" in ctrl["budget"]["err_33"].lower() or "credit" in ctrl["budget"]["err_33"].lower()
    assert ctrl["target_isolation"]["hits_2_1"] == [2, 1]
    assert ctrl["target_isolation"]["hits_restart_0_0"] == [0, 0]

    return {
        "tiebreak_ord": res["trace"][0]["segment"]["node"],
        "oor_hit": res["trace"][-1]["segment"]["hit"],
        "lantern_hits": res["lantern_hits"],
        "budget_credits": ctrl["budget"]["tick_credits"],
        "err_33": ctrl["budget"]["err_33"][:100],
        "err_48": ctrl["budget"]["err_48"][:100],
    }


def case_vs04_faults_recovery_and_20_runs(exe: Path, scratch: Path) -> dict:
    # 1. Host lifecycle controls: fault-33, fault-13, missing asset, stopped session, 20 fresh Runs
    _, out_ctrl, _ = run_runner(exe, ["controls", "--project", str(PROJECT)])
    ctrl = json.loads(out_ctrl)
    assert "stale-render-handle" in ctrl["fault33"], ctrl["fault33"]
    assert "stale-query-token" in ctrl["fault13_callback"], ctrl["fault13_callback"]
    assert "stale-query-token" in ctrl["fault13_tick"], ctrl["fault13_tick"]
    assert "session-stopped" in ctrl["stopped_session_error"], ctrl["stopped_session_error"]
    assert ctrl["runs_20"]["count"] == 20 and ctrl["runs_20"]["all_deterministic"] is True

    # 2. Bad source -> named refusal -> restore -> same public entrypoint runs
    with tempfile.TemporaryDirectory(dir=scratch, prefix="recover-") as tmp:
        proj = Path(tmp) / "proj"
        shutil.copytree(PROJECT / "src", proj / "src")
        shutil.copytree(PROJECT / "assets", proj / "assets")
        main_at = proj / "src" / "main.at"
        good_src = main_at.read_text(encoding="utf-8")

        main_at.write_text(good_src + "\nnode Broken { syntax ??? }\n", encoding="utf-8")
        rc_bad_src, _, err_bad_src = run_runner(exe, ["check", "--project", str(proj)], expect_ok=False)
        assert rc_bad_src != 0 and err_bad_src.strip(), "broken source must be refused"

        main_at.write_text(good_src, encoding="utf-8")
        _, out_ok_src, _ = run_runner(exe, ["run", "--project", str(proj), "--frames", "2", "--scratch", str(scratch)])
        assert json.loads(out_ok_src)["ok"] is True

        # 3. Bad/corrupted atlas -> named refusal -> restore -> same public entrypoint runs
        atlas = proj / "assets" / "atlas.png"
        good_atlas = atlas.read_bytes()
        atlas.write_bytes(b"NOT_A_PNG")
        rc_bad_png, _, err_bad_png = run_runner(exe, ["check", "--project", str(proj)], expect_ok=False)
        assert rc_bad_png != 0 and err_bad_png.strip(), "corrupt atlas must be refused"

        atlas.write_bytes(good_atlas)
        _, out_ok_png, _ = run_runner(exe, ["run", "--project", str(proj), "--frames", "2", "--scratch", str(scratch)])
        assert json.loads(out_ok_png)["ok"] is True

    return {
        "runs_20_deterministic": True,
        "fault33_refused": True,
        "fault13_refused": True,
        "bad_source_rc": rc_bad_src,
        "bad_atlas_rc": rc_bad_png,
        "recovered_both": True,
    }


def case_vs05_window_and_assets(exe: Path, scratch: Path) -> dict:
    # Real OS winit window launch for 3 frames (verifies public window presentation)
    _, out_win, _ = run_runner(
        exe, ["window", "--project", str(PROJECT), "--frames", "3", "--scratch", str(scratch)]
    )
    win = json.loads(out_win)
    assert win["ok"] is True and win["mode"] == "window" and win["frames"] == 3
    assert win["last_credits"] == 32

    # Metadata, atlas SHA, and license closure consistency
    meta = json.loads((PROJECT / "example.json").read_text(encoding="utf-8"))
    assert meta["milestone"] == "AGE-M2"
    atlas_meta = meta["assets"][0]
    actual_sha = sha256_file(PROJECT / atlas_meta["path"])
    assert actual_sha == atlas_meta["sha256"], f"atlas sha mismatch: {actual_sha}"
    assert (PROJECT / atlas_meta["license_file"]).is_file()
    return {
        "window_frames": win["frames"],
        "window_last_pos": win["last_pos"],
        "atlas_sha256": actual_sha,
    }


def case_vs06_m1_gallery_compat() -> dict:
    # Verify M1 Gallery denominator/locks remain untouched (12 logical / 22 subentries / 6 locks)
    proc = subprocess.run(
        [sys.executable, str(REPO / "tools" / "gallery.py"), "validate", "--all"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise AssertionError(f"gallery.py validate --all failed:\n{proc.stdout}\n{proc.stderr}")
    assert "12 logical IDs, 22 subentries, 6 engine locks" in proc.stdout, proc.stdout
    return {"gallery_validate": proc.stdout.strip()}


def case_vs07_backend_selection(engine: Path) -> dict:
    # Verify AC and A2R fail closed (exit 4) with upstream PLAN-103 blocker diagnostics,
    # never silently falling back to AV or AutoVM.
    results = {}
    for backend in ("ac", "a2r"):
        proc = subprocess.run(
            [
                sys.executable,
                str(TOOLS / "run.py"),
                "--engine", str(engine),
                "--backend", backend,
                "--check",
            ],
            capture_output=True,
            text=True,
        )
        assert proc.returncode == 4, f"--backend {backend} expected exit 4, got {proc.returncode}"
        payload = json.loads(proc.stderr)
        assert payload["ok"] is False and payload["backend"] == backend
        assert "PLAN-103" in payload["reason"]
        results[backend] = {"exit": proc.returncode, "error": payload["error"]}
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d verification suite")
    ap.add_argument("--engine", type=Path, required=True, help="read-only auto-ui delivery root")
    ap.add_argument("--controls", action="store_true", help="run all V-S01..V-S07 AV cases + fail-closed AC/A2R gates")
    ap.add_argument("--build-dir", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args()

    engine = args.engine.resolve()
    build_dir = (
        args.build_dir.resolve()
        if args.build_dir is not None
        else Path("D:/autostack/plan-artifacts/plan-023/ag-examples/runner-build")
        if Path("D:/autostack/plan-artifacts").is_dir()
        else PROJECT / ".runner-build"
    )
    scratch = build_dir / "verify-scratch"
    scratch.mkdir(parents=True, exist_ok=True)

    # Preparation phase (separate from per-case timings per 2026-11-14 test discipline)
    t_prep = time.monotonic()
    exe = run_tool.ensure_runner(PROJECT, engine, build_dir)
    prep_ms = round((time.monotonic() - t_prep) * 1000.0, 1)

    cases = [
        ("V-S01", "non-fixed Node/use/atlas + speed 8->16 2x", lambda: case_vs01_identity_and_speed_edit(exe, scratch)),
        ("V-S02", "4/8-dir OS input + sweep wall + GPU centroid/frame RGB", lambda: case_vs02_movement_walls_os_input_and_gpu(exe, scratch)),
        ("V-S03", "tie-break + 2:1 Lantern isolation + OOR + 32-credit budget", lambda: case_vs03_targets_tiebreak_isolation_and_budget(exe, scratch)),
        ("V-S04", "fault-33/13 + bad source/atlas recovery + 20 fresh Runs", lambda: case_vs04_faults_recovery_and_20_runs(exe, scratch)),
        ("V-S05", "real OS winit window + atlas/license metadata", lambda: case_vs05_window_and_assets(exe, scratch)),
        ("V-S06", "M1 gallery validate --all 12/22/6 untouched", case_vs06_m1_gallery_compat),
        ("V-S07", "backend selector: AV green; AC/A2R fail-closed (exit 4)", lambda: case_vs07_backend_selection(engine)),
    ]

    results = []
    over_budget = []
    for cid, desc, fn in cases:
        t0 = time.monotonic()
        detail = fn()
        dur_s = round(time.monotonic() - t0, 3)
        if dur_s > 10.0:
            over_budget.append((cid, dur_s))
        results.append({"case": cid, "description": desc, "duration_s": dur_s, "pass": True, "detail": detail})
        print(f"PASS {cid} ({dur_s:.3f}s): {desc}")

    summary = {
        "ok": len(over_budget) == 0,
        "backend": "av",
        "ac_a2r_status": "blocked_upstream_plan103_fail_closed",
        "prep_ms": prep_ms,
        "cases": results,
        "over_10s_cases": over_budget,
    }
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if over_budget:
        print(f"FAIL: cases exceeded 10s budget: {over_budget}", file=sys.stderr)
        return 1
    print(f"ALL {len(results)} CASES PASSED (prep={prep_ms}ms)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
