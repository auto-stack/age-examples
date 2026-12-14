# PLAN-097: AGE Wave 2D-13A — AnimationTree2D, Path2D, JiggleChain, GPU Skinning & Visibility Demo

> **Owner**: `age-examples` (`examples/2d/anim_tree_path_jiggle_2d`, `examples/2d/verify_w2d_13a.py`)  
> **Phase / Design**: Phase 3 Wave 3 (`W2D-13A`)  
> **Worktree**: `D:\autostack\age-examples-w2d13a` (`branch: plan-097-w2d13a`)  
> **Status**: `DONE`

---

## 1. Objectives

Create standalone demo `examples/2d/anim_tree_path_jiggle_2d/` and `examples/2d/verify_w2d_13a.py` verifying W2D-13 features via `age-2d-window`:
- `AnimationTree2D` `BlendSpace2D` locomotion weight interpolation + bone rotation update.
- `Curve2D` / `Path2D` / `PathFollow2D` curved spline patrol loop.
- `CcdIk2d`, `JiggleChain2d` swaying silk banner/cape, and `SkinnedMesh2dPipeline` GPU textured mesh deformation.
- `VisibleOnScreenEnabler2D` frustum visibility culling.
- Capture and visually inspect 3 unique PNG frames (`frame_blend_space_2d.png`, `frame_path_follow_and_jiggle.png`, `frame_visibility_culling.png`).

---

## 2. File Plan

- `examples/2d/anim_tree_path_jiggle_2d/{atlas.png,tileset.json,map.json,scene.json,project.json,actions.json}` *(NEW)*
- `examples/2d/verify_w2d_13a.py` *(NEW)*

---

## 3. Acceptance Checklist & Verification

- [x] `python examples/2d/verify_w2d_13a.py` passes with 3 distinct non-blank PNGs and telemetry verification (`skinned=1`, `weights=3`, `vis_on_screen=0` post-pan).
- [x] Visually inspected all 3 PNG captures via `read_file`.
- [x] Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, worktree removed.
