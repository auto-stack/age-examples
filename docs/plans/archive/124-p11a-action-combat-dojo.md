# Plan 124: Wave P11-A — Crimson Blade Dojo (Pure-Auto Action Combat Showcase)

- **Status**: Complete
- **Branch**: `plan-124` (worktree `D:\autostack\age-examples-p11a`)
- **Depends On**: `auto-ui` `PLAN-258`

## Checklist
1. [x] Created 100% Pure-Auto `examples/2d/p11a_action_combat_dojo/` (`gen_p11a_assets.py`, HD pixel-art dojo/samurai/boss atlases, procedural combat WAVs, `tileset.json`, `map.json`, `ui/hud.json`, `scripts/dojo_ctrl.at`, `project.json`).
2. [x] Exercised 3-hit combo cancel buffering (`slash_1 -> slash_2 -> slash_finisher`), dash afterimages + i-frame evade, `Telegraph2d` danger ring, parry slow-mo (`TimeScale`) + stagger + `Burn` status + `CRIT` hitstop.
3. [x] Verified `examples/2d/verify_p11a.py` (Zero-Rust `.pck`, 4 distinct 1280x720 PNGs inspected via `read_file`: `combo=2, crits=2, hitstop=3, parry=1, scale=0.32, afterimages=3`, chained `verify_p10c.py --skip-chains`).
4. [x] Archived plan, committed explicitly, `--no-ff` merged to `master`, removed worktree, re-verified `verify_p11a.py --skip-chains` on `master`.
