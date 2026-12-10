# 射线拾取立方体

五个程序化立方体支持黄色悬停和红色选中。 几何与颜色由 Auto 源码生成。

从仓库根目录使用 PLAN-175 的发行播放器。

```powershell
age-scene-player.exe examples/threejs/webgl_interactive_cubes/src frame.png --interaction-camera --pointer-move "240,160" --pointer-down "240,160" --interaction-json witness.json
```

实窗入口如下。

```powershell
age-3d-window.exe examples/threejs/webgl_interactive_cubes/src --interaction-camera
```

## 与 r187 的差异

- 原例的多立方体随机姿态缩为 5 个可独立验收的程序化立方体。
- 原例的移动相机与 Stats 面板不在本示例范围。
