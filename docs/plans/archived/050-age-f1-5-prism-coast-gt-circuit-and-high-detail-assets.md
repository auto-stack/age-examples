# PLAN-050: Prism Coast GT Full-Scale Seamless Circuit & High-Detail Assets

**Status**: Completed & Verified  
**Target Repo**: `age-examples` (`D:\autostack\age-examples\.worktree\plan-050`, branch `plan-050`)  
**Paired Plan**: `auto-ui/PLAN-192`  
**Design Ref**: [age-3d-flagship-playability-overhaul.md](../../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md)

## Scope
1. **Full-Scale Seamless Circuit Spline & 3D Assets (`tools/generate_wave2_showcase_assets.py` + `tools/rally_gt_builder.py`)**
   - Single-source smooth Catmull-Rom closed circuit spline (~720m lap, `18m` wide tarmac, `R >= 42m` sweeping curves, gentle elevation `<= 8 deg`).
   - `assets/coast-circuit.glb`: 200-segment seamless swept asphalt deck with embedded `1024x1024` tarmac texture (`TEXCOORD_0` + `baseColorTexture`), continuous beveled red/white curbs, sculpted guardrails, box-girder underside & piers, curved Rainbow Skybridge arches, and checkered Start/Finish gantry.
   - `assets/coral-arrow.glb` + `assets/rival-{azure,gold,emerald}.glb`: sculpted GT supercar (~3,500-5,500 tris, smooth normals, curved glass greenhouse, widebody fender arches, side intakes, rear diffuser, swan-neck dual-plane wing, quad exhausts, sharp LED lamps; rivals include baked wheels).
   - `assets/wheel.glb`: detailed X-axle alloy wheel + smooth tire + 5 Y-spokes + brake disc + caliper.
   - `assets/coast-scenery.glb`: sculpted islands, curved multi-frond palm trees, banded lighthouse, multi-tier grandstands, and high-visibility corner chevrons.
   - Keep `arena_fps_bot` assets bit-for-bit untouched; keep GLB count `<= 8` (`7` GLBs total); update `assets/LICENSE.md` & `showcase.json`.
2. **Scene, Manifest, Verification & Release Binary (`arcade_rally_3d`, `verify_wave2_gate.py`, `verify_f1_rally_playable.py`)**
   - Update `src/resources.at`, `src/main.at` (lean node count, seamless circuit physics `trimesh`, tuned suspension/chassis, cinema chase camera, `fog3d`, aligned `pt_x/pt_y/pt_z`, aligned checkpoint sensors & `lap_indicator`), and `game.json`.
   - Synchronize `tools/verify_wave2_gate.py` `RALLY_*` coordinates to the full-scale circuit and upgrade `tools/verify_f1_rally_playable.py` with `avg_frame_ms < 16.6` (60+ FPS) gate.
   - Refresh `arcade-rally-3d.exe` from `auto-ui/PLAN-192` release binary.

## Verification Gates
- `python tools/generate_wave2_showcase_assets.py` -> `Verified circuit: lap=721.2m, min_radius=31.4m, max_slope=5.9deg`; `arena_fps_bot` untouched.
- `python tools/verify_f1_rally_playable.py` -> **`PASS F1 Rally playable: backend=av, fps=159.0 (6.29ms/f), peak=125.6 km/h, drift_peak=0.09, sector=1, place=1/4 (4.016s)`**
- Visual inspection of `01_countdown.png` and `02_drive_drift_boost.png` -> confirmed seamless 18m asphalt & curbs, zero gaps, detailed GT supercar + 5-spoke wheels, wide sweeping Turn 1, crisp 2D HUD.
- `python tools/verify_wave2_gate.py --controls --player-bin D:\autostack\.wt\age-w3-target\driver\release\age-scene-player.exe` -> **`PASS Wave 2 gate: 15 paired states, max channel diff 0, 331.883s`** (all 15 AV/AC/A2R parity cases, 4 negative checks, `verify_wave1_gate`, `verify_threejs_w2_1..3`, and `gallery`).
