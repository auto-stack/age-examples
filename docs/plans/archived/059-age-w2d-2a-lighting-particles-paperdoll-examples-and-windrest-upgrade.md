---
plan_id: PLAN-059
status: archived
feature_name: AGE W2D-2A 2D 光影粒子/纸娃娃示例与《风栖桃源》氛围动画升级
author: [Antigravity]
created_at: 2026-12-13
updated_at: 2026-12-13
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-201]
paired_with: [auto-ui/PLAN-201]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-059: AGE W2D-2A 2D 光影粒子/纸娃娃示例与《风栖桃源》升级

> **状态**：`archived 7/7`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，与 [auto-ui/PLAN-201](../../../auto-ui/docs/plans/archive/201-age-w2d-2a-sprite-fx-lighting-particles-camera2d-and-paperdoll.md) 协同完成并归档合并（`windrest-haven-runner` 16/16、0 告警，`verify_w2d_2a.py` + `verify_w2d_1b.py` + `verify_w2d_1a.py` 全门禁通过）。

---

## 实施任务（7/7）

- [x] **T1 — 离线像素资产生成脚本 `examples/2d/tools/make_w2d_2a_assets.py`** (`lighting_particles_2d/assets/scene_atlas.png` + `paperdoll_anim_notify/assets/paperdoll_atlas.png`)
- [x] **T2 — `examples/2d/lighting_particles_2d` 示例** (正午→黄昏 `CanvasModulate`、暖色灯笼 `PointLight2d`、风动芦苇 `WindSway`、水面波纹 `WaterRipple`、萤火虫/落花粒子与 `Camera2d` 震屏)
- [x] **T3 — `examples/2d/paperdoll_anim_notify` 示例** (6 层 `PaperDollRig`、东西自动镜像、挥锄触发 `hoe_strike` `AnimNotify` + 泥土粒子、`HitFlash` 与实时换色)
- [x] **T4 — 《风栖桃源》`runner/src/{world,render,main}.rs` 接入 `Camera2d`、`ParticleEmitter2d`、`SpriteAnimGraph`/`AnimNotify`、`SpriteFxPipeline` 与 `Lighting2dPass`** (16/16 单测与 Release 零告警)
- [x] **T5 — `examples/2d/verify_w2d_2a.py` 自动化像素与玩法门禁** (含 `verify_w2d_1b.py` / `verify_w2d_1a.py` 回归)
- [x] **T6 — 零告警复审并重建 Release 版 `WindrestHaven.exe`**
- [x] **T7 — 归档、合并与工作树清理**
