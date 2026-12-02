#!/usr/bin/env python3
"""PLAN-023 public entrypoint for examples/m3/topdown-2d.

Usage:
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --check
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --controls
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --script <json> [--gpu]
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --window [--frames N]
  python examples/m3/topdown-2d/tools/run.py --engine <auto-ui-root> --backend ac|a2r --check

Backends:
  av  : Active AV lane consuming delivered auto-ui/PLAN-058 + auto-lang/PLAN-981
        (read-only --engine, zero gameplay logic in runner).
  ac  : Fails closed (exit 4) — upstream auto-ui/PLAN-103 drafting 0/8 and
        ace-native acmod_host.rs missing image2d.png (never falls back to AV).
  a2r : Fails closed (exit 4) — upstream auto-ui/PLAN-103 drafting 0/8 and
        ace-a2x-rust lower.rs:1458-1469 rejects VT::Str on AGE host ops
        (never falls back to AV or AutoVM).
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
    want_stamp = {
        "runner_src_sha256": sha256_file(runner_src),
        "manifest_sha256": hashlib.sha256(cargo_toml.encode("utf-8")).hexdigest(),
    }
    have_stamp = None
    if stamp_path.is_file():
        try:
            have_stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
        except ValueError:
            have_stamp = None

    if rebuild or not exe.is_file() or have_stamp != want_stamp:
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


def refuse_unready_backend(backend: str) -> int:
    details = {
        "ac": {
            "ok": False,
            "backend": "ac",
            "status": "blocked_upstream",
            "error": "age-topdown2d.backend-unready.ac",
            "reason": (
                "AC backend for topdown-2d is blocked on upstream auto-ui/PLAN-103 "
                "(drafting 0/8: AC/A2R topdown2d consumption + IF-TOPDOWN-TOUCH-ROUTE) "
                "and ace-native acmod_host.rs omitting image2d.png. "
                "Refusing to fall back to AV or AutoVM."
            ),
        },
        "a2r": {
            "ok": False,
            "backend": "a2r",
            "status": "blocked_upstream",
            "error": "age-topdown2d.backend-unready.a2r",
            "reason": (
                "A2R backend for topdown-2d is blocked on upstream auto-ui/PLAN-103 "
                "(drafting 0/8) and ace-a2x-rust lower.rs:1458-1469 rejecting VT::Str "
                "parameters on AGE host ops (render2d.spawn/frame, image2d.png). "
                "Refusing to fall back to AV or AutoVM."
            ),
        },
    }
    print(json.dumps(details[backend], indent=2, ensure_ascii=False), file=sys.stderr)
    return 4


def main() -> int:
    ap = argparse.ArgumentParser(description="PLAN-023 topdown-2d public launcher")
    ap.add_argument("--engine", type=Path, required=True, help="read-only auto-ui delivery root")
    ap.add_argument("--backend", choices=("av", "ac", "a2r"), default="av")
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

    if args.backend != "av":
        return refuse_unready_backend(args.backend)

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
    exe = ensure_runner(project, engine, build_dir, rebuild=args.rebuild)
    if args.build_only:
        print(json.dumps({"ok": True, "backend": "av", "runner": str(exe)}, indent=2))
        return 0

    if args.check:
        cmd = [str(exe), "check", "--project", str(project)]
    elif args.controls:
        cmd = [str(exe), "controls", "--project", str(project)]
    elif args.window:
        cmd = [str(exe), "window", "--project", str(project), "--scratch", str(scratch)]
        if args.frames is not None:
            cmd += ["--frames", str(args.frames)]
    else:
        cmd = [str(exe), "run", "--project", str(project), "--scratch", str(scratch)]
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
