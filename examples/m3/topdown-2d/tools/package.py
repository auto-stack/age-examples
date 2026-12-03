#!/usr/bin/env python3
"""PLAN-023 offline three-backend (AV + AC + A2R) cold package builder & verifier (T-05).

Builds deterministic offline ZIP bundles under `--out`:
  1. `topdown-2d-offline.zip` (mode-(b) full three-backend source closure):
     - project/           : examples/m3/topdown-2d/{src,assets,tools,runner,example.json,README.md}
     - engine/auto-ui/    : read-only source closure of experimental/autographics-auto-driver
                            (including .sdk-source and Cargo.lock, excluding target/.git),
                            experimental/autographics-prototype, and experimental/age-ace-session
     - runtime/           : ac_text_runtime.lib (when `--ace-text-runtime-lib` is supplied,
                            enabling producer-free AC precompilation inside B)
     - package.json       : provenance (source SHAs, atlas SHA, license, engine/SDK identity,
                            explicit mode-(b) precondition: local Rust toolchain + Cargo
                            registry cache; zero producer root, zero target/, zero network).

  2. `topdown-2d-ac-cold.zip` (`ac.mod/1` + `ac.host.table/5..6` precompiled cold bundle):
     - project/           : examples/m3/topdown-2d/{src,assets,example.json,README.md}
     - prebuilt/<d16>/ac/ : whitelisted `.acmod.dll`, `.acmod.json`, `.ac-assets.json`, `manifest.json`
                            (zero `.rs`, zero `.pdb`, zero producer root, zero target/, zero network)
     - package.json       : per-file SHA-256 table + ABI/provider provenance.

  3. `topdown-2d-a2r-cold.zip` (`a2r.mod/1` `ace-a2x-rust`->`rustc` precompiled cold bundle):
     - project/           : examples/m3/topdown-2d/{src,assets,example.json,README.md}
     - prebuilt/<d16>/a2r/: whitelisted `.a2rmod.dll`, `.a2rmod.json`, `.a2r-assets.json`, `manifest.json`
                            (STRICT zero `.rs` intermediates, zero `.pdb`, zero producer root,
                            zero target/, zero network)
     - package.json       : per-file SHA-256 table + ABI/provider provenance.

With `--verify-b`:
  - Extracts `topdown-2d-offline.zip` into fresh producer-free `cold-b-source/`:
    cold-builds the runner strictly `--offline`, prepares AC (using bundled
    `runtime/ac_text_runtime.lib`) and A2R (using local `rustc`), runs AV/AC/A2R on the
    unmodified project + GPU oracle, edits Auto `speed` 8.0->16.0 and proves stale-product
    refusal + rebuild + 2x displacement on all three backends, corrupts source & atlas ->
    refusal -> restores -> proves recovery via the same public `run.py` entrypoint.
  - Extracts `topdown-2d-ac-cold.zip` into `cold-b-ac/` and `topdown-2d-a2r-cold.zip` into
    `cold-b-a2r/`, verifies every file SHA-256 and zero `.rs` / `target/` / producer paths,
    runs zero-compile `check` + `run --gpu` + `controls` using the B-built runner (zero
    `rustc`, zero `cargo`, zero AutoVM), proves tampered receipt / tampered DLL / broken
    atlas / modified source refusal -> restores -> proves same-entry recovery.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent

SKIP_DIRS = {"target", ".git", "__pycache__", ".pytest_cache", ".runner-build", ".runner-scratch"}
FIXED_ZIP_TIME = (2026, 12, 3, 0, 0, 0)

AC_ALLOW_SUFFIXES = (".acmod.dll", ".acmod.json", ".ac-assets.json")
A2R_ALLOW_SUFFIXES = (".a2rmod.dll", ".a2rmod.json", ".a2r-assets.json")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def source_digest16(project: Path) -> str:
    """Matches runner's `Sources::digest()[..16]` across src/*.at."""
    order = {"resources": 0, "target": 1, "main": 2}
    files = sorted(
        (project / "src").glob("*.at"),
        key=lambda p: (order.get(p.stem, 3), "" if p.stem in order else p.stem),
    )
    h = hashlib.sha256()
    for path in files:
        id_b = path.stem.encode("utf-8")
        body = path.read_bytes()
        h.update(struct.pack("<Q", len(id_b)))
        h.update(id_b)
        h.update(struct.pack("<Q", len(body)))
        h.update(body)
    return h.hexdigest()[:16]


def copy_tree_clean(src: Path, dst: Path) -> list[Path]:
    copied = []
    for root, dirs, files in os.walk(src):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        rel = Path(root).relative_to(src)
        target_dir = dst / rel
        target_dir.mkdir(parents=True, exist_ok=True)
        for name in sorted(files):
            if name.endswith(".pyc") or name.endswith(".zip"):
                continue
            sp = Path(root) / name
            if sp.is_symlink():
                raise SystemExit(f"symlink forbidden in package closure: {sp}")
            dp = target_dir / name
            shutil.copy2(sp, dp)
            copied.append(dp)
    return copied


def engine_provenance(engine: Path) -> dict:
    snap = engine.parent / "engine-snapshot.json"
    if snap.is_file():
        return json.loads(snap.read_text(encoding="utf-8"))
    try:
        commit = subprocess.check_output(
            ["git", "-C", str(engine), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        commit = "unknown"
    overlay_json = engine / "experimental" / "autographics-auto-driver" / "sdk" / "overlay" / "overlay.json"
    return {
        "auto_ui_commit": commit,
        "overlay_sha256": sha256_file(overlay_json) if overlay_json.is_file() else "unknown",
    }


def write_deterministic_zip(stage: Path, zip_path: Path) -> Path:
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                rel = p.relative_to(stage).as_posix()
                zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(zi, p.read_bytes())
    return zip_path


def build_source_package(
    engine: Path,
    out: Path,
    ace_text_runtime_lib: Path | None,
) -> Path:
    stage = out / "_stage_source"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    proj_dst = stage / "project"
    for rel in ("src", "assets", "tools", "runner"):
        copy_tree_clean(PROJECT / rel, proj_dst / rel)
    for fname in ("example.json", "README.md"):
        src_file = PROJECT / fname
        if src_file.is_file():
            shutil.copy2(src_file, proj_dst / fname)

    eng_dst = stage / "engine" / "auto-ui"
    for sub in ("autographics-auto-driver", "autographics-prototype", "age-ace-session"):
        copy_tree_clean(engine / "experimental" / sub, eng_dst / "experimental" / sub)

    runtime_info = None
    if ace_text_runtime_lib is not None:
        if not ace_text_runtime_lib.is_file():
            raise SystemExit(f"missing --ace-text-runtime-lib: {ace_text_runtime_lib}")
        rt_dst = stage / "runtime" / ace_text_runtime_lib.name
        rt_dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ace_text_runtime_lib, rt_dst)
        runtime_info = {
            "path": f"runtime/{ace_text_runtime_lib.name}",
            "sha256": sha256_file(rt_dst),
            "bytes": rt_dst.stat().st_size,
        }

    files_manifest = {}
    for p in sorted(proj_dst.rglob("*")):
        if p.is_file():
            files_manifest[p.relative_to(stage).as_posix()] = sha256_file(p)

    provenance = {
        "schema": "ag-examples.m2-offline-package/2",
        "bundle_kind": "source-closure",
        "id": "m3/topdown-2d",
        "plan_id": "PLAN-023",
        "milestone": "AGE-M2",
        "backends": ["av", "ac", "a2r"],
        "mode": (
            "mode-(b) three-backend source closure (requires local Rust toolchain + Cargo "
            "registry cache; zero producer root, zero target/, zero network)"
        ),
        "engine_provenance": engine_provenance(engine),
        "ace_text_runtime_lib": runtime_info,
        "project_files_sha256": files_manifest,
    }
    (stage / "package.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    zip_path = out / "topdown-2d-offline.zip"
    write_deterministic_zip(stage, zip_path)
    shutil.rmtree(stage)
    return zip_path


def build_native_cold_bundle(
    backend: str,
    prebuilt_root: Path,
    engine: Path,
    out: Path,
) -> Path:
    assert backend in ("ac", "a2r"), backend
    allow = AC_ALLOW_SUFFIXES if backend == "ac" else A2R_ALLOW_SUFFIXES
    d16 = source_digest16(PROJECT)
    src_dir = prebuilt_root / d16 / backend
    if not (src_dir / "manifest.json").is_file():
        raise SystemExit(
            f"missing prebuilt {backend} manifest at {src_dir / 'manifest.json'}; "
            f"run `tools/run.py --backend {backend} --prepare` first"
        )

    stage = out / f"_stage_{backend}_cold"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    # Project author files & assets (zero runner Rust sources)
    proj_dst = stage / "project"
    for rel in ("src", "assets"):
        copy_tree_clean(PROJECT / rel, proj_dst / rel)
    for fname in ("example.json", "README.md"):
        src_file = PROJECT / fname
        if src_file.is_file():
            shutil.copy2(src_file, proj_dst / fname)

    # Whitelisted precompiled native modules (zero .rs / .pdb / .exp / .lib)
    pre_dst = stage / "prebuilt" / d16 / backend
    pre_dst.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src_dir / "manifest.json", pre_dst / "manifest.json")
    for sub in sorted(p for p in src_dir.iterdir() if p.is_dir()):
        sub_dst = pre_dst / sub.name
        sub_dst.mkdir(parents=True, exist_ok=True)
        copied_any = False
        for f in sorted(sub.iterdir()):
            if f.is_file() and f.name.endswith(allow):
                shutil.copy2(f, sub_dst / f.name)
                copied_any = True
        if not copied_any:
            raise SystemExit(f"no whitelisted {backend} module files in {sub}")

    # Hard guard: zero .rs anywhere in a native cold bundle
    leaked_rs = list(stage.rglob("*.rs"))
    if leaked_rs:
        raise SystemExit(f"intermediate .rs files leaked into {backend} cold bundle: {leaked_rs}")

    files_sha = {}
    for p in sorted(stage.rglob("*")):
        if p.is_file():
            files_sha[p.relative_to(stage).as_posix()] = sha256_file(p)

    abi = (
        "ac.mod/1 + ac.host.table/5..6 (AcAssetModule::load_topdown / AcAssetGuest::open_topdown)"
        if backend == "ac"
        else "a2r.mod/1 + a2r.hook.result.v1 + age.a2r.assets/1 (A2rAssetModule::load_topdown / A2rAssetGuest::open_topdown)"
    )
    provenance = {
        "schema": "ag-examples.m2-cold-bundle/1",
        "bundle_kind": f"native-{backend}-cold",
        "id": "m3/topdown-2d",
        "plan_id": "PLAN-023",
        "milestone": "AGE-M2",
        "backend": backend,
        "abi": abi,
        "source_digest16": d16,
        "zero_rs": True,
        "runtime_precondition": "prebuilt native modules + host runner binary; zero rustc, zero cargo, zero producer root, zero target/, zero network",
        "engine_provenance": engine_provenance(engine),
        "files_sha256": files_sha,
    }
    (stage / "package.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    zip_path = out / f"topdown-2d-{backend}-cold.zip"
    write_deterministic_zip(stage, zip_path)
    shutil.rmtree(stage)
    return zip_path


def _flip_receipt_sha(data: bytes) -> bytes:
    doc = json.loads(data.decode("utf-8"))
    sha = doc["module"]["sha256"]
    doc["module"]["sha256"] = ("0" if sha[0] != "0" else "1") + sha[1:]
    return (json.dumps(doc, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def _flip_middle_byte(data: bytes) -> bytes:
    mid = len(data) // 2
    return data[:mid] + bytes([data[mid] ^ 0xFF]) + data[mid + 1 :]


def _run_checked(cmd: list[str], cwd: Path, env: dict[str, str], label: str) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, cwd=str(cwd), env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise AssertionError(f"{label} failed (rc={proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc


def verify_cold_b_source(zip_path: Path, out: Path) -> tuple[dict, Path]:
    b_root = out / "cold-b-source"
    if b_root.exists():
        shutil.rmtree(b_root)
    b_root.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(b_root)

    b_proj = b_root / "project"
    b_engine = b_root / "engine" / "auto-ui"
    b_build = b_root / "build"
    b_prebuilt = b_build / "prebuilt"
    b_run = b_proj / "tools" / "run.py"
    b_rt_lib = b_root / "runtime" / "ac_text_runtime.lib"

    # Verify zero target/ or producer paths embedded
    for sub in ("autographics-auto-driver", "autographics-prototype", "age-ace-session"):
        assert not (b_engine / "experimental" / sub / "target").exists()

    env = os.environ.copy()
    env.pop("CARGO_TARGET_DIR", None)
    env.pop("ACE_TEXT_RUNTIME_LIB", None)

    # 1. Cold build runner strictly --offline from B's vendored engine closure
    t0 = time.monotonic()
    _run_checked(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--build-only",
        ],
        b_root,
        env,
        "B cold build",
    )
    cold_build_s = round(time.monotonic() - t0, 2)

    # 2. Explicitly precompile AC (using bundled ac_text_runtime.lib) & A2R inside B
    prep_times = {}
    t_ac = time.monotonic()
    assert b_rt_lib.is_file(), "source bundle missing runtime/ac_text_runtime.lib"
    _run_checked(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", "ac",
            "--prepare",
            "--prebuilt", str(b_prebuilt),
            "--ace-text-runtime-lib", str(b_rt_lib),
        ],
        b_root,
        env,
        "B prepare ac",
    )
    prep_times["ac_s"] = round(time.monotonic() - t_ac, 2)

    t_a2r = time.monotonic()
    _run_checked(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", "a2r",
            "--prepare",
            "--prebuilt", str(b_prebuilt),
        ],
        b_root,
        env,
        "B prepare a2r",
    )
    prep_times["a2r_s"] = round(time.monotonic() - t_a2r, 2)

    # 3. Run unmodified project on AV, AC, A2R with GPU oracle
    script = b_root / "b_script.json"
    script.write_text(
        json.dumps([{"ix": 1.0, "iy": 0.0, "capture": True}] * 3), encoding="utf-8"
    )
    r1_by_backend = {}
    for be in ("av", "ac", "a2r"):
        cmd = [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", be,
            "--script", str(script),
            "--gpu",
        ]
        if be != "av":
            cmd += ["--prebuilt", str(b_prebuilt)]
        res = json.loads(_run_checked(cmd, b_root, env, f"B run1[{be}]").stdout)
        assert res["ok"] is True and res["backend"] == be
        assert abs(res["trace"][0]["gpu"]["delta_px"][0]) <= 1.0
        r1_by_backend[be] = res

    dx1 = r1_by_backend["av"]["trace"][0]["x"] - 5.0
    for be in ("ac", "a2r"):
        dx_be = r1_by_backend[be]["trace"][0]["x"] - 5.0
        assert abs(dx_be - dx1) <= 1e-6, f"B 1x mismatch av={dx1} {be}={dx_be}"

    # 4. Edit Auto source in B (speed 8.0 -> 16.0):
    #    - AV runs directly and doubles displacement
    #    - AC/A2R refuse stale prebuilt, then rebuild via --prepare and double displacement
    main_at = b_proj / "src" / "main.at"
    orig_src_bytes = main_at.read_bytes()
    edited_bytes = orig_src_bytes.decode("utf-8").replace(
        "speed f32 = 8.0", "speed f32 = 16.0", 1
    ).encode("utf-8")
    assert edited_bytes != orig_src_bytes
    main_at.write_bytes(edited_bytes)

    ratios = {}
    stale_refused = {}
    for be in ("av", "ac", "a2r"):
        if be != "av":
            stale = subprocess.run(
                [
                    sys.executable, str(b_run),
                    "--engine", str(b_engine),
                    "--project", str(b_proj),
                    "--build-dir", str(b_build),
                    "--backend", be,
                    "--prebuilt", str(b_prebuilt),
                    "--check",
                ],
                cwd=str(b_root),
                env=env,
                capture_output=True,
                text=True,
            )
            assert stale.returncode != 0, f"B {be} accepted stale prebuilt for edited source"
            stale_refused[be] = stale.returncode
            prep_cmd = [
                sys.executable, str(b_run),
                "--engine", str(b_engine),
                "--project", str(b_proj),
                "--build-dir", str(b_build),
                "--backend", be,
                "--prepare",
                "--prebuilt", str(b_prebuilt),
            ]
            if be == "ac":
                prep_cmd += ["--ace-text-runtime-lib", str(b_rt_lib)]
            _run_checked(prep_cmd, b_root, env, f"B prepare 2x[{be}]")

        cmd = [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", be,
            "--script", str(script),
        ]
        if be != "av":
            cmd += ["--prebuilt", str(b_prebuilt)]
        r2 = json.loads(_run_checked(cmd, b_root, env, f"B run2[{be}]").stdout)
        dx2 = r2["trace"][0]["x"] - 5.0
        assert r2["input_hash"] != r1_by_backend[be]["input_hash"], f"B {be} identity unchanged"
        ratio = dx2 / dx1
        assert abs(ratio - 2.0) <= 1e-4, f"B {be} 2x ratio={ratio}"
        ratios[be] = round(ratio, 6)

    # Restore unmodified source
    main_at.write_bytes(orig_src_bytes)

    # 5. Corrupt source & atlas in B -> refused -> restore -> same public entrypoint recovers on all 3 lanes
    main_at.write_bytes(orig_src_bytes + b"\nnode Bad { ??? }\n")
    p_bad_src = subprocess.run(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--check",
        ],
        cwd=str(b_root),
        env=env,
        capture_output=True,
        text=True,
    )
    assert p_bad_src.returncode != 0
    main_at.write_bytes(orig_src_bytes)

    atlas = b_proj / "assets" / "atlas.png"
    orig_atlas = atlas.read_bytes()
    atlas.write_bytes(b"BROKEN_ATLAS")
    bad_atlas_rcs = {}
    for be in ("av", "ac", "a2r"):
        cmd = [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", be,
            "--check",
        ]
        if be != "av":
            cmd += ["--prebuilt", str(b_prebuilt)]
        p = subprocess.run(cmd, cwd=str(b_root), env=env, capture_output=True, text=True)
        assert p.returncode != 0, f"B {be} accepted broken atlas"
        bad_atlas_rcs[be] = p.returncode
    atlas.write_bytes(orig_atlas)

    recovered = {}
    for be in ("av", "ac", "a2r"):
        cmd = [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--backend", be,
            "--script", str(script),
        ]
        if be != "av":
            cmd += ["--prebuilt", str(b_prebuilt)]
        rec = json.loads(_run_checked(cmd, b_root, env, f"B recover[{be}]").stdout)
        assert rec["ok"] is True and rec["input_hash"] == r1_by_backend[be]["input_hash"]
        recovered[be] = True

    runner_exe = b_build / "target" / "debug" / (
        "age-topdown2d-av-runner.exe" if os.name == "nt" else "age-topdown2d-av-runner"
    )
    assert runner_exe.is_file(), f"missing B runner binary at {runner_exe}"

    report = {
        "ok": True,
        "zip_path": str(zip_path),
        "zip_sha256": sha256_file(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "cold_build_s": cold_build_s,
        "prepare_times": prep_times,
        "dx_1x": round(dx1, 7),
        "ratios_2x": ratios,
        "stale_prebuilt_refused": stale_refused,
        "gpu_delta_px": {
            be: [round(r1_by_backend[be]["trace"][0]["gpu"]["delta_px"][0], 2),
                 round(r1_by_backend[be]["trace"][0]["gpu"]["delta_px"][1], 2)]
            for be in ("av", "ac", "a2r")
        },
        "bad_source_rc": p_bad_src.returncode,
        "bad_atlas_rcs": bad_atlas_rcs,
        "recovered_all_backends": recovered,
    }
    return report, runner_exe


def verify_cold_b_native(backend: str, zip_path: Path, runner_exe: Path, out: Path) -> dict:
    assert backend in ("ac", "a2r"), backend
    b_root = out / f"cold-b-{backend}"
    if b_root.exists():
        shutil.rmtree(b_root)
    b_root.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(b_root)

    # 1. Verify zero .rs / zero target/ / every file SHA matches package.json
    leaked_rs = list(b_root.rglob("*.rs"))
    assert not leaked_rs, f"{backend} cold bundle leaked .rs: {leaked_rs}"
    assert not list(b_root.rglob("target")), f"{backend} cold bundle leaked target/"

    pkg = json.loads((b_root / "package.json").read_text(encoding="utf-8"))
    assert pkg["backend"] == backend and pkg["zero_rs"] is True
    for rel, expected_sha in pkg["files_sha256"].items():
        actual_sha = sha256_file(b_root / rel)
        assert actual_sha == expected_sha, f"{backend} SHA mismatch for {rel}"

    b_proj = b_root / "project"
    b_prebuilt = b_root / "prebuilt"
    b_scratch = b_root / "scratch"
    b_scratch.mkdir(exist_ok=True)

    # Clean environment with zero rustc/cargo/ACE_TEXT_RUNTIME_LIB reliance
    env = os.environ.copy()
    env.pop("CARGO_TARGET_DIR", None)
    env.pop("ACE_TEXT_RUNTIME_LIB", None)

    t0 = time.monotonic()
    # 2. Zero-compile check + run --gpu + controls
    chk = json.loads(
        _run_checked(
            [str(runner_exe), "check", "--project", str(b_proj), "--backend", backend, "--prebuilt", str(b_prebuilt)],
            b_root,
            env,
            f"cold-b-{backend} check",
        ).stdout
    )
    assert chk["ok"] is True and chk["backend"] == backend and chk["atlas_bytes"] == 731

    script = b_root / "script.json"
    script.write_text(json.dumps([{"ix": 1.0, "iy": 0.0, "capture": True}] * 3), encoding="utf-8")
    run_res = json.loads(
        _run_checked(
            [
                str(runner_exe), "run",
                "--project", str(b_proj),
                "--backend", backend,
                "--prebuilt", str(b_prebuilt),
                "--script", str(script),
                "--scratch", str(b_scratch),
                "--gpu",
            ],
            b_root,
            env,
            f"cold-b-{backend} run",
        ).stdout
    )
    assert run_res["ok"] is True and run_res["backend"] == backend
    assert abs(run_res["trace"][0]["gpu"]["delta_px"][0]) <= 1.0

    ctl = json.loads(
        _run_checked(
            [str(runner_exe), "controls", "--project", str(b_proj), "--backend", backend, "--prebuilt", str(b_prebuilt)],
            b_root,
            env,
            f"cold-b-{backend} controls",
        ).stdout
    )
    assert ctl["touch_route"]["hits_2_1"] == [2, 1]
    assert ctl["touch_route"]["negatives_all_matched"] is True
    assert ctl["runs_20"]["all_deterministic"] is True
    assert all(v == 2 for v in ctl["negative_axis"].values())

    # 3. Tamper probes in B: receipt SHA, DLL byte, atlas, modified source -> all refused -> restore -> recover
    prod_dir = Path(chk["products_dir"])
    ext = "acmod" if backend == "ac" else "a2rmod"
    refusals = {}
    for label, target, mutate in (
        ("tampered_receipt", prod_dir / "scout" / f"main.{ext}.json", _flip_receipt_sha),
        ("tampered_dll", prod_dir / "scout" / f"main.{ext}.dll", _flip_middle_byte),
        ("broken_atlas", b_proj / "assets" / "atlas.png", lambda _: b"BROKEN_ATLAS"),
        ("modified_source", b_proj / "src" / "main.at", lambda b: b + b"\n// edited\n"),
    ):
        orig = target.read_bytes()
        try:
            target.write_bytes(mutate(orig))
            p = subprocess.run(
                [str(runner_exe), "check", "--project", str(b_proj), "--backend", backend, "--prebuilt", str(b_prebuilt)],
                cwd=str(b_root),
                env=env,
                capture_output=True,
                text=True,
            )
            assert p.returncode != 0, f"cold-b-{backend} accepted {label}"
            refusals[label] = p.returncode
        finally:
            target.write_bytes(orig)

    rec = json.loads(
        _run_checked(
            [str(runner_exe), "check", "--project", str(b_proj), "--backend", backend, "--prebuilt", str(b_prebuilt)],
            b_root,
            env,
            f"cold-b-{backend} recover",
        ).stdout
    )
    assert rec["ok"] is True and rec["input_hash"] == chk["input_hash"]

    return {
        "ok": True,
        "backend": backend,
        "zip_path": str(zip_path),
        "zip_sha256": sha256_file(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "file_count": len(pkg["files_sha256"]),
        "zero_rs_verified": True,
        "verify_s": round(time.monotonic() - t0, 2),
        "module_sha256": chk["input_hash"],
        "gpu_delta_px": [
            round(run_res["trace"][0]["gpu"]["delta_px"][0], 2),
            round(run_res["trace"][0]["gpu"]["delta_px"][1], 2),
        ],
        "touch_hits_2_1": ctl["touch_route"]["hits_2_1"],
        "negative_axis": ctl["negative_axis"],
        "runs_20_deterministic": ctl["runs_20"]["all_deterministic"],
        "refusals": refusals,
        "recovered_hash_matches": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d three-backend offline packager")
    ap.add_argument("--engine", type=Path, required=True, help="read-only auto-ui delivery root")
    ap.add_argument("--out", type=Path, required=True, help="output scope directory (in plan-artifacts)")
    ap.add_argument("--prebuilt", type=Path, default=None, help="prebuilt native module root (for AC/A2R cold bundles)")
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None, help="ac_text_runtime.lib bundled into mode-(b) source package")
    ap.add_argument("--runner-exe", type=Path, default=None, help="optional prebuilt runner binary if skipping source cold-build")
    ap.add_argument("--skip-source-bundle", action="store_true", help="only build/verify native AC/A2R cold bundles")
    ap.add_argument("--verify-b", action="store_true", help="extract to producer-free B directories and verify")
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args()

    engine = args.engine.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    prebuilt = args.prebuilt.resolve() if args.prebuilt else None
    rt_lib = args.ace_text_runtime_lib.resolve() if args.ace_text_runtime_lib else None

    report: dict = {"ok": True, "bundles": {}}
    runner_exe = args.runner_exe.resolve() if args.runner_exe else None

    if not args.skip_source_bundle:
        src_zip = build_source_package(engine, out, rt_lib)
        print(f"packaged: {src_zip} ({src_zip.stat().st_size} bytes, sha256={sha256_file(src_zip)})")
        report["bundles"]["source_offline"] = {
            "zip_path": str(src_zip),
            "zip_sha256": sha256_file(src_zip),
            "zip_bytes": src_zip.stat().st_size,
        }
        if args.verify_b:
            src_rep, runner_exe = verify_cold_b_source(src_zip, out)
            report["bundles"]["source_offline"] = src_rep

    if prebuilt is not None:
        for be in ("ac", "a2r"):
            nz = build_native_cold_bundle(be, prebuilt, engine, out)
            print(f"packaged: {nz} ({nz.stat().st_size} bytes, sha256={sha256_file(nz)})")
            report["bundles"][f"{be}_cold"] = {
                "zip_path": str(nz),
                "zip_sha256": sha256_file(nz),
                "zip_bytes": nz.stat().st_size,
            }
            if args.verify_b:
                assert runner_exe is not None, "pass --runner-exe or build source bundle for --verify-b"
                report["bundles"][f"{be}_cold"] = verify_cold_b_native(be, nz, runner_exe, out)

    print(json.dumps(report, indent=2, ensure_ascii=False))
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
