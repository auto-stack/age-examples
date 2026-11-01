---
plan_id: PLAN-009
status: archived
feature_name: AutoGraphics Gallery G05二维查询新Node作者迁移
author: [Codex]
created_at: 2026-11-01
updated_at: 2026-11-01
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-021, ag-examples/PLAN-008]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node2d-queries.md]
touched_goals: [GOAL-008]
affects: [g05-2d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-009：G05/2d segment与sweep迁入Node作者形式

## 0. 变更摘要

固定消费[UI021](../../../../auto-ui/docs/plans/021-autographics-node2d-queries.md)实际交付，将g05/2d的segment(v3)、sweep(v4)与reach20→10对照改为普通use、node/model/view-2d/on/Life.Tick和具名查询对象/结果。仍一个必需入口，变体不额外计数，原G05/3d不升级。

drafting r1、0/10，仅规划；不建树/生成项目或素材/构建/GPU/OS输入/agent。边界与前置见[分仓设计](../../../../auto-ui/docs/design/autographics/node-audio-hud-and-gallery-followups.md)。

## 1. 目标

1. 查询逻辑和actor/marker/door/point-marker绑定在局部Node内聚，可普通use拆文件/helper；作者不写ag_node_at/Run ordinal或手动app回调。
2. 原segment/sweep的输入/数值/空间/显式clearance/结果快照/实际展示保真，changed产生真实查询差异，不以source hash变了代替行为。
3. 原九类检查、14阶段/非空trace/保存导出与partial负控逐项迁新源；公开启动可明确选择segment/sweep/changed，完整单项包包含未迁移3D。
4. 上游固定delivery，内容不补引擎；迁移净增0，不影响当前6/21或其它入口直到实际交付。

非目标：3D查询、角色/新物理、无限射线/三角形精确碰撞、动态solid、G09/G12或引擎/SDK修改、新输入硬件路由/OS抢焦点、完整M2/ACE/AOT/ECS/发布、抬预算/删除旧验收。

## 2. 架构方案

模块工程与typed Node refs→固定021公共prepare→原v3/v4可执行Auto/scene/closure/identity→Gallery显式子入口/变体→公开CLI/Play/真实Host/GPU。业务移动/clearance/marker公式全部Auto；Rust检查器仅输入/读取与独立数值/像素oracle。

拟唯一实施/顺序复审树D:/autostack/.wt/ag-009/ag-examples、codex/plan-009-dev；引擎/SDK同组或scope内只读固定consumer，独占target/report。主检出仅簿记，禁止链接，清理先fresh guard。

## 3. 技术栈

现有examples/g05-queries/{g05-2d,g05-3d}、2d/{segment,sweep}.at与variants/segment-changed.at、tools/verify_examples.py::verify_g05、gallery_node_authoring.py、gallery.py/verify_packages.py及008工具/定向tests。

拟新增g05-2d/src/{segment,sweep,segment-changed,resources,components}.at或等价普通模块、generated/<variant>/、checks/node2d_queries/gallery_runtime.rs、tools/verify_node2d_queries.py、tests/test_node_queries.py和新固定021锁/acceptance-node2d.json。实际路径/CLI/role映射T-02按上游真实交付冻结，当前未创建。

## 4. 需求分析与背景调查

用户2026-11-01授权建立下一轮内容迁移计划，前文明确G05/2d与G09两入口，暂不实施。009认领查询，010认领精灵；无006/010完成前置，也不改变020/021在途合同。021硬等020实际交付，本内容再硬等021，不能追开发tip。

基线ag-examples d88243c、008交付8a01a34并清理c9c672c，12逻辑项/21入口、迁移6/21；auto-ui695ce0b，021仅草案。权威为本仓[首波Spec](../../specs/auto-graphics/gallery-node2d-basics.md)、[021合同](../../../../auto-ui/docs/plans/021-autographics-node2d-queries.md)、旧[segment](../../../../auto-lang/docs/specs/auto-graphics/segment-query-profile.md)/[sweep](../../../../auto-lang/docs/specs/auto-graphics/swept-aabb-profile.md)及原G05 README/metadata/源/verify_g05。

原2d源raw SHA：segment.at 02fd3678115c053dcc866c7ab8bd1a3feac897296acb903514de5ccb74aedfd0；sweep.at ed2d9fbbb51f5aa6c5a4f68f722029ca2405743eba6dd7751730035267f14e45；changed 87610d6aebbdd233a3809112d142dbc5a484c2e328f22f7fdf479c34604126de。verify_examples.py SHA00b298188027cc54c564aa508fa1dc1ba2f38505e37696b1300a049f058a2add。现metadata仅默认segment，无README声称的sweep variants字段；本计划补真实公共入口，不虚称旧启动已支持。

## 5. 详细设计

### 5.1 进入与有界先证

T-01核021独立final pass/冻结门/master delivery/Spec/清理、020共享组件接口/SDK7b987ca8的681内容锁和两图锁/实际generator/runner；核006/010/UI相关owner与3D旧锁可供给状态。历史SDK对象不可达只用受检固定副本，不替换tip。

T-02最多两种021支持的组织接法，先证明新segment/sweep/changed三个公开变体→真实Auto查询/marker/GPU，以及保存关开/离线包链。冻结§9语法/profile/CLI/geometry/roles/九义务→新probe映射、14阶段实际观察/独立数值oracle/费用/旧3D保持。无法等价则回021/规划，不在内容仓写lowering或删分母。

### 5.2 源、组织与数值保持

- 查询组件以具名actor/target/marker/door/point-marker引用组织局部model/view-2d/on；声明和helper普通use复用，不复制Godot式全局ID脚本。纯空间查询不强制character2d、跳跃/重力或G11触发器。
- 原场景全部位置/尺寸/颜色/绘制序、对象可见/parent和target成员按T-01快照保持。ID可由compiler生成，原node结果经identity角色映射与独立oracle对照；保原marker的hit/node/t/point/normal展示语义，不为新ID排序篡改期望。
- 输入沿旧spatial space/x/y而非Jump；segment每步input×60×dt，reach20；sweep请求input_x×100（原码不乘dt），clearance0.02、Auto显式裁距离/符号，overlap停止，零请求保原marker更新条件。changed只reach20→10，必须有实际结果/展示敏感性。
- 原finite f32、2D z=0、闭区间/signed-zero/零长/切线/inside/t0、实际nearest和同t Run序、X/Y法线，circle仍AABB；sweep固定朝向world AABB/Minkowski/start-overlap规则不变，不添隐形skin/slide。继承021误差界与GeometryUnavailable/ArithmeticNonFinite具名错误，不能异常当miss。
- typed结果仍全世界latest slot，不是Node私有永久快照。一次query后读取需保相对顺序，写actor后origin重读仍旧快照；不让呈现绑定重排query/getter/显式set。普通use helper不改变费用或跨callback寿命；错误旧token不能被隐式缓存掩盖。

### 5.3 九项原义务与追加证明

| ID | verify_g05原require族 | 新链关闭条件 |
|---|---|---|
| Q01 | segment probe passed | 新源v3真实probe结果/数值完整，非进程exit0冒充 |
| Q02 | segment phase14 | 14阶段各状态/几何结果完整，不能只写phase=14 |
| Q03 | segment trace非空 | trace含实际新source身份/查询hit/t/point/normal/节点，独立slab对照 |
| Q04 | segment SaveAs存在 | 实际导出并新增关开重开真Run，文件存在不是最终关闭条件 |
| Q05 | sweep probe passed | 新源v4真实有限体积查询/clearance/显示正确 |
| Q06 | sweep phase14 | 原14阶段与overlap/contact/nohit/原快照等底层义务承接 |
| Q07 | changed仍合法一致 | reach10真Run，改源不损坏绑定/保存后的项目 |
| Q08 | changed source hash不同 | 完整源绑定真变，另新增Q10实际hit/t/marker结果差异，不只hash绿 |
| Q09 | partial必须失败 | 实际缺阶段/partial报告非零拒绝，不能复用旧完整收据 |

Q10为追加实际行为差异，Q11为公开segment/sweep/changed选路正确；负控/新增组件和来源检查另计，不抵扣Q01..09。原一个verify_examples banner不是一项验收；底层所有原数值/窄相位/保存语义按021冻结映射保留。OS输入自动化暂停，新测试通过真实Host输入回放验证新源；历史硬件证明只有路由/依赖确实未变才具名复用，不伪造OS事件。若必需硬件义务无法闭合，保留gap交专项授权，不删项。

### 5.4 预算、严格消费与完整包

原cast8、sweep16、getter/变换/可见写原价与世界共享32不变；完整Tick计入力/移动/所有getter/marker/绑定费用，不能只拿查询本身的13/23草算。T-02真实32/33、初始化/主changed/sweep各分支与原VM/CPU/源码/managed/128节点包络验证，8ms目标分列；超额回规划，不改单位或免费缓存。

公开prepare只从作者src/资源闭包生成；segment/sweep/changed各为显式声明变体与正确v3/v4 mode，不在Gallery字符串替换产物。显式021 source-build锁/actual generator+runner/Cargo锁/toolchain/报告绑定，坏源/漏模块/错profile/过期closure/旧runner/empty/duplicate/partial oracle拒绝。旧root锁、3D源/scene/回执及其它项字节保持。

单G05 ZIP含新2d全部src/变体/生成物/闭包/新锁/工具/acceptance、原3d完整项目/旧锁/历史回执与过滤catalog/manifest。A→B实际2d全部变体Run/SaveAs重开/仅闭包冷再生；坏模块/source/record/lock→拒绝→精确恢复同入口真Run。B不借主检出/target/网络。

旧3D按未改内容/依赖/路由逐项hash与工具兼容检查，不把历史绿称为新3D Run；若受影响公共路径/混合包必须实际legacy inspect/Run但旧exact二进制缺失，T-01/02具名gap并保持必需项未闭，不删3D、不改旧锁或自动豁免。本Plan不负责将3D翻新。

迁移净增0，当前6/21仅在实际交付后增加g05/2d一个（届时按其它已落地计划重算），不因变体增加分母。006/010内容可平行准备，gallery.py/registry/package共享接线与收据刷新必须按owner短窗顺序合并；实际涉及的其它新入口在同基线上兼容，不写他计划target/报告。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node2d-queries.md | G05/2d旧v3/v4源→固定021新作者三变体/九旧义务＋Q10/11/来源与混合包 | 本仓沉淀实际内容消费，3D旧合同保持 | AC-01..06 |

## 6. 测试设计

拟tools/verify_node2d_queries.py --engine-root <fixed021> --generator <tool> --runner <exe> --build-record <record> --examples-root <A/B> --out <scope> --controls/--check-only、checks/node2d_queries/gallery_runtime.rs、tests/test_node_queries.py及定向共享tests；公共包门扩展--only g05显式新/旧路由。T-02冻结准确命令/非零case/超时，当前未运行。

| V/S | AC / owner_stage / T | 输入→真实路径/范围 | 区分oracle/关闭条件 |
|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/02/04 | 固定021、use/typed引用与三变体→prepare/registry/launch | Q11 mode/source正确，缺模块/错类型/profile/身份/空partial重复oracle拒绝，不靠文件名识别业务 |
| V-02/S-02 | AC-03 work T-03/05 | segment原场景14阶段+reach10→真实Auto/Host/GPU/trace | Q01..04/07/08/10独立slab/实际marker像素；hash-only/旧target位置/同t错序负控可区分 |
| V-03/S-03 | AC-03 work T-03/05 | sweep原请求/overlap/clearance/写actor后重读origin→实际Auto | Q05/06原Minkowski/接触/快照语义，Auto移动与GPU对应，不重复dt或自动slide |
| V-04/S-04 | AC-04 work T-05 | partial/旧token/32与33/完整Tick/Run-Pause-Step-Stop-fresh | Q09、原额与同callback顺序/旧Run隔离保持；无免费getter/绑定费豁免，OS证据如实 |
| V-05/S-05 | AC-05 work T-06 | 完整混合包A→B三变体/SaveAs/冷闭包/坏件修复 | 新2d真Auto/GPU与重开后可用，旧3Dclosure/路由/锁完整；必需legacy运行缺失不充绿 |
| V-06/S-06 | AC-06 work T-04/06 | 共享工具/新Ready/旧3D与其它逻辑项内容指纹/定向旧消费者 | 净增0、原scene/source/素材/锁/历史回执不变，身份和报告实际匹配，无越权升级 |

work自查→同树独立上下文final review→merge冻结门，本轮不创建agent/chat；只测新增/受影响完整定向集与必要负控，无全AG/根Cargo。GPU/窗口重型门机器单实例，OS抢焦点自动化仍暂停。

临时consumer/SDK/target/ZIP/log/PNG唯一D:/autostack/plan-artifacts/plan-009/ag-examples/，开工登记owner/用途/在途；禁止attachments含md。合同/SD/命令exit/证据/移交摘要折Plan§9；merge对账全部实际输出后删自有scope/构建物，仅具名未解决问题按owner/理由/关闭条件登记持有，不覆盖同号外仓scope/派生JSON。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 021/008实际delivery、依赖/身份/资源与有界真实整链先证，不在内容补引擎 |
| AC-02 | work | 普通use/局部Node/具名refs活源、三公开变体/严格准备启动，V-01 |
| AC-03 | work | Q01..08/10/11与原14阶段底层数值/展示保真，独立f32/GPU对照，V-02/03 |
| AC-04 | work | Q09、原额/VM/生命周期/typed结果时序与OS边界准确，V-04 |
| AC-05 | work | 单完整G05混合包A→B/冷再生/SaveAs重开/坏件恢复，不遗漏3D，V-05 |
| AC-06 | work | 共享工具定向兼容、旧3D/其它内容/锁/回执保持、净增0，V-06 |
| AC-07 | review | 独立逐AC/V/S/SD/九旧项/遗漏/格式/warnings复审绑定提交，零未处置finding |
| AC-08 | merge | 冻结定向门或有据复用、实际合master/本仓Spec/归档导航与准确迁移数 |
| AC-09 | merge | fresh guard/clean/祖先核后清树分支空组、全路径材料删除/登记、10任务计数准确 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与验证 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 后续启动、021实际交付 | 核固定consumer/SDK/旧3D供给与owner，建唯一ag-009树/冻结基线 | AC-01 | [x] |
| T-02 | work | T-01 | 最多两接法segment/sweep/changed完整先证、冻结Q映射/CLI/计量/包 | AC-01..06 | [x] |
| T-03 | work | T-02 go | 原2d三变体迁普通模块/Node局部状态/资源，生成物再生，V-02/03 | AC-02/03 | [x] |
| T-04 | work | T-03 | 固定021锁/显式三变体、strict registry/Ready/启动/包及旧3D保持 | AC-02/06 | [x] |
| T-05 | work | T-04 | Q01..11真实Auto/独立数值/GPU、原预算/寿命/负控，V-02..04 | AC-03/04 | [x] |
| T-06 | work | T-05 | 混合包A→B/保存重开/冷再生/修复/定向兼容、SD移交折Plan | AC-01..06 | [x] |
| T-07 | review | T-06 | 同树独立final逐项复审，finding回work，pass标merge门pending | AC-07 | [x] |
| T-08 | merge | T-07 pass | 冻结最终提交/输入、定向门/有据复用后实际合master | AC-08 | [x] |
| T-09 | merge | T-08 | 本仓SD/来源/归档导航、九义务摘要与真实迁移计数，不写派生JSON | AC-08/09 | [x] |
| T-10 | merge | T-09 | fresh guard清树分支空组、输出全对账/删scope/登记与最终计数/hash | AC-09 | [x] |

## 9. 复审记录

2026-11-01 / stage: new / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / outcome: blocked（021尚未实际交付） / next: 后续用户启动且021交付后T-01/T-02。0/10，仅规划；原九类require已静态枚举，无新源/工具/素材/探针、构建/GPU/OS或agent，未运行新验证。本计划不是原G05旧功能未完成，而是其新作者形式迁移。

2026-11-01规划预检：四合同0..10节、各10任务及work/review/merge归属、006保8AC/其它各9AC、各6组V-S/1SD与drafting0/10通过；新增正文/共同设计32个本地链接可解析，本仓编号独占分配后复扫唯一（UI下一024、AG下一011），依赖无环。G09原18名与G12音频原8名逐字各保留一次，G05原九require族保留；均是静态合同检查，不是新实现/可行性go/独立终审。本轮未创建实施树或提案Spec、未运行新增产品验证。

2026-11-01 / stage: work / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / round: 1 / outcome: pass（T-01完成，1/10） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / base_commit: 1a538b6（master） / code_commit: 无实现（仅树建立与簿记） / dependency_revisions: auto-ui@1bec52f（021交付ff-only落master tip，detached固定consumer，docs/specs/auto-graphics/node2d-queries.md sha256 0d930490…与021 merge收据逐字一致）、auto-lang@b1a4871aa（021时代构建pin，master祖先） / task_ids: T-01 / evidence: ①021交付核=archived/021-…md §9 merge pass收据（landed 1bec52f无merge commit、canonical spec逐字、cleaned c65a018、10/10、AC-01..09关）；②008交付核=archived/008-…md（master 8a01a34、archived 248018a、cleaned c9c672c、净增0）；③冻结基线复验=本仓1a538b6四raw SHA全匹配§4（segment 02fd3678/sweep ed2d9fbb/changed 87610d6a/verify_examples 00b29818）；`python tools/gallery.py validate --all` PASS 12逻辑项/21入口/6锁；④旧3D供给=g05-3d源/scene/资产与root engine-lock.json（plan875 8b12632d、sdk_pin 7b987ca8/681）字节原样；⑤owner=006在.wt/ag-006他会话（1/10）、010 drafting无树、UI022 ui-022组；共享gallery.py/catalog接线按D-04合并短窗协调；⑥供给链=固定consumer树内node2d-lower --profile queries-2d（pilot独立workspace，组内auto-lang sibling解析）+driver prepare_sdk（.sdk-source自git对象生成）→cargo build --locked --offline --bin autographics-authoring（driver README §prepare） / blockers: D-03具名核结论=旧exact runner（root锁pin 498ce814）本机不存在（全plan-artifacts/各worktree仅open-g11-2d遗留39a8e27b不匹配）；若混合包必需legacy实际Run则保持gap不豁免，T-02冻结受影响路径清单 / next_responsible_role: work（T-02有界先证）

2026-11-01 / stage: work / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / round: 2 / outcome: pass（T-02完成，2/10，56/56探针oracle绿） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / base_commit: 1a538b6 / code_commit: 无仓内实现（探针在plan-artifacts暂存） / dependency_revisions: auto-ui@1bec52f / auto-lang@b1a4871aa / auto-web@ec9c4ba（.sdk-source=仓内sdk/frozen 681文件固定副本，7b987ca8历史对象已不可达，仅用受检副本未换tip） / task_ids: T-02 / evidence: 探针receipt=D:/autostack/plan-artifacts/plan-009/ag-examples/probe/receipt.json（56 oracle 0失败，含13条trace checkpoint） / 冻结记录：①组织接法=唯一接法即root-scoped普通模块（021 lab形；components合同强制恰一character2d+恰一camera2d→字符行恒首，序数轴无第二接法自由度），src/{segment,sweep,segment-changed}.at+7模块；②行映射=legacy序数n→新序数n+1（ag_node_at(k)→新序数k+1的具名实例）；③相机=bounds(-400,-190,400,190)+view(800,380)逐字复现legacy默认800x380原点1:1视图，GPU实测映射world(wx,wy)→canvas(wx+400,190−wy)（marker中心实测310.0,130.0=oracle精确值）；④CLI=CPU会话SourceSnapshot/Objects2V1+scene内嵌world副本(scripts/<sha>.at)载入路径，公共runner exe已建（autographics-authoring fefbd349ece42d02…，rustc栈32MB，--locked --offline，来源sdk/frozen受检副本），legacy --segment-check/--sweep-check与14阶段OS结构不属新链（021 §7），OS输入阶段具名pending不伪称实跑；⑤计量=segment 13空间计费/tick×120、sweep 23/tick（16+6getter+origin重读），VM守护steps 3334<100000、slices 4≤120，整tick墙钟稳态avg 734-763us max 951-969us<8000us（冷启tick 722-898us分列报告）；⑥Q映射实证=Q01/05=CPU+GPU双链独立f32 oracle全吻合（起点闭区间切触t=1.0/节点2、tick21边界t0、内部t0、tick64 miss、tick66远目标t1接管、X法线±1、垂直输入miss）；Q02/06=运行时等价观测全绿（render-only settle零tick、单Step恰一tick、暂停零推进、20轮Stop/fresh重建绿）+OS阶段具名pending；Q03=13 checkpoint含hit/node/t/point/normal对oracle；Q04=导出副本重开真Run绿+坏字节载入具名拒绝(closure identity+sha)→精确恢复→重跑绿；Q07=changed两变体绿；Q08=world sha 5783bee9…≠48c8ba5e…且场景几何相同+GPU真实像素差；Q09=stale具名13/错kind具名13/第33计费sticky 10/坏闭包载入拒绝四负控全过；Q10=reach20 t=1.0 hit(marker -90)vs reach10 miss(marker -105)+GPU 15px位移(310→294)；Q11=三显式根正确v3 cast/v4 sweep/reach10原语；⑦关键语义发现=原场景隐藏point-marker与sweep mover起始Minkowski重叠，visible_only=1过滤使其不 obstruct（独立oracle初版漏visible过滤而误报blocked，真链行为正确，已按legacy过滤修正oracle）；⑧旧3D/root锁/其它入口零触碰 / next_responsible_role: work（T-03仓内迁移）

2026-11-01 / stage: work / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / round: 3 / outcome: pass（T-03完成，3/10） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / base_commit: 1a538b6 / code_commit: 1aa13c3 / dependency_revisions: auto-ui@1bec52f / task_ids: T-03 / evidence: ①src/11个普通use模块（segment/sweep/segment-changed三根+spectator/runner/target/marker/door/point_marker/far/resources组件）落仓，legacy v3/v4文件（segment.at/sweep.at/variants/segment-changed.at/scene.agscene）移除（原raw SHA已冻结于§4，git历史可溯）；②generated/{segment,sweep,segment-changed}/{world.at,scene.agscene,identity.json,closure/9}由固定生成器a6c104d7从仓内src再生，与探针产品byte-identical（diff -r全零，world sha 5783bee9/fe4a4cc2/48c8ba5e）；③56-oracle oracle harness对仓内generated复跑全绿（receipt-repo.json rc=0）；④g05-3d/root锁/其它入口零触碰（git diff仅g05-2d路径）；行尾=LF（autocrlf=input下工作字节=blob字节，收据绑定稳定） / next_responsible_role: work（T-04接线）

2026-11-01 / stage: work / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / round: 4 / outcome: pass（T-04完成，4/10） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / base_commit: 1a538b6 / code_commit: 5491b2e / dependency_revisions: auto-ui@1bec52f / task_ids: T-04 / evidence: ①engine-locks/auto-ui-021.json source-build锁（consumer 1bec52f=021交付ff-only tip、sdk_pin 7b987ca8/681文件=sdk/frozen受检版本化快照并记录历史commit对象不可达、workspace blob锁e8ff25eb/d7738d27/bc7287b5、generator a6c104d7/16220160B queries-2d、runner fefbd349/91127808B、语言依赖auto-lang@b1a4871aa/auto-web@ec9c4ba、identity.authoring_spec=node2d-queries.md sha 0d930490）；②example.json g05/2d=显式三变体variants（segment默认+sweep+segment-changed，各scene+world对，engine_lock=auto-ui-021.json，acceptance_receipt=acceptance-node2d.json，api=objects2d）；③gallery_node_authoring.py注册表新g05/2d条目（39个required oracle名唯一、覆盖Q01..Q11+BUDGET、validate_lock消息泛化）；④g05-2d/README-node2d.md（布局/展示语义legacy parity/操作命令）；⑤gallery.py打包扩展=021锁包携带checks/node2d_queries+test_node_queries.py+verify_node2d_queries.py（仅当021锁在包内，008-era包清单不变）；⑥tests/test_node_queries.py 15用例OK（注册表pin/声明变体对真树validate通过/绑定三元组/角色映射+1/closure=src字节/declared_sources全盖/收据严格性五负控/篡改检测）；⑦gallery validate --all=仅剩acceptance-node2d.json未落（T-05产物，预期中间态）；旧3D/root锁/其它入口零触碰 / next_responsible_role: work（T-05全量验收）

2026-11-01 / stage: work / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / round: 5 / outcome: pass（T-05+T-06完成，6/10，work全项完成→execution_done） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / base_commit: 1a538b6 / code_commit: a0beb8d（T-05验收）+T-06提交 / dependency_revisions: auto-ui@1bec52f / task_ids: T-05, T-06 / evidence: ①T-05=tools/verify_node2d_queries.py全绿（--controls 5控制组+39/39 oracle+49源绑定，receipt=previews/g05-queries/acceptance-node2d.json，--check-only逐字节可复现；控制组=3变体再生byte-identical/mutation移动world+scene/缺模块定位拒绝无半写/仅闭包A→B冷再生/篡改检测+generator id绑定）；②三公共变体真launch（公共CLI --open --behavior --behavior-api objects2d + scripts/<sha>.at物化，021 runner fefbd349）：segment/sweep/segment-changed frames=30 error=null rc=0×3；③gallery validate --all PASS 12逻辑项/21入口/6锁；④测试面=新test_node_queries.py 15 OK+存量test_gallery 86 OK(1 skip)+test_node_authoring 26 OK（36义务不变式按019条目scope保持意图，009条目不稀释）+test_g11_node2d 18 OK；⑤T-06=verify_packages --only g05全绿21项PASS（93文件ZIP+manifest 92 hash、混合链文件在包、A/B双位置validate+6次真launch、3变体closure冷再生逐字节、4件坏件拒绝→精确恢复、双向错引擎拒绝、legacy g05-3d源/scene/GLB/root锁/历史回执指纹逐字节=repo）；⑥SD-01候选=docs/specs/auto-graphics/gallery-node2d-queries.md（worktree内prepared，merge落位）；⑦行尾治理=工具/回执写LF字节，规避008收据重绑教训；⑧D-03处置=旧3D fingerprint-only、gap保持具名不豁免 / AC核对=AC-01✓AC-02✓AC-03✓AC-04✓AC-05✓AC-06✓ / next_responsible_role: review（T-07同树独立final复审）

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 021实际typed query/输入/变换时序与准确CLI/身份 | 已闭合：T-02按1bec52f交付实测冻结（typed getter/输入/input.space==2门/变换place-shift-show-world、scene内嵌sha载入、identity链）；不追开发tip |
| D-02 | 原14阶段/marker数字与新具名角色映射、完整Tick成本 | 已闭合：T-02实测冻结（序数+1映射、marker公式值-90/-105与GPU 310/294实测、13/23计费、VM 3334/4、稳态<1ms<8ms帽）；14阶段OS部分具名pending |
| D-03 | 混合包受影响旧3D路径及exact runner可用性 | T-01具名核：旧exact runner（root锁pin 498ce814…）本机不存在（仅open-g11-2d遗留39a8e27b不匹配）；T-02冻结受影响路径清单，必需legacy实际Run缺失保持gap，不自动豁免/删入口 |
| D-04 | 006/010共享registry/package owner与OS边界 | T-01/04按真实diff协调短窗；必需硬件证据缺失另请求专项授权 |

2026-11-01 / stage: review / review_scope: final / reviewer_identity: 独立general-purpose子代理（本会话派生的新上下文，未参与实现；限制=同宿主模型，裁决从工件与自跑证据重构而非执行者摘要） / plan_id: ag-examples/PLAN-009 / plan_revision: 1 / outcome: pass（3 minor findings当场回work修复并复验） / worktree_path: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / reviewed_commit: 3a58eb9（修复提交4178c44 docs-only） / base_commit: 1a538b6 / dependency_revisions: auto-ui@1bec52f（spec sha 0d930490复验） / spec_inputs: docs/specs/auto-graphics/gallery-node2d-queries.md候选（评审绑定）+auto-ui node2d-queries.md 0d930490 / acceptance_results: AC-01..07全pass（AC-07=本评审）；评审者自跑=三变体再生byte-identical（含identity.json product字段）、verify --check-only 39/39 rc=0、validate --all PASS 12/21/6、测试86+26+18+15 OK、包门21 PASS（经git archive只读副本运行，worktree零写入）；基线核=HEAD 3a58eb9 clean、diff恰为16声明面、g05-3d/root锁/catalog/其它previews diff空、基线4 raw SHA复验匹配 / pending_closeout_gates: 落地后统一门（merge所属：ff-only落master后landing观察/归档/清理，本仓无驻留生产二进制交付面） / findings: R1-01(minor,README把OS pending记在回执而回执无pending标记)→已改引plan/spec并声明回执不主张；R1-02(minor,spec引用T-02点值而T-05 run avg差1us)→改为逐run出处+<8000us合同断言显式；R1-03(minor,§8 T-03/T-04框未勾)→已勾；三修复后复验=diff仅两docs文件、declared_sources 49个不含README.md/spec、validate PASS、test_node_queries 15 OK / evidence: 评审全文锚定于收据行；评审输出目录=plan-artifacts/plan-009/ag-examples/review-out/（瞬态） / next: merge（T-08）

2026-11-01 / stage: merge / plan_id: ag-examples/PLAN-009:r1 / outcome: pass（进行中→archived 前各检查点如下） / worktree: D:/autostack/.wt/ag-009/ag-examples / branch: codex/plan-009-dev / prepared: 复审基线3a58eb9+docs修复后裔4178c44（diff恰两docs文件，implementation/依赖零变化，declared_sources 49个不含两修复文件）；canonical Spec候选已随T-06在worktree提交 / rebase: master前进（6d289ab并发plan-006 docs，仅006计划文件，与分支零文件交集）；rebase后旧→新映射 1aa13c3→d9437ee、5491b2e→a039891、a0beb8d→1f4a661、9ec1ae9→dab9b57、3a58eb9→eedd9f7、4178c44→062081d，git range-diff 6/6全等（安全重写证明）；rebased tip复验=gallery validate PASS+verify --check-only fresh receipt匹配（LF行尾治理生效，无008式hash重绑） / landed: 主检出 git merge --ff-only codex/plan-009-dev → master tip=062081d（无merge commit） / canonical_verified: docs/specs/auto-graphics/gallery-node2d-queries.md sha256 60e0f1513a0b4f4a76f9cc0561a635a6c4215017780e185c658fe24877603015 @ 062081d（SD-01评审绑定候选逐字落位） / 落主smoke: gallery validate --all PASS 12逻辑项/21入口/6锁、test_node_queries 15 OK / next: archived→cleaned

2026-11-01 / stage: merge / plan_id: ag-examples/PLAN-009:r1 / outcome: pass（archived） / archived: 本文件git mv至docs/plans/archived/009-autographics-gallery-node2d-queries.md，status:archived，内链按归档父目录+1深度修复（../../specs/、../../../../auto-ui|auto-lang/）；SD-01=docs/specs/auto-graphics/gallery-node2d-queries.md已随062081d落位canonical（sha 60e0f151…）；九义务摘要=§7映射表+spec §1（Q01..Q09原族+Q10/Q11，OS阶段具名pending）；真实迁移计数=12逻辑项/21入口不变（净增0），Node作者形式迁移进度6/21→7/21（g11/2d+008五入口+本计划g05/2d）；registry/.retention刷新与plan-artifacts删除见cleaned收据；不写派生JSON（PLAN-106） / next: cleaned（T-10）

2026-11-01 / stage: merge / plan_id: ag-examples/PLAN-009:r1 / outcome: pass / consolidated: PLAN-009:r1 全检查点实证——prepared=复审基线3a58eb9+docs后裔4178c44（源绑定零变化）；landed=rebase 6/6 range-diff全等→ff-only master tip 062081d无merge commit，落主smoke=validate PASS 12/21/6+test_node_queries 15 OK；canonical_verified=docs/specs/auto-graphics/gallery-node2d-queries.md sha256 60e0f1513a0b4f4a76f9cc0561a635a6c4215017780e185c658fe24877603015@062081d（SD-01评审绑定候选逐字落位；引擎能力边界=auto-ui PLAN-021 node2d-queries.md 0d930490，本仓只沉淀内容消费）；archived=docs/plans/archived/009-…md status:archived（内链按归档深度修复，git mv+提交）；cleaned=四树fresh wt-guard全clean（ag-examples/auto-ui@1bec52f/auto-lang@b1a4871aa/auto-web@ec9c4ba）→worktree remove×4（三依赖树各自repo注销）+branch -d codex/plan-009-dev（was 062081d已landed）+空组ag-009 rmdir+worktree list余2项（本仓主检出+他会话ag-006组）；plan-artifacts/plan-009全删（delete-at-merge 2026-10-31：探针/验收/包门证据已折入本文件§9，generator/runner二进制属计划内受控重建随scope消亡，engine-locks/auto-ui-021.json记录其sha/构建方式供本机复建）并刷新.retention/policy.json（ag-examples/plan-009 deleted，唯一具名hold=D-03旧exact runner缺失，owner=user，closure条件记录在案）；registry 009行=archived/deleted无未决holds；交付后观察=本仓为内容/示例库，无驻留生产二进制/daemon/web bundle交付面（008同例），021 source-build模式generator/runner按锁记录受控重建；批量回归due核=本仓无.last-batch-regression.json程序（属auto-lang），009非5倍数，不适用。10任务10/10完成，AC-01..09全关（AC-08=落master+Spec+归档+计数，AC-09=fresh guard/清树/全对账），交付commit 062081d；迁移进度7/21（g11/2d+008五入口+本计划g05/2d），净增0（12逻辑项/21入口不变）；OS探针阶段=D-04具名pending（专项授权，不删项）。
