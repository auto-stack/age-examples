# PLAN-109: Phase 5 P1 (`W2D-22`) — Studio 4.0 Four-Pane Docked IDE Verification Gate

> **Owner**: `age-examples` (`examples/2d/verify_w2d_22.py`)  
> **Depends On**: `auto-ui` `PLAN-247` (`e1ae1520`)  
> **Worktree**: `D:\autostack\age-examples-w2d22` (`branch: plan-109-w2d22`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. Create `examples/2d/verify_w2d_22.py` to exercise `age-2d-studio.exe` 4.0 headless script end-to-end:
   - Loads atlas & tileset, paints map layer, adds `BossCtrl` scene node, sets camera, adds & edits `Collision`, `NavMesh`, and `Occluder` polygons (`AddPolygon`, `MovePolygonVertex`), adds & edits `Path2D` Bezier route (`AddPath2d`, `MovePathPoint`), adds & scrubs Animation Timeline keyframes (`AddTimelineKeyframe`, `ScrubTimeline`), sets `@export` Inspector properties (`SetInspectorExport`), sets Live Debugger metrics/toggles (`SetLiveDebugger`), and captures `1280x720` screenshots (`w2d22_studio4_dock_overview.png`, `w2d22_studio4_polygon_path_timeline.png`).
   - Asserts `polygon_count >= 3`, `path_count == 1`, `timeline_key_count >= 3`, `timeline_playhead`, `inspector_exports`, non-blank & distinct PNGs across dock chrome + live viewport, and chains `verify_w2d_21.py --skip-chains` unless `--skip-chains` is passed.
2. Visually inspect both `w2d22_*.png` captures via `read_file` to verify crisp 4-pane dock layout, readable Left/Right/Bottom dock chrome, and live viewport polygon/Path2D/gizmo overlays.

## 2. Acceptance Checklist

- [x] `python examples/2d/verify_w2d_22.py --save-shots ...` passes all assertions and chained `verify_w2d_21.py --skip-chains` (`polys=3, paths=1, keys=3, playhead=0.75, boss_hp=95.0`).
- [x] Both `w2d22_studio4_dock_overview.png` and `w2d22_studio4_polygon_path_timeline.png` visually inspected via `read_file`.
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
