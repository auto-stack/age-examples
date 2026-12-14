# PLAN-104: Phase 4B (`W2D-17`) — Studio 3.0 Live Desktop GUI & Workbench Gate

> **Owner**: `age-examples` (`examples/2d`)  
> **Phase / Engine Plan**: Phase 4B (`W2D-17`), paired with `auto-ui` `PLAN-242`  
> **Worktree**: `D:\autostack\age-examples-w2d17` (`branch: plan-104-w2d17`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. Add `examples/2d/verify_w2d_17.py` to exercise the upgraded `age-2d-studio.exe` `Studio2dWorkbench` end-to-end on a temporary copy of `examples/2d/autolang_scripted_rpg_2d`:
   - `open_project` loads `project.json`, `map.json`, `tileset.json`, atlases, and initial `Scene2D` tree (`Player`, `Shrine Spirit`, `Light_*`).
   - `capture_workbench` captures initial `1024x640` composite PNG (`IcedSurface` chrome top `0..150` + live `TileMapV2` + grid + node diamonds + RGB gizmo bottom `150..640`).
   - Interactive `workbench_drag` (move `Player` node via gizmo), `workbench_wheel` (zoom), `workbench_tool` (`paint_tile`), `workbench_click` (paint tile), `save_scene2d` (`edited.scene2d.json`).
   - Second `capture_workbench` (`frame_studio_gui_edited`) confirms crisp visual delta, non-blank chrome & canvas regions, and updated node coords.
   - `export_pck` packs edited workspace and verifies isolated `age-2d-window.exe --pck` single-file boot & render.
2. Visually inspect both captured workbench PNGs (`frame_studio_gui_initial.png`, `frame_studio_gui_edited.png`) via `read_file`.

## 2. Acceptance Checklist

- [x] `verify_w2d_17.py --skip-chains` passes (exit 0) cleanly.
- [x] Both `1024x640` composite workbench PNGs visually verified via `read_file`.
- [x] Single-PCK isolated `age-2d-window.exe --pck` boot verified (`autolang_scripted_rpg_2d`).
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
