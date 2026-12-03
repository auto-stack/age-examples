# AGE M2 俯视二维组合示例（三后端交付知识，SD-01）

`PLAN-023`（SD-01，里程碑身份 **AGE-M2**）。历史目录 `examples/m3/topdown-2d/` 仅保路径稳定，元数据明确 `milestone = "AGE-M2"`，不改动原 M1 Gallery 12 逻辑项 / 22 子入口 / 6 引擎锁分母。

## 结论与当前支持域

**同一份正常 Auto 多模块源（`src/{resources,target,main}.at`）与自制具名 PNG 帧图集（`assets/atlas.png`，MIT 自著许可）已在 AV、原生 AC（`ac.mod/1` + `ac.host.table/5..6`）与真实 A2R→`rustc`（`a2r.mod/1`）三条后端实证贯通且零 AutoVM/AV 回退**：

- **消费上游正式交付身份**（只读，零跨仓代修）：
  - `auto-ui/PLAN-058`（r8 AV 归档 `c50c5ff3`）＋ `auto-ui/PLAN-103`（r4 AC/A2R 归档合主 `a3114d22`，canonical `docs/specs/auto-graphics/node2d-topdown-composition.md` SHA-256 `b16af1b0d49590f26675c5bb75701a256ca84827e5cff89f39f484028892edbf`）。
  - **实际消费引擎快照与 D-06 对照**：上游 canonical 配方文本锚定 `auto-lang 534855a917`（675 base + 1927 overlay）；实际消费的 `auto-ui` 主线 `ed7f92016097dc1c` 上 `sdk/overlay/overlay.json`（SHA-256 `da7aaaf972d6a5c1...`）锚定 **`auto-lang e314e67b82aeed56`（675 base + 1934 overlay）**。在 scope 内经 `tools/engine_snapshot.py` 导出对应精确 overlay 后，`python -I tools/prepare_sdk.py --verify-only` 实测 `PASS pinned SDK: 675 base files + 1934 overlay files; 17 local packages; UI/Man/old package absent`；AC 运行时支持库 `ac_text_runtime.lib` 亦同源自 `auto-lang e314e67b82`（`--profile runtime-dev`），A2R 编译器为 `rustc 1.98.0 (88d9e12ae 2026-08-18)`。
  - 既有上游输入锚点：`age-examples/PLAN-022`（Spec SHA-256 `732df14d...`）、`age-examples/PLAN-026`（M1 签章 `ea0fc59`）。
- **不包含**：完整种田游戏（归 `AG029`）、存档/背包、tilemap/大地图、声音/HUD/混合 UI、2DHD、自动滑墙、跨端交付或整体 AGE M2 签章（归 `AG031`）。

## 三后端能力矩阵与身份合同

| 后端 | 消费提供方 / ABI | 身份字段 | 预编译与运行形态 | 失败策略 |
|---|---|---|---|---|
| `av` | `ace_av::age_gfx::AgeGfxSession` + `NeutralGfxHost` + `Host`/`Play` GPU & `winit` | `package input hash` | 直编 Auto 源运行（每回调重放场景初态，世界行由 `NeutralGfxHost` 持久保持；`Lantern` 命中经记录 `ForNode` 派发重放物化） | 坏源/坏图集/超额/过期句柄具名拒 |
| `ac` | `AcAssetModule::build_topdown` / `load_topdown` + `AcAssetGuest::open_topdown`（`ac.mod/1` + `ac.host.table/5..6`） | `module sha256` | 显式 `--prepare`（需 `ac_text_runtime.lib`）产出 `.acmod.{dll,json}` + `.ac-assets.json` + `manifest.json`；运行期零编译 | fail-closed，绝不回退 AV；旧源码摘要/篡改收据/篡改 DLL/坏图集具名拒 |
| `a2r` | `A2rAssetModule::build_topdown` / `load_topdown` + `A2rAssetGuest::open_topdown`（`a2r.mod/1` + `a2r.hook.result.v1` + `age.a2r.assets/1`） | `module sha256` | 显式 `--prepare`（真实 `ace-a2x-rust` → `rustc 1.98.0` cdylib）产出 `.a2rmod.{dll,json}` + `.a2r-assets.json` + `manifest.json`；冷包**零 `.rs` 中间文件**，运行期零编译 | fail-closed，绝不回退 AV 或 AutoVM；旧源码摘要/篡改收据/篡改 DLL/坏图集具名拒 |

## 示例结构与包络

| 项 | 实际事实 |
|---|---|
| 源码模块 | `src/resources.at`（`image2d.png` + 8 个 `frame2d.at` 方向/停走帧）、`src/target.at`（`node Lantern` 局部 `hits` + `.Touch`）、`src/main.at`（`node Scout` + `on Life.Tick` + `on RouteTouch` + 6 行 `view-2d`） |
| 最低场景行（6 ≤ 128） | `0: ground`（`layer: render-only`）、`1: scout`（`(5.0, 0.0)`，`0.8×1.0`）、`2: wall_east`（`(10.0, 0.0)`，`2×6`）、`3: wall_north`（`(7.5, 3.5)`，`2×2`）、`4: lantern_a`（`(4.5, 2.0)`，`1×1`）、`5: lantern_b`（`(5.5, 2.0)`，`1×1`） |
| 状态与费用包络 | 7 模型字段 ≤ 8、3 组件实例 ≤ 8；每 Tick 共享池恰 32 credits（`input.x/y` 2 + `tick.dt` 1 + `row.world`×2 2 + `query2d.sweep` 16 + `row.place` 1 + `query2d.segment` 8 + `render2d.spawn` 1 + `render2d.frame` 1），单回调 `RouteTouch` 命中 11 credits / 未命中 10 credits；AC/A2R 预编译期静态 `lower.age-gfx-credits` 与三端动态第 33 credit sticky 具名拒、下回调重置 |
| 自制资源与许可 | `assets/atlas.png`（128×64 RGBA PNG，731 字节，`sha256=ee5ce431c8c0dd8e...`，由 `tools/make_atlas.py` 确定性生成，自著 MIT 许可见 `assets/LICENSE.txt`，零外部下载） |
| 公开入口 | `tools/engine_snapshot.py`、`tools/run.py --engine <auto-ui> [--backend av\|ac\|a2r] [--prepare]`、`tools/verify.py --engine <auto-ui> --controls`、`tools/package.py --engine <auto-ui> --prebuilt <dir> --out <scope> [--verify-b]` |

## 实测行为与三后端一致性

- **移动、查询、路由、精灵与窗口（AV / AC / A2R 三端一致）**：
  - 四/八向斜移归一化（`0.70710677`）、同时反向抵消、OS 重复抑制与暂停清输入、`+X`/`+Y` 与 `-X`/`-Y`（D-04 双向 `clip_pair` 修复，负轴 sweep 经 `neg_axis_x`/`neg_axis_y` 钩子均命 `wall_east` 行 2）单次 sweep 首次接触停墙（无自动滑墙）；
  - 起点 `(5.0, 0.0)` 同距严格 `<` 选低序 `4`；经作者面 `instance.dispatch(row, "Touch")`（`IF-TOPDOWN-TOUCH-ROUTE`）实现 `lantern_a` 两次 / `lantern_b` 一次 → 独立 `2:1` 局部 `hits`、超距零事件、冻结负对照（非实例 `0` `not-an-instance`、越界 `99` `bad-instance`、未知消息 `NoSuchMsg` `bad-message`）全部具名拒绝、重启归零 `0:0`；
  - 改 Auto `speed` `8→16` 在三后端实测位移翻倍（`ratio≈2.0`，且 AC/A2R 旧预编译包显式拒绝、重编译后产出新 `module sha256`）；
  - 真实 wgpu GPU 渲染精灵质心与相机投影误差 ≤ 1px 且采样像素 RGB 匹配 Auto 选定方向/停走帧；真实 OS `winit` 窗口 3 帧运行（三后端各 32 credits/Tick）；
  - `V-S07` 同一脚本在 AV/AC/A2R 三端产出逐字段一致的轨迹、帧号、查询、派发与 `lantern_hits=[1, 1]`，并分别汇报各自真实身份（AV=`package input hash`，AC/A2R=互异 `module sha256`）。
- **错误控制与离线冷包（A→B）**：
  - 三端覆盖 fault-33 死句柄拒、fault-13 过期查询 token 拒、20 轮连续全新 `Run` 确定性、坏源/坏图集拒→原位修复→同公开入口恢复；AC/A2R 另实证篡改收据 SHA 与篡改 DLL 字节拒→还原→恢复；
  - 产出三份离线确定性 ZIP：`topdown-2d-offline.zip`（mode-(b) 三后端源码闭包包，含 `runtime/ac_text_runtime.lib`，在无 producer 目录 B 离网冷建 runner 并完成 AV/AC/A2R 全量 1x/2x/GPU/坏件恢复）、`topdown-2d-ac-cold.zip` 与 `topdown-2d-a2r-cold.zip`（零 `.rs`、零 `.pdb`、零 `target/`、零 producer、零网络，在隔离目录 B 零编译直跑 `check`/`run --gpu`/`controls` 与篡改恢复）。
- **M1 兼容守恒**：`tools/gallery.py` 显式跳过独立 `examples/m3/` 命名空间，旧 `python tools/gallery.py validate --all` 仍严格核验原 12 逻辑 ID / 22 子入口 / 6 引擎锁。

## 已知上游边界与未证边界

1. **D-07（上游 `auto-ui` `NeutralGfxHost::sweep` 贴墙钉住，只读不跨仓改写）**：`NeutralGfxHost::sweep` 对全部方向将 `enter` 钳位在 `0.0` 且将贴边接触视作起始重叠（`start_overlap=true, t=0.0`）。在 D-04 双向 `clip_pair` 修复后，实体一旦贴住墙面，沿任意方向（包括背离墙面方向）的后续 `sweep` 均返回 `t=0` 而无法脱离墙面。`tools/oracle.py` 已按交付引擎精确建模该语义，本例验证脚本在贴墙停位前测试负轴运动，不依赖贴墙后反向脱离；后续需由 `auto-ui` owner 在 `NeutralGfxHost::sweep` 区分“贴边离开”与“穿透/迎墙”。
2. **原生后端无静态 stale-token 语言拒**：与 AV `compile_age_package` 不同，AC/A2R 原生路径仅对超 32 credits 执行静态 `lower.age-gfx-credits` 拒绝；过期 query token 由宿主动态 fault-13（`age-gfx.stale-query-token`）在三端统一拦截。
3. **不越权**：整体 AGE M2 联合签章归 `AG031`，完整国风种田首切片归 `AG029`，本例仅代表独立 AGE-M2 Topdown-2D 组合示例。
