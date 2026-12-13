---
id: 083
title: "W2D-7B: WindRest Haven Creek Water Reflections, Bloom/Vignette, Seasonal GPU Particles & OutlineGlow"
status: done
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-083 — W2D-7B WindRest Haven PostFX, Creek Water Reflection, Seasonal GPU Particles & OutlineGlow

## Scope
1. `games/windrest-haven/runner/src/world.rs`:
   - Add `collect_water_reflection_regions()`, `collect_postfx_config()`, `seasonal_gpu_particle_config()`, and `interactable_highlight_sprite()` (e.g. nearest `shipping_bin` / unmined `ore_vein`).
   - Add 4 unit tests (`45/45` total, 0 warnings).
2. `games/windrest-haven/runner/src/render.rs`:
   - Add `PostFx2dPass`, seasonal `GpuParticles2dSystem`, `CanvasMaterial2D` (`OutlineGlow`) on nearest interactable object, and corner-preserving `NinePatchRect` panel support in UI HUD/backpack frames.
   - Render world passes into `postfx.scene_view()`, composite to `view` via `postfx.composite_to()`, then draw HUD directly onto `view`.
3. `examples/2d/verify_w2d_6b.py` & `examples/2d/verify_w2d_7b.py`:
   - Relax `verify_w2d_6b.py` test count check (`>= 41 passed; 0 failed`) and add `verify_w2d_7b.py` gating `45/45` tests, zero-warning `--release` build, `farm_creek_reflection_petals.png` & `dusk_bloom_vignette.png` captures, and chaining `verify_w2d_7a.py --skip-6b` + `verify_w2d_6b.py --skip-chains`.

## Results
- `windrest-haven-runner`: `45 passed; 0 failed`, `--release` zero warnings.
- Headless captures (`farm_creek_reflection_petals.png` & `dusk_bloom_vignette.png`) non-blank, distinct, and visually verified (clean bridge over rippled creek reflection, drifting seasonal petals, warm lantern Bloom + Vignette, golden `OutlineGlow` chest highlight, sharp post-composite HUD).
- Full gate chain (`W2D-7B` -> `W2D-7A` -> `W2D-6B`) passed.
