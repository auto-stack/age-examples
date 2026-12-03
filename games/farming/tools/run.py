#!/usr/bin/env python3
"""PLAN-029 public entrypoint for games/farming (AV / AC / A2R).

Usage:
  python games/farming/tools/run.py --engine <auto-ui-root> --check
  python games/farming/tools/run.py --engine <auto-ui-root> --controls
  python games/farming/tools/run.py --engine <auto-ui-root> --backend ac|a2r --prepare
  python games/farming/tools/run.py --engine <auto-ui-root> --backend av|ac|a2r --script <json> [--gpu]
  python games/farming/tools/run.py --engine <auto-ui-root> --backend av|ac|a2r --window [--frames N]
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
        "ace_lowering": sdk / "lowering",
    }
    for label, p in required.items():
        if not (p / "Cargo.toml").is_file():
            raise SystemExit(f"invalid --engine root ({engine}): missing {label} at {p / 'Cargo.toml'}")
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
name = "age-farming-runner"
version = "0.1.0"
edition = "2021"
publish = false

[[bin]]
name = "age-farming-runner"
path = "{toml_path(runner_src)}"

[dependencies]
autographics-auto-driver = {{ path = "{toml_path(deps['driver'])}" }}
agp = {{ path = "{toml_path(deps['agp'])}" }}
ace-av = {{ path = "{toml_path(deps['ace_av'])}" }}
ace-av-core = {{ path = "{toml_path(deps['ace_av_core'])}" }}
ace-core = {{ path = "{toml_path(deps['ace_core'])}" }}
ace-lowering = {{ path = "{toml_path(deps['ace_lowering'])}" }}
glam = "0.34"
png = "0.18"
serde = {{ version = "1", features = ["derive"] }}
serde_json = "1"
sha2 = "0.10"
winit = "0.30.13"

[profile.dev]
debug = 0
"""
    manifest_path = manifest_dir / "Cargo.toml"
    manifest_changed = not manifest_path.is_file() or manifest_path.read_text(encoding="utf-8") != cargo_toml
    if manifest_changed:
        manifest_path.write_text(cargo_toml, encoding="utf-8")

    lock_dst = manifest_dir / "Cargo.lock"
    lock_src = deps["driver"] / "Cargo.lock"
    if not lock_dst.is_file() and lock_src.is_file():
        shutil.copy2(lock_src, lock_dst)

    exe_name = "age-farming-runner.exe" if os.name == "nt" else "age-farming-runner"
    exe = target_dir / "release" / exe_name

    stamp_path = build_dir / "runner.stamp.json"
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

    if exe.is_file() and not rebuild and have_stamp == want_stamp:
        return exe
    if not allow_build:
        raise SystemExit(
            f"precompiled runner missing or stale at {exe}; run `--prepare` or build runner first"
        )

    cmd = [
        "cargo",
        "build",
        "--release",
        "--offline",
        "--manifest-path",
        str(manifest_path),
        "--target-dir",
        str(target_dir),
    ]
    build_env = os.environ.copy()
    build_env["RUSTC_WRAPPER"] = ""
    res = subprocess.run(cmd, env=build_env)
    if res.returncode != 0:
        raise SystemExit(res.returncode)
    stamp_path.write_text(json.dumps(want_stamp, indent=2), encoding="utf-8")
    return exe


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-029 farming runner entrypoint")
    ap.add_argument("--engine", type=Path, required=True, help="materialized auto-ui delivery root")
    ap.add_argument("--project", type=Path, default=PROJECT_DEFAULT)
    ap.add_argument("--backend", choices=("av", "ac", "a2r"), default="av")
    ap.add_argument("--prebuilt", type=Path, default=None)
    ap.add_argument("--build-dir", type=Path, default=None)
    ap.add_argument("--scratch", type=Path, default=None)
    ap.add_argument("--ace-text-runtime-lib", type=Path, default=None)
    ap.add_argument("--rebuild-runner", action="store_true")
    ap.add_argument("--prepare", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--script", type=Path, default=None)
    ap.add_argument("--os-keys", type=Path, default=None)
    ap.add_argument("--frames", type=int, default=None)
    ap.add_argument("--gpu", action="store_true")
    ap.add_argument("--capture-dir", type=Path, default=None)
    ap.add_argument("--save-path", type=Path, default=None)
    ap.add_argument("--window", action="store_true")
    args = ap.parse_args()

    project = args.project.resolve()
    engine = args.engine.resolve()
    scope_base = Path("D:/autostack/plan-artifacts/plan-029/ag-examples")
    build_dir = (args.build_dir or (scope_base / "runner-build")).resolve()
    prebuilt = (args.prebuilt or (scope_base / "prebuilt")).resolve()
    scratch = (args.scratch or (scope_base / "scratch")).resolve()
    scratch.mkdir(parents=True, exist_ok=True)

    exe = ensure_runner(project, engine, build_dir, rebuild=args.rebuild_runner)

    if args.prepare:
        if args.backend == "av":
            raise SystemExit("--prepare is only for --backend ac|a2r")
        env = os.environ.copy()
        if args.backend == "ac":
            lib = args.ace_text_runtime_lib or os.environ.get("ACE_TEXT_RUNTIME_LIB")
            if lib is None:
                raise SystemExit("--ace-text-runtime-lib or ACE_TEXT_RUNTIME_LIB required for AC prepare")
            env["ACE_TEXT_RUNTIME_LIB"] = str(Path(lib).resolve())
        res = subprocess.run(
            [str(exe), "prepare", "--backend", args.backend, "--project", str(project), "--out", str(prebuilt)],
            env=env,
        )
        return res.returncode

    be_args = ["--backend", args.backend]
    if args.backend in ("ac", "a2r"):
        be_args += ["--prebuilt", str(prebuilt)]

    if args.check:
        cmd = [str(exe), "check", "--project", str(project)] + be_args
    elif args.controls:
        cmd = [str(exe), "controls", "--project", str(project)] + be_args
    elif args.window:
        cmd = [str(exe), "window", "--project", str(project), "--scratch", str(scratch)] + be_args
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
        if args.save_path is not None:
            cmd += ["--save-path", str(args.save_path)]
    else:
        cmd = [str(exe), "run", "--project", str(project), "--scratch", str(scratch)] + be_args
        if args.script is not None:
            cmd += ["--script", str(args.script)]
        if args.os_keys is not None:
            cmd += ["--os-keys", str(args.os_keys)]
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
        if args.gpu:
            cmd += ["--gpu"]
        if args.capture_dir is not None:
            cmd += ["--capture-dir", str(args.capture_dir)]
        if args.save_path is not None:
            cmd += ["--save-path", str(args.save_path)]

    return subprocess.run(cmd).returncode


if __name__ == "__main__":
    raise SystemExit(main())
