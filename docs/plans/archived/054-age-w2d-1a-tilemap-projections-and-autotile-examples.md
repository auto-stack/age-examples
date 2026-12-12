---
plan_id: PLAN-054
status: archived
feature_name: AGE W2D-1A TileMap 投影、AutoTile 示例集与《风栖桃源》首波试点
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 7
total_steps: 7
depends_on: [auto-ui/PLAN-196]
paired_with: [auto-ui/PLAN-196]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-054: AGE W2D-1A TileMap 投影、AutoTile 示例集与《风栖桃源》试点

> **状态**：`archived 7/7`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，已与 [auto-ui/PLAN-196](../../../auto-ui/docs/plans/archive/196-age-w2d-1a-tileset-v2-projections-and-autotile.md) 协同验收通过、归档并合入 `master`。

---

## 目标与范围

在 `age-examples` 建立 `examples/2d/` 标准 2D 能力示例序列，验证 `PLAN-196` 提供的 `GridProjection`（正交 + 等距）、`TileSetV2`、`AutoTile` 与动态多图层 `TileMapV2`；并将《风栖桃源》（`games/windrest-haven/`）地面与耕地层率先接入 `.tileset.json` + AutoTile 规则，同时保持既有 `games/farming` 与 `windrest-haven` 基础运行门禁零回退。

---

## 实施任务（7/7）

- [x] **T1 — 建立 `examples/2d/` 资产与许可基线** (`examples/2d/{README.md,assets/LICENSE.txt,tools/make_2d_assets.py}` + 确定性离线图集 `square_farm_atlas.png` / `iso_diamond_atlas.png`)
- [x] **T2 — `examples/2d/tilemap_square_dynamic`（3/4 俯视动态多图层示例）** (`Ground`/`Overlay`/`YSort`/`Canopy` 四层、运行时锄地/浇水/播种与动画水体)
- [x] **T3 — `examples/2d/tilemap_isometric`（2:1 等距菱形布局示例）** (`IsometricDiamond` 精确格点拾取 `[2, 2]` 与深度交错排序)
- [x] **T4 — `examples/2d/autotile_terrain`（4-bit + 47-tile + Terrain 自动拼接示例）** (3×3 Blob47 耕地中心 `246` 与 L 形 Cardinal4 栅栏 `102/110/112/105/101`)
- [x] **T5 — `games/windrest-haven` Wave 2D-1A 试点接入** (`assets/terrain.tileset.json` + `runner/src/world.rs` 接入 `TileSetV2` / `cardinal_mask` / `solve_cell` / 属性查表)
- [x] **T6 — 自动化门禁 `verify_w2d_1a.py`** (`python examples/2d/verify_w2d_1a.py` 全绿：`tilemap_square_dynamic` / `tilemap_isometric` / `autotile_terrain` + `windrest-haven` 11/11 passed)
- [x] **T7 — 独立复审、归档、合并与工作树清理**
