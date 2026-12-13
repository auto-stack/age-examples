---
id: 070
title: "AGE Racing F1.10: 9 High-Detail Classic Supercars & Custom Alloy Wheels"
status: completed
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/212-age-racing-car-roster-overlay-and-audio.md
---

# PLAN-070 — 9 款高精度经典超跑与专属锻造轮毂建模

## 目标
大幅拉升载具建模精度，打造涵盖法拉利 LaFerrari、兰博基尼 Aventador SVJ、布加迪威龙、比亚迪仰望 U9 Extreme、小米 SU7 Ultra 等 9 款辨识度极高的原创致敬跑车（无受保护商标）及多风格轮毂。

## 检查清单
- [x] **T1 (`tools/rally/cars/`)**：实现 Catmull-Rom 放样骨架（轮拱几何切口、内衬、贴合面灯组/风挡玻璃、空气动力学碳纤维套件、中网/后视镜/尾翼/内收扩散器/排气管/通用圆形徽标盘）与专属多风格轮毂（48 段胎面+胎纹、Y/双辐/涡轮/网状/刀锋辐条、刹车盘、彩色卡钳）；预算严格控制在车身 ≤16,000 tris / ≤16 primitives、轮毂 ≤3,200 tris、总资产 ≤12MB。
- [x] **T2 (9 款车型资产与清单)**：生成 `coral_arrow`、`laferrari`、`lambo_aventador_svj`、`bugatti_veyron`、`yangwang_u9_xtreme`、`xiaomi_su7_ultra`、`porsche_918`、`mclaren_p1`、`koenigsegg_jesko` 车体与轮毂 GLB，编写 `tools/rally/verify_cars.py`；写入 `game.json` 的 `cars[]`（含 stats/ratings/handling/audio）与 `default_car`；更新各赛道 `resources.at` 绑定。
- [x] **T3 (Verify)**：`verify_cars.py` 通过；9 款车逐一跑 30 帧试玩截图并逐张视觉审查轮廓辨识度与无破面；`avg_frame_ms < 16.6`；既有校验与 `verify_wave2_gate.py --controls` 全绿。
- [x] **T4 (Review & Archive)**：独立复审（`VERDICT: PASS`，零 must-fix）、归档、合并清理。

### 验证结果记录
- `python tools/rally/verify_cars.py --repro`：9/9 车型+轮毂全过，总资产 `4,105,084 B`（`3.915 MB <= 12 MB`），车身 `11,988–13,148` tris（`8–10` primitives，`4.384–4.694m`），轮毂 `2,156–2,756` tris（`5` primitives，`r = 0.35m`），`arch_min_r = 0.4035 >= 0.365`，`coral_arrow` 复现 SHA-256 完全一致。
- 引擎准入与 30 帧试玩：9 款车 AV `avg_frame_ms = 7.52–11.00 ms`（`< 16.6`），`--backend ac --car laferrari` `3.49 ms`，并完成 18 张工作室预览与 9 张实机截图审查。
- `verify_f1_rally_playable.py`：`PASS F1.9 Rally (AI + Random Grid, 3 stages): Easy(1ST)=[53.58s, 81.02s, 127.68s] Normal=[P1/6 53.58s, P2/6 78.67s, P1/4 125.26s] FPS=[139.7, 136.5, 146.4] Slots=[4, 3, 2, 2, 3, 4] AC=315.5fps (218.543s)`（与 `master` 物理成绩一致）。
- `verify_wave2_gate.py --controls`：14 组三端场景与 4 项 negative control 全通过；`regressions/verify_wave1_gate` 仅停止于既有的 `FAIL: 2d: example.json missing`。

## 设计调整说明
1. **Blender 5.3 无头建模管线**：以 `tools/rally/car_specs.py`（纯数据、无 `bpy` 依赖）与 `tools/rally/blender_cars.py`（由 `E:\soft\Blender 5.3\blender.exe` 无头执行，Catmull-Rom 放样 + 布尔轮拱切除 + 空气动力学件拼合）替代原规划纯 Python 放样实现。
2. **统一物理硬点与渲染简并**：全部 9 款车统一 glTF 硬点（车头 `+Z`、车顶 `+Y`、轮毂 `(±0.88, -0.13, ±1.32)`、轮半径 `0.35`、胎半宽 `0.13`、地面 `y = -0.48`、车身长 `4.10–4.70` / `|x| <= 1.02` / 顶高 `<= 0.82` / 底高 `>= -0.42`），保持既有碰撞体与 `0.54` 车高偏移不变；采用不透明深色玻璃（无混合）、无内饰、仅通用圆形徽标盘（无商标），刹车卡钳随轮毂共同旋转。
3. **场景绑定方案与预算对齐**：每关 `resources.at` 绑定 `racer`、`racer_wheel`、`rival_car_k`、`rival_wheel_k`（`k = 1..field_size-1`）、`coast_circuit`、`coast_scenery`（当前至多 22 份独立 GLB，契合引擎 `MAX_SCENE_ASSETS = 32`）；`coral_arrow` 保持 `handling: None`（继承 `arcade_gt()`），其余车型按 `cruise = top - 3.5`、`boost = top + 3`、`aero = top + 5` 生成配置。
4. **放样与胎面精度实装偏差**：车身纵横放样由原案 `56 × 36` 提升为约 `88 × 57`（并引入对齐玻璃/拉花边环，各车落于 `11,988–13,148` tris 且不触发减面），以消除车鼻与肩线折痕；轮胎采用 48 段旋转体代替 64 段以将单轮稳定在 `2,156–2,756 <= 3,200` tris 预算内；仍维持不透明深色玻璃与无内饰。
