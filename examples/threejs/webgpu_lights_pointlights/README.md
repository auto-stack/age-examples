# webgpu_lights_pointlights (AGE W1-2 Track A)

Replication of Three.js r187 `#69 webgpu_lights_pointlights` (`7e89746a687bb88271253698fa108b1dd59825d0`) showcasing multiple colored `pointLight` emitters with physical inverse-square cutoff attenuation, emissive indicator bulbs, and dynamic orbiting instances.

## What Is Implemented
- 4 colored `pointLight` emitters (`distance: 10.0`, `decay: 2.0`) with matching `emissive` indicator spheres.
- Glossy central `sphere` + `torus` hero + `instancedMesh` orbiting ring (`count: 24`, animated with `--tick` at zero mesh re-uploads).
- Reactive `--send ShiftLights` swapping left/right point light & indicator colors.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgpu_lights_pointlights/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgpu_lights_pointlights/src shifted.png --lighting-env --send ShiftLights --tick 0.5 --stats-json stats.json
```

## Named Retained Gaps
- External `WaltHead.obj` replaced with procedural sphere+torus bust.
- AC / A2R backend parity deferred to Wave 1 closing gate.
