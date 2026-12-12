---
plan_id: PLAN-056
status: archived
feature_name: AGE W2D-1B AutoBump、跳跃物理示例与《风栖桃源》物理/高度轴升级
author: [Antigravity]
created_at: 2026-12-13
updated_at: 2026-12-13
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-198]
paired_with: [auto-ui/PLAN-198]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-056: AGE W2D-1B `AutoBump`、跳跃物理示例与《风栖桃源》升级

> **状态**：`archived 7/7`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，与 [auto-ui/PLAN-198](../../../auto-ui/docs/plans/archive/198-age-w2d-1b-autobump-elevation-rapier2d-and-window2d.md) 协同推进。已在独立 worktree 完成全量单元测试（`windrest-haven-runner` 13/13，0 告警）与 `verify_w2d_1b.py` 全门禁并归档合并。

---

## 实施任务（7/7）

- [x] **T1 — 扩展 `examples/2d` 离线像素资产生成脚本** (`autobump_atlas.png`：树冠/树干树、低矮可跳木栅栏、高石墙、溪流、角色与掉落物)
- [x] **T2 — `examples/2d/autobump_jump_physics` 示例** (验证贪心合并碰撞、AutoBump 树干底脚排除树冠、跳跃越栅栏触发 Sensor 与阴影缩放)
- [x] **T3 — 《风栖桃源》`runner/src/world.rs` 接入 `rapier2d` + `AutoBump` + `ElevationState` 跳跃/掉落弹跳**
- [x] **T4 — 《风栖桃源》`runner/src/{render,main}.rs` 接入跳跃按键、高度投影、阴影缩放与弹跳掉落物渲染**
- [x] **T5 — 编写 `examples/2d/verify_w2d_1b.py` 自动化门禁并同步回归 `verify_w2d_1a.py`**
- [x] **T6 — 零告警复审并重建 Release 版 `WindrestHaven.exe`**
- [x] **T7 — 归档、合并与工作树清理**
