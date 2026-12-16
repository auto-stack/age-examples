# Plan 116: Phase 8B WindRest Haven UI 2.0, Live Minimap & Unified Y-Sort

- **Engine Dependency**: `auto-ui` `PLAN-255` (`3ca77420`) — UI 2.0 controls, Drag & Drop, Tooltip, Scaled/Clipped RichText, Unified Y-Sort, Live SubViewport Minimap.
- **Target Repo**: `age-examples` (`games/windrest-haven/`, `examples/2d/verify_p8b.py`)

## Deliverables
1. Upgrade `games/windrest-haven/`:
   - `tools/sync_auto_zones.py` + `project.json`: enable live corner `minimap` (`[1072, 62, 194, 134]`), `sandbox_scripts: true`, `initial_kv`.
   - `ui/windrest_hud.json`: compact top bar with `Opts[O]`, new `panel_settings` modal with `TabContainer` ("Settings" + "Almanac"), `Slider` (`sl_bgm`), `CheckBox` (`chk_minimap`), `LineEdit` (`le_farm_name`), `ScrollContainer` (`almanac_scroll`, `font_scale: 0.85`).
   - `scripts/ui_ctrl.at`: route `key_settings` & `toggle_minimap` via Pure AutoLang.
2. `examples/2d/verify_p8b.py`:
   - Verifies `sync_auto_zones.py --check`, packs Zero-Rust `WindRestHavenAuto.pck`, captures 5x 1280x720 PNGs (`p8b_01_live_minimap.png`, `p8b_02_settings_controls.png`, `p8b_03_almanac_scrolled.png`, `p8b_04_backpack_drag_tooltip.png`, `p8b_05_minimap_toggled_off.png`), asserts `minimap_rendered`, `ui_drag_swaps >= 1`, `unified_ysort_items >= 1`, chains `verify_p8a.py --skip-chains` & `verify_p7c.py --skip-chains`.
3. Visual inspection of all 5 PNGs via `read_file`.

## Verification Results (Completed)
- `verify_p8b.py --auto-ui d:\autostack\auto-ui`: **ALL GATES PASSED** (`ui_drag_swaps=1`, `unified_ysort_items=9`, 5x 1280x720 distinct PNGs + chained `verify_p8a.py --skip-chains` & `verify_p7c.py --skip-chains`).
- Visual inspection of all 5 PNGs (`p8b_01`..`p8b_05`) via `read_file` verified live corner minimap, `[O]` Settings & Almanac modal (`TabContainer`, `Slider`, `CheckBox`, `LineEdit`, clipped `ScrollContainer`), single-line tooltip (`Iron Hoe x1`), single-line backpack action buttons, and Pure-Auto minimap toggle OFF.
