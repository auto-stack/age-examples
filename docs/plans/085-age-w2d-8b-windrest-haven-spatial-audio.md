---
id: 085
title: "AGE W2D-8B: WindRest Haven Spatial 2D Audio & Spirit Cave Reverb"
status: in_progress
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-085 — AGE W2D-8B WindRest Haven Spatial Audio & Cave Reverb

## Scope
1. `games/windrest-haven/runner/src/world.rs`:
   - Expose `zone_bus_effect(&self) -> BusEffectPreset` (`CaveReverb` in `spirit_cave`, `Dry` elsewhere), `audio_listener(&self) -> AudioListener2d`, `collect_spatial_emitters(&self) -> Vec<AudioStreamPlayer2d>`, and positional event coordinates `spatial_event_pos(&self, ev: &AudioEvent) -> Option<([f32; 2], AudioBus)>`.
   - Add 4 unit tests verifying `zone_bus_effect`, `collect_spatial_emitters`, directional panning/attenuation across left/right emitters, and Spirit Cave reverb routing (`49/49` tests, 0 warnings).
2. `games/windrest-haven/runner/src/main.rs`:
   - Sync `AudioEngine::set_bus_effect` on zone changes and route world-positioned SFX (`Footstep`, `Plant`, `Water`, `Harvest`, `AttackSwing`, `OreMined`, `EnemyDefeated`, `TalkLine`) through `play_sfx_spatial`.
3. `examples/2d/verify_w2d_8b.py`:
   - Verify `>= 49 passed; 0 failed`, zero-warning `--release` build (honoring `CARGO_TARGET_DIR`), and chain `verify_w2d_8a.py --skip-7b` + `verify_w2d_7b.py --skip-chains`.
