#!/usr/bin/env python3
"""PLAN-014 platformer-2d acceptance driver: identity gates against the frozen
engine lock (engine-locks/auto-ui-032.json), cold regeneration byte-identity
from the shipped src entry (modulo the provenance product label), the named
static negative (missing frozen root state), the generated-skeleton contract
pins, the full oracle battery (checks/platformer_runtime.rs through the
delivered auto-ui/PLAN-032 components2d chain: VM route/budget/fails, real
Host GPU/PCM/HUD/restart, damaged recovery) and the six named mutation probes
(semantic source mutations regenerate and must diverge behaviorally).
Raw evidence stays under --out (scratch scope); the durable record is
previews/platformer-2d/acceptance.json (facts only, no absolute paths).
Exit 0 iff everything requested passed.

Usage:
  python games/platformer-2d/tools/verify_game2d.py --engine <autographics-authoring.exe>
      --generator <node2d-lower.exe> --engine-root <pinned auto-ui experimental dir>
      [--controls] [--skip-driver] [--game-root DIR] [--out DIR]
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

ORACLE_SOURCE = GAME / "checks" / "platformer_runtime.rs"
GENERATOR_ID = "autographics-node2d-pilot plan032 components-2d-runtime"
API = "autographics.components2d/1"

MUTANTS = {
    # kind: (file, old, new)
    "gravity30": ("src/hero.at", ".vy = .vy - 20.0 * dt", ".vy = .vy - 30.0 * dt"),
    "speed6": ("src/hero.at", "let dx = axis * 4.0 * dt", "let dx = axis * 6.0 * dt"),
    "winatfirst": (
        "src/main.at",
        '            .coins = .coins + 1\n            sfx.play("pickup", 1.0)',
        '            .coins = .coins + 1\n            .state = 1\n            sfx.play("pickup", 1.0)',
    ),
    "misscoin": (
        "src/shard.at",
        "                obj.despawn(.handle)\n                emit .Got(1)",
        "                obj.despawn(.handle)",
    ),
    "wrongframe": ("src/main.at", "run: (32, 0)", "run: (64, 0)"),
    "resound": (
        "src/main.at",
        '            .coins = .coins + 1\n            sfx.play("pickup", 1.0)',
        '            .coins = .coins + 1\n            sfx.play("pickup", 1.0)\n            sfx.play("pickup", 1.0)',
    ),
}

CARGO_TOML = """[package]
name = "game2d-acceptance"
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


def identity_gate(engine: Path, generator: Path, lock_path: Path) -> dict:
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    runner_sha = sha256_file(engine)
    gen_sha = sha256_file(generator)
    assert runner_sha == lock["runner"]["sha256"], (
        f"runner bytes {runner_sha} != lock pin {lock['runner']['sha256']}"
    )
    assert gen_sha == lock["generator"]["sha256"], (
        f"generator bytes {gen_sha} != lock pin {lock['generator']['sha256']}"
    )
    assert lock["generator"]["profile"] == "components-2d-runtime"
    return lock


def generate(generator: Path, entry: Path, out: Path) -> None:
    cmd = [
        str(generator), "--profile", "components-2d-runtime",
        "--entry", str(entry), "--out", str(out),
    ]
    r = run(cmd, timeout=300)
    if r.returncode != 0:
        raise AssertionError(f"generation failed: {(r.stderr or r.stdout).strip()[:400]}")


def generate_expect_error(generator: Path, entry: Path, out: Path) -> str:
    cmd = [
        str(generator), "--profile", "components-2d-runtime",
        "--entry", str(entry), "--out", str(out),
    ]
    r = run(cmd, timeout=300)
    assert r.returncode != 0, "lowering must fail"
    return r.stderr + r.stdout


def materialize_assets(game_root: Path) -> int:
    """Launch-time materialization: the loader resolves scene asset refs
    (name "<sha256>.<ext>") relative to the scene dir; the committed bytes
    live in src/assets and generated closure/assets. Copies closure assets
    into generated/platformer/assets/ under the canonical sha names
    (gitignored, regenerable; PLAN-006 convention)."""
    gen = game_root / "generated" / "platformer"
    identity = json.loads((gen / "identity.json").read_text(encoding="utf-8"))
    dest = gen / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    n = 0
    for c in identity["closure"]:
        name = c["name"]
        if not name.startswith("asset:"):
            continue
        original = name.split("asset:", 1)[1]
        ext = Path(original).suffix.lstrip(".")
        src = gen / "closure" / "assets" / original
        out = dest / f"{c['sha256']}.{ext}"
        if not out.is_file():
            shutil.copyfile(src, out)
        assert sha256_file(out) == c["sha256"], f"materialized asset drift: {original}"
        n += 1
    # the world bytes under the loader's canonical scripts/<sha>.at name
    world = gen / "world.at"
    world_bytes = world.read_bytes()
    sha = hashlib.sha256(world_bytes).hexdigest()
    scripts = gen / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    out = scripts / f"{sha}.at"
    if not out.is_file():
        shutil.copyfile(world, out)
    assert out.read_bytes() == world_bytes
    scene = json.loads((gen / "scene.agscene").read_text(encoding="utf-8"))
    assert scene["behavior"]["source"]["sha256"] == sha, "scene does not bind the world"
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
    # the only permitted difference is the out-dir product label
    assert ia["provenance"]["product"] == products.name
    assert ib["provenance"]["product"] == regen.name
    ia.pop("provenance"), ib.pop("provenance")
    assert ia == ib, "identity.json differs beyond the product label"


def skeleton_pins(world: str) -> None:
    pins = [
        " r_snap = ag_actions_snapshot()",
        " cmp_events()",
        "let n = ag_events_snapshot()",
        "ag_event_snap_pair(i)",
        "ag_object_despawn_batch(1, shard_handle[j], 0, 0, 0, 0, 0, 0, 0)",
        "fn cmp_patrol(dt float)",
        "ag_object_move(crawler_handle[0]",
        "fn cmp_restart()",
        "ag_round_request()",
        "ag_present2d(0, ",
        "cmp_frame_x(hero_pose[0])",
        "cmp_flip()",
        "if (r_np < 5)",
        "var r_state=0",
        "var r_coins=0",
    ]
    for pin in pins:
        assert pin in world, f"skeleton pin missing: {pin}"
    bans = [
        "ag_event_next(",
        "ag_action_held(",
        "ag_action_pressed(",
        "halt",
        "ag_object_despawn(",
    ]
    for ban in bans:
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
    shutil.copyfile(ORACLE_SOURCE, ws / "tests" / "platformer_runtime.rs")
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
        "GAME2D_ROOT": str(game_root),
        "GAME2D_RECEIPT": str(receipt),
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
        "GAME2D_ROOT": str(game_root),
        "GAME2D_MUTANT_DIR": str(mutant_dir),
        "GAME2D_MUTANT_KIND": kind,
        "CARGO_TARGET_DIR": str(out / "target"),
    }
    test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                str(out / "ws" / "Cargo.toml"),
                "mutation_probe", "--", "--test-threads=1", "mutation_probe"],
               timeout=1800, cwd=out / "ws", env=env)
    if test.returncode != 0:
        print(f"mutation probe {kind} failed (rc={test.returncode}):\n"
              f"{test.stdout[-2500:]}\n{test.stderr[-1500:]}", file=sys.stderr)
        raise SystemExit(1)


def build_mutant(generator: Path, kind: str, base_out: Path) -> Path:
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
        generate(generator, tmp / "src" / "main.at", out)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--skip-driver", action="store_true",
                    help="skip the oracle battery (identity/regen/negative only)")
    ap.add_argument("--engine", type=Path)
    ap.add_argument("--generator", type=Path)
    ap.add_argument("--engine-root", type=Path)
    ap.add_argument("--game-root", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--materialize", action="store_true",
                    help="only materialize generated/platformer/assets/ (launch-time blobs) and exit")
    args = ap.parse_args()
    game_root_early = (args.game_root or GAME).resolve()
    if args.materialize:
        n = materialize_assets(game_root_early)
        print(f"materialized {n} launch assets under generated/platformer/assets/")
        return 0
    if not args.controls:
        print(__doc__)
        return 0
    for req in ("engine", "generator", "engine_root"):
        assert getattr(args, req), f"--controls requires --{req.replace('_', '-')}"

    game_root = (args.game_root or GAME).resolve()
    repo = game_root.parents[1]
    out = (args.out or (Path(os.environ.get("GAME2D_OUT", tempfile.gettempdir()))
                        / "game2d-verify"))
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    products = game_root / "generated" / "platformer"
    assert (products / "world.at").is_file(), "committed products missing"

    # a. engine identity gates against the frozen lock
    lock_path = repo / "engine-locks" / "auto-ui-032.json"
    lock = identity_gate(args.engine.resolve(), args.generator.resolve(), lock_path)

    # b. cold regeneration byte-identity from the shipped src entry
    with tempfile.TemporaryDirectory() as td:
        regen = Path(td) / "regen"
        generate(args.generator, game_root / "src" / "main.at", regen)
        products_byte_identity(products, regen)
        world = (regen / "world.at").read_text(encoding="utf-8")
        skeleton_pins(world)

        # c. comment-independence: comment-only source change regenerates the
        #    identical world bytes
        comment_src = Path(td) / "comment" / "src"
        shutil.copytree(game_root / "src", comment_src)
        hero = comment_src / "hero.at"
        # LF-preserving write: fn bodies are embedded verbatim, so a stray
        # CRLF would leak into the world bytes and fake a comment leak
        hero.write_bytes(
            hero.read_bytes().replace(
                b"// platformer-2d Hero:",
                b"// platformer-2d Hero (annotated):", 1))
        regen2 = Path(td) / "regen-comment"
        generate(args.generator, comment_src / "main.at", regen2)
        assert (regen2 / "world.at").read_bytes() == (regen / "world.at").read_bytes(), \
            "comment-only change leaked into the world"
        assert (regen2 / "scene.agscene").read_bytes() == (regen / "scene.agscene").read_bytes()

        # d. static negative: the frozen root state name is load-bearing
        neg_src = Path(td) / "neg" / "src"
        shutil.copytree(game_root / "src", neg_src)
        main_at = neg_src / "main.at"
        main_at.write_bytes(
            main_at.read_bytes()
            .replace(b"var state = 0", b"var status = 0")
            .replace(b'text_field: "state"', b'text_field: "status"'))
        text = generate_expect_error(args.generator, neg_src / "main.at", Path(td) / "neg-out")
        assert "state" in text, text[:400]

    # e. mutation battery: each named mutation regenerates and must diverge
    probe_results = {}
    if not args.skip_driver:
        # the adapter workspace exists before both the probes and the battery
        materialize_ws(args.engine_root, out)
        for kind in MUTANTS:
            mut = build_mutant(args.generator, kind, out / "mutants")
            run_probe(game_root, args.engine, args.engine_root, out, mut, kind)
            probe_results[kind] = "diverged-as-named"

        # f. the oracle battery on the committed products
        receipt = run_driver_side(game_root, args.engine, args.engine_root, out)
    else:
        receipt = {"skipped": "driver battery skipped by flag"}

    # g. durable receipt (facts only)
    doc = json.loads((products / "scene.agscene").read_text(encoding="utf-8"))
    acceptance = {
        "game": "ag-examples/games/platformer-2d",
        "engine_lock": "engine-locks/auto-ui-032.json",
        "engine_commit": lock["engine"]["commit"],
        "sdk_pin": lock["engine"]["sdk_pin"],
        "generator": {"profile": "components-2d-runtime",
                      "sha256": lock["generator"]["sha256"]},
        "runner": {"sha256": lock["runner"]["sha256"]},
        "world_sha256": doc["behavior"]["source"]["sha256"],
        "api": doc["behavior"]["api"],
        "regeneration": "byte-identical (world.at + scene.agscene; identity modulo product label)",
        "static_negative": "missing frozen root state named-rejected",
        "comment_independence": True,
        "skeleton_pins": "green",
        "mutation_probes": probe_results or {"skipped": True},
        "oracle": receipt,
    }
    dest = repo / "previews" / "platformer-2d" / "acceptance.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(acceptance, indent=1, sort_keys=True), encoding="utf-8")
    print(
        "platformer-2d verify: identity gated, regeneration byte-identical, "
        "static negative named, comment independence green, skeleton pinned, "
        + (f"mutations {len(probe_results)} diverged, oracle battery green."
           if not args.skip_driver else "driver battery skipped.")
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
