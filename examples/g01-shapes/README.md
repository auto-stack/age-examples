# G01 — 2D shapes, alpha and layering

- Purpose: minimal 2D composition — quads/circles, alpha blending, draw order,
  visibility.
- Capability: C01 (2D basic drawing/layering; see design matrix).
- Subentry `g01/main`: scene `g01-main/scene.agscene` with four objects:
  red circle (alpha 0.85), blue quad, green circle (alpha 0.6), yellow quad
  (hidden by default). Variants in `g01-main/variants/` change color, position,
  draw order and visibility.
- Operate: `python tools/gallery.py launch g01/main --engine <exe>` — the
  editor view shows the composed scene. Variants launch with
  `--variant variants/<name>.agscene`.
- Acceptance oracle: each variant produces a different rendered-capture hash
  (`--report two` hash); overlap pixels are blended (alpha real), swap of draw
  order swaps overlap colors, the hidden object's region appears when visible.
- Supports: quad/circle, colors, alpha, layer order, visibility.
  Rejects/does not claim: textures, rotation writers, arbitrary vector drawing.
- Platform/profile: windows-native-x64, engine per engine-lock.json.
- Modify & restore: edit a variant scene file (copy the base scene, change one
  field) and relaunch; restore by deleting the variant. The base scene is never
  modified by acceptance runs.
