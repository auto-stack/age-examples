# Racing HD Overhaul — Design Document (L2)

## Overview
Upgrade `showcases/ai-3d-games/arcade_rally_3d` (`Prism Coast Rally // World Tour`) across physics stability, multi-angle glare-free high-precision vehicle manufacturing, and AGE 3D (`asset3d` / `age-asset`) procedural HD track & 7-biome scenery overhaul.

---

## Architecture & Phased Plan Breakdown

### Phase 1 — Track-Edge Anti-Stuck Physics & `asset3d` Runtime Integration (`auto-ui/PLAN-235` + `age-examples/PLAN-090`)
1. **Root Causes of Barrier Wedging**:
   - Sharp rectangular `coachwork` `box` corners (`±0.84, ±1.75`) snag wall triangles when colliding obliquely (`30°–75°`).
   - `floor_w == wall_w` lets outer tires lose downward raycast support or clip into vertical barrier faces right at the wall base.
   - Rapier barrier contacts against wall-face friction or head-on nose overlap keep outward force pinned unless tangential redirection and peel-off yaw assist are applied.
2. **Engine Solution (`auto-ui/PLAN-235`)**:
   - Port `asset3d` / `age-asset` / `entities.rs` / `hard_surface.rs` / `procedural_pbr` cleanly alongside `plan-234` (`TriMeshFlags::FIX_INTERNAL_EDGES`, `1 GiB` scene mount budget, LUT mipmaps).
   - Add `PhysicsWorldState::assist_barrier_glide` (`physics3d/vehicle.rs`), `LightingEnvSession::assist_vehicle_barrier_glide`, `RaceDirector::player_edge_penetration`, and wire it into `rally_sync_scene`: removes outward normal velocity, redirects `65%` along track tangent, separates penetration inward, and applies a bounded peel-off yaw torque.
3. **Track & Chassis Collider Solution (`age-examples/PLAN-090`)**:
   - Replace sharp `box` `coachwork` in `tools/rally/emit.py` with a 16-vertex tapered octagonal boat-hull `convex_hull` (wider waist `±0.92` beyond wheels `±0.88`, 45° chamfered front/rear bumpers `±0.52` at `z = ±1.78`, `friction: 0.0`, `offset: (0.0, 0.08, 0.0)`).
   - Upgrade `build_physics_trimesh` in `tools/rally/spline.py`: `wall_w = half_width + 0.82`, extend `floor_w = wall_w + 2.50` under barriers so tires stay grounded, and float barrier lower lip to `+0.14m` so tire raycasts never strike vertical wall faces.

### Phase 2 — Glare-Free 6–8 Angle Multi-View Hard-Surface 9-Car Remake (`PLAN-091`)
1. **De-Glaring Concept & Texture Inputs**:
   - Replace glossy studio reflection photos with matte clay-like flat ambient diffuse orthographic views (no floor shadows, no specular hotspots, no studio softbox highlights), supplemented by HSV/LAB luminance specular suppression (`delight_orthographic`) so diffuse `albedo_2k` carries zero baked white glare stripes!
2. **True Multi-Angle (6–8 Views) Reference Capture**:
   - Extend per-car concept kit beyond 2x2 (`front/back/left/right` + `top/3-quarter-front/3-quarter-rear/detail` = 6–8 views) for higher-accuracy roofline, haunch curvature, fender flare, intake pocket, and bumper chamfer reconstruction.
3. **Hard-Surface Multi-Part Blender 5.3 Sculpt**:
   - Upgrade `blender_cars_hd.py`: clean `SubD level=2` (~24k–38k tris) split cleanly into recessed glasshouse/windshield, panel-gapped hood/doors/fenders, crisp A/B/C pillars, recessed headlight housings, aero inlets, wing elements, diffuser strakes, and deeper 5-bolt wheels + caliper assemblies.
   - Validate 1 hero benchmark car in-game first, then batch all 9 cars cleanly.

### Phase 3 — Concept Art + AGE 3D Procedural HD Tracks & 7-Biome Scenery (`PLAN-092`)
1. **Concept References for All 7 Biomes**:
   - Generate architectural/environment concept art for Prism Coast, Azure Canyon, Skyway Coaster, Dune Sea, Neon Metropolis, Verdant Plains, and Sky Isles.
2. **Procedural HD Tracks (`tools/rally/tracks.py`)**:
   - Bake tileable 2K PBR road/curb/barrier/metal surfaces via `age-asset.exe bake` (`AsphaltWet`, `WeatheredConcrete`, `CorrugatedSteel`, etc.) and embed normal + ORM + high-res road markings, expansion joints, drainage grates, beveled Jersey barriers, and guardrails with smooth chamfered caps.
3. **Procedural HD Scenery (`entities.age3d.json` + `*.age3d.json` + `age-asset`)**:
   - Author reusable AGE 3D procedural modules (`grandstand`, `light_gantry`, `skyscraper_bay`, `arch_bridge`, `rock_monolith`, `sky_temple`, `pine_cluster`, `dune_ruin`) using `bevel`, `tube`, `lathe`, `repeat`, and procedural PBR materials; validate every scene via `age-asset.exe validate` / `check`, attach via `entities.age3d.json` per stage, and verify 60+ FPS across all 7 stages + Wave 2 parity!
