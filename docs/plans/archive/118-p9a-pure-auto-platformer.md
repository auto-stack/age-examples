# Plan 118: Wave P9-A Pure-Auto Side-Scrolling Platformer ("Skyline Spire")

- **Status**: Done & Archived
- **Branch**: `plan-118` (worktree `D:\autostack\age-examples-p9a`)

## Checklist
1. [x] Built `examples/2d/p9a_pure_auto_platformer/` (*"Skyline Spire"*) 100% in Pure-Auto `.at` + JSON + generated pixel art + synthesized WAV audio (`assets/`, `tileset.json`, `spire.tilemap.json`, `ui/spire_hud.json`, `scripts/spire_ctrl.at`, `project.json`, `tools/build_assets.py`).
2. [x] Exercised Phase 9 engine features: `character_body` (`grounded`), `Jump` + `Move`, `timer_start`, `area_spawn` (crystal pickup + goal flag), `node_spawn` + `node_vel` dart projectile hitting wall -> `proj_hit` bridged through `SignalBus2D` into `on_signal`, `light_spawn` / `light_move`, `particles_burst`, `audio_bus_vol` + `play_sfx_at`, `i18n` EN/ZH toggle (`set_locale` + `{tr.*}`).
3. [x] Verified `verify_p9a.py`:
   - `SkylineSpire.pck` packaged cleanly with zero Rust/Cargo/EXE entries (`vfs_entry_count: 10`).
   - Report verified: `pos=[16.635, 7.6453476]`, `crystals=1`, `dart_hits=1`, `timers=1`, `signals=5`, `bgm=0.40`, `locale=zh_CN`, `PNGs=4 (distinct=4)`.
   - All 4 PNGs (`p9a_01` .. `p9a_04`) visually inspected via `read_file` with clean EN & ZH HUD rendering and zero clipping.
   - Chained `verify_p8c.py --skip-chains` passed (`ALL GATES PASSED`).
4. [x] Archived plan, merged `--no-ff` to `master`, cleaned worktree/branch, and re-verified on `master`.
