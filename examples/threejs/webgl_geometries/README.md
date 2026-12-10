# webgl_geometries (AGE W1-1 Track A)

Replication of Three.js r187 `#23 webgl_geometries` (`7e89746a687bb88271253698fa108b1dd59825d0`) showcasing all 7 W1-1 procedural primitives (`box`, `sphere`, `cylinder`, `cone`, `capsule`, `plane`, `torus`) in a 4x2 showcase grid.

## What Is Implemented
- All 7 `primitive3d` geometry kinds with deterministic CCW winding, outward normals, and `[0, 1]` UV0.
- Distinct linear RGB shading across a 4x2 grid inside the default AV camera frustum (`draw_calls == 7`, `instances == 7`, `mesh_uploads == 7`).
- Deterministic offline CC0-1.0 UV grid texture `assets/uv_grid_calibration.png` staged with SHA-256 manifest.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgl_geometries/src out.png --instancing --stats-json stats.json
```

## Named Retained Gaps
- `albedo_map` texture binding on `primitive3d`.
- Secondary geometry builders (`ParametricGeometry`, `LatheGeometry`, `IcosahedronGeometry`, `CircleGeometry`, `RingGeometry`).
- AC / A2R backend parity (deferred to Wave 1 closing gate).
