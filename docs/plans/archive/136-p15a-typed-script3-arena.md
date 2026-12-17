# Plan 136: Wave P15-A — Typed Script 3.0 Arena (`age2d.script3`)

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-136`)
> **Engine Deps**: `auto-lang` (`PLAN-1387`, `PLAN-1388`), `auto-ui` (`PLAN-267`)

## Goals
1. Create a Zero-Rust, pure AutoLang Typed Script 3.0 interactive arena `examples/2d/p15a_typed_script3_arena/`:
   - Uses `typed_ffi: true` in `project.json` `auto_scripts.node_scripts`.
   - Exercises all 6 Script 3.0 FFI namespaces: `node2d.*`, `vec2.*`, `state.*`, `phys2d.*`, `coro.*`, `fx2d.*`.
   - Proves cross-frame coroutine progression (`coro.set_stage` / `coro.wait_frames` / `coro.is_ready`), raycast/overlap checks (`phys2d.raycast_hit`, `phys2d.raycast_dist`, `phys2d.overlap_circle_count`), particles/camera shake/SFX/flash tint (`fx2d.*`), and `kv_save` / `kv_load` checkpoint persistence of `Script3RuntimeState`.
   - Packs cleanly into a Zero-Rust `.pck` via `age-2d-studio.exe` and runs identically in `age-2d-window.exe --pck`.
2. Add `examples/2d/verify_p15a.py` verifying telemetry (`script3_calls_executed`, `script3_state_keys`, `script3_active_coros`), save/load persistence, Zero-Rust `.pck` manifest, and 4 visually distinct `1280x720` PNG screenshots.

## Verification
- `python D:\autostack\age-examples-p15a\examples\2d\verify_p15a.py --auto-ui d:\autostack\auto-ui` → `calls=94, keys=5, coros=1, pck_calls=72, PNGs=4 (distinct=4)`, `ALL GATES PASSED`
- Visually inspected all 4 PNGs via `read_file`.
