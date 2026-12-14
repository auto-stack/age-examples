# PLAN-098: AGE Wave 2D-13B — WindRest Haven Path2D Patrol, Jiggle Lantern Tassels & Frustum Culling

> **Owner**: `age-examples` (`games/windrest-haven/runner`, `examples/2d/verify_w2d_13b.py`)  
> **Phase / Design**: Phase 3 Wave 3 (`W2D-13B`)  
> **Worktree**: `D:\autostack\age-examples-w2d13b` (`branch: plan-098-w2d13b`)  
> **Status**: `DONE`

---

## 1. Objectives

Integrate W2D-13 engine capabilities into flagship **WindRest Haven**:
1. **`Curve2D` + `PathFollow2D` Pond/Creek Patrol**: Drive the farm duckling / spring butterfly sprite along a smooth closed cubic Bezier loop around the courtyard & creek (`world.rs` + `render.rs`).
2. **`JiggleChain2d` Hanging Lantern Silk Tassels**: Attach swaying red silk tassel chains under farm lantern posts reacting smoothly to breeze (`Vector2dPipeline` rendered in `render.rs`).
3. **Frustum Culling Helper**: Filter offscreen meadow grass & lantern jiggle ribbons (`collect_visible_lantern_jiggles` / culled `MultiMesh2d`) outside camera bounds for scalable performance.
4. Add 4 unit tests (`>= 65/65`, 0 warnings), create `examples/2d/verify_w2d_13b.py`, visually inspect 3 unique PNG captures (`windrest_spline_duckling.png`, `windrest_jiggle_lanterns.png`, `windrest_vis_cull.png`), sync `WindRestHaven.exe`, archive & merge.

---

## 2. File Plan

- `games/windrest-haven/runner/src/{world.rs,render.rs}`
- `examples/2d/verify_w2d_13b.py` *(NEW)*
- `games/windrest-haven/WindRestHaven.exe` *(synced on master)*

---

## 3. Acceptance Checklist & Verification

- [x] `windrest-haven-runner`: **65 passed; 0 failed** (`-- --test-threads=1`), 0 warnings.
- [x] `python examples/2d/verify_w2d_13b.py --skip-chains` passed (`65/65` tests, zero-warning `--release`, 3 unique PNG captures).
- [x] Visually inspected all 3 PNGs via `read_file`.
- [x] Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, `WindRestHaven.exe` synced, worktree removed.
