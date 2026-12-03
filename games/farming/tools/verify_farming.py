#!/usr/bin/env python3
"""Permanent single-entry verifier for games/farming (PLAN-029).

Design & Cost Discipline:
  - `--prepare-only`: compiles runner (if needed) and prepares AC/A2R prebuilt
    modules (including 2x source-edit scratch fixtures) under `--out`.
  - `--controls`: executes ZERO compilation. Runs every verification case
    against prepared artifacts; every individual case must finish in <= 10.0s.

Usage:
  python games/farming/tools/verify_farming.py --prepare-only --out <scope> \\
      --engine <auto-ui> --ace-text-runtime-lib <lib>
  python games/farming/tools/verify_farming.py --backend all --controls --out <scope>
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import stat
import subprocess
import sys
import time
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parents[1]
REPO = GAME_DIR.parents[1]
sys.path.insert(0, str(GAME_DIR / "tools"))

from oracle import DEFAULT_DT, FarmingOracle  # noqa: E402

DEFAULT_ENGINE = Path("D:/autostack/plan-artifacts/plan-029/ag-examples/engine/auto-ui")
DEFAULT_AC_LIB = Path(
    "D:/autostack/plan-artifacts/plan-029/ag-examples/rt-target/runtime-dev/ac_text_runtime.lib"
)
MAX_CASE_SECS = 10.0


def run_cmd(cmd: list[str], env: dict[str, str], timeout: float = 120.0) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(REPO),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def runner_env(engine: Path, ac_lib: Path | None) -> dict[str, str]:
    env = os.environ.copy()
    env["RUSTC_WRAPPER"] = ""
    env["AUTOGFX_ENGINE_ROOT"] = str(engine.resolve())
    if ac_lib is not None:
        env["ACE_TEXT_RUNTIME_LIB"] = str(ac_lib.resolve())
    return env


def parse_last_json(stdout: str) -> dict:
    idx = stdout.find("{")
    if idx < 0:
        raise RuntimeError(f"expected JSON in stdout, got:\n{stdout[:500]}")
    return json.loads(stdout[idx:])


def write_json(path: Path, obj) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=2), encoding="utf-8")
    return path


def copy_project(dst: Path) -> Path:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    for sub in ("src", "assets"):
        shutil.copytree(GAME_DIR / sub, dst / sub)
    shutil.copy2(GAME_DIR / "game.json", dst / "game.json")
    return dst


def make_source_edit_projects(out: Path) -> tuple[Path, Path]:
    p_speed = copy_project(out / "fixtures" / "proj_speed2x")
    farmer_at = p_speed / "src" / "farmer.at"
    txt = farmer_at.read_text(encoding="utf-8")
    assert "speed f32 = 4.0" in txt, "expected `speed f32 = 4.0` in farmer.at"
    farmer_at.write_text(txt.replace("speed f32 = 4.0", "speed f32 = 8.0", 1), encoding="utf-8")

    p_grow = copy_project(out / "fixtures" / "proj_grow2x")
    farm_at = p_grow / "src" / "farm.at"
    txt_g = farm_at.read_text(encoding="utf-8")
    assert "return 30.0" in txt_g, "expected `return 30.0` in farm.at"
    farm_at.write_text(txt_g.replace("return 30.0", "return 15.0", 1), encoding="utf-8")
    return p_speed, p_grow


def prepare_all(
    out: Path,
    engine: Path,
    ac_lib: Path,
    runner_bin: Path | None,
) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    build_dir = out / "runner-build"
    env = runner_env(engine, ac_lib)
    t0 = time.perf_counter()

    if runner_bin is None or not runner_bin.exists():
        # Build runner using run.py helper
        cmd = [
            sys.executable,
            str(GAME_DIR / "tools" / "run.py"),
            "--engine",
            str(engine),
            "--build-dir",
            str(build_dir),
            "--scratch",
            str(out / "scratch"),
            "--backend",
            "av",
            "--rebuild-runner",
            "--check",
        ]
        rc, so, se = run_cmd(cmd, env, timeout=300.0)
        if rc != 0:
            raise RuntimeError(f"runner build failed:\n{so}\n{se}")
        runner_bin = build_dir / "target" / "release" / "age-farming-runner.exe"

    if not runner_bin.exists():
        raise FileNotFoundError(f"runner binary missing: {runner_bin}")

    p_speed, p_grow = make_source_edit_projects(out)
    prebuilt_main = out / "prebuilt" / "main"
    prebuilt_speed = out / "prebuilt" / "speed2x"
    prebuilt_grow = out / "prebuilt" / "grow2x"

    for label, proj, pdir in (
        ("main", GAME_DIR, prebuilt_main),
        ("speed2x", p_speed, prebuilt_speed),
        ("grow2x", p_grow, prebuilt_grow),
    ):
        for be in ("ac", "a2r"):
            rc, so, se = run_cmd(
                [
                    str(runner_bin),
                    "prepare",
                    "--backend",
                    be,
                    "--project",
                    str(proj),
                    "--out",
                    str(pdir),
                ],
                env,
                timeout=180.0,
            )
            if rc != 0:
                raise RuntimeError(f"prepare {label}/{be} failed:\n{so}\n{se}")

    manifest = {
        "runner_bin": str(runner_bin.resolve()),
        "engine": str(engine.resolve()),
        "ac_lib": str(ac_lib.resolve()),
        "projects": {
            "main": str(GAME_DIR.resolve()),
            "speed2x": str(p_speed.resolve()),
            "grow2x": str(p_grow.resolve()),
        },
        "prebuilt": {
            "main": str(prebuilt_main.resolve()),
            "speed2x": str(prebuilt_speed.resolve()),
            "grow2x": str(prebuilt_grow.resolve()),
        },
        "prepare_s": round(time.perf_counter() - t0, 3),
    }
    write_json(out / "prepare-manifest.json", manifest)
    return manifest


def invoke_runner(
    runner_bin: Path,
    env: dict[str, str],
    args: list[str],
    timeout: float = MAX_CASE_SECS,
) -> dict:
    rc, so, se = run_cmd([str(runner_bin), *args], env, timeout=timeout)
    if rc != 0:
        raise RuntimeError(f"runner {' '.join(args)} failed (rc={rc}):\n{so}\n{se}")
    return parse_last_json(so)


def backend_flags(be: str, project: Path, prebuilt: Path | None) -> list[str]:
    flags = ["--backend", be, "--project", str(project)]
    if be in ("ac", "a2r"):
        assert prebuilt is not None
        flags += ["--prebuilt", str(prebuilt)]
    return flags


def assert_close(a: float, b: float, eps: float = 1e-4, label: str = "") -> None:
    if abs(a - b) > eps:
        raise AssertionError(f"{label}: {a} != {b} (eps={eps})")


def assert_trace_matches_oracle(trace: list[dict], script: list[dict], oracle: FarmingOracle) -> None:
    ticks = [t for t in trace if "tick" in t]
    tick_steps = [
        s
        for s in script
        if s.get("op", "tick") == "tick"
    ]
    assert len(ticks) == len(tick_steps), f"trace len {len(ticks)} != steps {len(tick_steps)}"
    for idx, (got, step) in enumerate(zip(ticks, tick_steps)):
        dt = step.get("dt", DEFAULT_DT)
        if dt == "nan":
            dt_v = float("nan")
        elif dt == "inf":
            dt_v = float("inf")
        elif dt == "-inf":
            dt_v = float("-inf")
        else:
            dt_v = float(dt)
        exp = oracle.step(
            ix=float(step.get("ix", 0.0)),
            iy=float(step.get("iy", 0.0)),
            pressed=bool(step.get("pressed", False)),
            dt=dt_v,
            paused=bool(step.get("pause", False)),
            explicit_interact=step.get("interact"),
        )
        st = got["state"]
        for k in ("seed", "harvested", "phase_a", "phase_b", "facing", "hud_tens", "hud_ones"):
            assert st[k] == exp[k], f"tick {idx+1} {k}: got {st[k]} != exp {exp[k]}"
        assert_close(st["player_pos"][0], exp["x"], eps=1e-4, label=f"tick {idx+1} x")
        assert_close(st["player_pos"][1], exp["y"], eps=1e-4, label=f"tick {idx+1} y")
        for k in ("age_a", "age_b"):
            assert_close(st[k], exp[k], eps=1e-4, label=f"tick {idx+1} {k}")


def case_check(
    runner_bin: Path, env: dict[str, str], be: str, prebuilt: Path
) -> dict:
    bf = backend_flags(be, GAME_DIR, prebuilt)
    chk = invoke_runner(runner_bin, env, ["check", *bf])
    assert chk["ok"] is True
    assert chk["backend"] == be
    assert chk["atlas_bytes"] == 1192
    if be == "av":
        assert chk["language_refusals"]["stale_token_refused"] is True
    else:
        assert chk["products_dir"] and chk["identity_kind"] == "module sha256"
    return {"identity": chk["input_hash"], "atlas_sha256": chk["atlas_sha256"]}


def case_controls(
    runner_bin: Path, env: dict[str, str], be: str, prebuilt: Path
) -> dict:
    bf = backend_flags(be, GAME_DIR, prebuilt)
    ctrl = invoke_runner(runner_bin, env, ["controls", *bf])
    assert ctrl["ok"] is True
    assert ctrl["budget"]["tripped"] is True
    assert ctrl["runs_20"]["all_deterministic"] is True
    return {"ok": True}


def case_move_and_gpu(
    runner_bin: Path, env: dict[str, str], be: str, prebuilt: Path, out: Path
) -> dict:
    bf = backend_flags(be, GAME_DIR, prebuilt)
    # 1. Courtyard walk + GPU frame centroid/RGB + full-floor non-blocking (ground row 0)
    raw_steps = (
        [{"ix": 0.0, "iy": 1.0} for _ in range(15)]  # move north 1.0 unit across ground -> y~3.0
        + [{"ix": 1.0, "iy": 0.0} for _ in range(10)]  # move east
        + [{"ix": 0.707, "iy": 0.707} for _ in range(5)]  # diagonal
    )
    script = [
        {**st, "capture": (i in (14, 29))}
        for i, st in enumerate(raw_steps)
    ]
    spath = write_json(out / f"scripts/{be}_move.json", script)
    cap = out / f"captures/{be}_move"
    res = invoke_runner(
        runner_bin,
        env,
        [
            "run",
            *bf,
            "--script",
            str(spath),
            "--gpu",
            "--capture-dir",
            str(cap),
            "--scratch",
            str(out / "scratch"),
        ],
    )
    assert_trace_matches_oracle(res["trace"], script, FarmingOracle())
    last_gpu = res["trace"][-1]["gpu"]
    dx, dy = last_gpu["delta_px"]
    assert abs(dx) <= 1.0 and abs(dy) <= 1.0, f"centroid drift: {last_gpu}"
    assert last_gpu["mask_px"] > 0 and any(c > 0 for c in last_gpu["sample_rgb"]), f"bad rgb: {last_gpu}"
    assert (cap / "frame-030.png").exists()

    # 2. D-04/D-07 wall & corner containment (dedicated sub-runs)
    wall_s = write_json(out / f"scripts/{be}_wall_s.json", [{"ix": 0.0, "iy": -1.0} for _ in range(30)])
    res_ws = invoke_runner(runner_bin, env, ["run", *bf, "--script", str(wall_s)])
    assert_trace_matches_oracle(res_ws["trace"], json.loads(wall_s.read_text()), FarmingOracle())
    assert res_ws["final_state"]["player_pos"][1] >= 0.899

    wall_w = write_json(out / f"scripts/{be}_wall_w.json", [{"ix": -1.0, "iy": 0.0} for _ in range(30)])
    res_ww = invoke_runner(runner_bin, env, ["run", *bf, "--script", str(wall_w)])
    assert_trace_matches_oracle(res_ww["trace"], json.loads(wall_w.read_text()), FarmingOracle())
    assert res_ww["final_state"]["player_pos"][0] >= 0.899

    # 3. Wrong-field negative control: walk to (2,5) facing East instead of North -> Space does NOT plant
    wrong_face = (
        [{"ix": 0.0, "iy": 1.0} for _ in range(45)]
        + [{"ix": 1.0, "iy": 0.0}]
        + [{"ix": 0.0, "iy": 0.0, "pressed": True}]
    )
    wf_path = write_json(out / f"scripts/{be}_wrong_face.json", wrong_face)
    res_wf = invoke_runner(runner_bin, env, ["run", *bf, "--script", str(wf_path)])
    assert res_wf["final_state"]["phase_a"] == 0
    assert res_wf["final_state"]["seed"] == 2
    return {"delta_px": last_gpu["delta_px"], "final_pos": res["final_state"]["player_pos"]}


def build_gameplay_script() -> list[dict]:
    # Walk from (2.0, 2.0) north to (2.0, ~5.0) facing North (field_a at 2,6)
    s: list[dict] = [{"ix": 0.0, "iy": 1.0} for _ in range(45)]
    # Plant field_a, hold Space 4 more ticks (edge latch must fire once!)
    s.append({"ix": 0.0, "iy": 0.0, "pressed": True})
    s.extend([{"ix": 0.0, "iy": 0.0, "pressed": True} for _ in range(4)])
    s.append({"ix": 0.0, "iy": 0.0, "pressed": False})
    # Grow field_a 60s (120 ticks * 0.5s) -> phase_a == 3
    s.extend([{"ix": 0.0, "iy": 0.0, "dt": 0.5} for _ in range(120)])
    # Harvest field_a
    s.append({"ix": 0.0, "iy": 0.0, "pressed": True})
    s.append({"ix": 0.0, "iy": 0.0, "pressed": False})
    # Walk East past fields, North to y~7.0, West toward field_b (2.0, 7.0)
    s.extend([{"ix": 1.0, "iy": 0.0} for _ in range(20)])  # x ~ 3.33
    s.extend([{"ix": 0.0, "iy": 1.0} for _ in range(30)])  # y ~ 7.0
    s.extend([{"ix": -1.0, "iy": 0.0} for _ in range(8)])  # x ~ 2.9+, facing West toward field_b
    # Plant field_b, grow 60s, harvest field_b
    s.append({"ix": 0.0, "iy": 0.0, "pressed": True})
    s.append({"ix": 0.0, "iy": 0.0, "pressed": False})
    s.extend([{"ix": 0.0, "iy": 0.0, "dt": 0.5} for _ in range(120)])
    s.append({"ix": 0.0, "iy": 0.0, "pressed": True})
    s.append({"ix": 0.0, "iy": 0.0, "pressed": False})
    return s


def case_rules_and_edge(
    runner_bin: Path, env: dict[str, str], be: str, prebuilt: Path, out: Path
) -> dict:
    bf = backend_flags(be, GAME_DIR, prebuilt)
    script = build_gameplay_script()
    spath = write_json(out / f"scripts/{be}_gameplay.json", script)
    res = invoke_runner(runner_bin, env, ["run", *bf, "--script", str(spath)])
    assert_trace_matches_oracle(res["trace"], script, FarmingOracle())
    st = res["final_state"]
    assert st["seed"] == 0 and st["harvested"] == 2
    assert st["phase_a"] == 0 and st["phase_b"] == 0

    # Bad dt (nan, inf, -inf, -0.1, 1.5), seeds=0 refusal, and harvested=99 cap
    edge_script = [
        {"ix": 0.0, "iy": 1.0} for _ in range(45)
    ] + [
        {"ix": 0.0, "iy": 0.0, "pressed": True},
        {"ix": 0.0, "iy": 0.0, "pressed": False},
        {"ix": 0.0, "iy": 0.0, "dt": "nan"},
        {"ix": 0.0, "iy": 0.0, "dt": "inf"},
        {"ix": 0.0, "iy": 0.0, "dt": "-inf"},
        {"ix": 0.0, "iy": 0.0, "dt": -0.1},
        {"ix": 0.0, "iy": 0.0, "dt": 1.5},
        # Now test harvested=99 cap fixture
        {
            "op": "load_candidate",
            "candidate": {
                "version": 1,
                "seed": 1,
                "harvested": 99,
                "phase_a": 3,
                "age_a": 0.0,
                "phase_b": 0,
                "age_b": 0.0,
                "player_pos": [2.0, 5.0],
            },
        },
        {"ix": 0.0, "iy": 0.0, "pressed": True},  # tries to harvest -> capped at 99 (-2)
        {"ix": 0.0, "iy": 0.0, "pressed": False},
    ]
    epath = write_json(out / f"scripts/{be}_edge.json", edge_script)
    eres = invoke_runner(runner_bin, env, ["run", *bf, "--script", str(epath)])
    # Check bad dt did not drift age_a beyond tick 46 (release tick) and set last_status == -5
    baseline_age = eres["trace"][46]["state"]["age_a"]
    bad_dt_ticks = eres["trace"][47:52]
    for bt in bad_dt_ticks:
        assert bt["state"]["age_a"] == baseline_age, f"bad dt drifted age_a: {bt}"
        assert bt["state"]["last_status"] == -5, f"bad dt did not set status -5: {bt}"
    assert eres["final_state"]["harvested"] == 99
    assert eres["final_state"]["phase_a"] == 3
    assert eres["trace"][-2]["state"]["last_status"] == -4

    # Save trace for cross-backend parity
    write_json(out / f"traces/{be}_gameplay.json", res["trace"])
    return {"final_harvested": st["harvested"], "cap99_status": eres["final_state"]["last_status"]}


def case_save_roundtrip_and_refusals(
    runner_bin: Path, env: dict[str, str], be: str, prebuilt: Path, out: Path
) -> dict:
    bf = backend_flags(be, GAME_DIR, prebuilt)
    save_file = out / f"saves/{be}_save.json"
    if save_file.exists():
        save_file.chmod(stat.S_IWRITE)
        save_file.unlink()

    # Phase 1: plant & grow partially, save, reset, load -> exact match
    s1 = (
        [{"ix": 0.0, "iy": 1.0} for _ in range(45)]
        + [{"ix": 0.0, "iy": 0.0, "pressed": True}, {"ix": 0.0, "iy": 0.0, "pressed": False, "dt": 0.0}]
        + [{"ix": 0.0, "iy": 0.0, "dt": 0.5} for _ in range(25)]  # age_a = 12.5, phase_a = 1
        + [
            {"op": "save"},
            {"op": "reset"},
            {"op": "load"},
            # Corrupt candidate refusals must preserve live state
            {
                "op": "load_candidate",
                "expect_error": True,
                "candidate": {
                    "version": 2,
                    "seed": 1,
                    "harvested": 0,
                    "phase_a": 0,
                    "age_a": 0.0,
                    "phase_b": 0,
                    "age_b": 0.0,
                    "player_pos": [2.0, 2.0],
                },
            },
            {
                "op": "load_candidate",
                "expect_error": True,
                "candidate": {
                    "version": 1,
                    "seed": 100,
                    "harvested": 0,
                    "phase_a": 0,
                    "age_a": 0.0,
                    "phase_b": 0,
                    "age_b": 0.0,
                    "player_pos": [2.0, 2.0],
                },
            },
            {
                "op": "load_candidate",
                "expect_error": True,
                "candidate": {
                    "version": 1,
                    "seed": 1,
                    "harvested": 0,
                    "phase_a": 1,
                    "age_a": 30.0,
                    "phase_b": 0,
                    "age_b": 0.0,
                    "player_pos": [2.0, 2.0],
                },
            },
            {
                "op": "load_candidate",
                "expect_error": True,
                "candidate": {
                    "version": 1,
                    "seed": 1,
                    "harvested": 0,
                    "phase_a": 0,
                    "age_a": 0.0,
                    "phase_b": 0,
                    "age_b": 0.0,
                    "player_pos": [2.0, 6.0],
                },
            },
        ]
    )
    sp = write_json(out / f"scripts/{be}_save.json", s1)
    r1 = invoke_runner(
        runner_bin, env, ["run", *bf, "--script", str(sp), "--save-path", str(save_file)]
    )
    st = r1["final_state"]
    assert st["phase_a"] == 1 and abs(st["age_a"] - 12.5) < 1e-4 and st["seed"] == 1

    # Corrupt file on disk -> load must refuse cleanly without crashing
    saved_bytes = save_file.read_bytes()
    save_file.write_text("{corrupt", encoding="utf-8")
    s_bad = write_json(out / f"scripts/{be}_save_corrupt.json", [{"op": "load", "expect_error": True}])
    r_bad = invoke_runner(
        runner_bin, env, ["run", *bf, "--script", str(s_bad), "--save-path", str(save_file)]
    )
    assert r_bad["save_events"][0]["ok"] is False

    # Restore valid file & verify no leftover .tmp
    save_file.write_bytes(saved_bytes)
    assert not save_file.with_suffix(".json.tmp").exists()
    s_ok = write_json(out / f"scripts/{be}_save_ok.json", [{"op": "load"}])
    r_ok = invoke_runner(
        runner_bin, env, ["run", *bf, "--script", str(s_ok), "--save-path", str(save_file)]
    )
    assert r_ok["final_state"]["phase_a"] == 1
    assert abs(r_ok["final_state"]["age_a"] - 12.5) < 1e-4
    return {"save_sha256": r1["save_events"][0]["sha256"]}


def case_source_edits_and_audit(
    runner_bin: Path, env: dict[str, str], be: str, manifest: dict, out: Path
) -> dict:
    # 1. Zero gameplay logic audit of runner/src/*.rs
    runner_src = GAME_DIR / "runner" / "src"
    for rs in runner_src.glob("*.rs"):
        txt = rs.read_text(encoding="utf-8")
        for forbidden in ("30.0", "grow_stage_secs"):
            assert forbidden not in txt, f"gameplay constant {forbidden!r} leaked into {rs.name}"

    # 2. 2x movement speed fixture
    p_speed = Path(manifest["projects"]["speed2x"])
    pre_speed = Path(manifest["prebuilt"]["speed2x"])
    s_spd = [{"ix": 0.0, "iy": 1.0} for _ in range(15)]
    sp_path = write_json(out / f"scripts/{be}_speed2x.json", s_spd)
    r_spd = invoke_runner(
        runner_bin, env, ["run", *backend_flags(be, p_speed, pre_speed), "--script", str(sp_path)]
    )
    assert_trace_matches_oracle(r_spd["trace"], s_spd, FarmingOracle(speed=8.0))

    # 3. 2x growth speed fixture (15s per stage => 30s ripe)
    p_grow = Path(manifest["projects"]["grow2x"])
    pre_grow = Path(manifest["prebuilt"]["grow2x"])
    s_grw = (
        [{"ix": 0.0, "iy": 1.0} for _ in range(45)]
        + [{"ix": 0.0, "iy": 0.0, "pressed": True}, {"ix": 0.0, "iy": 0.0, "pressed": False}]
        + [{"ix": 0.0, "iy": 0.0, "dt": 0.5} for _ in range(60)]
    )
    gr_path = write_json(out / f"scripts/{be}_grow2x.json", s_grw)
    r_grw = invoke_runner(
        runner_bin, env, ["run", *backend_flags(be, p_grow, pre_grow), "--script", str(gr_path)]
    )
    assert_trace_matches_oracle(r_grw["trace"], s_grw, FarmingOracle(grow_stage_secs=15.0))
    assert r_grw["final_state"]["phase_a"] == 3
    return {"speed2x_y": r_spd["final_state"]["player_pos"][1], "grow2x_phase_a": r_grw["final_state"]["phase_a"]}


def case_parity(out: Path, backends: list[str]) -> dict:
    traces = {
        be: json.loads((out / f"traces/{be}_gameplay.json").read_text(encoding="utf-8"))
        for be in backends
    }
    base_be = backends[0]
    base = traces[base_be]
    mismatches = 0
    for be in backends[1:]:
        other = traces[be]
        assert len(base) == len(other), f"{base_be} vs {be} trace length mismatch"
        for i, (a, b) in enumerate(zip(base, other)):
            if a["state"] != b["state"]:
                mismatches += 1
                raise AssertionError(f"parity mismatch {base_be} vs {be} tick {i+1}: {a['state']} != {b['state']}")
    return {"compared": backends, "ticks": len(base), "mismatches": mismatches}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--backend", choices=["av", "ac", "a2r", "all"], default="all")
    ap.add_argument("--prepare-only", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--engine", type=Path, default=DEFAULT_ENGINE)
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=DEFAULT_AC_LIB)
    ap.add_argument("--runner-bin", type=Path, default=None)
    args = ap.parse_args()

    out = args.out.resolve()
    if args.prepare_only:
        manifest = prepare_all(out, args.engine, args.ace_text_runtime_lib, args.runner_bin)
        print(json.dumps({"ok": True, "mode": "prepare-only", "manifest": manifest}, indent=2))
        return 0

    manifest_path = out / "prepare-manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"missing {manifest_path}; run with --prepare-only first (zero compile during --controls)"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    runner_bin = Path(args.runner_bin or manifest["runner_bin"])
    if not runner_bin.exists():
        raise FileNotFoundError(f"runner binary missing: {runner_bin}")
    prebuilt = Path(manifest["prebuilt"]["main"])
    env = runner_env(Path(manifest["engine"]), Path(manifest["ac_lib"]))

    backends = ["av", "ac", "a2r"] if args.backend == "all" else [args.backend]
    cases: list[dict] = []
    t_total0 = time.perf_counter()

    def run_case(name: str, fn) -> None:
        t0 = time.perf_counter()
        detail = fn()
        dt = time.perf_counter() - t0
        if dt > MAX_CASE_SECS:
            raise RuntimeError(f"case {name} exceeded {MAX_CASE_SECS}s budget: {dt:.3f}s")
        cases.append({"name": name, "elapsed_s": round(dt, 3), "ok": True, "detail": detail})

    for be in backends:
        run_case(f"{be}/V-F-CHECK", lambda be=be: case_check(runner_bin, env, be, prebuilt))
        run_case(f"{be}/V-F-CONTROLS", lambda be=be: case_controls(runner_bin, env, be, prebuilt))
        if args.controls:
            run_case(f"{be}/V-F-MOVE", lambda be=be: case_move_and_gpu(runner_bin, env, be, prebuilt, out))
            run_case(f"{be}/V-F-RULE", lambda be=be: case_rules_and_edge(runner_bin, env, be, prebuilt, out))
            run_case(f"{be}/V-F-SAVE", lambda be=be: case_save_roundtrip_and_refusals(runner_bin, env, be, prebuilt, out))
            run_case(f"{be}/V-F-SOURCE", lambda be=be: case_source_edits_and_audit(runner_bin, env, be, manifest, out))

    if args.controls and len(backends) > 1:
        run_case("all/V-F-PARITY", lambda: case_parity(out, backends))

    report = {
        "ok": True,
        "backend": args.backend,
        "controls": args.controls,
        "total_s": round(time.perf_counter() - t_total0, 3),
        "max_case_s": max((c["elapsed_s"] for c in cases), default=0.0),
        "cases": cases,
    }
    write_json(out / f"verify-report-{args.backend}.json", report)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
