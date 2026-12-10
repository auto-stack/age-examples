# webgpu_sky (AGE W1-2 Track A)

Replication of Three.js r187 `#197 webgpu_sky` (`7e89746a687bb88271253698fa108b1dd59825d0`) demonstrating procedural Preetham atmospheric scattering (`sky3d`), Mie sun glow, sky dome reflection (`envLight(kind: "sky")`), and reactive sun elevation presets.

## What Is Implemented
- Fullscreen Preetham `sky3d` shader with reactive `sun_direction`, `turbidity`, `rayleigh`, and `exposure`.
- Message presets `--send HighNoon`, `--send Sunset`, and `--send Hazy`.
- Paired foreground metallic sphere illuminated by `envLight(kind: "sky")` + `directionalLight`.

## Run (AV Backend)
```powershell
age-scene-player examples/threejs/webgpu_sky/src out.png --lighting-env --stats-json stats.json
age-scene-player examples/threejs/webgpu_sky/src sunset.png --lighting-env --send Sunset --stats-json stats.json
```

## Named Retained Gaps
- Browser GUI / `OrbitControls` mapped to `--send` preset events.
- AC / A2R backend parity deferred to Wave 1 closing gate.
