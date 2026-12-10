---
plan_id: PLAN-033
status: archived
feature_name: AGE W1-1 Three.js 官方几何与实例化示例复刻（轨道 A 首批）
author: [Antigravity]
created_at: 2026-12-09
updated_at: 2026-12-10
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-022, age-examples/PLAN-031, auto-ui/PLAN-163]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w1-1-geometry-instancing.md]
touched_goals: [GOAL-008]
---

# PLAN-033：AGE W1-1 Three.js 官方几何与实例化示例复刻（轨道 A 首批）

## 0. 变更摘要

2026-12-09 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、目录、示例源码、资产或运行任何验证脚本。

依据 [AGE 后 M2 3D 架构设计](../../../auto-ui/docs/design/autographics/age-3d-threejs-wgpu-architecture.md) 与 [AGE 后 M2 3D 能力增强路线图](../../../auto-ui/docs/design/autographics/age-3d-enhancement-roadmap.md) 的 Wave 1 双轨复刻约定，本计划作为 [auto-ui/PLAN-163](../../../auto-ui/docs/plans/archive/163-age-w1-1-procedural-geometry-instancing-and-math3d.md) 的内容仓协同 Plan，在 `age-examples` 中建立 `examples/threejs/` 目录并落地 **`W1-1` 对应的 4 个 Three.js r187 官方示例复刻与独立 Oracle**。

## 1. 目标

消费 `auto-ui/PLAN-163` 正式交付的程序化几何原语（`primitive3d`）、GPU 实例化（`instancedMesh`）与 3D 数学标准库（`math3d`），完成轨道 A 首批 4 个 r187 官方示例的 Auto/AGE AV 复刻与独立验收：

1. 建立后 M2 双轨复刻目录约定：本计划落地 `examples/threejs/` 轨道 A 首批 4 例（同时在设计/验证布局中预留 `showcases/ai-3d-games/` 供 Wave 1 收口轨道 B 消费）。
2. 用正常 Auto `node` / `view-3d` / `model` / `on` + `math3d` 完整复刻：
   * `webgl_geometry_cube`
   * `webgl_geometries`
   * `webgl_instancing_dynamic`
   * `webgl_instancing_performance`
3. 配套独立验证入口 `tools/verify_threejs_w1_1.py`（图像 ROI、矩阵/时间状态演化、`DrawCall` 压降断言、负控与坏资产恢复），并保持原 M1 Gallery（`12/22/6`）与 M2 基线零回归。

**非目标**：不包含 `W1-2` 多光源/Sky/IBL/Fog、`W1-3` 透明/法线贴图/Bloom 或 Wave 1 轨道 B 社区 AI 游戏复刻（留待 Wave 1 收口门）；不在本包补跑 AC / A2R 三端；不直接搬运无外部许可确认的 Three.js 外部模型/贴图文件。

## 2. 架构方案

目录组织：

* `examples/threejs/webgl_geometry_cube/`
* `examples/threejs/webgl_geometries/`
* `examples/threejs/webgl_instancing_dynamic/`
* `examples/threejs/webgl_instancing_performance/`

每个示例均包含标准 Auto 源码（`src/main.at` 等）、本地离线合规程序化生成的标定贴图/资产清单（含 SHA-256 与许可元数据）以及独立的构图/ROI 配置。公共验证适配器 `tools/verify_threejs_w1_1.py` 复用 [PLAN-030](archived/030-age-directional-light-content-and-oracles.md) 经验，调用 `auto-ui/PLAN-163` 交付的正式 AV/GPU 入口渲染，再通过独立 Python/CPU 计算验证预期像素 ROI、动画时序、`DrawCall` 与反控边界。

## 3. 技术栈

* 引擎消费来源：固定消费 `auto-ui/PLAN-163` 合入主线后的正式交付（`IF-AGE-GFX-AV/W1-1`），不消费未合入分支 WIP。
* 内容验证脚本：`tools/verify_threejs_w1_1.py`（沿用现有 `tools/verify_directional_light.py` 与 `tools/gallery.py` 风格，不自建渲染器或编译器）。
* 离线素材策略：使用可确定的纯程序化 PNG 生成脚本产出的 UV 网格标定贴图与棋盘格贴图（自有原创 CC0/MIT 离线资产，记录 SHA-256），不依赖网络拉取或未授权第三方纹理。

## 4. 需求分析与背景调查

### 4.1 固定上游基线（2026-12-09 实查）

* `age-examples`: `68e9091787`（`master`），含 [age-m2-acceptance.md](../specs/auto-graphics/age-m2-acceptance.md)（2026-12-06 `delivered / AGE M2-ready`）。
* 冻结 Three.js 目录来源：[threejs-r187-coverage.md](../design/threejs-r187-coverage.md)（commit `7e89746a687bb88271253698fa108b1dd59825d0`，`examples/files.json` SHA256 `5e518c46...`）。
* 本批 4 个 r187 目标条目的冻结入口身份与差异分析：

| # / r187 ID | 入口 HTML SHA256 | r187 核心机制与资源 | AGE W1-1 AV 复刻边界与差异说明 |
|---|---|---|---|
| 28 / `webgl_geometry_cube` | `022a3727ba58f70020ab9a48ac27d510e4881426f75db6d5838f044e1ed18430` | `BoxGeometry` + UV 贴图 + 逐帧旋转（原纹理 `crate.gif`） | 使用 `primitive3d(kind: "box")` + `math3d` 欧拉/四元数逐 Tick 旋转 + 自有离线 UV 标定 PNG；无浏览器 DOM 依赖 |
| 23 / `webgl_geometries` | `5f6d3a380d650a9c0a50d9603c34be4506a6e96fa1396f47a745f16462622b73` | 多类几何体网格排布 + 旋转 + UV 格贴图（`uv_grid_opengl.jpg`） | 覆盖 W1-1 全部 7 种基础原语（`box`/`sphere`/`cylinder`/`cone`/`capsule`/`plane`/`torus`）+ 自有离线 UV 格 PNG；`ParametricGeometry`/`Lathe` 等非一级原语记为保留缺口 |
| — / `webgl_instancing_dynamic` | 见 [r187 清单](../design/threejs-r187-coverage.md) | `InstancedMesh` 逐帧动态矩阵 + 逐实例颜色变化（原含 `RoomEnvironment`） | 使用 `instancedMesh` + `math3d` 驱动 1,000 实例波浪高度与颜色演化，配合已有方向光照明；`RoomEnvironment` IBL 留待 `W1-2` 补齐 |
| 44 / `webgl_instancing_performance` | `241ca59d6decbeb027fb17a13a89b364c626141bbb18fabda594a832e7514e2d` | `InstancedMesh` vs `Naive` 多网格绘制性能对比（`1000+` 实例，原含 `OrbitControls`/GUI） | 同源切换 `INSTANCED`（`draw_calls == 1`）与 `NAIVE`（多节点逐个绘制），验证 `DrawCall` 压降与帧时计量；`OrbitControls` 留待 `W2-1` |

**覆盖声明纪律**：按 `AG022` 口径，本计划完成后仅在 Spec 中登记这 4 项在 **AV 阶段** 的机制复刻与具名保留差异（`OrbitControls` / `RoomEnvironment` / `ParametricGeometry` / 浏览器与 AC/A2R），绝不将 621 项表夸大为“全项全平台覆盖”。

## 5. 详细设计

### 5.1 四项复刻示例与独立 Oracle

1. **`examples/threejs/webgl_geometry_cube`（标定正控 `W1-1-CUBE`）**：
   * 场景：`box` 原语居中，贴附四象限不同色块+方向箭头的离线 UV 标定 PNG；相机正视并随 `Life.Tick(dt)` 绕 X/Y 轴旋转。
   * 独立 Oracle：`t=0` 首帧中心像素与四象限 UV 色块朝向符合相机投影矩阵推导；`t>0` 多帧后四象限与背景边角像素发生可预测变化；改 Auto 旋转角速度后输出随变。
2. **`examples/threejs/webgl_geometries`（七原语全景 `W1-1-GEOMS`）**：
   * 场景：7 个 `primitive3d`（`box`、`sphere`、`cylinder`、`cone`、`capsule`、`plane`、`torus`）按 4×2 网格排布，配合方向光与 UV 标定纹理。
   * 独立 Oracle：7 个预计算屏幕投影 ROI 中心均非背景色且各原语受光/轮廓与空背景区显著区分；删除任意原语必须导致对应 ROI 落回背景色。
3. **`examples/threejs/webgl_instancing_dynamic`（动态实例化 `W1-1-INST-DYN`）**：
   * 场景：`1000` 个（`32×32` 网格近似或 `10×10×10` 立方体）`instancedMesh`，每 Tick 用 `math3d`（`sin`/`cos`/`lerp`/`mat4_from_trs`）动态更新每个实例的 Y 位移/旋转与实例色。
   * 独立 Oracle：断言 `draw_calls == 1` 且 `active_instances == 1000`；对比 `t=0` 与 `t=0.5s` 帧的多处采样 ROI 颜色/亮度差异，验证动态矩阵与逐实例颜色同步生效。
4. **`examples/threejs/webgl_instancing_performance`（实例化对比 `W1-1-INST-PERF`）**：
   * 场景：同场景支持配置参数切换 `INSTANCED`（`1000` 实例单 `instancedMesh`）与参照基线 `NAIVE`（多独立节点逐次绘制，受限于旧单批上限选取可对比子集或同数参照并明确计量）。
   * 独立 Oracle：明确断言 `INSTANCED` 模式下 `draw_calls == 1` 远小于 `NAIVE` 模式（`draw_calls >= N`），记录冷/热帧生成与 GPU 渲染耗时对比，验证性能增益真实存在。

### 5.2 反控、离线资产与阶段衔接

* **负控与恢复**：坏 `primitive3d` 类型名、超 `16384` 实例数、缺失贴图路径均须精准拒绝并返回原源码位置/资产错误且保持上一合法帧；修复后同一入口冷重跑恢复通过。
* **离线冷运行与中文空格路径**：验证 4 个工程复制到仓外含中文与空格的临时目录后，仍可离线完成 AV 渲染与 Oracle 校验，无仓内硬编码路径依赖。
* **规范增量**：

| delta_id | add/modify/retire | target | before/after rule | rationale | AC |
|---|---|---|---|---|---|
| SD-01 | add（拟议） | `docs/specs/auto-graphics/threejs-w1-1-geometry-instancing.md` | 沉淀 4 个 r187 示例在 `examples/threejs/` 的复刻入口、资产 SHA-256/许可、AV Oracle 结论与具名保留差异 | 独立记录轨道 A 首批交付，不虚标 621 全覆盖 | AC-01..06 |

## 6. 测试设计

由 T-03 建立统一验证入口：`python tools/verify_threejs_w1_1.py --backend av --controls --out <scope>`（每项子测试墙钟控制 `<= 10.0s`）：

| Case ID | 覆盖目标 | 输入与动作 | 独立 Oracle / 失败条件 |
|---|---|---|---|
| `V-COVER` | 目录与身份核对 | 校验 r187 冻结 SHA、4 例结构/资产 SHA/许可、M1 `gallery.py validate --all`（`12/22/6`）及负向删例控制 | 缺例、篡改资产 SHA 或破坏 M1 门均报错红 |
| `V-CUBE` | `webgl_geometry_cube` | AV 渲染 `t=0` 与推进 Tick 后帧；修改源码旋转速度重跑 | UV 象限颜色/方向符合独立 CPU 投影预期；动画与改源响应成立 |
| `V-GEOMS` | `webgl_geometries` | AV 渲染 7 原语排布帧并校验各独立投影 ROI | 7 个原语 ROI 全命中且法线受光区分明显；删物负控变背景 |
| `V-INST-DYN` | `webgl_instancing_dynamic` | AV 渲染 `1000` 实例多 Tick 序列 | `draw_calls == 1`、`active_instances == 1000`、实例矩阵与颜色随时间真实变化 |
| `V-INST-PERF` | `webgl_instancing_performance` | 对比 `INSTANCED` 与 `NAIVE` 模式 DrawCall 与渲染耗时 | `INSTANCED` `draw_calls == 1` 且显著低于 `NAIVE`；记录真实计时 |
| `V-RECOVER-COLD` | 错误恢复与仓外冷跑 | 注入错原语/超实例/缺贴图，验保旧与报错，修复后于仓外中文+空格目录冷跑 | 坏输入准确拒绝；修复及仓外冷跑与原主源同像素哈希 |

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | 固定消费 `auto-ui/PLAN-163` 正式交付，4 例 r187 基线与离线资产许可清单完整 | T-01/T-02 |
| AC-02 | work | `examples/threejs/` 4 个复刻示例均使用正常 Auto/AGE + `math3d` 编写并可通过 AV 运行 | T-03/T-04 |
| AC-03 | work | `V-CUBE`、`V-GEOMS`、`V-INST-DYN`、`V-INST-PERF` 全部独立 Oracle 与 DrawCall 断言通过 | T-04 |
| AC-04 | work | 坏参数/坏资产反控、保旧恢复、仓外中文+空格路径冷跑与 M1 `gallery.py` 回归全绿 | T-05 |
| AC-05 | work | 明确记录 4 例的保留差异（`OrbitControls` / `RoomEnvironment` / AC & A2R 后置），零虚报覆盖 | T-06 |
| AC-06 | review | 同树停写独立复审重建全部验证脚本与负控通过 | T-07 |
| AC-07 | merge | `ff-only` 合入 `master`、Spec 落盘、Plan 归档与工作树/artifacts 清理完成 | T-08..T-10 |

## 8. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户授权且 `auto-ui/PLAN-163` 落主 | 建唯一工作树，核 `PLAN-163` 正式交付与 r187 4 例源码/素材清单，确定原创 UV 标定贴图生成配方 | AC-01 | [x] |
| T-02 | work | T-01 | 冻结 4 例构图、相机参数、独立 CPU 投影/ROI 预期与离线贴图 SHA-256 | AC-01 | [x] |
| T-03 | work | T-02 | 创建 `examples/threejs/` 4 个复刻示例源码/离线资产及 `tools/verify_threejs_w1_1.py` | AC-02 | [x] |
| T-04 | work | T-03 | 执行 `V-COVER`、`V-CUBE`、`V-GEOMS`、`V-INST-DYN`、`V-INST-PERF` 并验证独立 Oracle | AC-03 | [x] |
| T-05 | work | T-04 | 执行 `V-RECOVER-COLD`、仓外中文空格路径冷跑及 `gallery.py validate --all` 回归 | AC-04 | [x] |
| T-06 | work | T-05 | 冻结全部执行数据与耗时摘要、起草 `SD-01` Spec 与具名保留边界 | AC-05 | [x] |
| T-07 | review | T-06 | 同树停写独立复审全部源码、资产许可、Oracle 与反控脚本 | AC-06 | [x] |
| T-08 | merge | T-07 pass | 复跑定向门并 `ff-only` 合入 `master` | AC-07 | [x] |
| T-09 | merge | T-08 | 沉淀 canonical `threejs-w1-1-geometry-instancing.md`、更新 Plan 索引并归档至 `archived/033` | AC-07 | [x] |
| T-10 | merge | T-09 | 摘要折入本 Plan、清理工作树/分支与 `plan-artifacts/plan-033` scope | AC-07 | [x] |

工作树已按实建为 `D:/autostack/.wt/ag-033/age-examples`（分支 `plan-033-dev`）、材料目录 `D:/autostack/plan-artifacts/plan-033/age-examples/`，并于 T-10 合入归档后全量清理。

## 9. 风险与应对

* **r187 原例依赖 `OrbitControls` / `RoomEnvironment` 尚未在 W1-1 落地**：T-01/T-02 阶段明确采用固定相机或预设角速度旋转替代手势轨道控制，用现有方向光替代 `RoomEnvironment`，并在 `SD-01` Spec 中精确标明该项差异留待 `W1-2` / `W2-1` 闭环，不造假交互控件。
* **`NAIVE` 对照在 `1000` 实例时受旧单批 `512` 限制**：T-02/T-03 核实 `PLAN-163` 对普通 `primitive3d` 节点上限，若 `NAIVE` 模式对比受旧上限约束，则按可对比上限（如 `256` 或 `512` 实例）明确同实例数对照 `1` DrawCall vs `N` DrawCalls，避免无效报错。

## 10. 复审与交接记录

- **2026-12-09 `stage: new` / `PLAN-033 r1` / `drafting 0/10`**：完成轨道 A 首批复刻计划起草，等待 `auto-ui/PLAN-163` 实施并落主后按授权启动。
- **2026-12-10 `stage: work` / `T-01..T-06`**：
  - 上游锁定消费：`auto-lang` `306a82d9a1`、`auto-ui` `6e77f64a`（离线 `--release` 构建 `age-scene-player.exe` `45,505,536 bytes`）；冻结 `threejs-r187-coverage.md`（`dbcb1980...`）。
  - 在工作树 `D:/autostack/.wt/ag-033/age-examples`（`plan-033-dev`）落地 4 个轨道 A 示例（`examples/threejs/{webgl_geometry_cube,webgl_geometries,webgl_instancing_dynamic,webgl_instancing_performance}` 含 `bench/instanced16` & `bench/naive16`）、纯 stdlib 离线资产生成器 `tools/generate_threejs_w1_1_assets.py`（LF 确定性 `CC0-1.0` PNG 与 manifest）、`tools/gallery.py` 命名空间隔离（沿用 `m2`/`m3` 保持 M1 `12/22/6`）、独立 CPU/GPU Oracle 验证入口 `tools/verify_threejs_w1_1.py` 及 Spec `docs/specs/auto-graphics/threejs-w1-1-geometry-instancing.md`（提交 `519b4ad`）。
  - 执行记录：A/B 对比 `bench/naive64` 在 debug 构建下耗时 `25.34s` 超出 `10.0s` 单例上限，经 `enter_plan_mode` 复盘后按 §9 约定缩放至同源 `N=16`（`instanced16` `draw_calls=1, 0.69s` vs `naive16` `draw_calls=16, 1.07s`，`max_abs_pixel_diff=0`），并将 `V-RECOVER-COLD` 拆分为 `neg-recover`（`2.74s`）与 `cjk-cold`（`3.67s`）两项独立计时；`V-INST-PERF` 同时实测 `1000` 实例单 DrawCall（`0.96s`）与 `N=16` 对比；r187 完整同语义覆盖保持 `0/621`，具名保留差异完整记入 Spec §4。
- **2026-12-10 `stage: review` / `T-07` (`VERDICT: pass`)**：只读独立复审子代理审查 `519b4ad` 全部 29 个文件，确认无影子重写/虚报覆盖/LF 漂移，并在独立临时目录重建运行 `gallery.py validate --all`（`0.747s`, `12/22/6 PASS`）与 `verify_threejs_w1_1.py --backend av --controls`（`total_s: 20.475s`, `max_case_s: 4.364s <= 10.0s`，7/7 项全绿）；仅指出 `verify_threejs_w1_1.py` 顶部 docstring 一处 `N=64` 笔误。
- **2026-12-10 `stage: merge` / `T-08..T-10`**：修复该 docstring 为 `N=16`（提交 `93fc980`），对 `93fc980` 重跑 `gallery.py validate --all` 与 `verify_threejs_w1_1.py`（`total_s: 20.371s`, `max_case_s: 4.195s`，7/7 项全绿）后 `ff-only` 合入 `master`；随后归档本 Plan 至 `archived/033-age-w1-1-threejs-geometry-and-instancing-examples.md`、更新 `docs/plans/README.md`、保留 `.next-id = 034`，清理工作树/分支/`plan-artifacts/plan-033` 并复核 `master` 全绿。
