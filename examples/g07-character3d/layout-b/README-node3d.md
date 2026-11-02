# g07/layout-b node3d authoring (PLAN-012)

The `g07/layout-b` subentry is migrated to the delivered auto-ui/PLAN-027
components-3d-runtime source-build chain, mirroring `layout-a` exactly (same
shared character modules, same twin rule). The living author source is
`src/main.at` (+ `src/character.at`) with the declared fast twin
`src/main-fast.at` (+ `src/characterfast.at`); the generated scene/6
products are `generated/main/` and `generated/main-fast/`.

- Fidelity against the historical files (kept byte-preserved as history):
  the pit layout (4 cylinders: Character (0,0.5,0) scale (0.4,0.5,0.4);
  Ground Near (0,-0.5,4) scale (10,0.5,4); Pit Floor (0,-6.5,0)
  scale (10,0.5,4); Wall (6,1.5,4) scale (0.1,1.5,4), the latter three
  solid via ag_char3_solid) maps onto `cylinder3d` leaves with identical
  positions/scales and `solid: true`; the character body runs as the
  scene's last row (document id 4; bind 4, solids 1/2/3 in declaration
  order). Same source semantics as layout-a: the geometry alone must
  produce the pit fall divergence.
- Physics constants: main speed 4 / jump 8 / gravity 20; main-fast speed 5
  (twin module, see layout-a README).
- Engine lock: `engine-locks/auto-ui-027-r2.json` (see layout-a README).
  Acceptance receipt:
  `previews/g07-character3d/acceptance-node3d-b.json` (oracle set = the two
  original layout-b oracles verbatim).

Regeneration (frozen CLI; byte-identical modulo `provenance.product`):

```powershell
node2d-lower --profile components-3d-runtime --entry src/main.at --out generated/main
node2d-lower --profile components-3d-runtime --entry src/main-fast.at --out generated/main-fast
```
