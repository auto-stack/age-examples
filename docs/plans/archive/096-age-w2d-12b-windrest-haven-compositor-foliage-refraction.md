# PLAN-096: AGE Wave 2D-12B — WindRest Haven Compositor Foliage, Eave Occlusion, Creek Refraction & Dusk Directional Light

> **Owner**: `age-examples` (`games/windrest-haven/runner`, `examples/2d/verify_w2d_12b.py`)  
> **Phase / Design**: Phase 3 Wave 2 (`W2D-12B`), governed by `age-2d-phase3-godot-deep-parity-design.md`  
> **Worktree**: `D:\autostack\age-examples-w2d12b` (`branch: plan-096-w2d12b`)  
> **Status**: `DONE`

---

## 1. Objectives

Upgrade flagship **WindRest Haven** (`games/windrest-haven/runner`) with W2D-12 compositor, GPU instanced foliage, screen refraction, and directional dusk shadows:
1. **Meadow Instanced Foliage (`MultiMesh2dPipeline`)**: Populate outdoor farm/meadow grass blades (`>= 320` instances rendered in 1 instanced GPU draw call with gentle wind sway).
2. **Eave & Tree Canopy Occlusion Fade (`CanvasGroup2dPass`)**: Render house roof eaves and tree canopies through `CanvasGroup2dPass` with proximity occlusion fade (`alpha = 0.52`) when the player walks behind them — eliminating double-alpha overlap seams.
3. **Creek Water Refraction (`BackBufferCopy2d` + `CanvasMaterialPreset::ScreenRefraction`)**: Snapshot the outdoor creek bed via `BackBufferCopy2d` and draw animated `ScreenRefraction` water sheen strips over the creek.
4. **Dusk Parallel Shadows (`DirectionalLight2D`)**: Integrate `DirectionalLight2D` (`apply_full`) with the existing day/night lighting cycle to cast parallel shadows behind buildings/trees during dusk/evening hours.
5. Add >= 4 unit tests (`total >= 61/61`, 0 warnings), build `--release`, create `examples/2d/verify_w2d_12b.py`, capture & visually inspect all 3 PNGs (`windrest_meadow_refraction.png`, `windrest_eave_canvas_group.png`, `windrest_dusk_dir_light.png`), and sync `WindRestHaven.exe`.

---

## 2. File Plan

- `games/windrest-haven/runner/src/world.rs`
- `games/windrest-haven/runner/src/render.rs`
- `examples/2d/verify_w2d_12b.py` *(NEW)*
- `games/windrest-haven/WindRestHaven.exe` *(synced from release build)*

---

## 3. Acceptance Checklist & Verification

- [x] `windrest-haven` unit tests (`cargo test -- --test-threads=1`): **61 passed; 0 failed**, 0 compiler warnings in `windrest-haven-runner`.
- [x] `python examples/2d/verify_w2d_12b.py` passes (unit suite + `--release` + 3 distinct captures + chained `verify_w2d_12a.py`).
- [x] Visually inspected `windrest_meadow_refraction.png`, `windrest_eave_canvas_group.png`, and `windrest_dusk_dir_light.png` via `read_file` (confirmed clean meadow instancing without canopy overlap, uniform `0.52` `CanvasGroup2dPass` eave translucency, animated creek `ScreenRefraction`, and dusk `DirectionalLight2D` parallel shadows).
- [x] Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, `WindRestHaven.exe` synced, worktree removed.
