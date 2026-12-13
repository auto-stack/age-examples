---
id: 089
title: "AGE Racing: Turn-1 Ramp Clearance Fix & 9-Car HD->4View->Blender 2K Model/PBR Remake"
status: archived
upstream_plan: ../../../auto-ui/docs/plans/archive/234-age-trimesh-internal-edges-and-2k-scene-budget.md
---

# PLAN-089 — 1号弯隐形墙消除与全部 9 辆赛车高清四视图 Blender 2K 模型/贴图重制

## 目标
1. 联合 `auto-ui/PLAN-234` 彻底消除全赛道 1 号弯爬坡段隐形墙问题：抬高底盘碰撞盒离地间隙、维持路面摩擦、对齐路沿物理边界与视觉护栏宽度。
2. 按 **高清概念图（Hero）→ 四视图正交图（4-View Turnaround）→ 轮廓与色彩自动提取（`extract_blueprints.py`）→ Blender 5.3 SubD 高精雕刻 + 2K PBR 烘焙（`blender_cars_hd.py`）→ 导入游戏全量门禁与视觉审计** 四步管线，全面重做全部 9 款经典赛车与轮毂。

## 检查清单
- [x] **T1 (赛道与底盘隐形墙修复)**：更新 `tools/rally/emit.py`（`coachwork` `half_extents: (0.84, 0.16, 1.75)` + `offset: (0.0, 0.08, 0.0)` 抬高离地间隙并保持低重心、`roadway_mesh` 维持 `friction: 0.85`）与 `tools/rally/spline.py`（`floor_w = half_width + 0.85`）；重建全 7 条赛道，Stage 2 Turn 1（`f=160`）实测 `171.07 km/h` 流畅爬坡（`respawns: 0`）。
- [x] **T2 (9 车高清原画与四视图)**：为全部 9 辆车生成 `concept_art/<car_id>/hero.png` 与 `turnaround_4view.png`，并视觉抽检确认造型与涂装还原。
- [x] **T3 (2K 蓝图提取与 Blender 高精管线)**：实现 `tools/rally/extract_blueprints.py`（仓库相对路径 `blueprint_profile.json`）与 `tools/rally/blender_cars_hd.py`，利用 Blender 5.3 批量生成 9 车 2K Albedo + PBR（Normal/ORM/Emissive）高精度车身（15,554–16,588 tris）与轮毂卡钳（2,660–4,860 tris）GLB，总计 `13.988 MB`，更新 `tools/rally/verify_cars.py` 并同步 `showcase.json`。
- [x] **T4 (全量门禁与视觉审计)**：跑通 `verify_cars.py`（`ok: true`, `count: 9`, 全部车身含 `[2048, 2048]` 贴图, `arch_min_r: 0.3868`）、`verify_f1_rally_world_tour.py`（`Garage=[9cars, 2.83ms/f]`, `Easy/Normal` 全 7 赛道 P1, `FPS=[162.3, 127.8, 192.6, 130.8, 97.7, 145.6, 163.6]`, `AC=316.7fps`）与 Wave 2 一致性检查（`PARITY_OK cases=15 max_channel_diff=0`），并完成实机截图视觉验收。
- [x] **T5 (Review & Archive)**：独立复审修复阻断项，更新 `.next-id` 为 `090`，归档至 `docs/plans/archive/089-age-racing-ramp-fix-and-2k-hd-cars.md` 并 `--no-ff` 合并至 `master`。
