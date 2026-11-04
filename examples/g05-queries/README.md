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
  - `g05/3d` consumes the delivered auto-ui/PLAN-039 queries-3d authoring
    chain (see `g05-3d/README-node3d-queries.md`): one dual-exit root per
    variant (view-3d world + view-2d diagnostic markers) under `g05-3d/src/`,
    frozen generated worlds under `g05-3d/generated/`, three variants
    declared in `example.json` — `segment` (reach 4, default), `sweep`
    (speed 10, clearance 0.002, no-dt displacement, parent same-value write,
    origin-snapshot re-read gate) and `segment-changed` (reach 2, the
    real-difference control). The original GLB parts, dynamic group, door
    and 2D diagnostic markers are reproduced value-for-value under the
    documented row mapping; the legacy v3/v4 scripts, legacy scene and the
    root engine lock stay byte-preserved as provenance.
- Operate: `python tools/gallery.py launch g05/2d --engine <021-runner>`
  and `python tools/gallery.py launch g05/3d --engine <039-runner>` (default
  segment) each with `--variant sweep` / `--variant segment-changed`.
  The actor moves with Space-plane arrows; markers display hit node/t/point/
  normal, the door object shows hit/no-hit.
- Acceptance: `previews/g05-queries/acceptance-node2d.json` (auto-ui-021
  source-build lock) closes the nine legacy obligation families Q01..Q09 plus
  the added Q10 real-behavior-difference and Q11 public variant routing on
  the 2d chain, and `previews/g05-queries/acceptance-node3d-queries.json`
  (auto-ui-039 source-build lock) closes Q01..Q09 plus Q10 on the 3d chain:
  independent f32 slab/swept oracles, GPU marker/door/changed pixel
  evidence, source-build identity/closure/reopen, named negatives
  (stale/wrong-kind tokens, the 33rd charged credit, damaged closure
  rejection). The legacy `acceptance.json` keeps justifying the historical
  3d record; the OS-probe phases of the legacy 14-phase segment checker are
  named pending in the delivery plans (docs/plans 009 §9/§10, 017 §10) and
  the content specs (docs/specs/auto-graphics/gallery-node2d-queries.md,
  gallery-node3d-queries.md) — OS input automation stays paused, no receipt
  claims them as run.
- Supports: finite AABB segment/sweep, nearest hit, closed-interval
  boundaries, start overlap, no-hit, contact with clearance. Rejects/does
  not claim: infinite rays, triangle-exact mesh picking, full physics,
  dynamic solids.
- Modify & restore: edit the authored modules under `g05-2d/src/` and
  `g05-3d/src/` (parameters live in the entry `model`: reach/speed/clearance)
  and regenerate with the fixed generator per chain — any used source change
  invalidates Ready and requires exact re-preparation and re-acceptance.
  `g05-3d/variants/`, the legacy `g05-3d` scene/scripts and the root lock
  keep the reviewed legacy baselines.
