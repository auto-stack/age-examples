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
