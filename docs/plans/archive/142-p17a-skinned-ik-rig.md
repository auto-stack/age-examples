# Plan 142: Wave P17-A — 4-Bone Skinned Mesh, Weight Painting & Clamped IK Stack

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-142`)
> **Engine Deps**: `auto-ui` (`PLAN-269`)

## Goals
1. Create zero-Rust `examples/2d/p17a_skinned_ik_rig/` with a 4-bone articulated rig (`Skeleton2d` with joint angle limits), combined `IkConstraintStack2d` (`TwoBone` + joint-limited `Fabrik` + `LookAt`), and 4-bone `SkinnedMesh2dDoc` (`auto_grid` cape).
2. Add `examples/2d/verify_p17a.py` (`--auto-ui`, `--skip-chains`, `--save-shots`) verifying:
   - `AGE Studio 9.5` Rig & Weight Heatmap workbench (`open_rig_action_editor`, `rig_build_auto_mesh`, `rig_paint_weight`, `rig_add_ik_constraint`, `rig_solve_ik`) + 2 distinct `1280×760` screenshots (`p17a_01_studio_weight_heatmap`, `p17a_02_studio_ik_deformed`).
   - `age-2d-window.exe` live 4-bone `SkinnedMesh2dPipeline` rest vs `set_ik_target` deformed rendering (`skinned_4bone_verts >= 16`, `ik_stacks_solved >= 1`, `ik_max_err < 0.25`) + 2 distinct `1280×720` screenshots (`p17a_03_runtime_rest_skin`, `p17a_04_runtime_ik_deformed`).

## Verification Outcome
- `python D:\autostack\age-examples-p17a\examples\2d\verify_p17a.py --auto-ui d:\autostack\auto-ui`:
  - `bones=4, studio_verts=28, ik_constraints=2, win_verts=28, ik_solved=1, ik_err=0.0031, PNGs=4 (distinct=4)` -> `ALL GATES PASSED`.
- Visually inspected all 4 PNG screenshots via `read_file`.
