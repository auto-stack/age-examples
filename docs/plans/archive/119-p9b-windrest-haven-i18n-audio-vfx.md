# Plan 119: Wave P9-B WindRest Haven Live EN/ZH i18n, AudioBus Slider & Harvest/Dusk VFX

- **Status**: Done & Archived
- **Branch**: `plan-119` (worktree `D:\autostack\age-examples-p9b`)

## Checklist
1. [x] Added EN/ZH `i18n.tables` to `games/windrest-haven/tools/sync_auto_zones.py` and regenerated `project.json`.
2. [x] Upgraded `games/windrest-haven/ui/windrest_hud.json` with `{tr.*}` live HUD/Settings translations and `btn_lang` EN/ZH toggle button (108px single-line fit verified via PNG inspection).
3. [x] Upgraded `scripts/ui_ctrl.at` (`toggle_locale` + `set_bgm_vol` -> `audio_bus_vol|music|<0..1>`) and `scripts/world_ctrl.at` (harvest `particles_burst` + `play_sfx_at`, dusk `light_spawn` / `light_remove` lanterns).
4. [x] Verified `verify_p9b.py` (`WindRestHavenAuto.pck` zero Rust/Cargo/EXE entries; `bgm=0.35, lights=2, spatial_sfx=2, locale=zh_CN, zone=cottage, PNGs=5 (distinct=5)`; all 5 PNGs visually inspected; chained `verify_p9a`, `verify_p8b`, `verify_p8c` passed).
5. [x] Archived plan, merged `--no-ff` to `master`, cleaned worktree/branch, and re-verified on `master`.
