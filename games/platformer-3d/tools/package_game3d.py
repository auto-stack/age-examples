#!/usr/bin/env python3
"""PLAN-016 platformer-3d offline package (V-S05/V-S06): build the complete
ZIP and prove it on a producer-free B.

The ZIP contains the whole game closure (author modules, original assets with
licenses and the provenance manifest, the frozen level contract, committed
generated products, verify/package tools, the acceptance oracle, project
metadata and the ops README) plus the engine source closure (pinned auto-ui
driver/AGP/pilot/dialect/compiler crates at the PLAN-035 delivery commit and
the auto-lang crates of the pinned sibling, plus the frozen 681-file SDK
snapshot the driver cold-materializes), all checkout-stable (LF, no mtimes
recorded, no target/ or .sdk-source).

--controls proves the package on B: extract into a fresh temp dir with NO
producer checkout and NO network, then
  1. cold-build node2d-lower AND resource_meta from B's engine source closure,
  2. cold-regenerate the products through the delivered three-step chain
     from the shipped src (byte-identical),
  3. cold-materialize .sdk-source from the shipped sdk/frozen and build the
     autographics-authoring runner,
  4. materialize B's own launch blobs and publicly launch (authoring
     --inspect) with closure verification,
  5. real Run evidence on B: the oracle's wiring route (boot/walk/collect/
     fail/freeze/fresh-Enter restart) and the hazard fail route,
  6. damaged-part named refusal (world + materialized script) -> exact
     restore -> the same entry runs green again.
Sizes (raw and compressed) are recorded; the durable record is printed.

Usage:
  python games/platformer-3d/tools/package_game3d.py --out <dir>
  python games/platformer-3d/tools/package_game3d.py --controls --out <dir> \
      --engine-root <pinned auto-ui checkout> --lang-root <pinned auto-lang checkout> \
      [--generator <prebuilt node2d-lower.exe>] [--resource-meta <prebuilt resource_meta.exe>] \
      [--engine <prebuilt authoring.exe>]
Prebuilt binaries (if given) are used only at A for speed; B still rebuilds
all three from the shipped source closure (that rebuild IS the proof).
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
import time
import zipfile
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
GAME = TOOLS.parent

ENGINE_PIECES = [
    # (repo subdir, package-relative dest)
    ("experimental/autographics-auto-driver", "engine/auto-ui/experimental/autographics-auto-driver"),
    ("experimental/autographics-prototype", "engine/auto-ui/experimental/autographics-prototype"),
    ("experimental/autographics-node2d-pilot", "engine/auto-ui/experimental/autographics-node2d-pilot"),
    ("crates/auto-ui-compiler", "engine/auto-ui/crates/auto-ui-compiler"),
    ("crates/auto-ui-dialect", "engine/auto-ui/crates/auto-ui-dialect"),
    ("Cargo.lock", "engine/auto-ui/Cargo.lock"),
]
LANG_PIECES = [
    # the generator compiles against the auto-lang WORKSPACE (explicit member
    # list in the root manifest), so the closure carries the root manifests
    # plus the whole crates/ tree at the pinned commit
    ("Cargo.toml", "engine/auto-lang/Cargo.toml"),
    ("Cargo.lock", "engine/auto-lang/Cargo.lock"),
    ("crates", "engine/auto-lang/crates"),
    # vendor/autodown-test-parser is a workspace member (path dep of
    # auto-test-case); .cargo/config.toml carries the build profile parity
    ("vendor", "engine/auto-lang/vendor"),
    (".cargo", "engine/auto-lang/.cargo"),
    # auto-lang-core embeds stdlib/assembly-providers.json via include_str!
    ("stdlib", "engine/auto-lang/stdlib"),
]
EXCLUDE_DIRS = {"target", ".sdk-source", "__pycache__",
                "generated-components2d-runtime", "generated-node3d-audio-hud",
                "generated", "fixtures", "generated-node3d-presentation"}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_tree(src: Path, dest: Path) -> int:
    n = 0
    if src.is_file():
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
        return 1
    top = True
    for root, dirs, files in os.walk(src):
        rel = Path(root).relative_to(src)
        # the exclusion list applies only at the piece root: deeper dirs with
        # those names are real source content (e.g. crates/*/src/generated)
        if top:
            dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS]
        top = False
        (dest / rel).mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copyfile(Path(root) / f, dest / rel / f)
            n += 1
    return n


def build_package(out: Path, engine_root: Path, lang_root: Path) -> tuple[Path, dict]:
    stage = out / "package"
    shutil.rmtree(stage, ignore_errors=True)
    files = 0
    # game closure
    for piece in ["src", "generated", "tools", "checks", "README.md", "game.json"]:
        p = GAME / piece
        if p.is_dir():
            files += copy_tree(p, stage / piece)
        elif p.is_file():
            stage.joinpath(piece).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p, stage / piece)
            files += 1
    # engine source closure from the pinned trees (checkout-stable)
    for sub, dest in ENGINE_PIECES:
        files += copy_tree(engine_root / sub, stage / dest)
    for sub, dest in LANG_PIECES:
        files += copy_tree(lang_root / sub, stage / dest)
    # provenance + lock reference (identity, not producer paths)
    lock = json.loads((GAME.parents[1] / "engine-locks" / "auto-ui-035.json")
                      .read_text(encoding="utf-8"))
    prov = {
        "schema": "ag-examples.game-package/1",
        "game": "ag-examples/games/platformer-3d",
        "engine": {
            "commit": lock["engine"]["commit"],
            "canonical_spec": lock["engine"]["canonical_spec"],
            "canonical_spec_sha256": lock["engine"]["canonical_spec_sha256"],
            "sdk_pin": lock["engine"]["sdk_pin"],
            "sdk_files": lock["engine"]["sdk_files"],
            "sdk_provenance": lock["engine"]["sdk_provenance"],
            "generator_profile": lock["generator"]["profile"],
            "language_commit": lock["generator"]["language_dependencies"]["auto-lang"],
        },
        "contents": "game closure + engine source closure (driver/AGP/pilot/dialect/compiler + lang crates + frozen SDK snapshot)",
        "note": "B must not need the producer checkout, its target/ dirs, or the network",
    }
    (stage / "package.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")
    # zip (checkout-stable: fixed timestamps)
    zpath = out / "platformer-3d-offline.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for root, dirs, fs in os.walk(stage):
            # the stage is already curated; only transients are skipped
            dirs[:] = [d for d in dirs if d not in {"__pycache__"}]
            for f in sorted(fs):
                full = Path(root) / f
                arc = Path(root).relative_to(stage) / f
                zi = zipfile.ZipInfo(str(arc).replace("\\", "/"), (1980, 1, 1, 0, 0, 0))
                zi.compress_type = zipfile.ZIP_DEFLATED
                zi.external_attr = 0o644 << 16
                z.writestr(zi, full.read_bytes())
    sizes = {
        "files": files,
        "raw_bytes": sum((Path(root) / f).stat().st_size
                         for root, dirs, fs in os.walk(stage)
                         for f in fs
                         if "__pycache__" not in root),
        "zip_bytes": zpath.stat().st_size,
        "zip_sha256": sha256_file(zpath),
    }
    return zpath, sizes


def run(cmd: list, cwd: Path | None = None, timeout: int = 3600, env: dict | None = None):
    e = dict(os.environ, CARGO_TERM_COLOR="never", RUST_MIN_STACK="16777216")
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)
    if r.returncode != 0:
        raise AssertionError(
            f"command failed ({r.returncode}): {' '.join(map(str, cmd))}\n"
            f"{r.stdout[-1500:]}\n{r.stderr[-1500:]}")
    return r


def controls(zpath: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix="game3d-b-") as td:
        b = Path(td) / "B"
        with zipfile.ZipFile(zpath) as z:
            z.extractall(b)
        # archive entries are relative to the package root
        stage = b
        game = stage
        env = {"CARGO_TARGET_DIR": str(b / "target")}
        pilot = stage / "engine/auto-ui/experimental/autographics-node2d-pilot"
        driver = stage / "engine/auto-ui/experimental/autographics-auto-driver"

        # 1. cold-build the generator from B's source closure (the pilot
        #    needs no SDK; the driver's resource_meta/runner come after the
        #    SDK cold-materialization since they path-depend on .sdk-source)
        t0 = time.monotonic()
        run(["cargo", "build", "--locked", "--offline", "--bin", "node2d-lower"],
            cwd=pilot, env=env)
        gen = b / "target/debug/node2d-lower.exe"
        gen_seconds = time.monotonic() - t0

        # 2. cold-regenerate the products through the three-step chain from
        #    the shipped src; byte-identity
        regen = b / "regen"
        run([str(gen), "--profile", "components-3d-audio-hud",
             "--entry", str(game / "src/main.at"), "--out", str(regen)], env=env)

        # 3. SDK cold materialization + driver-tool builds from B's closure
        t1 = time.monotonic()
        run(["python", "tools/prepare_sdk.py", "--from-snapshot"], cwd=driver, env=env)
        run(["cargo", "build", "--locked", "--offline", "--bin", "resource_meta",
             "--bin", "autographics-authoring"], cwd=driver, env=env)
        meta = b / "target/debug/resource_meta.exe"
        runner = b / "target/debug/autographics-authoring.exe"
        sdk_seconds = time.monotonic() - t1

        run([str(meta), "--entry", str(game / "src"),
             "--request", str(regen / "resources-request.json"),
             "--out", str(regen / "resources.json")], env=env)
        run([str(gen), "--profile", "components-3d-audio-hud",
             "--entry", str(game / "src/main.at"), "--out", str(regen),
             "--resources", str(regen / "resources.json")], env=env)
        for name in ("world.at", "scene.agscene"):
            assert (regen / name).read_bytes() == (game / "generated/platformer" / name).read_bytes(), \
                f"B cold regeneration differs: {name}"

        # 3b. B materializes its own launch blobs (scripts/<sha>.at and
        # assets/<sha>.<ext>); the package never relies on A's copies
        run([sys.executable, str(game / "tools/verify_game3d.py"), "--materialize",
             "--game-root", str(game)], env=env)

        # 4. public launch: closure-verified inspect on B's committed scene
        insp = run([str(runner), "--inspect", str(game / "generated/platformer/scene.agscene")],
                   env=env)
        assert '"closure_verified":true' in insp.stdout, insp.stdout[-500:]

        # 5. real Run evidence on B: the oracle's wiring route (boot/walk/
        # collect/fail/freeze/fresh-Enter restart) and the hazard fail route
        ws = b / "ws"
        (ws / "tests").mkdir(parents=True)
        agp = stage / "engine/auto-ui/experimental/autographics-prototype"
        (ws / "Cargo.toml").write_text(
            f'[package]\nname = "game3d-b"\nversion = "0.1.0"\nedition = "2021"\n\n'
            f'[dependencies]\nautographics-auto-driver = {{ path = {str(driver)!r} }}\n'
            f'agp = {{ path = {str(agp)!r} }}\nserde_json = "1"\n\n'
            f'[profile.dev]\ndebug = 0\n\n[workspace]\n', encoding="utf-8")
        shutil.copyfile(game / "checks/platformer3d_runtime.rs", ws / "tests/platformer3d_runtime.rs")
        run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
             str(ws / "Cargo.toml")], env=env)
        b_env = {**env, "GAME3D_ROOT": str(game), "GAME3D_RECEIPT": str(b / "receipt.json")}
        run(["cargo", "test", "--locked", "--offline", "--manifest-path",
             str(ws / "Cargo.toml"), "--", "--test-threads=1",
             "wiring_boots_walks_collects_once_fails_and_restarts"], cwd=ws, env=b_env)
        run(["cargo", "test", "--locked", "--offline", "--manifest-path",
             str(ws / "Cargo.toml"), "--", "--test-threads=1",
             "hazard_fail_route_and_freeze"], cwd=ws, env=b_env)

        # 6. damaged-part named refusal -> exact restore -> same entry reruns
        # (the loader's canonical input is the materialized scripts/<sha>.at)
        world_path = game / "generated/platformer/world.at"
        script_path = next((game / "generated/platformer/scripts").glob("*.at"))
        pristine_w = world_path.read_bytes()
        pristine_s = script_path.read_bytes()
        assert pristine_w == pristine_s, "materialized script diverges from the product"
        for target in (world_path, script_path):
            data = target.read_bytes()
            target.write_bytes(data[:len(data) // 2] + bytes([data[len(data) // 2] ^ 0x01])
                               + data[len(data) // 2 + 1:])
        damaged = subprocess.run(
            [str(runner), "--inspect", str(game / "generated/platformer/scene.agscene")],
            cwd=game, env={**os.environ, "CARGO_TERM_COLOR": "never"},
            capture_output=True, text=True, timeout=600)
        damaged_refused = damaged.returncode != 0
        world_path.write_bytes(pristine_w)
        script_path.write_bytes(pristine_s)
        r2 = run([str(runner), "--inspect", str(game / "generated/platformer/scene.agscene")],
                 env=env)
        restored_green = '"closure_verified":true' in r2.stdout
        assert damaged_refused and restored_green, (damaged_refused, restored_green)

        return {
            "b_cold_generator_build": "green",
            "b_cold_regeneration_three_step": "byte-identical",
            "b_sdk_prepare_and_driver_tool_builds": "green",
            "b_public_launch_inspect": "closure_verified true",
            "b_wiring_and_hazard_routes": "green",
            "b_damaged_refusal_and_restore": "green",
            "generator_build_seconds": round(gen_seconds, 1),
            "sdk_and_driver_build_seconds": round(sdk_seconds, 1),
        }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--engine-root", type=Path)
    ap.add_argument("--lang-root", type=Path)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    engine_root = (args.engine_root or Path("D:/autostack/.wt/ag-016/auto-ui")).resolve()
    lang_root = (args.lang_root or Path("D:/autostack/.wt/ag-016/auto-lang")).resolve()
    zpath, sizes = build_package(args.out, engine_root, lang_root)
    print(f"package: {zpath}")
    print(json.dumps(sizes, indent=1))
    if args.controls:
        proof = controls(zpath)
        print(json.dumps(proof, indent=1))
        receipt_path = args.out / "package-proof.json"
        receipt_path.write_text(json.dumps({"sizes": sizes, "proof": proof}, indent=1),
                                encoding="utf-8")
        print(f"B-side proof green; receipt {receipt_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
