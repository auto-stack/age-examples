---
id: 087
title: "AGE W2D-9B: WindRest Haven Bilingual RichText/I18n Dialogue & RVO NPC Crowd Avoidance"
status: in_progress
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-087 — AGE W2D-9B WindRest Haven Bilingual RichText/I18n & RVO NPCs

## Scope
1. `games/windrest-haven/runner/src/world.rs`:
   - Add `pub i18n: I18nTable` (`zh_CN` & `en` UI/dialogue entries + `toggle_locale()`, `tr()`), `pub dialogue_rich_text: RichTextLabelState` (BBCode dialogue typewriter driven on `interact()` / `step(dt)`), and `pub fn town_plaza_nav_region(&self) -> NavigationRegion2d` + `pub fn step_npc_crowd_avoidance(&mut self, dt: f32)` using `RvoCrowd2d`.
   - Add 4 unit tests covering `I18nTable` locale switching (`zh_CN`/`en`), BBCode `RichTextLabelState` typewriter pacing, polygon `NavigationRegion2d` shortest path around Qingxi Town obstacles, and `RvoCrowd2d` pairwise non-overlap across NPCs (`53/53`, 0 warnings).
2. `games/windrest-haven/runner/src/main.rs`:
   - Bind `F7` to `self.world.toggle_locale()` and log active locale.
3. `examples/2d/verify_w2d_9b.py`:
   - Checks `>= 53 passed; 0 failed`, zero-warning `--release` build (honoring `CARGO_TARGET_DIR`), and chains `verify_w2d_9a.py --skip-8b` + `verify_w2d_8b.py --skip-chains`.
