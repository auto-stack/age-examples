# AGE Wave 2 轨道 B 与三端总验收

> PLAN-043 · GOAL-008

## 可玩入口

两个游戏均由 `game.json` 指定 Wave 2 场景，Windows 发行工具从游戏目录以零参数进入。项目只需要本地 `src` 和 `assets`。每件原创建模、纹理、粒子图和音效均在 `showcase.json` 登记 CC0-1.0 及 SHA-256。原有 Wave 1 隧道游戏继续供 Wave 1 门禁使用。

| 游戏 | 交互和状态 |
|---|---|
| Signal Bastion | 指针锁定、三次命中完成回合、离线八关节机器人、左键命中射线、右键物理弹丸、胶囊移动与能量跳板、相机空间视图模型及剩余弹量。R 恢复回合、角色、机器人和粒子。 |
| Prism Coast Rally | 连续三角形物理路面、四轮悬架、转向及刹车、Follow 航向及侧滑倾斜、加速带的真实速度增量、加宽 FOV、尾焰与路面尘埃、四关卡计时。R 恢复路线、车辆和最佳圈。 |

## 三端门禁

`python tools/verify_wave2_gate.py --controls` 使用已构建的 `age-scene-player`。可用 `--player-bin` 指定身份明确的发行工具，用 `--runtime-manifest` 指定已准备文本与进程内集合运行时。输出写入仓外的新目录，逐次记录计划的动作、进程结果和 PNG/JSON 见证。

- 轨道 A 的拾取、载具和混合姿态各使用一个实际例。两个游戏验证射线、投射物、跳板、加速、腾空、刹车、四段检查点和重置。
- 每个工程先生成 AC/A2R 制品，再用同一制品冷装载该工程的各交互状态。交互、物理和特效 JSON 必须等价，像素最大通道差允许 2。
- 篡改两个后端的 Wave 2 收据版本及缺失两个冷载目录都必须按指定诊断拒绝，原有 PNG 和 JSON 文件不被改写。
- 回归 Wave 1 门禁、Wave 2 轨道 A 的三批控制和 gallery。冻结的 r187 覆盖文档保持 0 / 621。

[引擎会话规范](../../../../auto-ui/docs/specs/auto-graphics/w2-three-backend-parity.md)
