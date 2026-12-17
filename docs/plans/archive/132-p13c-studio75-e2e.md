# PLAN-132: Wave P13-C AGE Studio 7.5 Balance Curves, CSV/JSON Sync, Monte Carlo & Full Commercial Regression E2E

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p13c` (`plan-132`)
- **Depends On**: `PLAN-260` (`AGE Studio 7.5`), `PLAN-130` (P13-A), `PLAN-131` (P13-B)

## Checklist
- [x] Create `examples/2d/verify_p13c.py` covering Studio 7.5 workbench open, `set_balance_curve`, RFC-4180 `sync_balance_csv_json` (`csv_to_json` + `json_to_csv` schema check), `run_combat_monte_carlo` (1000 trials), `run_economy_sim` (30 days), Zero-Rust Web+PCK export, `.pck` playback via `age-2d-window.exe`, and all 18 chained P7–P13 regression gates (`verify_p13b.py` .. `verify_p7c.py`).
- [x] Run `verify_p13c.py --save-shots ...` and inspect all 4 captured PNGs via `read_file` (`curves=3, rows=3, trials=1000, win=0.90, econ30d=2190g, PNGs=4 (distinct=4)`, plus all 18 chained regression gates passed).
- [x] Archive plan, commit, merge `--no-ff` to `master`, clean up worktree, mark Phase 13 `已完成` in `auto-ui` roadmap, and run final post-merge `verify_p13c.py` on `master`.
