---
plan_id: PLAN-043
status: drafting
feature_name: AGE Wave 2 收口门（二）：轨道 B 物理/FPS 综合游戏复刻与 W2 AV/AC/A2R 三端总验收
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [age-examples/PLAN-040, age-examples/PLAN-041, age-examples/PLAN-042, auto-ui/PLAN-178]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/wave2-closing-gate-and-track-b-games.md]
touched_goals: [GOAL-008]
---

# PLAN-043：AGE Wave 2 收口门（二）：轨道 B 物理/FPS 综合游戏复刻与 W2 AV/AC/A2R 三端总验收

## 0. 变更摘要

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、编写游戏源码或运行门禁。

参照 Wave 1 收口门 [PLAN-036](archived/036-age-w1-closing-gate-track-b-and-three-backend.md) 成功范式，固定消费 [auto-ui/PLAN-178](../../../auto-ui/docs/plans/178-age-w2-ac-a2r-three-backend-parity.md) 与轨道 A 三批内容 `PLAN-040/041/042`，完成 **Wave 2 轨道 B 社区 AI 3D 游戏综合复刻 + 全套 W2 能力 AV / AC / A2R 三端总验收**。

## 1. 目标

1. **落地 2 款 Wave 2 轨道 B 可玩社区 AI 3D 游戏复刻（`showcases/ai-3d-games/`）**——均配置 `game.json` 支持零参数独立 `.exe` 直启与完整交互 HUD：
   * **主力旗舰 `arena_fps_bot`**（对标 Three.js r187 `#1 / games_fps` 与社区 AI 低多边形竞技场射击游戏）：整合 `FirstPerson` 指针锁定视角、`rapier3d` `characterController3d`（台阶/斜坡/跳跃/碰撞）、物理投射弹丸与射线命中判定、`particleEmitter3d` 枪口火花与击中爆炸粒子、以及带骨骼动画的 CC0 原创巡逻机器人靶标。
   * **载具伴随例 `arcade_rally_3d`**（社区 AI 3D 街机拉力赛复刻）：整合 `rapier3d` `vehicleController3d` 四轮悬架、阻尼 `Follow` 相机、跳台坡道 Trigger 检查点计时与尘埃/刹车火花 Billboard 粒子。
2. **建立 Wave 2 统一三端总门禁 `tools/verify_wave2_gate.py --controls`**：
   * 覆盖 `W2-1`、`W2-2`、`W2-3` 代表性跨切例及 2 款轨道 B 游戏多交互姿态在 **AV / AC（`--ac-modules` + `--ac-load`）/ A2R（`--a2r-modules` + `--a2r-load`）** 下的逐像素（`max_channel_diff <= 2`）与物理 witness 一致性对比。
   * 执行 AC/A2R 收据篡改与缺失预编译目录负向控制、回归 `verify_threejs_w2_1..3 --controls`（13 个 W2 轨道 A 例）、`verify_wave1_gate.py --controls`（Wave 1 三端 15 例 + `neon_tunnel_runner`）与 `tools/gallery.py validate --all`（严格保持 `r187_full_coverage_count = 0 / 621`）。

## 2. 架构方案

目录组织：
* `showcases/ai-3d-games/arena_fps_bot/`（`src/`, `assets/` 原创 CC0 骨骼模型/贴图, `game.json`, `showcase.json`, `README.md`）
* `showcases/ai-3d-games/arcade_rally_3d/`（`src/`, `assets/`, `game.json`, `showcase.json`, `README.md`）
* `tools/verify_wave2_gate.py`（复用 `verify_wave1_gate.py` 架构，并行调度代表例、轨道 B 游戏多态、负控与回归套）

## 3. 需求分析与锚定来源

* **基线身份**：`age-examples@2153756`。
* **锚定参考**：
  * Three.js r187 `#1 / games_fps`（冻结 SHA256 `693a33bedc395d5a5b3f9f08108c9d14df8604db30e3cdcf47ebbc501b399cc3`）与社区 MIT/CC0 AI Three.js FPS / 街机赛车玩法规格（严禁搬运外部无许可模型或贴图）。
  * 直接继承 `PLAN-037..039` 沉淀的 `age-3d-window` 零参数 `game.json` 直启与 `.gitignore` `*.exe` 约定，两款游戏均可开箱即玩。

## 4. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `arena_fps_bot` 与 `arcade_rally_3d` 均使用纯 Auto + 原创 CC0 离线资产实现完整闭环玩法，支持 `game.json` 零参数 `.exe` 启动与 `Restart` | T-02..T-04 |
| AC-02 | work | `verify_wave2_gate.py --controls` 验证 W2-1/2/3 代表例与两款轨道 B 游戏在 AV / AC / A2R（含 `--ac-load`/`--a2r-load`）渲染 `max_channel_diff <= 2` | T-05/T-06 |
| AC-03 | work | 负控（AC/A2R 收据篡改、缺失加载目录）精确拒止；`verify_threejs_w2_1..3`、`verify_wave1_gate.py` 及 `gallery.py validate --all`（`0 / 621`）全绿 | T-06 |
| AC-04 | work | 撰写 `docs/specs/auto-graphics/wave2-closing-gate-and-track-b-games.md` 并干净提交 `ag-043` 工作树 | T-07 |
| AC-05 | review | 独立只读 `research` 子代理复审 `PASS` | T-08 |
| AC-06 | merge | `--ff-only` 合入 `master`、主仓复跑 `verify_wave2_gate.py --controls` 通过，归档并更新索引与路线图，清理 `ag-043` | T-09/T-10 |

## 5. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | `auto-ui/PLAN-178` 与 `PLAN-040..042` 均已归档 | 创建 `D:\autostack\.wt\ag-043`（`plan-ag-043-dev`），锁定 `release/age-scene-player.exe` 与 `release/age-3d-window.exe` | AC-01 | [ ] |
| T-02 | work | T-01 | 为 `arena_fps_bot` 与 `arcade_rally_3d` 生成离线 CC0 资产（贴图/骨骼靶标）与 `game.json`/`showcase.json` | AC-01 | [ ] |
| T-03 | work | T-02 | 编写 `arena_fps_bot` 与 `arcade_rally_3d` 完整可玩 Auto 源码并冒烟验证桌面试玩与爆炸/物理/拾取体验 | AC-01 | [ ] |
| T-04 | work | T-03 | 用 `age-3d-window.exe` 验证两款游戏零参数实窗交互与 `Restart` 状态复位 | AC-01 | [ ] |
| T-05 | work | T-04 | 编写 `tools/verify_wave2_gate.py`（W2 代表例 + 游戏多态 AV/AC/A2R + 负控 + W1/W2 全回归） | AC-02/03 | [ ] |
| T-06 | work | T-05 | 执行 `python tools/verify_wave2_gate.py --controls` 全绿通过 | AC-02/03 | [ ] |
| T-07 | work | T-06 | 撰写 `wave2-closing-gate-and-track-b-games.md` Spec 并干净提交工作树 | AC-04 | [ ] |
| T-08 | review | T-07 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-05 | [ ] |
| T-09 | merge | T-08 pass | `--ff-only` 合入 `age-examples` `master` 并在主仓复跑 `verify_wave2_gate.py --controls` | AC-06 | [ ] |
| T-10 | merge | T-09 | 归档 `PLAN-043`、更新索引与路线图（标记 Wave 2 里程碑完成），清理 `ag-043` 工作树与分支 | AC-06 | [ ] |

预定唯一工作树：`D:\autostack\.wt\ag-043`（分支 `plan-ag-043-dev`，尚未创建）。
