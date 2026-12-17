# PLAN-128: Wave P12-B WindRest Haven Phase 12 RPG Content Integration

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p12b` (`plan-128`)
- **Depends On**: `PLAN-259` (auto-ui Phase 12 runtime), `PLAN-127` (P12-A)

## Checklist
- [x] Update `games/windrest-haven/tools/sync_auto_zones.py` and regenerate `project.json` + zones (`elder_star_chronicle` DialogueGraph2d, `q_windrest_relic_dag` QuestDagDef with Minimap waypoints, `wind_crescent` SkillTimelineDef, `WindRest Guardian` 2-piece equipment set, `cave_boss_loot` pity table, `affix_pool`).
- [x] Update `games/windrest-haven/scripts/town_ctrl.at` and `games/windrest-haven/scripts/adventure_ctrl.at`.
- [x] Add `examples/2d/verify_p12b.py` verifying town dialogue graph + waypoint, Spirit Cave equipment set + `wind_crescent` skill + pity drop, 4 distinct PNGs, and chained P7–P12 suites; inspect all 4 PNGs via `read_file`.
- [x] Archive plan, commit, `--no-ff` merge to `master`, clean up worktree, and re-verify on `master`.

## Verification Record
- `python examples/2d/verify_p12b.py --auto-ui d:\autostack\auto-ui`: `[PASS] Generated 7 Pure-Auto zones + project.json`, `dlg_nodes=2, waypoints=4, skills=1, atk=56, pity=1, quest_done=1, PNGs=4 (distinct=4)`, chained `verify_p12a`, `verify_p11b`, `verify_p10b`, `verify_p7c` passed (`13s`).
