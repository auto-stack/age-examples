# webgl_batch_lod_bvh (W3-1 / PLAN-044)

对标 Three.js r187 `#8 webgl_batch_lod_bvh`，验证 `batchedMesh3d` 的视锥剔除、3 级距离 LOD 合批（<= 3 DrawCalls）与二元 AABB BVH 加速射线拾取。

```powershell
age-scene-player.exe examples/threejs/webgl_batch_lod_bvh/src out.png --large-scene --pointer-down 240,160 --large-scene-json witness.json --stats-json stats.json
```
