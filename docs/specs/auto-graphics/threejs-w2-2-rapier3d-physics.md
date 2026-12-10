# AGE W2-2 Rapier3D 轨道 A 示例

PLAN-041 消费 PLAN-176 的 `IF-AGE-GFX-AV/W2-2`。四个示例通过 `age-scene-player --physics` 和 `age-3d-window --physics` 加载同一份 Auto 源。播放器支持按序传入 `--step`、`--physics-command` 和 `--send Restart`，并通过 `--physics-json` 记录真实固定 Tick 状态。

| 示例 | 场景与独立核对 |
|---|---|
| `physics_rapier_basic` | 两个箱体和一个球落到纹理地面。24 Tick 的球高与速度匹配 Rapier 四个内部步的重力积分，56 Tick 已向上反弹。480 Tick 后箱体中心高度为 `0.40`、`1.20` 米，球心为 `0.35` 米，容差 `0.018` 米。重启重放的 PNG、相机和物理数据一致。 |
| `physics_rapier_instancing` | 256 个动态方块使用同一实例批，零透明度地面保留真实碰撞。128 Tick 全部中心落在 `0.125 ± 0.009` 米内，高度方差低于初始值的千分之一。起始和落稳视图均为 1 draw、256 个提交实例。 |
| `physics_rapier_character_controller` | 胶囊角色通过台阶和 30° 斜坡，沿更陡面侧移。验证接地、跳跃、跟随相机、传感器进入与离开。按相机矩阵投影指示灯，在进入传感器后测得红通道中位数上升。 |
| `physics_rapier_vehicle_controller` | 同一底盘的正反转向产生相反位移和偏航，刹车降低速度。直行上坡时检查车身高度和四轮接地及悬架长度。 |

`python tools/verify_threejs_w2_2.py --backend av --controls --out <目录>` 检查全部场景。反控拒绝负碰撞尺寸和超刚体预算，并校验四类既有成功产物的 SHA-256。仓外中文空格目录重放同一落体场景，比较完整检查数据和 PNG。显示用的 32×32 棋盘 PNG 为原创程序化资产，许可证为 `CC0-1.0`，校验和与生成配方见示例清单。其他示例只使用程序化几何和颜色。

与 Three.js r187 入口的对应关系由各示例 manifest 绑定。保留固定对象集合和手动重启，使用胶囊角色、场景指示灯和独立车轮。完整 r187 覆盖计数保持 `0 / 621`。 [冻结覆盖清单](../../design/threejs-r187-coverage.md)
