#!/usr/bin/env python3
"""PLAN-012 G07/G08 single-package A→B validation: each migrated motion item
ships its own complete offline package; from the extracted package alone the
declared variants run their frozen oracle acceptance (the 24 original
PLAN-880 names verbatim + named negative battery) through the public runner
CLI and the materialized checks/node3d_motion adapter at two different
locations, the package survives relocation, bad parts (source/scene/world/
closure/receipt/lock) are refused and exactly repaired, wrong engines and
undeclared variants are refused, the historical root-lock content is
fingerprint-checked byte-for-byte WITHOUT being relaunched (the exact 861/
plan875 runners are not rebuilt here; the gap is named, nothing deleted, no
lock rewritten).

The G08 package carries BOTH chains per its per-subentry locks: g08/3d on
the 027-r2 rebuild and g08/2d byte-frozen on the fixed 019 chain. With
--engine-019 (a 019-chain runner built from the pinned auto-ui/PLAN-019
delivery c93adb77...) and --engine-root-019 (that pinned checkout), the
eight original B08 obligations are re-run as a directed compatibility
battery on a throwaway copy (new evidence, the frozen 019 receipt is never
re-bound). Without them the 2d chain stays fingerprint-only and the run
records the named gap (never a silent skip).

Usage:
  python tools/verify_node3d_motion_packages.py --engine <027-r2 runner>
      --generator <fixed node2d-lower> --engine-root <pinned auto-ui experimental>
      [--engine-019 <019-chain runner> --engine-root-019 <pinned 019 checkout>]
      [--out DIR] [--repo DIR]

Exit 0 iff every check passed (2d gap allowed only when --engine-019 is
absent, and it is then recorded in the receipt as excluded-with-reason).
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

ITEMS = (
    ("g07", "g07-character3d",
     (("g07/layout-a", "main"), ("g07/layout-a", "main-fast"),
      ("g07/layout-b", "main"), ("g07/layout-b", "main-fast")),
     ("examples/g07-character3d/layout-a/scene.agscene",
      "examples/g07-character3d/layout-a/main.at",
      "examples/g07-character3d/layout-a/main-fast.at",
      "examples/g07-character3d/layout-b/scene.agscene",
      "examples/g07-character3d/layout-b/main.at",
      "examples/g07-character3d/layout-b/main-fast.at"),
     ("previews/g07-character3d/acceptance-node3d.json",
      "previews/g07-character3d/acceptance-node3d-b.json",
      "previews/g07-character3d/acceptance.json"),
     "g07/layout-a"),
    ("g08", "g08-runtime-cameras",
     (("g08/3d", "main"), ("g08/3d", "main-alt")),
     ("examples/g08-runtime-cameras/2d/scene.agscene",
      "examples/g08-runtime-cameras/2d/main.at",
      "examples/g08-runtime-cameras/2d/main-alt.at",
      "examples/g08-runtime-cameras/3d/scene.agscene",
      "examples/g08-runtime-cameras/3d/main.at",
      "examples/g08-runtime-cameras/3d/main-alt.at"),
     ("previews/g08-runtime-cameras/acceptance-node3d.json",
      "previews/g08-runtime-cameras/acceptance-node2d.json",
      "previews/g08-runtime-cameras/acceptance.json"),
     "g08/3d"),
)

G08_2D_MUST = (
    "engine-locks/auto-ui-019.json",
    "examples/g08-runtime-cameras/2d/src/main.at",
    "examples/g08-runtime-cameras/2d/src/main-alt.at",
    "examples/g08-runtime-cameras/2d/src/walkjump.at",
    "examples/g08-runtime-cameras/2d/src/resources.at",
    "examples/g08-runtime-cameras/2d/generated/main/scene.agscene",
    "examples/g08-runtime-cameras/2d/generated/main/world.at",
    "examples/g08-runtime-cameras/2d/generated/main-alt/scene.agscene",
    "examples/g08-runtime-cameras/2d/generated/main-alt/world.at",
)


def run(cmd: list, timeout: int = 900) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True, timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(repo: Path, engine: Path, generator: Path, engine_root: Path, out: Path,
           engine_019: Path | None = None, engine_root_019: Path | None = None
           ) -> tuple[bool, list[str]]:
    ok = True
    failures: list[str] = []
    gaps: list[str] = []
    runner_sha = sha256_file(engine)

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    def motion_check(root: Path, label: str, slug: str, controls: bool) -> None:
        cmd = [sys.executable, root / "tools" / "verify_node3d_motion.py",
               "--engine", str(engine),
               "--generator", str(generator),
               "--engine-root", str(engine_root),
               "--examples-root", str(root / "examples"),
               "--only-slug", slug,
               "--out", str(out / f"verify-{label}")]
        if controls:
            cmd.append("--controls")
        cmd.append("--check-only")
        r = run(cmd, timeout=3600)
        if r.returncode != 0:
            fail(f"{label}: motion acceptance failed: "
                 f"{r.stdout.decode()[-400:]}{r.stderr.decode()[-400:]}")
        else:
            note(f"{label}: 24-oracle motion acceptance green from the package alone"
                 + (" (with negative battery: cold regeneration, source "
                    "mutations, budget fault, stale-capture)" if controls else ""))

    def variant_launch(root: Path, label: str, sid: str, variant: str) -> None:
        cmd = [sys.executable, root / "tools" / "gallery.py", "launch", sid,
               "--engine", engine, "--variant", variant, "--frames", "30",
               "--timeout", "180",
               "--report", str(out / f"{label}-{sid.replace('/', '-')}-{variant}-report.json")]
        r = run(cmd, timeout=600)
        if r.returncode != 0:
            fail(f"{label}: launch {sid}/{variant} failed: {r.stderr.decode()[-300:]}")
            return
        report = json.loads((out / f"{label}-{sid.replace('/', '-')}-{variant}-report.json")
                            .read_text(encoding="utf-8"))
        if report.get("error") is not None or report.get("frames") != 30:
            fail(f"{label}: {sid}/{variant} report not clean: {report.get('error')}")
            return
        if report.get("runner_sha256") != runner_sha:
            fail(f"{label}: {sid}/{variant} report runner identity mismatch")
            return
        note(f"{label}: {sid}/{variant} real Auto/GPU 30 frames, report bound")

    out.mkdir(parents=True, exist_ok=True)
    base = out / "ab"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)
    for gid, *_ in ITEMS:
        (out / f"{gid}.zip").unlink(missing_ok=True)

    for gid, slug, variants, history_rels, receipts, first_sid in ITEMS:
        # 1) package from the source tree (cmd_package refuses to overwrite).
        zip_path = out / f"{gid}.zip"
        rc = gallery.cmd_package(repo, gallery.SimpleNamespace(gid=gid, output=str(zip_path)))
        if rc != 0:
            fail(f"package {gid} failed rc={rc}")
            continue
        note(f"{gid}: packaged -> {zip_path}")

        # 2) manifest integrity + must-carry files.
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["schema"] == "ag-examples.package-manifest/1"
            names = set(zf.namelist())
            listed = set(manifest["files"])
            escape = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
            if escape:
                fail(f"{gid}: manifest escape arcnames: {escape[:4]}")
            if listed != names - {"manifest.json"}:
                fail(f"{gid}: manifest file set drift: "
                     f"missing={sorted(names - listed - {'manifest.json'})[:4]} "
                     f"extra={sorted(listed - names)[:4]}")
            bad_hash = [n for n in sorted(listed & names)
                        if hashlib.sha256(zf.read(n)).hexdigest() != manifest["files"][n]]
            if bad_hash:
                fail(f"{gid}: manifest hash drift: {bad_hash[:4]}")
            must = ["engine-locks/auto-ui-027-r2.json",
                    "tools/verify_node3d_motion.py",
                    "checks/node3d_motion/gallery_runtime.rs",
                    "tests/test_node3d_motion.py",
                    "catalog/index.json",
                    *receipts]
            for rel in history_rels:
                must.append(rel)
            base_ex = f"examples/{slug}"
            if gid == "g07":
                projects = (("layout-a", ("main", "main-fast")),
                            ("layout-b", ("main", "main-fast")))
            else:
                projects = (("3d", ("main", "main-alt")),)
            for proj, stems in projects:
                for stem in stems:
                    if gid == "g07":
                        char_mod = "characterfast" if stem == "main-fast" else "character"
                    else:
                        char_mod = "characteralt" if stem == "main-alt" else "character"
                    must += [f"{base_ex}/{proj}/src/{stem}.at",
                             f"{base_ex}/{proj}/src/{char_mod}.at",
                             f"{base_ex}/{proj}/generated/{stem}/scene.agscene",
                             f"{base_ex}/{proj}/generated/{stem}/world.at",
                             f"{base_ex}/{proj}/generated/{stem}/identity.json",
                             f"{base_ex}/{proj}/README-node3d.md"]
            if gid == "g08":
                must += list(G08_2D_MUST)
            missing = [m for m in must if m not in listed]
            if missing:
                fail(f"{gid}: package missing motion-chain files: {missing}")
        if ok:
            note(f"{gid}: manifest file set + hashes match, motion chain present")

        # 3) extract to A and validate standalone.
        a = base / f"location-a/{gid}"
        a.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(a)
        v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"{gid}: A validate failed: {v.stderr.decode()[:300]}")
        else:
            note(f"{gid}: A validate --all PASS (027-r2 subentry locks, declared variants)")

        # 4) historical content fingerprint (no legacy run: named gap).
        def fingerprints(root: Path) -> dict[str, str]:
            return {rel: sha256_file(root / rel) for rel in history_rels}

        marks_a = fingerprints(a)
        repo_marks = fingerprints(repo)
        drift = {k: (v, repo_marks.get(k)) for k, v in marks_a.items()
                 if repo_marks.get(k) != v}
        if drift:
            fail(f"{gid}: historical content drift in package: {sorted(drift)[:3]}")
        else:
            note(f"{gid}: historical scenes/sources + legacy receipts byte-identical "
                 f"to the repo (fingerprints only - exact legacy runners not rebuilt "
                 f"here, no legacy Run claimed)")

        # 5) real acceptance + variant launches from A.
        motion_check(a, f"{gid}-A", slug, controls=False)
        for sid, variant in variants:
            variant_launch(a, f"{gid}-A", sid, variant)

        # 6) relocate to a different path; everything must hold from B.
        b_parent = base / "deeper" / "location-b"
        b_parent.mkdir(parents=True, exist_ok=True)
        b = b_parent / f"{gid}-moved"
        shutil.move(str(a), str(b))
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"{gid}: B validate failed: {v.stderr.decode()[:300]}")
        else:
            note(f"{gid}: B validate --all PASS after relocation")
        if fingerprints(b) != marks_a:
            fail(f"{gid}: relocation drifted historical fingerprints")
        motion_check(b, f"{gid}-B", slug, controls=True)
        for sid, variant in variants:
            variant_launch(b, f"{gid}-B", sid, variant)

        # 6b) G08: the byte-frozen 019 2d chain - directed re-verification
        # when the pinned 019 tools are supplied, else the named gap.
        if gid == "g08":
            if engine_019 is not None and engine_root_019 is not None:
                throw = out / "g08-2d-throwaway"
                shutil.rmtree(throw, ignore_errors=True)
                shutil.copytree(b, throw)
                # The frozen 2d adapter's receipt bookkeeping (bound_sources)
                # unconditionally hashes the four 019-chain projects; the g08
                # package carries only its own. Stage the sibling binding
                # files from the same repo checkout - hash bookkeeping only,
                # the g08/2d oracle INPUTS all come from the package itself.
                for slug2, proj2 in (("g01-shapes", "g01-main"),
                                     ("g03-hierarchy", "g03-2d"),
                                     ("g06-character2d", "2d")):
                    src_base = repo / "examples" / slug2 / proj2
                    dst_base = throw / "examples" / slug2 / proj2
                    for name in ("README-node2d.md",):
                        if (src_base / name).is_file():
                            dst_base.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(src_base / name, dst_base / name)
                    for sub2 in ("src", "generated"):
                        sdir = src_base / sub2
                        if not sdir.is_dir():
                            continue
                        for f in sdir.rglob("*"):
                            if not f.is_file() or "scripts" in f.parts                                     or "__pycache__" in f.parts:
                                continue
                            rel = f.relative_to(sdir)
                            dst = dst_base / sub2 / rel
                            dst.parent.mkdir(parents=True, exist_ok=True)
                            shutil.copyfile(f, dst)
                cmd = [sys.executable, throw / "tools" / "verify_node2d_basics.py",
                       "--engine-root", str(engine_root_019),
                       "--generator", str(generator),
                       "--runner", str(engine_019),
                       "--runner-sha", sha256_file(engine_019),
                       "--only", "g08-2d",
                       "--examples-root", str(throw),
                       "--out", str(out / "g08-2d-directed")]
                r = run(cmd, timeout=3600)
                if r.returncode != 0:
                    fail("g08: directed 019 2d battery failed: "
                         f"{r.stdout.decode()[-400:]}{r.stderr.decode()[-400:]}")
                else:
                    note("g08: eight original B08 obligations re-run green on the "
                         "pinned 019 chain (directed battery, throwaway copy; the "
                         "frozen 019 receipt is never re-bound)")
            else:
                gaps.append("g08/2d directed 019 oracle battery: pinned 019-chain "
                            "runner not supplied (--engine-019/--engine-root-019); "
                            "the 019 chain is fingerprint-checked byte-identical, "
                            "no 2d Run claimed, no receipt re-bound")

        # 7) bad-part negatives (refuse -> exact repair -> accept again).
        def tamper_and_validate(rel: Path, mutate) -> None:
            original = rel.read_bytes()
            mutated = mutate(original)
            if mutated == original:
                fail(f"{gid}: tamper control no-op: {rel.name}")
                return
            rel.write_bytes(mutated)
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode == 0:
                fail(f"{gid}: tampered {rel.name} NOT refused")
            rel.write_bytes(original)
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                fail(f"{gid}: repaired {rel.name} still refused: {v.stderr.decode()[:160]}")
            else:
                note(f"{gid}: bad part refused + repaired: {rel.name}")

        flip = lambda data: bytes([data[0] ^ 0x01]) + data[1:]  # noqa: E731
        proj = "layout-a" if gid == "g07" else "3d"
        tamper_and_validate(b / "examples" / slug / proj / "src" / "main.at", flip)
        tamper_and_validate(b / "examples" / slug / proj / "generated" / "main"
                            / "scene.agscene", flip)
        tamper_and_validate(b / "examples" / slug / proj / "generated" / "main"
                            / "world.at", flip)
        tamper_and_validate(b / "examples" / slug / proj / "generated" / "main"
                            / "closure" / "main.at", flip)
        tamper_and_validate(b / receipts[0], flip)

        def tamper_lock_runner(data: bytes) -> bytes:
            marker = b'"sha256": "84f141a3'
            i = data.find(marker)
            if i < 0:
                return flip(data)
            j = i + len(marker)
            return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

        tamper_and_validate(b / "engine-locks" / "auto-ui-027-r2.json",
                            tamper_lock_runner)

        # 8) wrong-engine + undeclared-variant refusals.
        r = run([sys.executable, b / "tools" / "gallery.py", "launch", first_sid,
                 "--engine", str(generator), "--timeout", "5"])
        if r.returncode == 0:
            fail(f"{gid}: generator binary accepted as a runner")
        else:
            note(f"{gid}: refused: engine identity mismatch (generator binary as runner)")
        r = run([sys.executable, b / "tools" / "gallery.py", "launch", first_sid,
                 "--engine", engine, "--variant", "not-declared", "--timeout", "5"])
        if r.returncode == 0:
            fail(f"{gid}: undeclared variant accepted")
        else:
            note(f"{gid}: refused: undeclared variant")

    receipt = {
        "schema": "ag-examples.plan012.package-receipt/1",
        "runner_sha256": runner_sha,
        "generator_sha256": sha256_file(generator),
        "zips": {gid: sha256_file(out / f"{gid}.zip") for gid, *_ in ITEMS
                 if (out / f"{gid}.zip").is_file()},
        "gaps": gaps,
        "ok": ok,
        "failures": failures,
    }
    (out / "package-node3d-motion.json").write_text(json.dumps(receipt, indent=1) + "\n",
                                                    encoding="utf-8")
    if ok:
        print("PASS verify_node3d_motion_packages: G07+G08 A→B packages, "
              "24-oracle acceptance x2, variants, cold regen, refusals "
              "and repairs all green"
              + (f" [{len(gaps)} named gap(s)]" if gaps else ""))
    else:
        print("FAIL verify_node3d_motion_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-027-r2 runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--engine-root", required=True,
                    help="pinned auto-ui checkout containing experimental/"
                         "autographics-auto-driver and autographics-prototype")
    ap.add_argument("--engine-019", default=None,
                    help="019-chain runner (built from the pinned auto-ui/PLAN-019 "
                         "delivery) for the directed g08/2d battery")
    ap.add_argument("--engine-root-019", default=None,
                    help="pinned auto-ui/PLAN-019 checkout for the directed "
                         "g08/2d adapter materialization")
    ap.add_argument("--out", default=None,
                    help="evidence dir (default out/node3d-motion-packages)")
    ap.add_argument("--repo", default=str(REPO),
                    help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    engine_root = Path(args.engine_root).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    if not engine_root.is_dir():
        print(f"--engine-root missing: {engine_root}", file=sys.stderr)
        return 2
    engine_019 = Path(args.engine_019).resolve() if args.engine_019 else None
    engine_root_019 = Path(args.engine_root_019).resolve() if args.engine_root_019 else None
    if (engine_019 is None) != (engine_root_019 is None):
        print("--engine-019 and --engine-root-019 must be supplied together",
              file=sys.stderr)
        return 2
    if engine_019 is not None and not engine_019.is_file():
        print(f"--engine-019 missing: {engine_019}", file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "node3d-motion-packages"
    ok, failures = verify(repo, engine, generator, engine_root, out,
                          engine_019, engine_root_019)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
