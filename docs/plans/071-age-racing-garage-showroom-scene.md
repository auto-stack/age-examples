---
id: 071
title: "AGE Racing F1.11: 3D Spotlight Garage Studio Showroom Scene"
status: pending
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/213-age-racing-garage-showroom-and-flow.md
---

# PLAN-071 — 极品飞车风格 3D 聚光灯旋转车库展厅场景

## 目标
构建 `garage-studio.glb` 展厅建筑（弧形无影墙、发光顶棚灯带、高光暗色展厅地面、发光环形旋转转台）与 `garage/main.at` + `resources.at`，放置全部 9 台车体与 36 个车轮节点供宿主旋转展示，并在 `game.json` 挂载 `garage` 配置。

## 检查清单
- [ ] **T1 (展厅建模与场景生成)**：在 `tools/rally/` 新增展厅与 `garage/` 生成逻辑（主光/轮廓光/补光 + Bloom + 3/4 前侧视角相机）；全部 9 台车 `car_<id>` 与 `car_<id>_wheel_{fl,fr,rl,rr}` 预置于 `y = -200`；`game.json` 新增 `garage: { project: "garage", turntable_speed: 0.45 }`。
- [ ] **T2 (Verify)**：运行 `--smoke-garage-cycle` 导出 9 台车展厅截图并逐张视觉检查转台、灯光与轮毂落位；验证同车两帧旋转差异与 `--smoke-flow` 全流程；更新 `README.md` 与 `verify_f1_rally_playable.py`。
- [ ] **T3 (Review & Archive)**：独立复审、归档、合并清理。
