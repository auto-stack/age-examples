# PLAN-105: Phase 4C (`W2D-18`) — WindRest Haven Commercial Polish & Single-PCK Release

> **Owner**: `age-examples` (`games/windrest-haven` + `examples/2d`)  
> **Phase / Engine Plan**: Phase 4C (`W2D-18`), paired with `auto-ui` `PLAN-243`  
> **Worktree**: `D:\autostack\age-examples-w2d18` (`branch: plan-105-w2d18`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. **4 Procedural SFX WAVs (`tools/build_audio.py`)**:
   - Synthesize `sfx_fish_cast.wav`, `sfx_fish_catch.wav`, `sfx_gift.wav`, `sfx_ui_move.wav` into `games/windrest-haven/assets/audio/`.
2. **Full Single-PCK `AssetSource` VFS (`auto_vm.rs`, `world/mod.rs`, `render.rs`, `main.rs`)**:
   - Route `.at` script compilation (`AutoVm::compile_from_source`), all atlases/manifests/tilesets/maps (`World::load_from_source` + `World::load_from_pck`), GPU atlas registration (`SceneRenderer::new_from_source`), and WAV/MP3 audio loading (`load_game_audio_from_source`) cleanly through `AssetSource`.
   - Support `--pck <path>`, `--report <json_path>`, `--title`, plus sibling `WindRestHaven.pck` auto-discovery.
3. **Commercial Gameplay & In-Game UI Systems (`world/menus.rs`, `render.rs` / `ui_render.rs`)**:
   - `MenuScreenKind` (`Title`, `SaveSlots`, `InGame`, `Backpack`, `Shop`, `Crafting`, `QuestLog`, `Fishing`) + `UiFocusNav` navigation + 3 atomic Save Slots (`SaveSlotSummary`).
   - Creek fishing mini-game (`start_fishing`, `step_fishing`), NPC gifting & daily reset (`gift_nearest_npc`, 0..=10 hearts), Quest Log progress & reward claiming, plus rich GPU HUD & modal rendering (`1280x720`).
4. **Packager & Isolated Release Gate (`tools/build_pck.py`, `examples/2d/verify_w2d_18.py`)**:
   - Stage only runtime assets (`game.json`, `src/*.at`, `assets/**`) into `WindRestHaven.pck`, boot `WindRestHaven.exe --pck WindRestHaven.pck` in an **empty isolated directory**, capture & visually inspect all 5 `1280x720` PNGs.

## 2. Acceptance Checklist

- [x] `windrest-haven-runner` tests (`-- --test-threads=1`): **81 passed; 0 failed**, 0 warnings.
- [x] Plain `cargo build --release` exits 0 with **0 warnings**; `WindRestHaven.exe` synced.
- [x] `verify_w2d_18.py --skip-chains` passes (`WindRestHaven.pck` 4.62 MiB / 35 verified VFS entries, isolated single-PCK boot + 5 distinct `1280x720` PNGs, `fish=1`, `elder_hearts=1`, `quests=2`, `gold=250`).
- [x] All 5 `1280x720` PNGs visually verified via `read_file`.
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
