# Plan 137: Wave P15-B — Real LSP/DAP Protocol & AGE Studio 8.5 Script IDE

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-137`)
> **Engine Deps**: `auto-lang` (`PLAN-1387`, `PLAN-1388`), `auto-ui` (`PLAN-267`)

## Goals
1. Create `examples/2d/p15b_script3_lsp_dap/` containing Script 3.0 debuggable script `scripts/patrol_debug.at` (0-arg `debug_patrol()`) and intentional error fixture `scripts/broken_sample.at`.
2. Add `examples/2d/verify_p15b.py` verifying:
   - Real subprocess `age-2d-studio.exe --lsp` Content-Length JSON-RPC 2.0 session (`initialize`, `didOpen`, `completion`, `hover`, error `didChange`, `shutdown`, `exit`).
   - Real subprocess `age-2d-studio.exe --dap` AutoVM `PausedRun` session (`initialize`, `launch`, `setBreakpoints`, `configurationDone`, `stopped`, `threads`, `stackTrace`, `scopes`, `variables` Locals + Script3 State, `next`, `continue` -> `terminated`, `disconnect`).
   - Headless AGE Studio 8.5 `ScriptIde` authoring & debugging flow with 4 distinct `1280x760` PNG captures checked across all 5 dock regions.

## Verification
- `python D:\autostack\age-examples-p15b\examples\2d\verify_p15b.py --auto-ui d:\autostack\auto-ui` → `--lsp` OK, `--dap` OK, Studio 8.5 `studio_ide=True, dap_line=5, stack=1, PNGs=4 (distinct=4)`, `ALL GATES PASSED`
- Visually inspected all 4 `1280x760` PNGs via `read_file`.
