# Plan 112: WindRest Haven Wave P7-A — Visual Icons, Grid Farming, Real Audio, Weather, Atomic Disk Save & Fade Warps

- **Wave**: `P7-A` (First gameplay wave of Phase 7 on `auto-ui` `PLAN-254` runtime)
- **Target Repo**: `age-examples` (`games/windrest-haven/`, `examples/2d/verify_p7a.py`)
- **Zero-Rust Constraint**: 100% Pure AutoLang `.at` scripts + JSON data + `.pck` booted on generic `age-2d-window.exe`.

## Checklist
1. `tools/sync_auto_zones.py`:
   - Configure `save_dir: "saves"` and `sound_assets` pointing to existing WAVs in `assets/audio/`.
   - Wire 4-dir (`idle/walk: south/north/east`) + action (`action_hoe/plant/water/harvest`) `anim_clips`.
   - Define `item_icons` for all tools, seeds, crops, ranch, artisan, fish, mineral items; add tools + seeds to `items` and `initial_inventory`.
   - Define `crop_defs` (`rice`, `tea`, `radish`, `berry`) & dynamic `initial_plots` from `world_maps.json` (removing static baked farm crop props).
   - Define step-on door/road `warps` across `farm <-> cottage`, `farm <-> qingxi_town`, `qingxi_town <-> shop_interior`, `qingxi_town <-> spirit_cave`.
2. `ui/windrest_hud.json`:
   - Live template `zone_lbl` and `stats_lbl` (`{gold}`, `{day}`, `{weather}`, `{clock}`, `{ship_value}`, `{buff_spd}`).
   - Bottom centered 1–9 icon `ItemSlot` hotbar (`hotbar_0..8`), plus toggleable 27-slot `panel_backpack` (`bag_0..26`) and farming/shipping/rain action buttons.
3. `scripts/*.at`:
   - Wire hotbar clicks (`hot_0..8`), bag toggle (`key_bag`), grid farming actions (`act_hoe`, `act_plant`, `act_water`, `act_harvest`, `act_ship`, `act_rain`), and real disk `save_game`/`load_game`.
4. Verification Gate (`examples/2d/verify_p7a.py`):
   - `sync_auto_zones.py --check`, zero-Rust `.pck` export & isolated `age-2d-window.exe --pck`.
   - Verify grid hoe/plant/water -> rain auto-water & crop growth -> harvest -> shipping bin overnight payout -> bottom 1–9 hotbar + 27-slot backpack icons -> real atomic disk save file -> step-on fade warp.
   - Capture 6 screenshots (`p7a_01..06.png`) and inspect all 6 visually via `read_file`.
## Verification Outcome
- `verify_p7a.py`: **PASS** (`plots=12, harvested=1, gold=295, weather=Rain, sounds=10, floats=10, map=cottage`, atomic disk save file verified in `saves/auto_slot1.save.json`, 6 distinct PNGs visually inspected via `read_file`).
- Chained `verify_w2d_25.py --skip-chains`: **PASS**.
