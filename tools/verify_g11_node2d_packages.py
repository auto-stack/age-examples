#!/usr/bin/env python3
"""PLAN-007 G11 dual-lock single-package A→B validation: the real node2d chain
runs from an extracted package at two different locations, the legacy 3d
entry reopens, bad parts are refused and exactly repaired, and the shipped
manifest hashes hold.

Usage:
  python tools/verify_g11_node2d_packages.py --engine <017-runner>
      --engine-legacy <002-era runner (identity per the D-02 ruling)>
      --generator <fixed node2d-lower> [--out DIR] [--keep]

Exit 0 iff every check passed. Raw evidence (extraction, reports, logs) stays
under --out; the durable record is the Plan receipt.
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

SLUG = "g11-runtime-objects"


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
    ap.add_argument("--engine", required=True, help="auto-ui-017 runner binary")
    ap.add_argument("--engine-legacy", required=True, help="auto-ui-002-era runner binary")
    ap.add_argument("--generator", required=True, help="fixed node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/g11-node2d-packages)")
    ap.add_argument("--keep", action="store_true", help="keep the extraction tree")
    args = ap.parse_args()

    engine = Path(args.engine).resolve()
    engine_legacy = Path(args.engine_legacy).resolve()
    generator = Path(args.generator).resolve()
    for name, blob in (("--engine", engine), ("--engine-legacy", engine_legacy),
                       ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    out = Path(args.out).resolve() if args.out else REPO / "out" / "g11-node2d-packages"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    base = out / "ab"
    base.mkdir()

    failures: list[str] = []
    ok = True

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    # 1) package from the source tree.
    zip_path = out / "g11.zip"
    rc = gallery.cmd_package(REPO, gallery.SimpleNamespace(gid="g11", output=str(zip_path)))
    if rc != 0:
        fail(f"package g11 failed rc={rc}")
        print("\n".join(failures))
        return 1
    note(f"packaged -> {zip_path}")

    # 2) manifest integrity before extraction.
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
    if ok:
        note(f"manifest: {len(listed)} files, hashes match, no escapes")

    # 3) extract to A and validate standalone.
    a = base / "location-a" / "g11"
    a.parent.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a)
    v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"A validate failed: {v.stderr.decode()[:300]}")
    else:
        note("A: validate --all PASS (dual locks, node2d worlds, split receipts)")

    def node2d_launch(root: Path, label: str, variant: str | None) -> None:
        cmd = [sys.executable, root / "tools" / "gallery.py", "launch", "g11/2d",
               "--engine", engine, "--frames", "30", "--timeout", "180",
               "--report", str(out / f"{label}-report.json")]
        if variant:
            cmd += ["--variant", variant]
        r = run(cmd, timeout=600)
        if r.returncode != 0:
            fail(f"{label}: node2d launch failed: {r.stderr.decode()[-300:]}")
            return
        report = json.loads((out / f"{label}-report.json").read_text(encoding="utf-8"))
        if report.get("error") is not None or report.get("frames") != 30:
            fail(f"{label}: report did not complete cleanly: {report.get('error')}")
            return
        if report.get("runner_sha256") != sha256_file(engine):
            fail(f"{label}: report runner identity mismatch")
            return
        note(f"{label}: node2d{' ' + variant if variant else ' main'} real Auto/GPU 30 frames, report bound")

    # 4) real node2d runs from A (main + alt).
    node2d_launch(a, "A-main", None)
    node2d_launch(a, "A-alt", "main-alt")

    # 5) legacy 3d reopen + old 2d history scene with the legacy engine.
    legacy_lock = json.loads((a / "engine-locks" / "auto-ui-002.json").read_text(encoding="utf-8"))
    if sha256_file(engine_legacy) != legacy_lock["runner"]["sha256"]:
        print(f"INFO: legacy runner sha {sha256_file(engine_legacy)} != lock pin "
              f"{legacy_lock['runner']['sha256']} (D-02 rebuild identity) — recorded, not claimed as the original")
    for rel in ("3d/scene.agscene", "2d/scene.agscene"):
        r = run([engine_legacy, "--inspect", str(a / "examples" / SLUG / rel)], timeout=300)
        if r.returncode != 0:
            fail(f"legacy inspect {rel} failed: {r.stderr.decode()[-200:]}")
    if ok:
        note("legacy: 3d + historical 2d scenes reopen under the 002-era runner identity")

    # 6) node2d generated scenes reopen under the 017 runner (via --inspect
    # after materializing the bound world bytes next to each scene).
    node2d_lock = json.loads((a / "engine-locks" / "auto-ui-017.json").read_text(encoding="utf-8"))
    if sha256_file(engine) != node2d_lock["runner"]["sha256"]:
        fail("node2d runner identity != auto-ui-017 lock pin")
    for world in ("main", "main-alt"):
        scene = a / "examples" / SLUG / "2d" / "generated" / world / "scene.agscene"
        doc = json.loads(scene.read_text(encoding="utf-8"))
        sha = doc["behavior"]["source"]["sha256"]
        scripts = scene.parent / "scripts"
        scripts.mkdir(exist_ok=True)
        shutil.copyfile(scene.parent / "world.at", scripts / f"{sha}.at")
        r = run([engine, "--inspect", str(scene)], timeout=300)
        if r.returncode != 0:
            fail(f"node2d inspect {world} failed: {r.stderr.decode()[-200:]}")
    if ok:
        note("node2d: generated main/main-alt scenes reopen under the 017 runner identity")

    # 7) relocate to a different path; everything must hold from B.
    b_parent = base / "deeper" / "location-b"
    b_parent.mkdir(parents=True)
    b = b_parent / "g11-moved"
    shutil.move(str(a), str(b))
    v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"B validate failed: {v.stderr.decode()[:300]}")
    else:
        note("B: validate --all PASS after relocation")
    node2d_launch(b, "B-main", None)
    node2d_launch(b, "B-alt", "main-alt")

    # 8) cold regeneration from the shipped closure/ alone (fixed generator).
    regen = out / "regen-closure-only"
    r = run([generator, "--profile", "g11-2d", "--entry",
             str(b / "examples" / SLUG / "2d" / "generated" / "main" / "closure" / "main.at"),
             "--out", str(regen)], timeout=1800)
    if r.returncode != 0:
        fail(f"cold regen failed: {r.stderr.decode()[-300:]}")
    elif (regen / "world.at").read_bytes() != (b / "examples" / SLUG / "2d" / "generated" / "main" / "world.at").read_bytes():
        fail("cold regen drift vs frozen world")
    else:
        note("cold regen: closure/ alone regenerates the frozen main world byte-identically")

    # 9) bad-part negatives (refuse -> exact repair -> accept again).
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
    tamper_and_repair(b / "examples" / SLUG / "2d" / "src" / "main.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "2d" / "generated" / "main" / "world.at", flip)
    def tamper_lock_runner(data: bytes) -> bytes:
        # flip one hex digit of the pinned runner sha — an identity field the
        # validator hard-pins
        marker = b'"sha256": "6ceeb384'
        i = data.find(marker)
        if i < 0:
            return flip(data)
        j = i + len(marker)
        return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]
    tamper_and_repair(b / "engine-locks" / "auto-ui-017.json", tamper_lock_runner)

    # 10) wrong-engine refusals (bidirectional).
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g11/2d",
             "--engine", str(engine_legacy), "--timeout", "5"])
    if r.returncode == 0:
        fail("legacy runner accepted on g11/2d")
    else:
        note("refused: legacy runner on g11/2d")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g11/3d",
             "--engine", str(engine), "--timeout", "5"])
    if r.returncode == 0:
        fail("node2d runner accepted on g11/3d")
    else:
        note("refused: node2d runner on g11/3d")

    print()
    if ok:
        print("PASS verify_g11_node2d_packages: A→B dual-lock package, real runs, "
              "refusals and repairs all green")
    else:
        print("FAIL verify_g11_node2d_packages:")
        for f in failures:
            print(" -", f)
    if not args.keep:
        shutil.rmtree(base, ignore_errors=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
