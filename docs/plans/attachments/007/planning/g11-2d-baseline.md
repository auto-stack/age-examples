# G11/2d 新语法迁移：原验收与素材基线

2026-10-31，只读规划快照；ag-examples HEAD `7c68128f7dd9f6b3c5d8e3b1ad8e10684c09d0ba`。
本文件为 [PLAN-007](../../../007-autographics-gallery-g11-2d-node-migration.md) 的规划输入，
也是 [auto-ui/017](../../../../../../auto-ui/docs/plans/017-autographics-g11-2d-node-authoring.md) 的只读验收来源。
本轮没有执行下列验收；原回执中的 passed 是历史证明，不能转记为新源码已通过。

## 1. 当前玩法与素材

原固定引擎 delivery `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e`，SDK pin
`7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467`（681 文件）；固定 runner SHA256
`d01085fff460ae89ec33f9bc4f21928003b044400fcbd9d1c4e6ecffa7dc2435`。
原 G11 验收 2D 51 项 + 3D 25 项 = 76 项。旧 runner 的实际文件可用性留 T-01 核验，
不能以历史哈希存在代替当前二进制可用，也不能把不同哈希重建物称为原 runner。

资源均为程序化几何/颜色，无外部 PNG/GLB/声音/字体，外部资产和新增许可证文件为 0。
作者资源 symbol 仍应给出这些真实几何与颜色；模板停车点是生成细节，不能误当玩法位置。

| 用途 | 实际几何/尺寸 | 初始或运行位置 | RGBA |
|---|---|---|---|
| 角色 | quad 0.8×1 | (2,1)，app_start 再写角色 y=0.5 的语义按旧源码核 | (0.9,0.5,0.25,1) |
| 地面 | quad 40×1 | (15,-0.6) | (0.55,0.62,0.7,1) |
| ItemA | circle 0.6 | (8,1) | (0.95,0.8,0.2,1) |
| ItemB | quad 0.7×0.7 | (10,1) | (0.2,0.8,0.9,1) |
| ItemC | circle 0.9 | (12,1) | (0.9,0.35,0.85,1) |
| Hazard | circle 0.7，独立触发半径0.5 | x=9；main基线2.4、alt基线0.9 | (0.9,0.2,0.2,1) |
| Goal | quad 0.5×1.2 | (16,1) | (0.3,0.9,0.5,1) |
| VoidZone | quad 2×3 | (-1,1) | (0.1,0.1,0.12,1) |

旧文档标题/截图不能覆盖实际几何和API。原 `ag_set_local(0,1,0.5)` 的角色分量语义、
相机设置与巡逻反向公式须由 T-02 逐源固定，不能仅从简化说明的“(2,1)”推导精确轨迹。
main速度2.0、alt2.6；main巡逻增量0.05、alt初值0.08，旧代码越上下界后的反向赋值仍为±0.05，
不得误将alt所有后续半周期改成±0.08。相机bounds(-4,0)..(30,12)、view12×8。

三Coin同一定义但不同引用/key，关卡Auto维护计数/状态和一次销毁；危险、goal、void分别路由父事件。
保留32 credits/callback、8 slots/8 pairs、N产生/N+1读取、移动最多1条/静止最多3条。
旧事件tick不写危险图形位置，但Auto巡逻状态继续推进。Enter是新鲜按下沿，胜败后经accepted请求
开启新Run；不是新增任意key子树重建。主/alt、静止三件、几何/代次等辅助输入仍走真实新源码链。

## 2. 原51项逐项承接

下列名字逐字取自原提交的 acceptance.json。007 T-02 为每一行补充真实新入口/输入/断言位置；
当前“未执行”不是推迟或删除。只允许等价适配源码变量名/生成ID的观察位置，不改变对应不变量。
017引擎夹具须证明这些能力，007再以实际内容独立重验。新增 negative controls 单列，不抵扣原51项。

| 保留ID | 原 oracle 名 | 新链状态/关闭owner |
|---|---|---|
| G11-2D-01 | `import_two_templates` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-02 | `three_distinct_item_templates` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-03 | `start_without_fault` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-04 | `tick0_six_pairs_bound` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-05 | `tick0_six_instances` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-06 | `tick0_template_ids` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-07 | `tick0_first_generation` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-08 | `walk_collects_three_and_wins` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-09 | `three_items_destroyed` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-10 | `three_distinct_ids_each_once` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-11 | `collections_are_ordered_ticks` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-12 | `destroyed_items_never_emit_stay_or_exit` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-13 | `hazard_never_touched_on_the_walk_line` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-14 | `win_alone_restarts_nothing` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-15 | `no_fault_after_the_win` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-16 | `windowless_png_two` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-17 | `won_state_freezes_motion` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-18 | `won_enter_opens_new_round` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-19 | `goal_entered_without_three` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-20 | `goal_requires_three` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-21 | `bag2_goal_enter_does_not_open_a_round` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-22 | `alt_fails_at_hazard` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-23 | `alt_trajectory_differs` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-24 | `failed_state_freezes_motion` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-25 | `restart_new_run_tick0` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-26 | `restart_rebirths_items` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-27 | `restart_restores_initial_state` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-28 | `restart_admits_empty_tick0` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-29 | `old_run_events_not_replayed` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-30 | `held_enter_no_double_restart` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-31 | `void_zone_fails_out_of_bounds` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-32 | `out_of_bounds_freezes_motion` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-33 | `paused_dispatch_no_motion` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-34 | `single_step_one_tick` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-35 | `stop_restores_document` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-36 | `single_step_produces_the_geometry_result` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-37 | `same_tick_three_engine_block` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-38 | `same_tick_three_counted_once_each` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-39 | `stay_not_recounted_one_enter` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-40 | `stay_cannot_be_counted_as_enter` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-41 | `geometry_variant_admits` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-42 | `circle_corner_outside_does_not_trigger` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-43 | `circle_tangent_hits` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-44 | `aabb_and_circle_are_distinguishable` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-45 | `hidden_instance_still_triggers` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-46 | `old_generation_never_auto_reattaches` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-47 | `explicit_rebind_enters_new_generation` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-48 | `same_slot_new_generation_identity` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-49 | `stale_handle_operation_is_rejected` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-50 | `same_tick_both_moved_enters_on_final_positions` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |
| G11-2D-51 | `previous_position_not_used` | 未执行；017 T-02映射/能力验证，007 T-02映射、T-05实际内容关闭 |

3D 的原25项只可在其源码/002锁/原回执逐字节保持且相关工具消费路径适用性核实后复用；
对共享启动/验证/包路径的修改仍需相应测试，不能把历史25项重标成新运行结果。

## 3. 原始来源 SHA256（raw 字节）

| 相对 ag-examples 路径 | SHA256 |
|---|---|
| `examples/g11-runtime-objects/2d/main.at` | `a1b4c80ecb2043a8fbc71a4b7ddb715be90cd0bc168601f46f9f944b25f4ca11` |
| `examples/g11-runtime-objects/2d/main-alt.at` | `947b1e0dd7ff1df3985c526d52ca4082a5c7fa15fdfc66acb4a1f207c02d115a` |
| `examples/g11-runtime-objects/2d/scene.agscene` | `4968e39846f5869bc277e6e1c0f5069b1132733a265a1b1ada3cb0ff7edc5daf` |
| `examples/g11-runtime-objects/3d/main.at` | `83a210e0802255db93fed64e4b966c690153297a4bdffd5b65520b73df52f75d` |
| `examples/g11-runtime-objects/3d/main-alt.at` | `e5ea5c4cec89554028bfca677b71b06ed246ccfc561c8c3a1adfacfed1f3abc3` |
| `examples/g11-runtime-objects/3d/scene.agscene` | `a397079839ffc5d621be30d0a8d7c2a685d82e94fa2943340ad87242b02776fa` |
| `engine-locks/auto-ui-002.json` | `99d92326a01594270d79b91da927df966bd67afa006a63cfc22dddf05c7591c6` |
| `previews/g11-runtime-objects/acceptance.json` | `2e692f3faaaf2491a97827a0bbe19d5d5f02eb805a698db3aa0259192817c272` |
| `checks/g11/gallery_runtime.rs` | `fae22bd4cdc2e3071e7c35004d75b4976b8a5bc158715be7b914993fecc9f90f` |
| `tools/gallery.py` | `1925e991fe0224e524910234dff4f5586bcf1fd07970c241f73092c4d6a7d882` |
| `tools/verify_g11.py` | `0e2351c6ff88652aa0d0687fd64d91e40d673277b32a45f38f5210a994c360c3` |
| `tools/verify_packages.py` | `95b27774c3c33ef47fd4d0a9d592fe112413baf6c7d19e41979411ec9cd51ae5` |
| `tests/test_gallery.py` | `d8c5e5826c981d8b5f2b6e3123ee67f24f543537d57d5e43b787c2deab10ed8c` |
| `catalog/index.json` | `47889e439a812e31586966d8fc2e26dba5d789d2b7a4366b279dc1fda9580126` |

## 4. 与已讨论目标草图的差别

目标草图说明 Node 方向，不是本次新增需求：其集合API、App/key局部重建、潜在HUD、
消除预算调度技巧的最终设想均不借本次迁移加入原001验收。017先以有限已有语言数据结构、
原事件读取节奏和accepted新Run保持兼容；未来优化另行证明，不默许漏验收或抬额度。

## 5. 源码与工具的已知差距

016 的 scene 模板表、actor引用/首handler接线与单事件消费仍有冻结特例；017补齐后，
007只消费交付工具，不复制这些实现。现Gallery按example级选锁、package只带单锁、
acceptance根只有一个runner；新2d需子入口覆盖和独立回执，旧3d/002保持。
`cmd_launch --variant`当前当作scene路径；007的新2d必须显式main/alt源码与输出映射，
不能传入main-alt.at后让场景loader误读Auto。原工具的其它variant用法不顺手改写。

本文件的清单/hash/几何来自只读核对；不构成新代码的编译、运行或独立复审证据。
