"""PLAN-010 structural/identity negative controls for the two migrated g09
subentries (g09/atlas, g09/character) on the auto-ui/PLAN-022 sprites-2d
chain.

Asserts the registry pins (022 lock, generator/runner shas), the exact 18
historical oracle names (plan §5.3, double-entry), the per-subentry receipt
split, the receipts' source bindings against the real tree's declared source
set, the historical root files' byte freeze (plan §4 hashes included) and the
receipt-record strictness (extra non-neg oracles refused). The real examples/
tree is never modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_node_sprites.py'` from the
repo root.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("gallery_node_authoring",
                                              TOOLS / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec)
spec.loader.exec_module(node_authoring)

ROOT = Path(__file__).resolve().parents[1]
G09 = ROOT / "examples" / "g09-sprites-and-frames"

# plan §5.3: the original 18 oracle names, double-entered here (independent
# of the registry lists) so a registry wording drift fails this test too.
HISTORICAL_ATLAS = [
    "atlas_main_frame_flip_left_right",
    "atlas_transparent_underlay_layer_order",
    "atlas_half_alpha_cpu_gpu_composite",
    "atlas_alt_cadence_same_tick",
    "atlas_flip_negative_control",
    "atlas_destroy_respawn_default_sprite",
    "atlas_stale_handle_rejected",
    "atlas_pause_step_stop_fresh_run",
    "atlas_alpha_negative_control",
]
HISTORICAL_CHARACTER = [
    "character_idle_run_left_right",
    "character_jump_fall_land",
    "character_pose_gpu_pixels",
    "character_reused_capture_negative_control",
    "character_collision_and_camera",
    "character_pause_step_stop_fresh_run",
    "character_main_alt_same_motion",
    "character_wrong_air_run_negative_control",
    "character_budget_32_pass_33_refused",
]
# plan §4: the historical root script hashes (the scene/alt hashes are the
# delivered freeze measured at PLAN-010 T-04; any byte move fails this test).
HISTORICAL_HASHES = {
    "atlas/scene.agscene": "98d4d52b129e00334ce845f9c03ccab59f907b8fcf34301eb5d87473f51403c6",
    "atlas/main.at": "2b89445204b88dd115cbf019564e72609223027ad05343775e7be8686891d9b5",
    "atlas/main-alt.at": "6865b1fae77599ea95b2744edc5385947b4feb70dfad3be6f7d28f2ca0eac5f4",
    "character/scene.agscene": "ad48ca85503e5ed5aee0a3cec9a13283dcd8cd9fa1b7b191d112f48ed2cbfc43",
    "character/main.at": "c051989bfaf353ec870a2e7c92d173103988a2741a60c3fbdb7179c5c26adf06",
    "character/main-alt.at": "3ac7b655a00416cce1644044f9bcd38cf0a1477fbf3b3ec0c48772d7de5ced31",
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


class RegistryPins(unittest.TestCase):
    def test_both_entries_registered_with_022_pins(self):
        for sid in ("g09/atlas", "g09/character"):
            spec = node_authoring.entry(sid)
            self.assertEqual(spec["lock"], "engine-locks/auto-ui-022.json")
            self.assertEqual(spec["engine_commit"], spec["delivery_commit"])
            self.assertEqual(spec["embedded_api"], "autographics.sprites2d/1")
            self.assertEqual(spec["scene_schema"], "autographics.scene/6")
            self.assertEqual(sorted(spec["choices"]), ["alt", "main"])
            self.assertEqual(spec["default"], "main")
            lock = json.loads((ROOT / spec["lock"]).read_text(encoding="utf-8"))
            self.assertEqual(lock["generator"]["sha256"], spec["generator"]["sha256"])
            self.assertEqual(lock["generator"]["profile"], "sprites-2d")
            self.assertEqual(lock["runner"]["sha256"], spec["runner_sha256"])
            self.assertEqual(lock["engine"]["commit"], spec["engine_commit"])

    def test_required_oracles_are_the_18_historical_names(self):
        self.assertEqual(sorted(node_authoring.required_oracles("g09/atlas")),
                         sorted(HISTORICAL_ATLAS))
        self.assertEqual(sorted(node_authoring.required_oracles("g09/character")),
                         sorted(HISTORICAL_CHARACTER))
        both = (node_authoring.required_oracles("g09/atlas")
                | node_authoring.required_oracles("g09/character"))
        self.assertEqual(len(both), 18, "the 18 names must stay distinct")

    def test_receipt_files_split_per_subentry(self):
        self.assertEqual(node_authoring.receipt_name("g09/atlas"),
                         "acceptance-node2d-sprites.json")
        self.assertEqual(node_authoring.receipt_name("g09/character"),
                         "acceptance-node2d-sprites-b.json")


class ShippedAcceptanceBinding(unittest.TestCase):
    def test_shipped_receipts_match_registry_and_declared_sources(self):
        example_dir = G09
        ex = json.loads((example_dir / "example.json").read_text(encoding="utf-8"))
        expected_sources = node_authoring.declared_sources(example_dir, ex)
        for sub in ex["subentries"]:
            sid = sub["id"]
            acc = json.loads((ROOT / "previews" / ex["slug"]
                              / sub["variants"]["acceptance_receipt"]).read_text(encoding="utf-8"))
            self.assertEqual(acc["schema"], "ag-examples.acceptance/1")
            self.assertEqual(acc["engine_runner_sha256"],
                             node_authoring.entry(sid)["runner_sha256"])
            self.assertEqual(set(acc["subentries"]), {sid})
            record = acc["subentries"][sid]
            self.assertTrue(record["passed"])
            names = [o["name"] for o in record["oracles"]]
            self.assertEqual(sorted(names),
                             sorted(node_authoring.required_oracles(sid)))
            self.assertEqual(set(record["sources"]), expected_sources)
            for rel, want in record["sources"].items():
                self.assertEqual(sha256_file(example_dir / rel), want,
                                 f"{sid}: source drift: {rel}")

    def test_receipt_record_rejects_extra_non_neg_oracle(self):
        record = {"oracles": [{"name": n, "passed": True} for n in HISTORICAL_ATLAS]
                  + [{"name": "pair_component_state_isolation", "passed": True}]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g09/atlas", record,
                                                node_authoring.RUNNER_SHA256_022,
                                                node_authoring.RUNNER_SHA256_022)

    def test_receipt_record_accepts_exact_coverage(self):
        record = {"oracles": [{"name": n, "passed": True} for n in HISTORICAL_ATLAS]}
        node_authoring.check_receipt_record("g09/atlas", record,
                                            node_authoring.RUNNER_SHA256_022,
                                            node_authoring.RUNNER_SHA256_022)

    def test_receipt_record_rejects_runner_mismatch(self):
        record = {"oracles": [{"name": n, "passed": True} for n in HISTORICAL_ATLAS]}
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.check_receipt_record("g09/atlas", record,
                                                "0" * 64,
                                                node_authoring.RUNNER_SHA256_022)


class HistoricalFreeze(unittest.TestCase):
    def test_historical_root_files_stay_byte_frozen(self):
        for rel, want in HISTORICAL_HASHES.items():
            self.assertEqual(sha256_file(G09 / rel), want,
                             f"historical file moved: {rel}")

    def test_canonical_assets_match_licensed_originals(self):
        for project, sha in (("atlas",
                              "95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1"),
                             ("character",
                              "8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df")):
            src = G09 / project / "src" / "assets" / ("atlas.png" if project == "atlas"
                                                      else "character.png")
            self.assertEqual(sha256_file(src), sha)
            hist = G09 / project / "assets" / f"{sha}.png"
            self.assertEqual(src.read_bytes(), hist.read_bytes(),
                             f"{project}: src asset must be the historical byte")
            lic = ROOT / "licenses" / f"{sha}.LICENSE"
            self.assertTrue(lic.is_file(), f"{project}: license provenance missing")


class VariantsShape(unittest.TestCase):
    def test_wrong_lock_choice_is_refused(self):
        ex = json.loads((G09 / "example.json").read_text(encoding="utf-8"))
        sub = dict(next(s for s in ex["subentries"] if s["id"] == "g09/atlas"))
        sub["variants"] = dict(sub["variants"])
        sub["variants"]["engine_lock"] = "engine-locks/auto-ui-019.json"
        with self.assertRaises(node_authoring.NodeAuthoringError):
            node_authoring.validate_variants(G09, sub)


if __name__ == "__main__":
    unittest.main()
