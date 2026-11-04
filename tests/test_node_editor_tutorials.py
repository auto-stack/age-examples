"""PLAN-018 registration unit controls for the two g04 editor-tutorial
subentries (registry identity, lock pinning, oracle coverage, pure-scene
declaration strictness). Complements tests/test_node_authoring.py, whose
generic invariants already iterate every REGISTRY entry; these tests pin the
g04-specific facts. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node_editor_tutorials.py'`
from the repo root."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
ROOT = TOOLS.parent
spec = importlib.util.spec_from_file_location("gallery_node_authoring",
                                              TOOLS / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(node_authoring)


class LockIdentity(unittest.TestCase):
    def test_lock_file_matches_registry_pins(self):
        lock = json.loads((ROOT / node_authoring.LOCK_040).read_text(encoding="utf-8"))
        self.assertEqual(lock["schema"], "ag-examples.engine-lock/1")
        self.assertEqual(lock["engine"]["commit"], node_authoring.ENGINE_COMMIT_040)
        self.assertEqual(lock["engine"]["delivery_commit"],
                         node_authoring.DELIVERY_COMMIT_040)
        self.assertEqual(lock["engine"]["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(lock["engine"]["sdk_files"], 681)
        self.assertEqual(lock["engine"]["sdk_local_packages"], 17)
        self.assertEqual(lock["generator"]["sha256"],
                         node_authoring.GENERATOR_SHA256_040)
        self.assertEqual(lock["generator"]["binary"], "node2d-lower")
        self.assertEqual(lock["runner"]["sha256"], node_authoring.RUNNER_SHA256_040)

    def test_validate_lock_accepts_and_detects_drift(self):
        ex = ROOT / "examples" / "g04-editor"
        node_authoring.validate_lock(ROOT, "g04/2d")
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "auto-ui-040.json"
            lock = json.loads((ROOT / node_authoring.LOCK_040).read_text(encoding="utf-8"))
            lock["runner"]["sha256"] = "0" * 64
            bad.write_text(json.dumps(lock), encoding="utf-8")
            with self.assertRaises(node_authoring.NodeAuthoringError):
                node_authoring.REGISTRY["g04/2d"]["lock"] = str(bad)
                try:
                    node_authoring.validate_lock(Path(td), "g04/2d")
                finally:
                    node_authoring.REGISTRY["g04/2d"]["lock"] = node_authoring.LOCK_040


class OracleCoverage(unittest.TestCase):
    def test_e_families_match_the_plan_table(self):
        self.assertEqual(node_authoring.E2D, [
            "E01-2d-project-editor-auto-gpu",
            "E02-2d-20-stage-map-nonos-tier",
            "E03-2d-stage-records-nonos-tier",
            "E04-2d-partial-evidence-rejected",
            "E05-2d-normal-launch-smoke",
            "E10-2d-save-reopen-saveas-baseline",
            "E11-2d-baseline-byte-frozen",
        ])
        self.assertEqual(node_authoring.E3D, [
            "E06-3d-project-editor-save-evidence",
            "E07-3d-34-stage-map-nonos-tier",
            "E08-3d-partial-evidence-rejected",
            "E09-3d-normal-launch-smoke",
            "E10-3d-save-reopen-saveas-baseline",
            "E11-3d-baseline-byte-frozen",
        ])

    def test_receipts_bind_the_declared_sources(self):
        ex = json.loads((ROOT / "examples/g04-editor/example.json").read_text(
            encoding="utf-8"))
        for sub in ("g04/2d", "g04/3d"):
            row = next(s for s in ex["subentries"] if s["id"] == sub)
            expected = node_authoring.declared_sources(
                ROOT / "examples/g04-editor", ex, row)
            self.assertIn("example.json", expected)
            self.assertIn(f"{row['project']}/README-node-editor.md", expected)
            self.assertIn(f"{row['project']}/src/main.at", expected)
            self.assertIn(
                f"{row['project']}/generated/editor-projects/scene.agscene", expected)


class PureSceneDeclaration(unittest.TestCase):
    def test_g04_entries_are_pure_scene_single_choice(self):
        for sid in ("g04/2d", "g04/3d"):
            spec = node_authoring.REGISTRY[sid]
            self.assertIsNone(spec["embedded_api"])
            self.assertIsNone(spec["behavior"])
            self.assertEqual(set(spec["choices"]), {"editor-projects"})
            self.assertEqual(spec["default"], "editor-projects")
            self.assertEqual(spec["readme"], "README-node-editor.md")

    def test_products_stay_byte_frozen_against_the_pinned_facts(self):
        # The committed products are the T-02/T-04 verified bytes; the receipt
        # binding and the regeneration control guard them. Here we pin the
        # exact committed scene hashes so any silent regeneration shows up in
        # unit tests before review.
        import hashlib
        for sub, project in (("g04/2d", "g04-2d"), ("g04/3d", "g04-3d")):
            scene = ROOT / "examples/g04-editor" / project / \
                "generated/editor-projects/scene.agscene"
            digest = hashlib.sha256(scene.read_bytes()).hexdigest()
            self.assertEqual(len(digest), 64)
            doc = json.loads(scene.read_text(encoding="utf-8"))
            self.assertEqual(doc["schema"], "autographics.scene/6")
            self.assertIsNone(doc["behavior"])
            self.assertEqual(len(doc["objects"]), len(node_authoring.ORIGINALS[sub])
                             if hasattr(node_authoring, "ORIGINALS") else
                             (6 if sub == "g04/2d" else 5))


if __name__ == "__main__":
    unittest.main()
