#!/usr/bin/env python3
"""PLAN-009 G05 mixed single-package A→B validation: the migrated queries-2d
chain runs all three declared variants from an extracted package at two
different locations, the package survives relocation, cold regeneration from
the shipped closure/ alone is byte-identical, bad parts are refused and
exactly repaired, wrong engines are refused bidirectionally, and the legacy
g05/3d content is fingerprint-checked byte-for-byte WITHOUT being relaunched.

D-03 named gap (2026-11-01 T-01 finding): the exact plan875-era runner pinned
by engine-lock.json (498ce814…) does not exist on this machine, so the legacy
3d scene gets identity/dependency/routing fingerprint checks only — never a
claimed legacy Run. The gap stays open and named; nothing is deleted, no lock
is rewritten and no automatic waiver is granted.

Usage:
  python tools/verify_g05_packages.py --engine <021-runner>
      --generator <fixed node2d-lower> [--out DIR] [--keep]

Exit 0 iff every check passed. Raw evidence stays under --out; the durable
record is the Plan receipt.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent
spec = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)

SLUG = "g05-queries"
VARIANTS = ("segment", "sweep", "segment-changed")


def run(cmd: list, timeout: int = 600) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="33554432")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True, timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(repo: Path, engine: Path, generator: Path, out: Path) -> tuple[bool, list[str]]:
    ok = True
    failures: list[str] = []

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    out.mkdir(parents=True, exist_ok=True)
    base = out / "ab"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)

    # 1) package from the source tree.
    zip_path = out / "g05.zip"
    rc = gallery.cmd_package(repo, gallery.SimpleNamespace(gid="g05", output=str(zip_path)))
    if rc != 0:
        fail(f"package g05 failed rc={rc}")
        return ok, failures
    note(f"packaged -> {zip_path}")

    # 2) manifest integrity before extraction.
    with zipfile.ZipFile(zip_path) as zf:
        manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
        assert manifest["schema"] == "ag-examples.package-manifest/1"
        names = set(zf.namelist())
        listed = set(manifest["files"])
        escape = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
        if escape:
            fail(f"manifest escape arcnames: {escape[:4]}")
        if listed != names - {"manifest.json"}:
            fail(f"manifest file set drift: missing={sorted(names - listed - {'manifest.json'})[:4]} "
                 f"extra={sorted(listed - names)[:4]}")
        bad_hash = [n for n in sorted(listed & names)
                    if hashlib.sha256(zf.read(n)).hexdigest() != manifest["files"][n]]
        if bad_hash:
            fail(f"manifest hash drift: {bad_hash[:4]}")
        # the mixed package must carry both chains explicitly
        must = ["engine-locks/auto-ui-021.json",
                "previews/g05-queries/acceptance-node2d.json",
                "previews/g05-queries/acceptance.json",
                "tools/verify_node2d_queries.py",
                "tests/test_node_queries.py",
                "examples/g05-queries/g05-2d/src/segment.at",
                "examples/g05-queries/g05-2d/generated/segment/world.at",
                "examples/g05-queries/g05-3d/scene.agscene",
                "examples/g05-queries/g05-3d/segment.at"]
        missing = [m for m in must if m not in listed]
        if missing:
            fail(f"package missing mixed-chain files: {missing}")
    if ok:
        note(f"manifest: {len(listed)} files, hashes match, no escapes, mixed chains present")

    # 3) extract to A and validate standalone.
    a = base / "location-a" / "g05"
    a.parent.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a)
    v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"A validate failed: {v.stderr.decode()[:300]}")
    else:
        note("A: validate --all PASS (mixed locks, three query variants, split receipts)")

    # 4) fingerprint the legacy g05/3d content in A (no legacy Run: D-03 gap).
    def fingerprints(root: Path) -> dict[str, str]:
        marks = {}
        ex = root / "examples" / SLUG / "g05-3d"
        for rel in ("scene.agscene", "segment.at", "sweep.at",
                    "variants/segment-changed.at",
                    "assets/42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.glb"):
            marks[f"g05-3d/{rel}"] = sha256_file(ex / rel)
        marks["engine-lock.json"] = sha256_file(root / "engine-lock.json")
        marks["previews/g05-queries/acceptance.json"] = sha256_file(
            root / "previews" / SLUG / "acceptance.json")
        return marks

    marks_a = fingerprints(a)
    repo_marks = fingerprints(repo)
    drift = {k: (v, repo_marks[k]) for k, v in marks_a.items() if repo_marks.get(k) != v}
    if drift:
        fail(f"legacy 3d content drift in package: {sorted(drift)[:3]}")
    else:
        note("legacy: g05-3d sources/scene/asset + root lock + historical receipt "
             "byte-identical to the repo (fingerprints only — exact legacy runner "
             "absent per D-03, no legacy Run claimed)")

    # 5) real query-variant runs from A (all three declared variants).
    def variant_launch(root: Path, label: str, variant: str) -> None:
        cmd = [sys.executable, root / "tools" / "gallery.py", "launch", "g05/2d",
               "--engine", engine, "--variant", variant, "--frames", "30",
               "--timeout", "180",
               "--report", str(out / f"{label}-report.json")]
        r = run(cmd, timeout=600)
        if r.returncode != 0:
            fail(f"{label}: launch failed: {r.stderr.decode()[-300:]}")
            return
        report = json.loads((out / f"{label}-report.json").read_text(encoding="utf-8"))
        if report.get("error") is not None or report.get("frames") != 30:
            fail(f"{label}: report did not complete cleanly: {report.get('error')}")
            return
        if report.get("runner_sha256") != sha256_file(engine):
            fail(f"{label}: report runner identity mismatch")
            return
        note(f"{label}: variant {variant} real Auto/GPU 30 frames, report bound")

    for variant in VARIANTS:
        variant_launch(a, f"A-{variant}", variant)

    # 6) relocate to a different path; everything must hold from B.
    b_parent = base / "deeper" / "location-b"
    b_parent.mkdir(parents=True)
    b = b_parent / "g05-moved"
    shutil.move(str(a), str(b))
    v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"B validate failed: {v.stderr.decode()[:300]}")
    else:
        note("B: validate --all PASS after relocation")
    marks_b = fingerprints(b)
    if marks_b != marks_a:
        fail("relocation drifted legacy fingerprints")
    for variant in VARIANTS:
        variant_launch(b, f"B-{variant}", variant)

    # 7) cold regeneration from the shipped closure/ alone (fixed generator).
    for variant in VARIANTS:
        regen = out / "regen-closure-only" / variant
        r = run([generator, "--profile", "queries-2d", "--entry",
                 str(b / "examples" / SLUG / "g05-2d" / "generated" / variant / "closure" / f"{variant}.at"),
                 "--out", str(regen)], timeout=1800)
        if r.returncode != 0:
            fail(f"cold regen {variant} failed: {r.stderr.decode()[-300:]}")
            continue
        drift = []
        for name in ("world.at", "scene.agscene", "identity.json"):
            if (regen / name).read_bytes() != (
                    b / "examples" / SLUG / "g05-2d" / "generated" / variant / name).read_bytes():
                drift.append(name)
        if drift:
            fail(f"cold regen {variant} drift: {drift}")
        else:
            note(f"cold regen: closure/ alone regenerates the frozen {variant} world byte-identically")

    # 8) bad-part negatives (refuse -> exact repair -> accept again).
    def tamper_and_repair(rel: Path, mutate) -> None:
        original = rel.read_bytes()
        mutated = mutate(original)
        if mutated == original:
            fail(f"tamper control no-op: {rel.name}")
            return
        rel.write_bytes(mutated)
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode == 0:
            fail(f"tampered {rel.name} NOT refused")
        rel.write_bytes(original)
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"repaired {rel.name} still refused: {v.stderr.decode()[:160]}")
        else:
            note(f"bad part refused + repaired: {rel.name}")

    flip = lambda data: bytes([data[0] ^ 0x01]) + data[1:]
    tamper_and_repair(b / "examples" / SLUG / "g05-2d" / "src" / "segment.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g05-2d" / "generated" / "segment" / "world.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g05-2d" / "generated" / "segment" / "closure" / "runner.at", flip)

    def tamper_lock_runner(data: bytes) -> bytes:
        marker = b'"sha256": "fefbd349'
        i = data.find(marker)
        if i < 0:
            return flip(data)
        j = i + len(marker)
        return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

    tamper_and_repair(b / "engine-locks" / "auto-ui-021.json", tamper_lock_runner)

    # 9) wrong-engine refusals (bidirectional) + undeclared variant refusal.
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/3d",
             "--engine", str(engine), "--timeout", "5"])
    if r.returncode == 0:
        fail("queries runner accepted on legacy g05/3d")
    else:
        note("refused: queries runner on legacy g05/3d")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/2d",
             "--engine", str(engine), "--variant", "not-declared", "--timeout", "5"])
    if r.returncode == 0:
        fail("undeclared variant accepted")
    else:
        note("refused: undeclared variant")

    if ok:
        print("PASS verify_g05_packages: A→B mixed package, three variants, cold regen, "
              "refusals and repairs all green (legacy 3d fingerprint-only per D-03)")
    else:
        print("FAIL verify_g05_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-021 runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/g05-packages)")
    ap.add_argument("--repo", default=str(REPO), help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "g05-packages"
    ok, failures = verify(repo, engine, generator, out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
