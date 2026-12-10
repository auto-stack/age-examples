# 256 个刚体的下落阵列

方块通过同一个实例批发布，完全透明的地面仍会承接碰撞。

拖动查看阵列，滚轮缩放，R 将方块送回起点。

在仓库根目录运行 PLAN-176 发行窗口。

```powershell
age-3d-window.exe examples/threejs/physics_rapier_instancing/src --physics
```

同一源可以用离屏播放器重放。

```powershell
age-scene-player.exe examples/threejs/physics_rapier_instancing/src frame.png --physics --step 0.1 --physics-json witness.json
```

## 与 r187 的差异

使用确定性的方块阵列和手动重启。
