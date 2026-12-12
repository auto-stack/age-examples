---
id: 067
title: "WindRest Haven HD Pixel Overhaul, Blob47 AutoTile, Multi-Scene Interiors & Stardew 1-9 Hotbar"
status: drafting
---

# PLAN-067 — WindRest Haven Complete Visual, AutoTile & Gameplay Overhaul

## Goal
Transform 《风栖桃源》(`games/windrest-haven/`, executable `WindRestHaven.exe`) into a cohesive Stardew-style HD 64×64 pixel-art game with:
1. Clean naming (`WindRestHaven.exe`, zero `fengqi` identifiers).
2. Unified **front-facing 3/4 orthographic HD pixel art** (no mismatched 45-degree isometric houses or bridges), HD UI/icons, 4 crops × 3 growth stages, NPCs, interior furniture, and cave creatures.
3. Full **12×4 Blob47 (47-tile) AutoTile** terrains (`dirt`, `stone`, `water` 3-frame shimmer, `soil_dry`, `soil_wet`, `wood_floor`, `cave_floor`) + HD meadow grass tiles elimination of seams.
4. **5 seamless interconnected zones** with enterable doorways (`farm`, `cottage`, `qingxi_town`, `shop_interior`, `spirit_cave`).
5. **1–9 Stardew Hotbar + 27-slot visual Backpack + Multi-Crop (`Rice`, `Tea`, `Radish`, `Berry`) planting, watering, tilling, and harvesting**.

## Tasks
- **T1**: Allocate PLAN-067, clean `fengqi` references -> `WindRestHaven.exe`.
- **T2**: Generate front-facing 3/4 HD pixel sheets via Nano Banana + deterministic 64×64 Blob47 AutoTile generator (`tools/build_hd_autotiles.py`) & `tools/pack_assets.py`.
- **T3**: Expand `tools/build_map.py` to generate all 5 AutoTiled zone maps (`world_maps.json` + `village_map.json`).
- **T4**: Upgrade `runner/src/world.rs`, `runner/src/render.rs`, `runner/src/main.rs` + add 6 unit tests (32/32 tests pass, `--release` 0 warnings).
- **T5**: Visually inspect rendered screenshots of all 5 scenes + open Backpack HUD, pass `verify_age2d_gate.py`, archive PLAN-067, merge to `master`, and rebuild `WindRestHaven.exe`.
