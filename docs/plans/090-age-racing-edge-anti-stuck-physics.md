---
id: 090
title: "AGE Racing Phase 1: Track-Edge Anti-Stuck Convex-Hull Chassis & Extended Floor Collider"
status: in_progress
design_doc: ../../design/games/racing-hd-overhaul.md
upstream_plan: ../../../auto-ui/docs/plans/235-age-racing-edge-glide-and-asset3d-integration.md
---

# PLAN-090 — 赛道边缘防卡死：倒角船型 `convex_hull` 车身碰撞与外延路基边界

## 目标
1. 联合 `auto-ui/PLAN-235`（`assist_barrier_glide`）彻底解决赛车在斜角或高速刮蹭赛道边缘护栏时卡死的问题。
2. 将 `tools/rally/emit.py` 中锐角方形 `coachwork` 替换为 16 顶点前后端 45° 倒角船型 `convex_hull`（腰宽 `±0.92` 包住轮毂外缘 `±0.88`，零摩擦 `friction: 0.0`），并将 `guardrail_mesh` 调整为 `friction: 0.0, restitution: 0.16`。
3. 升级 `tools/rally/spline.py` `build_physics_trimesh`：将赛道地面 `floor_w` 向外延伸超出护栏基座 `2.50m`（保证外侧轮胎永不悬空漏检），并将护栏底缘抬高 `+0.14m` 避免射线擦壁。

## 检查清单
- [x] **T0 (L2 Design Doc)**：创建 `docs/design/games/racing-hd-overhaul.md` 统筹 Phase 1 / 2 / 3 架构规划。
- [ ] **T1 (`spline.py` + `emit.py`)**：修改 `build_physics_trimesh` 与 16 顶点倒角船型 `convex_hull` 碰撞体，重建全 7 条赛道场景。
- [ ] **T2 (Phase 1 全量验证)**：通过 `verify_cars.py`、Turn 1 爬坡、边缘贴墙防卡死实测、Stage 1/2/5 Easy(1ST)/7 冒烟、`age-asset.exe validate` 及 Wave 2 Rally `av/ac/a2r` 对齐验证。
