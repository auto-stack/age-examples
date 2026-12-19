# PLAN-148: WindRest Haven Per-Zone `water_regions` & Clean Shorelines

> **Status**: Done
> **Repo**: `D:\autostack\age-examples`
> **Game**: `games/windrest-haven`
> **Dependency**: `auto-ui` `PLAN-276` (`bfb9209d`, per-zone `Zone2dDoc.water_regions`)

## Problem
After `PLAN-147`, `postfx.water_regions` was still global across all 7 zones, leaking `farm`'s river shimmer overlay (`x=24.12..26.88`) into `qingxi_town` and `bamboo_pasture`. In addition, `foam_width: 0.015` drew crisp artificial rectangular white edge lines against the hand-painted Blob-47 earthen riverbanks and peeked slightly behind the `farm` wooden bridge railing.

## Plan Checklist
- [x] Clear top-level `postfx.water_regions` (`[]`) in `project.json` and `tools/sync_auto_zones.py`.
- [x] Add explicit per-zone `water_regions` with `foam_width: 0.0` and softened `tint` alpha `0.16`, `reflect_alpha: 0.2`, `caustic_strength: 0.18`:
  - [x] `farm`: 4 segments matching river bends and clear of `bridge` (`y=11.45..14.10`).
  - [x] `qingxi_town`: 2 segments clear of `town_bridge` (`y=9.45..12.10`).
  - [x] `bamboo_pasture`: 1 segment strictly inside the pond (`[22.12, 6.12]..[25.88, 11.88]`).
  - [x] `cottage`, `shop_interior`, `spirit_cave`, `moon_festival`: `[]`.
- [x] Re-export `WindRestHaven_test.exe` using the `PLAN-276` `age-2d-studio.exe` and verify visually + by coordinates:
  - [x] `01_farm_bridge.png` / `01b_farm_east.png`: zero white foam cap behind railing or vertical box borders; bridge crossing east `player_pos = [29.56, 12.94]` (`> 27.5`).
  - [x] `02_town_clean.png`: zero ghost shimmer on east courtyard (`x=24..27`); QingXi river shimmer isolated to river channel; crossing east `player_pos = [19.84, 11.0]` (`> 16.0`).
  - [x] `03_bamboo_pond_clean.png`: zero ghost shimmer north/south of pond; pond shimmer strictly inside pond; bank collision `player_pos = [21.65, 8.07]` (`< 22.0`).
- [x] Archive plan, merge `--no-ff` into `master`, remove worktree/branch, push `origin/master`, and re-export final `games/windrest-haven/WindRestHaven.exe`.
