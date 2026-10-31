# G11 Node2d 迁移冻结合同（PLAN-007 T-02，2026-10-31）

本文件冻结 ag-examples/PLAN-007 的新 2D 链：固定上游消费、来源/输出布局、公开
CLI、子入口双锁与回执、原 51 项逐项映射、变体输入、包与恢复边界。T-03..T-06 按
本文件实施；改变入口集合、固定版本、验收分母或预算走 new。旧 001 合同
（attachments/001/work/gallery-g11-contract.md）与基线
（attachments/007/planning/g11-2d-baseline.md）继续约束 3D 与历史保持面。

## 1. 固定上游消费（只消费 auto-ui/PLAN-017 实际交付）

| 项 | 值 | T-01 核验 |
|---|---|---|
| auto-ui 交付 commit | `9a8a5be60b19d9a385f87fbf1828857389013c9d`（master 祖先，R2 pass bf02061 安全重写交付；archived，T-08 冻结门全绿，SD-01 `docs/specs/auto-graphics/node2d-g11-authoring.md` 落地） | 已核归档收据 |
| SDK | pin `7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467`，681 文件，17 本地包；`prepare_sdk.py --from-snapshot` 于消费树实测 PASS ×2（9a8a5be 树、0ee5ad0 树），主检出保留副本 `--verify-only` PASS | 2026-10-31 |
| 生成器 | `node2d-lower`（pilot bin）sha256 `369016e9f69f160a427d260166b53a21ef275d86cf6fd6bcf6a6f2e571f846e3`；对 017 冻结 generated-g11/main 再生 world/scene/identity/closure 12 项逐字节等价；pilot 图依赖 auto-lang `98270a4f5` + auto-web `f29c7d1` + auto-down `c3464d0` 兄弟树（017 交付绑定，只读） | 2026-10-31 |
| 新 2D runner | `autographics-authoring`（driver bin @9a8a5be）sha256 `6ceeb3846b4d69fa9155774b14a6a5f04f33710d8257ff14c97f959c6ada165b`；`--locked --offline` 于独立 target 构建 exit 0 | 2026-10-31 |
| 消费先证 | 017 冻结 generated-g11/main 与 main-alt 经公开 CLI（`--open scene --behavior world.at --behavior-api triggers2d --frames 90 --report`）真实 Auto/GPU exit 0、`error:null`、report runner sha=上述值、world sha main `06d599d6…`（与 017 consumerB 收据一致）、alt `0f38c461…` | 2026-10-31 |
| D-02 旧 002 runner | **具名负报告**：原 `d01085ff…` 二进制已不在盘（001 r6 cleanup 曾保留 exe+consumer-package，后按 2026-10-31 delete-at-merge 证据政策清空；本计划 §6 自认"不能无限保留历史target"）。忠实重建两次（同 commit 0ee5ad0 + 同 SDK 锁 + `--locked --offline` + 原 consumer-package 平铺路径 / worktree 路径）分别得 `2ee5acd5…` / `8ce25c02…`，均 ≠ 原哈希（二进制身份含路径/环境敏感）。按 D-02：不冒称原 runner、不改 auto-ui-002.json 一字节；重建物可运行（旧 2d 入口公开 CLI exit 0）但只能以"重建身份"具名使用。3D 25 项主证据路径仍是"源码/锁/回执逐字节保持 + 适用性审查复用"；"旧 3d 在其旧 runner 下 inspect"一项待用户裁决（见 §10） | 2026-10-31 |

消费包（只读、仓外）：`D:/autostack/.wt/ag-007/{auto-ui,auto-ui-002,auto-lang,auto-web,auto-down}`；
计划证据 `D:/autostack/plan-artifacts/ag-examples/plan-007/`（runner/ 副本、logs、scratch）。
冻结构建命令（两 runner 各自独立 target，禁止共享或写上游）：

```
cd <consumer>/experimental/autographics-auto-driver
cargo build --locked --offline --bin autographics-authoring
# 生成器：cd <consumer>/experimental/autographics-node2d-pilot
cargo build --locked --offline --bin node2d-lower
```

## 2. 内容来源与输出布局（冻结）

`examples/g11-runtime-objects/2d/` 新增（旧三文件 main.at/main-alt.at/scene.agscene
逐字节保留为 001 历史输入，不再被新链消费）：

```
2d/src/                     # 作者源（真实内容，非旧文件换皮）；use 解析按
                            # 入口目录平铺（生成器实测：变体入口与共享模块
                            # 必须同目录，子目录解析不可用）
  main.at  main-alt.at      # 声明工程入口（唯一参数/合法规则差异）
  types.at resources.at     # enum + mesh2d/material2d symbol（原几何/颜色逐值）
  player.at coin.at hazard.at goal.at void_zone.at patrol.at
  main-triple.at main-stay.at main-bag2.at        # 受检作者源级变体
  main-geometry.at main-generation.at main-motion-probes.at   # （oracle 输入）
2d/generated/               # 固定 node2d-lower 产物（只读冻结数据，随内容提交）
  main/ main-alt/ main-triple/ main-stay/ main-bag2/
  main-geometry/ main-generation/ main-motion-probes/
  <world>/world.at scene.agscene identity.json closure/<modules>.at
2d/README-node2d.md         # 新链说明（操作/状态/拒绝/重开/身份）
```

准备命令（冻结；生成器身份由 §1 锁定，内容仓不实现 lowering）：

```
<node2d-lower> --profile g11-2d --entry <2d/src/main.at>   --out <2d/generated/main>
<node2d-lower> --profile g11-2d --entry <2d/src/main-alt.at> --out <2d/generated/main-alt>
# 变体同式，entry=<2d/src/<name>.at>，out=<2d/generated/<name>>
```

任何被用 src 模块、变体选择或生成器身份改变 ⇒ 旧 Ready 无效，精确重准备 + 重验收；
禁止手编 world/scene/identity、复制旧产物冒充再生、把 hash 检查当运行验收。

## 3. 子入口锁与回执 schema（冻结）

`example.json`（g11）`engine.lock` 保持 `engine-locks/auto-ui-002.json`（g11/3d 继承）；
`g11/2d` 子_entry 增加既已合法的 `variants` 字段承载新链声明（其他入口无此字段，行为不变）：

```json
"variants": {
  "engine_lock": "engine-locks/auto-ui-017.json",
  "acceptance_receipt": "acceptance-node2d.json",
  "default": "main",
  "choices": {
    "main":     {"scene": "2d/generated/main/scene.agscene",     "behavior": "2d/generated/main/world.at"},
    "main-alt": {"scene": "2d/generated/main-alt/scene.agscene", "behavior": "2d/generated/main-alt/world.at"}
  }
}
```

- `engine-locks/auto-ui-017.json`（新锁，schema `ag-examples.engine-lock/1`）：engine.commit=
  9a8a5be、sdk_pin/sdk_files=7b987ca8/681、workspace_locks 绑 driver 图 lock blob；
  `generator` 组：binary=node2d-lower、sha256=§1 值、build 命令、语言依赖
  auto-lang/auto-web/auto-down 三 commit；runner.sha256=§1 值；identity 组绑 017 归档
  合同/Spec sha 与 8 世界输出身份；`engine_path_policy` 沿旧文案。
- `previews/g11-runtime-objects/acceptance.json` **逐字节保留**（2e692f3f…，含旧 2d 历史记
  录——仅历史，禁止作为新 2d Ready 证据；g11/3d ready 继续由它 + 002 锁证明）。
- `previews/g11-runtime-objects/acceptance-node2d.json`（新，schema `ag-examples.acceptance/1`）：
  engine_runner_sha256=017 runner、subentries 只含 `g11/2d`：passed、oracles[]
  （51 保留名 + 单列新增负控名，全部 passed=true、runner_sha256=017）、sources={}
  （src 全部被用模块 + variants 六入口 + generated 八世界全部产物 + example.json +
  README-node2d.md 的 example-relative sha256——任一漂移 Ready 失效）。
- validate/launch/report/catalog/package 对 g11/2d 一律选 017 锁 + node2d 回执，对
  g11/3d 一律选 002 锁 + 旧回执；拒绝：错 runner（双向）、缺锁、旧回执冒充新 Ready、
  partial/空 oracle、0 selected、重复/缺失变体、变体指向未声明输出。

## 4. 公开启动与变体（冻结）

```
python tools/gallery.py launch g11/2d --engine <017-runner> [--frames N] [--report P] [--variant main-alt]
```

- 只组装 `--open <choice.scene>`、`--behavior <choice.behavior>`、`--behavior-api triggers2d`；
  用户显式 Run。`--variant` 只接受 choices 中声明的键，默认 `main`；**不得**再把变体串当
  scene 路径（旧缺陷在 g11/2d 修复，其它入口的 --variant 语义不顺手改写）。
- 非 interactive `--frames N --report P` 判定（新旧链同语义，实测两次）：`error == null`
  且 `runner_sha256` == 该子入口锁 pin 且 `frames` == N；probe 字段/passed 属验收侧，
  公开 launch 不要求 passed=true（两 runner 无 probe 时均为 false）。
- scene 工程布局：scene.agscene 绑 world sha，启动前须存在
  `<scene目录>/scripts/<world_sha>.at`（=world.at；gallery.py 为用户物化，不入库不改产物）。
- `--inspect` 仅作离线重开/搬迁冒烟，非内容 oracle。

## 5. 原 51 项逐项映射（owner：checks/g11_node2d/gallery_runtime.rs，T-05 实测关闭）

保留 ID `G11-2D-01..51` 与 oracle 名逐字等于 baseline §2；"新链状态"列全部由本表替换
为实际入口。观察位适配只允许：模板数字 id（3/4/5）→ identity.json/scene 具名模板映射
（amber/azure/rose 按声明序），pair 数字（0..5）→ 具名触发（coin_amber/coin_azure/
coin_rose/hazard/goal/void_zone 按声明序）；几何/输入/阈值/计费语义零改动。

| 原 oracle | 新实际入口 | 观测与独立 oracle |
|---|---|---|
| 01 import_two_templates / 02 three_distinct_item_templates | generated/main 静态 | scene 模板行 8、三物品异 mesh/异色/异位（identity+scene 双源核对，id 走映射） |
| 03 start_without_fault | generated/main | init 段零 fault；camera bounds (0,-4,30,12) view 12x8 |
| 04 tick0_six_pairs_bound / 05 tick0_six_instances / 06 tick0_template_ids | generated/main | tick0 六对绑定、六实例存活；物品三模板 = amber/azure/rose 映射行 |
| 07 tick0_first_generation | generated/main | 首代 handle；46-49 由 generation 变体 + engine-fact 探针承接 |
| 08 walk_collects_three_and_wins | generated/main | 右行 (held Right) 有序收集→goal→Won；位置 f32 步进对照原轨迹容差 |
| 09 three_items_destroyed / 10 three_distinct_ids_each_once | generated/main | despawn 真销毁 + 每具名物品恰一次；instance id 三异 |
| 11 collections_are_ordered_ticks | generated/main | 收集落在三个不同 tick 且按 x 序 8<10<12 |
| 12 destroyed_items_never_emit_stay_or_exit | generated/main | 销毁后该 pair 无 stay/exit 事件 |
| 13 hazard_never_touched_on_the_walk_line | generated/main | main 基线 2.4 巡逻全程不触发（独立 closest-point 几何 oracle） |
| 14 win_alone_restarts_nothing / 15 no_fault_after_the_win | generated/main | Won 后无 Enter 无重开、零 fault |
| 16 windowless_png_two | generated/main GPU | Won 后无窗 capture：尺寸/字节稳定 + 与 Won 前差异可观测 |
| 17 won_state_freezes_motion / 18 won_enter_opens_new_round | generated/main | Won 后输入不动角色；新鲜 Enter→accepted 新 Run |
| 19 goal_entered_without_three / 20 goal_requires_three / 21 bag2_goal_enter_does_not_open_a_round | generated/main-bag2（rose 缺席） | goal enter ≥1 永不 Won；exit 计数；Enter 不开新局 |
| 22 alt_fails_at_hazard / 23 alt_trajectory_differs / 24 failed_state_freezes_motion | generated/main-alt | speed2.6/基线0.9/dir0 0.08；hazard x≈9 带内失败；轨迹≠main；Failed 冻结 |
| 25 restart_new_run_tick0 / 26 restart_rebirths / 27 restart_restores_initial_state / 28 restart_admits_empty_tick0 | generated/main-alt | 新 Run：tick0 空事件、三物品重生同位、计数 0、角色/相机复原 |
| 29 old_run_events_not_replayed / 30 held_enter_no_double_restart | generated/main-alt | 旧 Run 事件不串局；held 不连开 |
| 31 void_zone_fails_out_of_bounds / 32 out_of_bounds_freezes_motion | generated/main | 左行 x<-1+区带进入 → Failed；冻结 |
| 33 paused_dispatch_no_motion / 34 single_step_one_tick / 35 stop_restores_document | generated/main-triple | Pause 无运动；单 Step 恰一 tick；Stop 恢复 Prepared 文档相等 |
| 36 single_step_produces_the_geometry_result | generated/main-triple | 单 Step 后几何结果 = 三同位物品 enter×3 |
| 37 same_tick_three_engine_block / 38 same_tick_three_counted_once_each | generated/main-triple | 单 Step 引擎发布 3 enter（块观测）；下一静止 tick 脚本读 3、计 3、销毁 3（引擎块 ≠ 脚本消费，两者分别观测） |
| 39 stay_not_recounted_one_enter / 40 stay_cannot_be_counted_as_enter | generated/main-stay | pair 恰 1 enter + ≥5 stay；活体保持；goal 进入不重开 |
| 41 geometry_variant_admits / 42 circle_corner_outside_does_not_trigger / 43 circle_tangent_hits / 44 aabb_and_circle_are_distinguishable | generated/main-geometry | AABB@角(2.9,1.4) 进、circle@角不进、circle@切(2.9,1.0) 进；静态 dir0=0；独立 closest-point oracle |
| 45 hidden_instance_still_triggers | engine-fact 探针（pinned SDK 事实，raw Auto，非作者链） | spawn+visible(0) 后 enter 照发 |
| 46 old_generation_never_auto_reattaches / 47 explicit_rebind_enters_new_generation / 48 same_slot_new_generation_identity | generated/main-generation | t==3 despawn、t==4 同 slot 重生重绑；enter tick ∈{1,≥4}；gen2 观测 |
| 49 stale_handle_operation_is_rejected | engine-fact 探针（同 45） | 旧代 handle 操作 fault 33 |
| 50 same_tick_both_moved_enters_on_final_positions / 51 previous_position_not_used | generated/main-motion-probes | 对走组件同 tick 双移 → enter 于终位；away 组件永不 enter |

`with_app_start`/`substituted` 旧机制全部退役：八世界全部为声明源 → 固定生成器 → 真链。
engine-fact 探针（45/49）为 017 已证 SDK 事实的独立复观测，计负控单列，不抵扣 51。

## 6. 玩法等价与预算（不变，重验于 T-05）

原 001 合同 §5 全部语义冻结继续有效：首次 enter 每物品 +1 且真销毁、stay/exit 不计、
未齐 goal 不赢、危险/越界失败、Won/Failed 冻结、新鲜 Enter 经 accepted 开新 Run、
held 不链式重开、隐藏仍触发、销毁撤销资格。预算：32 credits/callback、8 slots/8 pairs、
移动 tick 恰 1 事件读、静止 ≤3、N 产生/N+1 读取、第 33 计费调用=fault 10（sticky）、
移动收集 tick 恰 32、静止三收集 14（017 §3 实测值，T-05 在新内容链复测）。
旧事件 tick 不写危险图形位置但巡逻状态照常推进（生成器编排，作者不可改）。
新链不改任何旧 oracle 的含义与严格性；"为了可读性"的语义放松一律拒绝。

## 7. 共享触面与净增（冻结）

- 本计划不新增逻辑项/必需子入口：G11 仍 1 项两入口，Gallery 净增 0
  （T-01 快照 = 12 逻辑项/21 入口；AG006 若先交付 22 项，以实际 diff 重核短窗）。
- 保留逐字节：`previews/g11-runtime-objects/acceptance.json`、
  `engine-locks/auto-ui-002.json`、`examples/g11-runtime-objects/3d/{main,main-alt,scene}`、
  `examples/g11-runtime-objects/2d/{main.at,main-alt.at,scene.agscene}`（001 历史）、
  `engine-lock.json`、其余 example 元数据/锁。
- `tools/gallery.py` 只做 g11-node2d 路由的最小扩展（§3/§4）；`tools/verify_g11.py`、
  `checks/g11/*` 不改（旧链原样保留可用）；`tools/verify_packages.py` g11 分支增加
  node2d runner 路由；`tests/test_gallery.py` 仅 g11 相关受影响 case 适配 + 新
  `tests/test_g11_node2d.py`。
- catalog：g11 行/子入口不增不减；标题更新注明 2d 已迁 Node（信息性）。

## 8. 单项离线包与恢复（冻结）

`python tools/gallery.py package g11 --output <zip>` 单包（双锁）：新 2d src 全部 +
generated 八世界全部 + README-node2d + 原 3d 三源 + example.json + README + 两把锁
（002 逐字节 + 017 新锁）+ acceptance.json（旧）+ acceptance-node2d.json + 所需
tools（gallery.py、verify_g11.py、verify_g11_node2d.py、verify_packages.py、
verify_g11_node2d_packages.py）+ tests/test_gallery.py、tests/test_g11_node2d.py +
checks/g11/、checks/g11_node2d/ + 过滤 catalog + manifest（既有 schema，逐文件
bytes/sha，无重复/逃逸/链接；外部资源 0）。

- A→B：解包 A → `validate --all` PASS → 新 2d main/alt 真公开 Run/GPU（物理化
  scripts/<sha>.at 由工具完成）→ 移至不同路径 B → 同样可运行；B 不读源仓/target/
  网络/系统资产。
- 旧 3d：包内逐 scene `--inspect` 重开冒烟（runner 身份按 §10 裁决执行：原 runner
  在位则用原身份；否则具名重建身份，验收记录不冒称）。
- 坏件负控（逐一拒绝后精确恢复再 Run）：src 模块缺/改一字节、generated 任一文件缺/
  改、identity 漂移、任一锁坏、错 runner（017 runner 于 3d、002 重建于 2d 均拒）、
  manifest 缺项/重复。
- 冷再生：仅 closure/ 目录 + 固定生成器于独立根再生 == 冻结产物（逐字节）。

## 9. 验证命令（冻结）

```
python tools/verify_g11_node2d.py --engine-root <ag-007>/auto-ui/experimental \
  --generator <fixed node2d-lower> --runner <fixed 017 runner> \
  --examples-root <root> --out <own-dir> --controls
# 同入口 --check-only 必须核完整 oracle 集合/身份/源，不仅比较 sources
python -m unittest discover -s tests -p test_g11_node2d.py
python -m unittest discover -s tests -p test_gallery.py   # 受影响 case
python tools/verify_g11_node2d_packages.py --engine <017-runner> \
  --engine-legacy <002 runner（身份按 §10 裁决）> --generator <fixed tool> --out <own-dir>
python tools/verify_packages.py --only g11 --engine-g11 <002 runner> \
  --engine-g11-node2d <017-runner> ...
```

限时沿旧：构建 3600s、验收 cargo test 1800s、launch 默认 120s、无窗 capture 每维
≤120s、settle ≤31s；GPU/重型门机器单实例、OS 抢焦点自动化暂停。

## 10. 已声明边界与待裁决

- D-02 负报告如 §1：原 002 runner 不可得、重建不同哈希。影响面仅
  "旧 3d 在其旧 runner 下 inspect"（V-05 一子项）与 AC-01 的可用性陈述；3D 25 项
  主证据走保持复用。**待用户裁决**：(a) 接受具名重建 runner 承担包内 3D inspect
  （验收记录写明重建身份）；(b) 用户提供/恢复原二进制（校验 d01085ff 后原身份执行）；
  (c) 该子项明示豁免。裁决前本计划照常推进不受阻项。
- 仅 windows-x64 native 实测；其他平台未测。旧 2d 三文件成为历史输入后，不再有
  任何新链消费路径；README 与 source_of_truth 注明 001 历史/007 现行归属。
