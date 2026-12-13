"""Scene emitter for multi-stage Arcade Rally 3D."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from .biomes import (
    BIOME_ATMOSPHERES,
    DUNE_SEA_CONTROL_POINTS,
    NEON_METROPOLIS_CONTROL_POINTS,
    SKY_ISLES_CONTROL_POINTS,
    VERDANT_PLAINS_CONTROL_POINTS,
    build_desert_scenery_glb,
    build_neon_city_scenery_glb,
    build_plains_scenery_glb,
    build_sky_isles_scenery_glb,
)
from .car_specs import CAR_SPECS, CAR_SPEC_BY_ID, car_entry_dict, default_car_id
from .engine_audio import ENGINE_AUDIO_FILES, write_engine_wavs
from .procedural_scenery import emit_all_procedural_scenery
from .spline import (
    ROAD_HALF_WIDTH,
    _yaw_pitch_from_fwd,
    build_physics_trimesh,
    sample_circuit_spline,
    sample_track_samples,
    verify_stage_geometry,
)
from .tracks import (
    CIRCUIT_CONTROL_POINTS,
    STAGE2_CONTROL_POINTS,
    STAGE3_CONTROL_POINTS,
    build_coast_circuit_glb,
    build_coast_scenery_glb,
    build_stage_circuit_glb,
    build_stage_scenery_glb,
)

RIVAL_WHEEL_OFFSETS = [
    [0.88, -0.13, 1.32],
    [-0.88, -0.13, 1.32],
    [0.88, -0.13, -1.32],
    [-0.88, -0.13, -1.32],
]
RIVAL_WHEEL_NAMES = ("fl", "fr", "rl", "rr")
RIVAL_WHEEL_RADIUS = 0.35
RIVAL_WHEEL_BASE_ROT = [0.0, 0.0, 0.0, 1.0]
RIVAL_RIDE_HEIGHT = 0.54
RIVAL_STATIC_SLOTS = [
    (1.85,  4.2),
    (1.95, -4.2),
    (2.05,  4.2),
    (2.35, -4.2),
    (2.45,  4.2),
    (2.65, -4.2),
    (2.85,  4.2),
    (3.05, -4.2),
    (3.25,  4.2),
]
LEGACY_CAR_GLBS = (
    "coral-arrow.glb",
    "wheel.glb",
    "rival-azure.glb",
    "rival-crimson.glb",
    "rival-emerald.glb",
    "rival-gold.glb",
    "rival-violet.glb",
)

DRIVERS_ROSTER = [
    {
        "id": "precise",
        "name": "Mina Sato",
        "style": "precise",
        "skill": 0.95,
        "aggression": 0.42,
        "consistency": 0.96,
        "line_precision": 0.97,
        "defense": 0.55,
        "draft": 0.72,
        "reaction": 0.90,
        "late_push": 0.68,
        "color": [0.16, 0.52, 0.96],
    },
    {
        "id": "aggressive",
        "name": "Viktor Krol",
        "style": "aggressive",
        "skill": 0.88,
        "aggression": 0.94,
        "consistency": 0.76,
        "line_precision": 0.78,
        "defense": 0.65,
        "draft": 0.84,
        "reaction": 0.86,
        "late_push": 0.85,
        "color": [0.92, 0.22, 0.20],
    },
    {
        "id": "defensive",
        "name": "Claire Moreau",
        "style": "defensive",
        "skill": 0.84,
        "aggression": 0.48,
        "consistency": 0.88,
        "line_precision": 0.82,
        "defense": 0.96,
        "draft": 0.58,
        "reaction": 0.82,
        "late_push": 0.60,
        "color": [0.18, 0.76, 0.52],
    },
    {
        "id": "reckless",
        "name": "Dante Cruz",
        "style": "reckless",
        "skill": 0.72,
        "aggression": 0.98,
        "consistency": 0.46,
        "line_precision": 0.52,
        "defense": 0.40,
        "draft": 0.78,
        "reaction": 0.70,
        "late_push": 0.92,
        "color": [0.96, 0.58, 0.12],
    },
    {
        "id": "smooth",
        "name": "Elena Lind",
        "style": "smooth",
        "skill": 0.89,
        "aggression": 0.35,
        "consistency": 0.94,
        "line_precision": 0.92,
        "defense": 0.52,
        "draft": 0.66,
        "reaction": 0.78,
        "late_push": 0.62,
        "color": [0.22, 0.84, 0.88],
    },
    {
        "id": "rookie",
        "name": "Leo Park",
        "style": "rookie",
        "skill": 0.54,
        "aggression": 0.52,
        "consistency": 0.48,
        "line_precision": 0.45,
        "defense": 0.32,
        "draft": 0.42,
        "reaction": 0.50,
        "late_push": 0.40,
        "color": [0.96, 0.82, 0.24],
    },
    {
        "id": "opportunist",
        "name": "Nadia Vance",
        "style": "opportunist",
        "skill": 0.86,
        "aggression": 0.76,
        "consistency": 0.81,
        "line_precision": 0.80,
        "defense": 0.60,
        "draft": 0.96,
        "reaction": 0.84,
        "late_push": 0.90,
        "color": [0.70, 0.32, 0.94],
    },
    {
        "id": "veteran",
        "name": "Marco Bellini",
        "style": "veteran",
        "skill": 0.91,
        "aggression": 0.58,
        "consistency": 0.92,
        "line_precision": 0.88,
        "defense": 0.86,
        "draft": 0.82,
        "reaction": 0.88,
        "late_push": 0.95,
        "color": [0.85, 0.86, 0.90],
    },
    {
        "id": "balanced",
        "name": "Hannah Cole",
        "style": "balanced",
        "skill": 0.80,
        "aggression": 0.60,
        "consistency": 0.80,
        "line_precision": 0.78,
        "defense": 0.64,
        "draft": 0.70,
        "reaction": 0.76,
        "late_push": 0.72,
        "color": [0.94, 0.42, 0.66],
    },
]


def _verify_grid_straight(
    node_name: str,
    samples: list[list[float]],
    boost_xz: tuple[float, float],
    field_size: int,
    grid_cfg: dict,
) -> None:
    """Assert the grid lies cleanly between grid_zone (s=0) and boost_zone on a straight <5 deg."""
    n = len(samples)
    cum = [0.0]
    for i in range(n):
        a = samples[i]
        b = samples[(i + 1) % n]
        cum.append(cum[-1] + math.sqrt((b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2 + (b[2] - a[2]) ** 2))
    bx, bz = boost_xz
    i_boost = min(range(n), key=lambda i: (samples[i][0] - bx) ** 2 + (samples[i][2] - bz) ** 2)
    s_boost = cum[i_boost]

    slots_s = [
        grid_cfg["anchor_s"]
        - (grid_cfg["first_row_gap"] + (k // 2) * grid_cfg["row_spacing"] + (k % 2) * grid_cfg["stagger"])
        for k in range(field_size)
    ]
    s_min, s_max = min(slots_s), max(slots_s)
    assert s_min >= 3.0, f"{node_name}: last grid slot {s_min:.2f}m < 3.0m ahead of s=0"
    assert s_max <= s_boost - 6.0, f"{node_name}: front row {s_max:.2f}m too close to boost_zone ({s_boost:.2f}m)"

    tangents = []
    for i in range(n):
        if s_min <= cum[i] <= s_max:
            nx_p = samples[(i + 1) % n]
            pr_p = samples[(i - 1) % n]
            dx, dz = nx_p[0] - pr_p[0], nx_p[2] - pr_p[2]
            ln = math.hypot(dx, dz) + 1e-8
            tangents.append((dx / ln, dz / ln))
    assert len(tangents) >= 2, f"{node_name}: insufficient grid span samples"
    ref = tangents[0]
    max_deg = max(
        math.degrees(math.acos(max(-1.0, min(1.0, ref[0] * t[0] + ref[1] * t[1]))))
        for t in tangents
    )
    assert max_deg < 5.0, f"{node_name}: grid heading change {max_deg:.2f}deg >= 5.0deg"
    print(
        f"  Grid [{node_name}]: field={field_size}, anchor_s={grid_cfg['anchor_s']:.1f}m, "
        f"slots=[{s_min:.1f}..{s_max:.1f}]m, boost_s={s_boost:.1f}m, max_heading={max_deg:.2f}deg"
    )


def _biome_env_blocks(atmosphere_key: str) -> tuple[str, tuple[float, float, float]]:
    """Build sky/lighting/fog/postfx/ground node declarations and dust color for a stage biome."""
    if atmosphere_key == "coast":
        env_block = """        sky3d horizon {
            sun_direction: (0.42, 0.72, 0.14)
            turbidity: 2.0
            rayleigh: 1.9
            mie_coefficient: 0.004
            mie_directional_g: 0.78
            exposure: 1.15
        }
        envLight coast {
            kind: "sky"
            intensity: 1.05
            sky_color: (0.28, 0.62, 0.94)
            horizon_color: (0.76, 0.89, 0.92)
            ground_color: (0.28, 0.40, 0.40)
        }
        hemisphereLight fill {
            sky_color: (0.62, 0.82, 1.0)
            ground_color: (0.31, 0.45, 0.42)
            energy: 0.95
        }
        directionalLight sun {
            direction: (0.46, 0.82, 0.35)
            color: (1.0, 0.93, 0.78)
            energy: 1.85
        }
        fog3d sea_air {
            mode: "linear"
            color: (0.50, 0.76, 0.90)
            near: 190.0
            far: 480.0
        }
        postfx3d bright_day {
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.14 + .boost * 0.28
            bloom_threshold: 0.92
            bloom_radius: 0.46
        }"""
        ground_block = """        primitive3d turquoise_sea {
            kind: "box"
            position: (85.0, -2.85, 22.0)
            width: 820.0
            height: 0.30
            depth: 820.0
            color: (0.035, 0.58, 0.74)
            metallic: 0.18
            roughness: 0.30
        }"""
        return env_block, ground_block, (0.87, 0.73, 0.55)

    cfg = BIOME_ATMOSPHERES[atmosphere_key]
    sky = cfg["sky"]
    env = cfg["env"]
    hemi = cfg["hemi"]
    sun = cfg["sun"]
    fog = cfg["fog"]
    pfx = cfg["postfx"]
    g = cfg["ground"]
    env_block = f"""        sky3d horizon {{
            sun_direction: ({sky['sun_direction'][0]}, {sky['sun_direction'][1]}, {sky['sun_direction'][2]})
            turbidity: {sky['turbidity']}
            rayleigh: {sky['rayleigh']}
            mie_coefficient: {sky['mie_coefficient']}
            mie_directional_g: {sky['mie_directional_g']}
            exposure: {sky['exposure']}
        }}
        envLight {env['name']} {{
            kind: "sky"
            intensity: {env['intensity']}
            sky_color: ({env['sky_color'][0]}, {env['sky_color'][1]}, {env['sky_color'][2]})
            horizon_color: ({env['horizon_color'][0]}, {env['horizon_color'][1]}, {env['horizon_color'][2]})
            ground_color: ({env['ground_color'][0]}, {env['ground_color'][1]}, {env['ground_color'][2]})
        }}
        hemisphereLight fill {{
            sky_color: ({hemi['sky_color'][0]}, {hemi['sky_color'][1]}, {hemi['sky_color'][2]})
            ground_color: ({hemi['ground_color'][0]}, {hemi['ground_color'][1]}, {hemi['ground_color'][2]})
            energy: {hemi['energy']}
        }}
        directionalLight sun {{
            direction: ({sun['direction'][0]}, {sun['direction'][1]}, {sun['direction'][2]})
            color: ({sun['color'][0]}, {sun['color'][1]}, {sun['color'][2]})
            energy: {sun['energy']}
        }}
        fog3d sea_air {{
            mode: "linear"
            color: ({fog['color'][0]}, {fog['color'][1]}, {fog['color'][2]})
            near: {fog['near']}
            far: {fog['far']}
        }}
        postfx3d bright_day {{
            tonemapping: "aces"
            exposure: {pfx['exposure']}
            bloom_enabled: true
            bloom_strength: {pfx['bloom_base']} + .boost * 0.28
            bloom_threshold: {pfx['bloom_threshold']}
            bloom_radius: {pfx['bloom_radius']}
        }}"""
    ground_block = f"""        primitive3d {g['name']} {{
            kind: "box"
            position: ({g['pos'][0]}, {g['pos'][1]}, {g['pos'][2]})
            width: {g['size'][0]}
            height: {g['size'][1]}
            depth: {g['size'][2]}
            color: ({g['color'][0]}, {g['color'][1]}, {g['color'][2]})
            metallic: {g['metallic']}
            roughness: {g['roughness']}
        }}"""
    return env_block, ground_block, cfg["dust_color"]


def _emit_single_stage(
    *,
    stage_dir: Path,
    circuit_glb: str,
    scenery_glb: str,
    node_name: str,
    control_points,
    half_width: float,
    ring_count_mesh: int,
    boost_specs: list[dict],
    checkpoints_spec: list[dict],
    field_size: int,
    grid_anchor_s: float,
    rival_car_ids: list[str],
    spawn_pos: tuple[float, float, float],
    grid_pos: tuple[float, float, float],
    atmosphere_key: str = "coast",
    respawn_drop: float = 6.0,
):
    """Emit main.at and resources.at for a stage and return its RallyManifest dictionary."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    wp_frames = sample_circuit_spline(32, control_points)
    hud_waypoints = [
        [round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)]
        for f in sample_circuit_spline(96, control_points)
    ]
    track_samples = sample_track_samples(control_points, half_width, grid_pos, num_samples=256)
    grid_cfg = {
        "anchor_s": grid_anchor_s,
        "first_row_gap": 0.0,
        "row_spacing": 7.0,
        "lateral": 2.6,
        "stagger": 3.5,
    }
    _verify_grid_straight(node_name, track_samples, (boost_specs[0]["x"], boost_specs[0]["z"]), field_size, grid_cfg)
    verts, floor_tris, wall_tris = build_physics_trimesh(140, control_points, half_width)
    frames = sample_circuit_spline(ring_count_mesh, control_points)

    def nearest_frame(tx, tz):
        idx = min(range(len(frames)), key=lambda i: (frames[i][0][0] - tx) ** 2 + (frames[i][0][2] - tz) ** 2)
        return frames[idx]

    verts_lines = ",\n".join(
        "                " + ", ".join(f"({v[0]:.4f}, {v[1]:.4f}, {v[2]:.4f})" for v in verts[i : i + 4])
        for i in range(0, len(verts), 4)
    )
    floor_tris_lines = ",\n".join(
        "                " + ", ".join(f"({t[0]}, {t[1]}, {t[2]})" for t in floor_tris[i : i + 6])
        for i in range(0, len(floor_tris), 6)
    )
    wall_tris_lines = ",\n".join(
        "                " + ", ".join(f"({t[0]}, {t[1]}, {t[2]})" for t in wall_tris[i : i + 6])
        for i in range(0, len(wall_tris), 6)
    )

    # Build pulsing >>> emissive boost stripe + chevron bars and checkpoint sensors
    sensor_blocks = []
    manifest_checkpoints = []

    for bspec in boost_specs:
        frame = nearest_frame(bspec["x"], bspec["z"])
        pos, fwd, right, up, _, _ = frame
        yaw, pitch = _yaw_pitch_from_fwd(fwd)
        sx_pos = bspec["x"] if math.hypot(pos[0] - bspec["x"], pos[2] - bspec["z"]) < 3.5 else pos[0]
        sz_pos = bspec["z"] if math.hypot(pos[0] - bspec["x"], pos[2] - bspec["z"]) < 3.5 else pos[2]
        tv = (round(fwd[0] * 10.5, 2), round(max(fwd[1] * 10.5, 0.2), 2), round(fwd[2] * 10.5, 2))
        sname = bspec["stripe"]
        bname = bspec["body"]
        col_name = bspec["collider"]
        bw = round(half_width * 2.0 - 0.6, 2)
        bhx = round(half_width - 0.3, 2)
        sensor_blocks.append(f"""        primitive3d {sname} {{
            kind: "box"
            position: ({sx_pos:.4f}, {pos[1] + 0.015:.4f}, {sz_pos:.4f})
            rotation: ({pitch:.4f}, {yaw:.4f}, 0.0)
            width: {bw}
            height: 0.025
            depth: 0.65
            color: (0.06, 0.96, 1.00)
            emissive: (0.08, 0.78 + 0.42 * math3d.sin((.clock as float) * 0.14), 1.00)
        }}
        rigidBody3d {bname} {{
            target_node: "{sname}"
            body_type: "fixed"
            trigger_velocity: ({tv[0]}, {tv[1]}, {tv[2]})
        }}
        collider3d {col_name} {{
            body: "{bname}"
            shape: "box"
            half_extents: ({bhx}, 1.50, 1.30)
            is_sensor: true
        }}""")
        if bspec.get("is_checkpoint"):
            manifest_checkpoints.append({"sensor": bname, "position": [round(sx_pos, 3), round(pos[1] + 0.5, 3), round(sz_pos, 3)], "yaw": round(yaw, 4)})

    for cspec in checkpoints_spec:
        frame = nearest_frame(cspec["x"], cspec["z"])
        pos, fwd, _, _, _, _ = frame
        yaw, pitch = _yaw_pitch_from_fwd(fwd)
        cx_pos = cspec["x"] if math.hypot(pos[0] - cspec["x"], pos[2] - cspec["z"]) < 3.5 else pos[0]
        cz_pos = cspec["z"] if math.hypot(pos[0] - cspec["x"], pos[2] - cspec["z"]) < 3.5 else pos[2]
        sname = cspec["stripe"]
        bname = cspec["body"]
        col_name = cspec["collider"]
        bw = round(half_width * 2.0 - 0.4, 2)
        bhx = round(half_width - 0.2, 2)
        extra_props = (
            'albedo_map: "assets/grid-marking.png"'
            if cspec.get("grid")
            else f'emissive: ({cspec["emissive"][0]}, {cspec["emissive"][1]}, {cspec["emissive"][2]})'
        )
        sensor_blocks.append(f"""        primitive3d {sname} {{
            kind: "box"
            position: ({cx_pos:.4f}, {pos[1] + 0.02:.4f}, {cz_pos:.4f})
            rotation: ({pitch:.4f}, {yaw:.4f}, 0.0)
            width: {bw}
            height: 0.045
            depth: 2.00
            color: ({cspec["color"][0]}, {cspec["color"][1]}, {cspec["color"][2]})
            {extra_props}
        }}
        rigidBody3d {bname} {{
            target_node: "{sname}"
            body_type: "fixed"
        }}
        collider3d {col_name} {{
            body: "{bname}"
            shape: "box"
            half_extents: ({bhx}, 1.60, 2.00)
            is_sensor: true
        }}""")
        manifest_checkpoints.append({"sensor": bname, "position": [round(cx_pos, 3), round(pos[1] + 0.5, 3), round(cz_pos, 3)], "yaw": round(yaw, 4)})

    sx, sy, sz = spawn_pos
    env_at, ground_at, dust_rgb = _biome_env_blocks(atmosphere_key)
    sensors_at = "\n".join(sensor_blocks)

    rival_count = field_size - 1
    assert len(rival_car_ids) == rival_count and 1 <= rival_count <= len(RIVAL_STATIC_SLOTS)
    rival_nodes = [f"rival_{k}" for k in range(1, rival_count + 1)]
    player_car_id = default_car_id()
    player_body_glb = f"assets/cars/{player_car_id}.glb"
    player_wheel_glb = f"assets/cars/{player_car_id}-wheel.glb"

    res_bindings = [
        ("racer", player_body_glb),
        ("racer_wheel", player_wheel_glb),
    ]
    distinct_glbs = {
        player_body_glb,
        player_wheel_glb,
        f"assets/{circuit_glb}",
        f"assets/{scenery_glb}",
    }
    for idx, cid in enumerate(rival_car_ids):
        assert cid in CAR_SPEC_BY_ID, f"unknown car id {cid!r}"
        k = idx + 1
        c_glb = f"assets/cars/{cid}.glb"
        w_glb = f"assets/cars/{cid}-wheel.glb"
        res_bindings.append((f"rival_car_{k}", c_glb))
        res_bindings.append((f"rival_wheel_{k}", w_glb))
        distinct_glbs.add(c_glb)
        distinct_glbs.add(w_glb)

    res_bindings.extend([
        ("coast_circuit", f"assets/{circuit_glb}"),
        ("coast_scenery", f"assets/{scenery_glb}"),
    ])
    assert len(distinct_glbs) <= 32, f"{node_name}: distinct GLB count {len(distinct_glbs)} exceeds MAX_SCENE_ASSETS=32"
    print(f"  Assets [{node_name}]: {len(distinct_glbs)} distinct GLBs (<= 32)")
    use_list = ", ".join(name for name, _ in res_bindings)
    resources_at = "\n".join(f'let {name} = model3d.glb("{path}")' for name, path in res_bindings) + "\n"
    (stage_dir / "resources.at").write_text(resources_at, encoding="utf-8", newline="\n")

    rival_blocks = []
    for idx in range(rival_count):
        k = idx + 1
        rvar = f"rival_car_{k}"
        wvar = f"rival_wheel_{k}"
        u_val, lane = RIVAL_STATIC_SLOTS[idx]
        i0 = int(u_val) % 32
        i1 = (i0 + 1) % 32
        frac = u_val - int(u_val)
        p0 = wp_frames[i0][0]
        p1 = wp_frames[i1][0]
        cx = p0[0] + (p1[0] - p0[0]) * frac
        cy = p0[1] + (p1[1] - p0[1]) * frac
        cz = p0[2] + (p1[2] - p0[2]) * frac
        dx0, dz0 = p1[0] - p0[0], p1[2] - p0[2]
        p2 = wp_frames[(i0 + 2) % 32][0]
        dx1, dz1 = p2[0] - p1[0], p2[2] - p1[2]
        tdx = dx0 + (dx1 - dx0) * frac
        tdz = dz0 + (dz1 - dz0) * frac
        seg_len = math.hypot(dx0, dz0) + 1e-8
        rx = cx + (-dz0 / seg_len) * lane
        ry = cy + RIVAL_RIDE_HEIGHT
        rz = cz + (dx0 / seg_len) * lane
        ryaw = math.atan2(tdx, tdz)
        cyaw, syaw = math.cos(ryaw), math.sin(ryaw)

        rival_blocks.append(f"""        model3d rival_{k} {{
            model: {rvar}
            position: ({rx:.4f}, {ry:.4f}, {rz:.4f})
            yaw: {ryaw:.4f}
        }}
        rigidBody3d rival_{k}_body {{
            target_node: "rival_{k}"
            body_type: "kinematic"
        }}
        collider3d rival_{k}_col {{
            body: "rival_{k}_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}""")
        for wname, (ox, oy, oz) in zip(RIVAL_WHEEL_NAMES, RIVAL_WHEEL_OFFSETS):
            wx = rx + ox * cyaw + oz * syaw
            wy = ry + oy
            wz = rz - ox * syaw + oz * cyaw
            rival_blocks.append(f"""        model3d rival_{k}_wheel_{wname} {{
            model: {wvar}
            position: ({wx:.4f}, {wy:.4f}, {wz:.4f})
            yaw: {ryaw:.4f}
        }}""")

    rivals_at = "\n".join(rival_blocks)

    # Note: Keep Stage 1 sensor world positions and trigger velocities compatible with verify_wave2_gate.py!
    # Also attach kinematic rigidBody3d + collider3d to rival_1..N so host set_node_pose drives solid cars.
    main_at = f"""use resources: {use_list}

fn lap_signal(laps int, best int) float {{
    if laps > 0 && best > 0 {{ return 1.55 }}
    return 0.018
}}

node {node_name} {{
    msg {{ TriggerEnter(str, int, str, int), CollisionStart(str, int, str, int) }}
    model {{
        var clock int = 0
        var last_split int = 0
        var best int = 0
        var laps int = 0
        var sector int = 0
        var boost float = 0.0
        var contact float = 0.0
    }}
    on {{
        Life.Tick -> {{
            .clock = .clock + 1
            .boost = math3d.damp(.boost, 0.0, 1.9, 0.016666667)
            .contact = math3d.damp(.contact, 0.0, 5.0, 0.016666667)
        }}
        .TriggerEnter(sensor str, sensor_index int, body str, body_index int) -> {{
            if body == "car" {{
                if sensor == "boost_zone" {{
                    .boost = 1.0
                    if .sector == 0 {{
                        .last_split = .clock
                        .sector = 1
                    }}
                }}
                if sensor == "boost_pad_1" || sensor == "boost_pad_2" {{
                    .boost = 1.0
                }}
                if sensor == "cliff_zone" && .sector == 1 {{
                    .sector = 2
                }}
                if sensor == "harbor_zone" && .sector == 2 {{
                    .sector = 3
                }}
                if sensor == "grid_zone" && .sector == 3 {{
                    let split = .clock - .last_split
                    if .best == 0 || split < .best {{ .best = split }}
                    .laps = .laps + 1
                    .sector = 0
                }}
            }}
        }}
        .CollisionStart(first str, first_index int, second str, second_index int) -> {{
            if first == "car" || second == "car" {{ .contact = 1.0 }}
        }}
    }}
    view-3d {{
{env_at}
        camera3d lens {{ fov: 60.0 + .boost * 18.0 }}
        cameraController3d chase {{
            mode: "follow"
            target_node: "chassis"
            target: (0.0, 1.15, 0.0)
            distance: 7.4
            min_distance: 4.5
            max_distance: 13.0
            yaw: 0.0
            pitch: -0.26
            damping: 8.5
            follow_heading: true
        }}
        physicsWorld3d course {{ max_substeps: 8 }}

        model3d circuit {{
            model: coast_circuit
            position: (0.0, 0.0, 0.0)
        }}
        model3d scenery {{
            model: coast_scenery
            position: (0.0, 0.0, 0.0)
        }}
{ground_at}

        model3d chassis {{
            model: racer
            position: ({sx:.4f}, {sy:.4f}, {sz:.4f})
        }}
        rigidBody3d car {{
            target_node: "chassis"
            body_type: "dynamic"
            linear_damping: 0.11
            angular_damping: 2.0
            ccd_enabled: true
        }}
        collider3d coachwork {{
            body: "car"
            shape: "box"
            half_extents: (0.84, 0.16, 1.75)
            offset: (0.0, 0.08, 0.0)
            mass: 160.0
            friction: 0.0
        }}
        model3d left_front {{
            model: racer_wheel
            position: (0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d right_front {{
            model: racer_wheel
            position: (-0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d left_rear {{
            model: racer_wheel
            position: (0.88, {sy - 0.13:.4f}, {sz - 1.32:.4f})
        }}
        model3d right_rear {{
            model: racer_wheel
            position: (-0.88, {sy - 0.13:.4f}, {sz - 1.32:.4f})
        }}
        vehicleController3d driver {{
            body: "car"
            wheel_nodes: ["left_front", "right_front", "left_rear", "right_rear"]
            wheel_radius: 0.35
            rest_length: 0.45
            suspension_travel: 0.20
            suspension_stiffness: 46.0
            suspension_damping: 6.5
            max_steer_deg: 28.0
            max_engine_force: 680.0
            max_brake_force: 1800.0
        }}

{rivals_at}

        primitive3d roadway_reference {{
            kind: "box"
            width: 0.1
            height: 0.1
            depth: 0.1
            transparent: true
            opacity: 0.0
        }}
        rigidBody3d roadway {{
            target_node: "roadway_reference"
            body_type: "fixed"
        }}
        collider3d roadway_mesh {{
            body: "roadway"
            shape: "trimesh"
            friction: 0.85
            vertices: [
{verts_lines}
            ]
            triangles: [
{floor_tris_lines}
            ]
        }}
        collider3d guardrail_mesh {{
            body: "roadway"
            shape: "trimesh"
            friction: 0.0
            restitution: 0.08
            vertices: [
{verts_lines}
            ]
            triangles: [
{wall_tris_lines}
            ]
        }}

{sensors_at}

        primitive3d jumbotron_post {{
            kind: "cylinder"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 1.5:.2f}, -0.8)
            radius: 0.42
            height: 6.8
            color: (0.16, 0.24, 0.34)
        }}
        primitive3d jumbotron_frame {{
            kind: "box"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 4.5:.2f}, -0.8)
            width: 4.60
            height: 2.10
            depth: 0.34
            color: (0.12, 0.20, 0.30)
        }}
        primitive3d lap_indicator {{
            kind: "box"
            position: ({half_width + 2.2:.2f}, {grid_pos[1] + 4.5:.2f}, -1.02)
            width: 4.20
            height: 1.75
            depth: 0.22
            color: (0.04, 0.05, 0.07)
            emissive: (lap_signal(.laps, .best), 0.018, lap_signal(.laps, .best) * 0.55)
        }}

        pointLight boost_glow {{
            position: (0.0, {sy + 0.6:.2f}, {boost_specs[0]['z']:.2f})
            color: (0.18, 1.0, 0.86)
            energy: 3.5 + .boost * 8.0
            distance: 14.0
        }}
        particleEmitter3d boost_mist {{
            position: (0.0, {sy - 0.1:.2f}, {boost_specs[0]['z']:.2f})
            emit_shape: "sphere"
            emit_radius: 3.4
            rate: 24.0
            max_particles: 48
            lifetime_min: 0.32
            lifetime_max: 0.75
            velocity_min: (-0.4, 0.24, -0.25)
            velocity_max: (0.4, 0.92, 0.25)
            size_start: 0.09
            size_end: 0.03
            color_start: (0.16, 1.0, 0.84)
            albedo_map: "assets/throttle-flare.png"
            seed: 67
        }}
        particleEmitter3d surf_dust {{
            position: (-11.0, {0.12 if atmosphere_key == "coast" else sy - 0.66:.2f}, 18.0)
            emit_shape: "sphere"
            emit_radius: 1.2
            rate: 16.0
            max_particles: 32
            lifetime_min: 0.55
            lifetime_max: 0.95
            velocity_min: (-0.25, 0.15, -0.35)
            velocity_max: (0.25, 0.62, 0.10)
            size_start: 0.11
            size_end: 0.28
            color_start: ({dust_rgb[0]}, {dust_rgb[1]}, {dust_rgb[2]})
            albedo_map: "assets/tire-dust.png"
            seed: 187
        }}
        particleEmitter3d tail_flare {{
            target_node: "chassis"
            position: (0.0, -0.05, -2.18)
            burst_event: "TriggerEnter"
            burst_source: "boost_zone"
            burst_event_count: 36
            max_particles: 96
            lifetime_min: 0.38
            lifetime_max: 0.88
            velocity_min: (-0.55, 0.05, -4.8)
            velocity_max: (0.55, 0.55, -2.6)
            size_start: 0.24
            size_end: 0.06
            color_start: (0.15, 1.10, 1.33)
            blending: "additive"
            albedo_map: "assets/throttle-flare.png"
            seed: 101
        }}
        particleEmitter3d drift_sparks {{
            target_node: "chassis"
            position: (0.0, -0.30, -1.32)
            rate: 14.0
            max_particles: 64
            lifetime_min: 0.16
            lifetime_max: 0.38
            velocity_min: (-1.1, 0.22, -2.8)
            velocity_max: (1.1, 0.85, -1.2)
            size_start: 0.09
            size_end: 0.02
            color_start: (1.1, 0.72, 0.22)
            blending: "additive"
            albedo_map: "assets/drift-spark.png"
            seed: 211
        }}
        particleEmitter3d suspension_dust {{
            target_node: "chassis"
            position: (0.0, -0.38, -1.32)
            burst_event: "CollisionStart"
            burst_source: "car"
            burst_event_count: 14
            max_particles: 76
            lifetime_min: 0.46
            lifetime_max: 0.80
            velocity_min: (-0.72, 0.18, -0.85)
            velocity_max: (0.72, 0.71, 0.43)
            size_start: 0.10
            size_end: 0.30
            color_start: (0.82, 0.75, 0.65)
            albedo_map: "assets/tire-dust.png"
            seed: 137
        }}
        particleEmitter3d impact_sparks {{
            target_node: "chassis"
            position: (0.0, -0.10, 0.95)
            burst_event: "CollisionStart"
            burst_source: "car"
            burst_event_count: 26
            max_particles: 96
            lifetime_min: 0.18
            lifetime_max: 0.45
            velocity_min: (-3.2, 1.2, -3.2)
            velocity_max: (3.2, 3.8, 3.2)
            size_start: 0.11
            size_end: 0.02
            color_start: (1.35, 0.85, 0.24)
            blending: "additive"
            albedo_map: "assets/drift-spark.png"
            seed: 317
        }}
    }}
}}
"""
    (stage_dir / "main.at").write_text(main_at, encoding="utf-8", newline="\n")

    return {
        "total_laps": 3,
        "respawn_drop": respawn_drop,
        "field_size": field_size,
        "ai_rivals": True,
        "spawn_position": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "spawn_yaw": 0.0,
        "grid": grid_cfg,
        "track": {"samples": track_samples},
        "rival_nodes": rival_nodes,
        "rival_ride_height": RIVAL_RIDE_HEIGHT,
        "rival_wheel_offsets": RIVAL_WHEEL_OFFSETS,
        "rival_wheel_radius": RIVAL_WHEEL_RADIUS,
        "rival_wheel_base_rot": RIVAL_WHEEL_BASE_ROT,
        "waypoints": hud_waypoints,
        "checkpoints": manifest_checkpoints,
    }


def _emit_garage_scene(garage_dir: Path) -> None:
    """Emit `garage/resources.at` and `garage/main.at` for the 3D spotlight turntable showroom."""
    garage_dir.mkdir(parents=True, exist_ok=True)
    res_lines = ['let studio_model = model3d.glb("assets/garage-studio.glb")']
    use_names = ["studio_model"]
    car_nodes = []
    for spec in CAR_SPECS:
        body_res = f"car_{spec.id}_model"
        wheel_res = f"car_{spec.id}_wheel_model"
        res_lines.append(f'let {body_res} = model3d.glb("assets/cars/{spec.id}.glb")')
        res_lines.append(f'let {wheel_res} = model3d.glb("assets/cars/{spec.id}-wheel.glb")')
        use_names.extend([body_res, wheel_res])
        car_nodes.append(
            f"""        model3d car_{spec.id} {{
            model: {body_res}
            position: (0.0, -200.0, 0.0)
        }}"""
        )
        for wname in RIVAL_WHEEL_NAMES:
            car_nodes.append(
                f"""        model3d car_{spec.id}_wheel_{wname} {{
            model: {wheel_res}
            position: (0.0, -200.0, 0.0)
        }}"""
            )

    (garage_dir / "resources.at").write_text("\n".join(res_lines) + "\n", encoding="utf-8", newline="\n")

    main_at = f"""use resources: {", ".join(use_names)}

node GarageShowroom {{
    msg {{ Reset }}
    model {{
        var active int = 1
    }}
    on {{
        .Reset -> {{ .active = 1 }}
    }}
    view-3d {{
        envLight studio_env {{
            kind: "sky"
            intensity: 0.72
            sky_color: (0.20, 0.28, 0.42)
            horizon_color: (0.34, 0.42, 0.56)
            ground_color: (0.08, 0.10, 0.14)
        }}
        hemisphereLight studio_fill {{
            sky_color: (0.72, 0.84, 0.98)
            ground_color: (0.14, 0.17, 0.22)
            energy: 0.78
        }}
        directionalLight studio_key {{
            direction: (0.48, 0.84, 0.46)
            color: (1.00, 0.97, 0.92)
            energy: 2.15
        }}
        pointLight rim_warm {{
            position: (-4.8, 3.2, -4.6)
            color: (1.00, 0.68, 0.34)
            energy: 5.5
            distance: 15.0
        }}
        pointLight fill_cool {{
            position: (5.2, 2.5, -3.4)
            color: (0.28, 0.78, 1.00)
            energy: 4.8
            distance: 15.0
        }}
        pointLight plinth_accent {{
            position: (0.0, 0.65, 2.2)
            color: (0.20, 0.88, 1.00)
            energy: 2.6
            distance: 10.0
        }}
        fog3d showroom_haze {{
            mode: "linear"
            color: (0.04, 0.05, 0.08)
            near: 14.0
            far: 34.0
        }}
        postfx3d showroom_grade {{
            tonemapping: "aces"
            exposure: 1.06
            bloom_enabled: true
            bloom_strength: 0.18
            bloom_threshold: 0.90
            bloom_radius: 0.42
        }}
        camera3d showroom_lens {{
            fov: 42.0
        }}
        cameraController3d showroom_orbit {{
            mode: "orbit"
            target: (-0.15, 0.70, 0.0)
            distance: 6.65
            min_distance: 4.0
            max_distance: 9.2
            yaw: 0.62
            pitch: -0.22
            min_pitch: -0.68
            max_pitch: -0.05
            damping: 10.0
            pointer_lock: false
        }}
        model3d studio {{
            model: studio_model
            position: (0.0, 0.0, 0.0)
        }}
{chr(10).join(car_nodes)}
    }}
}}
"""
    (garage_dir / "main.at").write_text(main_at, encoding="utf-8", newline="\n")


def emit_rally_scene(repo_root: Path):
    """Build Stage 1, 2, 3 GLBs + stage .at sources + game.json + showcase.json."""
    import sys
    sys.path.insert(0, str(repo_root / "tools"))
    from generate_wave2_showcase_assets import Glb

    rally_dir = repo_root / "showcases" / "ai-3d-games" / "arcade_rally_3d"
    assets_dir = rally_dir / "assets"

    # Verify all 3 stage geometries upfront
    s1_len, s1_r, s1_slope, s1_elev = verify_stage_geometry(
        CIRCUIT_CONTROL_POINTS, half_width=9.0, min_radius_req=28.0, max_slope_req=9.0, min_elev_span_req=5.0
    )
    s2_len, s2_r, s2_slope, s2_elev = verify_stage_geometry(
        STAGE2_CONTROL_POINTS, half_width=8.25, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=18.0
    )
    s3_len, s3_r, s3_slope, s3_elev = verify_stage_geometry(
        STAGE3_CONTROL_POINTS, half_width=8.0, min_radius_req=16.0, max_slope_req=14.5, min_elev_span_req=28.0
    )
    s4_len, s4_r, s4_slope, s4_elev = verify_stage_geometry(
        DUNE_SEA_CONTROL_POINTS, half_width=8.8, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=8.0
    )
    s5_len, s5_r, s5_slope, s5_elev = verify_stage_geometry(
        NEON_METROPOLIS_CONTROL_POINTS, half_width=9.2, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=8.0
    )
    s6_len, s6_r, s6_slope, s6_elev = verify_stage_geometry(
        VERDANT_PLAINS_CONTROL_POINTS, half_width=8.6, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=6.0
    )
    s7_len, s7_r, s7_slope, s7_elev = verify_stage_geometry(
        SKY_ISLES_CONTROL_POINTS, half_width=8.6, min_radius_req=20.0, max_slope_req=12.0, min_elev_span_req=18.0
    )
    print(f"Stage 1 (Prism Coast):     lap={s1_len:.1f}m minR={s1_r:.1f}m slope={s1_slope:.1f}deg elev={s1_elev:.1f}m")
    print(f"Stage 2 (Azure Canyon):    lap={s2_len:.1f}m minR={s2_r:.1f}m slope={s2_slope:.1f}deg elev={s2_elev:.1f}m")
    print(f"Stage 3 (Skyway Coaster):  lap={s3_len:.1f}m minR={s3_r:.1f}m slope={s3_slope:.1f}deg elev={s3_elev:.1f}m")
    print(f"Stage 4 (Dune Sea):        lap={s4_len:.1f}m minR={s4_r:.1f}m slope={s4_slope:.1f}deg elev={s4_elev:.1f}m")
    print(f"Stage 5 (Neon Metropolis): lap={s5_len:.1f}m minR={s5_r:.1f}m slope={s5_slope:.1f}deg elev={s5_elev:.1f}m")
    print(f"Stage 6 (Verdant Plains):  lap={s6_len:.1f}m minR={s6_r:.1f}m slope={s6_slope:.1f}deg elev={s6_elev:.1f}m")
    print(f"Stage 7 (Sky Isles):       lap={s7_len:.1f}m minR={s7_r:.1f}m slope={s7_slope:.1f}deg elev={s7_elev:.1f}m")

    # Stage 1 GLBs
    (assets_dir / "coast-circuit.glb").write_bytes(build_coast_circuit_glb(Glb))
    (assets_dir / "coast-scenery.glb").write_bytes(build_coast_scenery_glb(Glb))

    # Stage 2 GLBs
    s2_frames = sample_circuit_spline(200, STAGE2_CONTROL_POINTS)
    def nearest_ring(fr, tx, tz):
        return min(range(len(fr)), key=lambda i: (fr[i][0][0] - tx) ** 2 + (fr[i][0][2] - tz) ** 2)
    s2_boosts = [nearest_ring(s2_frames, 0.0, 4.0), nearest_ring(s2_frames, 142.0, 134.0), nearest_ring(s2_frames, 180.0, -12.0)]
    s2_arches = [i for i, f in enumerate(s2_frames) if f[0][1] > 10.0][::7][:6]
    (assets_dir / "canyon-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Azure Canyon Circuit",
            control_points=STAGE2_CONTROL_POINTS,
            half_width=8.25,
            grid_pos=(0.0, 0.40, -24.0),
            boost_indices=s2_boosts,
            arch_indices=s2_arches,
            stripe_rgb=(255, 168, 52),
            arch_warm_rgb=(0.95, 0.36, 0.16),
            arch_cool_rgb=(0.98, 0.72, 0.22),
        )
    )
    (assets_dir / "canyon-scenery.glb").write_bytes(
        build_stage_scenery_glb(
            Glb, mesh_name="Azure Canyon Scenery", control_points=STAGE2_CONTROL_POINTS, theme="canyon", half_width=8.25
        )
    )

    # Stage 3 GLBs
    s3_frames = sample_circuit_spline(200, STAGE3_CONTROL_POINTS)
    s3_boosts = [nearest_ring(s3_frames, 0.0, 6.0), nearest_ring(s3_frames, 84.0, -4.0), nearest_ring(s3_frames, 148.0, -96.0)]
    s3_arches = [i for i, f in enumerate(s3_frames) if f[0][1] > 18.0][::7][:6]
    (assets_dir / "skyway-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Skyway Coaster Circuit",
            control_points=STAGE3_CONTROL_POINTS,
            half_width=8.0,
            grid_pos=(0.0, 0.50, -24.0),
            boost_indices=s3_boosts,
            arch_indices=s3_arches,
            stripe_rgb=(96, 232, 255),
            arch_warm_rgb=(0.98, 0.24, 0.54),
            arch_cool_rgb=(0.14, 0.88, 1.0),
        )
    )
    (assets_dir / "skyway-scenery.glb").write_bytes(
        build_stage_scenery_glb(
            Glb, mesh_name="Skyway Coaster Scenery", control_points=STAGE3_CONTROL_POINTS, theme="skyway", half_width=8.0
        )
    )

    # Stage 4 GLBs: Dune Sea (Desert)
    s4_frames = sample_circuit_spline(200, DUNE_SEA_CONTROL_POINTS)
    s4_boosts = [nearest_ring(s4_frames, 0.0, 6.0), nearest_ring(s4_frames, 278.0, 132.0), nearest_ring(s4_frames, 204.0, -138.0)]
    s4_arches = [i for i, f in enumerate(s4_frames) if f[0][1] > 4.0][::8][:5]
    (assets_dir / "desert-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Dune Sea Circuit",
            control_points=DUNE_SEA_CONTROL_POINTS,
            half_width=8.8,
            grid_pos=(0.0, 0.40, -34.0),
            boost_indices=s4_boosts,
            arch_indices=s4_arches,
            stripe_rgb=(255, 190, 74),
            arch_warm_rgb=(0.94, 0.44, 0.16),
            arch_cool_rgb=(0.96, 0.76, 0.28),
            asphalt_rgb=(0.94, 0.88, 0.78),
            pier_rgb=(0.70, 0.50, 0.34),
            curb_a_rgb=(0.88, 0.36, 0.14),
            curb_b_rgb=(0.96, 0.86, 0.68),
            barrier_rgb=(0.78, 0.66, 0.50),
            rail_rgb=(0.48, 0.36, 0.26),
        )
    )
    (assets_dir / "desert-scenery.glb").write_bytes(build_desert_scenery_glb(Glb))

    # Stage 5 GLBs: Neon Metropolis (Neon City)
    s5_frames = sample_circuit_spline(200, NEON_METROPOLIS_CONTROL_POINTS)
    s5_boosts = [nearest_ring(s5_frames, 0.0, 6.0), nearest_ring(s5_frames, 186.0, 172.0), nearest_ring(s5_frames, 176.0, -154.0)]
    s5_arches = [i for i, f in enumerate(s5_frames) if f[0][1] > 2.5][::8][:6]
    (assets_dir / "neon-city-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Neon Metropolis Circuit",
            control_points=NEON_METROPOLIS_CONTROL_POINTS,
            half_width=9.2,
            grid_pos=(0.0, 0.40, -40.0),
            boost_indices=s5_boosts,
            arch_indices=s5_arches,
            stripe_rgb=(70, 240, 255),
            arch_warm_rgb=(1.0, 0.20, 0.68),
            arch_cool_rgb=(0.10, 0.94, 1.0),
            asphalt_rgb=(0.68, 0.74, 0.86),
            asphalt_metallic=0.14,
            asphalt_roughness=0.58,
            pier_rgb=(0.18, 0.22, 0.32),
            curb_a_rgb=(0.10, 0.92, 1.0),
            curb_b_rgb=(0.96, 0.20, 0.68),
            barrier_rgb=(0.24, 0.28, 0.40),
            rail_rgb=(0.42, 0.52, 0.74),
        )
    )
    (assets_dir / "neon-city-scenery.glb").write_bytes(build_neon_city_scenery_glb(Glb))

    # Stage 6 GLBs: Verdant Plains (Plains)
    s6_frames = sample_circuit_spline(200, VERDANT_PLAINS_CONTROL_POINTS)
    s6_boosts = [nearest_ring(s6_frames, 0.0, 6.0), nearest_ring(s6_frames, 206.0, 122.0), nearest_ring(s6_frames, 122.0, -152.0)]
    s6_arches = [i for i, f in enumerate(s6_frames) if f[0][1] > 4.0][::8][:5]
    (assets_dir / "plains-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Verdant Plains Circuit",
            control_points=VERDANT_PLAINS_CONTROL_POINTS,
            half_width=8.6,
            grid_pos=(0.0, 0.50, -30.0),
            boost_indices=s6_boosts,
            arch_indices=s6_arches,
            stripe_rgb=(248, 224, 96),
            arch_warm_rgb=(0.82, 0.46, 0.22),
            arch_cool_rgb=(0.24, 0.74, 0.40),
            asphalt_rgb=(0.94, 0.96, 0.92),
            pier_rgb=(0.58, 0.56, 0.50),
            curb_a_rgb=(0.22, 0.66, 0.28),
            curb_b_rgb=(0.95, 0.94, 0.88),
            barrier_rgb=(0.82, 0.80, 0.74),
            rail_rgb=(0.34, 0.46, 0.36),
        )
    )
    (assets_dir / "plains-scenery.glb").write_bytes(build_plains_scenery_glb(Glb))

    # Stage 7 GLBs: Sky Isles (Sky Isles y=32..62)
    s7_frames = sample_circuit_spline(200, SKY_ISLES_CONTROL_POINTS)
    s7_boosts = [nearest_ring(s7_frames, 0.0, 4.0), nearest_ring(s7_frames, 184.0, 146.0), nearest_ring(s7_frames, 128.0, -144.0)]
    s7_arches = [i for i, f in enumerate(s7_frames) if f[0][1] > 40.0][::7][:6]
    (assets_dir / "sky-isles-circuit.glb").write_bytes(
        build_stage_circuit_glb(
            Glb,
            mesh_name="Sky Isles Circuit",
            control_points=SKY_ISLES_CONTROL_POINTS,
            half_width=8.6,
            grid_pos=(0.0, 34.0, -24.0),
            boost_indices=s7_boosts,
            arch_indices=s7_arches,
            stripe_rgb=(132, 240, 255),
            arch_warm_rgb=(0.98, 0.78, 0.24),
            arch_cool_rgb=(0.22, 0.88, 1.0),
            asphalt_rgb=(0.96, 0.98, 1.0),
            pier_rgb=(0.86, 0.88, 0.92),
            curb_a_rgb=(0.18, 0.80, 0.98),
            curb_b_rgb=(0.98, 0.92, 0.66),
            barrier_rgb=(0.90, 0.92, 0.96),
            rail_rgb=(0.72, 0.78, 0.88),
            pier_style="floating",
        )
    )
    (assets_dir / "sky-isles-scenery.glb").write_bytes(build_sky_isles_scenery_glb(Glb))

    # Remove legacy single-body/wheel GLBs superseded by assets/cars/*.glb
    for legacy_name in LEGACY_CAR_GLBS:
        legacy_path = assets_dir / legacy_name
        if legacy_path.is_file():
            legacy_path.unlink()

    # Synthesize engine WAV loops (V8, V12, W16, EV)
    write_engine_wavs(assets_dir)

    # Emit Stage 1 (src/main.at)
    s1_manifest = _emit_single_stage(
        stage_dir=rally_dir / "src",
        circuit_glb="coast-circuit.glb",
        scenery_glb="coast-scenery.glb",
        node_name="PrismCoast",
        control_points=CIRCUIT_CONTROL_POINTS,
        half_width=9.0,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 4.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 158.257, "z": 88.290, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 175.974, "z": 0.879, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 66.764, "z": 146.415, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 174.577, "z": -21.603, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -26.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=6,
        grid_anchor_s=22.0,
        rival_car_ids=[
            "laferrari",
            "lambo_aventador_svj",
            "bugatti_veyron",
            "yangwang_u9_xtreme",
            "xiaomi_su7_ultra",
        ],
        spawn_pos=(0.0, 0.78, -22.0),
        grid_pos=(0.0, 0.30, -26.0),
    )

    # Emit Stage 2 (stages/azure_canyon/main.at)
    s2_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "azure_canyon",
        circuit_glb="canyon-circuit.glb",
        scenery_glb="canyon-scenery.glb",
        node_name="AzureCanyon",
        control_points=STAGE2_CONTROL_POINTS,
        half_width=8.25,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 4.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 142.0, "z": 134.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 180.0, "z": -12.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 88.0, "z": 150.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 182.0, "z": -56.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -24.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=6,
        grid_anchor_s=20.8,
        rival_car_ids=[
            "porsche_918",
            "mclaren_p1",
            "koenigsegg_jesko",
            "laferrari",
            "lambo_aventador_svj",
        ],
        spawn_pos=(0.0, 0.88, -20.0),
        grid_pos=(0.0, 0.40, -24.0),
    )

    # Emit Stage 3 (stages/skyway_coaster/main.at)
    s3_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "skyway_coaster",
        circuit_glb="skyway-circuit.glb",
        scenery_glb="skyway-scenery.glb",
        node_name="SkywayCoaster",
        control_points=STAGE3_CONTROL_POINTS,
        half_width=8.0,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 6.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 84.0, "z": -4.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 148.0, "z": -96.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 204.0, "z": 52.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 86.0, "z": 38.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -24.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=4,
        grid_anchor_s=18.0,
        rival_car_ids=[
            "yangwang_u9_xtreme",
            "xiaomi_su7_ultra",
            "porsche_918",
        ],
        spawn_pos=(0.0, 0.98, -20.0),
        grid_pos=(0.0, 0.50, -24.0),
    )

    # Emit Stage 4: Dune Sea (Desert, 8 cars)
    s4_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "dune_sea",
        circuit_glb="desert-circuit.glb",
        scenery_glb="desert-scenery.glb",
        node_name="DuneSea",
        control_points=DUNE_SEA_CONTROL_POINTS,
        half_width=8.8,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 6.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 278.0, "z": 132.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 204.0, "z": -138.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 194.0, "z": 178.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 286.0, "z": -56.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -34.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=8,
        grid_anchor_s=30.0,
        rival_car_ids=[
            "laferrari",
            "lambo_aventador_svj",
            "bugatti_veyron",
            "yangwang_u9_xtreme",
            "xiaomi_su7_ultra",
            "porsche_918",
            "mclaren_p1",
        ],
        spawn_pos=(0.0, 0.88, -30.0),
        grid_pos=(0.0, 0.40, -34.0),
        atmosphere_key="desert",
        respawn_drop=6.0,
    )

    # Emit Stage 5: Neon Metropolis (Neon City, 10 cars)
    s5_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "neon_metropolis",
        circuit_glb="neon-city-circuit.glb",
        scenery_glb="neon-city-scenery.glb",
        node_name="NeonMetropolis",
        control_points=NEON_METROPOLIS_CONTROL_POINTS,
        half_width=9.2,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 6.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 186.0, "z": 172.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 176.0, "z": -154.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 92.0, "z": 176.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.10, 0.94, 1.00), "emissive": (0.04, 0.48, 0.65)},
            {"x": 254.0, "z": -86.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (1.00, 0.24, 0.68), "emissive": (0.52, 0.06, 0.34)},
            {"x": 0.0, "z": -40.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=10,
        grid_anchor_s=36.0,
        rival_car_ids=[
            "laferrari",
            "lambo_aventador_svj",
            "bugatti_veyron",
            "yangwang_u9_xtreme",
            "xiaomi_su7_ultra",
            "porsche_918",
            "mclaren_p1",
            "koenigsegg_jesko",
            "coral_arrow",
        ],
        spawn_pos=(0.0, 0.88, -36.0),
        grid_pos=(0.0, 0.40, -40.0),
        atmosphere_key="neon_city",
        respawn_drop=6.0,
    )

    # Emit Stage 6: Verdant Plains (Plains, 7 cars)
    s6_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "verdant_plains",
        circuit_glb="plains-circuit.glb",
        scenery_glb="plains-scenery.glb",
        node_name="VerdantPlains",
        control_points=VERDANT_PLAINS_CONTROL_POINTS,
        half_width=8.6,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 6.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 206.0, "z": 122.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 122.0, "z": -152.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 112.0, "z": 154.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 212.0, "z": -132.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -30.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=7,
        grid_anchor_s=26.0,
        rival_car_ids=[
            "porsche_918",
            "mclaren_p1",
            "laferrari",
            "xiaomi_su7_ultra",
            "lambo_aventador_svj",
            "bugatti_veyron",
        ],
        spawn_pos=(0.0, 0.98, -26.0),
        grid_pos=(0.0, 0.50, -30.0),
        atmosphere_key="plains",
        respawn_drop=6.0,
    )

    # Emit Stage 7: Sky Isles (Sky Isles y=32..62, 5 cars)
    s7_manifest = _emit_single_stage(
        stage_dir=rally_dir / "stages" / "sky_isles",
        circuit_glb="sky-isles-circuit.glb",
        scenery_glb="sky-isles-scenery.glb",
        node_name="SkyIsles",
        control_points=SKY_ISLES_CONTROL_POINTS,
        half_width=8.6,
        ring_count_mesh=200,
        boost_specs=[
            {"x": 0.0, "z": 4.0, "stripe": "boost_stripe", "body": "boost_zone", "collider": "boost_sensor", "is_checkpoint": True},
            {"x": 184.0, "z": 146.0, "stripe": "boost_stripe_2", "body": "boost_pad_2", "collider": "boost_sensor_2"},
            {"x": 128.0, "z": -144.0, "stripe": "boost_stripe_1", "body": "boost_pad_1", "collider": "boost_sensor_1"},
        ],
        checkpoints_spec=[
            {"x": 96.0, "z": 158.0, "stripe": "cliff_stripe", "body": "cliff_zone", "collider": "cliff_sensor", "color": (0.29, 0.54, 0.98), "emissive": (0.06, 0.18, 0.45)},
            {"x": 220.0, "z": -106.0, "stripe": "harbor_stripe", "body": "harbor_zone", "collider": "harbor_sensor", "color": (0.94, 0.62, 0.16), "emissive": (0.35, 0.18, 0.02)},
            {"x": 0.0, "z": -24.0, "stripe": "grid_stripe", "body": "grid_zone", "collider": "grid_sensor", "color": (0.92, 0.96, 0.98), "grid": True},
        ],
        field_size=5,
        grid_anchor_s=20.0,
        rival_car_ids=[
            "koenigsegg_jesko",
            "yangwang_u9_xtreme",
            "xiaomi_su7_ultra",
            "bugatti_veyron",
        ],
        spawn_pos=(0.0, 34.48, -20.0),
        grid_pos=(0.0, 34.0, -24.0),
        atmosphere_key="sky_isles",
        respawn_drop=6.0,
    )

    # Emit Garage Showroom scene (garage/main.at + garage/resources.at)
    _emit_garage_scene(rally_dir / "garage")

    # Emit AGE 3D Procedural HD scenery recipes & `entities.age3d.json` sidecars (Garage + all 7 stages)
    stage_defs_proc = [
        {"id": "prism_coast", "control_points": CIRCUIT_CONTROL_POINTS, "half_width": ROAD_HALF_WIDTH},
        {"id": "azure_canyon", "control_points": STAGE2_CONTROL_POINTS, "half_width": 8.25},
        {"id": "skyway_coaster", "control_points": STAGE3_CONTROL_POINTS, "half_width": 8.0},
        {"id": "dune_sea", "control_points": DUNE_SEA_CONTROL_POINTS, "half_width": 8.8},
        {"id": "neon_metropolis", "control_points": NEON_METROPOLIS_CONTROL_POINTS, "half_width": 9.2},
        {"id": "verdant_plains", "control_points": VERDANT_PLAINS_CONTROL_POINTS, "half_width": 8.6},
        {"id": "sky_isles", "control_points": SKY_ISLES_CONTROL_POINTS, "half_width": 8.6},
    ]
    procedural_worlds = emit_all_procedural_scenery(rally_dir, stage_defs_proc)
    print(f"Emitted AGE 3D procedural entity worlds: {len(procedural_worlds)}")

    game_json = {
        "project": "src",
        "profile": "wave2",
        "backend": "av",
        "size": "1280x720",
        "title": "Prism Coast Rally",
        "game": "none",
        "hud": "rally",
        "garage": {
            "project": "garage",
            "turntable_speed": 0.45,
        },
        "default_car": default_car_id(),
        "cars": [car_entry_dict(spec) for spec in CAR_SPECS],
        "drivers": DRIVERS_ROSTER,
        "rally": s1_manifest,
        "stages": [
            {
                "id": "prism-coast",
                "name": "Prism Coast",
                "biome": "Coast",
                "difficulty": "Beginner",
                "project": "src",
                "rally": s1_manifest,
            },
            {
                "id": "azure-canyon",
                "name": "Azure Canyon",
                "biome": "Canyon",
                "difficulty": "Intermediate",
                "project": "stages/azure_canyon",
                "rally": s2_manifest,
            },
            {
                "id": "skyway-coaster",
                "name": "Skyway Coaster",
                "biome": "Skyway",
                "difficulty": "Expert 3D",
                "project": "stages/skyway_coaster",
                "rally": s3_manifest,
            },
            {
                "id": "dune-sea",
                "name": "Dune Sea",
                "biome": "Desert",
                "difficulty": "Desert Rally",
                "project": "stages/dune_sea",
                "rally": s4_manifest,
            },
            {
                "id": "neon-metropolis",
                "name": "Neon Metropolis",
                "biome": "Neon City",
                "difficulty": "Midnight Pro",
                "project": "stages/neon_metropolis",
                "rally": s5_manifest,
            },
            {
                "id": "verdant-plains",
                "name": "Verdant Plains",
                "biome": "Plains",
                "difficulty": "Highland Tour",
                "project": "stages/verdant_plains",
                "rally": s6_manifest,
            },
            {
                "id": "sky-isles",
                "name": "Sky Isles",
                "biome": "Sky Isles",
                "difficulty": "Aerial 3D",
                "project": "stages/sky_isles",
                "rally": s7_manifest,
            },
        ],
        "audio": {
            "drive_loop": "assets/motor-loop.wav",
            "engine_loops": ENGINE_AUDIO_FILES,
            "drift_loop": "assets/drift-loop.wav",
            "boost": "assets/boost-burst.wav",
            "countdown": "assets/countdown-beep.wav",
            "checkpoint": "assets/checkpoint-chime.wav",
            "collision": "assets/wall-thud.wav",
            "finish": "assets/finish-fanfare.wav",
        },
    }
    (rally_dir / "game.json").write_text(json.dumps(game_json, indent=2) + "\n", encoding="utf-8", newline="\n")

    origins = {
        "assets/boost-burst.wav": "Original synthesized nitro boost turbo sweep.",
        "assets/canyon-circuit.glb": "Original 200-segment banked 3D Azure Canyon circuit GLB with glowing chevron boost pads, viaduct piers, and canyon arches.",
        "assets/canyon-scenery.glb": "Original sculpted canyon mesas, coastal islands, lighthouse, skyline, suspension bridge, and yachts GLB.",
        "assets/checkpoint-chime.wav": "Original synthesized two-tone sector checkpoint chime.",
        "assets/coast-circuit.glb": "Original 200-segment seamless spline coastal circuit GLB with glowing chevron boost pads, embedded textures, curbs, rails, arches, and viaduct piers.",
        "assets/coast-scenery.glb": "Original sculpted bay islands, palm trees, lighthouse, skyline, suspension bridge, yachts, grandstands, and chevrons GLB.",
        "assets/countdown-beep.wav": "Original synthesized race start countdown beep.",
        "assets/desert-circuit.glb": "Original 200-segment banked Dune Sea desert circuit GLB with sandstone piers, boost pads, and desert arches.",
        "assets/desert-scenery.glb": "Original sculpted terracotta mesas, rolling sand dunes, saguaro cacti, and solar masts GLB.",
        "assets/drift-loop.wav": "Original synthesized seamless tire drift screech loop.",
        "assets/drift-spark.png": "Original 128x128 additive drift spark streak sprite.",
        "assets/engine-ev.wav": "Original phase-aligned harmonic EV motor whine loop.",
        "assets/engine-v12.wav": "Original phase-aligned harmonic V12 engine loop.",
        "assets/engine-v8.wav": "Original phase-aligned harmonic cross-plane V8 engine loop.",
        "assets/engine-w16.wav": "Original phase-aligned harmonic W16 quad-turbo engine loop.",
        "assets/finish-fanfare.wav": "Original synthesized finish line major triad fanfare.",
        "assets/garage-studio.glb": "Original Blender 5.3 procedural showroom studio, cyclorama, turntable plinth, and overhead softbox lighting GLB.",
        "assets/grid-marking.png": "Original 256x256 finish line checker texture.",
        "assets/motor-loop.wav": "Original phase-aligned harmonic engine loop.",
        "assets/neon-city-circuit.glb": "Original 200-segment banked Neon Metropolis expressway GLB with cyan/rose neon curbs and arches.",
        "assets/neon-city-scenery.glb": "Original sculpted dusk city skyscrapers with emissive neon strips and illuminated gantries GLB.",
        "assets/plains-circuit.glb": "Original 200-segment banked Verdant Plains highland circuit GLB with emerald curbs and timber rails.",
        "assets/plains-scenery.glb": "Original sculpted countryside hills, alpine lake, windmills, and pine groves GLB.",
        "assets/sky-isles-circuit.glb": "Original 200-segment high-altitude Sky Isles circuit GLB with floating under-pylons and aether arches.",
        "assets/sky-isles-scenery.glb": "Original floating sky sanctuary islands, tapered granite roots, clouds, and glow crystals GLB.",
        "assets/skyway-circuit.glb": "Original 200-segment banked 3D rollercoaster figure-8 overpass circuit GLB with glowing chevron boost pads and straddle piers.",
        "assets/skyway-scenery.glb": "Original skyway coaster rings, coastal city skyline, suspension bridge, mountains, yachts, and lighthouse GLB.",
        "assets/throttle-flare.png": "Original 128x128 additive spark sprite for the boost trail.",
        "assets/tire-dust.png": "Original 128x128 granular tire dust sprite.",
        "assets/wall-thud.wav": "Original synthesized guardrail collision thud.",
    }
    local_files = []
    for p in sorted(assets_dir.rglob("*")):
        if p.is_file() and p.name != "LICENSE.md":
            rel = p.relative_to(rally_dir).as_posix()
            if rel.startswith("assets/cars/"):
                origin = "Original Blender 5.3 HD 2K PBR tribute model (concept-to-4view-to-SubD), no trademarks"
            elif rel.startswith("assets/procedural/"):
                origin = "Original AGE 3D procedural architecture/landscape recipe (`asset3d` v1)."
            elif rel.startswith("assets/tracks_pbr/"):
                origin = "Original AGE 3D `age-asset bake` procedural asphalt/concrete PBR tiles."
            else:
                origin = origins[rel]
            local_files.append({
                "path": rel,
                "license": "CC0-1.0",
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "origin": origin,
            })
    showcase_path = rally_dir / "showcase.json"
    sc = json.loads(showcase_path.read_text(encoding="utf-8"))
    sc["plan"] = "PLAN-094"
    sc["wave"] = "F1.13-WorldTour"
    sc["upstream_contracts"] = [
        "auto-ui/PLAN-175", "auto-ui/PLAN-176", "auto-ui/PLAN-177",
        "auto-ui/PLAN-178", "auto-ui/PLAN-191", "auto-ui/PLAN-192",
        "auto-ui/PLAN-193", "auto-ui/PLAN-194",
        "auto-ui/PLAN-210", "auto-ui/PLAN-211", "auto-ui/PLAN-212", "auto-ui/PLAN-213",
        "auto-ui/PLAN-214", "auto-ui/PLAN-215", "auto-ui/PLAN-235", "auto-ui/PLAN-236",
    ]
    sc["assets"]["local_files"] = local_files
    showcase_path.write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8", newline="\n")

