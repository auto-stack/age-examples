---
id: 072
title: "AGE Racing F1.12: Four New World Biomes (Desert, Neon City, Plains, Sky Isles)"
status: pending
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/214-age-racing-track-respawn-and-biomes.md
---

# PLAN-072 — 新增四条世界地貌赛道（沙漠、霓虹都市、草原、浮空群岛）

## 目标
将世界巡回赛道从 3 条扩展至 7 条，覆盖沙漠、霓虹都市、晴空草原与高空浮空群岛四种截然不同的视觉地貌与差异化车数（8 / 10 / 7 / 5 车同场），同时严格保持 `60fps` 性能与几何可玩性底线。

## 检查清单
- [ ] **T1 (4 条新赛道与地貌场景)**：
  - **Dune Sea（沙漠 · 8 车）**：沙丘高速大弯、孤山石拱、仙人掌、绿洲棕榈水池、风沙粒子、暖色黄金时刻雾效；
  - **Neon Metropolis（霓虹都市 · 10 车）**：90° 弯+连续减速弯+高架段、自发光窗格摩天楼、路灯、霓虹广告牌、水泥护栏、湿滑反光沥青、夜/黄昏氛围；
  - **Verdant Plains（晴空草原 · 7 车）**：宽阔流畅起伏、风车、木栅栏、草垛、农舍、湖泊、晴朗正午光效；
  - **Sky Isles（浮空群岛 · 5 车）**：`y=30..70` 悬空弯道+云海底面、浮岛、护栏吊桥、瀑布粒子、日落天空；
  - 每条赛道 900–1300m、起跑线后 ≥90m 直道、最小半径 ≥18m、最大坡度 ≤12°、保留 4 个标准传感器名称。
- [ ] **T2 (Verify)**：7 条赛道逐一跑通试玩与自动驾驶（10 车都市赛道 `avg_frame_ms < 16.6`，Easy 全部第 1 且 0 重生，Normal 进前半区，AI 全部完赛）；逐赛道审查倒计时与赛中截图；`verify_wave2_gate.py --controls` 通过。
- [ ] **T3 (Review & Archive)**：独立复审、归档、合并清理。
