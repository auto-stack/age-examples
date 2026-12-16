# Plan 114: WindRest Haven Wave P7-C — Fishing Mini-Game & Spirit Cave Combat

- **Wave**: `P7-C` (Final Phase 7 gameplay wave; `P7-B` merged at `5982e92`)
- **Target Repo**: `age-examples` (`games/windrest-haven/`, `examples/2d/verify_p7c.py`)
- **Zero-Rust Constraint**: 100% Pure AutoLang `.at` scripts + JSON data + `.pck` booted on generic `age-2d-window.exe`.

## Checklist
1. `tools/sync_auto_zones.py`:
   - Configure Spirit Cave `enemies` (`cave_slime_1`, `cave_slime_2` on Floor 1; `cave_bat_1`, `cave_slime_3` on Floor 2) using `props.png` monster sprites with crystal/gold drops.
   - Register `scripts/adventure_ctrl.at` in `auto_scripts.node_scripts`.
2. `scripts/adventure_ctrl.at` & `ui/windrest_hud.json`:
   - Pure AutoLang handlers for `[G]` `key_fish` (`fish_cast|river_crucian`), `fish_reel_on`/`fish_reel_off`, `[X]` `key_attack` (`melee_swing|35|2.8`), `[L]` `key_descend` (`mine_descend`), and `[Esc]` fishing cancel.
   - Update `bottom_bar` control legend with `G Fish · X Attack · L Floor`.
3. Verification Gate (`examples/2d/verify_p7c.py`):
   - `sync_auto_zones.py --check`, Zero-Rust `.pck` export & isolated `age-2d-window.exe --pck`.
   - Verify creek fishing cast -> tension bar reeling -> fish catch (`fish_caught_count >= 1`, `river_crucian` in inventory).
   - Verify Spirit Cave combat hit-flash + HP bar -> defeat + magnet `LootDrop2d` pickup (`enemies_defeated >= 1`, `loot_collected_count >= 1`) -> `mine_descend` to Floor 2 (`mine_floor == 2`).
   - Capture 5 screenshots (`p7c_01..05.png`) and visually inspect ALL 5 via `read_file`.
## Verification Outcome
- `verify_p7c.py`: **PASS** (`fish=1, enemies=1, loot=1, floor=2, gold=275`, `river_crucian` & `earth_crystal` collected, 5 distinct 1280x720 PNGs visually verified via `read_file`).
- Chained `verify_p7b.py --skip-chains`, `verify_p7a.py --skip-chains`, `verify_w2d_25.py --skip-chains`: **ALL PASS**.
