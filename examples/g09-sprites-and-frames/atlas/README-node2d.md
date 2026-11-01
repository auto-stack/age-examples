# g09 atlas — Node sprites source (PLAN-010)

`g09/atlas` is authored under `src/` and consumed on the delivered
auto-ui/PLAN-022 sprites-2d chain: a typed PNG image + named frame table
(`image2d.png`/`frame2d.at`), an `AtlasSprite` component owning its local
phase/facing/pose model, a `character2d` leaf bound with `image:`/`frame:`/
`flip:` (publishing every tick via the generated present chain), the black
underlay declared BEFORE the sprite host (document order is draw order: the
sprite's transparent border reveals the underlay), one floor solid and the
follow camera — parameters exactly the original's (bounds x[0,30] y[-4,12],
viewport 12x8).

- `src/main.at` — main entry (original cadence: phase wraps >5, frames at
  >1 and >3).
- `src/main-alt.at` — the alt public configuration (declared twin; original
  main-alt cadence: phase wraps >2 so the frame advances every tick; motion
  unchanged).
- `src/atlas_sprite.at` — the main AtlasSprite component.
- `src/atlas_sprite_alt.at` — the alt cadence component.
- `src/resources.at` — the typed atlas image + three 32x32 named frames +
  underlay/ground materials; the PNG is a byte-identical copy of the
  historical CC0 asset (95a08525…, license unchanged); frame coordinates are
  the original sample coordinates and must never be retuned to make an
  oracle green.
- `src/assets/atlas.png` — the declared image bytes (byte-identical to the
  historical `../assets/` original).

Generated products: `generated/main/`, `generated/main-alt/`.

The historical `scene.agscene` + `main.at`/`main-alt.at` (root) stay
byte-preserved as history; the old sprites2d script world is not consumed by
this entry anymore.

Acceptance: `previews/g09-sprites-and-frames/acceptance-node2d-sprites.json`
(the nine g09/atlas oracle names verbatim: frame/flip left-right pixels,
transparent underlay layer order, half-alpha CPU/GPU composite, alt cadence
at the same tick, flip negative control, destroy/respawn default sprite,
stale-handle rejection, Pause/Step/Stop/fresh Run, alpha negative control).
