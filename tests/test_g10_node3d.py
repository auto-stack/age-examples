"""PLAN-015 structural/identity controls for the migrated g10/textures +
g10/animation subentries on the delivered auto-ui/PLAN-034
node3d-presentation chain (engine-locks/auto-ui-034.json).

Positive controls bind the REAL committed tree: the 034 lock bytes match the
registry pins (delivery 93eaa907, generator/runner identities, SDK 681); every
declared variant choice passes the full scene/6
scene<->world<->identity<->closure<->src binding plus the closure-bearing
asset/license checks; the original 17-item oracle sets (9 textures + 8
animation, tools/gallery_g10a|g10b.py ORACLES verbatim) stay registry-pinned;
the original scene closure ids (textures 47fc0bef/76657e13/239a4ea3/663f8482,
animation 6da9227e) reappear in the generated products and every original
object value (kind/translation/scale/rgba/visible/parent) is preserved
modulo the identity.json row mapping; the historical legacy files stay
byte-pinned. Negative controls work on temp copies: a drifted lock pin, an
undeclared choice, a mutated behavior script, a swapped asset byte and a
non-neg extra oracle are each refused with the named error. The real
examples/ tree is never modified. Python stdlib only; run with
`python -m unittest discover -s tests -p test_g10_node3d.py` from the repo
root.
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
TOOLS = REPO / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


node_authoring = _load("gallery_node_authoring", TOOLS / "gallery_node_authoring.py")

SLUG = "g10-textured-models"
ITEM = REPO / "examples" / SLUG
LOCK = node_authoring.LOCK_034
RUNNER = node_authoring.RUNNER_SHA256_034
GENERATOR = node_authoring.GENERATOR_SHA256_034

# §4 original hashes: legacy files stay byte-preserved as history.
LEGACY_BYTES = {
    "textures/scene.agscene": "f5307ffe632a3c1cb3c5c0d3fbb84bf4301aafa6442b332f0d3d154c27f72304",
    "animation/scene.agscene": "960b3bb0d4376cd8b321e265d61a61a48d71e3ebe1c98cae74fd2123a5ace3b5",
    "textures/main.at": "85884cde13af6e6c3de34d681f54e0864709739b0938ba5a014c17bad88545ab",
    "textures/main-alt.at": "d1bf0d4b0c7e59abeab0cc474281ff1b0d46d05e7b90b0668c0ccb2ae2f78ec0",
    "animation/main.at": "0c2985d59ffaa2f19f532d0ab0ef56d207dfc2fb34f51b7987da62f0a89ea556",
    "animation/main-alt.at": "0ad117a7ba45f80b6a96e35d03548e956de015798be839af0a9b1a5023d03ddc",
}

# §5.4 original raw identities: the frozen assets dirs and the alt image.
RAW_IDENTITIES = {
    "78c5ed4da30c5a97f0747a54248bc9de05ba1b3fb6b94be527dd48599f5ef44c": ("textures/assets", "glb", 13352),
    "a3fb8f779a6af1cd75e5a02da77a87546ca8a59f6fe52f79f25179c4a68fd0e5": ("textures/assets", "glb", 22124),
    "0ba84ff43f0fea0a9f0b080cfa1be54ebda36c8c35174d1ac2553ae6da9f65ae": ("textures/assets", "glb", 13276),
    "106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3": ("textures/assets", "png", 10108),
    "6cc329163c9dadf2e531d5095196cc91631823c5b9ddce69f6e2b6690173dc2f": ("textures/assets", "png", 332),
    "f9a8f15627ca0d2060192a429e16dc7145c64a2f2e9315681d42a3f99d99bee3": ("textures/assets", "glb", 3692),
    "7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1": ("animation/assets", "glb", 87624),
}

# §5.3 original scene values: name -> (translation, scale) per project;
# closure ids per original object (values preserved, names/rows re-mapped).
TEX_ORIGINAL_CLOSURES = {
    "47fc0befa3a4b29fe90533fac4f13e90700c2c592ae639c73abe40a859c206b8",
    "76657e1367fe78e3aa69585e4a2d6e462f7ca431a4c17d1b59a1e7fca7d3862e",
    "239a4ea37124b16664125ff424ce3574805449a56c2022aa3689a65c3a2a0ccd",
    "663f848231bb87f7ebe4e05b90f2d8c5651f64ad01a990ebf0dc4c21d0fb7172",
}
TEX_ORIGINAL_VALUES = {
    (-6, 0, 0, 2, 2, 2),
    (0, 0, 0, 4, 4, 4),
    (6, 0, 0, 3, 3, 3),
    (-5, 4, -4, 1.5, 1.5, 1.5),
}
ANIM_ORIGINAL_CLOSURE = "6da9227ee326d34b997e7d859abb0c3f9fc9af3f53659feaa5a48982472fbd9d"


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _example() -> dict:
    return json.loads((ITEM / "example.json").read_text(encoding="utf-8"))


class LockAndRegistry(unittest.TestCase):
    def test_lock_matches_registry_pins(self):
        lock = json.loads((REPO / LOCK).read_text(encoding="utf-8"))
        engine = lock["engine"]
        self.assertEqual(engine["commit"], node_authoring.ENGINE_COMMIT_034)
        self.assertEqual(engine["delivery_commit"], node_authoring.DELIVERY_COMMIT_034)
        self.assertEqual(engine["sdk_pin"], node_authoring.SDK_PIN)
        self.assertEqual(engine["sdk_files"], 681)
        self.assertEqual(engine["sdk_local_packages"], 17)
        self.assertEqual(lock["generator"]["sha256"], GENERATOR)
        self.assertEqual(lock["generator"]["binary"], "node2d-lower")
        self.assertEqual(lock["runner"]["sha256"], RUNNER)

    def test_original_oracle_names_verbatim(self):
        g10a = _load("gallery_g10a", TOOLS / "gallery_g10a.py")
        g10b = _load("gallery_g10b", TOOLS / "gallery_g10b.py")
        self.assertEqual(set(node_authoring.ORACLES_034_TEXTURES), set(g10a.ORACLES))
        self.assertEqual(len(node_authoring.ORACLES_034_TEXTURES), 9)
        self.assertEqual(set(node_authoring.ORACLES_034_ANIMATION), set(g10b.ORACLES))
        self.assertEqual(len(node_authoring.ORACLES_034_ANIMATION), 8)

    def test_both_subentries_registered_with_17_required(self):
        ex = _example()
        for sub in ex["subentries"]:
            self.assertTrue(node_authoring.is_registered(sub["id"]), sub["id"])
        tex = node_authoring.required_oracles("g10/textures")
        anim = node_authoring.required_oracles("g10/animation")
        self.assertEqual(len(tex), 9)
        self.assertEqual(len(anim), 8)
        # duplicated names stay per-subentry (never deduped to 15)
        self.assertTrue({"pause_step_stop_fresh_run", "save_close_reopen_run"} <= tex)
        self.assertTrue({"pause_step_stop_fresh_run", "save_close_reopen_run"} <= anim)


class LegacyAndRawFreeze(unittest.TestCase):
    def test_historical_files_byte_pinned(self):
        for rel, want in LEGACY_BYTES.items():
            self.assertEqual(sha256_file(ITEM / rel), want, rel)

    def test_frozen_raw_asset_dirs_exact(self):
        tex_assets = sorted(p.name for p in (ITEM / "textures/assets").iterdir())
        self.assertEqual(len(tex_assets), 6, tex_assets)
        anim_assets = sorted(p.name for p in (ITEM / "animation/assets").iterdir())
        self.assertEqual(anim_assets,
                         ["106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3.png",
                          "7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1.glb"])
        for digest, (base, ext, size) in RAW_IDENTITIES.items():
            blob = ITEM / base / f"{digest}.{ext}"
            self.assertEqual(blob.stat().st_size, size, digest)
            self.assertEqual(sha256_file(blob), digest, digest)

    def test_raw_union_budget(self):
        raw: dict[str, int] = {}
        for p in (ITEM / "textures/assets").iterdir():
            raw[sha256_file(p)] = p.stat().st_size
        for p in (ITEM / "animation/assets").iterdir():
            raw[sha256_file(p)] = p.stat().st_size
        alt = ITEM / "textures/checker-alt.png"
        raw[sha256_file(alt)] = alt.stat().st_size
        self.assertEqual(len(raw), 8)
        self.assertEqual(sum(raw.values()), 150787)
        self.assertLessEqual(sum(raw.values()), 32 * 1024 * 1024)


class GeneratedProducts(unittest.TestCase):
    def test_all_four_choices_validate(self):
        ex = _example()
        for sub in ex["subentries"]:
            choices = node_authoring.validate_variants(ITEM, sub)
            self.assertEqual(set(choices), {"main", "main-alt"})
            for choice in choices.values():
                node_authoring.validate_choice(ITEM, sub, choice["scene"].split("/")[1], choice)

    def test_original_values_and_closures_preserved(self):
        tex = json.loads((ITEM / "textures/generated/main/scene.agscene").read_text(encoding="utf-8"))
        closures = {a["closure"]["id"] for a in tex["assets"]}
        self.assertEqual(closures, TEX_ORIGINAL_CLOSURES)
        values = set()
        for o in tex["objects"]:
            t, s = o["translation"], o["scale"]
            values.add((t[0], t[1], t[2], s[0], s[1], s[2]))
            self.assertEqual(o["kind"], "model")
            self.assertEqual(o["rgba"], [0.9, 0.3, 0.2, 1.0])
            self.assertIs(o["visible"], True)
            self.assertIsNone(o["parent"])
        self.assertEqual(values, TEX_ORIGINAL_VALUES)
        anim = json.loads((ITEM / "animation/generated/main/scene.agscene").read_text(encoding="utf-8"))
        self.assertEqual({a["closure"]["id"] for a in anim["assets"]}, {ANIM_ORIGINAL_CLOSURE})
        by_pos = {(o["translation"][0], o["translation"][1]): o for o in anim["objects"]}
        hero = by_pos[(0.0, 0.0020000027093020076)]
        self.assertEqual(hero["scale"],
                         [0.6666666534211902, 0.9090908967759002, 1.2598424794780512])
        floor = by_pos[(0.0, -0.5)]
        self.assertEqual((floor["kind"], floor["scale"]),
                         ("cylinder", [10.0, 0.5, 10.0]))

    def test_identity_rows_map_every_object(self):
        for proj, count in (("textures", 4), ("animation", 2)):
            ident = json.loads((ITEM / proj / "generated/main/identity.json").read_text(encoding="utf-8"))
            rows = ident["roles"]["scene_rows"]
            scene = json.loads((ITEM / proj / "generated/main/scene.agscene").read_text(encoding="utf-8"))
            self.assertEqual(len(rows), count)
            self.assertEqual(sorted(rows.values()), list(range(count)))
            self.assertEqual(set(rows), {o["name"] for o in scene["objects"]})

    def test_animation_world_budget_face(self):
        world = (ITEM / "animation/generated/main/world.at").read_text(encoding="utf-8")
        self.assertEqual(world.count("ag_actions_snapshot"), 1)
        self.assertIn("ag_char3_bind(1)", world)
        self.assertIn("ag_char3_solid(2)", world)
        self.assertIn("ag_camera_orbit_3d(1, 6.0, 30.0, 0, 0.0)", world)
        self.assertIn("40.0", world)
        # the §3 doc-id conversion: 0-based identity rows feed a 1-based pose table
        self.assertIn("ag_visual_pose(0, (player_body_rows[i]) + 1, clip, player_phase[i], 1, player_yaw[i])", world)
        tex = (ITEM / "textures/generated/main/world.at").read_text(encoding="utf-8")
        self.assertNotIn("ag_actions_snapshot", tex)
        self.assertNotIn("ag_char3_bind", tex)
        self.assertIn("(0.8 - coin_cx[i])", tex)

    def test_alt_phase_rate_is_the_only_anim_difference(self):
        main = (ITEM / "animation/generated/main/world.at").read_text(encoding="utf-8")
        alt = (ITEM / "animation/generated/main-alt/world.at").read_text(encoding="utf-8")
        self.assertIn("player_phase[i] = (player_phase[i] + dt)", main)
        self.assertIn("player_phase[i] = (player_phase[i] + (dt * 2.0))", alt)
        stripped = alt.replace("player_phase[i] = (player_phase[i] + (dt * 2.0))",
                               "player_phase[i] = (player_phase[i] + dt)")
        self.assertEqual(stripped, main)
        tex_main = (ITEM / "textures/generated/main/world.at").read_text(encoding="utf-8")
        tex_alt = (ITEM / "textures/generated/main-alt/world.at").read_text(encoding="utf-8")
        self.assertIn("(0.8 - coin_cx[i])", tex_main)
        self.assertIn("(1.6 - coin_cx[i])", tex_alt)


class NegativeControls(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="g10node3d-neg-"))
        # mirror the real layout: <root>/examples/<slug> + <root>/engine-locks + <root>/licenses
        self.root = self.tmp / "repo"
        self.item = self.root / "examples" / SLUG
        self.item.parent.mkdir(parents=True)
        shutil.copytree(ITEM, self.item)
        (self.root / "engine-locks").mkdir()
        shutil.copyfile(REPO / LOCK, self.root / "engine-locks" / Path(LOCK).name)
        (self.root / "licenses").mkdir()
        for lic in (REPO / "licenses").glob("*.LICENSE"):
            shutil.copyfile(lic, self.root / "licenses" / lic.name)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sub(self, sid: str) -> dict:
        return next(s for s in _example()["subentries"] if s["id"] == sid)

    def test_drifted_lock_pin_refused(self):
        lock_path = self.root / LOCK
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["generator"]["sha256"] = "0" * 64
        lock_path.write_text(json.dumps(lock), encoding="utf-8")
        with self.assertRaises(node_authoring.NodeAuthoringError) as cm:
            node_authoring.validate_lock(self.root, "g10/textures")
        self.assertIn("does not match", str(cm.exception))

    def test_undeclared_choice_refused(self):
        sub = self._sub("g10/textures")
        sub["variants"]["choices"]["extra"] = sub["variants"]["choices"]["main"]
        with self.assertRaises(node_authoring.NodeAuthoringError) as cm:
            node_authoring.validate_variants(self.item, sub)
        self.assertIn("choices must be exactly", str(cm.exception))

    def test_mutated_behavior_refused(self):
        sub = self._sub("g10/animation")
        world = self.item / "animation/generated/main/world.at"
        world.write_text(world.read_text(encoding="utf-8").replace("8.0", "9.0"),
                         encoding="utf-8", newline="\n")
        with self.assertRaises(node_authoring.NodeAuthoringError) as cm:
            node_authoring.validate_choice(self.item, sub, "main", sub["variants"]["choices"]["main"])
        self.assertIn("world bytes do not match", str(cm.exception))

    def test_swapped_asset_byte_refused(self):
        sub = self._sub("g10/textures")
        blob = self.item / "textures/generated/main/assets/78c5ed4da30c5a97f0747a54248bc9de05ba1b3fb6b94be527dd48599f5ef44c.glb"
        data = bytearray(blob.read_bytes())
        data[-1] ^= 0xFF
        blob.write_bytes(bytes(data))
        with self.assertRaises(node_authoring.NodeAuthoringError) as cm:
            node_authoring.validate_choice(self.item, sub, "main", sub["variants"]["choices"]["main"])
        self.assertIn("asset byte/hash drift", str(cm.exception))

    def test_non_neg_extra_oracle_refused(self):
        record = {"passed": True, "oracles": [
            {"name": n, "passed": True, "detail": ""}
            for n in node_authoring.ORACLES_034_TEXTURES
        ] + [{"name": "unregistered_extra", "passed": True, "detail": ""}]}
        with self.assertRaises(node_authoring.NodeAuthoringError) as cm:
            node_authoring.check_receipt_record("g10/textures", record, RUNNER, RUNNER)
        self.assertIn("named negative control", str(cm.exception))
        record["oracles"].pop()
        node_authoring.check_receipt_record("g10/textures", record, RUNNER, RUNNER)


if __name__ == "__main__":
    unittest.main()
