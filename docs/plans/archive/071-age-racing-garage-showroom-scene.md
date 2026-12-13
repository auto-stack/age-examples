---
id: 071
title: "AGE Racing F1.11: 3D Spotlight Garage Studio Showroom Scene"
status: completed
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/archive/213-age-racing-garage-showroom-and-flow.md
---

# PLAN-071 — 极品飞车风格 3D 聚光灯旋转车库展厅场景

## 目标
构建 `garage-studio.glb` 展厅建筑（弧形无影墙、发光顶棚灯带、高光暗色展厅地面、发光环形旋转转台）与 `garage/main.at` + `resources.at`，放置全部 9 台车体与 36 个车轮节点供宿主旋转展示，并在 `game.json` 挂载 `garage` 配置。

## 检查清单
- [x] **T1 (展厅建模与场景生成)**：新增 `tools/rally/blender_garage.py` 与 `emit.py` 展厅生成逻辑，生成 `garage-studio.glb`（76,632 B，1,872 tris，7 prims，零扩展名）、`garage/main.at` 与 `garage/resources.at`（19 个 GLB `<= 32`）；全部 9 台车与 36 个车轮预置于 `y = -200`；`game.json` 配置 `garage: { project: "garage", turntable_speed: 0.45 }`，`showcase.json` 升级至 `PLAN-071` (`F1.11-Garage`)。
- [x] **T2 (Verify)**：`tools/rally/verify_cars.py` 验证 `garage-studio.glb` 与全 9 车通过；完成 9 车展厅截图视觉检查（轮胎贴台无悬空/穿模、HUD 无遮挡）；更新 `README.md`、`LICENSE.md` 与 `verify_f1_rally_playable.py` 并全绿通过 (`PASS F1.11 Rally`)。
- [x] **T3 (Review & Archive)**：独立复审 `VERDICT: PASS`，归档并合并至 `master`。
