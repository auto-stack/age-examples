# webgl_instancing_performance (AGE W1-1 Track A)

Replication of Three.js r187 `#44 webgl_instancing_performance` (`7e89746a687bb88271253698fa108b1dd59825d0`), comparing single-batch `instancedMesh` (`draw_calls == 1`) against per-object `primitive3d` (`NAIVE`, `draw_calls == N`).

## Variants
- `src/` (`INSTANCED`, `N = 1000`): 1,000 torus instances rendered in **1 draw call** and **1 mesh upload**.
- `bench/instanced16/`: 4x4 (`N = 16`) torus grid rendered in **1 draw call** and **1 mesh upload**.
- `bench/naive16/`: identical 4x4 (`N = 16`) torus grid rendered via 16 individual `primitive3d` rows (**16 draw calls**, 1 shared mesh upload).

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgl_instancing_performance/src perf1000.png --instancing --stats-json perf1000.json
age-scene-player examples/threejs/webgl_instancing_performance/bench/instanced16 instanced16.png --instancing --stats-json instanced16.json
age-scene-player examples/threejs/webgl_instancing_performance/bench/naive16 naive16.png --instancing --stats-json naive16.json
```

## Named Retained Gaps
- `OrbitControls` / lil-gui live dropdown (deferred to `W2-1`; A/B variants provided as `bench/instanced16` and `bench/naive16`).
- `BufferGeometryLoader` Suzanne asset / `MeshNormalMaterial`.
- AC / A2R backend parity (deferred to Wave 1 closing gate).
