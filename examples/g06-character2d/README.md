# G06 — 2D character run/jump (861 consumer)

- Purpose: consume the PLAN-861 delivered public 2D character capability as-is:
  two solid layouts and the speed 4 -> 5 source-change contrast.
- Capability: C06 (input / 2D character).
- Subentries: `g06/layout-a` (step layout), `g06/layout-b` (pit layout).
  PLAN-008: both are authored in the shared `2d/src/` project on the
  delivered auto-ui/PLAN-019 chain (character-2d) — ONE `walkjump.at` Player
  module consumed by both layouts via plain `use`; generated worlds under
  `2d/generated/<layout>/`. See `2d/README-node2d.md`. The historical
  `layout-a/` and `layout-b/` scene+script files stay byte-preserved.
- Operate: `python tools/gallery.py launch g06/layout-a --engine <exe>` with
  the 019 source-build runner (`engine-locks/auto-ui-019.json`); press Run;
  A/D or arrows move, Space jumps, Esc/Stop returns to editing. Declared
  variants: `--variant fast` on layout-a (the speed-5 twin).
- Acceptance oracle (PLAN-008): `previews/g06-character2d/acceptance-node2d.json`
  — the 10 B06 obligations + V05 budget/lifecycle oracles close through real
  public-Host input replay with independent discrete f32 trajectory oracles
  (walk/jump/apex/landing/no-double-jump per tick, layout-b true pit fall,
  speed 4->5 exactly 30*dt apart, tick cost exactly 30, 20 fresh Run/Stop
  cycles). The historical 861 OS-probe receipts stay bound to the old bytes;
  no focus-stealing probe was re-run for the migration.
- Supports: single 2D character, static AABB solids, jump edge semantics
  (no double jump, no buffered jumps), ground/wall/ceiling/final-support,
  Stop/new-run isolation. Rejects/does not claim: cameras, full gameplay,
  3D characters, dynamic solids.
- Modify & restore: edit `main.at` parameters (speed/gravity/jump) and Stop ->
  Run again; `main-fast.at` is the reviewed speed-5 contrast; restore by
  restoring the original files (byte equality is the gate).
