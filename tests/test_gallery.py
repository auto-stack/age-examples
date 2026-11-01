"""PLAN-877 structural/identity negative controls for the gallery tool.

Builds minimal valid ag-examples trees in temp directories and asserts the
validator/launcher/package rules from the frozen gallery-contract. The real
examples/ tree is never modified. Python stdlib only; run with
`python -m unittest discover -s tests -p 'test_gallery.py'` from the repo root.
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import struct
import sys
import tempfile
import hashlib
import unittest
import zipfile
import zlib
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
spec = importlib.util.spec_from_file_location("gallery", TOOLS / "gallery.py")
gallery = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gallery)

spec_na = importlib.util.spec_from_file_location("gallery_node_authoring",
                                                 TOOLS / "gallery_node_authoring.py")
node_authoring = importlib.util.module_from_spec(spec_na)
spec_na.loader.exec_module(node_authoring)

RUNNER_SHA = "a" * 64
SECOND_RUNNER = "e" * 64  # the plan875-style lock pins a different runner
SCENE_MINIMAL = {
    "schema": "autographics.scene/4",
    "document_id": "fixture",
    "resources": ["circle", "quad", "cylinder", "player", "mob"],
    "objects": [{"id": 1, "name": "A", "kind": "circle", "translation": [0.0, 0.0, 0.0],
                 "scale": [10.0, 10.0, 1.0], "yaw": 0.0, "pitch": 0.0,
                 "rgba": [1.0, 0.0, 0.0, 1.0], "visible": True}],
}
SECOND_LOCK_REL = "engine-locks/plan875.json"


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8")


def png_fixture(width: int = 2, height: int = 2, color_type: int = 6,
                interlace: int = 0, apng: bool = False) -> bytes:
    channels = 3 if color_type == 2 else 4
    row = bytes([0]) + bytes([20, 60, 120, 255][:channels] * width)
    raw = row * height

    def chunk(kind: bytes, payload: bytes) -> bytes:
        body = kind + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    result = bytearray(b"\x89PNG\r\n\x1a\n")
    result.extend(chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, interlace)))
    if apng:
        result.extend(chunk(b"acTL", struct.pack(">II", 1, 0)))
    result.extend(chunk(b"IDAT", zlib.compress(raw)))
    result.extend(chunk(b"IEND", b""))
    return bytes(result)


def catalog_data(extra_g07: bool = False) -> dict:
    data = {
        "schema": "ag-examples.catalog/1", "title": "fixture",
        "engine_lock": "engine-lock.json",
        "categories": {"public-auto": "x"},
        "logical_ids": [{"id": "g01", "slug": "g01-fixture", "title": "Fixture", "capabilities": ["C01"]}],
        "subentries": [{"id": "g01/main", "category": "public-auto", "dimension": "2d"}],
        "platform_note": "fixture",
    }
    if extra_g07:
        data["logical_ids"].append({"id": "g07", "slug": "g07-fixture", "title": "3D fixture",
                                    "capabilities": ["C07"]})
        data["subentries"].append({"id": "g07/main", "category": "public-auto", "dimension": "3d"})
    return data


def example_data(status: str = "blocked", with_notes: bool = True, **sub_extra) -> dict:
    sub = {"id": "g01/main", "project": "g01-main", "scene": "g01-main/scene.agscene",
           "status": status}
    if with_notes:
        sub["notes"] = "fixture"
    sub.update(sub_extra)
    return {
        "id": "g01", "slug": "g01-fixture", "title": "Fixture", "category": "public-auto",
        "capabilities": ["C01"], "engine": {"lock": "engine-lock.json", "profile": "windows-native-x64"},
        "subentries": [sub],
        "source_of_truth": "fixture",
    }


def g07_example_data(status: str = "blocked", lock_rel: str = SECOND_LOCK_REL,
                     with_notes: bool = True, **sub_extra) -> dict:
    """A PLAN-880-style example selecting its own engine lock."""
    sub = {"id": "g07/main", "project": "g07-main", "scene": "g07-main/scene.agscene",
           "status": status, "behavior": {"script": "g07-main/main.at", "api": "character3d"}}
    if with_notes:
        sub["notes"] = "fixture"
    sub.update(sub_extra)
    return {
        "id": "g07", "slug": "g07-fixture", "title": "3D fixture", "category": "public-auto",
        "capabilities": ["C07"], "engine": {"lock": lock_rel, "profile": "windows-native-x64"},
        "subentries": [sub],
        "source_of_truth": "fixture",
    }


def acceptance_data(subentry: str = "g01/main", passed: bool = True, runner: str = RUNNER_SHA,
                    sources: dict | None = None, oracles: list | None = None) -> dict:
    rec: dict = {"passed": passed,
                 "oracles": oracles if oracles is not None else [{"name": "smoke", "passed": passed}]}
    if sources is not None:
        rec["sources"] = sources
    return {"schema": "ag-examples.acceptance/1", "engine_runner_sha256": runner,
            "subentries": {subentry: rec}}


def build_tree(root: Path, example: dict | None = None, scene: dict | None = None,
               acceptance: dict | None = None, second_lock: dict | None = None,
               extra_examples: list[tuple[dict, dict]] | None = None,
               catalog: dict | None = None) -> Path:
    write_json(root / "engine-lock.json", {
        "schema": "ag-examples.engine-lock/1",
        "engine": {"repository": "fixture", "commit": "b" * 40, "sdk_pin": "c" * 40,
                   "sdk_files": 1, "sdk_local_packages": 1,
                   "workspace_locks": {"a/Cargo.lock": "d" * 40}},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "runner": {"binary": "autographics-authoring", "sha256": RUNNER_SHA, "build": "fixture",
                   "consumer_verified": []},
        "engine_path_policy": "fixture",
    })
    if second_lock is not None:
        write_json(root / SECOND_LOCK_REL, second_lock)
    write_json(root / "catalog" / "index.json", catalog or catalog_data())
    ex = example or example_data()
    write_json(root / "examples" / "g01-fixture" / "example.json", ex)
    write_json(root / "examples" / "g01-fixture" / "g01-main" / "scene.agscene", scene or SCENE_MINIMAL)
    for ex_meta, acc in (extra_examples or []):
        slug = ex_meta["slug"]
        write_json(root / "examples" / slug / "example.json", ex_meta)
        sub = ex_meta["subentries"][0]
        write_json(root / "examples" / slug / sub["scene"], scene or SCENE_MINIMAL)
        script = sub.get("behavior", {}).get("script")
        if script:
            (root / "examples" / slug / script).write_text("var speed=4.0\n", encoding="utf-8")
        if acc is not None:
            write_json(root / "previews" / slug / "acceptance.json", acc)
    (root / "tools").mkdir(exist_ok=True)
    if acceptance is not None:
        write_json(root / "previews" / "g01-fixture" / "acceptance.json", acceptance)
    return root


def second_lock_data(commit: str = "1" * 40, runner: str = SECOND_RUNNER,
                     schema: str = "ag-examples.engine-lock/1") -> dict:
    return {
        "schema": schema,
        "engine": {"repository": "fixture-plan875", "commit": commit, "sdk_pin": "c" * 40,
                   "sdk_files": 2, "sdk_local_packages": 2,
                   "workspace_locks": {"a/Cargo.lock": "d" * 40}},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "runner": {"binary": "autographics-authoring", "sha256": runner, "build": "fixture",
                   "consumer_verified": ["fixture receipt"]},
        "engine_path_policy": "fixture",
    }


def scene_sha(root: Path, slug: str = "g07-fixture") -> str:
    return gallery.sha256_file(root / "examples" / slug / "g07-main" / "scene.agscene")


def validate(root: Path):
    catalog = gallery.load_catalog(root)
    return gallery.load_examples(root, catalog)


class GalleryFixtureTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-test-"))
        self.root = self.tmp / "repo"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    # -- positive -------------------------------------------------------
    def test_valid_minimal_tree_passes(self):
        build_tree(self.root)
        examples = validate(self.root)
        self.assertEqual(len(examples), 1)
        self.assertEqual(examples[0]["subentries"][0]["id"], "g01/main")

    def test_ready_with_matching_acceptance_passes(self):
        build_tree(self.root, example=example_data("ready"), acceptance=acceptance_data())
        validate(self.root)

    # -- structure negatives (V-01) --------------------------------------
    def test_duplicate_subentry_rejected(self):
        ex = example_data()
        ex["subentries"].append(dict(ex["subentries"][0]))
        build_tree(self.root, example=ex)
        with self.assertRaisesRegex(gallery.GalleryError, "duplicate subentry"):
            validate(self.root)

    def test_unknown_example_field_rejected(self):
        ex = example_data()
        ex["extra"] = 1
        build_tree(self.root, example=ex)
        with self.assertRaisesRegex(gallery.GalleryError, "field set drifted"):
            validate(self.root)

    def test_unknown_status_rejected(self):
        build_tree(self.root, example=example_data("almost-ready"))
        with self.assertRaisesRegex(gallery.GalleryError, "bad status"):
            validate(self.root)

    def test_blocked_without_notes_rejected(self):
        build_tree(self.root, example=example_data("blocked", with_notes=False))
        with self.assertRaisesRegex(gallery.GalleryError, "needs notes"):
            validate(self.root)

    def test_scene_missing_rejected(self):
        build_tree(self.root)
        (self.root / "examples" / "g01-fixture" / "g01-main" / "scene.agscene").unlink()
        with self.assertRaisesRegex(gallery.GalleryError, "scene missing"):
            validate(self.root)

    def test_catalog_example_set_mismatch_rejected(self):
        build_tree(self.root)
        (self.root / "examples" / "g99-extra").mkdir()
        (self.root / "examples" / "g99-extra" / "example.json").write_text("{}", encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "field set drifted|mismatch|JSON"):
            validate(self.root)

    # -- path safety negatives -------------------------------------------
    def test_escaping_scene_path_rejected(self):
        ex = example_data()
        ex["subentries"][0]["scene"] = "../outside/scene.agscene"
        build_tree(self.root, example=ex)
        (self.tmp / "outside").mkdir()
        write_json(self.tmp / "outside" / "scene.agscene", SCENE_MINIMAL)
        with self.assertRaisesRegex(gallery.GalleryError, "escaping"):
            validate(self.root)

    def test_absolute_scene_path_rejected(self):
        ex = example_data()
        ex["subentries"][0]["scene"] = str(self.tmp / "scene.agscene")
        build_tree(self.root, example=ex)
        with self.assertRaisesRegex(gallery.GalleryError, "absolute"):
            validate(self.root)

    def test_symlinked_scene_rejected(self):
        target = self.tmp / "real-scene.agscene"
        write_json(target, SCENE_MINIMAL)
        ex = example_data()
        ex["subentries"][0]["scene"] = "g01-main/scene.agscene"
        root = build_tree(self.root, example=ex)
        link = root / "examples" / "g01-fixture" / "g01-main" / "scene.agscene"
        try:
            link.symlink_to(target)
        except OSError:
            self.skipTest("symlink creation not permitted on this host")
        with self.assertRaisesRegex(gallery.GalleryError, "not regular|missing"):
            validate(self.root)

    # -- asset/provenance negatives ---------------------------------------
    def build_asset_tree(self, corrupt: bool = False, license_: bool = True) -> dict:
        blob = self.tmp / "asset-src.glb"
        blob.write_bytes(b"glTF-fixture-bytes")
        sha = gallery.sha256_file(blob)
        if corrupt:
            blob.write_bytes(b"glTF-fixture-byteX")
        scene = dict(SCENE_MINIMAL)
        scene["assets"] = [{"format": "glb", "sha256": sha, "byte_length": 18, "name": "f"}]
        root = build_tree(self.root, scene=scene)
        asset = root / "examples" / "g01-fixture" / "g01-main" / "assets" / f"{sha}.glb"
        asset.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(blob, asset)
        if license_:
            write_json(self.root / "licenses" / f"{sha}.LICENSE",
                       {"license": "MIT", "origin": "fixture"})
        return root, sha

    def test_asset_hash_mismatch_rejected(self):
        root, _ = self.build_asset_tree(corrupt=True)
        with self.assertRaisesRegex(gallery.GalleryError, "hash mismatch|byte_length drift"):
            validate(root)

    def test_asset_license_missing_rejected(self):
        root, sha = self.build_asset_tree(license_=False)
        with self.assertRaisesRegex(gallery.GalleryError, "license missing"):
            validate(root)

    def test_asset_ok_when_intact(self):
        root, _ = self.build_asset_tree()
        validate(root)

    # -- acceptance gating -------------------------------------------------
    def test_ready_without_acceptance_rejected(self):
        build_tree(self.root, example=example_data("ready"))
        with self.assertRaisesRegex(gallery.GalleryError, "no previews"):
            validate(self.root)

    def test_ready_with_failing_oracle_rejected(self):
        acc = acceptance_data()
        acc["subentries"]["g01/main"]["oracles"][0]["passed"] = False
        build_tree(self.root, example=example_data("ready"), acceptance=acc)
        with self.assertRaisesRegex(gallery.GalleryError, "oracle.*not passed"):
            validate(self.root)

    def test_ready_with_wrong_runner_rejected(self):
        acc = acceptance_data(runner="f" * 64)
        acc["subentries"]["g01/main"]["oracles"][0]["runner_sha256"] = "f" * 64
        build_tree(self.root, example=example_data("ready"), acceptance=acc)
        with self.assertRaisesRegex(gallery.GalleryError, "runner identity|not passed"):
            validate(self.root)

    # -- engine-lock negatives ---------------------------------------------
    def test_engine_lock_bad_runner_sha_rejected(self):
        build_tree(self.root)
        lock = json.loads((self.root / "engine-lock.json").read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = "zz"
        write_json(self.root / "engine-lock.json", lock)
        with self.assertRaisesRegex(gallery.GalleryError, "64-hex"):
            gallery.load_engine_lock(self.root)

    def test_engine_lock_bad_commit_rejected(self):
        build_tree(self.root)
        lock = json.loads((self.root / "engine-lock.json").read_text(encoding="utf-8"))
        lock["engine"]["commit"] = "short"
        write_json(self.root / "engine-lock.json", lock)
        with self.assertRaisesRegex(gallery.GalleryError, "40-hex"):
            gallery.load_engine_lock(self.root)

    # -- launch --------------------------------------------------------------
    def test_launch_argv_construction(self):
        scene = Path("s/scene.agscene")
        argv = gallery.build_launch_argv(Path("eng.exe"), scene, None, None, None)
        self.assertEqual(argv, ["eng.exe", "--open", str(scene)])
        argv = gallery.build_launch_argv(Path("eng.exe"), scene, {"script_resolved": Path("m.at"), "api": "v3"}, 90, Path("r.json"))
        self.assertEqual(argv[3:], ["--behavior", "m.at", "--behavior-api", "v3",
                                    "--frames", "90", "--report", str(Path("r.json"))])

    def test_launch_refuses_wrong_engine_identity(self):
        build_tree(self.root)
        fake = self.tmp / "fake-engine.exe"
        fake.write_bytes(b"not the pinned runner")
        rc = gallery.main(["launch", "g01/main", "--engine", str(fake)], root=self.root)
        self.assertEqual(rc, 2)

    def test_launch_refuses_missing_engine(self):
        build_tree(self.root)
        rc = gallery.main(["launch", "g01/main", "--engine", str(self.tmp / "absent.exe")], root=self.root)
        self.assertEqual(rc, 2)

    def test_launch_refuses_unknown_subentry(self):
        build_tree(self.root)
        import hashlib
        fake = self.tmp / "engine.bin"
        fake.write_bytes(b"engine-bytes")
        real_sha = hashlib.sha256(b"engine-bytes").hexdigest()
        lock_path = self.root / "engine-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = real_sha
        write_json(lock_path, lock)
        rc = gallery.main(["launch", "g09/none", "--engine", str(fake)], root=self.root)
        self.assertEqual(rc, 2)

    # -- catalog + package (V-05 mechanics) ------------------------------------
    def test_catalog_output_consumes_same_metadata(self):
        build_tree(self.root, example=example_data("ready"), acceptance=acceptance_data())
        out = self.tmp / "static"
        rc = gallery.main(["catalog", "--output", str(out)], root=self.root)
        self.assertEqual(rc, 0)
        static = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(static["entries"][0]["status"], "ready")
        html = (out / "index.html").read_text(encoding="utf-8")
        self.assertIn("g01/main", html)
        self.assertIn("ready", html)

    def test_catalog_refuses_nonempty_output(self):
        build_tree(self.root)
        out = self.tmp / "static"
        out.mkdir()
        (out / "keep.txt").write_text("x", encoding="utf-8")
        rc = gallery.main(["catalog", "--output", str(out)], root=self.root)
        self.assertEqual(rc, 2)

    def test_package_roundtrip_and_manifest(self):
        root, sha = self.build_asset_tree()
        out = self.tmp / "g01.zip"
        rc = gallery.main(["package", "g01", "--output", str(out)], root=self.root)
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            self.assertIn("examples/g01-fixture/g01-main/scene.agscene", names)
            self.assertIn(f"licenses/{sha}.LICENSE", names)
            self.assertIn("engine-lock.json", names)
            for arc, digest in manifest["files"].items():
                import hashlib as _h
                self.assertEqual(_h.sha256(zf.read(arc)).hexdigest(), digest, arc)

    def test_package_refuses_overwrite(self):
        build_tree(self.root)
        out = self.tmp / "g01.zip"
        out.write_bytes(b"existing")
        rc = gallery.main(["package", "g01", "--output", str(out)], root=self.root)
        self.assertEqual(rc, 2)

    def test_package_refuses_unknown_gid(self):
        build_tree(self.root)
        rc = gallery.main(["package", "g99", "--output", str(self.tmp / "x.zip")], root=self.root)
        self.assertEqual(rc, 2)


class PerItemLockRoutingTest(unittest.TestCase):
    """PLAN-880 V-01/V-04 structural controls: per-item lock selection, strict
    acceptance binding, and cross-lock engine refusal. No external runner."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-lock-"))
        self.root = self.tmp / "repo"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build_two_lock_tree(self, g07_status: str = "ready", g07_acc: dict | None = None,
                            g01_status: str = "ready"):
        root = build_tree(
            self.root,
            example=example_data(g01_status),
            acceptance=acceptance_data("g01/main", runner=RUNNER_SHA) if g01_status == "ready" else None,
            second_lock=second_lock_data(),
            extra_examples=[(g07_example_data(g07_status), None)],
            catalog=catalog_data(extra_g07=True),
        )
        if g07_acc is None and g07_status == "ready":
            sha_scene = gallery.sha256_file(root / "examples" / "g07-fixture" / "g07-main" / "scene.agscene")
            sha_main = gallery.sha256_file(root / "examples" / "g07-fixture" / "g07-main" / "main.at")
            g07_acc = acceptance_data("g07/main", runner=SECOND_RUNNER,
                                      sources={"g07-main/scene.agscene": sha_scene,
                                               "g07-main/main.at": sha_main})
        if g07_acc is not None:
            write_json(root / "previews" / "g07-fixture" / "acceptance.json", g07_acc)
        return root

    def test_new_api_values_accepted(self):
        for api in ("character3d", "camera2d", "camera3d"):
            self.assertIn(api, gallery.VALID_APIS)

    def test_two_locks_route_and_both_ready(self):
        root = self.build_two_lock_tree()
        examples = validate(root)
        self.assertEqual(len(examples), 2)
        locks = {ex["id"]: ex["engine"]["lock"] for ex in examples}
        self.assertEqual(locks["g01"], "engine-lock.json")
        self.assertEqual(locks["g07"], SECOND_LOCK_REL)

    def test_cross_lock_acceptance_runner_rejected(self):
        # g07 ready but its acceptance pins the ROOT runner: identity crossover
        root = self.build_two_lock_tree()
        sha_scene = gallery.sha256_file(root / "examples" / "g07-fixture" / "g07-main" / "scene.agscene")
        acc = acceptance_data("g07/main", runner=RUNNER_SHA,
                              sources={"g07-main/scene.agscene": sha_scene})
        write_json(root / "previews" / "g07-fixture" / "acceptance.json", acc)
        with self.assertRaisesRegex(gallery.GalleryError, "acceptance runner identity"):
            validate(root)

    def test_strict_requires_source_bindings(self):
        root = self.build_two_lock_tree(g07_acc=acceptance_data("g07/main", runner=SECOND_RUNNER))
        with self.assertRaisesRegex(gallery.GalleryError, "binds no source hashes"):
            validate(root)

    def test_strict_source_drift_rejected(self):
        root = self.build_two_lock_tree()
        acc = acceptance_data("g07/main", runner=SECOND_RUNNER,
                              sources={"g07-main/scene.agscene": "0" * 64})
        write_json(root / "previews" / "g07-fixture" / "acceptance.json", acc)
        with self.assertRaisesRegex(gallery.GalleryError, "source drift"):
            validate(root)

    def test_strict_empty_oracles_rejected(self):
        root = self.build_two_lock_tree()
        sha_scene = gallery.sha256_file(root / "examples" / "g07-fixture" / "g07-main" / "scene.agscene")
        acc = acceptance_data("g07/main", runner=SECOND_RUNNER,
                              oracles=[], sources={"g07-main/scene.agscene": sha_scene})
        write_json(root / "previews" / "g07-fixture" / "acceptance.json", acc)
        with self.assertRaisesRegex(gallery.GalleryError, "empty oracles"):
            validate(root)

    def test_strict_stale_record_rejected(self):
        root = self.build_two_lock_tree(g07_status="blocked")
        sha_scene = gallery.sha256_file(root / "examples" / "g07-fixture" / "g07-main" / "scene.agscene")
        acc = acceptance_data("g07/main", runner=SECOND_RUNNER,
                              sources={"g07-main/scene.agscene": sha_scene})
        write_json(root / "previews" / "g07-fixture" / "acceptance.json", acc)
        with self.assertRaisesRegex(gallery.GalleryError, "without ready subentries"):
            validate(root)

    # -- item lock file negatives ---------------------------------------
    def test_item_lock_escaping_path_rejected(self):
        ex = g07_example_data(lock_rel="../outside/lock.json")
        build_tree(self.root, extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "escaping"):
            validate(self.root)

    def test_item_lock_absolute_path_rejected(self):
        ex = g07_example_data(lock_rel=str(self.tmp / "lock.json"))
        build_tree(self.root, extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "absolute"):
            validate(self.root)

    def test_item_lock_missing_rejected(self):
        ex = g07_example_data()
        build_tree(self.root, extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "missing or not a regular"):
            validate(self.root)

    def test_item_lock_unknown_schema_rejected(self):
        ex = g07_example_data()
        build_tree(self.root, second_lock=second_lock_data(schema="other/9"),
                   extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "unknown schema"):
            validate(self.root)

    def test_item_lock_bad_runner_rejected(self):
        ex = g07_example_data()
        build_tree(self.root, second_lock=second_lock_data(runner="zz"),
                   extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "64-hex"):
            validate(self.root)

    def test_item_lock_bad_commit_rejected(self):
        ex = g07_example_data()
        build_tree(self.root, second_lock=second_lock_data(commit="short"),
                   extra_examples=[(ex, None)], catalog=catalog_data(extra_g07=True))
        with self.assertRaisesRegex(gallery.GalleryError, "40-hex"):
            validate(self.root)

    # -- launch refuses the other lock's runner (V-01) --------------------
    def write_engine(self, name: str, data: bytes) -> Path:
        import hashlib
        fake = self.tmp / name
        fake.write_bytes(data)
        return fake, hashlib.sha256(data).hexdigest()

    def test_launch_refuses_root_runner_on_new_lock_item(self):
        root = self.build_two_lock_tree(g07_status="blocked", g01_status="blocked")
        fake, real_sha = self.write_engine("root-runner.bin", b"root engine bytes")
        # root lock pins THIS engine, the g07 lock pins a different one
        lock_path = root / "engine-lock.json"
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = real_sha
        write_json(lock_path, lock)
        rc = gallery.main(["launch", "g07/main", "--engine", str(fake)], root=root)
        self.assertEqual(rc, 2)

    def test_launch_refuses_new_runner_on_root_lock_item(self):
        root = self.build_two_lock_tree(g07_status="blocked", g01_status="blocked")
        fake, real_sha = self.write_engine("new-runner.bin", b"plan875 engine bytes")
        lock_path = root / SECOND_LOCK_REL
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = real_sha
        write_json(lock_path, lock)
        rc = gallery.main(["launch", "g01/main", "--engine", str(fake)], root=root)
        self.assertEqual(rc, 2)

    def test_launch_matching_runner_passes_identity_gate(self):
        root = self.build_two_lock_tree(g07_status="blocked", g01_status="blocked")
        fake, real_sha = self.write_engine("new-runner.bin", b"plan875 engine bytes")
        lock_path = root / SECOND_LOCK_REL
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["runner"]["sha256"] = real_sha
        write_json(lock_path, lock)
        # identity accepted; the fake bytes cannot run (rc 1), but the
        # identity refusal code (rc 2) must NOT appear
        rc = gallery.main(["launch", "g07/main", "--engine", str(fake), "--timeout", "5"],
                          root=root)
        self.assertEqual(rc, 1)

    # -- package ships the item lock and validates standalone (V-05 mech) --
    def test_new_lock_package_standalone_without_root_lock(self):
        root = self.build_two_lock_tree()
        out = self.tmp / "g07.zip"
        rc = gallery.main(["package", "g07", "--output", str(out)], root=root)
        self.assertEqual(rc, 0)
        extracted = self.tmp / "pkg"
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
            self.assertIn(SECOND_LOCK_REL, names)
            self.assertNotIn("engine-lock.json", names)
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            for arc, digest in manifest["files"].items():
                import hashlib as _h
                self.assertEqual(_h.sha256(zf.read(arc)).hexdigest(), digest, arc)
            zf.extractall(extracted)
        # the extracted gallery must fully validate without any root lock
        self.assertFalse((extracted / "engine-lock.json").exists())
        examples = validate(extracted)
        self.assertEqual([ex["id"] for ex in examples], ["g07"])
        self.assertEqual(examples[0]["engine"]["lock"], SECOND_LOCK_REL)

    def test_legacy_package_still_ships_root_lock(self):
        build_tree(self.root)
        out = self.tmp / "g01.zip"
        rc = gallery.main(["package", "g01", "--output", str(out)], root=self.root)
        self.assertEqual(rc, 0)
        with zipfile.ZipFile(out) as zf:
            self.assertIn("engine-lock.json", zf.namelist())
            self.assertNotIn(SECOND_LOCK_REL, zf.namelist())

    # -- catalog shows per-item engines ------------------------------------
    def test_catalog_lists_distinct_engines(self):
        root = self.build_two_lock_tree()
        out = self.tmp / "static"
        rc = gallery.main(["catalog", "--output", str(out)], root=root)
        self.assertEqual(rc, 0)
        static = json.loads((out / "catalog.json").read_text(encoding="utf-8"))
        commits = {e["engine_commit"] for e in static["entries"]}
        self.assertEqual(len(commits), 2)
        by_engine = {e["engine_lock"] for e in static["entries"]}
        self.assertEqual(by_engine, {"engine-lock.json", SECOND_LOCK_REL})


class SpriteProfileRoutingTest(unittest.TestCase):
    """PLAN-002 V-01: scene/5 PNGs, sprites2d route, provenance and package."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g09-"))
        self.root = self.tmp / "repo"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build_g09_tree(self) -> Path:
        real = Path(__file__).resolve().parents[1]
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.copytree(real / "examples" / "g09-sprites-and-frames",
                        self.root / "examples" / "g09-sprites-and-frames")
        example_path = self.root / "examples" / "g09-sprites-and-frames" / "example.json"
        example = json.loads(example_path.read_text(encoding="utf-8"))
        for subentry in example["subentries"]:
            subentry["status"] = "research"
        write_json(example_path, example)
        shutil.copytree(real / "tools", self.root / "tools")
        shutil.copyfile(real / "README.md", self.root / "README.md")
        (self.root / gallery.G09_LOCK).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(real / gallery.G09_LOCK, self.root / gallery.G09_LOCK)
        # PLAN-010: the migrated subentries select the 022 lock per subentry;
        # the fixture ships it alongside the historical 004 example lock.
        shutil.copyfile(real / "engine-locks/auto-ui-022.json",
                        self.root / "engine-locks/auto-ui-022.json")
        # the shipped per-entry receipts + historical receipt travel with the
        # fixture (validate reads them for ready subentries; the package test
        # asserts they ride along)
        for name in ("acceptance-node2d-sprites.json",
                     "acceptance-node2d-sprites-b.json", "acceptance.json"):
            src = real / "previews" / "g09-sprites-and-frames" / name
            if src.is_file():
                dst = self.root / "previews" / "g09-sprites-and-frames" / name
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
        checks = real / "checks" / "node2d_sprites"
        if checks.is_dir():
            for path in checks.rglob("*"):
                if path.is_file():
                    dst = self.root / "checks" / "node2d_sprites" / path.relative_to(checks)
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(path, dst)
        for license_path in (real / "licenses").glob("95a08525*.LICENSE"):
            (self.root / "licenses").mkdir(parents=True, exist_ok=True)
            shutil.copyfile(license_path, self.root / "licenses" / license_path.name)
        for license_path in (real / "licenses").glob("8fde96f6*.LICENSE"):
            shutil.copyfile(license_path, self.root / "licenses" / license_path.name)
        tests_dir = self.root / "tests"
        tests_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(real / "tests" / "test_node_sprites.py",
                        tests_dir / "test_node_sprites.py")
        write_json(self.root / "catalog" / "index.json", {
            "schema": "ag-examples.catalog/1", "title": "fixture",
            "engine_lock": "engine-lock.json", "categories": {"public-auto": "x"},
            "logical_ids": [{"id": "g09", "slug": "g09-sprites-and-frames",
                             "title": "G09 fixture", "capabilities": ["C09"]}],
            "subentries": [
                {"id": "g09/atlas", "category": "public-auto", "dimension": "2d"},
                {"id": "g09/character", "category": "public-auto", "dimension": "2d"},
            ],
            "platform_note": "fixture",
        })
        return self.root

    def mark_ready(self) -> None:
        example_path = self.root / "examples" / "g09-sprites-and-frames" / "example.json"
        example = json.loads(example_path.read_text(encoding="utf-8"))
        for sub in example["subentries"]:
            sub["status"] = "ready"
        write_json(example_path, example)
        # the shipped receipts bind the exact example.json bytes; rebind them
        # to the fixture's rewritten file (the negative cases below tamper
        # OTHER receipt fields)
        new_hash = gallery.sha256_file(example_path)
        for name in ("acceptance-node2d-sprites.json", "acceptance-node2d-sprites-b.json"):
            receipt_path = self.root / "previews" / "g09-sprites-and-frames" / name
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            for record in receipt["subentries"].values():
                record["sources"]["example.json"] = new_hash
            write_json(receipt_path, receipt)

    def test_g09_migrated_variants_route_pass(self):
        root = self.build_g09_tree()
        examples = validate(root)
        self.assertEqual([s["id"] for s in examples[0]["subentries"]],
                         ["g09/atlas", "g09/character"])
        self.assertEqual([s["behavior"]["api"] for s in examples[0]["subentries"]],
                         ["sprites2d", "sprites2d"])
        self.assertEqual(examples[0]["engine"]["lock"], gallery.G09_LOCK)
        for sub in examples[0]["subentries"]:
            self.assertEqual(sub["variants"]["engine_lock"],
                             "engine-locks/auto-ui-022.json")
            self.assertEqual(sorted(sub["variants"]["choices"]), ["alt", "main"])
            self.assertEqual(sub["scene"],
                             f"{sub['project']}/generated/main/scene.agscene")

    def test_png_preflight_accepts_rgb_and_rgba_and_rejects_unsupported_inputs(self):
        rgba = gallery.inspect_png(png_fixture(), "fixture")
        rgb = gallery.inspect_png(png_fixture(color_type=2), "fixture")
        self.assertEqual(rgba["color_type"], 6)
        self.assertEqual(rgb["color_type"], 2)
        for payload, message in (
            (png_fixture(color_type=3), "RGB/RGBA"),
            (png_fixture(interlace=1), "interlace"),
            (png_fixture(apng=True), "animated PNG"),
            (png_fixture(width=2049), "side outside"),
            (b"P" * (gallery.PNG_MAX_RAW + 1), "exceeds 8 MiB"),
        ):
            with self.subTest(message=message), self.assertRaisesRegex(gallery.GalleryError, message):
                gallery.inspect_png(payload, "fixture")

    def test_wrong_png_bytes_and_generated_product_tamper_are_rejected(self):
        # the migrated chain binds every consumed byte: a flipped generated
        # product PNG trips the asset identity pin, a flipped generated world
        # trips the node2d sources map.
        root = self.build_g09_tree()
        blob_path = root / ("examples/g09-sprites-and-frames/atlas/generated/main/assets/"
                            "95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.png")
        blob = bytearray(blob_path.read_bytes())
        blob[-10] ^= 1
        blob_path.write_bytes(bytes(blob))
        with self.assertRaisesRegex(gallery.GalleryError,
                                    "generated product asset identity drifted"):
            validate(root)

        root = self.build_g09_tree()
        blob_path = root / "examples/g09-sprites-and-frames/atlas/generated/main/world.at"
        blob = bytearray(blob_path.read_bytes())
        blob[-10] ^= 1
        blob_path.write_bytes(bytes(blob))
        with self.assertRaisesRegex(gallery.node_authoring.NodeAuthoringError,
                                    "do not match the scene-bound source"):
            validate(root)

    def test_g09_requires_exact_license_sources_and_rejects_license_drift(self):
        root = self.build_g09_tree()
        ex_path = root / "examples/g09-sprites-and-frames/example.json"
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        first = next(iter(ex["license_sources"]))
        ex["license_sources"][first] = "0" * 64
        write_json(ex_path, ex)
        with self.assertRaisesRegex(gallery.GalleryError, "license source hash mismatch"):
            validate(root)

        root = self.build_g09_tree()
        ex_path = root / "examples/g09-sprites-and-frames/example.json"
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        extra = "licenses/unlisted.LICENSE"
        (root / extra).parent.mkdir(parents=True, exist_ok=True)
        (root / extra).write_text("extra", encoding="utf-8")
        ex["license_sources"][extra] = gallery.sha256_file(root / extra)
        write_json(ex_path, ex)
        with self.assertRaisesRegex(gallery.GalleryError, "exactly match licenses consumed"):
            validate(root)

    def test_wrong_selector_and_wrong_plan004_pin_are_rejected(self):
        root = self.build_g09_tree()
        ex_path = root / "examples/g09-sprites-and-frames/example.json"
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        ex["subentries"][0]["behavior"]["api"] = "v1"
        write_json(ex_path, ex)
        with self.assertRaisesRegex(gallery.GalleryError, "must select sprites2d"):
            validate(root)

        root = self.build_g09_tree()
        lock_path = root / gallery.G09_LOCK
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["engine"]["commit"] = "a" * 40
        write_json(lock_path, lock)
        with self.assertRaisesRegex(gallery.GalleryError, "verified PLAN-004 consumer"):
            validate(root)

        root = self.build_g09_tree()
        lock_path = root / gallery.G09_LOCK
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
        lock["engine"]["delivery_commit"] = "0ee5ad0747ec3bb67e1288401fcc31daf3901c6e"
        write_json(lock_path, lock)
        with self.assertRaisesRegex(gallery.GalleryError, "verified PLAN-004 consumer"):
            validate(root)

    def test_g09_ready_requires_the_per_entry_node2d_receipts(self):
        # ready without the node2d receipt files is refused
        root = self.build_g09_tree()
        self.mark_ready()
        (root / "previews/g09-sprites-and-frames/acceptance-node2d-sprites.json").unlink()
        with self.assertRaisesRegex(gallery.GalleryError, "marked ready without"):
            validate(root)

        # the shipped receipts justify ready
        root = self.build_g09_tree()
        self.mark_ready()
        validate(root)

        # a receipt missing one required oracle name is refused
        root = self.build_g09_tree()
        self.mark_ready()
        receipt_path = root / "previews/g09-sprites-and-frames/acceptance-node2d-sprites.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt["subentries"]["g09/atlas"]["oracles"].pop()
        write_json(receipt_path, receipt)
        with self.assertRaisesRegex(gallery.node_authoring.NodeAuthoringError,
                                    "missing required oracle"):
            validate(root)

        # a receipt whose runner identity is not the 022 lock pin is refused
        root = self.build_g09_tree()
        self.mark_ready()
        receipt_path = root / "previews/g09-sprites-and-frames/acceptance-node2d-sprites.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        receipt["engine_runner_sha256"] = "0" * 64
        write_json(receipt_path, receipt)
        with self.assertRaisesRegex(gallery.GalleryError, "runner identity"):
            validate(root)

    def test_g09_package_contains_both_locks_sprites_chain_and_each_license(self):
        root = self.build_g09_tree()
        cache = root / "examples/g09-sprites-and-frames/source/__pycache__"
        cache.mkdir(parents=True, exist_ok=True)
        (cache / "fixture.cpython-314.pyc").write_bytes(b"generated bytecode")
        out = self.tmp / "g09.zip"
        self.assertEqual(gallery.main(["package", "g09", "--output", str(out)], root=root), 0)
        extracted = self.tmp / "g09-extracted"
        with zipfile.ZipFile(out) as zf:
            names = set(zf.namelist())
            # the historical example lock AND the migrated subentry lock
            self.assertIn(gallery.G09_LOCK, names)
            self.assertIn("engine-locks/auto-ui-022.json", names)
            self.assertNotIn("engine-lock.json", names)
            # the live per-entry node2d receipts + historical receipt ride along
            self.assertIn("previews/g09-sprites-and-frames/acceptance-node2d-sprites.json", names)
            self.assertIn("previews/g09-sprites-and-frames/acceptance-node2d-sprites-b.json", names)
            self.assertIn("previews/g09-sprites-and-frames/acceptance.json", names)
            # the sprites acceptance oracle + committed negative fixtures
            self.assertIn("checks/node2d_sprites/gallery_runtime.rs", names)
            self.assertIn("checks/node2d_sprites/fixtures/atlas-slot/src/slot_driver.at", names)
            self.assertIn("tools/verify_node2d_sprites.py", names)
            self.assertIn("tests/test_node_sprites.py", names)
            self.assertIn("licenses/95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.LICENSE", names)
            self.assertIn("licenses/8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df.LICENSE", names)
            # historical PNGs (2) + src declared assets (2) + four generated
            # products (4)
            self.assertEqual(len([n for n in names if n.startswith("examples/g09-sprites-and-frames/")
                                 and n.endswith(".png")]), 8)
            self.assertFalse(any("__pycache__" in n or n.endswith(".pyc") for n in names))
            manifest = json.loads(zf.read("manifest.json").decode("utf-8"))
            for arc, digest in manifest["files"].items():
                import hashlib
                self.assertEqual(hashlib.sha256(zf.read(arc)).hexdigest(), digest, arc)
            zf.extractall(extracted)
        examples = validate(extracted)
        self.assertEqual([e["id"] for e in examples], ["g09"])

        (root / "out").mkdir(parents=True, exist_ok=True)
        (root / "out/g09.zip").write_bytes(b"fixture")
        routed = subprocess.run(
            [sys.executable, root / "tools/verify_packages.py", "--only", "g09"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(routed.returncode, 2)
        self.assertIn("--engine-g09 was not supplied", routed.stderr)


class TriggerProfileRoutingTest(unittest.TestCase):
    """PLAN-001 V-01/V-04: a two-dimension triggers item routes to its own lock,
    accepts the triggers2d/triggers3d selectors and needs strict per-source
    acceptance for BOTH subentries. No external runner is executed."""

    LOCK_REL = "engine-locks/auto-ui-002.json"
    TRIGGER_RUNNER = "b" * 64

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g11-"))
        self.root = self.tmp / "repo"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def g11_example(self, api_2d: str = "triggers2d", api_3d: str = "triggers3d") -> dict:
        return {
            "id": "g11", "slug": "g11-fixture", "title": "Trigger fixture",
            "category": "public-auto", "capabilities": ["C11"],
            "engine": {"lock": self.LOCK_REL, "profile": "windows-native-x64"},
            "subentries": [
                {"id": "g11/2d", "project": "2d", "scene": "2d/scene.agscene",
                 "status": "ready", "behavior": {"script": "2d/main.at", "api": api_2d}},
                {"id": "g11/3d", "project": "3d", "scene": "3d/scene.agscene",
                 "status": "ready", "behavior": {"script": "3d/main.at", "api": api_3d}},
            ],
            "source_of_truth": "fixture",
        }

    def g11_catalog(self) -> dict:
        return {
            "schema": "ag-examples.catalog/1", "title": "fixture",
            "engine_lock": "engine-lock.json",
            "categories": {"public-auto": "x"},
            "logical_ids": [{"id": "g11", "slug": "g11-fixture", "title": "Trigger fixture",
                             "capabilities": ["C11"]}],
            "subentries": [
                {"id": "g11/2d", "category": "public-auto", "dimension": "2d"},
                {"id": "g11/3d", "category": "public-auto", "dimension": "3d"},
            ],
            "platform_note": "fixture",
        }

    def build_g11_tree(self, ex: dict | None = None) -> Path:
        root = self.root
        write_json(root / "engine-lock.json", {
            "schema": "ag-examples.engine-lock/1",
            "engine": {"repository": "fixture", "commit": "c" * 40, "sdk_pin": "d" * 40,
                       "sdk_files": 1, "sdk_local_packages": 1,
                       "workspace_locks": {"a/Cargo.lock": "e" * 40}},
            "platform": {"os": "windows-x64", "profile": "native-research",
                         "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
            "runner": {"binary": "autographics-authoring", "sha256": RUNNER_SHA,
                       "build": "fixture", "consumer_verified": []},
            "engine_path_policy": "fixture",
        })
        write_json(root / self.LOCK_REL, second_lock_data(commit="f" * 40,
                                                          runner=self.TRIGGER_RUNNER))
        write_json(root / "catalog" / "index.json", self.g11_catalog())
        meta = ex or self.g11_example()
        example_dir = root / "examples" / meta["slug"]
        write_json(example_dir / "example.json", meta)
        for sub in meta["subentries"]:
            write_json(example_dir / sub["scene"], SCENE_MINIMAL)
            (example_dir / sub["behavior"]["script"]).parent.mkdir(parents=True, exist_ok=True)
            (example_dir / sub["behavior"]["script"]).write_text("var x=1\n", encoding="utf-8")
        return root

    def write_acceptance(self, subentries=("g11/2d", "g11/3d")) -> None:
        write_json(self.root / "previews" / "g11-fixture" / "acceptance.json",
                   self.g11_acceptance(subentries))

    def g11_acceptance(self, subentries=("g11/2d", "g11/3d")) -> dict:
        recs = {}
        for sid in subentries:
            dim = sid.split("/")[1]
            recs[sid] = {
                "passed": True,
                "oracles": [{"name": "walk_collects_three_and_wins", "passed": True}],
                "sources": {
                    f"{dim}/scene.agscene": gallery.sha256_file(
                        self.root / "examples" / "g11-fixture" / dim / "scene.agscene"),
                    f"{dim}/main.at": gallery.sha256_file(
                        self.root / "examples" / "g11-fixture" / dim / "main.at"),
                },
            }
        return {"schema": "ag-examples.acceptance/1",
                "engine_runner_sha256": self.TRIGGER_RUNNER, "subentries": recs}

    def test_trigger_api_values_accepted(self):
        for api in ("triggers2d", "triggers3d"):
            self.assertIn(api, gallery.VALID_APIS)

    def test_two_dimension_trigger_item_routes_to_its_lock(self):
        root = self.build_g11_tree()
        self.write_acceptance()
        examples = validate(root)
        self.assertEqual(len(examples), 1)
        self.assertEqual(examples[0]["engine"]["lock"], self.LOCK_REL)
        self.assertEqual([s["id"] for s in examples[0]["subentries"]], ["g11/2d", "g11/3d"])
        self.assertEqual([s["behavior"]["api"] for s in examples[0]["subentries"]],
                         ["triggers2d", "triggers3d"])

    def test_unknown_trigger_selector_rejected(self):
        root = self.build_g11_tree(ex=self.g11_example(api_2d="triggers4d"))
        with self.assertRaisesRegex(gallery.GalleryError, "unknown"):
            validate(root)

    def test_both_subentries_need_strict_acceptance(self):
        root = self.build_g11_tree()
        self.write_acceptance(("g11/2d",))
        with self.assertRaisesRegex(gallery.GalleryError, "without a passing acceptance"):
            validate(root)

    def test_trigger_source_drift_rejected(self):
        root = self.build_g11_tree()
        acc = self.g11_acceptance()
        acc["subentries"]["g11/3d"]["sources"]["3d/main.at"] = "0" * 64
        write_json(root / "previews" / "g11-fixture" / "acceptance.json", acc)
        with self.assertRaisesRegex(gallery.GalleryError, "source drift"):
            validate(root)

    def test_real_repository_catalog_is_twelve_items_twenty_two_subentries(self):
        real = Path(__file__).resolve().parents[1]
        catalog = gallery.load_catalog(real)
        self.assertEqual(len(catalog["logical_ids"]), 12)
        # PLAN-006: audio migrates in place (no inventory double-count) and
        # the new hud entry joins: 21 -> 22 subentries.
        self.assertEqual(len(catalog["subentries"]), 22)
        self.assertEqual([r["id"] for r in catalog["logical_ids"]], [
            "g01", "g02", "g03", "g04", "g05", "g06", "g07", "g08", "g09", "g10", "g11", "g12"])
        self.assertEqual({s["id"] for s in catalog["subentries"]
                          if s["id"].startswith("g12/")}, {"g12/audio", "g12/hud"})
        self.assertEqual({s["id"] for s in catalog["subentries"]
                          if s["id"].startswith("g09/")}, {"g09/atlas", "g09/character"})
        self.assertEqual({s["id"] for s in catalog["subentries"]
                          if s["id"].startswith("g11/")}, {"g11/2d", "g11/3d"})



class TexturedModelsRoutingTest(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import gallery_g10b
        self.t = gallery_g10b
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        real = Path(__file__).resolve().parents[1]
        self.item = self.root / 'examples' / self.t.SLUG
        shutil.copytree(real / 'examples' / self.t.SLUG, self.item)
        for rel in ['engine-locks/auto-ui-006.json', 'previews/g10-textured-models/acceptance.json']:
            dest = self.root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(real / rel, dest)
        ex = json.loads((self.item / 'example.json').read_text(encoding='utf-8'))
        for rel in ex['license_sources']:
            dest = self.root / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(real / rel, dest)
        cat = json.loads((real / 'catalog/index.json').read_text(encoding='utf-8'))
        cat['logical_ids'] = [r for r in cat['logical_ids'] if r['id']=='g10']
        cat['subentries'] = [r for r in cat['subentries'] if r['id'].startswith('g10/')]
        write_json(self.root / 'catalog/index.json', cat)

    def edit(self, path, change):
        obj = json.loads(path.read_text(encoding='utf-8'))
        change(obj)
        write_json(path, obj)

    def test_textured_png_closure_does_not_require_sprite_binding(self):
        examples=validate(self.root)
        self.assertEqual(examples[0]['engine']['lock'], self.t.LOCK)

    def test_wrong_dependency_edge_and_closure_id_are_refused(self):
        scene=self.item/'textures/scene.agscene'
        original=scene.read_bytes()
        for key,value in [('source','uri:../bad.png'),('width',99),('sha256','0'*64)]:
            scene.write_bytes(original)
            self.edit(scene,lambda d:d['assets'][0]['closure']['images'][0].update({key:value}))
            with self.assertRaises(gallery.GalleryError):validate(self.root)
        scene.write_bytes(original)
        self.edit(scene,lambda d:d['assets'][0]['closure'].update(id='0'*64))
        with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_missing_corrupt_png_and_exact_recovery(self):
        png=next((self.item/'textures/assets').glob('*.png'))
        original=png.read_bytes();png.unlink()
        with self.assertRaises(gallery.GalleryError):validate(self.root)
        png.write_bytes(b'bad')
        with self.assertRaises(gallery.GalleryError):validate(self.root)
        png.write_bytes(original)
        validate(self.root)

    def test_license_hash_and_escaping_source_are_refused(self):
        ex=self.item/'example.json'
        self.edit(ex,lambda d:d['license_sources'].update({'../escape.LICENSE':'0'*64}))
        with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_wrong_004_runner_and_sdk_lock_refused(self):
        path=self.root/self.t.LOCK;original=path.read_bytes()
        for field,value in [('commit',gallery.G09_ENGINE_COMMIT),('sdk_pin','0'*40)]:
            path.write_bytes(original)
            self.edit(path,lambda d:d['engine'].update({field:value}))
            with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_exact_oracle_set_rejects_zero_missing_duplicate_extra(self):
        path=self.root/'previews'/self.t.SLUG/'acceptance.json';original=path.read_bytes()
        for mode in ['zero','missing','duplicate','extra']:
            path.write_bytes(original)
            def change(d):
                r=d['subentries']['g10/textures'];rows=r['oracles']
                r['oracles']=[] if mode=='zero' else rows[:-1] if mode=='missing' else rows+[rows[0]] if mode=='duplicate' else rows+[dict(name='extra',passed=True)]
            self.edit(path,change)
            with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_source_binding_requires_recipe_alt_and_full_asset_set(self):
        path=self.root/'previews'/self.t.SLUG/'acceptance.json'
        self.edit(path,lambda d:d['subentries']['g10/textures']['sources'].pop('sources/generate.py'))
        with self.assertRaisesRegex(gallery.GalleryError,'source drift'):validate(self.root)

    def test_animation_bound_source_and_original_track_bytes_refuse_drift(self):
        source=self.item/'animation/main.at';original=source.read_bytes()
        source.write_bytes(original+b'\n// changed\n')
        with self.assertRaises(gallery.GalleryError):validate(self.root)
        source.write_bytes(original);validate(self.root)
        scene=self.item/'animation/scene.agscene'
        self.edit(scene,lambda d:d['assets'][0]['closure'].update(node_animation=False))
        with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_animation_exact_oracle_set_and_foreign_005_runner_refuse(self):
        path=self.root/'previews'/self.t.SLUG/'acceptance.json';original=path.read_bytes()
        for mode in ['zero','missing','duplicate','extra']:
            path.write_bytes(original)
            def mutate(d):
                r=d['subentries']['g10/animation'];rows=r['oracles']
                r['oracles']=[] if mode=='zero' else rows[:-1] if mode=='missing' else rows+[rows[0]] if mode=='duplicate' else rows+[dict(name='extra',passed=True)]
            self.edit(path,mutate)
            with self.assertRaises(gallery.GalleryError):validate(self.root)
        path.write_bytes(original);validate(self.root)
        import gallery_g10a
        self.edit(self.root/self.t.LOCK,lambda d:d['runner'].update(sha256=gallery_g10a.RUNNER))
        with self.assertRaises(gallery.GalleryError):validate(self.root)

    def test_partial_g10_notes_survive_static_json_html(self):
        out=self.root/'static'
        self.assertEqual(gallery.main(['catalog','--output',str(out)],root=self.root),0)
        for name in ['catalog.json','index.html']:
            txt=(out/name).read_text(encoding='utf-8')
            self.assertIn('node animation',txt)
            self.assertIn('G12 pending',txt)

    def test_each_ready_state_requires_common_identity_and_own_exact_proof(self):
        ex_path=self.item/'example.json'
        acc_path=self.root/'previews'/self.t.SLUG/'acceptance.json'
        original_ex=json.loads(ex_path.read_text())
        original_acc=json.loads(acc_path.read_text())
        import gallery_g10a
        mutations=[
            ('schema',lambda a:a.update(schema='invalid')),
            ('runner',lambda a:a.update(engine_runner_sha256=gallery_g10a.RUNNER)),
            ('licenses',lambda a:a.update(license_sources={})),
            ('extra-entry',lambda a:a['subentries'].update(foreign={})),
            ('missing-entry',lambda a:a['subentries'].pop('g10/textures')),
        ]
        for statuses in [('ready','ready'),('ready','research'),('research','ready'),('research','research')]:
            ex=json.loads(json.dumps(original_ex))
            for sub,status in zip(ex['subentries'],statuses):sub['status']=status
            write_json(ex_path,ex)
            good=json.loads(json.dumps(original_acc))
            for row in good['subentries'].values():row['sources']=self.t.sources(gallery,self.item)
            write_json(acc_path,good);validate(self.root)
            for name,mutate in mutations:
                with self.subTest(statuses=statuses,mutation=name):
                    bad=json.loads(json.dumps(good));mutate(bad);write_json(acc_path,bad)
                    if 'ready' in statuses:
                        with self.assertRaises(gallery.GalleryError):validate(self.root)
                    else:validate(self.root)
            for index,sid in enumerate(['g10/textures','g10/animation']):
                for field in ['oracles','sources']:
                    with self.subTest(statuses=statuses,sid=sid,field=field):
                        bad=json.loads(json.dumps(good));bad['subentries'][sid][field]=[] if field=='oracles' else {}
                        write_json(acc_path,bad)
                        if statuses[index]=='ready':
                            with self.assertRaises(gallery.GalleryError):validate(self.root)
                        else:validate(self.root)

    def test_only_g10_without_runner_refuses_instead_of_silently_skipping(self):
        real=Path(__file__).resolve().parents[1]
        p=subprocess.run([sys.executable,real/'tools/verify_packages.py','--only','g10'],capture_output=True)
        self.assertNotEqual(p.returncode,0)
        self.assertIn(b'engine-g10',p.stderr)

    def test_selected_only_routing_ignores_unselected_archives(self):
        from unittest import mock
        import verify_g10b_packages
        for archives in [('g09',),('g11',),('g09','g11')]:
            with self.subTest(archives=archives):
                isolated=self.root/('routing-'+ '-'.join(archives))
                isolated.mkdir()
                for gid in archives:(isolated/(gid+'.zip')).write_bytes(b'unselected sentinel')
                with mock.patch.object(sys,'argv',['verify_packages.py','--only','g10']):
                    spec=importlib.util.spec_from_file_location('g10_route',TOOLS/'verify_packages.py')
                    route=importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(route)
                route.OUT=isolated
                with mock.patch.object(verify_g10b_packages,'verify',return_value=0)as selected:
                    self.assertEqual(route.main(),0)
                    selected.assert_called_once()
                for required in ['g09','g11','g10,g09','g10,g11']:
                    route._args.only=required
                    with mock.patch.object(verify_g10b_packages,'verify',return_value=0):
                        self.assertNotEqual(route.main(),0)



def wav_fixture(frames: int = 4, rate: int = 44100, channels: int = 2) -> bytes:
    """Minimal canonical PCM16 RIFF: 44-byte header + frames*channels*2 bytes."""
    block_align = channels * 2
    data = bytes(frames * block_align)
    byte_rate = rate * block_align
    header = b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVE"
    header += b"fmt " + struct.pack("<IHHIIHH", 16, 1, channels, rate, byte_rate,
                                    block_align, 16)
    header += b"data" + struct.pack("<I", len(data))
    return header + data


G12_LOCK_REL = "engine-locks/auto-ui-012.json"
# the fixture lock must carry the exact pinned PLAN-012 delivery identity
G12_COMMIT = gallery.G12_ENGINE_COMMIT
G12_RUNNER = gallery.G12_RUNNER_SHA256
G12_IDENTITY = gallery.G12_IDENTITY_SHA256


def g12_lock_data(**overrides) -> dict:
    data = {
        "schema": "ag-examples.engine-lock/1",
        "engine": {"repository": "fixture-plan012", "commit": G12_COMMIT,
                   "delivery_commit": G12_COMMIT, "sdk_pin": "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467",
                   "sdk_files": 681, "sdk_local_packages": 17,
                   "dependency_closure_packages": 479, "dependency_path_edges": 29,
                   "workspace_locks": dict(gallery.G12_WORKSPACE_LOCKS)},
        "platform": {"os": "windows-x64", "profile": "native-research",
                     "window": "1200x800-logical", "stack": {"main": 1, "worker": 1}},
        "runner": {"binary": "autographics-authoring", "sha256": G12_RUNNER,
                   "build": "fixture", "consumer_verified": ["fixture receipt"]},
        "identity": {"manifest": "research/plan012-identity.json",
                     "sha256": G12_IDENTITY, "files": 1536},
        "engine_path_policy": "fixture",
    }
    for key, value in overrides.items():
        section, _, field = key.partition("__")
        if field:
            data[section][field] = value
        else:
            data[section] = value
    return data


def g12_scene_data(bank_sha: str, frames: int = 4, **overrides) -> dict:
    scene = {
        "schema": "autographics.scene/7",
        "document_id": "g12-services",
        "behavior": None,
        "resources": ["circle", "quad", "cylinder", "player", "mob"],
        "objects": [
            {"id": 1, "name": "Character", "kind": "quad", "translation": [0.0, 0.0, 0.0],
             "scale": [0.8, 1.0, 1.0], "yaw": 0.0, "pitch": 0.0,
             "rgba": [0.9, 0.5, 0.25, 1.0], "visible": True, "parent": None,
             "resource": None, "sprite": None},
        ],
        "groups": [],
        "assets": [
            {"audio": {"rate": 44100, "channels": 2, "frames": frames}, "format": "wav",
             "sha256": bank_sha, "byte_length": 44 + frames * 4, "name": "bank.wav"},
        ],
        "cues": [
            {"name": "jump", "asset": "sha256:" + bank_sha, "start_frame": 0,
             "end_frame": frames, "gain": 1.0},
        ],
    }
    scene.update(overrides)
    return scene


def g12_example_data(status: str = "blocked", **sub_extra) -> dict:
    sub = {"id": "g12/audio", "project": "audio", "scene": "audio/scene.agscene",
           "status": status, "behavior": {"script": "audio/main.at", "api": "audio2d"},
           "notes": "audio ready; G12b HUD pending"}
    sub.update(sub_extra)
    return {
        "id": "g12", "slug": "g12-services", "title": "G12a fixture (HUD pending)",
        "category": "public-auto", "capabilities": ["C12"],
        "engine": {"lock": G12_LOCK_REL, "profile": "windows-native-x64"},
        "license_sources": {},  # bound by the builder once the bank sha exists
        "subentries": [sub],
        "source_of_truth": "fixture",
    }


class AudioProfileRoutingTest(unittest.TestCase):
    """PLAN-005 V-01 structural controls for the g12 audio item: scene/7 cue
    and bank strictness, lock identity binding and required-oracle coverage.
    No external runner."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="agx-g12-"))
        self.root = self.tmp / "repo"

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def build_g12_tree(self, *, scene: dict | None = None, example: dict | None = None,
                       lock: dict | None = None, wav_bytes: bytes | None = None,
                       frames: int = 4, acceptance: dict | None = None,
                       license_sources: bool = True,
                       declared_format: str = "wav") -> tuple[Path, str]:
        root = self.root
        blob = wav_fixture(frames) if wav_bytes is None else wav_bytes
        bank_sha = hashlib.sha256(blob).hexdigest()
        write_json(root / G12_LOCK_REL, lock or g12_lock_data())
        cat = {"schema": "ag-examples.catalog/1", "title": "fixture",
               "engine_lock": "engine-lock.json",
               "categories": {"public-auto": "x"},
               "logical_ids": [{"id": "g12", "slug": "g12-services",
                                "title": "G12a fixture (HUD pending)",
                                "capabilities": ["C12"]}],
               "subentries": [{"id": "g12/audio", "category": "public-auto",
                               "dimension": "2d"}],
               "platform_note": "fixture"}
        write_json(root / "catalog" / "index.json", cat)
        ex = example or g12_example_data(status="ready" if acceptance else "blocked")
        lic = root / "licenses" / (bank_sha + ".LICENSE")
        lic.parent.mkdir(parents=True, exist_ok=True)
        lic.write_text("fixture CC0", encoding="utf-8")
        if license_sources:
            ex["license_sources"] = {"licenses/" + bank_sha + ".LICENSE":
                                     gallery.sha256_file(lic)}
        else:
            # a non-empty binding that omits the bank license is still refused
            ex["license_sources"] = {"licenses/placeholder.LICENSE": "0" * 64}
        write_json(root / "examples" / "g12-services" / "example.json", ex)
        default_scene = g12_scene_data(bank_sha, frames)
        if declared_format != "wav":
            default_scene["assets"][0]["format"] = declared_format
        write_json(root / "examples" / "g12-services" / "audio" / "scene.agscene",
                   scene or default_scene)
        assets = root / "examples" / "g12-services" / "audio" / "assets"
        assets.mkdir(parents=True, exist_ok=True)
        (assets / (bank_sha + "." + declared_format)).write_bytes(blob)
        scripts = root / "examples" / "g12-services" / "audio"
        (scripts / "main.at").write_text("var ok=0\n", encoding="utf-8")
        (scripts / "main-alt.at").write_text("var ok=0\n", encoding="utf-8")
        (root / "examples" / "g12-services" / "audio" / "README.md").write_text(
            "fixture\n", encoding="utf-8")
        if acceptance is not None:
            write_json(root / "previews" / "g12-services" / "acceptance.json", acceptance)
        return root, bank_sha

    def validate_audio_scene(self, root, bank_sha, *, license_ok=True):
        """PLAN-006 moved the g12 example onto the migrated node2d registry,
        so the legacy scene/7 audio strictness is exercised one level below
        the example: the same validate_scene branch (allow_audio=True) that
        the historical form's validation path runs, called directly."""
        example_dir = root / "examples" / "g12-services"
        scene_path = example_dir / "audio" / "scene.agscene"
        sub = {"id": "g12/audio", "project": "audio", "scene": "audio/scene.agscene",
               "status": "blocked"}
        lic_rel = f"licenses/{bank_sha}.LICENSE"
        if license_ok:
            sources = {lic_rel: gallery.sha256_file(root / lic_rel)}
        else:
            sources = {"licenses/placeholder.LICENSE": "0" * 64}
        used: set[str] = set()
        gallery.validate_scene(example_dir, sub, scene_path, root, allow_audio=True,
                               license_sources=sources, used_license_sources=used)
        return used

    def test_audio_profile_values_accepted(self):
        self.assertIn("audio2d", gallery.VALID_APIS)
        self.assertIn("hud2d", gallery.VALID_APIS)
        self.assertIn("autographics.scene/7", gallery.VALID_SCENES)

    def test_legacy_g12_shape_refused_by_migration(self):
        # PLAN-006: the in-place migration is one-way; a legacy-shaped g12
        # example (historical subentry set) is refused by name.
        root, _ = self.build_g12_tree()
        with self.assertRaisesRegex(gallery.GalleryError, "exactly the migrated g12/audio"):
            validate(root)

    def test_scene7_without_cues_rejected(self):
        root, sha = self.build_g12_tree()
        scene = g12_scene_data(sha)
        del scene["cues"]
        (root / "examples" / "g12-services" / "audio" / "scene.agscene").write_text(
            json.dumps(scene), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "explicit cues array"):
            self.validate_audio_scene(root, sha)

    def test_cue_span_outside_frames_rejected(self):
        root, sha = self.build_g12_tree()
        scene = g12_scene_data(sha, frames=4)
        scene["cues"][0]["end_frame"] = 9
        (root / "examples" / "g12-services" / "audio" / "scene.agscene").write_text(
            json.dumps(scene), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "span outside the declared frames"):
            self.validate_audio_scene(root, sha)

    def test_wav_header_rate_drift_rejected(self):
        root, sha = self.build_g12_tree(frames=4)
        scene_path = root / "examples" / "g12-services" / "audio" / "scene.agscene"
        scene = json.loads(scene_path.read_text(encoding="utf-8"))
        scene["assets"][0]["audio"]["rate"] = 48000
        scene_path.write_text(json.dumps(scene), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "rate/channels drift"):
            self.validate_audio_scene(root, sha)

    def test_wav_frames_drift_rejected(self):
        root, sha = self.build_g12_tree(frames=4)
        scene_path = root / "examples" / "g12-services" / "audio" / "scene.agscene"
        scene = json.loads(scene_path.read_text(encoding="utf-8"))
        scene["assets"][0]["audio"]["frames"] = 5
        scene_path.write_text(json.dumps(scene), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "frames 4 != declared 5"):
            self.validate_audio_scene(root, sha)

    def test_ogg_masquerade_rejected(self):
        # a declared .ogg whose bytes are a PCM16 RIFF is refused on container
        # identity before anything downstream trusts it
        root, sha = self.build_g12_tree(declared_format="ogg")
        with self.assertRaisesRegex(gallery.GalleryError, "is not an Ogg container"):
            self.validate_audio_scene(root, sha)

    def test_bank_hash_drift_rejected(self):
        blob = wav_fixture(4)
        root, sha = self.build_g12_tree(wav_bytes=blob)
        blob2 = bytearray(blob)
        blob2[-1] ^= 0xFF
        (root / "examples" / "g12-services" / "audio" / "assets" / (sha + ".wav")).write_bytes(
            bytes(blob2))
        with self.assertRaisesRegex(gallery.GalleryError, "audio asset hash mismatch"):
            self.validate_audio_scene(root, sha)

    def test_scene_license_binding_required(self):
        root, sha = self.build_g12_tree()
        with self.assertRaisesRegex(gallery.GalleryError, "license missing"):
            self.validate_audio_scene(root, sha, license_ok=False)

    def test_scene_license_ledger_consumed(self):
        root, sha = self.build_g12_tree()
        used = self.validate_audio_scene(root, sha)
        self.assertEqual(used, {f"licenses/{sha}.LICENSE"})

    def test_license_missing_rejected(self):
        # the example-level license_sources binding stays enforced (the bank
        # license is still consumed by the migrated node projects)
        root, _ = self.build_g12_tree(license_sources=False)
        with self.assertRaisesRegex(gallery.GalleryError, "license missing"):
            validate(root)

    def test_g12_subentries_require_the_node2d_migration(self):
        root, _ = self.build_g12_tree()
        ex_path = root / "examples" / "g12-services" / "example.json"
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        ex["subentries"].append({"id": "g12/hud", "project": "hud",
                                 "scene": "hud/scene.agscene", "status": "blocked",
                                 "notes": "fixture"})
        ex_path.write_text(json.dumps(ex), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "node2d variants migration"):
            validate(root)

    def test_second_subentry_rejected(self):
        root, _ = self.build_g12_tree()
        ex_path = root / "examples" / "g12-services" / "example.json"
        ex = json.loads(ex_path.read_text(encoding="utf-8"))
        ex["subentries"].append({"id": "g12/hud", "project": "hud",
                                 "scene": "hud/scene.agscene", "status": "blocked",
                                 "notes": "fake"})
        ex["subentries"].append({"id": "g12/extra", "project": "x",
                                 "scene": "x/scene.agscene", "status": "blocked",
                                 "notes": "fake"})
        ex_path.write_text(json.dumps(ex), encoding="utf-8")
        with self.assertRaisesRegex(gallery.GalleryError, "exactly the migrated g12/audio"):
            validate(root)

    def test_lock_identity_drift_rejected(self):
        root, _ = self.build_g12_tree(lock=g12_lock_data(runner__sha256="a" * 64))
        with self.assertRaisesRegex(gallery.GalleryError,
                                    "does not match the verified PLAN-012 consumer"):
            validate(root)

    def test_migrated_required_oracle_names_preserved(self):
        # the eight legacy oracle names are preserved verbatim on the new
        # chain (Plan 006 §5.3): they are the migrated g12/audio receipt
        # contract; the hud entry pins the H01..H12 obligation ids.
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
        import gallery_g12b
        self.assertEqual(gallery.G12_REQUIRED_ORACLES["g12/audio"],
                         set(gallery_g12b.AUDIO_REQUIRED_ORACLES))
        self.assertEqual(gallery_g12b.HUD_REQUIRED_ORACLES,
                         {f"H{i:02d}" for i in range(1, 13)})



if __name__ == "__main__":
    unittest.main()
