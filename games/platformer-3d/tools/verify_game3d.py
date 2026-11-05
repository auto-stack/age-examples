#!/usr/bin/env python3
"""PLAN-016 platformer-3d acceptance driver: identity gates against the frozen
engine lock (engine-locks/auto-ui-035.json), cold regeneration byte-identity
through the delivered three-step components-3d-audio-hud chain (lower ->
resource-meta -> lower --resources; identity modulo the provenance product
label), the named static negative (renamed root state vs the HUD text_field),
comment independence, the generated-skeleton contract pins, the full oracle
battery (checks/platformer3d_runtime.rs through the pinned auto-ui/PLAN-035
chain: win route + PCM bit-exact ledger, hazard/void fails, early-goal,
single-jump trajectory, 20-round churn, damaged recovery) and the six named
mutation probes (each regenerates and must diverge behaviorally).
Raw evidence stays under --out (scratch scope); the durable record is
previews/platformer-3d/acceptance.json (facts only, no absolute paths).
Exit 0 iff everything requested passed.

Usage:
  python games/platformer-3d/tools/verify_game3d.py --controls
      --engine <autographics-authoring.exe>
      --generator <node2d-lower.exe>
      --resource-meta <resource_meta.exe>
      --engine-root <pinned auto-ui experimental dir>
      [--skip-driver] [--game-root DIR] [--out DIR]
  python games/platformer-3d/tools/verify_game3d.py --materialize [--game-root DIR]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
GAME = TOOLS.parent

ORACLE_SOURCE = GAME / "checks" / "platformer3d_runtime.rs"
GENERATOR_ID = "autographics-node2d-pilot plan035 components-3d-audio-hud"
API = "autographics.components3d/1"
PROFILE = "components-3d-audio-hud"

# named mutants: kind -> (file, old, new); each must regenerate and diverge
MUTANTS = {
    # heavier gravity shortens the arc: the gap-1 jump dies in the pit
    "gravity30": ("src/player.at", ".vy = .vy - 20.0 * dt", ".vy = .vy - 30.0 * dt"),
    # faster run: the first collection tick shifts
    "speed6": ("src/player.at", "var speed = 4.0", "var speed = 6.0"),
    # early win: the first collect already ends the round (G3-04)
    "winatfirst": (
        "src/main.at",
        "            .taken = .taken + .bn",
        "            .taken = .taken + .bn\n            if .taken > 0 {\n                .status = 1\n                hero.Frozen()\n                hero.Ended()\n            }",
    ),
    # no despawn: the same coin counts twice on re-entry (G3-04)
    "nodespawn": ("src/main.at", "if .bn == 1 {", "if .bn == 99 {"),
    # wrong HUD glyph: count 0 renders as "1/3" (G3-08 sync counterexample;
    # the delivered closeout rewrites declared slots every tick, so the
    # divergence is persistent, unlike an init-text variant)
    "wronghud": ("src/hudmap.at", 'return "0/3"', 'return "1/3"'),
    # extra physics write: the move tick exceeds the 32-credit pool (V-S03)
    "extrawrite": (
        "src/player.at",
        "let q = refs.body.move3d((mx * 1.0 * rx + mz * 1.0 * fx) * speed * dt, .vy * dt, (mx * 1.0 * rz + mz * 1.0 * fz) * speed * dt)",
        "let q = refs.body.move3d((mx * 1.0 * rx + mz * 1.0 * fx) * speed * dt, .vy * dt, (mx * 1.0 * rz + mz * 1.0 * fz) * speed * dt)\n            let _ = refs.body.move3d(0.0, 0.0, 0.0)",
    ),
}

SKELETON_PINS = [
    "ag_present3d(0",
    "ag_events_snapshot()",
    "ag_object_despawn_batch(",
    "ag_char3_bind",
    "ag_round_request()",
    " let packet=ag_actions_snapshot()",
    "if r_np < 5",
]
SKELETON_BANS = [
    "ag_event_next(",
    "ag_action_held(",
    "ag_action_pressed(",
]

CARGO_TOML = """[package]
name = "game3d-acceptance"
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


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def run(cmd: list, timeout: int, cwd: Path | None = None, env: dict | None = None):
    e = dict(os.environ, RUST_MIN_STACK="16777216", CARGO_TERM_COLOR="never")
    if env:
        e.update(env)
    return subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)


def identity_gate(engine: Path, generator: Path, resource_meta: Path, lock_path: Path) -> dict:
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    runner_sha = sha256_file(engine)
    gen_sha = sha256_file(generator)
    meta_sha = sha256_file(resource_meta)
    assert runner_sha == lock["runner"]["sha256"], (
        f"runner bytes {runner_sha} != lock pin {lock['runner']['sha256']}"
    )
    assert gen_sha == lock["generator"]["sha256"], (
        f"generator bytes {gen_sha} != lock pin {lock['generator']['sha256']}"
    )
    assert meta_sha == lock["generator"]["resource_meta_sha256"], (
        f"resource_meta bytes {meta_sha} != lock pin"
    )
    assert lock["generator"]["profile"] == PROFILE
    assert lock["engine"]["sdk_files"] == 681
    return lock


def lower(generator: Path, entry: Path, out: Path, resources: Path | None = None):
    cmd = [str(generator), "--profile", PROFILE, "--entry", str(entry), "--out", str(out)]
    if resources is not None:
        cmd += ["--resources", str(resources)]
    return run(cmd, timeout=600)


def generate(generator: Path, resource_meta: Path, src_dir: Path, out: Path) -> None:
    """The delivered three-step chain: declaration pass -> resource-meta ->
    final product pass."""
    r = lower(generator, src_dir / "main.at", out)
    if r.returncode != 0:
        raise AssertionError(f"generation pass A failed: {(r.stderr or r.stdout).strip()[:400]}")
    m = run(
        [
            str(resource_meta),
            "--entry", str(src_dir),
            "--request", str(out / "resources-request.json"),
            "--out", str(out / "resources.json"),
        ],
        600,
    )
    if m.returncode != 0:
        raise AssertionError(f"resource-meta failed: {(m.stderr or m.stdout).strip()[:400]}")
    r = lower(generator, src_dir / "main.at", out, out / "resources.json")
    if r.returncode != 0:
        raise AssertionError(f"generation pass B failed: {(r.stderr or r.stdout).strip()[:400]}")


def generate_expect_error(generator: Path, resource_meta: Path, src_dir: Path, out: Path) -> str:
    """Run the full three-step chain; return the named error text (the chain
    must fail)."""
    r = lower(generator, src_dir / "main.at", out)
    if r.returncode != 0:
        return r.stderr + r.stdout
    m = run(
        [
            str(resource_meta),
            "--entry", str(src_dir),
            "--request", str(out / "resources-request.json"),
            "--out", str(out / "resources.json"),
        ],
        600,
    )
    if m.returncode != 0:
        return m.stderr + m.stdout
    r = lower(generator, src_dir / "main.at", out, out / "resources.json")
    assert r.returncode != 0, "lowering must fail"
    return r.stderr + r.stdout


def materialize_assets(game_root: Path) -> int:
    """Launch-time materialization: the loader resolves asset refs
    (assets/<sha256>.<ext>) relative to the product dir; the committed bytes
    live in src/assets and closure/. Copies the scene asset table's blobs
    into generated/platformer/assets/ under the canonical sha names
    (gitignored, regenerable; PLAN-006/014 convention)."""
    gen = game_root / "generated" / "platformer"
    scene = json.loads((gen / "scene.agscene").read_text(encoding="utf-8"))
    dest = gen / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    # content-addressed source candidates: any committed byte under src/assets
    # whose sha256 matches the target (the scene asset table keys GLB entries
    # by resource symbol, not original file name)
    src_pool = [p for p in (game_root / "src" / "assets").rglob("*") if p.is_file()]

    def source_for(sha_value: str) -> Path | None:
        for cand in src_pool:
            if sha256_file(cand) == sha_value:
                return cand
        return None

    n = 0
    for asset in scene["assets"]:
        if "sha256" not in asset or "format" not in asset:
            continue
        sha_value = asset["sha256"]
        fmt = asset["format"]
        out = dest / f"{sha_value}.{fmt}"
        if out.is_file():
            assert sha256_file(out) == sha_value
            n += 1
            continue
        name = asset.get("name", "")
        src = source_for(sha_value)
        assert src is not None, f"no source bytes for {name} ({fmt})"
        shutil.copyfile(src, out)
        assert sha256_file(out) == sha_value, f"materialized asset drift: {name}"
        n += 1
        for img in (asset.get("closure") or {}).get("images", []):
            isha = img.get("sha256", "")
            if not isha:
                continue
            ext = img.get("source", "").rsplit(".", 1)[-1] or "png"
            iout = dest / f"{isha}.{ext}"
            if not iout.is_file():
                isrc = source_for(isha)
                assert isrc is not None, f"no source bytes for image {isha}"
                shutil.copyfile(isrc, iout)
            assert sha256_file(iout) == isha, f"materialized image drift: {isha}"
            n += 1
    # the world bytes under the loader's canonical scripts/<sha>.at name
    world = gen / "world.at"
    world_bytes = world.read_bytes()
    world_sha = sha(world_bytes)
    scripts = gen / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    out = scripts / f"{world_sha}.at"
    if not out.is_file():
        shutil.copyfile(world, out)
    assert out.read_bytes() == world_bytes
    scene_json = json.loads((gen / "scene.agscene").read_text(encoding="utf-8"))
    assert scene_json["behavior"]["source"]["sha256"] == world_sha
    return n


def products_byte_identity(products: Path, regen: Path) -> None:
    for name in ("scene.agscene", "world.at"):
        a = (products / name).read_bytes()
        b = (regen / name).read_bytes()
        assert a == b, f"{name} regeneration differs"
    ia = json.loads((products / "identity.json").read_text(encoding="utf-8"))
    ib = json.loads((regen / "identity.json").read_text(encoding="utf-8"))
    assert ia["generator"] == ib["generator"] == GENERATOR_ID, ia["generator"]
    assert ia["api"] == ib["api"] == API
    assert ia["user_source_sha256"] == ib["user_source_sha256"], "world sha drift"
    assert ia["closure"] == ib["closure"], "closure manifest drift"
    assert ia["provenance"]["world_sha256"] == ib["provenance"]["world_sha256"]
    assert ia["provenance"]["product"] == products.name
    assert ib["provenance"]["product"] == regen.name
    ia.pop("provenance"), ib.pop("provenance")
    assert ia == ib, "identity.json differs beyond the product label"


def skeleton_pins(world: str) -> None:
    for pin in SKELETON_PINS:
        assert pin in world, f"skeleton pin missing: {pin}"
    for ban in SKELETON_BANS:
        assert ban not in world, f"banned construct present: {ban}"


def materialize_ws(engine_root: Path, out: Path) -> Path:
    ws = out / "ws"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    driver = engine_root / "autographics-auto-driver"
    agp_root = engine_root / "autographics-prototype"
    if not driver.is_dir() or not agp_root.is_dir():
        raise SystemExit(f"engine root must contain both workspaces: {engine_root}")
    (ws / "Cargo.toml").write_text(
        CARGO_TOML.format(engine_root=str(driver), agp_root=str(agp_root)),
        encoding="utf-8")
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "platformer3d_runtime.rs")
    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path", str(ws / "Cargo.toml")], 600)
    if lock.returncode != 0:
        raise SystemExit(f"generate-lockfile failed: {lock.stderr[-800:]}")
    return ws


def run_driver_side(game_root: Path, engine: Path, engine_root: Path, out: Path) -> dict:
    ws = out / "ws"
    if not (ws / "Cargo.toml").is_file():
        materialize_ws(engine_root, out)
    receipt = out / "receipt.json"
    env = {
        "GAME3D_ROOT": str(game_root),
        "GAME3D_RECEIPT": str(receipt),
        "CARGO_TARGET_DIR": str(out / "target"),
    }
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(ws / "Cargo.toml"), "--", "--test-threads=1"],
               timeout=5400, cwd=ws, env=env)
    if test.returncode != 0:
        print(f"oracle tests failed (rc={test.returncode}):\n"
              f"--stdout--\n{test.stdout[-5000:]}\n--stderr--\n{test.stderr[-3000:]}",
              file=sys.stderr)
        raise SystemExit(1)
    return json.loads(receipt.read_text(encoding="utf-8"))


def run_probe(game_root: Path, engine: Path, engine_root: Path, out: Path,
              mutant_dir: Path, kind: str) -> None:
    env = {
        "GAME3D_ROOT": str(game_root),
        "GAME3D_MUTANT_DIR": str(mutant_dir),
        "GAME3D_MUTANT_KIND": kind,
        "CARGO_TARGET_DIR": str(out / "target"),
    }
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(out / "ws" / "Cargo.toml"),
                "mutation_probe", "--", "--test-threads=1", "mutation_probe"],
               timeout=3600, cwd=out / "ws", env=env)
    if test.returncode != 0:
        print(f"mutation probe {kind} failed (rc={test.returncode}):\n"
              f"{test.stdout[-2500:]}\n{test.stderr[-1500:]}", file=sys.stderr)
        raise SystemExit(1)


def build_mutant(generator: Path, resource_meta: Path, kind: str, base_out: Path) -> Path:
    rel, old, new = MUTANTS[kind]
    src = GAME / rel
    text = src.read_text(encoding="utf-8")
    assert text.count(old) == 1, f"{kind}: anchor not unique in {rel}"
    with tempfile.TemporaryDirectory() as td:
        # stage a full mutated source tree (modules + assets) for generation
        tmp = Path(td) / kind
        shutil.copytree(GAME / "src", tmp / "src")
        (tmp / "src" / rel.split("/", 1)[1]).write_bytes(
            text.replace(old, new).encode("utf-8"))
        out = base_out / kind
        generate(generator, resource_meta, tmp / "src", out)
        # PLAN-021 T-06: the oracle resolves loader blobs as assets/<sha>.<ext>
        # inside the product dir; mutant products are generated into a scratch
        # dir, so carry the (unchanged) base asset blobs next to them. The
        # source mutation never changes the asset table.
        base_assets = GAME / "generated" / "platformer" / "assets"
        if not base_assets.is_dir() or not any(base_assets.iterdir()):
            materialize_assets(GAME)
        dest = out / "assets"
        dest.mkdir(parents=True, exist_ok=True)
        for p in base_assets.iterdir():
            if p.is_file():
                shutil.copyfile(p, dest / p.name)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--skip-driver", action="store_true",
                    help="skip the oracle battery (identity/regen/negative only)")
    ap.add_argument("--engine", type=Path)
    ap.add_argument("--generator", type=Path)
    ap.add_argument("--resource-meta", type=Path)
    ap.add_argument("--engine-root", type=Path)
    ap.add_argument("--game-root", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--materialize", action="store_true",
                    help="only materialize generated/platformer/assets/ (launch blobs) and exit")
    args = ap.parse_args()
    game_root_early = (args.game_root or GAME).resolve()
    if args.materialize:
        n = materialize_assets(game_root_early)
        print(f"materialized {n} launch assets under generated/platformer/assets/")
        return 0
    if not args.controls:
        print(__doc__)
        return 0
    # PLAN-021 T-06: the control battery needs the (gitignored, regenerable)
    # launch-time blobs; materialize them idempotently before any oracle run.
    materialize_assets(game_root_early)
    for req in ("engine", "generator", "resource_meta", "engine_root"):
        assert getattr(args, req), f"--controls requires --{req.replace('_', '-')}"

    game_root = (args.game_root or GAME).resolve()
    repo = game_root.parents[1]
    out = (args.out or (Path(os.environ.get("GAME3D_OUT", tempfile.gettempdir()))
                        / "game3d-verify"))
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    products = game_root / "generated" / "platformer"
    assert (products / "world.at").is_file(), "committed products missing"

    # a. engine identity gates against the frozen lock
    lock_path = repo / "engine-locks" / "auto-ui-035.json"
    lock = identity_gate(args.engine.resolve(), args.generator.resolve(),
                         args.resource_meta.resolve(), lock_path)

    # b. cold regeneration byte-identity from the shipped src entry
    with tempfile.TemporaryDirectory() as td:
        regen = Path(td) / "regen"
        generate(args.generator, args.resource_meta, game_root / "src", regen)
        products_byte_identity(products, regen)
        world = (regen / "world.at").read_text(encoding="utf-8")
        skeleton_pins(world)

        # c. comment-independence: comment-only source change regenerates the
        #    identical world bytes
        comment_src = Path(td) / "comment" / "src"
        shutil.copytree(game_root / "src", comment_src)
        player = comment_src / "player.at"
        # LF-preserving write: fn bodies are embedded verbatim, so a stray
        # CRLF would leak into the world bytes and fake a comment leak
        player.write_bytes(
            player.read_bytes().replace(
                b"// platformer-3d Player:",
                b"// platformer-3d Player (annotated):", 1))
        regen2 = Path(td) / "regen-comment"
        generate(args.generator, args.resource_meta, comment_src, regen2)
        assert (regen2 / "world.at").read_bytes() == (regen / "world.at").read_bytes(), \
            "comment-only change leaked into the world"
        assert (regen2 / "scene.agscene").read_bytes() == (regen / "scene.agscene").read_bytes()

        # d. static negative: the frozen root state name is load-bearing
        neg_src = Path(td) / "neg" / "src"
        shutil.copytree(game_root / "src", neg_src)
        main_at = neg_src / "main.at"
        main_at.write_bytes(
            main_at.read_bytes()
            .replace(b"var taken = 0", b"var count = 0"))
        text = generate_expect_error(args.generator, args.resource_meta, neg_src,
                                     Path(td) / "neg-out")
        assert "taken" in text, text[:400]

    # e. mutation battery: each named mutation regenerates and must diverge
    probe_results = {}
    if not args.skip_driver:
        # the adapter workspace exists before both the probes and the battery
        materialize_ws(args.engine_root, out)
        for kind in MUTANTS:
            mut = build_mutant(args.generator, args.resource_meta, kind, out / "mutants")
            run_probe(game_root, args.engine, args.engine_root, out, mut, kind)
            probe_results[kind] = "diverged-as-named"

        # f. the oracle battery on the committed products
        receipt = run_driver_side(game_root, args.engine, args.engine_root, out)
    else:
        receipt = {"skipped": "driver battery skipped by flag"}

    # g. durable receipt (facts only)
    doc = json.loads((products / "scene.agscene").read_text(encoding="utf-8"))
    acceptance = {
        "game": "ag-examples/games/platformer-3d",
        "engine_lock": "engine-locks/auto-ui-035.json",
        "engine_commit": lock["engine"]["commit"],
        "sdk_pin": lock["engine"]["sdk_pin"],
        "sdk_files": lock["engine"]["sdk_files"],
        "canonical_spec": lock["engine"]["canonical_spec"],
        "canonical_spec_sha256": lock["engine"]["canonical_spec_sha256"],
        "generator": {"profile": PROFILE,
                      "sha256": lock["generator"]["sha256"],
                      "resource_meta_sha256": lock["generator"]["resource_meta_sha256"]},
        "runner": {"sha256": lock["runner"]["sha256"]},
        "world_sha256": doc["behavior"]["source"]["sha256"],
        "api": doc["behavior"]["api"],
        "regeneration": "byte-identical (world.at + scene.agscene; identity modulo product label)",
        "static_negative": "renamed root state named-rejected against the HUD text_field",
        "comment_independence": True,
        "skeleton_pins": "green",
        "mutation_probes": probe_results or {"skipped": True},
        "oracle": receipt,
    }
    dest = repo / "previews" / "platformer-3d" / "acceptance.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(acceptance, indent=1, sort_keys=True), encoding="utf-8")
    print(
        "platformer-3d verify: identity gated, regeneration byte-identical, "
        "static negative named, comment independence green, skeleton pinned, "
        + (f"mutations {len(probe_results)} diverged, oracle battery green."
           if not args.skip_driver else "driver battery skipped.")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
