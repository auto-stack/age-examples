---
id: 077
title: "AGE W2D-5B: WindRest Haven InputMap, XInput Gamepad, Tween2D Polish, AnimationPlayer2D Fade, SignalBus2D & Live Hot Reload"
status: done
---

# PLAN-077 — WindRest Haven Wave 2D-5B Integration

## Scope
Upgrade 《风栖桃源》(`games/windrest-haven/`) to consume the full `agp::scene2d`, `agp::input2d`, and `HotReloadWatcher` runtime capabilities:
1. `assets/input_map.json` (`age.inputmap/1`, `buffer_secs: 0.12`) + `game.json` + `README.md`.
2. `runner/src/{world.rs, render.rs, main.rs}`:
   - `InputMap` + Windows XInput / Mock gamepad + 120ms Jump & Interact buffering.
   - `Tween2D` (`Back::Out`) crop bounce on plant/water/harvest and Backpack modal pop (`0.84 -> 1.0`).
   - `AnimationPlayer2D` zone/sleep fade clip + `SignalBus2D` events (`zone_warped`, `day_started`, `crop_harvested`).
   - `F6` live hot reload of `src/*.at` and `assets/input_map.json` preserving player state.
   - 5 new unit tests (total 37/37, zero warnings).
3. `examples/2d/verify_w2d_5b.py` + screenshot visual inspection + `WindRestHaven.exe` release deliverable.

## Verification Results
- `cargo test --manifest-path games/windrest-haven/runner/Cargo.toml`: `37 passed; 0 failed`.
- `cargo build --manifest-path games/windrest-haven/runner/Cargo.toml --release`: succeeded with 0 warnings in `windrest-haven-runner`.
- `python examples/2d/verify_w2d_5b.py --auto-ui d:\autostack\auto-ui`: `[PASS] windrest-haven-runner 37/37 tests & --release build`, `[PASS] WindRest Haven W2D-5B captures verified`, `[PASS] W2D-5A regression chain verified` -> `W2D-5B GATE PASSED`.
- Visually inspected `farm_tween_crop.png` and `farm_backpack_pop.png` via `read_file`: verified Back::Out elastic sprout pop, seed stack decrement (`6 -> 5`), and centered popped Backpack panel.
