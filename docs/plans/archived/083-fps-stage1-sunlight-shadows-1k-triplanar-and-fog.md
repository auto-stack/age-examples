# PLAN-083: FPS Stage 1 Visual Overhaul — Sunlight Direction, Shadows, Native 1K Triplanar PBR & Depth Fog

## Status
- State: `done`
- Repo: `D:\autostack\age-examples`
- Branch / Worktree: `plan-083` (`D:\autostack\age-examples-plan-083`)

## Scope
1. **Native 1024x1024 Seamless PBR Textures** (`tools/build_fps_environments.py`):
   - Generate `dust2_ground`, `dust2_sandstone`, and `range_concrete` at native seamless `1024x1024` for GPU World-Space Triplanar tiling.
   - Upgrade `dust2_crate` (`512x512` crisp military crate with dark galvanized steel border, corner rivets, horizontal planks, and clean weathered stencil).
2. **Fix Underground Sun & Lighting Contrast + Fog + Crate Metallic ORM** (`stages/{dust2_long_a,dust2_b_tunnels,dust2_citadel,shooting_range}/main.at`):
   - Set positive-Y `directionalLight sun` `direction` toward the sky + warm `energy: 3.20..3.60`.
   - Reduce `hemisphereLight fill` energy (`0.22..0.26`) and `envLight sky` intensity (`0.34..0.36`) for strong sunlit-vs-shadow contrast.
   - Add `fog3d haze { mode: "exp2" ... }`.
   - Bind `metallic_map: "assets/tex/dust2_crate_orm.png"` on crates.

## Verification Checklist
- [x] `prepare_textures` generates crisp 1K ground/sandstone/concrete + crate textures cleanly.
- [x] `verify_f2_fps_playable.py` passes all 4 stages on AV & AC backends at >= 60 FPS.
- [x] Visual inspection of Stage 1–4 screenshots confirms real directional shadows, Triplanar stonework, AO cavities, depth fog, and 54-deg viewmodel proportions.
- [x] Plan archived & merged to `master`, worktree removed.
