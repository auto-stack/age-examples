"""PLAN-011 structural/identity negative controls for the two migrated 3D
node-authoring subentries (g02/main, g03/3d).

Builds a minimal valid migrated tree (declared variant choices, a generated
scene/6 product with behavior=null and a GLB loader asset, the 027 lock,
a split acceptance-node3d.json receipt) in a temp directory and asserts the
node3d contract rules with per-entry strictness: registry lock/choice/oracle
pinning (the eleven O01..O11 names verbatim), pure-scene behavior=null
enforcement, the GLB asset binding (field set, byte_length, content hash,
identity declaration, root license record), receipt strictness (exact
required-oracle coverage, neg_* extras only, runner identity) and the
declared source set over the real tree. The real examples/ tree is never
modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node3d_basics.py'` from the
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

LOCK = node_authoring.LOCK_027
RUNNER = node_authoring.RUNNER_SHA256_027
GENERATOR = node_authoring.GENERATOR_SHA256_027
COMMIT = node_authoring.ENGINE_COMMIT_027
GLB_BYTES = (bytes(range(256)) * 6)[:1528]  # fixture content, original size
GLB_SHA = __import__("hashlib").sha256(GLB_BYTES).hexdigest()  # fixture content hash
REAL_GLB_SHA = "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671"


def sha(data: bytes) -> str:
    import hashlib
    return hashlib.sha256(data).hexdigest()


def scene_doc(*, assets: list | None = None) -> dict:
    doc = {
        "schema": "autographics.scene/6", "document_id": "doc-g02",
        "resources": ["circle", "quad", "cylinder", "player", "mob"],
        "groups": [],
        "objects": [{"id": 1, "name": "badge", "kind": "model",
                     "translation": [0.0, 0.6, 0.0], "scale": [1.0, 1.0, 1.0],
                     "yaw": 0.0, "pitch": 0.0, "rgba": [0.9, 0.3, 0.2, 1.0],
                     "visible": True, "parent": None,
                     "resource": f"sha256:{GLB_SHA}"}],
        "assets": [{"format": "glb", "sha256": GLB_SHA, "byte_length": 1528,
                    "name": "g02_glb"}] if assets is None else assets,
        "behavior": None,
    }
    return doc


def identity(closure: dict[str, str]) -> dict:
    return {
        "generator": "autographics-node2d-pilot plan027 components-3d-runtime",
        "api": "autographics.behavior/1",
        "user_source_sha256": None, "user_source_bytes": None,
        **{f"module:{name}": digest for name, digest in closure.items()},
        "closure": [{"name": name, "sha256": digest, "bytes": 1}
                    for name, digest in closure.items()],
        "assets": [{"sha256": GLB_SHA, "file": f"{GLB_SHA}.glb",
                    "declared": "../assets/x.glb"}],
        "roles": {}, "provenance": {"product": "main"},
    }


def lock_data(commit: str = COMMIT, runner: str = RUNNER,
              generator: str = GENERATOR) -> dict:
    return {
        "schema": "ag-examples.engine-lock/1",
        "engine": {"repository": "fixture", "commit": commit,
                   "delivery_commit": node_authoring.DELIVERY_COMMIT_027,
                   "sdk_pin": node_authoring.SDK_PIN, "sdk_files": 681,
                   "sdk_local_packages": 17,
                   "workspace_locks": {"a/Cargo.lock": "e" * 40}},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "generator": {"binary": "node2d-lower", "profile": "components-3d-runtime",
                      "sha256": generator, "build": "fixture"},
        "runner": {"binary": "autographics-authoring", "sha256": runner,
                   "build": "fixture"},
        "identity": {"delivery_plan": "fixture"},
        "engine_path_policy": "fixture",
    }


def build_tree(root: Path) -> Path:
    """A minimal valid migrated g02 pair (registry-shaped)."""
    (root / LOCK).parent.mkdir(parents=True)
    (root / LOCK).write_text(json.dumps(lock_data(), indent=1), encoding="utf-8")
    (root / "licenses").mkdir(parents=True)
    (root / "licenses" / f"{GLB_SHA}.LICENSE").write_text("MIT fixture\n",
                                                          encoding="utf-8")
    ex_dir = root / "examples" / "g02-glb"
    src = ex_dir / "g02-main" / "src"
    src.mkdir(parents=True)
    (src / "main.at").write_text("use resources: g02_glb\nnode Main { }\n",
                                 encoding="utf-8")
    (src / "resources.at").write_text('let g02_glb = model3d.glb("../assets/x.glb")\n',
                                      encoding="utf-8")
    (ex_dir / "g02-main" / "assets").mkdir(parents=True)
    (ex_dir / "g02-main" / "assets" / "x.glb").write_bytes(GLB_BYTES)
    (ex_dir / "g02-main" / "README-node3d.md").write_text("node3d\n", encoding="utf-8")
    gen = ex_dir / "g02-main" / "generated" / "main"
    (gen / "closure").mkdir(parents=True)
    (gen / "assets").mkdir()
    (gen / "assets" / f"{GLB_SHA}.glb").write_bytes(GLB_BYTES)
    closure = {"main": sha((src / "main.at").read_bytes()),
               "resources": sha((src / "resources.at").read_bytes())}
    for name in closure:
        shutil.copyfile(src / f"{name}.at", gen / "closure" / f"{name}.at")
    (gen / "scene.agscene").write_text(json.dumps(scene_doc(), indent=1),
                                       encoding="utf-8")
    (gen / "identity.json").write_text(json.dumps(identity(closure), indent=1),
                                       encoding="utf-8")
    (ex_dir / "example.json").write_text(json.dumps({
        "id": "g02", "slug": "g02-glb", "title": "t", "category": "public-auto",
        "capabilities": ["C03"],
        "engine": {"lock": "engine-lock.json", "profile": "windows-native-x64"},
        "subentries": [{
            "id": "g02/main", "project": "g02-main",
            "scene": "g02-main/generated/main/scene.agscene", "status": "ready",
            "variants": {"engine_lock": LOCK,
                         "acceptance_receipt": "acceptance-node3d.json",
                         "default": "main",
                         "choices": {"main": {
                             "scene": "g02-main/generated/main/scene.agscene"}}},
        }],
    }, indent=1), encoding="utf-8")
    return ex_dir


class RegistryShapeTest(unittest.TestCase):
    def test_eleven_obligations_split_across_subentries(self):
        self.assertEqual(len(node_authoring.O3D_G02), 5)
        self.assertEqual(len(node_authoring.O3D_G03), 6)
        covered = set(node_authoring.REGISTRY["g02/main"]["required_oracles"]) \
            | set(node_authoring.REGISTRY["g03/3d"]["required_oracles"])
        self.assertEqual(len(covered), 11)
        for name in covered:
            self.assertTrue(name.startswith("O0") or name.startswith("O1"))

    def test_every_registered_choice_has_scene(self):
        for sid in ("g02/main", "g03/3d"):
            entry = node_authoring.REGISTRY[sid]
            self.assertIsNone(entry["behavior"])
            self.assertIsNone(entry["embedded_api"])
            for name, choice in entry["choices"].items():
                self.assertEqual(set(choice), {"scene"})
                self.assertTrue(choice["scene"].startswith(
                    entry["projects"][0] + "/generated/"))

    def test_registry_pins_027_identity(self):
        for sid in ("g02/main", "g03/3d"):
            entry = node_authoring.REGISTRY[sid]
            self.assertEqual(entry["lock"], LOCK)
            self.assertEqual(entry["delivery_commit"],
                             "f3dea0d81ea981898568fd695a0d3949b791aacf")
            self.assertEqual(entry["receipt"], "acceptance-node3d.json")
            self.assertEqual(entry["readme"], "README-node3d.md")


class VariantsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ex_dir = build_tree(self.root)
        self.ex = json.loads((self.ex_dir / "example.json").read_text(encoding="utf-8"))
        self.sub = self.ex["subentries"][0]

    def tearDown(self):
        self.tmp.cleanup()

    def sub_with(self, **overrides):
        sub = json.loads(json.dumps(self.sub))
        sub.update(overrides)
        return sub

    def test_valid_variants_pass(self):
        choices = node_authoring.validate_variants(self.ex_dir, self.sub)
        self.assertEqual(set(choices), {"main"})

    def test_wrong_lock_rejected(self):
        sub = self.sub_with(variants=dict(self.sub["variants"],
                                          engine_lock="engine-locks/auto-ui-019.json"))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, sub)

    def test_missing_choice_rejected(self):
        variants = json.loads(json.dumps(self.sub["variants"]))
        variants["choices"] = {}
        sub = self.sub_with(variants=variants)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, sub)

    def test_extra_choice_rejected(self):
        variants = json.loads(json.dumps(self.sub["variants"]))
        variants["choices"]["alt"] = {"scene": "g02-main/generated/main/scene.agscene"}
        sub = self.sub_with(variants=variants)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, sub)

    def test_behavior_on_pure_scene_rejected(self):
        variants = json.loads(json.dumps(self.sub["variants"]))
        variants["choices"]["main"]["behavior"] = "g02-main/generated/main/world.at"
        sub = self.sub_with(variants=variants)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, sub)

    def test_escaping_choice_scene_rejected(self):
        variants = json.loads(json.dumps(self.sub["variants"]))
        variants["choices"]["main"]["scene"] = "../elsewhere/scene.agscene"
        sub = self.sub_with(variants=variants)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, sub)

    def test_lock_identity_drift_rejected(self):
        (self.root / LOCK).write_text(
            json.dumps(lock_data(runner="f" * 64), indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, self.sub)


class ChoiceTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.ex_dir = build_tree(self.root)
        self.ex = json.loads((self.ex_dir / "example.json").read_text(encoding="utf-8"))
        self.sub = self.ex["subentries"][0]
        self.choice = {"scene": "g02-main/generated/main/scene.agscene"}

    def tearDown(self):
        self.tmp.cleanup()

    def test_valid_choice_passes(self):
        node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_scene_schema_drift_rejected(self):
        p = self.ex_dir / "g02-main/generated/main/scene.agscene"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["schema"] = "autographics.scene/4"
        p.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_behavior_must_be_null_for_pure_scene(self):
        p = self.ex_dir / "g02-main/generated/main/scene.agscene"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["behavior"] = {"api": "autographics.character/1"}
        p.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_glb_hash_drift_rejected(self):
        p = self.ex_dir / "g02-main/generated/main/scene.agscene"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["assets"][0]["sha256"] = "a" * 64
        p.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_glb_byte_length_drift_rejected(self):
        p = self.ex_dir / "g02-main/generated/main/scene.agscene"
        doc = json.loads(p.read_text(encoding="utf-8"))
        doc["assets"][0]["byte_length"] = 1527
        p.write_text(json.dumps(doc, indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_glb_asset_file_missing_rejected(self):
        (self.ex_dir / "g02-main/generated/main/assets" / f"{GLB_SHA}.glb").unlink()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_glb_license_missing_rejected(self):
        (self.root / "licenses" / f"{GLB_SHA}.LICENSE").unlink()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_license_content_drift_rejected(self):
        # The content pin is bound to the real g02 GLB digest (the fixture
        # ships its own asset), so the guard is exercised directly; an
        # unlicensed fixture asset still refuses via the existence check.
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            lic = Path(td) / "x.LICENSE"
            lic.write_text("tampered\n", encoding="utf-8")
            self.assertTrue(node_authoring.license_pin_drift(
                "g02/main", node_authoring.G02_GLB_SHA, lic))
            self.assertFalse(node_authoring.license_pin_drift(
                "g02/main", GLB_SHA, lic))
            self.assertFalse(node_authoring.license_pin_drift(
                "g03/3d", node_authoring.G02_GLB_SHA, lic))
        (self.root / "licenses" / f"{GLB_SHA}.LICENSE").unlink()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)

    def test_identity_must_declare_scene_asset(self):
        p = self.ex_dir / "g02-main/generated/main/identity.json"
        ident = json.loads(p.read_text(encoding="utf-8"))
        ident["assets"] = []
        p.write_text(json.dumps(ident, indent=1), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", self.choice)


class ReceiptTest(unittest.TestCase):
    def setUp(self):
        self.record = {
            "passed": True,
            "oracles": [{"name": name, "passed": True, "runner_sha256": RUNNER}
                        for name in sorted(node_authoring.O3D_G02)],
        }

    def test_exact_required_coverage(self):
        node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)

    def test_missing_required_rejected(self):
        self.record["oracles"] = self.record["oracles"][:-1]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)

    def test_extra_non_neg_rejected(self):
        self.record["oracles"].append({"name": "extra-positive", "passed": True})
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)

    def test_neg_extra_accepted(self):
        self.record["oracles"].append(
            {"name": "neg_cylinder-substitution-refused", "passed": True})
        node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)

    def test_failing_oracle_rejected(self):
        self.record["oracles"][0]["passed"] = False
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)

    def test_runner_mismatch_rejected(self):
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g02/main", self.record, "a" * 64, RUNNER)

    def test_duplicate_names_rejected(self):
        self.record["oracles"].append(dict(self.record["oracles"][0]))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g02/main", self.record, RUNNER, RUNNER)


class RealTreeTest(unittest.TestCase):
    REPO = TOOLS.parent

    def test_declared_source_set_on_real_tree(self):
        for slug, sid in (("g02-glb", "g02/main"), ("g03-hierarchy", "g03/3d")):
            ex_dir = self.REPO / "examples" / slug
            ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
            expected = node_authoring.declared_sources(ex_dir, ex)
            self.assertIn("example.json", expected)
            self.assertIn("g02-main/README-node3d.md" if slug == "g02-glb"
                          else "g03-3d/README-node3d.md", expected)
            for rel in expected:
                self.assertFalse(rel.startswith("/"), rel)
                self.assertTrue((ex_dir / rel).is_file(), rel)
            if slug == "g02-glb":
                self.assertIn("g02-main/src/main.at", expected)
                self.assertIn(
                    "g02-main/generated/main/assets/"
                    f"{REAL_GLB_SHA}.glb", expected)
            else:
                self.assertIn("g03-3d/src/v-parent.at", expected)
                self.assertIn("g03-3d/generated/v-hidden/identity.json", expected)

    def test_receipts_bind_real_tree_when_present(self):
        for slug, sid in (("g02-glb", "g02/main"), ("g03-hierarchy", "g03/3d")):
            acc = self.REPO / "previews" / slug / "acceptance-node3d.json"
            if not acc.is_file():
                continue  # receipts land with the T-05 verifier run
            rec = json.loads(acc.read_text(encoding="utf-8"))["subentries"][sid]
            ex_dir = self.REPO / "examples" / slug
            ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
            sub = next(x for x in ex["subentries"] if x["id"] == sid)
            # PLAN-011 receipts bind the subentry's own chain (the validator
            # also accepts the legacy aggregate shape for frozen receipts).
            expected = node_authoring.declared_sources(ex_dir, ex, sub)
            self.assertEqual(set(rec["sources"]), expected)

    def test_gallery_routes_registered_subentries(self):
        self.assertTrue(gallery.node_authoring.is_registered("g02/main"))
        self.assertTrue(gallery.node_authoring.is_registered("g03/3d"))
        self.assertFalse(gallery.node_authoring.is_registered("g02/other"))


if __name__ == "__main__":
    unittest.main()
