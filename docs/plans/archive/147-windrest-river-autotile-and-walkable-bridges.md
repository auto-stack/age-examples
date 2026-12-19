# PLAN-147: WindRest Haven River Blob-47 AutoTile & Walkable Bridges

> **Status**: Done
> **Repo**: `D:\autostack\age-examples`
> **Game**: `games/windrest-haven`
> **Scope**: Pure data/asset/script fix (zero Rust rebuild required)

## Root Causes
1. **Broken river tile visuals**: `tools/sync_auto_zones.py` mapped `water_0`/`water_1`/`water_2` to `water_f0_b0` (isolated 1x1 rounded square island). Every water tile in `farm`, `qingxi_town`, and `bamboo_pasture` rendered as a disconnected square instead of a continuous Blob-47 river/pond.
2. **Unpassable bridges**: All `water_f0_b*` tiles in `assets/terrain.tileset.json` have `"solid": true`. The bridge crossing tiles (`farm`: `x=24..26, y=12..13`; `qingxi_town`: `x=13..15, y=10..11`) were solid water tiles, blocking the player at the river bank.
3. **Bridge Y-sort occlusion**: `farm` `bridge` (`foot_y: 14.1`) and `qingxi_town` `town_bridge` (`foot_y: 12.1`) sorted the player behind the bridge sprite instead of on top of it.
4. **Harsh `postfx.water_regions` overlay**: A single continuous `water_regions` box (`[24.0, 0.0]..[27.0, 26.0]`) with high tint alpha (`0.34`), `reflect_alpha: 0.4`, and `foam_width: 0.05` painted translucent water and white vertical borders straight over the wooden bridge.

## Plan Checklist
- [x] Add non-solid `water_walk_b0..b46` (IDs `6000..6046`, `"solid": false`) to `assets/terrain.tileset.json` without changing any existing tile IDs (`439 -> 486` tile defs).
- [x] Re-compute 8-neighbor canonical Blob-47 water tiles for `farm` (78 cells, 6 walkable), `qingxi_town` (66 cells, 6 walkable), and `bamboo_pasture` (24 cells, 0 walkable) `ground` layers.
- [x] Update `project.json`: set `farm` `bridge` `foot_y: 11.4`, `qingxi_town` `town_bridge` `foot_y: 9.4`, and split `postfx.water_regions` cleanly north/south of the `farm` bridge (`[24.12, 0.0]..[26.88, 11.55]` and `[24.12, 14.05]..[26.88, 26.0]`) with softened parameters (`tint` alpha `0.18`, `reflect_alpha: 0.2`, `foam_width: 0.015`).
- [x] Update `tools/sync_auto_zones.py` so future regenerations compute Blob-47 water masks, assign `water_walk_b*` on bridge crossings, set bridge `foot_y`, and emit the split softened `water_regions`.
- [x] Test-export `WindRestHaven_test.exe` (`50,985,582 B`) and verify end-to-end:
  - [x] Farm bank collision north of bridge: `player_pos = [23.6499, 10.5999975]` (`< 24.0`, `00_bank_blocked.png`).
  - [x] Farm bridge mid-point: `player_pos = [25.660013, 12.940002]` (`01_on_bridge.png`, player visibly on top of clean deck).
  - [x] Farm bridge east crossing: `player_pos = [29.560017, 12.940002]` (`> 27.5`, `02_across_river.png`).
  - [x] QingXi Town bridge crossing: `player_pos = [19.840014, 11.0]` (`> 16.0`, `03_on_town_bridge.png`, `03_town_bridge.png`).
  - [x] Bamboo Pasture pond bank collision: `player_pos = [21.649904, 8.069636]` (`< 22.0`, `04_bamboo_pond.png`).
- [x] Follow-up noted: `postfx.water_regions` is global across zones in the current engine schema, so `farm`'s softened shimmer strip (`x=24.12..26.88`) still appears faintly in `qingxi_town` and `bamboo_pasture`. Recommend moving `water_regions` to per-zone config in a future engine plan.
- [x] Archive plan, `--no-ff` merge into `master`, remove worktree/branch, push `origin/master`, and re-export `games/windrest-haven/WindRestHaven.exe`.
