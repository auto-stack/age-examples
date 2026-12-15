# PLAN-107: Phase 5 P0 (`W2D-20`) — Zero-Rust UI + RPG Flagship Demo & Isolated `.pck` Gate

> **Owner**: `age-examples` (`examples/2d/autolang_scripting2_ui_rpg/` + `examples/2d/verify_w2d_20.py`)  
> **Phase / Design**: Phase 5 P0 (`W2D-20`), governed by `auto-ui/docs/design/autographics/age-2d-phase5-p0-scripting-ui-design.md` & `PLAN-245`  
> **Worktree**: `D:\autostack\age-examples-w2d20` (`branch: plan-107-w2d20`)  
> **Status**: `COMPLETED`

---

## 1. Objectives

1. **Zero-Rust Playable Boss-Encounter UI + RPG Demo (`examples/2d/autolang_scripting2_ui_rpg/`)**:
   - `project.json` (`age.game2d/2`), `tileset.json`, `map.json`, `atlas.png`, `ui/hud.json` (`UiTree2d` + `cozy_wood`), `scripts/controller.at` (`on_node_ready`, `on_ui_cmd`, `on_sig_cmd` with `(ctx str) str`), `studio_script.json`, `actions.json`, `README.md`.
   - Zero project-specific Rust code: runs natively under `age-2d-window.exe --pck`.
2. **End-to-End Verification & Visual Audit (`examples/2d/verify_w2d_20.py`)**:
   - **Check 1**: Pack `autolang_scripting2_ui_rpg` into `scripting2_rpg.pck` via `age-2d-studio.exe`, boot ONLY `.pck` in an empty isolated dir via `age-2d-window.exe --pck`, verify `@export` HP transitions, `ProgressBar` & `Label` updates, `boss_defeated` signal cascade, tile mutation, SFX recording, and capture `w2d20_start_1280.png`, `w2d20_combat_ui_1280.png`, `w2d20_victory_800x480.png`.
   - **Check 2**: Modify `scripts/controller.at` on a temp copy and run `age-2d-window.exe --project`, confirming instant zero-Rust `.at` iteration (`gold == 75`, `Modded Victory (+75g)`).
   - Optionally chains `verify_w2d_19.py --skip-chains`.

## 2. Acceptance Checklist

- [x] `verify_w2d_20.py` passes (`Check 1` isolated `.pck`: `cmds=29`, `gold=50`, `sfx=['sword_hit', 'potion_sip', 'sword_hit', 'sword_hit', 'victory_fanfare']`; `Check 2` zero-Rust `.at` edit: `gold=75`, `Modded Victory (+75g)`).
- [x] All 3 captured PNGs pass `read_file` visual inspection (crisp borders, single-line text, no clipping/overlap at `1280x720` and `800x480`).
- [x] Archived & merged `--no-ff` onto `master`, worktree cleaned up.
