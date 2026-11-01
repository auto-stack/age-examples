#!/usr/bin/env python3
"""PLAN-010 g09 node-sprites acceptance driver: regeneration controls +
windowless oracles for the two migrated entries (g09/atlas main+main-alt,
g09/character main+main-alt) on the delivered auto-ui/PLAN-022 sprites-2d
source-build chain.

Materializes a standalone cargo workspace whose only dependency is the fixed
022 consumer export (explicit --engine-root containing
experimental/autographics-auto-driver and experimental/autographics-prototype;
the engine source is never modified), copies the committed
checks/node2d_sprites/gallery_runtime.rs oracle into it, stages the committed
negative-control fixtures (checks/node2d_sprites/fixtures/*), lowers them with
the fixed --generator, and runs the adapter single-threaded against the ACTUAL
authored modules and frozen generated products under --examples-root. Before
the run, --controls must reproduce every public world byte-identically, move
the world under a real source mutation, reject a missing module with a
positioned diagnostic, reject a wrong profile, regenerate each public world
from its closure/ + assets alone (cold A->B precheck), detect a tampered
world through the scene/identity binding, and smoke the public --runner CLI.
The public runner must launch one atlas and one character product with its
report binding the pinned runner sha. On success writes
previews/g09-sprites-and-frames/acceptance-node2d-sprites.json with the
per-subentry consumed-source hashes (any later source change invalidates
Ready; gallery validate enforces this).

The 18 preserved oracle names are the plan §5.3 IDs (A01..A09, C01..C09)
verbatim; every other receipt row is a named negative/isolation control and
never counts toward the 18.

Usage:
  python tools/verify_node2d_sprites.py --engine-root <auto-ui/experimental>
                                        --generator <node2d-lower binary>
                                        --runner <autographics-authoring exe>
                                        --runner-sha <64-hex>
                                        [--build-record RECORD.json]
                                        [--only atlas,character]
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
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

ORACLE_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "node2d_sprites" / "gallery_runtime.rs"
FIXTURES_SOURCE = Path(__file__).resolve().parent.parent / "checks" / "node2d_sprites" / "fixtures"

_spec = importlib.util.spec_from_file_location(
    "gallery_node_authoring", Path(__file__).resolve().parent / "gallery_node_authoring.py")
node_authoring_registry = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(node_authoring_registry)


def node_authoring_receipt_name(sid: str) -> str:
    return node_authoring_registry.receipt_name(sid)

# slug -> (subentry id, project dir, declared worlds)
ENTRIES: dict[str, dict] = {
    "g09-atlas": {"sub": "g09/atlas", "project": "atlas", "profile": "sprites-2d",
                  "worlds": {"main": "atlas/src/main.at",
                             "main-alt": "atlas/src/main-alt.at"}},
    "g09-character": {"sub": "g09/character", "project": "character", "profile": "sprites-2d",
                      "worlds": {"main": "character/src/main.at",
                                 "main-alt": "character/src/main-alt.at"}},
}
ONLY_ALIASES = {"atlas": "g09-atlas", "character": "g09-character"}

# Committed negative-control fixtures: name -> (asset png source, asset declared name)
NEGATIVE_FIXTURES = {
    "atlas-flip-control": ("atlas.png", "assets/atlas.png"),
    "atlas-slot": ("atlas.png", "assets/atlas.png"),
    "pair-isolated": ("atlas.png", "assets/atlas.png"),
    "runtime-oob": ("atlas.png", "assets/atlas.png"),
    "character-wrong-air": ("character.png", "assets/character.png"),
    "character-budget-32": ("character.png", "assets/character.png"),
    "character-budget-33": ("character.png", "assets/character.png"),
}
# Adapter product names -> repo public product dirs / fixture product names
PRODUCT_MAP = {
    "atlas-main": ("public", "g09-atlas", "main"),
    "atlas-alt": ("public", "g09-atlas", "main-alt"),
    "character-main": ("public", "g09-character", "main"),
    "character-alt": ("public", "g09-character", "main-alt"),
    "atlas-flip-control": ("fixture", "atlas-flip-control", "main"),
    "atlas-slot": ("fixture", "atlas-slot", "main"),
    "pair-isolated": ("fixture", "pair-isolated", "main"),
    "runtime-oob": ("fixture", "runtime-oob", "main"),
    "character-wrong-air": ("fixture", "character-wrong-air", "main"),
    "character-budget-32": ("fixture", "character-budget-32", "main"),
    "character-budget-33": ("fixture", "character-budget-33", "main"),
}

CARGO_TOML = """[package]
name = "node2d-sprites-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {driver_root!r} }}
agp = {{ path = {agp_root!r} }}
glam = "0.34"
serde_json = "1"
png = "0.18"
sha2 = "0.10"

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


def compare_world(frozen: Path, fresh: Path) -> list[str]:
    drift = []
    for name in ("scene.agscene", "world.at"):
        if (frozen / name).read_bytes() != (fresh / name).read_bytes():
            drift.append(name)
    for closure_file in sorted((frozen / "closure").glob("*.at")):
        fresh_file = fresh / "closure" / closure_file.name
        if not fresh_file.is_file() or closure_file.read_bytes() != fresh_file.read_bytes():
            drift.append(f"closure/{closure_file.name}")
    ident_a = json.loads((frozen / "identity.json").read_text(encoding="utf-8"))
    ident_b = json.loads((fresh / "identity.json").read_text(encoding="utf-8"))
    # provenance.product AND provenance.consumer are both derived from the
    # out-dir label; everything else must match byte-exact.
    ident_a.pop("provenance", None)
    ident_b.pop("provenance", None)
    if ident_a != ident_b:
        drift.append("identity.json (beyond provenance product/consumer out-dir labels)")
    return drift


def png_bytes(examples_root: Path, name: str) -> bytes:
    rel = {"atlas.png": "examples/g09-sprites-and-frames/atlas/src/assets/atlas.png",
           "character.png": "examples/g09-sprites-and-frames/character/src/assets/character.png"}[name]
    return (examples_root / rel).read_bytes()


def stage_fixture(examples_root: Path, name: str, staging: Path) -> Path:
    """Copy a committed fixture src tree + the canonical PNG into staging."""
    src = FIXTURES_SOURCE / name / "src"
    dst = staging / name
    shutil.copytree(src, dst)
    asset_name, declared = NEGATIVE_FIXTURES[name]
    target = dst.joinpath(*declared.split("/"))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(png_bytes(examples_root, asset_name))
    return dst


def bound_source_set(examples_root: Path) -> dict[str, str]:
    """Every committed consumed file across the two migrated projects (the
    gallery registry's declared source set, repo-relative) plus the negative
    fixtures and the acceptance driver itself."""
    out: dict[str, str] = {}
    for slug, spec in ENTRIES.items():
        project = examples_root / "examples" / "g09-sprites-and-frames" / spec["project"]
        out[f"examples/g09-sprites-and-frames/{spec['project']}/README-node2d.md"] = ""
        for base in (project / "src", project / "generated"):
            for p in sorted(base.rglob("*")):
                if p.is_file() and "scripts" not in p.relative_to(examples_root).parts \
                        and "__pycache__" not in p.parts:
                    out[p.relative_to(examples_root).as_posix()] = ""
    for p in sorted(FIXTURES_SOURCE.rglob("*.at")):
        out[p.relative_to(examples_root).as_posix()] = ""
    out["checks/node2d_sprites/gallery_runtime.rs"] = ""
    for rel in out:
        out[rel] = sha256_file(examples_root / rel)
    return out


def example_relative_sources(sources: dict[str, str], examples_root: Path) -> dict[str, str]:
    """Convert the repo-relative receipt map to the example-relative map the
    gallery registry compares against (one example owns both subentries)."""
    prefix = "examples/g09-sprites-and-frames/"
    out = {k[len(prefix):]: v for k, v in sources.items() if k.startswith(prefix)}
    out["example.json"] = sha256_file(
        examples_root / "examples" / "g09-sprites-and-frames" / "example.json")
    return out


def run_controls(generator: Path, runner: Path, runner_sha: str, record: dict | None,
                 examples_root: Path, tmp: Path) -> list[str]:
    ok: list[str] = []
    g09 = examples_root / "examples" / "g09-sprites-and-frames"
    if record is not None:
        rec_gen = (record.get("generator") or {}).get("sha256", "")
        actual = sha256_file(generator)
        if rec_gen != actual:
            raise SystemExit(f"build record generator drifted: record {rec_gen[:12]} vs binary {actual[:12]}")
        rec_runner = (record.get("runner") or {}).get("sha256", "")
        if rec_runner and rec_runner != runner_sha:
            raise SystemExit(f"build record runner {rec_runner[:12]} != pinned --runner-sha {runner_sha[:12]}")
        ok.append("build-record: generator binary and runner sha match the record")
    # 1) regeneration byte-equality for every public world.
    total = 0
    for slug, spec in sorted(ENTRIES.items()):
        for world, rel in sorted(spec["worlds"].items()):
            out = tmp / f"regen-{world}-{spec['project']}"
            r = lower(generator, g09 / rel, out, spec["profile"])
            if r.returncode != 0:
                raise SystemExit(f"lower failed for {slug}/{world}: "
                                 f"{r.stdout.decode()}\n{r.stderr.decode()}")
            drift = compare_world(g09 / spec["project"] / "generated" / world, out)
            if drift:
                raise SystemExit(f"regeneration drift for {slug}/{world}: {drift}")
            total += 1
    ok.append(f"regeneration: {total} public worlds byte-identical (scene/world/closure; identity modulo provenance)")
    # 2) mutation sensitivity: the atlas phase wrap >5 -> >6 must move world and scene.
    mutated = tmp / "mutated-src"
    shutil.copytree(g09 / "atlas" / "src", mutated)
    text = (mutated / "atlas_sprite.at").read_text(encoding="utf-8")
    assert "if .phase > 5 { .phase = 0 }" in text
    (mutated / "atlas_sprite.at").write_text(
        text.replace("if .phase > 5 { .phase = 0 }", "if .phase > 6 { .phase = 0 }"),
        encoding="utf-8")
    out = tmp / "regen-mutated"
    r = lower(generator, mutated / "main.at", out, "sprites-2d")
    if r.returncode != 0:
        raise SystemExit(f"lower failed for mutated src: {r.stderr.decode()}")
    frozen = g09 / "atlas" / "generated" / "main"
    if (out / "world.at").read_bytes() == (frozen / "world.at").read_bytes():
        raise SystemExit("mutation did not move the world")
    if (out / "scene.agscene").read_bytes() == (frozen / "scene.agscene").read_bytes():
        raise SystemExit("mutation did not move the scene")
    ok.append("mutation: source edit moves world+scene (no frozen-output substitution)")
    # 3) missing-module diagnostic: positioned rejection, no partial output.
    broken = tmp / "broken-src"
    shutil.copytree(g09 / "atlas" / "src", broken)
    (broken / "atlas_sprite.at").unlink()
    out = tmp / "broken-out"
    r = lower(generator, broken / "main.at", out, "sprites-2d")
    if r.returncode == 0:
        raise SystemExit("missing module must fail")
    if "module not found: atlas_sprite" not in r.stderr.decode():
        raise SystemExit(f"missing-module diagnostic drifted: {r.stderr.decode()[-400:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after rejection")
    ok.append("diagnostics: missing module positioned rejection, no partial output")
    # 4) wrong-profile rejection: sprites content through scene-2d.
    out = tmp / "wrong-profile"
    r = lower(generator, g09 / "atlas" / "src" / "main.at", out, "scene-2d")
    if r.returncode == 0:
        raise SystemExit("wrong profile must be rejected")
    if "must be params + view-2d only" not in r.stderr.decode():
        raise SystemExit(f"wrong-profile diagnostic drifted: {r.stderr.decode()[-300:]}")
    if out.exists() and any(out.iterdir()):
        raise SystemExit("half-written output after wrong-profile rejection")
    ok.append("profiles: wrong-profile rejection with a positioned diagnostic")
    # 5) closure+assets cold regeneration (A->B precheck) for all public worlds.
    for slug, spec in sorted(ENTRIES.items()):
        for world in sorted(spec["worlds"]):
            gen_dir = g09 / spec["project"] / "generated" / world
            b_dir = tmp / f"closure-only-{spec['project']}-{world}"
            (b_dir / "assets").mkdir(parents=True)
            for f in (gen_dir / "closure").glob("*.at"):
                shutil.copyfile(f, b_dir / f.name)
            identity = json.loads((gen_dir / "identity.json").read_text(encoding="utf-8"))
            declared = {a["sha256"]: a.get("declared", a["sha256"] + ".png")
                        for a in identity.get("assets", [])}
            for f in (gen_dir / "assets").iterdir():
                stem = f.name[:-4] if f.name.endswith(".png") else f.name
                (b_dir / "assets" / Path(declared.get(stem, f.name)).name).write_bytes(f.read_bytes())
            out = tmp / f"regen-closure-only-{spec['project']}-{world}"
            r = lower(generator, b_dir / f"{world}.at", out, spec["profile"])
            if r.returncode != 0:
                raise SystemExit(f"closure-only lower failed for {slug}/{world}: {r.stderr.decode()}")
            drift = compare_world(gen_dir, out)
            if drift:
                raise SystemExit(f"closure-only regeneration drift for {slug}/{world}: {drift}")
    ok.append("closure A->B precheck: closure/+assets alone regenerate the frozen worlds")
    # 6) tamper detection: a modified world breaks the scene binding.
    tampered = tmp / "tampered"
    shutil.copytree(g09 / "atlas" / "generated" / "main", tampered)
    world_text = (tampered / "world.at").read_text(encoding="utf-8")
    assert "if (atlassprite_phase[i] > 5) {" in world_text
    (tampered / "world.at").write_text(
        world_text.replace("if (atlassprite_phase[i] > 5) {", "if (atlassprite_phase[i] > 6) {"),
        encoding="utf-8")
    tampered_sha = sha256_file(tampered / "world.at")
    scene = json.loads((tampered / "scene.agscene").read_text(encoding="utf-8"))
    if scene["behavior"]["source"]["sha256"] == tampered_sha:
        raise SystemExit("tamper undetectable")
    ident = json.loads((g09 / "atlas" / "generated" / "main" / "identity.json").read_text(encoding="utf-8"))
    if ident["user_source_sha256"] == tampered_sha:
        raise SystemExit("identity binding detects no tamper")
    ok.append("tamper: modified world detected via scene/identity binding")
    # 7) public-CLI runner smoke: one atlas and one character product.
    for product, api in (("atlas-main", "sprites2d"), ("character-main", "sprites2d")):
        kind, slug, world = PRODUCT_MAP[product]
        spec = ENTRIES[slug]
        gen_dir = g09 / spec["project"] / "generated" / world
        work = tmp / f"runner-smoke-{product}"
        work.mkdir()
        shutil.copyfile(gen_dir / "scene.agscene", work / "scene.agscene")
        shutil.copytree(gen_dir / "assets", work / "assets")
        scene = json.loads((work / "scene.agscene").read_text(encoding="utf-8"))
        sha = scene["behavior"]["source"]["sha256"]
        scripts = work / "scripts"
        scripts.mkdir()
        shutil.copyfile(gen_dir / "world.at", scripts / f"{sha}.at")
        argv = [str(runner),
                "--behavior", str((gen_dir / "world.at").resolve()),
                "--behavior-api", api,
                "--open", str((work / "scene.agscene").resolve()),
                "--frames", "30", "--report", str((work / "report.json").resolve())]
        env = dict(os.environ, RUST_MIN_STACK="16777216")
        proc = run(argv, env, timeout=150)
        rpt = work / "report.json"
        if proc.returncode != 0 or not rpt.is_file():
            raise SystemExit(f"runner smoke failed for {product}: "
                             f"{proc.stderr.decode()[-300:]}")
        data = json.loads(rpt.read_text(encoding="utf-8"))
        if data.get("error") is not None:
            raise SystemExit(f"runner smoke run error for {product}: {data['error']}")
        if data.get("runner_sha256") != runner_sha:
            raise SystemExit(f"runner smoke report identity mismatch for {product}")
        png_path = rpt.with_suffix(".png")
        if png_path.is_file():
            w, h = struct.unpack(">II", png_path.read_bytes()[16:24])
            if w <= 0 or h <= 0:
                raise SystemExit(f"runner smoke png empty for {product}")
        ok.append(f"runner smoke: {product} public-CLI launch exit 0, report runner == pin")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent.parent
    ap.add_argument("--engine-root", required=True,
                    help="022 consumer export containing experimental/"
                         "autographics-auto-driver/ and experimental/autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--runner", required=True, help="fixed autographics-authoring binary")
    ap.add_argument("--runner-sha", required=True, help="engine-lock runner sha256 to stamp")
    ap.add_argument("--build-record", default=None,
                    help="source-build record JSON; its generator/runner shas are verified")
    ap.add_argument("--only", default="atlas,character", help="comma list: atlas,character")
    ap.add_argument("--examples-root", default=str(here),
                    help="repo root or extracted package root holding examples/ and previews/")
    ap.add_argument("--out", default=None,
                    help="workspace/artifacts dir (default <examples-root>/out/node2d-sprites)")
    ap.add_argument("--controls", action="store_true",
                    help="run the generator/regeneration/record/runner controls first")
    ap.add_argument("--check-only", action="store_true",
                    help="run the oracles but only compare against the shipped acceptance")
    args = ap.parse_args()

    engine_root = Path(args.engine_root).resolve()
    driver = engine_root / "experimental" / "autographics-auto-driver"
    agp_root = engine_root / "experimental" / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        print(f"engine root must contain experimental/autographics-auto-driver and "
              f"experimental/autographics-prototype: {engine_root}", file=sys.stderr)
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

    requested = []
    for token in args.only.split(","):
        token = token.strip()
        slug = ONLY_ALIASES.get(token, token)
        if slug not in ENTRIES:
            print(f"unknown --only entry: {token}", file=sys.stderr)
            return 2
        requested.append(slug)

    examples_root = Path(args.examples_root).resolve()
    out = Path(args.out).resolve() if args.out else examples_root / "out" / "node2d-sprites"
    products = out / "products"
    ws = out / "ws"
    artifacts = out / "artifacts"
    receipt_path = out / "receipt.json"
    shutil.rmtree(ws, ignore_errors=True)
    shutil.rmtree(products, ignore_errors=True)
    shutil.rmtree(out / "fixture-src", ignore_errors=True)
    products.mkdir(parents=True)

    g09 = examples_root / "examples" / "g09-sprites-and-frames"
    # assemble the product dirs the adapter consumes
    for product, (kind, slug, world) in sorted(PRODUCT_MAP.items()):
        if kind == "public":
            spec = ENTRIES[slug]
            src = g09 / spec["project"] / "generated" / world
            shutil.copytree(src, products / product)
        else:
            staged = stage_fixture(examples_root, slug, out / "fixture-src")
            r = lower(generator, staged / "main.at", products / product, "sprites-2d")
            if r.returncode != 0:
                print(f"fixture lower failed for {slug}: {r.stderr.decode()[-500:]}",
                      file=sys.stderr)
                return 1

    if args.controls:
        tmp = Path(tempfile.mkdtemp(prefix="verify-node2d-sprites-"))
        try:
            for line in run_controls(generator, runner, args.runner_sha, record,
                                     examples_root, tmp):
                print("control:", line)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(driver_root=str(driver), agp_root=str(agp_root)), encoding="utf-8")
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "gallery_runtime.rs")

    sources = bound_source_set(examples_root)
    sources_path = out / "consumed-sources.json"
    sources_path.write_text(json.dumps(sources, indent=1, sort_keys=True), encoding="utf-8")

    env = dict(os.environ,
               RUST_MIN_STACK="33554432",
               N2DS_EXAMPLES_ROOT=str(examples_root),
               N2DS_PRODUCTS_ROOT=str(products),
               N2DS_ASSETS=str(out / "assets"),
               N2DS_ARTIFACTS=str(artifacts),
               N2DS_RECEIPT=str(receipt_path),
               N2DS_RUNNER_SHA=args.runner_sha,
               N2DS_SOURCES=str(sources_path),
               CARGO_TARGET_DIR=str(out / "target"))
    (out / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(g09 / "atlas" / "src" / "assets" / "atlas.png", out / "assets" / "atlas.png")
    shutil.copyfile(g09 / "character" / "src" / "assets" / "character.png",
                    out / "assets" / "character.png")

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
          f"sources bound for {len(receipt.get('sources', {}))} files")
    if failed or dupes:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}", file=sys.stderr)
        if dupes:
            print(f"  DUPLICATE oracle names: {dupes}", file=sys.stderr)
        return 1

    required = {
        "g09/atlas": [
            "atlas_main_frame_flip_left_right", "atlas_transparent_underlay_layer_order",
            "atlas_half_alpha_cpu_gpu_composite", "atlas_alt_cadence_same_tick",
            "atlas_flip_negative_control", "atlas_destroy_respawn_default_sprite",
            "atlas_stale_handle_rejected", "atlas_pause_step_stop_fresh_run",
            "atlas_alpha_negative_control",
        ],
        "g09/character": [
            "character_idle_run_left_right", "character_jump_fall_land",
            "character_pose_gpu_pixels", "character_reused_capture_negative_control",
            "character_collision_and_camera", "character_pause_step_stop_fresh_run",
            "character_main_alt_same_motion", "character_wrong_air_run_negative_control",
            "character_budget_32_pass_33_refused",
        ],
    }
    sources_map = example_relative_sources(dict(receipt.get("sources", {})), examples_root)
    by_sub: dict[str, list] = {}
    for o in oracles:
        by_sub.setdefault(o["subentry"], []).append(o)
    # one receipt file per subentry (the g11 strictness shape: each node2d
    # acceptance file records exactly its own subentry)
    written = []
    for slug in requested:
        sid = ENTRIES[slug]["sub"]
        rows = by_sub.get(sid, [])
        if not rows:
            print(f"no oracles recorded for {sid}", file=sys.stderr)
            return 1
        got = [o["name"] for o in rows]
        missing = [n for n in required[sid] if n not in got]
        if missing:
            print(f"{sid}: required oracle names missing: {missing}", file=sys.stderr)
            return 1
        acc_path = examples_root / "previews" / "g09-sprites-and-frames" / \
            node_authoring_receipt_name(sid)
        record = {"passed": all(o["passed"] for o in rows),
                  "oracles": [{"name": o["name"], "passed": o["passed"],
                               "detail": o["detail"][:300]} for o in rows],
                  "sources": sources_map}
        if args.check_only:
            if not acc_path.is_file():
                print(f"shipped acceptance missing: {acc_path}", file=sys.stderr)
                return 1
            acc = json.loads(acc_path.read_text(encoding="utf-8"))
            if acc.get("engine_runner_sha256") != args.runner_sha:
                print(f"{sid}: shipped acceptance runner != --runner-sha", file=sys.stderr)
                return 1
            shipped = acc["subentries"].get(sid)
            if not shipped or shipped.get("passed") is not True:
                print(f"{sid} shipped acceptance missing", file=sys.stderr)
                return 1
            if [o["name"] for o in record["oracles"]] != \
                    [o["name"] for o in shipped.get("oracles", [])]:
                print(f"{sid}: oracle name set/order drifted", file=sys.stderr)
                return 1
            if shipped.get("sources") != sources_map:
                print(f"{sid}: shipped source binding drift", file=sys.stderr)
                return 1
            print(f"check-only: {sid} shipped acceptance matches a fresh receipt")
            continue
        acc_path.parent.mkdir(parents=True, exist_ok=True)
        acc = {"schema": "ag-examples.acceptance/1",
               "engine_runner_sha256": args.runner_sha,
               "subentries": {sid: record}}
        acc_path.write_text(json.dumps(acc, indent=1) + "\n", encoding="utf-8")
        written.append(str(acc_path))
    for w in written:
        print(f"acceptance written: {w}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
