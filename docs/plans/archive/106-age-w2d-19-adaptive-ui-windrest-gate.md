# PLAN-106: Phase 5 P0 (`W2D-19`) — WindRest Haven `UiTree2d` Migration & Visual Gate

> **Owner**: `age-examples` (`games/windrest-haven/runner` + `examples/2d/verify_w2d_19.py`)  
> **Phase / Design**: Phase 5 P0 (`W2D-19`), governed by `auto-ui/docs/design/autographics/age-2d-phase5-p0-scripting-ui-design.md` & `PLAN-244`  
> **Worktree**: `D:\autostack\age-examples-w2d19` (`branch: plan-106-w2d19`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. **Migrate WindRest Haven Overlays (`games/windrest-haven/runner/src/ui_render.rs`, `render.rs`)**:
   - Build pure `UiTree2d` constructors (`build_title_ui_tree`, `build_save_slots_ui_tree`, `build_modal_list_ui_tree`) using `agp::gameplay2d::UiTree2d` and `UiTheme2d::cozy_wood()`.
   - Synchronize `tree.focused_id` with `world.menu_focus.selected`, compute responsive layout against `[vw, vh]`, and emit `Vector2dPipeline` polygons + `DynamicTextRenderer` BBCode quads.
2. **Multi-Resolution Unit Tests (`games/windrest-haven/runner/src/world/tests.rs`)**:
   - Verify centered modal geometry, bounds safety, non-empty draw lists, and focus alignment at both `1280x720` and `800x480`.
3. **End-to-End `.pck` & Visual Gate (`examples/2d/verify_w2d_19.py`)**:
   - Verify `age-2d-window.exe --pck` `UiTree2d` layout, focus move, confirm, click, `ui_set_text`, `ui_set_progress`, and `set_viewport` (`1280x720` -> `800x480`).
   - Verify isolated single-PCK `WindRestHaven.exe --pck` Title, Save Slots, and Quest Log frames (`1280x720`) and visually inspect all 6 PNGs.

## 2. Acceptance Checklist

- [x] `windrest-haven-runner` unit tests pass (`82 passed; 0 failed`), **0 warnings** in `windrest-haven-runner`.
- [x] Plain `cargo build --release` for `windrest-haven-runner` exits 0, **0 warnings**, and `WindRestHaven.exe` is synced.
- [x] `verify_w2d_19.py` passes (`ALL W2D-19 GATES PASSED`) and all 6 captured PNGs pass visual inspection.
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
