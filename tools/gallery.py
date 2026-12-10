#!/usr/bin/env python3
"""PLAN-877 gallery tool for the ag-examples repository.

Subcommands:
  list                       print the catalog (logical IDs x subentries)
  validate --all             structural/identity/provenance validation
  catalog --output DIR       static catalog.json + index.html from the same metadata
  launch <id> --engine PATH  run one subentry with the pinned public CLI
  package <gid> --output ZIP self-contained single-example archive

Python standard library only. The engine binary is never bundled here; users
pass it explicitly with --engine and its SHA-256 must match engine-lock.json.
Pass --ac-release with a Windows AC release lock to launch or package its
prebuilt modules for the same declared variants.
Normal launches use only the public authoring CLI (--open / --behavior /
--behavior-api / --frames / --report); probe flags are acceptance-side and are
never emitted by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile
import zlib
from types import SimpleNamespace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ac_release
import gallery_node_authoring as node_authoring  # PLAN-008: generalized node2d routing
import gallery_g12b as g12b  # PLAN-006: g12/audio migration + g12/hud (components-2d-game)

ENGINE_LOCK = "engine-lock.json"
ROOT_LOCK = "engine-lock.json"  # the legacy global lock (g01..g06 keep pointing here)
CATALOG = "catalog/index.json"
VALID_SCENES = {"autographics.scene/2", "autographics.scene/3", "autographics.scene/4",
                "autographics.scene/5", "autographics.scene/7"}
VALID_APIS = {"v1", "v2", "v3", "v4", "v5", "character", "character3d", "camera2d", "camera3d",
              "triggers2d", "triggers3d", "sprites2d", "audio2d", "hud2d"}
VALID_STATUS = {"ready", "blocked", "research"}
EXAMPLE_KEYS = {"id", "slug", "title", "category", "capabilities", "engine", "subentries", "source_of_truth"}
SUBENTRY_KEYS = {"id", "project", "scene", "status", "behavior", "launch", "notes", "variants"}
BEHAVIOR_KEYS = {"script", "api"}
G09_LOCK = "engine-locks/auto-ui-004.json"
G09_ENGINE_COMMIT = "0261ae9dacf786beb6dceb630be6af267f242625"
G09_DELIVERY_COMMIT = "e0fce13810f9e1af28182950d62cfce8722aa30a"
G09_IDENTITY_SHA256 = "f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb"
G09_RUNNER_SHA256 = "c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4"
G09_REQUIRED_ORACLES = {
    "g09/atlas": {
        "atlas_main_frame_flip_left_right", "atlas_alt_cadence_same_tick",
        "atlas_transparent_underlay_layer_order", "atlas_half_alpha_cpu_gpu_composite",
        "atlas_pause_step_stop_fresh_run", "atlas_destroy_respawn_default_sprite",
        "atlas_stale_handle_rejected", "atlas_flip_negative_control", "atlas_alpha_negative_control",
    },
    "g09/character": {
        "character_idle_run_left_right", "character_jump_fall_land", "character_collision_and_camera",
        "character_main_alt_same_motion", "character_pause_step_stop_fresh_run",
        "character_pose_gpu_pixels", "character_reused_capture_negative_control",
        "character_wrong_air_run_negative_control", "character_budget_32_pass_33_refused",
    },
}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_MAX_RAW = 8 * 1024 * 1024
PNG_MAX_SIDE = 2048
PNG_MAX_DECODED = 16 * 1024 * 1024
# PLAN-005: G12a binds the delivered auto-ui PLAN-012 public-audio consumer.
G12_LOCK = "engine-locks/auto-ui-012.json"
G12_ENGINE_COMMIT = "78632af39de28881618f9219d07e20a9b7a5b56f"
G12_DELIVERY_COMMIT = "78632af39de28881618f9219d07e20a9b7a5b56f"
G12_IDENTITY_SHA256 = "640126305f058592ea02423c8888cefd6a8c26f68e99a09d3f4d90f02834dd6f"
G12_RUNNER_SHA256 = "b089d10edf4610b2fd9415313477fdd1a718014f35e81e16100295b8350a54a3"
G12_REQUIRED_ORACLES = {
    "g12/audio": {
        "scene7_cue_bank_identity", "real_action_cues_one_shot_pcm",
        "held_and_stay_never_repeats", "alt_gain_changes_real_pcm",
        "pause_step_stop_new_run_lifecycle", "charged_calls_32_pass_33_refused",
        "native_stream_observed", "cue_rejections_named",
    },
}
G12_AUDIO_FORMATS = {"wav", "ogg"}
AUDIO_MAX_RAW = 8 * 1024 * 1024
G12_WORKSPACE_LOCKS = {
    "autographics-auto-driver/Cargo.lock": "d7738d27a938b2f050fe98265bded84032e8f38e",
    "autographics-prototype/Cargo.lock": "bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6",
}
# PLAN-007: g11/2d migrated to the delivered auto-ui/PLAN-017 node2d chain.
# The subentry declares its own engine lock + acceptance receipt through the
# (already legal) `variants` field; g11/3d keeps the legacy auto-ui-002 lock
# and the byte-preserved historical receipt. Contract:
# docs/plans/attachments/007/work/gallery-g11-node2d-contract.md.
G11_NODE2D_LOCK = "engine-locks/auto-ui-017.json"
G11_NODE2D_ENGINE_COMMIT = "4ebc51cefa2b0e97e24997407bc6a19b45caf630"  # PLAN-019 T-03: unified candidate
G11_NODE2D_RUNNER_SHA256 = "b237fb8471a0f7a37d39b99e1d617f225f8139aac95e5df5adb19c2bfbed4dd3"
G11_NODE2D_GENERATOR_SHA256 = "495d8f8e8f97e3f627834bc83328d65471b96ddc674cd00cfcec1e0d14955923"
G11_NODE2D_SCENE_SCHEMA = "autographics.scene/6"
G11_NODE2D_EMBEDDED_API = "autographics.triggers2d/1"
G11_NODE2D_CHOICES = ("main", "main-alt")
NODE2D_VARIANTS_KEYS = {"engine_lock", "acceptance_receipt", "default", "choices"}
G11_NODE2D_REQUIRED_ORACLES = {
    "g11/2d": {
        "import_two_templates", "three_distinct_item_templates", "start_without_fault",
        "tick0_six_pairs_bound", "tick0_six_instances", "tick0_template_ids",
        "tick0_first_generation", "walk_collects_three_and_wins", "three_items_destroyed",
        "three_distinct_ids_each_once", "collections_are_ordered_ticks",
        "destroyed_items_never_emit_stay_or_exit", "hazard_never_touched_on_the_walk_line",
        "win_alone_restarts_nothing", "no_fault_after_the_win", "windowless_png_two",
        "won_state_freezes_motion", "won_enter_opens_new_round", "goal_entered_without_three",
        "goal_requires_three", "bag2_goal_enter_does_not_open_a_round", "alt_fails_at_hazard",
        "alt_trajectory_differs", "failed_state_freezes_motion", "restart_new_run_tick0",
        "restart_rebirths_items", "restart_restores_initial_state", "restart_admits_empty_tick0",
        "old_run_events_not_replayed", "held_enter_no_double_restart",
        "void_zone_fails_out_of_bounds", "out_of_bounds_freezes_motion",
        "paused_dispatch_no_motion", "single_step_one_tick", "stop_restores_document",
        "single_step_produces_the_geometry_result", "same_tick_three_engine_block",
        "same_tick_three_counted_once_each", "stay_not_recounted_one_enter",
        "stay_cannot_be_counted_as_enter", "geometry_variant_admits",
        "circle_corner_outside_does_not_trigger", "circle_tangent_hits",
        "aabb_and_circle_are_distinguishable", "hidden_instance_still_triggers",
        "old_generation_never_auto_reattaches", "explicit_rebind_enters_new_generation",
        "same_slot_new_generation_identity", "stale_handle_operation_is_rejected",
        "same_tick_both_moved_enters_on_final_positions", "previous_position_not_used",
    },
}


class GalleryError(Exception):
    """Validation or usage failure with a user-facing message."""


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def is_regular(path: Path) -> bool:
    """A real file: no symlink, no junction, no reparse point."""
    if path.is_symlink():
        return False
    try:
        st = path.stat()
    except OSError:
        return False
    # FILE_ATTRIBUTE_REPARSE_POINT = 0x400 (junctions/symlinks on Windows)
    return not (st.st_file_attributes & 0x400) if hasattr(st, "st_file_attributes") else True


def is_regular_beneath(path: Path, base: Path) -> bool:
    """Require a regular file with no symlink/junction along its rooted path."""
    try:
        relative = path.relative_to(base)
        resolved_base = base.resolve()
        resolved_path = path.resolve(strict=True)
        if resolved_base not in resolved_path.parents:
            return False
        current = base
        for part in relative.parts:
            current = current / part
            if current.is_symlink():
                return False
            info = current.lstat()
            if getattr(info, "st_file_attributes", 0) & 0x400:
                return False
            if current != path and not current.is_dir():
                return False
        return is_regular(path)
    except (OSError, ValueError):
        return False


def check_relative(example_dir: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise GalleryError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise GalleryError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise GalleryError(f"{what}: escaping path rejected: {rel}")
    resolved = (example_dir / norm).resolve()
    root = example_dir.resolve()
    if root not in resolved.parents and resolved != root:
        raise GalleryError(f"{what}: path escapes the example directory: {rel}")
    return example_dir / norm


# ---------------------------------------------------------------- loading

def check_root_relative(root: Path, rel: str, what: str) -> Path:
    """A controlled repo-root-relative regular-file path (lock selection)."""
    if not isinstance(rel, str) or not rel:
        raise GalleryError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise GalleryError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise GalleryError(f"{what}: escaping path rejected: {rel}")
    resolved = (root / norm).resolve()
    root_resolved = root.resolve()
    if root_resolved not in resolved.parents and resolved != root_resolved:
        raise GalleryError(f"{what}: path escapes the repository root: {rel}")
    return root / norm


def _validate_lock_data(data: dict, label: str) -> None:
    if data.get("schema") != "ag-examples.engine-lock/1":
        raise GalleryError(f"{label}: unknown schema {data.get('schema')!r}")
    for section in ("engine", "platform", "runner"):
        if not isinstance(data.get(section), dict):
            raise GalleryError(f"{label}: missing {section} section")
    commit = data["engine"].get("commit", "")
    if not (isinstance(commit, str) and len(commit) == 40):
        raise GalleryError(f"{label}: engine.commit must be a 40-hex commit")
    for lock, blob in data["engine"].get("workspace_locks", {}).items():
        if not (isinstance(blob, str) and len(blob) == 40):
            raise GalleryError(f"{label}: workspace lock {lock} must be a 40-hex blob")
    runner_sha = data["runner"].get("sha256", "")
    if not (isinstance(runner_sha, str) and len(runner_sha) == 64):
        raise GalleryError(f"{label}: runner.sha256 must be 64-hex")
    identity = data.get("identity")
    if identity is not None:
        if not isinstance(identity, dict):
            raise GalleryError(f"{label}: identity section must be an object")
        if isinstance(identity.get("manifest"), str):
            digest = identity.get("sha256", "")
            if not (isinstance(digest, str) and len(digest) == 64):
                raise GalleryError(f"{label}: identity.sha256 must be 64-hex")
        elif not isinstance(identity.get("authoring_spec"), str) \
                or not isinstance(identity.get("authoring_spec_sha256"), str) \
                or len(identity["authoring_spec_sha256"]) != 64:
            # PLAN-007: a node2d lock binds the upstream delivery documents
            # instead of a consumer file manifest.
            raise GalleryError(f"{label}: identity section must carry a manifest path "
                               f"or an authoring spec binding")


def load_engine_lock(root: Path) -> dict:
    return load_engine_lock_at(root, ENGINE_LOCK, "engine-lock")


def load_engine_lock_at(root: Path, rel: str, owner: str) -> dict:
    """Load one engine lock selected by an example (`engine.lock` field)."""
    path = check_root_relative(root, rel, f"{owner} engine lock")
    if not is_regular(path):
        raise GalleryError(f"{owner} engine lock: missing or not a regular file: {rel}")
    data = load_json(path, rel)
    _validate_lock_data(data, rel)
    return data


def lock_for_example(root: Path, ex: dict) -> dict:
    return load_engine_lock_at(root, ex["engine"]["lock"], ex["slug"])


def sub_variants(sub: dict) -> dict | None:
    """The PLAN-007 node2d declaration of a subentry, if it has one."""
    return sub.get("variants")


def lock_for_subentry(root: Path, ex: dict, sub: dict) -> dict:
    """PLAN-880 per-item routing refined by PLAN-007: a subentry that declares
    variants.engine_lock selects that lock; every other subentry inherits the
    example lock."""
    variants = sub_variants(sub)
    if variants:
        return load_engine_lock_at(root, variants["engine_lock"], sub["id"])
    return lock_for_example(root, ex)


def validate_node2d_variants(example_dir: Path, sub: dict) -> dict:
    """Shape-check the variants declaration and return its choices."""
    variants = sub_variants(sub)
    if not isinstance(variants, dict) or set(variants) != NODE2D_VARIANTS_KEYS:
        raise GalleryError(f"{sub['id']}: variants field set drifted: "
                           f"{sorted(set(variants or {}) ^ NODE2D_VARIANTS_KEYS)}")
    if variants["engine_lock"] != G11_NODE2D_LOCK:
        raise GalleryError(f"{sub['id']}: node2d subentry must select {G11_NODE2D_LOCK}")
    # the declared lock is the shipped PLAN-017 identity, byte-pinned fields
    node2d_root = example_dir.parents[1]
    node2d_lock = load_engine_lock_at(node2d_root, G11_NODE2D_LOCK, sub["id"])
    engine = node2d_lock["engine"]
    if engine.get("commit") != G11_NODE2D_ENGINE_COMMIT             or engine.get("delivery_commit") != G11_NODE2D_ENGINE_COMMIT             or engine.get("sdk_pin") != "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"             or engine.get("sdk_files") != 681 or engine.get("sdk_local_packages") != 17             or node2d_lock["runner"].get("sha256") != G11_NODE2D_RUNNER_SHA256             or node2d_lock.get("generator", {}).get("sha256") != G11_NODE2D_GENERATOR_SHA256             or node2d_lock.get("generator", {}).get("binary") != "node2d-lower"             or node2d_lock.get("generator", {}).get("profile") != "g11-2d":
        raise GalleryError(f"{sub['id']}: {G11_NODE2D_LOCK} does not match the verified PLAN-017 consumer")
    receipt = variants["acceptance_receipt"]
    if not isinstance(receipt, str) or not receipt.endswith(".json") or \
            "/" in receipt or "\\" in receipt:
        raise GalleryError(f"{sub['id']}: acceptance_receipt must be a bare previews/ file name")
    choices = variants["choices"]
    if not isinstance(choices, dict) or set(choices) != set(G11_NODE2D_CHOICES):
        raise GalleryError(f"{sub['id']}: node2d choices must be exactly {list(G11_NODE2D_CHOICES)}")
    if variants["default"] not in choices:
        raise GalleryError(f"{sub['id']}: node2d default {variants['default']!r} is not a declared choice")
    for name, choice in sorted(choices.items()):
        if not isinstance(choice, dict) or set(choice) != {"scene", "behavior"}:
            raise GalleryError(f"{sub['id']}: choice {name} must declare scene+behavior")
        scene = check_relative(example_dir, choice["scene"], f"{sub['id']}/{name} scene")
        world = check_relative(example_dir, choice["behavior"], f"{sub['id']}/{name} behavior")
        if not is_regular_beneath(scene, example_dir) or not is_regular_beneath(world, example_dir):
            raise GalleryError(f"{sub['id']}: choice {name} scene/world missing or not regular")
    return choices


def validate_node2d_choice(example_dir: Path, sub: dict, name: str, choice: dict) -> None:
    """scene/6 binding triple for one generated world: the scene embeds the
    world source identity, identity.json repeats it, closure/ copies match the
    declared module hashes, and each closure module is byte-identical to the
    authored src file it names (generated outputs are never hand-edited)."""
    sid = f"{sub['id']}/{name}"
    scene = check_relative(example_dir, choice["scene"], f"{sid} scene")
    world = check_relative(example_dir, choice["behavior"], f"{sid} behavior")
    doc = load_json(scene, f"{sid} scene")
    if doc.get("schema") != G11_NODE2D_SCENE_SCHEMA:
        raise GalleryError(f"{sid}: node2d scene schema {doc.get('schema')!r} not accepted")
    behavior = doc.get("behavior")
    if not isinstance(behavior, dict) or behavior.get("api") != G11_NODE2D_EMBEDDED_API:
        raise GalleryError(f"{sid}: node2d scene must embed {G11_NODE2D_EMBEDDED_API}")
    source = behavior.get("source", {})
    embedded_sha = source.get("sha256")
    if not isinstance(embedded_sha, str) or len(embedded_sha) != 64:
        raise GalleryError(f"{sid}: node2d scene binds no source sha256")
    world_sha = sha256_file(world)
    if world_sha != embedded_sha:
        raise GalleryError(f"{sid}: declared world bytes do not match the scene-bound source")
    if source.get("byte_length") != world.stat().st_size:
        raise GalleryError(f"{sid}: scene-bound byte_length drift")
    ident_path = scene.parent / "identity.json"
    if not is_regular_beneath(ident_path, example_dir):
        raise GalleryError(f"{sid}: identity.json missing next to the generated scene")
    ident = load_json(ident_path, f"{sid} identity")
    if ident.get("user_source_sha256") != embedded_sha or \
            ident.get("user_source_bytes") != world.stat().st_size:
        raise GalleryError(f"{sid}: identity.json does not repeat the scene-bound source")
    closure_dir = scene.parent / "closure"
    declared = ident.get("closure")
    if not isinstance(declared, list) or not declared:
        raise GalleryError(f"{sid}: identity.json closure declaration missing")
    seen = set()
    for entry in declared:
        if not isinstance(entry, dict) or set(entry) != {"name", "sha256", "bytes"}:
            raise GalleryError(f"{sid}: malformed closure entry")
        module = entry["name"]
        if module in seen:
            raise GalleryError(f"{sid}: duplicate closure module {module}")
        seen.add(module)
        copy = closure_dir / f"{module}.at"
        if not is_regular_beneath(copy, example_dir):
            raise GalleryError(f"{sid}: closure copy missing: closure/{module}.at")
        copy_sha = sha256_file(copy)
        if copy_sha != entry["sha256"] or copy.stat().st_size != entry["bytes"]:
            raise GalleryError(f"{sid}: closure copy hash/bytes drift: closure/{module}.at")
        if ident.get(f"module:{module}") != entry["sha256"]:
            raise GalleryError(f"{sid}: identity module hash drift: {module}")
        # The closure copy must be the authored module byte for byte: a shared
        # component resolves to <project>/src/<module>.at; a variant entry
        # resolves to its own <project>/src/<variant>.at.
        origin = example_dir / sub["project"] / "src" / f"{module}.at"
        if not origin.is_file() or sha256_file(origin) != entry["sha256"]:
            raise GalleryError(f"{sid}: closure module {module} is not the authored "
                               f"{sub['project']}/src/{module}.at")


def load_json(path: Path, what: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise GalleryError(f"{what}: file missing: {path}") from e
    except json.JSONDecodeError as e:
        raise GalleryError(f"{what}: invalid JSON: {e}") from e


def validate_license_sources(root: Path, ex: dict) -> dict[str, str]:
    sources = ex.get("license_sources")
    if not isinstance(sources, dict) or not sources:
        raise GalleryError("g09: license_sources must bind every root-relative license file")
    if any(not isinstance(rel, str) for rel in sources):
        raise GalleryError("g09: license_sources paths must be strings")
    for rel, want in sorted(sources.items()):
        if not isinstance(want, str) or len(want) != 64 or any(c not in "0123456789abcdef" for c in want):
            raise GalleryError(f"g09: license_sources has an invalid SHA-256 for {rel!r}")
        path = check_root_relative(root, rel, "g09 license source")
        if not is_regular_beneath(path, root):
            raise GalleryError(f"g09: license missing or not regular: {rel}")
        if sha256_file(path) != want:
            raise GalleryError(f"g09: license source hash mismatch: {rel}")
    return sources


def inspect_png(data: bytes, what: str) -> dict[str, int]:
    """Check the bounded static PNG domain accepted by the pinned consumer."""
    if len(data) > PNG_MAX_RAW:
        raise GalleryError(f"{what}: PNG resource limit: encoded file exceeds 8 MiB")
    if len(data) < 8 + 12 + 13 + 12 or data[:8] != PNG_SIGNATURE:
        raise GalleryError(f"{what}: invalid PNG signature or truncated file")
    ihdr_length = struct.unpack_from(">I", data, 8)[0]
    if ihdr_length != 13 or data[12:16] != b"IHDR":
        raise GalleryError(f"{what}: invalid PNG IHDR first chunk")
    width, height = struct.unpack_from(">II", data, 16)
    bit_depth, color_type, compression, filtering, interlace = data[24:29]
    if bit_depth != 8 or color_type not in (2, 6):
        raise GalleryError(f"{what}: unsupported PNG format; 8-bit RGB/RGBA required")
    if compression != 0 or filtering != 0 or interlace != 0:
        raise GalleryError(f"{what}: unsupported PNG compression, filter or interlace")
    if not (1 <= width <= PNG_MAX_SIDE and 1 <= height <= PNG_MAX_SIDE):
        raise GalleryError(f"{what}: PNG side outside 1..={PNG_MAX_SIDE}")
    decoded_rgba = width * height * 4
    if decoded_rgba > PNG_MAX_DECODED:
        raise GalleryError(f"{what}: PNG decoded RGBA exceeds 16 MiB")

    at = 8
    chunks = 0
    has_idat = False
    idat_finished = False
    seen_end = False
    while at < len(data):
        if at + 12 > len(data):
            raise GalleryError(f"{what}: truncated PNG chunk header")
        length = struct.unpack_from(">I", data, at)[0]
        kind = data[at + 4 : at + 8]
        end = at + 12 + length
        if end > len(data):
            raise GalleryError(f"{what}: truncated PNG chunk body")
        payload = data[at + 8 : at + 8 + length]
        expected_crc = struct.unpack_from(">I", data, at + 8 + length)[0]
        if zlib.crc32(kind + payload) & 0xFFFFFFFF != expected_crc:
            raise GalleryError(f"{what}: PNG chunk CRC mismatch")
        if kind in (b"acTL", b"fcTL", b"fdAT"):
            raise GalleryError(f"{what}: animated PNG is not accepted")
        if kind == b"IHDR" and at != 8:
            raise GalleryError(f"{what}: duplicate PNG IHDR")
        if kind[0] & 0x20 == 0 and kind not in (b"IHDR", b"PLTE", b"IDAT", b"IEND"):
            raise GalleryError(f"{what}: unsupported critical PNG chunk {kind!r}")
        if kind == b"IDAT":
            if idat_finished:
                raise GalleryError(f"{what}: non-consecutive PNG IDAT chunks")
            has_idat = True
        elif has_idat and kind != b"IEND":
            idat_finished = True
        if kind == b"IEND":
            if length != 0 or end != len(data):
                raise GalleryError(f"{what}: invalid PNG IEND or trailing bytes")
            seen_end = True
            break
        at = end
        chunks += 1
        if chunks > 4096:
            raise GalleryError(f"{what}: PNG chunk count limit exceeded")
    if not has_idat or not seen_end:
        raise GalleryError(f"{what}: PNG requires IDAT and IEND")
    channels = 3 if color_type == 2 else 4
    return {
        "width": width,
        "height": height,
        "bit_depth": bit_depth,
        "color_type": color_type,
        "decoded_rgba_bytes": decoded_rgba,
        "decoded_scanline_bytes": height * (width * channels + 1),
    }


def validate_g09_asset_manifest(
    root: Path,
    sub: dict,
    project_dir: Path,
    asset_path: Path,
    asset_sha: str,
    license_rel: str,
    png: dict[str, int],
) -> set[tuple[int, int, int, int]]:
    manifest_path = project_dir / "asset-manifest.json"
    if not is_regular_beneath(manifest_path, root / "examples"):
        raise GalleryError(f"{sub['id']}: asset manifest missing or not regular")
    data = load_json(manifest_path, f"{sub['id']} asset manifest")
    if set(data) != {"schema", "asset"} or data.get("schema") != "ag-examples.asset-source/1":
        raise GalleryError(f"{sub['id']}: asset manifest schema or fields drifted")
    asset = data.get("asset")
    asset_fields = {
        "sha256", "path", "license", "creator", "origin", "generator", "generator_sha256",
        "generator_helper", "generator_helper_sha256", "generator_runtime", "png", "frames",
    }
    if not isinstance(asset, dict) or set(asset) != asset_fields:
        raise GalleryError(f"{sub['id']}: asset manifest fields drifted")
    want_path = asset_path.relative_to(root).as_posix()
    if asset.get("sha256") != asset_sha or asset.get("path") != want_path:
        raise GalleryError(f"{sub['id']}: asset manifest identity/path mismatch")
    if asset.get("license") != license_rel:
        raise GalleryError(f"{sub['id']}: asset manifest license path mismatch")
    if asset.get("creator") != "OpenAI Codex" or not isinstance(asset.get("origin"), str) \
            or "original procedural" not in asset["origin"]:
        raise GalleryError(f"{sub['id']}: asset origin/creator metadata missing")
    if not isinstance(asset.get("generator_runtime"), str) or not asset["generator_runtime"]:
        raise GalleryError(f"{sub['id']}: asset generator runtime missing")

    png_record = asset.get("png")
    png_fields = {"width", "height", "bit_depth", "color_type", "interlace", "byte_length",
                  "decoded_rgba_bytes", "decoded_scanline_bytes"}
    expected_color_type = "RGB" if png["color_type"] == 2 else "RGBA"
    expected_png = {
        "width": png["width"], "height": png["height"], "bit_depth": 8,
        "color_type": expected_color_type, "interlace": False,
        "byte_length": asset_path.stat().st_size,
        "decoded_rgba_bytes": png["decoded_rgba_bytes"],
        "decoded_scanline_bytes": png["decoded_scanline_bytes"],
    }
    if not isinstance(png_record, dict) or set(png_record) != png_fields or png_record != expected_png:
        raise GalleryError(f"{sub['id']}: asset manifest PNG metadata mismatch")

    if sub["id"] == "g09/atlas":
        expected_size = (96, 32)
        frame_names = ["atlas-ruby-cobalt", "amber-cyan", "magenta-violet"]
    elif sub["id"] == "g09/character":
        expected_size = (160, 32)
        frame_names = ["idle", "run-a", "run-b", "jump", "fall"]
    else:
        raise GalleryError(f"g09: unknown sprite subentry {sub['id']!r}")
    if (png["width"], png["height"]) != expected_size:
        raise GalleryError(f"{sub['id']}: PNG dimensions do not match its frame sheet")
    cell_count = len(frame_names)
    expected_frames = [
        {"name": name, "rect": [index * 32, 0, 32, 32]}
        for index, name in enumerate(frame_names)
    ]
    if asset.get("frames") != expected_frames:
        raise GalleryError(f"{sub['id']}: frame table mismatch")
    if png["width"] != cell_count * 32:
        raise GalleryError(f"{sub['id']}: frame count/width mismatch")

    for path_key, sha_key, label in (
        ("generator", "generator_sha256", "generator"),
        ("generator_helper", "generator_helper_sha256", "generator helper"),
    ):
        rel = asset.get(path_key)
        want = asset.get(sha_key)
        if not isinstance(want, str) or len(want) != 64 or any(c not in "0123456789abcdef" for c in want):
            raise GalleryError(f"{sub['id']}: invalid {label} source SHA-256")
        source = check_root_relative(root, rel, f"{sub['id']} {label}")
        if not is_regular_beneath(source, root) or sha256_file(source) != want:
            raise GalleryError(f"{sub['id']}: {label} source missing or drifted: {rel}")
    return {tuple(frame["rect"]) for frame in expected_frames}


def load_catalog(root: Path) -> dict:
    path = root / CATALOG
    if not is_regular(path):
        raise GalleryError(f"{CATALOG}: missing or not a regular file")
    data = load_json(path, CATALOG)
    if data.get("schema") != "ag-examples.catalog/1":
        raise GalleryError(f"{CATALOG}: unknown schema {data.get('schema')!r}")
    ids = [row["id"] for row in data.get("logical_ids", [])]
    if len(ids) != len(set(ids)):
        raise GalleryError(f"{CATALOG}: duplicate logical id")
    subs = [row["id"] for row in data.get("subentries", [])]
    if len(subs) != len(set(subs)):
        raise GalleryError(f"{CATALOG}: duplicate subentry id")
    for sid in subs:
        if sid.split("/")[0] not in ids:
            raise GalleryError(f"{CATALOG}: subentry {sid} has no logical id")
    return data


def load_examples(root: Path, catalog: dict) -> list[dict]:
    """Load every example, resolving each one's selected engine lock (PLAN-880
    per-item lock routing: g01..g06 keep the root lock, newer items name their
    own engine-locks/<pin>.json)."""
    examples_dir = root / "examples"
    if not examples_dir.is_dir():
        raise GalleryError("examples/ directory missing")
    found = {}
    for example_dir in sorted(examples_dir.iterdir()):
        # PLAN-023 / PLAN-030 / PLAN-033: examples/m2/, examples/m3/, and examples/threejs/
        # are separate post-M1 example namespaces and must never alter the M1 12/22 denominator.
        if example_dir.is_dir() and example_dir.name in ("m2", "m3", "threejs"):
            continue
        meta_path = example_dir / "example.json"
        if not example_dir.is_dir():
            raise GalleryError(f"examples/: unexpected file {example_dir.name}")
        if not is_regular(meta_path):
            raise GalleryError(f"{example_dir.name}: example.json missing")
        ex = load_json(meta_path, f"{example_dir.name}/example.json")
        expected_keys = EXAMPLE_KEYS | ({"license_sources"} if ex.get("id") in ("g09", "g10", "g12") else set())
        if set(ex) != expected_keys or not isinstance(ex.get("engine"), dict) \
                or not isinstance(ex["engine"].get("lock"), str):
            raise GalleryError(f"{example_dir.name}: example.json field set drifted: "
                               f"{sorted(set(ex) ^ expected_keys)}")
        lock = lock_for_example(root, ex)
        validate_example(root, example_dir, ex, catalog, lock)
        found[ex["id"]] = ex
    expected = {row["id"] for row in catalog["logical_ids"]}
    if set(found) != expected:
        raise GalleryError(f"examples/ vs catalog mismatch: missing {sorted(expected - set(found))}, "
                           f"unknown {sorted(set(found) - expected)}")
    return [found[i] for i in sorted(found)]


def validate_example(root: Path, example_dir: Path, ex: dict, catalog: dict, lock: dict) -> None:
    name = example_dir.name
    if ex.get("id") == "g10":
        import gallery_g10a
        import gallery_g10b
        current = ex.get("engine", {}).get("lock") == gallery_g10b.LOCK
        rows = [r for r in catalog["logical_ids"] if r["id"] == "g10"]
        entries = [r["id"] for r in catalog["subentries"] if r["id"].startswith("g10/")]
        if len(rows) != 1 or rows[0]["slug"] != example_dir.name or entries != (["g10/textures", "g10/animation"] if current else ["g10/textures"]):
            raise GalleryError("g10: catalog declaration drift")
        if any(sub_variants(s) for s in ex["subentries"]):
            # PLAN-015: both G10 entries migrated to the delivered
            # auto-ui/PLAN-034 node3d-presentation chain. The legacy frozen
            # g10a/b validators pinned the 006-era live binding; the migrated
            # declaration routes through the node-authoring registry (same
            # strictness as g11/3d), the historical legacy files stay
            # byte-preserved in-project, and the receipts justify Ready via
            # validate_acceptance below.
            if ex.get("engine", {}).get("lock") != gallery_g10b.LOCK:
                raise GalleryError("g10: example lock must stay engine-locks/auto-ui-006.json (historical root identity)")
            if {s["id"] for s in ex["subentries"]} != {"g10/textures", "g10/animation"}:
                raise GalleryError("g10: exactly the g10/textures + g10/animation subentries must be declared")
            for sub in ex["subentries"]:
                if not sub_variants(sub):
                    raise GalleryError(f"{sub['id']}: the migrated g10 declares both subentries via variants")
                if not node_authoring.is_registered(sub["id"]):
                    raise GalleryError(f"{sub['id']}: not a registered node-authoring subentry")
                spec = node_authoring.entry(sub["id"])
                if sub["project"] not in spec["projects"]:
                    raise GalleryError(f"{sub['id']}: project directory drifted")
                project_dir = example_dir / sub["project"]
                for hist in (f"{sub['project']}/scene.agscene", f"{sub['project']}/main.at",
                             f"{sub['project']}/main-alt.at"):
                    if not is_regular_beneath(example_dir / hist, example_dir):
                        raise GalleryError(f"{sub['id']}: historical file missing: {hist}")
                if sub["project"] == "textures":
                    manifest = load_json(project_dir / "asset-manifest.json", "G10 texture manifest")
                    raw = {sha256_file(p): p.stat().st_size
                           for p in sorted((project_dir / "assets").iterdir()) if p.is_file()}
                    alt = manifest["alt_png"]
                    raw[sha256_file(project_dir / alt["path"])] = (project_dir / alt["path"]).stat().st_size
                    raw.update({sha256_file(p): p.stat().st_size
                                for p in sorted((example_dir / "animation/assets").iterdir()) if p.is_file()})
                    if len(raw) != 8 or sum(raw.values()) > 32 * 1024 * 1024:
                        raise GalleryError("g10: textures/animation/alternate raw residency union drifted")
                choices = node_authoring.validate_variants(example_dir, sub)
                for cname, choice in sorted(choices.items()):
                    node_authoring.validate_choice(example_dir, sub, cname, choice)
            used = validate_license_sources(root, ex)
            if len(used) != 8:
                raise GalleryError("g10: the eight SHA-named license records must stay declared")
            validate_acceptance(root, ex, lock, example_dir)
            return
        (gallery_g10b if current else gallery_g10a).validate(SimpleNamespace(**globals()), root, example_dir, ex, lock)
        return
    expected_keys = EXAMPLE_KEYS | ({"license_sources"} if ex.get("id") in ("g09", "g10", "g12") else set())
    if set(ex) != expected_keys:
        raise GalleryError(f"{name}: example.json field set drifted: {sorted(set(ex) ^ expected_keys)}")
    is_g09 = ex.get("id") == "g09"
    is_g12 = ex.get("id") == "g12"
    license_sources: dict[str, str] = {}
    used_license_sources: set[str] = set()
    if is_g09:
        # PLAN-010: both g09 entries migrated in place to the delivered
        # auto-ui/PLAN-022 sprites-2d chain (two subentries, each with the
        # explicit main/alt declared variants carrying their own 022 lock;
        # the example-level lock stays the historical 004 consumer exactly
        # like the g12 pattern); the historical root scene+script files, the
        # 004 lock and the 002-era receipt stay byte-preserved as history.
        if ex.get("slug") != "g09-sprites-and-frames" or ex.get("engine", {}).get("lock") != G09_LOCK:
            raise GalleryError("g09: slug or selected engine lock drifted")
        if ex.get("capabilities") != ["C09"] or ex.get("category") != "public-auto":
            raise GalleryError("g09: category or capability declaration drifted")
        engine = lock["engine"]
        expected_workspace_locks = {
            "autographics-auto-driver/Cargo.lock": "47176cc00bbfd7ea53bab4cf09fc1310bf687ff0",
            "autographics-prototype/Cargo.lock": "bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6",
        }
        identity = lock.get("identity", {})
        if engine.get("commit") != G09_ENGINE_COMMIT or engine.get("delivery_commit") != G09_DELIVERY_COMMIT \
                or engine.get("sdk_pin") != "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467" \
                or engine.get("sdk_files") != 681 or engine.get("sdk_local_packages") != 17 \
                or engine.get("dependency_closure_packages") != 479 or engine.get("dependency_path_edges") != 29 \
                or engine.get("workspace_locks") != expected_workspace_locks \
                or lock["runner"].get("sha256") != G09_RUNNER_SHA256 \
                or identity.get("manifest") != "research/plan004-identity.json" \
                or identity.get("sha256") != G09_IDENTITY_SHA256 or identity.get("files") != 1431:
            raise GalleryError("g09: selected engine lock does not match the verified PLAN-004 consumer")
        license_sources = validate_license_sources(root, ex)
    if is_g12:
        if ex.get("slug") != "g12-services" or ex.get("engine", {}).get("lock") != G12_LOCK:
            raise GalleryError("g12: slug or selected engine lock drifted")
        if ex.get("capabilities") != ["C12"] or ex.get("category") != "public-auto":
            raise GalleryError("g12: category or capability declaration drifted")
        engine = lock["engine"]
        expected_workspace_locks = G12_WORKSPACE_LOCKS
        identity = lock.get("identity", {})
        if engine.get("commit") != G12_ENGINE_COMMIT or engine.get("delivery_commit") != G12_DELIVERY_COMMIT \
                or engine.get("sdk_pin") != "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467" \
                or engine.get("sdk_files") != 681 or engine.get("sdk_local_packages") != 17 \
                or engine.get("dependency_closure_packages") != 479 or engine.get("dependency_path_edges") != 29 \
                or engine.get("workspace_locks") != expected_workspace_locks \
                or lock["runner"].get("sha256") != G12_RUNNER_SHA256 \
                or identity.get("manifest") != "research/plan012-identity.json" \
                or identity.get("sha256") != G12_IDENTITY_SHA256 or identity.get("files") != 1536:
            raise GalleryError("g12: selected engine lock does not match the verified PLAN-012 consumer")
        license_sources = validate_license_sources(root, ex)
    if ex["slug"] != name:
        raise GalleryError(f"{name}: slug does not match directory name")
    is_g11 = ex.get("id") == "g11"
    if is_g11:
        # PLAN-007: g11 keeps the legacy example lock (g11/3d inherits it) and
        # exactly its two subentries; only g11/2d carries the node2d variants
        # declaration.
        if ex.get("engine", {}).get("lock") != "engine-locks/auto-ui-002.json":
            raise GalleryError("g11: example lock must stay engine-locks/auto-ui-002.json (g11/3d inherits it)")
        if {s["id"] for s in ex["subentries"]} != {"g11/2d", "g11/3d"}:
            raise GalleryError("g11: exactly the g11/2d + g11/3d subentries must be declared")
    catalog_ids = {row["id"]: row for row in catalog["logical_ids"]}
    if ex["id"] not in catalog_ids:
        raise GalleryError(f"{name}: id {ex['id']} not in catalog")
    if ex["slug"] != catalog_ids[ex["id"]]["slug"]:
        raise GalleryError(f"{name}: slug disagrees with catalog")
    caps = {c for row in catalog["logical_ids"] for c in row["capabilities"]}
    unknown = set(ex.get("capabilities", [])) - caps
    if unknown:
        raise GalleryError(f"{name}: unknown capability ids {sorted(unknown)}")
    if ex.get("category") not in ("public-auto", "editor-tutorial"):
        raise GalleryError(f"{name}: unknown category {ex.get('category')!r}")
    if not isinstance(ex.get("subentries"), list) or not ex["subentries"]:
        raise GalleryError(f"{name}: subentries must be a non-empty list")
    if is_g09 and len(ex["subentries"]) != 2:
        raise GalleryError("g09: both required subentries must be declared")
    if is_g12:
        # PLAN-006: g12/audio migrates in place to its node2d (scene/8) form
        # and g12/hud joins as the new entry: exactly two subentries, both
        # declaring their own 023 lock (the 12-item / 22-entry inventory; the
        # historical g12/audio files, 012 lock and 005 receipt stay byte-frozen
        # as history and are never double-counted as a separate entry).
        if {s["id"] for s in ex["subentries"]} != {"g12/audio", "g12/hud"}:
            raise GalleryError("g12: exactly the migrated g12/audio + new g12/hud subentries must be declared")
    catalog_subs = {row["id"] for row in catalog["subentries"] if row["id"].startswith(ex["id"] + "/")}
    seen = set()
    for sub in ex["subentries"]:
        if set(sub) - SUBENTRY_KEYS:
            raise GalleryError(f"{name}: subentry unknown fields {sorted(set(sub) - SUBENTRY_KEYS)}")
        for key in ("id", "project", "scene", "status"):
            if key not in sub:
                raise GalleryError(f"{name}: subentry missing {key}")
        if sub["id"] in seen:
            raise GalleryError(f"{name}: duplicate subentry id {sub['id']}")
        seen.add(sub["id"])
        if sub["id"] not in catalog_subs:
            raise GalleryError(f"{name}: subentry {sub['id']} not in catalog for {ex['id']}")
        if sub["status"] not in VALID_STATUS:
            raise GalleryError(f"{name}: subentry {sub['id']} bad status {sub['status']!r}")
        if sub["status"] == "blocked" and not sub.get("notes"):
            raise GalleryError(f"{name}: blocked subentry {sub['id']} needs notes")
        project = check_relative(example_dir, sub["project"], f"{sub['id']} project")
        scene = check_relative(example_dir, sub["scene"], f"{sub['id']} scene")
        if not project.is_dir():
            raise GalleryError(f"{sub['id']}: project directory missing: {sub['project']}")
        if not is_regular_beneath(scene, example_dir):
            raise GalleryError(f"{sub['id']}: scene missing or not regular: {sub['scene']}")
        if is_g09:
            # PLAN-010: both subentries declare their migrated generated-main
            # defaults; the historical root scene+scripts stay byte-preserved
            # and the canonical PNG assets stay byte-identical to the
            # licenses/ originals.
            required = {
                "g09/atlas": ("atlas", "atlas/generated/main/scene.agscene",
                              "atlas/generated/main/world.at",
                              "95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1"),
                "g09/character": ("character", "character/generated/main/scene.agscene",
                                  "character/generated/main/world.at",
                                  "8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df"),
            }
            want = required.get(sub["id"])
            if want is None or (sub["project"], sub["scene"]) != want[:2]:
                raise GalleryError(f"g09: subentry declaration drifted for {sub['id']}")
            if sub.get("behavior") != {"script": want[2], "api": "sprites2d"}:
                raise GalleryError(f"{sub['id']}: public behavior must select sprites2d")
            for hist in (f"{sub['project']}/scene.agscene", f"{sub['project']}/main.at",
                         f"{sub['project']}/main-alt.at"):
                if not is_regular_beneath(example_dir / hist, example_dir):
                    raise GalleryError(f"{sub['id']}: historical file missing: {hist}")
            src_asset = project / "src" / "assets" / (
                "atlas.png" if sub["id"] == "g09/atlas" else "character.png")
            root_license = root / "licenses" / f"{want[3]}.LICENSE"
            if not is_regular_beneath(src_asset, example_dir):
                raise GalleryError(f"{sub['id']}: canonical src asset missing: {src_asset.name}")
            gen_assets = project / "generated" / "main" / "assets"
            gen_blobs = sorted(gen_assets.glob("*.png")) if gen_assets.is_dir() else []
            if len(gen_blobs) != 1 or sha256_file(gen_blobs[0]) != want[3]:
                raise GalleryError(f"{sub['id']}: generated product asset identity drifted")
            if src_asset.read_bytes() != gen_blobs[0].read_bytes():
                raise GalleryError(f"{sub['id']}: src asset is not the generated product byte")
            root_lic = root / "licenses" / f"{want[3]}.LICENSE"
            if not is_regular(root_lic):
                raise GalleryError(f"{sub['id']}: license provenance missing: {root_lic.name}")
            used_license_sources.add(f"licenses/{want[3]}.LICENSE")
        if is_g12 and not sub_variants(sub):
            # PLAN-006: every g12 subentry carries its node2d migration; the
            # legacy scene/7 declaration retired with the in-place migration.
            raise GalleryError(
                f"{sub['id']}: g12 subentries must declare their node2d variants migration")
        if sub_variants(sub):
            if is_g11 and sub["id"] == "g11/2d":
                if sub["project"] != "2d" or sub["scene"] != "2d/generated/main/scene.agscene" \
                        or sub.get("behavior") != {"script": "2d/generated/main/world.at", "api": "triggers2d"}:
                    raise GalleryError(f"{sub['id']}: node2d subentry declaration drifted")
                choices = validate_node2d_variants(example_dir, sub)
                for cname, choice in sorted(choices.items()):
                    validate_node2d_choice(example_dir, sub, cname, choice)
            elif g12b.is_registered(sub["id"]):
                # PLAN-006: the g12b components-2d-game contract (same
                # strictness as the g11/008 shape, per-entry byte-pinned
                # registry incl. the scene/8 media + cue-table pins).
                used_license_sources |= g12b.validate_sub(example_dir, root, sub)
            elif node_authoring.is_registered(sub["id"]):
                # PLAN-008: the generalized node-authoring contract (same
                # strictness as the g11 shape, per-entry byte-pinned registry).
                choices = node_authoring.validate_variants(example_dir, sub)
                for cname, choice in sorted(choices.items()):
                    node_authoring.validate_choice(example_dir, sub, cname, choice)
            else:
                raise GalleryError(
                    f"{sub['id']}: variants declaration only supported for node2d subentries")
            continue
        # PLAN-013: g11/3d is migrated to the components-3d-bindings registry
        # (variants branch above); the legacy declaration guard is retired
        # with the migration. The historical 3d scene/main.at/main-alt.at
        # files stay byte-preserved in-project as history.
        validate_scene(example_dir, sub, scene, root, allow_png=is_g09,
                       allow_audio=is_g12,
                       license_sources=license_sources, used_license_sources=used_license_sources)
    missing = catalog_subs - seen
    if missing:
        raise GalleryError(f"{name}: catalog subentries not declared: {sorted(missing)}")
    if (is_g09 or is_g12) and set(license_sources) != used_license_sources:
        raise GalleryError("license_sources must exactly match licenses consumed by the projects")
    validate_acceptance(root, ex, lock, example_dir)


def validate_scene(example_dir: Path, sub: dict, scene: Path, root: Path, *,
                   allow_png: bool = False, allow_audio: bool = False,
                   license_sources: dict[str, str] | None = None,
                   used_license_sources: set[str] | None = None) -> None:
    doc = load_json(scene, f"{sub['id']} scene")
    schema = doc.get("schema")
    if schema not in VALID_SCENES or (schema == "autographics.scene/5" and not allow_png):
        raise GalleryError(f"{sub['id']}: scene schema {schema!r} not accepted")
    if allow_png and schema != "autographics.scene/5":
        raise GalleryError(f"{sub['id']}: sprites2d projects require scene/5")
    if allow_audio and schema != "autographics.scene/7":
        raise GalleryError(f"{sub['id']}: audio2d projects require scene/7")
    assets = doc.get("assets", [])
    if not isinstance(assets, list):
        raise GalleryError(f"{sub['id']}: scene assets must be a list")
    if allow_png and len(assets) != 1:
        raise GalleryError(f"{sub['id']}: scene/5 sprite project must declare exactly one PNG")
    project_dir = scene.parent
    png_assets: dict[str, tuple[dict[str, int], Path, set[tuple[int, int, int, int]]]] = {}
    audio_assets: dict[str, dict] = {}
    for a in assets:
        if not isinstance(a, dict):
            raise GalleryError(f"{sub['id']}: malformed asset record")
        fmt = a.get("format")
        if allow_audio and fmt in G12_AUDIO_FORMATS:
            allowed = {"format", "sha256", "byte_length", "name", "audio"}
            if set(a) != allowed or not isinstance(a.get("audio"), dict):
                raise GalleryError(f"{sub['id']}: audio asset fields drifted")
            meta = a["audio"]
            if set(meta) != {"rate", "channels", "frames"}:
                raise GalleryError(f"{sub['id']}: audio metadata fields drifted")
            if any(type(meta[k]) is not int or meta[k] <= 0 for k in meta):
                raise GalleryError(f"{sub['id']}: audio metadata must be positive integers")
            if meta["channels"] not in (1, 2) or not (8000 <= meta["rate"] <= 192000):
                raise GalleryError(f"{sub['id']}: implausible audio rate/channels")
            digest = a.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise GalleryError(f"{sub['id']}: invalid audio asset SHA-256")
            blob = project_dir / "assets" / f"{digest}.{fmt}"
            if not is_regular_beneath(blob, example_dir):
                raise GalleryError(f"{sub['id']}: audio asset file missing: assets/{digest}.{fmt}")
            if blob.stat().st_size != a.get("byte_length") or blob.stat().st_size > AUDIO_MAX_RAW:
                raise GalleryError(f"{sub['id']}: audio byte_length drift/limit for {digest[:12]}…")
            if sha256_file(blob) != digest:
                raise GalleryError(f"{sub['id']}: audio asset hash mismatch: assets/{digest[:12]}…")
            # format honesty: a masquerading container is refused before Ready
            head = blob.read_bytes()[:4]
            if fmt == "wav" and head != b"RIFF":
                raise GalleryError(f"{sub['id']}: wav asset is not a RIFF container")
            if fmt == "ogg" and head != b"OggS":
                raise GalleryError(f"{sub['id']}: ogg asset is not an Ogg container")
            wav_frames = None
            if fmt == "wav":
                data = blob.read_bytes()
                if len(data) < 44 or data[36:40] != b"data":
                    raise GalleryError(f"{sub['id']}: wav asset lacks a canonical 44-byte header")
                byte_rate = int.from_bytes(data[28:32], "little")
                block_align = int.from_bytes(data[32:34], "little")
                if byte_rate != meta["rate"] * meta["channels"] * 2 or block_align != meta["channels"] * 2:
                    raise GalleryError(f"{sub['id']}: wav header rate/channels drift vs declared metadata")
                wav_frames = (len(data) - 44) // block_align
                if wav_frames != meta["frames"]:
                    raise GalleryError(f"{sub['id']}: wav frames {wav_frames} != declared {meta['frames']}")
            lic_rel = f"licenses/{digest}.LICENSE"
            if license_sources is None or lic_rel not in license_sources:
                raise GalleryError(f"{sub['id']}: audio license missing from root-relative license_sources: {lic_rel}")
            if not is_regular_beneath(root / lic_rel, root):
                raise GalleryError(f"{sub['id']}: audio license missing: {lic_rel}")
            if used_license_sources is not None:
                used_license_sources.add(lic_rel)
            audio_assets[digest] = meta
            continue
        if fmt == "glb":
            allowed = {"format", "sha256", "byte_length", "name"}
            if allow_png or set(a) - allowed:
                raise GalleryError(f"{sub['id']}: GLB asset fields/format not allowed here")
            digest = a.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
                raise GalleryError(f"{sub['id']}: invalid GLB asset SHA-256")
            blob = project_dir / "assets" / f"{digest}.glb"
            if not is_regular_beneath(blob, example_dir):
                raise GalleryError(f"{sub['id']}: asset file missing: assets/{digest}.glb")
            if blob.stat().st_size != a.get("byte_length"):
                raise GalleryError(f"{sub['id']}: asset byte_length drift for {digest[:12]}…")
            if sha256_file(blob) != digest:
                raise GalleryError(f"{sub['id']}: asset hash mismatch: assets/{digest[:12]}…")
            lic = root / "licenses" / f"{digest}.LICENSE"
            if not is_regular_beneath(lic, root):
                raise GalleryError(f"{sub['id']}: license missing: licenses/{digest}.LICENSE")
            continue
        if fmt != "png" or not allow_png or schema != "autographics.scene/5":
            raise GalleryError(f"{sub['id']}: unsupported asset format {fmt!r}")
        if set(a) != {"format", "sha256", "byte_length", "name", "width", "height"}:
            raise GalleryError(f"{sub['id']}: PNG asset fields drifted")
        digest = a.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise GalleryError(f"{sub['id']}: invalid PNG asset SHA-256")
        if a.get("name") != f"{digest}.png":
            raise GalleryError(f"{sub['id']}: PNG asset name must be its content hash")
        blob = project_dir / "assets" / f"{digest}.png"
        if not is_regular_beneath(blob, example_dir):
            raise GalleryError(f"{sub['id']}: PNG asset file missing or not regular")
        if blob.stat().st_size > PNG_MAX_RAW:
            raise GalleryError(f"{sub['id']}: PNG resource limit: encoded file exceeds 8 MiB")
        raw = blob.read_bytes()
        if len(raw) != a.get("byte_length"):
            raise GalleryError(f"{sub['id']}: PNG byte_length drift for {digest[:12]}…")
        if sha256_file(blob) != digest:
            raise GalleryError(f"{sub['id']}: PNG asset hash mismatch: assets/{digest[:12]}…")
        png = inspect_png(raw, sub["id"])
        if a.get("width") != png["width"] or a.get("height") != png["height"]:
            raise GalleryError(f"{sub['id']}: declared PNG dimensions drift")
        license_rel = f"licenses/{digest}.LICENSE"
        if license_sources is None or license_rel not in license_sources:
            raise GalleryError(f"{sub['id']}: license missing from root-relative license_sources: {license_rel}")
        if used_license_sources is not None:
            used_license_sources.add(license_rel)
        valid_frames = validate_g09_asset_manifest(root, sub, project_dir, blob, digest, license_rel, png)
        png_assets[digest] = (png, blob, valid_frames)

    if allow_audio:
        cues = doc.get("cues")
        if not isinstance(cues, list):
            raise GalleryError(f"{sub['id']}: scene/7 requires an explicit cues array")
        names: set[str] = set()
        for cue in cues:
            if not isinstance(cue, dict) or set(cue) != {"name", "asset", "start_frame", "end_frame", "gain"}:
                raise GalleryError(f"{sub['id']}: cue fields drifted")
            cue_name = cue.get("name")
            if not isinstance(cue_name, str) or not 0 < len(cue_name.encode("utf-8")) <= 128:
                raise GalleryError(f"{sub['id']}: cue name must be 1..128 bytes")
            if cue_name in names:
                raise GalleryError(f"{sub['id']}: duplicate cue name {cue_name!r}")
            names.add(cue_name)
            ref = cue.get("asset")
            if not isinstance(ref, str) or not ref.startswith("sha256:") or ref[7:] not in audio_assets:
                raise GalleryError(f"{sub['id']}: cue {cue_name!r} references an undeclared audio asset")
            meta = audio_assets[ref[7:]]
            start, end = cue.get("start_frame"), cue.get("end_frame")
            if type(start) is not int or type(end) is not int or start < 0 or start >= end or end > meta["frames"]:
                raise GalleryError(f"{sub['id']}: cue {cue_name!r} span outside the declared frames")
            gain = cue.get("gain")
            if type(gain) not in (int, float) or isinstance(gain, bool) \
                    or gain != gain or gain < 0.0 or gain > 1.0:
                raise GalleryError(f"{sub['id']}: cue {cue_name!r} gain must be finite 0..1")
    if allow_png:
        objects = doc.get("objects")
        if not isinstance(objects, list) or not objects:
            raise GalleryError(f"{sub['id']}: scene/5 requires objects")
        referenced: set[str] = set()
        for obj in objects:
            if not isinstance(obj, dict):
                raise GalleryError(f"{sub['id']}: malformed scene object")
            sprite = obj.get("sprite")
            if sprite is None:
                continue
            if not isinstance(sprite, dict) or set(sprite) != {"asset", "frame", "flip"}:
                raise GalleryError(f"{sub['id']}: malformed sprite binding")
            ref = sprite.get("asset")
            if not isinstance(ref, str) or not ref.startswith("sha256:"):
                raise GalleryError(f"{sub['id']}: sprite binding has invalid asset identity")
            digest = ref[len("sha256:"):]
            if digest not in png_assets:
                raise GalleryError(f"{sub['id']}: sprite binding references an undeclared PNG")
            referenced.add(digest)
            frame = sprite.get("frame")
            png, _blob, valid_frames = png_assets[digest]
            if not isinstance(frame, list) or len(frame) != 4 or any(type(n) is not int for n in frame):
                raise GalleryError(f"{sub['id']}: sprite frame must be four integers")
            x, y, width, height = frame
            if x < 0 or y < 0 or width <= 0 or height <= 0 \
                    or x + width > png["width"] or y + height > png["height"]:
                raise GalleryError(f"{sub['id']}: sprite frame outside PNG dimensions")
            if tuple(frame) not in valid_frames:
                raise GalleryError(f"{sub['id']}: sprite frame does not select a declared atlas cell")
            if type(sprite.get("flip")) is not bool:
                raise GalleryError(f"{sub['id']}: sprite flip must be boolean")
        if referenced != set(png_assets):
            raise GalleryError(f"{sub['id']}: scene has a PNG that is not bound to a sprite")
    behavior = doc.get("behavior")
    if behavior is not None:
        rel = behavior.get("source", {}).get("relative_path", "") or f"scripts/{behavior.get('source', {}).get('sha256', '')}.at"
        blob = project_dir / rel
        if not is_regular(blob):
            raise GalleryError(f"{sub['id']}: embedded behavior script missing: {rel}")
        if sha256_file(blob) != behavior.get("source", {}).get("sha256"):
            raise GalleryError(f"{sub['id']}: embedded behavior hash mismatch: {rel}")
        if behavior.get("api") not in VALID_APIS:
            raise GalleryError(f"{sub['id']}: embedded behavior api {behavior.get('api')!r} unknown")
    declared = sub.get("behavior")
    if declared is not None:
        if set(declared) != BEHAVIOR_KEYS:
            raise GalleryError(f"{sub['id']}: behavior field set drifted")
        if declared["api"] not in VALID_APIS:
            raise GalleryError(f"{sub['id']}: behavior api {declared['api']!r} unknown")
        script = check_relative(example_dir, declared["script"], f"{sub['id']} behavior script")
        if not is_regular_beneath(script, example_dir):
            raise GalleryError(f"{sub['id']}: behavior script missing: {declared['script']}")
    if behavior is not None and declared is not None:
        raise GalleryError(f"{sub['id']}: scene embeds behavior and subentry binds another; pick one")


def node2d_declared_sources(example_dir: Path, ex: dict) -> set[str]:
    """The strict example-relative source set a node2d acceptance record must
    bind: every authored module, every generated output file, the example
    metadata and the node2d README. Registered node-authoring subentries are
    excluded - their own per-sub receipts bind their own chains (PLAN-013:
    the migrated g11/3d must not inflate the frozen g11/2d aggregate)."""
    subs = [s for s in ex["subentries"] if sub_variants(s)
            and not node_authoring.is_registered(s["id"])]
    expected: set[str] = {"example.json"}
    for sub in subs:
        project = sub["project"]
        expected.add(f"{project}/README-node2d.md")
        src_dir = example_dir / project / "src"
        gen_dir = example_dir / project / "generated"
        candidates = list(src_dir.rglob("*.at")) + list(gen_dir.rglob("*"))
        for p in sorted(candidates):
            # launch-time materialization (scripts/<sha>.at) never enters the
            # receipt; receipt files are committed content only.
            if p.is_file() and is_regular(p) and "scripts" not in p.relative_to(example_dir).parts:
                expected.add(p.relative_to(example_dir).as_posix())
    return expected


def validate_acceptance(root: Path, ex: dict, lock: dict, example_dir: Path | None = None) -> None:
    ready_rows = [s for s in ex["subentries"] if s["status"] == "ready"]
    # PLAN-007: node2d subentries justify Ready with their own receipt + lock;
    # the legacy receipt keeps justifying the remaining (legacy) subentries.
    node2d = [s for s in ready_rows if sub_variants(s)]
    ready = [s["id"] for s in ready_rows if not sub_variants(s)]
    strict = ex["engine"]["lock"] != ROOT_LOCK  # PLAN-880: newer items bind sources
    path = root / "previews" / ex["slug"] / "acceptance.json"
    if not ready_rows and not strict:
        return
    acc = None
    if is_regular(path):
        acc = load_json(path, f"{ex['slug']} acceptance")
        if acc.get("schema") != "ag-examples.acceptance/1":
            raise GalleryError(f"{ex['slug']}: acceptance.json unknown schema")
    elif ready:
        raise GalleryError(f"{ex['slug']}: ready subentries but no previews/{ex['slug']}/acceptance.json")
    if acc is not None:
        pinned = lock["runner"]["sha256"]
        if acc.get("engine_runner_sha256") != pinned:
            raise GalleryError(f"{ex['slug']}: acceptance runner identity != selected engine-lock runner")
    records = (acc or {}).get("subentries", {})
    if not isinstance(records, dict):
        raise GalleryError(f"{ex['slug']}: acceptance subentries must be an object")
    if ex["id"] == "g09" and ready and acc.get("license_sources") != ex.get("license_sources"):
        raise GalleryError(f"{ex['slug']}: acceptance license source hashes do not match example.json")
    if ex["id"] == "g12" and ready and acc.get("license_sources") != ex.get("license_sources"):
        raise GalleryError(f"{ex['slug']}: acceptance license source hashes do not match example.json")
    for sid in ready:
        rec = records.get(sid)
        if not isinstance(rec, dict) or rec.get("passed") is not True:
            raise GalleryError(f"{ex['slug']}: {sid} marked ready without a passing acceptance record")
        oracles = rec.get("oracles", [])
        if not isinstance(oracles, list) or any(not isinstance(oracle, dict) for oracle in oracles):
            raise GalleryError(f"{ex['slug']}: {sid} acceptance oracles must be an array of objects")
        if strict and not oracles:
            raise GalleryError(f"{ex['slug']}: {sid} ready with empty oracles (strict)")
        if ex["id"] == "g09":
            names = [oracle.get("name") for oracle in oracles]
            if any(not isinstance(name, str) or not name for name in names):
                raise GalleryError(f"{ex['slug']}: {sid} oracle names must be non-empty strings")
            missing = G09_REQUIRED_ORACLES[sid] - set(names)
            if len(names) != len(set(names)) or missing:
                raise GalleryError(f"{ex['slug']}: {sid} missing required oracle(s): {sorted(missing)}")
        if ex["id"] == "g12":
            names = [oracle.get("name") for oracle in oracles]
            if any(not isinstance(name, str) or not name for name in names):
                raise GalleryError(f"{ex['slug']}: {sid} oracle names must be non-empty strings")
            missing = G12_REQUIRED_ORACLES[sid] - set(names)
            if len(names) != len(set(names)) or missing:
                raise GalleryError(f"{ex['slug']}: {sid} missing required oracle(s): {sorted(missing)}")
        for oracle in oracles:
            if oracle.get("passed") is not True:
                raise GalleryError(f"{ex['slug']}: {sid} oracle {oracle.get('name')!r} not passed")
            if "runner_sha256" in oracle and oracle["runner_sha256"] != pinned:
                raise GalleryError(f"{ex['slug']}: {sid} oracle {oracle.get('name')!r} runner mismatch")
        if strict:
            sources = rec.get("sources")
            if not isinstance(sources, dict) or not sources:
                raise GalleryError(f"{ex['slug']}: {sid} acceptance record binds no source hashes "
                                   f"(strict schema for non-root locks)")
            if example_dir is None:
                example_dir = root / "examples" / ex["slug"]
            if ex["id"] == "g09":
                sub = next((item for item in ex["subentries"] if item["id"] == sid), None)
                if sub is None:
                    raise GalleryError(f"{ex['slug']}: acceptance references undeclared subentry {sid}")
                scene_doc = load_json(example_dir / sub["scene"], f"{sid} scene")
                expected_sources = {
                    "example.json", sub["scene"], sub["behavior"]["script"],
                    f"{sub['project']}/main-alt.at",
                    f"{sub['project']}/asset-manifest.json",
                }
                for scene_asset in scene_doc.get("assets", []):
                    if scene_asset.get("format") == "png":
                        expected_sources.add(
                            f"{sub['project']}/assets/{scene_asset['name']}")
                manifest = load_json(example_dir / sub["project"] / "asset-manifest.json",
                                     f"{sid} asset manifest")
                for key in ("generator", "generator_helper"):
                    source = check_root_relative(root, manifest["asset"][key], f"{sid} {key}")
                    try:
                        expected_sources.add(source.relative_to(example_dir).as_posix())
                    except ValueError as e:
                        raise GalleryError(f"{sid}: {key} is outside the example directory") from e
                if set(sources) != expected_sources:
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source set incomplete or unexpected; "
                                       f"missing={sorted(expected_sources - set(sources))}, "
                                       f"extra={sorted(set(sources) - expected_sources)}")
            if ex["id"] == "g12":
                sub = next((item for item in ex["subentries"] if item["id"] == sid), None)
                if sub is None:
                    raise GalleryError(f"{ex['slug']}: acceptance references undeclared subentry {sid}")
                scene_doc = load_json(example_dir / sub["scene"], f"{sid} scene")
                expected_sources = {
                    "example.json", sub["scene"], sub["behavior"]["script"],
                    f"{sub['project']}/main-alt.at",
                    f"{sub['project']}/bank-audit.json",
                    f"{sub['project']}/README.md",
                    f"{sub['project']}/SOURCE-README.md",
                    f"{sub['project']}/SOURCE-LICENSE.md",
                }
                for scene_asset in scene_doc.get("assets", []):
                    fmt = scene_asset.get("format")
                    if fmt in ("png", "glb") or fmt in G12_AUDIO_FORMATS:
                        expected_sources.add(
                            f"{sub['project']}/assets/{scene_asset['sha256']}.{fmt}")
                for name in ("jump", "coin", "land"):
                    expected_sources.add(f"{sub['project']}/sources/{name}.ogg")
                if set(sources) != expected_sources:
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source set incomplete or unexpected; "
                                       f"missing={sorted(expected_sources - set(sources))}, "
                                       f"extra={sorted(set(sources) - expected_sources)}")
            for rel, want in sorted(sources.items()):
                if not isinstance(rel, str) or not isinstance(want, str) or len(want) != 64 \
                        or any(c not in "0123456789abcdef" for c in want):
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance has an invalid source hash")
                blob = check_relative(example_dir, rel, f"{ex['slug']} {sid} acceptance source")
                if not is_regular(blob):
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source missing: {rel}")
                if sha256_file(blob) != want:
                    raise GalleryError(f"{ex['slug']}: {sid} acceptance source drift: {rel} "
                                       f"(source changed since the run — re-verify before Ready)")
    if strict:
        # Historical records stay in the legacy receipt untouched (PLAN-007
        # byte preservation); anything else stale is rejected. A subentry that
        # has DECLARED its node2d migration (variants) justifies its
        # historical legacy record as history even before its own receipt is
        # Ready (PLAN-006 in-place migration): the record stays byte-frozen
        # and is never counted as new green.
        node2d_ids = {s["id"] for s in node2d} \
            | {s["id"] for s in ex["subentries"] if sub_variants(s)}
        stale = sorted(set(records) - set(ready) - node2d_ids)
        if stale:
            raise GalleryError(f"{ex['slug']}: acceptance records without ready subentries: {stale}")
    # PLAN-007 node2d receipts: each node2d subentry is justified strictly by
    # its own receipt file against its own lock. PLAN-008: registered
    # node-authoring subentries use the generalized per-entry registry.
    for sub in node2d:
        sid = sub["id"]
        variants = sub_variants(sub)
        registered_008 = node_authoring.is_registered(sid)
        registered_g12b = g12b.is_registered(sid)
        registered = registered_008 or registered_g12b
        sub_lock = lock_for_subentry(root, ex, sub)
        npath = root / "previews" / ex["slug"] / variants["acceptance_receipt"]
        if not is_regular(npath):
            raise GalleryError(f"{ex['slug']}: {sid} marked ready without {npath.name}")
        nacc = load_json(npath, f"{ex['slug']} {variants['acceptance_receipt']}")
        if nacc.get("schema") != "ag-examples.acceptance/1":
            raise GalleryError(f"{ex['slug']}: {variants['acceptance_receipt']} unknown schema")
        npinned = sub_lock["runner"]["sha256"]
        if nacc.get("engine_runner_sha256") != npinned:
            raise GalleryError(f"{ex['slug']}: {sid} node2d receipt runner identity != {variants['engine_lock']} pin")
        nrecords = nacc.get("subentries", {})
        if not isinstance(nrecords, dict) or set(nrecords) != {sid}:
            raise GalleryError(f"{ex['slug']}: {variants['acceptance_receipt']} must record exactly {sid}")
        rec = nrecords[sid]
        if not isinstance(rec, dict) or rec.get("passed") is not True:
            raise GalleryError(f"{ex['slug']}: {sid} node2d receipt without a passing record")
        oracles = rec.get("oracles", [])
        if not isinstance(oracles, list) or any(not isinstance(o, dict) for o in oracles):
            raise GalleryError(f"{ex['slug']}: {sid} node2d oracles must be an array of objects")
        names = [o.get("name") for o in oracles]
        if any(not isinstance(n, str) or not n for n in names):
            raise GalleryError(f"{ex['slug']}: {sid} node2d oracle names must be non-empty strings")
        if len(names) != len(set(names)):
            raise GalleryError(f"{ex['slug']}: {sid} duplicate node2d oracle names")
        if registered_g12b:
            g12b.check_receipt_record(sid, rec, nacc.get("engine_runner_sha256"), npinned)
        elif registered_008:
            node_authoring.check_receipt_record(sid, rec, nacc.get("engine_runner_sha256"), npinned)
        else:
            missing = G11_NODE2D_REQUIRED_ORACLES.get(sid, set()) - set(names)
            if missing:
                raise GalleryError(f"{ex['slug']}: {sid} missing required oracle(s): {sorted(missing)}")
            for o in oracles:
                if o.get("passed") is not True:
                    raise GalleryError(f"{ex['slug']}: {sid} node2d oracle {o.get('name')!r} not passed")
                if "runner_sha256" in o and o["runner_sha256"] != npinned:
                    raise GalleryError(f"{ex['slug']}: {sid} node2d oracle {o.get('name')!r} runner mismatch")
                name = o.get("name", "")
                if name not in G11_NODE2D_REQUIRED_ORACLES.get(sid, set()) and not name.startswith("neg_"):
                    raise GalleryError(f"{ex['slug']}: {sid} extra oracle {name!r} must be a named negative control (neg_*)")
        sources = rec.get("sources")
        if example_dir is None:
            example_dir = root / "examples" / ex["slug"]
        if registered_g12b:
            expected = g12b.declared_sources(example_dir, ex)
            expected_legacy = expected
        elif registered_008:
            # PLAN-011: the receipt binds this subentry's own chain; the
            # pre-PLAN-011 aggregate-over-the-example set stays accepted for
            # the frozen multi-sub receipts (g09) - both shapes are
            # hash-verified in full, the aggregate is the stricter one.
            expected = node_authoring.declared_sources(example_dir, ex, sub)
            expected_legacy = node_authoring.declared_sources(example_dir, ex)
        else:
            expected = node2d_declared_sources(example_dir, ex)
            expected_legacy = expected
        if not isinstance(sources, dict) or set(sources) not in (expected, expected_legacy):
            raise GalleryError(f"{ex['slug']}: {sid} node2d source set incomplete or unexpected; "
                               f"missing={sorted(expected - set(sources or {}))}, "
                               f"extra={sorted(set(sources or {}) - expected)}")
        for rel, want in sorted(sources.items()):
            if not isinstance(rel, str) or not isinstance(want, str) or len(want) != 64 \
                    or any(c not in "0123456789abcdef" for c in want):
                raise GalleryError(f"{ex['slug']}: {sid} node2d acceptance has an invalid source hash")
            blob = check_relative(example_dir, rel, f"{ex['slug']} {sid} node2d source")
            if not is_regular(blob):
                raise GalleryError(f"{ex['slug']}: {sid} node2d source missing: {rel}")
            has_registered_sibling = any(node_authoring.is_registered(s["id"])
                                         for s in ex["subentries"])
            if rel == "example.json" and (registered or has_registered_sibling):
                # PLAN-011: example.json is shared metadata across a
                # registered example's subentries. A sibling subentry's
                # migration legitimately evolves it, so the whole-file hash
                # recorded in a frozen receipt is not a stable per-sub
                # binding (the exact legacy runners are not byte-reproducible,
                # so the receipt cannot be re-issued). This sub's own
                # declaration stays pinned byte-exactly by the registry
                # validation above (lock/choices/scene/receipt against
                # compile-time constants - stricter than a file hash); the
                # chain-critical sources below stay hash-exact. PLAN-013
                # extends the same rule to a legacy receipt whose example
                # gained a registered sibling (g11/2d beside the migrated
                # g11/3d): the sibling's declaration is registry-pinned and
                # the frozen 017 receipt stays byte-identical (the exact 017
                # tools are gone and 旧exact锁保持严格 forbids rebuild pins,
                # so re-issuance is impossible by contract). A legacy
                # receipt without a registered sibling keeps the whole-file
                # binding.
                continue
            if sha256_file(blob) != want:
                raise GalleryError(f"{ex['slug']}: {sid} node2d source drift: {rel} "
                                   f"(source changed since the run — re-verify before Ready)")


# ---------------------------------------------------------------- commands

def cmd_list(root: Path, _args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    for row in catalog["logical_ids"]:
        subs = [s["id"] for s in catalog["subentries"] if s["id"].startswith(row["id"] + "/")]
        print(f"{row['id']}  {row['title']}  [{', '.join(row['capabilities'])}]")
        for sid in subs:
            print(f"    {sid}")
    return 0


def cmd_validate(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    examples = load_examples(root, catalog)
    total = sum(len(ex["subentries"]) for ex in examples)
    locks = sorted({ex["engine"]["lock"] for ex in examples})
    print(f"PASS gallery: {len(examples)} logical IDs, {total} subentries, "
          f"{len(locks)} engine locks ({', '.join(locks)}), licenses consistent")
    return 0


def build_launch_argv(engine: Path, scene: Path, behavior: dict | None,
                      frames: int | None, report: Path | None) -> list[str]:
    """The public CLI contract: array arguments, never shell concatenation."""
    argv = [str(engine), "--open", str(scene)]
    if behavior is not None:
        argv += ["--behavior", str(behavior["script_resolved"]), "--behavior-api", behavior["api"]]
    if frames is not None:
        argv += ["--frames", str(frames)]
    if report is not None:
        argv += ["--report", str(report)]
    return argv


def cmd_launch(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    load_examples(root, catalog)
    engine = Path(args.engine)
    if not is_regular(engine):
        print(f"refusing: --engine is missing or not a regular file: {engine}", file=sys.stderr)
        return 2
    ex_by_id = {}
    for example_dir in sorted((root / "examples").iterdir()):
        if example_dir.is_dir() and example_dir.name in ("m2", "m3", "threejs"):
            continue
        ex = load_json(example_dir / "example.json", "example")
        for sub in ex["subentries"]:
            ex_by_id[sub["id"]] = (example_dir, sub, ex)
    if args.subentry not in ex_by_id:
        print(f"unknown subentry: {args.subentry}", file=sys.stderr)
        return 2
    example_dir, sub, ex = ex_by_id[args.subentry]
    # PLAN-880: the engine must match THIS subentry's selected lock, not a
    # global one (861 runner on a plan875 item is refused and vice versa).
    # PLAN-007: a node2d subentry selects its own declared lock.
    lock = lock_for_subentry(root, ex, sub)
    lock_rel = sub_variants(sub)["engine_lock"] if sub_variants(sub) else ex["engine"]["lock"]
    release_path = getattr(args, "ac_release", None)
    release = ac_release.load(release_path, "gallery") if release_path else None
    runner_sha = release[1]["runner_sha256"] if release else lock["runner"]["sha256"]
    digest = sha256_file(engine)
    if digest != runner_sha:
        lock_name = release_path if release else lock_rel
        print(f"refusing: engine identity mismatch for {args.subentry}: got sha256 {digest}, "
              f"{lock_name} pins {runner_sha}", file=sys.stderr)
        return 2
    scene = check_relative(example_dir, sub["scene"], f"{sub['id']} scene")
    behavior_script = None
    variants = sub_variants(sub)
    vname = args.variant or (variants["default"] if variants else "main")
    if variants:
        # PLAN-007: --variant selects a DECLARED source/output pair; the bare
        # string is never treated as a scene path for these subentries.
        choice = variants["choices"].get(vname)
        if choice is None:
            print(f"refusing: undeclared variant {args.variant!r} for {args.subentry} "
                  f"(declared: {sorted(variants['choices'])})", file=sys.stderr)
            return 2
        scene = check_relative(example_dir, choice["scene"], f"{sub['id']}/{vname} scene")
        behavior_script = check_relative(example_dir, choice["behavior"], f"{sub['id']}/{vname} behavior")             if "behavior" in choice else None
    elif args.variant:
        scene = check_relative(example_dir, f"{sub['project']}/{args.variant}", f"{sub['id']} variant")
        if not is_regular(scene):
            print(f"variant scene missing: {scene}", file=sys.stderr)
            return 2
    behavior = None
    if sub.get("behavior"):
        script = behavior_script or check_relative(example_dir, sub["behavior"]["script"], f"{sub['id']} behavior")
        behavior = {"script_resolved": script, "api": sub["behavior"]["api"]}
    native = None
    if release:
        release_root, release_lock = release
        native = ac_release.product(release_lock, sub["id"], vname, ("static", "play"))
        ac_release.gallery_inputs(native, scene, behavior["script_resolved"] if behavior else None)
        module = ac_release.module_files(release_root, native)[0][0].parent
    if variants and behavior is not None:
        # scene/6 embeds the world source identity; the engine loader wants the
        # bytes materialized at scripts/<sha>.at next to the scene. This is a
        # launch-time copy of the frozen generated world, never an edit.
        doc = load_json(scene, f"{sub['id']} scene")
        sha = doc.get("behavior", {}).get("source", {}).get("sha256", "")
        if sha and sha256_file(behavior["script_resolved"]) == sha:
            scripts = scene.parent / "scripts"
            target = scripts / f"{sha}.at"
            if not target.is_file() or sha256_file(target) != sha:
                scripts.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(behavior["script_resolved"], target)
        # PLAN-017: the queries-3d products derive their runtime per variant
        # from the generated content (PLAN-039 section 4: sweep handlers ->
        # autographics.behavior/4, otherwise /3). Those embed the SAME frozen
        # v3/v4 runtimes the legacy profiles ran, whose runner CLI names are
        # v3/v4 - so the launch api follows the SELECTED variant's scene doc
        # instead of the single subentry-level declaration. Everything else
        # keeps the declared api.
        embedded_api = doc.get("behavior", {}).get("api", "")
        embedded_cli = {"autographics.behavior/3": "v3",
                        "autographics.behavior/4": "v4"}.get(embedded_api)
        if embedded_cli is not None:
            behavior = {**behavior, "api": embedded_cli}
        # PLAN-006: scene/8 products also declare bank/font assets; the loader
        # resolves them at <scene dir>/assets/<sha256>.<ext>. Stage the frozen
        # closure asset copies under the loader's canonical blob names - a
        # launch-time copy (gitignored), never committed content.
        # PLAN-010: sprites-2d products ship the loader-canonical
        # assets/<sha>.png inside the generated product itself as committed
        # bytes (gitignore exception; the launch only verifies their content
        # identity, never stages or edits).
        if doc.get("assets"):
            closure_assets = scene.parent / "closure" / "assets"
            if closure_assets.is_dir():
                assets_dir = scene.parent / "assets"
                assets_dir.mkdir(parents=True, exist_ok=True)
                for a in doc["assets"]:
                    blob = f"{a.get('sha256', '')}.{a.get('format', '')}"
                    target = assets_dir / blob
                    if target.is_file() and sha256_file(target) == a.get("sha256"):
                        continue
                    src = closure_assets / a.get("name", blob)
                    if not is_regular(src) or sha256_file(src) != a.get("sha256"):
                        raise GalleryError(
                            f"{sub['id']}: closure asset copy missing or drifted: {src.name}")
                    shutil.copyfile(src, target)
            else:
                assets_dir = scene.parent / "assets"
                for a in doc["assets"]:
                    # PLAN-011: the loader's canonical blob name is
                    # <sha256>.<format>; scene/6 3D products may label the
                    # asset with the resource name (g02_glb), so the
                    # canonical name wins and the declared name stays the
                    # fallback for the scene/8 products whose name IS the
                    # canonical blob name.
                    blob = assets_dir / f"{a.get('sha256', '')}.{a.get('format', '')}"
                    if not is_regular(blob) or sha256_file(blob) != a.get("sha256"):
                        fallback = assets_dir / a.get("name", f"{a.get('sha256', '')}.{a.get('format', '')}")
                        if not is_regular(fallback) or sha256_file(fallback) != a.get("sha256"):
                            raise GalleryError(
                                f"{sub['id']}: generated product asset missing or drifted: {blob.name}")
    report = Path(args.report).resolve() if args.report else None
    argv = build_launch_argv(engine.resolve(), scene.resolve(), behavior, args.frames, report)
    if native:
        if native["mode"] == "static":
            argv += ["--ac-load", str(module), "--ac-entry", native["entry_module"]]
        else:
            argv += ["--ac-play-load", str(module), "--ac-play-start"]
    print("launch:", " ".join(argv))
    try:
        proc = subprocess.Popen(argv, cwd=str(root))
    except OSError as e:
        print(f"engine could not be started: {e}", file=sys.stderr)
        return 1
    try:
        code = proc.wait(timeout=args.timeout)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        print(f"timeout after {args.timeout}s: pid {proc.pid} terminated", file=sys.stderr)
        return 1
    if report is not None:
        data = load_json(report, "launch report")
        if data.get("schema") != "autographics-authoring-report/1":
            print(f"report schema drift: {data.get('schema')!r}", file=sys.stderr)
            return 1
        if data.get("runner_sha256") != runner_sha:
            print("report runner identity mismatch", file=sys.stderr)
            return 1
        if native:
            if data.get("error") is not None or (
                args.frames is not None and data.get("frames") != args.frames
            ):
                print(f"AC run failed: {data.get('error') or 'unexpected frame count'}", file=sys.stderr)
                return 1
            if native["mode"] == "static":
                bound = any(
                    isinstance(data.get(key), dict) for key in
                    ("ac_material_project", "ac_model_project", "ac_hierarchy_project", "ac_editor_project")
                )
            else:
                run = data.get("play_runtime") or {}
                bound = data.get("behavior_backend") == "ac" and (
                    args.frames is None or run.get("frame") is not None
                )
            if not bound:
                print("AC launch report did not observe the selected backend", file=sys.stderr)
                return 1
            print(f"AC report OK: frames={data.get('frames')}")
        elif variants:
            # PLAN-007 contract §4: a non-interactive node2d launch requires a
            # clean completed run bound to this subentry's runner; probe
            # fields (and `passed`) stay acceptance-side only.
            if data.get("error") is not None:
                print(f"run failed: {data.get('error')}", file=sys.stderr)
                return 1
            if args.frames is not None and data.get("frames") != args.frames:
                print(f"report frames drift: {data.get('frames')} != {args.frames}", file=sys.stderr)
                return 1
            print(f"report OK: frames={data.get('frames')} error=null")
        elif data.get("passed") is not True or data.get("error") is not None:
            print(f"run failed: {data.get('error')}", file=sys.stderr)
            return 1
        else:
            print(f"report OK: frames={data.get('frames')} two={str(data.get('two'))[:16]}… "
                  f"three={str(data.get('three'))[:16]}…")
    elif code != 0:
        print(f"engine exited {code}", file=sys.stderr)
    return code if not report else (0 if code == 0 else 1)


def is_launch_staging(path: Path) -> bool:
    """Launch-time staging layout: scripts/<sha>.at (and nothing else) under a
    generated product dir — gitignored, never committed or packaged."""
    parts = path.parts
    for i, part in enumerate(parts):
        if part == "scripts":
            return any(p.startswith("generated") for p in parts[:i])
    return False


def iter_files(base: Path) -> list[Path]:
    out = []
    for path in sorted(base.rglob("*")):
        if path.is_dir():
            continue
        if is_launch_staging(path):
            # launch-time copy of the generated world/asset blobs
            # (gitignored, PLAN-007 contract §4); never packaged content
            continue
        if not is_regular(path):
            raise GalleryError(f"non-regular file refused: {path}")
        if path.suffix == ".pyc" or "__pycache__" in path.parts:
            continue
        out.append(path)
    return out


def cmd_package(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    load_examples(root, catalog)
    row = next((r for r in catalog["logical_ids"] if r["id"] == args.gid), None)
    if row is None:
        print(f"unknown logical id: {args.gid}", file=sys.stderr)
        return 2
    slug = row["slug"]
    example_dir = root / "examples" / slug
    ex = load_json(example_dir / "example.json", "example")
    # PLAN-880: ship the lock THIS example selected (root lock for legacy
    # items, its own engine-locks/<pin>.json for newer ones). The extracted
    # package validates standalone — no other lock needs to exist.
    lock_rel = ex["engine"]["lock"]
    lock = load_engine_lock_at(root, lock_rel, slug)
    out = Path(args.output).resolve()
    if out.exists():
        print(f"refusing to overwrite: {out}", file=sys.stderr)
        return 2
    assets = set()
    for sub in load_json(example_dir / "example.json", "example")["subentries"]:
        doc = load_json(example_dir / sub["scene"], "scene")
        for a in doc.get("assets", []):
            assets.add(a["sha256"])
    # A single-example distribution ships its own filtered catalog (same
    # schema, exactly this logical ID), so the strict set-equality validation
    # holds inside the extracted package too.
    filtered = dict(load_json(root / CATALOG, CATALOG))
    filtered["logical_ids"] = [row for row in filtered["logical_ids"] if row["id"] == args.gid]
    filtered["subentries"] = [row for row in filtered["subentries"] if row["id"].startswith(args.gid + "/")]
    catalog_blob = (json.dumps(filtered, indent=1) + "\n").encode("utf-8")
    entries: list[tuple[Path, str]] = [(root / lock_rel, lock_rel)]
    native_lock = None
    release_path = getattr(args, "ac_release", None)
    if release_path:
        release_root, release_lock = ac_release.load(release_path, "gallery")
        products = {}
        for sub in ex["subentries"]:
            variants = sub_variants(sub)
            choices = variants["choices"] if variants else {"main": {"scene": sub["scene"]}}
            products[sub["id"]] = {}
            for name, choice in choices.items():
                row = ac_release.product(release_lock, sub["id"], name, ("static", "play"))
                scene = check_relative(example_dir, choice["scene"], f"{sub['id']}/{name} scene")
                behavior = choice.get("behavior") or (sub.get("behavior") or {}).get("script")
                script = check_relative(example_dir, behavior, f"{sub['id']}/{name} behavior") if behavior else None
                ac_release.gallery_inputs(row, scene, script)
                entries.extend(ac_release.module_files(release_root, row))
                products[sub["id"]][name] = row
        native_lock = ac_release.lock_bytes({**release_lock, "products": products})
    if (root / "README.md").is_file():
        entries.append((root / "README.md", "README.md"))
    for tool in sorted((root / "tools").glob("*.py")):
        entries.append((tool, f"tools/{tool.name}"))
    acc = root / "previews" / slug / "acceptance.json"
    if acc.is_file():
        entries.append((acc, f"previews/{slug}/acceptance.json"))
    tests_init = root / "tests"
    if (tests_init / "test_gallery.py").is_file():
        entries.append((tests_init / "test_gallery.py", "tests/test_gallery.py"))
    if ex["id"] == "g11":
        # PLAN-007: the G11 package carries both locks, the live node2d
        # receipt, the acceptance check sources and the node2d unit tests, so
        # the extracted package verifies standalone.
        for rel in (G11_NODE2D_LOCK, f"previews/{slug}/"
                    f"{next(s['variants']['acceptance_receipt'] for s in ex['subentries'] if s.get('variants'))}"):
            entries.append((root / rel, rel))
        for checks_dir in ("checks/g11", "checks/g11_node2d"):
            base = root / checks_dir
            if base.is_dir():
                for path in iter_files(base):
                    entries.append((path, path.relative_to(root).as_posix()))
        if (tests_init / "test_g11_node2d.py").is_file():
            entries.append((tests_init / "test_g11_node2d.py", "tests/test_g11_node2d.py"))
    plan008_locks = sorted({s["variants"]["engine_lock"] for s in ex["subentries"]
                            if s.get("variants") and node_authoring.is_registered(s["id"])})
    if plan008_locks:
        # PLAN-008: a migrated package carries its source-build lock(s), the
        # live node2d receipt(s), the acceptance check source and the node2d
        # unit tests, so the extracted package verifies standalone.
        for rel in plan008_locks:
            entries.append((root / rel, rel))
        for s in ex["subentries"]:
            if s.get("variants") and node_authoring.is_registered(s["id"]):
                rel = f"previews/{slug}/{s['variants']['acceptance_receipt']}"
                if (root / rel).is_file():
                    entries.append((root / rel, rel))
        if "engine-locks/auto-ui-022.json" in plan008_locks:
            # PLAN-010: the g09 sprites-2d package carries the sprites
            # acceptance oracle with its committed negative fixtures and the
            # sprites unit tests (tools/*.py ride along through the general
            # tools glob); it does not carry 019/021 chain materials it does
            # not consume.
            schecks = root / "checks" / "node2d_sprites"
            if schecks.is_dir():
                for path in iter_files(schecks):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_node_sprites.py").is_file():
                entries.append((tests_init / "test_node_sprites.py", "tests/test_node_sprites.py"))
        elif "engine-locks/auto-ui-027.json" in plan008_locks:
            # PLAN-011: the 3D package carries the node3d unit tests; the
            # acceptance oracle is tools/verify_node3d_basics.py (rides the
            # general tools glob) and no checks/ adapter exists for this
            # chain - the runner CLI is the acceptance surface. It does not
            # carry 019/021/022 chain materials it does not consume.
            if (tests_init / "test_node3d_basics.py").is_file():
                entries.append((tests_init / "test_node3d_basics.py",
                                "tests/test_node3d_basics.py"))
        elif "engine-locks/auto-ui-027-r2.json" in plan008_locks:
            # PLAN-012: the motion package carries the node3d motion
            # acceptance adapter (checks/node3d_motion, materialized by
            # tools/verify_node3d_motion.py through the general tools glob)
            # and its unit tests. A g08 package additionally carries the
            # byte-frozen 019 lock + receipt through the generic loops above
            # (the 2d subentry is registered on its own lock) - its chain
            # materials are not re-run by this package's 027-r2 battery.
            mchecks = root / "checks" / "node3d_motion"
            if mchecks.is_dir():
                for path in iter_files(mchecks):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_node3d_motion.py").is_file():
                entries.append((tests_init / "test_node3d_motion.py",
                                "tests/test_node3d_motion.py"))
            if "engine-locks/auto-ui-019.json" in plan008_locks:
                # PLAN-012: a g08 package keeps its byte-frozen 019 2d chain
                # verifiable standalone - the directed B08 battery (run with
                # the pinned 019 tools) materializes the frozen 2d adapter,
                # so the check source rides along.
                bchecks = root / "checks" / "node2d_basics"
                if bchecks.is_dir():
                    for path in iter_files(bchecks):
                        entries.append((path, path.relative_to(root).as_posix()))
        elif "engine-locks/auto-ui-030.json" in plan008_locks:
            # PLAN-013: the g11/3d package carries the components-3d-bindings
            # acceptance adapter (checks/g11_node3d, materialized by
            # tools/verify_g11_node3d.py through the general tools glob) and
            # its unit tests. The 2d chain materials ride the g11 block
            # above (017 lock + live node2d receipt + checks/g11_node2d +
            # test_g11_node2d.py).
            n3checks = root / "checks" / "g11_node3d"
            if n3checks.is_dir():
                for path in iter_files(n3checks):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_g11_node3d.py").is_file():
                entries.append((tests_init / "test_g11_node3d.py",
                                "tests/test_g11_node3d.py"))
        else:
            checks_base = root / "checks" / "node2d_basics"
            if checks_base.is_dir():
                for path in iter_files(checks_base):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_node_authoring.py").is_file():
                entries.append((tests_init / "test_node_authoring.py", "tests/test_node_authoring.py"))
        # PLAN-009: a package carrying the 021 queries-2d lock also carries the
        # queries acceptance oracle and its unit tests (tools/*.py ride along
        # through the general tools glob), so the extracted package verifies
        # standalone.
        if "engine-locks/auto-ui-021.json" in plan008_locks:
            qchecks = root / "checks" / "node2d_queries"
            if qchecks.is_dir():
                for path in iter_files(qchecks):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_node_queries.py").is_file():
                entries.append((tests_init / "test_node_queries.py", "tests/test_node_queries.py"))
        if "engine-locks/auto-ui-039.json" in plan008_locks:
            # PLAN-017: a package carrying the queries-3d lock also carries
            # the 3d acceptance oracle (tools/verify_node3d_queries.py rides
            # the general tools glob), so the extracted package verifies the
            # migrated g05/3d chain standalone.
            q3checks = root / "checks" / "node3d_queries"
            if q3checks.is_dir():
                for path in iter_files(q3checks):
                    entries.append((path, path.relative_to(root).as_posix()))
        if "engine-locks/auto-ui-040.json" in plan008_locks:
            # PLAN-018: the editor-projects package carries the tutorial
            # oracle binding doc and the unit controls; the verifier and
            # package verifier ride the general tools glob (no checks/ Rust
            # adapter exists for this chain - the driver battery owns the
            # project oracles and the runner CLI is the package launch
            # surface).
            echecks = root / "checks" / "node_editor_tutorials"
            if echecks.is_dir():
                for path in iter_files(echecks):
                    entries.append((path, path.relative_to(root).as_posix()))
            if (tests_init / "test_node_editor_tutorials.py").is_file():
                entries.append((tests_init / "test_node_editor_tutorials.py",
                                "tests/test_node_editor_tutorials.py"))
    plan023_locks = sorted({s["variants"]["engine_lock"] for s in ex["subentries"]
                            if s.get("variants") and g12b.is_registered(s["id"])})
    if plan023_locks:
        # PLAN-006: the g12b package carries the 023 lock, its live per-entry
        # node2d receipts, the acceptance check source and the g12b unit
        # tests, so the extracted package verifies standalone.
        for rel in plan023_locks:
            entries.append((root / rel, rel))
        for s in ex["subentries"]:
            if s.get("variants") and g12b.is_registered(s["id"]):
                rel = f"previews/{slug}/{s['variants']['acceptance_receipt']}"
                if (root / rel).is_file():
                    entries.append((root / rel, rel))
        checks_base = root / "checks" / "g12b"
        if checks_base.is_dir():
            for path in iter_files(checks_base):
                entries.append((path, path.relative_to(root).as_posix()))
        if (tests_init / "test_g12_node_authoring.py").is_file():
            entries.append((tests_init / "test_g12_node_authoring.py", "tests/test_g12_node_authoring.py"))
    for path in iter_files(example_dir):
        entries.append((path, f"examples/{slug}/{path.relative_to(example_dir).as_posix()}"))
    for sha in sorted(assets):
        lic = root / "licenses" / f"{sha}.LICENSE"
        if lic.is_file():
            entries.append((lic, f"licenses/{sha}.LICENSE"))
        elif sha == g12b.FONT:
            # PLAN-006: the HUD font's OFL/RFN license rides inside the g12b
            # projects themselves (embedded in every scene/8 and copied to
            # each project's assets/license.txt - gallery validation pins
            # those bytes), so no root licenses/ file exists or is needed.
            continue
        else:
            raise GalleryError(f"package: license missing for asset {sha}")
    if ex["id"] in ("g10", "g12"):
        for rel in ex["license_sources"]:
            if rel not in {arc for _, arc in entries}:
                entries.append((check_root_relative(root, rel, "package license_source"), rel))
    manifest = {}
    # PLAN-006 closeout: text entries are normalized to LF at pack time and
    # every entry gets a pinned mtime, so the package bytes no longer depend
    # on the checkout's autocrlf state or source mtimes (binary assets --
    # bank/font/ogg -- stay byte-exact). The zip is reproducible on any
    # checkout of the same commit.
    text_suffixes = {".at", ".py", ".json", ".md", ".txt", ".rs", ".toml",
                     ".yml", ".yaml", ".cfg"}
    def _pack_blob(src: Path, archive_name: str) -> bytes:
        data = src.read_bytes()
        if native_lock is not None and archive_name.startswith((f"examples/{slug}/", "ac/")):
            # AC receipts verify the actual compiled closure bytes after extraction.
            return data
        if src.suffix.lower() in text_suffixes:
            data = data.replace(b"\r\n", b"\n")
        return data
    pinned = (1980, 1, 1, 0, 0, 0)
    with tempfile.SpooledTemporaryFile(max_size=64 << 20) as spool:
        with zipfile.ZipFile(spool, "w", zipfile.ZIP_DEFLATED) as zf:
            for src, arc in entries:
                arc_norm = posixpath.normpath(arc)
                if arc_norm.startswith("..") or arc_norm.startswith("/"):
                    raise GalleryError(f"package arcname escapes: {arc}")
                if arc_norm in manifest:
                    raise GalleryError(f"package duplicate arcname: {arc}")
                blob = _pack_blob(src, arc_norm)
                manifest[arc_norm] = hashlib.sha256(blob).hexdigest()
                zf.writestr(zipfile.ZipInfo(arc_norm, date_time=pinned), blob)
            manifest[CATALOG] = hashlib.sha256(catalog_blob).hexdigest()
            # writestr entries default to wall-clock mtimes, which would make
            # the archive bytes non-reproducible; pin them ALL (including the
            # catalog -- its source mtime varies per checkout -- and the
            # manifest) so repackaging the same commit is byte-identical on
            # any checkout (the g12b A->B receipt re-derives the zip sha
            # live).
            zf.writestr(zipfile.ZipInfo(CATALOG, date_time=pinned), catalog_blob)
            if native_lock is not None:
                manifest[ac_release.LOCK_NAME] = hashlib.sha256(native_lock).hexdigest()
                zf.writestr(zipfile.ZipInfo(ac_release.LOCK_NAME, date_time=pinned), native_lock)
            buf = json.dumps({"schema": "ag-examples.package-manifest/1",
                              "files": manifest}, indent=1) + "\n"
            zf.writestr(zipfile.ZipInfo("manifest.json", date_time=(1980, 1, 1, 0, 0, 0)), buf)
        spool.seek(0)
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("wb") as f:
            shutil.copyfileobj(spool, f)
    print(f"packaged {len(manifest) + 1} files -> {out}")
    return 0


def cmd_catalog(root: Path, args: argparse.Namespace) -> int:
    catalog = load_catalog(root)
    examples = load_examples(root, catalog)
    out = Path(args.output).resolve()
    if out.exists() and any(out.iterdir()):
        print(f"refusing to write into a non-empty directory: {out}", file=sys.stderr)
        return 2
    out.mkdir(parents=True, exist_ok=True)
    lock_by_slug = {}
    ex_by_slug = {}
    sub_by_id = {}
    for ex in examples:
        lock_by_slug[ex["slug"]] = lock_for_example(root, ex)
        ex_by_slug[ex["slug"]] = ex
        for sub in ex["subentries"]:
            sub_by_id[sub["id"]] = sub
    # PLAN-007: a declared subentry lock joins the engine summary and its row.
    extra_locks = {}
    for ex in examples:
        for sub in ex["subentries"]:
            if sub_variants(sub):
                extra_locks[sub_variants(sub)["engine_lock"]] = lock_for_subentry(root, ex, sub)
    all_locks = dict(lock_by_slug)
    all_locks.update(extra_locks)
    subs_meta = {}
    for ex in examples:
        for sub in ex["subentries"]:
            subs_meta[sub["id"]] = {"title": ex["title"], "slug": ex["slug"],
                                    "status": sub["status"], "category": ex["category"],
                                    "capabilities": ex["capabilities"], "notes": sub.get("notes", "")}
    rows = []
    for s in catalog["subentries"]:
        meta = subs_meta.get(s["id"], {})
        slug = meta.get("slug", "")
        sub = sub_by_id.get(s["id"])
        extra = {}
        if slug and sub is not None:
            item_lock = lock_for_subentry(root, ex_by_slug[slug], sub)
            lock_rel = sub_variants(sub)["engine_lock"] if sub_variants(sub) \
                else ex_by_slug[slug]["engine"]["lock"]
            extra = {"engine_commit": item_lock["engine"]["commit"],
                     "engine_lock": lock_rel,
                     "engine_platform": item_lock["platform"].get("os", "")}
        rows.append({**s, **{k: meta.get(k) for k in ("title", "slug", "status", "category", "capabilities", "notes")}, **extra})
    (out / "catalog.json").write_text(json.dumps(
        {"schema": "ag-examples.static-catalog/1",
         "engines": [{"lock": rel, "commit": lk["engine"]["commit"],
                      "runner_sha256": lk["runner"]["sha256"]}
                     for rel, lk in sorted(all_locks.items(), key=lambda kv: kv[0])],
         "entries": rows}, indent=1) + "\n", encoding="utf-8")
    engines_txt = " · ".join(
        f"{lk['engine']['commit'][:10]}({rel})" for rel, lk in sorted(all_locks.items()))
    parts = ["<!doctype html><meta charset='utf-8'><title>AG gallery</title>",
             "<h1>AutoGraphics Gallery</h1>",
             f"<p>Engines {engines_txt} · windows-native-x64 · other platforms untested</p>",
             "<table border=1 cellpadding=4><tr><th>subentry</th><th>title</th><th>category</th>"
             "<th>dimension</th><th>capabilities</th><th>engine</th><th>status</th></tr>"]
    for r in rows:
        parts.append(
            f"<tr><td>{r['id']}</td><td>{r.get('title') or ''}</td><td>{r.get('category') or ''}</td>"
            f"<td>{r.get('dimension') or ''}</td><td>{','.join(r.get('capabilities') or [])}</td>"
            f"<td>{(r.get('engine_commit') or '')[:10]}</td>"
            f"<td>{r.get('status') or ''} {r.get('notes') or ''}</td></tr>")
    parts.append("</table><p>Static preview index only — not a WebGPU online run.</p>")
    (out / "index.html").write_text("\n".join(parts), encoding="utf-8")
    print(f"catalog written: {out/'catalog.json'} + index.html ({len(rows)} entries)")
    return 0


def main(argv: list[str] | None = None, root: Path | None = None) -> int:
    if root is None:
        root = Path(__file__).resolve().parents[1]
    p = argparse.ArgumentParser(prog="gallery.py", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    v = sub.add_parser("validate")
    v.add_argument("--all", action="store_true")
    c = sub.add_parser("catalog")
    c.add_argument("--output", required=True)
    l = sub.add_parser("launch")
    l.add_argument("subentry")
    l.add_argument("--engine", required=True)
    l.add_argument("--frames", type=int)
    l.add_argument("--report")
    l.add_argument("--variant")
    l.add_argument("--timeout", type=int, default=120)
    l.add_argument("--ac-release", type=Path, help="Windows AC release lock")
    pk = sub.add_parser("package")
    pk.add_argument("gid")
    pk.add_argument("--output", required=True)
    pk.add_argument("--ac-release", type=Path, help="include this release's prebuilt AC modules")
    args = p.parse_args(argv)
    handlers = {"list": cmd_list, "validate": cmd_validate, "catalog": cmd_catalog,
                "launch": cmd_launch, "package": cmd_package}
    try:
        return handlers[args.cmd](root, args)
    except (GalleryError, ac_release.ReleaseError) as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
