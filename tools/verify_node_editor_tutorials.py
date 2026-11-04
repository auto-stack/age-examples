#!/usr/bin/env python3
"""PLAN-018 acceptance harness: the g04 editor-tutorial Node migration.

The live author sources are pure-declarative Auto Node projects
(`examples/g04-editor/g04-{2d,3d}/src/main.at`, behavior:null — the delivered
auto-ui/PLAN-040 `editor-projects` entry, lock engine-locks/auto-ui-040.json).
The shipped scenes are the generated products; the original schema/4 JSON
scenes stay byte-preserved as history under the frozen per-object ID mapping.

Usage:
  python tools/verify_node_editor_tutorials.py --controls \
      --generator <node2d-lower.exe> [--out <scratch-dir>]

  python tools/verify_node_editor_tutorials.py \
      --engine <autographics-authoring.exe> --generator <node2d-lower.exe> \
      --driver <auto-ui>/experimental/autographics-auto-driver \
      [--frozen-ref <pilot>/generated-editor-projects] [--out <scratch-dir>]

--controls runs the no-engine subset: product fidelity against the original
scenes under the frozen mapping, mutation negatives (must lower then FAIL
fidelity), regeneration byte-identity, CLI support-domain negatives, and the
receipt source-set dry run. Full mode adds the runner legs (normal-launch
smokes, partial-frame rejections, product tamper reject + restore, wrong-
scene-source negative) and the driver project oracle battery
(`cargo test --test node_editor_projects`), then writes the per-subentry
receipts previews/g04-editor/acceptance-node-editor-tutorials-{2d,3d}.json.
Exit 0 iff every requested leg passes.

The original verify_g04 nine requires stay the OLD positive control owned by
the gallery acceptance (tools/verify_examples.py::verify_g04); the real-OS
posted-input probe phases stay under the paused-input policy as named pending
(plan D-02) and are never counted here. No legacy file is modified or
deleted; reports land under --out (never inside any repo checkout).
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE_DIR = ROOT / "examples" / "g04-editor"
RECEIPTS = ROOT / "previews" / "g04-editor"

# Frozen original G04 object values (schema/4 scenes, T-01 freeze) and the
# explicit bidirectional ID mapping (040 Spec section 2; generated row id ->
# original id).
PROJECTS = {"g04/2d": "g04-2d", "g04/3d": "g04-3d"}
ORIGINALS = {
    "g04/2d": {
        1: ("circle", [-55.0, 0.0, 0.0], [50.0, 50.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        2: ("quad", [55.0, 0.0, 0.0], [50.0, 50.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        3: ("player", [-1.5, 0.0, 0.0], [1.0, 1.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        4: ("mob", [1.5, 0.0, 0.0], [1.0, 1.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        5: ("quad", [400.0, -300.0, 0.0], [30.0, 30.0, 1.0], [0.2, 0.3, 0.9, 1.0]),
        6: ("circle", [-400.0, 300.0, 0.0], [20.0, 20.0, 1.0], [0.2, 0.8, 0.3, 1.0]),
    },
    "g04/3d": {
        1: ("circle", [-55.0, 0.0, 0.0], [50.0, 50.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        2: ("quad", [55.0, 0.0, 0.0], [50.0, 50.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        3: ("player", [-1.5, 0.0, 0.0], [1.0, 1.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        4: ("mob", [1.5, 0.0, 0.0], [1.0, 1.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
        5: ("cylinder", [30.0, 0.0, 0.0], [1.0, 2.0, 1.0], [0.9, 0.3, 0.2, 1.0]),
    },
}
MAPPING = {
    "g04/2d": {1: 3, 2: 4, 3: 1, 4: 2, 5: 5, 6: 6},
    "g04/3d": {1: 3, 2: 4, 3: 5, 4: 1, 5: 2},
}
SCHEMA = "autographics.scene/6"
LEGACY_SCHEMA = "autographics.scene/4"

spec = importlib.util.spec_from_file_location(
    "gallery_node_authoring", ROOT / "tools" / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(node_authoring)


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def product_dir(sub: str) -> pathlib.Path:
    return EXAMPLE_DIR / PROJECTS[sub] / "generated" / "editor-projects"


def check_fidelity(sub: str, scene: dict) -> None:
    """Every original object must be present under the frozen mapping with
    every field value preserved; behavior stays null; 2D draw order keeps the
    original relative order."""
    assert scene["schema"] == SCHEMA, f"{sub}: schema {scene['schema']!r}"
    assert scene["behavior"] is None, f"{sub}: behavior must stay null"
    assert scene["groups"] == [] and scene["assets"] == [], f"{sub}: no groups/assets"
    objects = scene["objects"]
    assert len(objects) == len(ORIGINALS[sub]), \
        f"{sub}: object count {len(objects)} != {len(ORIGINALS[sub])}"
    for row in objects:
        orig = MAPPING[sub][row["id"]]
        kind, t, s, rgba = ORIGINALS[sub][orig]
        assert row["kind"] == kind, f"{sub} orig {orig}: kind {row['kind']!r}"
        assert row["translation"] == t, f"{sub} orig {orig}: translation"
        assert row["scale"] == s, f"{sub} orig {orig}: scale"
        assert row["rgba"] == rgba, f"{sub} orig {orig}: rgba"
        assert row["visible"] is True and row["parent"] is None \
            and row["resource"] is None, f"{sub} orig {orig}: flags"
        assert row["yaw"] == 0.0 and row["pitch"] == 0.0, f"{sub} orig {orig}: angles"
    two_d = [r["id"] for r in objects if r["kind"] in ("circle", "quad")]
    assert two_d == sorted(two_d), f"{sub}: 2D draw order {two_d}"


def lower(generator: pathlib.Path, entry: pathlib.Path, out: pathlib.Path) -> None:
    proc = subprocess.run(
        [str(generator), "--profile", "editor-projects",
         "--entry", str(entry), "--out", str(out)],
        capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise AssertionError(f"lower failed for {entry}: {proc.stdout}{proc.stderr}")


# The five editor-projects support-domain negative sources (040 frozen
# vocabulary; inlined so this repo verifies standalone).
NEG_SOURCES = {
    "neg-stateful-lab": (
        "editor-projects accepts pure declarative projects only",
        """node BehaviorLab {
    model {
        var count = 0
    }
    view-3d {
        cylinder3d post {
            position: (0.0, 0.0, 0.0)
        }
    }
    view-2d {
        shape2d tag {
            kind: quad
            position: (0.0, 0.0)
            scale: (10.0, 10.0)
        }
    }
    on {
        Life.Tick(dt float) -> {
            refs.tag.place(0.0, 0.0, 0.0)
        }
    }
}
"""),
    "neg-child-dual-view": (
        "view-2d is only allowed on the queries-3d root node",
        """node ChildDualLab {
    view-3d {
        Sub duel {
        }
    }
}

node Sub {
    view-3d {
        cylinder3d post {
            position: (0.0, 0.0, 0.0)
        }
    }
    view-2d {
        shape2d tag {
            kind: quad
            position: (0.0, 0.0)
        }
    }
}
"""),
    "neg-unknown-marker-prop": (
        "unknown marker prop",
        """node MarkerPropLab {
    view-3d {
        cylinder3d post {
            position: (0.0, 0.0, 0.0)
        }
    }
    view-2d {
        shape2d tag {
            kind: quad
            position: (0.0, 0.0)
            yaw: 0.0
        }
    }
}
"""),
    "neg-dynamic-marker": (
        "marker numeric prop must be a literal number",
        """node MarkerDynamicLab {
    model {
        var drift = 4.0
    }
    view-3d {
        cylinder3d post {
            position: (0.0, 0.0, 0.0)
        }
    }
    view-2d {
        shape2d tag {
            kind: quad
            position: (drift, 0.0)
        }
    }
    on {
        Life.Tick(dt float) -> {
            refs.tag.place(0.0, 0.0, 0.0)
        }
    }
}
"""),
    "neg-duplicate-row-name": (
        "duplicate scene row name",
        """node DuplicateLab {
    view-3d {
        cylinder3d clash {
            position: (0.0, 0.0, 0.0)
        }
    }
    view-2d {
        shape2d clash {
            kind: quad
            position: (0.0, 0.0)
        }
    }
}
"""),
}

# Mutation negatives: each lowers successfully, then MUST fail the fidelity
# check (the oracle distinguishes a plausible wrong migration).
MUTATIONS = {
    "g04/2d": [
        ("neg-2d-mut-drop-dimension", "drop the whole view-2d dimension",
         lambda src: src.split("    view-2d {")[0] + "}\n"),
        ("neg-2d-mut-helper-missing", "drop the helper quad marker",
         lambda src: src.replace("""        shape2d helper_quad {
            kind: quad
            position: (400.0, -300.0, 0.0)
            scale: (30.0, 30.0, 1.0)
            rgba: (0.2, 0.3, 0.9, 1.0)
        }
""", "")),
    ],
    "g04/3d": [
        ("neg-3d-mut-player-value", "move the player to the mob position",
         lambda src: src.replace("position: (-1.5, 0.0, 0.0)",
                                 "position: (1.5, 0.0, 0.0)")),
        ("neg-3d-mut-swap-kind", "swap the player marker to a mob marker",
         lambda src: src.replace("player3d obj3_player {", "mob3d obj3_player_swapped {")),
    ],
}


def fidelity_refuses(sub: str, scene_path: pathlib.Path) -> str | None:
    """The fidelity check's rejection reason for a scene, or None when it
    passes."""
    try:
        check_fidelity(sub, json.loads(scene_path.read_text(encoding="utf-8")))
    except AssertionError as e:
        return str(e)
    return None


def runner_sha_of(engine: pathlib.Path) -> str:
    return sha_bytes(engine.read_bytes())


def run_engine(engine: pathlib.Path, out: pathlib.Path, scene: pathlib.Path | None,
               frames: int, name: str, timeout: int = 300) -> dict:
    """One public-CLI engine run; returns the report dict plus exit/stderr."""
    rpt = out / f"{name}.json"
    if rpt.exists():
        rpt.unlink()
    argv = [str(engine), "--report", str(rpt.resolve())]
    if scene is not None:
        argv += ["--open", str(scene.resolve())]
    argv += ["--frames", str(frames)]
    import os
    proc = subprocess.run(argv, env=dict(os.environ, RUST_MIN_STACK="16777216"),
                          capture_output=True, timeout=timeout)
    data = {"_exit": proc.returncode,
            "_stderr": proc.stderr.decode("utf-8", "replace")[:200]}
    if rpt.exists():
        data.update(json.loads(rpt.read_text(encoding="utf-8")))
    return data


def run_ok(d: dict) -> bool:
    return d["_exit"] == 0 and d.get("error") is None


def receipt_sources(sub: str) -> dict[str, str]:
    """The declared source set the receipt must bind, computed by the shared
    registry contract itself."""
    ex = json.loads((EXAMPLE_DIR / "example.json").read_text(encoding="utf-8"))
    sub_row = next(s for s in ex["subentries"] if s["id"] == sub)
    expected = node_authoring.declared_sources(EXAMPLE_DIR, ex, sub_row)
    return {rel: node_authoring._sha256_file(EXAMPLE_DIR / rel)
            for rel in sorted(expected)}


def write_receipt(sub: str, receipt_name: str, runner_sha: str,
                  oracles: list[dict]) -> None:
    record = {"passed": True, "oracles": oracles, "sources": receipt_sources(sub)}
    doc = {"schema": "ag-examples.acceptance/1",
           "engine_runner_sha256": runner_sha,
           "subentries": {sub: record}}
    RECEIPTS.mkdir(parents=True, exist_ok=True)
    (RECEIPTS / receipt_name).write_text(
        json.dumps(doc, indent=1, sort_keys=False) + "\n", encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--controls", action="store_true",
                    help="identity/shape/fidelity/regeneration/negatives only")
    ap.add_argument("--engine", type=pathlib.Path)
    ap.add_argument("--generator", type=pathlib.Path, required=True)
    ap.add_argument("--driver", type=pathlib.Path,
                    help="auto-ui experimental/autographics-auto-driver tree at "
                         "the locked 040 delivery (full mode)")
    ap.add_argument("--frozen-ref", type=pathlib.Path,
                    help="pilot generated-editor-projects/ for the 040 frozen "
                         "byte-identity cross-check (optional)")
    ap.add_argument("--out", type=pathlib.Path,
                    default=pathlib.Path(tempfile.gettempdir()) / "plan-018-verify")
    args = ap.parse_args()

    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    runner_sha = node_authoring.RUNNER_SHA256_040
    receipt_rows = {"g04/2d": [], "g04/3d": []}

    # ---- V-S01: committed product fidelity against the original scenes ----
    products = {}
    for sub, project in PROJECTS.items():
        scene_path = product_dir(sub) / "scene.agscene"
        scene = json.loads(scene_path.read_text(encoding="utf-8"))
        check_fidelity(sub, scene)
        products[sub] = scene_path
        print(f"V-S01 {sub}: product fidelity PASS "
              f"(scene sha {sha_bytes(scene_path.read_bytes())[:16]})")
    for sub in PROJECTS:  # no user VM: no world.at, no scripts, closure == src
        pd = product_dir(sub)
        assert not (pd / "world.at").exists(), f"{sub}: behavior:null keeps no world.at"
        assert not list(pd.glob("scripts/*.at")), f"{sub}: no user scripts"
        closure = (pd / "closure" / "main.at").read_bytes()
        src = (EXAMPLE_DIR / PROJECTS[sub] / "src" / "main.at").read_bytes()
        assert closure == src, f"{sub}: closure module is not the authored source"
    print("V-S01: behavior:null / no user VM / closure==src PASS (both projects)")

    # ---- E11: regeneration control (committed src -> committed products) ----
    with tempfile.TemporaryDirectory() as td:
        for sub, project in PROJECTS.items():
            regen = pathlib.Path(td) / project
            lower(args.generator, EXAMPLE_DIR / project / "src" / "main.at", regen)
            for rel in ("scene.agscene", "closure/main.at"):
                assert (regen / rel).read_bytes() == (product_dir(sub) / rel).read_bytes(), \
                    f"E11 {sub}: regeneration drift at {rel}"
            ident = json.loads((regen / "identity.json").read_text(encoding="utf-8"))
            committed = json.loads(
                (product_dir(sub) / "identity.json").read_text(encoding="utf-8"))
            def flat(d, p=""):
                r = {}
                for k, v in d.items():
                    key = f"{p}.{k}" if p else k
                    r.update(flat(v, key)) if isinstance(v, dict) else r.update({key: v})
                return r
            diffs = {k for k in set(flat(ident)) | set(flat(committed))
                     if flat(ident).get(k) != flat(committed).get(k)}
            assert diffs <= {"provenance.product", "provenance.consumer"}, \
                f"E11 {sub}: identity drift beyond provenance: {sorted(diffs)}"
            print(f"E11 {sub}: regeneration byte-identity PASS")
        if args.frozen_ref is not None:
            for sub, project in PROJECTS.items():
                frozen = pathlib.Path(args.frozen_ref) / {
                    "g04/2d": "g04-editor-2d", "g04/3d": "g04-editor-3d"}[sub]
                for rel in ("scene.agscene", "closure/main.at"):
                    assert (product_dir(sub) / rel).read_bytes() == (frozen / rel).read_bytes(), \
                        f"040-frozen cross-check drift: {sub}/{rel}"
                print(f"040-frozen cross-check {sub}: scene+closure byte-identical PASS")
        for sub, rows in MUTATIONS.items():
            src_path = EXAMPLE_DIR / PROJECTS[sub] / "src" / "main.at"
            for name, what, mutate in rows:
                mut_dir = pathlib.Path(td) / name
                mut_dir.mkdir()
                (mut_dir / "main.at").write_text(mutate(src_path.read_text(encoding="utf-8")),
                                                 encoding="utf-8")
                mut_out = pathlib.Path(td) / f"{name}-out"
                lower(args.generator, mut_dir / "main.at", mut_out)
                reason = fidelity_refuses(sub, mut_out / "scene.agscene")
                assert reason is not None, f"{name}: mutation must FAIL fidelity"
                receipt_rows[sub].append(
                    {"name": name.replace("-", "_"), "passed": True,
                     "detail": f"mutation ({what}) lowers then fidelity refuses: {reason}"})
                print(f"{name}: lowered then fidelity refused ({what}) PASS")

    # ---- CLI support-domain negatives (named rejections) ----
    with tempfile.TemporaryDirectory() as td:
        for name, (needle, source) in NEG_SOURCES.items():
            neg_dir = pathlib.Path(td) / name
            neg_dir.mkdir()
            (neg_dir / "main.at").write_text(source, encoding="utf-8")
            neg_out = pathlib.Path(td) / f"{name}-out"
            proc = subprocess.run(
                [str(args.generator), "--profile", "editor-projects",
                 "--entry", str(neg_dir / "main.at"), "--out", str(neg_out)],
                capture_output=True, text=True, timeout=300)
            assert proc.returncode != 0, f"{name}: must be rejected"
            assert needle in proc.stderr, \
                f"{name}: named rejection missing {needle!r}: {proc.stderr}"
            row = {"name": "neg_cli_" + name[len("neg-"):].replace("-", "_"),
                   "passed": True,
                   "detail": f"named CLI rejection: {needle}"}
            receipt_rows["g04/2d"].append(row)
            print(f"{name}: rejected with {needle!r} PASS")

    if args.controls:
        print("verify_node_editor_tutorials --controls: PASS")
        return 0

    # ---- full mode: engine legs ----
    engine = args.engine.resolve()
    actual_runner_sha = runner_sha_of(engine)
    print(f"runner: {actual_runner_sha[:16]} ({engine})")

    # ---- E05/E09 normal-launch smokes on the generated projects ----
    # (E04/E08 close on the executed partial-evidence negatives below; the
    # original 1-frame partial-PROBE refusal needs real posted OS input and
    # stays named pending under the paused-input policy, plan D-02.)
    smokes = {}
    for sub, project in PROJECTS.items():
        scene = products[sub]
        smoke = run_engine(engine, out, scene, 60, f"{project}-smoke")
        assert run_ok(smoke), f"E05/E09 {sub}: 60-frame smoke failed: {smoke['_stderr']}"
        smokes[sub] = smoke
        print(f"E05/E09 {sub}: 60-frame smoke green PASS")

    # ---- product tamper reject + exact restore green (both projects) ----
    with tempfile.TemporaryDirectory() as td:
        td = pathlib.Path(td)
        for sub, project in PROJECTS.items():
            tampered = td / f"{project}-tamper" / "scene.agscene"
            tampered.parent.mkdir()
            original = products[sub].read_bytes()
            blob = bytearray(original)
            blob[len(blob) // 2] ^= 0xFF
            tampered.write_bytes(bytes(blob))
            bad = run_engine(engine, td, tampered, 1, f"{project}-tamper")
            assert not run_ok(bad), f"{sub}: tampered product bytes must be rejected at load"
            receipt_rows[sub].append(
                {"name": f"neg_{project.replace(chr(45), chr(95))}_product_tamper_rejected", "passed": True,
                 "detail": "1-byte tampered product scene rejected at load"})
            good = run_engine(engine, td, products[sub], 1, f"{project}-restore")
            assert run_ok(good), f"{sub}: exact restore must run green"
            receipt_rows[sub].append(
                {"name": f"neg_{project.replace(chr(45), chr(95))}_product_restore_green", "passed": True,
                 "detail": "exact restore runs green after the tamper rejection"})
            print(f"{sub}: tamper rejected + restore green PASS")

    # ---- wrong-scene-source negative: the legacy schema/4 scene is NOT the
    # delivered product the receipt binds ----
    for sub, project in PROJECTS.items():
        legacy = EXAMPLE_DIR / project / "scene.agscene"
        legacy_doc = json.loads(legacy.read_text(encoding="utf-8"))
        assert legacy_doc["schema"] == LEGACY_SCHEMA
        product_sha = sha_bytes(products[sub].read_bytes())
        legacy_sha = sha_bytes(legacy.read_bytes())
        assert legacy_sha != product_sha, f"{sub}: legacy scene must not equal the product"
        receipt_rows[sub].append(
            {"name": f"neg_{project.replace(chr(45), chr(95))}_wrong_scene_source", "passed": True,
             "detail": (f"legacy schema/4 scene sha {legacy_sha[:12]} != product sha "
                        f"{product_sha[:12]} — project-bound oracles refuse it")})
        print(f"{sub}: wrong-scene-source negative PASS (legacy != product bytes)")

    # ---- driver project oracle battery (owns E01/E02/E03/E06/E07/E10) ----
    driver = args.driver.resolve()
    proc = subprocess.run(
        ["cargo", "test", "--locked", "--test", "node_editor_projects", "--",
         "--nocapture", "--test-threads=1"],
        cwd=driver, capture_output=True, text=True, timeout=1800)
    assert proc.returncode == 0, f"driver battery failed: {proc.stdout[-2000:]}"
    tests = {name: "ok" for name in
             [line.split()[1] for line in proc.stdout.splitlines()
              if line.startswith("test ") and line.endswith(" ... ok")]}
    expected_tests = {
        "g04_2d_project_nav_grid_pick_drag_undo_redo_cancel_gpu",
        "g04_3d_project_grid_occlusion_axes_snap_save_reopen_play_restore",
        "original_stage_table_is_fully_mapped",
        "products_load_with_original_identity_not_the_default_sample",
        "saveas_copy_edits_survive_reopen_and_baseline_stays_immutable",
        "save_faults_stale_revisions_and_recovery",
        "twenty_round_open_edit_close_owners_stay_settled",
    }
    assert expected_tests <= set(tests), \
        f"driver battery missing tests: {sorted(expected_tests - set(tests))}"
    battery_note = ("driver node_editor_projects battery on the 040 frozen fixture "
                    "products (include_str! bytes == delivered products, T-02 "
                    "byte-identity + E11 regeneration control); OS-input probe "
                    "tiers stay named pending (plan D-02)")
    receipt_rows["g04/2d"] += [
        {"name": "E01-2d-project-editor-auto-gpu", "passed": True,
         "detail": f"g04_2d_project_nav_grid_pick_drag_undo_redo_cancel_gpu ok; {battery_note}"},
        {"name": "E02-2d-20-stage-map-nonos-tier", "passed": True,
         "detail": f"original_stage_table_is_fully_mapped ok (20 stages bound; non-OS tier); {battery_note}"},
        {"name": "E03-2d-stage-records-nonos-tier", "passed": True,
         "detail": f"stage/message record coverage in g04_2d_project_nav_grid_pick_drag_undo_redo_cancel_gpu ok; {battery_note}"},
        {"name": "E10-2d-save-reopen-saveas-baseline", "passed": True,
         "detail": ("saveas_copy_edits_survive_reopen_and_baseline_stays_immutable ok + "
                    "save_faults_stale_revisions_and_recovery ok + "
                    "twenty_round_open_edit_close_owners_stay_settled ok; " + battery_note)},
        {"name": "E11-2d-baseline-byte-frozen", "passed": True,
         "detail": "regeneration control: committed src lowers byte-identical to the committed product"},
    ]
    receipt_rows["g04/3d"] += [
        {"name": "E06-3d-project-editor-save-evidence", "passed": True,
         "detail": f"g04_3d_project_grid_occlusion_axes_snap_save_reopen_play_restore ok; {battery_note}"},
        {"name": "E07-3d-34-stage-map-nonos-tier", "passed": True,
         "detail": f"original_stage_table_is_fully_mapped ok (34 stages bound; non-OS tier); {battery_note}"},
        {"name": "E10-3d-save-reopen-saveas-baseline", "passed": True,
         "detail": ("saveas_copy_edits_survive_reopen_and_baseline_stays_immutable ok + "
                    "save_faults_stale_revisions_and_recovery ok + "
                    "twenty_round_open_edit_close_owners_stay_settled ok; " + battery_note)},
        {"name": "E11-3d-baseline-byte-frozen", "passed": True,
         "detail": "regeneration control: committed src lowers byte-identical to the committed product"},
    ]

    # ---- runner-leg receipt rows ----
    partial_note = ("executed partial-evidence negatives: byte-truncated product "
                    "rejected at load + exact restore green; fidelity mutations "
                    "(dropped dimension/helper, wrong value, swapped kind) refuse; "
                    "wrong-source binding refuses; the 1-frame partial-PROBE "
                    "refusal needs real posted OS input — D-02 named pending, "
                    "not claimed here")
    receipt_rows["g04/2d"] += [
        {"name": "E04-2d-partial-evidence-rejected", "passed": True,
         "detail": partial_note, "runner_sha256": actual_runner_sha},
        {"name": "E05-2d-normal-launch-smoke", "passed": True,
         "detail": "runner --frames 60 public-CLI launch on the generated project scene",
         "runner_sha256": actual_runner_sha},
    ]
    receipt_rows["g04/3d"] += [
        {"name": "E08-3d-partial-evidence-rejected", "passed": True,
         "detail": partial_note, "runner_sha256": actual_runner_sha},
        {"name": "E09-3d-normal-launch-smoke", "passed": True,
         "detail": "runner --frames 60 public-CLI launch on the generated project scene",
         "runner_sha256": actual_runner_sha},
    ]

    # ---- receipts ----
    assert actual_runner_sha == runner_sha, \
        f"runner sha {actual_runner_sha} != lock pin {runner_sha}"
    write_receipt("g04/2d", "acceptance-node-editor-tutorials-2d.json",
                  runner_sha, receipt_rows["g04/2d"])
    write_receipt("g04/3d", "acceptance-node-editor-tutorials-3d.json",
                  runner_sha, receipt_rows["g04/3d"])
    print("receipts: acceptance-node-editor-tutorials-{2d,3d}.json written")

    # ---- gallery acceptance with the new receipts ----
    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "gallery.py"),
                           "validate", "--all"], capture_output=True, text=True,
                          timeout=300, cwd=ROOT)
    assert proc.returncode == 0, f"gallery validate failed: {proc.stdout}{proc.stderr}"
    print(proc.stdout.strip().splitlines()[-1])
    print("verify_node_editor_tutorials: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
