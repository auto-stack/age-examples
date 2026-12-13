---
id: 073
title: "AGE Racing F1.13: Collision Sparks, World Tour Gate & Showcase Closure"
status: archived
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/215-age-racing-horizon-nfs-polish.md
---

# PLAN-073 — 撞击火花特效、World Tour 总验收门禁与旗舰文档收口

## 目标
在全部 7 条赛道嵌入撞击火花粒子发射器联动物理碰撞反馈，编写并跑通覆盖车库/全车型/全7赛道/多视角/性能的终极总门禁 `tools/verify_f1_rally_world_tour.py`，完成全截图视觉审计与文档更新收口。

## 检查清单
- [x] **T1 (赛道火花特效与最终资产同步)**：在 `tools/rally/emit.py` `_emit_single_stage` 为全部 7 条赛道加入基于 `CollisionStart` 的 `impact_sparks` 粒子发射器，重新生成全部赛道，添加 `.gitignore` 忽略 `.save/` 与 `arcade-rally-3d.exe`，刷新 `showcase.json`（`PLAN-073` / `F1.13-WorldTour` / `auto-ui/PLAN-215`）。
- [x] **T2 (总门禁脚本与全量验收)**：编写并跑通 `tools/verify_f1_rally_world_tour.py`（`PASS F1.13 World Tour`：9 车校验、车库/旋转/切换流程、4 视角渲染差异、AC `558.6fps`、7 赛道 Easy 全部 `1ST`、Normal 全部 `P1`，`137.8–230.0 FPS`）；验证 `arcade_rally_3d` 全部 48 项本地资产 SHA-256 及 Wave 2 全部 15 组 `av/ac/a2r` 成对渲染（`max_channel_diff=0`）、`game_oracles()` 与 `rejects()` 全部通过（注：同仓库非本任务范围内的 `arena_fps_bot/showcase.json` 存在预置资产清单缺项导致顶层 `verify_wave2_gate.py --controls` 中断于第 359 行，未修改非作用域项目）。
- [x] **T3 (文档收口)**：更新 `showcases/ai-3d-games/arcade_rally_3d/README.md` 完整操作按键与 World Tour 玩法说明，更新 `showcase.json` 版本标识。
- [x] **T4 (Review & Archive)**：独立复审 `PASS`、归档至 `docs/plans/archive/` 并 `--no-ff` 合并清理。
