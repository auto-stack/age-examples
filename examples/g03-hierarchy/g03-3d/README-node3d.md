# g03/3d node3d authoring (PLAN-011)

The `g03/3d` subentry is migrated to the delivered auto-ui/PLAN-027
components-3d-runtime source-build chain. The living author sources are
`src/main.at`, `src/v-parent.at`, `src/v-hidden.at`; the generated scene/6
products are `generated/{main,v-parent,v-hidden}/`.

- Fidelity map (frozen): group 20 "root 3d" -> `group3d root_3d`
  (0.5,0,0), group 21 "child 3d" -> `group3d child_3d` (0.5,1,0) under it,
  object 1 "leaf player" (Kind::Player) -> `player3d leaf_player` (0,0,0),
  object 2 "deep mob" (Kind::Mob) -> `mob3d deep_mob` (0.8,0,0); deep world
  stays (1.8, 1.0, 0.0), the parent variant moves it to x=3.8, the hidden
  variant hides the whole subtree through ancestor visibility (AND).
- `player3d`/`mob3d` are named built-in visual leaves mapping the original
  engine Kind meshes/materials (player.glb 05d8588e…/52392B, mob.glb
  8a82adb5…/63828B, driver warm upload, MIT via the engine asset closure).
  They are not characters, never solid, and carry no scale/yaw/pitch here.
- Pure static scene: `behavior: null`, no user VM/Tick; the variant modules
  differ from `src/main.at` by exactly one declaration each (root position
  x+2 / root `visible: false`), mirroring the historical variant scenes.
- The historical `scene.agscene` + `variants/*.agscene` (sha256 b20e9723…)
  stay byte-preserved as history. `g03/2d` is untouched on its fixed
  auto-ui/PLAN-019 lock (scene-2d, receipts verbatim).
- Engine lock: `engine-locks/auto-ui-027.json` (delivery f3dea0d).
  Acceptance receipt: `previews/g03-hierarchy/acceptance-node3d.json`
  (oracle set `O3D_G03`, O06..O11 = the original verify_g03 obligations
  verbatim; negative controls must be named `neg_*`, e.g. the
  cylinder-substitution replay that must fail the frozen-capture geometry
  identity).

Regeneration (frozen CLI; variants are lowered from staged entry copies of
the authored variant module):

```powershell
node2d-lower --profile components-3d-runtime --entry src/main.at --out generated/main
```
