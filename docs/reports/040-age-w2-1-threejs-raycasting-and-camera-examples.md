# PLAN-040 r1 交付报告

五个程序化 Three.js r187 示例已接入 `IF-AGE-GFX-AV/W2-1`。内容覆盖立方体悬停与选中、球阵列逐实例拾取、Orbit、Pointer Lock 第一人称和 Fly。固定的 r187 条目与清单内容仍声明 `0 / 621` 全覆盖。

## 版本

- 上游播放器来自 `auto-ui@f505bf21957ec4a18d34b26eca86156bd6564aaf` 与 `auto-lang@a60f9a6e4f8ca450422e53ea1eb189dc0faffa2c`。发行播放器 SHA-256 为 `0AFD45D5818652CE7267F011641BFD9AB11C1A61B1EFE14E1B6DE73716E80854`。
- 受审候选 `04534cab97f539e40ab5ebc67140f81388fe2af3`。默认分支交付提交 `29e2326f556164f5de17726bd8ac443951ae352e`。

[示例规范](../specs/auto-graphics/threejs-w2-1-raycasting-camera.md) · [独立复审](../reviews/040-age-w2-1-threejs-raycasting-and-camera-examples.md) · [归档计划](../plans/archived/040-age-w2-1-threejs-raycasting-and-camera-examples.md)

## W2-1 验收

| 验收范围 | 实际结果 |
|---|---|
| 立方体拾取和 Resize / DPR | 中心三角面命中 `(0, 0, 0.75)`，距离 `7.25`。空白点击保留选中帧。800×600 和 1280×720（1.5 倍 DPR）命中同一个世界坐标。 |
| 实例射线拾取 | 1,000 个实例，1 次 draw call。索引 500 命中，像素差限于 `(236, 156, 244, 164)`。 |
| Orbit 与 Follow | Orbit 零输入帧完全一致，分别核对方位角与缩放，俯仰钳位约为 -1.259897 弧度。Follow 执行目标位移后按阻尼公式收敛。 |
| First Person 和 Fly | 像素面积分别由 9,450 增至 12,868 和由 3,364 增至 4,865。核对锁定门控、俯仰、前进，以及 Fly 升降和横滚。 |
| 负控恢复与冷跑 | 非法模式和整数 `pickable` 具名拒绝，既有 PNG 保持一致。还原合法源码和仓外中文路径回放均取得同一帧与见证。 |

受审候选完整验证 7.761 秒，运行 18 个播放器变体、Gallery 检查和两项失败恢复。原始时长及首次发现的 Oracle 差异记录于归档计划。

## Wave 1 和主线复测

`verify_wave1_gate.py --controls` 通过，204.250 秒。三组代表例和 Neon Tunnel Runner 四态的 AV、AC、A2R 像素差均为 0。三批旧示例验证耗时分别为 26.610、27.250 和 24.780 秒。缺件与收据篡改负控给出具名拒绝，Gallery 保持 `12 / 22 / 6`。

主线使用同一发行播放器复验五例和控制入口，耗时 7.631 秒，实例索引与像素差范围与受审结果一致。

## 清理

工作树、已合入分支和空组已清理。验证暂存目录共删除 479 个文件、50,399,110 字节，登记已同步。
