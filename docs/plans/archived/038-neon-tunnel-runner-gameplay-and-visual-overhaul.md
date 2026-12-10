---
plan_id: PLAN-038
status: archived
feature_name: 旗舰 3D 游戏 `neon_tunnel_runner` 体验重塑：护眼太空配色、曲折隧道、双型陨石障碍与线性平滑转向
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-173, age-examples/PLAN-037]
supersedes_spec_components: []
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-038：`neon_tunnel_runner` 体验重塑与视觉升级

## 0. 变更摘要

2026-12-10 首版执行合同，`executing` / `1/7`。响应用户实玩反馈全面优化旗舰 3D 游戏 `neon_tunnel_runner`（协同已归档 [auto-ui/PLAN-173](../../../auto-ui/docs/plans/archive/173-age-3d-window-smooth-steering-and-multi-obstacles.md)）：
1. **护眼深空配色**：去高饱和霓虹频闪，改用冷静星蓝-青绿与低阈值弱 Bloom（`threshold=0.92, strength=0.36, exposure=0.96`）。
2. **舒适障碍密度**：12 颗陨石分布在 `108` 单位回环长廊（平均间隔 `9.0` 单位，初速 `9.5` u/s），配合 `2.5s` 出场保护。
3. **线性加减速转向**：新增 `SteerLeft` / `SteerRight` / `SteerRelease` / `PhysicsStep` 连续速度与阻尼倾侧物理模型（同时保留 `Left` / `Right` 兼容既有门禁）。
4. **双型立体陨石障碍**：将单调立方体替换为低模多面体岩块 `asteroid_boulders`（8 颗 `7×5` 非均匀缩放翻滚巨岩）与棱柱碎石 `asteroid_shards`（4 颗 6 棱锥碎陨石），并生成 `128×128` 陨石坑岩石 PBR 四贴图。
5. **三维曲折弯道隧道**：`tunnel_math.at` 为 `24` 道圆环与 `16` 条导轨加入平滑水平 S 弯 + 微俯仰起伏与切线朝向对齐。

## 1. 目标

1. 生成 4 张 CC0-1.0 确定性 `128×128` 岩石陨石坑 PBR 贴图（`asteroid_*.png`）并登记于 `showcase.json`。
2. 升级 `src/tunnel_math.at` 与 `src/main.at`，交付曲折隧道、双型陨石、`PhysicsStep` 线性转向与护眼配色；更新 `verify_wave1_gate.py` `draw_calls == 7`（`instances == 55` 不变）与 `README.md`。
3. 通过 `1280x720` 实景截帧检查、`verify_wave1_gate.py --controls` 三端同源总门、独立复审与合入归档清理，并启动新版游戏实窗。

## 2. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `1280x720` 实景清晰呈现弯曲隧道、两类陨石与温和护眼色调；飞船平滑加减速移动 | T-02..T-04 |
| AC-02 | work | `python tools/verify_wave1_gate.py --controls` 全绿（AV/AC/A2R `max_diff = 0`，`r187_full_coverage_count = 0 / 621`） | T-04 |
| AC-03 | review | 独立只读 `research` 子代理复审 `PASS` | T-05 |
| AC-04 | merge | `--ff-only` 合入 `age-examples` `master` 并在主仓复跑总门通过，归档清理 `ag-038` 并拉起新游戏窗 | T-06/T-07 |

## 3. 实施步骤

| T | owner_stage | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|
| T-01 | work | 分配 `PLAN-038`，更新索引并创建 `D:\autostack\.wt\ag-038`（`plan-ag-038-dev`） | AC-01 | [x] |
| T-02 | work | 生成 `128×128` 陨石坑 PBR 贴图并登记 `showcase.json` | AC-01 | [x] |
| T-03 | work | 升级 `tunnel_math.at`、`main.at`、`verify_wave1_gate.py`、`README.md` | AC-01 | [x] |
| T-04 | work | 检查 `1280x720` 实图成片并通过 `verify_wave1_gate.py --controls` 后干净提交 | AC-01/AC-02 | [x] |
| T-05 | review | 独立只读 `research` 子代理复审并闭环问题 | AC-03 | [x] |
| T-06 | merge | `--ff-only` 合入 `age-examples` `master` 并主仓复跑总门 | AC-04 | [x] |
| T-07 | merge | 归档 `PLAN-038`，更新索引，清理 `ag-038` 并启动新版游戏窗 | AC-04 | [x] |

唯一工作树：`D:\autostack\.wt\ag-038`（分支 `plan-ag-038-dev`，已合并并清理）。

## Verification & Landing Summary

- **Landing Commit**: `5d6c369`（`plan-ag-038-dev` `--ff-only` 合入 `age-examples` `master`）。
- **Independent Review (`2cca395a-6ecf-482d-8316-abe5e929a58a`)**: Verdict `PASS`，Findings `None`（`verify_wave1_gate.py --controls` 162.03s 通过 + `age-3d-window.exe --size 1280x720 --smoke-frames 90` 实景成片检验通过）。
- **Master Re-verification**: `python D:\autostack\age-examples\tools\verify_wave1_gate.py --controls` 退出码 `0`（`137.42s`），`draw_calls = 7`、`instances = 55`，`v_parity_w1_1..3` 与 `neon_tunnel_runner` 四态 AV/AC/A2R `max_diff = 0`，`r187_full_coverage_count = 0 / 621`。
