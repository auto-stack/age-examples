# webgpu_tonemapping (Three.js r187 #208)

Replicates Three.js `webgpu_tonemapping` using `postfx3d` over an `Rgba16Float` HDR offscreen target with `"none"`, `"linear"`, `"reinhard"`, `"aces"`, and `"agx"` tone mapping curves and dynamic `exposure`.

- Upstream r187 HTML SHA-256: `a45985a37e268f9b6da4b457cf8853bf14ca440c5496893f0e00782c333b4994`
- Interactive events: `--send DimExposure` (`0.3`), `--send BrightExposure` (`2.6`)
