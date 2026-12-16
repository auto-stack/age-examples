# Skyline Spire (`p9a_pure_auto_platformer`)

100% Zero-Rust Pure-Auto side-scrolling platformer built on AGE 2D Phase 9 Runtime 3.5:
- `CharacterBody2d` (`motion_mode: "grounded"`) + jump & ledge platforming
- `timer_start` -> `on_timer` hook
- `area_spawn` -> `on_area_enter` crystal & goal zone triggers
- `node_spawn` + `node_vel` wall-colliding dart projectiles -> `SignalBus2D` -> `on_signal`
- Dynamic `light_spawn` / `light_move`, `particles_burst`, `audio_bus_vol`, `play_sfx_at`
- Live EN/ZH `{tr.*}` i18n HUD switching (`set_locale`)
