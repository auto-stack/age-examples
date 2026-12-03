#!/usr/bin/env python3
"""PLAN-023 public entrypoint for examples/m3/topdown-2d.

Usage:
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --check
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --controls
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --script <json> [--gpu]
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --window [--frames N]
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --backend ac|a2r --check

Backends (one author source in src/, zero fallback between lanes):
  av  : ace_av::age_gfx::AgeGfxSession + NeutralGfxHost (auto-ui/PLAN-058 r8 AV face).
  ac  : precompiled ac.mod/1 machine modules via AcAssetModule::build_topdown
        (auto-ui/PLAN-103 + auto-lang/PLAN-1189/1193); needs --prepare once per source.
  a2r : ace-a2x-rust -> rustc cdylib (a2r.mod/1) via A2rAssetModule::build_topdown
        (auto-ui/PLAN-103 + auto-lang/PLAN-1193); needs --prepare once per source.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
PROJECT_DEFAULT = TOOLS.parent


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_engine_root(engine: Path) -> dict[str, Path]:
    driver = engine / "experimental" / "autographics-auto-driver"
    agp = engine / "experimental" / "autographics-prototype"
    sdk = driver / ".sdk-source" / "experimental" / "ace" / "crates"
    required = {
        "driver": driver,
        "agp": agp,
        "ace_av": sdk / "av",
        "ace_av_core": sdk / "av-core",
        "ace_core": sdk / "core",
    }
    for label, p in required.items():
        if not (p / "Cargo.toml").is_file():
            raise SystemExit(
                f"invalid --engine root ({engine}): missing {label} at {p / 'Cargo.toml'}"
            )
    return required


def ensure_runner(
    project: Path,
    engine: Path,
    build_dir: Path,
    rebuild: bool = False,
    allow_build: bool = True,
) -> Path:
    deps = verify_engine_root(engine)
    runner_src = project / "runner" / "src" / "main.rs"
    if not runner_src.is_file():
        raise SystemExit(f"missing runner source: {runner_src}")

    manifest_dir = build_dir / "manifest"
    target_dir = build_dir / "target"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    target_dir.mkdir(parents=True, exist_ok=True)

    # Copy auto-ui driver's .cargo/config.toml (32MB main-thread stack reserve)
    src_cfg = deps["driver"] / ".cargo" / "config.toml"
    dst_cfg_dir = manifest_dir / ".cargo"
    dst_cfg_dir.mkdir(parents=True, exist_ok=True)
    if src_cfg.is_file():
        dst_cfg = dst_cfg_dir / "config.toml"
        if not dst_cfg.is_file() or dst_cfg.read_bytes() != src_cfg.read_bytes():
            shutil.copy2(src_cfg, dst_cfg)

    def toml_path(p: Path) -> str:
        return p.resolve().as_posix()

    cargo_toml = f"""[workspace]

[package]
name = "age-topdown2d-av-runner"
version = "0.1.0"
edition = "2021"
publish = false

[[bin]]
name = "age-topdown2d-av-runner"
path = "{toml_path(runner_src)}"

[dependencies]
autographics-auto-driver = {{ path = "{toml_path(deps['driver'])}" }}
agp = {{ path = "{toml_path(deps['agp'])}" }}
ace-av = {{ path = "{toml_path(deps['ace_av'])}" }}
ace-av-core = {{ path = "{toml_path(deps['ace_av_core'])}" }}
ace-core = {{ path = "{toml_path(deps['ace_core'])}" }}
glam = "0.34"
png = "0.18"
serde_json = "1"
sha2 = "0.10"
winit = "0.30.13"

[profile.dev]
debug = 0
"""
    manifest_path = manifest_dir / "Cargo.toml"
    manifest_changed = (
        not manifest_path.is_file() or manifest_path.read_text(encoding="utf-8") != cargo_toml
    )
    if manifest_changed:
        manifest_path.write_text(cargo_toml, encoding="utf-8")

    # Seed Cargo.lock from auto-ui driver's Cargo.lock so --offline resolves
    # exact pinned dependency versions without touching the network.
    lock_dst = manifest_dir / "Cargo.lock"
    lock_src = deps["driver"] / "Cargo.lock"
    if not lock_dst.is_file() and lock_src.is_file():
        shutil.copy2(lock_src, lock_dst)

    exe_name = "age-topdown2d-av-runner.exe" if os.name == "nt" else "age-topdown2d-av-runner"
    exe = target_dir / "debug" / exe_name

    # Stamp tracks runner source + manifest hash so daily test runs reuse the
    # already-built binary without invoking cargo.
    stamp_path = build_dir / "runner.stamp.json"
    # The stamp covers every runner source file (main.rs + lane/gpu modules).
    runner_srcs = sorted((project / "runner" / "src").glob("*.rs"))
    runner_digest = hashlib.sha256()
    for path in runner_srcs:
        runner_digest.update(path.name.encode())
        runner_digest.update(path.read_bytes())
    want_stamp = {
        "runner_src_sha256": runner_digest.hexdigest(),
        "manifest_sha256": hashlib.sha256(cargo_toml.encode("utf-8")).hexdigest(),
    }
    have_stamp = None
    if stamp_path.is_file():
        try:
            have_stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
        except ValueError:
            have_stamp = None

    if rebuild or not exe.is_file() or have_stamp != want_stamp:
        if not allow_build:
            raise SystemExit(
                f"runner binary missing or stale at {exe}; run explicit preparation first "
                f"(`tools/run.py --engine {engine} --build-only` or `tools/verify.py --prepare`)"
            )
        env = os.environ.copy()
        env["CARGO_TARGET_DIR"] = str(target_dir.resolve())
        cmd = [
            "cargo",
            "build",
            "--offline",
            "--manifest-path",
            str(manifest_path.resolve()),
        ]
        res = subprocess.run(cmd, cwd=str(manifest_dir), env=env)
        if res.returncode != 0:
            raise SystemExit(f"failed to build AV runner (exit {res.returncode})")
        stamp_path.write_text(json.dumps(want_stamp, indent=2) + "\n", encoding="utf-8")

    return exe


def prebuilt_dir_for(build_dir: Path) -> Path:
    return build_dir / "prebuilt"


def prepare_backend(
    exe: Path,
    backend: str,
    project: Path,
    prebuilt_root: Path,
    ace_text_runtime_lib: Path | None,
) -> dict:
    """Explicit precompile stage for ac/a2r (never triggered implicitly by a test)."""
    env = os.environ.copy()
    if backend == "ac":
        lib = ace_text_runtime_lib or (
            Path(env["ACE_TEXT_RUNTIME_LIB"]) if "ACE_TEXT_RUNTIME_LIB" in env else None
        )
        if lib is None:
            raise SystemExit("--ace-text-runtime-lib (or ACE_TEXT_RUNTIME_LIB) is required to prepare AC modules")
        env["ACE_TEXT_RUNTIME_LIB"] = str(lib.resolve())
    res = subprocess.run(
        [str(exe), "prepare", "--backend", backend, "--project", str(project), "--out", str(prebuilt_root)],
        env=env,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise SystemExit(f"{backend} prepare failed:\n{res.stdout}\n{res.stderr}")
    return json.loads(res.stdout)


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d public launcher")
    ap.add_argument("--engine", type=Path, required=True, help="read-only auto-ui delivery root")
    ap.add_argument("--backend", choices=("av", "ac", "a2r"), default="av")
    ap.add_argument("--prepare", action="store_true", help="ac/a2r: run the explicit precompile stage")
    ap.add_argument("--prebuilt", type=Path, default=None, help="ac/a2r prebuilt root (default <build-dir>/prebuilt)")
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None)
    ap.add_argument("--project", type=Path, default=PROJECT_DEFAULT)
    ap.add_argument("--build-dir", type=Path, default=None)
    ap.add_argument("--scratch", type=Path, default=None)
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--build-only", action="store_true")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--controls", action="store_true")
    mode.add_argument("--window", action="store_true")
    ap.add_argument("--script", type=Path, default=None)
    ap.add_argument("--os-keys", type=Path, default=None)
    ap.add_argument("--frames", type=int, default=None)
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--capture-dir", type=Path, default=None)
    ap.add_argument("--report", type=Path, default=None)
    args = ap.parse_args()

    project = args.project.resolve()
    engine = args.engine.resolve()
    build_dir = (
        args.build_dir.resolve()
        if args.build_dir is not None
        else Path("D:/autostack/plan-artifacts/plan-023/ag-examples/runner-build")
        if Path("D:/autostack/plan-artifacts").is_dir()
        else project / ".runner-build"
    )
    scratch = args.scratch.resolve() if args.scratch is not None else build_dir / "scratch"
    runner_project = project if (project / "runner" / "src").is_dir() else PROJECT_DEFAULT
    exe = ensure_runner(runner_project, engine, build_dir, rebuild=args.rebuild)
    prebuilt_root = (args.prebuilt or prebuilt_dir_for(build_dir)).resolve()
    if args.backend != "av":
        prebuilt_root.mkdir(parents=True, exist_ok=True)
        if args.prepare:
            prep = prepare_backend(exe, args.backend, project, prebuilt_root, args.ace_text_runtime_lib)
            if not (args.check or args.controls or args.window or args.script or args.os_keys or args.build_only):
                print(json.dumps(prep, indent=2, ensure_ascii=False))
                return 0
    if args.build_only:
        print(json.dumps({"ok": True, "backend": args.backend, "runner": str(exe)}, indent=2))
        return 0
    common = ["--backend", args.backend]
    if args.backend != "av":
        common += ["--prebuilt", str(prebuilt_root)]

    if args.check:
        cmd = [str(exe), "check", "--project", str(project), *common]
    elif args.controls:
        cmd = [str(exe), "controls", "--project", str(project), *common]
    elif args.window:
        cmd = [str(exe), "window", "--project", str(project), "--scratch", str(scratch), *common]
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
    else:
        cmd = [str(exe), "run", "--project", str(project), "--scratch", str(scratch), *common]
        if args.script is not None:
            cmd += ["--script", str(args.script.resolve())]
        if args.os_keys is not None:
            cmd += ["--os-keys", str(args.os_keys.resolve())]
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
        if args.gpu:
            cmd.append("--gpu")
        if args.capture_dir is not None:
            cmd += ["--capture-dir", str(args.capture_dir.resolve())]

    if args.report is not None:
        cmd += ["--report", str(args.report.resolve())]

    res = subprocess.run(cmd)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
