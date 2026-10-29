# AG-004 r1 Gallery G10b execution contract

2026-10-30. User `/goal 完成技能AG-004` authorizes work, independent review,
bounded repair and merge under PLAN-004 r1. Main base f0b86670c65a8e136b7e227938bf3013c1a3a4b5;
one implementation/review tree D:/autostack/.wt/ag-004/ag-examples,
branch codex/plan-004-dev. Engine is read-only: actual auto-ui delivery
c681663e6ff392d70471abbec560e9d9daf12622 (archived 006 r2, independent R2
pass, frozen 34/34, guarded cleanup). PLAN-003 completed delivery 4816807
is a master ancestor; its original receipts and 005 lock remain historical.

## Fixed consumption

Dedicated source-only export at D:/autostack/plan-artifacts/ag-examples/plan-004/consumer/experimental.
1477 source files; plan006-identity.json SHA256
e2994efa1b1ee6d55f79de7bd194bf59c1745c41f60b6c8bbaac7a67197e7243.
SDK 7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467, 681 frozen files,
17 local packages / 29 path edges / 479 metadata packages. Driver lock
47176cc00bbfd7ea53bab4cf09fc1310bf687ff0 and AGP lock
bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6 remain unchanged.
Measured independent consumer runner SHA256
93bc1bf5c89989d185b9d660f95386b0ad6fe85675a4d94608f29596608f1720,
retained at plan-artifacts/ag-examples/plan-004/delivery/autographics-authoring.exe.
The fixed copy remains independent of Cargo's later target relinks.

G10 as an entire item selects exactly that 006 lock. Other ten items and
the five older locks stay byte-identical. Nine existing G10a runtime oracles
must run freshly on 006; no relabeling of PLAN-003 proofs. textures/** and
existing source originals stay byte-identical. Acceptance has exactly
g10/textures and g10/animation, separately bound source sets, exact oracle
sets, one measured runner, all licenses. Ready follows execution, never title edits.

## Product path and source

examples/g10-textured-models/animation/{scene.agscene,main.at,main-alt.at,assets/,scripts/}.
schema6 bound Auto main source plus explicit CLI override/alt. Original Kenney
3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0 character.glb remains 87624 B,
SHA256 7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1;
colormap.png 10108 B, SHA256 106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3.
Full original attribution/MIT code notice and CC0 asset statement accompany it.
No skin, 8 nodes, 44 LINEAR channels, 337 channel samples, ordinals unchanged:
0 static (0.10000000149011612s), 1 idle (0.6666666865348816s),
2 walk (0.4333333373069763s), 3 jump (0.5s).

profile autographics.node_animation3d/1, CLI node-animation3d, version110/profile21.
ag_actions_snapshot costs1, held+64*pressed (bits L/R/F/B/Jump/Restart).
Auto decodes four-way input, computes camera-relative normalized movement,
jump/gravity, idle/walk/jump clip, phase and yaw, retaining yaw at rest.
Initial original static clip0 is visible; first update enters natural idle.
Main/alt differ only in legal phase speed (1 versus 2). ag_visual_pose costs1;
kind0 actor1, original ordinal clip, nonnegative finite seconds, loop0/1,
yaw radians normalized by Host. Loop exact duration wraps; one-shot clamps.
Complete active budget <=32 credits (snapshot1+move26+grounded1+event3+visual1).
No Host clip/yaw/trajectory calculation. Color/shadow share published matrices;
visual pose never changes frozen physics bounds/support. Pause/Step/Stop/fresh
Run and stale Run/slot identity retain engine semantics.

## Distinguishing verification

T-02 first runs the frozen public bound-project consumer case (real input,
source speed mutation, save/move/cold reopen) and original source-key/GPU
clip test in the dedicated consumer. It is prerequisite evidence only;
Gallery-specific checks must subsequently load actual Gallery project bytes.

checks/g10b/gallery_runtime.rs / tools/verify_g10b.py exact required oracles:
original_four_clips_source_gpu, phase_main_alt_frozen_control,
camera_relative_input_facing, pose_shadow_physics_independent,
pause_step_stop_fresh_run, stale_identity_last_good,
resource_union_budget, save_close_reopen_run.
Source reference reads original JSON/BIN independently, including slerp and
hierarchy; no production sampler forms expected matrices. 320x320 GPU
silhouette ROI, stable pixels away from edges: <=2 errors and vertex error
<2e-5; removed tracks/frozen pose/reversed yaw must exceed that tolerance.
21 clip states cover 0/mid/end/loop/one-shot plus shared-instance distinct
phase/yaw. Controls must change actual inputs; source/clip/PNG/license/closure/
lock/partial oracle/foreign runner/stale Run reject then restore and recover.

Raw identity union <=8 /32MiB, single raw8MiB/JSON1MiB; CPU/GPU64MiB each,
nodes128/clips16/channels128/samples8192/primitives16/instances512 unchanged.
Actual textures history/pending/current plus animation union is measured,
including alt image; repeated project switch does not erase resident costs.
Managed96KiB/user256KiB/combined352KiB, 32credits,1000steps/slice,
100000 cumulative,120 resumptions and inherited deadlines unchanged.

One filtered g10.zip carries both projects, full closure/licenses/tools and
one 006 lock. Exact per-file manifest hashes; isolated A->B relocation runs
both complete actual Auto/GPU adapters including SaveAs/close/cold fresh Run.
Bad inputs refuse, restored bytes run again. Windowless GPU serial only;
no OS focus manipulation, root Cargo or full-AG suite. Local raw evidence
under plan-artifacts/ag-examples/plan-004; attachments only intentional md.

T-07 independent context on this same tree; T-08 frozen targeted gate owns
landing. SD-01 updates auto-lang gallery-textured-models.md only after pass;
ledger/index/archive and clean guards required. G12/full Gallery/full AG remain pending.
