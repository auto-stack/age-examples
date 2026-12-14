# PLAN-103: Phase 4A (`W2D-16`) — Pure AutoLang (`.at`) Zero-Rust-Runner 2D RPG Demo

> **Owner**: `age-examples` (`examples/2d/autolang_scripted_rpg_2d`, `examples/2d/verify_w2d_16.py`)  
> **Phase / Design**: Phase 4A (`W2D-16`), paired with `auto-ui` `PLAN-241`  
> **Worktree**: `D:\autostack\age-examples-w2d16` (`branch: plan-103-w2d16`)  
> **Status**: `COMPLETED`
> **Verification**: `verify_w2d_16.py --skip-chains` passed cleanly (`scripted_rpg.pck` 9 entries, isolated `--pck` boot: `script_module_count == 2`, `script_entry_count == 8`, `script_ticks == 35`, `script_commands_executed == 2`, `score == 10.0`, `on_hud_score == 110.0`, all 3 PNGs visually verified via `read_file`).

---

## 1. Objectives

1. **Pure-`.at` Demo (`examples/2d/autolang_scripted_rpg_2d/`)**:
   - Zero game-specific Rust runner — driven entirely by `.at` scripts (`scripts/rules.at`, `scripts/main.at`) + `tileset.json` + `map.json` + `project.json` + `studio_script.json` + `actions.json`.
   - Demonstrates `AutoScript2dHost`: `on_ready`, `on_update_dx`/`on_update_dy`, `on_sensor_enter` (rune unlocks shrine state & updates GPU RichText banner), `on_npc_patrol_x`/`on_npc_patrol_y` (orbital spirit patrol), `on_interact` (chest tile mutates from closed gold chest `4` to opened chest `5` + spark particle burst + `+10` score + `"script_scored"` signal), and `on_hud_score`.
   - Packed into `scripted_rpg.pck` via `age-2d-studio.exe` and launched strictly from an empty isolated directory via `age-2d-window.exe --pck`.
2. **Grand Gate (`examples/2d/verify_w2d_16.py`)**:
   - Studio pack + isolated `.pck` execution + telemetry assertions + 3 distinct non-blank PNG captures visually inspected via `read_file`.

## 2. Acceptance Checklist

- [x] `verify_w2d_16.py` passes cleanly (`vfs_source_kind == "pck"`, `script_loaded == true`, `script_module_count == 2`, `script_entry_count >= 7`, `script_ticks >= 25`, `script_commands_executed >= 2`, `script_state["state0"] >= 1.0`, `script_state["score"] >= 10.0`).
- [x] All 3 PNGs visually verified via `read_file`.
- [x] `PLAN-103` archived & merged `--no-ff` to `master`, worktree cleaned up.
