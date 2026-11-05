"""PLAN-008 node-authoring subentry routing: the PLAN-007 g11/2d contract,
generalized (not loosened) for the five first-wave migrated entries.

Each registered subentry declares its own byte-pinned identity: the shipped
engine lock, the exact upstream delivery/generator/runner hashes it was
verified against, the generated scene schema and embedded API, the exact
declared variant choices, and the exact required acceptance-oracle names.
Nothing here falls back: a lock/hash/choice/oracle drift is a refusal, and
every extra receipt oracle must be a named negative control (neg_*).

scene-2d subentries (g01/main, g03/2d) run behavior=null pure-scene play:
their subentry declares no behavior at all and a choice may not declare one.
Script profiles (character-2d, camera-2d) keep the g11 shape: a sub-level
behavior plus per-choice scene+behavior pairs whose world bytes must match
the scene-embedded source binding exactly.
"""
from __future__ import annotations

import json
import posixpath
from pathlib import Path

LOCK_019 = "engine-locks/auto-ui-019.json"
ENGINE_COMMIT = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT = "2571556e08edafb58ce4354e15b763ae0fc2e245"
SDK_PIN = "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467"
GENERATOR_SHA256 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
SCENE_SCHEMA = "autographics.scene/6"
# PLAN-009: g05/2d migrated to the delivered auto-ui/PLAN-021 queries-2d
# authoring surface (its own source-build lock, receipt and three declared
# public variants). Same strictness as the 019 entries; the legacy g05/3d
# subentry keeps the root lock and its byte-preserved historical receipt.
LOCK_021 = "engine-locks/auto-ui-021.json"
ENGINE_COMMIT_021 = "1bec52f473d32d81e7a6a7c51c180bb9dc64d105"
DELIVERY_COMMIT_021 = "1bec52f473d32d81e7a6a7c51c180bb9dc64d105"
GENERATOR_SHA256_021 = "a6c104d706d2b4594d6b21318113a17ffd8e5f9ad6ab6ca58e7adee307df3acb"
RUNNER_SHA256_021 = "fefbd349ece42d0210f4b7cebd64800abb49920940f0ede57f7bbecfc7f1c4ca"
SCENE_SCHEMA_021 = "autographics.scene/6"
EMBEDDED_API_021 = "autographics.objects2d/1"
# PLAN-010: both g09 entries migrated to the delivered auto-ui/PLAN-022
# sprites-2d authoring surface (its own source-build lock, receipt and two
# declared public variants each). Same strictness as the 019/021 entries; the
# historical root scene/script files stay byte-preserved as history.
LOCK_022 = "engine-locks/auto-ui-022.json"
ENGINE_COMMIT_022 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT_022 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
GENERATOR_SHA256_022 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_022 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
SCHEMA_022 = "autographics.scene/6"
EMBEDDED_API_022 = "autographics.sprites2d/1"
# The original 18 G09 acceptance names (checks/g09/gallery_runtime.rs,
# preserved verbatim) split per subentry; every other acceptance row is a
# named negative/isolation control and never counts toward the 18.
A09 = [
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
C09 = [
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
# The nine legacy verify_g05 obligation families (Q01..Q09) plus the added
# Q10 real-behavior-difference and Q11 public variant routing, closed on the
# new chain (PLAN-009 §5.3 frozen mapping; OS-probe phases are named pending
# in the Q02 oracle details, never silently dropped).
Q05 = [
    "V01-identity-chain",
    "V01-scene-fidelity",
    "Q11-mode-routing",
    "Q01-segment-start-green",
    "Q01-boundary-t1",
    "Q01-display-start",
    "Q01-walk-green",
    "Q01-vertical-input",
    "Q01-gpu-display-classes",
    "Q01-gpu-marker-position",
    "Q02-render-settle-notick",
    "Q02-single-step",
    "Q02-pause-zero-advance",
    "Q02-fresh-rounds",
    "Q03-trace-checkpoints",
    "Q04-export-reopen-green",
    "Q05-zero-request",
    "Q05-sweep-step",
    "Q05-sweep-stop",
    "Q05-no-penetration",
    "Q05-away-full-travel",
    "Q06-overlap-t0",
    "Q06-overlap-oracle",
    "Q06-overlap-blocks-travel",
    "Q06-gpu-sweep-stop",
    "Q06-gpu-classes",
    "Q07-changed-green",
    "Q08-changed-source-differs",
    "Q08-same-scene",
    "Q08-gpu-changed-differs",
    "Q08-gpu-same-pose",
    "Q09-stale-named-13",
    "Q09-wrong-kind-named-13",
    "Q09-33rd-charge-sticky-10",
    "Q09-damaged-reject-restore",
    "Q10-changed-behavior-differs",
    "Q10-gpu-changed-marker-shift",
    "BUDGET-segment-credits",
    "BUDGET-host-cap",
]
VARIANTS_KEYS = {"engine_lock", "acceptance_receipt", "default", "choices"}

B01 = [
    "B01-01-base-run-passed",
    "B01-02-five-captures-pairwise-distinct",
    "B01-03-base-blue-quad-visible",
    "B01-04-base-semi-red-circle-visible",
    "B01-05-base-green-circle-visible",
    "B01-06-base-yellow-hidden",
    "B01-07-base-equal-alpha-blend-present",
    "B01-08-v-order-blend-flips-to-other-layer",
    "B01-09-v-color-blue-gone",
    "B01-10-v-color-green-coverage-increases",
    "B01-11-v-position-overlap-gone-blue-kept",
    "B01-12-v-visible-yellow-appears",
]
B03 = [
    "B03-01-deep-world-is-chain-sum-35-5",
    "B03-02-parent-move-moves-descendant-55-5",
    "B03-03-ancestor-hidden-world-flag",
    "B03-04-base-and-hidden-runs-pass",
    "B03-05-hidden-capture-differs",
    "B03-06-run-leaves-document-unchanged",
]
B06_A = [
    "B06-01-layout-a-full-interaction-oracle",
    "B06-02-layout-a-stage-sequence-complete",
    "B06-03-layout-a-input-event-set-complete",
    "B06-07-layout-geometry-genuinely-differs",
    "B06-08-layout-a-displacement-in-original-range",
    "B06-09-fast-full-interaction-result",
    "B06-10-speed-4-to-5-displacement-differs",
    "V05-tick-cost-exactly-thirty",
    "V05-lifecycle-twenty-run-cycles-fresh",
]
B06_B = [
    "B06-04-layout-b-full-interaction-oracle",
    "B06-05-layout-b-stage-sequence-complete",
    "B06-06-layout-b-input-event-set-complete",
]
B08 = [
    "B08-01-tick0-follow-clamp",
    "B08-02-follow-center-stays-within-clamp",
    "B08-03-character-camera-co-published-same-tick",
    "B08-04-letterbox-bars-115",
    "B08-05-windowless-png-capture",
    "B08-06-paused-no-motion",
    "B08-07-alt-config-projection",
    "B08-08-alt-letterbox-differs",
]
# PLAN-011: g02/main and g03/3d migrated to the delivered auto-ui/PLAN-027
# components-3d-runtime authoring surface (its own source-build lock,
# receipt and declared public variants; single profile for both entries -
# the runtime profile keeps every 024 static capability incl. model3d, so
# D-02 closes with one lock). The original eleven PLAN-877 obligations
# (O01..O11, PLAN-011 §5.3 frozen mapping) are preserved verbatim per
# subentry; every other acceptance row must be a named negative control.
LOCK_027 = "engine-locks/auto-ui-027.json"
ENGINE_COMMIT_027 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT_027 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
GENERATOR_SHA256_027 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_027 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
O3D_G02 = [
    "O01-g02-bounded-run-passed",
    "O02-g02-red-part-pixels",
    "O03-g02-green-part-pixels",
    "O04-g02-inspect-document-equality",
    "O05-g02-tampered-glb-refused-restored",
]
O3D_G03 = [
    "O06-g03-deep-world-chain-sum",
    "O07-g03-parent-move-moves-descendant",
    "O08-g03-ancestor-hidden",
    "O09-g03-base-and-hidden-runs-pass",
    "O10-g03-hidden-capture-differs",
    "O11-g03-document-unchanged-stop-restore",
]
# The g02 MIT license record is frozen content (asset provenance + MIT text);
# its bytes are pinned so a tampered license file is a named refusal
# (PLAN-011 §5.4 bad-part family), not merely an existence check.
LICENSE_027_G02_GLB = "fbcc886ee064764eba8b5b3d2b69fea01e623046bc5929e56e227d4b4a6d73fa"

G02_GLB_SHA = "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671"
# PLAN-012: g07/layout-a, g07/layout-b and g08/3d migrate to the delivered
# auto-ui/PLAN-027 components-3d-runtime authoring surface on the ag-012
# REBUILD of the frozen 027 tools (same engine/delivery/deps/rustc identity as
# LOCK_027; PE bytes differ per the 023 sha256_note because the build
# location differs - see engine-locks/auto-ui-027-r2.json rebuild_provenance).
# The g02/g03 receipts stay bound to the frozen first build; the old exact
# lock is untouched. The original 24 PLAN-880 acceptance names (checks/gyb/
# gallery_runtime.rs, preserved verbatim) split per subentry; every other
# acceptance row must be a named negative control (neg_*) beyond the frozen
# neg_world_axis_source_distinguished.
LOCK_027_R2 = "engine-locks/auto-ui-027-r2.json"
GENERATOR_SHA256_027_R2 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_027_R2 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
EMBEDDED_API_027_CHARACTER = "autographics.character3d/1"
EMBEDDED_API_027_CAMERA = "autographics.runtime_camera3d/1"
G07_A = [
    "import_layout_a",
    "forward_moves_on_z",
    "supported_on_ground",
    "windowless_png",
    "frozen_input_still",
    "speed4_to_5_sensitive",
    "diagonal_normalized",
    "x_wall_stops",
    "jump_edge_once",
]
G07_B = [
    "import_layout_b",
    "pit_fall_divergence",
]
G08_3D = [
    "orbit_config_from_source",
    "vp_identity_tick0",
    "forward_and_copublished_vp",
    "yaw90_viewport",
    "world_motion_rotates_with_orbit",
    "orbit_changes_pixels",
    "paused_zoom_dropped",
    "zoom_clamps_at_ceiling",
    "stop_restores_document",
    "restart_at_original_position",
    "alt_projection_config",
    "alt_vp_ortho",
    "neg_world_axis_source_distinguished",
]
# PLAN-013: g11/3d migrates to the delivered auto-ui/PLAN-030
# components-3d-bindings authoring surface (delivery 804d7303, independent
# review evidence supplemented 2026-11-02). The original 25-item battery
# (§5.4, checks/g11/gallery_runtime.rs names) runs verbatim; extras must be
# neg_* or supplementary V-S rows.
LOCK_030 = "engine-locks/auto-ui-030.json"
ENGINE_COMMIT_030 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT_030 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
GENERATOR_SHA256_030 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_030 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
EMBEDDED_API_030_BINDINGS = "autographics.triggers3d/1"
G11_3D = [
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
]


# PLAN-015: both G10 entries migrate to the delivered auto-ui/PLAN-034
# node3d-presentation authoring surface (delivery 93eaa907; independent-context
# final review recorded in the archived auto-ui plans/034 receipt 2026-11-03;
# canonical spec docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md,
# §6 consumption contract: this delivery + the ten generated products +
# resource-meta are the consumption interface, dev tips never read). The
# original 17-item battery (PLAN-015 §5.2: nine textures + eight animation,
# tools/gallery_g10a|g10b.py ORACLES verbatim; the duplicated names
# pause_step_stop_fresh_run / save_close_reopen_run stay per-subentry) is the
# required set; extras must be neg_* or supplementary V-S rows. main/main-alt
# are the declared public choices per entry. Historical legacy files
# (textures|animation scene.agscene/main.at/main-alt.at/raw assets/manifest)
# stay byte-preserved as history; the subentry-level api names keep the
# original runner cli names ("v1" = autographics.behavior/1,
# "node-animation3d" = autographics.node_animation3d/1).
LOCK_034 = "engine-locks/auto-ui-034.json"
ENGINE_COMMIT_034 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT_034 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
GENERATOR_SHA256_034 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_034 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
EMBEDDED_API_034_TEXTURES = "autographics.behavior/1"
EMBEDDED_API_034_ANIMATION = "autographics.node_animation3d/1"
ORACLES_034_TEXTURES = [
    "originals_gpu_and_image_sensitive",
    "uv_sampling_material_cpu_gpu",
    "uv_texture_negative_controls",
    "double_sided_and_depth",
    "auto_main_alt_and_frozen_control",
    "pause_step_stop_fresh_run",
    "same_root_other_closure",
    "failure_last_good_recovery",
    "save_close_reopen_run",
]
ORACLES_034_ANIMATION = [
    "original_four_clips_source_gpu",
    "phase_main_alt_frozen_control",
    "camera_relative_input_facing",
    "pose_shadow_physics_independent",
    "pause_step_stop_fresh_run",
    "stale_identity_last_good",
    "resource_union_budget",
    "save_close_reopen_run",
]

# PLAN-017: the g05/3d subentry migrates to the delivered auto-ui/PLAN-039
# queries-3d authoring surface (its own source-build lock, receipt and three
# declared public variants). Same strictness as the 019/021/022/030/034
# entries; the legacy g05-3d scene/scripts and the root lock stay
# byte-preserved as history (AG009 D-03 stays open and is not settled here).
LOCK_039 = "engine-locks/auto-ui-039.json"
ENGINE_COMMIT_039 = "2571556e08edafb58ce4354e15b763ae0fc2e245"  # PLAN-019 T-02 scaffold: unified candidate
DELIVERY_COMMIT_039 = "2571556e08edafb58ce4354e15b763ae0fc2e245"  # PLAN-019 T-02 scaffold: unified candidate
GENERATOR_SHA256_039 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"  # PLAN-019 T-02 scaffold
RUNNER_SHA256_039 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"  # PLAN-019 T-02 scaffold
EMBEDDED_API_039_SEGMENT = "autographics.behavior/3"
EMBEDDED_API_039_SWEEP = "autographics.behavior/4"
# The original nine G05/3d obligation families Q01..Q09 (plus the Q10
# real-difference family the 2d wave added) mapped onto the queries-3d
# chain; every other acceptance row is a named negative control (neg_*).
Q3D = [
    "V01-identity-chain",
    "V01-scene-fidelity",
    "Q11-mode-routing",
    "Q01-segment-start-green",
    "Q01-display-start",
    "Q01-walk-green",
    "Q01-vertical-input",
    "Q01-gpu-display-classes",
    "Q01-gpu-marker-position",
    "Q02-render-settle-notick",
    "Q02-single-step",
    "Q02-pause-zero-advance",
    "Q02-fresh-rounds",
    "Q03-trace-checkpoints",
    "Q04-export-reopen-green",
    "Q05-zero-request",
    "Q05-sweep-step",
    "Q05-sweep-stop",
    "Q05-no-penetration",
    "Q05-away-full-travel",
    "Q06-overlap-t0",
    "Q06-overlap-oracle",
    "Q06-overlap-blocks-travel",
    "Q06-gpu-sweep-stop",
    "Q06-gpu-classes",
    "Q07-changed-green",
    "Q08-changed-source-differs",
    "Q08-same-scene",
    "Q08-gpu-changed-differs",
    "Q08-gpu-same-pose",
    "Q09-stale-named-13",
    "Q09-wrong-kind-named-13",
    "Q09-33rd-charge-sticky-10",
    "Q09-damaged-reject-restore",
    "Q10-changed-behavior-differs",
    "Q10-gpu-changed-marker-shift",
    "BUDGET-segment-credits",
    "BUDGET-host-cap",
]


# PLAN-018: the two g04 editor-tutorial subentries migrate to the delivered
# auto-ui/PLAN-040 editor-projects authoring surface (the 039 queries-3d
# identity twin: same dual dialect and lower pipeline, frozen identity
# strings, pure-declarative domain with named rejections). Own source-build
# lock, per-subentry receipts and one declared public variant each. Same
# strictness as the 019/021/022/030/034/039 entries; the legacy g04 schema/4
# scenes and the root lock stay byte-preserved as history (AG009 D-03 stays
# open and is not settled here).
LOCK_040 = "engine-locks/auto-ui-040.json"
ENGINE_COMMIT_040 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
DELIVERY_COMMIT_040 = "2571556e08edafb58ce4354e15b763ae0fc2e245"
GENERATOR_SHA256_040 = "db9ad2ff20afc2199b13adacc7e64d7eebe9fc50d20a879dd42f82460b32c6ba"
RUNNER_SHA256_040 = "01ae80004f48a5d9dc88eec3dd518bcfc0159cb8152a1001b7052ffe9f491716"
# The original nine verify_g04 obligation families E01..E09 plus the new-chain
# persistence/baseline families the plan adds (the original 2d 20-phase probe
# has no save phase), closed on the editor-projects chain; OS-input probe
# tiers are named pending (plan D-02) and never appear as passed oracles.
E2D = [
    "E01-2d-project-editor-auto-gpu",
    "E02-2d-20-stage-map-nonos-tier",
    "E03-2d-stage-records-nonos-tier",
    "E04-2d-partial-evidence-rejected",
    "E05-2d-normal-launch-smoke",
    "E10-2d-save-reopen-saveas-baseline",
    "E11-2d-baseline-byte-frozen",
]
E3D = [
    "E06-3d-project-editor-save-evidence",
    "E07-3d-34-stage-map-nonos-tier",
    "E08-3d-partial-evidence-rejected",
    "E09-3d-normal-launch-smoke",
    "E10-3d-save-reopen-saveas-baseline",
    "E11-3d-baseline-byte-frozen",
]


def license_pin_drift(sid: str, digest: str, lic: Path) -> bool:
    """True when a pinned license record's bytes drifted (PLAN-011 §5.4
    bad-part family: a tampered license file is a named refusal, not merely
    a missing-file check). Only asset digests with a recorded pin are
    content-checked."""
    if sid == "g02/main" and digest == G02_GLB_SHA:
        return _sha256_file(lic) != LICENSE_027_G02_GLB
    return False


def _e(lock=LOCK_019, engine_commit=ENGINE_COMMIT, delivery_commit=DELIVERY_COMMIT,
       generator_sha256=GENERATOR_SHA256, runner_sha256=RUNNER_SHA256,
       scene_schema=SCENE_SCHEMA, embedded_api=None, behavior=None,
       default=None, choices=None, required_oracles=None, projects=None,
       receipt="acceptance-node2d.json", readme="README-node2d.md",
       assets_licenses=False):
    return {
        "lock": lock,
        "engine_commit": engine_commit,
        "delivery_commit": delivery_commit,
        "sdk_pin": SDK_PIN,
        "sdk_files": 681,
        "sdk_local_packages": 17,
        "generator": {"binary": "node2d-lower", "sha256": generator_sha256},
        "runner_sha256": runner_sha256,
        "scene_schema": scene_schema,
        "embedded_api": embedded_api,
        "behavior": behavior,
        "default": default,
        "choices": choices,
        "required_oracles": set(required_oracles or ()),
        "projects": list(projects or ()),
        "receipt": receipt,
        "readme": readme,
        "assets_licenses": assets_licenses,
    }


REGISTRY: dict[str, dict] = {
    "g01/main": _e(
        embedded_api=None, behavior=None, default="main",
        choices={
            "main": {"scene": "g01-main/generated/main/scene.agscene"},
            "v-color": {"scene": "g01-main/generated/v-color/scene.agscene"},
            "v-order": {"scene": "g01-main/generated/v-order/scene.agscene"},
            "v-position": {"scene": "g01-main/generated/v-position/scene.agscene"},
            "v-visible": {"scene": "g01-main/generated/v-visible/scene.agscene"},
        },
        required_oracles=B01, projects=["g01-main"],
    ),
    "g03/2d": _e(
        embedded_api=None, behavior=None, default="main",
        choices={
            "main": {"scene": "g03-2d/generated/main/scene.agscene"},
            "v-parent": {"scene": "g03-2d/generated/v-parent/scene.agscene"},
            "v-hidden": {"scene": "g03-2d/generated/v-hidden/scene.agscene"},
        },
        required_oracles=B03, projects=["g03-2d"],
    ),
    "g06/layout-a": _e(
        receipt="acceptance-node2d.json",
        embedded_api="autographics.character/1",
        behavior={"script": "2d/generated/layout-a/world.at", "api": "character"},
        default="main",
        choices={
            "main": {"scene": "2d/generated/layout-a/scene.agscene",
                     "behavior": "2d/generated/layout-a/world.at"},
            "fast": {"scene": "2d/generated/layout-a-fast/scene.agscene",
                     "behavior": "2d/generated/layout-a-fast/world.at"},
        },
        required_oracles=B06_A, projects=["2d"],
    ),
    "g06/layout-b": _e(
        receipt="acceptance-node2d-b.json",
        embedded_api="autographics.character/1",
        behavior={"script": "2d/generated/layout-b/world.at", "api": "character"},
        default="main",
        choices={
            "main": {"scene": "2d/generated/layout-b/scene.agscene",
                     "behavior": "2d/generated/layout-b/world.at"},
        },
        required_oracles=B06_B, projects=["2d"],
    ),
    "g08/2d": _e(
        embedded_api="autographics.runtime_camera2d/1",
        behavior={"script": "2d/generated/main/world.at", "api": "camera2d"},
        default="main",
        choices={
            "main": {"scene": "2d/generated/main/scene.agscene",
                     "behavior": "2d/generated/main/world.at"},
            "alt": {"scene": "2d/generated/main-alt/scene.agscene",
                    "behavior": "2d/generated/main-alt/world.at"},
        },
        required_oracles=B08, projects=["2d"],
    ),
    "g05/2d": _e(
        lock=LOCK_021,
        engine_commit=ENGINE_COMMIT_021,
        delivery_commit=DELIVERY_COMMIT_021,
        generator_sha256=GENERATOR_SHA256_021,
        runner_sha256=RUNNER_SHA256_021,
        scene_schema=SCENE_SCHEMA_021,
        embedded_api=EMBEDDED_API_021,
        behavior={"script": "g05-2d/generated/segment/world.at", "api": "objects2d"},
        default="segment",
        choices={
            "segment": {"scene": "g05-2d/generated/segment/scene.agscene",
                        "behavior": "g05-2d/generated/segment/world.at"},
            "sweep": {"scene": "g05-2d/generated/sweep/scene.agscene",
                      "behavior": "g05-2d/generated/sweep/world.at"},
            "segment-changed": {"scene": "g05-2d/generated/segment-changed/scene.agscene",
                                "behavior": "g05-2d/generated/segment-changed/world.at"},
        },
        required_oracles=Q05, projects=["g05-2d"],
    ),
    "g05/3d": _e(
        lock=LOCK_039,
        engine_commit=ENGINE_COMMIT_039,
        delivery_commit=DELIVERY_COMMIT_039,
        generator_sha256=GENERATOR_SHA256_039,
        runner_sha256=RUNNER_SHA256_039,
        scene_schema=SCENE_SCHEMA_021,
        # PLAN-039 section 4: behavior.api derives from the generated
        # content - any handler carrying query3d.sweep lowers to
        # autographics.behavior/4, everything else to /3. The three g05/3d
        # variants derive 3/4/3 exactly like the legacy v3/v4/v3 scripts, so
        # the registry accepts both content-derived values.
        embedded_api=[EMBEDDED_API_039_SEGMENT, EMBEDDED_API_039_SWEEP],
        behavior={"script": "g05-3d/generated/segment/world.at",
                  "api": "autographics.behavior/3"},
        default="segment",
        choices={
            "segment": {"scene": "g05-3d/generated/segment/scene.agscene",
                        "behavior": "g05-3d/generated/segment/world.at"},
            "sweep": {"scene": "g05-3d/generated/sweep/scene.agscene",
                      "behavior": "g05-3d/generated/sweep/world.at"},
            "segment-changed": {"scene": "g05-3d/generated/segment-changed/scene.agscene",
                                "behavior": "g05-3d/generated/segment-changed/world.at"},
        },
        required_oracles=Q3D, projects=["g05-3d"],
        receipt="acceptance-node3d-queries.json",
        readme="README-node3d-queries.md",
    ),
    # PLAN-018: the two editor-tutorial entries on the delivered
    # auto-ui/PLAN-040 editor-projects chain. Pure declarative dual-dimension
    # scenes (behavior=null, no user VM/character/runtime camera); each keeps
    # BOTH dimensions (the calibrated 3D player/mob row plus the screen-space
    # 2D objects) as tutorial content, with the frozen original->generated
    # ID mapping in the 040 Spec section 2.
    "g04/2d": _e(
        lock=LOCK_040,
        engine_commit=ENGINE_COMMIT_040,
        delivery_commit=DELIVERY_COMMIT_040,
        generator_sha256=GENERATOR_SHA256_040,
        runner_sha256=RUNNER_SHA256_040,
        scene_schema=SCENE_SCHEMA_021,
        embedded_api=None, behavior=None, default="editor-projects",
        choices={
            "editor-projects": {
                "scene": "g04-2d/generated/editor-projects/scene.agscene"},
        },
        required_oracles=E2D, projects=["g04-2d"],
        receipt="acceptance-node-editor-tutorials-2d.json",
        readme="README-node-editor.md",
    ),
    "g04/3d": _e(
        lock=LOCK_040,
        engine_commit=ENGINE_COMMIT_040,
        delivery_commit=DELIVERY_COMMIT_040,
        generator_sha256=GENERATOR_SHA256_040,
        runner_sha256=RUNNER_SHA256_040,
        scene_schema=SCENE_SCHEMA_021,
        embedded_api=None, behavior=None, default="editor-projects",
        choices={
            "editor-projects": {
                "scene": "g04-3d/generated/editor-projects/scene.agscene"},
        },
        required_oracles=E3D, projects=["g04-3d"],
        receipt="acceptance-node-editor-tutorials-3d.json",
        readme="README-node-editor.md",
    ),
    "g09/atlas": _e(
        lock=LOCK_022,
        engine_commit=ENGINE_COMMIT_022,
        delivery_commit=DELIVERY_COMMIT_022,
        generator_sha256=GENERATOR_SHA256_022,
        runner_sha256=RUNNER_SHA256_022,
        scene_schema=SCHEMA_022,
        embedded_api=EMBEDDED_API_022,
        behavior={"script": "atlas/generated/main/world.at", "api": "sprites2d"},
        default="main",
        choices={
            "main": {"scene": "atlas/generated/main/scene.agscene",
                     "behavior": "atlas/generated/main/world.at"},
            "alt": {"scene": "atlas/generated/main-alt/scene.agscene",
                    "behavior": "atlas/generated/main-alt/world.at"},
        },
        required_oracles=A09, projects=["atlas"],
        receipt="acceptance-node2d-sprites.json",
    ),
    "g09/character": _e(
        lock=LOCK_022,
        engine_commit=ENGINE_COMMIT_022,
        delivery_commit=DELIVERY_COMMIT_022,
        generator_sha256=GENERATOR_SHA256_022,
        runner_sha256=RUNNER_SHA256_022,
        scene_schema=SCHEMA_022,
        embedded_api=EMBEDDED_API_022,
        behavior={"script": "character/generated/main/world.at", "api": "sprites2d"},
        default="main",
        choices={
            "main": {"scene": "character/generated/main/scene.agscene",
                     "behavior": "character/generated/main/world.at"},
            "alt": {"scene": "character/generated/main-alt/scene.agscene",
                    "behavior": "character/generated/main-alt/world.at"},
        },
        required_oracles=C09, projects=["character"],
        receipt="acceptance-node2d-sprites-b.json",
    ),
    # PLAN-011: the two 3D entries on the delivered auto-ui/PLAN-027
    # components-3d-runtime chain. Pure static scenes (behavior=null, no
    # user VM/character/camera); g02 binds the original GLB as a typed
    # Model3D resource, g03/3d maps the original Kind::Player/Mob through
    # named player3d/mob3d leaves under explicit group3d parents.
    "g02/main": _e(
        lock=LOCK_027,
        engine_commit=ENGINE_COMMIT_027,
        delivery_commit=DELIVERY_COMMIT_027,
        generator_sha256=GENERATOR_SHA256_027,
        runner_sha256=RUNNER_SHA256_027,
        embedded_api=None, behavior=None, default="main",
        choices={
            "main": {"scene": "g02-main/generated/main/scene.agscene"},
        },
        required_oracles=O3D_G02, projects=["g02-main"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
    ),
    "g03/3d": _e(
        lock=LOCK_027,
        engine_commit=ENGINE_COMMIT_027,
        delivery_commit=DELIVERY_COMMIT_027,
        generator_sha256=GENERATOR_SHA256_027,
        runner_sha256=RUNNER_SHA256_027,
        embedded_api=None, behavior=None, default="main",
        choices={
            "main": {"scene": "g03-3d/generated/main/scene.agscene"},
            "v-parent": {"scene": "g03-3d/generated/v-parent/scene.agscene"},
            "v-hidden": {"scene": "g03-3d/generated/v-hidden/scene.agscene"},
        },
        required_oracles=O3D_G03, projects=["g03-3d"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
    ),
    # PLAN-012: the two G07 layouts and the G08/3d entry on the delivered
    # auto-ui/PLAN-027 components-3d-runtime chain (ag-012 rebuild lock).
    # Script profiles like the 019 entries: a sub-level behavior plus
    # per-choice scene+behavior pairs whose world bytes must match the
    # scene-embedded source binding exactly. G07 keeps the fixed basis (no
    # runtime camera); g08/3d carries the root camera3d orbit configuration.
    "g07/layout-a": _e(
        lock=LOCK_027_R2,
        engine_commit=ENGINE_COMMIT_027,
        delivery_commit=DELIVERY_COMMIT_027,
        generator_sha256=GENERATOR_SHA256_027_R2,
        runner_sha256=RUNNER_SHA256_027_R2,
        embedded_api=EMBEDDED_API_027_CHARACTER,
        behavior={"script": "layout-a/generated/main/world.at", "api": "character3d"},
        default="main",
        choices={
            "main": {"scene": "layout-a/generated/main/scene.agscene",
                     "behavior": "layout-a/generated/main/world.at"},
            "main-fast": {"scene": "layout-a/generated/main-fast/scene.agscene",
                          "behavior": "layout-a/generated/main-fast/world.at"},
        },
        required_oracles=G07_A, projects=["layout-a"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
    ),
    "g07/layout-b": _e(
        lock=LOCK_027_R2,
        engine_commit=ENGINE_COMMIT_027,
        delivery_commit=DELIVERY_COMMIT_027,
        generator_sha256=GENERATOR_SHA256_027_R2,
        runner_sha256=RUNNER_SHA256_027_R2,
        embedded_api=EMBEDDED_API_027_CHARACTER,
        behavior={"script": "layout-b/generated/main/world.at", "api": "character3d"},
        default="main",
        choices={
            "main": {"scene": "layout-b/generated/main/scene.agscene",
                     "behavior": "layout-b/generated/main/world.at"},
            "main-fast": {"scene": "layout-b/generated/main-fast/scene.agscene",
                          "behavior": "layout-b/generated/main-fast/world.at"},
        },
        required_oracles=G07_B, projects=["layout-b"],
        receipt="acceptance-node3d-b.json", readme="README-node3d.md",
    ),
    "g08/3d": _e(
        lock=LOCK_027_R2,
        engine_commit=ENGINE_COMMIT_027,
        delivery_commit=DELIVERY_COMMIT_027,
        generator_sha256=GENERATOR_SHA256_027_R2,
        runner_sha256=RUNNER_SHA256_027_R2,
        embedded_api=EMBEDDED_API_027_CAMERA,
        behavior={"script": "3d/generated/main/world.at", "api": "camera3d"},
        default="main",
        choices={
            "main": {"scene": "3d/generated/main/scene.agscene",
                     "behavior": "3d/generated/main/world.at"},
            "main-alt": {"scene": "3d/generated/main-alt/scene.agscene",
                         "behavior": "3d/generated/main-alt/world.at"},
        },
        required_oracles=G08_3D, projects=["3d"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
    ),
    # PLAN-013: g11/3d migrates to the delivered auto-ui/PLAN-030
    # components-3d-bindings authoring surface (delivery 804d7303;
    # independent-context final review supplemented 2026-11-02, auto-ui
    # c29e84cf, AG013 D-01 unblock). The original 25-item G11/3d oracle
    # battery (checks/g11/gallery_runtime.rs names, PLAN-013 §5.4) runs
    # verbatim as the required set; every other receipt row must be a named
    # negative control (neg_*) or a supplementary V-S row. main/main-alt are
    # the declared public choices; the specialist author sources
    # (triple/geometry/oldgen) verify from real generated sources through
    # the acceptance adapter, and src-negative/stale stays a source-only
    # permanent negative fixture (never a Ready choice). Historical legacy
    # files (3d/scene.agscene, 3d/main.at, 3d/main-alt.at) stay
    # byte-preserved as history.
    "g11/3d": _e(
        lock=LOCK_030,
        engine_commit=ENGINE_COMMIT_030,
        delivery_commit=DELIVERY_COMMIT_030,
        generator_sha256=GENERATOR_SHA256_030,
        runner_sha256=RUNNER_SHA256_030,
        embedded_api=EMBEDDED_API_030_BINDINGS,
        behavior={"script": "3d/generated/main/world.at", "api": "triggers3d"},
        default="main",
        choices={
            "main": {"scene": "3d/generated/main/scene.agscene",
                     "behavior": "3d/generated/main/world.at"},
            "main-alt": {"scene": "3d/generated/main-alt/scene.agscene",
                         "behavior": "3d/generated/main-alt/world.at"},
        },
        required_oracles=G11_3D, projects=["3d"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
    ),
    # PLAN-015: the two G10 entries migrate to the delivered auto-ui/PLAN-034
    # node3d-presentation surface (see the LOCK_034 block above for the
    # contract). The generated products carry closure-bearing textured/animated
    # assets (GLB+PNG), so the script-profile choice validation additionally
    # pins the scene asset records, their materialized bytes, the identity
    # assets declaration and the root license closure (assets_licenses flag).
    "g10/textures": _e(
        lock=LOCK_034,
        engine_commit=ENGINE_COMMIT_034,
        delivery_commit=DELIVERY_COMMIT_034,
        generator_sha256=GENERATOR_SHA256_034,
        runner_sha256=RUNNER_SHA256_034,
        scene_schema="autographics.scene/6",
        embedded_api=EMBEDDED_API_034_TEXTURES,
        behavior={"script": "textures/generated/main/world.at", "api": "v1"},
        default="main",
        choices={
            "main": {"scene": "textures/generated/main/scene.agscene",
                     "behavior": "textures/generated/main/world.at"},
            "main-alt": {"scene": "textures/generated/main-alt/scene.agscene",
                         "behavior": "textures/generated/main-alt/world.at"},
        },
        required_oracles=ORACLES_034_TEXTURES, projects=["textures"],
        receipt="acceptance-node3d.json", readme="README-node3d.md",
        assets_licenses=True,
    ),
    "g10/animation": _e(
        lock=LOCK_034,
        engine_commit=ENGINE_COMMIT_034,
        delivery_commit=DELIVERY_COMMIT_034,
        generator_sha256=GENERATOR_SHA256_034,
        runner_sha256=RUNNER_SHA256_034,
        scene_schema="autographics.scene/6",
        embedded_api=EMBEDDED_API_034_ANIMATION,
        behavior={"script": "animation/generated/main/world.at", "api": "node-animation3d"},
        default="main",
        choices={
            "main": {"scene": "animation/generated/main/scene.agscene",
                     "behavior": "animation/generated/main/world.at"},
            "main-alt": {"scene": "animation/generated/main-alt/scene.agscene",
                         "behavior": "animation/generated/main-alt/world.at"},
        },
        required_oracles=ORACLES_034_ANIMATION, projects=["animation"],
        receipt="acceptance-node3d-b.json", readme="README-node3d.md",
        assets_licenses=True,
    ),
}


class NodeAuthoringError(Exception):
    """Validation or usage failure with a user-facing message."""


def is_registered(subentry_id: str) -> bool:
    return subentry_id in REGISTRY


def entry(subentry_id: str) -> dict:
    return REGISTRY[subentry_id]


def required_oracles(subentry_id: str) -> set[str]:
    return REGISTRY[subentry_id]["required_oracles"]


def receipt_name(subentry_id: str) -> str:
    return REGISTRY[subentry_id].get("receipt", "acceptance-node2d.json")


def declared_sources(example_dir: Path, ex: dict, sub: dict | None = None) -> set[str]:
    """The strict example-relative source set a node2d acceptance record must
    bind: every authored module, every generated output file, the per-project
    authoring README (README-node2d.md, or the registry entry's declared
    name for later waves such as the PLAN-011 node3d entries) and the example
    metadata (the PLAN-007 rule evaluated over the registry's projects).
    With `sub` the set covers that subentry's own projects only - each
    registered subentry's receipt binds its own chain (PLAN-011: the g03
    example carries two independent registered subentries on different
    locks; the aggregate over the whole example would corrupt the frozen
    g03/2d binding)."""
    expected: set[str] = {"example.json"}
    for row in ex["subentries"]:
        spec = REGISTRY.get(row["id"])
        if spec is None or not row.get("variants"):
            continue
        if sub is not None and row["id"] != sub["id"]:
            continue
        for project in spec["projects"]:
            expected.add(f"{project}/{spec.get('readme', 'README-node2d.md')}")
            for pattern_dir in (example_dir / project / "src", example_dir / project / "generated"):
                if not pattern_dir.is_dir():
                    raise NodeAuthoringError(
                        f"{sub['id']}: declared node-authoring project dir missing: "
                        f"{pattern_dir.relative_to(example_dir)}")
                for p in sorted(pattern_dir.rglob("*")):
                    if p.is_file() and "scripts" not in p.relative_to(example_dir).parts and \
                            "__pycache__" not in p.parts:
                        expected.add(p.relative_to(example_dir).as_posix())
    return expected


def _check_relative(example_dir: Path, rel: str, what: str) -> Path:
    if not isinstance(rel, str) or not rel:
        raise NodeAuthoringError(f"{what}: path must be a non-empty string")
    if Path(rel).is_absolute() or "\\" in rel or ":" in rel:
        raise NodeAuthoringError(f"{what}: absolute or non-portable path rejected: {rel}")
    norm = posixpath.normpath(rel)
    if norm.startswith("..") or norm.startswith("/"):
        raise NodeAuthoringError(f"{what}: escaping path rejected: {rel}")
    resolved = (example_dir / norm).resolve()
    root = example_dir.resolve()
    if root not in resolved.parents and resolved != root:
        raise NodeAuthoringError(f"{what}: path escapes the example directory: {rel}")
    return example_dir / norm


def _is_regular(path: Path) -> bool:
    if path.is_symlink():
        return False
    try:
        st = path.stat()
    except OSError:
        return False
    return not (st.st_file_attributes & 0x400) if hasattr(st, "st_file_attributes") else True


def _is_regular_beneath(path: Path, base: Path) -> bool:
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
        return _is_regular(path)
    except (OSError, ValueError):
        return False


def _load_json(path: Path, what: str) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as e:
        raise NodeAuthoringError(f"{what}: file missing: {path}") from e
    except json.JSONDecodeError as e:
        raise NodeAuthoringError(f"{what}: invalid JSON: {e}") from e


def _sha256_file(path: Path) -> str:
    import hashlib
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def validate_lock(root: Path, subentry_id: str) -> dict:
    """Load the declared lock and require the byte-pinned PLAN-019 identity."""
    spec = REGISTRY[subentry_id]
    lock_rel = spec["lock"]
    path = root / lock_rel
    if not _is_regular(path):
        raise NodeAuthoringError(f"{subentry_id}: {lock_rel} missing or not regular")
    try:
        lock = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise NodeAuthoringError(f"{subentry_id}: {lock_rel} invalid JSON: {e}") from e
    engine = lock.get("engine", {})
    generator = lock.get("generator", {})
    runner = lock.get("runner", {})
    if (engine.get("commit") != spec["engine_commit"]
            or engine.get("delivery_commit") != spec["delivery_commit"]
            or engine.get("sdk_pin") != spec["sdk_pin"]
            or engine.get("sdk_files") != spec["sdk_files"]
            or engine.get("sdk_local_packages") != spec["sdk_local_packages"]
            or generator.get("sha256") != spec["generator"]["sha256"]
            or generator.get("binary") != spec["generator"]["binary"]
            or runner.get("sha256") != spec["runner_sha256"]):
        raise NodeAuthoringError(
            f"{subentry_id}: {lock_rel} does not match the verified node-authoring consumer identity")
    return lock


def validate_variants(example_dir: Path, sub: dict) -> dict:
    """Shape-check the variants declaration of a registered subentry against
    its registry entry and return its choices."""
    sid = sub["id"]
    spec = REGISTRY[sid]
    variants = sub.get("variants")
    if not isinstance(variants, dict) or set(variants) != VARIANTS_KEYS:
        raise NodeAuthoringError(
            f"{sid}: variants field set drifted: {sorted(set(variants or {}) ^ VARIANTS_KEYS)}")
    if variants["engine_lock"] != spec["lock"]:
        raise NodeAuthoringError(f"{sid}: node2d subentry must select {spec['lock']}")
    validate_lock(example_dir.parents[1], sid)
    receipt = variants["acceptance_receipt"]
    if receipt != receipt_name(sid):
        raise NodeAuthoringError(f"{sid}: acceptance_receipt must be {receipt_name(sid)}")
    if not isinstance(receipt, str) or not receipt.endswith(".json") or \
            "/" in receipt or "\\" in receipt:
        raise NodeAuthoringError(f"{sid}: acceptance_receipt must be a bare previews/ file name")
    choices = variants["choices"]
    if not isinstance(choices, dict) or set(choices) != set(spec["choices"]):
        raise NodeAuthoringError(
            f"{sid}: node2d choices must be exactly {sorted(spec['choices'])}")
    if variants["default"] not in choices:
        raise NodeAuthoringError(f"{sid}: node2d default {variants['default']!r} is not a declared choice")
    want_behavior = spec["behavior"] is not None
    for name, choice in sorted(choices.items()):
        if not isinstance(choice, dict) or set(choice) != ({"scene", "behavior"} if want_behavior
                                                           else {"scene"}):
            raise NodeAuthoringError(
                f"{sid}: choice {name} must declare "
                f"{'scene+behavior' if want_behavior else 'scene only (pure scene play)'}")
        scene = _check_relative(example_dir, choice["scene"], f"{sid}/{name} scene")
        if not _is_regular_beneath(scene, example_dir):
            raise NodeAuthoringError(f"{sid}: choice {name} scene missing or not regular")
        if want_behavior:
            world = _check_relative(example_dir, choice["behavior"], f"{sid}/{name} behavior")
            if not _is_regular_beneath(world, example_dir):
                raise NodeAuthoringError(f"{sid}: choice {name} behavior missing or not regular")
    # The subentry-level declaration (scene/behavior) must name the default
    # choice's generated outputs.
    if sub.get("scene") != spec["choices"][variants["default"]]["scene"]:
        raise NodeAuthoringError(f"{sid}: subentry scene must be the default choice's scene")
    if spec["behavior"] is not None:
        if sub.get("behavior") != spec["behavior"]:
            raise NodeAuthoringError(f"{sid}: subentry behavior declaration drifted")
    elif sub.get("behavior") is not None:
        raise NodeAuthoringError(f"{sid}: pure-scene subentry must not declare a behavior")
    return choices


def validate_choice(example_dir: Path, sub: dict, name: str, choice: dict) -> None:
    """scene/6 binding triple for one generated world of a registered
    subentry: schema, embedded API (or explicit null for pure scenes),
    scene<->world<->identity source binding, closure copies and authored
    module origins."""
    sid = sub["id"]
    spec = REGISTRY[sid]
    project = sub["project"]
    label = f"{sid}/{name}"
    scene = _check_relative(example_dir, choice["scene"], f"{label} scene")
    doc = _load_json(scene, f"{label} scene")
    if doc.get("schema") != spec["scene_schema"]:
        raise NodeAuthoringError(f"{label}: node2d scene schema {doc.get('schema')!r} not accepted")
    behavior = doc.get("behavior")
    if spec["embedded_api"] is None:
        if behavior is not None:
            raise NodeAuthoringError(f"{label}: pure-scene entry must embed behavior=null")
        # PLAN-011: a pure scene/6 product may still carry loader assets
        # (the g02 Model3D GLB). Same binding the legacy validate_scene GLB
        # path enforces: exact field set, byte_length, content hash and the
        # root license record; the loader resolves <scene dir>/assets/
        # <sha256>.<format> (identity.assets file names repeat it).
        for a in doc.get("assets") or []:
            if a.get("format") != "glb" or set(a) != {"format", "sha256", "byte_length", "name"}:
                raise NodeAuthoringError(f"{label}: GLB asset fields/format not allowed here")
            digest = a.get("sha256")
            if not isinstance(digest, str) or len(digest) != 64 or \
                    any(c not in "0123456789abcdef" for c in digest):
                raise NodeAuthoringError(f"{label}: invalid GLB asset SHA-256")
            blob = scene.parent / "assets" / f"{digest}.glb"
            if not _is_regular_beneath(blob, example_dir):
                raise NodeAuthoringError(f"{label}: asset file missing: assets/{digest}.glb")
            if blob.stat().st_size != a.get("byte_length"):
                raise NodeAuthoringError(f"{label}: asset byte_length drift for {digest[:12]}…")
            if _sha256_file(blob) != digest:
                raise NodeAuthoringError(f"{label}: asset hash mismatch: assets/{digest[:12]}…")
            ident = _load_json(scene.parent / "identity.json", f"{label} identity")
            declared_files = {row.get("file") for row in ident.get("assets") or []}
            if f"{digest}.glb" not in declared_files:
                raise NodeAuthoringError(
                    f"{label}: identity.json does not declare the scene asset {digest[:12]}…")
            lic = example_dir.parents[1] / "licenses" / f"{digest}.LICENSE"
            if not _is_regular_beneath(lic, example_dir.parents[1]):
                raise NodeAuthoringError(f"{label}: license missing: licenses/{digest}.LICENSE")
            if license_pin_drift(sid, digest, lic):
                raise NodeAuthoringError(
                    f"{label}: license content drift: licenses/{digest[:12]}…LICENSE")
        return
    # PLAN-039: the queries-3d profile derives behavior.api from the content
    # (sweep handlers -> behavior/4, otherwise /3), so a registered subentry
    # may accept a documented set of content-derived values; a string entry
    # keeps the original exact-match strictness.
    accepted_apis = spec["embedded_api"] if isinstance(spec["embedded_api"], list) \
        else [spec["embedded_api"]]
    if not isinstance(behavior, dict) or behavior.get("api") not in accepted_apis:
        raise NodeAuthoringError(f"{label}: node2d scene must embed one of {accepted_apis}")
    world = _check_relative(example_dir, choice["behavior"], f"{label} behavior")
    source = behavior.get("source", {})
    embedded_sha = source.get("sha256")
    if not isinstance(embedded_sha, str) or len(embedded_sha) != 64:
        raise NodeAuthoringError(f"{label}: node2d scene binds no source sha256")
    if _sha256_file(world) != embedded_sha:
        raise NodeAuthoringError(f"{label}: declared world bytes do not match the scene-bound source")
    if source.get("byte_length") != world.stat().st_size:
        raise NodeAuthoringError(f"{label}: scene-bound byte_length drift")
    ident_path = scene.parent / "identity.json"
    if not _is_regular_beneath(ident_path, example_dir):
        raise NodeAuthoringError(f"{label}: identity.json missing next to the generated scene")
    ident = _load_json(ident_path, f"{label} identity")
    if ident.get("user_source_sha256") != embedded_sha or \
            ident.get("user_source_bytes") != world.stat().st_size:
        raise NodeAuthoringError(f"{label}: identity.json does not repeat the scene-bound source")
    closure_dir = scene.parent / "closure"
    declared = ident.get("closure")
    if not isinstance(declared, list) or not declared:
        raise NodeAuthoringError(f"{label}: identity.json closure declaration missing")
    seen: set[str] = set()
    for entry_row in declared:
        if not isinstance(entry_row, dict) or set(entry_row) != {"name", "sha256", "bytes"}:
            raise NodeAuthoringError(f"{label}: malformed closure entry")
        module = entry_row["name"]
        if module in seen:
            raise NodeAuthoringError(f"{label}: duplicate closure module {module}")
        seen.add(module)
        copy = closure_dir / f"{module}.at"
        if not _is_regular_beneath(copy, example_dir):
            raise NodeAuthoringError(f"{label}: closure copy missing: closure/{module}.at")
        if _sha256_file(copy) != entry_row["sha256"] or copy.stat().st_size != entry_row["bytes"]:
            raise NodeAuthoringError(f"{label}: closure copy hash/bytes drift: closure/{module}.at")
        if ident.get(f"module:{module}") != entry_row["sha256"]:
            raise NodeAuthoringError(f"{label}: identity module hash drift: {module}")
        origin = example_dir / project / "src" / f"{module}.at"
        if not origin.is_file() or _sha256_file(origin) != entry_row["sha256"]:
            raise NodeAuthoringError(
                f"{label}: closure module {module} is not the authored {project}/src/{module}.at")
    # PLAN-015: the 034 presentation products carry closure-bearing textured /
    # animated assets (scene/6 records with the original closure ids). Same
    # binding the legacy validate_scene asset path enforced: exact record
    # fields, materialized bytes under <scene dir>/assets/<sha>.<fmt>, the
    # identity.json assets declaration, and the root license closure.
    if not spec.get("assets_licenses"):
        return
    ident_assets = {row.get("file") for row in (ident.get("assets") or [])}
    for a in doc.get("assets") or []:
        if not isinstance(a, dict) or set(a) != {"format", "sha256", "byte_length", "name", "closure"}:
            raise NodeAuthoringError(f"{label}: asset record fields drifted: {sorted(a) if isinstance(a, dict) else a}")
        digest = a["sha256"]
        fmt = a["format"]
        if fmt not in ("glb", "png") or not isinstance(digest, str) or len(digest) != 64 \
                or any(c not in "0123456789abcdef" for c in digest):
            raise NodeAuthoringError(f"{label}: invalid asset record format/digest ({fmt})")
        closure = a.get("closure")
        if not isinstance(closure, dict) or set(closure) != {"id", "images", "node_animation"} \
                or not isinstance(closure.get("id"), str) or len(closure["id"]) != 64 \
                or not isinstance(closure.get("node_animation"), bool) \
                or not isinstance(closure.get("images"), list):
            raise NodeAuthoringError(f"{label}: asset closure record drift for {digest[:12]}…")
        for edge in closure["images"]:
            if not isinstance(edge, dict) or set(edge) != {"source", "sha256", "byte_length", "width", "height"}:
                raise NodeAuthoringError(f"{label}: asset image edge drift for {digest[:12]}…")
        blob = scene.parent / "assets" / f"{digest}.{fmt}"
        if not _is_regular_beneath(blob, example_dir):
            raise NodeAuthoringError(f"{label}: asset file missing: assets/{digest}.{fmt}")
        if blob.stat().st_size != a.get("byte_length") or _sha256_file(blob) != digest:
            raise NodeAuthoringError(f"{label}: asset byte/hash drift: assets/{digest[:12]}….{fmt}")
        if f"{digest}.{fmt}" not in ident_assets:
            raise NodeAuthoringError(
                f"{label}: identity.json does not declare the scene asset {digest[:12]}….{fmt}")
        lic = example_dir.parents[1] / "licenses" / f"{digest}.LICENSE"
        if not _is_regular_beneath(lic, example_dir.parents[1]):
            raise NodeAuthoringError(f"{label}: license missing: licenses/{digest}.LICENSE")


def check_receipt_record(subentry_id: str, record: dict, receipt_runner_sha: str,
                         locked_runner_sha: str) -> None:
    """Shape of one registered subentry's record inside its own receipt file:
    passing, exact required-oracle coverage, no unexpected non-neg oracles,
    runner identity equal to both the receipt header and the lock pin."""
    names = [o.get("name") for o in record.get("oracles", [])]
    if any(not isinstance(n, str) or not n for n in names):
        raise NodeAuthoringError(f"{subentry_id}: node2d oracle names must be non-empty strings")
    if len(names) != len(set(names)):
        raise NodeAuthoringError(f"{subentry_id}: duplicate node2d oracle names")
    missing = required_oracles(subentry_id) - set(names)
    if missing:
        raise NodeAuthoringError(f"{subentry_id}: missing required oracle(s): {sorted(missing)}")
    allowed = required_oracles(subentry_id)
    for name in names:
        if name not in allowed and not name.startswith("neg_"):
            raise NodeAuthoringError(
                f"{subentry_id}: extra oracle {name!r} must be a named negative control (neg_*)")
    for o in record.get("oracles", []):
        if o.get("passed") is not True:
            raise NodeAuthoringError(
                f"{subentry_id}: node2d oracle {o.get('name')!r} not passed")
        if "runner_sha256" in o and o["runner_sha256"] != locked_runner_sha:
            raise NodeAuthoringError(
                f"{subentry_id}: node2d oracle {o.get('name')!r} runner mismatch")
    if receipt_runner_sha != locked_runner_sha:
        raise NodeAuthoringError(
            f"{subentry_id}: node2d receipt runner identity != lock pin")
