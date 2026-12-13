# PLAN-078: Standardized Blender 5.3 3D Asset, Auto-LOD, 2K PBR Painter & Skeletal Rig/Animation Pipeline

**Status**: Completed  
**Worktree**: `D:\autostack\age-examples-plan-078` (`branch: plan-078`)  
**Parent Architecture**: `../auto-ui/docs/design/autographics/age-aaa-threejs-rendering-parity.md`

---

## Objective

Establish a reusable, script-driven COD/Saltline-grade 3D asset production pipeline under `tools/asset_pipeline/` before generating all FPS firearms, tactical gloved arms, rigged CT/Terrorist characters, and Dust2 architectural assets in `PLAN-079`–`PLAN-081`:
1. **`age_asset_doctor.py`**: Pure-Python GLB binary contract & budget validator checking vertices, indices, parts, nodes, skins (`<= 128` joints, `<= 4` influences), morphs (`<= 8`), animations (`<= 16` clips / `128` channels / `8192` samples), embedded image sizes (`<= 2048px`), and full 4-channel PBR bindings.
2. **`age_pbr_painter.py`**: 12 procedural tileable COD/Saltline/Dust2 PBR presets (`albedo`, tangent `+Y` `normal`, linear `ORM`) up to `2048×2048` + weathered stencil/typography stamping (`stamp_stencil`).
3. **`age_auto_lod.py`**: Headless Blender 5.3 decimation (`DECIMATE` COLLAPSE + weighted normals) + embedded texture resolution clamping (`<= 2048px`) + LOD output preserving skins and pruned NLA animations.
4. **`age_rig_anim_kit.py`**: Headless Blender 5.3 CAD geometry helpers (`bevel_box`, `lathe_profile`, `extrude_2d_profile`, `tube_curve`, `picatinny_rail`), ORM glTF PBR material builder, 1P weapon+arm rig & action builder (`idle/fire/reload/equip`), tactical humanoid rig & action builder (`idle/walk/crouch/fire/death`), and AGE-safe GLB exporter (`export_all_influences=False`, `export_force_sampling=False`, `export_optimize_animation_keep_anim_armature=False`, `NLA_TRACKS`).
5. **`age_turnaround.py`**: Headless Blender 5.3 `BLENDER_EEVEE` 3-point studio 2×2 turnaround renderer (`FRONT`, `RIGHT PROFILE`, `BACK`, `3/4 HERO`) with pure-NumPy 5×7 bitmap labels (no external `PIL` dependency in Blender Python).
6. **`verify_pipeline.py`**: Automated end-to-end verification across all pipeline modules.

---

## Checklist

- [x] **Step 1**: Create sibling worktree `D:\autostack\age-examples-plan-078` and PLAN-078 doc.
- [x] **Step 2**: Implement `tools/asset_pipeline/age_asset_doctor.py`.
- [x] **Step 3**: Implement `tools/asset_pipeline/age_pbr_painter.py`.
- [x] **Step 4**: Implement `tools/asset_pipeline/age_auto_lod.py`, `age_rig_anim_kit.py`, and `age_turnaround.py`.
- [x] **Step 5**: Implement and run `tools/asset_pipeline/verify_pipeline.py`, audit `Spirit_Deer_HD.glb`, and visually inspect turnaround PNGs.
- [x] **Step 6**: Review gate, bump `.next-id` -> `079`, archive into `docs/plans/archived/`, merge `--no-ff`, remove worktree & branch.

---

## Verification Results

- `python tools/asset_pipeline/verify_pipeline.py` -> exit code `0`:
  - `[1/5] age_pbr_painter 1K PBR + stencil check PASS`
  - `[2/5] age_rig_anim_kit Blender 5.3 GLB export PASS`
  - `[3/5] age_asset_doctor strict PBR + clip + overflow audit PASS`
    - `test_weapon_rig.glb`: `[PASS]` (5475.5 KiB, 5 parts, 1826 verts, 1768 tris, 1 skin / 6 joints, 4 clips `idle/fire/reload/equip`, 10/128 channels, 291/8192 samples, 9× 1024px PBR images)
    - `test_humanoid_rig.glb`: `[PASS]` (4618.9 KiB, 2 parts, 850 verts, 984 tris, 1 skin / 19 joints, 5 clips `idle/walk/crouch/fire/death`, 18/128 channels, 459/8192 samples, 6× 1024px PBR images)
    - `Spirit_Deer_HD.glb`: correctly `[FAIL]`ed as over-budget (`15.50 MiB > 8 MiB`, `28 > 16 parts`, `190858 > 65536 verts`, `1138464 > 786432 indices`, `4096x4096 > 2048px`)
  - `[4/5] age_auto_lod 32k -> 3999 tris PASS`
  - `[5/5] age_turnaround 2x2 studio sheet render PASS`
- Visually inspected `D:\autostack\age-examples\artifacts\pipeline_verify\turnaround_weapon.png` and `turnaround_humanoid.png` (`read_file`): both show crisp 4-angle `BLENDER_EEVEE` studio lighting, upright PBR-shaded meshes, and upright legible bitmap HUD labels.
