# Plan 141: Wave P16-C — WindRest Haven Studio 9.0 Full Productivity & 27-Gate Regression

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-141`)
> **Engine Deps**: `auto-ui` (`PLAN-268`)

## Goals
1. Add `examples/2d/verify_p16c.py` (`--auto-ui`, `--skip-chains`, `--save-shots`) staging `games/windrest-haven` into a temp project without mutating the repo copy.
2. Exercise Studio 9.0 end-to-end on WindRest Haven:
   - Add 3 scene nodes + `scene_marquee_select` + `set_gizmo_snap` + `scene_multi_transform` + `scene_align_selected("distribute_x")`.
   - Create/switch `DocumentTabManager` tabs (`cottage_layout` -> `main`), `history_jump_to(1)`, capture `p16c_01_windrest_studio9_gizmo_tabs`.
   - Scan `AssetThumbnailCache` cold then warm (`thumbnail_count >= 10`, `thumbnail_cache_hits >= 10`), capture `p16c_02_windrest_thumbs_gallery`.
   - Open `scripts/lantern_spirit_s3.at`, edit + save via `save_script_file`, run `hot_reload_check` (`hot_reload_count >= 1`, `lsp_diag_count == 0`, `doc_tab_count == 2`), capture `p16c_03_windrest_hotreload_ide`.
   - Export `out_web/game.pck` (Zero Rust files) and boot `age-2d-window.exe --pck` running `p15_lantern_activate` + `script_step` + `farm_harvest`, capture `p16c_04_windrest_pck_runtime`.
3. Chain all 27 P7–P16 regression gates (`verify_p16b.py` down through `verify_p7c.py`) when `--skip-chains` is omitted.

## Verification Outcome
- `python D:\autostack\age-examples-p16c\examples\2d\verify_p16c.py --auto-ui d:\autostack\auto-ui`:
  - `multi_sel=6, tabs=2, history=1/2, thumbs=65 (hits=129), hot_reloads=1, lsp_diags=0, s3_calls=35, PNGs=4 (distinct=4)`
  - All 27 chained P7–P16 gates (`verify_p16b.py` .. `verify_p7c.py`) -> `[CHAIN PASS]` -> `ALL GATES PASSED`.
- Visually inspected all 4 screenshots via `read_file`.
