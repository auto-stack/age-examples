# PLAN-066: Xianxia Training Sanctuary Default Stage & Verifier

- **Status**: Complete (Verified)
- **Worktree**: `D:\autostack\age-examples\.worktree\plan-066` (`plan-066`)
- **Paired Plan**: `auto-ui` `PLAN-208`

## Scope
1. Add procedural PBR CC0 `.glb` builders (`spirit-deer.glb`, `practice-target.glb`, `sky-target.glb`) and `training_sanctuary` ("Cloud Sanctuary Grounds") as `STAGES[0]` (default stage) in `tools/xianxia_realm_builder.py`, then regenerate `game.json`, assets, and stages.
2. Update `tools/verify_f3_xianxia_playable.py` with `check_sanctuary` on default launch (no `--stage` flag) across AV and AC backends, plus all 3 existing combat stages (`jade-peaks` AV/AC, `lotus-temple` AV, `celestial-spire` AV) at >= 60 FPS.
