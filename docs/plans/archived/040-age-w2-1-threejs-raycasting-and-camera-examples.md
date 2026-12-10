---
plan_id: PLAN-040
status: archived
feature_name: AGE W2-1 Three.js 官方射线拾取与相机控制器示例复刻（轨道 A 第四批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-11
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-036, auto-ui/PLAN-175]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w2-1-raycasting-camera.md]
touched_goals: [GOAL-008]
---

# PLAN-040：AGE W2-1 Three.js 官方射线拾取与相机控制器示例复刻（轨道 A 第四批）

## 0. 变更摘要

2026-12-11，五个 W2-1 AV 示例已交付。主线复验通过，归档清理记录见 §9。

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、修改示例或运行脚本。

作为 [auto-ui/PLAN-175](../../../../auto-ui/docs/plans/archive/175-age-w2-1-raycasting-camera-controls-and-math3d.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 **`W2-1` 对应的 5 个 Three.js r187 官方示例复刻与独立交互 Oracle**。

## 1. 目标

固定消费 `auto-ui/PLAN-175` 交付的 `IF-AGE-GFX-AV/W2-1`（Raycasting、`Orbit`/`Follow`/`FirstPerson`/`Fly` 相机控制器与 `math3d.at` 噪声/阻尼扩展），用地道 Auto `node` / `view-3d` / `cameraController3d` / `model` / `on` 完成以下 5 例 AV 复刻：

1. `webgl_interactive_cubes`
2. `webgl_instancing_raycast`
3. `misc_controls_orbit`
4. `misc_controls_pointerlock`
5. `misc_controls_fly`

配套独立验证脚本 `tools/verify_threejs_w2_1.py --backend av --controls --out <scope>`，覆盖命中坐标/实例 ID 校验、Resize/DPR 重映射、4 种相机交互、负控恢复、仓外中文空格路径冷跑，以及 Wave 1（`verify_wave1_gate.py`）与 M1（`12/22/6`）零回归。

**非目标**：不包含 `W2-2` `rapier3d` 物理、`W2-3` 粒子与骨骼蒙皮、轨道 B 社区游戏与 AC/A2R 三端对齐（分别由 `PLAN-041` / `042` / `043` 承接）；绝不把 5 项 AV 复刻虚报为 r187 全覆盖（严格保持 `r187_full_coverage_count = 0 / 621`）。

## 2. 架构方案

目录组织：
* `examples/threejs/webgl_interactive_cubes/`
* `examples/threejs/webgl_instancing_raycast/`
* `examples/threejs/misc_controls_orbit/`
* `examples/threejs/misc_controls_pointerlock/`
* `examples/threejs/misc_controls_fly/`

每例纯程序化几何 + 离线 CC0 标定素材（不联网、不搬运无许可资源），由 `tools/verify_threejs_w2_1.py` 驱动 `age-scene-player` 注入确定性指针/滚轮/键盘序列，对比渲染帧与 JSON `witness` 命中信息。

## 3. 需求分析与 r187 冻结条目核对

* **基线身份**：`age-examples@2153756`；冻结目录来源 [threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)（`7e89746a687bb88271253698fa108b1dd59825d0`）。

| r187 ID | 冻结入口 SHA256 | r187 核心机制 | AGE W2-1 AV 复刻边界 |
|---|---|---|---|
| `#48 / webgl_interactive_cubes` | `665b23cfd57c4363ae69d86cfbe9e07b15438f93d875ee48005b36e4a4908390` | 随机分布立方体 + `Raycaster` 鼠标悬停/点击高亮 | `primitive3d`（`pickable: true`）+ `math3d.rand01` 确定性排布 + 命中高亮颜色翻转 |
| `#45 / webgl_instancing_raycast` | `9f5488f1c20afcb93a09c8ab6e4440ab681ce706c8ce904e46b2c51a40cad3cd` | 1,000+ `InstancedMesh` 实例射线命中单实例变色 | 1,000 实例球/柱阵列 + `hit_instance_id` 精确变色 + `draw_calls == 1` |
| `#8 / misc_controls_orbit` | `8306652ef227f92be38219cc2a9c09f5ef4f9d77dce84a6641358bfe53aec405` | 阻尼轨道相机拖拽/滚轮缩放/极角钳位 + 金字塔阵列 | `cameraController3d(mode: "orbit")` + 程序化圆锥金字塔实例化场景 + `FogExp2` |
| `#9 / misc_controls_pointerlock` | `62857e85defdf704d5c4056bfe666abf7fdccd72b39c55107d403b4f2df82637` | 指针锁定第一人称视角 + `WASD` 移动 + 地面/箱体 | `cameraController3d(mode: "first_person")` + 程序化阶梯平台场景（跳过物理重力部分留待 `W2-2` 补齐） |
| `#6 / misc_controls_fly` | `bfac9b0ff3a3f7f58bbb21db73cb09ff9de005d9dd85386228fdcface4f10f8a` | 6DoF 飞行相机穿行程序化星体场景 | `cameraController3d(mode: "fly")` + 确定性噪声分布小行星群 |

## 4. 测试与 Oracle 设计

`python tools/verify_threejs_w2_1.py --backend av --controls --out <scope>`：

| Case ID | 覆盖目标 | 验证内容与独立 Oracle |
|---|---|---|
| `V-COVER` | 目录与无回归 | 核对 5 例 r187 SHA256 与清单、`gallery.py validate --all`（`12/22/6`）及删例负控 |
| `V-INTERACT-CUBES` | `webgl_interactive_cubes` | 点击中心立方体像素 ROI 亮色翻转；点击空白背景未命中不变色；窗口 Resize（`800x600 -> 1280x720`）重点击仍准确 |
| `V-INST-RAYCAST` | `webgl_instancing_raycast` | 单批 `draw_calls == 1` 下命中特定 `instance_id`，仅该实例颜色改变且前后帧差像素集中在目标投影框内 |
| `V-CAM-ORBIT` | `misc_controls_orbit` | 零输入多帧完全一致；拖拽旋转 + 滚轮缩放改变视图 ROI；大俯仰拖动受极角钳位不翻转 |
| `V-CAM-FPS-FLY` | `misc_controls_pointerlock` & `fly` | 指针增量旋转偏航/俯仰 + `WASD` 前进位移后前景箱体投影面积可预测放大 |
| `V-RECOVER-COLD` | 负控恢复与冷跑 | 非法相机模式/`pickable` 类型报错保旧；仓外中文+空格路径冷跑与主仓同哈希 |

## 5. 规范增量与验收标准

* **规范增量（`SD-01`）**：新增 `docs/specs/auto-graphics/threejs-w2-1-raycasting-camera.md`，记录 5 例 AV 复刻入口、保留差异（如 PointerLock 物理跳跃留待 `W2-2`）与 Oracle 基线，保持 `r187_full_coverage_count = 0 / 621`。
* **验收标准（AC-01..AC-07）**：消费 `PLAN-175` 正式交付；5 例全部纯 Auto 运行并通过独立 Oracle、Resize 与负控；Wave 1 门禁及 `gallery.py validate --all` 零回归；独立 `research` 复审 `PASS` 后 `--ff-only` 合入归档。

## 6. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | `PLAN-175` 落主及用户授权 | 创建专属工作树，冻结 5 例 r187 清单与上游 `age-scene-player` 二进制 | AC-01 | [x] |
| T-02 | work | T-01 | 编写 `webgl_interactive_cubes` 与 `webgl_instancing_raycast` 示例与输入脚本 | AC-02 | [x] |
| T-03 | work | T-01 | 编写 `misc_controls_orbit`、`misc_controls_pointerlock`、`misc_controls_fly` 示例 | AC-02 | [x] |
| T-04 | work | T-02/03 | 编写 `tools/verify_threejs_w2_1.py` 并运行全部正控与 Resize/命中 Oracle | AC-03 | [x] |
| T-05 | work | T-04 | 运行负控恢复、仓外中文空格冷跑、`verify_wave1_gate.py` 与 `gallery.py` 回归 | AC-04 | [x] |
| T-06 | work | T-05 | 起草 `SD-01` Spec、登记保留差异并干净提交工作树 | AC-05 | [x] |
| T-07 | review | T-06 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-06 | [x] |
| T-08 | merge | T-07 pass | 主仓复跑并 `--ff-only` 合入 `master` | AC-07 | [x] |
| T-09 | merge | T-08 | 沉淀 Spec、更新索引与路线图并归档至 `archived/040` | AC-07 | [x] |
| T-10 | merge | T-09 | 清理 `ag-040` 工作树、分支与临时验证目录 | AC-07 | [x] |

## 9. 执行记录

2026-12-11，T-01 已启动。`auto-ui/PLAN-175` 已落至 `auto-ui@f505bf21957ec4a18d34b26eca86156bd6564aaf`，对应 `auto-lang@a60f9a6e4f8ca450422e53ea1eb189dc0faffa2c`。已创建并关联本聊天的唯一实施工作树为 `C:/Users/zhaop/.codex/worktrees/ag-040/age-examples`，分支 `codex/ag-040-raycasting-camera-examples`，基线 `8036d2c6eb3d755172975265825e3be90e3e7ca9`。

按 §3 核对的 5 个 r187 入口 SHA-256 均与冻结清单一致。清单文件 SHA-256 为 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`。上游主线发行与入口复测通过，已锁定 `D:/autostack/plan-artifacts/plan-040/bin/age-scene-player.exe`，SHA-256 为 `0AFD45D5818652CE7267F011641BFD9AB11C1A61B1EFE14E1B6DE73716E80854`。T-01 完成，冻结输入记录于同一临时范围的 `inputs.json`。

### W2-1 示例与控制验收

- 五个示例皆从实际 AV 播放器入口加载。初次启动发现普通网格颜色需三项 Float 表达式，`rand01` 的参数需显式 `i64`。改用标量通道和 `i64` 字面量，点中普通方块，坐标 `(0, 0, 0.75)`，法线 `(0, 0, 1)`，距离 `7.25`。
- 首轮全套脚本发现 Orbit 两帧相机一致，画面仍受示例本身的实例时间旋转影响。将示例阵列设为静止后，保留原像素等值断言并通过。第二轮原样复验到达两项负控，将 `pickable` 类型诊断核对为 `expected bool, found i32`。脚本随后复用已有 PNG 解码和像素取样，完整回放 9.661 秒。独立帧渲染与已返回帧的像素验证重叠后，当前代码完整回放 8.137 秒，18 个播放器变体单项 1.066–1.538 秒，Gallery 1.242 秒，两个拒绝与恢复分别 1.856 / 1.912 秒。
- 1000 实例命中索引 `500`，渲染统计为 1 次 draw call，像素差落在 `(236, 156, 244, 164)`。Resize 和 1.5 倍 DPR 的两次命中坐标相同。Orbit 极限俯仰 `-1.259897` 弧度，FPS / Fly 前景色面积从 9450 / 3364 增至 12868 / 4865。Follow 跟踪目标与相机在时间步内同向收敛。仓外中文空格路径文件与同输入正常路径的 PNG 及见证完全一致。
- 5 例场景及元数据、验证器与 `SD-01` 草案已提交 `18a100aaaf545e51900db5d01509bd1740c20914`，实施树干净。最终复审待 Wave 1 回归完成。
- 独立预审发现只缩放也会改变 `eye.x`，会漏检 Orbit 水平拖拽失效。候选 `04534cab97f539e40ab5ebc67140f81388fe2af3` 改用 Orbit 方位角，补充 FPS/Fly 的归一化俯仰与 Follow 阻尼预期，并实测先选中再点击空白保留选中帧。完整回放 7.761 秒，五例和 Gallery `12/22/6` 全部通过。

### Wave 1 回归

- `tools/gallery.py validate --all` 通过，计数 `12/22/6`。`tools/verify_wave1_gate.py --controls` 已排队，使用同一发行播放器。
- 首次等待执行槽 1502.759 秒。结束等待时 `PLAN-1327` 的 nextest 仍在运行，Wave 1 用例未开始。已重新排队，保留相同播放器与命令。
- 第二次等待 462.039 秒后开始执行。`verify_wave1_gate.py --controls` 完整通过，测试包装 204.250 秒，外层命令 204.393 秒。三个代表场景及 `neon_tunnel_runner` 四态的 AV、AC、A2R 像素差均为 0。缺失预编译目录和 AC/A2R 收据篡改均具名拒绝。Wave 1 三批轨道 A 分别 26.610 / 27.250 / 24.780 秒，全通过，Gallery 1.010 秒，计数 `12/22/6`，`r187_full_coverage_count = 0 / 621`。
- 工作阶段冻结在 `04534cab97f539e40ab5ebc67140f81388fe2af3`。实施代码、判据和 `SD-01` 草案已提交，工作树干净。当前主线 `39bfba074a05898cb94fd6f8ad5e06d5126a6da8` 相对实施父提交只含本计划冻结记录与目录状态，移交正式独立复审。

### 独立复审通过

独立只读复审对冻结候选给出 `PASS`。核对当前主线只增加计划文档，两份实施补丁等价。复审核对 8 个控制及边界行为、两项负控、Wave 1 三端证据和 `SD-01` blob `aaab4e137b4a138529c763f5edac5ac3578a90c6`。无未关闭发现，进入主线交付。

### 主线交付

受审实施和复审文档共三条补丁，重基后的 `git range-diff` 均等价。以 `--ff-only` 合入 `age-examples@29e2326f556164f5de17726bd8ac443951ae352e`。规范主线 blob 与受审值 `aaab4e137b4a138529c763f5edac5ac3578a90c6` 相同。主线用锁定播放器复跑 W2-1 全套控制在 7.631 秒内通过，仍命中实例 500，像素差范围 `(236, 156, 244, 164)`。Wave 1 的受审回归输入和入口与主线一致。

### 工件清理

核对专属工作树 `clean` 且提交已在主线，移除工作树、合入分支和空组。按登记核对 `D:/autostack/plan-artifacts/plan-040` 的字面绝对路径及 reparse point，清理 479 个文件、50,399,110 字节，并复核目录已不存在。AutoUI 路线图与两仓计划索引已更新。
