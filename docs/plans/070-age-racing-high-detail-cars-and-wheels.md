---
id: 070
title: "AGE Racing F1.10: 9 High-Detail Classic Supercars & Custom Alloy Wheels"
status: pending
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/212-age-racing-car-roster-overlay-and-audio.md
---

# PLAN-070 — 9 款高精度经典超跑与专属锻造轮毂建模

## 目标
大幅拉升载具建模精度，打造涵盖法拉利 LaFerrari、兰博基尼 Aventador SVJ、布加迪威龙、比亚迪仰望 U9 Extreme、小米 SU7 Ultra 等 9 款辨识度极高的原创致敬跑车（无受保护商标）及多风格轮毂。

## 检查清单
- [ ] **T1 (`tools/rally/cars/`)**：实现 56 截面 × 36 点 Catmull-Rom 放样骨架（轮拱几何切口、内衬、独立风挡玻璃、空气动力学碳纤维套件、灯组/中网/后视镜/尾翼/扩散器/排气管/内饰/通用圆形徽标盘）与专属多风格轮毂（64 段胎面+胎纹、Y/双辐/涡轮/网状/刀锋辐条、打孔刹车盘、彩色卡钳）；预算严格控制在车身 ≤16,000 tris / ≤16 primitives、轮毂 ≤3,200 tris、总资产 ≤12MB。
- [ ] **T2 (9 款车型资产与清单)**：生成 `coral_arrow`、`laferrari`、`lambo_aventador_svj`、`bugatti_veyron`、`yangwang_u9_xtreme`、`xiaomi_su7_ultra`、`porsche_918`、`mclaren_p1`、`koenigsegg_jesko` 车体与轮毂 GLB，编写 `tools/rally/verify_cars.py`；写入 `game.json` 的 `cars[]`（含 stats/ratings/handling/audio）与 `default_car`；更新各赛道 `resources.at` 绑定。
- [ ] **T3 (Verify)**：`verify_cars.py` 通过；9 款车逐一跑 30 帧试玩截图并逐张视觉审查轮廓辨识度与无破面；`avg_frame_ms < 16.6`；既有校验与 `verify_wave2_gate.py --controls` 全绿。
- [ ] **T4 (Review & Archive)**：独立复审、归档、合并清理。

## 设计调整说明
1. **Blender 5.3 无头建模管线**：以 `tools/rally/car_specs.py`（纯数据、无 `bpy` 依赖）与 `tools/rally/blender_cars.py`（由 `E:\soft\Blender 5.3\blender.exe` 无头执行，56×36 Catmull-Rom 放样 + 布尔轮拱切除 + 空气动力学件拼合）替代原规划纯 Python 放样实现。
2. **统一物理硬点与渲染简并**：全部 9 款车统一 glTF 硬点（车头 `+Z`、车顶 `+Y`、轮毂 `(±0.88, -0.13, ±1.32)`、轮半径 `0.35`、胎半宽 `0.13`、地面 `y = -0.48`、车身长 `4.10–4.70` / `|x| <= 1.02` / 顶高 `<= 0.82` / 底高 `>= -0.42`），保持既有碰撞体与 `0.54` 车高偏移不变；采用不透明深色玻璃（无混合）、无内饰、仅通用圆形徽标盘（无商标），刹车卡钳随轮毂共同旋转。
3. **场景绑定方案与预算对齐**：每关 `resources.at` 绑定 `racer`、`racer_wheel`、`rival_car_k`、`rival_wheel_k`（`k = 1..field_size-1`）、`coast_circuit`、`coast_scenery`（当前至多 22 份独立 GLB，契合引擎 `MAX_SCENE_ASSETS = 32`）；`coral_arrow` 保持 `handling: None`（继承 `arcade_gt()`），其余车型按 `cruise = top - 3.5`、`boost = top + 3`、`aero = top + 5` 生成配置。
