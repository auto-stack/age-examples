#!/usr/bin/env python3
"""PLAN-008 first-wave node2d acceptance driver: regeneration controls +
windowless oracles for the five migrated entries (g01/main, g03/2d,
g06/layout-a, g06/layout-b, g08/2d) on the delivered auto-ui/PLAN-019
source-build chain.

Materializes a standalone cargo workspace whose only dependency is the fixed
019 consumer export (explicit --engine-root containing autographics-auto-driver
and autographics-prototype; the engine source is never modified), copies the
committed checks/node2d_basics/gallery_runtime.rs oracle into it, and runs it
single-threaded against the ACTUAL authored modules and frozen generated
worlds under --examples-root. Before the run, the fixed --generator must
reproduce every frozen world byte-identically, reject a missing module with a
positioned diagnostic, reject a wrong profile, move the world under a source
mutation, regenerate the main world from its closure/ alone (A→B precheck),
and --build-record must bind the exact generator binary. The public --runner
must launch one pure-scene and one script-profile world with its report
binding the pinned runner sha. On success writes
previews/<slug>/acceptance-node2d.json per requested entry with the strict
per-subentry consumed-source hashes (any later source change invalidates
Ready; gallery validate enforces this).

Usage:
  python tools/verify_node2d_basics.py --engine-root <019 consumer export>
                                       --generator <node2d-lower binary>
                                       --runner <autographics-authoring exe>
                                       --runner-sha <64-hex>
                                       [--build-record RECORD.json]
                                       [--pilot-lock <pilot Cargo.lock>]
                                       [--only g01,g03-2d,g06,g08-2d]
                                       [--examples-root DIR] [--out DIR]
                                       [--controls] [--check-only]

Exit 0 iff every control and oracle passed (and, with --check-only, the
shipped acceptance matches a fresh receipt).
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
import tempfile
from pathlib import Path

ORACLE_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "node2d_basics" / "gallery_runtime.rs"

_spec = importlib.util.spec_from_file_location(
    "gallery_node_authoring", Path(__file__).resolve().parent / "gallery_node_authoring.py")
node_authoring_registry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(node_authoring_registry)

# slug -> (subentry ids, project dirs)
ENTRIES: dict[str, dict] = {
    "g01-shapes": {"sub": "g01/main", "profile": "scene-2d",
                   "worlds": {"main": "g01-main/src/main.at",
                              "v-color": "g01-main/src/v-color.at",
                              "v-order": "g01-main/src/v-order.at",
                              "v-position": "g01-main/src/v-position.at",
                              "v-visible": "g01-main/src/v-visible.at"},
                   "project": "g01-main"},
    "g03-hierarchy": {"sub": "g03/2d", "profile": "scene-2d",
                      "worlds": {"main": "g03-2d/src/main.at",
                                 "v-parent": "g03-2d/src/v-parent.at",
                                 "v-hidden": "g03-2d/src/v-hidden.at"},
                      "project": "g03-2d"},
    "g06-character2d": {"sub": "g06/layout-a+g06/layout-b", "profile": "character-2d",
                        "worlds": {"layout-a": "2d/src/layout-a-main.at",
                                   "layout-a-fast": "2d/src/layout-a-fast.at",
                                   "layout-b": "2d/src/layout-b-main.at"},
                        "project": "2d"},
    "g08-runtime-cameras": {"sub": "g08/2d", "profile": "camera-2d",
                            "worlds": {"main": "2d/src/main.at",
                                       "main-alt": "2d/src/main-alt.at"},
                            "project": "2d"},
}
ONLY_ALIASES = {"g01": "g01-shapes", "g03-2d": "g03-hierarchy",
                "g06": "g06-character2d", "g08-2d": "g08-runtime-cameras"}

CARGO_TOML = """[package]
name = "node2d-basics-acceptance"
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
    return subprocess.run(cmd, env=env, capture_output=True, timeout=timeout,
                          cwd=str(cwd) if cwd else None)


def lower(generator: Path, entry: Path, out: Path, profile: str) -> subprocess.CompletedProcess:
    return run([str(generator), "--profile", profile, "--entry", str(entry), "--out", str(out)],
               dict(os.environ), timeout=1800)


def compare_world(frozen: Path, fresh: Path, script_profile: bool) -> list[str]:
    drift = []
    names = ["scene.agscene", "identity.json"] + (["world.at"] if script_profile else [])
    for name in names:
        if (frozen / name).read_bytes() != (fresh / name).read_bytes():
            drift.append(name)
    for closure_file in sorted((frozen / "closure").glob("*.at")):
        fresh_file = fresh / "closure" / closure_file.name
        if not fresh_file.is_file() or closure_file.read_bytes() != fresh_file.read_bytes():
            drift.append(f"closure/{closure_file.name}")
    return drift


def bound_source_set(examples_root: Path) -> dict[str, str]:
    """Every committed consumed file across the four projects (matching the
    gallery registry's declared source set)."""
    out: dict[str, str] = {"example.json": ""}
    for slug, spec in ENTRIES.items():
        project = examples_root / "examples" / slug / spec["project"]
        out[f"examples/{slug}/{spec['project']}/README-node2d.md"] = ""
        for base, pattern in ((project / "src", "*.at"), (project / "generated", "**/*")):
            for p in sorted(base.rglob(pattern.replace("**/*", "*")) if pattern == "**/*" else base.glob(pattern)):
                if p.is_file() and "scripts" not in p.relative_to(examples_root).parts \
                        and "__pycache__" not in p.parts:
                    out[p.relative_to(examples_root).as_posix()] = ""
    for rel in out:
        out[rel] = sha256_file(examples_root / rel)
    return out


def run_controls(generator: Path, runner: Path, runner_sha: str, record: dict | None,
                 pilot_lock: Path | None, examples_root: Path, tmp: Path) -> list[str]:
    ok: list[str] = []
    if record is not None:
        rec_gen = (record.get("generator") or {}).get("sha256", "")
        actual = sha256_file(generator)
        if rec_gen != actual:
            raise SystemExit(f"build record generator drifted: record {rec_gen[:12]} vs binary {actual[:12]}")
        if pilot_lock is not None:
            rec_lock = (record.get("generator") or {}).get("workspace_lock", "")
            if rec_lock != sha256_file(pilot_lock):
                raise SystemExit("build record workspace lock drifted from the producer pilot Cargo.lock")
        rec_runner = (record.get("runner") or {}).get("sha256", "")
        if rec_runner and rec_runner != runner_sha:
            raise SystemExit(f"build record runner {rec_runner[:12]} != pinned --runner-sha {runner_sha[:12]}")
        ok.append("build-record: generator binary (and pilot lock, when provided) match the record")
    # 1) regeneration byte-equality for every frozen world.
    total = 0
    for slug, spec in ENTRIES.items():
        project = examples_root / "examples" / slug
        script_profile = spec["profile"] != "scene-2d"
        for world, rel in sorted(spec["worlds"].items()):
            out = tmp / f"regen-{slug}-{world}"
            r = lower(generator, project / rel, out, spec["profile"])
            if r.returncode != 0:
                raise SystemExit(f"lower failed for {slug}/{world}: "
                                 f"{r.stdout.decode()}\n{r.stderr.decode()}")
            drift = compare_world(project / spec["project"] / "generated" / world, out, script_profile)
            if drift:
                raise SystemExit(f"regeneration drift for {slug}/{world}: {drift}")
            total += 1
    ok.append(f"regeneration: {total} worlds byte-identical (scene/identity[/world]/closure)")
    # 2) mutation sensitivity: a speed change must move world and scene.
    mutated = tmp / "mutated-src"
    shutil.copytree(examples_root / "examples" / "g06-character2d" / "2d" / "src", mutated)
    text = (mutated / "layout-a-main.at").read_text(encoding="utf-8")
    assert "var speed = 4.0" in text
    (mutated / "layout-a-main.at").write_text(text.replace("var speed = 4.0", "var speed = 4.5"),
                                              encoding="utf-8")
    out = tmp / "regen-mutated"
    r = lower(generator, mutated / "layout-a-main.at", out, "character-2d")
    if r.returncode != 0:
        raise SystemExit(f"lower failed for mutated src: {r.stderr.decode()}")
    frozen = examples_root / "examples" / "g06-character2d" / "2d" / "generated" / "layout-a"
    if (out / "world.at").read_bytes() == (frozen / "world.at").read_bytes():
        raise SystemExit("mutation did not move the world")
    if (out / "scene.agscene").read_bytes() == (frozen / "scene.agscene").read_bytes():
        raise SystemExit("mutation did not move the scene")
    ok.append("mutation: source edit moves world+scene (no frozen-output substitution)")
    # 3) missing-module diagnostic: positioned rejection, no partial output.
    broken = tmp / "broken-src"
    shutil.copytree(examples_root / "examples" / "g06-character2d" / "2d" / "src", broken)
    (broken / "walkjump.at").unlink()
    out = tmp / "broken-out"
    r = lower(generator, broken / "layout-a-main.at", out, "character-2d")
    if r.returncode == 0:
        raise SystemExit("missing module must fail")
    if "module not found: walkjump" not in r.stderr.decode():
        raise SystemExit(f"missing-module diagnostic drifted: {r.stderr.decode()[-400:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after rejection")
    ok.append("diagnostics: missing module positioned rejection, no partial output")
    # 4) wrong-profile rejection: character content through scene-2d.
    out = tmp / "wrong-profile"
    r = lower(generator, examples_root / "examples" / "g06-character2d" / "2d" / "src" / "layout-a-main.at",
              out, "scene-2d")
    if r.returncode == 0:
        raise SystemExit("wrong profile must be rejected")
    if "scene-2d root must be view-2d only" not in r.stderr.decode():
        raise SystemExit(f"wrong-profile diagnostic drifted: {r.stderr.decode()[-300:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after wrong-profile rejection")
    ok.append("profiles: wrong-profile rejection with a positioned diagnostic")
    # 5) closure-only regeneration (A→B precheck) for two worlds.
    for slug, world, entry_name in (("g01-shapes", "main", "main"),
                                    ("g06-character2d", "layout-a", "layout-a-main")):
        spec = ENTRIES[slug]
        gen_dir = examples_root / "examples" / slug / spec["project"] / "generated" / world
        b_dir = tmp / f"closure-only-{slug}"
        b_dir.mkdir()
        for f in (gen_dir / "closure").glob("*.at"):
            shutil.copyfile(f, b_dir / f.name)
        out = tmp / f"regen-closure-only-{slug}"
        r = lower(generator, b_dir / f"{entry_name}.at", out, spec["profile"])
        if r.returncode != 0:
            raise SystemExit(f"closure-only lower failed for {slug}: {r.stderr.decode()}")
        drift = compare_world(gen_dir, out, spec["profile"] != "scene-2d")
        if drift:
            raise SystemExit(f"closure-only regeneration drift for {slug}: {drift}")
    ok.append("closure A->B precheck: closure/ alone regenerates the frozen worlds")
    # 6) tamper detection: a modified world breaks the scene binding.
    tampered = tmp / "tampered"
    tampered.mkdir()
    src_gen = examples_root / "examples" / "g06-character2d" / "2d" / "generated" / "layout-a"
    shutil.copyfile(src_gen / "scene.agscene", tampered / "scene.agscene")
    world_text = (src_gen / "world.at").read_text(encoding="utf-8")
    (tampered / "world.at").write_text(world_text.replace("var r_speed=4.0", "var r_speed=7.0"),
                                       encoding="utf-8")
    tampered_sha = sha256_file(tampered / "world.at")
    scene = json.loads((tampered / "scene.agscene").read_text(encoding="utf-8"))
    if scene["behavior"]["source"]["sha256"] == tampered_sha:
        raise SystemExit("tamper undetectable")
    ident = json.loads((src_gen / "identity.json").read_text(encoding="utf-8"))
    if ident["user_source_sha256"] == tampered_sha:
        raise SystemExit("identity binding detects no tamper")
    ok.append("tamper: modified world detected via scene/identity binding")
    # 7) public-CLI runner smoke: one pure-scene and one script-profile world.
    import struct
    import zlib

    def png_size(data: bytes) -> tuple[int, int]:
        w, h = struct.unpack(">II", data[16:24])
        return w, h

    for slug, world in (("g01-shapes", "main"), ("g08-runtime-cameras", "main")):
        spec = ENTRIES[slug]
        gen_dir = examples_root / "examples" / slug / spec["project"] / "generated" / world
        work = tmp / f"runner-smoke-{slug}"
        work.mkdir()
        shutil.copyfile(gen_dir / "scene.agscene", work / "scene.agscene")
        argv = [str(runner), "--open", str((work / "scene.agscene").resolve()),
                "--frames", "30", "--report", str((work / "report.json").resolve())]
        if spec["profile"] != "scene-2d":
            scene = json.loads((work / "scene.agscene").read_text(encoding="utf-8"))
            sha = scene["behavior"]["source"]["sha256"]
            scripts = work / "scripts"
            scripts.mkdir()
            shutil.copyfile(gen_dir / "world.at", scripts / f"{sha}.at")
            argv = [str(runner),
                    "--behavior", str((gen_dir / "world.at").resolve()),
                    "--behavior-api", "camera2d" if slug == "g08-runtime-cameras" else "character",
                    *argv[1:]]
        env = dict(os.environ, RUST_MIN_STACK="16777216")
        proc = run(argv, env, timeout=150)
        rpt = work / "report.json"
        if proc.returncode != 0 or not rpt.is_file():
            raise SystemExit(f"runner smoke failed for {slug}: "
                             f"{proc.stderr.decode()[-300:]}")
        data = json.loads(rpt.read_text(encoding="utf-8"))
        if data.get("error") is not None:
            raise SystemExit(f"runner smoke run error for {slug}: {data['error']}")
        if data.get("runner_sha256") != runner_sha:
            raise SystemExit(f"runner smoke report identity mismatch for {slug}")
        png_path = rpt.with_suffix(".png")
        if png_path.is_file():
            w, h = png_size(png_path.read_bytes())
            if w <= 0 or h <= 0:
                raise SystemExit(f"runner smoke png empty for {slug}")
        ok.append(f"runner smoke: {slug} public-CLI launch exit 0, report runner == pin")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="019 consumer export containing autographics-auto-driver/ "
                         "and autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--runner", required=True, help="fixed autographics-authoring binary")
    ap.add_argument("--runner-sha", required=True, help="engine-lock runner sha256 to stamp")
    ap.add_argument("--build-record", default=None,
                    help="source-build record JSON; its generator/runner shas are verified")
    ap.add_argument("--pilot-lock", default=None,
                    help="producer pilot Cargo.lock; when given its sha must match the record")
    ap.add_argument("--only", default="g01,g03-2d,g06,g08-2d",
                    help="comma list: g01,g03-2d,g06,g08-2d")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root holding examples/ and previews/")
    ap.add_argument("--out", default=None,
                    help="workspace/artifacts dir (default <examples-root>/out/node2d-basics)")
    ap.add_argument("--controls", action="store_true",
                    help="run the generator/regeneration/record/runner controls first")
    ap.add_argument("--check-only", action="store_true",
                    help="run the oracles but only compare against the shipped acceptances")
    args = ap.parse_args()

    engine_root = Path(args.engine_root).resolve()
    driver = engine_root / "autographics-auto-driver"
    agp_root = engine_root / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        print(f"engine root must contain both crates: {engine_root}", file=sys.stderr)
        return 2
    generator = Path(args.generator).resolve()
    if not generator.is_file():
        print(f"generator missing: {generator}", file=sys.stderr)
        return 2
    runner = Path(args.runner).resolve()
    if not runner.is_file():
        print(f"runner missing: {runner}", file=sys.stderr)
        return 2
    if sha256_file(runner) != args.runner_sha:
        print("--runner-sha does not match --runner bytes", file=sys.stderr)
        return 2
    if len(args.runner_sha) != 64:
        print("--runner-sha must be 64-hex", file=sys.stderr)
        return 2
    record = None
    if args.build_record:
        record = json.loads(Path(args.build_record).read_text(encoding="utf-8"))
    pilot_lock = Path(args.pilot_lock).resolve() if args.pilot_lock else None

    requested = []
    for token in args.only.split(","):
        token = token.strip()
        slug = ONLY_ALIASES.get(token, token)
        if slug not in ENTRIES:
            print(f"unknown --only entry: {token}", file=sys.stderr)
            return 2
        requested.append(slug)

    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "node2d-basics"
    if args.controls:
        tmp = Path(tempfile.mkdtemp(prefix="verify-node2d-basics-"))
        try:
            for line in run_controls(generator, runner, args.runner_sha, record,
                                     pilot_lock, examples_root, tmp):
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
               RUST_MIN_STACK="33554432",
               N2DB_EXAMPLES_ROOT=str(examples_root),
               N2DB_RECEIPT=str(receipt_path),
               N2DB_ARTIFACTS=str(artifacts),
               N2DB_RUNNER_SHA=args.runner_sha,
               N2DB_ONLY=",".join(sorted(s for slug in requested
                                        for s in ENTRIES[slug]["sub"].split("+"))),
               CARGO_TARGET_DIR=str(out / "target"))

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
    oracles = receipt["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    names = [(o["subentry"], o["name"]) for o in oracles]
    dupes = sorted({n for n in names if names.count(n) > 1})
    print(f"receipt: {len(oracles)} oracles, {len(failed)} failed, "
          f"sources bound for {len(receipt['sources'])} files")
    if failed or dupes:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}", file=sys.stderr)
        if dupes:
            print(f"  DUPLICATE oracle names: {dupes}", file=sys.stderr)
        return 1

    sources = dict(receipt["sources"])
    by_sub: dict[str, list] = {}
    for o in oracles:
        by_sub.setdefault(o["subentry"], []).append(o)
    written = []
    for slug in requested:
        spec = ENTRIES[slug]
        # example.json is bound per example (each entry owns one); the source
        # map is filtered to THIS example's registered projects (gallery
        # compares against the per-example declared set).
        prefix = f"examples/{slug}/"
        example_sources = {k[len(prefix):]: v for k, v in sources.items()
                           if k.startswith(prefix)}
        example_sources["example.json"] = sha256_file(
            examples_root / "examples" / slug / "example.json")
        for sid in spec["sub"].split("+"):
            rows = by_sub.get(sid, [])
            if not rows:
                print(f"no oracles recorded for {sid}", file=sys.stderr)
                return 1
            # one receipt file per subentry (the g11 strictness shape); the
            # receipt name comes from the shared node-authoring registry.
            acc_name = node_authoring_registry.receipt_name(sid)
            acc_path = examples_root / "previews" / slug / acc_name
            subs = {sid: {"passed": all(o["passed"] for o in rows),
                          "oracles": [{"name": o["name"], "passed": o["passed"],
                                       "detail": o["detail"][:300]} for o in rows],
                          "sources": example_sources}}
            if args.check_only:
                if not acc_path.is_file():
                    print(f"{slug}: shipped acceptance missing: {acc_path}", file=sys.stderr)
                    return 1
                acc = json.loads(acc_path.read_text(encoding="utf-8"))
                if acc.get("engine_runner_sha256") != args.runner_sha:
                    print(f"{slug}: shipped acceptance runner != --runner-sha", file=sys.stderr)
                    return 1
                fresh = subs[sid]
                shipped = acc["subentries"].get(sid)
                if not shipped or shipped.get("passed") is not True:
                    print(f"{slug}: {sid} shipped acceptance missing", file=sys.stderr)
                    return 1
                if [o["name"] for o in fresh["oracles"]] !=                         [o["name"] for o in shipped.get("oracles", [])]:
                    print(f"{slug}: {sid} oracle name set/order drifted", file=sys.stderr)
                    return 1
                if shipped.get("sources") != example_sources:
                    print(f"{slug}: {sid} shipped source binding drift", file=sys.stderr)
                    return 1
                print(f"check-only: {slug}/{sid} shipped acceptance matches a fresh receipt")
                continue
            acc_path.parent.mkdir(parents=True, exist_ok=True)
            acc = {"schema": "ag-examples.acceptance/1",
                   "engine_runner_sha256": args.runner_sha,
                   "subentries": subs}
            acc_path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
            written.append(str(acc_path))
    for w in written:
        print(f"acceptance written: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
