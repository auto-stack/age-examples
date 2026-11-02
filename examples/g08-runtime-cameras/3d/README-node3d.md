# g08/3d node3d authoring (PLAN-012)

The `g08/3d` subentry is migrated to the delivered auto-ui/PLAN-027
components-3d-runtime source-build chain. The living author source is
`src/main.at` (+ `src/character.at`) with the declared alt twin
`src/main-alt.at` (+ `src/characteralt.at`); the generated scene/6 products
are `generated/main/` and `generated/main-alt/`.

- Camera wiring (PLAN-012 frozen wiring B): the root `camera3d` block is
  the Run-owned orbit configuration (target = the single bound character);
  the character keeps the original camera-relative controller verbatim —
  mx/mz scaled by n first, host basis composed (wx/wz from
  camera3d.forward_x/forward_z/right_x/right_z), face updated on the world
  direction (x 0.70710678), then dx/dz scaled by n again. The face_x/face_z
  state and its update rules are kept (observed through the generated
  identity getters, not a visual model).
- Fidelity against the historical files (kept byte-preserved as history):
  the original 3d scene (5 cylinders: Character (0,0.5,0) scale
  (0.4,0.5,0.4); Ground (0,-0.5,0) scale (10,0.5,12); Wall (6,1.5,0)
  scale (0.1,1.5,12); LandmarkEast (4,1,-4) scale (0.5,1,0.5);
  LandmarkWest (-4,1,4) scale (0.5,1,0.5); ground+wall solid) maps onto
  `cylinder3d` leaves with identical positions/scales; the character body
  runs as the scene's last row (document id 5; bind 5, solids 1/2, camera
  orbit targets 5). Yaw 0 forward moves +z in the delivered source's basis
  convention — the original source's actual semantics, kept un-corrected.
- Configurations: main = speed 4 / jump 8 / gravity 20 with camera
  distance 8, pitch 45, perspective (the original
  ag_camera_orbit_3d(1, 8.0, 45.0, 0, 0.0)); main-alt = speed 5 / jump 7 /
  gravity 18 AND camera distance 6, pitch 30, ortho size 16 (the original
  ag_camera_orbit_3d(1, 6.0, 30.0, 1, 16.0)) — never a lens-only edit.
- Engine lock: `engine-locks/auto-ui-027-r2.json` (see the g07 READMEs).
  Acceptance receipt:
  `previews/g08-runtime-cameras/acceptance-node3d.json` (oracle set = the
  thirteen original 3d oracles verbatim, including the
  neg_world_axis_source_distinguished negative control). The `g08/2d`
  sibling stays on its delivered 019 chain: its src/generated/locks and
  receipt are untouched by this plan.

Regeneration (frozen CLI; byte-identical modulo `provenance.product`):

```powershell
node2d-lower --profile components-3d-runtime --entry src/main.at --out generated/main
node2d-lower --profile components-3d-runtime --entry src/main-alt.at --out generated/main-alt
```
