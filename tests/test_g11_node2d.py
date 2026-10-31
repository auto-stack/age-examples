"""PLAN-007 structural/identity negative controls for the g11/2d node2d chain.

Builds minimal valid g11 trees (declared variants, generated scene/6 worlds,
dual locks, split receipts) in temp directories and asserts the frozen
gallery-node2d contract rules: per-subentry lock routing, declared-variant
launch selection, binding-triple tamper detection, receipt strictness and the
legacy-receipt historical tolerance. The real examples/ tree is never
modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_g11_node2d.py'` from the repo
root.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)

LEGACY_RUNNER = "b" * 64
NODE2D_RUNNER = gallery.G11_NODE2D_RUNNER_SHA256
NODE2D_LOCK_REL = "engine-locks/auto-ui-017.json"
LEGACY_LOCK_REL = "engine-locks/auto-ui-002.json"

MODULES = {
    "types": "enum Key { Amber }\n",
    "resources": "let gold = material2d.color(1.0, 0.8, 0.2, 1.0)\n",
    "player": "node Player { }\n",
    "coin": "node Coin { }\n",
    "patrol": "fn patrol_next(hy float) float { return hy }\n",
}
WORLD_MAIN = "// generated world main\nvar r_bag=0\n"
WORLD_ALT = "// generated world main-alt\nvar r_bag=0\n"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def lock_data(commit: str, runner: str) -> dict:
    return {
        "schema": "ag-examples.engine-lock/1",
        "engine": {"repository": "fixture", "commit": commit, "sdk_pin": "d" * 40,
                   "sdk_files": 1, "sdk_local_packages": 1,
                   "workspace_locks": {"a/Cargo.lock": "e" * 40}},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "runner": {"binary": "autographics-authoring", "sha256": runner,
                   "build": "fixture", "consumer_verified": []},
        "engine_path_policy": "fixture",
    }


def node2d_lock_data() -> dict:
    # the real shipped PLAN-017 identity pins (gallery validate hard-pins them)
    data = lock_data(commit=gallery.G11_NODE2D_ENGINE_COMMIT,
                     runner=gallery.G11_NODE2D_RUNNER_SHA256)
    data["engine"]["sdk_pin"] = "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"
    data["engine"]["sdk_files"] = 681
    data["engine"]["sdk_local_packages"] = 17
    data["engine"]["delivery_commit"] = gallery.G11_NODE2D_ENGINE_COMMIT
    data["generator"] = {"binary": "node2d-lower", "profile": "g11-2d",
                         "sha256": gallery.G11_NODE2D_GENERATOR_SHA256, "build": "fixture",
                         "language_dependencies": {"auto-lang": "98270a4f5"},
                         "regeneration_control": "fixture", "consumer_verified": []}
    data["identity"] = {"delivery_plan": "fixture",
                        "authoring_spec": "docs/specs/x.md",
                        "authoring_spec_sha256": "1" * 64,
                        "sdk_pin": "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"}
    return data


class Node2DFixture:
    """Builds a minimal g11 tree whose g11/2d rides the node2d chain."""

    def __init__(self, root: Path):
        self.root = root
        self.example_dir = root / "examples" / "g11-fixture"

    def example(self) -> dict:
        return {
            "id": "g11", "slug": "g11-fixture", "title": "Trigger fixture",
            "category": "public-auto", "capabilities": ["C11"],
            "engine": {"lock": LEGACY_LOCK_REL, "profile": "windows-native-x64"},
            "subentries": [
                {"id": "g11/2d", "project": "2d", "scene": "2d/generated/main/scene.agscene",
                 "status": "ready",
                 "behavior": {"script": "2d/generated/main/world.at", "api": "triggers2d"},
                 "variants": {
                     "engine_lock": NODE2D_LOCK_REL,
                     "acceptance_receipt": "acceptance-node2d.json",
                     "default": "main",
                     "choices": {
                         "main": {"scene": "2d/generated/main/scene.agscene",
                                  "behavior": "2d/generated/main/world.at"},
                         "main-alt": {"scene": "2d/generated/main-alt/scene.agscene",
                                      "behavior": "2d/generated/main-alt/world.at"},
                     },
                 }},
                {"id": "g11/3d", "project": "3d", "scene": "3d/scene.agscene",
                 "status": "ready", "behavior": {"script": "3d/main.at", "api": "triggers3d"}},
            ],
            "source_of_truth": "fixture",
        }

    def catalog(self) -> dict:
        return {
            "schema": "ag-examples.catalog/1", "title": "fixture",
            "engine_lock": "engine-lock.json",
            "categories": {"public-auto": "x"},
            "logical_ids": [{"id": "g11", "slug": "g11-fixture", "title": "Trigger fixture",
                             "capabilities": ["C11"]}],
            "subentries": [
                {"id": "g11/2d", "category": "public-auto", "dimension": "2d"},
                {"id": "g11/3d", "category": "public-auto", "dimension": "3d"},
            ],
            "platform_note": "fixture",
        }

    def build(self) -> Path:
        root = self.root
        write_json(root / "engine-lock.json", lock_data(commit="c" * 40, runner="a" * 64))
        write_json(root / LEGACY_LOCK_REL, lock_data(commit="f" * 40, runner=LEGACY_RUNNER))
        write_json(root / NODE2D_LOCK_REL, node2d_lock_data())
        write_json(root / "catalog" / "index.json", self.catalog())
        ex = self.example()
        write_json(self.example_dir / "example.json", ex)
        # legacy 3d subentry files
        write_json(self.example_dir / "3d" / "scene.agscene", {
            "schema": "autographics.scene/2", "document_id": "fixture-3d",
            "resources": ["circle"], "objects": [], "groups": []})
        (self.example_dir / "3d" / "main.at").write_text("var x=1\n", encoding="utf-8")
        # node2d src modules
        src_dir = self.example_dir / "2d" / "src"
        src_dir.mkdir(parents=True, exist_ok=True)
        for name, text in MODULES.items():
            (src_dir / f"{name}.at").write_text(text, encoding="utf-8")
        (self.example_dir / "2d" / "src" / "main-alt.at").write_text(
            MODULES["types"] + "// alt entry\n", encoding="utf-8")
        (self.example_dir / "2d" / "README-node2d.md").write_text("# fixture\n", encoding="utf-8")
        # generated worlds with consistent binding triples
        self.make_world("main", WORLD_MAIN, ["types", "resources", "player", "coin", "patrol"])
        self.make_world("main-alt", WORLD_ALT, ["types", "resources", "player", "coin", "patrol"])
        return root

    def make_world(self, name: str, world_text: str, modules: list[str]) -> None:
        out = self.example_dir / "2d" / "generated" / name
        out.mkdir(parents=True, exist_ok=True)
        world_bytes = world_text.encode("utf-8")
        (out / "world.at").write_bytes(world_bytes)
        world_sha = gallery.sha256_file(out / "world.at")
        closure = []
        ident = {"generator": "fixture", "api": "autographics.triggers2d/1",
                 "user_source_sha256": world_sha, "user_source_bytes": len(world_bytes)}
        for module in modules:
            src = self.example_dir / "2d" / "src" / f"{module}.at"
            data = src.read_bytes()
            (out / "closure").mkdir(exist_ok=True)
            (out / "closure" / f"{module}.at").write_bytes(data)
            sha = gallery.sha256_file(src)
            ident[f"module:{module}"] = sha
            closure.append({"name": module, "sha256": sha, "bytes": len(data)})
        ident["closure"] = closure
        write_json(out / "identity.json", ident)
        write_json(out / "scene.agscene", {
            "schema": "autographics.scene/6", "document_id": f"fixture-{name}",
            "resources": ["circle"],
            "objects": [],
            "behavior": {"api": "autographics.triggers2d/1",
                         "source": {"format": "auto-source", "sha256": world_sha,
                                    "byte_length": len(world_bytes)},
                         "actors": {"two_d": 1, "three_d": None}}})

    def node2d_sources(self, ex: dict) -> dict:
        expected = gallery.node2d_declared_sources(self.example_dir, ex)
        return {rel: gallery.sha256_file(self.example_dir / rel) for rel in sorted(expected)}

    def write_node2d_receipt(self, ex: dict, extra_oracles=None, drop=None,
                             sources=None, runner=NODE2D_RUNNER) -> None:
        names = sorted(gallery.G11_NODE2D_REQUIRED_ORACLES["g11/2d"])
        if drop:
            names.remove(drop)
        oracles = [{"name": n, "passed": True} for n in names]
        oracles.extend(extra_oracles or [])
        write_json(self.root / "previews" / "g11-fixture" / "acceptance-node2d.json",
                   {"schema": "ag-examples.acceptance/1", "engine_runner_sha256": runner,
                    "subentries": {"g11/2d": {"passed": True, "oracles": oracles,
                                              "sources": sources or self.node2d_sources(ex)}}})

    def write_legacy_receipt(self, ex: dict, with_2d_history: bool = True) -> None:
        recs = {"g11/3d": {"passed": True,
                           "oracles": [{"name": "three_camera_relative_motion", "passed": True}],
                           "sources": {"3d/main.at": gallery.sha256_file(
                               self.example_dir / "3d" / "main.at")}}}
        if with_2d_history:
            recs["g11/2d"] = {"passed": True,
                              "oracles": [{"name": "walk_collects_three_and_wins", "passed": True}],
                              "sources": {"2d/src/types.at": gallery.sha256_file(
                                  self.example_dir / "2d" / "src" / "types.at")}}
        write_json(self.root / "previews" / "g11-fixture" / "acceptance.json",
                   {"schema": "ag-examples.acceptance/1", "engine_runner_sha256": LEGACY_RUNNER,
                    "subentries": recs})


def validate(root: Path):
    catalog = gallery.load_catalog(root)
    return gallery.load_examples(root, catalog)


class Node2DRoutingTest(unittest.TestCase):
    """PLAN-007 V-01 structural positives + negatives (no engine executed)."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g11n2d-"))
        self.fix = Node2DFixture(self.tmp / "repo")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_node2d_tree_validates(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex)
        examples = validate(root)
        self.assertEqual([s["id"] for s in examples[-1]["subentries"]], ["g11/2d", "g11/3d"])

    def test_world_tamper_refused(self):
        root = self.fix.build()
        world = root / "examples" / "g11-fixture" / "2d" / "generated" / "main" / "world.at"
        world.write_text(world.read_text(encoding="utf-8").replace("r_bag=0", "r_bag=7"),
                         encoding="utf-8")
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_closure_copy_drift_refused(self):
        root = self.fix.build()
        copy = root / "examples" / "g11-fixture" / "2d" / "generated" / "main" / "closure" / "coin.at"
        copy.write_text(copy.read_text(encoding="utf-8") + "// drift\n", encoding="utf-8")
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_closure_module_not_authored_refused(self):
        root = self.fix.build()
        src = root / "examples" / "g11-fixture" / "2d" / "src" / "coin.at"
        src.write_text(src.read_text(encoding="utf-8") + "// edit\n", encoding="utf-8")
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_missing_node2d_receipt_refused(self):
        root = self.fix.build()
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_missing_required_oracle_refused(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex, drop="walk_collects_three_and_wins")
        self.fix.write_legacy_receipt(ex)
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_extra_oracle_requires_neg_prefix(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex, extra_oracles=[{"name": "sneaky_extra", "passed": True}])
        self.fix.write_legacy_receipt(ex)
        with self.assertRaises(gallery.GalleryError):
            validate(root)
        self.fix.write_node2d_receipt(ex, extra_oracles=[{"name": "neg_missing_world", "passed": True}])
        validate(root)

    def test_source_drift_refused(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex)
        src = root / "examples" / "g11-fixture" / "2d" / "src" / "coin.at"
        src.write_text(src.read_text(encoding="utf-8") + "// drift after run\n", encoding="utf-8")
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_node2d_lock_tamper_refused(self):
        root = self.fix.build()
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_node2d_receipt_runner_mismatch_refused(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex, runner="d" * 64)
        self.fix.write_legacy_receipt(ex)
        with self.assertRaises(gallery.GalleryError):
            validate(root)

    def test_legacy_receipt_historical_2d_record_tolerated(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex, with_2d_history=True)
        validate(root)  # the byte-preserved 001 records stay legal history

    def test_partial_legacy_receipt_still_needs_3d_record(self):
        root = self.fix.build()
        ex = gallery.load_json(root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex, with_2d_history=False)
        receipts = gallery.load_json(root / "previews" / "g11-fixture" / "acceptance.json", "acc")
        del receipts["subentries"]["g11/3d"]
        write_json(root / "previews" / "g11-fixture" / "acceptance.json", receipts)
        with self.assertRaises(gallery.GalleryError):
            validate(root)


def gallery_runner_pin_restore(original: str):
    import functools
    return functools.partial(setattr, gallery, "G11_NODE2D_RUNNER_SHA256", original)


class Node2DLaunchTest(unittest.TestCase):
    """Refusal paths of cmd_launch for the declared-variant subentry."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g11n2dl-"))
        self.fix = Node2DFixture(self.tmp / "repo")
        self.root = self.fix.build()
        ex = gallery.load_json(self.root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def engine(self, sha: str) -> Path:
        blob = self.tmp / f"engine-{sha[:8]}.bin"
        blob.write_bytes(b"MZ fake")
        # The fake binary defines its own identity: hash it and re-pin both the
        # node2d lock and its receipt to that digest.
        import hashlib
        digest = hashlib.sha256(blob.read_bytes()).hexdigest()
        self.addCleanup(gallery_runner_pin_restore(gallery.G11_NODE2D_RUNNER_SHA256))
        gallery.G11_NODE2D_RUNNER_SHA256 = digest
        lock_path = self.root / NODE2D_LOCK_REL
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = digest
        write_json(lock_path, lock)
        receipt = self.root / "previews" / "g11-fixture" / "acceptance-node2d.json"
        acc = json.loads(receipt.read_text(encoding="utf-8"))
        acc["engine_runner_sha256"] = digest
        write_json(receipt, acc)
        return blob

    def launch(self, engine: Path, variant: str | None = None, timeout: int = 1):
        import contextlib
        import io
        args = gallery.SimpleNamespace(subentry="g11/2d", engine=str(engine),
                                       frames=None, report=None,
                                       variant=variant, timeout=timeout)
        buf = io.StringIO()
        err = io.StringIO()
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
            rc = gallery.cmd_launch(self.root, args)
        return rc, buf.getvalue(), err.getvalue()

    def test_undeclared_variant_refused(self):
        engine = self.engine("x")
        rc, out, err = self.launch(engine, variant="2d/main-alt.at")
        self.assertEqual(rc, 2)
        self.assertIn("undeclared variant", err)

    def test_declared_alt_variant_assembles_choice(self):
        engine = self.engine("x")
        rc, out, err = self.launch(engine, variant="main-alt")
        self.assertIn("--open", out)
        self.assertIn(str(Path("generated") / "main-alt" / "scene.agscene"), out)
        self.assertIn("--behavior-api triggers2d", out)

    def test_default_variant_is_main(self):
        engine = self.engine("x")
        rc, out, err = self.launch(engine)
        self.assertIn(str(Path("generated") / "main" / "scene.agscene"), out)

    def test_identity_mismatch_refused(self):
        engine = self.tmp / "wrong.bin"
        engine.write_bytes(b"MZ other")
        rc, out, err = self.launch(engine)
        self.assertEqual(rc, 2)
        self.assertIn("engine identity mismatch", err)


class Node2DCatalogAndPackageTest(unittest.TestCase):
    """Per-subentry engine display + dual-lock package composition."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g11n2dp-"))
        self.fix = Node2DFixture(self.tmp / "repo")
        self.root = self.fix.build()
        ex = gallery.load_json(self.root / "examples" / "g11-fixture" / "example.json", "ex")
        self.fix.write_node2d_receipt(ex)
        self.fix.write_legacy_receipt(ex)
        (self.root / "checks" / "g11").mkdir(parents=True)
        (self.root / "checks" / "g11" / "gallery_runtime.rs").write_text("// legacy\n", encoding="utf-8")
        (self.root / "checks" / "g11_node2d").mkdir(parents=True)
        (self.root / "checks" / "g11_node2d" / "gallery_runtime.rs").write_text("// node2d\n", encoding="utf-8")
        (self.root / "tests").mkdir(parents=True, exist_ok=True)
        (self.root / "tests" / "test_gallery.py").write_text("# fixture\n", encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_catalog_rows_show_per_subentry_lock(self):
        out = self.tmp / "static"
        args = gallery.SimpleNamespace(output=str(out))
        rc = gallery.cmd_catalog(self.root, args)
        self.assertEqual(rc, 0)
        data = gallery.load_json(out / "catalog.json", "catalog")
        # the slug-level engine summary gains the declared node2d lock; the
        # legacy slug-keyed row keeps its pre-existing shape
        engines = {e["lock"] for e in data["engines"]}
        self.assertEqual(engines, {"g11-fixture", NODE2D_LOCK_REL})
        rows = {r["id"]: r for r in data["entries"]}
        self.assertEqual(rows["g11/2d"]["engine_lock"], NODE2D_LOCK_REL)
        self.assertEqual(rows["g11/2d"]["engine_commit"], gallery.G11_NODE2D_ENGINE_COMMIT)
        self.assertEqual(rows["g11/3d"]["engine_lock"], LEGACY_LOCK_REL)

    def test_package_carries_dual_locks_receipt_checks_and_tests(self):
        (self.root / "tests" / "test_g11_node2d.py").write_text("# fixture\n", encoding="utf-8")
        out = self.tmp / "out" / "g11.zip"
        rc = gallery.cmd_package(self.root, gallery.SimpleNamespace(gid="g11", output=str(out)))
        self.assertEqual(rc, 0)
        import zipfile
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
        self.assertIn(LEGACY_LOCK_REL, names)
        self.assertIn(NODE2D_LOCK_REL, names)
        self.assertIn("previews/g11-fixture/acceptance-node2d.json", names)
        self.assertIn("checks/g11_node2d/gallery_runtime.rs", names)
        self.assertIn("tests/test_g11_node2d.py", names)


if __name__ == "__main__":
    unittest.main()
