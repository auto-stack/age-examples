#!/usr/bin/env python3
"""PLAN-012 node3d motion acceptance harness: runs the frozen per-subentry
oracles for the three migrated motion entries (g07/layout-a, g07/layout-b,
g08/3d) on the delivered auto-ui/PLAN-027 components-3d-runtime chain (the
ag-012 rebuild tools pinned by engine-locks/auto-ui-027-r2.json).

Usage:
  python tools/verify_node3d_motion.py --engine <autographics-authoring.exe>
      --generator <node2d-lower.exe> --engine-root <pinned auto-ui experimental dir>
      [--controls] [--check-only] [--examples-root DIR] [--out DIR]
      [--lifecycle-rounds N] [--only-slug SLUG]

The engine and generator identities must match the r2 lock and the registry
pins. The 24 original PLAN-880 oracle names run verbatim through the
materialized checks/node3d_motion adapter (real Auto/Host/GPU, host input and
camera events); every extra adapter row is a named negative control (neg_*).
--controls adds the named python battery: cold regeneration of every
generated product from its shipped closure alone, the speed source mutation,
the face-rule source mutation, the 33rd-charge budget fault replay
(scratch two-move source) and stale-capture sensitivity. Reports and PNGs
stay under --out; the durable records are previews/<slug>/acceptance-node3d
[.json|-b.json] (facts only, no absolute paths) written unless --check-only.
Exit 0 iff all requested checks pass.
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

ORACLE_SOURCE = REPO / "checks" / "node3d_motion" / "gallery_runtime.rs"

TARGETS = (("g07-character3d", "g07/layout-a"),
           ("g07-character3d", "g07/layout-b"),
           ("g08-runtime-cameras", "g08/3d"))

CARGO_TOML = """[package]
name = "n3dm-acceptance"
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


class Battery:
    """One subentry's oracle run; collects named records + failures."""

    def __init__(self, runner: "ve.Runner", label: str):
        self.runner = runner
        self.label = label
        self.oracles: list[dict] = []
        self.failures: list[str] = []

    def record(self, name: str, cond: bool, runner_bound: bool = True, **facts) -> bool:
        row = {"name": name, "passed": bool(cond)}
        if runner_bound:
            row["runner_sha256"] = self.runner.sha
        row.update({k: v for k, v in facts.items() if v is not None})
        self.oracles.append(row)
        if not cond:
            self.failures.append(f"{self.label}/{name}")
            print(f"FAIL {self.label}: {name} {facts}")
        else:
            print(f"PASS {self.label}: {name}")
        return bool(cond)


def prod_dir(ex_dir: Path, sid: str, variant: str) -> Path:
    sub = next(s for s in json.loads((ex_dir / "example.json")
                .read_text(encoding="utf-8"))["subentries"] if s["id"] == sid)
    return ex_dir / Path(sub["variants"]["choices"][variant]["scene"]).parent


def lifecycle(b: Battery, sid: str, scene: Path, out: Path, rounds: int) -> None:
    """20 fresh open->frames->stop cycles must keep the document byte-stable,
    the capture digest byte-stable and every run green (public CLI)."""
    r = b.runner
    doc0 = cap0 = None
    stable = True
    for i in range(rounds):
        run = r.run_bounded(scene, frames=30,
                            report=f"n3dm-{sid.replace('/', '-')}-lc-{i}")
        ins = r.inspect(scene)
        if run["_exit"] != 0 or run.get("error") is not None:
            stable = False
            break
        if doc0 is None:
            doc0, cap0 = run["document"], run["three"]
        elif run["document"] != doc0 or run["three"] != cap0 \
                or ins["document"] != doc0:
            stable = False
            break
    b.record("neg_lifecycle-drift-refused", stable, rounds=rounds)


def controls(b: Battery, slug: str, sid: str, ex_dir: Path, ex: dict,
             engine: Path, generator: Path, out: Path) -> None:
    r = b.runner
    sub = next(s for s in ex["subentries"] if s["id"] == sid)
    choices = sub["variants"]["choices"]

    def regen_from(src_dir: Path, stem: str, dst: Path) -> bool:
        p = run_cmd([generator, "--profile", "components-3d-runtime",
                     "--entry", src_dir / f"{stem}.at", "--out", dst], timeout=300)
        return p.returncode == 0

    # Cold regeneration: closure modules alone regenerate every generated
    # product byte-identically (identity modulo provenance.product).
    for cname, choice in sorted(choices.items()):
        prod = ex_dir / Path(choice["scene"]).parent
        cold = out / f"cold-{sid.replace('/', '-')}-{cname}"
        shutil.rmtree(cold, ignore_errors=True)
        cold.mkdir(parents=True)
        ident = json.loads((prod / "identity.json").read_text(encoding="utf-8"))
        stem = Path(choice["scene"]).parent.name
        for row in ident["closure"]:
            shutil.copyfile(prod / "closure" / f"{row['name']}.at",
                            cold / f"{row['name']}.at")
        regen = out / f"regen-{sid.replace('/', '-')}-{cname}"
        if not regen_from(cold, stem, regen):
            b.record(f"neg_cold-regen-{cname}-byte-identity", False,
                     error="generator failed on shipped closure")
            continue
        same = (regen / "scene.agscene").read_bytes() \
            == (prod / "scene.agscene").read_bytes()
        same &= (regen / "world.at").read_bytes() == (prod / "world.at").read_bytes()
        for row in ident["closure"]:
            same &= (regen / "closure" / f"{row['name']}.at").read_bytes() \
                == (prod / "closure" / f"{row['name']}.at").read_bytes()
        i_new = json.loads((regen / "identity.json").read_text(encoding="utf-8"))
        i_new.get("provenance", {})["product"] = \
            ident.get("provenance", {}).get("product")
        same &= i_new == ident
        b.record(f"neg_cold-regen-{cname}-byte-identity", same)

    if sid != "g07/layout-a":
        return

    # Source mutation controls run on scratch copies of layout-a/src; the
    # committed sources and products stay untouched.
    src = ex_dir / "layout-a" / "src"
    stem = "main"

    def mutate_and_compare(name: str, mutate) -> None:
        stage = out / f"mut-{name}"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        for f in src.glob("*.at"):
            shutil.copyfile(f, stage / f.name)
        mutate(stage)
        regen = out / f"mut-{name}-gen"
        shutil.rmtree(regen, ignore_errors=True)
        if not regen_from(stage, stem, regen):
            b.record(name, False, error="generator refused the mutated source")
            return
        frozen_world = (ex_dir / "layout-a" / "generated" / "main" / "world.at")
        changed = (regen / "world.at").read_bytes() != frozen_world.read_bytes()
        b.record(name, changed)

    # speed mutation: the source edit must change the lowered product (and
    # the runtime displacement difference is oracle speed4_to_5_sensitive).
    mutate_and_compare("neg_speed-source-mutation-changes-product",
                       lambda d: (d / "character.at").write_text(
                           (d / "character.at").read_text(encoding="utf-8")
                           .replace("var speed = 4.0", "var speed = 6.0"),
                           encoding="utf-8"))
    # face-rule mutation: the face update lines are part of the shipped
    # behavior; removing them must change the product (the rules cannot be
    # silently dropped from the chain).
    def drop_face(d: Path) -> None:
        p = d / "character.at"
        t = p.read_text(encoding="utf-8")
        t = t.replace("""            if mx != 0 {
                .face_x = mx
                .face_z = mz
            }
            if mz != 0 {
                .face_x = mx
                .face_z = mz
            }
""", "")
        p.write_text(t, encoding="utf-8")
    mutate_and_compare("neg_face-rule-mutation-changes-product", drop_face)

    # 33rd-charge budget fault: a second move3d in one tick must be refused
    # by the delivered chain (fault 10) - or rejected outright by the
    # generator; either is a named refusal, neither may run green.
    stage = out / "mut-budget"
    shutil.rmtree(stage, ignore_errors=True)
    stage.mkdir(parents=True)
    for f in src.glob("*.at"):
        shutil.copyfile(f, stage / f.name)
    p = stage / "character.at"
    t = p.read_text(encoding="utf-8")
    t = t.replace("""            let q = refs.body.move3d(dx, .vy * dt, dz)
            .grounded = refs.body.grounded(q)""",
                  """            let q = refs.body.move3d(dx, .vy * dt, dz)
            let q2 = refs.body.move3d(dx, .vy * dt, dz)
            .grounded = refs.body.grounded(q2)""")
    p.write_text(t, encoding="utf-8")
    regen = out / "mut-budget-gen"
    shutil.rmtree(regen, ignore_errors=True)
    gen_ok = regen_from(stage, stem, regen)
    if not gen_ok:
        b.record("neg_budget-33rd-charge-refused", True,
                 refusal="generator rejected the two-move source")
    else:
        run = r.run_bounded(regen / "scene.agscene", frames=10, report="n3dm-budget")
        faulted = run["_exit"] != 0 or run.get("error") is not None
        detail = (run.get("error") or "")[:120]
        b.record("neg_budget-33rd-charge-refused", faulted, fault=detail)

    # Stale-capture sensitivity: a fresh capture digest must equal its own
    # product's re-run and disagree with the OTHER layout's product (the
    # main/main-fast twins legitimately render identically without input -
    # the runtime speed sensitivity is oracle speed4_to_5_sensitive).
    caps = {}
    for label, rel in (("a", "layout-a"), ("b", "layout-b")):
        run = r.run_bounded(ex_dir / rel / "generated" / "main"
                            / "scene.agscene", frames=30,
                            report=f"n3dm-stale-{label}")
        caps[label] = run.get("three")
    b.record("neg_stale-capture-sensitivity",
             caps.get("a") is not None and caps.get("b") is not None
             and caps.get("a") != caps.get("b"),
             layout_a=caps.get("a"), layout_b=caps.get("b"))


def stage_scripts(examples_root: Path, targets) -> None:
    """Launch-time materialization (gallery.py launch semantics): the engine
    loader resolves the scene-embedded behavior at scripts/<sha>.at next to
    the scene. This copies the frozen generated world bytes - never an edit;
    the path is git-ignored and never committed."""
    for slug, sid in targets:
        ex_dir = examples_root / slug
        ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == sid)
        for cname, choice in sorted(sub["variants"]["choices"].items()):
            prod = ex_dir / Path(choice["scene"]).parent
            doc = json.loads((prod / "scene.agscene").read_text(encoding="utf-8"))
            sha = doc["behavior"]["source"]["sha256"]
            scripts = prod / "scripts"
            target = scripts / f"{sha}.at"
            if target.is_file() and sha256_file(target) == sha                     and sha256_file(prod / "world.at") == sha:
                continue
            scripts.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(prod / "world.at", target)


def materialize_and_run(engine_root: Path, out: Path, only_subs: list,
                   examples_root: Path) -> dict:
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
               N3DM_EXAMPLES_ROOT=str(examples_root),
               N3DM_RECEIPT=str(receipt_path),
               N3DM_ARTIFACTS=str(artifacts),
               N3DM_ONLY=",".join(only_subs),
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


def verify(root: Path, engine: Path, generator: Path, engine_root: Path, out: Path,
           examples_root: Path | None, controls_on: bool, check_only: bool,
           lifecycle_rounds: int, only_slug: str | None = None) -> tuple[bool, list[str]]:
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
    targets = targets_for(examples_root, only_slug)
    only_subs = [sid for _, sid in targets]
    stage_scripts(examples_root, targets)

    # One adapter run covers every requested subentry (single GPU instance).
    receipt = materialize_and_run(engine_root, out, only_subs, root)
    oracles = receipt["oracles"]
    failed = [o for o in oracles if o["passed"] is not True]
    if failed:
        for o in failed:
            print(f"  FAIL {o['subentry']}/{o['name']}: {o['detail']}",
                  file=sys.stderr)
        ok = False
        failures.extend(f"{o['subentry']}/{o['name']}" for o in failed)
    print(f"adapter receipt: {len(oracles)} oracles, {len(failed)} failed")

    by_sid: dict[str, list[dict]] = {}
    for o in oracles:
        by_sid.setdefault(o["subentry"], []).append(o)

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
        b = Battery(runner, sid)
        b.oracles = list(by_sid.get(sid, []))
        names = {o["name"] for o in b.oracles}
        required = node_authoring.required_oracles(sid)
        if not required <= names:
            b.failures.append(f"{sid}: missing required oracles "
                              f"{sorted(required - names)}")
        scene = ex_dir / variants["choices"]["main"]["scene"]
        lifecycle(b, sid, scene, work, lifecycle_rounds)
        if controls_on:
            controls(b, slug, sid, ex_dir, ex, engine, generator, work)
        if b.failures:
            ok = False
            failures.extend(b.failures)
        if not check_only:
            sources = {rel: sha256_file(ex_dir / rel)
                       for rel in sorted(node_authoring.declared_sources(ex_dir, ex, sub))}
            rec_oracles = [{k: v for k, v in o.items() if k != "detail"}
                           for o in b.oracles]
            passed = all(o["passed"] is True for o in rec_oracles) \
                and required <= {o["name"] for o in rec_oracles} and not b.failures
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
                b.failures.append(f"{sid}: committed receipt source drift at "
                                  f"check-only root: {drifted[:4]}")
                ok = False
                failures.extend(b.failures)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--generator", required=True)
    ap.add_argument("--engine-root", required=True,
                    help="pinned auto-ui checkout containing experimental/"
                         "autographics-auto-driver and autographics-prototype")
    ap.add_argument("--examples-root", default=None,
                    help="alternate examples/ root (package B-location runs)")
    ap.add_argument("--only-slug", default=None,
                    help="restrict to one example slug (package single-example roots)")
    ap.add_argument("--out", default=None, help="evidence dir")
    ap.add_argument("--controls", action="store_true",
                    help="run the named negative battery (cold regeneration, "
                         "source mutations, budget fault, stale-capture)")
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
        else REPO / "out" / "node3d-motion"
    if args.examples_root:
        examples_root = Path(args.examples_root).resolve()
        root = examples_root.parent
    else:
        root = REPO
        examples_root = None
    ok, failures = verify(root, engine, generator, engine_root, out,
                          examples_root, args.controls, args.check_only,
                          args.lifecycle_rounds, args.only_slug)
    if ok:
        print("PASS verify_node3d_motion: twenty-four obligations"
              + (" + negative battery" if args.controls else "")
              + f" + {args.lifecycle_rounds}-round lifecycle all green")
        return 0
    print("FAIL verify_node3d_motion:")
    for f in failures:
        print(" -", f)
    return 1


if __name__ == "__main__":
    sys.exit(main())
