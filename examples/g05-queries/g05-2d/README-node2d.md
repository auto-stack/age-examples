# G05/2d — Node2d queries authoring chain (PLAN-009)

The `g05/2d` subentry of this example now consumes the delivered
auto-ui/PLAN-021 queries-2d authoring surface (`query2d.segment` /
`query2d.sweep`, typed results, named row refs). The historical PLAN-877
v3/v4 files (`segment.at`, `sweep.at`, `variants/segment-changed.at`,
`scene.agscene`) are replaced by this migration; their raw SHA-256 pins stay
recorded in `docs/plans/009-…md` §4 and the original scene objects are
reproduced value-for-value in every generated scene (the components contract
prepends exactly one character row, so legacy ordinal n is migrated ordinal
n+1 — see identity.json roles). The `g05/3d` subentry keeps its own original
files and the root engine lock, untouched.

## Layout

- `src/` — the authored modules (the only files a content author edits):
  `segment.at` / `sweep.at` / `segment-changed.at` are the three declared
  entry programs (the changed variant differs only in `var reach = 10.0`).
  `spectator.at` is the contract-required camera anchor character (parked far
  outside the corridor); `runner.at` `target.at` `marker.at` `door.at`
  `point_marker.at` `far.at` are the original scene objects as components;
  `resources.at` holds the original colors. Module resolution is
  entry-directory-flat: every entry shares `src/`.
- `generated/` — frozen outputs of the fixed
  `node2d-lower --profile queries-2d` tool (world.at / scene.agscene /
  identity.json / closure/), one directory per declared variant. Never
  hand-edit: any used `src` change invalidates Ready and requires exact
  re-preparation and re-acceptance.

## Display semantics (legacy parity)

The original display formulas are preserved verbatim: marker
(-100 + node*5, 50 + t*10), point marker (-150 + point.x, 100 + normal.x*5),
door shown while the query hits, marker shown while the origin snapshot
re-read matches (sweep). The node value in the marker formula is the chain's
hit ordinal (legacy +1); the point marker keeps its declared visible=false —
the legacy display never showed it either. The camera2d reproduces the
legacy default view (800x380 world window centered at the origin, 1:1
world:pixel).

## Operate

```
python tools/gallery.py launch g05/2d --engine <021-runner>                    # segment
python tools/gallery.py launch g05/2d --engine <021-runner> --variant sweep
python tools/gallery.py launch g05/2d --engine <021-runner> --variant segment-changed
```

Input: hold Space-plane arrows (space 2) to move the actor; the segment ray
and the swept AABB run on the real objects2d/1 runtime every tick.
