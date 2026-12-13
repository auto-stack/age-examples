---
id: 079
title: "W2D-6B: WindRest Haven Real-Time PCF5 Shadows, DayNightCurve2D & Normal-Mapped Cave Ores"
status: done
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-079 — W2D-6B WindRest Haven Real-Time Shadows & Normal-Mapped Cave Ores

## Scope
1. `games/windrest-haven/runner/src/world.rs`:
   - Upgrade `collect_lights()` to sample `DayNightCurve2D::stardew_default()`, enable `ShadowFilter2D::Pcf5` on lanterns & cave crystals, and add a warm player follow-lantern in `spirit_cave`.
   - Add `collect_occluders()` emitting base-footprint `LightOccluder2D::rect` for buildings, trees, well, and cave `ore_nodes`.
   - Add 4 unit tests (41/41 total, 0 warnings).
2. `games/windrest-haven/runner/src/render.rs`:
   - Add `LitSprite2dPipeline` + auto Sobel normal/specular map generation from `props.png` (`props_normal` / `props_specular`).
   - Switch `Lighting2dPass::apply` -> `apply_with_occluders`.
   - Render unmined `spirit_cave` `ore_nodes` via `LitSprite2dPipeline` after `Lighting2dPass` (no double-darkening).
3. `examples/2d/verify_w2d_6b.py` & `examples/2d/verify_w2d_5b.py`:
   - Create `verify_w2d_6b.py` running `41/41` unit tests, `--release` build, `dusk_farm_shadows.png` & `spirit_cave_shadows_normal.png` captures, and chaining `verify_w2d_6a.py --skip-5b` + `verify_w2d_5b.py --skip-5a`.

## Results
- `cargo test --manifest-path games/windrest-haven/runner/Cargo.toml`: `41 passed; 0 failed` (0 warnings in `windrest-haven-runner`).
- `cargo build --release` + `verify_w2d_6b.py`: `dusk_farm_shadows.png` & `spirit_cave_shadows_normal.png` captured, visually verified, and distinct; chained `W2D-6A` and `W2D-5B` gates both passed.
