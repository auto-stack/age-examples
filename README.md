# age-examples — Auto Graphics Engine (AGE) Demos and Games

Local content repository for the Auto Graphics Engine (AGE) gallery examples: the six basic
examples (G01..G06, ten subentries), the character/camera pair (G07/G08,
four subentries), G11 runtime objects (two subentries), and G09 sprites and
frame animation (two subentries), plus G10 textured models/UV and node animation/facing (two subentries) and G12 real-action audio + HUD (two
subentries) — twelve logical IDs, twenty-two subentries. Engine
work never happens here: the AGE engine is a fixed external
dependency pinned per item (`engine-lock.json` for G01..G06,
`engine-locks/plan875.json` for G07/G08, `engine-locks/auto-ui-004.json` for
the G09 example (history; the migrated g09 subentries select
`engine-locks/auto-ui-022.json` per subentry), `engine-locks/auto-ui-006.json` for G10 history (live entries pin `engine-locks/auto-ui-034.json`), `engine-locks/auto-ui-002.json` for G11, and per-subentry `engine-locks/auto-ui-{012,017,019,022,023}.json`
for the node-migrated items) and passed explicitly to the
launcher with `--engine`.

The product name is **Auto Graphics Engine (AGE)**, branded **AutoGraphics Engine**.
The physical repository was renamed `ag-examples` → `age-examples` (local root `D:/autostack/age-examples`, remote `auto-stack/age-examples`); history, plan numbers, tags and the `ag-examples.*` protocol identifiers are unchanged, see [repository identity](docs/specs/repository/age-examples-identity.md). [PLAN-020](docs/plans/archived/020-age-examples-repository-rename.md)
plans a later rename to `age-examples`, normally after PLAN-019 and PLAN-021 delivery and all required extended-M2 gates
in a maintenance window. Historical Plan numbers, delivery SHAs/tags and protocol
identities stay unchanged; numbering continues. No directory move is performed now.
See the [naming decision](../auto-ui/docs/design/autographics/age-naming-and-content-repository.md)
and [repository rename design](docs/design/age-examples-rename.md).

## M2 mixed-presentation follow-up (planning only)

M2 now explicitly includes **basic UI + 2D + 3D in one new-syntax Auto application**.
[PLAN-021](docs/plans/archived/021-age-mixed-ui-2d-3d-application.md) is delivered
at `9afe257`: the independent `showcases/ui-2d-3d/` application consumes auto-ui
PLAN-054 delivery plus the PLAN-064 character3d fix (`9c13cca4`), with the
extended-M2 matrix closed on that candidate. The existing Gallery denominator
stays 12 IDs / 22 entries / 47 variants. PLAN-019 delivered the original
fixed-version candidate; its receipts and named holds remain historical evidence.
No directory rename, release or tag is created; D-02 manual gates and the named
legacy sub-stage gaps stay open in the archived plan. See the
[mixed-application design](docs/design/mixed-ui-2d-3d-application.md) and the
[delivered application spec](docs/specs/auto-graphics/mixed-ui-2d-3d-application.md).

## Windows playable release status (2026-11-08)

The standalone Windows x64 player is delivered by
[auto-ui/072](../auto-ui/docs/plans/archived/072-age-games-standalone-windows-player.md)
(commit `5fd25be8`, archived 10/10). The two EXE + complete-resource portable
packages are delivered by
[ag-examples/028](docs/plans/archived/028-age-games-windows-binary-and-resource-release.md)
(r1, delivery `48b0d00c`, 11/11 archived; the two final ZIPs are held for user
pickup under REL-DELIVERY-001).
The original source-rebuild ZIPs remain separate delivered products.
`--inspect` below checks one rendered frame and is not a continuous game launch.

## Complete games

This repository also owns complete game projects under `games/`, separate from
capability demos under `examples/`. The [AG-014 plan](docs/plans/archived/014-autographics-complete-2d-platformer.md)
(originally G2-001) delivered `games/platformer-2d/` at `c141df8` on the fixed
PLAN-032 engine; its canonical contract is [platformer-2d](docs/specs/games/platformer-2d.md). Each game keeps its own engine lock, resources, public launch and offline
package closure. Shared tools/assets must be included in the package; other demo
directories are not implicit runtime dependencies. Games do not change the Gallery
12-item/22-subentry denominator. See the [content organization design](docs/design/games-and-demos.md).

## Current authoring coverage and next plans

Node authoring coverage is **22/22** — every gallery subentry now has a Node
author source. [AG-015](docs/plans/archived/015-autographics-gallery-g10-node-migration.md)
delivered the G10 pair at `80e0b65` (auto-ui PLAN-034 `93eaa907`),
[AG-017](docs/plans/archived/017-autographics-gallery-node3d-queries.md) delivered
g05/3d at `273b070` (PLAN-039 `8f577a34`), and
[AG-018](docs/plans/archived/018-autographics-gallery-node-editor-tutorials.md)
delivers the last two JSON sources — the g04 editor tutorials — on the delivered
auto-ui PLAN-040 editor-projects entry (`fc82061c`, lock
`engine-locks/auto-ui-040.json`), with zero new entries. Named holds stay open
per contract: the AG009 D-03 legacy-runner absence and the D-02 real-OS
probe tiers (named pending, never claimed as run).

[AG-016](docs/plans/archived/016-autographics-complete-3d-platformer.md)
(3D platformer, PLAN-035 `5903839e`) and AG-017 are delivered and archived.

[AG-019](docs/plans/archived/019-autographics-m2-unified-release-validation.md) delivered `3daf2eb` under its original scope: one engine revision across both games and all Gallery
entries, with independent offline packages and the original acceptance matrix.
Its final receipt preserves named evidence limits and does not claim M2 completion.
The additional mixed-application requirement is delivered and archived as PLAN-021.
No release or tag is created.

Auto-ui PLAN-043 model object templates and PLAN-044 optional Node source
diagnostics are optional follow-ups (043 is in progress). Existing content stays pinned;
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

### Windows AC packages

Supply the AC release lock and the executable it pins. The lock travels with
the prebuilt modules for the selected example and records each declared
variant's scene, source, DLL, and module receipt identities.

```powershell
python tools/gallery.py package g12 --ac-release <release>/ac-release.json --output <out>/g12-ac.zip
# From the extracted package
python tools/gallery.py launch g12/hud --engine <runner.exe> --ac-release ac-release.json --frames 120 --report <out>/hud.json
```

## Scope and honesty

- Verified platform: windows-native-x64 only. Every other platform is untested.
- The static catalog output is a local browsing index, not a WebGPU online run.
- g04 entries are editor tutorials (capability class E): they demonstrate
  editing tools and are not public Auto script APIs.
- G09 is delivered as two sprite/frame-animation entries migrated in place to the delivered auto-ui/PLAN-022 sprites-2d chain (ag-examples PLAN-010): typed `image2d.png`/`frame2d.at` resources, component-local phase/facing/pose models and `character2d` leaves bound `image:`/`frame:`/`flip:`, each subentry declaring its explicit `main`/`alt` public variants (`tools/gallery.py launch g09/atlas --variant alt ...`). Both subentries are `ready` with live per-entry acceptance receipts (`previews/g09-sprites-and-frames/acceptance-node2d-sprites{,-b}.json`, PLAN-022 runner pin) replaying the original 18 oracle names verbatim; the historical root `scene.agscene` + `main.at`/`main-alt.at`, the 004 example lock and the 002-era receipt stay byte-frozen as history. G10 textures/UV and node animation/facing now use Node sources and the fixed auto-ui/PLAN-034 lock (PLAN-006 remains history). G11 consumes the fixed auto-ui/PLAN-002 delivery
  (`triggers2d`/`triggers3d`). G12 audio migrates in place to the delivered auto-ui/PLAN-023 components-2d-game chain and the new G12b HUD entry joins it (ag-examples PLAN-006): both subentries are `ready` with live per-entry acceptance receipts (`previews/g12-services/acceptance-node2d{,-hud}.json`, PLAN-023 runner pin) and the single-package A->B battery receipt (`previews/g12-services/package-g12.json`) - the historical scene/7 audio entry, its 012 lock and its 005 receipt stay byte-frozen as history. Historical migration arithmetic (Plan 010 §5.4 recount at that delivery; current coverage is 22/22 as recorded above): 9 of the 22 subentries are now node-migrated (g01/main, g03/2d, g06/layout-a, g06/layout-b, g08/2d on the 019 lock; g11/2d on the 017 lock; g12/audio + g12/hud on the 023 lock; g09/atlas + g09/character on the 022 lock), so the delivered registry counts 12 logical items and 22 entries unchanged (net 0).
- Not included by design: new engine APIs, browser/online engine,
  remote publishing, asset store/download/package manager.
