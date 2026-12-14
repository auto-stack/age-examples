# PLAN-100: AGE Wave 2D-14B — WindRest Haven Holed NavMap, ORCA Villagers & Audio DSP

> **Owner**: `age-examples` (`games/windrest-haven`)  
> **Phase / Design**: Phase 3 Wave 4 (`W2D-14B`), paired with engine `auto-ui` `PLAN-238`  
> **Worktree**: `D:\autostack\age-examples-w2d14b` (`branch: plan-100-w2d14b`)  
> **Status**: `COMPLETED`
> **Verification**: `verify_w2d_14b.py` passed (**69/69** unit tests, zero-warning `--release` build, 3 unique WindRest Haven PNGs visually verified).

---

## 1. Objectives

1. Upgrade **WindRest Haven** (`games/windrest-haven/runner/src/{world.rs,render.rs}`):
   - **Holed Plaza `NavigationMap2d`**: Town plaza `NavPolygon2d` carves the central stone well/fountain hole (`well` plaza interior obstacle excluded cleanly from walkable mesh) + bridges `qingxi_town` / east bank via a layer-masked `NavigationLink2D` footbridge.
   - **ORCA Villager Crowd Avoidance**: Upgrade `step_npc_crowd_avoidance` to call `RvoCrowd2d::step_with_obstacles` around plaza well & dynamic barrel/crate `NavigationObstacle2D`s.
   - **Streaming Audio DSP & Continuous Spatial Handles**: Wire `AudioBusGraph` DSP presets (`CaveReverb` Freeverb tail inside cottage/cave, `WaterDamp` Biquad LPF near farm creek) + continuous `SpatialStreamHandle` tracking for `farm_creek_water` updated every tick.
2. Add **+4 unit tests** bringing WindRest Haven total to `>= 69/69` (0 compiler warnings).
3. Add `examples/2d/verify_w2d_14b.py` gate (cargo test + `--release` build + 3 unique WindRest Haven PNG captures + visual inspection).

## 2. Acceptance Checklist

- [x] `windrest-haven-runner` passes `>= 69/69` unit tests with 0 warnings.
- [x] `verify_w2d_14b.py` passes cleanly & all 3 PNGs visually verified via `read_file`.
- [x] `PLAN-100` archived & merged `--no-ff` to `master`, `WindRestHaven.exe` synced, worktree cleaned up.
