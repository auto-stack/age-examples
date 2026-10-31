# g06 2d — Node2D source (PLAN-008)

Both `g06/layout-a` and `g06/layout-b` are authored in this ONE shared
project: a single `src/walkjump.at` defines the Player component
(`character2d` declarative host) and both layout entries consume the SAME
module file via plain `use` — the "same Player definition" requirement is one
file, not a copy. All gameplay (speed 4 / jump 8 / gravity 20, one Jump
pressed edge per dispatch, ground-only jump gate, gravity integrate,
differential axis, one move_and_slide with clearance 0.002, grounded read
from that move result) lives in the entries' model/on — never in Rust. No
double jump, no jump buffering, no camera (character-2d profile).

- `src/walkjump.at` — the shared Player definition (one file, both layouts).
- `src/resources.at` — the exact original geometry/colors of both layouts.
- `src/layout-a-main.at` — layout-a entry (Ground/Wall/Step/Block, speed 4).
- `src/layout-a-fast.at` — the speed 5 declared twin (the original V-05 edit).
- `src/layout-b-main.at` — layout-b pit entry (ground segments x[-2,6] and
  x[12,20], raised step, tall wall).

Generated products: `generated/layout-a/`, `generated/layout-a-fast/`,
`generated/layout-b/` (scene/6 + world.at + identity.json + closure/).

The historical `layout-a/` and `layout-b/` scene+script files stay
byte-preserved as history and are no longer live entry sources.

Acceptance: `previews/g06-character2d/acceptance-node2d.json` (the 10 B06
obligations plus the V05 budget/lifecycle oracles, closed through real
public-Host input replay and independent discrete f32 trajectory oracles;
the historical OS probe receipts stay bound to the old bytes and are not
re-run — no focus-stealing probe was started for this migration).
