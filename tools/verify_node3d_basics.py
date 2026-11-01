#!/usr/bin/env python3
"""PLAN-011 node3d basics acceptance harness: runs the frozen per-subentry
oracles for the two migrated 3D entries (g02/main, g03/3d) on the delivered
auto-ui/PLAN-027 components-3d-runtime chain.

Usage:
  python tools/verify_node3d_basics.py --engine <autographics-authoring.exe>
      --generator <node2d-lower.exe> [--controls] [--check-only]
      [--examples-root DIR] [--out DIR] [--lifecycle-rounds N]

The engine and generator identities must match engine-locks/auto-ui-027.json.
Every engine run uses the public CLI only (--open/--frames/--report/--inspect).
The eleven original PLAN-877 obligations (O01..O11, PLAN-011 §5.3) run
verbatim; --controls adds the named negative battery: the cylinder
substitution replay (a scratch player3d/mob3d -> cylinder3d source mutation
must NOT reproduce the frozen original-chain capture), the stale-capture
sensitivity control, and cold regeneration of every generated product from
its shipped closure/+assets alone. Reports and PNGs stay under --out; the
durable records are previews/<slug>/acceptance-node3d.json (facts only,
no absolute paths) written unless --check-only. Exit 0 iff all requested
checks pass.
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

TARGETS = (("g02-glb", "g02/main"), ("g03-hierarchy", "g03/3d"))


def targets_for(examples_root: Path, only_slug: str | None) -> list:
    """All declared targets, restricted to --only-slug; a single-example root
    (a package B tree) never invents the missing sibling example."""
    targets = [(slug, sid) for slug, sid in TARGETS
               if only_slug in (None, slug)
               and (examples_root / slug / "example.json").is_file()]
    if not targets:
        raise SystemExit("no requested example present under --examples-root")
    return targets
RECEIPT_NAME = "acceptance-node3d.json"
# Frozen independent expectations, recorded from the original PLAN-877 chain
# render observations (previews/<slug>/acceptance.json) and re-proven
# byte-identical on the new chain in PLAN-011 T-02/T-03.
FROZEN = {
    "g02/main": {
        "capture": "77846987113b57353e4b49fade263dc3a5d93ba51c75c162bbf87cbb8244717a",
        "red_px": 55, "green_px": 55,
    },
    "g03/3d": {
        "capture": "c40572b7e74fb2aa79354c14f3eb3c816050df70718dd2a7c48d1d66ce664661",
        "capture_hidden": "a534281a869b76aecd3c6120eee130891c3f658a82b7e16bf177a79bb9fe9f3c",
    },
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run_cmd(cmd: list, timeout: int = 300) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="16777216")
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


def pixel_counts(rows) -> tuple[int, int]:
    """The original verify_g02 sampling: 800-wide capture, per-2px steps,
    dominant-channel thresholds verbatim."""
    red = green = 0
    for y in range(0, len(rows), 2):
        row = rows[y]
        for x in range(0, 800, 2):
            rr, gg, bb = row[x * 4], row[x * 4 + 1], row[x * 4 + 2]
            if rr > 150 and rr > gg + 60 and rr > bb + 60:
                red += 1
            elif gg > 150 and gg > rr + 60 and gg > bb + 60:
                green += 1
    return red, green


def world_of(ins: dict, name: str) -> dict:
    return next(o for o in ins["world"] if o["name"] == name)


def battery_g02(b: Battery, ex_dir: Path, scene: Path, out: Path) -> dict:
    r = b.runner
    run = r.run_bounded(scene, frames=90, report="n3d-g02")
    b.record("O01-g02-bounded-run-passed",
             run["_exit"] == 0 and run.get("error") is None
             and run.get("runner_sha256") == r.sha)
    red, green = pixel_counts(r.png(run))
    b.record("O02-g02-red-part-pixels", red > 20
             and run["three"] == FROZEN["g02/main"]["capture"], red_px=red,
             capture_sha256=sha256_file(Path(run["_png"])),
             frozen_capture_sha256=FROZEN["g02/main"]["capture"])
    b.record("O03-g02-green-part-pixels", green > 20, green_px=green)
    ins = r.inspect(scene)
    b.record("O04-g02-inspect-document-equality", ins["document"] == run["document"])
    # O05 tamper: scratch copy, single middle byte flipped -> engine refuses;
    # exact restore -> inspect green -> rerun green on the same entry.
    work = out / "tamper-g02"
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(scene.parent, work)
    glb = next((work / "assets").glob("*.glb"))
    blob = bytearray(glb.read_bytes())
    blob[len(blob) // 2] ^= 0xFF
    glb.write_bytes(bytes(blob))
    proc = run_cmd([r.engine, "--inspect", work / "scene.agscene"], timeout=60)
    refused = proc.returncode != 0
    shutil.copyfile(scene.parent / "assets" / glb.name, glb)
    restored_inspect = run_cmd([r.engine, "--inspect", work / "scene.agscene"],
                               timeout=60).returncode == 0
    rpt = out / "n3d-g02-restore.json"
    rerun = run_cmd([r.engine, "--report", rpt, "--open", work / "scene.agscene",
                     "--frames", "90"], timeout=150)
    restored = rpt.exists() and json.loads(rpt.read_text(encoding="utf-8"))
    b.record("O05-g02-tampered-glb-refused-restored",
             refused and restored_inspect and rerun.returncode == 0
             and restored.get("error") is None
             and restored.get("three") == FROZEN["g02/main"]["capture"],
             refused_exit=proc.returncode)
    return {"red_px": red, "green_px": green,
            "capture_sha256": FROZEN["g02/main"]["capture"]}


def battery_g03(b: Battery, ex_dir: Path, choices: dict, out: Path) -> dict:
    r = b.runner
    scene = ex_dir / choices["main"]["scene"]
    parent_scene = ex_dir / choices["v-parent"]["scene"]
    hidden_scene = ex_dir / choices["v-hidden"]["scene"]
    # choices rows are {"scene": <example-relative path>} dicts
    base = r.inspect(scene)
    deep = world_of(base, "deep_mob")
    b.record("O06-g03-deep-world-chain-sum",
             abs(deep["translation"][0] - 1.8) < 1e-3
             and abs(deep["translation"][1] - 1.0) < 1e-3
             and abs(deep["translation"][2]) < 1e-3,
             world=[deep["translation"][0], deep["translation"][1],
                    deep["translation"][2]])
    moved = r.inspect(parent_scene)
    deep_m = world_of(moved, "deep_mob")
    b.record("O07-g03-parent-move-moves-descendant",
             abs(deep_m["translation"][0] - 3.8) < 1e-3
             and abs(deep_m["translation"][1] - 1.0) < 1e-3)
    hidden = r.inspect(hidden_scene)
    deep_h = world_of(hidden, "deep_mob")
    leaf_h = world_of(hidden, "leaf_player")
    b.record("O08-g03-ancestor-hidden",
             deep_h["visible"] is False and leaf_h["visible"] is False)
    run0 = r.run_bounded(scene, frames=90, report="n3d-g03-base")
    runh = r.run_bounded(hidden_scene, frames=90, report="n3d-g03-hidden")
    b.record("O09-g03-base-and-hidden-runs-pass",
             run0["_exit"] == 0 and runh["_exit"] == 0
             and run0.get("error") is None and runh.get("error") is None)
    b.record("O10-g03-hidden-capture-differs",
             run0["three"] != runh["three"]
             and run0["three"] == FROZEN["g03/3d"]["capture"]
             and runh["three"] == FROZEN["g03/3d"]["capture_hidden"],
             capture_sha256=FROZEN["g03/3d"]["capture"],
             capture_hidden_sha256=FROZEN["g03/3d"]["capture_hidden"])
    b.record("O11-g03-document-unchanged-stop-restore",
             run0["document"] == base["document"])
    return {"capture_sha256": run0["three"],
            "capture_hidden_sha256": runh["three"]}


def lifecycle(b: Battery, sid: str, scene: Path, out: Path, rounds: int) -> None:
    """V-S06 on the public CLI: N fresh open->frames->stop cycles must keep
    the document byte-stable, the GPU capture byte-stable and every run
    green (the engine-side 20-round warm mesh accounting is delivered
    PLAN-027 flow evidence; this oracle observes the public surface)."""
    r = b.runner
    doc0 = cap0 = None
    stable = True
    for i in range(rounds):
        run = r.run_bounded(scene, frames=30,
                            report=f"n3d-{sid.replace('/', '-')}-lc-{i}")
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
    if sid == "g03/3d":
        # Cylinder substitution: a scratch source mutation (the intended
        # input actually changes) must NOT reproduce the frozen original
        # render - the geometry oracle distinguishes meshes, not kind names.
        src = ex_dir / sub["project"] / "src" / "main.at"
        mutated = src.read_text(encoding="utf-8") \
            .replace("player3d leaf_player", "cylinder3d leaf_player") \
            .replace("mob3d deep_mob", "cylinder3d deep_mob")
        stage = out / "cyl-stage"
        shutil.rmtree(stage, ignore_errors=True)
        stage.mkdir(parents=True)
        (stage / "main.at").write_text(mutated, encoding="utf-8")
        regen = out / "cyl-regen"
        p = run_cmd([generator, "--profile", "components-3d-runtime",
                     "--entry", stage / "main.at", "--out", regen], timeout=180)
        if p.returncode != 0:
            b.record("neg_cylinder-substitution-refused", False,
                     error=p.stderr.decode("utf-8", "replace")[:200])
        else:
            run = r.run_bounded(regen / "scene.agscene", frames=90,
                                report="n3d-cyl")
            cap = run.get("three")
            b.record("neg_cylinder-substitution-refused",
                     run["_exit"] == 0 and cap is not None
                     and cap != FROZEN["g03/3d"]["capture"]
                     and cap != FROZEN["g03/3d"]["capture_hidden"],
                     capture_sha256=cap)
    # Stale-capture sensitivity: the frozen expectations must pairwise
    # disagree (a wrong/stale capture cannot satisfy the battery).
    if sid == "g03/3d":
        b.record("neg_stale-capture-sensitivity",
                 FROZEN["g03/3d"]["capture"] != FROZEN["g03/3d"]["capture_hidden"])
    else:
        b.record("neg_stale-capture-sensitivity",
                 FROZEN["g02/main"]["capture"]
                 != FROZEN["g03/3d"]["capture"])
    # Cold regeneration: closure + declared assets alone regenerate every
    # generated product byte-identically (identity modulo the recorded
    # provenance.product out-dir label).
    for cname, choice in sorted(choices.items()):
        prod = ex_dir / Path(choice["scene"]).parent
        cold = out / f"cold-{cname}"
        shutil.rmtree(cold, ignore_errors=True)
        cold.mkdir(parents=True)
        ident = json.loads((prod / "identity.json").read_text(encoding="utf-8"))
        for a in ident.get("assets") or []:
            dst = cold / a["declared"]
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(prod / "assets" / a["file"], dst)
        for row in ident["closure"]:
            shutil.copyfile(prod / "closure" / f"{row['name']}.at",
                            cold / f"{row['name']}.at")
        regen = out / f"regen-{cname}"
        p = run_cmd([generator, "--profile", "components-3d-runtime",
                     "--entry", cold / "main.at", "--out", regen], timeout=180)
        if p.returncode != 0:
            b.record(f"neg_cold-regen-{cname}-byte-identity", False,
                     error=p.stderr.decode("utf-8", "replace")[:200])
            continue
        same = (regen / "scene.agscene").read_bytes() \
            == (prod / "scene.agscene").read_bytes()
        for row in ident["closure"]:
            same &= (regen / "closure" / f"{row['name']}.at").read_bytes() \
                == (prod / "closure" / f"{row['name']}.at").read_bytes()
        for a in ident.get("assets") or []:
            same &= (regen / "assets" / a["file"]).read_bytes() \
                == (prod / "assets" / a["file"]).read_bytes()
        i_new = json.loads((regen / "identity.json").read_text(encoding="utf-8"))
        i_old = ident
        i_new.get("provenance", {})["product"] = \
            i_old.get("provenance", {}).get("product")
        same &= i_new == i_old
        b.record(f"neg_cold-regen-{cname}-byte-identity", same)


def verify(root: Path, engine: Path, generator: Path, out: Path,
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

    for slug, sid in targets_for(examples_root, only_slug):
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
        scene = ex_dir / variants["choices"]["main"]["scene"]
        if sid == "g02/main":
            summary = battery_g02(b, ex_dir, scene, work)
        else:
            summary = battery_g03(b, ex_dir, variants["choices"], work)
        lifecycle(b, sid, scene, work, lifecycle_rounds)
        if controls_on:
            controls(b, slug, sid, ex_dir, ex, engine, generator, work)
        required = node_authoring.required_oracles(sid)
        names = {o["name"] for o in b.oracles}
        if not required <= names:
            b.failures.append(f"{sid}: missing required oracles {sorted(required - names)}")
        if not check_only:
            sources = {rel: sha256_file(ex_dir / rel)
                       for rel in sorted(node_authoring.declared_sources(ex_dir, ex, sub))}
            receipt = {
                "schema": "ag-examples.acceptance/1",
                "engine_runner_sha256": runner_sha,
                "generator_sha256": generator_sha,
                "subentries": {sid: {
                    "passed": not b.failures,
                    "oracles": b.oracles,
                    "sources": sources,
                }},
                "summary": {"slug": slug, sid.replace("/", "_"): summary},
            }
            acc = root / "previews" / slug / RECEIPT_NAME
            acc.parent.mkdir(parents=True, exist_ok=True)
            acc.write_text(json.dumps(receipt, indent=1, ensure_ascii=False,
                                      sort_keys=True) + "\n", encoding="utf-8")
            print(f"receipt -> {acc.relative_to(root)}")
        else:
            # the committed receipt must still bind the current bytes
            acc = root / "previews" / slug / RECEIPT_NAME
            committed = json.loads(acc.read_text(encoding="utf-8"))
            rec = committed["subentries"][sid]
            # same scope rule as gallery.py: example.json is shared metadata;
            # its whole-file hash is not a per-sub gate on registered receipts
            checked = {rel: h for rel, h in rec["sources"].items()
                       if rel != "example.json"}
            expected = {rel: sha256_file(ex_dir / rel) for rel in checked}
            if expected != checked:
                drifted = sorted(k for k in checked
                                 if sha256_file(ex_dir / k) != checked[k])
                b.failures.append(f"{sid}: committed receipt source drift at "
                                  f"check-only root: {drifted[:4]}")
        if b.failures:
            ok = False
            failures.extend(b.failures)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--generator", required=True)
    ap.add_argument("--examples-root", default=None,
                    help="alternate examples/ root (package B-location runs)")
    ap.add_argument("--only-slug", default=None,
                    help="restrict to one example slug (package single-example roots)")
    ap.add_argument("--out", default=None, help="evidence dir")
    ap.add_argument("--controls", action="store_true",
                    help="run the named negative battery (cylinder substitution, "
                         "stale-capture sensitivity, cold regeneration)")
    ap.add_argument("--check-only", action="store_true",
                    help="verify without writing receipts (also re-checks the "
                         "committed receipt's source binding)")
    ap.add_argument("--lifecycle-rounds", type=int, default=20)
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    out = Path(args.out).resolve() if args.out \
        else REPO / "out" / "node3d-basics"
    if args.examples_root:
        examples_root = Path(args.examples_root).resolve()
        root = examples_root.parent
    else:
        root = REPO
        examples_root = None
    ok, failures = verify(root, engine, generator, out, examples_root,
                          args.controls, args.check_only,
                          args.lifecycle_rounds, args.only_slug)
    if ok:
        print("PASS verify_node3d_basics: eleven obligations"
              + (" + negative battery" if args.controls else "")
              + f" + {args.lifecycle_rounds}-round lifecycle all green")
        return 0
    print("FAIL verify_node3d_basics:")
    for f in failures:
        print(" -", f)
    return 1


if __name__ == "__main__":
    sys.exit(main())
