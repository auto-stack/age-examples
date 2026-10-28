# G07 — 3D character run/jump on a fixed direction basis (plan875 consumer)

- Purpose: consume the PLAN-874/875 delivered public `character3d/1` capability
  as-is: two 3D layouts under one fixed horizontal basis (Forward
  F=(0,0,-1), Right R=(1,0,0)), with the speed 4 -> 5 source-change contrast.
- Capability: C07 (3D character on a fixed direction basis). This is a static
  placeholder外形 — model visual orientation/animation/textures are NOT claimed.
- Subentries: `g07/layout-a` (continuous ground + x wall), `g07/layout-b`
  (same walk with a pit in front). Scenes and scripts are byte-identical
  consumers of the frozen engine samples (character3d/layout_a|layout_b.agscene,
  main.at, main-fast.at); provenance is the frozen git@1cc68aba0 blob hashes in
  `engine-locks/plan875.json`.
- Engine: this example pins `engine-locks/plan875.json` (AG commit 1cc68aba0,
  runner sha256 printed in that lock). `gallery.py launch` refuses any other
  engine binary for these subentries.
- Operate: `python tools/gallery.py launch g07/layout-a --engine <runner>`;
  the editor opens with the character script bound; press Run; A/D or arrows
  strafe, W/S walk forward/back along the FIXED basis, Space jumps
  (edge-triggered: holding Space does not re-jump), Esc/Stop returns to
  editing. Normal launch takes no probe flags and no OS automation.
- Frozen gameplay semantics (owned by the user source `main.at`): four-way +
  normalized diagonal movement (0.7071 per component), speed 4, gravity 20,
  jump 8, clearance 0.002; z wall at x=6 stops +x movement at the finite
  contact envelope; layout-a supports standing, layout-b drops the same run
  into the pit.
- Source-change contrast: swap `main.at` <-> `main-fast.at` (only
  `speed` 4.0 -> 5.0 differs) and Run again — the displacement per tick really
  changes; no engine rebuild involved.
- Modify & restore: edit `main.at` parameters and Stop -> Run again; restore
  by restoring the original files (byte equality against the lock-bound hashes
  is the acceptance gate — `gallery.py validate --all` fails on drift).
- Acceptance: windowless consumer adapter (`checks/gyb/`, run via
  `python tools/verify_gyb.py`) drives the actual files through the public
  loader → real Auto → Host publish → offscreen GPU capture; records land in
  `previews/g07-character3d/acceptance.json` with per-source hashes. Real
  keyboard/mouse OS routing for this runner/project was NOT re-measured (OS
  automation paused); the historic 874 evidence covers the unchanged engine
  router only.
- Platforms: verified on windows-native-x64 only; every other platform is
  untested. Engine acquisition: the separate fixed engine package for this
  lock, or rebuild with `cargo build --locked --offline --bin
  autographics-authoring` from the pinned consumer sources.
