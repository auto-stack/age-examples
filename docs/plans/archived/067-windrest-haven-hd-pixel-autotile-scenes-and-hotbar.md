---
id: 067
title: "WindRest Haven HD Pixel Overhaul, Blob47 AutoTile, Multi-Scene Interiors & Stardew 1-9 Hotbar"
status: done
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

## Verification Summary
- `cargo test --manifest-path games/windrest-haven/runner/Cargo.toml`: `32 passed; 0 failed` (0 compiler warnings in `windrest-haven-runner`).
- `cargo build --release --manifest-path games/windrest-haven/runner/Cargo.toml`: succeeded with 0 warnings in `windrest-haven-runner`.
- Visual inspection of 6 rendered captures (`farm_autotile.png`, `farm_backpack_hud.png`, `cottage_interior.png`, `qingxi_town.png`, `shop_interior.png`, `spirit_cave.png`): verified seamless 64×64 Blob47 terrain edges, cohesive front-facing 3/4 buildings & straight bridges, dark cave lighting, bottom 1–9 Hotbar, and 27-slot 3×9 Backpack UI.
- `python examples/2d/verify_age2d_gate.py`: `ALL AGE-2D W2D-4 MASTER GATES PASSED` (`PERF_GATE_120x120x6 avg_ms=4.451 p95_ms=6.028 fps=224.7`, 32/32 tests + `--release`, zero-arg smoke capture, full W2D-3B -> 1A regression chain).
