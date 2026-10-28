# G06 — 2D character run/jump (861 consumer)

- Purpose: consume the PLAN-861 delivered public 2D character capability as-is:
  two solid layouts and the speed 4 -> 5 source-change contrast.
- Capability: C06 (input / 2D character).
- Subentries: `g06/layout-a` (step layout), `g06/layout-b` (pit layout). Scenes
  and scripts are byte-identical consumers of the frozen engine samples
  (layout_a/layout_b.agscene, main.at, main-fast.at); provenance is the frozen
  commit blob hashes in the plan baseline.
- Operate: launch opens the scene with the character script bound; press Run;
  A/D or arrows move, Space jumps, Enter restarts, Esc/Stop returns to editing.
  Text fields keep keyboard focus (no game input while typing).
- Acceptance oracle: the 861 window probe phase machine (10 phases, real OS
  keyboard) runs on these projects with runner-bound reports: held-move
  displacement, jump peak ~0.5+8^2/2g, blur clears held keys, Stop restores;
  layout-a lands, layout-b falls into the pit under identical input; main.at
  vs main-fast.at (speed 5) produce genuinely different displacements.
- Supports: single 2D character, static AABB solids, jump edge semantics
  (no double jump, no buffered jumps), ground/wall/ceiling/final-support,
  Stop/new-run isolation. Rejects/does not claim: cameras, full gameplay,
  3D characters, dynamic solids.
- Modify & restore: edit `main.at` parameters (speed/gravity/jump) and Stop ->
  Run again; `main-fast.at` is the reviewed speed-5 contrast; restore by
  restoring the original files (byte equality is the gate).
