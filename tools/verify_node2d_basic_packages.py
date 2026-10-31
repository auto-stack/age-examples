#!/usr/bin/env python3
"""PLAN-008 first-wave single-package A→B validation for the four migrated
entries (g01, g03, g06, g08): each package carries the new 019 source-build
lock, its node2d receipt, the check source and the unit tests next to the
untouched legacy content; the real node2d chain runs from an extracted
package at two locations with EVERY declared variant, the generated scenes
reopen, cold regeneration from closure/ alone is byte-identical, bad parts
are refused and exactly repaired, and the shipped manifest hashes hold.

Mixed-dimension honesty (plan §5.5): the untouched 3D subentries (g03/3d,
g08/3d) stay in their packages with their original locks and historical
receipts. If the legacy exact-binary runner is not on disk (the D-03 named
gap), the tool records the gap and verifies the legacy content's presence and
receipt integrity instead of claiming a live legacy run — it never deletes
the 3D content and never reuses a historical pass as today's run.

Usage:
  python tools/verify_node2d_basic_packages.py --engine <019 source-build runner>
      --generator <fixed node2d-lower> [--out DIR] [--keep]

Exit 0 iff every check passed (named gaps are recorded, not failed).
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

# slug -> [(subentry id, [(variant, api)])], plus the untouched legacy subentries.
PLAN = {
    "g01-shapes": {
        "launches": [("g01/main", [("main", None), ("v-color", None), ("v-order", None),
                                   ("v-position", None), ("v-visible", None)])],
        "legacy": [],
        "closure_regen": ("g01/main", "main", "main", "scene-2d"),
    },
    "g03-hierarchy": {
        "launches": [("g03/2d", [("main", None), ("v-parent", None), ("v-hidden", None)])],
        "legacy": ["g03/3d"],
        "closure_regen": ("g03/2d", "main", "main", "scene-2d"),
    },
    "g06-character2d": {
        "launches": [("g06/layout-a", [("main", "character"), ("fast", "character")]),
                     ("g06/layout-b", [("main", "character")])],
        "legacy": [],
        "closure_regen": ("g06/layout-a", "main", "layout-a", "character-2d"),
    },
    "g08-runtime-cameras": {
        "launches": [("g08/2d", [("main", "camera2d"), ("alt", "camera2d")])],
        "legacy": ["g08/3d"],
        "closure_regen": ("g08/2d", "main", "main", "camera-2d"),
    },
}
API_OF_SUB = {"g01/main": None, "g03/2d": None,
              "g06/layout-a": "character", "g06/layout-b": "character",
              "g08/2d": "camera2d"}


def run(cmd: list, timeout: int = 600) -> subprocess.CompletedProcess:
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True, timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-019 source-build runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/node2d-basic-packages)")
    ap.add_argument("--keep", action="store_true", help="keep the extraction trees")
    args = ap.parse_args()

    engine = Path(args.engine).resolve()
    generator = Path(args.generator).resolve()
    for name, blob in (("--engine", engine), ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    engine_sha = sha256_file(engine)
    out = Path(args.out).resolve() if args.out else REPO / "out" / "node2d-basic-packages"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    base = out / "ab"
    base.mkdir()

    failures: list[str] = []
    gaps: list[str] = []
    ok = True

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    for slug, plan in PLAN.items():
        gid = slug.split("-")[0]
        print(f"=== {slug} ===")
        # 1) package from the source tree.
        zip_path = out / f"{slug}.zip"
        rc = gallery.cmd_package(REPO, gallery.SimpleNamespace(gid=gid, output=str(zip_path)))
        if rc != 0:
            fail(f"package {gid} failed rc={rc}")
            continue
        note(f"packaged -> {zip_path}")
        # 2) manifest integrity.
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            assert manifest["schema"] == "ag-examples.package-manifest/1"
            names = set(zf.namelist())
            listed = set(manifest["files"])
            escape = [n for n in names if n.startswith("/") or ".." in Path(n).parts]
            if escape:
                fail(f"manifest escape arcnames: {escape[:4]}")
            if listed != names - {"manifest.json"}:
                fail(f"manifest file set drift: missing={sorted(names - listed - {'manifest.json'})[:4]}")
            bad_hash = [n for n in sorted(listed & names)
                        if hashlib.sha256(zf.read(n)).hexdigest() != manifest["files"][n]]
            if bad_hash:
                fail(f"manifest hash drift: {bad_hash[:4]}")
        if ok:
            note(f"manifest: {len(listed)} files, hashes match, no escapes")
        # mixed-dimension honesty: legacy content and receipts stay shipped.
        with zipfile.ZipFile(zip_path) as zf:
            shipped = set(zf.namelist())
        for legacy_sub in plan["legacy"]:
            proj = {"g03/3d": "examples/g03-hierarchy/g03-3d",
                    "g08/3d": "examples/g08-runtime-cameras/3d"}.get(legacy_sub)
            if not all(any(n.startswith(proj + "/") for n in shipped) for proj in [proj]):
                fail(f"{legacy_sub}: legacy content missing from the package")
            acc = f"previews/{slug}/acceptance.json"
            if acc not in shipped:
                fail(f"{legacy_sub}: historical receipt {acc} missing from the package")
        if ok and plan["legacy"]:
            gaps.append(f"{slug}: legacy subentries {plan['legacy']} ship content+receipts; "
                        "no legacy exact-binary runner is on disk (D-03 named gap) — "
                        "receipts stay historical, no live legacy run claimed")
        # 3) extract to A and validate standalone.
        a = base / "location-a" / slug
        a.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(a)
        v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"A validate failed: {v.stderr.decode()[:300]}")
            continue
        note("A: validate --all PASS (019 lock, node2d worlds, split receipts"
             + (", legacy history" if plan["legacy"] else "") + ")")

        def launch(root: Path, label: str, sub: str, variant: str | None, api: str | None) -> bool:
            cmd = [sys.executable, root / "tools" / "gallery.py", "launch", sub,
                   "--engine", engine, "--frames", "30", "--timeout", "180",
                   "--report", str(out / f"{label}-report.json")]
            if variant:
                cmd += ["--variant", variant]
            r = run(cmd, timeout=600)
            if r.returncode != 0:
                fail(f"{label}: launch failed: {r.stderr.decode()[-300:]}")
                return False
            report = json.loads((out / f"{label}-report.json").read_text(encoding="utf-8"))
            if report.get("error") is not None or report.get("frames") != 30:
                fail(f"{label}: report did not complete cleanly: {report.get('error')}")
                return False
            if report.get("runner_sha256") != engine_sha:
                fail(f"{label}: report runner identity mismatch")
                return False
            return True

        # 4) real runs from A: every migrated subentry, every declared variant.
        n_runs = 0
        for sub, variants in plan["launches"]:
            for vname, _api in variants:
                if launch(a, f"A-{sub.replace('/', '-')}-{vname}", sub,
                          None if vname == "main" else vname, API_OF_SUB.get(sub)):
                    n_runs += 1
        if n_runs == sum(len(vs) for _, vs in plan["launches"]):
            note(f"A: {n_runs} real node2d runs (every declared variant), reports bound to the 019 runner")
        # 5) relocate to a different path; everything must hold from B.
        b_parent = base / "deeper" / "location-b"
        b_parent.mkdir(parents=True, exist_ok=True)
        b = b_parent / (slug + "-moved")
        shutil.move(str(a), str(b))
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"B validate failed: {v.stderr.decode()[:300]}")
            continue
        note("B: validate --all PASS after relocation")
        main_sub, main_variants = plan["launches"][0]
        if launch(b, f"B-{main_sub.replace('/', '-')}", main_sub, None, API_OF_SUB.get(main_sub)):
            note("B: main real node2d run after relocation")
        # 6) cold regeneration from the shipped closure/ alone.
        sub, vname, world, profile = plan["closure_regen"]
        regen = out / f"regen-{slug}"
        entry = b / "examples" / slug / (
            {"g01/main": "g01-main/generated/main/closure/main.at",
             "g03/2d": "g03-2d/generated/main/closure/main.at",
             "g06/layout-a": "2d/generated/layout-a/closure/layout-a-main.at",
             "g08/2d": "2d/generated/main/closure/main.at"}[sub])
        r = run([generator, "--profile", profile, "--entry", entry, "--out", regen], timeout=1800)
        gen_dir = entry.parents[1]
        frozen_world = gen_dir / "world.at"
        if r.returncode != 0:
            fail(f"cold regen failed: {r.stderr.decode()[-300:]}")
        elif profile == "scene-2d":
            if (regen / "scene.agscene").read_bytes() != (gen_dir / "scene.agscene").read_bytes():
                fail("cold regen drift vs frozen scene")
            else:
                note("cold regen: closure/ alone regenerates the frozen scene byte-identically")
        elif (regen / "world.at").read_bytes() != frozen_world.read_bytes():
            fail("cold regen drift vs frozen world")
        else:
            note("cold regen: closure/ alone regenerates the frozen world byte-identically")
        # 7) bad-part negatives (refuse -> exact repair -> accept again).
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
        src_file = {"g01-shapes": b / "examples" / slug / "g01-main" / "src" / "main.at",
                    "g03-hierarchy": b / "examples" / slug / "g03-2d" / "src" / "main.at",
                    "g06-character2d": b / "examples" / slug / "2d" / "src" / "walkjump.at",
                    "g08-runtime-cameras": b / "examples" / slug / "2d" / "src" / "walkjump.at"}[slug]
        tamper_and_repair(src_file, flip)
        world_file = {"g01-shapes": None,
                      "g03-hierarchy": None,
                      "g06-character2d": b / "examples" / slug / "2d" / "generated" / "layout-a" / "world.at",
                      "g08-runtime-cameras": b / "examples" / slug / "2d" / "generated" / "main" / "world.at"}[slug]
        if world_file is not None:
            tamper_and_repair(world_file, flip)
        lock_pin_marker = f'"sha256": "{engine_sha[:12]}'.encode()
        lock_file = b / "engine-locks" / "auto-ui-019.json"

        def tamper_lock_runner(data: bytes) -> bytes:
            i = data.find(lock_pin_marker)
            if i < 0:
                return flip(data)
            j = i + len(lock_pin_marker)
            return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

        tamper_and_repair(lock_file, tamper_lock_runner)
        # 8) wrong-engine refusal: the 019 runner on a legacy subentry.
        for legacy_sub in plan["legacy"]:
            r = run([sys.executable, b / "tools" / "gallery.py", "launch", legacy_sub,
                     "--engine", engine, "--timeout", "5"])
            if r.returncode == 0:
                fail(f"019 runner accepted on legacy {legacy_sub}")
            else:
                note(f"refused: 019 runner on legacy {legacy_sub} (identity routing)")

    print()
    for g in gaps:
        print("GAP " + g)
    if ok:
        print("PASS verify_node2d_basic_packages: four A→B packages, real variant runs, "
              "cold regen, refusals and repairs all green")
    else:
        print("FAIL verify_node2d_basic_packages:")
        for f in failures:
            print(" -", f)
    if not args.keep:
        shutil.rmtree(base, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
