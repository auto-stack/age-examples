# 第一人称平台

实窗左键捕获指针，鼠标转向，WASD 在水平面移动，Esc 释放。 几何与颜色由 Auto 源码生成。

从仓库根目录使用 PLAN-175 的发行播放器。

```powershell
age-scene-player.exe examples/threejs/misc_controls_pointerlock/src frame.png --interaction-camera --lock true --look "12,-8" --keys w --step 0.25 --interaction-json witness.json
```

实窗入口如下。

```powershell
age-3d-window.exe examples/threejs/misc_controls_pointerlock/src --interaction-camera
```

## 与 r187 的差异

- W2-1 提供指针锁定和水平移动，角色碰撞、重力与跳跃由 W2-2 承接。
- 使用程序化平台和箱体，省略浏览器指针锁定遮罩。
