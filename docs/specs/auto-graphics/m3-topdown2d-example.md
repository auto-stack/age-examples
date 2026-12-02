# AGE M2 俯视二维组合示例（AV 阶段交付知识）

`PLAN-023`（SD-01；当前为 **AV 先交阶段**草稿，归 `codex/plan-023-dev` 工作树，待多端闭合及终审后合入主线发布）。历史目录 `examples/m3/topdown-2d/` 仅保路径稳定，元数据明确 `milestone = "AGE-M2"`，不改动原 M1 Gallery 12 逻辑项 / 22 子入口 / 6 引擎锁分母。

## 结论与当前支持域

- **AV 车道已实证可用**：正常多模块 Auto 源（`src/{resources,target,main}.at`）使用非固定节点名（`Scout`、`Lantern`）、正常 `use`、自制具名 PNG 帧图集（`assets/atlas.png`，MIT 自著许可）和 `on Life.Tick`，固定消费只读 `auto-ui/PLAN-058`（r8 AV 归档 `c50c5ff3`，canonical `node2d-topdown-composition.md` `de0ef3c9eb8dff27...`）及 `auto-lang/PLAN-981`（overlay `72b8c0a8f0`）。
- **AC 与 A2R 车道尚未交付（显式 fail-closed，退出码 4）**：受上游三项实测缺口阻塞——`auto-ui/PLAN-103`（承接 UI058 r8 转移的 AC/A2R 格、双后端配方与 `IF-TOPDOWN-TOUCH-ROUTE`）仍 `drafting 0/8`、`ace-a2x-rust/src/lower.rs:1458-1469` 拒 AGE host op 的 `VT::Str` 形参、`ace-native/src/acmod_host.rs:392-431` 未注册 `image2d.png`。本示例绝不以 AV 或旧 AutoVM 冒充 AC/A2R。
- **不包含**：完整种田游戏（归 `AG029`）、存档/背包、tilemap/大地图、声音/HUD/混合 UI、2DHD、自动滑墙、跨端交付或整体 AGE M2 签章（归 `AG031`）。

## 示例结构与包络

| 项 | 实际事实 |
|---|---|
| 源码模块 | `src/resources.at`（`image2d.png` + 8 个 `frame2d.at` 方向/停走帧）、`src/target.at`（`node Lantern` 局部 `hits` + `.Touch`）、`src/main.at`（`node Scout` + `on Life.Tick` + 6 行 `view-2d`） |
| 最低场景行（6 ≤ 128） | `0: ground`（`layer: render-only`）、`1: scout`（`(5.0, 0.0)`，`0.8×1.0`）、`2: wall_east`（`(10.0, 0.0)`，`2×6`）、`3: wall_north`（`(7.5, 3.5)`，`2×2`）、`4: lantern_a`（`(4.5, 2.0)`，`1×1`）、`5: lantern_b`（`(5.5, 2.0)`，`1×1`） |
| 状态与费用包络 | 7 模型字段 ≤ 8、3 组件实例 ≤ 8；每 Tick 共享池恰 32 credits（`input.x/y` 2 + `tick.dt` 1 + `row.world`×2 2 + `query2d.sweep` 16 + `row.place` 1 + `query2d.segment` 8 + `render2d.spawn` 1 + `render2d.frame` 1），超额第 33/48 credit sticky 具名拒、下 Tick `begin_tick` 重置 |
| 自制资源与许可 | `assets/atlas.png`（128×64 RGBA PNG，731 字节，`sha256=ee5ce431c8c0dd8e...`，由 `tools/make_atlas.py` 确定性生成，自著 MIT 许可见 `assets/LICENSE.txt`，零外部下载） |
| 公开入口 | `tools/run.py --engine <auto-ui> [--backend av\|ac\|a2r]`、`tools/verify.py --engine <auto-ui> --controls`、`tools/package.py --engine <auto-ui> --out <scope> [--verify-b]` |

## 实测行为与已知上游边界

- **移动/查询/精灵/窗口（AV）**：四/八向斜移归一化（`0.70710677`）、同时反向抵消、OS 重复抑制与暂停清输入、`+X`/`+Y` 单次 sweep 首次接触停墙（无自动滑墙；`wall_east` 停 `x=8.6`、`wall_north` 停 `y=2.0`）、起点 `(5.0, 0.0)` 同距严格 `<` 选低序 `4`、`lantern_a` 两次/`lantern_b` 一次 → `ForNode` 独立 `2:1` 状态、超距零事件、改 Auto `speed` `8→16` 位移实测翻倍（且 `input_hash` 变化）、GPU 精灵质心与相机投影误差 ≤ 1px 且采样像素 RGB 匹配 Auto 选定方向/停走帧、真实 OS `winit` 窗口 3 帧运行、20 轮连续全新 `Run` 确定性无残留、坏源/坏图集具名拒绝→修复→同入口恢复。
- **M1 兼容守恒**：`tools/gallery.py` 显式跳过独立 `examples/m3/` 命名空间，旧 `python tools/gallery.py validate --all` 仍严格核验原 12 逻辑 ID / 22 子入口 / 6 引擎锁。
- **上游未修边界（归 `auto-ui` / `PLAN-103`，本仓只读不跨仓改写）**：
  1. `NeutralGfxHost::Collider::clip_pair`（`gfx_host_arms.rs:194-202`）对非 tile 行未按负方向交换 `(near, far)`，导致负轴（`dx<0`/`dy<0`）行碰撞 sweep 跳过非 tile 障碍（本例 `+X`/`+Y` 障碍已实证，负轴碰撞已登记 `D-04` 交 `auto-ui` owner）。
  2. `IF-TOPDOWN-TOUCH-ROUTE` 作者面事件自派发端口归 `PLAN-103`；当前 AV 阶段由宿主按 Auto `segment` 命中结果经 981 正式 `ForNode` 派发至对应 `Lantern` 实例。
  3. AC 与 A2R 后端待 `PLAN-103` 及语言端端口落地后在同一工作树补格并完成全量复审/归档。
