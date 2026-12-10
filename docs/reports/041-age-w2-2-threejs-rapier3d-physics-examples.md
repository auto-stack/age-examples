# PLAN-041 r1 交付报告

四个 Three.js r187 物理示例使用 `IF-AGE-GFX-AV/W2-2`，覆盖落体、反弹、批量实例、角色斜坡与触发器和四轮载具。轨道 A 使用原创几何与 CC0 棋盘资产，覆盖清单仍为 `0 / 621` 完整覆盖。

## 交付身份

- 引擎为 `auto-ui@22502f4ea8e0dcd9357ee684a76c0b6525683bce` 与 `auto-lang@a33629782160493b438e16ffc086b3bac669415d`。
- Windows 发行播放器 SHA-256 为 `B60DA9EDAA05758F37867CC6134C590FC2E9E567E9A6C99101808561EC6AFB7C`。发行窗口 SHA-256 为 `CF51E7092147CB436FB66BC6F0354BF4C57AB71F227B31AA169FDDE7F263FACA`。
- 已审实施提交 `d2ec46ae6c8159dfc231c2b02b542d944a1e9e41`，默认分支快进交付至 `b4721b180ccfe7189a63255f2269020b102a1926`，规范 Git blob `4e623a3b5548ed448ace0cf39a2da582e6c1d7aa`。

## 实测结果

| 场景 | 观测 |
|---|---|
| 基础落体 | 小球第 24 Tick 的高度为 2.7070255 米，速度为 −3.9239974 米/秒。弹起、落稳、重启和仓外中文空格路径的四类文件一致性均通过。 |
| 实例 | 256 个箱体在第 128 Tick 落稳，768 个速度分量全部为零。初始与落稳均为 1 draw 和 256 个提交实例。 |
| 角色 | 角色走上斜坡，受墙阻挡时仍侧移超过 1 米。触发器指示灯红色中位数由 128 到 255。 |
| 载具 | 左右转向与偏航方向一致。坡道第 180 Tick 四轮接地，刹车后绝对速度为转弯速度的 24.1%。 |

两个负控分别用负碰撞半尺寸和 4097 个实例。拒绝后 PNG、物理、相机与统计文件的八项 SHA-256 均保持。修复版受审完整命令耗时 6.614 秒，主线复跑耗时 6.204 秒。

`verify_threejs_w2_1.py --controls` 6.229 秒通过，`verify_wave1_gate.py --controls` 188.541 秒通过。Gallery 主线验证 1.040 秒，保持 12 个逻辑项、22 个子项、6 个引擎锁。

[规范](../specs/auto-graphics/threejs-w2-2-rapier3d-physics.md) · [独立复审](../reviews/041-age-w2-2-threejs-rapier3d-physics-examples.md) · [归档计划](../plans/archived/041-age-w2-2-threejs-rapier3d-physics-examples.md)
