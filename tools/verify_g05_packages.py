#!/usr/bin/env python3
"""PLAN-009/PLAN-017 G05 mixed single-package A→B validation: the migrated
queries-2d AND queries-3d chains run their declared variants from an
extracted package at two different locations, the package survives
relocation, cold regeneration from the shipped closure/ alone is
byte-identical for both chains (the fixed plan039 generator lowers the
frozen queries-2d products byte-identically too), bad parts are refused and
exactly repaired, wrong engines are refused bidirectionally (the 039 runner
against the frozen 021 lock and an out-of-pin engine against the 039 lock),
undeclared variants are refused, and the legacy g05/3d content plus the
whole frozen 2d chain are fingerprint-checked byte-for-byte.

Named limitations (2026-11-04):
- D-03 (legacy 3d): the exact plan875-era runner pinned by engine-lock.json
  (498ce814…) does not exist on this machine, so the legacy 3d scene gets
  identity/dependency/fingerprint checks only — never a claimed legacy Run.
- The exact 021 launcher binary (fefbd349…) was built in the PLAN-009
  worktree that merge cleanup removed; the frozen 021 lock stays exact and
  the launcher-level 2d launch is therefore replaced by the chain's own
  acceptance oracle battery re-run (real CPU/GPU runtime execution of all
  three variants through the locked engine tree), compared against the
  shipped receipt with the PLAN-011/PLAN-013 named exception (example.json
  evolves when a registered sibling migrates; the frozen receipt cannot be
  re-issued).

Usage:
  python tools/verify_g05_packages.py --engine-3d <039 runner>
      --engine-wrong <any non-pinned engine binary>
      --engine-root <dir with autographics-auto-driver/ + autographics-prototype/>
      --generator <fixed plan039 node2d-lower> [--out DIR] [--keep]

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
G05Q2_ORACLE = TOOLS.parent / "checks" / "node2d_queries" / "gallery_runtime.rs"

W2D_CARGO_TOML = """[package]
name = "g05-node2d-queries-package-check"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {engine_root!r} }}
agp = {{ path = {agp_root!r} }}
serde_json = "1"

[profile.dev]
debug = 0
"""


def run(cmd: list, timeout: int = 600, env: dict | None = None) -> subprocess.CompletedProcess:
    merged = dict(os.environ, RUST_MIN_STACK="33554432")
    if env:
        merged.update(env)
    return subprocess.run([str(c) for c in cmd], env=merged, capture_output=True, timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(repo: Path, engine3d: Path, engine_wrong: Path, engine_root: Path,
           generator: Path, out: Path) -> tuple[bool, list[str]]:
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
    zip_path.unlink(missing_ok=True)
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
                "engine-locks/auto-ui-039.json",
                "previews/g05-queries/acceptance-node2d.json",
                "previews/g05-queries/acceptance-node3d-queries.json",
                "previews/g05-queries/acceptance.json",
                "tools/verify_node2d_queries.py",
                "tools/verify_node3d_queries.py",
                "checks/node2d_queries/gallery_runtime.rs",
                "checks/node3d_queries/gallery_runtime.rs",
                "tests/test_node_queries.py",
                "examples/g05-queries/g05-2d/src/segment.at",
                "examples/g05-queries/g05-2d/generated/segment/world.at",
                "examples/g05-queries/g05-3d/README-node3d-queries.md",
                "examples/g05-queries/g05-3d/src/segment.at",
                "examples/g05-queries/g05-3d/src/sweep.at",
                "examples/g05-queries/g05-3d/src/segment-changed.at",
                "examples/g05-queries/g05-3d/src/resources.at",
                "examples/g05-queries/g05-3d/generated/segment/world.at",
                "examples/g05-queries/g05-3d/generated/sweep/world.at",
                "examples/g05-queries/g05-3d/generated/segment-changed/world.at",
                "examples/g05-queries/g05-3d/scene.agscene",
                "examples/g05-queries/g05-3d/segment.at"]
        missing = [m for m in must if m not in listed]
        if missing:
            fail(f"package missing mixed-chain files: {missing}")
    if ok:
        note(f"manifest: {len(listed)} files, hashes match, no escapes, both chains present")

    # 3) extract to A and validate standalone.
    a = base / "location-a" / "g05"
    a.parent.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a)
    v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"A validate failed: {v.stderr.decode()[:300]}")
    else:
        note("A: validate --all PASS (both locks, six query variants, split receipts)")

    # 4) fingerprints: the legacy g05/3d content AND the whole frozen 2d
    #    chain must be byte-identical to the repo (no legacy/2d Run claims
    #    here; the 2d live leg is the oracle battery below).
    def fingerprints(root: Path) -> dict[str, str]:
        marks = {}
        ex = root / "examples" / SLUG
        for rel in ("scene.agscene", "segment.at", "sweep.at",
                    "variants/segment-changed.at",
                    "assets/42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.glb"):
            marks[f"g05-3d/{rel}"] = sha256_file(ex / "g05-3d" / rel)
        marks["engine-lock.json"] = sha256_file(root / "engine-lock.json")
        marks["previews/g05-queries/acceptance.json"] = sha256_file(
            root / "previews" / SLUG / "acceptance.json")
        marks["engine-locks/auto-ui-021.json"] = sha256_file(root / "engine-locks" / "auto-ui-021.json")
        marks["previews/g05-queries/acceptance-node2d.json"] = sha256_file(
            root / "previews" / SLUG / "acceptance-node2d.json")
        marks["g05-2d/README-node2d.md"] = sha256_file(ex / "g05-2d" / "README-node2d.md")
        for base_dir in ("src", "generated"):
            for p in sorted((ex / "g05-2d" / base_dir).rglob("*")):
                if p.is_file():
                    marks[f"g05-2d/{base_dir}/{p.relative_to(ex / 'g05-2d' / base_dir).as_posix()}"] = \
                        sha256_file(p)
        return marks

    marks_a = fingerprints(a)
    repo_marks = fingerprints(repo)
    drift = {k: (v, repo_marks[k]) for k, v in marks_a.items() if repo_marks.get(k) != v}
    if drift:
        fail(f"frozen content drift in package: {sorted(drift)[:3]}")
    else:
        note(f"legacy+frozen: g05-3d sources/scene/asset + root lock + historical receipt + "
             f"the whole 2d chain ({len(marks_a)} fingerprints) byte-identical to the repo "
             "(exact legacy runner absent per D-03; exact 021 launcher removed with the 009 "
             "worktree — neither Run is claimed at the launcher level)")

    # 5) real NEW-3D query-variant runs from A (all three declared variants).
    def variant_launch(root: Path, label: str, variant: str) -> None:
        cmd = [sys.executable, root / "tools" / "gallery.py", "launch", "g05/3d",
               "--engine", engine3d, "--variant", variant, "--frames", "30",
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
        if report.get("runner_sha256") != sha256_file(engine3d):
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
        fail("relocation drifted frozen fingerprints")
    for variant in VARIANTS:
        variant_launch(b, f"B-{variant}", variant)

    # 7) cold regeneration from the shipped closure/ alone (fixed plan039
    #    generator): the new 3d worlds and — cross-version byte stability of
    #    the old profile — the frozen 2d worlds. The 021/039 generators bind
    #    the output directory name as identity.json "product", so the regen
    #    out dirs reuse the frozen product names.
    def cold_regen(profile: str, project: str) -> None:
        for variant in VARIANTS:
            regen = out / f"regen-closure-only-{profile}" / variant
            r = run([generator, "--profile", profile, "--entry",
                     str(b / "examples" / SLUG / project / "generated" / variant / "closure" / f"{variant}.at"),
                     "--out", str(regen)], timeout=1800)
            if r.returncode != 0:
                fail(f"cold regen {profile} {variant} failed: {r.stderr.decode()[-300:]}")
                continue
            drift = []
            for name in ("world.at", "scene.agscene", "identity.json"):
                if (regen / name).read_bytes() != (
                        b / "examples" / SLUG / project / "generated" / variant / name).read_bytes():
                    drift.append(name)
            for closure_file in sorted((b / "examples" / SLUG / project / "generated" / variant / "closure").glob("*.at")):
                fresh = regen / "closure" / closure_file.name
                if not fresh.is_file() or closure_file.read_bytes() != fresh.read_bytes():
                    drift.append(f"closure/{closure_file.name}")
            if drift:
                fail(f"cold regen {profile} {variant} drift: {drift}")
            else:
                note(f"cold regen: closure/ alone regenerates the frozen {project} {variant} world "
                     f"byte-identically (profile {profile}, plan039 generator)")

    cold_regen("queries-2d", "g05-2d")
    cold_regen("queries-3d", "g05-3d")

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
    tamper_and_repair(b / "examples" / SLUG / "g05-3d" / "src" / "segment.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g05-3d" / "generated" / "segment" / "world.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g05-3d" / "generated" / "segment" / "closure" / "resources.at", flip)
    tamper_and_repair(
        b / "examples" / SLUG / "g05-3d" / "generated" / "segment" / "assets" /
        "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.glb", flip)

    def tamper_lock_runner(data: bytes, marker: bytes) -> bytes:
        i = data.find(marker)
        if i < 0:
            return flip(data)
        j = i + len(marker)
        return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

    tamper_and_repair(b / "engine-locks" / "auto-ui-021.json",
                      lambda d: tamper_lock_runner(d, b'"sha256": "fefbd349'))
    tamper_and_repair(b / "engine-locks" / "auto-ui-039.json",
                      lambda d: tamper_lock_runner(d, b'"sha256": "6e3a0c60'))

    # 9) wrong-engine refusals (bidirectional) + undeclared variant refusals.
    #    The 039 runner is the wrong engine for the frozen 021 lock; the
    #    out-of-pin engine is wrong for the 039 lock.
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/2d",
             "--engine", engine3d, "--timeout", "5"])
    if r.returncode == 0:
        fail("039 runner accepted on the frozen 021 g05/2d lock")
    else:
        note("refused: 039 runner on frozen 021 g05/2d (report runner identity != lock pin)")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/3d",
             "--engine", engine_wrong, "--timeout", "5"])
    if r.returncode == 0:
        fail("out-of-pin engine accepted on the 039 g05/3d lock")
    else:
        note("refused: out-of-pin engine on 039 g05/3d")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/3d",
             "--engine", engine3d, "--variant", "not-declared", "--timeout", "5"])
    if r.returncode == 0:
        fail("undeclared 3d variant accepted")
    else:
        note("refused: undeclared variant on g05/3d")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/2d",
             "--engine", engine3d, "--variant", "not-declared", "--timeout", "5"])
    if r.returncode == 0:
        fail("undeclared 2d variant accepted")
    else:
        note("refused: undeclared variant on g05/2d")

    # 10) the frozen 2d chain's live leg: its own acceptance oracle battery
    #     (real CPU/GPU runtime execution of all three variants) re-run from
    #     B against the locked engine tree, compared against the shipped
    #     receipt. example.json is exempt per the PLAN-011/PLAN-013
    #     registered-sibling rule (this migration is the sibling).
    ws = out / "ws-2d-live"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(W2D_CARGO_TOML.format(
        engine_root=str(engine_root / "autographics-auto-driver"),
        agp_root=str(engine_root / "autographics-prototype")), encoding="utf-8")
    shutil.copyfile(G05Q2_ORACLE, ws / "tests" / "gallery_runtime.rs")
    receipt2 = out / "receipt-2d-live.json"
    env = dict(os.environ,
               G05Q2_EXAMPLES_ROOT=str(b),
               G05Q2_RECEIPT=str(receipt2),
               CARGO_TARGET_DIR=str(out / "target-2d-live"),
               RUST_MIN_STACK="33554432")
    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                str(ws / "Cargo.toml")], timeout=300)
    if lock.returncode != 0:
        fail(f"2d live ws lockfile failed: {lock.stderr.decode()[-200:]}")
    else:
        test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                    str(ws / "Cargo.toml"), "--", "--test-threads=1"], timeout=3600,
                   env=env)
        if test.returncode != 0:
            fail(f"2d live battery failed: {test.stdout.decode()[-500:]}")
        else:
            fresh = json.loads(receipt2.read_text(encoding="utf-8"))["subentries"]["g05/2d"]
            shipped = json.loads((b / "previews" / SLUG / "acceptance-node2d.json")
                                 .read_text(encoding="utf-8"))["subentries"]["g05/2d"]
            fresh_names = [o["name"] for o in fresh["oracles"]]
            ship_names = [o["name"] for o in shipped["oracles"]]
            if fresh_names != ship_names:
                fail("2d live oracle name set drifted from the shipped receipt")
            elif fresh["sources"] == shipped["sources"]:
                note("2d live: oracle battery re-run green, name set and source binding "
                     "byte-equal to the shipped receipt")
            else:
                drift2 = {k for k in set(fresh["sources"]) ^ set(shipped["sources"])}
                drift2 |= {k for k in set(fresh["sources"]) & set(shipped["sources"])
                           if fresh["sources"][k] != shipped["sources"][k]}
                if drift2 == {"example.json"}:
                    note("2d live: oracle battery re-run green, name set byte-equal; sole source "
                         "drift is example.json (PLAN-011/013 registered-sibling rule: this "
                         "migration evolves the shared metadata; the frozen receipt cannot be "
                         "re-issued)")
                else:
                    fail(f"2d live source drift beyond the named exception: {sorted(drift2)}")

    if ok:
        print("PASS verify_g05_packages: A→B mixed dual-chain package, 3d real launches, "
              "2d live oracle battery, both cold regens, refusals and repairs all green "
              "(legacy 3d fingerprint-only per D-03; exact 021 launcher absent — named)")
    else:
        print("FAIL verify_g05_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine-3d", required=True, help="auto-ui-039 runner binary (pinned)")
    ap.add_argument("--engine-wrong", required=True,
                    help="any non-pinned engine binary (negative control for the 039 lock)")
    ap.add_argument("--engine-root", required=True,
                    help="directory containing autographics-auto-driver/ and autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed plan039 node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/g05-packages)")
    ap.add_argument("--repo", default=str(REPO), help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine3d = Path(args.engine_3d).resolve()
    engine_wrong = Path(args.engine_wrong).resolve()
    engine_root = Path(args.engine_root).resolve()
    generator = Path(args.generator).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine-3d", engine3d), ("--engine-wrong", engine_wrong),
                       ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    if not (engine_root / "autographics-auto-driver").is_dir() or \
            not (engine_root / "autographics-prototype").is_dir():
        print(f"--engine-root must contain both workspaces: {engine_root}", file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "g05-packages"
    ok, failures = verify(repo, engine3d, engine_wrong, engine_root, generator, out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
