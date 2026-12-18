# Plan 144: Wave P17-C — WindRest Haven 4-Bone Rig + Sword-Art Action & 30-Gate Regression

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-144`)
> **Engine Deps**: `auto-ui` (`PLAN-269`)

## Goals
1. Add `examples/2d/verify_p17c.py` (`--auto-ui`, `--skip-chains`, `--save-shots`) staging `games/windrest-haven` into a temporary copy and injecting a Phase 17 4-bone articulated scarf/cape rig (`Skeleton2d` + `IkConstraintStack2d` + `auto_grid` `SkinnedMesh2dDoc`) and sword-art `ActionTimelineClip2d` (`windrest_blade_art`).
2. Run `AGE Studio 9.5` on staged WindRest Haven:
   - `open_rig_action_editor`, `rig_build_auto_mesh`, `rig_solve_ik`, capture `p17c_01_windrest_rig_heatmap`.
   - `action_scrub_frame(5)`, `action_save_clip("actions/windrest_blade_art.action.json")`, capture `p17c_02_windrest_action_framedata`.
   - `export_web_bundle("out_web")` asserting zero Rust files in `manifest.json`.
3. Boot `out_web/game.pck` via `age-2d-window.exe --pck`, run `set_ik_target` + `play_action_clip` + `farm_harvest`, capture `p17c_03_windrest_pck_rootmotion` and `p17c_04_windrest_pck_harvest`.
4. Chain ALL **30** P7–P17 regression gates (`verify_p17b.py`, `verify_p17a.py`, `verify_p16c.py` .. `verify_p7c.py`).

## Verification Outcome
- `python D:\autostack\age-examples-p17c\examples\2d\verify_p17c.py --auto-ui d:\autostack\auto-ui`:
  - `bones=4, studio_verts=24, win_verts=24, rm_dist=1.80, vfx=10, PNGs=4 (distinct=4)`
  - All 30 chained P7–P17 gates (`verify_p17b.py` .. `verify_p7c.py`) -> `[CHAIN PASS]` -> `ALL GATES PASSED`.
- Visually inspected all 4 PNG screenshots via `read_file`.
