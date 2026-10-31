---
plan_id: PLAN-007
status: archived
feature_name: AutoGraphics Gallery G11二维Node源码迁移
author: [Codex]
created_at: 2026-10-31
updated_at: 2026-10-31
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-017, ag-examples/PLAN-001]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-g11-node2d.md]
touched_goals: [GOAL-008]
affects: [g11-2d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-007：将原001的 G11/2d 迁移到 Node 新语法

## 0. 变更摘要

只迁移 examples/g11-runtime-objects/2d：以普通 Auto use、node/model/view-2d/on、Life.Start/Tick、匿名msg与具名资源/节点引用表达原玩法，由固定 [auto-ui/017](../../../auto-ui/docs/plans/017-autographics-g11-2d-node-authoring.md) 交付的准备工具生成场景和运行源；正常启动、目录Ready、参数对照和单项离线包完整接入。

原001已经归档，不重开它。新计划必须承接原2D51项验收与三物品/胜败/越界/重开规则，G11/3d继续使用002旧锁和原源码/25项历史证据。仅规划drafting0/10，硬等017实际交付；本轮不实施、建树、生成Auto/场景、编译、运行GPU或创建agent。

## 1. 目标

1. 新二维作者源码是可读的模块化程序：关卡根管理本局状态/事件，Player/Coin/Hazard/Goal/VoidZone具备局部声明和逻辑，资源通过symbol引用；不是把旧main.at逐行换皮或要求作者维护生成槽号。
2. 主例仍左右移动、三个不同外观物品一次计分并真销毁、集齐才赢、危险/左侧界外失败、终局角色冻结、fresh Enter重开；main-alt合法改变速度/危险巡逻基线后在x约9失败。保留原51个二维oracle的含义与严格性。
3. gallery launch g11/2d 选择017交付runner；g11/3d继续选002。目录与回执按实际子入口绑定正确引擎、作者闭包、main/alt生成产物及验收，不让单个全局runner身份冒充两者。
4. 一个G11离线包仍包含2D+3D，模块源码、两套必要锁、预生成产物、工具、回执和说明完整；运行不依赖网络/生产者路径或测试harness，可选择另带的固定引擎，离线重新准备有固定工具来源。

非目标：引擎/SDK/parser/lowering实现，G11/3d新语法、其它Gallery示例批量升级、G12b/HUD/音频/纹理/动画、新跳跃或完整M2游戏、预算提升、局部key子树重建、ACE/AOT/ECS、多呈现/新平台/远端网站发布。原001名字里的audited不变成新的产品约束。

## 2. 架构方案

新作者模块由内容仓维护 → 固定017工具只读消费并准备main/alt → 预生成scene/Auto/来源清单随内容提交 → Gallery严格核全部被用源码/输出/工具和选中runner身份 → 公共autographics-authoring CLI → 真实Auto/Host/GPU。内容仓只调用交付工具，不能新造Rust/脚本转译器、在checker中补计分或胜负。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-007/ag-examples，分支codex/plan-007-dev；主检出仅计划簿记。017引擎/生成器/SDK只读固定消费包，自己target/报告/准备目录，不共享UI017或AG006产物；禁止worktree链接，清理先fresh guard。AG006可独立推进，但共享tools/gallery.py、verify_packages.py、tests/test_gallery.py要按实际owner串行短窗，不把006完成列为隐式前置。

## 3. 技术栈

已存在：examples/g11-runtime-objects/{README.md,example.json,2d/,3d/}，engine-locks/auto-ui-002.json；tools/{gallery,verify_g11,verify_packages}.py，checks/g11/gallery_runtime.rs，tests/test_gallery.py，catalog/index.json，previews/g11-runtime-objects/acceptance.json。

拟新增二维模块src/{main,main-alt,resources,types,player,coin,hazard,goal,void_zone,patrol}.at、generated/{main,alt}/（具体017输出名在T-02冻结），engine-locks/auto-ui-017.json、tools/gallery_g11_node2d.py、tools/verify_g11_node2d.py、tools/verify_g11_node2d_packages.py、checks/g11_node2d/gallery_runtime.rs、tests/test_g11_node2d.py、previews/g11-runtime-objects/acceptance-node2d.json。这些当前均未创建；不得增加第二套生产玩法逻辑。

## 4. 需求分析与背景调查

用户2026-10-31授权引擎/内容各一份后继规划、保原玩法验收、暂不实施。只改计划/设计/来源导航与号源；没有改引擎、实际源码/资源、构建/执行/agent或自动继续授权。本仓独占兼扫活动/archived/archive，最大006、号源007，分配007、下一号008；外仓001/017不参与本地取号。

本仓当前master 7c68128f7dd9f6b3c5d8e3b1ad8e10684c09d0ba，clean；原001实际内容cb4e23c已归档；002/003/004/005已交付，006G12b drafting独立。017尚仅规划，因此本计划不能开始实施，允许当前先冻结内容/素材/验收合同。

权威：[历史G11 Spec](../../../auto-lang/docs/specs/auto-graphics/gallery-runtime-objects.md)、[001归档](archived/001-autographics-gallery-runtime-objects.md)、[原消费合同](attachments/001/work/gallery-g11-contract.md)、[新旧验收承接清单](attachments/007/planning/g11-2d-baseline.md)、[017设计](../../../auto-ui/docs/design/autographics/g11-2d-node-authoring-completion.md)。本仓当前无docs/specs目录；历史知识根继续只读，本期新增本仓迁移Spec，不借机批量搬历史文档。

只读raw SHA256：原2d/main.at a1b4c80ecb2043a8fbc71a4b7ddb715be90cd0bc168601f46f9f944b25f4ca11；main-alt.at 947b1e0dd7ff1df3985c526d52ca4082a5c7fa15fdfc66acb4a1f207c02d115a；scene.agscene 4968e39846f5869bc277e6e1c0f5069b1132733a265a1b1ada3cb0ff7edc5daf；checks/g11/gallery_runtime.rs fae22bd4cdc2e3071e7c35004d75b4976b8a5bc158715be7b914993fecc9f90f；旧acceptance.json 2e692f3faaaf2491a97827a0bbe19d5d5f02eb805a698db3aa0259192817c272。全量来源和原51名字见附件。

实际观察：原回执2D51+3D25=76；旧引擎0ee5ad0747ec3bb67e1288401fcc31daf3901c6e，runner d01085fff460ae89ec33f9bc4f21928003b044400fcbd9d1c4e6ecffa7dc2435。现gallery只有example级锁，package只带一把锁，verify_g11回执只有根runner；需要严格的子入口选择。另cmd_launch当前把--variant当scene路径，不能证明main-alt.at公开对照正确。本计划仅为新g11/2d增加已声明源码变体映射与测试，不将任意传入文件当scene，旧其它入口契约不顺手改写。

## 5. 详细设计

### 5.1 进入门与契约冻结

T-01必须核017独立final pass绑定提交、冻结门、实际master交付、Spec/恢复清理收据、SDK681来源、generator与runner依赖/锁及内容身份。不得用UI016的有限pilot或017开发tip代替实际delivery。旧002锁/三维源码/25oracle和可用固定runner来源另核；原runner缺失或重建hash不同是未关闭前置，不能假称原身份、换tip或静默升级3D锁。

T-02写attachments/007/work/gallery-g11-node2d-contract.md：来源/输出布局、准确CLI/主alt、子入口锁/回执字段、原51逐项映射、几何/输入/预期/独立oracle、计费/时序、迁移保持清单、package过滤与修复。先固定消费017做一次main/alt真Auto/GPU与公开启动参数探针；无法承接原分母时反馈上游具体缺口，内容仓不补引擎。

### 5.2 内容组织与玩法等价

二维根Node内聚model/view-2d/on；可复用组件与纯巡逻helper用普通use。三Coin共用一份定义，各自typed key、位置/mesh/material和存在条件；同类型状态不串，计数/已收集状态须有一个一致性权威，重复事件幂等。Goal和VoidZone可复用触发组件，但父事件分别指向胜利条件/失败，不能“所有触发调用首handler”。

保持原主scene几何/外观/空间与相机，原确切参数从附件绑定文件读取；主例speed2.0/危险基线2.4，alt speed2.6/危险基线0.9及原巡逻参数对照。三物品x8/10/12、危险x9、终点x16、左void x-1；原资源为程序化图元、无外部资产，继续不增加PNG/GLB/TTF/声音或许可证来源。模板数字ID可由生成器重排，oracle改为沿具名来源映射检查三种模板实际身份/形状和新代，不要求作者维护3/4/5数字。

首次有效进入每物品+1且实例/trigger真销毁；stay/exit不加分；同tick三条的原静止夹具真实Auto计三次，引擎发布块同时三不同身份，不能只观察未被脚本消费的块。未齐goal不赢，危险/左越界失败，Won/Failed角色不再动，Fresh Enter经accepted round request开新Run，计数0/三新物品/角色/相机复原，held不链式重开。

N产生/N+1读取、移动最多一事件、静止最多三事件、原事件tick危险图形写策略与CPU巡逻状态推进、32credits/8slot/8pair及VM守护沿017和原合同。不得为“可读性”改变原验收；新旧轨迹比较采用原场景f32和明确输入步数/容差，必要更换变量名或生成ID的oracle适配必须写一对一映射与独立观察，不以新实现自报结果代expected。草图中的集合/HUD/key局部重建不是本次要求，不将旧Run重开改成静默VM外重置。

### 5.3 作者源码、准备产物与变体

main/alt分别为声明工程入口，复用组件/资源/helper，只有声明的参数或合法Auto规则不同。内容作者只改src；generated为固定017工具生成的只读小型构建产物。输入闭包、每模块bytes/SHA、入口/profile、generator及其依赖身份、scene/world等输出bytes/SHA全部绑定。改变任一被用模块、选择错variant、生成物漂移或工具身份错误，旧Ready无效，必须精确重新准备和验收；不能由Gallery文本替换、复制Rust生成器或人工编辑JSON补输出。

T-02冻结准备命令（调用017交付的node2d-lower新模式，不在本仓实现）；正常launch仍为python tools/gallery.py launch g11/2d --engine <017-runner>，--variant main-alt.at选择预先声明的alt输入/输出对，默认main。启动只经公开--open/--behavior/--behavior-api，用户Run；没有测试专用隐藏入口依赖。静态验证可只核清单/闭包/产物，无需编译器；真正重生成和fresh消费必须用固定工具，不能把hash检查当运行验收。

### 5.4 子入口锁与历史保持

保留example.engine默认002与engine-locks/auto-ui-002.json逐字节，g11/3d继续继承。为g11/2d增加显式engine.lock覆盖和对应验收选择字段（精确schema在T-02冻结）；新增auto-ui-017.json绑定017真实commit、SDK681、两图workspace锁/源identity、generator和runner哈希，runner重建须按实际产物身份核验。g11专用validator/launcher/catalog/package分支消费这一套，不放宽任意子入口或任意API。

保留previews/g11-runtime-objects/acceptance.json逐字节作为旧收据，3d的25项继续由其旧runner和原source绑定核验；其中旧2d仅历史，禁止作为新2d Ready证据。新acceptance-node2d.json只记录新2d，绑定017runner/所有作者与输出源、原51项完整映射及新增负控，不改root旧schema冒称一runner兼容两套。source_of_truth/README明确001历史与007当前二维归属。

验证/launch/report/static catalog都按selected subentry选锁。给g11/2d旧runner、g11/3d新runner、旧2d报告、串根输出、缺模块、空/partial/duplicate检查、错variant均须拒绝；精确恢复后同入口可用。其他示例元数据/源码/锁/acceptance按T-01快照不变；共享工具改动须真实消费者定向验证，不能以全局旧schema放宽来兼容新项。

当前Gallery为12逻辑项/21入口，若006先交付则22；本计划不新增逻辑项或必需入口，T-01冻结实际数并验证本计划净增为0，不覆盖006的新增计数或错误宣称全Gallery/全AG完成。

### 5.5 单项离线包与恢复

保留一个G11 ZIP，包括新2d模块与main/alt生成物/来源清单、原3d全部源/scene、共享README、两把必需锁、旧3d与新2d回执、所需tools/tests/checks、过滤catalog及manifest。外部资源为0，新增素材/许可必须重新说明，不能偷偷借其它示例资产。固定两个runner及可选generator独立取得，包内记录身份/离线重建说明，不携带生产者绝对路径。必要的Rust验收check源随包，避免只带verify脚本却找不到消费者。

复用manifest既有schema（若需bytes字段明确版本），逐文件实际hash及bytes核对、无重复/逃逸/链接。A解包后新2d main/alt真Auto/GPU与公开启动路由→移动到不同目录B→同样可运行；B不读源仓、target、网络或系统资产。原3d在其旧runner下至少逐scene重新打开/inspect，旧25语义证据只在源码/锁/相应工具未改变且适用性审查通过时复用；共享改动若影响3d实际运行则重验受影响case，不伪造新3d全绿。

main模块/helper/清单/生成物/任一锁/错runner的实际坏件负控后拒绝，再精确恢复并重新运行原入口；损坏源不能通过重写hash或仅改expected冒充修复。fresh source-only重生成还须在独立根固定017generator后产生匹配输出并Run，正常离线运行不要求现场Rust编译器。

### 规范增量

新知识归本仓；auto-lang已有G11规范仍是旧001基线，只读引用，不在内容计划中写外仓Specs或派生账本。

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-g11-node2d.md | G11两维固定002→仅2d使用017Node工程/变体与闭包、3d保持002、原51验收/双锁包与恢复 | 本仓记录实际内容迁移消费规则，不篡改历史证明 | AC-01..06 |

## 6. 测试设计

原51项名字见附件，T-02冻结每项→新实际入口→oracle/输入差异，保原8种几何和生命周期等含义；51是保留检查的下限与集合要求，新增项单列，不允许改成“总数仍51”而删旧项。旧适配中的with_app_start/substituted可替换为新作者源码级受检变体，不直接依赖新生成文件中的变量拼写。Rust checks只供输入/独立几何和状态像素观察，不能更新玩法。

拟建命令（当前未运行，T-02冻结准确参数）：python tools/verify_g11_node2d.py --engine-root <017-consumer> --generator <fixed-node2d-lower> --runner <017-runner> --examples-root <root> --out <own-dir> --controls；同入口--check-only必须核完整oracle集合、身份与源，不仅比较sources。python -m unittest discover -s tests -p test_g11_node2d.py与受影响test_gallery.py；python tools/verify_g11_node2d_packages.py --engine <017-runner> --engine-legacy <002-runner> --generator <fixed-tool> --out <own-dir>；verify_packages.py --only g11路由此专用真实消费者，不再只给一runner。

| V/S | AC / owner_stage / T | 输入→实际消费者 | 区分 oracle 与关闭条件 / 边界 |
|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/02/04 | 固定017/002、main/alt闭包、source与产物、双锁路由、缺件/错工具/循环/逃逸 | 合法2d与旧3d各选正确锁；错runner/变体/旧报告/partial/0selected/duplicate必须拒绝，不改其它入口 |
| V-02/S-02 | AC-03 work T-03/05 | 原2D51项在真实新源码→生成→Auto/Host/GPU，包括三不同外观/计数/goal/alt/void/左右 | 原始几何/输入/阈值与具名映射逐项承接；bag/真实实例身份/trigger/像素交叉核；冻结计分/假隐藏/错父/错误phase/省Coin控制红 |
| V-03/S-03 | AC-03/04 work T-05 | 静止同tick三件与发布块、enter/stay/exit、圆角/切线/AABB、最终位置、隐藏/旧代/rebind | 三条实际Auto消费和不同身份，不能以引擎块代脚本；几何独立closest-point oracle保持，检查新源路径不是仅重放旧低层API |
| V-04/S-04 | AC-04 work T-05 | 主/alt胜败freeze、fresh Enter/held、Pause/Step/Stop/旧Run、32/33 | 原一次性重开/相机角色物品/代次复原，旧事件不串；原额和VM守护不变、成本实测；不宣称8事件全处理或完整平台游戏 |
| V-05/S-05 | AC-05 work T-04/06 | 双锁完整ZIP，A→B新2d main/alt真Run/GPU、旧3d inspect；模块/产物/锁坏件恢复 | 无生产者路径/网络依赖，清单逐文件bytes/hash、generator冷重建匹配，坏件拒绝后精确恢复再Run；3d旧25只按有效适用性复用 |
| V-06/S-06 | AC-06 work T-04/06 | catalog/list/Ready/公开launch/report/variant/package、AG006共享工具冲突与旧项快照 | G11仍一项两入口、净增0，每入口展示正确引擎；旧3d/锁/receipt逐字节未变、实际受影响tool consumer回归，不顺手改其它内容 |

仅本计划新增/受影响case与必要负控；不跑全Gallery/全AG/无关Rust根测试，里程碑档pending。GPU/音频/窗口重型门机器单实例，OS抢焦点自动化暂停，原构建3600s/验收1800s/每维capture120s/settle31s仅作既有外限，T-02依真实入口细化，不靠秒退宣称通过。受影响工具完整命名集合需非零，漏项不能以抽样绿替代。

work→同树独立上下文final review→merge冻结门；未指定人员/模型，本轮不建agent/chat，内部自查不是独立终审。raw源码快照/运行器/log/PNG/ZIP本地D:/autostack/plan-artifacts/ag-examples/plan-007，attachments只md摘要/合同；按最近5个已完成计划证据政策，不能以保原验收为由无限保留历史target。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 017与原001真实delivery/固定消费来源、旧002runner可用性、独立准备和完整main/alt先证；V-01 |
| AC-02 | work | 纯Auto模块化Node新源码/资源引用与main/alt、可再生产物/完整身份/子入口双锁，无内容仓转译器；V-01 |
| AC-03 | work | 原2D51项检查逐项在新链通过，三收集/胜败/alt/几何/实例/事件/GPU均保留；V-02/03 |
| AC-04 | work | 原32/8/8与时序、静止三事件、fresh Enter/held/Pause/Step/Stop/旧代/失败freeze保持；V-03/04 |
| AC-05 | work | 完整G11双锁单包、A→B新2d主alt真运行与旧3d重开、坏件修复/离线再准备闭环；V-05 |
| AC-06 | work | 正常目录/启动/变体/report/Ready均正确选锁，原3d/旧锁/回执不变，库存净增0、旧触面回归；V-06 |
| AC-07 | review | 独立逐51/V/S/AC/SD与遗漏/延后/workaround/格式/warnings核查，绑定最终提交且无未处置finding |
| AC-08 | merge | 冻结受影响门或严格有效复用后实际合本仓，SD-01只沉淀实际能力，归档/来源导航准确 |
| AC-09 | merge | 实际10任务计数、树分支空组guard清理、consumer/EXE与证据恢复收据准确，旧计划不重开 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与验证 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 后续用户启动、017实际交付 | 重核上游pass/冻结门/master/SDK/工具runner、旧002及本仓owner/库存，建唯一ag-007树 | AC-01 | [x] 017已archived交付9a8a5be（master祖先，R2 pass，冻结门全绿，SD-01落地）；SDK 7b987ca8/681三处PASS（主检出verify-only+两消费树from-snapshot）；node2d-lower 369016e9再生017冻结main世界逐字节等价；017 runner 6ceeb384构建exit0；002 runner具名负报告（D-02：原d01085ff不在盘，忠实重建2ee5acd5/8ce25c02≠原哈希）；库存12项/21入口（006 drafting无活动树，无owner冲突）；唯一树.wt/ag-007/ag-examples分支codex/plan-007-dev base 6b2400a，六树clean |
| T-02 | work | T-01 | 固定消费完整main/alt先证，冻结gallery契约/新旧51映射/双锁与CLI/预算/保持清单，缺口反馈上游 | AC-01..06 | [x] main/alt真Auto/GPU公开CLI先证exit0（runner sha绑定、world sha 06d599d6/0f38c461与017 consumerB一致、error:null）；重建002 runner旧2d入口公开CLI exit0；合同冻结于attachments/007/work/gallery-g11-node2d-contract.md（布局/CLI/variants子入口schema/双锁/回执/51逐项映射/预算/保持/包恢复/负控）；上游无缺口反馈项 |
| T-03 | work | T-02 go | 编写新的二维模块/组件/资源/主alt，固定017生成两套产物和输入来源，V-02 | AC-02/03 | [x] 16个作者模块（src/平铺，入口目录解析实测约束）+八世界generated（main/alt与017冻结产物逐字节一致06d599d6/0f38c461）；公开CLI自产世界真跑exit0；commit 6507820 |
| T-04 | work | T-03 | g11专用strict模块、子入口锁/回执/变体/公开launch/report/catalog/package接入，工具正反控 | AC-02/05/06 | [x] gallery.py子入口锁路由+scene/6绑定三元组+声明变体launch+scripts物化+双锁catalog/package；auto-ui-017.json锁（字段硬化pin校验）；example.json variants声明；test_g11_node2d.py 18用例；verify_g11_node2d.py 5控制；旧86用例不破 |
| T-05 | work | T-04 | 新源码整链逐51验收+GPU、静止三事件/几何/生命周期/原额负控，产新二维回执，保旧3d | AC-03/04 | [x] checks/g11_node2d/gallery_runtime.rs：51保留名逐项+8个neg_*控制全绿（真Auto/Host/GPU 35.7s单线程）；CPU预算校准恰32/第33调用fault10；acceptance-node2d.json写入（59 oracle 0失败，102源hash绑定，runner 6ceeb384）；check-only往返一致；旧acceptance.json/3d源/002锁逐字节保持（对base零diff） |
| T-06 | work | T-05 | 双锁单包A→B主alt真运行、旧3d重开/证据复用审查、坏件恢复/冷重生/旧工具回归、SD与work移交 | AC-01..06 | [x] verify_g11_node2d_packages 17/17（A→B双位置真跑main/alt、冷再生逐字节、坏件拒/修复、双向错runner拒绝）；verify_packages --only g11 PASS（旧工具路由+漂移控制转新源）；套件18+86绿；work移交§9 |
| T-07 | review | T-06 | 同树独立final review逐51/AC/V/S/SD/遗漏，finding回work，pass标冻结门pending | AC-07 | [x] 独立只读复审上下文自跑全部电池/套件/包控制/保持审计于810f99d：AC-01..07全pass，唯一F-007-R1-01（minor非阻塞，合同文本vs执行位置澄清，已落canonical §2）；轨迹对照旧001回执逐值一致 |
| T-08 | merge | T-07 pass | 冻结引擎/内容/输入/工具，执行本计划受影响门或有效复用，实际合master | AC-08 | [x] docs-only后代939f20c ff-only落地master（无合并提交）；SD-01 docs/specs/auto-graphics/gallery-g11-node2d.md sha 7af7e354落地核验；主检出validate 12/21/6 PASS+套件86+18绿；无派生索引/ledger写（PLAN-106） |
| T-09 | merge | T-08 | 新本仓Spec/README导航与来源沉淀，归档007，保001终态，不写外仓/派生索引 | AC-08/09 | [x] README 007行delivered化；本Plan git mv归档+status archived（8776a45）；001终态未动；attachments/007两md随交付链入库 |
| T-10 | merge | T-09 | fresh guard、clean/祖先/身份核实后清树分支空组，核产物与恢复/保留政策及最终计数 | AC-09 | [x] 六树fresh guard clean后全删+分支codex/plan-007-dev（was 939f20c已合并）+空组.rmdir；plan-artifacts全scope删除（delete-at-merge），.retention/policy.json记D-02 user-ruling hold；landing≠deployment观察与batch not-due判断入收据 |

## 9. 复审记录

2026-10-31 / stage: new / plan_id: ag-examples/PLAN-007 / plan_revision: 1 / outcome: blocked（仅实施前置auto-ui/017实际交付及后续用户启动未满足，不阻塞本轮规划） / next: 等017实际delivery后重新核T-01，届时按用户启动进入work。独占取号007/下一号008；已只读核001代码/合同/原51+25/工具缺口；全新源码/生成/运行/测试均未执行，0/10。不创建树、agent或更改旧001/006实现。

2026-10-31文档预检：0..10节、10个T/9个AC/6组V-S/1个SD、跨仓依赖与所有本地Markdown链接、号源唯一和drafting0/10通过；附件51个保留ID/原oracle名字逐字等于实际历史回执，14文件raw SHA记录；git diff --check通过。此为文档/来源检查，未运行编译、验收、GPU或独立review，不将历史passed迁作新链绿。

2026-10-31 / stage: work | plan_id: ag-examples/PLAN-007 | plan_revision: 1 | outcome: progress (T-01/T-02 checkpoint) | worktree_path: D:/autostack/.wt/ag-007/ag-examples | branch: codex/plan-007-dev | base_commit: 6b2400afda149d2cd807fce74d487cdb6a445782 | code_commit: base（内容未动） | dependency_revisions: auto-ui 9a8a5be（017交付，只读消费树）+ auto-ui-002 0ee5ad0（旧002只读树）+ auto-lang 98270a4f5 + auto-web f29c7d1 + auto-down c3464d0；SDK 7b987ca8/681三处PASS | task_ids: T-01, T-02 | evidence: 017归档/冻结门/SD-01收据核验；node2d-lower 369016e9对017冻结main世界12项逐字节再生等价；017 runner 6ceeb384/main+alt公开CLI真Auto/GPU exit0（world sha 06d599d6/0f38c461=017 consumerB身份）；002重建runner（2ee5acd5/8ce25c02≠原d01085ff，D-02具名负报告进§10）旧2d入口exit0；只读五源SHA与计划§4逐一相符；库存12/21快照；合同冻结attachments/007/work/gallery-g11-node2d-contract.md | blockers: D-02旧3d inspect子项待用户裁决（不阻T-03..T-06） | next_responsible_role: work T-03（新二维模块作者源+固定生成器产物）

2026-10-31 / stage: work | plan_id: ag-examples/PLAN-007 | plan_revision: 1 | outcome: pass (work_complete, execution_done) | worktree_path: D:/autostack/.wt/ag-007/ag-examples | branch: codex/plan-007-dev | base_commit: 6b2400afda149d2cd807fce74d487cdb6a445782 | code_commit: 810f99d（6507820→45bc72f→810f99d 三提交，树clean） | dependency_revisions: 同上（auto-ui 9a8a5be只读消费、SDK 7b987ca8/681、generator 369016e9、runner 6ceeb384、002重建8ce25c02具名重建身份） | task_ids: T-01..T-06（6/10；T-07..T-10归review/merge） | evidence: AC-01=017交付核验+独立消费包+main/alt先证（D-02具名负报告=旧002runner原身份不可得，§10待用户裁决）；AC-02=16模块纯Auto声明链+八世界闭包/身份三元组+双锁子入口（无内容仓转译器）；AC-03=51保留oracle逐项真链绿（checks/g11_node2d真Auto/Host/GPU，35.7s单线程）；AC-04=32/8/8预算实测恰满+第33调用fault10+静止三事件3读3销毁+fresh Enter/held/Pause/Step/Stop/旧代/失败冻结全绿；AC-05=双锁单ZIP 137文件manifest核+A→B双位置main/alt真Run/GPU+冷再生逐字节+坏件（src/world/锁）拒后精确恢复+verify_packages --only g11 PASS；AC-06=validate 12逻辑项/21入口/净增0+catalog双锁行+旧3d/002锁/acceptance.json对base零diff+旧工具g11路由回归；套件test_g11_node2d 18 OK+test_gallery 86 OK(1 skip)；check-only往返一致 | open_decisions: D-02旧3d"原runner下inspect"子项待用户裁决（accept rebuild具名身份/提供原二进制/明示豁免）——3D 25项主证据走保持复用不受影响 | pending_gates: 批量回归门（auto-plan-regress主检出单实例，review/merge所有）、独立final review（T-07）、canonical/归档/清理（T-09/T-10） | next_responsible_role: review（T-07 独立final review on 810f99d）

2026-10-31 / stage: goal | plan_id: ag-examples/PLAN-007 | plan_revision: r1 | round: 1 | from: drafting | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-007/ag-examples | commit: 810f99d | next: review

2026-10-31 / stage: review | review_scope: final | reviewer_identity: independent read-only subagent（同树只读独立上下文，未参与实现；自跑全部电池/套件/包控制/保持审计，88次工具调用，只写plan-artifacts/ag-examples/plan-007/review-r1） | plan_id: ag-examples/PLAN-007 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-007/ag-examples | branch: codex/plan-007-dev | reviewed_commit: 810f99deabb463284dcf68114a6166f594775448 | base_commit: 6b2400a | dependency_revisions: auto-ui 9a8a5be（核实archived/§12交付收据+SDK verify-only 681 PASS）、generator 369016e9、runner 6ceeb384、002重建8ce25c02（D-02具名身份） | spec_inputs: SD-01候选（canonical authoring归T-09，worktree无docs/specs=符合分责） | acceptance_results: AC-01..07全pass——AC-03/04复审员自跑51+8 oracle电池40.07s全绿、102源hash逐一核对、预算恰32/fault10、轨迹保持对照旧001回执（收集tick[160,218,275]+终点x=15.366759逐值相同）、GPU won PNG 7063B；AC-05新鲜解包manifest+tamper/repair复控；AC-06保持面零diff+validate 12/21+suites 18+86+check-only一致 | pending_closeout_gates: 批量回归门（auto-plan-regress主检出单实例）、SD-01 canonical沉淀+README导航（T-09）、归档/清理（T-09/T-10）、D-02用户裁决 | findings: F-007-R1-01（minor非阻塞：合同§3称锁绑定"8世界输出身份"，实际该绑定由acceptance-node2d.json的102源集+每世界identity.json承载并有tamper证明，无功能暴露；T-09沉淀时在canonical文本记录约束位置使冻结核对一致） | evidence: 复审员自跑清单见其报告（battery/validate/suites/package解包/tamper/check-only/SDK verify/preservation diff/无链接扫描） | next: merge

2026-10-31 / stage: goal | plan_id: ag-examples/PLAN-007 | plan_revision: r1 | round: 2 | from: review | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-007/ag-examples | commit: 810f99d | next: merge
2026-10-31 / stage: merge | plan_id: ag-examples/PLAN-007 | plan_revision: 1 | completion_kind: delivered | outcome: pass | prepared: verified（reviewed基线810f99d；SD-01 docs-only后代939f20c=delivery_commit，实现/依赖零变化；canonical目标docs/specs/auto-graphics/gallery-g11-node2d.md本仓新目录，engine侧能力仍归auto-ui node2d-g11-authoring.md） | landed: verified（master与base无漂移，rebase no-op，git merge --ff-only无合并提交，master tip==939f20ceef76615b6a777fae0a7e0ea77a1d3cb4） | canonical_verified: verified（落master后docs/specs/auto-graphics/gallery-g11-node2d.md sha256 7af7e354d816ffdc3245b90411a5bbd2004473abf6ec640920aeab06418bc842；无派生specs.json/index写入，PLAN-106） | smoke: 主检出validate --all PASS 12逻辑项/21入口/6锁、tests 86 OK(1 skip)+18 OK | F-007-R1-01: 已在canonical §2记录8世界身份绑定位置（acceptance-node2d.json 102源集+每世界identity三元组），合同冻结文本不改 | production观察: 本仓为gallery内容/工具仓，backend/daemon/Vue均不消费，无重建/重启部署要求 | batch回归核对: auto-lang .last-batch-regression.json属外仓门；本仓007内容（Python工具/Rust检查/示例内容）不进入auto-lang批量cargo消费面，按005/012/004同口径judged not due；本仓无.last-batch-regression.json | archived: 本文件移入docs/plans/archived/并置status: archived；README 007行更新为delivered；attachments/007/{planning,work}两份md已随交付链提交 | next: cleaned（guard+清树/分支/空组+plan-artifacts回收）


## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 017正式typed端口/CLI/输出/身份和实际delivery尚无 | 上游017 T-02..merge冻结；本计划T-01/02只消费实际版本，不锁开发tip |
| D-02 | 旧002 runner精确hash可用性与source-only消费输入 | **T-01具名负报告（2026-10-31）**：原d01085ff二进制已不在盘（001 r6 cleanup曾保留exe+consumer-package于plan-artifacts/ag-examples/plan-001/，后被2026-10-31 delete-at-merge证据政策清空）；忠实重建两次（同0ee5ad0+同SDK锁+--locked --offline，原consumer-package平铺路径/worktree路径）分别得2ee5acd5/8ce25c02，均≠原哈希（二进制身份路径敏感）。不冒称原runner、不改002锁一字节；重建物可运行（旧2d入口公开CLI exit0）仅以重建身份具名。3D 25项主证据=源码/锁/回执逐字节保持+适用性复用。**待用户裁决**（仅影响包内"旧3d在其旧runner下inspect"子项）：(a)接受具名重建runner承担inspect（记录写明重建身份）；(b)提供/恢复原二进制（校验d01085ff后原身份执行）；(c)该子项明示豁免。裁决前不受阻项照常推进 |
| D-03 | AG006共享工具owner与库存可能变为22入口 | T-01/T-04核实际diff协调短窗，保其改动，本计划净增0，不要求其完成 |
| D-04 | 51中源码变量/生成ID相关oracle如何等价迁移 | T-02逐项冻结具名来源映射及独立观察，保持玩法/几何/时序阈值，不删检查 |
| D-05 | 独立终审上下文与GPU窗口 | T-06按届时授权交接；未有独立证据不进入reviewed |

无需当前重选既定作者方向；本计划等017实际交付，暂不实施。

2026-10-31 / stage: merge | checkpoint: cleaned verified | completion_kind: delivered | final_counts: T-01..T-10全终态（6/10 work+review+merge，T-07独立复审pass，T-08落地939f20c，T-09归档8776a45+SD-01沉淀，T-10清理本轮完成）；AC-01..09全关闭（AC-05含D-02具名负报告记录，"原runner下inspect"子项为用户裁决项不影响交付结论，3D 25项走保持复用） | cleanup: 六树fresh核验clean后移除（.wt/ag-007/{ag-examples,codex/plan-007-dev@939f20c已合并、auto-ui@9a8a5be、auto-ui-002@0ee5ad0、auto-lang@98270a4f5、auto-web@f29c7d1、auto-down@c3464d0}只读消费树+空组目录；无junction/symlink；build intermediates随树消亡） | artifacts: plan-artifacts/ag-examples/plan-007 全scope按2026-10-31 delete-at-merge删除（runner三件套exe身份已录入§1/§9收据：6ceeb384/369016e9/8ce25c02，可按合同§1命令从git源重建；acceptance ws+target、packages、review-r1、probe scratch随之回收），证据已在下方收据折叠（命令/exit/关键数字/身份hash）；.retention/policy.json刷新：scope deleted，named hold=D-02用户裁决（owner=user，reason=旧002runner身份裁决，closure=用户三选一后按§10执行） | landing≠deployment: 内容/工具仓无backend/daemon/web消费面（同005口径），无重建/重启要求 | 旧计划不重开：001保持archived终态，006独立不受影响

2026-10-31 / stage: goal | plan_id: ag-examples/PLAN-007 | plan_revision: r1 | round: 3 | from: merge | to: done | status: archived | outcome: pass | worktree: 已清（.wt/ag-007全删，分支939f20c已合并删除） | commit: 45613d5（master tip；delivery=939f20c；archive=8776a45；cleaned=45613d5） | next: done
