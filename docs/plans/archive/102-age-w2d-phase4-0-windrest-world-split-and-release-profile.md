# PLAN-102: Phase 4 Step 0 — Split WindRest Haven `world.rs` & Stabilize Default `--release` Profile

> **Owner**: `age-examples` (`games/windrest-haven`, `examples/2d/verify_w2d_15.py`)  
> **Phase / Design**: Phase 4 Step 0 (Engineering Hygiene), paired with `auto-ui` `PLAN-240`  
> **Worktree**: `D:\autostack\age-examples-p102` (`branch: plan-102-hygiene`)  
> **Status**: `COMPLETED`
> **Verification**: `windrest-haven-runner` **73/73 passed** (0 warnings), plain `cargo build --release` (no `--config` flags) exited 0 with 0 warnings, `verify_w2d_15.py --skip-chains` passed cleanly, `WindRestHaven.exe` synced.

---

## 1. Objectives

1. **Modular Split (`games/windrest-haven/runner/src/world/`)**:
   - Split 4,630-line `src/world.rs` into focused submodules with zero API or behavioral change:
     - `world/types.rs` — constants, data structs/enums, zone nav/physics builders
     - `world/mod.rs` — `World` struct, `World::load`, re-exports (`pub use types::*;`)
     - `world/systems.rs` — camera, autotile, lighting, occluders, water, multimesh, jiggle, postfx, particles, nav/ORCA, VFS, audio DSP
     - `world/gameplay.rs` — farming, crafting, mining, combat, shop, dialogue, sleep, `save_v2`, warp, `step` & `interact`
     - `world/tests.rs` — all 73 unit tests
2. **Release Profile Stability (`games/windrest-haven/runner/Cargo.toml`, `examples/2d/verify_w2d_15.py`)**:
   - Add `[profile.release.package.agp]` and `[profile.release.package.windrest-haven-runner]` (`opt-level = 1`) in `Cargo.toml` so plain `cargo build --release` succeeds reliably without temporary `--config` flags.

## 2. Acceptance Checklist

- [x] `windrest-haven-runner` unit tests (`-- --test-threads=1`): **73/73 passed**, **0 warnings**.
- [x] Plain `cargo build --release` (no `--config` overrides): exits 0, **0 warnings** in `windrest-haven-runner`.
- [x] `verify_w2d_15.py --skip-chains` passes cleanly (`WindRestHaven.exe` synced).
- [x] Archived & merged `--no-ff` to `master`, worktree cleaned up.
