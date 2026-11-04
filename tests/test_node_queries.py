"""PLAN-009 structural/identity negative controls for the g05/2d
node2d-queries subentry (auto-ui PLAN-021 queries-2d consumer).

Asserts the generalized node-authoring contract against the REAL committed
tree: registry lock/choice/oracle pinning for g05/2d, the declared variants
pass validate_variants + validate_choice for all three public variants, the
scene<->world<->identity binding triple with the embedded objects2d/1 API,
closure copies proving their authored src origins, the legacy+1 ordinal role
mapping, receipt strictness (exact required-oracle coverage, neg_* extras
only, no duplicates, runner pin), the declared source set, and tamper
detection on a copied world. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node_queries.py'` from the
repo root.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ROOT / "tools"
spec = importlib.util.spec_from_file_location("gallery_node_authoring",
                                              TOOLS / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(node_authoring)

spec_g = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec_g)
spec_g.loader.exec_module(gallery)

EX = ROOT / "examples" / "g05-queries"
LOCK_REL = node_authoring.LOCK_021
RUNNER = node_authoring.RUNNER_SHA256_021
GENERATOR = node_authoring.GENERATOR_SHA256_021
COMMIT = node_authoring.ENGINE_COMMIT_021


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class RegistryPinning(unittest.TestCase):
    def test_registry_entry_pins_the_021_chain(self):
        spec = node_authoring.entry("g05/2d")
        self.assertEqual(spec["lock"], "engine-locks/auto-ui-021.json")
        self.assertEqual(spec["engine_commit"], COMMIT)
        self.assertEqual(spec["delivery_commit"], COMMIT)
        self.assertEqual(spec["generator"]["sha256"], GENERATOR)
        self.assertEqual(spec["runner_sha256"], RUNNER)
        self.assertEqual(spec["scene_schema"], "autographics.scene/6")
        self.assertEqual(spec["embedded_api"], "autographics.objects2d/1")
        self.assertEqual(sorted(spec["choices"]),
                         ["segment", "segment-changed", "sweep"])
        self.assertEqual(spec["default"], "segment")
        # every legacy obligation family (Q01..Q11) appears in the names
        required = node_authoring.required_oracles("g05/2d")
        for q in ("Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q07", "Q08",
                  "Q09", "Q10", "Q11", "BUDGET"):
            self.assertTrue(any(n.startswith(q) for n in required),
                            f"no required oracle for {q}")

    def test_committed_lock_matches_the_pinned_identity(self):
        lock = node_authoring.validate_lock(ROOT, "g05/2d")
        self.assertEqual(lock["runner"]["sha256"], RUNNER)
        self.assertEqual(lock["engine"]["commit"], COMMIT)
        self.assertEqual(lock["engine"]["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(lock["engine"]["sdk_files"], 681)

    def test_declared_variants_pass_against_the_real_tree(self):
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == "g05/2d")
        choices = node_authoring.validate_variants(EX, sub)
        self.assertEqual(sorted(choices), ["segment", "segment-changed", "sweep"])
        for name, choice in sorted(choices.items()):
            node_authoring.validate_choice(EX, sub, name, choice)

    def test_subentry_scene_names_the_default_choice(self):
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == "g05/2d")
        self.assertEqual(sub["scene"], "g05-2d/generated/segment/scene.agscene")
        self.assertEqual(sub["behavior"],
                         {"script": "g05-2d/generated/segment/world.at", "api": "objects2d"})


class IdentityAndSources(unittest.TestCase):
    def test_role_mapping_is_the_documented_legacy_plus_one(self):
        ident = load(EX / "g05-2d" / "generated" / "segment" / "identity.json")
        self.assertEqual(ident["generator"],
                         "autographics-node2d-pilot plan021 queries-2d")
        self.assertEqual(ident["roles"]["character"], 1)
        scene_objects = ident["roles"]["scene_objects"]
        # legacy ordinal n -> migrated scene object n+2 (ids are 1-based):
        # legacy 0 actor -> runner.body 2, legacy 1 target -> target.body 3,
        # legacy 5 far -> far.body 7.
        self.assertEqual(scene_objects["runner.body"], 2)
        self.assertEqual(scene_objects["target.body"], 3)
        self.assertEqual(scene_objects["far.body"], 7)
        self.assertEqual(len(scene_objects), 7)

    def test_generated_scenes_reproduce_the_original_six_objects(self):
        # embedded T-01 snapshot in the acceptance adapter stays in sync with
        # the generated products (adversarial drift check)
        rs = (ROOT / "checks" / "node2d_queries" / "gallery_runtime.rs").read_text(encoding="utf-8")
        marker = 'const ORIGINAL_OBJECTS: &str = r#"'
        self.assertIn(marker, rs)
        embedded = json.loads(rs.split(marker, 1)[1].split('"#;', 1)[0])["objects"]
        for variant in ("segment", "sweep", "segment-changed"):
            scene = load(EX / "g05-2d" / "generated" / variant / "scene.agscene")
            self.assertEqual(scene["behavior"]["api"], "autographics.objects2d/1")
            self.assertEqual(len(scene["objects"]), 7)
            for i, want in enumerate(embedded):
                got = scene["objects"][i + 1]
                self.assertEqual(got["kind"], want["kind"], f"{variant} object {i} kind")
                self.assertEqual(got["translation"], want["translation"], f"{variant} object {i} t")
                self.assertEqual(got["scale"], want["scale"], f"{variant} object {i} scale")
                self.assertEqual(got["rgba"], want["rgba"], f"{variant} object {i} rgba")
                self.assertEqual(got["visible"], want["visible"], f"{variant} object {i} visible")

    def test_closure_copies_are_the_authored_modules(self):
        project = EX / "g05-2d"
        for variant in ("segment", "sweep", "segment-changed"):
            ident = load(project / "generated" / variant / "identity.json")
            for row in ident["closure"]:
                origin = project / "src" / f"{row['name']}.at"
                copy = project / "generated" / variant / "closure" / f"{row['name']}.at"
                self.assertTrue(origin.is_file(), origin)
                self.assertEqual(origin.read_bytes(), copy.read_bytes(),
                                 f"{variant}/{row['name']} closure drift")

    def test_declared_sources_cover_every_content_file(self):
        # PLAN-017: the per-sub binding (the g05/3d sibling registration
        # extends the example-wide aggregate; each subentry's receipt binds
        # its own chain).
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == "g05/2d")
        expected = node_authoring.declared_sources(EX, ex, sub)
        actual = set()
        for base in ("src", "generated"):
            for p in (EX / "g05-2d" / base).rglob("*"):
                if p.is_file() and "scripts" not in p.parts:
                    actual.add(p.relative_to(EX).as_posix())
        actual.add("example.json")
        actual.add("g05-2d/README-node2d.md")
        self.assertEqual(expected, actual)


class ReceiptStrictness(unittest.TestCase):
    def _record(self, names, runner=RUNNER):
        return {"passed": True,
                "oracles": [{"name": n, "passed": True, "detail": ""} for n in names],
                "sources": {"example.json": "0" * 64}}

    def test_exact_required_coverage_passes(self):
        names = sorted(node_authoring.required_oracles("g05/2d"))
        node_authoring.check_receipt_record("g05/2d", self._record(names), RUNNER, RUNNER)

    def test_missing_oracle_rejected(self):
        names = sorted(node_authoring.required_oracles("g05/2d"))[:-1]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g05/2d", self._record(names), RUNNER, RUNNER)

    def test_non_neg_extra_rejected(self):
        names = sorted(node_authoring.required_oracles("g05/2d")) + ["sneaky_extra"]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g05/2d", self._record(names), RUNNER, RUNNER)

    def test_neg_extra_accepted(self):
        names = sorted(node_authoring.required_oracles("g05/2d")) + ["neg_probe_replay"]
        node_authoring.check_receipt_record("g05/2d", self._record(names), RUNNER, RUNNER)

    def test_duplicate_names_rejected(self):
        names = sorted(node_authoring.required_oracles("g05/2d"))
        names[-1] = names[0]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g05/2d", self._record(names), RUNNER, RUNNER)

    def test_runner_mismatch_rejected(self):
        names = sorted(node_authoring.required_oracles("g05/2d"))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g05/2d", self._record(names), "f" * 64, RUNNER)


class TamperDetection(unittest.TestCase):
    def test_modified_world_copy_breaks_the_binding(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "tampered"
            shutil.copytree(EX / "g05-2d" / "generated" / "segment", work)
            world = work / "world.at"
            text = world.read_text(encoding="utf-8")
            world.write_text(text.replace("var r_reach=20.0", "var r_reach=7.0"),
                             encoding="utf-8")
            doc = load(work / "scene.agscene")
            self.assertNotEqual(doc["behavior"]["source"]["sha256"],
                                gallery.sha256_file(world))
            ident = load(work / "identity.json")
            self.assertNotEqual(ident["user_source_sha256"],
                                gallery.sha256_file(world))


if __name__ == "__main__":
    unittest.main()
