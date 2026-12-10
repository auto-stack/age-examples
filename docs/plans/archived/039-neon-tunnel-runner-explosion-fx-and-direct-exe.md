---
plan_id: PLAN-039
status: archived
feature_name: 旗舰 3D 游戏 `neon_tunnel_runner` 四层 3D 撞击爆炸特效与可双击独立 `.exe`
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-174, age-examples/PLAN-038]
supersedes_spec_components: []
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-039：`neon_tunnel_runner` 3D 撞击爆炸特效与可双击 `.exe` 直启

## 0. 变更摘要

2026-12-10 完成全部 7 步并归档（`archived` / `7/7`）。协同 [auto-ui/PLAN-174](../../../auto-ui/docs/plans/archive/174-age-3d-window-direct-exe-and-explosion-fx.md)：
1. 在 `src/main.at` 新增 4 层纯 Auto 3D 撞击爆炸与护盾爆裂特效（火球膨胀 `blast_fireball`、倾斜冲击波环 `blast_shockwave`、6 块抛射燃烧碎块 `blast_shard_1..6`、阻尼相机震动 `.shake_x`/`.shake_y` 及 `.ShieldBurst` 蓝色等离子碎裂分支），在 `.PhysicsStep` 内 60 Hz 推演，播完或 `.Restart` 时彻底隐身复用，保持 AV/AC/A2R 逐像素一致。
2. 新增 `game.json` 与 `.gitignore` `*.exe` 规则，支持把编译好的 `neon-tunnel-runner.exe` 直接放在游戏目录内零参数双击即玩。
3. 同步更新 `tools/verify_wave1_gate.py`（`draw_calls == 15`、`instances == 63`）、`showcase.json` 与 `README.md`。

## 1. 目标

1. 为 `neon_tunnel_runner` 实现 `Hit` / `ShieldBurst` 3D 多层爆炸动画与相机震动，确保 `Ready` / `Restart` 基线像素零差异且三端（AV/AC/A2R）完全同源。
2. 提供 `game.json` 与 `.gitignore` 支持，完成 `1280x720` 中爆帧视觉核验与 `verify_wave1_gate.py --controls` 全量门禁。
3. 独立复审、合入主分支、部署 `neon-tunnel-runner.exe` 并零参数拉起直启试玩窗口。

## 2. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `1280x720` `--smoke-hit` 中爆实图清晰呈现爆炸火球、冲击波环与飞散碎块；`Restart` 精准复位 | T-02/T-03 |
| AC-02 | work | `python tools/verify_wave1_gate.py --controls` 全绿（`draw_calls=15, instances=63`, AV/AC/A2R `max_diff=0`, `0/621`） | T-04 |
| AC-03 | review | 独立只读 `research` 子代理复审 `PASS` | T-05 |
| AC-04 | merge | `--ff-only` 合入主仓复测并归档清理 `ag-039`，部署并零参数启动 `neon-tunnel-runner.exe` 成功 | T-06/T-07 |

## 3. 实施步骤

| T | owner_stage | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|
| T-01 | work | 分配 `PLAN-039`，更新索引并创建 `D:\autostack\.wt\ag-039`（`plan-ag-039-dev`） | AC-01 | [x] |
| T-02 | work | 更新 `main.at`（4 层爆炸 + `.ShieldBurst` + 震动）、`game.json`、`.gitignore`、`showcase.json`、`README.md`、`verify_wave1_gate.py` | AC-01 | [x] |
| T-03 | work | 运行 `age-3d-window.exe --smoke-hit` 检查 `1280x720` 中爆实图并验证 `verify_wave1_gate.py --controls` | AC-01/AC-02 | [x] |
| T-04 | work | 干净提交 `plan-ag-039-dev` | AC-02 | [x] |
| T-05 | review | 独立只读 `research` 子代理复审并闭环问题 | AC-03 | [x] |
| T-06 | merge | `--ff-only` 合入 `age-examples` `master` 并主仓复跑总门 | AC-04 | [x] |
| T-07 | merge | 归档 `PLAN-039`，更新索引，清理 `ag-039` 并部署启动独立 `neon-tunnel-runner.exe` | AC-04 | [x] |

唯一工作树：`D:\autostack\.wt\ag-039`（分支 `plan-ag-039-dev`，已清理）。

## 4. Verification & Landing Summary

- **交付提交**：`age-examples@5383fcc`（`--ff-only` 合入 `master`）。
- **独立复审**：`17b09d8f-3c41-4faf-a1df-4be4a1e221ad` -> `Verdict: PASS`，零阻塞问题。
- **门禁与视觉验收**：
  - `python tools/verify_wave1_gate.py --controls`（工作树 `184.92s` / 复审 `182.62s` / `master` 主仓 `213.52s` 全绿 PASS）：`draw_calls == 15`、`instances == 63`、`mesh_uploads == 9`，AV/AC/A2R 三端 4 态（`ready`/`left_shield`/`right_hit`/`restart`）`max_diff == 0`，`restart_max_diff == 0`，W1-1/W1-2/W1-3 `max_diff == 0`，`gallery.py validate --all` PASS，`r187_full_coverage_count == 0 / 621`。
  - `age-3d-window.exe ... --postfx --game neon-tunnel-runner --smoke-frames 20 --smoke-hit`：exit 0，JSON `draw_calls: 15, instances: 63, mesh_uploads: 9`，`1280x720` 中爆帧清晰渲染火球、冲击波环与 6 块飞散燃烧碎片。
