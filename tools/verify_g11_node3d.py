#!/usr/bin/env python3
"""PLAN-013 G11/3d acceptance driver: the original 25-item oracle battery on
the ACTUAL authored modules and frozen generated products of
examples/g11-runtime-objects/3d, through the delivered auto-ui/PLAN-030
components-3d-bindings chain (real Auto -> Host -> offscreen GPU), plus the
named negative/lifecycle battery and the strict per-subentry receipt.

Materializes a standalone cargo workspace whose only dependency is the
pinned auto-ui consumer package (explicit --engine-root; the engine source
is never modified), copies the committed checks/g11_node3d/gallery_runtime.rs
oracle into it, and runs it single-threaded against the committed generated
products (and the tool-generated stale negative). Identity gates: the runner
and generator bytes must match the engine-locks/auto-ui-030.json pins and
the registry pins before anything runs. --controls adds the named python
battery: byte-identical regeneration of every committed product from its
shipped src entry (identity modulo provenance.product), comment-only source
independence (comments never leak into products), semantic source mutation
sensitivity, closure-only A->B regeneration, and the stale negative product
generation. Reports and PNGs stay under --out; the durable record is
previews/g11-runtime-objects/acceptance-node3d.json (facts only, no
absolute paths) written unless --check-only (which re-checks the committed
receipt's source binding instead). Exit 0 iff everything requested passed.

Usage:
  python tools/verify_g11_node3d.py --engine <autographics-authoring.exe>
      --generator <node2d-lower.exe> --engine-root <pinned auto-ui experimental dir>
      [--controls] [--check-only] [--examples-root DIR] [--out DIR]
      [--lifecycle-rounds N]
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

TOOLS = Path(__file__).resolve().parent
REPO = TOOLS.parent

_spec = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gallery)
node_authoring = gallery.node_authoring

_spec2 = importlib.util.spec_from_file_location(
    "ve", TOOLS / "verify_examples.py")
ve = importlib.util.module_from_spec(_spec2)
_spec2.loader.exec_module(ve)

ORACLE_SOURCE = REPO / "checks" / "g11_node3d" / "gallery_runtime.rs"

TARGETS = (("g11-runtime-objects", "g11/3d"),)
PROJECT = "3d"
READY_VARIANTS = ("main", "main-alt", "main-triple", "main-geometry", "main-oldgen")
NEGATIVE_VARIANTS = {"stale": "src-negative/stale/main.at"}

CARGO_TOML = """[package]
name = "g11n3d-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = {{ path = {engine_root!r} }}
agp = {{ path = {agp_root!r} }}
serde_json = "1"

[profile.dev]
debug = 0

[workspace]
"""


def targets_for(examples_root: Path, only_slug: str | None) -> list:
    targets = [(slug, sid) for slug, sid in TARGETS
               if only_slug in (None, slug)
               and (examples_root / slug / "example.json").is_file()]
    if not targets:
        raise SystemExit("no requested example present under --examples-root")
    return targets


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list, timeout: int = 300, extra_env: dict | None = None
            ) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    if extra_env:
        env.update(extra_env)
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True,
                          timeout=timeout)


def lower(generator: Path, entry: Path, out: Path) -> subprocess.CompletedProcess:
    return run_cmd([generator, "--profile", "components-3d-bindings",
                    "--entry", entry, "--out", out], timeout=1800)


def compare_product(frozen: Path, fresh: Path) -> list[str]:
    """Byte identity of a generated product; identity.json is compared as
    parsed JSON modulo the provenance.product out-dir label (the generator
    stamps the invocation out-dir there; everything else must be equal)."""
    drift = []
    for name in ("world.at", "scene.agscene"):
        if (frozen / name).read_bytes() != (fresh / name).read_bytes():
            drift.append(name)
    for closure_file in sorted((frozen / "closure").glob("*.at")):
        fresh_file = fresh / "closure" / closure_file.name
        if not fresh_file.is_file() or closure_file.read_bytes() != fresh_file.read_bytes():
            drift.append(f"closure/{closure_file.name}")
    a = json.loads((frozen / "identity.json").read_text(encoding="utf-8"))
    b = json.loads((fresh / "identity.json").read_text(encoding="utf-8"))
    for d in (a, b):
        prov = d.get("provenance")
        if isinstance(prov, dict):
            prov.pop("product", None)
    if a != b:
        drift.append("identity.json(mod provenance.product)")
    return drift


class Battery:
    """One subentry's oracle run; collects named records + failures."""

    def __init__(self, runner_sha: str, label: str):
        self.runner_sha = runner_sha
        self.label = label
        self.failures: list[str] = []


def stage_scripts(examples_root: Path, targets: list) -> None:
    """Launch staging layout for the public-CLI lifecycle runs (gitignored)."""
    for slug, sid in targets:
        ex_dir = examples_root / slug
        ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == sid)
        prod = ex_dir / Path(sub["variants"]["choices"]["main"]["behavior"]).parent
        sha = json.loads(prod.joinpath("identity.json").read_text(encoding="utf-8"))[
            "user_source_sha256"]
        scripts = prod / "scripts"
        scripts.mkdir(parents=True, exist_ok=True)
        target = scripts / f"{sha}.at"
        if not target.is_file():
            shutil.copyfile(prod / "world.at", target)


def materialize_and_run(engine_root: Path, out: Path, examples_root: Path,
                        runner_sha: str, stale_root: Path) -> dict:
    """Materialize the standalone adapter workspace and run it; returns the
    parsed oracle receipt."""
    driver = engine_root / "autographics-auto-driver"
    agp_root = engine_root / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        raise SystemExit(f"engine root must contain both workspaces: {engine_root}")
    ws = out / "ws"
    artifacts = out / "artifacts"
    receipt_path = out / "receipt.json"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)),
        encoding="utf-8")
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "gallery_runtime.rs")
    env = dict(os.environ,
               RUST_MIN_STACK="16777216",
               G11N3D_EXAMPLES_ROOT=str(examples_root),
               G11N3D_RECEIPT=str(receipt_path),
               G11N3D_ARTIFACTS=str(artifacts),
               G11N3D_STALE_ROOT=str(stale_root),
               G11N3D_RUNNER_SHA=runner_sha,
               CARGO_TARGET_DIR=str(out / "target"))
    lock = run_cmd(["cargo", "generate-lockfile", "--offline",
                    "--manifest-path", str(ws / "Cargo.toml")], timeout=300)
    if lock.returncode != 0:
        raise SystemExit(f"generate-lockfile failed: "
                         f"{lock.stderr.decode()[-800:]}")
    test = run_cmd(["cargo", "test", "--locked", "--offline", "--manifest-path",
                    str(ws / "Cargo.toml"), "--", "--test-threads=1"],
                   timeout=3600, extra_env=env)
    if test.returncode != 0:
        print(f"adapter tests failed (rc={test.returncode}):\n"
              f"--stdout--\n{test.stdout.decode()[-4000:]}\n"
              f"--stderr--\n{test.stderr.decode()[-4000:]}", file=sys.stderr)
        raise SystemExit(1)
    return json.loads(receipt_path.read_text(encoding="utf-8"))


def lifecycle(b_runner: "ve.Runner", label: str, scene: Path, out: Path,
              rounds: int, failures: list[str]) -> None:
    """20 fresh public-CLI open->frames->stop cycles must run green."""
    for i in range(rounds):
        run = b_runner.run_bounded(scene, frames=30, report=f"{label}-lc-{i}")
        if run.get("_exit") != 0 or (run.get("error") or "").strip():
            failures.append(f"{label}: lifecycle round {i} not green "
                            f"(exit={run.get('_exit')} error={run.get('error')})")
            print(f"FAIL {label}: lifecycle round {i} "
                  f"exit={run.get('_exit')} error={run.get('error')}")
            return
    print(f"PASS {label}: {rounds} public-CLI lifecycle rounds green")


def controls(examples_root: Path, slug: str, sid: str, generator: Path,
             work: Path, failures: list[str]) -> None:
    """Named python battery over the real committed tree (read-only):
    regeneration identity, comment independence, mutation sensitivity,
    closure-only A->B, stale negative product generation."""
    ex_dir = examples_root / slug
    project = ex_dir / PROJECT
    for variant in READY_VARIANTS:
        out = work / f"regen-{variant}"
        r = lower(generator, project / "src" / f"{variant}.at", out)
        if r.returncode != 0:
            failures.append(f"{sid}: lower failed for {variant}: "
                            f"{r.stdout.decode()[-400:]} {r.stderr.decode()[-400:]}")
            continue
        drift = compare_product(project / "generated" / variant, out)
        if drift:
            failures.append(f"{sid}: regenerated {variant} drifts: {drift}")
            print(f"FAIL {sid}: regen {variant} drift {drift}")
        else:
            print(f"PASS {sid}: regen {variant} byte-identical")

    # comment-only source edit: products stay byte-identical (identity module
    # hash moves; world/scene bytes must not).
    with tempfile.TemporaryDirectory() as td:
        mut = Path(td) / "mut"
        shutil.copytree(project / "src", mut)
        entry = mut / "main.at"
        entry.write_text(entry.read_text(encoding="utf-8") + "\n// probe comment\n",
                         encoding="utf-8")
        out = work / "regen-comment"
        r = lower(generator, entry, out)
        if r.returncode != 0:
            failures.append(f"{sid}: comment-probe lower failed")
        else:
            drift = [name for name in ("world.at", "scene.agscene")
                     if (project / "generated" / "main" / name).read_bytes()
                     != (out / name).read_bytes()]
            if drift:
                failures.append(f"{sid}: comment-only edit leaked into {drift}")
            else:
                print(f"PASS {sid}: comment-only edit keeps world/scene bytes")

    # semantic source edit: the product must move (sha sensitivity).
    with tempfile.TemporaryDirectory() as td:
        mut = Path(td) / "mut"
        shutil.copytree(project / "src", mut)
        entry = mut / "main.at"
        text = entry.read_text(encoding="utf-8")
        assert "speed: 2.0" in text
        entry.write_text(text.replace("speed: 2.0", "speed: 2.1", 1),
                         encoding="utf-8")
        out = work / "regen-sem"
        r = lower(generator, entry, out)
        if r.returncode != 0:
            failures.append(f"{sid}: mutation-probe lower failed")
        elif (project / "generated" / "main" / "world.at").read_bytes() \
                == (out / "world.at").read_bytes():
            failures.append(f"{sid}: semantic speed edit did not move world.at")
        else:
            print(f"PASS {sid}: semantic edit moves world.at (sha sensitivity)")

    # closure-only A->B: regenerate main from its shipped closure alone.
    closure_entry = project / "generated" / "main" / "closure" / "main.at"
    out = work / "regen-closure-only"
    r = lower(generator, closure_entry, out)
    if r.returncode != 0:
        failures.append(f"{sid}: closure-only lower failed")
    else:
        drift = compare_product(project / "generated" / "main", out)
        if drift:
            failures.append(f"{sid}: closure-only A->B drifts: {drift}")
        else:
            print(f"PASS {sid}: closure-only A->B byte-identical")

    # stale negative product: the permanent negative fixture must generate.
    stale_out = work / "gen-stale"
    r = lower(generator, project / NEGATIVE_VARIANTS["stale"], stale_out)
    if r.returncode != 0:
        failures.append(f"{sid}: stale negative lower failed: "
                        f"{r.stdout.decode()[-200:]}")
    else:
        stale_out.rename(work / "stale-product")
        print(f"PASS {sid}: stale negative product generated")


def verify(root: Path, engine: Path, generator: Path, engine_root: Path, out: Path,
           examples_root: Path | None, controls_on: bool, check_only: bool,
           lifecycle_rounds: int) -> tuple[bool, list[str]]:
    ok = True
    failures: list[str] = []
    runner_sha = sha256_file(engine)
    generator_sha = sha256_file(generator)
    out.mkdir(parents=True, exist_ok=True)
    work = out / "reports"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    runner = ve.Runner(engine, runner_sha, work)
    examples_root = examples_root or (root / "examples")
    root = examples_root.parent
    targets = targets_for(examples_root, None)
    stage_scripts(examples_root, targets)

    # The stale negative product feeds the adapter's oracle 25.
    ex_dir0 = examples_root / targets[0][0]
    project0 = ex_dir0 / PROJECT
    stale_root = out / "stale-product"
    if not stale_root.is_dir():
        r = lower(generator, project0 / NEGATIVE_VARIANTS["stale"], out / "gen-stale")
        if r.returncode != 0:
            raise SystemExit(f"stale negative lower failed: {r.stderr.decode()[-300:]}")
        (out / "gen-stale").rename(stale_root)

    # One adapter run covers the whole battery (single GPU instance).
    receipt = materialize_and_run(engine_root, out, examples_root, runner_sha,
                                  stale_root)
    oracles = receipt["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    if failed:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}",
                  file=sys.stderr)
        ok = False
        failures.extend(f"{o['subentry']}/{o['name']}" for o in failed)
    print(f"adapter receipt: {len(oracles)} oracles, {len(failed)} failed")

    for slug, sid in targets:
        ex_dir = examples_root / slug
        ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == sid)
        variants = sub["variants"]
        lock = gallery.lock_for_subentry(root, ex, sub)
        if lock["runner"]["sha256"] != runner_sha:
            print(f"refusing: engine identity != {variants['engine_lock']} pin",
                  file=sys.stderr)
            return False, ["engine identity mismatch"]
        if lock["generator"]["sha256"] != generator_sha:
            print("refusing: generator identity != lock pin", file=sys.stderr)
            return False, ["generator identity mismatch"]
        spec = node_authoring.REGISTRY[sid]
        if spec["runner_sha256"] != runner_sha:
            print(f"refusing: registry runner pin drift for {sid}", file=sys.stderr)
            return False, ["registry runner pin drift"]
        node_authoring.validate_variants(ex_dir, sub)
        for cname, choice in sorted(variants["choices"].items()):
            node_authoring.validate_choice(ex_dir, sub, cname, choice)
        names = {o["name"] for o in oracles}
        required = node_authoring.required_oracles(sid)
        if not required <= names:
            failures.append(f"{sid}: missing required oracles "
                            f"{sorted(required - names)}")
            ok = False
        scene = ex_dir / variants["choices"]["main"]["scene"]
        lifecycle(runner, sid.replace("/", "-"), scene, work, lifecycle_rounds, failures)
        if controls_on:
            controls(examples_root, slug, sid, generator, work, failures)
        if failures:
            ok = False
        if not check_only:
            sources = {rel: sha256_file(ex_dir / rel)
                       for rel in sorted(node_authoring.declared_sources(ex_dir, ex, sub))}
            rec_oracles = [{k: v for k, v in o.items() if k != "detail"}
                           for o in oracles]
            passed = all(o["passed"] is True for o in rec_oracles) \
                and required <= {o["name"] for o in rec_oracles} and not failures
            receipt_doc = {
                "schema": "ag-examples.acceptance/1",
                "engine_runner_sha256": runner_sha,
                "generator_sha256": generator_sha,
                "subentries": {sid: {
                    "passed": passed,
                    "oracles": rec_oracles,
                    "sources": sources,
                }},
            }
            acc = root / "previews" / slug / node_authoring.receipt_name(sid)
            acc.parent.mkdir(parents=True, exist_ok=True)
            acc.write_text(json.dumps(receipt_doc, indent=1, ensure_ascii=False,
                                      sort_keys=True) + "\n", encoding="utf-8")
            print(f"receipt -> {acc.relative_to(root)}")
        else:
            acc = root / "previews" / slug / node_authoring.receipt_name(sid)
            committed = json.loads(acc.read_text(encoding="utf-8"))
            rec = committed["subentries"][sid]
            checked = {rel: h for rel, h in rec["sources"].items()
                       if rel != "example.json"}
            drifted = sorted(k for k in checked
                             if sha256_file(ex_dir / k) != checked[k])
            if drifted:
                failures.append(f"{sid}: committed receipt source drift at "
                                f"check-only root: {drifted[:4]}")
                ok = False
            else:
                print(f"PASS {sid}: committed receipt source binding intact "
                      f"({len(checked)} files)")
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True,
                    help="autographics-authoring.exe built from the pinned SDK")
    ap.add_argument("--generator", required=True,
                    help="node2d-lower.exe built from the pinned auto-ui tree")
    ap.add_argument("--engine-root", required=True,
                    help="pinned auto-ui checkout containing experimental/"
                         "autographics-auto-driver and autographics-prototype")
    ap.add_argument("--examples-root", default=None,
                    help="alternate examples/ root (package B-location runs)")
    ap.add_argument("--out", default=None, help="evidence dir")
    ap.add_argument("--controls", action="store_true",
                    help="run the named python battery (regeneration identity, "
                         "comment independence, mutation sensitivity, "
                         "closure-only A->B, stale negative)")
    ap.add_argument("--check-only", action="store_true",
                    help="verify without writing receipts (also re-checks the "
                         "committed receipt's source binding)")
    ap.add_argument("--lifecycle-rounds", type=int, default=20)
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    engine_root = Path(args.engine_root).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    if not engine_root.is_dir():
        print(f"--engine-root missing: {engine_root}", file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out \
        else REPO / "out" / "g11-node3d"
    if args.examples_root:
        examples_root = Path(args.examples_root).resolve()
        root = examples_root.parent
    else:
        root = REPO
        examples_root = None
    ok, failures = verify(root, engine, generator, engine_root, out,
                          examples_root, args.controls, args.check_only,
                          args.lifecycle_rounds)
    if ok:
        print("PASS verify_g11_node3d: original-25 battery"
              + (" + negative battery" if args.controls else "")
              + f" + {args.lifecycle_rounds}-round lifecycle all green")
        return 0
    print("FAIL verify_g11_node3d:")
    for f in failures:
        print(" -", f)
    return 1


if __name__ == "__main__":
    sys.exit(main())
