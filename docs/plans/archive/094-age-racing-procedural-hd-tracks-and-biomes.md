# PLAN-094: Concept Art + AGE 3D Procedural HD Tracks & 7-Biome Scenery

- **Status**: Archived
- **Track**: Racing HD Overhaul Phase 3 (`docs/design/games/racing-hd-overhaul.md`)

## Checklist
- [x] **T1 (7-Biome Concept Art & GPU Track PBR)**: Create 7 biome concept art sheets under `concept_art/biomes/` and bake `asphalt_wet` + `weathered_concrete` PBR tile sets (`4x4` / `2x2` fine tiling in `tools/rally/mesh.py`).
- [x] **T2 (Track Architecture & AGE 3D Procedural Scenery)**: Upgrade `tools/rally/tracks.py`, `biomes.py`, `procedural_scenery.py`, and `emit.py` for 8 procedural `entities.age3d.json` worlds (Garage + 7 stages).
- [x] **T3 (Full World Tour & Wave 2 Parity)**: Pass `age-asset validate` (8/8), `age-asset check` (3/3), `verify_f1_rally_world_tour.py`, and Wave 2 `av/ac/a2r` parity (`max_channel_diff = 0`).

## Goal
Upgrade every track circuit, garage showroom, and 7-biome landscape in `showcases/ai-3d-games/arcade_rally_3d/` from low-poly placeholder primitives to concept-art-driven HD motorsport architecture using AGE 3D's native procedural 3D pipeline (`asset3d` / `age-asset` / `entities.age3d.json`):
1. **Biome Concept Art**: Generate 7 environment & architectural concept illustrations under `concept_art/biomes/` (`prism_coast.png`, `azure_canyon.png`, `skyway_coaster.png`, `dune_sea.png`, `neon_metropolis.png`, `verdant_plains.png`, `sky_isles.png`).
2. **GPU-Baked Track PBR + Circuit Hardware (`tools/rally/tracks.py`, `mesh.py`)**: Bake seamless `asphalt_wet` & `weathered_concrete` PBR maps via `age-asset.exe bake`, tile 4x4 fine-grain tarmac & 2x2 concrete normal/ORM/albedo textures on road decks and viaduct barriers, and upgrade guardrails with steel support posts, glowing biome LED safety strips, chamfered twin-column viaduct piers, F1 5-light start gantry, and ribbed truss portal arches.
3. **AGE 3D Procedural HD Scenery (`tools/rally/procedural_scenery.py` -> `entities.age3d.json`)**: Author modular AGE 3D procedural `.age3d.json` landmarks (including animated `rigs`: spinning coastal & alpine wind turbines, rotating canyon radar observatory, glowing skyway beacons, desert solar arrays, cyberpunk holo-towers, and levitating sky-isle crystal rings) + Garage showroom stanchions, strictly validated with `age-asset.exe validate` / `check` and spline-clearance checked (`avg_frame_ms < 16.6`).

## Acceptance & Verification Results
- **Concept Art**: All 7 wide-angle biome illustrations inspected and checked into `concept_art/biomes/`.
- **AGE 3D Validation & Checks**: All 8 `entities.age3d.json` manifests (Garage + 7 stages) passed `age-asset.exe validate` (`passed: true`); 3 representative hero recipes (`coast/grandstand`, `neon_metropolis/holo_spire`, `sky_isles/crystal_ring`) passed `age-asset.exe check` (`passed: true`) and visually inspected.
- **Full World Tour Suite (`python tools\verify_f1_rally_world_tour.py`)**:
  - `PASS F1.13 World Tour (9 Cars + 7 Biomes + 4 Cameras)` (`478.081s`, exit code `0`):
  - Garage: `9 cars (14.199 MB), 5.48ms/f` (`182.5 fps`); 4 cameras: `7.73–8.67ms/f`.
  - Stage 1–7 Easy (1ST, `0 respawns`): `[53.48s, 66.17s, 112.88s, 71.55s, 81.62s, 69.05s, 70.95s]`.
  - Stage 1–7 Normal (`0 respawns`, full AI packs `6, 6, 4, 8, 10, 7, 5`): `[P1/6 53.48s, P1/6 66.17s, P1/4 112.88s, P1/8 71.55s, P1/10 81.62s, P1/7 69.05s, P1/5 70.95s]`.
  - Stage 1–7 Frame Performance: `4.97–11.69ms/f` (`FPS=[168.1, 157.1, 201.1, 113.2, 85.5, 94.3, 159.9]`), `AC=237.0 fps`.
- **Wave 2 `av/ac/a2r` Parity**: `RALLY_PARITY_OK cases=7 max_channel_diff=0 local_files=58` (all 7 `rally-*` states + physics/effects oracles + `arcade_rally_3d/showcase.json` CC0 `local_files` sha256 check).
