"""Modular Arcade Rally 3D procedural asset and scene builder package."""

from __future__ import annotations

from .cars import build_gt_supercar_glb, build_wheel_glb
from .emit import emit_rally_scene
from .mesh import MeshPart, dump_parts_glb, encode_opaque_png, gantry_banner_png, tarmac_texture_png
from .spline import (
    ROAD_HALF_WIDTH,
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
    verify_circuit_geometry,
)

__all__ = [
    "CIRCUIT_CONTROL_POINTS",
    "STAGE2_CONTROL_POINTS",
    "STAGE3_CONTROL_POINTS",
    "ROAD_HALF_WIDTH",
    "MeshPart",
    "dump_parts_glb",
    "encode_opaque_png",
    "gantry_banner_png",
    "tarmac_texture_png",
    "sample_circuit_spline",
    "verify_stage_geometry",
    "verify_circuit_geometry",
    "build_physics_trimesh",
    "build_wheel_glb",
    "build_gt_supercar_glb",
    "build_stage_circuit_glb",
    "build_coast_circuit_glb",
    "build_stage_scenery_glb",
    "build_coast_scenery_glb",
    "emit_rally_scene",
]
