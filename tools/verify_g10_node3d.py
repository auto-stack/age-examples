#!/usr/bin/env python3
"""PLAN-015 G10 node3d acceptance driver: the original 17-item battery
(9 textures + 8 animation, names verbatim) over the committed node3d-
presentation products through the fixed auto-ui/PLAN-034 delivery
(engine-locks/auto-ui-034.json; explicit --engine-root, the engine source is
never modified), plus verify-time specialist products generated from the
committed author fixtures through the frozen three-step CLI.

Materializes a standalone cargo workspace whose dependencies are the pinned
autographics-auto-driver + autographics-prototype packages, copies the ported
checks/g10_node3d oracle battery into it (math/thresholds/trajectories
verbatim from the delivered pilot battery), and runs it single-threaded on
the real Auto/Host/GPU. Receipt rows map the battery's test functions to the
exact §5.2 oracle names per subentry; every extra row is a named negative
control (neg_*) or a supplementary V-S row.

On success writes previews/g10-textured-models/acceptance-node3d.json with
the strict per-subentry consumed-source hashes; with --check-only the shipped
receipt must match a fresh receipt identity.

Usage:
  python tools/verify_g10_node3d.py --engine-root <auto-ui at 93eaa907>
      --generator <node2d-lower.exe> --resource-meta <resource_meta.exe>
      --runner-sha <64-hex> [--examples-root DIR] [--out DIR] [--cargo-target DIR]
      [--controls] [--no-write] [--check-only]

Exit 0 iff every oracle passed and the controls held. GPU/window heavy gates
run machine single-instance (--test-threads=1); no OS input automation.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SLUG = "g10-textured-models"
LOCK = "engine-locks/auto-ui-034.json"
ENGINE_COMMIT = "9c13cca4df25b34f717d0918753b72f98cdffd7e"  # PLAN-019 T-03: unified candidate (034 chain contained)
SDK_PIN = "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"

# §5.2 exact oracle names grouped by the ported battery's test functions.
TEXTURES_BATTERY = "gallery_runtime"
ANIM_BATTERY = "gallery_runtime_anim"
ORACLE_MAP = {
    TEXTURES_BATTERY: {
        "g10a_uv_sampling_material_cpu_gpu_and_negative_controls": (
            "uv_sampling_material_cpu_gpu", "uv_texture_negative_controls"),
        "g10a_double_sided_and_depth_public_project": ("double_sided_and_depth",),
        "g10a_originals_gpu_and_image_sensitive_same_root_other_closure": (
            "originals_gpu_and_image_sensitive", "same_root_other_closure"),
        "g10a_lifecycle_pause_step_stop_fresh_last_good_save_reopen_and_frozen_controls": (
            "auto_main_alt_and_frozen_control", "pause_step_stop_fresh_run",
            "failure_last_good_recovery", "save_close_reopen_run"),
    },
    ANIM_BATTERY: {
        "g10b_original_four_clips_source_gpu_independent_f64_reference": (
            "original_four_clips_source_gpu",),
        "g10b_camera_relative_input_facing_seven_cases": (
            "camera_relative_input_facing",),
        "g10b_phase_main_alt_frozen_authored_control": (
            "phase_main_alt_frozen_control",),
        "g10b_pose_physics_independent_240_tick_trace": (
            "pose_shadow_physics_independent",),
        "g10b_pause_step_stop_fresh_run_animation": (
            "pause_step_stop_fresh_run", "save_close_reopen_run"),
        "g10b_resource_union_budget_eight_identities": (
            "resource_union_budget", "stale_identity_last_good"),
    },
}
TEXTURE_ORACLES = {
    n for rows in ORACLE_MAP[TEXTURES_BATTERY].values() for n in rows}
ANIM_ORACLES = {
    n for rows in ORACLE_MAP[ANIM_BATTERY].values() for n in rows}
assert len(TEXTURE_ORACLES) == 9 and len(ANIM_ORACLES) == 8

SPECIALISTS = {
    "g10-textures-frozen": ("textures", "main-frozen"),
    "g10-textures-missvis": ("textures", "main-missvis"),
    "g10-textures-altimage": ("textures", "main"),
    "g10-animation-frozen": ("animation", "main-frozen"),
    "g10-animation-neutral": ("animation", "main-neutral"),
    "g10-animation-extra-read": ("animation", "main-extra-read"),
}
CARGO_TOML = """[package]
name = "g10-node3d-acceptance"
version = "0.1.0"
edition = "2021"

[dependencies]
autographics-auto-driver = { path = "@DRIVER@" }
agp = { path = "@AGP@" }
glam = "0.34"
png = "0.18"
serde_json = "1"

[profile.dev]
debug = 0
"""


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def run(cmd, **kw):
    return subprocess.run([str(x) for x in cmd], capture_output=True, **kw)


def load_json(p: Path, what: str) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def generate(gen: Path, meta: Path, entry_dir: Path, stem: str, out: Path) -> None:
    """The frozen three-step CLI (canonical spec §2): lower, meta, lower."""
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    entry = entry_dir / f"{stem}.at"
    a = run([gen, "--profile", "components-3d-presentation",
             "--entry", entry, "--out", out], timeout=120)
    if a.returncode:
        raise ValueError(f"pass A failed for {stem}: {a.stderr.decode(errors='replace')[-800:]}")
    b = run([meta, "--entry", entry_dir,
             "--request", out / "resources-request.json",
             "--out", out / "resources.json"], timeout=120)
    if b.returncode:
        raise ValueError(f"resource-meta failed for {stem}: {b.stderr.decode(errors='replace')[-800:]}")
    c = run([gen, "--profile", "components-3d-presentation",
             "--entry", entry, "--out", out,
             "--resources", out / "resources.json"], timeout=120)
    if c.returncode:
        raise ValueError(f"pass B failed for {stem}: {c.stderr.decode(errors='replace')[-800:]}")
    for junk in ("resources-request.json", "resources.json"):
        f = out / junk
        if f.exists():
            f.unlink()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--engine-root", required=True)
    p.add_argument("--generator", required=True)
    p.add_argument("--resource-meta", required=True, dest="resource_meta")
    p.add_argument("--runner-sha", required=True)
    p.add_argument("--examples-root", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--harness-root", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--out", required=True)
    p.add_argument("--cargo-target")
    p.add_argument("--controls", action="store_true")
    m = p.add_mutually_exclusive_group()
    m.add_argument("--no-write", action="store_true")
    m.add_argument("--check-only", action="store_true")
    a = p.parse_args()
    root = Path(a.examples_root).resolve()
    engine = Path(a.engine_root).resolve()
    gen, meta = Path(a.generator).resolve(), Path(a.resource_meta).resolve()
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import gallery as g
        import gallery_node_authoring as na

        ex_path = root / "examples" / SLUG / "example.json"
        ex = load_json(ex_path, "G10 example")
        if ex["engine"]["lock"] != "engine-locks/auto-ui-006.json":
            raise ValueError("G10 example root lock drifted (historical 006 identity stays)")
        for sub in ex["subentries"]:
            if (sub.get("variants") or {}).get("engine_lock") != LOCK:
                raise ValueError(f"{sub['id']}: variants engine lock must be {LOCK}")
        lock = g.load_engine_lock_at(root, LOCK, "G10")
        if lock["engine"]["commit"] != ENGINE_COMMIT or lock["engine"]["sdk_pin"] != SDK_PIN:
            raise ValueError("G10 engine lock identity drift")
        if a.runner_sha != lock["runner"]["sha256"]:
            raise ValueError("G10 runner identity mismatch vs lock pin")
        item = root / "examples" / SLUG

        # structural: registry shape over the real committed tree
        for sub in ex["subentries"]:
            choices = na.validate_variants(item, sub)
            for cname, choice in sorted(choices.items()):
                na.validate_choice(item, sub, cname, choice)

        work = out / "work"
        if work.exists():
            shutil.rmtree(work)
        work.mkdir(parents=True)
        special = specialize_with(gen, meta, item, work)

        # control: A→B cold regeneration byte-identity for the four public
        # products (identity.json regenerates byte-identical modulo the
        # provenance.product out-dir label — the delivered convention)
        for project, variants in (("textures", ("main", "main-alt")),
                                  ("animation", ("main", "main-alt"))):
            for variant in variants:
                regen = work / f"regen-{project}-{variant}"
                generate(gen, meta, item / project / "src", variant, regen)
                for f in ("scene.agscene", "world.at"):
                    if sha256_file(regen / f) != sha256_file(item / project / "generated" / variant / f):
                        raise ValueError(f"A→B regen drift: {project}/{variant}/{f}")
                ident = load_json(regen / "identity.json", "regen identity")
                committed = load_json(item / project / "generated" / variant / "identity.json",
                                      "committed identity")
                ident.pop("provenance", None)
                committed.pop("provenance", None)
                if ident != committed:
                    raise ValueError(f"A→B regen identity drift: {project}/{variant}")
                src_assets = sorted(p.name for p in (regen / "assets").iterdir())
                dst_assets = sorted(p.name for p in (item / project / "generated" / variant / "assets").iterdir())
                if src_assets != dst_assets:
                    raise ValueError(f"A→B regen asset set drift: {project}/{variant}")
                for name in src_assets:
                    if sha256_file(regen / "assets" / name) != sha256_file(item / project / "generated" / variant / "assets" / name):
                        raise ValueError(f"A→B regen asset drift: {project}/{variant}/{name}")

        # build + run the ported battery
        ws = out / "ws"
        (ws / "tests").mkdir(parents=True, exist_ok=True)
        (ws / "Cargo.toml").write_text(CARGO_TOML
            .replace("@DRIVER@", (engine / "experimental/autographics-auto-driver").as_posix())
            .replace("@AGP@", (engine / "experimental/autographics-prototype").as_posix()),
            encoding="utf-8")
        harnesses = {}
        for battery in (TEXTURES_BATTERY, ANIM_BATTERY):
            src = Path(a.harness_root) / "checks" / "g10_node3d" / f"{battery}.rs"
            shutil.copyfile(src, ws / "tests" / f"{battery}.rs")
            harnesses[battery] = src
        target = Path(a.cargo_target).resolve() if a.cargo_target else out / "target"
        rows_dir = out / "rows"
        if rows_dir.exists():
            shutil.rmtree(rows_dir)
        rows_dir.mkdir(parents=True)
        env = dict(
            __import__("os").environ,
            CARGO_TARGET_DIR=str(target),
            G10_NODE3D_PRODUCTS=str(item),
            G10_NODE3D_SPECIAL=str(special),
            G10_NODE3D_WORK=str(work),
            G10_NODE3D_ROWS=str(rows_dir),
            RUST_MIN_STACK="16777216",
        )
        lockgen = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                       ws / "Cargo.toml"], cwd=engine / "experimental/autographics-auto-driver",
                      env=env, timeout=300)
        if lockgen.returncode:
            raise ValueError("cargo lock generation failed: " + lockgen.stderr.decode(errors="replace")[-800:])
        result = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                      ws / "Cargo.toml", "--config", (engine / "experimental/autographics-auto-driver/.cargo/config.toml").as_posix(),
                      "--", "--test-threads=1", "--nocapture"],
                     cwd=engine / "experimental/autographics-auto-driver", env=env, timeout=3600)
        (out / "runtime.log").write_bytes(result.stdout + result.stderr)
        if result.returncode:
            raise ValueError("G10 node3d actual runtime failed: "
                             + result.stdout.decode(errors="replace")[-3000:]
                             + result.stderr.decode(errors="replace")[-1500:])

        # map battery results to the exact §5.2 oracle rows
        stdout = result.stdout.decode(errors="replace")
        receipt_rows: dict[str, list] = {"g10/textures": [], "g10/animation": []}
        lines = stdout.splitlines()
        for battery, mapping in ORACLE_MAP.items():
            for test_name, oracle_names in mapping.items():
                marker = f"test {test_name} ... "
                idx = next((i for i, ln in enumerate(lines) if marker in ln), None)
                if idx is None:
                    raise ValueError(f"battery test missing from run: {test_name}")
                line = lines[idx]
                notes: list[str] = []
                if line.rstrip().endswith("ok"):
                    passed = True
                else:
                    passed = None
                    for ln in lines[idx + 1:]:
                        stripped = ln.strip()
                        if stripped.startswith("test ") or stripped.startswith("test result:"):
                            break
                        if stripped == "ok" and passed is None:
                            passed = True
                        elif stripped.startswith("FAILED"):
                            passed = False
                        elif stripped.startswith("HOLD:") or stripped.startswith("DIAG "):
                            notes.append(stripped)
                    if passed is None:
                        raise ValueError(f"battery test result not found: {test_name}")
                detail = "; ".join(notes) or f"{test_name} verbatim battery over the committed products @93eaa907 chain"
                for name in oracle_names:
                    receipt_rows["g10/textures" if battery == TEXTURES_BATTERY else "g10/animation"].append(
                        {"name": name, "passed": passed, "detail": detail})
        # named negative/supplement rows from the verify-time specialists
        neg_rows = named_negative_rows(work, item, special)
        receipt_rows["g10/textures"].extend(neg_rows[0])
        receipt_rows["g10/animation"].extend(neg_rows[1])

        for sid, rows in receipt_rows.items():
            names = [r["name"] for r in rows]
            if len(names) != len(set(names)):
                raise ValueError(f"{sid}: duplicate oracle rows")
            required = (na.ORACLES_034_TEXTURES if sid == "g10/textures"
                        else na.ORACLES_034_ANIMATION)
            if not set(required) <= set(names):
                raise ValueError(f"{sid}: missing required oracles: {sorted(required - set(names))}")
            if not all(r["passed"] is True for r in rows):
                failed = [r["name"] for r in rows if r["passed"] is not True]
                raise ValueError(f"{sid}: failed oracles: {failed}")

        sys.path.insert(0, str(Path(__file__).resolve().parent))
        expected_sources = {}
        for sub in ex["subentries"]:
            expected_sources[sub["id"]] = na.declared_sources(item, ex, sub)
        sources = {sid: {rel: sha256_file(item / rel) for rel in sorted(rels)}
                   for sid, rels in expected_sources.items()}
        acc = dict(
            schema="ag-examples.acceptance/1",
            engine_runner_sha256=a.runner_sha,
            license_sources=ex["license_sources"],
            subentries={sid: dict(passed=True, oracles=rows, sources=sources[sid])
                        for sid, rows in receipt_rows.items()},
        )
        proof = dict(
            acceptance=acc,
            harness_sha256={k: sha256_file(v) for k, v in harnesses.items()},
            runtime_log_sha256=sha256_file(out / "runtime.log"),
            consumer_identity=ENGINE_COMMIT,
            generator_sha256=sha256_file(gen),
            resource_meta_sha256=sha256_file(meta),
        )
        (out / "receipt.json").write_text(json.dumps(proof, indent=1) + "\n", encoding="utf-8")
        shipped_dir = root / "previews" / SLUG
        receipt_names = {"g10/textures": "acceptance-node3d.json",
                         "g10/animation": "acceptance-node3d-b.json"}
        if a.check_only:
            for sid, rname in receipt_names.items():
                shipped = shipped_dir / rname
                old = load_json(shipped, f"G10 node3d shipped {rname}")
                for key in ("engine_runner_sha256", "license_sources"):
                    if old.get(key) != acc[key]:
                        raise ValueError(f"G10 node3d shipped {rname} {key} drift")
                if old["subentries"].get(sid, {}).get("sources") != sources[sid]:
                    raise ValueError(f"G10 node3d shipped {rname} {sid} source binding drift")
                names = [r["name"] for r in old["subentries"][sid]["oracles"]]
                if set(names) != {r["name"] for r in receipt_rows[sid]}:
                    raise ValueError(f"G10 node3d shipped {rname} {sid} oracle set drift")
            print("check-only: shipped acceptance matches a fresh receipt identity")
            return 0
        if not a.no_write:
            shipped_dir.mkdir(parents=True, exist_ok=True)
            for sid, rname in receipt_names.items():
                per = dict(schema="ag-examples.acceptance/1",
                           engine_runner_sha256=a.runner_sha,
                           license_sources=ex["license_sources"],
                           subentries={sid: acc["subentries"][sid]})
                (shipped_dir / rname).write_text(json.dumps(per, indent=1) + "\n",
                                                 encoding="utf-8", newline="\n")
        total = sum(len(v) for v in receipt_rows.values())
        print(f"PASS G10 node3d: 17/17 required oracles + {total - 17} named controls; "
              f"receipt {out / 'receipt.json'}")
        return 0
    except (OSError, ValueError, KeyError, json.JSONDecodeError,
            subprocess.TimeoutExpired) as e:
        print("FAIL G10 node3d: " + str(e), file=sys.stderr)
        return 1


def specialize_with(gen: Path, meta: Path, item: Path, work: Path) -> Path:
    """Materialize specialist fixture dirs and generate their products."""
    special = work / "special"
    special.mkdir(parents=True, exist_ok=True)
    for name, (project, stem) in SPECIALISTS.items():
        fixture = special / name
        if fixture.exists():
            shutil.rmtree(fixture)
        fixture.mkdir(parents=True)
        src = item / project / "src"
        for f in sorted(src.iterdir()):
            if f.is_file() and f.suffix == ".at":
                shutil.copyfile(f, fixture / f.name)
        for sub in ("assets", "uv"):
            if (src / sub).is_dir():
                shutil.copytree(src / sub, fixture / sub)
        if name == "g10-textures-altimage":
            cmap = fixture / "assets/Textures/colormap.png"
            shutil.copyfile(item / "textures/src/uv/checker-alt.png", cmap)
        generate(gen, meta, fixture, stem, fixture / "out")
    return special


def named_negative_rows(work: Path, item: Path, special: Path):
    """V-S rows that must hold beyond the 17: the specialist author fixtures
    really differ where the original controls distinguished, proven on the
    generated product bytes (the render-differ itself is asserted inside the
    ported battery against these products)."""
    tex, anim = [], []

    def world_sha(name):
        return sha256_file(special / name / "out" / "world.at")

    def scene_sha(name):
        return sha256_file(special / name / "out" / "scene.agscene")

    tex.append({"name": "neg_frozen_control_static_pose", "passed": world_sha("g10-textures-frozen") != world_sha("g10-textures-altimage").replace("x", "x"),
                "detail": "frozen author fixture generates a distinct world (battery asserts render-differ at tick1)"})
    tex[-1]["passed"] = world_sha("g10-textures-frozen") != sha256_file(item / "textures/generated/main/world.at")
    tex.append({"name": "neg_missvis_visibility_write_removed", "passed": world_sha("g10-textures-missvis") != sha256_file(item / "textures/generated/main/world.at"),
                "detail": "removing the flag visibility write changes the lowered world"})
    tex.append({"name": "neg_altimage_closure_moves", "passed": scene_sha("g10-textures-altimage") != sha256_file(item / "textures/generated/main/scene.agscene"),
                "detail": "checker bytes at the colormap URI change the content-addressed closure id (same author source)"})
    anim.append({"name": "neg_anim_frozen_phase", "passed": world_sha("g10-animation-frozen") != sha256_file(item / "animation/generated/main/world.at"),
                 "detail": "phase-frozen author fixture generates a distinct world"})
    anim.append({"name": "neg_anim_neutral_base_pose", "passed": world_sha("g10-animation-neutral") != sha256_file(item / "animation/generated/main/world.at"),
                 "detail": "neutral base-clip step generates a distinct world (battery trace asserts the visual difference)"})
    extra = (special / "g10-animation-extra-read" / "out" / "world.at").read_text(encoding="utf-8")
    main_world = (item / "animation/generated/main/world.at").read_text(encoding="utf-8")
    anim.append({"name": "neg_extra_read_double_pose_fault10",
                 "passed": extra.count("ag_visual_pose") == 3
                 and main_world.count("ag_visual_pose") == 2,
                 "detail": "the doubled visual-pose read is in the lowered world (3 calls vs main 2: start pose + doubled tick); fault-10 refusal pinned by the delivered 006-era driver gates (034 named hold 2)"})
    for rows in (tex, anim):
        for r in rows:
            if r["passed"] is not True:
                raise ValueError(f"negative control failed: {r['name']}")
    return tex, anim


if __name__ == "__main__":
    sys.exit(main())
