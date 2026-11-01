# g02/main node3d authoring (PLAN-011)

The `g02/main` subentry is migrated to the delivered auto-ui/PLAN-027
components-3d-runtime source-build chain. The living author source is
`src/main.at` + `src/resources.at`; the generated scene/6 product is
`generated/main/` (`scene.agscene` + `identity.json` + `closure/` +
hash-named `assets/<sha256>.glb`).

- Pure static scene: no `model`/`msg`/`on` anywhere, so the product embeds
  `behavior: null` and plays with no user VM, character or camera (fixed
  editor framing unchanged).
- The GLB is the original PLAN-838 two-parts asset (sha256 42c9da67…,
  1528 bytes, MIT), read in place from `assets/` and declared as a typed
  `Model3D` resource (`model3d.glb(...)`); the license record stays at the
  repo-root `licenses/42c9da67….LICENSE`.
- The historical hand-written `scene.agscene` (schema autographics.scene/4,
  sha256 e118a0c9…) stays byte-preserved as history and is not consumed by
  the subentry anymore.
- Engine lock: `engine-locks/auto-ui-027.json` (delivery f3dea0d, SDK 681,
  generator sha256 9de516dc…, runner sha256 3e57049f…). Acceptance receipt:
  `previews/g02-glb/acceptance-node3d.json` (oracle set `O3D_G02`,
  O01..O05 = the original verify_g02 obligations verbatim + tamper
  refuse/restore).

Regeneration (frozen CLI):

```powershell
node2d-lower --profile components-3d-runtime --entry src/main.at --out generated/main
```
