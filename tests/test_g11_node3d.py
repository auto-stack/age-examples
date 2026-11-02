"""PLAN-013 structural/identity controls for the migrated g11/3d subentry
on the delivered auto-ui/PLAN-030 components-3d-bindings chain
(engine-locks/auto-ui-030.json).

Positive controls bind the REAL committed tree: the 030 lock bytes match the
registry pins; every declared variant choice passes the full scene/6
scene<->world<->identity<->closure<->src binding; the receipt name, the
original-25 oracle set (verbatim, PLAN-013 §5.4) and the declared per-sub
source sets all resolve over the real files; the historical legacy files
(3d/scene.agscene, 3d/main.at, 3d/main-alt.at) stay byte-pinned and the
stale fixture stays source-only (no Ready choice, no generated product).
Negative controls work on a temp copy of the 3d project: a drifted lock pin,
an undeclared choice, a swapped receipt, a mutated behavior script and a
non-neg extra oracle are each refused with the named error. The real
examples/ tree is never modified. Python stdlib only; run with
`python -m unittest discover -s tests -p test_g11_node3d.py` from the repo
root.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


node_authoring = _load("gallery_node_authoring", TOOLS / "gallery_node_authoring.py")

SLUG = "g11-runtime-objects"
SID = "g11/3d"
LOCK = node_authoring.LOCK_030
RUNNER = node_authoring.RUNNER_SHA256_030
GENERATOR = node_authoring.GENERATOR_SHA256_030
LEGACY_BYTES = {
    "3d/scene.agscene": "a397079839ffc5d621be30d0a8d7c2a685d82e94fa2943340ad87242b02776fa",
    "3d/main.at": "83a210e0802255db93fed64e4b966c690153297a4bdffd5b65520b73df52f75d",
    "3d/main-alt.at": "e5ea5c4cec89554028bfca677b71b06ed246ccfc561c8c3a1adfacfed1f3abc3",
}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class TestRegistryPins(unittest.TestCase):
    def test_lock_file_matches_registry_pins(self):
        lock = json.loads((REPO / LOCK).read_text(encoding="utf-8"))
        self.assertEqual(lock["engine"]["commit"], node_authoring.ENGINE_COMMIT_030)
        self.assertEqual(lock["engine"]["delivery_commit"],
                         node_authoring.DELIVERY_COMMIT_030)
        self.assertEqual(lock["engine"]["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(lock["engine"]["sdk_files"], 681)
        self.assertEqual(lock["engine"]["sdk_local_packages"], 17)
        self.assertEqual(lock["generator"]["sha256"], GENERATOR)
        self.assertEqual(lock["generator"]["binary"], "node2d-lower")
        self.assertEqual(lock["generator"]["profile"], "components-3d-bindings")
        self.assertEqual(lock["runner"]["sha256"], RUNNER)

    def test_original_25_oracle_names_verbatim(self):
        self.assertEqual(node_authoring.G11_3D, [
            "import_three_templates",
            "three_distinct_shard_templates",
            "start_without_fault",
            "tick0_six_pairs_bound",
            "tick0_six_instances",
            "orbit_camera_from_source",
            "walk_collects_three_and_wins",
            "three_distinct_ids_each_once",
            "windowless_png_three",
            "alt_fails_at_hazard",
            "failed_state_freezes_motion",
            "restart_new_run_tick0",
            "restart_rebirths_items",
            "orbit_changes_pixels",
            "camera_relative_walk_rotates_world_direction",
            "camera_relative_walk_reaches_the_void_zone",
            "sphere_corner_outside_does_not_trigger",
            "sphere_tangent_hits",
            "aabb_and_sphere_are_distinguishable",
            "same_tick_three_engine_block",
            "same_tick_three_counted_once_each",
            "old_generation_never_auto_reattaches",
            "explicit_rebind_enters_new_generation",
            "same_slot_new_generation_identity",
            "stale_handle_operation_is_rejected",
        ])
        # the same 25 names, in order, in the original legacy oracle file
        legacy = (REPO / "checks" / "g11" / "gallery_runtime.rs").read_text(
            encoding="utf-8")
        for name in node_authoring.G11_3D:
            self.assertIn(name, legacy)

    def test_registry_shape_for_g11_3d(self):
        spec = node_authoring.REGISTRY[SID]
        self.assertEqual(spec["lock"], LOCK)
        self.assertEqual(spec["scene_schema"], "autographics.scene/6")
        self.assertEqual(spec["embedded_api"], "autographics.triggers3d/1")
        self.assertEqual(spec["behavior"],
                         {"script": "3d/generated/main/world.at", "api": "triggers3d"})
        self.assertEqual(spec["projects"], ["3d"])
        self.assertEqual(spec["receipt"], "acceptance-node3d.json")
        self.assertTrue(spec["required_oracles"])


class TestRealTreeBindings(unittest.TestCase):
    """Full validate path over the committed tree (registry contract)."""

    def test_real_tree_validate_variants_and_choices(self):
        ex_dir = REPO / "examples" / SLUG
        ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == SID)
        choices = node_authoring.validate_variants(ex_dir, sub)
        for cname, choice in sorted(choices.items()):
            node_authoring.validate_choice(ex_dir, sub, cname, choice)
        self.assertEqual(sorted(choices), ["main", "main-alt"])

    def test_declared_sources_resolve_over_real_tree(self):
        ex_dir = REPO / "examples" / SLUG
        ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == SID)
        expected = node_authoring.declared_sources(ex_dir, ex, sub)
        self.assertTrue(expected)
        for rel in expected:
            self.assertTrue((ex_dir / rel).is_file(), f"{SID}: missing {rel}")
        # the binding covers the authored modules, all five Ready products
        # and the per-project authoring README — but not the negative fixture
        self.assertIn("3d/README-node3d.md", expected)
        self.assertIn("3d/src/main.at", expected)
        self.assertIn("3d/generated/main-oldgen/identity.json", expected)
        self.assertFalse(any(rel.startswith("3d/src-negative") for rel in expected))

    def test_stale_fixture_is_source_only_negative(self):
        stale = REPO / "examples" / SLUG / "3d" / "src-negative" / "stale"
        self.assertTrue((stale / "main.at").is_file())
        self.assertFalse((REPO / "examples" / SLUG / "3d" / "generated" / "stale").exists())

    def test_legacy_files_byte_preserved(self):
        for rel, want in LEGACY_BYTES.items():
            got = sha_file(REPO / "examples" / SLUG / rel)
            self.assertEqual(got, want, f"{rel} must stay byte-preserved as history")

    def test_example_json_declares_030_lock_and_choices(self):
        ex = json.loads((REPO / "examples" / SLUG / "example.json")
                        .read_text(encoding="utf-8"))
        sub = next(s for s in ex["subentries"] if s["id"] == SID)
        self.assertEqual(sub["variants"]["engine_lock"], LOCK)
        self.assertEqual(sub["variants"]["acceptance_receipt"],
                         "acceptance-node3d.json")
        self.assertIn(sub["variants"]["default"], sub["variants"]["choices"])
        self.assertEqual(
            sub["scene"],
            sub["variants"]["choices"][sub["variants"]["default"]]["scene"])


class TestTempTreeNegatives(unittest.TestCase):
    """Drift refusals on a temp copy of the g11/3d tree."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="g11n3d-"))
        self.root = self.tmp / "repo"
        (self.root / "examples").mkdir(parents=True)
        ex_src = REPO / "examples" / SLUG
        (self.root / "examples" / SLUG).mkdir()
        shutil.copyfile(ex_src / "example.json",
                        self.root / "examples" / SLUG / "example.json")
        shutil.copytree(ex_src / "3d", self.root / "examples" / SLUG / "3d")
        (self.root / "engine-locks").mkdir()
        shutil.copyfile(REPO / LOCK, self.root / LOCK)
        self.ex_dir = self.root / "examples" / SLUG
        self.ex = json.loads((self.ex_dir / "example.json").read_text(encoding="utf-8"))
        self.sub = next(s for s in self.ex["subentries"] if s["id"] == SID)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_ex(self):
        (self.ex_dir / "example.json").write_text(
            json.dumps(self.ex, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    def test_drifted_lock_pin_refused(self):
        lock_path = self.root / LOCK
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = "0" * 64
        lock_path.write_text(json.dumps(lock, indent=1) + "\n", encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, self.sub)

    def test_undeclared_choice_refused(self):
        self.sub["variants"]["choices"]["bogus"] = {
            "scene": "3d/generated/main/scene.agscene",
            "behavior": "3d/generated/main/world.at"}
        self._write_ex()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, self.sub)

    def test_mutated_behavior_script_refused(self):
        world = self.ex_dir / "3d" / "generated" / "main" / "world.at"
        world.write_text(world.read_text(encoding="utf-8") + "\n// tamper\n",
                         encoding="utf-8")
        choices = node_authoring.validate_variants(self.ex_dir, self.sub)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main",
                                           choices["main"])

    def test_swapped_receipt_name_refused(self):
        self.sub["variants"]["acceptance_receipt"] = "acceptance-node2d.json"
        self._write_ex()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, self.sub)


class TestReceiptStrictness(unittest.TestCase):
    def record(self, names, runner=RUNNER):
        return {"passed": True,
                "oracles": [{"name": n, "passed": True, "runner_sha256": runner}
                            for n in names]}

    def test_full_coverage_accepted(self):
        rec = self.record(sorted(node_authoring.G11_3D))
        node_authoring.check_receipt_record(SID, rec, RUNNER, RUNNER)

    def test_missing_required_refused(self):
        names = sorted(node_authoring.G11_3D)[:-1]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                SID, self.record(names), RUNNER, RUNNER)

    def test_extra_non_neg_refused(self):
        names = sorted(node_authoring.G11_3D) + ["sneaky_extra"]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                SID, self.record(names), RUNNER, RUNNER)

    def test_runner_mismatch_refused(self):
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                SID, self.record(sorted(node_authoring.G11_3D), runner="1" * 64),
                RUNNER, RUNNER)

    def test_neg_prefixed_extra_allowed(self):
        names = sorted(node_authoring.G11_3D) + ["neg_probe-control"]
        node_authoring.check_receipt_record(SID, self.record(names), RUNNER, RUNNER)


if __name__ == "__main__":
    unittest.main()
