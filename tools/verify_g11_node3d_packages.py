#!/usr/bin/env python3
"""PLAN-013 T-06: the complete dual-dimension G11 package battery.

Builds the single-example g11 ZIP from the committed tree, extracts it into
a fresh location A, and closes the relocation contract on the migrated
components-3d-bindings chain:

  1. manifest digest verification + gallery validate --all in A (this
     re-verifies BOTH chains: the byte-frozen PLAN-007 node2d receipt over
     its 101 bound sources, and the live PLAN-013 node3d receipt over its
     declared src/generated set);
  2. the full original-25 GPU battery + python controls re-run inside A
     against the RELOCATED products (verify_g11_node3d --check-only
     --controls with the pinned 030 tools; the committed receipt is
     re-bound, never rewritten);
  3. closure-only regeneration identity inside A (the shipped closure
     alone must reproduce every product byte-identically);
  4. public-CLI launch smoke for both declared variants through the
     package's own gallery (launch g11/3d -m main / main-alt);
  5. relocate A -> a deeper B (different path, no producer paths, no
     network): validate --all + the full battery + closure-only regen again;
  6. the bad-part family on B: a flipped byte in the 3d author source, the
     generated world, a closure copy, the node3d receipt and the 030 lock
     runner pin is each refused by the package's own gallery with the named
     error, and the exact repair heals it (same entry usable again).

Named reuse (D-03 discipline, no fingerprint-only downgrade): the legacy
002-runner inspect stage of the historical g11 A->B battery is NOT re-run —
the exact 002/017 runner binaries are absent after their plans' cleanups and
旧exact锁保持严格 forbids rebuild pins. The 2D chain is instead re-verified
on every run through its frozen receipt's 101 source hashes and binding
triples (gallery validate --all), and the byte-preserved legacy files are
hash-pinned by tests/test_g11_node3d.py. The 017/002 tools themselves are
carried in the package for a location that still holds the pinned binaries.

Exit 0 iff every requested check passed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SLUG = "g11-runtime-objects"
GID = "g11"
SID = "g11/3d"
VARIANTS = ("main", "main-alt")
READY_VARIANTS = ("main", "main-alt", "main-triple", "main-geometry", "main-oldgen")


def run(cmd: list, timeout: int = 3600) -> subprocess.CompletedProcess:
    import os
    env = dict(os.environ, RUST_MIN_STACK="16777216")
    return subprocess.run([str(c) for c in cmd], env=env, capture_output=True,
                          timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def compare_product(frozen: Path, fresh: Path) -> list[str]:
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


def verify(repo: Path, engine: Path, generator: Path, engine_root: Path,
           out: Path, examples_root: Path | None = None) -> tuple[bool, list[str]]:
    """Run the complete dual-dimension G11 package battery. examples_root
    overrides the committed tree the ZIP is built from (package B-location
    runs); the default is the repo's own examples/."""
    failures: list[str] = []

    def fail(msg: str) -> None:
        failures.append(msg)
        print(f"FAIL {msg}")

    def note(msg: str) -> None:
        print(f"NOTE {msg}")

    examples_root = examples_root or (repo / "examples")
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / f"{GID}.zip"
    if zip_path.exists():
        zip_path.unlink()  # the package command refuses to overwrite

    # 0) build the package from the (possibly relocated) tree.
    src_root = examples_root.parent
    pk = run([sys.executable, src_root / "tools" / "gallery.py", "package",
              GID, "--output", zip_path])
    if pk.returncode != 0:
        fail(f"package build failed: {pk.stderr.decode()[-300:]}")
        return False, failures
    print(f"packaged {GID} -> {zip_path}")

    with tempfile.TemporaryDirectory(prefix="g11n3d-pkg-") as td:
        base = Path(td)
        a = base / "location-a" / GID
        a.parent.mkdir(parents=True)
        with zipfile.ZipFile(zip_path) as zf:
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            bad = [arc for arc, digest in manifest["files"].items()
                   if hashlib.sha256(zf.read(arc)).hexdigest() != digest]
            if bad:
                fail(f"manifest digest mismatch: {bad[:3]}")
                return False, failures
            zf.extractall(a)
        note("manifest digests verified; extracted to A")

        # 1) A validate --all (both chains' receipts re-verified).
        v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"A validate --all failed: {v.stderr.decode()[:200]}")
            return False, failures
        note("A validate --all PASS (frozen node2d receipt + live node3d receipt)")

        def node3d_battery(root: Path, label: str, controls: bool) -> None:
            cmd = [sys.executable, root / "tools" / "verify_g11_node3d.py",
                   "--engine", engine, "--generator", generator,
                   "--engine-root", engine_root,
                   "--examples-root", root / "examples",
                   "--out", out / f"ws-{label}", "--check-only"]
            if controls:
                cmd.append("--controls")
            r = run(cmd)
            tail = (r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
            tail_line = tail[-1] if tail else ""
            if r.returncode != 0:
                fail(f"{label} node3d battery failed: {tail_line[:160]}")
            else:
                print(f"PASS {label}: original-25 GPU battery + receipt re-bind"
                      + (" + controls" if controls else ""))

        # 2) A directed battery (full GPU + controls) on the relocated tree.
        node3d_battery(a, "A", controls=True)

        # 3) closure-only regeneration identity inside A.
        project = a / "examples" / SLUG / "3d"
        for variant in READY_VARIANTS:
            out_dir = out / f"a-closure-only-{variant}"
            r = run([generator, "--profile", "components-3d-bindings",
                     "--entry", project / "generated" / variant / "closure" / f"{variant}.at",
                     "--out", out_dir])
            if r.returncode != 0:
                fail(f"A closure-only lower failed for {variant}")
                continue
            drift = compare_product(project / "generated" / variant, out_dir)
            if drift:
                fail(f"A closure-only A->B drift for {variant}: {drift}")
            else:
                print(f"PASS A: closure-only regeneration {variant} byte-identical")

        # 4) public-CLI launch smoke for both declared variants.
        for variant in VARIANTS:
            report = out / f"a-launch-{variant}.json"
            lv = run([sys.executable, a / "tools" / "gallery.py", "launch", SID,
                      "--engine", engine, "--frames", "30",
                      "--variant", variant,
                      "--report", report], timeout=600)
            # gallery launch prints the argv and runs it; require exit 0 and
            # the report on disk without an error field.
            if lv.returncode != 0 or not report.is_file():
                fail(f"A public launch {variant} failed: {lv.stderr.decode()[:160]}")
                continue
            rep = json.loads(report.read_text(encoding="utf-8"))
            if (rep.get("error") or "").strip():
                fail(f"A public launch {variant} reported: {rep['error'][:160]}")
            else:
                print(f"PASS A: public launch {variant} green")

        # 5) relocate A -> deeper B; full contract again.
        b_parent = base / "deeper" / "location-b"
        b_parent.mkdir(parents=True)
        b = b_parent / f"{GID}-moved"
        shutil.move(str(a), str(b))
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"B validate --all failed: {v.stderr.decode()[:200]}")
            return False, failures
        note("B validate --all PASS after relocation")
        node3d_battery(b, "B", controls=False)
        bproject = b / "examples" / SLUG / "3d"
        out_dir = out / "b-closure-only-main"
        r = run([generator, "--profile", "components-3d-bindings",
                 "--entry", bproject / "generated" / "main" / "closure" / "main.at",
                 "--out", out_dir])
        if r.returncode != 0:
            fail("B closure-only lower failed")
        else:
            drift = compare_product(bproject / "generated" / "main", out_dir)
            if drift:
                fail(f"B closure-only drift: {drift}")
            else:
                print("PASS B: closure-only regeneration byte-identical")

        # 6) bad-part family on B: refuse + exact repair.
        def flip(path: Path) -> bytes:
            original = path.read_bytes()
            data = bytearray(original)
            data[0] ^= 0x01
            path.write_bytes(bytes(data))
            return original

        def tamper_and_validate(rel: Path, expect: str) -> None:
            if not rel.is_file():
                fail(f"tamper control no-op: {rel.name}")
                return
            original = flip(rel)
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            err = v.stderr.decode("utf-8", "replace")
            if v.returncode == 0:
                fail(f"tampered {rel.name} NOT refused")
            elif expect not in err:
                fail(f"tampered {rel.name} refusal lacked '{expect}': {err[:600]}")
            else:
                print(f"PASS B: tampered {rel.name} refused ('{expect}')")
            rel.write_bytes(original)  # exact repair
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                fail(f"repaired {rel.name} still refused: {v.stderr.decode()[:600]}")
            else:
                print(f"PASS B: repaired {rel.name} usable again (same entry)")

        # named refusals per surface: the authored source fails its
        # closure-origin binding, the world/closure bytes fail their
        # scene-bound/identity hashes, a corrupt receipt fails JSON parsing.
        tamper_and_validate(bproject / "src" / "main.at", "not the authored")
        tamper_and_validate(bproject / "generated" / "main" / "world.at",
                            "scene-bound source")
        tamper_and_validate(bproject / "generated" / "main" / "closure" / "main.at",
                            "closure copy hash/bytes drift")
        tamper_and_validate(b / "previews" / SLUG / "acceptance-node3d.json",
                            "invalid JSON")
        # the frozen 2D chain keeps the same strict drift control (its receipt
        # is byte-frozen; a flipped consumed source byte must refuse + heal).
        tamper_and_validate(b / "examples" / SLUG / "2d" / "src" / "main.at",
                            "not the authored")

        def tamper_lock_runner(data: bytes) -> bytes:
            lock = json.loads(data.decode("utf-8"))
            lock["runner"]["sha256"] = "0" * 64
            return (json.dumps(lock, indent=1) + "\n").encode("utf-8")

        rel = b / "engine-locks" / "auto-ui-030.json"
        if not rel.is_file():
            fail("030 lock missing from package")
        else:
            original = rel.read_bytes()
            rel.write_bytes(tamper_lock_runner(original))
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode == 0:
                fail("tampered 030 lock runner pin NOT refused")
            else:
                print("PASS B: tampered 030 lock runner pin refused")
            rel.write_bytes(original)
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            if v.returncode != 0:
                fail("repaired 030 lock still refused")
            else:
                print("PASS B: repaired 030 lock usable again")

        note("named reuse: the historical 002-runner inspect stage is not "
             "re-run (exact 002/017 runners absent after cleanup; exact-lock "
             "rebuilds forbidden) - the 2D chain is re-verified through its "
             "frozen receipt binding on every validate --all; see D-03")

    if failures:
        print("FAILED:")
        for f in failures:
            print(" -", f)
        return False, failures
    print("PASS verify_g11_node3d_packages: complete dual-dimension G11 "
          "package A->B (manifest, validate x2, full GPU battery x2, "
          "closure-only regen, public launches, bad-part refusals + repairs)")
    return True, []


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--generator", required=True)
    ap.add_argument("--engine-root", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--examples-root", default=None)
    args = ap.parse_args()
    ok, _ = verify(REPO, Path(args.engine).resolve(), Path(args.generator).resolve(),
                   Path(args.engine_root).resolve(),
                   Path(args.out).resolve() if args.out else REPO / "out" / "g11-node3d-packages",
                   Path(args.examples_root).resolve() if args.examples_root else None)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
