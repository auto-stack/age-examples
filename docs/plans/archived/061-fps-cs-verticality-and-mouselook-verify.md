# Plan 061: Arena FPS Bot — Vertical Perches & CS Mouse-Look Verification

- **Status**: Completed (Archived)
- **Scope**: `tools/fps_arena_builder.py`, `showcases/ai-3d-games/arena_fps_bot/stages/{foundry_overpass,orbital_citadel}/main.at`, `tools/verify_f2_fps_playable.py`, `showcases/ai-3d-games/arena_fps_bot/arena-fps-bot.exe`
- **Companion Plan**: `auto-ui/docs/plans/archive/203-fps-mouselook-and-cs-tactical-expansion.md`

## Goals
1. Elevate flank/sniper bots onto high-ground catwalks/perches in Stage 2 (`foundry_overpass`) and Stage 3 (`orbital_citadel`) via `tools/fps_arena_builder.py` while keeping Stage 1 `src/main.at` 100% untouched for Wave 2 gate parity.
2. Extend `tools/verify_f2_fps_playable.py` to assert non-trivial horizontal yaw span, vertical pitch span (up/down aiming at elevated perches), AWP scope zoom activation, CS crouching, multi-weapon switching, HE grenade usage, and >= 60 FPS across Stage 1 (AV & AC), Stage 2 AV, and Stage 3 AV.
3. Rebuild and ship updated `arena-fps-bot.exe` and verify `verify_wave2_gate.py --controls` passes with 0 channel diff on `fps-*`.

## Verification Outcomes
- `verify_f2_fps_playable.py`:
  - `combat_stage1`: kills=4, hp=100, shield=100, `yaw=65.7°`, `pitch=45.4°`, `10.91ms`.
  - `Stage 1 AV PASS`: waves=3/3, kills=9, headshots=8, acc=100.0%, `yaw=86.6°`, `pitch=45.5°`, 9.6s (`10.42ms`).
  - `Stage 1 AC PASS`: waves=3/3, kills=9, headshots=8, acc=100.0%, `yaw=86.6°`, `pitch=45.5°`, 9.6s (`1.07ms`).
  - `Stage 2 AV PASS`: waves=4/4, kills=12, headshots=9, acc=100.0%, `yaw=99.8°`, `pitch=45.9°`, 11.4s (`7.04ms`).
  - `Stage 3 AV PASS`: waves=5/5, kills=15, headshots=11, acc=100.0%, `yaw=129.9°`, `pitch=58.7°`, 18.9s (`6.97ms`).
- `verify_wave2_gate.py --controls` paired `fps-*` states: `(0, 0)` pixel/channel diff across AV vs AC vs A2R.
