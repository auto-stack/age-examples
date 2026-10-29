#!/usr/bin/env python3
"""PLAN-877 gallery tool for the ag-examples repository.

Subcommands:
  list                       print the catalog (logical IDs x subentries)
  validate --all             structural/identity/provenance validation
  catalog --output DIR       static catalog.json + index.html from the same metadata
  launch <id> --engine PATH  run one subentry with the pinned public CLI
  package <gid> --output ZIP self-contained single-example archive

Python standard library only. The engine binary is never bundled here; users
pass it explicitly with --engine and its SHA-256 must match engine-lock.json.
Normal launches use only the public authoring CLI (--open / --behavior /
--behavior-api / --frames / --report); probe flags are acceptance-side and are
never emitted by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

ENGINE_LOCK = "engine-lock.json"
ROOT_LOCK = "engine-lock.json"  # the legacy global lock (g01..g06 keep pointing here)
CATALOG = "catalog/index.json"
VALID_SCENES = {"autographics.scene/2", "autographics.scene/3", "autographics.scene/4"}
VALID_APIS = {"v1", "v2", "v3", "v4", "v5", "character", "character3d", "camera2d", "camera3d",
              "triggers2d", "triggers3d"}
VALID_STATUS = {"ready", "blocked", "research"}
EXAMPLE_KEYS = {"id", "slug", "title", "category", "capabilities", "engine", "subentries", "source_of_truth"}
SUBENTRY_KEYS = {"id", "project", "scene", "status", "behavior", "launch", "notes", "variants"}
BEHAVIOR_KEYS = {"script", "api"}


class GalleryError(Exception):
    """Validation or usage failure with a user-facing message."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_regular(path: Path) -> bool:
    """A real file: no symlink, no junction, no reparse point."""
    if path.is_symlink():
        return False
    try:
        st = path.stat()
    except OSError:
        return False
    # FILE_ATTRIBUTE_REPARSE_POINT = 0x400 (junctions/symlinks on Windows)
    return not (st.st_file_attributes & 0x400) if hasattr(st, "st_file_attributes") else True


def check_relative(example_dir: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise GalleryError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise GalleryError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise GalleryError(f"{what}: escaping path rejected: {rel}")
    resolved = (example_dir / norm).resolve()
    root = example_dir.resolve()
    if root not in resolved.parents and resolved != root:
        raise GalleryError(f"{what}: path escapes the example directory: {rel}")
    return example_dir / norm


# ---------------------------------------------------------------- loading

def check_root_relative(root: Path, rel: str, what: str) -> Path:
    """A controlled repo-root-relative regular-file path (lock selection)."""
    if not isinstance(rel, str) or not rel:
        raise GalleryError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise GalleryError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise GalleryError(f"{what}: escaping path rejected: {rel}")
    resolved = (root / norm).resolve()
    root_resolved = root.resolve()
    if root_resolved not in resolved.parents and resolved != root_resolved:
        raise GalleryError(f"{what}: path escapes the repository root: {rel}")
    return root / norm


def _validate_lock_data(data: dict, label: str) -> None:
    if data.get("schema") != "ag-examples.engine-lock/1":
        raise GalleryError(f"{label}: unknown schema {data.get('schema')!r}")
    for section in ("engine", "platform", "runner"):
        if not isinstance(data.get(section), dict):
            raise GalleryError(f"{label}: missing {section} section")
    commit = data["engine"].get("commit", "")
    if not (isinstance(commit, str) and len(commit) == 40):
        raise GalleryError(f"{label}: engine.commit must be a 40-hex commit")
    for lock, blob in data["engine"].get("workspace_locks", {}).items():
        if not (isinstance(blob, str) and len(blob) == 40):
            raise GalleryError(f"{label}: workspace lock {lock} must be a 40-hex blob")
    runner_sha = data["runner"].get("sha256", "")
    if not (isinstance(runner_sha, str) and len(runner_sha) == 64):
        raise GalleryError(f"{label}: runner.sha256 must be 64-hex")
    identity = data.get("identity")
    if identity is not None:
        if not isinstance(identity, dict) or not isinstance(identity.get("manifest"), str):
            raise GalleryError(f"{label}: identity section must carry a manifest path")
        digest = identity.get("sha256", "")
        if not (isinstance(digest, str) and len(digest) == 64):
            raise GalleryError(f"{label}: identity.sha256 must be 64-hex")


def load_engine_lock(root: Path) -> dict:
    return load_engine_lock_at(root, ENGINE_LOCK, "engine-lock")


def load_engine_lock_at(root: Path, rel: str, owner: str) -> dict:
    """Load one engine lock selected by an example (`engine.lock` field)."""
    path = check_root_relative(root, rel, f"{owner} engine lock")
    if not is_regular(path):
        raise GalleryError(f"{owner} engine lock: missing or not a regular file: {rel}")
    data = load_json(path, rel)
    _validate_lock_data(data, rel)
    return data


def lock_for_example(root: Path, ex: dict) -> dict:
    return load_engine_lock_at(root, ex["engine"]["lock"], ex["slug"])


def load_json(path: Path, what: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise GalleryError(f"{what}: file missing: {path}") from e
    except json.JSONDecodeError as e:
        raise GalleryError(f"{what}: invalid JSON: {e}") from e


def load_catalog(root: Path) -> dict:
    path = root / CATALOG
    if not is_regular(path):
        raise GalleryError(f"{CATALOG}: missing or not a regular file")
    data = load_json(path, CATALOG)
    if data.get("schema") != "ag-examples.catalog/1":
        raise GalleryError(f"{CATALOG}: unknown schema {data.get('schema')!r}")
    ids = [row["id"] for row in data.get("logical_ids", [])]
    if len(ids) != len(set(ids)):
        raise GalleryError(f"{CATALOG}: duplicate logical id")
    subs = [row["id"] for row in data.get("subentries", [])]
    if len(subs) != len(set(subs)):
        raise GalleryError(f"{CATALOG}: duplicate subentry id")
    for sid in subs:
        if sid.split("/")[0] not in ids:
            raise GalleryError(f"{CATALOG}: subentry {sid} has no logical id")
    return data


def load_examples(root: Path, catalog: dict) -> list[dict]:
    """Load every example, resolving each one's selected engine lock (PLAN-880
    per-item lock routing: g01..g06 keep the root lock, newer items name their
    own engine-locks/<pin>.json)."""
    examples_dir = root / "examples"
    if not examples_dir.is_dir():
        raise GalleryError("examples/ directory missing")
    found = {}
    for example_dir in sorted(examples_dir.iterdir()):
        meta_path = example_dir / "example.json"
        if not example_dir.is_dir():
            raise GalleryError(f"examples/: unexpected file {example_dir.name}")
        if not is_regular(meta_path):
            raise GalleryError(f"{example_dir.name}: example.json missing")
        ex = load_json(meta_path, f"{example_dir.name}/example.json")
        if set(ex) != EXAMPLE_KEYS or not isinstance(ex.get("engine"), dict) \
                or not isinstance(ex["engine"].get("lock"), str):
            raise GalleryError(f"{example_dir.name}: example.json field set drifted: "
                               f"{sorted(set(ex) ^ EXAMPLE_KEYS)}")
        lock = lock_for_example(root, ex)
        validate_example(root, example_dir, ex, catalog, lock)
        found[ex["id"]] = ex
    expected = {row["id"] for row in catalog["logical_ids"]}
    if set(found) != expected:
        raise GalleryError(f"examples/ vs catalog mismatch: missing {sorted(expected - set(found))}, "
                           f"unknown {sorted(set(found) - expected)}")
    return [found[i] for i in sorted(found)]


def validate_example(root: Path, example_dir: Path, ex: dict, catalog: dict, lock: dict) -> None:
    name = example_dir.name
    if set(ex) != EXAMPLE_KEYS:
        raise GalleryError(f"{name}: example.json field set drifted: {sorted(set(ex) ^ EXAMPLE_KEYS)}")
    if ex["slug"] != name:
        raise GalleryError(f"{name}: slug does not match directory name")
    catalog_ids = {row["id"]: row for row in catalog["logical_ids"]}
    if ex["id"] not in catalog_ids:
        raise GalleryError(f"{name}: id {ex['id']} not in catalog")
    if ex["slug"] != catalog_ids[ex["id"]]["slug"]:
        raise GalleryError(f"{name}: slug disagrees with catalog")
    caps = {c for row in catalog["logical_ids"] for c in row["capabilities"]}
    unknown = set(ex.get("capabilities", [])) - caps
    if unknown:
        raise GalleryError(f"{name}: unknown capability ids {sorted(unknown)}")
    if ex.get("category") not in ("public-auto", "editor-tutorial"):
        raise GalleryError(f"{name}: unknown category {ex.get('category')!r}")
    if not isinstance(ex.get("subentries"), list) or not ex["subentries"]:
        raise GalleryError(f"{name}: subentries must be a non-empty list")
    catalog_subs = {row["id"] for row in catalog["subentries"] if row["id"].startswith(ex["id"] + "/")}
    seen = set()
    for sub in ex["subentries"]:
        if set(sub) - SUBENTRY_KEYS:
            raise GalleryError(f"{name}: subentry unknown fields {sorted(set(sub) - SUBENTRY_KEYS)}")
        for key in ("id", "project", "scene", "status"):
            if key not in sub:
                raise GalleryError(f"{name}: subentry missing {key}")
        if sub["id"] in seen:
            raise GalleryError(f"{name}: duplicate subentry id {sub['id']}")
        seen.add(sub["id"])
        if sub["id"] not in catalog_subs:
            raise GalleryError(f"{name}: subentry {sub['id']} not in catalog for {ex['id']}")
        if sub["status"] not in VALID_STATUS:
            raise GalleryError(f"{name}: subentry {sub['id']} bad status {sub['status']!r}")
        if sub["status"] == "blocked" and not sub.get("notes"):
            raise GalleryError(f"{name}: blocked subentry {sub['id']} needs notes")
        project = check_relative(example_dir, sub["project"], f"{sub['id']} project")
        scene = check_relative(example_dir, sub["scene"], f"{sub['id']} scene")
        if not project.is_dir():
            raise GalleryError(f"{sub['id']}: project directory missing: {sub['project']}")
        if not is_regular(scene):
            raise GalleryError(f"{sub['id']}: scene missing or not regular: {sub['scene']}")
        validate_scene(example_dir, sub, scene, root)
    missing = catalog_subs - seen
    if missing:
        raise GalleryError(f"{name}: catalog subentries not declared: {sorted(missing)}")
    validate_acceptance(root, ex, lock, example_dir)


def validate_scene(example_dir: Path, sub: dict, scene: Path, root: Path) -> None:
    doc = load_json(scene, f"{sub['id']} scene")
    schema = doc.get("schema")
    if schema not in VALID_SCENES:
        raise GalleryError(f"{sub['id']}: scene schema {schema!r} not accepted")
    assets = doc.get("assets", [])
    project_dir = scene.parent
    for a in assets:
        if set(a) - {"format", "sha256", "byte_length", "name"}:
            raise GalleryError(f"{sub['id']}: asset unknown fields {sorted(set(a) - {'format', 'sha256', 'byte_length', 'name'})}")
        if a.get("format") != "glb":
            raise GalleryError(f"{sub['id']}: unsupported asset format {a.get('format')!r}")
        blob = project_dir / "assets" / f"{a['sha256']}.glb"
        if not is_regular(blob):
            raise GalleryError(f"{sub['id']}: asset file missing: assets/{a['sha256']}.glb")
        if blob.stat().st_size != a.get("byte_length"):
            raise GalleryError(f"{sub['id']}: asset byte_length drift for {a['sha256'][:12]}…")
        if sha256_file(blob) != a["sha256"]:
            raise GalleryError(f"{sub['id']}: asset hash mismatch: assets/{a['sha256'][:12]}…")
        lic = root / "licenses" / f"{a['sha256']}.LICENSE"
        if not is_regular(lic):
            raise GalleryError(f"{sub['id']}: license missing: licenses/{a['sha256']}.LICENSE")
    behavior = doc.get("behavior")
    if behavior is not None:
        rel = behavior.get("source", {}).get("relative_path", "") or f"scripts/{behavior.get('source', {}).get('sha256', '')}.at"
        blob = project_dir / rel
        if not is_regular(blob):
            raise GalleryError(f"{sub['id']}: embedded behavior script missing: {rel}")
        if sha256_file(blob) != behavior.get("source", {}).get("sha256"):
            raise GalleryError(f"{sub['id']}: embedded behavior hash mismatch: {rel}")
        if behavior.get("api") not in VALID_APIS:
            raise GalleryError(f"{sub['id']}: embedded behavior api {behavior.get('api')!r} unknown")
    declared = sub.get("behavior")
    if declared is not None:
        if set(declared) != BEHAVIOR_KEYS:
            raise GalleryError(f"{sub['id']}: behavior field set drifted")
        if declared["api"] not in VALID_APIS:
            raise GalleryError(f"{sub['id']}: behavior api {declared['api']!r} unknown")
        script = check_relative(example_dir, declared["script"], f"{sub['id']} behavior script")
        if not is_regular(script):
            raise GalleryError(f"{sub['id']}: behavior script missing: {declared['script']}")
    if behavior is not None and declared is not None:
        raise GalleryError(f"{sub['id']}: scene embeds behavior and subentry binds another; pick one")


def validate_acceptance(root: Path, ex: dict, lock: dict, example_dir: Path | None = None) -> None:
    ready = [s["id"] for s in ex["subentries"] if s["status"] == "ready"]
    strict = ex["engine"]["lock"] != ROOT_LOCK  # PLAN-880: newer items bind sources
    path = root / "previews" / ex["slug"] / "acceptance.json"
    if not ready and not strict:
        return
    acc = None
    if is_regular(path):
        acc = load_json(path, f"{ex['slug']} acceptance")
        if acc.get("schema") != "ag-examples.acceptance/1":
            raise GalleryError(f"{ex['slug']}: acceptance.json unknown schema")
    elif ready:
        raise GalleryError(f"{ex['slug']}: ready subentries but no previews/{ex['slug']}/acceptance.json")
    if acc is None:
        return
    pinned = lock["runner"]["sha256"]
    if acc.get("engine_runner_sha256") != pinned:
        raise GalleryError(f"{ex['slug']}: acceptance runner identity != selected engine-lock runner")
    records = acc.get("subentries", {})
    for sid in ready:
        rec = records.get(sid)
        if not isinstance(rec, dict) or rec.get("passed") is not True:
            raise GalleryError(f"{ex['slug']}: {sid} marked ready without a passing acceptance record")
        oracles = rec.get("oracles", [])
        if strict and not oracles:
            raise GalleryError(f"{ex['slug']}: {sid} ready with empty oracles (strict)")
        for oracle in oracles:
            if oracle.get("passed") is not True:
                raise GalleryError(f"{ex['slug']}: {sid} oracle {oracle.get('name')!r} not passed")
            if "runner_sha256" in oracle and oracle["runner_sha256"] != pinned:
                raise GalleryError(f"{ex['slug']}: {sid} oracle {oracle.get('name')!r} runner mismatch")
        if strict:
            sources = rec.get("sources")
            if not isinstance(sources, dict) or not sources:
                raise GalleryError(f"{ex['slug']}: {sid} acceptance record binds no source hashes "
                                   f"(strict schema for non-root locks)")
            if example_dir is None:
                example_dir = root / "examples" / ex["slug"]
            for rel, want in sorted(sources.items()):
                blob = check_relative(example_dir, rel, f"{ex['slug']} {sid} acceptance source")
                if not is_regular(blob):
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source missing: {rel}")
                if sha256_file(blob) != want:
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source drift: {rel} "
                                       f"(source changed since the run — re-verify before Ready)")
    if strict:
        stale = sorted(set(records) - set(ready))
        if stale:
            raise GalleryError(f"{ex['slug']}: acceptance records without ready subentries: {stale}")


# ---------------------------------------------------------------- commands

def cmd_list(root: Path, _args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    for row in catalog["logical_ids"]:
        subs = [s["id"] for s in catalog["subentries"] if s["id"].startswith(row["id"] + "/")]
        print(f"{row['id']}  {row['title']}  [{', '.join(row['capabilities'])}]")
        for sid in subs:
            print(f"    {sid}")
    return 0


def cmd_validate(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    examples = load_examples(root, catalog)
    total = sum(len(ex["subentries"]) for ex in examples)
    locks = sorted({ex["engine"]["lock"] for ex in examples})
    print(f"PASS gallery: {len(examples)} logical IDs, {total} subentries, "
          f"{len(locks)} engine locks ({', '.join(locks)}), licenses consistent")
    return 0


def build_launch_argv(engine: Path, scene: Path, behavior: dict | None,
                      frames: int | None, report: Path | None) -> list[str]:
    """The public CLI contract: array arguments, never shell concatenation."""
    argv = [str(engine), "--open", str(scene)]
    if behavior is not None:
        argv += ["--behavior", str(behavior["script_resolved"]), "--behavior-api", behavior["api"]]
    if frames is not None:
        argv += ["--frames", str(frames)]
    if report is not None:
        argv += ["--report", str(report)]
    return argv


def cmd_launch(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    load_examples(root, catalog)
    engine = Path(args.engine)
    if not is_regular(engine):
        print(f"refusing: --engine is missing or not a regular file: {engine}", file=sys.stderr)
        return 2
    ex_by_id = {}
    for example_dir in sorted((root / "examples").iterdir()):
        ex = load_json(example_dir / "example.json", "example")
        for sub in ex["subentries"]:
            ex_by_id[sub["id"]] = (example_dir, sub, ex)
    if args.subentry not in ex_by_id:
        print(f"unknown subentry: {args.subentry}", file=sys.stderr)
        return 2
    example_dir, sub, ex = ex_by_id[args.subentry]
    # PLAN-880: the engine must match THIS subentry's selected lock, not a
    # global one (861 runner on a plan875 item is refused and vice versa).
    lock = lock_for_example(root, ex)
    digest = sha256_file(engine)
    if digest != lock["runner"]["sha256"]:
        print(f"refusing: engine identity mismatch for {args.subentry}: got sha256 {digest}, "
              f"{ex['engine']['lock']} pins {lock['runner']['sha256']}", file=sys.stderr)
        return 2
    scene = check_relative(example_dir, sub["scene"], f"{sub['id']} scene")
    if args.variant:
        scene = check_relative(example_dir, f"{sub['project']}/{args.variant}", f"{sub['id']} variant")
        if not is_regular(scene):
            print(f"variant scene missing: {scene}", file=sys.stderr)
            return 2
    behavior = None
    if sub.get("behavior"):
        script = check_relative(example_dir, sub["behavior"]["script"], f"{sub['id']} behavior")
        behavior = {"script_resolved": script, "api": sub["behavior"]["api"]}
    report = Path(args.report).resolve() if args.report else None
    argv = build_launch_argv(engine, scene.resolve(), behavior, args.frames, report)
    print("launch:", " ".join(argv))
    try:
        proc = subprocess.Popen(argv, cwd=str(root))
    except OSError as e:
        print(f"engine could not be started: {e}", file=sys.stderr)
        return 1
    try:
        code = proc.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        print(f"timeout after {args.timeout}s: pid {proc.pid} terminated", file=sys.stderr)
        return 1
    if report is not None:
        data = load_json(report, "launch report")
        if data.get("schema") != "autographics-authoring-report/1":
            print(f"report schema drift: {data.get('schema')!r}", file=sys.stderr)
            return 1
        if data.get("runner_sha256") != lock["runner"]["sha256"]:
            print("report runner identity mismatch", file=sys.stderr)
            return 1
        if data.get("passed") is not True or data.get("error") is not None:
            print(f"run failed: {data.get('error')}", file=sys.stderr)
            return 1
        print(f"report OK: frames={data.get('frames')} two={str(data.get('two'))[:16]}… "
              f"three={str(data.get('three'))[:16]}…")
    elif code != 0:
        print(f"engine exited {code}", file=sys.stderr)
    return code if not report else (0 if code == 0 else 1)


def iter_files(base: Path) -> list[Path]:
    out = []
    for path in sorted(base.rglob("*")):
        if path.is_dir():
            continue
        if not is_regular(path):
            raise GalleryError(f"non-regular file refused: {path}")
        out.append(path)
    return out


def cmd_package(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    load_examples(root, catalog)
    row = next((r for r in catalog["logical_ids"] if r["id"] == args.gid), None)
    if row is None:
        print(f"unknown logical id: {args.gid}", file=sys.stderr)
        return 2
    slug = row["slug"]
    example_dir = root / "examples" / slug
    ex = load_json(example_dir / "example.json", "example")
    # PLAN-880: ship the lock THIS example selected (root lock for legacy
    # items, its own engine-locks/<pin>.json for newer ones). The extracted
    # package validates standalone — no other lock needs to exist.
    lock_rel = ex["engine"]["lock"]
    lock = load_engine_lock_at(root, lock_rel, slug)
    out = Path(args.output).resolve()
    if out.exists():
        print(f"refusing to overwrite: {out}", file=sys.stderr)
        return 2
    assets = set()
    for sub in load_json(example_dir / "example.json", "example")["subentries"]:
        doc = load_json(example_dir / sub["scene"], "scene")
        for a in doc.get("assets", []):
            assets.add(a["sha256"])
    # A single-example distribution ships its own filtered catalog (same
    # schema, exactly this logical ID), so the strict set-equality validation
    # holds inside the extracted package too.
    filtered = dict(load_json(root / CATALOG, CATALOG))
    filtered["logical_ids"] = [row for row in filtered["logical_ids"] if row["id"] == args.gid]
    filtered["subentries"] = [row for row in filtered["subentries"] if row["id"].startswith(args.gid + "/")]
    catalog_blob = (json.dumps(filtered, indent=1) + "\n").encode("utf-8")
    entries: list[tuple[Path, str]] = [(root / lock_rel, lock_rel)]
    if (root / "README.md").is_file():
        entries.append((root / "README.md", "README.md"))
    for tool in sorted((root / "tools").glob("*.py")):
        entries.append((tool, f"tools/{tool.name}"))
    acc = root / "previews" / slug / "acceptance.json"
    if acc.is_file():
        entries.append((acc, f"previews/{slug}/acceptance.json"))
    tests_init = root / "tests"
    if (tests_init / "test_gallery.py").is_file():
        entries.append((tests_init / "test_gallery.py", "tests/test_gallery.py"))
    for path in iter_files(example_dir):
        entries.append((path, f"examples/{slug}/{path.relative_to(example_dir).as_posix()}"))
    for sha in sorted(assets):
        entries.append((root / "licenses" / f"{sha}.LICENSE", f"licenses/{sha}.LICENSE"))
    manifest = {}
    with tempfile.SpooledTemporaryFile(max_size=64 << 20) as spool:
        with zipfile.ZipFile(spool, "w", zipfile.ZIP_DEFLATED) as zf:
            for src, arc in entries:
                arc_norm = posixpath.normpath(arc)
                if arc_norm.startswith("..") or arc_norm.startswith("/"):
                    raise GalleryError(f"package arcname escapes: {arc}")
                if arc_norm in manifest:
                    raise GalleryError(f"package duplicate arcname: {arc}")
                manifest[arc_norm] = sha256_file(src)
                zf.write(src, arc_norm)
            manifest[CATALOG] = hashlib.sha256(catalog_blob).hexdigest()
            zf.writestr(CATALOG, catalog_blob)
            buf = json.dumps({"schema": "ag-examples.package-manifest/1",
                              "files": manifest}, indent=1) + "\n"
            zf.writestr("manifest.json", buf)
        spool.seek(0)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("wb") as f:
            shutil.copyfileobj(spool, f)
    print(f"packaged {len(manifest) + 1} files -> {out}")
    return 0


def cmd_catalog(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    examples = load_examples(root, catalog)
    out = Path(args.output).resolve()
    if out.exists() and any(out.iterdir()):
        print(f"refusing to write into a non-empty directory: {out}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    lock_by_slug = {}
    ex_by_slug = {}
    for ex in examples:
        lock_by_slug[ex["slug"]] = lock_for_example(root, ex)
        ex_by_slug[ex["slug"]] = ex
    subs_meta = {}
    for ex in examples:
        for sub in ex["subentries"]:
            subs_meta[sub["id"]] = {"title": ex["title"], "slug": ex["slug"],
                                    "status": sub["status"], "category": ex["category"],
                                    "capabilities": ex["capabilities"]}
    rows = []
    for s in catalog["subentries"]:
        meta = subs_meta.get(s["id"], {})
        slug = meta.get("slug", "")
        item_lock = lock_by_slug.get(slug)
        extra = {}
        if item_lock is not None and slug:
            extra = {"engine_commit": item_lock["engine"]["commit"],
                     "engine_lock": ex_by_slug[slug]["engine"]["lock"],
                     "engine_platform": item_lock["platform"].get("os", "")}
        rows.append({**s, **{k: meta.get(k) for k in ("title", "slug", "status", "category", "capabilities")}, **extra})
    (out / "catalog.json").write_text(json.dumps(
        {"schema": "ag-examples.static-catalog/1",
         "engines": [{"lock": rel, "commit": lk["engine"]["commit"],
                      "runner_sha256": lk["runner"]["sha256"]}
                     for rel, lk in sorted(lock_by_slug.items(), key=lambda kv: kv[0])],
         "entries": rows}, indent=1) + "\n", encoding="utf-8")
    engines_txt = " · ".join(
        f"{lk['engine']['commit'][:10]}({rel})" for rel, lk in sorted(lock_by_slug.items()))
    parts = ["<!doctype html><meta charset='utf-8'><title>AG gallery</title>",
             "<h1>AutoGraphics Gallery</h1>",
             f"<p>Engines {engines_txt} · windows-native-x64 · other platforms untested</p>",
             "<table border=1 cellpadding=4><tr><th>subentry</th><th>title</th><th>category</th>"
             "<th>dimension</th><th>capabilities</th><th>engine</th><th>status</th></tr>"]
    for r in rows:
        parts.append(
            f"<tr><td>{r['id']}</td><td>{r.get('title') or ''}</td><td>{r.get('category') or ''}</td>"
            f"<td>{r.get('dimension') or ''}</td><td>{','.join(r.get('capabilities') or [])}</td>"
            f"<td>{(r.get('engine_commit') or '')[:10]}</td>"
            f"<td>{r.get('status') or ''}</td></tr>")
    parts.append("</table><p>Static preview index only — not a WebGPU online run.</p>")
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    print(f"catalog written: {out/'catalog.json'} + index.html ({len(rows)} entries)")
    return 0


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    if root is None:
        root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(prog="gallery.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    v = sub.add_parser("validate")
    v.add_argument("--all", action="store_true")
    c = sub.add_parser("catalog")
    c.add_argument("--output", required=True)
    l = sub.add_parser("launch")
    l.add_argument("subentry")
    l.add_argument("--engine", required=True)
    l.add_argument("--frames", type=int)
    l.add_argument("--report")
    l.add_argument("--variant")
    l.add_argument("--timeout", type=int, default=120)
    pk = sub.add_parser("package")
    pk.add_argument("gid")
    pk.add_argument("--output", required=True)
    args = p.parse_args(argv)
    handlers = {"list": cmd_list, "validate": cmd_validate, "catalog": cmd_catalog,
                "launch": cmd_launch, "package": cmd_package}
    try:
        return handlers[args.cmd](root, args)
    except GalleryError as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
