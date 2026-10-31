# G01 — 2D shapes, alpha and layering

- Purpose: minimal 2D composition — quads/circles, alpha blending, draw order,
  visibility.
- Capability: C01 (2D basic drawing/layering; see design matrix).
- Subentry `g01/main`: PLAN-008 Node2D source — authored modules in
  `g01-main/src/` on the delivered auto-ui/PLAN-019 chain (scene-2d,
  behavior=null), generated worlds under `g01-main/generated/<variant>/`.
  Four objects: red circle (alpha 0.5), blue quad (alpha 0.5), green circle
  (alpha 0.6), yellow quad (hidden by default). Declared variant entries
  (v-color/v-order/v-position/v-visible) change color, position, draw order
  and visibility; see `g01-main/README-node2d.md`. The historical PLAN-877
  scene JSON (`g01-main/scene.agscene`, `g01-main/variants/`) stays
  byte-preserved as history.
- Operate: `python tools/gallery.py launch g01/main --engine <exe>` — the
  editor view shows the composed scene. Variants launch with
  `--variant v-color` (declared choices only; the 019 source-build runner
  per `engine-locks/auto-ui-019.json`).
- Acceptance oracle: each variant produces a different rendered-capture hash
  (`--report two` hash); overlap pixels are blended (alpha real), swap of draw
  order swaps overlap colors, the hidden object's region appears when visible.
- Supports: quad/circle, colors, alpha, layer order, visibility.
  Rejects/does not claim: textures, rotation writers, arbitrary vector drawing.
- Platform/profile: windows-native-x64, engine per engine-lock.json.
- Modify & restore: edit a variant scene file (copy the base scene, change one
  field) and relaunch; restore by deleting the variant. The base scene is never
  modified by acceptance runs.

- PLAN-008 acceptance: `previews/g01-shapes/acceptance-node2d.json` — the
  12 B01 obligations on the new chain (real GPU pixel classes, five pairwise
  distinct captures, equal-alpha blend, v-order flip, v-position overlap
  removal with blue kept, v-visible reappearance).
