# PLAN-127: Wave P12-A Chronicle of the Starforge (RPG Content Hub Pure-Auto Showcase)

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p12a` (`plan-127`)
- **Depends On**: `PLAN-259` (auto-ui Phase 12 runtime)

## Checklist
- [x] Create Pure-Auto project `examples/2d/p12a_rpg_content_hub/` (*Chronicle of the Starforge*) with zero Rust code.
- [x] Cover `DialogueGraph2d` (emotion + voice + choice effects), `QuestDagDef` (waypoint on world + Minimap + branch), `SkillTimelineDef` (projectile + AOE burst + Burn + hitstop), `EquipmentLoadout2d` (2-piece Set Bonus + `PaperDollRig` sync), and `LootTable2d` pity drop at threshold 3.
- [x] Add `examples/2d/verify_p12a.py`, verify `.pck` + 4 distinct PNG captures + `verify_p11c --skip-chains`, and visually inspect all 4 PNGs via `read_file`.
- [x] Archive plan, commit, `--no-ff` merge to `master`, clean up worktree, and re-verify on `master`.

## Verification Record
- `python examples/2d/verify_p12a.py --auto-ui d:\autostack\auto-ui`: `dlg_nodes=2, quest_done=1, waypoints=4, skills=2, proj_hit=1, atk=62, pity=1, PNGs=4 (distinct=4)`, `verify_p11c.py --skip-chains` passed.
