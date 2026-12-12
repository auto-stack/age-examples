# webgpu_lights_clustered_city (W3-1 / PLAN-044)

对标 Three.js r187 `#63 webgpu_lights_clustered_city`，使用 `clusteredLights3d` 在夜间低多边形建筑群中实时着色 128 盏动态彩色点光源，并搭配 ACES HDR Bloom 与指数雾。

```powershell
age-scene-player.exe examples/threejs/webgpu_lights_clustered_city/src out.png --large-scene --step 0.5 --large-scene-json witness.json
```
