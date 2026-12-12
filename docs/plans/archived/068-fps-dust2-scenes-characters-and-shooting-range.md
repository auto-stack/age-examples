# Plan 068: Dust2 Maps, CT/T Characters & CS Shooting Range

- **Status**: Completed (Archived)
- **Worktree**: `D:\autostack\age-examples\.worktree\plan-068` (`plan-068`)
- **Paired Plan**: `auto-ui` `PLAN-209`

## Scope
1. Extend `tools/fps_arena_builder.py` with CC0 procedural PBR GLBs (`ct-police.glb`, `terrorist.glb`, `terrorist-heavy.glb`, `weapon-rifle.glb`, `weapon-awp.glb`, `weapon-deagle.glb`, `weapon-knife.glb`, `he-grenade.glb`, `range-target-static.glb`, `range-target-moving.glb`, `dust2-long-a.glb`, `dust2-b-tunnels.glb`, `dust2-citadel.glb`, `shooting-range.glb`) and CC0 WAV SFX (`grenade-boom.wav`, `knife-slash.wav`, `weapon-drop.wav`).
2. Emit 4 CS stages (`dust2_long_a` default, `shooting_range`, `dust2_b_tunnels`, `dust2_citadel`) while keeping `src/main.at` and `src/resources.at` 100% untouched for Wave 2 gate parity.
3. Update `game.json`, `showcase.json` (CC0 SHA-256 hashes), `arena-fps-bot.exe`, and `tools/verify_f2_fps_playable.py`, then verify all 4 stages (>= 60 FPS), visual screenshots, and Wave 2 parity.

## Verification Outcomes
- `python tools/fps_arena_builder.py --emit-scene` (using Blender 5.3.1 headless at `E:\soft\Blender 5.3\blender.exe`): generated 11 Blender PBR GLBs + 2 skinned Terrorist GLBs + 3 CC0 WAVs, 4 stages (`dust2_long_a`, `shooting_range`, `dust2_b_tunnels`, `dust2_citadel`), and 31 CC0 entries in `showcase.json`.
- `python tools/verify_f2_fps_playable.py --out artifacts/f2_verify`: exited 0 across all 4 stages + `range_stage2_preview` (all >= 60 FPS: avg_ms 1.71ms–14.45ms; `static=6 moving=6 streak=12 drop=1 pick=1 reload=1`).
- `git diff --stat showcases/ai-3d-games/arena_fps_bot/src`: empty (0 lines changed).
- `verify_game_assets()`: `PASS`.
- `verify_wave2_gate.py --controls`: all Wave 2 cases (`raycast-pick`, `vehicle-drive`, `skin-blend`, `fps-*`, `rally-*`, `negative/*`) passed; `verify_wave1_gate` stopped on pre-existing `2d: example.json missing`.
