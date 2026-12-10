# 飞越小行星带

WASD 飞行，R/C 升降，Q/E 横滚，鼠标控制偏航和俯仰。 几何与颜色由 Auto 源码生成。

从仓库根目录使用 PLAN-175 的发行播放器。

```powershell
age-scene-player.exe examples/threejs/misc_controls_fly/src frame.png --interaction-camera --lock true --look "20,-12" --keys wre --step 0.25 --interaction-json witness.json
```

实窗入口如下。

```powershell
age-3d-window.exe examples/threejs/misc_controls_fly/src --interaction-camera
```

## 与 r187 的差异

- 使用可重复噪声生成程序化小行星和前景标记。
- 省略原例浏览器辅助界面与外部资产。
