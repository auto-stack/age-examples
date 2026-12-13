# PLAN-095: AGE Wave 2D-12A — Compositor, GPU SDF, MultiMesh2D & Particle Bounce Demo

> **Owner**: `age-examples` (`examples/2d/compositor_sdf_multimesh_2d`, `examples/2d/verify_w2d_12a.py`)  
> **Phase / Design**: Phase 3 Wave 2 (`W2D-12A`), governed by `age-2d-phase3-godot-deep-parity-design.md`  
> **Worktree**: `D:\autostack\age-examples-w2d12a` (`branch: plan-095-w2d12a`)  
> **Status**: `IN_PROGRESS`

---

## 1. Objectives

Create the standalone runnable W2D-12A demo project (`examples/2d/compositor_sdf_multimesh_2d/`) and verification script (`examples/2d/verify_w2d_12a.py`) exercising all W2D-12 engine features via `age-2d-window`:
1. **`CanvasGroup2dPass` & `DirectionalLight2D`**: Overlapping canopy sprites rendered flattened at uniform group alpha (`0.52` -> `0.78`, no overlap seam) lit by `DirectionalLight2D` casting parallel shadows behind occluders.
2. **`BackBufferCopy2d` + `ScreenRefraction` + `MultiMesh2dPipeline`**: `256+` instanced swaying grass blades (`MultiMesh2dPipeline`) plus a semi-transparent refractive lens/water pane sampling the live framebuffer via `BackBufferCopy2d`.
3. **Jump-Flood `GpuSdf2dPass` Particle Bounce**: Compute `GpuParticles2dSystem` stepping via `step_with_sdf` with velocity-stretched spark trails colliding & bouncing off SDF occluders.
4. Capture and visually inspect all 3 distinct PNG frames (`frame_canvas_group_and_dir_light.png`, `frame_backbuffer_refraction.png`, `frame_sdf_particle_bounce.png`).

---

## 2. File Plan

- `examples/2d/compositor_sdf_multimesh_2d/{atlas.png,tileset.json,map.json,project.json,actions.json}` *(NEW)*
- `examples/2d/verify_w2d_12a.py` *(NEW)*

---

## 3. Acceptance Checklist & Verification

- [ ] `python examples/2d/verify_w2d_12a.py` passes with 3 distinct non-blank PNG captures (`frame_canvas_group_and_dir_light`, `frame_backbuffer_refraction`, `frame_sdf_particle_bounce`).
- [ ] Telemetry asserts `canvas_layer_count >= 3`, `back_buffer_copies >= 1`, `directional_light_count >= 1`, `sdf_grid_size >= 64`, `multimesh_drawn >= 256`, `gpu_particle_count >= 512`.
- [ ] All 3 PNG captures visually inspected via `read_file` with clean rendering and zero seams/artifacts.
- [ ] Plan archived to `docs/plans/archive/`, merged `--no-ff` to `master`, worktree removed.
