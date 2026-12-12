---
id: 069
title: "AGE Racing F1.9: Modular Builder, 9 Styled AI Drivers, Random Grid & Per-Track Field"
status: pending
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/211-age-racing-ai-drivers-and-random-grid.md
---

# PLAN-069 — 模块化生成器重构、9 名风格化 AI、随机发车格与差异化同场车数

## 目标
将 `tools/rally_gt_builder.py` 零差重构为模块化包 `tools/rally/`，并升级 3 条既有赛道内容：每条赛道差异化发车规模（Prism Coast 6 车、Azure Canyon 6 车、Skyway Coaster 4 车）、移除 `.at` 硬编码匀速轨道公式改为宿主物理驱动静态初始姿态+4 独立车轮、输出 256 点 `rally.track.samples` 与 9 名全风格 NPC 车手名册。

## 检查清单
- [x] **T1 (零字节差包重构)**：已修复 Windows 文本写入换行符为 `\n`（`037244b`）后验证零差异基线，拆分为 `tools/rally/{__init__,mesh,spline,tracks,cars,emit,__main__}.py` 并保留 `tools/rally_gt_builder.py` 兼容薄垫片；实测 `python tools/rally_gt_builder.py --emit-scene` 与 `python -m tools.rally --emit-scene` 均使 `git status` 为空且全部 32 份 GLB/`.at`/JSON 文件 SHA-256 与基线逐字节一致，`tools/generate_wave2_showcase_assets.py` 导入正常。
- [ ] **T2 (赛道与资产升级)**：生成 5 色无内置轮毂对手车体 GLB 并清理旧内置轮资产；每条赛道起跑线后保留 ≥80m 直道；`rival_k` 改用静态初始坐标 + 4 车轮节点；输出 `field_size`（6/6/4）、`ai_rivals: true`、256 点 `track.samples` 与 9 名风格化 `drivers[]`。
- [ ] **T3 (Verify)**：
  - 更新 `tools/verify_f1_rally_playable.py`：各赛道 `rival_nodes` 与规模一致；Normal `--seed 7` 完赛 0 重生进前半区；Easy 全 3 赛道第 1；AI 全部完赛且 `max_abs_d` 不越界；完赛时间跨度 ≥ 3%；多 seed 产生 ≥2 个不同随机发车位。
  - 更新 `README.md` 与 `showcase.json`；`verify_wave2_gate.py --controls` 零像素差通过。
- [ ] **T4 (Review & Archive)**：独立复审、归档至 `docs/plans/archived/`、更新索引、合并清理。
