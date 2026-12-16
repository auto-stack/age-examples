# PLAN-125: Wave P11-B WindRest Haven Spirit Cave Combat Upgrade

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p11b` (`plan-125`)
- **Depends On**: `PLAN-258` (auto-ui Phase 11 runtime), `PLAN-124` (P11-A)

## Objectives
Upgrade WindRest Haven's `spirit_cave` zone to use Phase 11 Pure-Auto action combat (`combat_moves`, `combat_profile`, `stats`, hitstop, slash arcs, dash afterimages, parries, telegraph cones, and floor descent) with zero Rust code in `.pck`.

## Checklist
- [x] Update `games/windrest-haven/tools/sync_auto_zones.py` and regenerate `project.json` and 7 zones (`player_stats`, `combat_moves` `cave_slash_1 -> cave_slash_2`, `combat_profile` + `stats` on `cave_slime_1`, `cave_slime_2`, `cave_bat_1`).
- [x] Update `games/windrest-haven/scripts/adventure_ctrl.at` (`key_attack;`, `key_dash;`, `key_parry;`).
- [x] Add `examples/2d/verify_p11b.py` verifying Spirit Cave combo, slash arcs, dash afterimages, parry, floor descent, and chained suites (`verify_p11a`, `verify_p10b`, `verify_p9b`, `verify_p7c`).
- [x] Visually inspect all 5 captured PNGs via `read_file`.
- [x] Archive plan, commit, `--no-ff` merge to `master`, clean up worktree, and re-verify on `master`.

## Verification Record
- `python examples/2d/verify_p11b.py --auto-ui d:\autostack\auto-ui`: `[PASS] Generated 7 Pure-Auto zones + project.json`, `OK: combo=2, arcs=2, afterimages=3, parry=1, floor=2, PNGs=5 (distinct=5)`, all chained gates passed (`14s`).
