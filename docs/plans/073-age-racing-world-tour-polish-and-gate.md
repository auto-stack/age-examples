---
id: 073
title: "AGE Racing F1.13: Collision Sparks, World Tour Gate & Showcase Closure"
status: pending
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/215-age-racing-horizon-nfs-polish.md
---

# PLAN-073 — 撞击火花特效、World Tour 总验收门禁与旗舰文档收口

## 目标
在全部 7 条赛道嵌入撞击火花粒子发射器联动物理碰撞反馈，编写并跑通覆盖车库/全车型/全7赛道/多视角/性能的终极总门禁 `tools/verify_f1_rally_world_tour.py`，完成全截图视觉审计与文档更新收口。

## 检查清单
- [ ] **T1 (赛道火花特效与最终资产同步)**：在 `_emit_single_stage` 为所有 7 条赛道加入基于 `CollisionStart` 的火花粒子发射器，重新生成全部资产并刷新 `showcase.json` 校验和。
- [ ] **T2 (总门禁脚本与全量验收)**：编写 `tools/verify_f1_rally_world_tour.py`（清单/哈希校验、9 车车库循环、流程冒烟、7 赛道试玩+自动驾驶 Normal/Easy、4 视角截图、`<16.6ms` 帧耗时）；运行 `verify_wave2_gate.py --controls` 与全部 cargo/python 测试；逐张检查输出截图。
- [ ] **T3 (文档收口)**：更新 `arcade_rally_3d/README.md` 完整操作按键与玩法说明，更新 `showcase.json` 版本标识。
- [ ] **T4 (Review & Archive)**：独立复审、归档、合并清理。
