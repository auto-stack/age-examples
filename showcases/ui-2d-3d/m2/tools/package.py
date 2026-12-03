#!/usr/bin/env python3
"""PLAN-031 T-04 cold bundle builder & verifier for showcases/ui-2d-3d/m2."""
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

M2_DIR = Path(__file__).resolve().parents[1]
FIXED_ZIP_TIME = (2026, 11, 11, 0, 0, 0)
FORBIDDEN_SUFFIXES = (".rs", ".pdb", ".rlib", ".d")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_zip(src_root: Path, zip_path: Path) -> dict:
    zip_path.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in src_root.rglob("*") if p.is_file())
    for p in files:
        rel = p.relative_to(src_root).as_posix()
        if rel.endswith(FORBIDDEN_SUFFIXES) or "/target/" in f"/{rel}/":
            raise RuntimeError(f"forbidden artifact in bundle: {rel}")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            rel = p.relative_to(src_root).as_posix()
            zi = zipfile.ZipInfo(rel, date_time=FIXED_ZIP_TIME)
            zi.external_attr = 0o644 << 16
            z.writestr(zi, p.read_bytes())
    return {"zip": str(zip_path.resolve()), "sha256": sha256_file(zip_path), "bytes": zip_path.stat().st_size, "file_count": len(files)}


def verify_cold(zip_path: Path, backend: str, unpack_dir: Path) -> dict:
    t0 = time.perf_counter()
    if unpack_dir.exists():
        shutil.rmtree(unpack_dir)
    unpack_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        for name in z.namelist():
            if name.endswith(FORBIDDEN_SUFFIXES) or "/target/" in f"/{name}/":
                raise RuntimeError(f"{zip_path.name} contains forbidden entry: {name}")
        z.extractall(unpack_dir)
    exe = unpack_dir / "age-showcase-m2-runner.exe"
    proj = unpack_dir / "project"
    prebuilt = unpack_dir / "prebuilt"
    cwd = unpack_dir / "cwd_foreign"
    cwd.mkdir(parents=True, exist_ok=True)
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "WINDIR", "PATH", "TEMP", "TMP", "PATHEXT", "COMSPEC") if k in os.environ}
    for sub in ("mix", "reset-check"):
        proc = subprocess.run(
            [str(exe), sub, "--backend", backend, "--project", str(proj), "--prebuilt", str(prebuilt)],
            cwd=str(cwd), env=env, capture_output=True, text=True, timeout=10.0,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"cold {zip_path.name} failed ({sub}):\n{proc.stdout}\n{proc.stderr}")
    dt = round(time.perf_counter() - t0, 3)
    if dt > 10.0:
        raise RuntimeError(f"cold {zip_path.name} exceeded 10s: {dt}s")
    return {"zip": zip_path.name, "backend": backend, "elapsed_s": dt, "ok": True}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--runner-bin", type=Path, required=True)
    ap.add_argument("--prebuilt", type=Path, required=True)
    ap.add_argument("--vcruntime", type=Path, default=Path("C:/Windows/System32/VCRUNTIME140.dll"))
    ap.add_argument("--verify-b", action="store_true")
    args = ap.parse_args()

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    stage_root = out / "_stage"
    if stage_root.exists():
        shutil.rmtree(stage_root)

    bundles = []
    for zname, be in (("showcase-m2-ac-cold.zip", "ac"), ("showcase-m2-a2r-cold.zip", "a2r")):
        sdir = stage_root / be
        sdir.mkdir(parents=True, exist_ok=True)
        shutil.copy2(args.runner_bin, sdir / "age-showcase-m2-runner.exe")
        if args.vcruntime.is_file():
            shutil.copy2(args.vcruntime, sdir / "VCRUNTIME140.dll")
        shutil.copytree(M2_DIR / "src", sdir / "project" / "src")
        shutil.copy2(M2_DIR / "showcase_m2.json", sdir / "project" / "showcase_m2.json")
        for d in args.prebuilt.iterdir():
            if d.is_dir() and (d / be).is_dir():
                shutil.copytree(d / be, sdir / "prebuilt" / d.name / be, ignore=shutil.ignore_patterns("target", "*.pdb", "*.rs", "*.d", "*.rlib"))
        info = write_zip(sdir, out / zname)
        info["backend"] = be
        bundles.append(info)

    verified = []
    if args.verify_b:
        for zname, be in (("showcase-m2-ac-cold.zip", "ac"), ("showcase-m2-a2r-cold.zip", "a2r")):
            verified.append(verify_cold(out / zname, be, out / "冷包 测试" / be))

    doc = {"ok": True, "bundles": bundles, "verify_b": verified}
    (out / "showcase-m2-package.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")
    print(json.dumps(doc, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
