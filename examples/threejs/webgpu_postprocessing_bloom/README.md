# webgpu_postprocessing_bloom (Three.js r187 #144)

Replicates Three.js `webgpu_postprocessing_bloom` using `postfx3d` with `Rgba16Float` HDR rendering and a 4-level downsample/upsample bloom glow chain around an ion-core sphere and torus assembly.

- Upstream r187 HTML SHA-256: `298e5809e048ab7b344e0c059a559bcfcae2fd8f2fae5d5b70262d7dcbbe154c`
- Interactive events: `--send BloomOff` (`bloom_enabled = false`), `--send SuperBloom` (`bloom_strength = 2.6`)
