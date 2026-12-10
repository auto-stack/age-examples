---
plan_id: PLAN-036
status: archived
feature_name: AGE Wave 1 收口门（二）：轨道 B 霓虹隧道跑酷复刻与 W1 AV/AC/A2R 三端总验收
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-035, auto-ui/PLAN-170]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/wave1-closing-gate-and-neon-tunnel-runner.md]
touched_goals: [GOAL-008]
---

# PLAN-036：AGE Wave 1 收口门（二）：轨道 B 霓虹隧道跑酷复刻与 W1 AV/AC/A2R 三端总验收

## 0. 变更摘要

2026-12-10 从 `drafting` 转入 `executing` / `1/10`。前置 [auto-ui/PLAN-170](../../../auto-ui/docs/plans/archive/170-age-w1-ac-a2r-three-backend-parity.md) 已完成并归档（`auto-lang` `344ca261d9`、`auto-ui` `a2948227`，已重建 `release/age-scene-player.exe`）。本计划作为 `PLAN-170` 的内容仓协同 Plan，执行 Wave 1 最终收口门：

1. 在 `showcases/ai-3d-games/neon_tunnel_runner/` 落地 **Wave 1 轨道 B 社区 AI Three.js 3D 游戏旗舰复刻**（零外部 `.glb` 模型与手工美术资产，完全基于 W1-1 实例化隧道环/障碍/玩家飞船 + W1-2 霓虹点光/雾效/倾斜追尾相机 + W1-3 CC0 离线法线/自发光/粗糙度/漫反射 PNG 纹理、半透明能量护盾、ACES HDR Bloom 与纯标量交互状态机 `Left` / `Right` / `Shield` / `Hit` / `Restart`）。
2. 建立 `tools/verify_wave1_gate.py --controls`，对 **W1-1 / W1-2 / W1-3 代表性跨切例**（`webgl_instancing_dynamic`、`webgpu_lights_pointlights`、`webgpu_postprocessing_bloom_emissive`）与 **`neon_tunnel_runner`** 全量执行 **AV / AC（`--ac-modules` + `--ac-load`）/ A2R（`--a2r-modules` + `--a2r-load`）三端逐像素/指标同源对比**（`max_channel_diff <= 2`），并通过收据篡改负向控制及 `verify_threejs_w1_1..3 --controls`（15 个轨道 A 示例）与 `tools/gallery.py validate --all`（严格保持 `r187_full_coverage_count = 0 / 621`）回归门禁。

## 1. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `showcases/ai-3d-games/neon_tunnel_runner/` 具备 CC0 离线纹理、`showcase.json`、`README.md` 与 `src/*.at`，零外部 `.glb`，支持 `Left`/`Right`/`Shield`/`Hit`/`Restart` 及时间推进 | T-02..T-04 |
| AC-02 | work | `verify_wave1_gate.py --controls` 验证 W1-1/W1-2/W1-3 代表例与 `neon_tunnel_runner` 四态在 AV / AC / A2R 三端渲染 `max_channel_diff <= 2` 且 `--ac-load`/`--a2r-load` 预编译复加载一致 | T-05..T-06 |
| AC-03 | work | 负向控制（篡改 AC/A2R 收据 `batch_reads`、缺失预编译目录）全部具名失败；`verify_threejs_w1_1..3 --controls` 全 15 个轨道 A 示例及 `gallery.py validate --all`（`0 / 621`）零回归 | T-06 |
| AC-04 | work | 撰写 `docs/specs/auto-graphics/wave1-closing-gate-and-neon-tunnel-runner.md` 并干净提交 `ag-036` 工作树 | T-07 |
| AC-05 | review | 独立只读 `research` 子代理复审 `PASS` | T-08 |
| AC-06 | merge | `--ff-only` 合入 `age-examples` `master`，主仓复跑 `verify_wave1_gate.py --controls` 通过，归档并更新索引与 `auto-ui` 路线图 §4.5 后清理 `ag-036` | T-09..T-10 |

## 2. 实施步骤

| T | owner_stage | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|
| T-01 | work | 转正 `PLAN-036`，更新索引并创建 `D:\autostack\.wt\ag-036`（`plan-ag-036-dev`） | AC-01 | [x] |
| T-02 | work | 生成 `neon_tunnel_runner/textures/*.png` CC0 离线纹理并建立 `showcase.json`/`README.md` | AC-01 | [x] |
| T-03 | work | 编写 `neon_tunnel_runner/src/{tunnel_math.at,main.at}` 完整游戏逻辑与三波 3D 场景 | AC-01 | [x] |
| T-04 | work | 用 `release/age-scene-player.exe` 冒烟验证 `neon_tunnel_runner` AV/AC/A2R 全交互态 | AC-01/AC-02 | [x] |
| T-05 | work | 编写 `tools/verify_wave1_gate.py`（W1-1..3 代表例 + 游戏四态 AV/AC/A2R + `--controls` + 回归） | AC-02/AC-03 | [x] |
| T-06 | work | 运行 `python tools/verify_wave1_gate.py --controls` 全量门禁并通过 | AC-02/AC-03 | [x] |
| T-07 | work | 撰写 `wave1-closing-gate-and-neon-tunnel-runner.md` 规范并干净提交工作树 | AC-04 | [x] |
| T-08 | review | 独立只读 `research` 子代理复审并闭环全部问题 | AC-05 | [x] |
| T-09 | merge | `--ff-only` 合入 `age-examples` `master` 并在主仓复跑 `verify_wave1_gate.py --controls` | AC-06 | [x] |
| T-10 | merge | 归档 `PLAN-036`，更新索引与 `auto-ui` 路线图 §4.5，清理 `ag-036` 工作树与分支 | AC-06 | [x] |

唯一工作树：`D:\autostack\.wt\ag-036`（分支 `plan-ag-036-dev`，已合并并清理）。

## Verification & Landing Summary

- **Landing Commit**: `cd45ff4`（`plan-ag-036-dev` `--ff-only` 合入 `age-examples` `master`）。
- **Independent Review (`ab0e7c62-7516-4d53-8be0-1dc973816c66`)**: Verdict `PASS`，Findings `None`（独立运行 `python tools/verify_wave1_gate.py --controls` 在 `142.33s` 内全项通过，AV/AC/A2R `max_diff = 0`）。
- **Master Re-verification**: `python D:\autostack\age-examples\tools\verify_wave1_gate.py --controls` 退出码 `0`（`144.63s`）：
  - `v_parity_w1_1`（`webgl_instancing_dynamic`，1 draw / 1000 instances）、`v_parity_w1_2`（`webgpu_lights_pointlights`，6 draws / 29 instances）、`v_parity_w1_3`（`webgpu_postprocessing_bloom_emissive`，2 draws / 2 instances）：AV/AC/A2R `max_diff = 0`。
  - `v_track_b_game`（`showcases/ai-3d-games/neon_tunnel_runner`，6 draws / 55 instances）：`ready`、`left_shield`、`right_hit`、`restart` 四态 AV/AC/A2R `max_diff = 0`。
  - `v_neg_controls`（缺失 `--ac-load` 目录、AC `batch_reads` width 篡改 `16 -> 3`、A2R `batch_reads` 符号篡改 `a2r.batch.0.v1 -> a2r.batch.99.v1`）：全部精确拒止。
  - `v_regressions`：`verify_threejs_w1_1.py` / `verify_threejs_w1_2.py` / `verify_threejs_w1_3.py` 及 `tools/gallery.py validate --all` 全数通过，`r187_full_coverage_count = 0 / 621`。
