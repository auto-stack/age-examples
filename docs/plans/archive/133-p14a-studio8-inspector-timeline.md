# PLAN-133: Wave P14-A AGE Studio 8.0 Interactive Inspector & Multi-Track Timeline 2.0

- **Status**: Complete
- **Worktree**: `D:\autostack\age-examples-p14a` (`plan-133`)
- **Depends On**: `PLAN-262` (`AGE Studio 8.0`)

## Checklist
- [x] Create pure-Auto project `examples/2d/p14a_studio8_inspector_timeline/` (`project.json`, `scripts/studio8_scene.at`, assets/map/ui).
- [x] Create `examples/2d/verify_p14a.py` verifying Dock Splitter sizing, Inspector filter/transform/ColorPicker RGBA+Hex, sliders (`LUT`/`Fog`/`Audio`/`@export`), Multi-Track Timeline 2.0 easing + keyframe drag + `TimelineApplyPlayhead` + `.anim.json` export.
- [x] Run `verify_p14a.py --save-shots ...` and inspect all 4 PNGs via `read_file` (`dock=[80, 158, 228, 256], keys=4, applied=2, pos=[8.2, 4.2], PNGs=4 (distinct=4)`).
- [x] Archive plan, commit explicitly, `--no-ff` merge to `master`, and remove worktree & branch.
