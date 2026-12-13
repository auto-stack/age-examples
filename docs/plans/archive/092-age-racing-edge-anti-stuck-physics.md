---
id: 092
title: "AGE Racing Phase 1: Track-Edge Anti-Stuck Glide Physics & Zero-Friction Guardrails"
status: archived
design_doc: ../../design/games/racing-hd-overhaul.md
upstream_plan: ../../../auto-ui/docs/plans/archive/236-age-racing-edge-glide-and-asset3d-integration.md
---

# PLAN-092 — 赛道边缘防卡死：引擎滑壁辅助与零摩擦无缝护栏边界

## 目标
1. 联合 `auto-ui/PLAN-236`（`assist_barrier_glide`，衔接 `PLAN-235` `TriMeshFlags::FIX_INTERNAL_EDGES`）彻底解决赛车在斜角或高速刮蹭赛道边缘护栏时卡死的问题。
2. 保持 `tools/rally/emit.py` 中高滚转惯量 `box` 车身碰撞体（`half_extents: (0.84, 0.16, 1.75), offset: (0.0, 0.08, 0.0)`），并将 `coachwork` 与 `guardrail_mesh` 摩擦系数设为 `friction: 0.0`（`restitution: 0.08`），确保高速擦墙不吸附、不断轴（实测 `convex_hull` 因削减四角重量导致第 2 关 `10.2°` 坡峰侧倾翻滚，已回退为高稳定 `box` 并经全量 7 关复验通过）。
3. `tools/rally/spline.py` `build_physics_trimesh`（默认 `num_rings=80`，`emit.py` 以 `140` 环调用）保持护栏竖壁底缘与路面 `y = 0.0` 无缝相接（`floor_w = wall_w = half_width + 0.85`），彻底杜绝轮胎落入护栏悬空底缝或斜坡顶翻。

## 检查清单
- [x] **T0 (L2 Design Doc)**：创建 `docs/design/games/racing-hd-overhaul.md` 统筹 Phase 1 / 2 / 3 架构规划。
- [x] **T1 (`spline.py` + `emit.py`)**：配置零摩擦 `coachwork` + `guardrail_mesh` 及无缝垂直路基边界，联动 `auto-ui/PLAN-236` `assist_barrier_glide`。
- [x] **T2 (全量验证)**：`verify_cars.py`、全 7 关 World Tour Easy(P1 / 0 respawns) + Normal(满编 AI P1)、`age-asset.exe validate` 及 Wave 2 Rally `av/ac/a2r` 7 用例（`max_channel_diff = 0`）全部通过。
