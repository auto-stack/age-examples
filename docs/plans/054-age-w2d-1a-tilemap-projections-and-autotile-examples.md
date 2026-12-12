---
plan_id: PLAN-054
status: drafting
feature_name: AGE W2D-1A TileMap 投影、AutoTile 示例集与《风栖桃源》首波试点
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 0
total_steps: 7
depends_on: [auto-ui/PLAN-196]
paired_with: [auto-ui/PLAN-196]
design_doc: ../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: []
---

# PLAN-054: AGE W2D-1A TileMap 投影、AutoTile 示例集与《风栖桃源》试点

> **状态**：`drafting 0/7`。依据 [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) 立项，作为 [auto-ui/PLAN-196](../../../auto-ui/docs/plans/196-age-w2d-1a-tileset-v2-projections-and-autotile.md) 的内容轨道 A（单能力示例）与轨道 B（`games/windrest-haven` 试点）协同合同。**本轮仅起草计划，未进入代码实施。**

---

## 目标与范围

在 `age-examples` 建立 `examples/2d/` 标准 2D 能力示例序列，验证 `PLAN-196` 提供的 `GridProjection`（正交 + 等距）、`TileSetV2`、`AutoTile` 与动态多图层 `TileMapV2`；并将《风栖桃源》（`games/windrest-haven/`）地面与耕地层率先接入 `.tileset.json` + AutoTile 规则，同时保持既有 `games/farming` 与 `windrest-haven` 基础运行门禁零回退。

---

## 实施任务（0/7）

- [ ] **T1 — 建立 `examples/2d/` 资产与许可基线**
  - 搭建 `examples/2d/` 公共离线像素图集（16×16 / 32×32 正交块、64×32 等距菱形块、4-bit 与 47-tile AutoTile 地形模板）并登记完整 `LICENSE.txt`。
- [ ] **T2 — `examples/2d/tilemap_square_dynamic`（3/4 俯视动态多图层示例）**
  - 展示 Ground / Overlay / YSort / Canopy 四图层地图，支持运行期点击/按键锄地、浇水、播种实时改写瓦片与动画水面瓦片播放。
- [ ] **T3 — `examples/2d/tilemap_isometric`（2:1 等距菱形布局示例）**
  - 展示多图层 `IsometricDiamond` 地图，验证鼠标光标精确格点拾取高亮与角色在斜向建筑物/树木前后的正确深度排序。
- [ ] **T4 — `examples/2d/autotile_terrain`（4-bit + 47-tile + Terrain 自动拼接示例）**
  - 支持交互式刷涂草地、泥土、水岸与木栅栏，验证 3×3 邻域自动拼接、跨地形过渡与随机草皮权重打散。
- [ ] **T5 — `games/windrest-haven` Wave 2D-1A 试点接入**
  - 将《风栖桃源》地面与农田耕地边缘转换为 `.tileset.json` + AutoTile 规则，确保原有村落视觉表现不降级并支持动态开垦邻接拼接。
- [ ] **T6 — 自动化门禁 `verify_w2d_1a.py`**
  - 编写交互状态与像素 Oracle 回归脚本，验证三组示例与 `windrest-haven` 全量单元测试及既有 `games/farming` 零破坏。
- [ ] **T7 — 独立复审、归档、合并与工作树清理**
  - 完成独立复审、记录实测输出、归档至 `docs/plans/archived/` 并清理独立工作树。
