# PLAN-131: Wave P13-B WindRest Haven Commercial Loop, Balance Curves, 1k Cave Sim & 30d Economy Validation

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p13b` (`plan-131`)
- **Depends On**: `PLAN-260` (auto-ui Phase 13 runtime), `PLAN-130` (P13-A)

## Checklist
- [x] Add `games/windrest-haven/data/windrest_economy.csv` and upgrade `games/windrest-haven/tools/sync_auto_zones.py` + regenerate `project.json` & zones (`balance_curves`, `combat_sim_presets`, `economy_sim_presets`).
- [x] Add `run_windrest_econ_30d;` & `run_windrest_cave_sim;` to `games/windrest-haven/scripts/world_ctrl.at`.
- [x] Add `examples/2d/verify_p13b.py` verifying full commercial loop (Farm -> Town Dialogue -> Cave Skill -> 1,000-trial Monte Carlo + 30-day Economy Sim), 4 distinct PNG captures, and chained P7–P13 regression gates; visually inspect all 4 PNGs via `read_file`.
- [x] Archive plan, commit, merge `--no-ff` to `master`, clean up worktree, and re-verify on `master`.

## Verification Record
- `python examples/2d/verify_p13b.py --auto-ui d:\autostack\auto-ui`: `[PASS] Generated 7 Pure-Auto zones + project.json`, `curves=1, trials=1000, win_rate=0.90, econ30d=2190g, alerts=0, PNGs=4 (distinct=4)`, chained `verify_p13a`, `verify_p12b`, `verify_p11b`, `verify_p10b`, `verify_p7c` passed (`14s`).
