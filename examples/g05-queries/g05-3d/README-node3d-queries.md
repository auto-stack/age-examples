# G05/3d — queries-3d authoring chain (PLAN-017)

The `g05/3d` subentry of this example now consumes the delivered
auto-ui/PLAN-039 queries-3d authoring surface (`query3d.segment` /
`query3d.sweep`, typed results, named leaf/group refs, one dual-exit root
with `view-3d` plus `view-2d` diagnostic markers). The historical PLAN-877
v3/v4 files (`scene.agscene`, `segment.at`, `sweep.at`,
`variants/segment-changed.at`) stay in place byte-preserved as provenance —
this migration does not delete or rewrite them, keeps the root
`engine-lock.json` untouched, and does not settle the AG009 D-03 gap (the
historical runner `498ce814…` remains missing-on-machine; the legacy
`acceptance.json` keeps justifying the historical record).

## Layout

- `src/` — the authored modules (the only files a content author edits):
  `segment.at` / `sweep.at` / `segment-changed.at` are the three declared
  entry programs (the changed variant differs only in `var reach = 2.0`);
  `resources.at` reads the original two-parts GLB in place from
  `../assets/` (sha-pinned, MIT, license record under the repo
  `licenses/`). Module resolution is entry-directory-flat: every entry
  shares `src/`.
- `generated/` — frozen outputs of the fixed
  `node2d-lower --profile queries-3d` tool (world.at / scene.agscene /
  identity.json / closure/ / assets/), one directory per declared variant
  (engine-locks/auto-ui-039.json). Never hand-edit: any used `src` change
  invalidates Ready and requires exact re-preparation and re-acceptance.

## Legacy parity

- All object values are reproduced exactly (translation/scale/yaw/pitch/
  rgba/visible/parent/resource; the group keeps translation (1,0,0)). The
  fixed lower assigns new row ids: document ids are group=1, actor=2,
  target=3, door=4, far=5, marker=6, point marker=7 (identity.json roles
  give the zero-based query ordinals: movers=0, actor=1, target=2, door=3,
  far=4, marker=5, point=6). Legacy doc ids were group=10, actor=1,
  target=2, door=3, marker=4, far=5, point=6. The marker formula
  (-100 + node*5) is preserved verbatim, so a far-target hit displays the
  mapped ordinal (marker x -80 instead of the legacy -75; actor/target/door
  ordinals coincide numerically). The verifier oracle asserts the
  bidirectional mapping.
- Original behavior semantics are preserved verbatim: the group moves by
  input * 3 * dt only while space 3 is held; the target is written 0, the
  segment is cast, the point is re-read after the 0.5 write (the engine
  returns the original snapshot - the stale comparison drives the marker
  visibility), the second query drives the marker formulas and the door;
  `point_marker.x` uses the second query's point (legacy line 25). The
  sweep entry keeps the original per-tick displacement semantics: dx =
  input.x * speed with NO dt multiplier, the parent group receives its own
  same-value write before the query (samecallback dirtyworld convention),
  the actor is moved by the t/overlap/clearance-clipped displacement, the
  sweep origin is re-read after the move for the snapshot gate, and
  markers/door update only on nonzero displacement. Behavior api derives
  from content per PLAN-039 §4: segment/segment-changed lower to
  autographics.behavior/3, sweep to autographics.behavior/4 - exactly the
  legacy v3/v4/v3 script families.
- The OS-probe phases of the legacy 14-phase checker stay named pending
  (docs/plans 009 §9/§10 and the content spec); OS input automation stays
  paused and no receipt claims them as run.

## Operate

```
python tools/gallery.py launch g05/3d --engine <039-runner>                    # segment
python tools/gallery.py launch g05/3d --engine <039-runner> --variant sweep
python tools/gallery.py launch g05/3d --engine <039-runner> --variant segment-changed
```

Input: hold Space-plane arrows (space 3) to move the moving group (segment)
or drive the swept displacement (sweep); the segment cast and the swept AABB
run on the real behavior/3/4 runtime every tick. Acceptance:
`previews/g05-queries/acceptance-node3d-queries.json` (auto-ui-039
source-build lock) closes the nine legacy obligation families Q01..Q09 plus
the Q10 real-difference family on the new chain.
