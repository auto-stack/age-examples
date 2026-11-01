#!/usr/bin/env python3
"""PLAN-011 G02/G03 single-package A→B validation: each migrated 3D entry
ships its own complete offline package; from the extracted package alone the
declared variants run their eleven-oracle acceptance (O01..O11 verbatim +
named negative battery) through the public runner CLI at two different
locations, the package survives relocation, cold regeneration from the
shipped closure/+assets alone is byte-identical (inside the --controls
battery), bad parts (source/scene/closure/GLB/license/lock) are refused and
exactly repaired, wrong engines and undeclared variants are refused, and the
historical root-lock content (g02 scene/4, g03-3d scene/4 + variants, the
fixed-019 g03/2d chain) is fingerprint-checked byte-for-byte WITHOUT being
relaunched (the exact 861/019 runners are not rebuilt here; the gap is
named, nothing deleted, no lock rewritten).

Usage:
  python tools/verify_node3d_basics_packages.py --engine <027-runner>
      --generator <fixed node2d-lower> [--out DIR] [--repo DIR]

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

ITEMS = (
    ("g02", "g02-glb", (("g02/main", "main"),),
     ("examples/g02-glb/g02-main/scene.agscene",)),
    ("g03", "g03-hierarchy",
     (("g03/3d", "main"), ("g03/3d", "v-parent"), ("g03/3d", "v-hidden")),
     ("examples/g03-hierarchy/g03-3d/scene.agscene",
      "examples/g03-hierarchy/g03-3d/variants/v-parent.agscene",
      "examples/g03-hierarchy/g03-3d/variants/v-hidden.agscene",
      "examples/g03-hierarchy/g03-2d/scene.agscene",
      "examples/g03-hierarchy/g03-2d/src/main.at",
      "examples/g03-hierarchy/g03-2d/generated/main/scene.agscene")),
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


def verify(repo: Path, engine: Path, generator: Path, out: Path) -> tuple[bool, list[str]]:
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

    def node3d_check(root: Path, label: str, slug: str, controls: bool) -> None:
        cmd = [sys.executable, root / "tools" / "verify_node3d_basics.py",
               "--engine", str(engine),
               "--generator", str(generator),
               "--examples-root", str(root / "examples"),
               "--only-slug", slug,
               "--out", str(out / f"verify-{label}")]
        if controls:
            cmd.append("--controls")
        cmd.append("--check-only")
        r = run(cmd, timeout=3600)
        if r.returncode != 0:
            fail(f"{label}: node3d acceptance failed: "
                 f"{r.stdout.decode()[-400:]}{r.stderr.decode()[-400:]}")
        else:
            note(f"{label}: eleven-oracle 3D acceptance green from the package alone"
                 + (" (with negative battery: cylinder substitution, stale-capture "
                    "sensitivity, cold regeneration)" if controls else ""))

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
        # cmd_package refuses to overwrite; every battery run is fresh.
        (out / f"{gid}.zip").unlink(missing_ok=True)

    for gid, slug, variants, history_rels in ITEMS:
        # 1) package from the source tree.
        zip_path = out / f"{gid}.zip"
        rc = gallery.cmd_package(repo, gallery.SimpleNamespace(gid=gid, output=str(zip_path)))
        if rc != 0:
            fail(f"package {gid} failed rc={rc}")
            continue
        note(f"{gid}: packaged -> {zip_path}")

        # 2) manifest integrity before extraction + must-carry files.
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
            must = ["engine-locks/auto-ui-027.json",
                    f"previews/{slug}/acceptance-node3d.json",
                    f"previews/{slug}/acceptance.json",
                    "tools/verify_node3d_basics.py",
                    "tests/test_node3d_basics.py",
                    "catalog/index.json"]
            if gid == "g02":
                must += ["examples/g02-glb/g02-main/src/main.at",
                         "examples/g02-glb/g02-main/src/resources.at",
                         "examples/g02-glb/g02-main/generated/main/scene.agscene",
                         "examples/g02-glb/g02-main/generated/main/identity.json",
                         "examples/g02-glb/g02-main/generated/main/closure/main.at",
                         "examples/g02-glb/g02-main/generated/main/closure/resources.at",
                         "examples/g02-glb/g02-main/generated/main/assets/"
                         "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.glb",
                         "licenses/42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.LICENSE"]
            else:
                must += ["examples/g03-hierarchy/g03-3d/src/main.at",
                         "examples/g03-hierarchy/g03-3d/src/v-parent.at",
                         "examples/g03-hierarchy/g03-3d/src/v-hidden.at",
                         "examples/g03-hierarchy/g03-3d/generated/main/scene.agscene",
                         "examples/g03-hierarchy/g03-3d/generated/v-parent/scene.agscene",
                         "examples/g03-hierarchy/g03-3d/generated/v-hidden/scene.agscene"]
            missing = [m for m in must if m not in listed]
            if missing:
                fail(f"{gid}: package missing node3d-chain files: {missing}")
        if ok:
            note(f"{gid}: manifest file set + hashes match, node3d chain present")

        # 3) extract to A and validate standalone.
        a = base / f"location-a/{gid}"
        a.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(a)
        v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"{gid}: A validate failed: {v.stderr.decode()[:300]}")
        else:
            note(f"{gid}: A validate --all PASS (027 subentry lock, declared variants)")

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
            note(f"{gid}: historical scenes/sources + legacy receipt byte-identical "
                 f"to the repo (fingerprints only - exact legacy runners not rebuilt "
                 f"here, no legacy Run claimed)")

        # 5) real acceptance + variant launches from A.
        node3d_check(a, f"{gid}-A", slug, controls=False)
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
        node3d_check(b, f"{gid}-B", slug, controls=True)
        for sid, variant in variants:
            variant_launch(b, f"{gid}-B", sid, variant)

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
        src_module = ("g02-main/src/main.at" if gid == "g02"
                      else "g03-3d/src/main.at")
        tamper_and_validate(b / "examples" / slug / src_module, flip)
        scene_rel = ("g02-main/generated/main/scene.agscene" if gid == "g02"
                     else "g03-3d/generated/main/scene.agscene")
        tamper_and_validate(b / "examples" / slug / scene_rel, flip)
        closure_rel = ("g02-main/generated/main/closure/main.at" if gid == "g02"
                       else "g03-3d/generated/main/closure/main.at")
        tamper_and_validate(b / "examples" / slug / closure_rel, flip)
        if gid == "g02":
            tamper_and_validate(b / "examples" / slug
                                / "g02-main/generated/main/assets"
                                / "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.glb",
                                flip)
            tamper_and_validate(b / "licenses"
                                / "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671.LICENSE",
                                flip)
        receipt_rel = f"previews/{slug}/acceptance-node3d.json"
        tamper_and_validate(b / receipt_rel, flip)

        def tamper_lock_runner(data: bytes) -> bytes:
            marker = b'"sha256": "3e57049f'
            i = data.find(marker)
            if i < 0:
                return flip(data)
            j = i + len(marker)
            return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

        tamper_and_validate(b / "engine-locks" / "auto-ui-027.json", tamper_lock_runner)

        # 8) wrong-engine + undeclared-variant refusals.
        r = run([sys.executable, b / "tools" / "gallery.py", "launch", variants[0][0],
                 "--engine", str(generator), "--timeout", "5"])
        if r.returncode == 0:
            fail(f"{gid}: generator binary accepted as a runner")
        else:
            note(f"{gid}: refused: engine identity mismatch (generator binary as runner)")
        r = run([sys.executable, b / "tools" / "gallery.py", "launch", variants[0][0],
                 "--engine", engine, "--variant", "not-declared", "--timeout", "5"])
        if r.returncode == 0:
            fail(f"{gid}: undeclared variant accepted")
        else:
            note(f"{gid}: refused: undeclared variant")

    receipt = {
        "schema": "ag-examples.plan011.package-receipt/1",
        "runner_sha256": runner_sha,
        "generator_sha256": sha256_file(generator),
        "zips": {gid: sha256_file(out / f"{gid}.zip") for gid, *_ in ITEMS
                 if (out / f"{gid}.zip").is_file()},
        "ok": ok,
        "failures": failures,
    }
    (out / "package-node3d.json").write_text(json.dumps(receipt, indent=1) + "\n",
                                             encoding="utf-8")
    if ok:
        print("PASS verify_node3d_basics_packages: G02+G03 A→B packages, "
              "eleven-oracle acceptance x2, variants, cold regen, refusals "
              "and repairs all green")
    else:
        print("FAIL verify_node3d_basics_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-027 runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/node3d-packages)")
    ap.add_argument("--repo", default=str(REPO), help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "node3d-packages"
    ok, failures = verify(repo, engine, generator, out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
