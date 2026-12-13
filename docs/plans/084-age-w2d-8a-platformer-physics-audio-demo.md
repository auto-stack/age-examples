---
id: 084
title: "AGE W2D-8A: Side-Scrolling Platformer Physics & Spatial Audio Showcase"
status: in_progress
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-084 — AGE W2D-8A Platformer Physics & Spatial 2D Audio Demo

## Scope
1. `examples/2d/platformer_physics_audio_2d/`:
   - `tools/gen_platformer_assets.py` generating `tiles.png`, `tileset.json`, and `map.json`.
   - `project.json` exercising `PlatformerConfig`, `solid_boxes`, `one_way_platforms`, ascending/descending `slopes`, horizontal `moving_platforms`, and spatial `audio_emitters` (left bell, right cave waterfall on `CaveReverb`).
   - `actions.json` stepping slope climb (`frame_slope_climb.png`), one-way jump + landing (`frame_oneway_jump.png`), moving ferry ride + left/right spatial audio triggers (`frame_moving_platform.png`).
2. `examples/2d/verify_w2d_8a.py`:
   - Runs headless `age-2d-window` and verifies `platformer_on_floor`, `platformer_on_slope`, `platformer_carried_by`, opposite pan signs across spatial emitters, and 3 distinct non-blank PNGs (visually inspected).
   - Chains `verify_w2d_7b.py` unless `--skip-7b` is set.
