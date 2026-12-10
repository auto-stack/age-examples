# 环绕金字塔阵列

拖动绕锥体阵列旋转，滚轮缩放。远处锥体受指数平方雾影响。 几何与颜色由 Auto 源码生成。

从仓库根目录使用 PLAN-175 的发行播放器。

```powershell
age-scene-player.exe examples/threejs/misc_controls_orbit/src frame.png --interaction-camera --look "50,-26" --wheel 2 --step 0.35 --interaction-json witness.json
```

实窗入口如下。

```powershell
age-3d-window.exe examples/threejs/misc_controls_orbit/src --interaction-camera
```

## 与 r187 的差异

- 保留阻尼、缩放与俯仰限制，使用程序化四边锥和固定调色。
- 原例的屏幕空间平移不在 W2-1 Orbit 控制契约中。
