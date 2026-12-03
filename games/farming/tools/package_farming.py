#!/usr/bin/env python3
"""Cold-environment bundle builder & verifier for games/farming (PLAN-029).

Produces:
  - farming-offline.zip   (runner + project + VCRUNTIME140.dll, AV cold check)
  - farming-ac-cold.zip   (runner + project + ac.mod/1 prebuilt + VCRUNTIME140.dll)
  - farming-a2r-cold.zip  (runner + project + a2r.mod/1 prebuilt + VCRUNTIME140.dll)

Strict closure rules: zero `.rs`, `.pdb`, or `target/` entries in any bundle.
With `--verify-b`, unpacks each ZIP outside the repo into an isolated cold dir
and runs offline from a foreign cwd with a sanitized environment.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import time
import zipfile
from pathlib import Path

GAME_DIR = Path(__file__).resolve().parents[1]
REPO = GAME_DIR.parents[1]
FIXED_ZIP_TIME = (2026, 11, 8, 0, 0, 0)
FORBIDDEN_SUFFIXES = (".rs", ".pdb", ".rlib", ".d")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_project(dst: Path) -> None:
    shutil.copytree(GAME_DIR / "src", dst / "src")
    shutil.copytree(GAME_DIR / "assets", dst / "assets")
    shutil.copy2(GAME_DIR / "game.json", dst / "game.json")


def stage_prebuilt_backend(src_prebuilt: Path, dst_prebuilt: Path, backend: str) -> None:
    digest_dirs = [d for d in src_prebuilt.iterdir() if d.is_dir()]
    if not digest_dirs:
        raise FileNotFoundError(f"no prebuilt digest dir under {src_prebuilt}")
    for d in digest_dirs:
        be_dir = d / backend
        if be_dir.is_dir():
            shutil.copytree(
                be_dir,
                dst_prebuilt / d.name / backend,
                ignore=shutil.ignore_patterns("target", "*.pdb", "*.rs", "*.d", "*.rlib"),
            )


def write_deterministic_zip(src_root: Path, zip_path: Path) -> dict:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src_root.rglob("*") if p.is_file())
    for p in files:
        rel = p.relative_to(src_root).as_posix()
        if rel.endswith(FORBIDDEN_SUFFIXES) or "/target/" in f"/{rel}/":
            raise RuntimeError(f"forbidden dev artifact in cold bundle: {rel}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            rel = p.relative_to(src_root).as_posix()
            zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes())
    return {
        "zip": str(zip_path.resolve()),
        "sha256": sha256_file(zip_path),
        "bytes": zip_path.stat().st_size,
        "file_count": len(files),
    }


def sanitized_env() -> dict[str, str]:
    keep = ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "PATHEXT", "COMSPEC")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    return env


def verify_cold_zip(zip_path: Path, backend: str, unpack_dir: Path) -> dict:
    t0 = time.perf_counter()
    if unpack_dir.exists():
        shutil.rmtree(unpack_dir)
    unpack_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if name.endswith(FORBIDDEN_SUFFIXES) or "/target/" in f"/{name}/":
                raise RuntimeError(f"{zip_path.name} contains forbidden entry: {name}")
        z.extractall(unpack_dir)

    exe = unpack_dir / "age-farming-runner.exe"
    proj = unpack_dir / "project"
    prebuilt = unpack_dir / "prebuilt"
    foreign_cwd = unpack_dir / "cwd_foreign"
    foreign_cwd.mkdir(parents=True, exist_ok=True)

    base = [str(exe), "check", "--backend", backend, "--project", str(proj)]
    ctrl = [str(exe), "controls", "--backend", backend, "--project", str(proj)]
    run_cmd = [str(exe), "run", "--backend", backend, "--project", str(proj), "--frames", "4"]
    if backend in ("ac", "a2r"):
        base += ["--prebuilt", str(prebuilt)]
        ctrl += ["--prebuilt", str(prebuilt)]
        run_cmd += ["--prebuilt", str(prebuilt)]

    env = sanitized_env()
    for cmd in (base, ctrl, run_cmd):
        proc = subprocess.run(
            cmd,
            cwd=str(foreign_cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10.0,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"cold {zip_path.name} failed ({cmd[1]}):\n{proc.stdout}\n{proc.stderr}")
    elapsed = round(time.perf_counter() - t0, 3)
    if elapsed > 10.0:
        raise RuntimeError(f"cold verify {zip_path.name} exceeded 10s: {elapsed}s")
    return {"zip": zip_path.name, "backend": backend, "elapsed_s": elapsed, "ok": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument(
        "--runner-bin",
        type=Path,
        default=Path("D:/autostack/plan-artifacts/plan-029/ag-examples/verify/runner-build/target/debug/age-farming-runner.exe"),
    )
    ap.add_argument(
        "--prebuilt",
        type=Path,
        default=Path("D:/autostack/plan-artifacts/plan-029/ag-examples/verify/prebuilt/main"),
    )
    ap.add_argument("--vcruntime", type=Path, default=Path("C:/Windows/System32/VCRUNTIME140.dll"))
    ap.add_argument("--verify-b", action="store_true")
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stage_root = out / "_stage"
    if stage_root.exists():
        shutil.rmtree(stage_root)

    bundles = [
        ("farming-offline.zip", "av"),
        ("farming-ac-cold.zip", "ac"),
        ("farming-a2r-cold.zip", "a2r"),
    ]
    built: list[dict] = []
    for zname, be in bundles:
        sdir = stage_root / be
        sdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.runner_bin, sdir / "age-farming-runner.exe")
        if args.vcruntime.exists():
            shutil.copy2(args.vcruntime, sdir / "VCRUNTIME140.dll")
        stage_project(sdir / "project")
        if be in ("ac", "a2r"):
            stage_prebuilt_backend(args.prebuilt, sdir / "prebuilt", be)
        info = write_deterministic_zip(sdir, out / zname)
        info["backend"] = be
        built.append(info)

    verified = []
    if args.verify_b:
        for zname, be in bundles:
            verified.append(verify_cold_zip(out / zname, be, out / f"_cold_check/{be}"))

    result = {"ok": True, "bundles": built, "verify_b": verified}
    (out / "cold-bundles-report.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
