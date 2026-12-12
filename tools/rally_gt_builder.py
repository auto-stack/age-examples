#!/usr/bin/env python3
"""Backwards-compatible thin shim delegating to `tools/rally` package."""

from __future__ import annotations

import sys
from pathlib import Path

_TOOLS_DIR = Path(__file__).resolve().parent
if str(_TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(_TOOLS_DIR))

from rally import (  # noqa: E402, F401
    CIRCUIT_CONTROL_POINTS,
    ROAD_HALF_WIDTH,
    STAGE2_CONTROL_POINTS,
    STAGE3_CONTROL_POINTS,
    MeshPart,
    build_coast_circuit_glb,
    build_coast_scenery_glb,
    build_gt_supercar_glb,
    build_physics_trimesh,
    build_stage_circuit_glb,
    build_stage_scenery_glb,
    build_wheel_glb,
    dump_parts_glb,
    emit_rally_scene,
    encode_opaque_png,
    gantry_banner_png,
    sample_circuit_spline,
    tarmac_texture_png,
    verify_circuit_geometry,
    verify_stage_geometry,
)
from rally.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
