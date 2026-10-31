# G08 — Runtime follow/orbit cameras with co-published motion (plan875 consumer)

- Purpose: consume the PLAN-875 delivered public `runtime_camera2d/1` and
  `runtime_camera3d/1` capabilities as-is: one Run-owned camera per run,
  configured from the user source, publishing in the same tick as the actor.
- Capability: C08 (runtime cameras). Single character + single camera finite
  service only — no multi-camera, no cutscene, no post effects.
- Subentries: `g08/2d` (follow/clamp/letterbox), `g08/3d` (orbit/zoom/
  camera-relative walk). Scenes and scripts are byte-identical consumers of
  the frozen engine samples (runtime-camera/two|three/layout_a.agscene,
  main.at, main-alt.at); provenance is the frozen git@1cc68aba0 blob hashes in
  `engine-locks/plan875.json`.
- Engine: this example pins `engine-locks/plan875.json` (AG commit 1cc68aba0,
  runner sha256 printed in that lock). `gallery.py launch` refuses any other
  engine binary for these subentries.
- Operate: `python tools/gallery.py launch g08/2d --engine <runner>` (or
  `g08/3d`); press Run.
  - 2D: A/D or arrows move; the follow center clamps into the source rect
    x[0,30] y[-4,12] (center x stays inside [6,24]); the 12x8 viewport
    letterboxes into the 800x380 game child (570x380 content, 115px side bars
    drawn with the clear color).
  - 3D: W/S walk relative to the orbit basis (world motion rotates with the
    camera), A/D strafe; mouse wheel zooms 1.1 per notch inside [4,12]; LMB
    drag orbits 0.25 deg per pixel (pitch ceiling 75); Space jumps, Esc/Stop
    returns to editing. Enter re-actions but is not a game restart claim.
- Frozen camera configs (owned by the user sources): 2D rect x[0,30] y[-4,12]
  viewport 12x8; 3D orbit distance 8, pitch 45, perspective.
- Second configuration contrast: `main-alt.at` differs only in camera config
  (2D: rect x[4,26] y[-2,10] viewport 8x6 -> 506.67x380 content, ~146.67px
  bars; 3D: distance 6, pitch 30, orthographic size 16). Swap main.at <->
  main-alt.at and Run again — the projection really changes from the source;
  no engine rebuild involved.
- Modify & restore: edit the `ag_camera_follow_2d` / `ag_camera_orbit_3d`
  arguments in `main.at` and Stop -> Run again; restore by restoring the
  original files (byte equality against the lock-bound hashes is the
  acceptance gate — `gallery.py validate --all` fails on drift).
- Pause/Stop semantics: while paused a dispatched input moves nothing; Stop
  restores the opened scene unchanged; a fresh Run starts at the original
  position.
- Acceptance: windowless consumer adapter (`checks/gyb/`, run via
  `python tools/verify_gyb.py`) drives the actual files through the public
  loader → real Auto → Host publish → offscreen GPU capture; camera frames are
  checked against an independent view-projection oracle; records land in
  `previews/g08-runtime-cameras/acceptance.json` with per-source hashes. Real
  mouse/keyboard OS routing for this runner/project was NOT re-measured (OS
  automation paused); the historic 875 evidence covers the unchanged engine
  router only.
- Platforms: verified on windows-native-x64 only; every other platform is
  untested. Engine acquisition: the separate fixed engine package for this
  lock, or rebuild with `cargo build --locked --offline --bin
  autographics-authoring` from the pinned consumer sources.

- PLAN-008: `g08/2d` is now authored as Node2D modules in `2d/src/`
  (camera-2d) with an explicit declared `camera2d` (main bounds x[0,30]
  y[-4,12] view 12x8; alt x[4,26] y[-2,10] view 8x6 as the declared twin).
  See `2d/README-node2d.md`; the historical 2d scene+script files stay
  byte-preserved and `g08/3d` keeps the legacy chain. Acceptance:
  `previews/g08-runtime-cameras/acceptance-node2d.json` (8 B08 obligations:
  clamp, follow-within-clamp, same-tick co-publication, letterbox bars,
  windowless PNG, paused no-motion, alt projection, alt letterbox differs).
