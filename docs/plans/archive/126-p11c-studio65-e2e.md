# PLAN-126: Wave P11-C AGE Studio 6.5 Combat Box / Socket Workbench & Full Regression E2E

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p11c` (`plan-126`)
- **Depends On**: `PLAN-258` (`AGE Studio 6.5`), `PLAN-124` (P11-A), `PLAN-125` (P11-B)

## Checklist
- [x] Create `examples/2d/verify_p11c.py` covering Studio 6.5 workbench open, Hitbox/Hurtbox/Guardbox authoring, sprite socket placement, `combat_boxes.json` save, Web+PCK Zero-Rust export, `.pck` playback via `age-2d-window.exe`, and full P7-P11 regression chaining.
- [x] Run `verify_p11c.py --save-shots ...` and inspect all 4 captured PNGs via `read_file`.
- [x] Archive plan, commit, merge `--no-ff` to `master`, clean up worktree, and run final post-merge `verify_p11c.py` on `master`.

## Verification Record
- `python examples/2d/verify_p11c.py --auto-ui d:\autostack\auto-ui`: `studio_hitboxes=2, hurtboxes=1, guardboxes=1, sockets=['weapon_tip'], pck_arcs=1, pck_parries=1, PNGs=4 (distinct=4)`, plus all 12 chained suites (`verify_p11b.py` through `verify_p7c.py`) passed (`52s`).
