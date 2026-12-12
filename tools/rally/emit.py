"""Scene emitter for multi-stage Arcade Rally 3D."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from .cars import build_gt_supercar_glb, build_wheel_glb
from .spline import (
    ROAD_HALF_WIDTH,
    _yaw_pitch_from_fwd,
    build_physics_trimesh,
    sample_circuit_spline,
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
    rival_kmh: tuple[float, float, float],
    spawn_pos: tuple[float, float, float],
    grid_pos: tuple[float, float, float],
):
    """Emit main.at and resources.at for a stage and return its RallyManifest dictionary."""
    stage_dir.mkdir(parents=True, exist_ok=True)
    wp_frames = sample_circuit_spline(32, control_points)
    hud_waypoints = [
        [round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)]
        for f in sample_circuit_spline(96, control_points)
    ]
    waypoints = [[round(f[0][0], 3), round(f[0][1], 3), round(f[0][2], 3)] for f in wp_frames]
    lap_len_m = wp_frames[0][5]
    wp_m = lap_len_m / 32.0
    rival_speeds = tuple((kmh / 3.6) / wp_m / 60.0 for kmh in rival_kmh)
    verts, floor_tris, wall_tris = build_physics_trimesh(140, control_points, half_width)
    frames = sample_circuit_spline(ring_count_mesh, control_points)

    def nearest_frame(tx, tz):
        idx = min(range(len(frames)), key=lambda i: (frames[i][0][0] - tx) ** 2 + (frames[i][0][2] - tz) ** 2)
        return frames[idx]

    def table_fn(name: str, vals: list[float]) -> str:
        lines = [f"fn {name}(idx int) float {{", "    let i = idx % 32"]
        for idx, v in enumerate(vals):
            lines.append(f"    if i == {idx} {{ return {v:.4f} }}")
        lines.append("    return 0.0\n}")
        return "\n".join(lines)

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
    rs1, rs2, rs3 = rival_speeds
    sensors_at = "\n".join(sensor_blocks)

    resources_at = f"""let racer = model3d.glb("assets/coral-arrow.glb")
let rival_azure = model3d.glb("assets/rival-azure.glb")
let rival_gold = model3d.glb("assets/rival-gold.glb")
let rival_emerald = model3d.glb("assets/rival-emerald.glb")
let wheel_mesh = model3d.glb("assets/wheel.glb")
let coast_circuit = model3d.glb("assets/{circuit_glb}")
let coast_scenery = model3d.glb("assets/{scenery_glb}")
"""
    (stage_dir / "resources.at").write_text(resources_at, encoding="utf-8", newline="\n")

    # Note: Keep Stage 1 sensor world positions and trigger velocities compatible with verify_wave2_gate.py!
    # Also attach kinematic rigidBody3d + collider3d to rival_1..3 so car-to-car collisions are solid!
    main_at = f"""use resources: racer, rival_azure, rival_gold, rival_emerald, wheel_mesh, coast_circuit, coast_scenery

fn lap_signal(laps int, best int) float {{
    if laps > 0 && best > 0 {{ return 1.55 }}
    return 0.018
}}

{table_fn('pt_x', [w[0] for w in waypoints])}

{table_fn('pt_y', [w[1] for w in waypoints])}

{table_fn('pt_z', [w[2] for w in waypoints])}

fn rival_u(drive int, speed float, offset float) float {{
    let raw = (drive as float * speed + offset) % 32.0
    if raw < 0.0 {{ return raw + 32.0 }}
    return raw
}}

fn rival_x(drive int, speed float, offset float, lane float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let cx = math3d.lerp(pt_x(i0), pt_x(i0 + 1), f)
    let dx = pt_x(i0 + 1) - pt_x(i0)
    let dz = pt_z(i0 + 1) - pt_z(i0)
    let len = math3d.sqrt(dx * dx + dz * dz) + 0.0001
    let rx = (0.0 - dz) / len
    return cx + rx * lane
}}

fn rival_y(drive int, speed float, offset float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    return math3d.lerp(pt_y(i0), pt_y(i0 + 1), f) + 0.54
}}

fn rival_z(drive int, speed float, offset float, lane float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let cz = math3d.lerp(pt_z(i0), pt_z(i0 + 1), f)
    let dx = pt_x(i0 + 1) - pt_x(i0)
    let dz = pt_z(i0 + 1) - pt_z(i0)
    let len = math3d.sqrt(dx * dx + dz * dz) + 0.0001
    let rz = dx / len
    return cz + rz * lane
}}

fn rival_yaw(drive int, speed float, offset float) float {{
    let u = rival_u(drive, speed, offset)
    let i0 = u as int
    let f = u - (i0 as float)
    let dx0 = pt_x(i0 + 1) - pt_x(i0)
    let dz0 = pt_z(i0 + 1) - pt_z(i0)
    let dx1 = pt_x(i0 + 2) - pt_x(i0 + 1)
    let dz1 = pt_z(i0 + 2) - pt_z(i0 + 1)
    let dx = math3d.lerp(dx0, dx1, f)
    let dz = math3d.lerp(dz0, dz1, f)
    return math3d.atan2(dx, dz)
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
        sky3d horizon {{
            sun_direction: (0.42, 0.72, 0.14)
            turbidity: 2.0
            rayleigh: 1.9
            mie_coefficient: 0.004
            mie_directional_g: 0.78
            exposure: 1.15
        }}
        envLight coast {{
            kind: "sky"
            intensity: 1.05
            sky_color: (0.28, 0.62, 0.94)
            horizon_color: (0.76, 0.89, 0.92)
            ground_color: (0.28, 0.40, 0.40)
        }}
        hemisphereLight fill {{
            sky_color: (0.62, 0.82, 1.0)
            ground_color: (0.31, 0.45, 0.42)
            energy: 0.95
        }}
        directionalLight sun {{
            direction: (0.46, 0.82, 0.35)
            color: (1.0, 0.93, 0.78)
            energy: 1.85
        }}
        fog3d sea_air {{
            mode: "linear"
            color: (0.50, 0.76, 0.90)
            near: 190.0
            far: 480.0
        }}
        postfx3d bright_day {{
            tonemapping: "aces"
            exposure: 1.02
            bloom_enabled: true
            bloom_strength: 0.14 + .boost * 0.28
            bloom_threshold: 0.92
            bloom_radius: 0.46
        }}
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
        primitive3d turquoise_sea {{
            kind: "box"
            position: (85.0, -2.85, 22.0)
            width: 820.0
            height: 0.30
            depth: 820.0
            color: (0.035, 0.58, 0.74)
            metallic: 0.18
            roughness: 0.30
        }}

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
            half_extents: (0.84, 0.22, 1.85)
            mass: 160.0
            friction: 0.04
        }}
        model3d left_front {{
            model: wheel_mesh
            position: (0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d right_front {{
            model: wheel_mesh
            position: (-0.88, {sy - 0.13:.4f}, {sz + 1.32:.4f})
        }}
        model3d left_rear {{
            model: wheel_mesh
            position: (0.88, {sy - 0.13:.4f}, {sz - 1.32:.4f})
        }}
        model3d right_rear {{
            model: wheel_mesh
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

        model3d rival_1 {{
            model: rival_azure
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85, 4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85, 4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs1:.4f}, 1.85)
        }}
        rigidBody3d rival_1_body {{
            target_node: "rival_1"
            body_type: "kinematic"
        }}
        collider3d rival_1_col {{
            body: "rival_1_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}
        model3d rival_2 {{
            model: rival_gold
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95, -4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95, -4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs2:.4f}, 1.95)
        }}
        rigidBody3d rival_2_body {{
            target_node: "rival_2"
            body_type: "kinematic"
        }}
        collider3d rival_2_col {{
            body: "rival_2_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}
        model3d rival_3 {{
            model: rival_emerald
            position: (rival_x(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05, 4.2), rival_y(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05), rival_z(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05, 4.2))
            yaw: rival_yaw(if .clock > 180 {{ .clock - 180 }} else {{ 0 }}, {rs3:.4f}, 2.05)
        }}
        rigidBody3d rival_3_body {{
            target_node: "rival_3"
            body_type: "kinematic"
        }}
        collider3d rival_3_col {{
            body: "rival_3_body"
            shape: "box"
            half_extents: (0.91, 0.45, 2.05)
            friction: 0.12
            restitution: 0.25
        }}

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
            position: (-11.0, 0.12, 18.0)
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
            color_start: (0.87, 0.73, 0.55)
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
    }}
}}
"""
    (stage_dir / "main.at").write_text(main_at, encoding="utf-8", newline="\n")

    return {
        "total_laps": 3,
        "spawn_position": [round(sx, 3), round(sy, 3), round(sz, 3)],
        "spawn_yaw": 0.0,
        "rival_nodes": ["rival_1", "rival_2", "rival_3"],
        "waypoints": hud_waypoints,
        "checkpoints": manifest_checkpoints,
    }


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
    print(f"Stage 1 (Prism Coast):    lap={s1_len:.1f}m minR={s1_r:.1f}m slope={s1_slope:.1f}deg elev={s1_elev:.1f}m")
    print(f"Stage 2 (Azure Canyon):   lap={s2_len:.1f}m minR={s2_r:.1f}m slope={s2_slope:.1f}deg elev={s2_elev:.1f}m")
    print(f"Stage 3 (Skyway Coaster): lap={s3_len:.1f}m minR={s3_r:.1f}m slope={s3_slope:.1f}deg elev={s3_elev:.1f}m")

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
        rival_kmh=(84.0, 78.0, 72.0),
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
        rival_kmh=(98.0, 92.0, 86.0),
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
        rival_kmh=(106.0, 100.0, 94.0),
        spawn_pos=(0.0, 0.98, -20.0),
        grid_pos=(0.0, 0.50, -24.0),
    )

    game_json = {
        "project": "src",
        "profile": "wave2",
        "backend": "av",
        "size": "1280x720",
        "title": "Prism Coast Rally",
        "game": "none",
        "hud": "rally",
        "rally": s1_manifest,
        "stages": [
            {
                "id": "prism-coast",
                "name": "Prism Coast",
                "difficulty": "Beginner",
                "project": "src",
                "rally": s1_manifest,
            },
            {
                "id": "azure-canyon",
                "name": "Azure Canyon",
                "difficulty": "Intermediate",
                "project": "stages/azure_canyon",
                "rally": s2_manifest,
            },
            {
                "id": "skyway-coaster",
                "name": "Skyway Coaster",
                "difficulty": "Expert 3D",
                "project": "stages/skyway_coaster",
                "rally": s3_manifest,
            },
        ],
        "audio": {
            "drive_loop": "assets/motor-loop.wav",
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
        "assets/coral-arrow.glb": "Original sculpted Coral Arrow GT supercar GLB with aero wing, glass canopy, LED lamps, and racing stripes.",
        "assets/countdown-beep.wav": "Original synthesized race start countdown beep.",
        "assets/drift-loop.wav": "Original synthesized seamless tire drift screech loop.",
        "assets/drift-spark.png": "Original 128x128 additive drift spark streak sprite.",
        "assets/finish-fanfare.wav": "Original synthesized finish line major triad fanfare.",
        "assets/grid-marking.png": "Original 256x256 finish line checker texture.",
        "assets/motor-loop.wav": "Original phase-aligned harmonic engine loop.",
        "assets/rival-azure.glb": "Original sculpted Azure Rival GT supercar GLB with baked wheels.",
        "assets/rival-emerald.glb": "Original sculpted Emerald Rival GT supercar GLB with baked wheels.",
        "assets/rival-gold.glb": "Original sculpted Gold Rival GT supercar GLB with baked wheels.",
        "assets/skyway-circuit.glb": "Original 200-segment banked 3D rollercoaster figure-8 overpass circuit GLB with glowing chevron boost pads and straddle piers.",
        "assets/skyway-scenery.glb": "Original skyway coaster rings, coastal city skyline, suspension bridge, mountains, yachts, and lighthouse GLB.",
        "assets/throttle-flare.png": "Original 128x128 additive spark sprite for the boost trail.",
        "assets/tire-dust.png": "Original 128x128 granular tire dust sprite.",
        "assets/wall-thud.wav": "Original synthesized guardrail collision thud.",
        "assets/wheel.glb": "Original forged 5-spoke Y-split alloy wheel GLB with tire, rotor, and caliper.",
    }
    local_files = []
    for p in sorted(assets_dir.iterdir()):
        if p.is_file() and p.name != "LICENSE.md":
            rel = p.relative_to(rally_dir).as_posix()
            local_files.append({
                "path": rel,
                "license": "CC0-1.0",
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                "origin": origins[rel],
            })
    showcase_path = rally_dir / "showcase.json"
    sc = json.loads(showcase_path.read_text(encoding="utf-8"))
    sc["plan"] = "PLAN-052"
    sc["wave"] = "F1.7-GT"
    sc["upstream_contracts"] = [
        "auto-ui/PLAN-175", "auto-ui/PLAN-176", "auto-ui/PLAN-177",
        "auto-ui/PLAN-178", "auto-ui/PLAN-191", "auto-ui/PLAN-192",
        "auto-ui/PLAN-193", "auto-ui/PLAN-194",
    ]
    sc["assets"]["local_files"] = local_files
    showcase_path.write_text(json.dumps(sc, indent=2) + "\n", encoding="utf-8", newline="\n")

