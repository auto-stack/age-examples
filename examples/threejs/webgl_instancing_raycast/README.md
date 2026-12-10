# 千实例射线拾取

40 × 25 球阵列在单次 draw call 内为选中球着色。 几何与颜色由 Auto 源码生成。

从仓库根目录使用 PLAN-175 的发行播放器。

```powershell
age-scene-player.exe examples/threejs/webgl_instancing_raycast/src frame.png --interaction-camera --pointer-down "240,160" --stats-json stats.json --interaction-json witness.json
```

实窗入口如下。

```powershell
age-3d-window.exe examples/threejs/webgl_instancing_raycast/src --interaction-camera
```

## 与 r187 的差异

- 保留单批实例拾取和颜色更新，使用球形网格与固定排列。
- 原例的 GUI 和 Stats 面板由播放器的统计 JSON 替代。
