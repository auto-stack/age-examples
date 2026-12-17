# Plan 138: Wave P15-C — WindRest Haven Script 3.0 Integration & Full 24-Gate P7–P15 Regression

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-138`)
> **Engine Deps**: `auto-lang` (`PLAN-1387`, `PLAN-1388`), `auto-ui` (`PLAN-267`)

## Goals
1. Add `games/windrest-haven/scripts/lantern_spirit_s3.at` (`typed_ffi: true`) and bind it in `games/windrest-haven/tools/sync_auto_zones.py` + `games/windrest-haven/project.json` under `auto_scripts.node_scripts`:
   - Uses `node2d.*`, `vec2.*`, `state.*`, `phys2d.*`, `coro.*`, `fx2d.*`.
   - Includes a 0-arg `debug_lantern_tick() int` entry point so AGE Studio 8.5 LSP/DAP can inspect, lint, breakpoint-stop, and step-debug WindRest Haven's Script 3.0 module.
   - Supports isolated `p15_lantern_activate` / `p15_lantern_save` / `p15_lantern_load` UI actions without altering existing P7–P14 WindRest gameplay actions.
2. Add `examples/2d/verify_p15c.py` verifying:
   - Studio 8.5 Script IDE + DAP on WindRest `scripts/lantern_spirit_s3.at` + Zero-Rust `out_web/game.pck` export.
   - `age-2d-window.exe --pck out_web/game.pck` runtime execution of Script 3.0 patrol, coroutine transitions, save/load rollback, and `farm_harvest`, plus 4 visually distinct PNG captures (`2 × 1280x760` Studio + `2 × 1280x720` Runtime).
   - Full **24-gate** P7–P15 regression suite (`verify_p15b.py`, `verify_p15a.py`, `verify_p14c..a`, `verify_p13c..a`, `verify_p12c..a`, `verify_p11c..a`, `verify_p10c..a`, `verify_p9c..a`, `verify_p8c..a`, `verify_p7c.py`).

## Verification
- `python D:\autostack\age-examples-p15c\examples\2d\verify_p15c.py --auto-ui d:\autostack\auto-ui` → `lsp_diags=0, dap_line=5, s3_calls=63, s3_keys=4, s3_coros=1, PNGs=4 (distinct=4)`, all 24 chained P7–P15 gates PASSED.
- Visually inspected all 4 PNGs via `read_file`.
