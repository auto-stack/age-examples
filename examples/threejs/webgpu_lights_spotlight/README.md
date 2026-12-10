# webgpu_lights_spotlight (AGE W1-2 Track A)

Replication of Three.js r187 `#73 webgpu_lights_spotlight` (`7e89746a687bb88271253698fa108b1dd59825d0`) demonstrating `spotLight` cone angle and `penumbra` falloff on a matte floor and statue assembly.

## What Is Implemented
- Aimed `spotLight` with `distance: 18.0`, `decay: 1.5`, and reactive `angle` / `penumbra` (`--send TightCone` vs `--send WideSoft`).
- Low-intensity `hemisphereLight` fill + procedural pedestal/statue + broad matte floor clearly showing inner cone, penumbra ring, and unlit outer region.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgpu_lights_spotlight/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgpu_lights_spotlight/src tight.png --lighting-env --send TightCone --stats-json stats.json
age-scene-player examples/threejs/webgpu_lights_spotlight/src wide.png --lighting-env --send WideSoft --stats-json stats.json
```

## Named Retained Gaps
- External `Lucy.ply` replaced with procedural cone+capsule+sphere figure.
- SpotLight shadow map / cookie texture projection omitted in W1-2.
- AC / A2R backend parity deferred to Wave 1 closing gate.
