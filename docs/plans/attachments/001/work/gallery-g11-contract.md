# G11 冻结合同（PLAN-001 T-02，2026-10-29）

本文件冻结 ag-examples/PLAN-001 的两入口、固定引擎、锁 schema、公开启动、内容分母、
验收 oracle、包布局与旧项复用边界。此后的 T-03..T-06 按本文件实施；任何需要改变
入口集合、固定版本、内容分母或预算的调整走 new（资源/几何不可行时带反例）。

## 1. 固定引擎输入（只消费 auto-ui/PLAN-002 实际交付）

| 项 | 值 |
|---|---|
| auto-ui 交付 commit | `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e`（master 祖先，ff 落地；r5 final review `bfcc0c8` 代码子树与交付零 diff） |
| 交付计划 | auto-ui `docs/plans/archived/002-autographics-trigger-events-and-round-restart.md`（status archived，plan_revision 5） |
| 公开 API 单元 | `api/runtime_triggers_v1.at`（sha256 `b2b75b168570d8cf86a470b65511d3923a04d0ae0848caa694a2b619fc0b8ce1`），`api/runtime_objects_v1.at`（`fe9a8948270d6a8756661830aeb1c6ce7f35c18eb2f3e65d5befaf8595408dc5`） |
| profile / selector | `autographics.triggers2d/1` → `--behavior-api triggers2d`；`autographics.triggers3d/1` → `--behavior-api triggers3d` |
| SDK 内容锁 | pin `7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467`，681 文件，17 个本地包（16 crates 目录 + workspace 根；vendor 不计），`.sdk-source` 冻结 |
| consumer identity | `plan002-identity.json` sha256 `c8f2a2a89f8d421a43f81a84c2ccc70f312c9c48fd99c3d0fd6eff46625f1e0c`（1415 hashes，`verify_plan002.py` PASS） |
| workspace 锁 | `autographics-auto-driver/Cargo.lock` blob `47176cc00bbfd7ea53bab4cf09fc1310bf687ff0`；`autographics-prototype/Cargo.lock` blob `bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6`（与 875 相同，002 未新增依赖） |
| 平台/profile | windows-x64，`native-research`，window 1200x800 logical，stack main 33554432 / worker 16777216（`.cargo/config.toml` 自带） |
| 本计划 runner | `autographics-authoring.exe` sha256 `d01085fff460ae89ec33f9bc4f21928003b044400fcbd9d1c4e6ecffa7dc2435` |

消费包（只读、仓外）：`D:/autostack/plan-artifacts/ag-examples/plan-001/consumer-package/`，
自 002 受检 `consumer-fresh-r2` 导出（代码子树 = 交付 commit）。冻结构建命令：

```
cargo build --locked --offline --bin autographics-authoring \
  --target-dir D:/autostack/plan-artifacts/ag-examples/plan-001/runner-build
```

2026-10-29 实测 exit 0（3m12s），产物即上表 runner；SDK 编译告警皆来自冻结 SDK，
未修改任何引擎/SDK 源码。registry 缓存为显式前置（离线构建依赖本机 cargo registry）。
本计划不读取上游 WIP/target，不写 auto-ui。

## 2. 两个必需子入口与目录

| 子入口 | 工程 | 场景 | Auto 源 | selector |
|---|---|---|---|---|
| `g11/2d` | `examples/g11-runtime-objects/2d/` | `2d/scene.agscene` | `2d/main.at`（对照 `2d/main-alt.at`） | `triggers2d` |
| `g11/3d` | `examples/g11-runtime-objects/3d/` | `3d/scene.agscene` | `3d/main.at`（对照 `3d/main-alt.at`） | `triggers3d` |

同项 `README.md`、`example.json`、`previews/g11-runtime-objects/acceptance.json`。
目录接入 catalog 后为 **9 个逻辑项 / 16 个必需子入口**；G09/G10/G12 不在本计划，
不宣称首 12 项已齐。旧 G01..G08 的锁/源码/acceptance 逐字节保持。

## 3. 锁 schema（`engine-locks/auto-ui-002.json`）

沿用 `ag-examples.engine-lock/1`，本项唯一新增锁，字段：

```json
{
 "schema": "ag-examples.engine-lock/1",
 "engine": {
  "repository": "auto-ui (ag-examples consumer export of PLAN-002 delivery 0ee5ad0)",
  "commit": "0ee5ad0747ec3bb67e1288401fcc31daf3901c6e",
  "sdk_pin": "7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467",
  "sdk_files": 681,
  "sdk_local_packages": 17,
  "workspace_locks": {
   "autographics-auto-driver/Cargo.lock": "47176cc00bbfd7ea53bab4cf09fc1310bf687ff0",
   "autographics-prototype/Cargo.lock": "bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6"
  }
 },
 "platform": {"os": "windows-x64", "profile": "native-research",
              "window": "1200x800-logical", "stack": {"main": 33554432, "worker": 16777216}},
 "runner": {"binary": "autographics-authoring",
            "sha256": "d01085fff460ae89ec33f9bc4f21928003b044400fcbd9d1c4e6ecffa7dc2435",
            "build": "cargo build --locked --offline --bin autographics-authoring",
            "consumer_verified": [...]},
 "identity": {"manifest": "plan002-consumer-identity.json",
              "sha256": "c8f2a2a89f8d421a43f81a84c2ccc70f312c9c48fd99c3d0fd6eff46625f1e0c"},
 "engine_path_policy": "Users pass the engine binary explicitly via --engine <path>; this file records relocatable identity only and never stores producer absolute paths."
}
```

`validate`/`launch`/`catalog`/`package`/acceptance 必须选这一把锁：错误 861/875 runner、
未知 profile、锁/源/资源漂移、重复/漏入口、绝对/逃逸/链接路径、旧 report/partial/
0selected/空 oracle 一律拒绝。

## 4. 公开启动与保持面

正常启动只用公共 CLI：

```
python tools/gallery.py launch g11/2d|g11/3d --engine <runner> [--frames N] [--report P] [--variant main-alt.at]
```

只组装 `--open <scene>`、`--behavior <script>`、`--behavior-api triggers2d|triggers3d`。
用户显式 Run；README 说明操作/状态/拒绝/重开。不使用私有 Host、OS probe、键盘自动化，
不复制引擎源码进内容仓。`--inspect` 只作为离线重开/relocation 冒烟（非内容 oracle）。

## 5. 内容分母（两维同构，真实 Auto 拥有全部玩法）

场景对象（模板/活对象）与角色：

| id | 2D | 3D | 作用 |
|---|---|---|---|
| 1 | quad 0.8x1.0 @(2,1,0) | cylinder 0.4x0.5x0.4 @(3,1,-3) | 角色主体（subject，AABB 由真实几何推导） |
| 2 | quad 40x1 @(15,-0.6,0) solid | cylinder 40x1x2 @(15,-1.1,-3) solid | 地面（`ag_char*_solid`；顶面 y≈0，角色不穿地） |
| 3 | circle 0.6 金色 | mob 0.5 | 物品 A 模板 |
| 4 | quad 0.7 青色 | mob 0.6 | 物品 B 模板 |
| 5 | circle 0.9 洋红 | mob 0.7 | 物品 C 模板 |
| 6 | circle 0.7 红 | cylinder 0.5 红 | 危险（radius 触发源，巡逻） |
| 7 | quad 0.5x1.2 绿 | cylinder 0.5x1.2x0.5 绿 | 终点 |
| 8 | quad 2.0x3.0 深色 | cylinder 1.0x1.5x1.0（3D 材质固定 [0.9,0.3,0.2,1.0]） | 越界区（左边界外 / 3D z=-8 关外） |

`resources` 保持 `["circle","quad","cylinder","player","mob"]`；无外部资源/资产，资产文件
为 0（无 `assets` 条目，无 licenses 变更）。模板对象 `visible:false`，spawn 后活实例可见
——这是模板标记，不是“隐藏实例”。3D 材质由引擎冻结为 `[0.9,0.3,0.2,1.0]`（document
validate 拒绝其他值），因此 3D 三个物品靠模板 id 与尺寸（0.5/0.6/0.7）区分，不靠颜色；
2D 可用不同颜色与尺寸。

六对触发（唯一 8 对内）：物品 A/B/C 用 `shape=0` AABB 闭区间；危险用 `shape=1`、
`radius=0.5`（默认半径）圆/球；终点 AABB；越界区 AABB。默认巡逻带 y=2.2..2.6（2D）/
同高（3D），角色 AABB 顶部到危险中心最近距离 > 0.5 → 不触发；`main-alt.at` 把危险基线下
降到行走线（2D y≈0.9）并使速度/巡逻参数改变 → 真实轨迹与触发次数改变，在 x≈9 失败。

真实 Auto 状态：Playing/Won/Failed、计数 bag 0..3、Enter 请求新局。语义冻结：

- 首次 enter 每物品 +1 并真销毁（`ag_object_despawn`）；同 tick 三物品各 +1（读事件循环，
  idle 回调可读到 3 条）；stay 不 +1；exit 不计数。
- 未集齐（bag<3）进入终点不胜利；危险或越界进入 → Failed；胜利/失败后读一次新鲜
  Enter 边沿请求 restart；held Enter 不重复重开。
- 危险/物品的暂停、Step、Stop 按引擎固定 tick 语义；Stop 恢复编辑 Prepared。
- 显隐不取消触发资格（隐藏仍 alive），销毁撤销资格。

预算事实（冻结，不可改内容抬高）：32 credits/callback、8 对、每对每 tick ≤1 事件、总 ≤8、
evaluate 每 tick 一次且评估后几何锁定、tick 0 无 enter。实测计价：一次角色 sweep ≈26
credits（move_and_slide 24 + 2），事件读取 `ag_event_next`/getter 各 1 credit。因此**移动
回调最多配一条事件读取**（26+3=29 ≤32），idle 回调可读三条（9 credits）。内容的收集循环
按此分支：移动时读 1 条，非移动时读至多 3 条；同 tick 三物品由 idle 变体与发布事件块
双重观测，不把“引擎已发 3 条”与“用户 Auto 读 3 条”混为一谈。

## 6. 验收 oracle（checks/g11/gallery_runtime.rs，经 tools/verify_g11.py 驱动）

公开 loader → 真实 Auto → Host publish → 无窗口 GPU capture，单线程，64MiB 大栈线程，
`GYB_EXAMPLES_ROOT`/`G11_*` 环境根；只读实际 G11 文件，消费本计划固定包；不修改引擎。

| 组 | oracle（示例名） | 可区分错误实现 |
|---|---|---|
| 导入/身份 | `import_two/three` | 模板数/kinds/颜色/位置；模板 vs 活实例区分 |
| 真实循环 | `walk_collects_three`, `goal_requires_three`, `goal_wins_at_three` | 少计/重复计/未集齐即胜 |
| 同 tick | `same_tick_three_distinct_ids`, `same_tick_engine_block` | 只读 1 条/按槽去重错 |
| stay/exit | `stay_not_recounted`, `exit_no_count` | 重复 stay 加分 |
| 几何 | `corner_outside_circle`, `tangent_hits`, `aabb_corner_hits` | 用包围盒代替圆/球；切线漏判 |
| 当步位置 | `same_tick_both_moved_final_positions`, `previous_pos_not_used` | 用上一 tick 位置 |
| 生命周期 | `hidden_still_triggers`, `destroy_revokes`, `old_binding_never_reattaches`, `explicit_rebind_enters` | 显隐当销毁；旧 handle 自动追新代 |
| 旧 Run | `restart_new_run_tick0`, `old_events_not_replayable`, `held_enter_no_double_restart` | 旧事件跨 Run、held 连开 |
| 内容敏感性 | `alt_fails_at_hazard`, `main_wins_later`, `speed_param_changes_trajectory` | 只改 expected 不改轨迹 |
| 3D | `three_camera_relative_motion`, `sphere_corner_outside`, `sphere_tangent_hits` | 世界轴/包围盒替代 |
| 窗口 | `windowless_png_two`, `windowless_png_three` | 无真实 GPU 发布 |

验收回执 `previews/g11-runtime-objects/acceptance.json`（`ag-examples.acceptance/1`）绑定
runner sha 与每子入口的 example-relative 源 hash（scene/main/main-alt），任何源改变使 Ready
失效。V-01/V-04/V-05 的锁/目录/包负控由 `tests/test_gallery.py`、`tools/verify_g11.py`
负控与 `tools/verify_packages.py` 的 g11 分支覆盖。

## 7. 单项离线包（G11 ZIP）

`python tools/gallery.py package g11 --output out/g11.zip` 产出单包，含两维、scene/Auto、
README、许可（若引用资产则含 licenses）、选中锁 `engine-locks/auto-ui-002.json`、过滤
catalog、`tools/*.py`、`tests/test_gallery.py`、`previews/g11-runtime-objects/acceptance.json`
与 `manifest.json`。固定引擎单独取得，不打包。A→B：解到新目录 A → `gallery.py validate --all`
→ 逐 scene `--inspect` 重开 hash → 移动到不同路径 B → 再 validate/inspect 一致；对
`2d/main.at` 翻转一字节 → validate 必须因 `source drift` 失败 → 还原 → 同入口恢复。
坏锁/缺件/错源拒绝且无仓外写入/错误引擎启动。

## 8. 旧项复用与保持面

- 复用 880 已验证的公开 loader → 真实 Auto → Host → 无窗口 capture 机制与
  `checks/gyb` 结构；**不**复用其 32 个 oracle 绿作为 G11 结果。
- `tools/verify_gyb.py`、`checks/gyb/*`、g07/g08 文件与 `engine-locks/plan875.json`
  不改；`engine-lock.json`（g01..g06 根锁）不改。
- `tools/gallery.py` 仅做最小扩展：`VALID_APIS` 增加 `triggers2d`/`triggers3d`；
  按项锁/来源绑定/打包路由沿用既有实现。
- `tools/verify_packages.py` 增加 g11 分支（新锁 runner 选择 + 源 tamper/repair），
  不重跑旧窗口验收；旧 g01..g08 行为不变。
- 新脚本 `tools/verify_g11.py`（沿 `verify_gyb.py` 结构）与 `checks/g11/gallery_runtime.rs`；
  只用于验收，不是正常启动依赖。

## 9. 证据与限时

- 原始日志/截图/receipt：`D:/autostack/plan-artifacts/ag-examples/plan-001/`（本地，不入库）；
  attachments 只留 md 合同/摘要，并记录命令/exit/关键数字/路径/hash。
- 构建/验收超时：runner 构建 3600s；acceptance cargo test 1800s；`gallery.py launch`
  默认 120s；无窗口 capture 每维 ≤ 120s；settle ≤ 31s。
- OS 键盘/置顶/抢焦点自动化暂停：只用公开逻辑输入与无窗口 GPU；不运行 window-helper/probe。

## 10. 已声明边界（不删分母）

- 移动回调受冻结计价限制只读 1 条事件；同 tick 三物品的“引擎发布 3 条”与“idle 回调读 3 条”
  分别观测，不把两者合并宣称，也不抬 credits 上限。
- 危险默认半径 0.5；圆/球按 subject 实际 AABB 最近点判定，不用包围盒替代。
- 仅 windows-native-x64 实测；其他平台未测。静态 catalog 页不是 WebGPU 在线运行。
- 不承诺纹理/动画/声音/HUD、完整 G2/G3 关卡、远端发布。
