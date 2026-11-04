"""PLAN-017 structural/identity negative controls for the g05/3d
queries-3d subentry (auto-ui PLAN-039 queries-3d consumer).

Asserts the generalized node-authoring contract against the REAL committed
tree: registry lock/choice/oracle pinning for g05/3d, the declared variants
pass validate_variants + validate_choice for all three public variants (the
content-derived behavior/3|4 embedded-api pair), the scene<->world<->
identity binding triple, closure copies proving their authored src origins,
the documented legacy->generated row mapping (both the identity.json roles
and the embedded fidelity snapshot in the acceptance adapter), receipt
strictness (exact required-oracle coverage, neg_* extras only, no
duplicates, runner pin), the declared source set, and tamper detection on a
copied world. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node3d_queries.py'` from the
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
LOCK_REL = node_authoring.LOCK_039
RUNNER = node_authoring.RUNNER_SHA256_039
GENERATOR = node_authoring.GENERATOR_SHA256_039
COMMIT = node_authoring.ENGINE_COMMIT_039
SUB = "g05/3d"


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


class RegistryPinning(unittest.TestCase):
    def test_registry_entry_pins_the_039_chain(self):
        spec = node_authoring.entry(SUB)
        self.assertEqual(spec["lock"], "engine-locks/auto-ui-039.json")
        self.assertEqual(spec["engine_commit"], COMMIT)
        self.assertEqual(spec["delivery_commit"], COMMIT)
        self.assertEqual(spec["generator"]["sha256"], GENERATOR)
        self.assertEqual(spec["runner_sha256"], RUNNER)
        self.assertEqual(spec["scene_schema"], "autographics.scene/6")
        # PLAN-039 section 4: the behavior api derives from the content -
        # sweep handlers lower to /4, everything else to /3.
        self.assertEqual(sorted(spec["embedded_api"]),
                         ["autographics.behavior/3", "autographics.behavior/4"])
        self.assertEqual(sorted(spec["choices"]),
                         ["segment", "segment-changed", "sweep"])
        self.assertEqual(spec["default"], "segment")
        self.assertEqual(spec["receipt"], "acceptance-node3d-queries.json")
        self.assertEqual(spec["readme"], "README-node3d-queries.md")
        # every legacy obligation family (Q01..Q11) appears in the names
        required = node_authoring.required_oracles(SUB)
        for q in ("Q01", "Q02", "Q03", "Q04", "Q05", "Q06", "Q07", "Q08",
                  "Q09", "Q10", "Q11", "BUDGET", "V01"):
            self.assertTrue(any(n.startswith(q) for n in required),
                            f"no required oracle for {q}")

    def test_committed_lock_matches_the_pinned_identity(self):
        lock = node_authoring.validate_lock(ROOT, SUB)
        self.assertEqual(lock["runner"]["sha256"], RUNNER)
        self.assertEqual(lock["engine"]["commit"], COMMIT)
        self.assertEqual(lock["engine"]["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(lock["engine"]["sdk_files"], 681)
        # the lock names the canonical spec and its landed sha
        self.assertEqual(lock["engine"]["canonical_spec"],
                         "docs/specs/auto-graphics/node3d-queries-and-mixed-markers.md")

    def test_declared_variants_pass_against_the_real_tree(self):
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == SUB)
        choices = node_authoring.validate_variants(EX, sub)
        self.assertEqual(sorted(choices), ["segment", "segment-changed", "sweep"])
        for name, choice in sorted(choices.items()):
            node_authoring.validate_choice(EX, sub, name, choice)

    def test_subentry_scene_names_the_default_choice(self):
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == SUB)
        self.assertEqual(sub["scene"], "g05-3d/generated/segment/scene.agscene")
        self.assertEqual(sub["behavior"],
                         {"script": "g05-3d/generated/segment/world.at",
                          "api": "autographics.behavior/3"})


class IdentityAndSources(unittest.TestCase):
    def test_role_mapping_is_the_documented_zero_based_row_map(self):
        ident = load(EX / "g05-3d" / "generated" / "segment" / "identity.json")
        self.assertEqual(ident["generator"],
                         "autographics-node2d-pilot plan039 queries-3d")
        roles = ident["roles"]["scene_rows"]
        # legacy doc ids group10/actor1/target2/door3/marker4/far5/point6 ->
        # generated doc ids 1..7; the zero-based ordinals the lowered world
        # addresses:
        self.assertEqual(roles,
                         {"movers": 0, "actor": 1, "target": 2, "door": 3,
                          "far": 4, "marker": 5, "point_marker": 6})

    def test_generated_scenes_reproduce_the_original_scene(self):
        # embedded T-01 snapshot in the acceptance adapter stays in sync with
        # the generated products (adversarial drift check), under the
        # documented id mapping 10->1, 1->2, 2->3, 3->4, 4->6, 5->5, 6->7
        rs = (ROOT / "checks" / "node3d_queries" / "gallery_runtime.rs").read_text(encoding="utf-8")
        marker = 'const ORIGINAL_SCENE: &str = r#"'
        self.assertIn(marker, rs)
        embedded = json.loads(rs.split(marker, 1)[1].split('"#;', 1)[0])
        mapping = {10: 1, 1: 2, 2: 3, 3: 4, 4: 6, 5: 5, 6: 7}
        for variant in ("segment", "sweep", "segment-changed"):
            scene = load(EX / "g05-3d" / "generated" / variant / "scene.agscene")
            want_api = ("autographics.behavior/4" if variant == "sweep"
                        else "autographics.behavior/3")
            self.assertEqual(scene["behavior"]["api"], want_api, variant)
            self.assertEqual(len(scene["objects"]), 6, variant)
            self.assertEqual(len(scene["groups"]), 1, variant)
            by_id = {o["id"]: o for o in scene["objects"]}
            og = embedded["groups"][0]
            gg = scene["groups"][0]
            self.assertEqual(gg["id"], mapping[og["id"]])
            self.assertEqual(gg["translation"], og["translation"])
            self.assertEqual(gg["dimension"], og["dimension"])
            self.assertEqual(gg["visible"], og["visible"])
            for o in embedded["objects"]:
                if o["id"] == 10:
                    continue
                g = by_id[mapping[o["id"]]]
                for key in ("kind", "translation", "scale", "yaw", "pitch",
                            "rgba", "visible", "resource"):
                    self.assertEqual(g[key], o[key],
                                     f"{variant} legacy {o['id']} field {key}")
                want_parent = 1 if o["id"] == 1 else None
                self.assertEqual(g["parent"], want_parent,
                                 f"{variant} legacy {o['id']} parent")

    def test_closure_copies_are_the_authored_modules(self):
        project = EX / "g05-3d"
        for variant in ("segment", "sweep", "segment-changed"):
            ident = load(project / "generated" / variant / "identity.json")
            for row in ident["closure"]:
                origin = project / "src" / f"{row['name']}.at"
                copy = project / "generated" / variant / "closure" / f"{row['name']}.at"
                self.assertTrue(origin.is_file(), origin)
                self.assertEqual(origin.read_bytes(), copy.read_bytes(),
                                 f"{variant}/{row['name']} closure drift")

    def test_declared_sources_cover_every_content_file(self):
        ex = load(EX / "example.json")
        sub = next(s for s in ex["subentries"] if s["id"] == SUB)
        expected = node_authoring.declared_sources(EX, ex, sub)
        actual = set()
        for base in ("src", "generated"):
            for p in (EX / "g05-3d" / base).rglob("*"):
                if p.is_file() and "scripts" not in p.parts:
                    actual.add(p.relative_to(EX).as_posix())
        actual.add("example.json")
        actual.add("g05-3d/README-node3d-queries.md")
        self.assertEqual(expected, actual)


class ReceiptStrictness(unittest.TestCase):
    def _record(self, names, runner=RUNNER):
        return {"passed": True,
                "oracles": [{"name": n, "passed": True, "detail": ""} for n in names],
                "sources": {"example.json": "0" * 64}}

    def test_exact_required_coverage_passes(self):
        names = sorted(node_authoring.required_oracles(SUB))
        node_authoring.check_receipt_record(SUB, self._record(names), RUNNER, RUNNER)

    def test_missing_oracle_rejected(self):
        names = sorted(node_authoring.required_oracles(SUB))[:-1]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(SUB, self._record(names), RUNNER, RUNNER)

    def test_non_neg_extra_rejected(self):
        names = sorted(node_authoring.required_oracles(SUB)) + ["sneaky_extra"]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(SUB, self._record(names), RUNNER, RUNNER)

    def test_neg_extra_accepted(self):
        names = sorted(node_authoring.required_oracles(SUB)) + ["neg_probe_replay"]
        node_authoring.check_receipt_record(SUB, self._record(names), RUNNER, RUNNER)

    def test_duplicate_names_rejected(self):
        names = sorted(node_authoring.required_oracles(SUB))
        names[-1] = names[0]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(SUB, self._record(names), RUNNER, RUNNER)

    def test_runner_mismatch_rejected(self):
        names = sorted(node_authoring.required_oracles(SUB))
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(SUB, self._record(names), "f" * 64, RUNNER)


class TamperDetection(unittest.TestCase):
    def test_modified_world_copy_breaks_the_binding(self):
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "tampered"
            shutil.copytree(EX / "g05-3d" / "generated" / "segment", work)
            world = work / "world.at"
            text = world.read_text(encoding="utf-8")
            world.write_text(text.replace("var r_reach=4.0", "var r_reach=7.0"),
                             encoding="utf-8")
            doc = load(work / "scene.agscene")
            self.assertNotEqual(doc["behavior"]["source"]["sha256"],
                                gallery.sha256_file(world))
            ident = load(work / "identity.json")
            self.assertNotEqual(ident["user_source_sha256"],
                                gallery.sha256_file(world))


if __name__ == "__main__":
    unittest.main()
