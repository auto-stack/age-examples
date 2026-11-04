#!/usr/bin/env python3
"""PLAN-015 T-06: the complete dual-entry G10 package battery.

Builds the single-example g10 ZIP from the committed tree, extracts it into a
fresh location A, and closes the relocation contract on the migrated
node3d-presentation chain (engine-locks/auto-ui-034.json):

  1. manifest digest verification + gallery validate --all in A (the live
     PLAN-015 node3d receipts re-verified over their declared src/generated
     source sets; the byte-frozen 006-era history re-hash-pinned);
  2. the full 17-oracle battery identity re-bind inside A
     (verify_g10_node3d --check-only against the RELOCATED products with the
     pinned 034 tools; the committed receipts are re-bound, never rewritten);
  3. closure-only regeneration identity inside A: the shipped author closure
     (src .at files + declared assets) alone must reproduce all four public
     products byte-identically through the frozen three-step CLI (identity
     modulo the provenance.product out-dir label);
  4. public-CLI launch smoke for both entries through the package's own
     gallery (launch g10/textures main + g10/animation main-alt);
  5. relocate A -> a deeper B (different path, no producer paths, no
     network): validate --all + the battery re-bind + closure-only regen
     again;
  6. the bad-part family on B: a flipped byte in the textures author source,
     the generated world, a closure copy, the animation receipt and the 034
     lock runner pin is each refused by the package's own gallery with the
     named error, and the exact repair heals it (same entry usable again,
     validated once more).

Named reuse: the 006-era live acceptance was for the retired live binding;
the historical files stay hash-pinned by tests/test_g10_node3d.py and the
shipped legacy receipts stay byte-frozen in the package. Exit 0 iff every
check passed.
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
SLUG = "g10-textured-models"
GID = "g10"
RUNNER_SHA = "7896725d3f18312dc1569d57bdf5f794df3556e190bf365ae3d11f8ce53e29b4"  # PLAN-019 T-03: unified candidate
PRODUCTS = (("textures", "main"), ("textures", "main-alt"),
            ("animation", "main"), ("animation", "main-alt"))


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
    frozen_assets = sorted(p.name for p in (frozen / "assets").iterdir())
    fresh_assets = sorted(p.name for p in (fresh / "assets").iterdir())
    if frozen_assets != fresh_assets:
        drift.append("assets(set)")
    for name in frozen_assets:
        if (frozen / "assets" / name).read_bytes() != (fresh / "assets" / name).read_bytes():
            drift.append(f"assets/{name}")
    return drift


def closure_only(generator: Path, meta: Path, project: Path, variant: str,
                 out_dir: Path) -> list[str]:
    """The frozen three-step CLI from the shipped author closure only."""
    fixture = out_dir.parent / f"{out_dir.name}-closure"
    if fixture.exists():
        shutil.rmtree(fixture)
    fixture.mkdir(parents=True)
    src = project / "src"
    for f in sorted(src.iterdir()):
        if f.is_file() and f.suffix == ".at" and f.stem == variant:
            shutil.copyfile(f, fixture / f.name)
    shutil.copyfile(src / "resources.at", fixture / "resources.at")
    for sub in ("assets", "uv"):
        if (src / sub).is_dir():
            shutil.copytree(src / sub, fixture / sub)
    for cmd in (
        [generator, "--profile", "components-3d-presentation",
         "--entry", fixture / f"{variant}.at", "--out", out_dir],
        [meta, "--entry", fixture,
         "--request", out_dir / "resources-request.json",
         "--out", out_dir / "resources.json"],
        [generator, "--profile", "components-3d-presentation",
         "--entry", fixture / f"{variant}.at", "--out", out_dir,
         "--resources", out_dir / "resources.json"],
    ):
        r = run(cmd, timeout=300)
        if r.returncode != 0:
            return [f"generation step failed: {r.stderr.decode(errors='replace')[-160:]}"]
    return compare_product(project / "generated" / variant, out_dir)


def battery_identity(root: Path, engine_root: Path, generator: Path, meta: Path,
                     out: Path, label: str) -> tuple[bool, str]:
    """The 17-oracle receipts re-bind against the relocated tree."""
    r = run([sys.executable, root / "tools" / "verify_g10_node3d.py",
             "--engine-root", engine_root, "--generator", generator,
             "--resource-meta", meta, "--runner-sha", RUNNER_SHA,
             "--examples-root", root,
             "--harness-root", REPO,
             "--out", out / f"ws-{label}", "--check-only"])
    tail = (r.stdout or b"").decode("utf-8", "replace").strip().splitlines()
    return r.returncode == 0, (tail[-1] if tail else r.stderr.decode("utf-8", "replace")[-160:])


def verify(repo: Path, engine: Path, generator: Path, meta: Path, engine_root: Path,
           out: Path, examples_root: Path | None = None) -> tuple[bool, list[str]]:
    failures: list[str] = []

    def fail(msg: str) -> None:
        failures.append(msg)
        print(f"FAIL {msg}")

    def note(msg: str) -> None:
        print(f"NOTE {msg}")

    examples_root = examples_root or (repo / "examples")
    out.mkdir(parents=True, exist_ok=True)
    zip_path = out / f"{GID}-node3d.zip"
    if zip_path.exists():
        zip_path.unlink()

    src_root = examples_root.parent
    pk = run([sys.executable, src_root / "tools" / "gallery.py", "package",
              GID, "--output", zip_path])
    if pk.returncode != 0:
        fail(f"package build failed: {pk.stderr.decode()[-300:]}")
        return False, failures
    print(f"packaged {GID} -> {zip_path}")

    with tempfile.TemporaryDirectory(prefix="g10n3d-pkg-") as td:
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

        v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
        if v.returncode != 0:
            fail(f"A validate --all failed: {v.stderr.decode()[:200]}")
            return False, failures
        note("A validate --all PASS (live node3d receipts re-verified)")

        ok, msg = battery_identity(a, engine_root, generator, meta, out, "a")
        (print(f"PASS A: 17-oracle battery receipt re-bind") if ok else fail(f"A battery: {msg}"))

        project_root = a / "examples" / SLUG
        for project, variant in PRODUCTS:
            drift = closure_only(generator, meta, project_root / project, variant,
                                 out / f"a-closure-only-{project}-{variant}")
            if drift:
                fail(f"A closure-only drift {project}/{variant}: {drift}")
            else:
                print(f"PASS A: closure-only regeneration {project}/{variant} byte-identical")

        for sid, variant in (("g10/textures", "main"), ("g10/animation", "main-alt")):
            report = out / f"launch-{sid.replace('/', '-')}-{variant}.json"
            r = run([sys.executable, a / "tools" / "gallery.py", "launch", sid,
                     "--variant", variant, "--engine", engine,
                     "--frames", "3", "--report", report, "--timeout", "120"])
            if r.returncode != 0 or b"report OK" not in (r.stdout or b""):
                fail(f"A launch {sid}/{variant} failed: {r.stderr.decode()[:160]}")
            else:
                print(f"PASS A: launch {sid}/{variant} report OK frames=3")

        b = base / "location-b-deeper-path" / GID
        b.parent.mkdir(parents=True)
        shutil.copytree(a, b)
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        (print("PASS B: validate --all PASS after relocation") if v.returncode == 0
         else fail(f"B validate --all failed: {v.stderr.decode()[:160]}"))
        ok, msg = battery_identity(b, engine_root, generator, meta, out, "b")
        (print("PASS B: battery receipt re-bind") if ok else fail(f"B battery: {msg}"))
        for project, variant in PRODUCTS[:2]:
            drift = closure_only(generator, meta, b / "examples" / SLUG / project, variant,
                                 out / f"b-closure-only-{project}-{variant}")
            (print(f"PASS B: closure-only regeneration {project}/{variant} byte-identical")
             if not drift else fail(f"B closure-only drift {project}/{variant}: {drift}"))

        # bad-part family on B: each tamper is refused by name, exact repair heals
        item = b / "examples" / SLUG
        bad_parts = [
            ("author source", item / "textures/src/main.at",
             lambda data: data.replace(b"0.8", b"0.9"),
             "closure module", None),
            ("generated world", item / "textures/generated/main/world.at",
             lambda data: data[:-1] + bytes([data[-1] ^ 0xFF]),
             "world bytes do not match", None),
            ("closure copy", item / "textures/generated/main/closure/main.at",
             lambda data: data[:-1] + bytes([data[-1] ^ 0xFF]),
             "closure copy hash/bytes drift", None),
            ("animation receipt", b / "previews" / SLUG / "acceptance-node3d-b.json",
             lambda data: data.replace(b'"passed": true', b'"passed": false', 1),
             "without a passing record", None),
            ("034 lock runner pin", b / "engine-locks/auto-ui-034.json",
             lambda data: data.replace(RUNNER_SHA.encode(), b"0" * 64),
             "does not match the verified node-authoring consumer identity", None),
        ]
        for label, path, mutate, needle, _ in bad_parts:
            original = path.read_bytes()
            path.write_bytes(mutate(original))
            v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
            err = v.stderr.decode("utf-8", "replace")
            if v.returncode == 0:
                fail(f"bad part NOT refused: {label}")
            elif needle not in err:
                fail(f"bad part refused without the named error ({label}): {err[:160]}")
            else:
                print(f"PASS B: {label} tamper refused ({needle})")
            path.write_bytes(original)
        v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
        (print("PASS B: exact repairs heal; validate --all PASS again") if v.returncode == 0
         else fail("B post-repair validate failed"))
    return not failures, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="autographics-authoring runner (034 build)")
    ap.add_argument("--generator", required=True, help="node2d-lower (034 build)")
    ap.add_argument("--resource-meta", required=True, dest="resource_meta")
    ap.add_argument("--engine-root", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--examples-root", default=None)
    args = ap.parse_args()
    ok, _ = verify(REPO, Path(args.engine).resolve(), Path(args.generator).resolve(),
                   Path(args.resource_meta).resolve(), Path(args.engine_root).resolve(),
                   Path(args.out).resolve() if args.out else REPO / "out" / "g10-node3d-packages",
                   Path(args.examples_root).resolve() if args.examples_root else None)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
