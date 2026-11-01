# G05 — segment and sweep query lab

- Purpose: demonstrate the two public query families — nearest-hit segment
  casts and swept AABB movement with stop clearance — against a fixed target
  set, in 2D and 3D.
- Capability: C05 (bounded queries/motion).
- Subentries: `g05/2d`, `g05/3d`.
  - `g05/2d` consumes the delivered auto-ui/PLAN-021 queries-2d authoring
    chain (see `g05-2d/README-node2d.md`): the behavior lives in plain
    `use` modules and node-local `model/view-2d/on` sources under
    `g05-2d/src/`; the frozen generated worlds live under `g05-2d/generated/`
    and three variants are explicitly declared in `example.json` —
    `segment` (reach 20, default), `sweep` (speed 100, clearance 0.02,
    origin-snapshot re-read gate) and `segment-changed` (reach 10, the
    real-difference control). The original scene objects (actor circle,
    AABB target, hit marker/door, point marker, far target) are reproduced
    value-for-value; the marker display formulas are the original ones.
  - `g05/3d` keeps its legacy v3/v4 scripts and the root engine lock,
    byte-preserved.
- Operate: `python tools/gallery.py launch g05/2d --engine <021-runner>`
  (default segment) or with `--variant sweep` / `--variant segment-changed`.
  The actor moves with Space-plane arrows; markers display hit node/t/point/
  normal, the door object shows hit/no-hit.
- Acceptance: `previews/g05-queries/acceptance-node2d.json` (auto-ui-021
  source-build lock) closes the nine legacy obligation families Q01..Q09 plus
  the added Q10 real-behavior-difference and Q11 public variant routing on
  the new chain: independent f32 slab/swept oracles, GPU marker/door/changed
  pixel evidence, source-build identity/closure/reopen, named negatives
  (stale/wrong-kind tokens, the 33rd charged credit, damaged closure
  rejection). The legacy `acceptance.json` keeps justifying `g05/3d` and the
  historical 2d record; the OS-probe phases of the legacy 14-phase segment
  checker are named pending in the delivery plan (docs/plans, 009 §9/§10) and
  the content spec (docs/specs/auto-graphics/gallery-node2d-queries.md) —
  OS input automation stays paused, no receipt claims them as run.
- Supports: finite AABB segment/sweep, nearest hit, closed-interval
  boundaries, start overlap, no-hit, contact with clearance. Rejects/does
  not claim: infinite rays, triangle-exact mesh picking, full physics,
  dynamic solids.
- Modify & restore: edit the authored modules under `g05-2d/src/` (parameters
  live in the entry `model`: reach/speed/clearance) and regenerate with the
  fixed generator — any used source change invalidates Ready and requires
  exact re-preparation and re-acceptance. `g05-3d/variants/` keeps the
  reviewed legacy baselines.
