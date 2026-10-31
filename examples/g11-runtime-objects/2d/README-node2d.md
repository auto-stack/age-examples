# G11/2d — Node2d authoring chain (PLAN-007)

The `g11/2d` subentry of this example now consumes the delivered
auto-ui/PLAN-017 node2d authoring surface. The historical PLAN-001 files
(`main.at`, `main-alt.at`, `scene.agscene`) stay byte-preserved as the 001
baseline input; they are no longer consumed by the live `g11/2d` entry (the
`g11/3d` subentry keeps its own original files and the auto-ui-002 lock).

## Layout

- `src/` — the authored modules (the only files a content author edits):
  `main.at` / `main-alt.at` are the declared entry programs (only declared
  parameters differ: speed 2.0 vs 2.6, hazard baseline 2.4 vs 0.9, patrol
  start 0.05 vs 0.08; the patrol flip stays the constant ±0.05 in both).
  `types.at` / `resources.at` hold the gameplay enums and the original-001
  meshes/colours as symbols; `player.at` `coin.at` `hazard.at` `goal.at`
  `void_zone.at` `patrol.at` are the components; `main-triple.at` etc. are
  inspected oracle variants (verification inputs, not user entries).
  Module resolution is entry-directory-flat: every entry shares `src/`.
- `generated/` — frozen outputs of the fixed `node2d-lower --profile g11-2d`
  tool (world.at / scene.agscene / identity.json / closure/), one directory
  per entry. Never hand-edit: any used `src` change invalidates Ready and
  requires exact re-preparation and re-acceptance.

## Operate

```
python tools/gallery.py launch g11/2d --engine <017-runner>            # main
python tools/gallery.py launch g11/2d --engine <017-runner> --variant main-alt
```

The engine binary must match `engine-locks/auto-ui-017.json` (auto-ui
PLAN-017 delivery). Only the public CLI is assembled (`--open` scene /
`--behavior` world / `--behavior-api triggers2d`); press **Run**. D / right
arrow walks right, A / left arrow walks left. Collect the three items (each
counts once and disappears), the green goal wins only at three, the red
hazard patrols above the line (on it in `main-alt`) and the dark left zone
is out of bounds. After Won/Failed press **Enter** once for a fresh round.

## Sources of truth

- Frozen contract: `docs/plans/attachments/007/work/gallery-g11-node2d-contract.md`
- Original 001 baseline (history + hashes):
  `docs/plans/attachments/007/planning/g11-2d-baseline.md`, original 001
  contract `docs/plans/attachments/001/work/gallery-g11-contract.md`
- Historical receipt for the 001 chain: `previews/g11-runtime-objects/acceptance.json`
  (byte-preserved; the old 2d records in it are history only). The live 2d
  receipt is `previews/g11-runtime-objects/acceptance-node2d.json`.
