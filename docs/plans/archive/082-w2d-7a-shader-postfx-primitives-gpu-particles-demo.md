---
id: 082
title: "W2D-7A: Custom WGSL Shader, PostFX, Primitives, Parallax & GPUParticles2D Showcase"
status: done
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-082 — W2D-7A Shader / PostFX / Primitives / GPU Particles Showcase (`shader_postfx_gpu_particles_2d`)

## Scope
1. `examples/2d/shader_postfx_gpu_particles_2d/tools/gen_w2d7_demo_assets.py`:
   - Crisp pixel-art atlas (`w2d7_atlas.png`): distant twilight mountains & cloud parallax tiles, carved stone shoreline & meadow ground tiles, water surface tile, spirit shrine lantern, rune stone monolith, crystal emblem, and ornate wood+gold `NinePatchRect` panel frame.
2. `examples/2d/shader_postfx_gpu_particles_2d/{tileset.json, map.json, project.json, actions.json}`:
   - `ParallaxLayer2d` mountain & cloud bands, 4 `CanvasMaterial2D` props (`OutlineGlow`, `Dissolve`, `HologramShimmer`, inline `CustomWgsl`), `Line2d` energy tether, `Polygon2d` sigil star, `Trail2d` sword-arc points, crisp `NinePatchRect` corner frame, `GPUParticles2D` (`4096` arcane sparks), and `PostFx2dPass` (Bloom + Vignette + WaterReflection shore).
3. `examples/2d/verify_w2d_7a.py`:
   - Headless gate checking `custom_material_sprites_drawn >= 3`, `gpu_particle_count >= 4096`, `vector_primitives_drawn >= 2`, `postfx_enabled`, 3 distinct non-blank screenshots, and optional `--skip-6b`.

## Results
- `python examples/2d/verify_w2d_7a.py --auto-ui d:\autostack\auto-ui`:
  - `[PASS] shader_postfx_gpu_particles_2d (mats=4, gpu_particles=4096, vecs=3, refl=(69, 100, 132) vs (57, 84, 112))`
  - `[PASS] W2D-6B regression chain verified`
  - Visual inspection confirmed crisp `Parallax2D`, `NinePatchRect`, `Dissolve`, `OutlineGlow`, `HologramShimmer`, `CustomWgsl`, `Line2D`/`Polygon2D`/`Trail2D`, 4,096 `GPUParticles2D`, rippled `WaterReflection`, HDR `Bloom`, and `Vignette`.
