#!/usr/bin/env python3
"""PLAN-880 GY-B acceptance driver: windowless gallery oracles (g07/g08).

Materializes a standalone cargo workspace whose only dependency is the fixed
plan-880 consumer package (explicit --engine-root; the engine source is never
modified), copies the committed checks/gyb/gallery_runtime.rs oracle into it,
and runs it single-threaded against the ACTUAL example files under
--examples-root. On success writes previews/<slug>/acceptance.json with the
strict per-subentry consumed-source hashes (any later source change invalidates
Ready; gallery validate enforces this).

Usage:
  python tools/verify_gyb.py --engine-root <dir with autographics-auto-driver/>
                             --runner-sha <64-hex> [--examples-root DIR]
                             [--manifest-sha <64-hex>] [--out DIR] [--check-only]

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

SLUGS = {"g07": "g07-character3d", "g08": "g08-runtime-cameras"}
ORACLE_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "gyb" / "gallery_runtime.rs"

CARGO_TOML = """[package]
name = "gyb-acceptance"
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
    ap.add_argument("--manifest-sha", default=None,
                    help="expected sha256 of plan880-consumer-identity.json next to the engine root")
    ap.add_argument("--out", default=None, help="workspace/artifacts dir (default <examples-root>/out/gyb)")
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

    manifest_path = engine_root.parent / "plan880-consumer-identity.json"
    if args.manifest_sha:
        if not manifest_path.is_file():
            print(f"identity manifest missing: {manifest_path}", file=sys.stderr)
            return 2
        got = sha256_file(manifest_path)
        if got != args.manifest_sha:
            print(f"identity manifest sha mismatch: {got} != {args.manifest_sha}", file=sys.stderr)
            return 2

    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "gyb"
    ws = out / "ws"
    artifacts = out / "artifacts"
    receipt_path = out / "receipt.json"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)), encoding="utf-8")
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "gallery_runtime.rs")

    import os
    env = dict(os.environ,
               GYB_EXAMPLES_ROOT=str(examples_root),
               GYB_RECEIPT=str(receipt_path),
               GYB_ARTIFACTS=str(artifacts),
               GYB_RUNNER_SHA=args.runner_sha,
               CARGO_TARGET_DIR=str(out / "target"))

    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                str(ws / "Cargo.toml")], env, timeout=300)
    if lock.returncode != 0:
        print(f"generate-lockfile failed: {lock.stderr.decode()[-800:]}", file=sys.stderr)
        return 1
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(ws / "Cargo.toml"), "--", "--test-threads=1"], env, timeout=1800)
    if test.returncode != 0:
        print(f"adapter tests failed (rc={test.returncode}):\n"
              f"--stdout--\n{test.stdout.decode()[-3000:]}\n"
              f"--stderr--\n{test.stderr.decode()[-3000:]}", file=sys.stderr)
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

    by_slug = {}
    for o in oracles:
        gid = o["subentry"].split("/")[0]
        by_slug.setdefault(SLUGS[gid], {"subs": {}, "sources": receipt["sources"]})
    for o in oracles:
        slug = SLUGS[o["subentry"].split("/")[0]]
        subs = by_slug[slug]["subs"].setdefault(
            o["subentry"], {"passed": True, "oracles": []})
        subs["oracles"].append({"name": o["name"], "passed": o["passed"],
                                "detail": o["detail"][:300]})

    if args.check_only:
        for gid, slug in SLUGS.items():
            acc_path = examples_root / "previews" / slug / "acceptance.json"
            acc = json.loads(acc_path.read_text(encoding="utf-8"))
            if acc.get("engine_runner_sha256") != args.runner_sha:
                print(f"{slug}: shipped acceptance runner != --runner-sha", file=sys.stderr)
                return 1
            for sid, rec in by_slug[slug]["subs"].items():
                shipped = acc["subentries"].get(sid)
                if not shipped or shipped.get("passed") is not True:
                    print(f"{slug}: {sid} shipped acceptance missing", file=sys.stderr)
                    return 1
                if shipped.get("sources") != receipt["sources"][sid]:
                    print(f"{slug}: {sid} shipped source binding drift", file=sys.stderr)
                    return 1
        print("check-only: shipped acceptance matches a fresh receipt")
        return 0

    for slug, payload in by_slug.items():
        for sid, rec in payload["subs"].items():
            rec["sources"] = receipt["sources"][sid]
        acc_path = examples_root / "previews" / slug / "acceptance.json"
        acc_path.parent.mkdir(parents=True, exist_ok=True)
        acc = {"schema": "ag-examples.acceptance/1",
               "engine_runner_sha256": args.runner_sha,
               "subentries": payload["subs"]}
        acc_path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
        print(f"acceptance written: {acc_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
