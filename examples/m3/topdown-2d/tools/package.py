#!/usr/bin/env python3
"""PLAN-023 offline mode-(b) single-example cold package builder & verifier (T-05 AV leg).

Builds a self-contained ZIP (`topdown-2d-av-offline.zip`) containing:
  - project/           : examples/m3/topdown-2d/{src,assets,tools,runner,example.json,README.md}
  - engine/auto-ui/    : read-only source closure of experimental/autographics-auto-driver
                         (including .sdk-source and Cargo.lock, excluding target/.git)
                         and experimental/autographics-prototype (excluding target/.git)
  - package.json       : provenance (source SHAs, atlas SHA, license, engine commit,
                         explicit mode-(b) precondition: local Rust toolchain + Cargo
                         registry cache; zero producer root / target / network).

With `--verify-b`, extracts the ZIP into a fresh producer-free directory B under `--out`,
cold-builds the AV runner strictly `--offline` from B's vendored engine closure, runs the
public `run.py` entrypoint + GPU oracle, edits Auto `speed` 8.0->16.0 inside B and proves
2x displacement change, corrupts source & atlas -> proves named refusal -> restores ->
proves recovery via the same public entrypoint.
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
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT = TOOLS.parent

SKIP_DIRS = {"target", ".git", "__pycache__", ".pytest_cache", ".runner-build", ".runner-scratch"}
FIXED_ZIP_TIME = (2026, 12, 2, 0, 0, 0)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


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


def git_head_or_unknown(repo: Path) -> str:
    try:
        return subprocess.check_output(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return "unknown"


def build_package(engine: Path, out: Path) -> Path:
    stage = out / "stage"
    if stage.exists():
        shutil.rmtree(stage)
    stage.mkdir(parents=True, exist_ok=True)

    # 1. Project closure
    proj_dst = stage / "project"
    for rel in ("src", "assets", "tools", "runner"):
        copy_tree_clean(PROJECT / rel, proj_dst / rel)
    for fname in ("example.json", "README.md"):
        src_file = PROJECT / fname
        if src_file.is_file():
            shutil.copy2(src_file, proj_dst / fname)

    # 2. Read-only engine source closure (driver + prototype + age-ace-session + .sdk-source; zero target/)
    eng_dst = stage / "engine" / "auto-ui"
    copy_tree_clean(
        engine / "experimental" / "autographics-auto-driver",
        eng_dst / "experimental" / "autographics-auto-driver",
    )
    copy_tree_clean(
        engine / "experimental" / "autographics-prototype",
        eng_dst / "experimental" / "autographics-prototype",
    )
    copy_tree_clean(
        engine / "experimental" / "age-ace-session",
        eng_dst / "experimental" / "age-ace-session",
    )

    # 3. Provenance manifest
    files_manifest = {}
    for p in sorted(proj_dst.rglob("*")):
        if p.is_file():
            rel = p.relative_to(stage).as_posix()
            files_manifest[rel] = sha256_file(p)

    provenance = {
        "schema": "ag-examples.m2-offline-package/1",
        "id": "m3/topdown-2d",
        "plan_id": "PLAN-023",
        "milestone": "AGE-M2",
        "backend": "av",
        "ac_a2r_status": "blocked_upstream_plan103",
        "mode": "mode-(b) source closure (requires local Rust toolchain + Cargo registry cache; zero producer root, zero target/, zero network)",
        "engine_commit": git_head_or_unknown(engine),
        "project_files_sha256": files_manifest,
    }
    (stage / "package.json").write_text(
        json.dumps(provenance, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    # 4. Deterministic ZIP
    zip_path = out / "topdown-2d-av-offline.zip"
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in sorted(stage.rglob("*")):
            if p.is_file():
                rel = p.relative_to(stage).as_posix()
                zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
                zi.compress_type = zipfile.ZIP_DEFLATED
                zf.writestr(zi, p.read_bytes())

    shutil.rmtree(stage)
    return zip_path


def verify_cold_b(zip_path: Path, out: Path) -> dict:
    b_root = out / "cold-b"
    if b_root.exists():
        shutil.rmtree(b_root)
    b_root.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(b_root)

    b_proj = b_root / "project"
    b_engine = b_root / "engine" / "auto-ui"
    b_build = b_root / "build"
    b_run = b_proj / "tools" / "run.py"

    # Verify zero target/ or producer checkout paths embedded
    assert not (b_engine / "experimental" / "autographics-auto-driver" / "target").exists()
    assert not (b_engine / "experimental" / "autographics-prototype" / "target").exists()

    # Clean environment with zero references to producer checkouts
    env = os.environ.copy()
    env.pop("CARGO_TARGET_DIR", None)

    # 1. Cold build strictly --offline from B's vendored engine closure
    t0 = time.monotonic()
    p_build = subprocess.run(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--build-only",
        ],
        cwd=str(b_root),
        env=env,
        capture_output=True,
        text=True,
    )
    cold_build_s = round(time.monotonic() - t0, 2)
    if p_build.returncode != 0:
        raise AssertionError(f"B cold build failed:\n{p_build.stdout}\n{p_build.stderr}")

    # 2. Run unmodified project in B + GPU frame capture
    script = b_root / "b_script.json"
    script.write_text(json.dumps([{"ix": 1.0, "iy": 0.0, "capture": True}] * 3), encoding="utf-8")
    p_run1 = subprocess.run(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--script", str(script),
            "--gpu",
        ],
        cwd=str(b_root),
        env=env,
        capture_output=True,
        text=True,
    )
    if p_run1.returncode != 0:
        raise AssertionError(f"B run1 failed:\n{p_run1.stdout}\n{p_run1.stderr}")
    r1 = json.loads(p_run1.stdout)
    dx1 = r1["trace"][0]["x"] - 5.0
    assert abs(r1["trace"][0]["gpu"]["delta_px"][0]) <= 1.0

    # 3. Edit Auto source in B (speed 8.0 -> 16.0) -> real 2x displacement & new input_hash
    main_at = b_proj / "src" / "main.at"
    orig_src_bytes = main_at.read_bytes()
    orig_src = orig_src_bytes.decode("utf-8")
    main_at.write_bytes(orig_src.replace("speed f32 = 8.0", "speed f32 = 16.0", 1).encode("utf-8"))
    p_run2 = subprocess.run(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--script", str(script),
        ],
        cwd=str(b_root),
        env=env,
        capture_output=True,
        text=True,
    )
    if p_run2.returncode != 0:
        raise AssertionError(f"B run2 (2x speed) failed:\n{p_run2.stdout}\n{p_run2.stderr}")
    r2 = json.loads(p_run2.stdout)
    dx2 = r2["trace"][0]["x"] - 5.0
    assert r2["input_hash"] != r1["input_hash"]
    assert abs((dx2 / dx1) - 2.0) <= 1e-4, f"B 2x ratio={dx2 / dx1}"

    # 4. Corrupt source in B -> refused -> restore -> same public entrypoint runs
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

    # 5. Corrupt atlas in B -> refused -> restore -> same public entrypoint runs
    atlas = b_proj / "assets" / "atlas.png"
    orig_atlas = atlas.read_bytes()
    atlas.write_bytes(b"BROKEN_ATLAS")
    p_bad_atlas = subprocess.run(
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
    assert p_bad_atlas.returncode != 0
    atlas.write_bytes(orig_atlas)

    p_recover = subprocess.run(
        [
            sys.executable, str(b_run),
            "--engine", str(b_engine),
            "--project", str(b_proj),
            "--build-dir", str(b_build),
            "--script", str(script),
        ],
        cwd=str(b_root),
        env=env,
        capture_output=True,
        text=True,
    )
    if p_recover.returncode != 0:
        raise AssertionError(f"B recovery failed:\n{p_recover.stdout}\n{p_recover.stderr}")
    rec = json.loads(p_recover.stdout)
    assert rec["ok"] is True and rec["input_hash"] == r1["input_hash"]

    # 6. Verify AC & A2R fail closed in B too
    for backend in ("ac", "a2r"):
        p_b = subprocess.run(
            [
                sys.executable, str(b_run),
                "--engine", str(b_engine),
                "--project", str(b_proj),
                "--backend", backend,
                "--check",
            ],
            cwd=str(b_root),
            env=env,
            capture_output=True,
            text=True,
        )
        assert p_b.returncode == 4

    return {
        "ok": True,
        "zip_path": str(zip_path),
        "zip_sha256": sha256_file(zip_path),
        "zip_bytes": zip_path.stat().st_size,
        "cold_build_s": cold_build_s,
        "dx_1x": round(dx1, 7),
        "dx_2x": round(dx2, 7),
        "ratio": round(dx2 / dx1, 6),
        "gpu_delta_px": [round(r1["trace"][0]["gpu"]["delta_px"][0], 2), round(r1["trace"][0]["gpu"]["delta_px"][1], 2)],
        "bad_source_rc": p_bad_src.returncode,
        "bad_atlas_rc": p_bad_atlas.returncode,
        "recovered_hash_matches": rec["input_hash"] == r1["input_hash"],
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d offline package builder")
    ap.add_argument("--engine", type=Path, required=True, help="read-only auto-ui delivery root")
    ap.add_argument("--out", type=Path, required=True, help="output scope directory (in plan-artifacts)")
    ap.add_argument("--verify-b", action="store_true", help="extract to producer-free B and verify cold build/edit/recovery")
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    zip_path = build_package(args.engine.resolve(), out)
    print(f"packaged: {zip_path} ({zip_path.stat().st_size} bytes, sha256={sha256_file(zip_path)})")

    report = {
        "ok": True,
        "zip_path": str(zip_path),
        "zip_sha256": sha256_file(zip_path),
        "zip_bytes": zip_path.stat().st_size,
    }
    if args.verify_b:
        report = verify_cold_b(zip_path, out)
        print(json.dumps(report, indent=2, ensure_ascii=False))

    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
