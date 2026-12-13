# PLAN-081: Dust2 Beveled Sandstone Architecture, PBR Ground, Crates & Shooting Range Upgrade

**Status**: Completed  
**Worktree**: `D:\autostack\age-examples-plan-081` (`branch: plan-081`)  
**Parent Architecture**: `../auto-ui/docs/design/autographics/age-aaa-threejs-rendering-parity.md`  
**Pipeline**: `tools/asset_pipeline/` (`PLAN-078`)

---

## Objective

Bring Dust2 (`dust2-long-a`, `dust2-b-tunnels`, `dust2-citadel`) and the CS Shooting Range (`shooting-range`, `range-target-static`, `range-target-moving`) plus all arena floor/wall/crate `primitive3d` surfaces up to Call of Duty / CS2 / `saltline-fable-5.2` PBR fidelity while preserving 100% deterministic collision/navigation geometry and `>= 60 FPS`:
1. Generated pre-tiled PBR texture sets (`1024²` / `512²` `albedo`, tangent `+Y` `normal`, `orm`) under `showcases/ai-3d-games/arena_fps_bot/assets/tex/` (`dust2_ground`, `dust2_sandstone`, `dust2_crate`, `range_concrete`) and bound them onto arena `primitive3d` floors, sandstone walls/steps/platforms, and slatted military crates across all 4 active CS stages.
2. Sculpted beveled Moroccan sandstone arches, minaret towers, timber pergolas, corrugated steel barricades, stacked burlap sandbags, 55-gallon weathered drums, site decals (`SITE A` / `SITE B`), and steel shooting-range canopy/tracks/targets into the 6 environment/target GLBs.
3. Sized embedded GLB texture sets cleanly (`9.94 MiB` per Dust2 backdrop GLB, `3.19 MiB` per target GLB) so BOTH `--backend av` (`<= 128 MiB` static pool) and `--backend ac` (`<= 64 MiB` closure union in `ac_asset.rs`) pass cleanly.

---

## Checklist

- [x] **Step 1**: Create sibling worktree `D:\autostack\age-examples-plan-081` and `PLAN-081` doc.
- [x] **Step 2**: Generate & inspect Nano Banana `dust2_saltline_env_concept` style sheet.
- [x] **Step 3**: Implement `tools/build_fps_environments.py` and generate `assets/tex/*` + all 6 environment/target GLBs.
- [x] **Step 4**: Run `age_asset_doctor --strict-pbr` (`0` errors across all 6 GLBs) and visually inspect 2x2 turnaround sheets (fixed target silhouette UV centering).
- [x] **Step 5**: Bind PBR `albedo_map` / `normal_map` / `roughness_map` (with neutral tint) to floors, walls, steps, platforms & crates across all 4 stages (`dust2_long_a`, `dust2_b_tunnels`, `dust2_citadel`, `shooting_range`).
- [x] **Step 6**: Run `verify_f2_fps_playable.py` (`>= 60 FPS`) and visually inspect live in-game captures across all 4 stages (`combat_stage1.png`, `range_stage2_preview.png`, `stage3_preview.png`, `stage4_preview.png`).
- [x] **Step 7**: Review gate, archive into `docs/plans/archived/`, bump `.next-id` -> `082`, merge `--no-ff`, remove worktree & branch.

---

## Verification Results

- **`age_asset_doctor.py --strict-pbr`** (`0` errors across all 6 new/updated static GLBs):
  - `dust2-long-a.glb`: `9810 verts, 9656 tris, 8 parts, 2608.1 KiB raw, 9.94 MiB tex` (`[]` errors)
  - `dust2-b-tunnels.glb`: `5118 verts, 5000 tris, 8 parts, 2434.2 KiB raw, 9.94 MiB tex` (`[]` errors)
  - `dust2-citadel.glb`: `5274 verts, 5456 tris, 8 parts, 2441.7 KiB raw, 9.94 MiB tex` (`[]` errors)
  - `shooting-range.glb`: `4452 verts, 4708 tris, 5 parts, 1549.6 KiB raw, 5.44 MiB tex` (`[]` errors)
  - `range-target-static.glb`: `164 verts, 176 tris, 2 parts, 484.5 KiB raw, 3.19 MiB tex` (`[]` errors)
  - `range-target-moving.glb`: `292 verts, 272 tris, 2 parts, 489.9 KiB raw, 3.19 MiB tex` (`[]` errors)
- **`python tools/verify_f2_fps_playable.py --out D:\autostack\age-examples\artifacts\f2_verify_081`** (`exit 0`, all stages >= 60 FPS):
  - Stage 1 Dust2 Long A AV: `waves=3/3 kills=9 hs=7 acc=100.0% (12.24ms)` | AC: `(2.32ms)`
  - Stage 2 Shooting Range AV: `static=6 moving=6 streak=12 drop=1 pick=1 reload=1 (6.73ms)` | AC: `(2.04ms)`
  - Stage 3 Dust2 B Tunnels AV: `waves=4/4 kills=12 hs=9 acc=100.0% (7.14ms)`
  - Stage 4 Dust2 Mid Citadel AV: `waves=5/5 kills=15 hs=14 acc=79.2% (7.20ms)`
