#!/usr/bin/env python3
"""PLAN-023 permanent verification suite for examples/m3/topdown-2d.

One author source, three delivered backends. V-S01..V-S05 run once per backend
(`av`, `ac`, `a2r`) against the same independent f32 oracle (`tools/oracle.py`)
and the same scripts; V-S06 is repository-wide; V-S07 is the three-backend
parity / no-fallback contract.

  - V-S01 (AC-01/02): non-fixed Node names (Scout/Lantern), multi-module `use`,
                      named PNG frames, Auto speed 8.0 -> 16.0 doubles displacement.
                      ac/a2r: the edited source is refused by the old products and
                      needs its own explicit precompile (new module identity).
  - V-S02 (AC-02/03): 4-way & 8-way diagonal normalization, simultaneous opposite
                      keys, OS key repeat suppression, pause clearing, single-sweep
                      wall stop (east & north, no slide), start overlap, GPU pixel
                      centroid <= 1px vs projection AND GPU frame RGB signature
                      matching the Auto-selected facing/walk frame.
  - V-S03 (AC-03/04): tie-break at exact equal distance (x=5.0 -> ord 4), nearest
                      Lantern twice / the other once -> 2:1 independent hits via the
                      author-face `instance.dispatch` route, out-of-range zero events,
                      frozen negative refusals, restart to 0:0, 32-credit shared
                      budget, 33rd/48th credit sticky refusal, callback reset.
  - V-S04 (AC-04/05): fault-33 stale render handle, fault-13 stale query token,
                      negative-axis sweep (auto-ui D-04), 20 consecutive fresh Runs,
                      broken Auto source refusal -> fix -> same public entry runs,
                      broken atlas refusal -> fix -> same public entry runs;
                      ac/a2r also: tampered receipt / tampered module refused.
  - V-S05 (AC-05/06): real OS window launch (`--window --frames 3`) on the backend
                      + metadata/license/atlas SHA consistency.
  - V-S06 (AC-01/06): M1 Gallery compatibility (`tools/gallery.py validate --all`
                      unchanged 12/22/6), independent AGE-M2 metadata identity.
  - V-S07 (AC-10)   : three-backend parity: identical trajectories, credits, frames,
                      queries and Lantern hits on av/ac/a2r for one script; each lane
                      reports its own identity kind (never a fallback to AV).

Every individual case is timed and must complete in <= 10 seconds (2026-11-14 rule).
Precompilation of the native products is a separate preparation phase.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent
REPO = PROJECT.parents[2]

sys.path.insert(0, str(TOOLS))
import oracle  # noqa: E402
import run as run_tool  # noqa: E402

BACKENDS = ("av", "ac", "a2r")
NATIVE = ("ac", "a2r")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Backend:
    """Per-backend runner invocation (explicit backend, explicit products)."""

    def __init__(self, name: str, exe: Path, prebuilt_root: Path, scratch: Path, text_lib: Path | None):
        self.name = name
        self.exe = exe
        self.prebuilt_root = prebuilt_root
        self.scratch = scratch / name
        self.scratch.mkdir(parents=True, exist_ok=True)
        self.text_lib = text_lib
        self.products_dir: str | None = None

    def args(self) -> list[str]:
        if self.name == "av":
            return ["--backend", "av"]
        return ["--backend", self.name, "--prebuilt", str(self.prebuilt_root)]

    def run(self, args: list[str], expect_ok: bool = True, prebuilt: Path | None = None) -> tuple[int, str, str]:
        extra = self.args() if prebuilt is None else ["--backend", self.name, "--prebuilt", str(prebuilt)]
        proc = subprocess.run([str(self.exe)] + args + extra, capture_output=True, text=True)
        if expect_ok and proc.returncode != 0:
            raise AssertionError(
                f"[{self.name}] runner failed (exit {proc.returncode}): {' '.join(args)}\n"
                f"stdout:\n{proc.stdout[-2000:]}\nstderr:\n{proc.stderr[-2000:]}"
            )
        return proc.returncode, proc.stdout, proc.stderr

    def prepare(self, project: Path) -> dict:
        env = os.environ.copy()
        if self.name == "ac":
            lib = self.text_lib or os.environ.get("ACE_TEXT_RUNTIME_LIB")
            if lib is None:
                raise SystemExit("--ace-text-runtime-lib (or ACE_TEXT_RUNTIME_LIB) is required to prepare AC products")
            env["ACE_TEXT_RUNTIME_LIB"] = str(Path(lib).resolve())
        res = subprocess.run(
            [str(self.exe), "prepare", "--backend", self.name, "--project", str(project), "--out", str(self.prebuilt_root)],
            capture_output=True,
            text=True,
            env=env,
        )
        if res.returncode != 0:
            raise AssertionError(f"[{self.name}] prepare failed:\n{res.stdout[-1500:]}\n{res.stderr[-1500:]}")
        return json.loads(res.stdout)


def _flip_module_sha(data: bytes) -> bytes:
    """Valid JSON whose module.sha256 no longer matches the shipped module."""
    doc = json.loads(data.decode("utf-8"))
    sha = doc["module"]["sha256"]
    doc["module"]["sha256"] = ("0" if sha[0] != "0" else "1") + sha[1:]
    return (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _flip_middle_byte(data: bytes) -> bytes:
    """The shipped module with one code byte inverted (still a readable file)."""
    mid = len(data) // 2
    return data[:mid] + bytes([data[mid] ^ 0xFF]) + data[mid + 1 :]


def assert_close(actual: float, expected: float, tol: float, label: str) -> None:
    if abs(actual - expected) > tol:
        raise AssertionError(f"{label}: actual={actual!r} expected={expected!r} (tol={tol})")


def copy_project(dst: Path) -> Path:
    shutil.copytree(PROJECT / "src", dst / "src")
    shutil.copytree(PROJECT / "assets", dst / "assets")
    return dst


def write_speed2x_project(dst: Path) -> Path:
    """Deterministic speed 8.0 -> 16.0 project variant (source-bound for prebuilt AC/A2R)."""
    if dst.exists():
        shutil.rmtree(dst)
    copy_project(dst)
    main_at = dst / "src" / "main.at"
    text = main_at.read_bytes().decode("utf-8")
    assert "speed f32 = 8.0" in text
    main_at.write_bytes(text.replace("speed f32 = 8.0", "speed f32 = 16.0", 1).encode("utf-8"))
    return dst


def case_vs01_identity_and_speed_edit(be: Backend) -> dict:
    # 1. Check unmodified project compiles through normal Auto modules & non-fixed names
    _, out, _ = be.run(["check", "--project", str(PROJECT)])
    info = json.loads(out)
    assert info["ok"] is True and info["backend"] == be.name
    assert set(info["components"]) == {"Lantern", "Scout"}, info["components"]
    assert len(info["rows"]) == 6
    assert info["rows"][0]["layer"] == "render-only"
    assert all(r["layer"] == "collision" for r in info["rows"][1:])
    assert info["atlas_bytes"] == 731

    # 2. Speed 8.0 vs Speed 16.0 (editing Auto source in isolated copy doubles displacement).
    #    Daily test body performs ZERO compilation: native backends refuse un-prepared edits
    #    and consume the source-bound speed-2x variant prepared in the explicit --prepare stage.
    script = be.scratch / "speed_script.json"
    script.write_text(json.dumps([{"ix": 1.0, "iy": 0.0}] * 3), encoding="utf-8")
    _, out1, _ = be.run(["run", "--project", str(PROJECT), "--script", str(script), "--scratch", str(be.scratch)])
    r1 = json.loads(out1)
    dx1 = r1["trace"][0]["x"] - 5.0

    refusal = None
    with tempfile.TemporaryDirectory(dir=be.scratch, prefix="speed2x-") as tmp:
        tmp_root = Path(tmp)
        if be.name in NATIVE:
            # Un-prepared source edit (unique nonce) must be refused by stale prebuilt products.
            unprepared = copy_project(tmp_root / "unprepared")
            u_main = unprepared / "src" / "main.at"
            u_text = u_main.read_bytes().decode("utf-8")
            nonce = uuid.uuid4().hex
            u_main.write_bytes(
                (u_text.replace("speed f32 = 8.0", "speed f32 = 16.0", 1) + f"\n// verify nonce {nonce}\n").encode("utf-8")
            )
            rc, _, err = be.run(["check", "--project", str(unprepared)], expect_ok=False)
            assert rc != 0 and err.strip(), "edited source must not run on stale products"
            refusal = err.strip().splitlines()[-1][:160]

        copy_proj = write_speed2x_project(tmp_root / "proj")
        _, out2, _ = be.run(["run", "--project", str(copy_proj), "--script", str(script), "--scratch", str(be.scratch)])
        r2 = json.loads(out2)
        assert r2["input_hash"] != r1["input_hash"], "source edit must change the module identity"
        dx2 = r2["trace"][0]["x"] - 5.0

    o1 = oracle.TopdownOracle(speed=8.0).step(1.0, 0.0)
    o2 = oracle.TopdownOracle(speed=16.0).step(1.0, 0.0)
    assert_close(dx1, o1["dx_actual"], 1e-5, "speed=8 dx")
    assert_close(dx2, o2["dx_actual"], 1e-5, "speed=16 dx")
    assert_close(dx2 / dx1, 2.0, 1e-4, "speed 8->16 displacement ratio")
    return {
        "components": info["components"],
        "identity_kind": info["identity_kind"],
        "input_hash_1x": r1["input_hash"],
        "input_hash_2x": r2["input_hash"],
        "stale_products_refusal": refusal,
        "dx_1x": round(dx1, 7),
        "dx_2x": round(dx2, 7),
        "ratio": round(dx2 / dx1, 6),
    }


def case_vs02_movement_walls_os_input_and_gpu(be: Backend) -> dict:
    # A. Real OS key pipeline (play.input.key -> input.sample() -> Tick):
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
    os_file = be.scratch / "os_keys.json"
    os_file.write_text(json.dumps(os_events), encoding="utf-8")
    _, out_os, _ = be.run(["run", "--project", str(PROJECT), "--os-keys", str(os_file), "--scratch", str(be.scratch)])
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

    d_straight = math.hypot(os_res["trace"][0]["x"] - 5.0, os_res["trace"][0]["y"] - 0.0)
    d_diag = math.hypot(
        os_res["trace"][1]["x"] - os_res["trace"][0]["x"],
        os_res["trace"][1]["y"] - os_res["trace"][0]["y"],
    )
    assert_close(d_diag, d_straight, 1e-5, "8-way diagonal speed parity")

    # B. West walk frame in open ground (tick 1 -> x=4.867), then single-sweep east
    #    wall stop: tick 29 reaches x=8.6, tick 30 is the first contact (t~0),
    #    tick 31 holds with start_overlap, last_node=-2 and the idle frame.
    #    GPU captures on ticks 1, 28, 29, 30, 31.
    capture_ticks = {1, 28, 29, 30, 31}
    steps = [{"ix": -1.0, "iy": 0.0, "capture": t in capture_ticks} if t == 1 else {"ix": 1.0, "iy": 0.0, "capture": t in capture_ticks} for t in range(1, 32)]
    gpu_script = be.scratch / "gpu_wall_script.json"
    gpu_script.write_text(json.dumps(steps), encoding="utf-8")
    cap_dir = be.scratch / "gpu-frames"
    _, out_gpu, _ = be.run(
        ["run", "--project", str(PROJECT), "--script", str(gpu_script), "--gpu", "--capture-dir", str(cap_dir), "--scratch", str(be.scratch)]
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

    assert gpu_res["trace"][0]["frame_x"] == 96 and gpu_res["trace"][0]["frame_y"] == 32, "west walk frame in open ground"
    assert_close(gpu_res["trace"][28]["x"], 8.6, 1e-4, "tick 29 reaches the east wall")
    assert gpu_res["trace"][29]["sweep"]["hit"] is True and gpu_res["trace"][29]["last_node"] == -1, "tick 30 first contact"
    assert_close(gpu_res["trace"][30]["x"], 8.6, 1e-4, "tick 31 east wall hold")
    assert gpu_res["trace"][30]["sweep"]["start_overlap"] is True
    assert gpu_res["trace"][30]["last_node"] == -2
    assert gpu_res["trace"][30]["frame_y"] == 0, "stopped against wall must switch to idle frame"

    # C. North wall stop (+Y sweep into wall_north at (7.5, 3.5), bottom face y=2.5 -> stop y=2.0)
    north_steps = [{"ix": 1.0, "iy": 0.0}] * 19 + [{"ix": 0.0, "iy": 1.0}] * 20
    north_script = be.scratch / "north_wall.json"
    north_script.write_text(json.dumps(north_steps), encoding="utf-8")
    _, out_n, _ = be.run(["run", "--project", str(PROJECT), "--script", str(north_script), "--scratch", str(be.scratch)])
    n_res = json.loads(out_n)
    assert_close(n_res["trace"][-1]["y"], 2.0, 1e-4, "north wall stop y=2.0")
    assert n_res["trace"][-1]["last_node"] == -2
    assert n_res["trace"][-1]["sweep"]["node"] == 3
    assert n_res["trace"][-1]["sweep"]["start_overlap"] is True

    return {
        "os_pipeline_ticks": len(os_res["trace"]),
        "diag_speed_parity": [round(d_straight, 7), round(d_diag, 7)],
        "east_wall_stop_x": round(gpu_res["trace"][30]["x"], 5),
        "north_wall_stop_y": round(n_res["trace"][-1]["y"], 5),
        "gpu_captured_frames": captured_summary,
    }


def case_vs03_targets_tiebreak_isolation_and_budget(be: Backend) -> dict:
    # Single unmodified scene tests:
    #   tick 1: (0,0) at exact (5.0, 0.0) -> equal-distance tie-break picks lantern_a (ord 4)
    #   ticks 2..5: walk west -> x=4.467 -> lantern_a (ord 4) only; interact twice -> hits [2, 0]
    #   ticks 6..13: walk east -> x=5.533 -> lantern_b (ord 5) only; interact once -> hits [2, 1]
    #   ticks 14..29: walk east -> x=7.667 -> out of range; interact -> still [2, 1]
    steps = (
        [{"ix": 0.0, "iy": 0.0, "interact": False}]
        + [{"ix": -1.0, "iy": 0.0, "interact": False}] * 4
        + [{"ix": 0.0, "iy": 0.0, "interact": True}] * 2
        + [{"ix": 1.0, "iy": 0.0, "interact": False}] * 8
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
        + [{"ix": 1.0, "iy": 0.0, "interact": False}] * 16
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
    )
    script = be.scratch / "targets_script.json"
    script.write_text(json.dumps(steps), encoding="utf-8")
    _, out, _ = be.run(["run", "--project", str(PROJECT), "--script", str(script), "--scratch", str(be.scratch)])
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
    assert exp["lantern_hits"] == [2, 1]

    # Budget & host controls (32 valid, 33rd sticky refusal, 48 refusal, callback reset,
    # author-face 2:1 route, frozen negative refusals, restart 0:0)
    _, out_ctrl, _ = be.run(["controls", "--project", str(PROJECT)])
    ctrl = json.loads(out_ctrl)
    assert ctrl["backend"] == be.name
    assert ctrl["budget"]["tick_credits"] == 32
    assert "credit" in ctrl["budget"]["err_33"].lower(), ctrl["budget"]["err_33"]
    assert "credit" in ctrl["budget"]["err_sticky"].lower(), ctrl["budget"]["err_sticky"]
    route = ctrl["touch_route"]
    assert route["last_node_seq"] == [4, 5, 4], route["last_node_seq"]
    assert route["hits_2_1"] == [2, 1] and route["hits_restart_0_0"] == [0, 0]
    assert route["negatives_all_matched"] is True
    assert {n["expected"] for n in route["negatives"]} == {"not-an-instance", "bad-instance", "bad-message"}
    if be.name == "av":
        assert ctrl["budget"]["reset_tick_credits"] == 32
        assert route["route_credits"] == 11
        err_48 = ctrl["budget"]["err_48"]
    else:
        assert route["route_credits"] == 11 and route["miss_route_credits"] == 10
        assert route["touches_sent_by_scout"] == 3
        assert ctrl["budget"]["credits_16_16"] == 32
        err_48 = ctrl["budget"]["err_16_16_1"]

    return {
        "tiebreak_ord": res["trace"][0]["segment"]["node"],
        "oor_hit": res["trace"][-1]["segment"]["hit"],
        "lantern_hits": res["lantern_hits"],
        "budget_credits": ctrl["budget"]["tick_credits"],
        "err_33": ctrl["budget"]["err_33"][-110:],
        "err_over_budget": err_48[-110:],
    }


def case_vs04_faults_recovery_and_20_runs(be: Backend) -> dict:
    # 1. Host lifecycle controls
    _, out_ctrl, _ = be.run(["controls", "--project", str(PROJECT)])
    ctrl = json.loads(out_ctrl)
    assert "stale-render-handle" in ctrl["fault33"], ctrl["fault33"]
    assert "stale-query-token" in ctrl["fault13_callback"], ctrl["fault13_callback"]
    if be.name == "av":
        assert "stale-query-token" in ctrl["fault13_tick"], ctrl["fault13_tick"]
        assert "session-stopped" in ctrl["stopped_session_error"], ctrl["stopped_session_error"]
    else:
        assert "stale-query-token" in ctrl["fault13_epoch"], ctrl["fault13_epoch"]
    assert ctrl["runs_20"]["count"] == 20 and ctrl["runs_20"]["all_deterministic"] is True
    neg = ctrl["negative_axis"]
    assert sorted(neg.values()) == [2, 2], neg
    assert "image-missing" in ctrl["asset"]["missing_error"], ctrl["asset"]["missing_error"]

    tamper = {}
    if be.name in NATIVE:
        # Only this source digest's products are copied (never a stale digest dir).
        _, out_info, _ = be.run(["check", "--project", str(PROJECT)])
        be.products_dir = json.loads(out_info)["products_dir"]
        assert be.products_dir
        # Tampered receipt and tampered module are refused by the loader.
        suffix = "acmod" if be.name == "ac" else "a2rmod"
        entry = "main"
        for label, rel, mutate in (
            ("receipt", f"scout/{entry}.{suffix}.json", _flip_module_sha),
            ("module", f"scout/{entry}.{suffix}.dll", _flip_middle_byte),
        ):
            with tempfile.TemporaryDirectory(dir=be.scratch, prefix=f"tamper-{label}-") as tmp:
                root = Path(tmp) / "prebuilt"
                products = Path(be.products_dir)
                rel_root = products.relative_to(be.prebuilt_root)
                root.mkdir(parents=True)
                shutil.copytree(products, root / rel_root)
                target = root / rel_root / rel
                target.write_bytes(mutate(target.read_bytes()))
                rc, _, err = be.run(["check", "--project", str(PROJECT)], expect_ok=False, prebuilt=root)
                assert rc != 0 and err.strip(), f"tampered {label} must be refused"
                tamper[label] = err.strip().splitlines()[-1][:140]

    # 2. Bad source -> named refusal -> restore -> same public entrypoint runs
    with tempfile.TemporaryDirectory(dir=be.scratch, prefix="recover-") as tmp:
        proj = copy_project(Path(tmp) / "proj")
        main_at = proj / "src" / "main.at"
        # Byte-exact edits: text-mode IO would translate line endings and change
        # the source digest, which the native products are bound to.
        good_src = main_at.read_bytes()

        main_at.write_bytes(good_src + b"\nnode Broken { syntax ??? }\n")
        rc_bad_src, _, err_bad_src = be.run(["check", "--project", str(proj)], expect_ok=False)
        assert rc_bad_src != 0 and err_bad_src.strip(), "broken source must be refused"

        main_at.write_bytes(good_src)
        _, out_ok_src, _ = be.run(["run", "--project", str(proj), "--frames", "2", "--scratch", str(be.scratch)])
        assert json.loads(out_ok_src)["ok"] is True

        # 3. Bad/corrupted atlas -> named refusal -> restore -> same public entrypoint runs
        atlas = proj / "assets" / "atlas.png"
        good_atlas = atlas.read_bytes()
        atlas.write_bytes(b"NOT_A_PNG")
        rc_bad_png, _, err_bad_png = be.run(["check", "--project", str(proj)], expect_ok=False)
        assert rc_bad_png != 0 and err_bad_png.strip(), "corrupt atlas must be refused"

        atlas.write_bytes(good_atlas)
        _, out_ok_png, _ = be.run(["run", "--project", str(proj), "--frames", "2", "--scratch", str(be.scratch)])
        assert json.loads(out_ok_png)["ok"] is True
        src_refusal = err_bad_src.strip().splitlines()[-1][:140]
        png_refusal = err_bad_png.strip().splitlines()[-1][:140]

    return {
        "runs_20_deterministic": True,
        "fault33_refused": True,
        "fault13_refused": True,
        "negative_axis": neg,
        "tamper_refusals": tamper,
        "bad_source_rc": rc_bad_src,
        "bad_source_error": src_refusal,
        "bad_atlas_rc": rc_bad_png,
        "bad_atlas_error": png_refusal,
        "recovered_both": True,
    }


def case_vs05_window_and_assets(be: Backend) -> dict:
    # Real OS winit window launch for 3 frames (verifies public window presentation)
    _, out_win, _ = be.run(["window", "--project", str(PROJECT), "--frames", "3", "--scratch", str(be.scratch)])
    win = json.loads(out_win)
    assert win["ok"] is True and win["mode"] == "window" and win["frames"] == 3
    assert win["backend"] == be.name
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


def case_vs07_three_backend_parity(backends: dict[str, Backend]) -> dict:
    # One script on all three lanes: identical trajectories, credits, frames,
    # queries, dispatches and Lantern hits; each lane names its own identity.
    # Start x=5.0 -> +1E (5.133) -> +2N -> -3W (4.733, under lantern_a [4,5])
    # -> -1S -> interact (hits lantern_a) -> +3E (5.133, under lantern_b [5,6])
    # -> interact (hits lantern_b).
    steps = (
        [{"ix": 1.0, "iy": 0.0}]
        + [{"ix": 0.0, "iy": 1.0}] * 2
        + [{"ix": -1.0, "iy": 0.0}] * 3
        + [{"ix": 0.0, "iy": -1.0}]
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
        + [{"ix": 1.0, "iy": 0.0}] * 3
        + [{"ix": 0.0, "iy": 0.0, "interact": True}]
    )
    sim = oracle.TopdownOracle()
    expected = [sim.step(s["ix"], s["iy"], s.get("interact", False)) for s in steps]
    assert sim.lantern_hits == [1, 1], sim.lantern_hits
    results = {}
    for name, be in backends.items():
        script = be.scratch / "parity_script.json"
        script.write_text(json.dumps(steps), encoding="utf-8")
        _, out, _ = be.run(["run", "--project", str(PROJECT), "--script", str(script), "--scratch", str(be.scratch)])
        results[name] = json.loads(out)
    keys = ("x", "y", "last_node", "credits", "frame_ord", "frame_flip", "publishes", "sweep", "segment", "input")
    ref = [{k: row[k] for k in keys} for row in results["av"]["trace"]]
    parity = {}
    for name, res in results.items():
        assert res["backend"] == name, f"{name}: runner reported {res['backend']} (fallback?)"
        got = [{k: row[k] for k in keys} for row in res["trace"]]
        assert got == ref, f"{name} trace differs from av"
        for i, (tr, ex) in enumerate(zip(res["trace"], expected)):
            assert_close(tr["x"], ex["x"], 1e-5, f"{name} parity[{i}].x")
            assert_close(tr["y"], ex["y"], 1e-5, f"{name} parity[{i}].y")
            assert tr["last_node"] == ex["last_node"], f"{name} parity[{i}].last_node"
            assert tr["frame_ord"] == ex["frame_ord"], f"{name} parity[{i}].frame_ord"
        assert res["lantern_hits"] == results["av"]["lantern_hits"] == [1, 1], res["lantern_hits"]
        assert res["touches_dispatched"] == results["av"]["touches_dispatched"]
        assert len(res["touches_dispatched"]) == 2, res["touches_dispatched"]
        parity[name] = {"identity_kind": res["identity_kind"], "input_hash": res["input_hash"]}
    kinds = {v["identity_kind"] for v in parity.values()}
    assert kinds == {"package input hash", "module sha256"}, kinds
    assert len({parity["ac"]["input_hash"], parity["a2r"]["input_hash"]}) == 2, "ac and a2r products are distinct modules"
    return {"lantern_hits": results["av"]["lantern_hits"], "touches": results["av"]["touches_dispatched"], "lanes": parity}


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d verification suite")
    ap.add_argument("--engine", type=Path, required=True, help="materialized auto-ui delivery root (tools/engine_snapshot.py)")
    ap.add_argument("--controls", action="store_true", help="run all V-S01..V-S07 cases on every backend")
    ap.add_argument("--backends", default="av,ac,a2r", help="comma-separated subset of av,ac,a2r")
    ap.add_argument("--prepare", action="store_true", help="explicitly precompile the runner and native products before the cases")
    ap.add_argument("--prepare-only", action="store_true", help="run only the explicit preparation stage and exit")
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None)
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

    names = tuple(n.strip() for n in args.backends.split(",") if n.strip())
    assert names and all(n in BACKENDS for n in names), names

    # Preparation phase (separate from per-case timings per 2026-11-14 test discipline;
    # daily runs without --prepare/--prepare-only never compile the runner or native modules).
    do_prepare = args.prepare or args.prepare_only
    t_prep = time.monotonic()
    exe = run_tool.ensure_runner(PROJECT, engine, build_dir, allow_build=do_prepare)
    backends = {n: Backend(n, exe, build_dir / "prebuilt", scratch, args.ace_text_runtime_lib) for n in names}
    if do_prepare:
        v2_dir = write_speed2x_project(scratch / "_prepared_speed2x")
        for n in names:
            if n in NATIVE:
                backends[n].prepare(PROJECT)
                backends[n].prepare(v2_dir)
    prep_ms = round((time.monotonic() - t_prep) * 1000.0, 1)
    if args.prepare_only:
        print(json.dumps({"ok": True, "prepared": list(names), "prep_ms": prep_ms}, indent=2))
        return 0

    cases = []
    for n in names:
        be = backends[n]
        tag = f"[{n}]"
        cases += [
            (f"V-S01{tag}", "non-fixed Node/use/atlas + speed 8->16 2x", lambda be=be: case_vs01_identity_and_speed_edit(be)),
            (f"V-S02{tag}", "4/8-dir OS input + sweep wall + GPU centroid/frame RGB", lambda be=be: case_vs02_movement_walls_os_input_and_gpu(be)),
            (f"V-S03{tag}", "tie-break + 2:1 author-face route + OOR + 32-credit budget", lambda be=be: case_vs03_targets_tiebreak_isolation_and_budget(be)),
            (f"V-S04{tag}", "fault-33/13 + D-04 neg-axis + recovery + 20 fresh Runs", lambda be=be: case_vs04_faults_recovery_and_20_runs(be)),
            (f"V-S05{tag}", "real OS winit window + atlas/license metadata", lambda be=be: case_vs05_window_and_assets(be)),
        ]
    if "av" in names:
        cases.append(("V-S06", "M1 gallery validate --all 12/22/6 untouched", case_vs06_m1_gallery_compat))
        if all(n in names for n in BACKENDS):
            cases.append(("V-S07", "three-backend parity, no fallback", lambda: case_vs07_three_backend_parity(backends)))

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
        "backends": list(names),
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
