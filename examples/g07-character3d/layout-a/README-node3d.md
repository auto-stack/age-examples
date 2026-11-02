# g07/layout-a node3d authoring (PLAN-012)

The `g07/layout-a` subentry is migrated to the delivered auto-ui/PLAN-027
components-3d-runtime source-build chain. The living author source is
`src/main.at` (+ `src/character.at`, the shared character module) with the
declared fast twin `src/main-fast.at` (+ `src/characterfast.at`); the
generated scene/6 products are `generated/main/` and `generated/main-fast/`
(`scene.agscene` + `identity.json` + `world.at` + `closure/`).

- Character wiring (PLAN-012 frozen wiring B): the `character3d` binding,
  the local model (speed/jump/gravity/vy/grounded/face_x/face_z) and the
  Life.Tick controller live on the `Character` node — the root only places
  the instance and the static solids. Variants reuse ordinary modules: the
  fast twin differs ONLY in `characterfast.at` (speed 5.0; the original
  single-value source edit kept as a twin module because node parameters do
  not lower into model/on scope on the delivered generator — measured in
  PLAN-012 T-02: a parameterized node lowered to free variables).
- Fidelity against the historical files (kept byte-preserved as history):
  the original layout-a scene (3 cylinders: Character (0,0.5,0)
  scale (0.4,0.5,0.4); Ground (0,-0.5,0) scale (10,0.5,12); Wall (6,1.5,0)
  scale (0.1,1.5,12), the latter two solid via ag_char3_solid) maps onto
  `cylinder3d` leaves with identical positions/scales and `solid: true`;
  the character body runs as the scene's last row (document id 3; bind 3,
  solids 1/2 in declaration order). The original controller formula is kept
  verbatim including the face_x/face_z state updates (observed through the
  generated identity getters, not a visual model).
- Physics constants: main speed 4 / jump 8 / gravity 20; main-fast speed 5,
  jump 8 / gravity 20 (only speed changed, as the original main-fast.at).
- Engine lock: `engine-locks/auto-ui-027-r2.json` (same delivery f3dea0d,
  deps auto-lang 367258e7a / auto-web ec9c4ba, SDK 681/17, rustc 1.98.0;
  the ag-012 group rebuild of the ag-011 tools — identity = commits +
  rustc, PE bytes differ per the 023 sha256_note). Acceptance receipt:
  `previews/g07-character3d/acceptance-node3d.json` (oracle set = the nine
  original layout-a oracles verbatim).

Regeneration (frozen CLI; byte-identical modulo `provenance.product`):

```powershell
node2d-lower --profile components-3d-runtime --entry src/main.at --out generated/main
node2d-lower --profile components-3d-runtime --entry src/main-fast.at --out generated/main-fast
```
