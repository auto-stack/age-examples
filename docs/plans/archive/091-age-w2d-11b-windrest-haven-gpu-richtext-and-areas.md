# PLAN-091: AGE Wave 2D-11B Flagship WindRest Haven — Dynamic GPU RichText & PhysicsArea2d Zones

> **Owner**: `age-examples` (`games/windrest-haven/runner`, `examples/2d/verify_w2d_11b.py`)  
> **Depends On**: `auto-ui` `PLAN-234` (`W2D-11`), `age-examples` `PLAN-090` (`W2D-11A`)  
> **Worktree**: `D:\autostack\age-examples-w2d11b` (`branch: plan-091-w2d11b`)  
> **Status**: `DONE` (verified & archived)

---

## 1. Objectives

Upgrade 《风栖桃源》（WindRest Haven）to real W2D-11 capabilities:
1. **`PhysicsArea2d` Zone Fields (`world.rs`)**:
   - Register `PhysicsArea2dSpec` zones inside `build_zone_physics`:
     - `spirit_cave`: cavern `PhysicsArea2dSpec` (`audio_bus_override: Some("CaveReverb")`, `linear_damp_override: Some(0.20)`).
     - `farm`: creek / pond bank `PhysicsArea2dSpec` (`audio_bus_override: Some("WaterDamp")`, `linear_damp_override: Some(0.45)`).
   - Update `World::step` to query `evaluate_space_at` & `step_area_overlaps`, storing `active_area_bus`, `active_area_damp`, and `area_overlap_events`, and applying subtle creek wading damping (`1.0 / (1.0 + active_area_damp)`).
2. **`I18nTable::tr_n` & Live Harvest Feedback (`world.rs`)**:
   - Add `harvest.crop_one` / `harvest.crop_other` localization keys (`zh_CN` & `en`), populate `pub last_harvest_notice: String` via `self.i18n.tr_n(...)` when harvesting crops (0 dead-code warnings!).
3. **Real GPU CJK+EN `DynamicTextRenderer` Dialogue (`render.rs` & `main.rs`)**:
   - Replace the static `dialogue_line_{n}` bitmap sprite inside `render.rs` with live wrapped GPU CJK+English BBCode rendering using `DynamicTextRenderer::load_default_with_cjk` + `layout_rich_text`, complete with outline & drop shadow + locale/audio-bus HUD tag.
   - Add optional `locale` field to `CaptureShot` in `main.rs` so headless capture renders crisp `zh_CN` & `en` live dialogue frames directly to PNGs.
4. **Tests & Grand Gate (`>= 57/57`, 0 warnings)**:
   - Add 4+ unit tests in `world.rs`, build `--release` with 0 warnings, create `examples/2d/verify_w2d_11b.py` (chaining `11a` + WindRest Haven tests/build + dialogue PNG verification), inspect PNGs via `read_file`, and sync `WindRestHaven.exe`.

---

## 2. Acceptance Checklist

- [x] `windrest-haven-runner` `cargo test` passes **57/57** tests with **0 warnings**.
- [x] `windrest-haven-runner` `cargo build --jobs 2 --release` builds with **0 warnings**.
- [x] `verify_w2d_11b.py` passes (`57/57` + zero-warning `--release` + 3 unique live GPU captures: `windrest_dialogue_zh.png`, `windrest_dialogue_en.png`, `windrest_cave_reverb.png`), all 3 PNGs visually verified via `read_file`.
- [x] `WindRestHaven.exe` refreshed; Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, worktree removed.
