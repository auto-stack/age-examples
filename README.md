# ag-examples — AutoGraphics Demos and Games

Local content repository for the AutoGraphics gallery examples: the six basic
examples (G01..G06, ten subentries), the character/camera pair (G07/G08,
four subentries), G11 runtime objects (two subentries), and G09 sprites and
frame animation (two subentries), plus G10 textured models/UV and node animation/facing (two subentries) and G12 real-action audio + HUD (two
subentries) — twelve logical IDs, twenty-two subentries. Engine
work never happens here: the AutoGraphics engine is a fixed external
dependency pinned per item (`engine-lock.json` for G01..G06,
`engine-locks/plan875.json` for G07/G08, `engine-locks/auto-ui-004.json` for
the G09 example (history; the migrated g09 subentries select
`engine-locks/auto-ui-022.json` per subentry), `engine-locks/auto-ui-006.json` for G10 history (live entries pin `engine-locks/auto-ui-034.json`), `engine-locks/auto-ui-002.json` for G11, and per-subentry `engine-locks/auto-ui-{012,017,019,022,023}.json`
for the node-migrated items) and passed explicitly to the
launcher with `--engine`.

## Complete games

This repository also owns complete game projects under `games/`, separate from
capability demos under `examples/`. The [AG-014 plan](docs/plans/archived/014-autographics-complete-2d-platformer.md)
(originally G2-001) delivered `games/platformer-2d/` at `c141df8` on the fixed
PLAN-032 engine; its canonical contract is [platformer-2d](docs/specs/games/platformer-2d.md). Each game keeps its own engine lock, resources, public launch and offline
package closure. Shared tools/assets must be included in the package; other demo
directories are not implicit runtime dependencies. Games do not change the Gallery
12-item/22-subentry denominator. See the [content organization design](docs/design/games-and-demos.md).

## Current authoring coverage and next plans

Node authoring coverage is **19/22** after [AG-015](docs/plans/archived/015-autographics-gallery-g10-node-migration.md)
delivered the G10 pair at `80e0b65`, pinned to auto-ui PLAN-034 `93eaa907`.
The remaining entries are g04/2d, g04/3d and g05/3d. The 034/015 review
receipts describe checks in the implementation conversation; independent-context
review evidence and relevant named holds must be verified separately.

[AG-016](docs/plans/016-autographics-complete-3d-platformer.md) and
[AG-017](docs/plans/017-autographics-gallery-node3d-queries.md) have separate
content contracts. AG-016 is executing (observed 3/10 on 2026-11-04), pinned to
PLAN-035; AG-017 remains an unstarted draft. Their engine sources,
PLAN-035 `5903839e` and PLAN-039
`8f577a34`, have delivered; required independent-review evidence remains governed
by each contract, not inferred from archive status.

The next planning batch is auto-ui PLAN-040 (pure declarative mixed-dimension
editor projects and project-specific verification),
[AG-018](docs/plans/018-autographics-gallery-node-editor-tutorials.md) (the two
G04 editor tutorial migrations), and
[AG-019](docs/plans/019-autographics-m2-unified-release-validation.md) (one engine
revision across both games and all Gallery entries, with independent offline
packages and the original M2 acceptance). AG-018 consumes PLAN-040 actual
delivery, now available at `fc82061c`; its original evidence gates still apply.
Full AG-019 integration waits for AG-016/017/018 actual delivery and required
evidence. PLAN-040 has delivered at `fc82061c` with independent-context review and named
pending OS-tier evidence; AG-018/019 remain drafts. No release or tag is created.

Coverage stays 19/22: AG-017 would add one migration, AG-018 two, with zero new
entries. Games do not change the denominator, and 22/22 source migration alone
would not establish M2 completion.

Auto-ui PLAN-043 model object templates and PLAN-044 optional Node source
diagnostics are planned follow-ups. Existing in-progress content stays pinned;
neither is a new prerequisite for the current M2 contracts.

## Layout

- `catalog/index.json` — machine-readable catalog (twelve logical IDs, twenty-two subentries).
- `engine-lock.json` / `engine-locks/*.json` — pinned engine identity per item
  (commit, SDK, workspace locks, runner SHA-256).
- `examples/<slug>/` — one directory per logical ID: `README.md`, `example.json`,
  one project directory per subentry (`scene.agscene` + optional scripts/assets).
- `tools/gallery.py` — list / validate / catalog / launch / package.
- `tools/verify_gyb.py`, `tools/verify_g11.py`, `tools/verify_g09.py`, `tools/verify_g10a.py`, `tools/verify_g10b.py`, `tools/verify_node3d_basics.py` —
  windowless acceptance drivers for their item's public loader → real Auto →
  Host → GPU oracles.
- `tests/test_gallery.py` — structural and identity negative controls.
- `licenses/<sha256>.LICENSE` — per-asset license and provenance records.
- `previews/<slug>/` — acceptance summaries and small preview images.

## Quick start

```powershell
python tools/gallery.py list
python tools/gallery.py validate --all
python tools/gallery.py launch g01/main --engine <path\to\autographics-authoring.exe>
python tools/gallery.py launch g09/atlas --engine <path\to\plan-022-autographics-authoring.exe>
python tools/gallery.py launch g09/atlas --variant alt --engine <path\to\plan-022-autographics-authoring.exe>
python tools/gallery.py launch g10/textures --engine <path\to\plan-006-autographics-authoring.exe>
python tools/gallery.py package g10 --output out/g10.zip
```

The launcher refuses engines whose SHA-256 does not match the lock the selected
subentry names; examples are verified against their pinned build only. A normal
launch opens the real editor/play window (close it to exit); `--frames N
--report P` bounds an automated run and writes the public report. Probe flags
are never emitted by this tool.

## Scope and honesty

- Verified platform: windows-native-x64 only. Every other platform is untested.
- The static catalog output is a local browsing index, not a WebGPU online run.
- g04 entries are editor tutorials (capability class E): they demonstrate
  editing tools and are not public Auto script APIs.
- G09 is delivered as two sprite/frame-animation entries migrated in place to the delivered auto-ui/PLAN-022 sprites-2d chain (ag-examples PLAN-010): typed `image2d.png`/`frame2d.at` resources, component-local phase/facing/pose models and `character2d` leaves bound `image:`/`frame:`/`flip:`, each subentry declaring its explicit `main`/`alt` public variants (`tools/gallery.py launch g09/atlas --variant alt ...`). Both subentries are `ready` with live per-entry acceptance receipts (`previews/g09-sprites-and-frames/acceptance-node2d-sprites{,-b}.json`, PLAN-022 runner pin) replaying the original 18 oracle names verbatim; the historical root `scene.agscene` + `main.at`/`main-alt.at`, the 004 example lock and the 002-era receipt stay byte-frozen as history. G10 textures/UV and node animation/facing now use Node sources and the fixed auto-ui/PLAN-034 lock (PLAN-006 remains history). G11 consumes the fixed auto-ui/PLAN-002 delivery
  (`triggers2d`/`triggers3d`). G12 audio migrates in place to the delivered auto-ui/PLAN-023 components-2d-game chain and the new G12b HUD entry joins it (ag-examples PLAN-006): both subentries are `ready` with live per-entry acceptance receipts (`previews/g12-services/acceptance-node2d{,-hud}.json`, PLAN-023 runner pin) and the single-package A->B battery receipt (`previews/g12-services/package-g12.json`) - the historical scene/7 audio entry, its 012 lock and its 005 receipt stay byte-frozen as history. Historical migration arithmetic (Plan 010 §5.4 recount at that delivery; current coverage is 19/22 as recorded above): 9 of the 22 subentries are now node-migrated (g01/main, g03/2d, g06/layout-a, g06/layout-b, g08/2d on the 019 lock; g11/2d on the 017 lock; g12/audio + g12/hud on the 023 lock; g09/atlas + g09/character on the 022 lock), so the delivered registry counts 12 logical items and 22 entries unchanged (net 0).
- Not included by design: new engine APIs, browser/online engine,
  remote publishing, asset store/download/package manager.
