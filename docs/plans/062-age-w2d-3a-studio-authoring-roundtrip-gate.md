---
plan_id: PLAN-062
status: drafting
feature_name: AGE W2D-3A age-2d-studio 关卡与图块集端到端编辑试玩门禁
author: [Antigravity]
created_at: 2026-12-13
updated_at: 2026-12-13
plan_revision: 1
current_step: 0
total_steps: 5
depends_on: [auto-ui/PLAN-204]
paired_with: [auto-ui/PLAN-204]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-062: AGE W2D-3A `age-2d-studio` 编辑试玩闭环门禁

> **状态**：`drafting 0/5`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，与 [auto-ui/PLAN-204](../../../auto-ui/docs/plans/204-age-w2d-3a-studio2d-tileset-and-tilemap-editor.md) 协同推进。

---

## 实施任务（0/5）

- [ ] **T1 — 离线图集 `examples/2d/tools/make_w2d_3a_assets.py`** (`studio_authoring_roundtrip/assets/studio_atlas.png`)
- [ ] **T2 — `examples/2d/studio_authoring_roundtrip/{square_script,iso_script}.json`** (从零图块切片、AutoTile 4-bit 刷涂、AutoBump + 锁定、正交/等距切换、Undo/Redo、导出与一键试玩)
- [ ] **T3 — `examples/2d/verify_w2d_3a.py` 自动化门禁** (驱动 `age-2d-studio.exe` + 用 `age-2d-window.exe` 直接加载导出项目试玩，并串联 `verify_w2d_2b.py`)
- [ ] **T4 — 零告警复审**
- [ ] **T5 — 归档、合并与工作树清理**
