---
id: 078
title: "W2D-6A: Dedicated 2D Shadows, Normal/Specular & DayNightCurve2D Demo"
status: done
design: ../../auto-ui/docs/design/autographics/age-2d-godot-parity-roadmap.md
---

# PLAN-078 — W2D-6A Dedicated 2D Real-Time Lighting Demo (`lighting_shadows_normal_2d`)

## Scope
1. `examples/2d/lighting_shadows_normal_2d/tools/gen_lighting_demo_assets.py`:
   - Procedural crisp pixel-art cobblestone courtyard floor + beveled stone pillars + faceted crystal obelisks (`courtyard_atlas.png`) plus matching linear tangent-space normal map (`courtyard_normal.png`) and crystal/metal specular mask (`courtyard_specular.png`).
2. `examples/2d/lighting_shadows_normal_2d/{tileset.json, map.json, project.json, actions.json}`:
   - Showcase 3+ shadow-casting pillars/obelisks (`occluder_box` on base footprints) + warm point light moving from left (`hard_shadow_left.png`) to right with PCF13 soft penumbra (`soft_shadow_right.png`) + golden-hour `DayNightCurve2D` sampling (`golden_hour_curve.png`).
3. `examples/2d/verify_w2d_6a.py`:
   - Automated headless verification checking `shadow_occluder_count >= 3`, `lit_normal_sprites_drawn >= 2`, distinct non-blank captures, real pixel luminance shadow contrast, and optional `--skip-5b` chaining.

## Results
- `python examples/2d/verify_w2d_6a.py --auto-ui d:\autostack\auto-ui`:
  - `[PASS] lighting_shadows_normal_2d (occluders=4, lit_sprites=5, lit_vs_shadow=101.6/55.3)`
  - `[PASS] W2D-5B regression chain verified`
  - Visual inspection confirmed crisp hard shadows, smooth PCF13 soft penumbra fan, directional normal bevel lighting, specular crystal highlights, and `DayNightCurve2D` dusk tint.
