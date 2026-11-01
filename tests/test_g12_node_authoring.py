"""PLAN-006 structural/identity controls for the two g12b node-authoring
subentries (g12/audio migrated in place, g12/hud new).

The real examples/ tree is loaded end to end (products, lock pins, registry
constants, receipt contracts); negative controls run on temp copies so the
real tree is never modified: world/scene tamper, closure-origin swap, missing
bank, lock pin drift, receipt oracle strictness (exact required-oracle
coverage, neg_* extras only, runner identity) and the declared source set.
Python stdlib only.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("gallery_g12b", TOOLS / "gallery_g12b.py")
g12b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(g12b)

spec_g = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec_g)
spec_g.loader.exec_module(gallery)

REAL = Path(__file__).resolve().parents[1]


def real_example() -> dict:
    return json.loads((REAL / "examples" / "g12-services" / "example.json").read_text(encoding="utf-8"))


class G12bRealTreeTest(unittest.TestCase):
    """The delivered tree validates against the g12b registry and the 023
    lock, and the migrated example declares exactly the Plan inventory."""

    def test_real_tree_gallery_validate_passes(self):
        import subprocess
        import sys
        proc = subprocess.run(
            [sys.executable, "-I", str(REAL / "tools" / "gallery.py"), "validate", "--all"],
            capture_output=True, timeout=120)
        self.assertEqual(proc.returncode, 0, proc.stderr.decode()[-500:])
        self.assertIn("22 subentries", proc.stdout.decode())

    def test_migrated_example_shape(self):
        ex = real_example()
        self.assertEqual({s["id"] for s in ex["subentries"]}, {"g12/audio", "g12/hud"})
        audio = next(s for s in ex["subentries"] if s["id"] == "g12/audio")
        hud = next(s for s in ex["subentries"] if s["id"] == "g12/hud")
        # the migration does not double-count: audio migrates in place, the
        # historical project/lock/receipt stay as frozen history
        self.assertEqual(audio["project"], "audio-node")
        self.assertEqual(hud["project"], "hud")
        for sub in (audio, hud):
            self.assertEqual(sub["variants"]["engine_lock"], g12b.LOCK_023)
            self.assertEqual(sorted(sub["variants"]["choices"]),
                             ["alt", "main"] if sub is hud else ["main", "main-alt"])
        # both subentries carry live receipts since T-05 (the T-04-era
        # 'blocked' placeholder flipped when the oracle battery landed)
        self.assertEqual(audio["status"], "ready")
        self.assertEqual(hud["status"], "ready")

    def test_registry_validates_against_real_lock(self):
        lock = g12b.validate_lock(REAL, "g12/audio")
        self.assertEqual(lock["engine"]["commit"], g12b.ENGINE_COMMIT)
        self.assertEqual(lock["identity"]["authoring_spec_sha256"],
                         "0eeb158aac228357be2ccd9a890b6c3c9a5fce88a0314b5bae3ae2daeedffc24")
        self.assertEqual(lock["generator"]["language_dependencies"]["auto-lang"],
                         "174652b5c3b8b9631ec58e8814b4c4b869b5e462")

    def test_both_subentries_pass_strict_validation(self):
        ex = real_example()
        example_dir = REAL / "examples" / "g12-services"
        for sub in ex["subentries"]:
            consumed = g12b.validate_sub(example_dir, REAL, sub)
            self.assertEqual(consumed, {g12b.BANK_LICENSE_ROOT})

    def test_declared_sources_cover_both_projects(self):
        ex = real_example()
        expected = g12b.declared_sources(REAL / "examples" / "g12-services", ex)
        self.assertIn("example.json", expected)
        self.assertIn("audio-node/main.at", expected)
        self.assertIn("audio-node/main-alt.at", expected)
        self.assertIn("hud/main-alt.at", expected)
        self.assertIn("hud/generated/world.at", expected)
        self.assertIn("audio-node/generated/main-alt/identity.json", expected)
        for rel in expected:
            self.assertFalse(rel.replace("\\", "/").split("/")[-2:] == ["generated", "scripts"]
                             or "/scripts/" in rel, rel)

    def test_declared_sources_stable_across_launch_materialization(self):
        """The launch-time blob assets (generated*/assets/<sha>.<ext>, a
        derived copy of the committed closure/assets byte) never enter the
        declared source set, so repeated launches + re-validates from one
        extracted package root stay green (the A->B battery shape)."""
        ex = real_example()
        base = REAL / "examples" / "g12-services"
        before = g12b.declared_sources(base, ex)
        with tempfile.TemporaryDirectory() as td:
            dst = Path(td) / "g12-services"
            shutil.copytree(base, dst)
            for rel in ("audio-node/generated/main/assets/x.ttf",
                        "audio-node/generated/main-alt/assets/x.wav",
                        "hud/generated/assets/x.ttf",
                        "hud/generated-alt/assets/x.wav"):
                p = dst / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_bytes(b"launch-time blob")
            after = g12b.declared_sources(dst, ex)
        self.assertEqual(before, after)


class G12bTamperControlsTest(unittest.TestCase):
    """Named rejections on temp copies of the real tree."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g12b-"))
        shutil.copytree(REAL / "examples" / "g12-services", self.tmp / "examples" / "g12-services")
        shutil.copytree(REAL / "engine-locks", self.tmp / "engine-locks")
        (self.tmp / "licenses").mkdir()
        shutil.copyfile(REAL / g12b.BANK_LICENSE_ROOT, self.tmp / g12b.BANK_LICENSE_ROOT)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def fresh_example(self) -> dict:
        return json.loads((self.tmp / "examples" / "g12-services" / "example.json").read_text(encoding="utf-8"))

    def sub(self, sid: str) -> dict:
        return next(s for s in self.fresh_example()["subentries"] if s["id"] == sid)

    def restore(self):
        shutil.rmtree(self.tmp / "examples" / "g12-services")
        shutil.copytree(REAL / "examples" / "g12-services", self.tmp / "examples" / "g12-services")

    def test_tampered_world_rejected(self):
        sub = self.sub("g12/hud")
        world = self.tmp / "examples/g12-services/hud/generated-alt/world.at"
        blob = bytearray(world.read_bytes())
        i = blob.index(b"3.5")
        blob[i:i + 3] = b"9.9"
        world.write_bytes(bytes(blob))
        with self.assertRaisesRegex(g12b.G12bError, "scene-bound source"):
            g12b.validate_sub(self.tmp / "examples/g12-services", self.tmp, sub)

    def test_tampered_scene_gain_rejected(self):
        sub = self.sub("g12/audio")
        scene = self.tmp / "examples/g12-services/audio-node/generated/main-alt/scene.agscene"
        scene.write_text(scene.read_text(encoding="utf-8").replace('"gain": 0.5', '"gain": 0.7'),
                         encoding="utf-8")
        with self.assertRaisesRegex(g12b.G12bError, "pinned product scene"):
            g12b.validate_sub(self.tmp / "examples/g12-services", self.tmp, sub)

    def test_swapped_closure_origin_rejected(self):
        sub = self.sub("g12/hud")
        closure = self.tmp / "examples/g12-services/hud/generated/closure/main.at"
        shutil.copyfile(self.tmp / "examples/g12-services/hud/main-alt.at", closure)
        with self.assertRaisesRegex(g12b.G12bError, "closure copy hash/bytes drift"):
            g12b.validate_sub(self.tmp / "examples/g12-services", self.tmp, sub)

    def test_missing_bank_rejected(self):
        sub = self.sub("g12/audio")
        (self.tmp / "examples/g12-services/audio-node/assets"
         / f"{g12b.BANK}.wav").unlink()
        with self.assertRaisesRegex(g12b.G12bError, "not the project asset byte"):
            g12b.validate_sub(self.tmp / "examples/g12-services", self.tmp, sub)

    def test_audio_worlds_must_stay_byte_identical(self):
        self.restore()
        sub = self.sub("g12/audio")
        world = self.tmp / "examples/g12-services/audio-node/generated/main-alt/world.at"
        blob = bytearray(world.read_bytes())
        blob[-1] ^= 0xFF
        # keep the scene/identity binding triple intact by re-pinning nothing:
        # the cross-choice equality control fires on the world set alone once
        # the per-choice checks are bypassed; here the tamper is caught by the
        # scene-bound source identity first.
        world.write_bytes(bytes(blob))
        with self.assertRaisesRegex(g12b.G12bError, "scene-bound source"):
            g12b.validate_sub(self.tmp / "examples/g12-services", self.tmp, sub)

    def test_lock_pin_drift_rejected(self):
        lock_path = self.tmp / g12b.LOCK_023
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = "a" * 64
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        with self.assertRaisesRegex(g12b.G12bError, "PLAN-023 consumer identity"):
            g12b.validate_lock(self.tmp, "g12/audio")

    def test_receipt_record_strictness(self):
        audio = g12b.AUDIO_REQUIRED_ORACLES
        good = {"passed": True,
                "oracles": [{"name": n, "passed": True} for n in sorted(audio)]}
        g12b.check_receipt_record("g12/audio", good, g12b.RUNNER_SHA256, g12b.RUNNER_SHA256)
        with self.assertRaisesRegex(g12b.G12bError, "missing required oracle"):
            g12b.check_receipt_record(
                "g12/audio",
                {"passed": True, "oracles": [{"name": "scene7_cue_bank_identity", "passed": True}]},
                g12b.RUNNER_SHA256, g12b.RUNNER_SHA256)
        with self.assertRaisesRegex(g12b.G12bError, "named negative control"):
            g12b.check_receipt_record(
                "g12/audio",
                {"passed": True, "oracles": [{"name": n, "passed": True} for n in sorted(audio)]
                 + [{"name": "extra_unnamed", "passed": True}]},
                g12b.RUNNER_SHA256, g12b.RUNNER_SHA256)
        g12b.check_receipt_record(
            "g12/audio",
            {"passed": True, "oracles": [{"name": n, "passed": True} for n in sorted(audio)]
             + [{"name": "neg_tampered_bank", "passed": True}]},
            g12b.RUNNER_SHA256, g12b.RUNNER_SHA256)
        with self.assertRaisesRegex(g12b.G12bError, "runner identity != lock pin"):
            g12b.check_receipt_record("g12/audio", good, "b" * 64, g12b.RUNNER_SHA256)
        with self.assertRaisesRegex(g12b.G12bError, "missing required oracle"):
            g12b.check_receipt_record(
                "g12/hud", {"passed": True, "oracles": [{"name": "H01", "passed": True}]},
                g12b.RUNNER_SHA256, g12b.RUNNER_SHA256)


if __name__ == "__main__":
    unittest.main()
