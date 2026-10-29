# PLAN-004 r1 proposed SD-01

Target: auto-lang/docs/specs/auto-graphics/gallery-textured-models.md.
This is a proposed update, pending independent final review and merge.
Retain PLAN-003's 005 identity/ZIP/counts as explicitly historical evidence;
they must not be relabeled as current 006 acceptance. Replace the current
single-entry/pending-animation rules with the following verified contract.

## Current content and consumption

G10 is one logical item with exactly g10/textures and g10/animation; total
Gallery inventory is 11 logical items / 20 registered entries. G12, the first
twelve items and the full Gallery/AG milestones remain pending. Both G10
projects select engine-locks/auto-ui-006.json, one Windows x64 native runner
and one complete filtered archive. Textures project bytes remain the delivered
PLAN-003 originals and are reverified under 006, without modifying its history.

Actual engine delivery is auto-ui c681663e6ff392d70471abbec560e9d9daf12622,
1477-file source identity e2994efa1b1ee6d55f79de7bd194bf59c1745c41f60b6c8bbaac7a67197e7243,
SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467 /681 frozen files/17 local packages/
479 metadata packages/29 path edges, and the unchanged driver/AGP locks.
Dedicated consumer runner SHA256
93bc1bf5c89989d185b9d660f95386b0ad6fe85675a4d94608f29596608f1720.
Other ten items and five historical lock files retain their prior bytes.
Ordinary Gallery launch emits public --open/--behavior/--behavior-api, using
v1 for textures and node-animation3d for animation; verification adapters do
not appear in ordinary launch.

## Original character and public Auto

Kenney source remains 3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0.
character.glb SHA7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1,
87624 bytes, original shared colormap SHA106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3,
10108 bytes. All four ordinal clips remain intact: static/idle/walk/jump,
8 nodes/44 LINEAR channels/337 channel samples, no skin or conversion.
Every raw runtime identity has complete source attribution/license binding,
including original CC0 asset statement and distinct MIT repository code notice.

Animation scene/6 binds project-local main.at through a content-addressed source.
Initial static clip is visible; real Auto decodes aggregated normal action input,
computes normalized camera-relative four-way movement, jump/gravity, idle/walk/
jump choice, phase seconds at fixed dt, and radians yaw retained at rest.
main-alt doubles only phase speed. Host validates/samples the explicit visual
setter; it does not select clip/yaw or calculate the gameplay trajectory.
Color/shadow consume the same sampled pose, while collision/support/trigger
evaluation retains frozen physical shapes. Pause holds phase; neutral Step
advances one dt; Stop and fresh Run restore the original initial pose.
Loop exact duration wraps and one-shot holds the last key. Old Run/slot-generation
tokens refuse without partially publishing a candidate.

## Budgets and strict readiness

The two projects plus legal alternate image use exactly eight raw identities,
150787 bytes; normal current union without alternate is seven /150508 bytes.
The actual six-closure resident Run includes the alternate image and reserves
32592 pose CPU bytes; total CPU1186261 / expected GPU1159692 bytes.
No project switch erases history/pending/current residency charges. Shared
asset data and separately reserved per-instance pose state remain within
the inherited raw8/32MiB, CPU/GPU64MiB, nodes128/clips16/channels128/samples8192,
expanded primitive/instance limits. Managed96KiB/user256KiB/combined352KiB,
32 shared credits and original cumulative CPU/deadline guards remain unchanged.

Current acceptance binds exactly the two entry IDs, measured 006 runner,
complete item source set and eight SHA-bound license files. Textures retain
their exact nine required oracles, freshly executed under 006. Animation has
eight required oracles: original_four_clips_source_gpu,
phase_main_alt_frozen_control, camera_relative_input_facing,
pose_shadow_physics_independent, pause_step_stop_fresh_run,
stale_identity_last_good, resource_union_budget, save_close_reopen_run.
Wrong/old runner, malformed or missing source/clip/image/license/closure,
source drift and empty/missing/duplicate/extra proofs cannot become Ready.

The animation adapter reads original JSON/BIN keys and independent slerp/hierarchy
math, never production animation sampling for expected vertices. Source vertices
and stable GPU silhouette probes cover original clips at zero/mid/end/loop/
one-shot and independently phased shared instances. Frozen tracks, wrong yaw,
frozen/disabled shadow and source phase variants are distinguishable. Actual
Gallery bound controller directions are additionally checked against independent
camera/action yaw and GPU masks. Same-input 240-tick visual-on/base-pose runs
preserve positions/camera/events after excluding differing Run IDs. Full last-good
state/pixels survive invalid clip and prepare failure; old Run and recycled slot
generation refuse. Warm mesh/texture uploads do not increase during updates.

## Archive and limits

One filtered g10.zip includes both complete project closures, content-addressed
scripts, all original notices/licenses, selected 006 lock and normal launcher.
Engine consumer/executable are independently supplied. Every ZIP member hash
is checked. Isolated A->B and repaired B run both real Auto/GPU entry gates,
including SaveAs, close, cold reopen and fresh input-driven Run. Structural
inspection alone is insufficient. Fixed inputs are restored after deliberate
bad source/clip/image/closure/license/lock/proof controls and the same entries
recover. Package verifier routes explicitly by the selected fixed 005/006 lock;
unselected G09/G11 ZIPs do not select or suppress G10 checks.

This delivery covers finite original no-skin node animation and visual facing,
not skin/morph/CUBIC, blend trees/root motion, sound/HUD, a complete game,
browser engine, remote publication or production UI integration. Windows x64
windowless actual GPU only; no OS input automation or full-AG pass claimed.
Unchanged engine owner/20-cycle evidence may be reused by exact source impact;
it never substitutes for new Gallery-specific runtime and archive checks.
