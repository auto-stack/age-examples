#!/usr/bin/env python3
"""PLAN-002 G09 real Auto/GPU acceptance driver.

The test workspace is materialized under --out and depends only on the fixed
PLAN-004 consumer. It loads the actual atlas and character projects through
Storage, runs their public sprites2d Auto scripts without a window, and binds
the acceptance receipt to every consumed source and both full CC0 notices.

Usage:
  python tools/verify_g09.py --engine-root <004 consumer workspaces>
      --runner <built autographics-authoring.exe> --runner-sha <64-hex>
      [--examples-root DIR] [--out DIR] [--check-only | --no-write]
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

import gallery

SLUG = "g09-sprites-and-frames"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def run(cmd: list[str], env: dict[str, str], timeout: int) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout)


def load_product(examples_root: Path) -> tuple[dict, dict]:
    example = json.loads((examples_root / "examples" / SLUG / "example.json").read_text(encoding="utf-8"))
    lock_path = examples_root / gallery.G09_LOCK
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    if example.get("id") != "g09" or len(example.get("subentries", [])) != 2:
        raise ValueError("examples-root does not contain the two-entry G09 item")
    if lock["engine"].get("commit") != gallery.G09_ENGINE_COMMIT:
        raise ValueError("G09 lock does not match the delivered PLAN-004 commit")
    return example, lock


def verify_consumer(engine_root: Path, runner: Path, runner_sha: str, lock: dict) -> None:
    driver = engine_root / "autographics-auto-driver"
    prototype = engine_root / "autographics-prototype"
    if not driver.is_dir() or not prototype.is_dir():
        raise ValueError(f"engine-root must contain both consumer workspaces: {engine_root}")
    expected = lock["runner"]["sha256"]
    if runner_sha != expected or runner_sha != gallery.G09_RUNNER_SHA256:
        raise ValueError("--runner-sha does not match the delivered lock and PLAN-004 receipt")
    if not runner.is_file() or sha256_file(runner) != expected:
        raise ValueError("built runner bytes do not match the G09 engine lock")
    identity = lock.get("identity", {})
    manifest = driver / identity.get("manifest", "")
    if identity.get("sha256") != gallery.G09_IDENTITY_SHA256 or not manifest.is_file():
        raise ValueError("PLAN-004 source identity manifest is missing or has the wrong pin")
    if sha256_file(manifest) != identity["sha256"]:
        raise ValueError("PLAN-004 source identity manifest hash mismatch")
    parsed = json.loads(manifest.read_text(encoding="utf-8"))
    files = parsed.get("files", {})
    if len(files) != identity.get("files"):
        raise ValueError("PLAN-004 source identity file count mismatch")


def verify_oracles(oracle_rows: list[dict], sources: dict, licenses: dict) -> None:
    by_subentry: dict[str, set[str]] = {sid: set() for sid in gallery.G09_REQUIRED_ORACLES}
    for row in oracle_rows:
        if row.get("subentry") not in by_subentry:
            raise ValueError(f"unexpected acceptance subentry: {row.get('subentry')!r}")
        if row.get("passed") is not True:
            raise ValueError(f"oracle failed: {row.get('subentry')}/{row.get('name')}: {row.get('detail')}")
        by_subentry[row["subentry"]].add(row["name"])
    for sid, required in gallery.G09_REQUIRED_ORACLES.items():
        if by_subentry[sid] != required:
            raise ValueError(f"{sid}: oracle coverage drift; missing={sorted(required - by_subentry[sid])}, "
                             f"extra={sorted(by_subentry[sid] - required)}")
        if not sources.get(sid):
            raise ValueError(f"{sid}: no consumed source hashes in receipt")
    if not licenses:
        raise ValueError("receipt does not bind the two root-level license files")


def main() -> int:
    here = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine-root", required=True,
                        help="directory containing autographics-auto-driver/ and autographics-prototype/")
    parser.add_argument("--runner", required=True, help="pinned native authoring executable")
    parser.add_argument("--runner-sha", required=True, help="runner SHA-256 from engine-locks/auto-ui-004.json")
    parser.add_argument("--examples-root", default=str(here), help="repository or extracted package root")
    parser.add_argument("--out", default=None, help="isolated workspace/artifact directory")
    parser.add_argument("--cargo-target", default=None,
                        help="optional shared Cargo build cache for sequential A/B consumer runs")
    parser.add_argument("--harness-root", default=str(here),
                        help="local acceptance harness source root; not part of the shipped example ZIP")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check-only", action="store_true", help="freshly rerun and compare the shipped acceptance")
    mode.add_argument("--no-write", action="store_true", help="write local receipts only; do not touch acceptance")
    args = parser.parse_args()

    engine_root = Path(args.engine_root).resolve()
    runner = Path(args.runner).resolve()
    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "g09"
    harness_root = Path(args.harness_root).resolve()
    ws = out / "ws"
    receipt_path = out / "receipt.json"
    try:
        example, lock = load_product(examples_root)
        verify_consumer(engine_root, runner, args.runner_sha, lock)
    except (OSError, KeyError, json.JSONDecodeError, ValueError) as exc:
        print(f"refusing G09 acceptance inputs: {exc}", file=sys.stderr)
        return 2

    ready = {sub["id"] for sub in example["subentries"] if sub["status"] == "ready"}
    if not args.no_write and ready != set(gallery.G09_REQUIRED_ORACLES):
        print("refusing to write acceptance until both G09 subentries are Ready", file=sys.stderr)
        return 2

    validate = subprocess.run(
        [sys.executable, examples_root / "tools" / "gallery.py", "validate", "--all"],
        cwd=examples_root, capture_output=True, text=True, timeout=30,
    )
    if validate.returncode != 0 and (args.no_write or args.check_only):
        print(f"gallery preflight failed:\n{validate.stderr[-1500:]}", file=sys.stderr)
        return 1

    driver = engine_root / "autographics-auto-driver"
    prototype = engine_root / "autographics-prototype"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    cargo_toml = f'''[package]
name = "g09-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {str(driver)!r} }}
agp = {{ path = {str(prototype)!r} }}
glam = "0.34"
serde_json = "1"
sha2 = "0.10"
png = "0.17"

[profile.dev]
debug = 0
'''
    (ws / "Cargo.toml").write_text(cargo_toml, encoding="utf-8")
    test_source = harness_root / "checks" / "g09" / "gallery_runtime.rs"
    if not test_source.is_file():
        print(f"acceptance harness source is missing: {test_source}", file=sys.stderr)
        return 2
    shutil.copyfile(test_source, ws / "tests" / "gallery_runtime.rs")

    env = dict(os.environ,
               G09_EXAMPLES_ROOT=str(examples_root),
               G09_RECEIPT=str(receipt_path),
               G09_ARTIFACTS=str(out / "artifacts"),
               G09_RUNNER_SHA=args.runner_sha,
               CARGO_TARGET_DIR=str(Path(args.cargo_target).resolve() if args.cargo_target else out / "target"),
               RUST_MIN_STACK="16777216")
    lock_result = run(["cargo", "generate-lockfile", "--offline", "--manifest-path", str(ws / "Cargo.toml")],
                      env, timeout=300)
    if lock_result.returncode != 0:
        print(f"generate-lockfile failed:\n{lock_result.stderr.decode(errors='replace')[-2000:]}", file=sys.stderr)
        return 1
    test_result = run(["cargo", "test", "--locked", "--offline", "--manifest-path", str(ws / "Cargo.toml"),
                       "--", "--test-threads=1"], env, timeout=1800)
    if test_result.returncode != 0:
        print(f"G09 acceptance failed (rc={test_result.returncode}):\n"
              f"--stdout--\n{test_result.stdout.decode(errors='replace')[-5000:]}\n"
              f"--stderr--\n{test_result.stderr.decode(errors='replace')[-5000:]}", file=sys.stderr)
        return 1
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    oracles = receipt.get("oracles", [])
    sources = receipt.get("sources", {})
    licenses = receipt.get("license_sources", {})
    try:
        verify_oracles(oracles, sources, licenses)
    except ValueError as exc:
        print(f"G09 receipt incomplete: {exc}", file=sys.stderr)
        return 1
    print(f"G09 PASS: {len(oracles)} required oracles, both projects and {sum(len(v) for v in sources.values())} source hashes")

    if args.no_write:
        print(f"no-write receipt: {receipt_path}")
        return 0

    acceptance_path = examples_root / "previews" / SLUG / "acceptance.json"
    if args.check_only:
        if validate.returncode != 0:
            print(f"gallery preflight failed:\n{validate.stderr[-1500:]}", file=sys.stderr)
            return 1
        if not acceptance_path.is_file():
            print("shipped G09 acceptance is missing", file=sys.stderr)
            return 1
        shipped = json.loads(acceptance_path.read_text(encoding="utf-8"))
        for key, want in (("engine_runner_sha256", args.runner_sha), ("license_sources", licenses)):
            if shipped.get(key) != want:
                print(f"shipped acceptance {key} drifted", file=sys.stderr)
                return 1
        for sid, required in gallery.G09_REQUIRED_ORACLES.items():
            rec = shipped.get("subentries", {}).get(sid, {})
            actual_names = {item.get("name") for item in rec.get("oracles", []) if item.get("passed") is True}
            if rec.get("passed") is not True or actual_names != required or rec.get("sources") != sources[sid]:
                print(f"shipped acceptance mismatch: {sid}", file=sys.stderr)
                return 1
        print("check-only: shipped G09 acceptance matches the fresh receipt")
        return 0

    records: dict = {}
    for sid, required in gallery.G09_REQUIRED_ORACLES.items():
        rows = [row for row in oracles if row["subentry"] == sid]
        records[sid] = {
            "passed": True,
            "oracles": [{"name": row["name"], "passed": True, "detail": row["detail"][:300]}
                        for row in rows if row["name"] in required],
            "sources": sources[sid],
        }
    acceptance_path.parent.mkdir(parents=True, exist_ok=True)
    acceptance_path.write_bytes((json.dumps({
        "schema": "ag-examples.acceptance/1",
        "engine_runner_sha256": args.runner_sha,
        "license_sources": licenses,
        "subentries": records,
    }, indent=1) + "\n").encode("utf-8"))
    final_validate = subprocess.run(
        [sys.executable, examples_root / "tools" / "gallery.py", "validate", "--all"],
        cwd=examples_root, capture_output=True, text=True, timeout=30,
    )
    if final_validate.returncode != 0:
        print(f"acceptance was written but gallery validation failed:\n{final_validate.stderr[-1500:]}",
              file=sys.stderr)
        return 1
    print(f"acceptance written and validated: {acceptance_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
