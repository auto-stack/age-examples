# Plan 143: Wave P17-B — Frame-Data Hitbox/Hurtbox Timeline, Collision-Safe Root Motion & Unified VFX Track

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-143`)
> **Engine Deps**: `auto-ui` (`PLAN-269`)

## Goals
1. Create zero-Rust `examples/2d/p17b_action_framedata_rootmotion/` with a combat dojo arena, target dummy enemy, `Skeleton2d` + `auto_polygon` 4-bone skinned cloak, and `ActionTimelineClip2d` (`dash_slash`) driving multi-frame `Hitbox`/`Hurtbox`/`Guardbox`, `RootMotionTrack2d`, and synchronized `Afterimage` / `SlashRibbon` / `WeaponTrail` VFX cues.
2. Add `examples/2d/verify_p17b.py` (`--auto-ui`, `--skip-chains`, `--save-shots`) verifying:
   - Studio 9.5 Action Frame-Data workbench (`action_add_box_key`, `action_add_bone_key`, `action_add_root_motion_key`, `action_add_vfx_cue`, `action_scrub_frame` at startup F1 vs strike F5, `action_save_clip` -> `actions/dash_slash.action.json`) + 2 distinct `1280×760` screenshots.
   - `age-2d-window.exe` `play_action_clip` execution capturing mid-lunge Root Motion + Afterimage + WeaponTrail (`p17b_03_runtime_rootmotion_trail`) and Hitbox strike impact + SlashRibbon (`p17b_04_runtime_hitbox_impact`).

## Verification Outcome
- `python D:\autostack\age-examples-p17b\examples\2d\verify_p17b.py --auto-ui d:\autostack\auto-ui`:
  - `scrub_f=5, boxes=3, rm_dist=2.20, vfx=9, hits=1, afterimages=7, slash_arcs=1, PNGs=4 (distinct=4)` -> `ALL GATES PASSED`.
- Visually inspected all 4 PNG screenshots via `read_file`.
