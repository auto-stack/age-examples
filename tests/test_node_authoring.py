"""PLAN-008 structural/identity negative controls for the five node-authoring
subentries (g01/main, g03/2d, g06/layout-a, g06/layout-b, g08/2d).

Builds minimal valid migrated trees (declared variants, generated scene/6
worlds with behavior=null or embedded script bindings, the 019 lock, split
receipts) in temp directories and asserts the generalized PLAN-007 contract
rules with per-entry strictness: registry lock/choice/oracle pinning,
pure-scene behavior=null enforcement, binding-triple tamper detection,
closure-origin proof, receipt strictness (exact required-oracle coverage,
neg_* extras only) and the declared source set. The real examples/ tree is
never modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node_authoring.py'` from the
repo root.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("gallery_node_authoring",
                                              TOOLS / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(node_authoring)

spec_g = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec_g)
spec_g.loader.exec_module(gallery)

LOCK = node_authoring.LOCK_019
RUNNER = node_authoring.RUNNER_SHA256
GENERATOR = node_authoring.GENERATOR_SHA256
COMMIT = node_authoring.ENGINE_COMMIT

SCENE_G01 = json.dumps({
    "schema": "autographics.scene/6", "document_id": "doc-g01",
    "resources": [], "groups": [],
    "objects": [{"id": 1, "name": "red_disc.disc", "kind": "circle",
                 "translation": [-20.0, 10.0, 0.0], "scale": [30.0, 30.0, 1.0],
                 "yaw": 0.0, "pitch": 0.0, "rgba": [0.9, 0.3, 0.2, 0.5],
                 "visible": True, "parent": None, "resource": None}],
    "assets": [], "behavior": None,
})
SCENE_G06 = json.dumps({
    "schema": "autographics.scene/6", "document_id": "doc-g06a",
    "resources": [], "groups": [],
    "objects": [{"id": 1, "name": "body.body", "kind": "quad",
                 "translation": [0.0, 1.0, 0.0], "scale": [0.8, 1.0, 1.0],
                 "yaw": 0.0, "pitch": 0.0, "rgba": [0.9, 0.5, 0.25, 1.0],
                 "visible": True, "parent": None, "resource": None}],
    "assets": [], "behavior": None,
})
WORLD = "var speed = 4.0\nfn app_update(dt float) {}\n"


def sha(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def bound_scene(scene, world: str, api: str) -> str:
    doc = json.loads(scene) if isinstance(scene, str) else dict(scene)
    doc["behavior"] = {"api": api,
                       "source": {"format": "auto-source",
                                  "sha256": sha(world.encode()), "byte_length": len(world)},
                       "actors": {"two_d": 1, "three_d": None}}
    return json.dumps(doc, indent=1)


def identity(world: str, closure: dict[str, str], project: str) -> dict:
    return {
        "generator": "fixture", "api": "autographics.character/1",
        "user_source_sha256": sha(world.encode()), "user_source_bytes": len(world),
        **{f"module:{name}": digest for name, digest in closure.items()},
        "closure": [{"name": name, "sha256": digest,
                     "bytes": len((name).encode())} for name, digest in closure.items()],
        "roles": {"character": 1, "solids": [], "camera": None, "scene_objects": {}},
    }


def lock_data(commit: str, runner: str, generator: str) -> dict:
    return {
        "schema": "ag-examples.engine-lock/1",
        "engine": {"repository": "fixture", "commit": commit,
                   "delivery_commit": node_authoring.DELIVERY_COMMIT,
                   "sdk_pin": node_authoring.SDK_PIN, "sdk_files": 681,
                   "sdk_local_packages": 17,
                   "workspace_locks": {"a/Cargo.lock": "e" * 40}},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "generator": {"binary": "node2d-lower", "profiles": ["scene-2d"],
                      "sha256": generator, "build": "fixture", "mode": "source-build"},
        "runner": {"binary": "autographics-authoring", "sha256": runner,
                   "build": "fixture", "mode": "source-build"},
        "identity": {"delivery_plan": "fixture"},
        "engine_path_policy": "fixture",
    }


def build_tree(root: Path) -> None:
    """A minimal valid migrated g01 + g06 pair."""
    (root / LOCK).parent.mkdir(parents=True)
    (root / LOCK).write_text(json.dumps(lock_data(COMMIT, RUNNER, GENERATOR), indent=1),
                             encoding="utf-8")
    # g01 pure-scene entry with three choices.
    ex_dir = root / "examples" / "g01-shapes"
    src = ex_dir / "g01-main" / "src"
    src.mkdir(parents=True)
    (src / "main.at").write_text("node Main { }\n", encoding="utf-8")
    (src / "resources.at").write_text("let red = material2d.color(1,0,0,1)\n", encoding="utf-8")
    (ex_dir / "g01-main" / "README-node2d.md").write_text("node2d\n", encoding="utf-8")
    for world in ("main", "v-color", "v-order", "v-position", "v-visible"):
        gen = ex_dir / "g01-main" / "generated" / world
        (gen / "closure").mkdir(parents=True)
        mod_sha = sha((src / "main.at").read_bytes())
        res_sha = sha((src / "resources.at").read_bytes())
        closure = {"main": mod_sha, "resources": res_sha}
        for name in closure:
            shutil.copyfile(src / f"{name}.at", gen / "closure" / f"{name}.at")
        (gen / "scene.agscene").write_text(SCENE_G01, encoding="utf-8")
        (gen / "identity.json").write_text(
            json.dumps(identity("node Main { }\n", closure, "g01-main"), indent=1),
            encoding="utf-8")
    (ex_dir / "example.json").write_text(json.dumps({
        "id": "g01", "slug": "g01-shapes", "title": "t", "category": "public-auto",
        "capabilities": ["C01"],
        "engine": {"lock": "engine-lock.json", "profile": "windows-native-x64"},
        "subentries": [{
            "id": "g01/main", "project": "g01-main",
            "scene": "g01-main/generated/main/scene.agscene", "status": "ready",
            "variants": {"engine_lock": LOCK, "acceptance_receipt": "acceptance-node2d.json",
                         "default": "main", "choices": {
                             "main": {"scene": "g01-main/generated/main/scene.agscene"},
                             "v-color": {"scene": "g01-main/generated/v-color/scene.agscene"},
                             "v-order": {"scene": "g01-main/generated/v-order/scene.agscene"},
                             "v-position": {"scene": "g01-main/generated/v-position/scene.agscene"},
                             "v-visible": {"scene": "g01-main/generated/v-visible/scene.agscene"}}},
        }],
    }, indent=1), encoding="utf-8")
    # g06 script-profile entry.
    ex6 = root / "examples" / "g06-character2d"
    src6 = ex6 / "2d" / "src"
    src6.mkdir(parents=True)
    (src6 / "layout-a-main.at").write_text("node Main { }\n", encoding="utf-8")
    (src6 / "walkjump.at").write_text("node Player { }\n", encoding="utf-8")
    (ex6 / "2d" / "README-node2d.md").write_text("node2d\n", encoding="utf-8")
    gen = ex6 / "2d" / "generated" / "layout-a"
    (gen / "closure").mkdir(parents=True)
    world = WORLD
    closure = {"layout-a-main": sha(b"node Main { }\n"), "walkjump": sha(b"node Player { }\n")}
    for name, digest in closure.items():
        src_file = src6 / f"{name}.at"
        shutil.copyfile(src_file, gen / "closure" / f"{name}.at")
        closure[name] = sha(src_file.read_bytes())
    (gen / "scene.agscene").write_text(bound_scene(SCENE_G06, world,
                                                   "autographics.character/1"), encoding="utf-8")
    (gen / "world.at").write_text(world, encoding="utf-8")
    ident = identity(world, closure, "2d")
    ident["user_source_sha256"] = sha(world.encode())
    ident["user_source_bytes"] = len(world)
    (gen / "identity.json").write_text(json.dumps(ident, indent=1), encoding="utf-8")
    (ex6 / "example.json").write_text(json.dumps({
        "id": "g06", "slug": "g06-character2d", "title": "t", "category": "public-auto",
        "capabilities": ["C06"],
        "engine": {"lock": "engine-lock.json", "profile": "windows-native-x64"},
        "subentries": [{
            "id": "g06/layout-a", "project": "2d",
            "scene": "2d/generated/layout-a/scene.agscene",
            "behavior": {"script": "2d/generated/layout-a/world.at", "api": "character"},
            "status": "ready",
            "variants": {"engine_lock": LOCK, "acceptance_receipt": "acceptance-node2d.json",
                         "default": "main", "choices": {
                             "main": {"scene": "2d/generated/layout-a/scene.agscene",
                                      "behavior": "2d/generated/layout-a/world.at"}}},
        }],
    }, indent=1), encoding="utf-8")


class RegistryShapeTest(unittest.TestCase):
    def test_36_obligations_covered_across_subentries(self):
        total = set()
        # The exact 008 obligation shape is asserted over the 019-era entries;
        # later plans (PLAN-009 g05/2d on the 021 chain) grow the registry with
        # their own required-oracle sets and must not dilute this invariant.
        for sid, spec in node_authoring.REGISTRY.items():
            self.assertTrue(spec["required_oracles"], sid)
            if spec["lock"] == node_authoring.LOCK_019:
                total |= spec["required_oracles"]
        for sid, spec in node_authoring.REGISTRY.items():
            if spec["lock"] != node_authoring.LOCK_019:
                self.assertTrue(spec["required_oracles"], sid)
        b01 = {n for n in total if n.startswith("B01-")}
        b03 = {n for n in total if n.startswith("B03-")}
        b06 = {n for n in total if n.startswith("B06-")}
        b08 = {n for n in total if n.startswith("B08-")}
        self.assertEqual(len(b01), 12)
        self.assertEqual(len(b03), 6)
        self.assertEqual(len(b06), 10)
        self.assertEqual(len(b08), 8)
        self.assertEqual(len(total), 36 + 2)  # 36 obligations + 2 named V05 oracles

    def test_every_registered_choice_has_scene(self):
        for sid, spec in node_authoring.REGISTRY.items():
            self.assertTrue(spec["choices"])
            self.assertIn(spec["default"], spec["choices"])
            for name, choice in spec["choices"].items():
                self.assertIn("scene", choice, f"{sid}/{name}")
                if spec["behavior"] is not None:
                    self.assertIn("behavior", choice, f"{sid}/{name}")
                else:
                    self.assertNotIn("behavior", choice, f"{sid}/{name}")


class ValidateVariantsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="n2db-test-"))
        build_tree(self.tmp)
        self.ex = json.loads((self.tmp / "examples/g01-shapes/example.json").read_text())
        self.example_dir = self.tmp / "examples" / "g01-shapes"
        self.sub = self.ex["subentries"][0]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_valid_variants_pass(self):
        choices = node_authoring.validate_variants(self.example_dir, self.sub)
        self.assertEqual(set(choices),
                         {"main", "v-color", "v-order", "v-position", "v-visible"})

    def test_wrong_lock_rejected(self):
        self.sub["variants"]["engine_lock"] = "engine-locks/other.json"
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_missing_choice_rejected(self):
        del self.sub["variants"]["choices"]["v-color"]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_extra_choice_rejected(self):
        self.sub["variants"]["choices"]["v-x"] = {"scene": "g01-main/generated/main/scene.agscene"}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_behavior_on_pure_scene_rejected(self):
        self.sub["variants"]["choices"]["main"]["behavior"] = "g01-main/src/main.at"
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_sub_behavior_on_pure_scene_rejected(self):
        self.sub["behavior"] = {"script": "g01-main/src/main.at", "api": "v1"}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_escaping_choice_scene_rejected(self):
        self.sub["variants"]["choices"]["main"]["scene"] = "../g03-hierarchy/x.agscene"
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)

    def test_lock_identity_drift_rejected(self):
        lock = json.loads((self.tmp / LOCK).read_text())
        lock["runner"]["sha256"] = "a" * 64
        (self.tmp / LOCK).write_text(json.dumps(lock), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.example_dir, self.sub)


class ValidateChoiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="n2db-test-"))
        build_tree(self.tmp)
        self.example_dir = self.tmp / "examples" / "g01-shapes"
        self.ex = json.loads((self.example_dir / "example.json").read_text())
        self.sub = self.ex["subentries"][0]
        self.choices = self.sub["variants"]["choices"]

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_valid_choice_passes(self):
        node_authoring.validate_choice(self.example_dir, self.sub, "main", self.choices["main"])

    def test_scene_schema_drift_rejected(self):
        doc = json.loads((self.example_dir / self.choices["main"]["scene"]).read_text())
        doc["schema"] = "autographics.scene/4"
        (self.example_dir / self.choices["main"]["scene"]).write_text(json.dumps(doc))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.example_dir, self.sub, "main", self.choices["main"])

    def test_behavior_must_be_null_for_pure_scene(self):
        scene = self.example_dir / self.choices["main"]["scene"]
        doc = json.loads(scene.read_text())
        doc["behavior"] = {"api": "autographics.character/1",
                           "source": {"sha256": "a" * 64, "byte_length": 1}}
        scene.write_text(json.dumps(doc))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.example_dir, self.sub, "main", self.choices["main"])

    def test_world_binding_drift_rejected(self):
        ex6 = self.tmp / "examples" / "g06-character2d"
        sub6 = json.loads((ex6 / "example.json").read_text())["subentries"][0]
        (ex6 / "2d/generated/layout-a/world.at").write_text(WORLD + "\n// drift\n")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(ex6, sub6, "main", sub6["variants"]["choices"]["main"])

    def test_closure_origin_drift_rejected(self):
        ex6 = self.tmp / "examples" / "g06-character2d"
        sub6 = json.loads((ex6 / "example.json").read_text())["subentries"][0]
        (ex6 / "2d/src/walkjump.at").write_text("node Player { } // edited\n")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(ex6, sub6, "main", sub6["variants"]["choices"]["main"])


class ReceiptRecordTest(unittest.TestCase):
    def test_exact_required_coverage(self):
        rec = {"oracles": [{"name": n, "passed": True}
                           for n in sorted(node_authoring.required_oracles("g08/2d"))]}
        node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)

    def test_missing_required_rejected(self):
        names = sorted(node_authoring.required_oracles("g08/2d"))[:-1]
        rec = {"oracles": [{"name": n, "passed": True} for n in names]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)

    def test_extra_non_neg_rejected(self):
        names = sorted(node_authoring.required_oracles("g08/2d")) + ["extra-positive"]
        rec = {"oracles": [{"name": n, "passed": True} for n in names]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)

    def test_neg_extra_accepted(self):
        names = sorted(node_authoring.required_oracles("g08/2d")) + ["neg_probe"]
        rec = {"oracles": [{"name": n, "passed": True} for n in names]}
        node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)

    def test_failing_oracle_rejected(self):
        names = sorted(node_authoring.required_oracles("g08/2d"))
        rec = {"oracles": [{"name": n, "passed": True} for n in names[:-1]]
               + [{"name": names[-1], "passed": False}]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)

    def test_runner_mismatch_rejected(self):
        names = sorted(node_authoring.required_oracles("g08/2d"))
        rec = {"oracles": [{"name": n, "passed": True} for n in names]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g08/2d", rec, "b" * 64, RUNNER)

    def test_duplicate_names_rejected(self):
        names = sorted(node_authoring.required_oracles("g08/2d"))
        rec = {"oracles": [{"name": names[0], "passed": True}, {"name": names[0], "passed": True}]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g08/2d", rec, RUNNER, RUNNER)


class DeclaredSourcesTest(unittest.TestCase):
    def test_exact_declared_set_on_real_tree(self):
        root = Path(__file__).resolve().parents[1]
        ex = json.loads((root / "examples/g06-character2d/example.json").read_text())
        expected = node_authoring.declared_sources(root / "examples" / "g06-character2d", ex)
        self.assertIn("example.json", expected)
        self.assertIn("2d/README-node2d.md", expected)
        self.assertIn("2d/src/walkjump.at", expected)
        self.assertIn("2d/generated/layout-a/world.at", expected)
        self.assertIn("2d/generated/layout-b/identity.json", expected)
        # the shared project means ONE walkjump.at for both subentries
        self.assertNotIn("layout-a/src/walkjump.at", expected)
        for rel in expected:
            self.assertFalse(rel.startswith("examples/"), rel)
            self.assertTrue((root / "examples" / "g06-character2d" / rel).is_file(), rel)

    def test_shared_player_module_is_one_file(self):
        root = Path(__file__).resolve().parents[1]
        layout_a = list((root / "examples/g06-character2d/2d/generated/layout-a/closure").glob("walkjump.at"))
        layout_b = list((root / "examples/g06-character2d/2d/generated/layout-b/closure").glob("walkjump.at"))
        self.assertEqual(len(layout_a), 1 and len(layout_b), 1)
        # both closures bind the SAME authored module bytes
        import hashlib
        src = (root / "examples/g06-character2d/2d/src/walkjump.at").read_bytes()
        digest = hashlib.sha256(src).hexdigest()
        for closure in (*layout_a, *layout_b):
            self.assertEqual(hashlib.sha256(closure.read_bytes()).hexdigest(), digest)


class GalleryIntegrationTest(unittest.TestCase):
    def test_gallery_routes_registered_subentries(self):
        self.assertTrue(node_authoring.is_registered("g01/main"))
        self.assertTrue(node_authoring.is_registered("g06/layout-b"))
        # PLAN-011: the two 3D entries joined the registry on the 027 lock.
        self.assertTrue(node_authoring.is_registered("g02/main"))
        self.assertTrue(node_authoring.is_registered("g03/3d"))
        self.assertFalse(node_authoring.is_registered("g11/2d"))
        self.assertFalse(node_authoring.is_registered("g04/main"))

    def test_gallery_loads_real_tree_with_receipts(self):
        # The structural load of the REAL tree (with the shipped receipts)
        # must pass end to end: registry locks, choices, binding triples and
        # the strict per-subentry receipt/source sets all accept.
        root = gallery.Path(__file__).resolve().parents[1]
        catalog = gallery.load_catalog(root)
        examples = gallery.load_examples(root, catalog)
        self.assertEqual(len(catalog["logical_ids"]), 12)
        # PLAN-006: the g12 migration adds exactly the hud entry (audio
        # migrates in place): 21 -> 22 subentries.
        self.assertEqual(sum(len(ex["subentries"]) for ex in examples), 22)


if __name__ == "__main__":
    unittest.main()
