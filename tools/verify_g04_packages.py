#!/usr/bin/env python3
"""PLAN-018 G04 single-package A→B validation: the migrated editor-projects
chains (g04/2d + g04/3d) run their declared variant from an extracted package
at two different locations, the package survives relocation, cold
regeneration from the shipped closure/ alone is byte-identical (scene +
closure; identity.json differs only in the out-dir-derived provenance
strings, the shipped g05 precedent shape), bad parts are refused and exactly
repaired, wrong engines are refused bidirectionally, undeclared variants are
refused, a real user-copy edit save survives close/reopen AND relocation
(editor Host + Storage through the locked driver tree), the legacy schema/4
scenes, the root lock, every other entry's lock and the historical receipt
are fingerprint-checked byte-for-byte, and the shipped standalone verifier
re-runs green from B.

Named limitations (2026-11-04):
- D-02: the original 20/34-phase real-OS posted-input probe tiers stay under
  the paused-input policy; this tool never runs or claims them.
- AG009 D-03: the exact legacy runner pinned by engine-lock.json (498ce814…)
  does not exist on this machine, so the legacy scenes get
  identity/fingerprint checks only — never a claimed legacy Run.

Usage:
  python tools/verify_g04_packages.py --engine <040 runner>
      --engine-wrong <any non-pinned binary>
      --engine-root <dir with autographics-auto-driver/ + autographics-prototype/>
      --generator <fixed plan040 node2d-lower> [--out DIR] [--keep]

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

SLUG = "g04-editor"

EDIT_SAVE_MOVE_RS = r"""//! PLAN-018 package leg: a real user-copy edit survives save, close, reopen
//! AND relocation. Driven through the locked driver tree's Host/Storage on
//! the packaged product files (no producer checkout, no fixture shortcut).
use autographics_auto_driver::authoring::{
    assets::Registry,
    document::*,
    host::Host,
    session::{Edit, Editor},
    storage::{Fault, Storage},
};
use serde_json::json;

fn load(scene: &std::path::Path) -> Host {
    let (doc, registry, code, _) =
        Storage::load_project(scene, &Registry::new()).expect("load editor project");
    assert!(code.is_none(), "editor projects carry no behavior payload");
    Host::with_assets(doc, registry).expect("host")
}

fn circle_translation(h: &Host) -> [f32; 3] {
    h.editor
        .document
        .objects
        .iter()
        .find(|o| o.name == "obj1_circle")
        .expect("obj1_circle present")
        .translation
}

#[test]
fn package_edit_save_move_reopen() {
    let root = std::path::PathBuf::from(std::env::var("G04_PACKAGE_B").expect("G04_PACKAGE_B"));
    let scene3 = root.join("examples/g04-editor/g04-3d/generated/editor-projects/scene.agscene");
    let work = root.join("target/g04-package-edit");
    let _ = std::fs::remove_dir_all(&work);
    std::fs::create_dir_all(&work).expect("work dir");
    let proj = work.join("proj");
    std::fs::create_dir_all(&proj).expect("proj dir");
    std::fs::copy(&scene3, proj.join("scene.agscene")).expect("copy product scene");
    let baseline = std::fs::read(proj.join("scene.agscene")).expect("baseline bytes");

    let mut h = load(&proj.join("scene.agscene"));
    h.frame(None).expect("frame");
    assert_eq!(circle_translation(&h), [-55.0, 0.0, 0.0], "product value");

    // Real editor edit on obj1_circle (original id 1).
    let circle = h
        .editor
        .document
        .objects
        .iter()
        .find(|o| o.name == "obj1_circle")
        .expect("circle")
        .clone();
    h.editor.select(Some(circle.id)).expect("select");
    let mut moved = circle.clone();
    moved.translation = [-40.0, 6.0, 0.0];
    h.editor
        .begin(h.editor.stamp, Edit::Replace(moved))
        .expect("edit");
    h.settle().expect("settle");

    // Clean save into an independent user copy; the opened baseline file
    // stays byte-identical.
    let mut storage = Storage::default();
    let user_copy = work.join("user-copy");
    std::fs::create_dir_all(&user_copy).expect("user copy dir");
    let copy_scene = user_copy.join("scene.agscene");
    storage
        .save(&mut h.editor, &copy_scene, Fault::None)
        .expect("clean save");
    assert_eq!(
        std::fs::read(proj.join("scene.agscene")).expect("baseline after save"),
        baseline,
        "Save must not touch the opened baseline file"
    );

    // Close and reopen the COPY at its own root: the edit survives.
    h.dispatch(
        &json!({"epoch":h.editor.stamp.epoch,"revision":h.editor.stamp.revision,
                "action":"open","payload":json!(copy_scene.to_string_lossy())})
            .to_string(),
    )
    .expect("open copy");
    h.settle().expect("settle");
    assert_eq!(
        circle_translation(&h),
        [-40.0, 6.0, 0.0],
        "edit survives close/reopen"
    );

    // Relocate the user copy to a different path (B-side move) and reopen
    // from the new root: the edit still survives.
    let relocated = work.join("relocated");
    std::fs::create_dir_all(&relocated).expect("reloc dir");
    std::fs::rename(&user_copy, relocated.join("user-copy")).expect("relocate");
    let mut h2 = load(&relocated.join("user-copy").join("scene.agscene"));
    h2.frame(None).expect("frame");
    assert_eq!(
        circle_translation(&h2),
        [-40.0, 6.0, 0.0],
        "edit survives relocation"
    );
    assert_ne!(
        h2.editor.document.document_id,
        Document::sample().document_id,
        "reopened copy is the project, not the sample"
    );
}
"""


def run(cmd: list, timeout: int = 600, env: dict | None = None) -> subprocess.CompletedProcess:
    merged = dict(os.environ, RUST_MIN_STACK="33554432")
    if env:
        merged.update(env)
    return subprocess.run([str(c) for c in cmd], env=merged, capture_output=True,
                          timeout=timeout)


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(repo: Path, engine: Path, engine_wrong: Path, engine_root: Path,
           generator: Path, out: Path) -> tuple[bool, list[str]]:
    ok = True
    failures: list[str] = []

    def fail(msg: str) -> None:
        nonlocal ok
        ok = False
        failures.append(msg)
        print("FAIL " + msg)

    def note(msg: str) -> None:
        print("PASS " + msg)

    out.mkdir(parents=True, exist_ok=True)
    base = out / "ab"
    if base.exists():
        shutil.rmtree(base)
    base.mkdir(parents=True)

    # 1) package from the source tree.
    zip_path = out / "g04.zip"
    zip_path.unlink(missing_ok=True)
    rc = gallery.cmd_package(repo, gallery.SimpleNamespace(gid="g04", output=str(zip_path)))
    if rc != 0:
        fail(f"package g04 failed rc={rc}")
        return ok, failures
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
        must = [
            "engine-locks/auto-ui-040.json",
            "previews/g04-editor/acceptance-node-editor-tutorials-2d.json",
            "previews/g04-editor/acceptance-node-editor-tutorials-3d.json",
            "previews/g04-editor/acceptance.json",
            "tools/verify_node_editor_tutorials.py",
            "tools/gallery_node_authoring.py",
            "tests/test_node_editor_tutorials.py",
            "checks/node_editor_tutorials/README.md",
            "examples/g04-editor/README.md",
            "examples/g04-editor/example.json",
            "examples/g04-editor/g04-2d/README-node-editor.md",
            "examples/g04-editor/g04-2d/src/main.at",
            "examples/g04-editor/g04-2d/scene.agscene",
            "examples/g04-editor/g04-2d/generated/editor-projects/scene.agscene",
            "examples/g04-editor/g04-2d/generated/editor-projects/identity.json",
            "examples/g04-editor/g04-2d/generated/editor-projects/closure/main.at",
            "examples/g04-editor/g04-3d/README-node-editor.md",
            "examples/g04-editor/g04-3d/src/main.at",
            "examples/g04-editor/g04-3d/scene.agscene",
            "examples/g04-editor/g04-3d/generated/editor-projects/scene.agscene",
            "examples/g04-editor/g04-3d/generated/editor-projects/identity.json",
            "examples/g04-editor/g04-3d/generated/editor-projects/closure/main.at",
        ]
        missing = [m for m in must if m not in listed]
        if missing:
            fail(f"package missing editor-projects files: {missing}")
    if ok:
        note(f"manifest: {len(listed)} files, hashes match, no escapes, "
             f"both editor-projects chains present")

    # 3) extract to A and validate standalone.
    a = base / "location-a" / "g04"
    a.parent.mkdir(parents=True)
    with zipfile.ZipFile(zip_path) as zf:
        zf.extractall(a)
    v = run([sys.executable, a / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"A validate failed: {v.stderr.decode()[:300]}")
    else:
        note("A: validate --all PASS (both editor-projects subentries, split receipts)")

    # 4) fingerprints: the legacy schema/4 scenes, the root lock, every other
    #    entry's lock, the catalog and the historical receipt stay
    #    byte-identical to the repo.
    def fingerprints(root: Path) -> dict[str, str]:
        marks = {}
        ex = root / "examples" / SLUG
        marks["g04-2d/scene.agscene"] = sha256_file(ex / "g04-2d" / "scene.agscene")
        marks["g04-3d/scene.agscene"] = sha256_file(ex / "g04-3d" / "scene.agscene")
        marks["engine-lock.json"] = sha256_file(root / "engine-lock.json")
        marks["previews/g04-editor/acceptance.json"] = sha256_file(
            root / "previews" / SLUG / "acceptance.json")
        for p in sorted((root / "engine-locks").glob("*.json")):
            if p.name != "auto-ui-040.json":
                marks[f"engine-locks/{p.name}"] = sha256_file(p)
        return marks

    marks_a = fingerprints(a)
    repo_marks = fingerprints(repo)
    drift = {k: (v, repo_marks[k]) for k, v in marks_a.items() if repo_marks.get(k) != v}
    if drift:
        fail(f"frozen content drift in package: {sorted(drift)[:3]}")
    else:
        other_locks = sum(1 for k in marks_a if k.startswith("engine-locks/"))
        note(f"legacy+frozen: both schema/4 scenes + root lock + {other_locks} package-carried "
             f"other locks + historical receipt ({len(marks_a)} fingerprints) byte-identical "
             "to the repo (the package ships its own filtered catalog and only the 040 "
             "chain lock by PLAN-880; exact legacy runner absent per AG009 D-03, no legacy "
             "Run claimed)")

    # 5) real launches from A (both subentries, pinned runner, report bound).
    def launch(root: Path, label: str, sub: str) -> None:
        rpt = out / f"{label}-report.json"
        cmd = [sys.executable, root / "tools" / "gallery.py", "launch", sub,
               "--engine", engine, "--frames", "30", "--timeout", "180",
               "--report", str(rpt)]
        r = run(cmd, timeout=600)
        if r.returncode != 0:
            fail(f"{label}: launch failed: {r.stderr.decode()[-300:]}")
            return
        report = json.loads(rpt.read_text(encoding="utf-8"))
        if report.get("error") is not None or report.get("frames") != 30:
            fail(f"{label}: report did not complete cleanly: {report.get('error')}")
            return
        if report.get("runner_sha256") != sha256_file(engine):
            fail(f"{label}: report runner identity mismatch")
            return
        note(f"{label}: {sub} real launch 30 frames, report bound to the pinned runner")

    launch(a, "A", "g04/2d")
    launch(a, "A", "g04/3d")

    # 6) relocate to a different path; everything must hold from B.
    b_parent = base / "deeper" / "location-b"
    b_parent.mkdir(parents=True)
    b = b_parent / "g04-moved"
    shutil.move(str(a), str(b))
    v = run([sys.executable, b / "tools" / "gallery.py", "validate", "--all"])
    if v.returncode != 0:
        fail(f"B validate failed: {v.stderr.decode()[:300]}")
    else:
        note("B: validate --all PASS after relocation")
    if fingerprints(b) != marks_a:
        fail("relocation drifted frozen fingerprints")
    launch(b, "B", "g04/2d")
    launch(b, "B", "g04/3d")

    # 7) cold regeneration from the shipped closure/ alone (fixed plan040
    #    generator): scene + closure regenerate byte-identically; identity.json
    #    differs only in the out-dir-derived provenance strings.
    for project in ("g04-2d", "g04-3d"):
        regen = out / f"regen-closure-only-{project}"
        r = run([generator, "--profile", "editor-projects", "--entry",
                 str(b / "examples" / SLUG / project / "generated" / "editor-projects"
                     / "closure" / "main.at"),
                 "--out", str(regen)], timeout=1800)
        if r.returncode != 0:
            fail(f"cold regen {project} failed: {r.stderr.decode()[-300:]}")
            continue
        drifted = []
        for name in ("scene.agscene", "closure/main.at"):
            if (regen / name).read_bytes() != (
                    b / "examples" / SLUG / project / "generated" / "editor-projects"
                    / name).read_bytes():
                drifted.append(name)
        try:
            def flat(d, p=""):
                r2 = {}
                for k, v2 in d.items():
                    key = f"{p}.{k}" if p else k
                    if isinstance(v2, dict):
                        r2.update(flat(v2, key))
                    else:
                        r2[key] = v2
                return r2
            ident_fresh = flat(json.loads((regen / "identity.json").read_text(encoding="utf-8")))
            ident_ship = flat(json.loads(
                (b / "examples" / SLUG / project / "generated" / "editor-projects"
                 / "identity.json").read_text(encoding="utf-8")))
            diffs = {k for k in set(ident_fresh) | set(ident_ship)
                     if ident_fresh.get(k) != ident_ship.get(k)}
            if not diffs <= {"provenance.product", "provenance.consumer"}:
                drifted.append(f"identity:{sorted(diffs)}")
        except Exception as e:  # noqa: BLE001
            drifted.append(f"identity unreadable: {e}")
        if drifted:
            fail(f"cold regen {project} drift: {drifted}")
        else:
            note(f"cold regen: closure/ alone regenerates the shipped {project} "
                 "product byte-identically (profile editor-projects, plan040 generator)")

    # 8) bad-part negatives (refuse -> exact repair -> accept again).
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
            note(f"bad part refused + repaired: {rel.relative_to(b)}")

    flip = lambda data: bytes([data[0] ^ 0x01]) + data[1:]  # noqa: E731
    tamper_and_repair(b / "examples" / SLUG / "g04-2d" / "src" / "main.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g04-2d" / "generated" / "editor-projects"
                      / "scene.agscene", flip)
    tamper_and_repair(b / "examples" / SLUG / "g04-3d" / "generated" / "editor-projects"
                      / "closure" / "main.at", flip)
    tamper_and_repair(b / "examples" / SLUG / "g04-3d" / "generated" / "editor-projects"
                      / "identity.json", flip)
    tamper_and_repair(b / "previews" / SLUG / "acceptance-node-editor-tutorials-3d.json", flip)

    def tamper_lock_runner(data: bytes, marker: bytes) -> bytes:
        i = data.find(marker)
        if i < 0:
            return flip(data)
        j = i + len(marker)
        return data[:j] + bytes([data[j] ^ 0x01]) + data[j + 1:]

    tamper_and_repair(b / "engine-locks" / "auto-ui-040.json",
                      lambda d: tamper_lock_runner(d, b'"sha256": "a8609f11'))

    # 9) wrong-engine refusals (bidirectional) + undeclared variant refusals.
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g05/2d",
             "--engine", engine, "--timeout", "5"])
    if r.returncode == 0:
        fail("040 runner accepted on the frozen 021 g05/2d lock")
    else:
        note("refused: 040 runner on frozen 021 g05/2d (report runner identity != lock pin)")
    r = run([sys.executable, b / "tools" / "gallery.py", "launch", "g04/2d",
             "--engine", engine_wrong, "--timeout", "5"])
    if r.returncode == 0:
        fail("out-of-pin binary accepted on the 040 g04/2d lock")
    else:
        note("refused: out-of-pin binary on 040 g04/2d")
    for sub in ("g04/2d", "g04/3d"):
        r = run([sys.executable, b / "tools" / "gallery.py", "launch", sub,
                 "--engine", engine, "--variant", "not-declared", "--timeout", "5"])
        if r.returncode == 0:
            fail(f"undeclared variant accepted on {sub}")
        else:
            note(f"refused: undeclared variant on {sub}")

    # 10) the real edit-save-move-reopen leg through the locked driver tree:
    #     a user copy edited from B's products survives close/reopen AND a
    #     filesystem relocation.
    ws = out / "ws-edit-save-move"
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "tests").mkdir(parents=True)
    (ws / "Cargo.toml").write_text(
        '[package]\nname = "g04-editor-projects-package-check"\nversion = "0.1.0"\n'
        'edition = "2021"\n\n[dependencies]\nautographics-auto-driver = { path = '
        + repr(str(engine_root / "autographics-auto-driver")) + ' }\nserde_json = "1"\n\n'
        '[profile.dev]\ndebug = 0\n', encoding="utf-8")
    (ws / "tests" / "edit_save_move.rs").write_text(EDIT_SAVE_MOVE_RS, encoding="utf-8")
    lock = run(["cargo", "generate-lockfile", "--offline", "--manifest-path",
                str(ws / "Cargo.toml")], timeout=300)
    if lock.returncode != 0:
        fail(f"edit-save-move ws lockfile failed: {lock.stderr.decode()[-200:]}")
    else:
        test = run(["cargo", "test", "--locked", "--offline", "--manifest-path",
                    str(ws / "Cargo.toml"), "--", "--test-threads=1"], timeout=3600,
                   env={"G04_PACKAGE_B": str(b),
                        "CARGO_TARGET_DIR": str(out / "target-edit-save-move")})
        if test.returncode != 0:
            fail(f"edit-save-move leg failed: {test.stdout.decode()[-500:]}")
        else:
            note("edit-save-move: user-copy edit survives save/close/reopen AND "
                 "relocation (Host+Storage through the locked driver tree, B products)")

    # 11) the shipped standalone verifier re-runs green from B (no-engine
    #     subset: fidelity, regeneration, negatives against the relocated tree).
    v = run([sys.executable, b / "tools" / "verify_node_editor_tutorials.py",
             "--controls", "--generator", generator,
             "--out", str(out / "b-verify-controls")], timeout=1800)
    if v.returncode != 0:
        fail(f"standalone verifier from B failed: {v.stdout.decode()[-400:]}")
    else:
        note("standalone verifier --controls from B: PASS (fidelity/regeneration/"
             "negatives on the relocated tree)")

    if ok:
        print("PASS verify_g04_packages: A→B editor-projects package, both real "
              "launches at both locations, closure-only cold regen byte-identical, "
              "bad parts refused + repaired, wrong engines and undeclared variants "
              "refused, edit-save-move-reopen green, shipped verifier re-runs from B "
              "(legacy scenes fingerprint-only per AG009 D-03; OS probe tiers D-02)")
    else:
        print("FAIL verify_g04_packages:")
        for f in failures:
            print(" -", f)
    return ok, failures


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--engine", required=True, help="auto-ui-040 runner binary (pinned)")
    ap.add_argument("--engine-wrong", required=True,
                    help="any non-pinned binary (negative control for the 040 lock)")
    ap.add_argument("--engine-root", required=True,
                    help="directory containing autographics-auto-driver/ and autographics-prototype/")
    ap.add_argument("--generator", required=True, help="fixed plan040 node2d-lower binary")
    ap.add_argument("--out", default=None, help="evidence dir (default out/g04-packages)")
    ap.add_argument("--repo", default=str(REPO), help="source repo to package (default: this checkout)")
    args = ap.parse_args()
    engine = Path(args.engine).resolve()
    engine_wrong = Path(args.engine_wrong).resolve()
    engine_root = Path(args.engine_root).resolve()
    generator = Path(args.generator).resolve()
    repo = Path(args.repo).resolve()
    for name, blob in (("--engine", engine), ("--engine-wrong", engine_wrong),
                       ("--generator", generator)):
        if not blob.is_file():
            print(f"{name} missing: {blob}", file=sys.stderr)
            return 2
    if not (engine_root / "autographics-auto-driver").is_dir() or \
            not (engine_root / "autographics-prototype").is_dir():
        print(f"--engine-root must contain both workspaces: {engine_root}", file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out else repo / "out" / "g04-packages"
    ok, failures = verify(repo, engine, engine_wrong, engine_root, generator, out)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
