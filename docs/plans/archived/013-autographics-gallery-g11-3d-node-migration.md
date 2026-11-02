---
plan_id: PLAN-013
status: archived
feature_name: AutoGraphics Gallery G11三维具名组件作者迁移
author: [Codex]
created_at: 2026-11-02
updated_at: 2026-11-02
plan_revision: 2
current_step: 6
total_steps: 10
depends_on: [auto-ui/PLAN-028, auto-ui/PLAN-030, ag-examples/PLAN-007]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-g11-node3d.md]
touched_goals: [GOAL-008]
affects: [g11-3d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-013：G11/3d迁入具名引用与局部组件作者形式

## 0. 变更摘要

仅迁移g11/3d一个既有入口：普通use、node/model/view-3d/msg/on/Life、030具名slot/template/pair/Actor引用和普通局部逻辑组件，保主alt/专项源变体、原三件收集/危险/终点/相机越界/冻结/重开、25项旧oracle和完整G11双维包。净增0。

[共同设计](../../../auto-ui/docs/design/autographics/node3d-symbolic-bindings-and-g11-migration.md)与[三线新路线](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)。drafting r2、0/10，暂不实施。028已交付；030已落主804d7303，但final记录明确同实现会话重建、非独立会话，独立复审证据尚缺。T-01原件/25映射/包与来源准备可与UI032/G2-001并行；T-02完整迁移必须先核030实际交付及补齐不同上下文、绑定交付的独立review，不拿028数字pair夹具或030归档状态代门。本轮不建树/源码/探针/资产、不构建/跑GPU/OS自动化、不创建agent。

## 1. 目标

1. Player持运动，三同定义Coin各持句柄/一次收集状态，Hazard持巡逻，根持关卡计数/结果和显式调度；普通use复用纯模板/组件/helper，不根全量model或Player包办所有玩法。
2. 作者不写数字slot/pair/scene ID，不抄roles索引或自制字符串拼接绑定；引用由030公共symbol/typed参数解析，三模板原Mob缩放/材质保持。
3. 原G11/3d25项与主alt/几何/三件同tick/重绑旧代全部走新源链，新增局部状态/receiver/改名重排/完整预算反例，不减验收。
4. 保G11/2d固定017的原源/八世界变体/锁/回执及适用旧验收；完整单项G11包两维真Run、A→B/保存重开/仅闭包再生/坏件恢复。

非目标：引擎/SDK实现修改、G11/2d升级到新引擎或重开007、G07/G08或其他项迁移、改玩法/模型/公式/预算、声音/HUD/新物理、多角色/动态Node拓扑/跨场景、3D查询/纹理动画/编辑器教程、ACE/AOT/ECS/跨端、完整M2交付。object3d纯模板不称带model/on，逻辑组件与对象寿命分开。

## 2. 架构方案

普通模块/局部逻辑Node＋纯视觉模板→固定030公开名义引用/参数/020 receiver→真实生成Auto/scene/identity/closure→Gallery按子入口source-build/prepare/launch→既有Triggers3V1/Host/GPU。业务/有限事件读取与巡逻提交由作者明确组织，不用内容侧编译器/Rust脚本或引擎自动Idle。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-013/ag-examples，codex/plan-013-dev；本轮未创建。引擎/语言/SDK消费树固定只读，target/报告独占。AG012已实际交付05f1b498并归档清理，原三入口/24项保持、固定027；不改其内容或消费锁。与UI032/G2-001无功能前置，各自独立权威树/target/scope，registry/gallery.py/packager仍按实际owner短窗串行，GPU/窗口/音频重型门机器单实例。

## 3. 技术栈

已核examples/g11-runtime-objects/{example.json,3d/main.at,3d/main-alt.at,3d/scene.agscene,2d/src/,2d/generated/}、checks/g11/gallery_runtime.rs、tools/{verify_g11,verify_g11_node2d,gallery,gallery_node_authoring,verify_packages}.py（准确旧工具名T-01核实）；上游028 fixtures/components3d-events/{g11-main,g11-alt,g11-triple,g11-geometry,g11-oldgen,g11-stale,sensor}/与新030合同。

拟新增3d/src/组件/纯模板/helper/main/main-alt、generated/<variant>/、固定030锁/新acceptance、tools/verify_g11_node3d.py、checks/g11_node3d/gallery_runtime.rs、tests/test_g11_node3d.py及新作者专项正负源夹具（均新路径，T-02冻结实际布局/CLI）。不新造运行时/模型/decoder，不把临时探针或包放项目里。

## 4. 需求分析与背景调查

用户2026-11-02进一步批准2D引擎＋完整2D游戏＋Demo三线并行。r2将本计划作为Demo线复用，允许T-01独立准备、T-02保持完整迁移门；原25/所有AC与预算不减。本轮只合同/设计/导航，不实施或联系agent，不修订AG012归档合同/消费版本。

2026-11-02最新核验ag-examples dc1ee53；011交付f35236dc、012交付05f1b498e739eb5f6291f324191b2da94e5cc573，两者独立final/实际合入/Spec/归档清理齐。当前metadata活源16/22，剩六入口；旧13/22与14/22等回执保历史，按实际src/generated逐入口计，不把013未交付预加。

auto-ui当前030已实际落主804d7303，canonical node3d-symbolic-component-bindings.md SHA256 6ed0bf070de48c3fae4ff8c1687dca9d67c8645010aef5783e49ca14b3352e18；028仍固定ebac1cd、Spec SHAbe4d9c152871c70c19d3524237521f81e3cde0d3da956325e2bf7cf3119e540d。030归档记录明确reviewer为“实现会话内重建审查、非独立会话”，不能按导航“独立final”字样放行。本Plan不重开030归档、不擅自执行review，T-02前须有独立上下文/精确revision证据；周期批门另为due/user-pending，不报告已通过。完整新作者接线仍依赖030，不回退028常量0..5拼接。

权威：[G11内容原规则](../../../auto-lang/docs/specs/auto-graphics/gallery-runtime-objects.md)、[对象](../../../auto-lang/docs/specs/auto-graphics/runtime-objects.md)、[触发新局](../../../auto-lang/docs/specs/auto-graphics/runtime-triggers-and-rounds.md)、本仓[007二维消费](../specs/auto-graphics/gallery-g11-node2d.md)、[028](../../../auto-ui/docs/specs/auto-graphics/node3d-instances-triggers-and-rounds.md)、[030归档合同](../../../auto-ui/docs/plans/archived/030-autographics-node3d-symbolic-component-bindings.md)及[030 Spec](../../../auto-ui/docs/specs/auto-graphics/node3d-symbolic-component-bindings.md)。

原SHA256：checks/g11/gallery_runtime.rs=fae22bd4cdc2e3071e7c35004d75b4976b8a5bc158715be7b914993fecc9f90f；3d/main.at=83a210e0802255db93fed64e4b966c690153297a4bdffd5b65520b73df52f75d；main-alt.at=e5ea5c4cec89554028bfca677b71b06ed246ccfc561c8c3a1adfacfed1f3abc3；scene.agscene=a397079839ffc5d621be30d0a8d7c2a685d82e94fa2943340ad87242b02776fa。旧二维完整source/锁/回执与原全部诊断source变体T-01逐文件冻结。

2026-11-02用户`/goal 完成计划013`授权整链：work（含唯一树创建）→review→有界修复→merge，按本合同§5.1门与§8任务执行；不改变目标/AC/预算/仓集，T-02门与D-01保留。

## 5. 详细设计

### 5.1 进入与有界先证

T-01准备门：用户启动后核已交付028/007、原件/25映射、SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467/681内容锁、包和工具两图来源及实际owner，创建唯一树/材料scope并登记准备范围。不等UI032/G2-001；030独立review未齐仍可完成T-01准备，但不运行完整新组件迁移或计新链验收通过。

T-02硬门：核030实际delivery804d7303、canonical Spec/工具来源、冻结/清理记录，且补齐不同实现上下文的独立final，绑定reviewed revision与落主等价证明/必要定向门。当前缺的是独立证据，不能以同会话自检/归档/旧banner替代。历史SDK对象缺失只用受检固定副本，不换当前SDK或任意runner；缺必需来源停门。

门齐后T-02最多两种030已交付接法，八状态Node、主alt/全部专项源→生成/prepare→真实Auto/Host/GPU→完整包先证；冻结准确CLI/profile/typed端口/作者调度/原25映射/每分支费用/包路由。缺能力或超额带实际反例回规划，不在内容仓补引擎、少读事件或用截图替代。三线可并行准备，不意味着越过上游交付/独立review门。

### 5.2 作者组织与局部性

root布局、具名slot/pair池和关卡bag/result；Player局部运动；同定义Coin参数分别为Slot/Template/Pair/Actor与原出生坐标，持自身handle/collected和消息处理；Hazard持hy/hdir与提交；Goal/Void持自己的触发反应。纯Ground/模板不占有状态槽，一根+Player+三Coin+Hazard+Goal+Void在八状态节点包络内。object3d只定义静态视觉/scale，复用同一个原模型资源，不把模板误称可有model/on。

root通过030公开引用参数和020子msg/祖先emit组织业务，不知道引擎数字pair/slot/scene ID，不自制generator/roles常量或按生成顺序猜句柄。Coin销毁的是运行对象，固定Node局部状态寿命仍到Run结束；再次Collect不会对过期handle误写，fresh Run重置状态/引用。模板/参数只读、三实例状态/receiver隔离，两个父路径专项证明不串。

保原显式顺序：Playing时采一次Right、用camera.right_x/z按speed*dt移动，回报moved；有限读上一Tick事件（moving一条、idle最多三条），向具名Coin/危险/目标分派；首next==0才提交Saw当前位置，但hy/hdir每步仍按原规则推进；终局才读新鲜Restart请求round。不能根先Tick导致Player迟一拍/同Tick重复推进，不能Rust自动计分/Idle/隐含跳过巡逻。便捷phase绑定若调用getter须真实计费，未绑定phase不得免费或神秘丢弃。

### 5.3 原内容、模板与主alt

原八行视觉/物理关系保持：Character cylinder、Ground cylinder、三Mob模板、Saw/Beacon/Void cylinder；三Mob scale分别.5/.6/.7、固定材质[.9,.3,.2,1]，模板park隐藏且不进入solid。保编辑Character=(3,1,-3)而Start配置期y=.5，Ground(15,-1.1,-3)/scale(40,1,2)。六实例/六pair为三AABB物品、sphere半径.5的Saw、AABB终点/越界；物品x8/10/12、Saw x9、Beacon x16、Void z=-8，其他坐标/scale/yaw/pitch/visibility沿原文件逐值固定，不换圆柱或靠颜色区分三件。

main speed2、hy/hbase2.4、初始hdir.05；alt speed2.6、hy/hbase.9、初始hdir.08，越hbase±.2后的折返幅度仍原±.05。相机yaw0/distance8/pitch45/perspective，90°后同Right走-z，能到z<-6的Void。保只有集齐三件才胜、危险/越界失败、终局冻结、新鲜Enter产生accepted新Run/重生/旧局隔离，held不连开、Paused/Step不消费round，Stop原编辑Document恢复。

main/main-alt公开选择，geometry/triple/oldgen/stale等原专项必须用新作者入口表达并从真实生成源验；预期故障stale等放永久负控夹具，不作为Ready正常入口。原字符串注入Rust harness只作历史oracle输入，不当新作者源通过。旧G11/2d保持固定017的全部src/generated/八世界、主alt公开选择、锁/回执字节，不顺手改模板或身份。

### 5.4 原25项oracle（逐名全部承接）

`import_three_templates`、`three_distinct_shard_templates`、`start_without_fault`、`tick0_six_pairs_bound`、`tick0_six_instances`、`orbit_camera_from_source`、`walk_collects_three_and_wins`、`three_distinct_ids_each_once`、`windowless_png_three`、`alt_fails_at_hazard`、`failed_state_freezes_motion`、`restart_new_run_tick0`、`restart_rebirths_items`、`orbit_changes_pixels`、`camera_relative_walk_rotates_world_direction`、`camera_relative_walk_reaches_the_void_zone`、`sphere_corner_outside_does_not_trigger`、`sphere_tangent_hits`、`aabb_and_sphere_are_distinguishable`、`same_tick_three_engine_block`、`same_tick_three_counted_once_each`、`old_generation_never_auto_reattaches`、`explicit_rebind_enters_new_generation`、`same_slot_new_generation_identity`、`stale_handle_operation_is_rejected`。

按实际checks逐名冻结原阈值/轨迹/步数与条件，25不是全76；其余51属旧二维。新增局部Coin/双父receiver/具名引用改名重排/八状态/早目标/phase/预算/来源反例另列，不抵扣旧25。引用重排不承诺物理ID不变，按identity解到正确逻辑对象；pair池重排仍沿新注册顺序，不能用“重排等价”抹掉显式事件次序。

### 5.5 原额与来源/完整包

全Node共享32credits/callback，move26/held1/next1/pair1/despawn1=30只是原移动草算；phase/source/所有typed分派/参数/额外getter都实际计量。保原作者moving读一/idle最多三与n==0巡逻提交，不自动停输入/少投递凑预算。无事件/单收集/三静止件/未齐终点/胜败/Restart/原alt逐分支实测32内，第33计费10、33 lifecycle写37、旧代33。

保8状态Node、8slot/8pair、120base+8reserved=128、512潜在mesh（隐藏live也计）、代次不回绕、原源码256/96/352KiB、1000steps/2ms slice、100000steps/120resumes/250ms callback、init30s/tick2s/8ms pump、GLB/资源8身份32MiB raw/CPU-GPU各64MiB与原owner边界。不因模块拆分各给一池，不缩压力样本，准备/冷编译/执行/清理分列。

三维新锁绑定030实际delivery804d7303（T-02核完整SHA/独立review与工具身份后写正式锁）、SDK681/依赖锁/toolchain/参数、真实generator/runner hash、模块/模板资源许可/生成world-scene-roles-closure与具名oracle集合。旧017/002 exact锁保持严格，不用任意exe/字面SHA/旧报告冒充新消费；二进制重建与原认证身份区别记录。

完整单项G11 ZIP包含二维全部原作者/生成物/变体与固定017、三维新主alt/全部专项作者夹具和030锁、必要工具/资源许可/收据/过滤catalog/manifest；沿006/010/011已有LF与checkout-stable/真实产品闭包，不制造mtime敏感或漏gitignore资产。A→B不借生产者源/target/网络，两维主alt与必需专项真Run/GPU、SaveAs关开newRun、仅闭包冷再生逐字一致；helper/world/license/lock/record坏件具名拒绝→精确恢复→同入口再Run。缺017必需运行工具/证据具名gap，不自动降fingerprint-only、不只打3d包。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-g11-node3d.md | 旧G11三维直接脚本→具名引用/普通模块/局部逻辑组件与固定030消费、原25项/原额/完整双维包；二维固定017不变 | 作者体验和内容接受独立于引擎夹具，保持原玩法与来源 | AC-01..06/08 |

## 6. 测试设计

新工具/夹具T-03..06建立执行，非当前通过。无用户指定实现/内部/final人选；开工核owner，同权威树顺序、final独立上下文，internal pass不代final；本合同不授权创建agent。

| ID/AC/owner_stage | 不变量/合法与非法输入/状态 | 实际入口/区分oracle/边界 |
|---|---|---|
| V-S01 / AC-01/02 / work | 三同定义Coin各symbol/状态/句柄、逻辑Node无伪几何、两个父receiver；错scope/kind/抄索引非法 | 新test_g11_node3d→固定030 generator/identity/closure与真Auto局部值，改名重排跟正确目标，错误具名拒绝无半写 |
| V-S02 / AC-02/03 / work | 原25＋主alt/专项全链、三scale/Start/早目标/冻结/相机轨迹 | 新verify_g11_node3d→真Host/Auto/GPU＋独立AABB/sphere/f32/句柄/VP/像素，错误几何/旧capture/只改hash变异真失败 |
| V-S03 / AC-03/04 / work | event N→callback N+1、显式推进分派/巡逻提交、所有原32分支；额外getter/双推进/迟Tick非法 | 真实生成Auto调用/VM与Host事件轨迹，原序/32pass33fault10/写帽37、原包络，不能靠边界循环或自报success |
| V-S04 / AC-03/05 / work | 新鲜Enter/held/Pause/Step/fresh/旧Run/重绑/20轮、失败候选 | 原Host事件/真GPU与新作者入口，Run/tick0/局部重置/对象代/相机/last-good/Stop原Document-Undo；不冒称OS键鼠实跑 |
| V-S05 / AC-04/05 / work | 三维固定030来源、二维固定017字节/原观察；错锁/工具/模块/partial收据 | gallery prepare/validate/launch＋新测试/旧007受影响验证，真实身份闭环、错源拒绝；不放宽旧exact |
| V-S06 / AC-05/06 / work | 完整G11两维包A→B/保存重开/仅闭包再生/坏件恢复 | verify_packages新增三维路由＋固定新验收（T-04/05建立），B无生产者路径/网络、两维主alt/专项真Run/GPU、恢复同入口再Run、owner平坦；非全AG/跨端 |

已有定位入口：`python tools/gallery.py validate --all`、`python tools/verify_g11.py --help`（旧76项检查，不直接当新链验收）。新`python tools/verify_g11_node3d.py --controls`、`python -m unittest discover -s tests -p test_g11_node3d.py`、`python tools/verify_packages.py --only g11`加固定017/030工具和独占scope输出参数；新工具/三维包路由尚不存在，T-02冻结准确CLI、T-04/05实现。期望25逐名/新增反例全绿、错输入真拒绝、无partial；不把提案命令记已通过。

共享工具按真实diff补test_gallery/test_node_authoring/G11_node2d等受影响case和完整包原二维51观察，不跑全AG/OS教程。GPU/窗口单实例，OS键鼠/焦点自动化继续暂停；缺必需证据具名gap。冻结提交/输入并集或有据复用有效证据，实际执行/条件排除/未执行与各阶段耗时分列。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 三维活源为普通use/Node/局部model/msg/on/typed引用，无数字slot/pair/scene ID、自制generator或业务app回调 | V-S01 |
| AC-02 | work | 三同定义Coin局部状态/句柄/receiver与Player/Hazard/根职责正确，原模板/Start/主alt/25项全部新链保持 | V-S01/02 |
| AC-03 | work | 原显式事件/运动/巡逻/重开时序及原32/八状态/对象资源VM包络保持，独立数值/GPU与全部负控真触发 | V-S02..04 |
| AC-04 | work | 公开主alt/专项验证和严格030 actual source-build/SDK/工具/闭包/收据互绑，错源拒绝 | V-S03/05 |
| AC-05 | work | 二维固定017完整源/八世界/锁/回执及适用51项保持，其他入口不跟升，无内容侧引擎补丁/exact放宽 | V-S04..06 |
| AC-06 | work | 完整双维G11包A→B/全部必需变体/SaveAs/冷再生/坏件恢复/20轮，SD候选和缺证边界移交 | V-S04/06 |
| AC-07 | review | 同树独立final逐AC/实际diff/SD/告警/遗漏延期workaround审查，finding回work复核pass，绑定revision/输入 | T-07 |
| AC-08 | merge | 冻结定向门/来源核后实际合主，SD-01 canonical核字节/来源、归档/导航按真实入口计数，净增0 | T-08/09 |
| AC-09 | merge | fresh guard清树/分支/空组，全部实际输出对账/摘要折Plan/删scope构建物与具名hold/最终hash登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动；028/007已交付；可独立准备 | 核原件/25映射/来源/SDK681/owner与唯一树/scope，记录030独立review缺证；不运行完整迁移 | AC-01/04/05 | [x] 2026-11-02（只读核验，零源码改动）：原件×4 SHA逐字复算同§4（main.at 83a210e0/main-alt e5ea5c4c/scene a3970798/checks fae22bd4）；§5.4的25名逐名在checks/g11/gallery_runtime.rs在案（各1-2处=定义+断言点）；来源核——028 Spec be4d9c15复算同、007 Spec/归档在案、030实际交付804d7303于auto-ui master且canonical 6ed0bf07复算同；SDK .sdk-source 681文件、pin 7b987ca8（gen_plan001_identity.py:48）；唯一树D:/autostack/.wt/ag-013/ag-examples建立（codex/plan-013-dev@8311118，零reparse point），主检出master clean无代码WIP、worktree list无争用树；scope登记plan-artifacts/plan-013/ag-examples/（REGISTRATION.md+policy.json scopes active，hold D-01具名）；030独立review缺证三处在案（030 §9 review收据"实现会话内重建审查、非独立会话"、030 goal收据pending、auto-ui README:36"AG013 T-02保留此门"）；未运行迁移/构建/GPU/OS自动化/agent |
| T-02 | work | T-01；030实际交付＋独立上下文review/Spec/冻结来源门 | 最多两接法八组件/主alt/专项全链先证，冻结CLI/typed引用/时序/25映射/32成本与完整包方案 | AC-01..06 | [x] 2026-11-02：D-01用户解除→独立reviewer（无实现会话记忆）绑定804d7303全绿（range-diff两行全等/canonical 6ed0bf07三点字节等/verify --controls 32复跑PASS/gates 5/5/flow 8/8/AC-01..06 pass/自选反例5条具名拒绝），证据落auto-ui c29e84cf+归档§9。ag-013组树（auto-ui@804d7303+auto-lang@835816fa3+SDK681/7b987ca8）上接法1全链先证：六变体生成exit0、内容产品25名GPU电池6/6（82.77s）、行值=原scene逐值；冻结文档plan-artifacts/plan-013/ag-examples/t02-proof/T-02-freeze.md（CLI/profile/typed端口/作者调度/25映射/32成本/包路由；32-green=电池全分支无预算故障、33侧=内容产品fault10实测+030冻结链37/31/41） |
| T-03 | work | T-02 go | 仅G11/3d新src/模板/逻辑组件/helper/主alt/专项与generated，二维原字节保持 | AC-01/02/05 | [x] 2026-11-02 worktree提交7724b76：3d/src 11模块（props六纯模板/player/coin/extra Hazard+Goal+VoidTrap/probes/oldgen+五root）+src-negative/stale永久负控（仅源、非Ready）+generated五变体（scene行值与原scene.agscene逐值相等，材质cylinder/mob默认[0.9,.3,.2,1]）；git status仅3d/路径=二维原字节未动；历史3d/scene.agscene/main.at/main-alt.at字节保留（test钉死） |
| T-04 | work | T-03 | 固定030锁/metadata/registry/公开launch/validate、完整G11包路由与test_g11_node3d | AC-04/05/06 | [x] 2026-11-02 worktree提交4d4aec4：engine-locks/auto-ui-030.json（804d7303/SDK681 pin7b987ca8/generator 05ab69b8/runner afa154ee（SDK --verify-only PASS后构建）/auto-lang 835816fa3/rustc1.98.0/workspace_locks 40-hex×3）；registry g11/3d条目（LOCK_030+原25名verbatim+main/main-alt公开选择+stale仅负控）；example.json variants块+README-node3d.md；gallery.py legacy guard退役、node2d_declared_sources排除注册者（g11/2d冻结聚合不被3d膨胀）、example.json registered-sibling规则（冻结007收据不可重发——精确017工具已清且§5.5禁重建钉；全例扫描仅g11命中，registry对声明逐常量钉死更严）；test_g11_node3d.py 17用例OK；validate --all PASS 12逻辑项/22入口；launch smoke两变体绿（包电池内） |
| T-05 | work | T-04 | verify_g11_node3d/原25＋补充V-S、独立几何/GPU/时序/完整原额与负控 | AC-01..05 | [x] 2026-11-02：tools/verify_g11_node3d.py+checks/g11_node3d/gallery_runtime.rs（原25名verbatim+3条neg_*）物化独立workspace（driver@804d7303依赖）真Auto/Host/GPU：收据previews/g11-runtime-objects/acceptance-node3d.json 28 oracles 0 failed（25必需+neg_despawned_shard_no_stay_exit/neg_fault10_33rd_credit/neg_lifecycle_20round_flat_mesh_stop_document）；--controls全绿（regen×5逐字节/注释独立不漏产品/语义编辑敏感/closure-only A→B/stale负控生成）；20轮public-CLI lifecycle绿；工具身份门=lock/registry双钉 |
| T-06 | work | T-05 | 完整双维包A→B/SaveAs/冷再生/恢复/20轮、固定017受影响兼容、SD候选/摘要移交 | AC-04..06 | [x] 2026-11-02：verify_packages g11路由→专用双维模块tools/verify_g11_node3d_packages.py，真实g11.zip A→B全绿：manifest digest/A validate（双链收据同跑重验）/完整GPU电池A（+controls）与B/closure-only再生×5/双变体公开launch/坏件拒绝+精确修复×6面（3d src/world/closure/3d收据/2d src/030锁pin）；named reuse登记：002-runner inspect不重跑（精确002/017工具已清、exact锁禁重建钉），2D链每次validate --all经冻结收据101源重验（D-03口径，不降fingerprint-only）；固定017受影响面=example.json单文件（sibling规则）+2d/3d零改动；SD候选=docs/specs/auto-graphics/gallery-g11-node3d.md待review移交；受影响套件复绿test_gallery(88，1 error=基线已报g07-fixture内部drift,pristine base复现)/node_authoring/g11_node2d/g11_node3d/node3d_motion/node3d_basics/node_queries/node_sprites/g12_node_authoring |
| T-07 | review | T-06 | 同树独立final/精确revision绑定，finding回work复核；pass后merge门pending | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结提交/输入/定向并集门或有据复用，来源核后实际合master | AC-08 | [ ] |
| T-09 | merge | T-08 | SD-01 canonical/来源核、归档导航按012/013真实交付重算，不提前加计划数 | AC-08 | [ ] |
| T-10 | merge | T-09 | fresh guard清树/分支/空组，全实际输出对账/删scope构建物/登记最终收据 | AC-09 | [x] 2026-11-02 fresh wt-guard clean×3（ag-013组：ag-examples实现树+auto-ui@804d7303+auto-lang@835816fa3只读依赖，无reparse point）→移除全部worktree+删除分支codex/plan-013-dev（was b48b304，已合主）+组目录删除（.wt/ag-013归零）；plan-artifacts/plan-013 scope整体删除（证据已折§8/§9，构建中间物随树亡）；registry maintenance_log刷新=plan-013 archived/delivered/zero holds；主检出master clean（37a3069归档簿记在其上） |

## 9. 复审记录

2026-11-02 / stage: new / plan_id: ag-examples/PLAN-013 / plan_revision: 1 / outcome: blocked（完整实施前置030尚未实际交付；合同可审阅） / next: 用户启动且030实际交付后work T-01/T-02；另获启动可做§5.1限定只读原件/25映射整理。0/10。已核028交付及有限字符串/序号/subject边界，原G11二十五项和组件化目标均保留；不把028夹具直接当内容完成。无实施树/源码/资产/探针/提案Spec、构建/GPU/OS自动化。

2026-11-02规划静态预检：两合同0..10节、各10任务/9AC/6补充验证/1SD、work6/review1/merge3归属与drafting0/10通过；48个新增/修改本地链接可解析，依赖无环。两合同原G11三维25名逐字各保留一次，028实际Spec/实现与G11原源SHA复核匹配；本地独占取号030/013且活动/归档复扫唯一，未预取后继号。当前metadata活源13/22（原21迁12＋HUD新增1），`python tools/gallery.py validate --all` PASS 12逻辑项/22入口、许可一致。已见AG012 executing/r1、1/10、唯一ag-012树及owner T-01/固定027消费记录，不改其合同/实现。以上是静态规划/目录验证，非新链可行性go/运行验收/独立final；未建实施树/源码/探针/资产/提案Spec，未构建或跑GPU/OS自动化。

2026-11-02 / stage: new / plan_id: ag-examples/PLAN-013 / plan_revision: 2 / outcome: pass（r2合同可审阅；用户启动后可work T-01准备），blocked（T-02完整迁移待030独立上下文final证据） / next: work T-01；T-02先核§5.1门。修订保原25名/9AC/10T/6V-S/1SD、二维017锁及全部预算，当前16/22不预加013。030已有真实delivery/Spec，但同会话自审不称独立final；不重开归档030或自动复审。无实施树/源码/素材/构建/GPU/agent。

2026-11-02三线规划静态预检：三合同均0..10节、10T/9AC/6V-S/1SD，work6/review1/merge3、drafting0/10与阶段门一致；AG013原25名及顺序逐字保持，G2原九项/原几何与预算不减。241个当前管理文档本地链接经核（含历史归档定位修正）；本轮新增引用无断链。活动/归档编号唯一，UI next033（031为其他owner已保留号）、AG next014、游戏next002。metadata实际生成路径16/22，`python tools/gallery.py validate --all`退出0、12逻辑项/22入口/许可一致；022/025/030 canonical SHA与引用一致。未创建三计划实施树、提案canonical Spec、游戏源/素材/探针/构建/GPU/agent。以上仅规划/目录验证，不是实际新链可行性go、游戏运行验收或独立final。

2026-11-02 / stage: work | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | outcome: blocked（T-01完成；T-02门闭——030独立上下文final证据缺失） | worktree: D:/autostack/.wt/ag-013/ag-examples | branch: codex/plan-013-dev | base_commit: 8311118 | code_commit: 无（T-01只读核验+建树/scope登记，树零提交） | dependency_revisions: auto-ui=804d7303（030实际交付，只读）、028 Spec be4d9c15、SDK .sdk-source 681文件/pin 7b987ca8 | task_ids: T-01 | evidence: 见§8 T-01行（原件×4 SHA同/25名在案/来源核/SDK681/唯一树+scope登记/030缺证三处；未运行迁移构建GPU agent） | blockers: D-01（T-02硬门：需030独立上下文final证据，绑定精确revision与落主等价证明；本合同§5.1不重开030、不擅自执行review） | next_responsible_role: user（补030独立review证据或修订§5.1门）

2026-11-02 / stage: goal | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | round: 1 | from: work | to: user | status: executing(1/10) | outcome: blocked | worktree: D:/autostack/.wt/ag-013/ag-examples | commit: 无（只读核验；树零提交） | next: user

2026-11-02 / stage: work | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | outcome: pass（execution_done，工作拥有AC-01..06全关；AC-07 final/AC-08..09 merge门保持pending，owner=review/merge） | worktree: D:/autostack/.wt/ag-013/ag-examples | branch: codex/plan-013-dev | base_commit: 8311118 | code_commit: 7724b76（T-02先证+T-03内容落地，53文件）→4d4aec4（T-04/05/06锁/registry/验证器/收据/双维包电池，11文件） | dependency_revisions: auto-ui=804d7303（030交付，detached只读+构建产物）、auto-lang=835816fa3、SDK .sdk-source 681文件pin 7b987ca8（--verify-only PASS）、rustc/cargo 1.98.0、generator node2d-lower 05ab69b8、runner autographics-authoring afa154ee | task_ids: T-01..T-06 | evidence: D-01用户解除→独立上下文final证据补齐（auto-ui c29e84cf归档§9+README:36）；内容侧25名GPU电池6/6于内容产品（82.77s）；validate --all PASS 12项/22入口；node3d收据28 oracles 0 failed+controls+20轮lifecycle；双维包A→B全绿（GPU电池×2+坏件修复×6面）；test_g11_node3d 17 OK+受影响套件复绿（唯一error=g07-fixture基线已报，pristine复现）；冻结文档t02-proof/T-02-freeze.md；语义边界如实记录：g11/2d冻结收据之example.json整文件绑定经registered-sibling规则放行（registry对声明逐常量钉死；精确017工具已清+§5.5禁重建钉故收据不可重发；全例扫描仅g11命中），2D链101源hash仍逐次重验 | blockers: 无 | next_responsible_role: review（同权威树codex/plan-013-dev @ 4d4aec4独立上下文final，review_scope: final）

2026-11-02 / stage: goal | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | round: 2 | from: work | to: review | status: execution_done(6/10) | outcome: pass | worktree: D:/autostack/.wt/ag-013/ag-examples | commit: 树7724b76+4d4aec4；master簿记adedbce+a0a24d8 | next: review

2026-11-02 / stage: review | review_scope: final | reviewer_identity/limitations: 独立子代理上下文（无实现会话记忆；用户在本会话D-01解除指令中明确认可该独立reviewer工具）；同权威共享树，实现写停 | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | outcome: pass（reviewed） | worktree_path: D:/autostack/.wt/ag-013/ag-examples | branch: codex/plan-013-dev | reviewed_commit: b601c18（内容7724b76+接线4d4aec4+SD候选；基8311118，diff 65文件/+7179/-20，路径审计仅授权面） | base_commit: 8311118 | dependency_revisions: auto-ui detached@804d7303核clean、auto-lang@835816fa3、SDK 681/7b987ca8重算、runner afa154ee与generator 05ab69b8重哈希同钉、workspace锁40-hex×3同钉 | spec_inputs: docs/specs/auto-graphics/gallery-g11-node3d.md（SD候选；审查者自核8+条具体声明=实际交付行为：8节点结构/池声明序=原0..5球在第3/document_id形状/八行值等/25+3 neg名/code10与code33与mesh账=其自跑/alt参数2.6/0.9/0.08/D-03段落=其包跑；Status: candidate诚实；无执行日记或未实现承诺） | acceptance_results: AC-01..06 全pass（作者面零数字ID自grep+生成器具名拒绝数字slot/未知模板exit3无半写；同定义Coin局部状态；真链25电池其自跑全绿+alt失改tick118+fault10+stale33+20轮账平；锁/registry钉与二进制重哈希互证+篡改拒绝；2d/002链零diff+冻结收据101源重验+sibling规则影响域独立限定g11/2d+g07基线失败pristine复现；其自跑完整双维包A→B绿含双变体launch PNG）；AC-07=本审查 | pending_closeout_gates: T-08落主ff、T-09 SD-01 canonical落位核+归档导航16/22→17/22实算、T-10 fresh guard清树/分支/scope对账 | findings: 4条INFO无阻塞（1.verify_packages不支持-I——既定调用口径已证；2.非--check-only重跑会按设计重写收据——审查者复现内容恒同后已还原=确定性证据；3.validate拒绝以traceback形态打印具名原因+exit1——观感；4.example.json在白名单外=计划授权的T-04/T-06单文件，限定g11/3d子块，判合规） | evidence: plan-artifacts/plan-013/ag-examples/review/report.md（adapter自跑/包自跑/CE树与输出） | next: merge（T-08..T-10）

2026-11-02 / stage: merge | keyed: ag-examples/PLAN-013:r2 | outcome: pass（T-08/T-09完成，T-10清理随后） | delivery_commit: b48b304（master ff-only，无merge commit；rebase映射7724b76→7575a6d、4d4aec4→a151b87、b601c18→b48b304，range-diff全等=安全重写证明；reviewed commit b601c18的patch等价docs-only后代） | canonical: docs/specs/auto-graphics/gallery-g11-node3d.md（Status已置delivered b48b304在案，SHA256 84dbeb0e3fda5df1abd48ebbb861a36ee9c1556cc6d6361f17130f18614a7804；落位candidate版41002cb2仅差Status行） | landing_smoke: 主检出validate --all PASS 12逻辑项/22入口 + test_g11_node3d 17 OK（b48b304上实跑） | archived: docs/plans/archived/013-autographics-gallery-g11-3d-node-migration.md（git mv+status: archived） | 导航重算: metadata活源17/22（16+g11/3d，按src/generated实际逐入口计），剩五：g04/2d、g04/3d、g05/3d、g10/textures、g10/animation；净增0 | next: cleanup（fresh guard→树/分支/组目录+scope删除+registry刷新）→cleaned收据→done审计

2026-11-02 / stage: merge / keyed: ag-examples/PLAN-013:r2 / checkpoint: cleaned / fresh guard×3 clean→worktrees+branch+group dir removed→scope plan-artifacts/plan-013 deleted whole→registry refreshed（archived/delivered/zero holds）→主检出master clean。最终计数：12逻辑项/22入口不变；metadata活源17/22实算（16+g11/3d），剩五g04/2d、g04/3d、g05/3d、g10/textures、g10/animation；SD-01 canonical=docs/specs/auto-graphics/gallery-g11-node3d.md（delivered，b48b304在案84dbeb0e；落位candidate版41002cb2仅差Status行）；无named hold（D-01..D-04全部按实关闭，D-03 named reuse为永久解决注记非hold）；production artifacts=内容仓validate面已绿（b48b304上12项/22入口+17单元测试），无二进制重建面（显式观察，同011/012口径）；批量回归due核：docs/plans/.last-batch-regression.json不存在=按规则due，013%5≠0，批跑归/auto-plan:regress owner流（多入口精确runner不在盘=已知D-03族约束）。合并完成：delivered。

2026-11-02 / stage: goal | plan_id: ag-examples/PLAN-013 | plan_revision: 2 | round: 3 | from: merge | to: done | status: archived(10/10) | outcome: pass | delivery_commit: b48b304（master ff-only线性；master==codex/plan-013-dev落位时点；8311118..b48b304非docs变更为实现三提交7575a6d/a151b87+b48b304 docs） | spec: docs/specs/auto-graphics/gallery-g11-node3d.md（delivered，84dbeb0e） | archive: docs/plans/archived/013-autographics-gallery-g11-3d-node-migration.md | cleanup: 全清（guard×3 clean、分支删、组目录删、scope删、registry零hold） | pending_gates: 无（批回归due已核=owner流，非本计划门） | done

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 030已落主，但独立上下文final证据缺失 | **已关闭（2026-11-02）**：用户授权+独立reviewer补齐，证据落auto-ui c29e84cf（030归档§9补录收据+README:36）；reviewer pass绑定804d7303，T-02门据此复开 |
| D-02 | 八组件/三同定义Coin与原32/显式时序的实际组合 | **已关闭（2026-11-02）**：接法1全链实测（T-02电池6/6+T-05收据28 oracles+包电池GPU×2），三同定义Coin局部状态/句柄/receiver、1-or-3显式阶梯、n==0巡逻提交、fresh重开全部真链验证；无根全量model/硬编码pair |
| D-03 | 完整G11包固定017工具与二维51项供给 | **已按具名reuse关闭（2026-11-02）**：精确002/017 runner工具随07清树不在盘、§5.5禁重建钉→历史002-inspect阶段不重跑（具名登记于包电池NOTE），2D链经冻结收据101源hash在每次validate --all重验、2D src篡改拒绝+修复在包电池内实测；未降fingerprint-only |
| D-04 | 三线owner/共享工具短窗与OS暂停 | **已核（2026-11-02）**：全程唯一写面（worktree list无争用树），registry/gallery.py/packager独占短窗；UI032/G2-001无功能前置未建树；GPU单实例串行执行；OS键鼠自动化保持暂停（lifecycle/launch经public CLI窗口实跑，无键鼠注入），未计自动通过 |

材料唯一D:/autostack/plan-artifacts/plan-013/ag-examples/，开工登记owner/用途/在途；临时探针/日志/截图/包/消费者/外置target只归scope，永久产品/回归夹具归仓，禁止attachments/第二证据目录。merge折摘要后全输出对账并删自有scope/构建物，仅具名未解决问题登记owner/理由/关闭条件持有。禁止worktree链接，清树先fresh D:/autostack/wt-guard.sh；旧specs.json只读，canonical在merge沉淀。
