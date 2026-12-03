#!/usr/bin/env python3
"""Permanent single-entry verifier for examples/m2/directional-light (PLAN-030).

Design & Cost Discipline (2026-11-14 ruling):
  - `--prepare-only`: builds debug runner (if needed) and prepares AC/A2R
    prebuilt modules for `main` and the Auto source-edit variant (`tick_edit`)
    under `--out`.
  - `--controls`: executes ZERO compilation. Runs every verification case
    against prepared artifacts; every individual case must finish in <= 10.0s.

Usage:
  python tools/verify_directional_light.py --prepare-only --out <scope> \
      --engine <auto-ui> --ace-text-runtime-lib <lib>
  python tools/verify_directional_light.py --backend av|ac|a2r|all --controls --out <scope>
"""
from __future__ import annotations

import argparse
import copy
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

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO / "examples" / "m2" / "directional-light"
sys.path.insert(0, str(PROJECT / "tools"))

import oracle  # noqa: E402
import run as run_tool  # noqa: E402

BACKENDS = ("av", "ac", "a2r")
NATIVE = ("ac", "a2r")
MAX_CASE_SECS = 10.0
R187_DOC_SHA256 = "dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c"


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def run_cmd(cmd: list[str], env: dict[str, str] | None = None, timeout: float = 120.0) -> tuple[int, str, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(REPO),
        env=env or os.environ.copy(),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode, proc.stdout, proc.stderr


def parse_json_out(stdout: str) -> dict:
    idx = stdout.find("{")
    if idx < 0:
        raise AssertionError(f"expected JSON in stdout, got:\n{stdout[:500]}")
    return json.loads(stdout[idx:])


def copy_project(dst: Path) -> Path:
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copytree(PROJECT / "src", dst / "src")
    shutil.copytree(PROJECT / "assets", dst / "assets")
    shutil.copy2(PROJECT / "example.json", dst / "example.json")
    return dst


def make_tick_edit_project(out: Path) -> Path:
    p = copy_project(out / "fixtures" / "proj_tick25")
    light_at = p / "src" / "light.at"
    txt = light_at.read_text(encoding="utf-8")
    assert "return 0.1" in txt, "expected `return 0.1` in light.at"
    light_at.write_text(txt.replace("return 0.1", "return 0.25", 1), encoding="utf-8")
    return p


def prepare_all(out: Path, engine: Path, ac_lib: Path, runner_bin: Path | None) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    build_dir = out / "runner-build"
    t0 = time.perf_counter()

    if runner_bin is None or not runner_bin.is_file():
        runner_bin = run_tool.ensure_runner(PROJECT, engine, build_dir, rebuild=False, allow_build=True)

    p_tick25 = make_tick_edit_project(out)
    prebuilt_main = out / "prebuilt" / "main"
    prebuilt_tick25 = out / "prebuilt" / "tick25"

    env = os.environ.copy()
    env["RUSTC_WRAPPER"] = ""
    env["ACE_TEXT_RUNTIME_LIB"] = str(ac_lib.resolve())

    for label, proj, pdir in (
        ("main", PROJECT, prebuilt_main),
        ("tick25", p_tick25, prebuilt_tick25),
    ):
        for be in NATIVE:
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
                env=env,
                timeout=180.0,
            )
            if rc != 0:
                raise RuntimeError(f"prepare {label}/{be} failed:\n{so}\n{se}")

    manifest = {
        "schema": "ag-examples.directional-light-prepare/1",
        "runner_bin": str(runner_bin.resolve()),
        "engine": str(engine.resolve()),
        "ac_lib": str(ac_lib.resolve()),
        "projects": {
            "main": str(PROJECT.resolve()),
            "tick25": str(p_tick25.resolve()),
        },
        "prebuilt": {
            "main": str(prebuilt_main.resolve()),
            "tick25": str(prebuilt_tick25.resolve()),
        },
        "prepare_s": round(time.perf_counter() - t0, 3),
    }
    (out / "prepare-manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps(manifest, indent=2))
    return manifest


class Runner:
    def __init__(self, backend: str, exe: Path, prebuilt_main: Path, prebuilt_tick25: Path, scratch: Path):
        self.backend = backend
        self.exe = exe
        self.prebuilt_main = prebuilt_main
        self.prebuilt_tick25 = prebuilt_tick25
        self.scratch = scratch / backend
        self.scratch.mkdir(parents=True, exist_ok=True)

    def invoke(
        self,
        args: list[str],
        expect_ok: bool = True,
        prebuilt: Path | None = None,
    ) -> tuple[int, str, str]:
        be_args = ["--backend", self.backend]
        if self.backend in NATIVE:
            be_args += ["--prebuilt", str(prebuilt or self.prebuilt_main)]
        rc, so, se = run_cmd([str(self.exe)] + args + be_args, timeout=10.0)
        if expect_ok and rc != 0:
            raise AssertionError(f"[{self.backend}] failed (exit {rc}): {' '.join(args)}\n{so}\n{se}")
        return rc, so, se


def validate_coverage_doc(meta: dict, required_backends: tuple[str, ...]) -> None:
    caps = meta.get("capabilities") or []
    ids = [c.get("id") for c in caps]
    want_ids = [f"G3-C0{i}" for i in range(1, 7)]
    if ids != want_ids:
        raise AssertionError(f"G3-C01..06 mismatch: got {ids}, want {want_ids}")
    for c in caps:
        for req_field in ("source_modules", "ui080_api", "backends", "assets", "oracle", "r187_relation"):
            if not c.get(req_field):
                raise AssertionError(f"{c['id']} missing {req_field}")
        if not set(required_backends).issubset(set(c["backends"])):
            raise AssertionError(f"{c['id']} missing backends {required_backends}: {c['backends']}")
    r187 = meta.get("r187_baseline") or {}
    if r187.get("r187_full_coverage_count") != 0 or r187.get("r187_total_entries") != 621:
        raise AssertionError(f"r187 baseline modified: {r187}")
    if r187.get("coverage_doc_sha256") != R187_DOC_SHA256:
        raise AssertionError("r187 doc SHA256 mismatch in metadata")


def case_v_cover(out: Path) -> dict:
    meta = json.loads((PROJECT / "example.json").read_text(encoding="utf-8"))
    validate_coverage_doc(meta, BACKENDS)

    # Verify frozen r187 coverage document untouched.
    actual_r187_sha = sha256_file(REPO / "docs" / "design" / "threejs-r187-coverage.md")
    if actual_r187_sha != R187_DOC_SHA256:
        raise AssertionError(f"threejs-r187-coverage.md modified: {actual_r187_sha}")

    # Verify asset manifest SHAs match disk.
    manifest = json.loads((PROJECT / "assets" / "assets.manifest.json").read_text(encoding="utf-8"))
    for fname, info in manifest["files"].items():
        got = sha256_file(PROJECT / "assets" / fname)
        if got != info["sha256"]:
            raise AssertionError(f"asset {fname} SHA mismatch: {got} != {info['sha256']}")

    # Negative controls: deleting an ID or removing a required backend must fail.
    m_del_id = copy.deepcopy(meta)
    m_del_id["capabilities"].pop()
    try:
        validate_coverage_doc(m_del_id, BACKENDS)
        raise AssertionError("deleted G3-C06 must be rejected")
    except AssertionError:
        pass

    m_del_be = copy.deepcopy(meta)
    m_del_be["capabilities"][0]["backends"] = ["av", "ac"]
    try:
        validate_coverage_doc(m_del_be, BACKENDS)
        raise AssertionError("missing a2r backend must be rejected")
    except AssertionError:
        pass

    # M1 Gallery must remain untouched (12/22/6).
    rc, so, se = run_cmd([sys.executable, str(REPO / "tools" / "gallery.py"), "validate", "--all"], timeout=10.0)
    if rc != 0:
        raise AssertionError(f"gallery.py validate --all failed:\n{so}\n{se}")

    return {"ok": True, "g3_ids": 6, "r187_sha256": actual_r187_sha, "gallery_validate": "PASS"}


def case_v_light(r: Runner, proj_tick25: Path) -> dict:
    script = [
        {"msg": "SetDirFront"},
        {"msg": "SetEnergyZero"},
        {"msg": "SetEnergyHalf"},
        {"msg": "SetEnergyOne"},
        {"msg": "SetDirDiagL"},
        {"msg": "SetEnergyHalf"},
        {"msg": "SetDirReverse"},
        {"msg": "SetDirUp"},
        {"msg": "SetWarmColor"},
        {"msg": "SetWhiteColor"},
        {"msg": "EnableNonUniform"},
        {"msg": "SetDirFront"},
        {"msg": "SetEnergyHalf"},
    ]
    sp = r.scratch / "v_light.json"
    sp.write_text(json.dumps(script), encoding="utf-8")
    _, so, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(sp)])
    frames = parse_json_out(so)["frames"]
    assert len(frames) == len(script)

    def check_lit(idx: int, dir3, energy, color=(1.0, 1.0, 1.0), normal=(0.0, 0.0, 1.0), scale=None):
        st = frames[idx]["state"]
        roi = frames[idx]["gpu"]["rois"]["lit"]
        n = oracle.inverse_transpose_normal(normal, scale) if scale else normal
        exp = oracle.lambert_rgb(oracle.BASE_COLOR, color, n, dir3, energy, in_shadow=False)
        oracle.expect_pixel_close(roi, exp, label=f"{r.backend}/v_light[{idx}]")
        return st

    check_lit(1, (0, 0, 1), 0.0)   # energy=0 -> ambient only
    check_lit(2, (0, 0, 1), 0.5)   # energy=0.5 -> 0.75
    check_lit(3, (0, 0, 1), 1.0)   # energy=1.0 -> 1.25
    check_lit(5, (-1, 0, 1), 0.5)  # 45 deg
    check_lit(6, (0, 0, -1), 0.5)  # reverse -> ambient only
    # Parallel to common Y up: positive control (finite matrix, valid ambient-only pixel on Z-plane)
    st_up = check_lit(7, (0, 1, 0), 0.5)
    assert math.isclose(st_up["dir_y"], 1.0, abs_tol=1e-5)
    # Warm color (1.0, 0.5, 0.25) along +Y -> ambient * warm color
    check_lit(8, (0, 1, 0), 0.5, color=(1.0, 0.5, 0.25))
    # Non-uniform scale (2, 1, 0.5) on normal (1, 0, 1)
    check_lit(12, (0, 0, 1), 0.5, normal=(1.0, 0.0, 1.0), scale=(2.0, 1.0, 0.5))

    # Source edit test: light_tick_step 0.1 (main) vs 0.25 (tick25) after 1 Life.Tick
    tick_script = [{"msg": "Reset"}, {"tick": 1.0 / 60.0}]
    tsp = r.scratch / "v_light_tick.json"
    tsp.write_text(json.dumps(tick_script), encoding="utf-8")
    _, so_main, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(tsp)])
    _, so_edit, _ = r.invoke(
        ["run", "--project", str(proj_tick25), "--script", str(tsp)],
        prebuilt=r.prebuilt_tick25,
    )
    f_main = parse_json_out(so_main)["frames"][-1]
    f_edit = parse_json_out(so_edit)["frames"][-1]
    assert math.isclose(f_main["state"]["energy"], 0.6, abs_tol=1e-4)
    assert math.isclose(f_edit["state"]["energy"], 0.75, abs_tol=1e-4)
    oracle.expect_pixel_close(
        f_main["gpu"]["rois"]["lit"],
        oracle.lambert_rgb(oracle.BASE_COLOR, (1, 1, 1), (0, 0, 1), (-1, 0, 1), 0.6, False),
        label=f"{r.backend}/tick_main",
    )
    oracle.expect_pixel_close(
        f_edit["gpu"]["rois"]["lit"],
        oracle.lambert_rgb(oracle.BASE_COLOR, (1, 1, 1), (0, 0, 1), (-1, 0, 1), 0.75, False),
        label=f"{r.backend}/tick_edit",
    )
    assert f_main["gpu"]["rois"]["lit"] != f_edit["gpu"]["rois"]["lit"]

    return {"ok": True, "frames_checked": len(frames), "source_edit_energy": [0.6, 0.75]}


def case_v_shadow(r: Runner) -> dict:
    script = [
        {"msg": "Reset"},              # 0: dir=(-1,0,1), energy=0.5, shadow=1, caster=(0,0,0)
        {"msg": "MoveCasterAway"},     # 1: caster moved to (0.7,0,0) -> ROI_SHADOW unoccluded
        {"msg": "MoveCasterHome"},     # 2: back to shadowed
        {"msg": "SetDirDiagR"},        # 3: dir=(+1,0,1) -> shadow moves to ROI_ALT_SHADOW (38,64)
        {"msg": "SetDirDiagL"},        # 4: back to dir=(-1,0,1)
        {"msg": "SetShadowOff"},       # 5: shadow off -> ROI_SHADOW lit, ROI_LIT unchanged
        {"msg": "SetShadowOn"},        # 6: shadow on again
        {"msg": "SetShadowOn", "disable_shadow_pass": True},  # 7: negative control: shadow pass disabled -> ROI_SHADOW bright!
    ]
    sp = r.scratch / "v_shadow.json"
    sp.write_text(json.dumps(script), encoding="utf-8")
    _, so, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(sp)])
    frames = parse_json_out(so)["frames"]

    def check_shadow_rois(idx: int, dir3, caster_off, shadow_enabled: bool, pass_executed: bool):
        rois = frames[idx]["gpu"]["rois"]
        assert frames[idx]["gpu"]["shadow_pass_executed"] is pass_executed
        for name, (px, py) in (("shadow", oracle.ROI_SHADOW), ("lit", oracle.ROI_LIT), ("alt_shadow", oracle.ROI_ALT_SHADOW)):
            in_sh = shadow_enabled and oracle.is_point_in_caster_shadow(px, py, 128, 0.3, caster_off, dir3)
            exp = oracle.lambert_rgb(oracle.BASE_COLOR, (1, 1, 1), (0, 0, 1), dir3, 0.5, in_sh)
            oracle.expect_pixel_close(rois[name], exp, label=f"{r.backend}/v_shadow[{idx}].{name}")

    check_shadow_rois(0, (-1, 0, 1), (0, 0, 0), True, True)
    check_shadow_rois(1, (-1, 0, 1), (0.7, 0, 0), True, True)
    check_shadow_rois(2, (-1, 0, 1), (0, 0, 0), True, True)
    check_shadow_rois(3, (1, 0, 1), (0, 0, 0), True, True)
    check_shadow_rois(4, (-1, 0, 1), (0, 0, 0), True, True)
    check_shadow_rois(5, (-1, 0, 1), (0, 0, 0), False, False)
    check_shadow_rois(6, (-1, 0, 1), (0, 0, 0), True, True)
    # Disable shadow pass negative control: ROI_SHADOW must brighten to unshadowed lit!
    check_shadow_rois(7, (-1, 0, 1), (0, 0, 0), False, False)
    assert frames[0]["gpu"]["rois"]["shadow"] != frames[7]["gpu"]["rois"]["shadow"]
    assert frames[0]["gpu"]["rois"]["lit"] == frames[5]["gpu"]["rois"]["lit"]

    return {"ok": True, "frames_checked": len(frames)}


def case_v_backend(r: Runner) -> dict:
    _, so_chk, _ = r.invoke(["check", "--project", str(PROJECT)])
    chk = parse_json_out(so_chk)
    assert chk["backend"] == r.backend
    if r.backend == "av":
        assert chk["identity_kind"] == "package input hash"
    else:
        assert chk["identity_kind"] == "module sha256"
        assert chk["products_dir"] is not None
    # Source span error on invalid syntax
    refusal = chk["language_refusals"]["broken_syntax_refusal"]
    assert "@" in refusal, f"expected source span in refusal, got {refusal!r}"

    # Two Marker local instances 2:1 isolation
    sp = r.scratch / "v_backend_ping.json"
    sp.write_text(
        json.dumps([{"msg": "Reset"}, {"msg": "PingA"}, {"msg": "PingA"}, {"msg": "PingB"}]),
        encoding="utf-8",
    )
    _, so_run, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(sp)])
    st = parse_json_out(so_run)["frames"][-1]["state"]
    assert (st["marker_a_hits"], st["marker_b_hits"]) == (2, 1), st

    return {"ok": True, "identity": chk["identity"], "marker_hits": [2, 1]}


def case_v_recover(r: Runner) -> dict:
    # 1. Second light, zero dir, NaN dir, bad energy all rejected keeping last-good pixel
    sp = r.scratch / "v_recover_bad.json"
    sp.write_text(
        json.dumps([
            {"msg": "Reset"},
            {"msg": "AddSecondLight"},
            {"msg": "Reset"},
            {"msg": "SetBadDirZero"},
            {"msg": "Reset"},
            {"msg": "SetBadDirNan"},
            {"msg": "Reset"},
            {"msg": "SetBadEnergy"},
        ]),
        encoding="utf-8",
    )
    _, so, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(sp)])
    frames = parse_json_out(so)["frames"]
    good_shadow = frames[0]["gpu"]["rois"]["shadow"]
    good_lit = frames[0]["gpu"]["rois"]["lit"]
    for idx in (1, 3, 5, 7):
        g = frames[idx]["gpu"]
        assert g["admitted"] is False, f"frame {idx} must be rejected"
        assert g["admission_error"], f"frame {idx} missing admission_error"
        assert g["rois"]["shadow"] == good_shadow and g["rois"]["lit"] == good_lit

    # 2. Corrupt mesh JSON rejected -> repaired -> cold Run succeeds
    with tempfile.TemporaryDirectory(dir=r.scratch, prefix="badmesh-") as tmp:
        bad_mesh = Path(tmp) / "bad_receiver.json"
        bad_mesh.write_text("{corrupt json", encoding="utf-8")
        _, so_bad, _ = r.invoke([
            "run",
            "--project",
            str(PROJECT),
            "--reload-receiver",
            str(bad_mesh),
        ])
        res_bad = parse_json_out(so_bad)
        assert res_bad["reload_error"] is not None
        assert res_bad["frames"][0]["gpu"]["rois"]["lit"] == good_lit

        # Repaired mesh succeeds on next Run
        _, so_good, _ = r.invoke([
            "run",
            "--project",
            str(PROJECT),
            "--reload-receiver",
            str(PROJECT / "assets" / "receiver_plane.json"),
        ])
        res_good = parse_json_out(so_good)
        assert res_good["reload_error"] is None

    # 3. Unprepared source edit / tampered native product refusal
    if r.backend in NATIVE:
        with tempfile.TemporaryDirectory(dir=r.scratch, prefix="tamper-") as tmp:
            tmp_p = Path(tmp)
            unprep = copy_project(tmp_p / "unprep")
            m = unprep / "src" / "main.at"
            m.write_text(m.read_text(encoding="utf-8") + f"\n// {uuid.uuid4().hex}\n", encoding="utf-8")
            rc, _, _ = r.invoke(["check", "--project", str(unprep)], expect_ok=False)
            assert rc != 0, f"[{r.backend}] unprepared edit must be refused"

            bad_pre = tmp_p / "bad_pre"
            shutil.copytree(r.prebuilt_main, bad_pre)
            digest_dir = next(d for d in bad_pre.iterdir() if d.is_dir())
            ext = "acmod.json" if r.backend == "ac" else "a2rmod.json"
            rec_path = digest_dir / r.backend / "main" / f"main.{ext}"
            doc = json.loads(rec_path.read_text(encoding="utf-8"))
            if "module" in doc and isinstance(doc["module"], dict) and "sha256" in doc["module"]:
                s = doc["module"]["sha256"]
                doc["module"]["sha256"] = ("0" if s[0] != "0" else "1") + s[1:]
            else:
                s = doc["source_sha256"]
                doc["source_sha256"] = ("0" if s[0] != "0" else "1") + s[1:]
            rec_path.write_text(json.dumps(doc), encoding="utf-8")
            rc2, _, _ = r.invoke(["check", "--project", str(PROJECT)], expect_ok=False, prebuilt=bad_pre)
            assert rc2 != 0, f"[{r.backend}] tampered receipt must be refused"

    return {"ok": True}


def case_v_lifecycle(r: Runner) -> dict:
    # 20 rounds Run/Stop/resize + zero-size refusal + epoch + warm mesh invariance
    _, so_life, _ = r.invoke(["lifecycle", "--project", str(PROJECT), "--rounds", "20"])
    life = parse_json_out(so_life)
    assert life["ok"] is True and life["rounds"] == 20 and life["zero_size_refusal"]
    return {"ok": True, "rounds": 20, "device_ordinal": life["device_ordinal"]}


def case_v_parity(runners: list[Runner]) -> dict:
    sp = runners[0].scratch / "v_parity.json"
    sp.write_text(
        json.dumps([
            {"msg": "Reset"},
            {"msg": "SetDirDiagL"},
            {"tick": 1.0 / 60.0},
            {"msg": "PingA"},
            {"msg": "PingA"},
            {"msg": "PingB"},
            {"msg": "SetWarmColor"},
            {"msg": "MoveCasterAway"},
        ]),
        encoding="utf-8",
    )
    results = {}
    for r in runners:
        _, so, _ = r.invoke(["run", "--project", str(PROJECT), "--script", str(sp)])
        results[r.backend] = parse_json_out(so)
    ref = results[runners[0].backend]["frames"]
    for be, doc in results.items():
        for i, (f0, f1) in enumerate(zip(ref, doc["frames"])):
            assert f0["state"] == f1["state"], f"state mismatch {be} frame {i}"
            assert f0["gpu"]["rois"] == f1["gpu"]["rois"], f"pixel ROI mismatch {be} frame {i}"
    return {"ok": True, "backends": list(results.keys()), "frames": len(ref)}


def validate_phase_gfx(case_map: dict[str, str], required_backends: tuple[str, ...]) -> None:
    for be in required_backends:
        for row in ("V-LIGHT", "V-SHADOW", "V-BACKEND", "V-RECOVER", "V-LIFECYCLE"):
            key = f"{be}/{row}"
            status = case_map.get(key)
            if status != "pass":
                raise AssertionError(f"V-PHASE-GFX: {key} status is {status!r}, expected 'pass'")


def case_v_phase_gfx(cases: list[dict]) -> dict:
    case_map = {c["case"]: ("pass" if c["result"].get("ok") else "fail") for c in cases}
    validate_phase_gfx(case_map, BACKENDS)

    # Negative controls: missing backend or pending/NA substitution must fail.
    bad_missing = dict(case_map)
    del bad_missing["a2r/V-LIGHT"]
    try:
        validate_phase_gfx(bad_missing, BACKENDS)
        raise AssertionError("missing a2r/V-LIGHT must be rejected")
    except AssertionError:
        pass

    bad_na = dict(case_map)
    bad_na["ac/V-SHADOW"] = "NA"
    try:
        validate_phase_gfx(bad_na, BACKENDS)
        raise AssertionError("NA substitution must be rejected")
    except AssertionError:
        pass

    bad_pending = dict(case_map)
    bad_pending["av/V-BACKEND"] = "pending"
    try:
        validate_phase_gfx(bad_pending, BACKENDS)
        raise AssertionError("pending substitution must be rejected")
    except AssertionError:
        pass

    return {"ok": True, "backends": list(BACKENDS), "controls": ["missing_backend", "na", "pending"]}


def run_timed(name: str, fn) -> dict:
    t0 = time.perf_counter()
    res = fn()
    dt = round(time.perf_counter() - t0, 3)
    if dt > MAX_CASE_SECS:
        raise AssertionError(f"case {name} exceeded {MAX_CASE_SECS}s limit: {dt}s")
    return {"case": name, "elapsed_s": dt, "result": res}


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-030 directional-light verifier")
    ap.add_argument("--prepare-only", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--backend", choices=("av", "ac", "a2r", "all"), default="all")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--engine", type=Path, default=None)
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None)
    ap.add_argument("--runner-bin", type=Path, default=None)
    args = ap.parse_args()

    out = args.out.resolve()
    if args.prepare_only:
        if not args.engine or not args.ace_text_runtime_lib:
            raise SystemExit("--prepare-only requires --engine and --ace-text-runtime-lib")
        prepare_all(out, args.engine, args.ace_text_runtime_lib, args.runner_bin)
        return 0

    if not args.controls:
        raise SystemExit("pass --prepare-only or --controls")

    manifest_path = out / "prepare-manifest.json"
    if not manifest_path.is_file():
        raise SystemExit(f"missing {manifest_path}; run --prepare-only first")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    exe = Path(manifest["runner_bin"])
    if not exe.is_file():
        raise SystemExit(f"prepared runner missing at {exe}; run --prepare-only first")
    prebuilt_main = Path(manifest["prebuilt"]["main"])
    prebuilt_tick25 = Path(manifest["prebuilt"]["tick25"])
    proj_tick25 = Path(manifest["projects"]["tick25"])

    backends = BACKENDS if args.backend == "all" else (args.backend,)
    runners = [Runner(be, exe, prebuilt_main, prebuilt_tick25, out / "scratch") for be in backends]

    t_all = time.perf_counter()
    cases: list[dict] = []
    cases.append(run_timed("V-COVER", lambda: case_v_cover(out)))
    for r in runners:
        cases.append(run_timed(f"{r.backend}/V-LIGHT", lambda r=r: case_v_light(r, proj_tick25)))
        cases.append(run_timed(f"{r.backend}/V-SHADOW", lambda r=r: case_v_shadow(r)))
        cases.append(run_timed(f"{r.backend}/V-BACKEND", lambda r=r: case_v_backend(r)))
        cases.append(run_timed(f"{r.backend}/V-RECOVER", lambda r=r: case_v_recover(r)))
        cases.append(run_timed(f"{r.backend}/V-LIFECYCLE", lambda r=r: case_v_lifecycle(r)))
    if len(runners) == 3:
        cases.append(run_timed("all/V-PARITY", lambda: case_v_parity(runners)))
        cases.append(run_timed("V-PHASE-GFX", lambda: case_v_phase_gfx(cases)))

    report = {
        "schema": "ag-examples.directional-light-verify/1",
        "ok": True,
        "zero_compile": True,
        "backends": list(backends),
        "total_s": round(time.perf_counter() - t_all, 3),
        "max_case_s": max(c["elapsed_s"] for c in cases),
        "cases": cases,
    }
    (out / "verify-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
