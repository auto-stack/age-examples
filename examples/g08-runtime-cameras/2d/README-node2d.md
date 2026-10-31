# g08 2d — Node2D source (PLAN-008)

`g08/2d` is authored under `src/` and consumed on the delivered auto-ui/
PLAN-019 node2d chain (`camera-2d` profile): the follow camera is an explicit
declared `camera2d` (target `refs.body.actor`), configured exactly as the old
`ag_camera_follow_2d` call — main bounds x[0,30] y[-4,12] viewport 12x8
(570x380 letterboxed into the 800x380 surface, 115 logical px side bars);
alt bounds x[4,26] y[-2,10] viewport 8x6 (~506.67x380, ~146.67 px bars).
Character + camera co-publish in the same tick; clamp/letterbox math is the
host's; speed 5 / jump 7 / gravity 18 on alt are the original main-alt.at
values.

- `src/main.at` — main camera entry (spawn (2,1), floor x[0,30]).
- `src/main-alt.at` — the alt public configuration (declared twin).
- `src/walkjump.at` — the reusable Player definition.
- `src/resources.at` — the exact original colors/meshes.

Generated products: `generated/main/`, `generated/main-alt/`.

The historical `2d/scene.agscene` + `2d/main.at`/`main-alt.at` stay
byte-preserved as history. `g08/3d` keeps the legacy PLAN-875 chain, lock and
receipt unchanged.

Acceptance: `previews/g08-runtime-cameras/acceptance-node2d.json` (the 8 B08
obligations verbatim: tick0 clamp, follow-within-clamp, same-tick
co-publication, letterbox bars, windowless PNG, paused no-motion, alt
projection, alt letterbox differs).
