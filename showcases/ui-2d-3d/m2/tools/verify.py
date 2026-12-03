#!/usr/bin/env python3
"""PLAN-031 T-04 verifier for showcases/ui-2d-3d/m2 (AV / AC / A2R).

--prepare-only: builds debug runner + precompiles AC/A2R modules.
--controls: zero-compile V-M2-MIX, V-M2-RECOVER, V-M2-PARITY, all <= 10.0s.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

M2_DIR = Path(__file__).resolve().parents[1]
REPO = M2_DIR.parents[2]
BACKENDS = ("av", "ac", "a2r")
MAX_CASE_SECS = 10.0


def ensure_debug_runner(engine: Path, build_dir: Path) -> Path:
    driver = engine / "experimental" / "autographics-auto-driver"
    agp = engine / "experimental" / "autographics-prototype"
    sdk = driver / ".sdk-source" / "experimental" / "ace" / "crates"
    manifest_dir = build_dir / "manifest"
    target_dir = build_dir / "target"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(parents=True, exist_ok=True)

    src_cfg = driver / ".cargo" / "config.toml"
    dst_cfg_dir = manifest_dir / ".cargo"
    dst_cfg_dir.mkdir(parents=True, exist_ok=True)
    if src_cfg.is_file():
        shutil.copy2(src_cfg, dst_cfg_dir / "config.toml")

    def tp(p: Path) -> str:
        return p.resolve().as_posix()

    cargo_toml = f"""[workspace]

[package]
name = "age-showcase-m2-runner"
version = "0.1.0"
edition = "2021"
publish = false

[[bin]]
name = "age-showcase-m2-runner"
path = "{tp(M2_DIR / 'runner' / 'src' / 'main.rs')}"

[dependencies]
autographics-auto-driver = {{ path = "{tp(driver)}" }}
agp = {{ path = "{tp(agp)}" }}
ace-av = {{ path = "{tp(sdk / 'av')}" }}
ace-av-core = {{ path = "{tp(sdk / 'av-core')}" }}
ace-core = {{ path = "{tp(sdk / 'core')}" }}
ace-lowering = {{ path = "{tp(sdk / 'lowering')}" }}
glam = "0.34"
serde = {{ version = "1", features = ["derive"] }}
serde_json = "1"
sha2 = "0.10"

[profile.dev]
debug = 0
"""
    manifest_path = manifest_dir / "Cargo.toml"
    manifest_path.write_text(cargo_toml, encoding="utf-8")
    lock_dst = manifest_dir / "Cargo.lock"
    if not lock_dst.is_file() and (driver / "Cargo.lock").is_file():
        shutil.copy2(driver / "Cargo.lock", lock_dst)

    env = os.environ.copy()
    env["RUSTC_WRAPPER"] = ""
    res = subprocess.run(
        ["cargo", "build", "--offline", "--manifest-path", str(manifest_path), "--target-dir", str(target_dir)],
        env=env,
    )
    if res.returncode != 0:
        raise SystemExit(res.returncode)
    return target_dir / "debug" / "age-showcase-m2-runner.exe"


def run_timed(name: str, fn) -> dict:
    t0 = time.perf_counter()
    res = fn()
    dt = round(time.perf_counter() - t0, 3)
    if dt > MAX_CASE_SECS:
        raise AssertionError(f"{name} exceeded {MAX_CASE_SECS}s: {dt}s")
    return {"case": name, "elapsed_s": dt, "result": res}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prepare-only", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--backend", choices=("av", "ac", "a2r", "all"), default="all")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--engine", type=Path, default=None)
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None)
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if args.prepare_only:
        assert args.engine and args.ace_text_runtime_lib
        t0 = time.perf_counter()
        exe = ensure_debug_runner(args.engine, out / "runner-build")
        prebuilt = out / "prebuilt"
        env = os.environ.copy()
        env["RUSTC_WRAPPER"] = ""
        env["ACE_TEXT_RUNTIME_LIB"] = str(args.ace_text_runtime_lib.resolve())
        for be in ("ac", "a2r"):
            proc = subprocess.run(
                [str(exe), "prepare", "--backend", be, "--project", str(M2_DIR), "--out", str(prebuilt)],
                env=env, capture_output=True, text=True, timeout=180.0,
            )
            if proc.returncode != 0:
                raise RuntimeError(f"prepare {be} failed:\n{proc.stdout}\n{proc.stderr}")
        m = {"runner_bin": str(exe), "prebuilt": str(prebuilt), "prepare_s": round(time.perf_counter() - t0, 3)}
        (out / "prepare-manifest.json").write_text(json.dumps(m, indent=2), encoding="utf-8")
        print(json.dumps(m, indent=2))
        return 0

    assert args.controls
    m = json.loads((out / "prepare-manifest.json").read_text(encoding="utf-8"))
    exe = Path(m["runner_bin"])
    prebuilt = Path(m["prebuilt"])
    backends = BACKENDS if args.backend == "all" else (args.backend,)

    cases = []
    mix_outputs = {}
    for be in backends:
        extra = ["--backend", be] + (["--prebuilt", str(prebuilt)] if be != "av" else [])

        def do_mix(be=be, extra=extra):
            proc = subprocess.run([str(exe), "mix", "--project", str(M2_DIR)] + extra, capture_output=True, text=True, timeout=10.0)
            if proc.returncode != 0:
                raise AssertionError(f"{be} mix failed:\n{proc.stdout}\n{proc.stderr}")
            doc = json.loads(proc.stdout)
            st = doc["state"]
            assert (st["starts"], st["ticks"], st["frames"]) == (1, 5, 3), st
            assert (st["probe_a_hits"], st["probe_b_hits"]) == (2, 1), st
            assert st["crop_phase"] == 1 and abs(st["crop_age"] - 5.0) < 1e-4, st
            assert abs(st["light_energy"] - 1.0) < 1e-4, st
            assert st["focus_target"] == 2, st
            assert doc["map"]["solid_2_3"] is True and doc["map"]["solid_5_5"] is False, doc
            assert doc["map"]["visible_tiles"] >= 1, doc
            assert doc["asset"]["uploaded_meshes"] == 1 and doc["asset"]["shared_instances"] == 2, doc
            assert doc["pbr_center_px"] != doc["center_px"], doc
            assert abs(doc["clip"]["x_at_025"] - 2.5) < 1e-4, doc
            assert abs(doc["clip"]["x_half_blend"] - 7.5) < 1e-4, doc
            mix_outputs[be] = doc
            return {
                "ok": True,
                "center_px": doc["center_px"],
                "pbr_center_px": doc["pbr_center_px"],
                "map": doc["map"],
                "asset": doc["asset"],
                "clip": doc["clip"],
            }

        def do_recover(be=be, extra=extra):
            proc = subprocess.run([str(exe), "reset-check", "--project", str(M2_DIR)] + extra, capture_output=True, text=True, timeout=10.0)
            if proc.returncode != 0:
                raise AssertionError(f"{be} reset-check failed:\n{proc.stdout}\n{proc.stderr}")
            return json.loads(proc.stdout)

        cases.append(run_timed(f"{be}/V-M2-MIX", do_mix))
        cases.append(run_timed(f"{be}/V-M2-RECOVER", do_recover))

    if "av" in backends:
        def do_body_edit():
            proc = subprocess.run(
                [str(exe), "body-edit", "--backend", "av", "--project", str(M2_DIR)],
                capture_output=True, text=True, timeout=10.0,
            )
            if proc.returncode != 0:
                raise AssertionError(f"av body-edit failed:\n{proc.stdout}\n{proc.stderr}")
            doc = json.loads(proc.stdout)
            assert doc["ok"] and doc["same_pid"] and doc["bad_edit_rejected"], doc
            assert doc["before_phase"] == 1 and doc["after_edit_phase"] == 2, doc
            assert doc["preserved_phase"] == 2 and doc["recovered_phase"] == 2, doc
            return doc

        cases.append(run_timed("av/V-M2-BODY-EDIT", do_body_edit))

    if len(backends) == 3:
        def do_parity():
            ref = mix_outputs["av"]
            for be in ("ac", "a2r"):
                assert mix_outputs[be]["state"] == ref["state"]
                assert mix_outputs[be]["center_px"] == ref["center_px"]
                assert mix_outputs[be]["pbr_center_px"] == ref["pbr_center_px"]
                assert mix_outputs[be]["map"] == ref["map"]
                assert mix_outputs[be]["asset"] == ref["asset"]
                assert mix_outputs[be]["clip"] == ref["clip"]
            return {"ok": True, "backends": list(backends)}
        cases.append(run_timed("all/V-M2-PARITY", do_parity))

    report = {
        "schema": "ag-examples.showcase-m2-verify/1",
        "ok": True,
        "zero_compile": True,
        "max_case_s": max(c["elapsed_s"] for c in cases),
        "cases": cases,
    }
    (out / "showcase-m2-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
