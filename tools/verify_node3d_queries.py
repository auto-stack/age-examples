#!/usr/bin/env python3
"""PLAN-017 G05/3d queries-3d acceptance driver: regeneration controls +
windowless oracles for the declared queries-3d authoring chain.

Materializes a standalone cargo workspace whose only dependency is the fixed
auto-ui/PLAN-039 consumer package (explicit --engine-root; the engine source
is never modified), copies the committed checks/node3d_queries/gallery_runtime.rs
oracle into it, and runs it single-threaded against the ACTUAL authored
modules and frozen generated worlds under --examples-root. Before the run,
the fixed --generator must reproduce every frozen world byte-identically,
reject a missing module with a positioned diagnostic (no half-written
output), move the world under a source mutation, and regenerate the segment
world from its closure/ alone (A→B precheck). The oracle receipt must pass
every oracle, cover exactly the registry's required oracle set for g05/3d
(extra names must be neg_* controls), and bind every declared source; on
success writes previews/g05-queries/acceptance-node3d-queries.json with the
strict per-subentry consumed-source hashes (any later source change
invalidates Ready; gallery validate enforces this).

Usage:
  python tools/verify_node3d_queries.py --engine-root <dir with autographics-auto-driver/>
                                        --generator <node2d-lower binary>
                                        --runner-sha <64-hex>
                                        [--examples-root DIR] [--out DIR]
                                        [--controls] [--check-only]

Exit 0 iff every control and oracle passed (and, with --check-only, the
shipped acceptance matches a fresh receipt).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gallery_node_authoring as node_authoring  # noqa: E402

SLUG = "g05-queries"
SUBENTRY = "g05/3d"
ORACLE_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "node3d_queries" / "gallery_runtime.rs"
PROJECT = "g05-3d"
WORLDS = ["segment", "sweep", "segment-changed"]
PROFILE = "queries-3d"
GENERATOR_ID = "autographics-node2d-pilot plan039 queries-3d"

CARGO_TOML = """[package]
name = "g05-node3d-queries-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {engine_root!r} }}
agp = {{ path = {agp_root!r} }}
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


def run(cmd: list[str], env: dict, timeout: int, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout, cwd=str(cwd) if cwd else None)


def lower(generator: Path, entry: Path, out: Path) -> subprocess.CompletedProcess:
    return run([str(generator), "--profile", PROFILE, "--entry", str(entry), "--out", str(out)],
               dict(os.environ), timeout=1800)


def compare_world(frozen: Path, fresh: Path) -> list[str]:
    drift = []
    for name in ("world.at", "scene.agscene", "identity.json"):
        if (frozen / name).read_bytes() != (fresh / name).read_bytes():
            drift.append(name)
    for closure_file in sorted((frozen / "closure").glob("*.at")):
        fresh_file = fresh / "closure" / closure_file.name
        if not fresh_file.is_file() or closure_file.read_bytes() != fresh_file.read_bytes():
            drift.append(f"closure/{closure_file.name}")
    for asset_file in sorted((frozen / "assets").glob("*")):
        fresh_file = fresh / "assets" / asset_file.name
        if not fresh_file.is_file() or asset_file.read_bytes() != fresh_file.read_bytes():
            drift.append(f"assets/{asset_file.name}")
    return drift


def run_controls(generator: Path, examples_root: Path, tmp: Path) -> list[str]:
    ok: list[str] = []
    project = examples_root / "examples" / SLUG / PROJECT
    # 1) regeneration byte-equality for every frozen world.
    for world in WORLDS:
        out = tmp / "regen" / world
        r = lower(generator, project / "src" / f"{world}.at", out)
        if r.returncode != 0:
            raise SystemExit(f"lower failed for {world}: {r.stdout.decode()}\n{r.stderr.decode()}")
        drift = compare_world(project / "generated" / world, out)
        if drift:
            raise SystemExit(f"regeneration drift for {world}: {drift}")
    ok.append(f"regeneration: {len(WORLDS)} worlds byte-identical (world/scene/identity/closure/assets)")
    # 2) mutation sensitivity: a reach change must move world (and its binding).
    # scratch src dirs read the shared GLB via ../assets/, so each scratch
    # root carries an assets/ sibling with the product GLB bytes.
    def seed_assets(beneath: Path) -> None:
        adir = beneath / "assets"
        adir.mkdir(exist_ok=True)
        for f in (project / "generated" / "segment" / "assets").glob("*"):
            shutil.copyfile(f, adir / f.name)

    mutated = tmp / "mutated" / "segment"
    mutated.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(project / "src", mutated)
    seed_assets(mutated.parent)
    seg_text = (mutated / "segment.at").read_text(encoding="utf-8")
    assert "var reach = 4.0" in seg_text
    (mutated / "segment.at").write_text(seg_text.replace("var reach = 4.0", "var reach = 4.5"),
                                        encoding="utf-8")
    out = tmp / "regen-mutated"
    r = lower(generator, mutated / "segment.at", out)
    if r.returncode != 0:
        raise SystemExit(f"lower failed for mutated src: {r.stderr.decode()}")
    if (out / "world.at").read_bytes() == (project / "generated" / "segment" / "world.at").read_bytes():
        raise SystemExit("mutation did not move the world")
    if (out / "scene.agscene").read_bytes() == (project / "generated" / "segment" / "scene.agscene").read_bytes():
        raise SystemExit("mutation did not move the scene")
    ok.append("mutation: source edit moves world+scene (no frozen-output substitution)")
    # 3) missing-module diagnostic: positioned rejection, no partial output.
    broken = tmp / "broken" / "segment"
    broken.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(project / "src", broken)
    seed_assets(broken.parent)
    (broken / "resources.at").unlink()
    out = tmp / "broken-out" / "segment"
    r = lower(generator, broken / "segment.at", out)
    if r.returncode == 0:
        raise SystemExit("missing module must fail")
    if "module not found: resources" not in r.stderr.decode():
        raise SystemExit(f"missing-module diagnostic drifted: {r.stderr.decode()[-400:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after rejection")
    ok.append("diagnostics: missing module positioned rejection, no partial output")
    # 4) closure-only regeneration (A→B precheck) for segment. The closure's
    # resources.at reads ../assets/<sha>.glb, so the B side carries the GLB
    # one level above the module directory.
    b_root = tmp / "closure-only"
    b_dir = b_root / "segment"
    b_dir.mkdir(parents=True, exist_ok=True)
    for f in (project / "generated" / "segment" / "closure").glob("*.at"):
        shutil.copyfile(f, b_dir / f.name)
    (b_root / "assets").mkdir(exist_ok=True)
    for f in (project / "generated" / "segment" / "assets").glob("*"):
        shutil.copyfile(f, b_root / "assets" / f.name)
    out = tmp / "regen-closure-only" / "segment"
    r = lower(generator, b_dir / "segment.at", out)
    if r.returncode != 0:
        raise SystemExit(f"closure-only lower failed: {r.stderr.decode()}")
    drift = compare_world(project / "generated" / "segment", out)
    if drift:
        raise SystemExit(f"closure-only regeneration drift: {drift}")
    ok.append("closure A->B precheck: closure/ + GLB alone regenerate the frozen world")
    # 5) tamper detection: a modified world breaks the scene binding.
    tampered = tmp / "tampered"
    tampered.mkdir()
    shutil.copyfile(project / "generated" / "segment" / "scene.agscene", tampered / "scene.agscene")
    world_text = (project / "generated" / "segment" / "world.at").read_text(encoding="utf-8")
    (tampered / "world.at").write_text(world_text.replace("var r_reach=4.0", "var r_reach=7.0"),
                                       encoding="utf-8")
    tampered_sha = sha256_file(tampered / "world.at")
    scene = json.loads((tampered / "scene.agscene").read_text(encoding="utf-8"))
    if scene["behavior"]["source"]["sha256"] == tampered_sha:
        raise SystemExit("tamper undetectable")
    ident = json.loads((project / "generated" / "segment" / "identity.json").read_text(encoding="utf-8"))
    if ident["user_source_sha256"] == tampered_sha:
        raise SystemExit("identity binding detects no tamper")
    if ident.get("generator") != GENERATOR_ID:
        raise SystemExit(f"identity generator drifted: {ident.get('generator')!r}")
    ok.append("tamper: modified world detected via scene/identity binding; generator id bound")
    return ok


def declared_sources(examples_root: Path) -> dict[str, str]:
    example_dir = examples_root / "examples" / SLUG
    ex = json.loads((example_dir / "example.json").read_text(encoding="utf-8"))
    expected = node_authoring.declared_sources(example_dir, ex,
                                               next(s for s in ex["subentries"] if s["id"] == SUBENTRY))
    out = {}
    for rel in sorted(expected):
        p = example_dir / rel
        if not p.is_file():
            raise SystemExit(f"declared source missing: {rel}")
        out[rel] = sha256_file(p)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="directory containing autographics-auto-driver/ and autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--runner-sha", required=True, help="engine-lock runner sha256 to stamp")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root holding examples/ and previews/")
    ap.add_argument("--out", default=None,
                    help="workspace/artifacts dir (default <examples-root>/out/g05-node3d-queries)")
    ap.add_argument("--controls", action="store_true", help="run the generator/regeneration controls first")
    ap.add_argument("--check-only", action="store_true",
                    help="run the oracles but only compare against the shipped acceptance")
    args = ap.parse_args()

    engine_root = Path(args.engine_root).resolve()
    driver = engine_root / "autographics-auto-driver"
    agp_root = engine_root / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        print(f"engine root must contain both workspaces: {engine_root}", file=sys.stderr)
        return 2
    generator = Path(args.generator).resolve()
    if not generator.is_file():
        print(f"generator missing: {generator}", file=sys.stderr)
        return 2
    if len(args.runner_sha) != 64:
        print("--runner-sha must be 64-hex", file=sys.stderr)
        return 2

    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "g05-node3d-queries"
    if args.controls:
        tmp = Path(tempfile.mkdtemp(prefix="verify-node3d-queries-"))
        try:
            for line in run_controls(generator, examples_root, tmp):
                print("control:", line)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    ws = out / "ws"
    artifacts = out / "artifacts"
    receipt_path = out / "receipt.json"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)), encoding="utf-8")
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "gallery_runtime.rs")

    env = dict(os.environ,
               G05Q3_EXAMPLES_ROOT=str(examples_root),
               G05Q3_RECEIPT=str(receipt_path),
               G05Q3_ARTIFACTS=str(artifacts),
               CARGO_TARGET_DIR=str(out / "target"),
               RUST_MIN_STACK="33554432")

    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                str(ws / "Cargo.toml")], env, timeout=300)
    if lock.returncode != 0:
        print(f"generate-lockfile failed: {lock.stderr.decode()[-800:]}", file=sys.stderr)
        return 1
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(ws / "Cargo.toml"), "--", "--test-threads=1"], env, timeout=3600)
    if test.returncode != 0:
        print(f"adapter tests failed (rc={test.returncode}):\n"
              f"--stdout--\n{test.stdout.decode()[-4000:]}\n"
              f"--stderr--\n{test.stderr.decode()[-4000:]}", file=sys.stderr)
        return 1
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    rec = receipt["subentries"][SUBENTRY]
    oracles = rec["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    names = [o["name"] for o in oracles]
    dupes = sorted({n for n in names if names.count(n) > 1})
    required = node_authoring.required_oracles(SUBENTRY)
    extra = sorted(set(names) - required)
    unexpected = [n for n in extra if not n.startswith("neg_")]
    want_sources = declared_sources(examples_root)
    got_sources = rec.get("sources", {})
    print(f"receipt: {len(oracles)} oracles, {len(failed)} failed, "
          f"sources bound for {len(got_sources)} files")
    problems = []
    if failed:
        problems += [f"FAIL {o['name']}: {o['detail']}" for o in failed]
    if dupes:
        problems.append(f"DUPLICATE oracle names: {dupes}")
    missing = sorted(required - set(names))
    if missing:
        problems.append(f"MISSING required oracles: {missing}")
    if unexpected:
        problems.append(f"UNEXPECTED non-neg oracles: {unexpected}")
    if got_sources != want_sources:
        problems.append(f"SOURCE BINDING drift: missing={sorted(set(want_sources) - set(got_sources))}, "
                        f"extra={sorted(set(got_sources) - set(want_sources))}")
    if problems:
        for p in problems:
            print(f"  {p}", file=sys.stderr)
        return 1

    subs = {SUBENTRY: {"passed": True, "oracles": [
        {"name": o["name"], "passed": o["passed"], "detail": o["detail"][:300]}
        for o in oracles]}}
    subs[SUBENTRY]["sources"] = got_sources

    acc_path = examples_root / "previews" / SLUG / "acceptance-node3d-queries.json"
    if args.check_only:
        acc = json.loads(acc_path.read_text(encoding="utf-8"))
        if acc.get("engine_runner_sha256") != args.runner_sha:
            print(f"{SLUG}: shipped acceptance runner != --runner-sha", file=sys.stderr)
            return 1
        shipped = acc["subentries"].get(SUBENTRY)
        if not shipped or shipped.get("passed") is not True:
            print(f"{SLUG}: {SUBENTRY} shipped acceptance missing", file=sys.stderr)
            return 1
        fresh_names = [o["name"] for o in subs[SUBENTRY]["oracles"]]
        ship_names = [o["name"] for o in shipped.get("oracles", [])]
        if fresh_names != ship_names:
            print(f"{SLUG}: oracle name set/order drifted: "
                  f"fresh={len(fresh_names)} shipped={len(ship_names)}", file=sys.stderr)
            return 1
        if shipped.get("sources") != subs[SUBENTRY]["sources"]:
            print(f"{SLUG}: shipped source binding drift", file=sys.stderr)
            return 1
        print("check-only: shipped acceptance matches a fresh receipt")
        return 0

    acc_path.parent.mkdir(parents=True, exist_ok=True)
    acc = {"schema": "ag-examples.acceptance/1",
           "engine_runner_sha256": args.runner_sha,
           "subentries": subs}
    acc_path.write_bytes((json.dumps(acc, indent=1) + "\n").encode("utf-8"))
    print(f"acceptance written: {acc_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
