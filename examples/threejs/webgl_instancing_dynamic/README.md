# webgl_instancing_dynamic (AGE W1-1 Track A)

Replication of Three.js r187 `#43 webgl_instancing_dynamic` (`7e89746a687bb88271253698fa108b1dd59825d0`) driving `1,000` (`10 x 10 x 10`) dynamic GPU-instanced boxes in a single draw call.

## What Is Implemented
- Single `instancedMesh` (`count: 1000`, `draw_calls == 1`, `instances == 1000`, `mesh_uploads == 1`).
- Per-instance TRS matrices and per-instance RGB colors computed in pure Auto (`src/wave.at`) using `std::age_math3d` (`sin`, `cos`, `lerp`, `clamp`, `quat_from_euler_xyz`, `mat4_from_trs`).
- Zero mesh re-uploads across `--tick` steps; only the 80B/instance storage buffer updates.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgl_instancing_dynamic/src t0.png --instancing --stats-json stats.json
age-scene-player examples/threejs/webgl_instancing_dynamic/src t1.png --instancing --tick 0.5 --stats-json stats.json
```

## Named Retained Gaps
- `RoomEnvironment` IBL / `PMREMGenerator` (deferred to `W1-2`).
- `OrbitControls` / lil-gui controls (deferred to `W2-1`).
- AC / A2R backend parity (deferred to Wave 1 closing gate).
