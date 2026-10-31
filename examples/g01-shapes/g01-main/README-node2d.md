# g01/main — Node2D source (PLAN-008)

`g01/main` is authored as plain Auto modules under `src/` and consumed on the
delivered auto-ui/PLAN-019 node2d chain (`scene-2d` profile, `behavior=null`
pure-scene play, no VM, no runtime slot). The generated products under
`generated/<variant>/` are produced only by the fixed `node2d-lower` build
pinned in `engine-locks/auto-ui-019.json`; hand edits are rejected by the
scene/identity binding.

- `src/main.at` — base entry: red circle (-20,10) d30 a0.5, blue quad (0,0) 30
  a0.5, green circle (25,-15) d24 a0.6, yellow quad (-45,-25) 12 a1.0 hidden.
- `src/v-color.at`, `src/v-order.at`, `src/v-position.at`,
  `src/v-visible.at` — the four declared variant entries (recolor, draw-order
  swap, blue quad moved to (40,0), yellow shown).
- `src/shapes.at` — the reusable `Disc` circle component (instantiated twice).
- `src/resources.at` — the exact original colors as named material2d symbols.

The historical PLAN-877 scene JSON (`scene.agscene`, `variants/*.agscene`
next to this file) stays byte-preserved as history and is no longer a live
entry source. Visibility is a scene row (`visible: false`), never an
if-destroy; alpha ordering (alpha ascending, equal alpha keeps declaration
order, opaques first) is renderer behavior preserved by the chain.

Acceptance: `previews/g01-shapes/acceptance-node2d.json` (12 B01 obligations
on the new chain, runner identity = the 019 lock pin).
