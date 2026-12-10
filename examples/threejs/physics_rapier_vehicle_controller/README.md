# 悬架绕行与坡道

四个轮子独立显示悬架位移和姿态，跟随镜头在坡道上继续追踪底盘。

W/S 加速和倒车，A/D 转向，空格刹车，R 重启。

在仓库根目录运行 PLAN-176 发行窗口。

```powershell
age-3d-window.exe examples/threejs/physics_rapier_vehicle_controller/src --physics
```

同一源可以用离屏播放器重放。

```powershell
age-scene-player.exe examples/threejs/physics_rapier_vehicle_controller/src frame.png --physics --step 0.1 --physics-json witness.json
```

## 与 r187 的差异

使用单车坡道和程序化车身。
