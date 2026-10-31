#!/usr/bin/env python3
"""PLAN-007 G11/2d node2d acceptance driver: regeneration controls + windowless
oracles for the declared authoring chain.

Materializes a standalone cargo workspace whose only dependency is the fixed
auto-ui/PLAN-017 consumer package (explicit --engine-root; the engine source
is never modified), copies the committed checks/g11_node2d/gallery_runtime.rs
oracle into it, and runs it single-threaded against the ACTUAL authored
modules and frozen generated worlds under --examples-root. Before the run,
the fixed --generator must reproduce every frozen world byte-identically,
reject a missing module with a positioned diagnostic (no half-written
output), move the world under a source mutation, and regenerate the main
world from its closure/ alone (A→B precheck). On success writes
previews/g11-runtime-objects/acceptance-node2d.json with the strict
per-subentry consumed-source hashes (any later source change invalidates
Ready; gallery validate enforces this).

Usage:
  python tools/verify_g11_node2d.py --engine-root <dir with autographics-auto-driver/>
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

SLUG = "g11-runtime-objects"
ORACLE_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "g11_node2d" / "gallery_runtime.rs"
WORLDS = ["main", "main-alt", "main-triple", "main-stay", "main-bag2",
          "main-geometry", "main-generation", "main-motion-probes"]

CARGO_TOML = """[package]
name = "g11-node2d-acceptance"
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


def run(cmd: list[str], env: dict, timeout: int, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout, cwd=str(cwd) if cwd else None)


def lower(generator: Path, entry: Path, out: Path) -> subprocess.CompletedProcess:
    return run([str(generator), "--profile", "g11-2d", "--entry", str(entry), "--out", str(out)],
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
    return drift


def run_controls(generator: Path, examples_root: Path, tmp: Path) -> list[str]:
    ok: list[str] = []
    project = examples_root / "examples" / SLUG / "2d"
    # 1) regeneration byte-equality for every frozen world.
    for world in WORLDS:
        out = tmp / f"regen-{world}"
        r = lower(generator, project / "src" / f"{world}.at", out)
        if r.returncode != 0:
            raise SystemExit(f"lower failed for {world}: {r.stdout.decode()}\n{r.stderr.decode()}")
        drift = compare_world(project / "generated" / world, out)
        if drift:
            raise SystemExit(f"regeneration drift for {world}: {drift}")
    ok.append(f"regeneration: {len(WORLDS)} worlds byte-identical (world/scene/identity/closure)")
    # 2) mutation sensitivity: a position change must move world and scene.
    mutated = tmp / "mutated-src"
    shutil.copytree(project / "src", mutated)
    main_text = (mutated / "main.at").read_text(encoding="utf-8")
    assert "position_x: 8.0" in main_text
    (mutated / "main.at").write_text(main_text.replace("position_x: 8.0", "position_x: 9.75"),
                                     encoding="utf-8")
    out = tmp / "regen-mutated"
    r = lower(generator, mutated / "main.at", out)
    if r.returncode != 0:
        raise SystemExit(f"lower failed for mutated src: {r.stderr.decode()}")
    if (out / "world.at").read_bytes() == (project / "generated" / "main" / "world.at").read_bytes():
        raise SystemExit("mutation did not move the world")
    if (out / "scene.agscene").read_bytes() == (project / "generated" / "main" / "scene.agscene").read_bytes():
        raise SystemExit("mutation did not move the scene")
    ok.append("mutation: source edit moves world+scene (no frozen-output substitution)")
    # 3) missing-module diagnostic: positioned rejection, no partial output.
    broken = tmp / "broken-src"
    shutil.copytree(project / "src", broken)
    (broken / "patrol.at").unlink()
    out = tmp / "broken-out"
    r = lower(generator, broken / "main.at", out)
    if r.returncode == 0:
        raise SystemExit("missing module must fail")
    if "module not found: patrol" not in r.stderr.decode():
        raise SystemExit(f"missing-module diagnostic drifted: {r.stderr.decode()[-400:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after rejection")
    ok.append("diagnostics: missing module positioned rejection, no partial output")
    # 4) closure-only regeneration (A→B precheck) for main.
    b_dir = tmp / "closure-only-src"
    b_dir.mkdir()
    for f in (project / "generated" / "main" / "closure").glob("*.at"):
        shutil.copyfile(f, b_dir / f.name)
    out = tmp / "regen-closure-only"
    r = lower(generator, b_dir / "main.at", out)
    if r.returncode != 0:
        raise SystemExit(f"closure-only lower failed: {r.stderr.decode()}")
    drift = compare_world(project / "generated" / "main", out)
    if drift:
        raise SystemExit(f"closure-only regeneration drift: {drift}")
    ok.append("closure A->B precheck: closure/ alone regenerates the frozen world")
    # 5) tamper detection: a modified world breaks the scene binding.
    tampered = tmp / "tampered"
    tampered.mkdir()
    shutil.copyfile(project / "generated" / "main" / "scene.agscene", tampered / "scene.agscene")
    world_text = (project / "generated" / "main" / "world.at").read_text(encoding="utf-8")
    (tampered / "world.at").write_text(world_text.replace("var r_bag=0", "var r_bag=7"),
                                       encoding="utf-8")
    tampered_sha = sha256_file(tampered / "world.at")
    scene = json.loads((tampered / "scene.agscene").read_text(encoding="utf-8"))
    if scene["behavior"]["source"]["sha256"] == tampered_sha:
        raise SystemExit("tamper undetectable")
    ident = json.loads((project / "generated" / "main" / "identity.json").read_text(encoding="utf-8"))
    if ident["user_source_sha256"] == tampered_sha:
        raise SystemExit("identity binding detects no tamper")
    ok.append("tamper: modified world detected via scene/identity binding")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="directory containing autographics-auto-driver/ and autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--runner-sha", required=True, help="engine-lock runner sha256 to stamp")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root holding examples/ and previews/")
    ap.add_argument("--out", default=None, help="workspace/artifacts dir (default <examples-root>/out/g11-node2d)")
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
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "g11-node2d"
    if args.controls:
        tmp = Path(tempfile.mkdtemp(prefix="verify-g11-node2d-"))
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
               G11N2D_EXAMPLES_ROOT=str(examples_root),
               G11N2D_RECEIPT=str(receipt_path),
               G11N2D_ARTIFACTS=str(artifacts),
               G11N2D_RUNNER_SHA=args.runner_sha,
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
              f"--stdout--\n{test.stdout.decode()[-4000:]}\n"
              f"--stderr--\n{test.stderr.decode()[-4000:]}", file=sys.stderr)
        return 1
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    oracles = receipt["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    names = [o["name"] for o in oracles]
    dupes = sorted({n for n in names if names.count(n) > 1})
    print(f"receipt: {len(oracles)} oracles, {len(failed)} failed, "
          f"sources bound for {len(receipt['sources'])} files")
    if failed or dupes:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}", file=sys.stderr)
        if dupes:
            print(f"  DUPLICATE oracle names: {dupes}", file=sys.stderr)
        return 1

    subs: dict = {"g11/2d": {"passed": True, "oracles": [
        {"name": o["name"], "passed": o["passed"], "detail": o["detail"][:300]}
        for o in oracles]}}
    subs["g11/2d"]["sources"] = receipt["sources"]

    acc_path = examples_root / "previews" / SLUG / "acceptance-node2d.json"
    if args.check_only:
        acc = json.loads(acc_path.read_text(encoding="utf-8"))
        if acc.get("engine_runner_sha256") != args.runner_sha:
            print(f"{SLUG}: shipped acceptance runner != --runner-sha", file=sys.stderr)
            return 1
        shipped = acc["subentries"].get("g11/2d")
        if not shipped or shipped.get("passed") is not True:
            print(f"{SLUG}: g11/2d shipped acceptance missing", file=sys.stderr)
            return 1
        fresh_names = [o["name"] for o in subs["g11/2d"]["oracles"]]
        ship_names = [o["name"] for o in shipped.get("oracles", [])]
        if fresh_names != ship_names:
            print(f"{SLUG}: oracle name set/order drifted: "
                  f"fresh={len(fresh_names)} shipped={len(ship_names)}", file=sys.stderr)
            return 1
        if shipped.get("sources") != subs["g11/2d"]["sources"]:
            print(f"{SLUG}: shipped source binding drift", file=sys.stderr)
            return 1
        print("check-only: shipped acceptance matches a fresh receipt")
        return 0

    acc_path.parent.mkdir(parents=True, exist_ok=True)
    acc = {"schema": "ag-examples.acceptance/1",
           "engine_runner_sha256": args.runner_sha,
           "subentries": subs}
    acc_path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
    print(f"acceptance written: {acc_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
