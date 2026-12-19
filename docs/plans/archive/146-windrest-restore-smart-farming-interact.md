# Plan 146: WindRest Haven — Restore Smart Contextual Farming Interaction & Terrain Guard

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-146`)

## Root Cause
`scripts/world_ctrl.at`'s `on_interact` for `zone=farm;` hardcoded `farm_harvest;farm_water;inv_add|golden_pumpkin|1|gold;add_gold|45;add_stamina|-8`, causing `E` on any tile (including stone courtyard) to stamp `soil_wet_0` (`Watered`) and grant free pumpkins/gold.

## Deliverables
- Updated `games/windrest-haven/scripts/world_ctrl.at`:
  - `on_interact` (`zone=farm;`): talks to `elder_li` when near an NPC, otherwise calls `farm_interact;sync_inv_ui;sync_vitals_ui`.
  - Removed unconditional fake stamina drains and misleading banners from `act_hoe`, `act_plant`, `act_water`, and `act_harvest`.
