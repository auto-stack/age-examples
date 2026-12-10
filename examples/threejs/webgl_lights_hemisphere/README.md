# webgl_lights_hemisphere (AGE W1-2 Track A)

Replication of Three.js r187 `#61 webgl_lights_hemisphere` (`7e89746a687bb88271253698fa108b1dd59825d0`) demonstrating upper/lower hemisphere sky-ground lighting gradient, directional sunlight, Preetham sky, and linear distance fog.

## What Is Implemented
- `hemisphereLight` with reactive `sky_color` / `ground_color` (`--send ToggleHemi`).
- `directionalLight` key sun + `sky3d` atmosphere + `fog3d(mode: "linear")`.
- Procedural matte hero sphere, stylized wing capsules, ground plane, and distant fogged monoliths.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgl_lights_hemisphere/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgl_lights_hemisphere/src toggled.png --lighting-env --send ToggleHemi --stats-json stats.json
```

## Named Retained Gaps
- External `Flamingo.glb` replaced with pure Auto procedural primitives.
- Directional shadow map and custom dome shader deferred to future waves.
- AC / A2R backend parity deferred to Wave 1 closing gate.
