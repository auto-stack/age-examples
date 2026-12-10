# webgl_geometry_cube (AGE W1-1 Track A)

Replication of Three.js r187 `#28 webgl_geometry_cube` (`7e89746a687bb88271253698fa108b1dd59825d0`) consuming `age3d.procedural-instancing.v1` (`auto-ui/PLAN-163`).

## What Is Implemented
- Procedural `box` primitive (`3.2 x 3.2 x 3.2`) via `primitive3d` with outward unit normals and `[0, 1]` UV0 coordinates.
- Event-driven Euler XYZ rotation (`on .Step`) updating `.angle_x` and `.angle_y` via `src/motion.at`.
- Deterministic offline CC0-1.0 calibration texture `assets/uv_calibration_quadrants.png` staged with SHA-256 manifest and license declaration.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgl_geometry_cube/src out.png --instancing --send Step --send Step --send Step --send Step --stats-json stats.json
```

## Named Retained Gaps
- `albedo_map` texture binding on `primitive3d` (UV0 coordinates are emitted by procedural geometry; texture slot wiring on `primitive3d` is tracked outside W1-1).
- MSAA antialiasing and browser WebGL DOM canvas.
- AC / A2R backend parity (deferred to Wave 1 closing gate).
