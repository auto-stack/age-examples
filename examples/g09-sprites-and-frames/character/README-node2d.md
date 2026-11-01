# g09 character — Node sprites source (PLAN-010)

`g09/character` is authored under `src/` and consumed on the delivered
auto-ui/PLAN-022 sprites-2d chain: a typed PNG image + five named 32x32 pose
frames, a `Player` component owning vy/grounded/facing/phase/pose and the
original movement rules (jump pressed edge, differential held axis with
Left-over-Right final say, one char move with clearance 0.002, grounded read
from that move, five-pose frame selection, gravity 9.0), a `character2d`
leaf bound with `image:`/`frame:`/`flip:`, three solids (floor, east wall,
low platform) and the follow camera — parameters exactly the original's
(bounds x[0,30] y[-4,12], viewport 12x8).

- `src/main.at` — main entry (original run cadence: phase wraps >1).
- `src/main-alt.at` — the alt public configuration (declared twin; original
  main-alt cadence: run phase wraps >2, three-frame run cycle; motion
  numbers untouched, so identical input produces identical motion).
- `src/player.at` — the main Player component.
- `src/player_alt.at` — the alt cadence component.
- `src/resources.at` — the typed character image + five named pose frames +
  ground/wall/platform meshes; the PNG is a byte-identical copy of the
  historical CC0 asset (8fde96f6…, license unchanged); frame coordinates
  are the original sample coordinates.
- `src/assets/character.png` — the declared image bytes (byte-identical to
  the historical `../assets/` original).

Generated products: `generated/main/`, `generated/main-alt/`.

The historical `scene.agscene` + `main.at`/`main-alt.at` (root) stay
byte-preserved as history; the old sprites2d script world is not consumed by
this entry anymore.

Acceptance: `previews/g09-sprites-and-frames/acceptance-node2d-sprites-b.json`
(the nine g09/character oracle names verbatim: idle/run/left-right, jump/
fall/land five-pose selection, five-pose GPU pixels, reused-capture negative,
collision and follow camera, Pause/Step/Stop/fresh Run, main/alt same motion
different cadence, wrong-air negative control, budget 32-pass/33-refused).
