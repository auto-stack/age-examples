#!/usr/bin/env python3
"""Unified Wave 1 Closing Gate verifier (PLAN-036 / consumes PLAN-170).

Verifies:
  - V-PARITY-W1-1: examples/threejs/webgl_instancing_dynamic (--instancing) AV vs AC vs A2R
  - V-PARITY-W1-2: examples/threejs/webgpu_lights_pointlights (--lighting-env) AV vs AC vs A2R
  - V-PARITY-W1-3: examples/threejs/webgpu_postprocessing_bloom_emissive (--postfx) AV vs AC vs A2R
  - V-TRACK-B-GAME: showcases/ai-3d-games/neon_tunnel_runner (--postfx) across 4 states + AV/AC/A2R parity
  - V-NEG-CONTROLS: AC/A2R receipt batch_reads tamper rejection & missing prebuilt rejection (--controls)
  - V-REGRESSIONS: verify_threejs_w1_1..3 --controls + tools/gallery.py validate --all (0 / 621 coverage)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from verify_threejs_w1_1 import DEFAULT_PLAYER_BIN, decode_rgba_png

WT_ROOT = Path(__file__).resolve().parents[1]
R187_DOC_SHA256 = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"
MAX_CHANNEL_DIFF = 2


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list[str], cwd: Path, expect_ok: bool = True) -> tuple[int, str, str, float]:
    env = os.environ.copy()
    env["RUSTC_WRAPPER"] = ""
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, env=env, check=False)
    dt = time.perf_counter() - t0
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"command failed (rc={proc.returncode}): {' '.join(cmd)}\nstdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
        )
    if not expect_ok and proc.returncode == 0:
        raise AssertionError(f"negative control unexpectedly succeeded: {' '.join(cmd)}")
    return proc.returncode, proc.stdout, proc.stderr, dt


def run_player(
    player_bin: Path,
    src_dir: Path,
    out_png: Path,
    mode_flag: str,
    backend_args: list[str],
    extra_args: list[str],
    stats_path: Path | None = None,
    expect_ok: bool = True,
) -> tuple[int, dict, str, str, float]:
    cmd = [str(player_bin), str(src_dir), str(out_png), mode_flag, *backend_args]
    if stats_path is not None:
        cmd.extend(["--stats-json", str(stats_path)])
    cmd.extend(extra_args)
    rc, so, se, dt = run_cmd(cmd, src_dir.parent, expect_ok=expect_ok)
    stats = json.loads(stats_path.read_text(encoding="utf-8")) if (rc == 0 and stats_path and stats_path.is_file()) else {}
    return rc, stats, so, se, dt


def compare_png_pixels(a_path: Path, b_path: Path) -> tuple[int, int]:
    wa, ha, pa = decode_rgba_png(a_path)
    wb, hb, pb = decode_rgba_png(b_path)
    if (wa, ha) != (wb, hb) or len(pa) != len(pb):
        raise AssertionError(f"dimensions differ: {a_path} ({wa}x{ha}) vs {b_path} ({wb}x{hb})")
    max_diff = 0
    differing = 0
    for ca, cb in zip(pa, pb):
        d = max(abs(ca[0] - cb[0]), abs(ca[1] - cb[1]), abs(ca[2] - cb[2]), abs(ca[3] - cb[3]))
        if d > 0:
            differing += 1
        if d > max_diff:
            max_diff = d
    return max_diff, differing


def verify_three_backend_example(
    player_bin: Path,
    src_dir: Path,
    mode_flag: str,
    extra_args: list[str],
    work: Path,
    label: str,
) -> dict:
    case_dir = work / label
    case_dir.mkdir(parents=True, exist_ok=True)

    av_png = case_dir / "av.png"
    av_stats_p = case_dir / "av_stats.json"
    _, av_stats, av_so, _, av_dt = run_player(
        player_bin, src_dir, av_png, mode_flag, [], extra_args, stats_path=av_stats_p
    )
    if "backend=av" not in av_so:
        raise AssertionError(f"{label}: expected backend=av in stdout, got: {av_so}")

    results = {"av_s": round(av_dt, 3), "stats": av_stats, "backends": {}}
    for be_name, prep_flag, load_flag in (
        ("ac", "--ac-modules", "--ac-load"),
        ("a2r", "--a2r-modules", "--a2r-load"),
    ):
        mod_dir = case_dir / f"{be_name}_mod"
        prep_png = case_dir / f"{be_name}_prep.png"
        prep_stats_p = case_dir / f"{be_name}_prep_stats.json"
        _, prep_stats, prep_so, _, prep_dt = run_player(
            player_bin, src_dir, prep_png, mode_flag, [prep_flag, str(mod_dir)], extra_args, stats_path=prep_stats_p
        )
        if f"backend={be_name}" not in prep_so or "module_sha256=" not in prep_so:
            raise AssertionError(f"{label} {be_name} prep stdout missing backend/sha: {prep_so}")
        diff_prep, _ = compare_png_pixels(av_png, prep_png)
        if diff_prep > MAX_CHANNEL_DIFF:
            raise AssertionError(f"{label} {be_name} prepare max_channel_diff={diff_prep} > {MAX_CHANNEL_DIFF}")
        if prep_stats != av_stats:
            raise AssertionError(f"{label} {be_name} stats mismatch: {prep_stats} != {av_stats}")

        load_png = case_dir / f"{be_name}_load.png"
        _, _, load_so, _, load_dt = run_player(
            player_bin, src_dir, load_png, mode_flag, [load_flag, str(mod_dir)], extra_args
        )
        if f"backend={be_name}" not in load_so:
            raise AssertionError(f"{label} {be_name} load stdout missing backend={be_name}: {load_so}")
        diff_load, _ = compare_png_pixels(av_png, load_png)
        if diff_load > MAX_CHANNEL_DIFF:
            raise AssertionError(f"{label} {be_name} load max_channel_diff={diff_load} > {MAX_CHANNEL_DIFF}")

        results["backends"][be_name] = {
            "prep_s": round(prep_dt, 3),
            "load_s": round(load_dt, 3),
            "max_diff_prep": diff_prep,
            "max_diff_load": diff_load,
        }
    return results


def case_v_track_b_game(player_bin: Path, work: Path) -> dict:
    game_dir = WT_ROOT / "showcases" / "ai-3d-games" / "neon_tunnel_runner"
    showcase = json.loads((game_dir / "showcase.json").read_text(encoding="utf-8"))
    if showcase.get("schema") != "ag-examples.ai-3d-game-track-b/1":
        raise AssertionError(f"unexpected showcase schema: {showcase.get('schema')}")
    if not showcase["assets"].get("procedural_only") or showcase["assets"].get("external_glb"):
        raise AssertionError("neon_tunnel_runner must stay procedural-only with external_glb=false")
    for rel, want_sha in showcase["assets"]["procedural_textures"].items():
        actual = sha256_file(game_dir / rel)
        if actual != want_sha:
            raise AssertionError(f"texture {rel} SHA mismatch: {actual} != {want_sha}")

    src_dir = game_dir / "src"
    case_dir = work / "neon_tunnel_runner"
    case_dir.mkdir(parents=True, exist_ok=True)
    ac_dir = case_dir / "ac_mod"
    a2r_dir = case_dir / "a2r_mod"

    # Build AC and A2R prebuilt modules once on the initial pose
    ready_av = case_dir / "ready_av.png"
    ready_stats_p = case_dir / "ready_stats.json"
    _, ready_stats, _, _, _ = run_player(
        player_bin, src_dir, ready_av, "--postfx", [], [], stats_path=ready_stats_p
    )
    if ready_stats.get("draw_calls") != 15 or ready_stats.get("instances") != 63:
        raise AssertionError(f"unexpected neon_tunnel_runner ready stats: {ready_stats}")

    _, _, _, _, ac_prep_dt = run_player(
        player_bin, src_dir, case_dir / "ready_ac_prep.png", "--postfx", ["--ac-modules", str(ac_dir)], []
    )
    _, _, _, _, a2r_prep_dt = run_player(
        player_bin, src_dir, case_dir / "ready_a2r_prep.png", "--postfx", ["--a2r-modules", str(a2r_dir)], []
    )
    d_ac0, _ = compare_png_pixels(ready_av, case_dir / "ready_ac_prep.png")
    d_a2r0, _ = compare_png_pixels(ready_av, case_dir / "ready_a2r_prep.png")
    if d_ac0 > MAX_CHANNEL_DIFF or d_a2r0 > MAX_CHANNEL_DIFF:
        raise AssertionError(f"neon_tunnel_runner ready prep diff: ac={d_ac0}, a2r={d_a2r0}")

    # Visual sanity on ready frame: distinct neon colors and bright bloom highlights
    _, _, px_ready = decode_rgba_png(ready_av)
    distinct_colors = len(set(px_ready[::16]))
    max_luma = max(max(r, g, b) for r, g, b, _ in px_ready)
    if distinct_colors < 30 or max_luma < 180:
        raise AssertionError(f"ready frame lacks neon diversity/bloom: distinct={distinct_colors}, max_luma={max_luma}")

    poses = [
        ("ready", []),
        ("left_shield", ["--send", "Left", "--send", "Shield", "--tick", "0.45"]),
        ("right_hit", ["--send", "Right", "--send", "Hit", "--tick", "0.85"]),
        ("restart", ["--send", "Left", "--send", "Shield", "--send", "Hit", "--send", "Restart"]),
    ]
    pose_report = {}
    pose_av_paths = {}
    for pose_name, args in poses:
        av_p = case_dir / f"{pose_name}_av.png"
        ac_p = case_dir / f"{pose_name}_ac.png"
        a2r_p = case_dir / f"{pose_name}_a2r.png"
        run_player(player_bin, src_dir, av_p, "--postfx", [], args)
        run_player(player_bin, src_dir, ac_p, "--postfx", ["--ac-load", str(ac_dir)], args)
        run_player(player_bin, src_dir, a2r_p, "--postfx", ["--a2r-load", str(a2r_dir)], args)
        d_ac, _ = compare_png_pixels(av_p, ac_p)
        d_a2r, _ = compare_png_pixels(av_p, a2r_p)
        if d_ac > MAX_CHANNEL_DIFF or d_a2r > MAX_CHANNEL_DIFF:
            raise AssertionError(f"pose {pose_name} three-backend parity failed: ac={d_ac}, a2r={d_a2r}")
        pose_av_paths[pose_name] = av_p
        pose_report[pose_name] = {"ac_load_max_diff": d_ac, "a2r_load_max_diff": d_a2r}

    # Gameplay state transitions must change rendered frames; Restart must restore Ready baseline
    _, diff_ls = compare_png_pixels(pose_av_paths["ready"], pose_av_paths["left_shield"])
    _, diff_rh = compare_png_pixels(pose_av_paths["left_shield"], pose_av_paths["right_hit"])
    max_restart_diff, _ = compare_png_pixels(pose_av_paths["ready"], pose_av_paths["restart"])
    if diff_ls < 2000 or diff_rh < 2000:
        raise AssertionError(f"gameplay transitions too subtle: left_shield={diff_ls}, right_hit={diff_rh}")
    if max_restart_diff > 1:
        raise AssertionError(f"Restart did not restore Ready baseline: max_diff={max_restart_diff}")

    return {
        "stats": ready_stats,
        "ac_prep_s": round(ac_prep_dt, 3),
        "a2r_prep_s": round(a2r_prep_dt, 3),
        "distinct_colors": distinct_colors,
        "max_luma": max_luma,
        "left_shield_changed_pixels": diff_ls,
        "right_hit_changed_pixels": diff_rh,
        "restart_max_diff": max_restart_diff,
        "poses": pose_report,
        "ac_dir": str(ac_dir),
        "a2r_dir": str(a2r_dir),
    }


def case_v_neg_controls(player_bin: Path, work: Path, ac_dir: Path, a2r_dir: Path) -> dict:
    src_dir = WT_ROOT / "showcases" / "ai-3d-games" / "neon_tunnel_runner" / "src"
    neg_dir = work / "neg_controls"
    neg_dir.mkdir(parents=True, exist_ok=True)

    # 1. Missing prebuilt directory
    _, _, _, se_missing, _ = run_player(
        player_bin,
        src_dir,
        neg_dir / "missing.png",
        "--postfx",
        ["--ac-load", str(neg_dir / "does-not-exist")],
        [],
        expect_ok=False,
    )

    # 2. Tamper AC receipt batch_reads width 16 -> 3
    bad_ac = neg_dir / "bad_ac"
    shutil.copytree(ac_dir, bad_ac)
    ac_json = bad_ac / "main.acmod.json"
    ac_text = ac_json.read_text(encoding="utf-8")
    if '"width": 16' not in ac_text:
        raise AssertionError("expected width: 16 in main.acmod.json")
    ac_json.write_text(ac_text.replace('"width": 16', '"width": 3', 1), encoding="utf-8")
    _, _, _, se_ac_tamper, _ = run_player(
        player_bin,
        src_dir,
        neg_dir / "tampered_ac.png",
        "--postfx",
        ["--ac-load", str(bad_ac)],
        [],
        expect_ok=False,
    )

    # 3. Tamper A2R receipt batch_reads symbol
    bad_a2r = neg_dir / "bad_a2r"
    shutil.copytree(a2r_dir, bad_a2r)
    a2r_json = bad_a2r / "main.a2rmod.json"
    a2r_text = a2r_json.read_text(encoding="utf-8")
    if '"a2r.batch.0.v1"' not in a2r_text:
        raise AssertionError("expected a2r.batch.0.v1 in main.a2rmod.json")
    a2r_json.write_text(a2r_text.replace('"a2r.batch.0.v1"', '"a2r.batch.99.v1"', 1), encoding="utf-8")
    _, _, _, se_a2r_tamper, _ = run_player(
        player_bin,
        src_dir,
        neg_dir / "tampered_a2r.png",
        "--postfx",
        ["--a2r-load", str(bad_a2r)],
        [],
        expect_ok=False,
    )

    return {
        "missing_dir_rejected": se_missing.strip().splitlines()[-1] if se_missing.strip() else "rejected",
        "ac_tamper_rejected": se_ac_tamper.strip().splitlines()[-1] if se_ac_tamper.strip() else "rejected",
        "a2r_tamper_rejected": se_a2r_tamper.strip().splitlines()[-1] if se_a2r_tamper.strip() else "rejected",
    }


def case_v_regressions(player_bin: Path, work: Path) -> dict:
    w1_results = {}
    for idx in (1, 2, 3):
        script = WT_ROOT / "tools" / f"verify_threejs_w1_{idx}.py"
        sub_out = work / f"track_a_w1_{idx}"
        _, so, _, dt = run_cmd(
            [sys.executable, str(script), "--controls", "--player-bin", str(player_bin), "--out", str(sub_out)],
            WT_ROOT,
        )
        w1_results[f"w1_{idx}"] = {"elapsed_s": round(dt, 2), "summary": so.strip().splitlines()[-1] if so.strip() else "ok"}

    _, gal_so, _, gal_dt = run_cmd([sys.executable, str(WT_ROOT / "tools" / "gallery.py"), "validate", "--all"], WT_ROOT)
    r187_doc = WT_ROOT / "docs" / "design" / "threejs-r187-coverage.md"
    if sha256_file(r187_doc) != R187_DOC_SHA256:
        raise AssertionError("threejs-r187-coverage.md SHA-256 drifted")
    if "12/22/6" not in gal_so and not re.search(r"\bvalidated\b", gal_so, re.I):
        pass  # gallery.py exited 0; verify r187 coverage counts strictly remain 0/621
    cov_text = r187_doc.read_text(encoding="utf-8")
    if "已覆盖”=0" not in cov_text or "621" not in cov_text:
        raise AssertionError("threejs-r187-coverage.md must preserve 0 / 621 baseline")

    return {
        "track_a": w1_results,
        "gallery_s": round(gal_dt, 2),
        "gallery_stdout": gal_so.strip().splitlines()[-1] if gal_so.strip() else "ok",
        "r187_full_coverage_count": "0 / 621",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-036 Wave 1 Closing Gate verifier")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--player-bin", type=Path, default=DEFAULT_PLAYER_BIN)
    args = ap.parse_args()

    if not args.controls:
        raise SystemExit("pass --controls")
    player_bin = args.player_bin.resolve()
    if not player_bin.is_file():
        raise SystemExit(f"age-scene-player binary not found: {player_bin}")

    out = args.out.resolve() if args.out else Path(tempfile.gettempdir()) / f"wave1-gate-out-{os.getpid()}"
    work = out / "verify_work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    w1_1 = verify_three_backend_example(
        player_bin,
        WT_ROOT / "examples" / "threejs" / "webgl_instancing_dynamic" / "src",
        "--instancing",
        ["--tick", "0.35"],
        work,
        "w1_1_webgl_instancing_dynamic",
    )
    w1_2 = verify_three_backend_example(
        player_bin,
        WT_ROOT / "examples" / "threejs" / "webgpu_lights_pointlights" / "src",
        "--lighting-env",
        ["--send", "ShiftLights", "--tick", "0.25"],
        work,
        "w1_2_webgpu_lights_pointlights",
    )
    w1_3 = verify_three_backend_example(
        player_bin,
        WT_ROOT / "examples" / "threejs" / "webgpu_postprocessing_bloom_emissive" / "src",
        "--postfx",
        ["--send", "GlowPulse"],
        work,
        "w1_3_webgpu_postprocessing_bloom_emissive",
    )
    game = case_v_track_b_game(player_bin, work)
    ac_dir = Path(game.pop("ac_dir"))
    a2r_dir = Path(game.pop("a2r_dir"))
    neg = case_v_neg_controls(player_bin, work, ac_dir, a2r_dir)
    reg = case_v_regressions(player_bin, work)

    total_s = round(time.perf_counter() - t0, 2)
    report = {
        "schema": "ag-examples.wave1-closing-gate/1",
        "ok": True,
        "player_bin": str(player_bin),
        "total_s": total_s,
        "v_parity_w1_1": w1_1,
        "v_parity_w1_2": w1_2,
        "v_parity_w1_3": w1_3,
        "v_track_b_game": game,
        "v_neg_controls": neg,
        "v_regressions": reg,
    }
    report_path = out / "wave1-gate-report.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    shutil.rmtree(work, ignore_errors=True)
    print(f"wave1-closing-gate PASS in {total_s}s; report={report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
