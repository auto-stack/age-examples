# PLAN-093: Glare-Free 8-Angle Hard-Surface 9-Car Remake

- **Status**: Archived
- **Track**: Racing HD Overhaul Phase 2 (`docs/design/games/racing-hd-overhaul.md`)

## Checklist
- [x] **T1 (8-Angle Matte References)**: Generate 18 glare-free matte flat-diffuse references (`ortho_4view_matte.png`, `perspective_4view_matte.png`) across all 9 cars under `concept_art/<car_id>/`.
- [x] **T2 (Delit 2K PBR Atlas & Blender Hard-Surface)**: Upgrade `tools/rally/extract_blueprints.py` (pure delit paint + crisp CAD shutlines + 2x2 carbon + hex mesh) and `tools/rally/blender_cars_hd.py` (`SubD` coachwork, arched pillars, LED DRLs, aero wings, wheel clearance).
- [x] **T3 (Verification)**: Pass `verify_cars.py --repro` (9/9 cars, `[2048, 2048]`), visually inspect all 9 Garage renders, `--smoke-garage-cycle`, and Stage 1 `laferrari` drive smoke.

## Goal
Eliminate baked studio specular reflections and shape distortion across all 9 playable cars in `showcases/ai-3d-games/arcade_rally_3d/` by replacing glossy turnaround photo-projection with:
1. **8-Angle Matte Flat-Diffuse Unlit References** per car (`ortho_4view_matte.png` + `perspective_4view_matte.png`: Left Side, Top Plan, Front, Rear + Front-3/4, Rear-3/4, High-3/4, Headlamp/Intake Detail) under flat overcast ambient lighting with zero specular glare or shadows on pure `#FFFFFF` background.
2. **Specular-Free Delit PBR Material Atlas (`tools/rally/extract_blueprints.py` v2)**: Pure delit automotive metallic paint + crisp vector livery/two-tone + crisp CAD panel-gap AO/normal grooves + dedicated 2×2 carbon twill, hex honeycomb grille, smoked glass, pillar trim, Alcantara interior, brushed metal, dark liner, and LED emissive swatches — zero raw photo projection on curved bodywork.
3. **True Multi-Part Hard-Surface + Creased SubD Blender 5.3 Builder (`tools/rally/blender_cars_hd.py` v2)**: Separate sculpted lower body with raised fender haunches & scalloped side coves, mathematical wheel-arch clearance guard (`circle_top + 0.045`), curved dome-conforming cockpit glass greenhouse + A/B/C pillars + Spyder interior, recessed front fascia intakes + honeycomb grilles + car-specific 3D LED DRL headlamps, Kamm-tail rear grille/diffuser/taillights/exhausts, cambered airfoil wings, and forged wheels.

## Verification Results
- **All 9 Cars Extracted (`python -m tools.rally.extract_blueprints`)**: All 9 processed in `matte_8view` mode with repo-relative POSIX texture paths in `blueprint_profile.json`.
- **Automated GLB Verification (`python tools\rally\verify_cars.py --repro`)**:
  - `ok: true`, `count: 9`, all embedded albedo `[2048, 2048]`, `arch_min_r: 0.3888 >= 0.365` across all 9 cars.
  - Per-car body tris `[20018..22148]` (`<= 60000`), wheels `[2660..4860]` tris, deterministic `repro_sha256` verified (`coral_arrow.glb = a122088a7f28141c932c1484e7ffc4d2699a341a90fc05f479f68a53b8963e8a`, `coral_arrow-wheel.glb = a880748eaf4b5a315977b74f211114a18a20731c891cb2cef5e5d839eab4895b`).
- **Live In-Game Rendering & Smoke**:
  - All 9 Garage turntable screenshots visually inspected via `read_file`: zero baked white specular streaks, zero UV projection seams, zero wheel arch clipping, crisp car-specific identities & liveries, Garage `8.47–12.76ms/f`.
  - `--smoke-garage-cycle`: 9 unique frame hashes, `garage_rotation_changed: true`, `avg_frame_ms: 1.58ms`.
  - `--stage 1 --car laferrari --seed 7 --smoke-frames 180 --smoke-rally-drive`: `avg_frame_ms: 5.93ms`, `rally_peak_speed: 195.87 km/h`, `wall_hits: 0`, `respawns: 0`, visually inspected.
