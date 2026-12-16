# Plan 111: W2D-26 — Zero-Rust Pure-Auto 《风栖桃源》 & Grand Gate (`verify_w2d_25.py`)

- **Wave**: `W2D-26`
- **Design Doc**: `auto-ui/docs/design/autographics/age-2d-phase6-pure-auto-windrest-design.md`
- **Target Repo**: `age-examples` (`games/windrest-haven/`, `examples/2d/`)

## Scope & Checklist
1. `games/windrest-haven/tools/sync_auto_zones.py`:
   - Convert all 7 zones from `assets/world_maps.json` into `zones/<zone>.tilemap.json` (`tileset: "assets/terrain.tileset.json"`).
   - Generate `project.json` (`age.game2d/2`, `1280x720`, `canvas_items`/`keep`, `extra_atlases`, 7 `zones` with HD props/lights/ambient/bgm_layer, `layered_bgm`, full `items`/`item_categories`, `animal_defs`/`livestock`, `artisan_stations`, `cooking_recipes`, `festivals`, `initial_inventory`, `ui_tree_file: "ui/windrest_hud.json"`, `auto_scripts.node_scripts`).
2. Pure AutoLang Logic (`games/windrest-haven/scripts/*.at`, 0 lines of Rust):
   - `scripts/world_ctrl.at`
   - `scripts/ranch_ctrl.at`
   - `scripts/festival_ctrl.at`
   - `scripts/ui_ctrl.at`
3. Adaptive HUD Layout (`games/windrest-haven/ui/windrest_hud.json`):
   - Cedarwood top HUD bar + bottom banner + 4 centered toggleable modal panels (`panel_world_map`, `panel_ranch`, `panel_cooking`, `panel_festival`).
4. Launchers & Documentation:
   - Update `games/windrest-haven/launch.cmd` to boot `age-2d-window.exe --pck WindRestHavenAuto.pck --window` (fallback `--project . --window`).
   - Add `games/windrest-haven/launch_legacy_rust.cmd` preserving `WindRestHaven.exe` for legacy gates.
   - Update `games/windrest-haven/README.md`.
5. Grand Gate (`examples/2d/verify_w2d_25.py`):
   - Pack zero-Rust `WindRestHavenAuto.pck` (assert 0 `.rs`/`Cargo.toml` entries, >= 4 `.at` entries).
   - Boot ONLY generic `age-2d-window.exe --pck WindRestHavenAuto.pck` in an empty isolated temp dir.
   - Verify 7-scene pure-Auto cozy-RPG loop, capture & visually inspect all 6 `w2d25_*.png` screenshots, chain `verify_w2d_23.py` and `verify_w2d_22.py`.

## Final Verification Results
- `python examples/2d/verify_w2d_25.py`: **ALL W2D-26 PURE-AUTO GATES PASSED** (`WindRestHavenAuto.pck` 5.39 MiB, 45 verified VFS entries, 0 Rust/EXE entries, `zones=7/7`, `cmds=152`, `animals=3`, `artisan=2`, `cooked=1`, `fair=105 First`, `gold=1295`, `save_verified=true`, `stretch_letterboxed=true`).
- Chained `verify_w2d_23.py --skip-chains` and `verify_w2d_22.py --skip-chains`: **PASS**.
- All 6 `w2d25_*.png` screenshots visually inspected via `read_file` with single-line crisp HUD labels and clean `1600x720` `Keep` pillarbox.

