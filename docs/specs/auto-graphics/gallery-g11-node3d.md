# Gallery G11/3d 三维具名引用与局部组件作者形式（ag-examples PLAN-013）

Status: delivered by ag-examples PLAN-013 r2（交付提交 b48b304，master ff-only；
归档收据见 docs/plans/archived/013-autographics-gallery-g11-3d-node-migration.md。只描述实际交付并在本仓验证的内容消费，不声称任何未实现
的引擎能力；引擎侧能力定义见 auto-ui 仓 `node3d-symbolic-component-bindings`
Spec（交付 804d7303，Spec sha 6ed0bf07…；独立上下文 final review 证据
2026-11-02 补录，auto-ui c29e84cf），本仓是其固定内容消费者。）

## 0. 范围

唯一迁移既有入口 `g11/3d`：活源改为普通 Auto 模块作者形式（components-3d-
bindings profile）。作者维护 `3d/src/*.at`（node/view-3d/object3d、局部
model、`on Life.Tick`/`on .Msg`、具名 `use` 模块、Slot/Template/Pair/Actor
具名引用），`3d/generated/<stem>/`（scene/6 + identity.json + world.at +
closure/ + assets/）只由锁定的 `node2d-lower --profile components-3d-bindings`
产物再生成（entry 文件词干决定 closure 入口模块名与 document_id 后缀
`plan030-components-3d-bindings-<stem>`）。历史文件 `3d/scene.agscene`、
`3d/main.at`、`3d/main-alt.at`（PLAN-001 链）按字节保留为历史并受
tests/test_g11_node3d.py 哈希钉死，不再是活入口源。`g11/2d` 继续固定
auto-ui/PLAN-017 链不变（src/generated/锁/回执逐字保持，101 源哈希经冻结
收据在每次 `gallery validate --all` 重验），不整项升级；其他入口不跟升；
metadata 活源计数 16/22 → 17/22 按 src/generated 实际逐入口计（merge 落位
时随导航重算，不预加未交付项）。

`g11/3d` 消费 `engine-locks/auto-ui-030.json`：engine commit/delivery
804d7303、SDK 7b987ca8/681 文件/17 包（--verify-only 门）、依赖 auto-lang
835816fa3、rustc 1.98.0 88d9e12ae；generator node2d-lower（030 构建，
sha256 05ab69b8…，--profile components-3d-bindings）、runner
autographics-authoring（SDK 构建，sha256 afa154ee…）。identity = commits +
rustc 而非 PE 字节（023 sha256_note 口径）。030 独立上下文 final review
证据（2026-11-02 用户授权补录，独立 reviewer 绑定交付 revision 804d7303：
range-diff 两行全等、canonical 三点字节等、verify --controls 32 checks
复跑 PASS、gates 5/5、flow 8/8）是本消费的前置门；同实现会话重建审查
（030 原始记录）不作为独立 final。

## 1. 作者组织（八状态节点、三同定义 Coin、显式根调度）

恰八个有状态 Node：root（Main）+ Player + 三个同定义 Coin + Hazard +
Goal + VoidTrap；纯 Ground 与六个模板（object3d）不占状态槽、无 model/on。
每个 Coin 以同一 node 定义实例化三次，各自绑定具名
slot/template/pair/target(ActorRef3D)/on_collected 与原出生坐标
（plain 参数），实例句柄与一次性收集状态是局部 model 字段；逻辑状态 Node
无额外可见叶。Hazard 持 hy/hdir 局部巡逻状态；Goal/Void 持自身触发规则；
root 持 bag/result/moved 关卡状态。作者代码零数字 slot/pair/scene ID、
零自制 generator/roles 常量、零按生成顺序猜句柄；引用解析由 030 公共
symbol/typed 参数承担（`spawn(.slot, .template, x, y, z)`、
`bind(.pair, .target.body, aabb|sphere, r, .h)`）。

池声明序 = 运行 id 序：`objects3d { item_a, item_b, item_c, saw, beacon,
voidz }`、`triggers { shard_a, shard_b, shard_c, hazard, goal, voidp }`
（= 原 pair 0..5）、模板 `ShardA, ShardB, ShardC, Saw, Beacon, VoidZone`
（原模板 3..8 经命名映射观测）。三模板 scale 0.5/0.6/0.7、cylinder/mob
默认材质 (0.9, 0.3, 0.2, 1.0)、模板停放在 x=-30 且隐藏不进 solid——生成
scene 行与原 `3d/scene.agscene` 八行逐值相等（kind/translation/scale/
rgba/visible）。

root `Life.Tick` 是显式作者调度，逐字保留原 `app_update` 时序：
`.moved=0` → `result==0 时 hero.Move(dt)`（真走回报 `.Moved`，n 消费者
据此走 1-or-3 阶梯）→ `event.next()`：n==1 按具名 pair 分派
（.moved==0 时最多三读）／n==0 才 `hz.Commit()` 提交 Saw 位置 →
`hz.Advance()` 每 tick 推进 hy/hdir（折返 ±0.05 @ base±0.2）→
终局（result!=0）才读新鲜 `input.pressed(Restart)` 并 `round.request()`。
Player 无 Life.Tick（仅 `.Move` msg，防根/子双推进）；便捷 phase 绑定
（moved_report 等）调用 getter 仍真实计费。冻结 Node 局部状态寿命到
Run 结束；despawn 的是运行对象，fresh Run 重置状态/引用，过期句柄操作
被运行时具名拒绝。

## 2. 原 25 项 oracle 逐名保持

原 checks/g11/gallery_runtime.rs 的 25 项 G11/3d 义务逐名迁到新链
（`tools/verify_g11_node3d.py` 物化 `checks/g11_node3d/gallery_runtime.rs`
适配器，经 Storage::load_project + start_selected_play 真 Auto/Host/GPU
单实例执行，回执 `previews/g11-runtime-objects/acceptance-node3d.json`）：

import_three_templates、three_distinct_shard_templates、
start_without_fault、tick0_six_pairs_bound、tick0_six_instances、
orbit_camera_from_source、walk_collects_three_and_wins、
three_distinct_ids_each_once、windowless_png_three、alt_fails_at_hazard、
failed_state_freezes_motion、restart_new_run_tick0、restart_rebirths_items、
orbit_changes_pixels、camera_relative_walk_rotates_world_direction、
camera_relative_walk_reaches_the_void_zone、
sphere_corner_outside_does_not_trigger、sphere_tangent_hits、
aabb_and_sphere_are_distinguishable、same_tick_three_engine_block、
same_tick_three_counted_once_each、old_generation_never_auto_reattaches、
explicit_rebind_enters_new_generation、same_slot_new_generation_identity、
stale_handle_operation_is_rejected。

变体覆盖：main/main-alt 为公开声明选择（registry 逐常量钉死）；专项
`main-triple`（三件同 tick 引擎阻挡+逐件一次）、`main-geometry`
（corner aabb/sphere 与 tangent sphere 区分）、`main-oldgen`（同槽重生
新代不自动绑/显式重绑/新代身份）以作者入口表达并从真实生成源验证；
`src-negative/stale/` 是永久负控夹具（仅源、非 Ready 入口，生成成功、
运行时具名拒绝 code=33）。每条额外回执 oracle 必须是 `neg_*` 具名负控
或补充 V-S 行：neg_despawned_shard_no_stay_exit、
neg_fault10_33rd_credit、neg_lifecycle_20round_flat_mesh_stop_document。

工具负控（--controls）与双维包负控：五个 Ready 变体从提交源逐字节再生
（identity.json 模 provenance.product 逐字段相等）、注释独占编辑不漏入
产品（world/scene 字节不变、模块哈希移动）、语义编辑（speed 2.0→2.1）
移动产品、closure-only A→B 逐字节再生、stale 负控生成；包内坏件六面
（3d src/world/closure/3d 收据/2d src/030 锁 pin）具名拒绝→精确修复→
同入口再 Run。

## 3. 原额与来源

全 Node 共享 32 credits/callback（引擎冻结面，030 已证）；内容产品上
第 33 计费实测 fault code=10（双 move 变异）；33 lifecycle 写 37、槽域
31、tick0 请求 41 沿 030 冻结链收据（同一运行时零改动继承）。电池全部
分支（主/alt 行走、收集、终点、失败、重开、几何、oldgen、无事件巡逻
提交、1-or-3 阶梯）实跑无预算故障即逐分支 32 内的实测证明。20 轮暖
mesh 账平坦 + Stop 恢复编辑文档逐字节。原 8 状态 Node/8 slot/8 pair/
120+8=128/512 潜在 mesh/代次不回绕等包络沿 030 冻结 SoA/identity 形状
钉死，不因模块拆分另给池。

## 4. 验证与双维完整包

`python tools/verify_g11_node3d.py --engine <runner> --generator
<node2d-lower> --engine-root <pinned auto-ui experimental> [--controls]
[--check-only]`：身份门（runner/generator 字节须与 030 锁和 registry 钉
一致）→ 物化独立 cargo workspace（依赖钉定的
experimental/autographics-auto-driver，引擎源零改动）→ 单线程真链电池
→ 收据（schema ag-examples.acceptance/1，fact-only，绑定
`3d/README-node3d.md` + 3d/src/** + 3d/generated/** 逐文件 sha256 与
example.json）→ 20 轮 public-CLI lifecycle。

完整双维 G11 包（`gallery.py package --id g11` +
`tools/verify_g11_node3d_packages.py`）：二维全部原作者/生成物/八世界与
固定 017 锁/回执 + 三维新主 alt/专项作者夹具/030 锁/收据/适配器/单元
测试/tools 全量随包；A→B 迁移（manifest digest、双链收据同跑重验的
validate --all ×2、完整 GPU 电池 A+B、closure-only 再生、双变体公开
launch、坏件拒绝+精确修复）。named reuse（D-03 口径，不降
fingerprint-only）：历史 002-runner inspect 阶段不重跑（精确 002/017
runner 工具随各自计划清树不在盘、exact 锁重建钉被禁止）；2D 链的持续
有效性由冻结收据逐源重验与包内 2d 源篡改拒绝实测承担。
