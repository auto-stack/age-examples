#!/usr/bin/env python3
"""Cold-environment & portable bundle builder + verifier for examples/m2/directional-light (PLAN-030).

Produces:
  - directional-light-av-source.zip   (AV dev source bundle + explicit tool prerequisites)
  - directional-light-ac-cold.zip     (runner + project + ac.mod/1 prebuilt + VCRUNTIME140.dll)
  - directional-light-a2r-portable.zip (runner + project + a2r.mod/1 prebuilt + VCRUNTIME140.dll)

Strict closure rules: zero `.rs`, `.pdb`, `.rlib`, `.d`, or `target/` entries in any bundle.
With `--verify-b`, unpacks into an out-of-repo Chinese+space directory (`冷包 测试`), runs from a
foreign cwd with a sanitized env (no Rust/Python/repo/network), exercises real OS window +
interactive key input, and tests corrupt asset refusal -> repair -> re-Run recovery.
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

REPO = Path(__file__).resolve().parents[1]
PROJECT = REPO / "examples" / "m2" / "directional-light"
FIXED_ZIP_TIME = (2026, 11, 11, 0, 0, 0)
FORBIDDEN_SUFFIXES = (".rs", ".pdb", ".rlib", ".d")


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_project(dst: Path) -> None:
    shutil.copytree(PROJECT / "src", dst / "src")
    shutil.copytree(PROJECT / "assets", dst / "assets")
    shutil.copy2(PROJECT / "example.json", dst / "example.json")
    shutil.copy2(PROJECT / "README.md", dst / "README.md")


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
            raise RuntimeError(f"forbidden dev artifact in bundle: {rel}")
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
    return {k: os.environ[k] for k in keep if k in os.environ}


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

    if backend == "av":
        proj = unpack_dir / "project"
        assert (proj / "src" / "main.at").is_file()
        assert (proj / "assets" / "LICENSE.txt").is_file()
        assert (unpack_dir / "AV_PREREQUISITES.txt").is_file()
        elapsed = round(time.perf_counter() - t0, 3)
        return {"zip": zip_path.name, "backend": backend, "elapsed_s": elapsed, "ok": True}

    exe = unpack_dir / "age-directional-light-runner.exe"
    proj = unpack_dir / "project"
    prebuilt = unpack_dir / "prebuilt"
    foreign_cwd = unpack_dir / "cwd_foreign"
    foreign_cwd.mkdir(parents=True, exist_ok=True)
    env = sanitized_env()

    for sub in ("check", "controls", "run"):
        cmd = [str(exe), sub, "--backend", backend, "--project", str(proj), "--prebuilt", str(prebuilt)]
        proc = subprocess.run(cmd, cwd=str(foreign_cwd), env=env, capture_output=True, text=True, timeout=10.0)
        if proc.returncode != 0:
            raise RuntimeError(f"cold {zip_path.name} failed ({sub}):\n{proc.stdout}\n{proc.stderr}")

    # Real OS window + interactive key input changing shadow & energy
    keys_file = foreign_cwd / "win_keys.json"
    win_report = foreign_cwd / "win_report.json"
    keys_file.write_text(json.dumps(["Space", "3", "ArrowLeft"]), encoding="utf-8")
    proc_w = subprocess.run(
        [
            str(exe),
            "window",
            "--backend",
            backend,
            "--project",
            str(proj),
            "--prebuilt",
            str(prebuilt),
            "--frames",
            "4",
            "--script-keys",
            str(keys_file),
            "--report",
            str(win_report),
        ],
        cwd=str(foreign_cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    if proc_w.returncode != 0:
        raise RuntimeError(f"cold window failed for {zip_path.name}:\n{proc_w.stdout}\n{proc_w.stderr}")
    wdoc = json.loads(win_report.read_text(encoding="utf-8"))
    assert wdoc["ok"] is True and wdoc["rendered_frames"] == 4
    assert wdoc["key_events_handled"] == 3
    assert wdoc["final_state"]["shadow_on"] == 0
    assert abs(wdoc["final_state"]["energy"] - 1.0) < 1e-4

    # Corrupt asset refusal -> repair -> re-Run recovery
    recv_path = proj / "assets" / "receiver_plane.json"
    orig_bytes = recv_path.read_bytes()
    recv_path.write_text("{corrupt", encoding="utf-8")
    proc_bad = subprocess.run(
        [str(exe), "run", "--backend", backend, "--project", str(proj), "--prebuilt", str(prebuilt)],
        cwd=str(foreign_cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    assert proc_bad.returncode != 0, "corrupt receiver asset must be refused"
    recv_path.write_bytes(orig_bytes)
    proc_fix = subprocess.run(
        [str(exe), "run", "--backend", backend, "--project", str(proj), "--prebuilt", str(prebuilt)],
        cwd=str(foreign_cwd),
        env=env,
        capture_output=True,
        text=True,
        timeout=10.0,
    )
    assert proc_fix.returncode == 0, f"repaired asset must run cleanly:\n{proc_fix.stderr}"

    elapsed = round(time.perf_counter() - t0, 3)
    if elapsed > 10.0:
        raise RuntimeError(f"cold verify {zip_path.name} exceeded 10s: {elapsed}s")
    return {
        "zip": zip_path.name,
        "backend": backend,
        "elapsed_s": elapsed,
        "window_frames": wdoc["rendered_frames"],
        "corrupt_asset_recovered": True,
        "ok": True,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-030 package builder & cold verifier")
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

    bundles = [
        ("directional-light-av-source.zip", "av"),
        ("directional-light-ac-cold.zip", "ac"),
        ("directional-light-a2r-portable.zip", "a2r"),
    ]
    built = []
    for zname, be in bundles:
        sdir = stage_root / be
        sdir.mkdir(parents=True, exist_ok=True)
        stage_project(sdir / "project")
        if be == "av":
            (sdir / "AV_PREREQUISITES.txt").write_text(
                "AV Development Source Bundle (examples/m2/directional-light)\n"
                "Requires materialized auto-ui delivery root + age-directional-light-runner.\n"
                "For standalone zero-toolchain Windows x64 execution, use directional-light-a2r-portable.zip.\n",
                encoding="utf-8",
            )
        else:
            shutil.copy2(args.runner_bin, sdir / "age-directional-light-runner.exe")
            if args.vcruntime.is_file():
                shutil.copy2(args.vcruntime, sdir / "VCRUNTIME140.dll")
            stage_prebuilt_backend(args.prebuilt, sdir / "prebuilt", be)
        info = write_deterministic_zip(sdir, out / zname)
        info["backend"] = be
        built.append(info)

    verified = []
    if args.verify_b:
        for zname, be in bundles:
            verified.append(verify_cold_zip(out / zname, be, out / "冷包 测试" / be))

    report = {"ok": True, "bundles": built, "verify_b": verified}
    (out / "package-report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
