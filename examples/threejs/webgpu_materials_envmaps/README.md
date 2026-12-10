# webgpu_materials_envmaps (AGE W1-2 Track A)

Replication of Three.js r187 `#97 webgpu_materials_envmaps` (`7e89746a687bb88271253698fa108b1dd59825d0`) demonstrating procedural analytical IBL (`envLight`) across metallic smooth, metallic rough, and glossy dielectric materials.

## What Is Implemented
- Zero direct lights: pure procedural `envLight(kind: "room"|"sky"|"studio")` illuminating 3 side-by-side spheres:
  1. Left (`x = -2.2`): smooth chrome (`metallic: 1.0`, `roughness: 0.06`)
  2. Center (`x = 0.0`): rough brushed metal (`metallic: 1.0`, `roughness: 0.90`)
  3. Right (`x = +2.2`): glossy dielectric (`metallic: 0.0`, `roughness: 0.14`)
- Reactive `--send DimEnv` reducing `envLight.intensity` from `1.35` to `0.35`.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgpu_materials_envmaps/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgpu_materials_envmaps/src dimmed.png --lighting-env --send DimEnv --stats-json stats.json
```

## Named Retained Gaps
- Procedural analytical IBL (`room`/`sky`/`studio`) replaces network cube texture PNGs.
- AC / A2R backend parity deferred to Wave 1 closing gate.
