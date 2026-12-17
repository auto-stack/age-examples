# Plan 140: Wave P16-B — Studio 9.0 AutoTile 3×3 Live Preview, Asset Thumbnail Cache & Incremental Hot-Reload

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-140`)
> **Engine Deps**: `auto-ui` (`PLAN-268`)

## Goals
1. Create `examples/2d/p16b_studio9_autotile_thumbs_hotreload/` featuring a complete 16-rule Cardinal4 `terrain_sets` AutoTile atlas, multiple PNG assets (`terrain_autotile.png`, `prop_crystal.png`, `hero_banner.png`), and `scripts/hot_demo.at`.
2. Add `examples/2d/verify_p16b.py` verifying:
   - `preview_auto_tile_brush` non-mutating 3×3 ghost preview (`autotile_preview_count >= 3`) -> `paint_auto_tile_brush` stamping.
   - `AssetThumbnailCache` cold scan (`thumbnail_cache_misses >= 5`) followed by warm cache pass (`thumbnail_cache_hits >= 5`) + `Assets` 4×4 color mosaic gallery.
   - `save_script_file` -> `hot_reload_check` incremental SHA-256 reload (`hot_reload_count >= 1`, `hot_reloaded_scripts` contains `scripts/hot_demo.at`, `lsp_diag_count == 0`, open `doc_tab_count == 2` preserved).
   - 4 visually distinct `1280×760` PNG screenshots inspected via `read_file`.

## Verification Outcome
- `python D:\autostack\age-examples-p16b\examples\2d\verify_p16b.py --auto-ui d:\autostack\auto-ui`:
  - `preview=6, thumbs=7 (hits=13, misses=8), hot_reloads=1, tabs=2, PNGs=4 (distinct=4)` -> `ALL GATES PASSED`.
- Visually inspected all 4 screenshots via `read_file`.
