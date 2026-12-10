# webgpu_fog_height (AGE W1-2 Track A)

Replication of Three.js r187 `#41 webgpu_fog_height` (`7e89746a687bb88271253698fa108b1dd59825d0`) contrasting low-elevation dense fogged geometry against high-elevation unfogged geometry above `height_max`.

## What Is Implemented
- `fog3d(mode: "height", height_min: -1.5, height_max: 1.5, color: (0.16, 0.50, 0.94))` combined with `hemisphereLight` + `directionalLight`.
- Vivid crimson cubes at low elevation (`y = -1.2`, inside fog band) vs high elevation (`y = +2.3`, above `height_max`).
- Reactive `--send ClearFog` and `--send DenseFog` mutating fog density.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgpu_fog_height/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgpu_fog_height/src clear.png --lighting-env --send ClearFog --stats-json stats.json
```

## Named Retained Gaps
- `MeshPhongNodeMaterial` custom fog node replaced by `age3d.lighting-env.v1` built-in GGX + HeightFog.
- AC / A2R backend parity deferred to Wave 1 closing gate.
