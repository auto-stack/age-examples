# Plan 139: Wave P16-A — AGE Studio 9.0 Multi-Select Gizmo 2.0, Multi-Doc Tabs & History Stack

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-139`)
> **Engine Deps**: `auto-ui` (`PLAN-268`)

## Goals
1. Create `examples/2d/p16a_studio9_gizmo_tabs/` with main arena scene + secondary `scenes/interior.scene2d.json`.
2. Add `examples/2d/verify_p16a.py` verifying:
   - Marquee box selection (`scene_marquee_select`) & multi-node Translate Gizmo 2.0 at shared centroid.
   - Grid/Angle/Scale snap (`set_gizmo_snap`) + group Rotate + `scene_align_selected("distribute_x")`.
   - Multi-tab scene open/switch (`doc_tab_open`, `doc_tab_switch`) preserving each document's nodes & selection independently.
   - Unified `history_jump_to` rolling back multiple commands cleanly across 4 distinct `1280×760` PNG captures.

## Verification
- `python D:\autostack\age-examples-p16a\examples\2d\verify_p16a.py --auto-ui d:\autostack\auto-ui` → `multi_sel=4, tabs=2 (active=main), history=1/2, PNGs=4 (distinct=4)`, `ALL GATES PASSED`
- Visually inspected all 4 `1280×760` PNGs via `read_file`.
