---
id: 072
title: "AGE Racing F1.12: Four New World Biomes (Desert, Neon City, Plains, Sky Isles)"
status: archived
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/214-age-racing-track-respawn-and-biomes.md
---

# PLAN-072 — 新增四条世界地貌赛道（沙漠、霓虹都市、草原、浮空群岛）

## 目标
将世界巡回赛道从 3 条扩展至 7 条，覆盖沙漠、霓虹都市、晴空草原与高空浮空群岛四种截然不同的视觉地貌与差异化车数（8 / 10 / 7 / 5 车同场），同时严格保持 `60fps` 性能与几何可玩性底线。

## 检查清单
- [x] **T1 (4 条新赛道与地貌场景)**：
  - **Dune Sea（沙漠 · 8 车）**：`1049.4m`、`minR=42.7m`、`slope=4.6°`、`18 GLBs <= 32`，砂岩孤山/沙丘/仙人掌/太阳能杆、暖色雾效与金色路标；
  - **Neon Metropolis（霓虹都市 · 10 车）**：`1025.0m`、`minR=47.3m`、`slope=5.6°`、`20 GLBs <= 32`，自发光霓虹条带摩天楼、双色霓虹路肩/拱门、暮夜反射氛围；
  - **Verdant Plains（晴空草原 · 7 车）**：`936.8m`、`minR=40.3m`、`slope=5.7°`、`16 GLBs <= 32`，起伏绿丘、高原湖泊、风车与松林；
  - **Sky Isles（浮空群岛 · 5 车）**：`932.6m`、`y=33.85..56.70`、`minR=38.0m`、`slope=7.0°`、`12 GLBs <= 32`，悬浮岛屿/结晶碑/云海底面与悬空底座 (`pier_style="floating"`)；
  - 所有 7 条赛道保留 4 个标准传感器名称，GLB `<= 11` primitives、`0` glTF extensions。
- [x] **T2 (Verify)**：
  - `python tools\rally\verify_cars.py`: PASSED（9 辆车 + 展厅全部校验通过）。
  - `python tools\verify_f1_rally_playable.py`: `PASS F1.12 World Tour (7 Biome Circuits, 4..10 cars)`，`Easy(1ST)=[53.58s, 81.02s, 127.68s, 70.40s, 70.17s, 65.13s, 73.47s]`，`Normal=[P1/6, P2/6, P1/4, P1/8, P1/10, P1/7, P1/5]`，`FPS=[172.6, 182.6, 233.4, 140.4, 134.8, 140.6, 184.0]`。
  - `python tools\verify_wave2_gate.py --controls`: `verify_game_assets()`、`gate.parity(CASES)`（全 14 组 `av/ac/a2r` 对齐，含全部 7 个 `rally-*` 控制状态）、`game_oracles()`、`negative/*` 全部通过；Stage 2/3 `.at` 复审后保持零回归差异，Stage 2/3 smoke 实测通过（注：嵌套 `regressions/verify_wave1_gate` 因主库既有无关 `examples/2d/example.json missing` 退出 1）。
- [x] **T3 (Review & Archive)**：复审 Finding 1 已修复并验证，归档至 `docs/plans/archive/` 并 `--no-ff` 合入 `master`。
