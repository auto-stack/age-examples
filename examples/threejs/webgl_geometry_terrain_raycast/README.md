# webgl_geometry_terrain_raycast (W3-1 / PLAN-044)

对标 Three.js r187 `#37 webgl_geometry_terrain_raycast`，验证 `terrain3d` fBm 高度图网格与精确表面射线拾取，同时联合展示 `voxelChunk3d` 贪心网格合并与 Voxel AO。

```powershell
age-scene-player.exe examples/threejs/webgl_geometry_terrain_raycast/src out.png --large-scene --pointer-down 240,180 --interaction-json pick.json --large-scene-json witness.json
```
