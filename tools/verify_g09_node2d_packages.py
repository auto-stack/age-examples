#!/usr/bin/env python3
"""PLAN-010 G09 single-package A→B validation: both migrated sprites-2d
entries run their full 22-oracle acceptance (18 historical names verbatim +
named controls) from an extracted package at two different locations, the
package survives relocation, the four declared variants launch through the
public CLI, cold regeneration from the shipped closure/+assets alone is
byte-identical, bad parts (source/world/closure/PNG/license/lock) are refused
and exactly repaired, wrong engines and undeclared variants are refused, and
the historical 002-era content is fingerprint-checked byte-for-byte WITHOUT
being relaunched (the exact 004-era runner is not rebuilt here; the gap is
named, nothing deleted, no lock rewritten).

Usage:
  python tools/verify_g09_node2d_packages.py --engine <022-runner>
      --generator <fixed node2d-lower> --engine-root <auto-ui root>
      [--out DIR] [--repo DIR]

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

SLUG = "g09-sprites-and-frames"
VARIANTS = (("g09/atlas", "main"), ("g09/atlas", "alt"),
            ("g09/character", "main"), ("g09/character", "alt"))
PROJECTS = ("atlas", "character")


def run(cmd: list, timeout: int = 900) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="33554432")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True, timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(repo: Path, engine: Path, generator: Path, engine_root: Path,
           out: Path) -> tuple[bool, list[str]]:
    ok = True
    failures: list[str] = []
    runner_sha = sha256_file(engine)

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    def node2d_check(root: Path, label: str, controls: bool) -> None:
        cmd = [sys.executable, root / "tools" / "verify_node2d_sprites.py",
               "--engine-root", str(engine_root),
               "--generator", str(generator),
               "--runner", str(engine),
               "--runner-sha", runner_sha,
               "--examples-root", str(root),
               "--out", str(out / f"verify-{label}")]
        if controls:
            cmd.append("--controls")
        cmd.append("--check-only")
        r = run(cmd, timeout=3600)
        if r.returncode != 0:
            fail(f"{label}: node2d acceptance failed: "
                 f"{r.stdout.decode()[-400:]}{r.stderr.decode()[-400:]}")
        else:
            note(f"{label}: full 22-oracle sprites acceptance green from the package alone"
                 + (" (with regeneration/closure/runner controls)" if controls else ""))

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

    # 1) package from the source tree.
    zip_path = out / "g09.zip"
    rc = gallery.cmd_package(repo, gallery.SimpleNamespace(gid="g09", output=str(zip_path)))
    if rc != 0:
        fail(f"package g09 failed rc={rc}")
        return ok, failures
    note(f"packaged -> {zip_path}")

    # 2) manifest integrity before extraction + must-carry files.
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
        must = ["engine-locks/auto-ui-022.json",
                "previews/g09-sprites-and-frames/acceptance-node2d-sprites.json",
                "previews/g09-sprites-and-frames/acceptance-node2d-sprites-b.json",
                "previews/g09-sprites-and-frames/acceptance.json",
                "tools/verify_node2d_sprites.py",
                "tests/test_node_sprites.py",
                "checks/node2d_sprites/gallery_runtime.rs",
                "checks/node2d_sprites/fixtures/atlas-slot/src/slot_driver.at",
                "checks/node2d_sprites/fixtures/pair-isolated/src/animated_sprite.at",
                "examples/g09-sprites-and-frames/atlas/src/main.at",
                "examples/g09-sprites-and-frames/atlas/src/main-alt.at",
                "examples/g09-sprites-and-frames/atlas/generated/main/world.at",
                "examples/g09-sprites-and-frames/atlas/generated/main-alt/world.at",
                "examples/g09-sprites-and-frames/character/src/player.at",
                "examples/g09-sprites-and-frames/character/generated/main/world.at",
                "examples/g09-sprites-and-frames/character/generated/main-alt/world.at",
                "examples/g09-sprites-and-frames/atlas/scene.agscene",
                "examples/g09-sprites-and-frames/character/main-alt.at",
                "examples/g09-sprites-and-frames/atlas/asset-manifest.json",
                "licenses/95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.LICENSE",
                "licenses/8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df.LICENSE",
                ]
        missing = [m for m in must if m not in listed]
        if missing:
            fail(f"package missing sprites-chain files: {missing}")
    if ok:
        note(f"manifest: {len(listed)} files, hashes match, no escapes, sprites chain present")

    # 3) extract to A and validate standalone.
    a = base / "location-a" / "g09"
    a.parent.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a)
    v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"A validate failed: {v.stderr.decode()[:300]}")
    else:
        note("A: validate --all PASS (022 subentry locks, four sprite variants, split receipts)")

    # 4) historical content fingerprint (no legacy run: named gap, like g05 D-03).
    def fingerprints(root: Path) -> dict[str, str]:
        marks = {}
        ex = root / "examples" / SLUG
        for project in PROJECTS:
            for rel in ("scene.agscene", "main.at", "main-alt.at"):
                marks[f"{project}/{rel}"] = sha256_file(ex / project / rel)
        marks["previews/acceptance.json"] = sha256_file(
            root / "previews" / SLUG / "acceptance.json")
        return marks

    marks_a = fingerprints(a)
    repo_marks = fingerprints(repo)
    drift = {k: (v, repo_marks[k]) for k, v in marks_a.items() if repo_marks.get(k) != v}
    if drift:
        fail(f"historical content drift in package: {sorted(drift)[:3]}")
    else:
        note("historical: root scenes/scripts + 002-era receipt byte-identical to the repo "
             "(fingerprints only — exact 004-era runner not rebuilt here, no legacy Run claimed)")

    # 5) real acceptance + four variant launches from A.
    node2d_check(a, "A", controls=False)
    for sid, variant in VARIANTS:
        variant_launch(a, "A", sid, variant)

    # 6) relocate to a different path; everything must hold from B.
    b_parent = base / "deeper" / "location-b"
    b_parent.mkdir(parents=True)
    b = b_parent / "g09-moved"
    shutil.move(str(a), str(b))
    v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"B validate failed: {v.stderr.decode()[:300]}")
    else:
        note("B: validate --all PASS after relocation")
    if fingerprints(b) != marks_a:
        fail("relocation drifted historical fingerprints")
    node2d_check(b, "B", controls=True)
    for sid, variant in VARIANTS:
        variant_launch(b, "B", sid, variant)

    # 7) cold regeneration from the shipped closure/+assets alone (fixed
    # generator): B holds only the closure copy + asset bytes (the declared
    # path restored via identity) — no producer tree.
    for project in PROJECTS:
        for variant in ("main", "main-alt"):
            gen = b / "examples" / SLUG / project / "generated" / variant
            cold = out / "cold-b" / f"{project}-{variant}"
            shutil.rmtree(cold, ignore_errors=True)
            (cold / "assets").mkdir(parents=True)
            for cf in (gen / "closure").iterdir():
                shutil.copyfile(cf, cold / cf.name)
            identity = json.loads((gen / "identity.json").read_text(encoding="utf-8"))
            declared = {a["sha256"]: a.get("declared", a["sha256"] + ".png")
                        for a in identity.get("assets", [])}
            for af in (gen / "assets").iterdir():
                stem = af.name[:-4] if af.name.endswith(".png") else af.name
                (cold / "assets" / Path(declared.get(stem, af.name)).name).write_bytes(
                    af.read_bytes())
            regen = out / "regen-closure-only" / f"{project}-{variant}"
            r = run([generator, "--profile", "sprites-2d", "--entry",
                     str(cold / f"{variant}.at"),
                     "--out", str(regen)], timeout=1800)
            if r.returncode != 0:
                fail(f"cold regen {project}/{variant} failed: {r.stderr.decode()[-300:]}")
                continue
            drift = []
            for name in ("world.at", "scene.agscene"):
                if (regen / name).read_bytes() != (gen / name).read_bytes():
                    drift.append(name)
            if drift:
                fail(f"cold regen {project}/{variant} drift: {drift}")
            else:
                note(f"cold regen: closure/+assets alone regenerate {project}/{variant} byte-identically")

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
    tamper_and_repair(b / "examples" / SLUG / "atlas" / "src" / "atlas_sprite.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "atlas" / "generated" / "main" / "world.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "atlas" / "generated" / "main" / "closure"
                      / "atlas_sprite.at", flip)
    atlas_png = b / "examples" / SLUG / "atlas" / "generated" / "main" / "assets" / (
        "95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.png")
    tamper_and_repair(atlas_png, flip)
    tamper_and_repair(b / "licenses"
                      / "95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.LICENSE",
                      flip)

    def tamper_lock_runner(data: bytes) -> bytes:
        marker = b'"sha256": "4d41e176'
        i = data.find(marker)
        if i < 0:
            return flip(data)
        j = i + len(marker)
        return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

    tamper_and_repair(b / "engine-locks" / "auto-ui-022.json", tamper_lock_runner)

    # 9) wrong-engine + undeclared-variant refusals.
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g09/atlas",
             "--engine", str(generator), "--timeout", "5"])
    if r.returncode == 0:
        fail("generator binary accepted as a runner")
    else:
        note("refused: engine identity mismatch (generator binary as runner)")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g09/atlas",
             "--engine", str(engine), "--variant", "not-declared", "--timeout", "5"])
    if r.returncode == 0:
        fail("undeclared variant accepted")
    else:
        note("refused: undeclared variant")

    receipt = {
        "schema": "ag-examples.plan010.package-receipt/1",
        "runner_sha256": runner_sha,
        "generator_sha256": sha256_file(generator),
        "zip_sha256": sha256_file(zip_path),
        "ok": ok,
        "failures": failures,
    }
    (out / "package-g09-node2d.json").write_text(json.dumps(receipt, indent=1) + "\n",
                                                 encoding="utf-8")
    if ok:
        print("PASS verify_g09_node2d_packages: A→B package, 22-oracle acceptance x2, "
              "four variants, cold regen, refusals and repairs all green")
    else:
        print("FAIL verify_g09_node2d_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-022 runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--engine-root", required=True,
                    help="auto-ui root containing experimental/autographics-auto-driver "
                         "and experimental/autographics-prototype")
    ap.add_argument("--out", default=None, help="evidence dir (default out/g09-node2d-packages)")
    ap.add_argument("--repo", default=str(REPO), help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    engine_root = Path(args.engine_root).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    if not (engine_root / "experimental" / "autographics-auto-driver").is_dir():
        print(f"--engine-root must contain experimental/autographics-auto-driver: {engine_root}",
              file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "g09-node2d-packages"
    ok, failures = verify(repo, engine, generator, engine_root, out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
