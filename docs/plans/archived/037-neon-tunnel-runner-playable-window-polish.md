---
plan_id: PLAN-037
status: archived
feature_name: 旗舰 3D 游戏 `neon_tunnel_runner` 实窗可玩打磨与一键桌面启动器
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-171, age-examples/PLAN-036]
supersedes_spec_components: []
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-037：`neon_tunnel_runner` 实窗可玩打磨与一键桌面启动器

## 0. 变更摘要

2026-12-10 首版执行合同，`executing` / `1/7`。承接 [auto-ui/PLAN-171](../../../auto-ui/docs/plans/archive/171-age-3d-interactive-game-window.md) 交付的桌面实时交互游戏窗口 `age-3d-window` 与已归档 [PLAN-036](archived/036-age-w1-closing-gate-track-b-and-three-backend.md)：修正 `neon_tunnel_runner` 隧道圆环绕流朝向使其正立包络航道（`XZ -> XY`），新增受击恢复消息 `.Recover` 避免不重置航道即可恢复青色船身，新增一键启动脚本 `play.ps1` 与说明文档，并确保 `verify_wave1_gate.py --controls` 全量门禁零回归。

## 1. 目标

1. 修正 `src/tunnel_math.at` 中 `ring_xform` 朝向，使 `torus` 环在 `XY` 平面正立旋转形成清晰可穿行的霓虹隧道视觉。
2. 在 `src/main.at` 与 `showcase.json` 新增 `.Recover` 状态恢复消息（只清受击红光与降曝光，不重置 `.lane` / `.ship_x` / `.shield_on`），保持 `draw_calls = 6`、`instances = 55` 及既有一切三端同源门禁。
3. 新增 `play.ps1` 一键桌面启动脚本与 `README.md` 实窗操作指南，检验 `1280x720` 实图并通过 `verify_wave1_gate.py --controls`、独立复审、合入主分支与归档清理。

## 2. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `tunnel_math.at` 隧道环正立且 `main.at` 支持 `.Recover`，`1280x720` `age-3d-window` 合成实图隧道与 HUD 清晰完整 | T-02/T-03 |
| AC-02 | work | `python tools/verify_wave1_gate.py --controls` 全量门禁通过（AV/AC/A2R `max_diff = 0`，`r187_full_coverage_count = 0 / 621`） | T-04 |
| AC-03 | review | 独立只读 `research` 子代理复审 `PASS` | T-05 |
| AC-04 | merge | `--ff-only` 合入 `age-examples` `master` 并在主仓复跑 `verify_wave1_gate.py --controls` 通过，归档并清理 `ag-037` 工作树与分支 | T-06/T-07 |

## 3. 实施步骤

| T | owner_stage | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|
| T-01 | work | 分配 `PLAN-037`，更新索引并创建 `D:\autostack\.wt\ag-037`（`plan-ag-037-dev`） | AC-01 | [x] |
| T-02 | work | 打磨 `tunnel_math.at` / `main.at` / `showcase.json` / `play.ps1` / `README.md` | AC-01 | [x] |
| T-03 | work | 运行 `release/age-3d-window.exe --smoke-frames` 验证 `1280x720` 视觉成片并提交工作树 | AC-01 | [x] |
| T-04 | work | 运行 `python tools/verify_wave1_gate.py --controls` 全量门禁并通过 | AC-02 | [x] |
| T-05 | review | 独立只读 `research` 子代理复审并闭环问题 | AC-03 | [x] |
| T-06 | merge | `--ff-only` 合入 `age-examples` `master` 并主仓复跑 `verify_wave1_gate.py --controls` | AC-04 | [x] |
| T-07 | merge | 归档 `PLAN-037`，更新索引，清理 `ag-037` 工作树与分支并启动实窗试玩 | AC-04 | [x] |

唯一工作树：`D:\autostack\.wt\ag-037`（分支 `plan-ag-037-dev`，已合并并清理）。

## Verification & Landing Summary

- **Landing Commit**: `521d22a`（`plan-ag-037-dev` `--ff-only` 合入 `age-examples` `master`）。
- **Independent Review (`8e24c227-3198-4ac0-87f1-6a751f34ba38`)**: Verdict `PASS`，Findings `None`（`verify_wave1_gate.py --controls` 160.41s 通过 + `age-3d-window.exe --size 1280x720 --smoke-frames 10` 通过）。
- **Master Re-verification**: `python D:\autostack\age-examples\tools\verify_wave1_gate.py --controls` 退出码 `0`（`147.52s`），`v_parity_w1_1..3` 与 `neon_tunnel_runner` 四态 AV/AC/A2R `max_diff = 0`，`r187_full_coverage_count = 0 / 621`。
