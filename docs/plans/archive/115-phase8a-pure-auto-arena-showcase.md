# Plan 115: Phase 8A Pure-Auto Arena Showcase (`examples/2d/p8a_pure_auto_arena/`)

- **Engine Dependency**: `auto-ui` `PLAN-255` (`e4da158c`) — Scripting 3.0 (`script_kv`, `SceneTree2D` commands, `physics_raycast`, `cam_shake`, `{kv.*}` templates, `sandbox_scripts`).
- **Target Repo**: `age-examples` (`examples/2d/p8a_pure_auto_arena/`, `examples/2d/verify_p8a.py`)

## Deliverables
1. Brand-new non-farming Pure-Auto game demo `examples/2d/p8a_pure_auto_arena/`:
   - `project.json` (`age.game2d/2`, `sandbox_scripts: true`, `initial_kv`, `save_dir: "saves"`, `ui_tree_file: "ui/arena_hud.json"`, zero Rust logic).
   - `assets/arena_atlas.png` + `tileset.json` + `arena.tilemap.json` (dungeon floor/walls/runic tiles + Explorer, Relic, Laser Beacon, Void Sentinel).
   - `ui/arena_hud.json` (live `{kv.hp}`, `{kv.score}`, `{kv.phase}`, `{kv.ray.laser.hit}` labels + interactive action buttons).
   - `scripts/arena_ctrl.at` (Pure AutoLang driving `kv_set`/`kv_add`/`kv_save`/`kv_load`, `node_spawn`/`node_move`/`node_set_pos`/`node_set_rot`/`node_set_modulate`/`node_tween`/`node_free`, `physics_raycast`, `cam_shake`, and an explicit `DivByZero` sandbox fault button).
2. `examples/2d/verify_p8a.py`:
   - Packages `.pck` via `age-2d-studio.exe export_pck`, asserts zero `.rs`/`Cargo.toml`/`.exe` entries.
   - Runs `age-2d-window.exe --pck`, captures 4x 1280x720 PNGs (initial arena, raycast/tween/shake state, relic free + kv reset/reload, sandbox error HUD), verifies distinct hashes, and chains `verify_p7c.py --skip-chains`.
3. Visual inspection of all 4 captured PNGs via `read_file`.

## Verification Results (Completed)
- `verify_p8a.py --auto-ui d:\autostack\auto-ui`: **ALL GATES PASSED** (`kv.score=25`, `ray.laser.x=11.00`, `script_error_count=1`, 4x 1280x720 distinct PNGs, plus chained `verify_p7c.py --skip-chains`).
- Visual inspection of all 4 PNGs (`p8a_01_arena_ready.png` .. `p8a_04_sandbox_caught.png`) via `read_file` verified clean top/bottom HUD layout, rotated beacon + tinted/tweened sentinel, KV restore, and non-overlapping Sandbox error banner.
