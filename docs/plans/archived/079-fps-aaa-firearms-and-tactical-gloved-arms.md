# PLAN-079: AAA First-Person Firearms & Tactical Gloved Arms (`arena_fps_bot`)

**Status**: Completed  
**Worktree**: `D:\autostack\age-examples-plan-079` (`branch: plan-079`)  
**Parent Architecture**: `../auto-ui/docs/design/autographics/age-aaa-threejs-rendering-parity.md`  
**Engine Zero-Copy Companion**: `../auto-ui/docs/plans/archive/227-age-zero-copy-material-image-arc.md`  
**Pipeline**: `tools/asset_pipeline/` (`PLAN-078`)

---

## Objective

Upgrade all 5 CS Tactical FPS weapons (`AK-47 Tactical`, `AWP Magnum`, `Desert Eagle .50 AE`, `M9 Tactical Knife`, `M67 Frag Grenade`) to Call of Duty / `saltline-fable-5.2` hard-surface CAD & PBR fidelity:
1. Build **rigged & skinned 1P viewmodels (`vm-*.glb`)** with articulated Counter-Terrorist tactical gloved arms, skeletal joints (`root`, `receiver`, `bolt`, `magazine`, `arm_l`, `arm_r`), and 4 NLA clips (`idle`, `fire`, `reload`, `equip`) compliant with AGE's `[0.0, 0.02]` clip-proof viewmodel pass and `<= 64 MiB` deformable pool (`22.55 MiB` decoded textures total across all 5 `vm-*.glb`).
2. Build clean **weapon-only static 3P/pickup GLBs (`weapon-*.glb`)** with `256²` PBR maps (`9.05 MiB` decoded combined inside the `128 MiB` static pool).
3. Mount all 5 `vm-*.glb` (`deform: true, clip: "idle"`) and `weapon-grenade.glb` (replacing sphere primitives) across all 4 active CS stages (`dust2_long_a`, `dust2_b_tunnels`, `dust2_citadel`, `shooting_range`), passing `age_asset_doctor --strict-pbr`, 2x2 turnaround visual inspection, and `>= 60 FPS` in `tools/verify_f2_fps_playable.py`.

---

## Checklist

- [x] **Step 1**: Create sibling worktree `D:\autostack\age-examples-plan-079` and `PLAN-079` doc.
- [x] **Step 2**: Generate & inspect Nano Banana 4-view concept sheets (`ak47_tactical_4view.jpg`, `awp_deagle_kit_4view.jpg`).
- [x] **Step 3**: Implement `tools/build_fps_weapons.py` and generate all 10 GLBs (`vm-*.glb` + `weapon-*.glb`).
- [x] **Step 4**: Run `age_asset_doctor --strict-pbr` (all 10 GLBs zero errors), budget audit (`VM_TEX_MiB=22.55 MiB`, `STATIC_TEX_MiB=9.05 MiB`), and `age_turnaround.py` visual inspection.
- [x] **Step 5**: Mount in `dust2_long_a`, `dust2_b_tunnels`, `dust2_citadel`, and `shooting_range`.
- [x] **Step 6**: Run `tools/verify_f2_fps_playable.py` (`>= 60 FPS`) and visually inspect in-game captures (`combat_stage1.png`, `combat_dust2_3p.png`, `range_stage2_preview.png`).
- [x] **Step 7**: Review gate, archive into `docs/plans/archived/`, bump `.next-id` -> `080`, merge `--no-ff`, remove worktree & branch.

---

## Verification Results

- **`age_asset_doctor.py --strict-pbr` (`ALL_ZERO_ERRORS=True, COUNT=10`)**:
  - `vm-rifle.glb`: `4164 verts, 4020 tris, 14 parts, 10/128 ch, 1.74 MiB raw`
  - `vm-awp.glb`: `3738 verts, 3720 tris, 13 parts, 10/128 ch, 1.60 MiB raw`
  - `vm-deagle.glb`: `3056 verts, 2968 tris, 10 parts, 10/128 ch, 0.84 MiB raw`
  - `vm-knife.glb`: `1404 verts, 1396 tris, 9 parts, 10/128 ch, 0.81 MiB raw`
  - `vm-grenade.glb`: `1942 verts, 1820 tris, 9 parts, 10/128 ch, 0.68 MiB raw`
  - `weapon-{rifle,awp,deagle,knife,grenade}.glb`: `384..2962 verts, 3..6 parts, 294..731 KiB raw`
- **`python tools/verify_f2_fps_playable.py --out D:\autostack\age-examples\artifacts\f2_verify_079`** (`exit 0`, all stages >= 60 FPS):
  - Stage 1 Dust2 Long A AV: `waves=3/3 kills=9 hs=7 acc=100.0% (9.26ms)` | AC: `(2.42ms)`
  - Stage 2 Shooting Range AV: `static=6 moving=6 streak=12 drop=1 pick=1 reload=1 (11.44ms)` | AC: `(2.55ms)`
  - Stage 3 Dust2 B Tunnels AV: `waves=4/4 kills=12 hs=9 acc=100.0% (10.41ms)`
  - Stage 4 Dust2 Mid Citadel AV: `waves=5/5 kills=15 hs=14 acc=79.2% (8.07ms)`
