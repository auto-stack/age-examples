---
plan_id: PLAN-060
status: archived
feature_name: AGE W2D-2B AStar/日程/背包制作示例与《风栖桃源》完整一天循环升级
author: [Antigravity]
created_at: 2026-12-13
updated_at: 2026-12-13
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-202]
paired_with: [auto-ui/PLAN-202]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-060: AGE W2D-2B `AStar`/日程/背包制作示例与《风栖桃源》完整一天循环

> **状态**：`archived 7/7`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，与 [auto-ui/PLAN-202](../../../auto-ui/docs/plans/archive/202-age-w2d-2b-astar-inventory-clock-schedule-save-v2-and-hud.md) 协同完成并归档合并（`windrest-haven-runner` 20/20、0 告警，`verify_w2d_2b.py` + `2a` + `1b` + `1a` 全门禁通过）。

---

## 实施任务（7/7）

- [x] **T1 — 离线像素资产生成脚本 `examples/2d/tools/make_w2d_2b_assets.py`** (`astar_npc_schedule/assets/town_atlas.png` + `inventory_crafting_ui/assets/farm_ui_atlas.png`)
- [x] **T2 — `examples/2d/astar_npc_schedule` 示例** (`AStarGrid2d` 青石路权重寻路绕墙、NPC 分支对话标记与物品赠送、多图 Warp 传送)
- [x] **T3 — `examples/2d/inventory_crafting_ui` 示例** (拾取合并/整理、配方制作、出货箱、加工机离场后台推进、睡眠过夜结算金币与 Save v2 SHA-256 校验)
- [x] **T4 — 《风栖桃源》`runner/src/{world,main}.rs` 接入一天完整循环** (`WorldClock`、`Container`/`CraftingBook`/`MachineInstance`、`AStarGrid2d` + 长老日程、农舍↔农场 `WarpPortal`、Save v2 + 20/20 单测与零告警)
- [x] **T5 — `examples/2d/verify_w2d_2b.py` 自动化门禁** (含 `verify_w2d_2a.py` / `1b` / `1a` 全链路回归)
- [x] **T6 — 零告警复审并重建 Release 版 `WindrestHaven.exe`**
- [x] **T7 — 归档、合并与工作树清理**
