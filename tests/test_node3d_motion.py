"""PLAN-012 structural/identity controls for the three migrated motion
subentries (g07/layout-a, g07/layout-b, g08/3d) on the delivered auto-ui/
PLAN-027 components-3d-runtime chain (ag-012 rebuild lock).

Positive controls bind the REAL committed tree: the r2 lock bytes match the
registry pins; every declared variant choice passes the full scene/6
scene<->world<->identity<->closure<->src binding; the receipt name, oracle
sets (the 24 original PLAN-880 names verbatim, 9+2+13) and the declared
per-sub source sets all resolve over the real files. Negative controls work
on a temp copy of one example: a drifted lock pin, an undeclared choice, a
swapped receipt, a mutated behavior script and a non-neg extra oracle are
each refused with the named error. The real examples/ tree is never
modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node3d_motion.py'` from the
repo root.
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
gallery = _load("gallery", TOOLS / "gallery.py")

LOCK = node_authoring.LOCK_027_R2
RUNNER = node_authoring.RUNNER_SHA256_027_R2
GENERATOR = node_authoring.GENERATOR_SHA256_027_R2
MOTION_SIDS = ("g07/layout-a", "g07/layout-b", "g08/3d")


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class TestRegistryPins(unittest.TestCase):
    def test_lock_file_matches_registry_pins(self):
        lock = json.loads((REPO / LOCK).read_text(encoding="utf-8"))
        self.assertEqual(lock["engine"]["commit"], node_authoring.ENGINE_COMMIT_027)
        self.assertEqual(lock["engine"]["delivery_commit"], node_authoring.DELIVERY_COMMIT_027)
        self.assertEqual(lock["engine"]["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(lock["engine"]["sdk_files"], 681)
        self.assertEqual(lock["engine"]["sdk_local_packages"], 17)
        self.assertEqual(lock["generator"]["sha256"], GENERATOR)
        self.assertEqual(lock["generator"]["binary"], "node2d-lower")
        self.assertEqual(lock["runner"]["sha256"], RUNNER)
        # the frozen first 027 build stays untouched for the g02/g03 receipts
        old = json.loads((REPO / node_authoring.LOCK_027).read_text(encoding="utf-8"))
        self.assertEqual(old["generator"]["sha256"], node_authoring.GENERATOR_SHA256_027)
        self.assertEqual(old["runner"]["sha256"], node_authoring.RUNNER_SHA256_027)
        self.assertNotEqual(old["generator"]["sha256"], GENERATOR)
        self.assertNotEqual(old["runner"]["sha256"], RUNNER)

    def test_original_24_oracle_names_verbatim(self):
        self.assertEqual(node_authoring.G07_A, [
            "import_layout_a", "forward_moves_on_z", "supported_on_ground",
            "windowless_png", "frozen_input_still", "speed4_to_5_sensitive",
            "diagonal_normalized", "x_wall_stops", "jump_edge_once"])
        self.assertEqual(node_authoring.G07_B,
                         ["import_layout_b", "pit_fall_divergence"])
        self.assertEqual(node_authoring.G08_3D, [
            "orbit_config_from_source", "vp_identity_tick0",
            "forward_and_copublished_vp", "yaw90_viewport",
            "world_motion_rotates_with_orbit", "orbit_changes_pixels",
            "paused_zoom_dropped", "zoom_clamps_at_ceiling",
            "stop_restores_document", "restart_at_original_position",
            "alt_projection_config", "alt_vp_ortho",
            "neg_world_axis_source_distinguished"])
        total = set(node_authoring.G07_A) | set(node_authoring.G07_B) | set(node_authoring.G08_3D)
        self.assertEqual(len(total), 24)

    def test_registry_shape_for_motion_entries(self):
        for sid in MOTION_SIDS:
            spec = node_authoring.REGISTRY[sid]
            self.assertEqual(spec["lock"], LOCK)
            self.assertEqual(spec["scene_schema"], "autographics.scene/6")
            self.assertTrue(spec["behavior"] is not None)
            self.assertTrue(spec["required_oracles"])
        self.assertEqual(
            node_authoring.REGISTRY["g07/layout-a"]["embedded_api"],
            "autographics.character3d/1")
        self.assertEqual(
            node_authoring.REGISTRY["g08/3d"]["embedded_api"],
            "autographics.runtime_camera3d/1")
        self.assertEqual(node_authoring.REGISTRY["g07/layout-a"]["receipt"],
                         "acceptance-node3d.json")
        self.assertEqual(node_authoring.REGISTRY["g07/layout-b"]["receipt"],
                         "acceptance-node3d-b.json")


class TestRealTreeBindings(unittest.TestCase):
    """Full validate path over the committed tree (gallery helper + registry)."""

    def test_real_tree_validate_variants_and_choices(self):
        root = REPO
        for slug, sid in (("g07-character3d", "g07/layout-a"),
                          ("g07-character3d", "g07/layout-b"),
                          ("g08-runtime-cameras", "g08/3d")):
            ex_dir = root / "examples" / slug
            ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
            sub = next(s for s in ex["subentries"] if s["id"] == sid)
            choices = node_authoring.validate_variants(ex_dir, sub)
            for cname, choice in sorted(choices.items()):
                node_authoring.validate_choice(ex_dir, sub, cname, choice)

    def test_declared_sources_resolve_over_real_tree(self):
        for slug, sid in (("g07-character3d", "g07/layout-a"),
                          ("g07-character3d", "g07/layout-b"),
                          ("g08-runtime-cameras", "g08/3d")):
            ex_dir = REPO / "examples" / slug
            ex = json.loads((ex_dir / "example.json").read_text(encoding="utf-8"))
            sub = next(s for s in ex["subentries"] if s["id"] == sid)
            expected = node_authoring.declared_sources(ex_dir, ex, sub)
            self.assertTrue(expected)
            for rel in expected:
                self.assertTrue((ex_dir / rel).is_file(), f"{sid}: missing {rel}")

    def test_example_json_declares_r2_lock_and_choices(self):
        for slug, sids in (("g07-character3d", {"g07/layout-a", "g07/layout-b"}),
                           ("g08-runtime-cameras", {"g08/3d"})):
            ex = json.loads((REPO / "examples" / slug / "example.json")
                            .read_text(encoding="utf-8"))
            for sub in ex["subentries"]:
                if sub["id"] not in sids:
                    continue
                self.assertEqual(sub["variants"]["engine_lock"], LOCK)
                self.assertIn(sub["variants"]["default"], sub["variants"]["choices"])
                self.assertEqual(
                    sub["scene"],
                    sub["variants"]["choices"][sub["variants"]["default"]]["scene"])


class TestTempTreeNegatives(unittest.TestCase):
    """Drift refusals on a temp copy of the g07 example tree."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="n3dm-"))
        self.root = self.tmp / "repo"
        (self.root / "examples").parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(REPO / "examples" / "g07-character3d",
                        self.root / "examples" / "g07-character3d")
        (self.root / "engine-locks").mkdir()
        for name in (LOCK, node_authoring.LOCK_027):
            shutil.copyfile(REPO / name, self.root / name)
        self.ex_dir = self.root / "examples" / "g07-character3d"
        self.ex = json.loads((self.ex_dir / "example.json").read_text(encoding="utf-8"))
        self.sub = next(s for s in self.ex["subentries"] if s["id"] == "g07/layout-a")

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
            "scene": "layout-a/generated/main/scene.agscene",
            "behavior": "layout-a/generated/main/world.at"}
        self._write_ex()
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(self.ex_dir, self.sub)

    def test_mutated_behavior_script_refused(self):
        world = self.ex_dir / "layout-a" / "generated" / "main" / "world.at"
        world.write_text(world.read_text(encoding="utf-8") + "\n// tamper\n",
                         encoding="utf-8")
        choices = node_authoring.validate_variants(self.ex_dir, self.sub)
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_choice(self.ex_dir, self.sub, "main", choices["main"])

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
        rec = self.record(sorted(node_authoring.G07_A))
        node_authoring.check_receipt_record("g07/layout-a", rec, RUNNER, RUNNER)

    def test_missing_required_refused(self):
        names = sorted(node_authoring.G07_A)[:-1]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                "g07/layout-a", self.record(names), RUNNER, RUNNER)

    def test_extra_non_neg_refused(self):
        names = sorted(node_authoring.G07_A) + ["sneaky_extra"]
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                "g07/layout-a", self.record(names), RUNNER, RUNNER)

    def test_runner_mismatch_refused(self):
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record(
                "g07/layout-a", self.record(sorted(node_authoring.G07_A),
                                            runner="1" * 64),
                RUNNER, RUNNER)

    def test_neg_prefixed_extra_allowed(self):
        names = sorted(node_authoring.G07_A) + ["neg_probe-control"]
        node_authoring.check_receipt_record(
            "g07/layout-a", self.record(names), RUNNER, RUNNER)


if __name__ == "__main__":
    unittest.main()
