---
id: 069
title: "AGE Racing F1.9: Modular Builder, 9 Styled AI Drivers, Random Grid & Per-Track Field"
status: archived
parent_design: ../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md
upstream_plan: ../../../auto-ui/docs/plans/archive/211-age-racing-ai-drivers-and-random-grid.md
---

# PLAN-069 — 模块化生成器重构、9 名风格化 AI、随机发车格与差异化同场车数

## 目标
将 `tools/rally_gt_builder.py` 零差重构为模块化包 `tools/rally/`，并升级 3 条既有赛道内容：每条赛道差异化发车规模（Prism Coast 6 车、Azure Canyon 6 车、Skyway Coaster 4 车）、移除 `.at` 硬编码匀速轨道公式改为宿主物理驱动静态初始姿态+4 独立车轮、输出 256 点 `rally.track.samples` 与 9 名全风格 NPC 车手名册。

## 检查清单
- [x] **T1 (零字节差包重构)**：已修复 Windows 文本写入换行符为 `\n`（`037244b`）后验证零差异基线，拆分为 `tools/rally/{__init__,mesh,spline,tracks,cars,emit,__main__}.py` 并保留 `tools/rally_gt_builder.py` 兼容薄垫片；实测 `python tools/rally_gt_builder.py --emit-scene` 与 `python -m tools.rally --emit-scene` 均使 `git status` 为空且全部 32 份 GLB/`.at`/JSON 文件 SHA-256 与基线逐字节一致，`tools/generate_wave2_showcase_assets.py` 导入正常。
- [x] **T2 (赛道与资产升级)**：生成 5 色无内置轮毂对手车体 GLB 并清理旧内置轮资产；整个发车格位于起跑线 `grid_zone` 与首个加速区 `boost_zone` 之间的直道（最末格距 `s=0` ≥ 3 m、前排距 `boost_zone` ≥ 6 m、航向变化 < 5°）；`rival_k` 改用静态初始坐标 + 4 车轮节点；输出 `field_size`（6/6/4）、`ai_rivals: true`、256 点 `track.samples` 与 9 名风格化 `drivers[]`；单关引用 GLB 路径数严格 ≤ 8（满足引擎 `MAX_ASSETS=8`）。
- [x] **T3 (Verify)**：
  - 更新 `tools/verify_f1_rally_playable.py` 并实测通过：`Easy(1ST)=[53.58s, 81.02s, 127.68s]`（全 0 重生、`min_up_y >= 0.70`），`Normal=[P1/6 53.58s, P2/6 78.67s, P1/4 125.26s]`，AI 全部完赛且 `max_abs_d <= half_width`，`Slots=[4, 3, 2, 2, 3, 4]`，`AC=359.4fps`。
  - 已更新 `README.md` 与 `showcase.json`；`verify_wave2_gate.py --controls` 15 场景三端奇偶对比 `bad=[]` 与 4 项负对照均通过（唯一回归失败为既有 `2d: example.json missing`）。
- [x] **T4 (Review & Archive)**：两轮独立复审（主复审 + 增量复审）PASS，归档至 `docs/plans/archived/`、更新索引、合并清理。

## 设计调整说明
1. **发车格前置于起跑直道**：实测 Stage 1/2 `grid_zone` 后方 <5° 直道段分别仅 25.4m / 30.0m，且把起跑发车格放在 `grid_zone` 后方会导致绿灯后全车立刻触发 `grid_zone` 产生误计圈风险；按设计决策保持三关几何与传感器坐标零改动（确保 `verify_wave2_gate.py` 100% 兼容），将 `grid` 锚点置于 `grid_zone` 前方与 `boost_zone` 之间的直道段（Stage 1 `anchor_s=22.0` 航向差 `0.00°`、Stage 2 `20.8` 航向差 `0.00°`、Stage 3 `18.0` 航向差 `0.54°`），并将新建宽阔赛道 ≥80m 起跑直道的要求留待 PLAN-072 新赛道落地。
2. **单关 GLB 数量适配 `MAX_ASSETS=8`**：引擎资产准入预算 `MAX_ASSETS` 当前为 8；因此保留全部 5 套无轮毂对手涂装 GLB 并分布在三关中，每关最多选用 4 种对手涂装（4 基础 GLB + ≤4 对手 GLB ≤ 8，且 `resources.at` 仅声明本关实际使用的绑定）。在后续 `PLAN-212 / PLAN-070` 引入 9 款独立高精度超跑时再统一评估并扩展交互场景资产上限。
