# g03/2d — Node2D source (PLAN-008)

`g03/2d` is authored as plain Auto modules under `src/` and consumed on the
delivered auto-ui/PLAN-019 node2d chain (`scene-2d` profile, `behavior=null`
pure-scene play). The declared `group2d` nesting is the hierarchy: deep world
coordinates are layered f32 sums computed by the hierarchy service — never
hand-flattened — and ancestor visibility is the AND rule over object identity.

- `src/main.at` — base entry: root(20,10) > child(10,-5); leaf circle d12
  under root, deep quad 10 under child; deep leaf world = (35,5).
- `src/v-parent.at` — root x 20 -> 40: the deep leaf world moves to (55,5)
  through the parent chain alone.
- `src/v-hidden.at` — root `visible: false`: descendants keep identity but
  are invisible via the ancestor AND rule.
- `src/resources.at` — the exact original leaf/deep colors.

The historical PLAN-877 scene JSON (`scene.agscene`, `variants/*.agscene`)
stays byte-preserved as history. `g03/3d` keeps the legacy chain, lock and
receipt unchanged.

Acceptance: `previews/g03-hierarchy/acceptance-node2d.json` (6 B03
obligations on the new chain, runner identity = the 019 lock pin).
