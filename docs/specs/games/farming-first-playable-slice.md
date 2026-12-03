# AGE 国风种田第一可玩切片（ag-examples PLAN-029）

Status: delivered by ag-examples PLAN-029（同源多模块 Auto 程序经 AV、AC `ac.mod/1` 与 A2R `a2r.mod/1` 三端零回退执行；Windows x64 便携发行包经隔离试玩验证）。

## 0. 范围与上游消费

`games/farming/` 是独立游戏项目（与 `examples/` Gallery 12/22/6 门禁相互独立、互不计入对方验收分母）：以单一普通多模块 Auto 源码实现国风种田第一可玩切片（8 向移动 + 墙体阻挡 + 面向最近田块交互 + 两块独立田块 4 阶段生长 + Save v1 原子存档/读档 + 0..99 库存与 HUD）。

- 消费 `autographics.topdown2d/1`（`auto-ui` 快照 + `auto-lang` `e314e67b82`）：使用 `AGE_GFX_SERVICE_OPS`（`query2d.segment` 8cr、`query2d.sweep` 16cr、`input.*`/`tick.dt`/`row.*`/`render2d.*`/`image2d.png`/`instance.dispatch` 各 1cr，单回调 32 credits 硬预算与粘性拒绝）。
- 零 AutoVM 回退：便携包（`player.json` `schema: "age-farming-player/1"`）强制声明 `a2r_modules`（`a2r.mod/1`）或 `ac_modules`（`ac.mod/1`），拒绝回退到 AV，也不携带 `.rs` / `.pdb` / `target/` 开发产物。

## 1. 单源多模块结构（`games/farming/src/`）

共 6 个普通 Auto 模块（`game.json` 声明模块列表，无 Rust 玩法复写）：

1. `resources.at`：声明图集 `assets/atlas.png`（MIT 自绘 160×160 / 5×5 / 32px 网格 / 25 帧，确定性 SHA256 `7fc975e29a0e2f8acb355511982865ceb60fd8d42fd2139b7f023a03072cb0bd`，1192 字节）与静态资源元数据。
2. `save.at`：纯 Auto `validate_save_v1` 校验函数——检查 `version == 1`、`seed`/`harvested` 在 `0..99`、`phase_a`/`phase_b` 在 `0..3`、`age_a`/`age_b` 有限且在 `[0, 30)`（空地与成熟期 `age == 0`）、玩家坐标有限且位于庭院可行走范围且不与田块碰撞体重叠。宿主（`save_io.rs`）仅提供通用 JSON/临时文件/原子替换服务。
3. `farm.at`：纯 Auto 规则常量与 HUD 数字拆分辅助（`grow_stage_secs() = 30.0`、`max_inventory() = 99`、`hud_tens_of`、`hud_ones_of`）。
4. `field_view.at`：`FieldView` 表现节点（1×1 碰撞盒，`SyncEmpty` / `SyncSprout` / `SyncLeaf` / `SyncRipe` 同步田块生长阶段帧）。
5. `farmer.at`：`Farmer` 节点（0.8×0.8 碰撞盒，8 向移动 4.0 units/s 对角归一化 `0.70710677`；每 Tick 至多 1 次 `query2d.sweep` 遇墙停止不滑移；沿朝向 2.0 units `query2d.segment` 严格 `<` 最近有效目标；`dt` 非有限或超出 `[0, 1]` 零位移零发布；`SampleEdge`/`ClearLatch` 保证单次按下只触发一次交互；所有 `model` 写操作严格位于 `query2d.segment` 之后以满足 021 查询令牌纪律）。
6. `main.at`：`Farm` 根节点与 6 行冻结场景（`0: ground` render-only 8×8 庭院、`1: farmer` `(2,2)`、`2: field_a` `(2,6)`、`3: field_b` `(2,7)`、`4: wall_south` `(4,0.25)`、`5: wall_west` `(0.25,4)`）。`seed` 初始 `2`、`harvested` 初始 `0`、每阶段 `30s`（共 `60s` 成熟），仅活跃 `Life.Tick` 推进生长；提供 `InteractS/E/N/W`、6 个 Save 暂存消息 `LoadStage*` 与原子提交 `LoadCommit`，以及 7 个契约/负控钩子（`peek`、`sweep_only`、`frame_after_despawn`、`load_atlas`、`load_missing`、`neg_axis_x`、`neg_axis_y`）。

## 2. 薄宿主与三端执行合同（`games/farming/runner/`）

- `lane_av.rs`：通过 `compile_age_package_event_program_with_node` + `lower_checked_owned_with_init` 编译，再对目标 handler 执行就地可达性裁剪与全局槽位局部化重写（`AvNodeState` 记录返回），经 `mir_verify` / `encode_abc` / `decode_abc` / `verify_abc` 后在 `LoadedModule` + `ace_av_core::age_gfx` 下状态化执行。
- `lane_ac.rs`：编译为原生 x64 `ac.mod/1` 模块（`ac_text_runtime.lib`），经 `AcAssetGuest` 执行。
- `lane_a2r.rs`：经 `ace-a2x-rust` -> `rustc` 编译为原生 x64 `a2r.mod/1` cdylib，经 `A2rAssetGuest` 执行。
- `gpu.rs` & `main.rs`：薄 wgpu/winit 宿主与脚本驱动器，提供 `prepare` / `check` / `controls` / `run` / `window` 与便携模式（`--portable` 读取同目录 `player.json`）。

## 3. 验收与发行工具链

- `games/farming/tools/oracle.py`：独立 f32 Python 参考 oracle。
- `games/farming/tools/verify_farming.py`：`--prepare-only` 一次性编译；`--controls` 零编译运行全后端门禁（`V-F-CHECK`、`V-F-CONTROLS`、`V-F-MOVE`、`V-F-RULE`、`V-F-SAVE`、`V-F-SOURCE`、`V-F-PARITY`），单用例严格 `<= 10s`。
- `games/farming/tools/package_farming.py`：生成并冷验证 `farming-offline.zip`、`farming-ac-cold.zip`、`farming-a2r-cold.zip`。
- `tools/package_game_release.py --game farming` & `tools/verify_game_release.py`：打包 Windows x64 便携版 `farming-windows-x64-<build_id>.zip`（`Farming.exe` + `VCRUNTIME140.dll` + `player.json` + `data/project/` + `data/{a2r|ac}/` + 中文 README + 许可 + `release-manifest.json`），并在隔离中文空格路径、干净环境变量与真实 OS 窗口键鼠投递下验证通关读写档闭环及损坏拒收恢复。
