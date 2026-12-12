# `threejs/webgpu_gaussian_splat`

Track A replication of Three.js r187 `webgpu_gaussian_splat` (#43) using AGE `splat3d` (`age3d.gaussian-splat.v1`): 32,768 anisotropic 3D Gaussians projected via WGSL compute shaders, sorted back-to-front with 4-pass GPU Radix Sort, and composited against the opaque scene `Depth32Float` buffer alongside a stone pedestal and intersecting red pillar.
