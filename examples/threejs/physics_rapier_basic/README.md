# 堆叠与反弹

场景使用原创棋盘图与程序化几何，碰撞体与可见外形尺寸对应。

拖动环绕观察，滚轮缩放，R 重新释放箱体和小球。

在仓库根目录运行 PLAN-176 发行窗口。

```powershell
age-3d-window.exe examples/threejs/physics_rapier_basic/src --physics
```

同一源可以用离屏播放器重放。

```powershell
age-scene-player.exe examples/threejs/physics_rapier_basic/src frame.png --physics --step 0.1 --physics-json witness.json
```

## 与 r187 的差异

保留固定物体集合和手动重启。
