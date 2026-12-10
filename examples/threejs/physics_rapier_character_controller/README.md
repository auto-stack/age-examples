# 台阶、斜坡与传感器

走过矮台阶与 30° 斜坡，试着沿更陡的阻挡面侧移。

WASD 或方向键移动，空格跳跃，R 重启。通过入口时指示灯变亮。

在仓库根目录运行 PLAN-176 发行窗口。

```powershell
age-3d-window.exe examples/threejs/physics_rapier_character_controller/src --physics
```

同一源可以用离屏播放器重放。

```powershell
age-scene-player.exe examples/threejs/physics_rapier_character_controller/src frame.png --physics --step 0.1 --physics-json witness.json
```

## 与 r187 的差异

使用胶囊角色、跟随镜头与场景指示灯。
