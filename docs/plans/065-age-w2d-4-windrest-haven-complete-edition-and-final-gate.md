---
id: 065
title: "AGE 2D W2D-4: WindRest Haven Complete Edition & Final Closing Gate"
status: drafting
sibling_plan: ../../../auto-ui/docs/plans/207-age-w2d-4-three-backend-parity-and-large-map-perf-gate.md
---

# PLAN-065 — AGE 2D W2D-4: WindRest Haven Complete Edition & Final Master Gate

## Goal
Deliver the complete《风栖桃源》(Windrest Haven) flagship release (4 interconnected zones, Spirit Ore Cave platform jumping & combat/mining, 4 scheduled NPCs + studio duckling critter, town general shop & spirit ingot crafting, 4 seasons & rain auto-watering weather, Save v2 persistence, legacy cleanup, zero-arg `WindrestHaven.exe`) and `examples/2d/verify_age2d_gate.py`.

## Tasks
- **T1 (`games/windrest-haven/runner/src/world.rs`)**: Expand with 4 zones (`farm`, `cottage`, `qingxi_town`, `spirit_cave`), cave chasm jump + slime/bat combat + ore mining, 4 scheduled NPCs + duckling sheet consumption, town shop + spirit ingot crafting, seasonal weather + Save v2 persistence, and 5 new unit tests (26/26).
- **T2 (`games/windrest-haven/runner/src/main.rs`)**: Wire new `AudioEvent` variants and interactive gameplay hotkeys (`X`, `P`, `O`, `V`, `1..4`) with 0 warnings in debug + `--release`.
- **T3 (`games/windrest-haven/`)**: Remove legacy `FengqiHaven.exe`, update `game.json` & `README.md`, and rebuild `WindrestHaven.exe`.
- **T4 (`examples/2d/verify_age2d_gate.py`)**: Create master gate chaining `plan207_w2d_4_three_backend_and_perf_gate --release`, `windrest-haven-runner` (26/26 + `--release`), `WindrestHaven.exe --capture-dir`, and `verify_w2d_3b.py`.
- **T5 (Verify)**: Pass all tests, release checks, and `verify_age2d_gate.py`.
- **T6 (Archive & Merge)**: Archive `PLAN-065`, merge `--no-ff` into `age-examples` `master`, remove `.worktree/plan-065`, and re-verify on clean `master`.
