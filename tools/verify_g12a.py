#!/usr/bin/env python3
"""PLAN-005 G12a acceptance driver: windowless audio oracles for g12/audio.

Materializes a standalone cargo workspace whose only dependency is the fixed
auto-ui/PLAN-012 consumer package (explicit --engine-root; the engine source is
never modified), copies the committed checks/g12a/gallery_runtime.rs oracle into
it, and runs it single-threaded against the ACTUAL example files under
--examples-root. Every oracle drives the real product Auto (audio2d) through
the public Host and observes this service's mixer PCM against an independent
PCM16 oracle of the shipped bank, plus the real native output stream. On
success writes previews/g12-services/acceptance.json with the strict
per-subentry consumed-source hashes (any later source change invalidates Ready;
gallery validate enforces this).

Usage:
  python tools/verify_g12a.py --engine-root <dir with autographics-auto-driver/>
                              --runner-sha <64-hex> [--examples-root DIR]
                              [--out DIR] [--cargo-target DIR] [--no-write]
                              [--check-only]

Exit 0 iff every oracle passed (and, with --check-only, the shipped acceptance
matches a fresh receipt).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

SLUG = "g12-services"


def oracle_source(harness_root: str | None) -> Path:
    """The committed oracle; an extracted package resolves it from the
    persistent evidence harness copy (--harness-root, like G09)."""
    base = Path(harness_root) if harness_root else Path(__file__).resolve().parent.parent
    return base / "checks" / "g12a" / "gallery_runtime.rs"

CARGO_TOML = """[package]
name = "g12a-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {engine_root!r} }}
agp = {{ path = {agp_root!r} }}
glam = "0.34"
serde_json = "1"

[profile.dev]
debug = 0
"""


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd: list[str], env: dict, timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="directory containing autographics-auto-driver/ and autographics-prototype/")
    ap.add_argument("--runner-sha", required=True, help="engine-lock runner sha256 to stamp")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root holding examples/ and previews/")
    ap.add_argument("--out", default=None, help="workspace/artifacts dir (default <examples-root>/out/g12a)")
    ap.add_argument("--cargo-target", default=None, help="cargo target dir (default <out>/target)")
    ap.add_argument("--harness-root", default=None,
                    help="directory carrying checks/g12a/gallery_runtime.rs "
                         "(extracted packages use the persistent harness copy)")
    ap.add_argument("--no-write", action="store_true",
                    help="run the oracles but never write the acceptance (package A/B mode)")
    ap.add_argument("--check-only", action="store_true",
                    help="run the oracles but only compare against the shipped acceptance")
    args = ap.parse_args()

    engine_root = Path(args.engine_root).resolve()
    driver = engine_root / "autographics-auto-driver"
    agp_root = engine_root / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        print(f"engine root must contain both workspaces: {engine_root}", file=sys.stderr)
        return 2
    if len(args.runner_sha) != 64:
        print("--runner-sha must be 64-hex", file=sys.stderr)
        return 2
    if args.no_write and args.check_only:
        print("--no-write and --check-only are mutually exclusive", file=sys.stderr)
        return 2

    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "g12a"
    ws = out / "ws"
    artifacts = out / "artifacts"
    receipt_path = out / "receipt.json"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)), encoding="utf-8")
    shutil.copyfile(oracle_source(args.harness_root), ws / "tests" / "gallery_runtime.rs")

    import os
    env = dict(os.environ,
               G12_EXAMPLES_ROOT=str(examples_root),
               G12_RECEIPT=str(receipt_path),
               G12_ARTIFACTS=str(artifacts),
               G12_RUNNER_SHA=args.runner_sha,
               CARGO_TARGET_DIR=str(Path(args.cargo_target).resolve() if args.cargo_target else out / "target"))

    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                str(ws / "Cargo.toml")], env, timeout=300)
    if lock.returncode != 0:
        print(f"generate-lockfile failed: {lock.stderr.decode()[-800:]}", file=sys.stderr)
        return 1
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(ws / "Cargo.toml"), "--", "--test-threads=1"], env, timeout=2400)
    if test.returncode != 0:
        print(f"adapter tests failed (rc={test.returncode}):\n"
              f"--stdout--\n{test.stdout.decode()[-4000:]}\n"
              f"--stderr--\n{test.stderr.decode()[-4000:]}", file=sys.stderr)
        return 1
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    oracles = receipt["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    print(f"receipt: {len(oracles)} oracles, {len(failed)} failed, "
          f"sources bound for {sorted(receipt['sources'])}")
    if failed:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}", file=sys.stderr)
        return 1

    subs: dict = {}
    seen_names: set = set()
    for o in oracles:
        if o["name"] in seen_names:
            continue  # an oracle may assert several facets; acceptance keeps one row per name
        seen_names.add(o["name"])
        rec = subs.setdefault(o["subentry"], {"passed": True, "oracles": []})
        rec["oracles"].append({"name": o["name"], "passed": o["passed"],
                               "detail": o["detail"][:300]})
    for sid, rec in subs.items():
        rec["sources"] = receipt["sources"][sid]

    acc_path = examples_root / "previews" / SLUG / "acceptance.json"
    if args.no_write:
        print("no-write: oracles passed; acceptance not written (package A/B mode)")
        return 0
    if args.check_only:
        acc = json.loads(acc_path.read_text(encoding="utf-8"))
        if acc.get("engine_runner_sha256") != args.runner_sha:
            print(f"{SLUG}: shipped acceptance runner != --runner-sha", file=sys.stderr)
            return 1
        if acc.get("license_sources") != receipt.get("license_sources"):
            print(f"{SLUG}: shipped acceptance license sources drifted", file=sys.stderr)
            return 1
        for sid, rec in subs.items():
            shipped = acc["subentries"].get(sid)
            if not shipped or shipped.get("passed") is not True:
                print(f"{SLUG}: {sid} shipped acceptance missing", file=sys.stderr)
                return 1
            if shipped.get("sources") != rec["sources"]:
                print(f"{SLUG}: {sid} shipped source binding drift", file=sys.stderr)
                return 1
        print("check-only: shipped acceptance matches a fresh receipt")
        return 0

    acc_path.parent.mkdir(parents=True, exist_ok=True)
    acc = {"schema": "ag-examples.acceptance/1",
           "engine_runner_sha256": args.runner_sha,
           "license_sources": receipt.get("license_sources"),
           "subentries": subs}
    acc_path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
    print(f"acceptance written: {acc_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
