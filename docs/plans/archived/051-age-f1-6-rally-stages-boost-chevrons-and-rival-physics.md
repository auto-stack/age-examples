# PLAN-051: AGE F1.6 Multi-Stage 3D Tracks, Glowing Boost Chevrons, Rich Scenery & Rival Physics

**Date**: 2026-12-12  
**Status**: Completed  
**Upstream Plan**: `auto-ui/PLAN-193`

## Checklist
- [x] Upgraded `tools/rally_gt_builder.py` to support banked 3D spline frames `(x, y, z, bank_deg)` driving both visual GLBs and physics `trimesh`.
- [x] Added high-visibility glowing 3D forward chevron boost pads (`>>>`) + boost gate pylons + pulsing emissive speed-bars + richer coastal skyline, mountains, cable-stayed bay bridge, and yachts across all 3 scenery GLBs (`<= 16` parts/GLB).
- [x] Built 3 playable stages (`src` Prism Coast Beginner `721.2m` / `elev=5.7m`, `stages/azure_canyon` Intermediate `769.2m` / `elev=20.4m`, `stages/skyway_coaster` Expert 3D `1169.3m` / `elev=30.7m` banked spiral & `21.8m` figure-8 overpass).
- [x] Fixed Stage 1 player vs rival speed balance (`linear_damping: 0.11`, `max_engine_force: 680.0`), staggered rivals clear of `boost_zone`, and attached `kinematic` `rigidBody3d` + `collider3d` to `rival_1..3`.
- [x] Updated `game.json` `"stages"` array & `showcase.json`, regenerated all stage assets via `--emit-scene`.
- [x] Updated `tools/verify_f1_rally_playable.py` to verify all 3 stages (`av`) + Stage 1 (`ac`), visually inspected screenshots, and passed `verify_wave2_gate.py --controls`.

## Verification Results
- `verify_threejs_w2_2.py --controls`: `PASS W2-2 physics and deterministic replay in 5.799s`.
- `verify_f1_rally_playable.py`: `PASS F1.6 Rally (3 stages): S1=201.8fps/210.0kmh S2=193.5fps/195.9kmh S3=193.5fps/168.5kmh AC=489.2fps (7.961s)`.
- `verify_wave2_gate.py --controls`: `PASS Wave 2 gate: 15 paired states, max channel diff 0, 267.967s`.
