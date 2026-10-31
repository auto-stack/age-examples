# G03 — hierarchy and inheritance

- Purpose: same-dimension parent/child groups; moving or hiding a parent moves
  or hides all descendants; stopping play restores the editing view.
- Capability: C02 (hierarchy/visibility/translation).
- Subentries: `g03/2d` and `g03/3d`, each `scene.agscene` (root group -> child
  group -> objects) plus a read-only behavior-v4 observer script (`main.at`).
- Operate: launch opens the editing view; press Run to play (observer script
- PLAN-008: `g03/2d` is now authored as Node2D modules in `g03-2d/src/`
  (scene-2d, behavior=null) with declared variants v-parent/v-hidden; deep
  world coordinates are layered f32 sums by the hierarchy service and
  ancestor visibility is the AND rule. See `g03-2d/README-node2d.md`; the
  historical scene JSON stays byte-preserved. Acceptance:
  `previews/g03-hierarchy/acceptance-node2d.json` (6 B03 obligations).

  reads world transforms/visibility; it mutates nothing), then Stop — the
  scene file and editing content are unchanged.
- Acceptance oracle: parent-moved variant changes descendant world coordinates
  (`--inspect` world values, +/-1e-3); hidden-parent variant changes the
  rendered capture and the descendant region becomes background; play run
  leaves document hash identical (Stop restore); engine hierarchy probe
  (real OS drag + save -> reopen equality) validates the underlying mechanics.
- Supports: same-dimension parenting, translation inheritance, visibility
  inheritance, Stop restore. Rejects/does not claim: cross-dimension
  parenting, generic TRS/rotation writers, runtime topology changes.
- Modify & restore: variants live in `<project>/variants/`; restore by deleting
  them.
