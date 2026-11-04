---
plan_id: PLAN-018
status: archived
feature_name: AutoGraphicsGalleryG04双维编辑教程Node迁移
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-04
plan_revision: 1
current_step: 6
total_steps: 10
depends_on: [auto-ui/PLAN-040]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node-editor-tutorials.md]
touched_goals: [GOAL-008]
affects: [gallery-g04]
---

# PLAN-018：G04二维/三维编辑教程Node迁移

## 0. 变更摘要

将G04两个旧JSON编辑教程的活作者源改为普通Auto Node/use纯声明，保每个工程原有双维对象及原编辑验收。公共纯声明混合编辑/项目化验证能力由[UI040](../../../auto-ui/docs/plans/040-autographics-node-editor-projects.md)交付；本仓不修引擎或冒称公共游戏指针API。净增入口0，迁移+2：当前19→21；若AG017先交付则20→22，交付时按活源实算。[共同设计](../../../auto-ui/docs/design/autographics/m2-editor-and-release-convergence.md)。drafting/r1、0/10，仅规划。

## 1. 目标

1. g04/2d、g04/3d均由Node/use/具名图元资源为初始作者源，behavior:null、无用户VM/假角色/空Tick；保editor-tutorial能力类E。
2. 原全部对象/原几何/颜色/显隐/顺序与编辑操作保真；两工程本身都含二维和三维对象，不按入口名删另一维。
3. 原九require、二维20/三维34阶段相关能力和正常启动/部分执行拒绝全部承接，新生成教程自己的选取/拖动/保存重开/SaveAs和图像证据齐。
4. 完整G04双入口包与固定引擎/工具/原素材许可、公开启动和A→B离线搬迁/冷再生/坏件恢复；作者基线与用户编辑副本界限清楚。

非目标：Auto源反向写回/可视化脚本编辑/泛化UI内嵌场景、新物理/角色/运行相机/游戏事件、修改AG016/017合同/其它Demo锁、跨端/ACE或增加Gallery逻辑项。

## 2. 架构方案

`examples/g04-editor/g04-{2d,3d}/src/*.at`→040实际交付的公共生成路径→generated场景/identity/closure→受检gallery公开启动→显式创建可编辑副本→原Editor/实际Auto拖动/Renderer/Storage。作者与生成基线固定，用户编辑副本保存独立接受态；不伪造生成一致性回执，不暗中让拖动改源或再生覆盖用户文件。

拟唯一树`D:/autostack/.wt/ag-018/ag-examples`、`codex/plan-018-dev`，本轮不创建。T-01可独立准备；T-02完整迁移等040实际delivery/Spec/准确工具/独立final证据，不读tip。不等待AG016/017整项；共享gallery/packager/注册短窗，源码目录不互写，GPU/窗口焦点/音频重门单实例。

## 3. 技术栈

实有`examples/g04-editor/{README.md,example.json,g04-2d/scene.agscene,g04-3d/scene.agscene}`、`tools/{gallery,verify_examples,verify_packages,gallery_node_authoring}.py`。verify_g04为2d实际项目20阶段、3d默认文档34阶段+项目smoke，README仍称3d17阶段需更新为实际34但不得删除旧收据。

拟新两project的src/generated及`tools/verify_node_editor_tutorials.py`、`tools/verify_g04_packages.py`、`checks/node_editor_tutorials/`，新固定消费锁/路由与活回执按040实交付后冻结；T-03/04建立真实入口。UI040若复用039静态路径，本内容依其实际确认的消费合同，不强求新profile名字。

## 4. 需求分析与背景调查

用户2026-11-03要求下一批规划；允许计划/设计/路线/导航，不授权实施/建树/复制素材/构建/OS自动化/agent。规划基线ag-examples `139e41d0da3c02af59bbd1009f14eaffe7134cd4`，auto-ui `f83fd06f1b924fce98bd1f821bee9d413dfa8e7f`。AG016/017未开工（drafting/r1/0-10，无实施树）；UI035交付5903839e、039交付8f577a34，不能把其同实现会话final说成独立上下文pass，也不借导航一句话改已有内容合同硬门。

| 原输入 | SHA256 / 摘要 |
|---|---|
| g04-2d/scene.agscene | `28790828e1be57aa48f9ace37f9aecf06ee25fbc70198642945ddfa3badd191d`；6对象、无group/asset/behavior |
| g04-3d/scene.agscene | `94793187b183dfbcfe4bab738adb40d178b2df0c8be1d67cd3325f5b4be3154a`；5对象、无group/asset/behavior |

已读auto-lang `docs/specs/auto-graphics/{overview,editor-viewports,viewport-interaction,scene-play-session}.md`、UI `node-authoring-consumption.md`/039 Spec和相关lower/Storage/viewport代码。原两场景均有circle(-55,0)、quad(55,0)、player(-1.5,0,0)、mob(1.5,0,0)；2d另helper quad(400,-300)及circle(-400,300)，3d另cylinder(30,0,0)。完整对象表/数值由T-01冻结，不以此摘要替代原scene。

## 5. 详细设计

### 5.1 阶段、保真和作者组织

T-01不等040，核原九require/全部场景字段/许可/旧锁/回执、教程步骤与OS政策及输入证据差异；不消费提案端口。T-02锁040实交付后最多两等价作者接线先证，原纯声明双维项目实际生成/打开/编辑/保存可用，失败回引擎owner，不用专用JSON绕作者链。

普通use拆出公共纯视觉组件/具名材质或图元；根组织两个呈现出口（准确写法沿040冻结），不把UI view变体与同时呈现混为一谈。场景row/ID如改变必须逐项双向映射；二维等alpha数组绘制序/三维几何与原picking保持。原actor/player/mob在教程里是普通视觉对象，不强加character服务或运行摄像机。作者资源与模板可复用，不能新增无用model/on将场景变成VM档。

### 5.2 原九义务及新链编辑证据

| 原ID | 原verify_g04 require | 本计划关闭oracle |
|---|---|---|
| E01 | g04/2d viewport2d probe passed on project scene | 新作者生成的2d项目实际Editor/Auto/GPU导航/选择/拖动，身份绑定该项目 |
| E02 | g04/2d phase20 | 原20逐阶段实际证据，原输入/取消/导航/像素义务不减；未证OS阶段pending不算20/20 |
| E03 | g04/2d records≥2 | 原记录数量保留并检查实际阶段内容/来源/变更，不靠伪日志行数 |
| E04 | g04/2d partial frame must fail | 一帧未完成probe拒绝；输出缺阶段/错来源同样不可充pass |
| E05 | g04/2d normal-launch smoke passed | gallery公开入口用锁定runner正常打开项目，不注入私有probe flags |
| E06 | g04/3d viewport3d probe passed | 原默认文档probe作旧对照保留；新增Node教程项目自身实际编辑/保存证据，不能只默认文档绿 |
| E07 | g04/3d phase34 | 原34/完整阶段集合、grid-composite/grid-occlusion/auto-drag/save-reopen/focus-cancel/play-restore/cross-button-capture保持，17旧说明订正不改分母 |
| E08 | g04/3d partial frame must fail | 原未完成/缺阶段/错project/错runner均拒绝 |
| E09 | g04/3d normal-launch smoke passed | 新3d项目实际公开正常启动与所见原内容 |

另外两项目都须新链保存→关开→inspect/实际GPU/再Run与Stop、SaveAs新根、编辑变化可观察/UndoRedo/取消一致。原2d20probe没有保存阶段，须补充独立项目持久化。二维/三维编辑项目均验证原pan/zoom/grid/snap/pick/drag及实际Auto候选，不能用Node解析或截图代编辑。

保持现有OS键鼠/焦点自动化暂停；非抢焦点路径可测实际Editor/Auto/离屏GPU但与真实OS输入分列，手工逐原步骤绑定项目/runner取证可补真实交互。必需OS阶段无法取证则相关AC保持未完成，不扩用AG009旧具名pending当此Plan豁免。

### 5.3 基线/副本、预算与离线

作者源/closure/生成基线是只读再生来源，教程指引先公开SaveAs或经040确认的显式流程创建独立可编辑副本；保存的是用户编辑接受态，不暗写源/Ready回执。故障/取消不覆盖原文件；修复后必须重新打开该副本验证位置/像素，而不是重开未修改基线。重新生成基线是另一步，不能无提示擦去用户副本。

原场景128节点、viewport导航/aux grid128线/16KiB、4096quad、3px阈值/snap、原Auto交互/VM/资源限额与owner边界保持，无新运行credit池。20轮打开/编辑/保存副本/Stop/关闭与资源history/外部pin最终释放，纯场景无用户VM。公共引擎/SDK681/双锁/工具/资源SHA均绑定准确实际来源，不换当前SDK。

完整单项G04 ZIP收齐两个入口的Node源/生成物/closure/固定消费工具/锁/许可/教程操作，B无生产者checkout/target/其它Demo/网络仍冷再生逐字节、两个项目正常打开编辑与保存搬迁再开。损坏/缺模块/错锁拒绝→精确恢复→同入口可用；未被修改的原历史scene/root锁/其它入口指纹保持。仅新活entry元数据/回执/显式路由改变，不批量跟升其它锁。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node-editor-tutorials.md | G04旧JSON→Node初始作者/纯声明双维编辑项目，原九义务/20与34/基线副本/完整包/证据范围 | 最后两编辑教程迁移，非游戏输入API或反向源码同步 | AC-01..06 |

## 6. 测试设计

新入口由T-03/04建立，以下拟执行：`python tools/verify_node_editor_tutorials.py --controls --engine <040runner> --generator <040lower> --out <本scope>`；`python tools/verify_g04_packages.py --controls ...`；`python tools/gallery.py validate --all`及共享路由/包工具真实受影响命名单测。GPU/窗口门单实例，不为日常merge跑全Gallery/全AG。

| case | AC | owner_stage | 入口与可区分oracle | 边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新verifier：两Node工程/全部原对象逐值/ID映射/无behavior-userVM；删另一维/替换player或漏helper的实际变异须红 | 不是仅Node存在/入口banner |
| V-S02 | AC-02/03 | work | 新checks＋040项目化入口：E01..09、原20/34逐阶段/实际Auto编辑与GPU、错默认场景/错row/部分输出拒绝 | OS输入与消息注入证据分层，未证不计pass |
| V-S03 | AC-03/04 | work | 新项目两维各真实保存关开/SaveAs/UndoRedo/取消、源基线hash不变/副本位置像素改变后保留；保存故障保护原内容→修复重开 | 无AST反向写回，不拿旧JSON报告代新链 |
| V-S04 | AC-04/05 | work | 20轮编辑副本/close/RunStop资源owner与外部pin/无静态mesh暖上传，原数值和grid预算边界 | 原纯场景，不为验证引入空用户VM |
| V-S05 | AC-05/06 | work | 完整G04 A→B两入口冷再生/独立编辑/保存搬迁再开，缺源/坏closure/错engine/generator拒绝→修复→同入口再开 | 不借其它Demo/绝对路径/producer缓存 |
| V-S06 | AC-05/06 | work | gallery validate/受影响注册与包单测，源/SDK681/两图/锁/许可/SD核；活源计数+2、其它源/锁/回执冻结 | 019统一锁更新另约，当前不预报22已完成 |

review必须同权威树不同上下文独立final，逐AC/原九项/diff/SD/遗漏延期workaround/告警、绑定r1与固定输入。没有agent授权不自动建agent，也不能用同实现会话重跑替代独立final。merge冻审后定向并集/实际来源核，原OS暂停仍保持。

## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 双入口纯声明Node/use活源、无用户VM/假角色，仍为编辑工具类E | V-S01 |
| AC-02 | work | 两工程全部原双维对象/数值/绘制与选择语义/具名映射保持 | V-S01/02 |
| AC-03 | work | 原E01..09/20-34及新项目自身编辑保存证据齐，部分/错来源真拒绝；必需OS未证阻止关闭 | V-S02/03 |
| AC-04 | work | 基线/用户副本不混、两维SaveAs/保存关开/取消恢复/20轮与实际owner成立 | V-S03/04 |
| AC-05 | work | 固定040实际交付/独立证据/原SDK681两图/预算、完整G04离线包/坏件恢复与其它pin保持 | V-S04..06 |
| AC-06 | work | SD候选/教程真实步骤/来源与活回执/按实际+2重数齐 | V-S05/06 |
| AC-07 | review | 同树独立上下文final逐义务/AC/SD与gap审查，finding闭环pass | T-07 |
| AC-08 | merge | 冻结门/来源核后落主，canonical/归档/实际迁移分子不改22分母 | T-08/09 |
| AC-09 | merge | fresh guard清树/分支/空组、全部输出对账/摘要折Plan/删scope，具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；可独立于040准备 | 原九义务/20-34/场景与许可/旧锁/OS政策/owner冻结；唯一树/scope登记 | AC-01/05 | [x] ✅2026-11-04 原九E01..E09逐名核自tools/verify_examples.py::verify_g04 L313-345（2d=项目scene 20阶段probe+partial拒+smoke；3d=默认文档34阶段probe+partial拒+项目smoke，README"17-phase"旧说明待worktree订正为34不改分母）；两scene SHA逐字节=§4（2d 28790828…/3d 94793187…），对象2d=6（circle(-55,0)/quad(55,0)/player(-1.5,0,0)/mob(1.5,0,0)/helper quad(400,-300)蓝/helper circle(-400,300)绿）3d=5（同前4+helper cylinder(30,0,0) scale(1,2,1)），全yaw/pitch=0、parent/resource=null、behavior:null、无groups/assets→零资产零新许可；root锁73e8d724+17锁逐件SHA全录（021=6e582575、039=f401ffe0），旧runner 498ce814本机缺失=AG009 D-03保持；gallery validate --all exit0（12逻辑/22入口/6锁/许可一致）；活源实算20/22（g12为项目根.at、g05为src/，仅余g04两维）→本Plan+2=22，D-03实算路径确认；owner=引擎auto-ui（PLAN-040交付@fc82061c归档/canonical node-editor-projects.md@1daa7111本checkout核验）/内容本仓；OS抢焦点自动化暂停=D-02具名pending（040评审OS层15行具名pending沿其计划）；040冻结夹具/产品=fixtures+generated-editor-projects/{g04-editor-2d,3d}（ID映射2d原→生成1→3,2→4,3→1,4→2,5→5,6→6；3d 1→4,2→5,3→1,4→2,5→3，与verify_plan040 MAPPING互逆核验一致）；唯一树D:/autostack/.wt/ag-018/ag-examples（codex/plan-018-dev，base f822aaa）+scope plan-artifacts/plan-018/ag-examples/登记.retention/policy.json in-flight |
| T-02 | work | T-01；040实交付/独立final/Spec/工具硬门 | 固定来源、最多两等价接线完整双项目先证、准确profile/CLI/ID映射，缺口回引擎owner | AC-01..05 | [x] ✅2026-11-04 040交付核=fc82061c为auto-ui master祖先+归档@1e9abb07+canonical node-editor-projects.md@1daa7111字节核验+独立subagent final pass在案（其评审收据，AC-01..06逐条）；组sibling=auto-ui@fc82061c detached+auto-lang@2f558fc9 detached（.wt/ag-018/）；SDK681 from-snapshot PASS+verify_source --sdk-only PASS（681文件/17本地包/479包closure）；源构建node2d-lower 43dbff1b/18,891,264B（pilot@fc82061c+auto-lang 2f558fc9路径解析）+autographics-authoring a8609f11/91,160,576B（driver sdk/frozen快照，RUST_MIN_STACK=16777216）；接线先证候选2/≤2全过：双项目exit0、scene.agscene+closure/main.at对040冻结产品字节等、identity.json仅provenance.product/consumer两串异（g05先例同形）、对原ag-examples scene逐值保真PASS（映射2d{g→o 1:3,2:4,3:1,4:2,5:5,6:6}/3d{1:3,2:4,3:5,4:1,5:2}与spec表互逆、schema/6、behavior:null、2D绘制序保序）；CLI五负控具名拒绝5/5；verify_plan040 --controls PASS+full PASS（再生2/2字节等+A→B冷再生字节等+原生2×60帧GPU smoke绿+篡改拒+恢复绿，runner a8609f11）；driver node_editor_projects 7/7绿（7.92s单线程，含20/34阶段表全覆盖、SaveAs副本所有权、保存故障、20轮owner结算——include_str!消费冻结夹具字节=本Plan交付产品字节）；D-01已关闭（准确profile=editor-projects、CLI=--profile/--entry/--out、ID映射冻结核验）；证据plan-artifacts/plan-018/ag-examples/t02-wiring/{wiring-proof.log,negatives.log,产品} |
| T-03 | work | T-02 go | 作者模块/双生成工程/040新消费锁与显式活路由，原历史/其它pin不动 | AC-01/02/05 | [x] ✅2026-11-04 commit 4a6486f：g04-2d/g04-3d src/main.at（=040夹具字节，behavior:null纯声明）；generated/editor-projects产品由钉定generator落入工作树（scene+closure对040冻结产品字节等，identity仅provenance两串异=g05先例）；engine-locks/auto-ui-040.json（040交付钉fc82061c/canonical 1daa7111/SDK681快照/workspace_locks 40hex d396672d+21471d7f/generator 43dbff1b/runner a8609f11/source-build记录+五负控+regeneration_control）；example.json两子入口经variants显式路由040锁+各自身收据文件（validate要求收据恰单子入口）；gallery_node_authoring注册LOCK_040常量+E2D/E3D义务族+g04/2d、g04/3d条目（同019/021/022/030/034/039严格度）；两项目README-node-editor.md（作者源/生成/冻结ID映射/基线副本边界/教程步骤）+顶层README 17→34订正（旧收据保留）；checks/node_editor_tutorials/README.md义务绑定表；原schema/4 scene/root锁/其它17锁零改动 |
| T-04 | work | T-03 | 新verifier/checks/原九项与20-34/项目化Auto与GPU/保存负控，必需未证具名待闭 | AC-02..04 | [x] ✅2026-11-04 commit ae43dc0：tools/verify_node_editor_tutorials.py（--controls无引擎腿+--engine/--generator/--driver全量腿）：V-S01产品对原scene逐值保真2/2+无用户VM（无world.at/scripts、closure==src字节）+四变异（删维/漏helper/错值/换kind）先降低后保真必红；E11再生字节等2/2+040冻结交叉核2/2；CLI五负控具名拒绝5/5；全量腿=runner 60帧smoke绿2/2（E05/E09）+产品字节篡改载入拒+精确恢复绿（2/2）+错来源负控（legacy schema/4 sha≠产品sha拒绑定2/2）+driver node_editor_projects 7/7绿（E01/E02/E03/E06/E07/E10：2D nav/grid/pick/drag/undo/redo/cancel+GPU、3D grid/occlusion/axes/snap/save-reopen/play-restore、20/34阶段表、SaveAs副本/故障/20轮owner，include_str!字节=交付产品）+两收据落previews/g04-editor（2d 17行=7E+10neg_、3d 11行=6E+5neg_、runner=锁钉a8609f11、sources经declared_sources 6文件逐hash）；E04/E08诚实改名partial-evidence-rejected（1帧部分probe拒需真实OS输入=D-02具名pending不claim；已执行腿=截断载入拒/保真变异拒/错源绑定拒）；gallery validate --all PASS；test_node_authoring 26/26绿+新tests/test_node_editor_tutorials.py 6/6绿；test_gallery失败名集与master逐名同（15预存在g10/g09/g11路由面，本diff未触）；收据12源hash对提交字节逐等+fresh archive检出validate PASS（防自物化新检出类缺陷） |
| T-05 | work | T-04实际门满足 | 完整双维G04包A→B/冷再生/编辑保存搬迁/坏件恢复/20轮owner与共享工具定向验证 | AC-03..05 | [x] ✅2026-11-04 commit 2b9e49b：tools/verify_g04_packages.py 24腿全绿（证据plan-artifacts/plan-018/ag-examples/t05-packages/）——manifest完整性+editor-projects必载文件、A/B两处validate、双入口真启动×两地（report绑pin runner）、closure单独冷再生字节等2/2（identity仅provenance两串差）、六类坏件拒+精确恢复（src/scene/closure/identity/收据/锁runner钉）、双向错锁拒（040 runner于021锁拒/越pin于040锁拒）+未声明变体拒2/2、**编辑保存搬迁再开腿**（Host+Storage经锁定driver树：从B产品编辑→清洁保存独立副本→关闭重开保编辑→文件系统搬迁后再开仍保，基线文件字节不变）、随包verifier自B --controls重跑绿；gallery.py cmd_package加040分支（随包checks/node_editor_tutorials+单测，沿022/027/030/039先例）；冻结面git-diff对base f822aaa仅新040锁（root锁/17锁/legacy scene/历史回执/catalog零改动）；20轮owner=driver电池twenty_round测试（T-04）+包级搬迁腿；legacy场景仅指纹主张（AG009 D-03）、OS层D-02不claim |
| T-06 | work | T-05 | SD候选/教程操作/来源/证据摘要与活源实际计数，不预加未完成AG017 | AC-05/06 | [x] ✅2026-11-04 commit 4cb297d：SD候选docs/specs/auto-graphics/gallery-node-editor-tutorials.md落worktree（范围/双维保真+冻结映射/E01..E11义务映射含D-02具名pending/准入身份/包A→B/provenance）；README合同段19/22→22/22实算导航（AG-016@55c39a2/AG-017@273b070已交付归档、AG-018本计划、AG-019下一批具名、AG009 D-03+D-02持开）；catalog标题全迁移化；活源实算22/22（树实测，零净增入口）；教程操作步骤在两项目README-node-editor.md+checks绑定表（T-03已落） |
| T-07 | review | T-06 | 同树独立final及finding修复后同员复核 | AC-07 | [x] ✅2026-11-04 独立fresh-context subagent final（agent_f6ff4250，无实现会话记忆，裁决全自主重跑重建；2,460,770 tokens/59工具调用/约9分钟）@4cb297d：**PASS**。自跑命令7组全绿：validate --all PASS；单测6/6+26/26；全量verify PASS（driver电池另直跑7/7绿9.12s）；verify_g04_packages 24腿全绿；test_gallery两树3F+12E失败名集逐名同（md5 44e3883e双树一致，预存在未触）；fresh archive检出validate PASS；收据12/12源hash=提交字节（首次误报系评审者自身路径前缀bug，复跑纠正）。AC-01..06逐条pass（AC-02评审者自写11对象逐值比对脚本；AC-03按040先例忠实应用，E04/E08改名判定诚实）；AC-07=本评审pass；AC-08/09正确保持merge未勾。findings全低/信息非阻断：R-1（低）README/SD §3链docs/plans/archived/018-…md在HEAD尚不存在（T-09归档后即有效，交付态框架沿先例）；R-2（信息）plan frontmatter status字段滞后于§8/§9（merge时校正）；R-3（信息）§9收据AC-03措辞应沿040句式（T-09归档时用"AC-03含D-02具名pending保持开放"）。范围卫生：18A+6M逐文件有据，无games/其它示例/docs/plans/.gitignore/licenses/其它previews触碰。 |
| T-08 | merge | T-07 pass | 冻结定向门/来源核后实际合master | AC-08 | [x] ✅2026-11-04 master在基f822aaa=分支base（无分叉，零range-diff需要）→`git merge --ff-only codex/plan-018-dev`直落，master tip=交付提交`4cb297d`（=reviewed提交，零重写）；wt-guard clean在案；定向门（validate PASS/单测6+26绿/全量verify PASS含driver 7/7/包门24腿绿/收据12源hash=提交字节）绑定同一提交；落地态=评审态字节全等。落地冒烟：主checkout validate --all PASS+单测OK。部署观察（explicit stale-artifact item，沿017先例）：本Plan交付面=gallery内容/共享工具/spec文档（examples+tools+checks+tests+docs），无生产release二进制/web bundle消费方。 |
| T-09 | merge | T-08 | canonical/归档/导航实际进度与来源核 | AC-08 | [x] ✅2026-11-04 SD-01 canonical `docs/specs/auto-graphics/gallery-node-editor-tutorials.md`落主 @sha256 `e53401a506c6273b6caa2246689857de3c09b7c2fe19785d107c4cf4119f3915`（status: candidate沿仓库既定约定，与g05/040先例同形；spec.json/派生索引/legacy ledger零写入）。归档`docs/plans/archived/018-…`（git mv+status: archived）；README导航22/22实算在案（T-06已落主）；R-1归档链接随本步生效；AC-03终态措辞沿040句式：AC-03 pass（含D-02 OS层具名pending保持开放，非OS层全绿，分母不claim实跑）。 |
| T-10 | merge | T-09 | fresh guard/全部实际输出对账/清理/摘要及具名hold登记 | AC-09 | [x] ✅2026-11-04 fresh wt-guard clean×3（本树+auto-ui sibling+auto-lang sibling）→worktree `.wt/ag-018/ag-examples`删（注册即除名）→分支`codex/plan-018-dev`删（was 4cb297d已并入）→auto-ui@fc82061c+auto-lang@2f558fc9 detached siblings删→空组目录`.wt/ag-018`删；plan-artifacts/plan-018 scope删（t02-wiring/t04-verify/t05-packages/t07-review原始输出，证据已折入本Plan§8/§9；构建中间物随树亡）；registry刷新（deletions/merge_closeouts登记，holds=D-02 OS层+AG009 D-03，均非本scope持有）。全部实际输出对账：g04.zip（t05-packages）+verify/包门原始日志+评审自跑日志均随scope删，durable记录=本Plan收据内命令/退出码/哈希/行数。 |

## 9. 复审记录

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-018 / plan_revision: 1 / outcome: pass（合同可审阅；用户启动后T-01可准备），blocked（T-02完整迁移待040实交付/准确接口与独立证据） / next: work T-01。0/10。读原scene与verify_g04九require，未迁源码/改metadata/生成包；无树/材料scope/探针/构建/GPU/OS自动化/agent/canonical Spec。






2026-11-04 / stage: goal | plan_id: ag-examples/PLAN-018 | plan_revision: r1 | round: 1..4（work×2/review/merge） | from: goal | to: done | status: archived | outcome: pass | worktree: (removed) | commit: 4cb297d（master tip交付；归档@45a71c2，终收据@9834942） | notes: 目标`完成计划018`全链完成——work(6)+review(1)+merge(3)，落主ff-only、canonical核验（gallery-node-editor-tutorials @e53401a5）、归档提交、guard清树/siblings/组目录/scope删/registry刷，落地观察与D-02/AG009-D-03具名移交在案，批回归due沿016/017先例持于regress owner。done.
2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-018:r1 | outcome: pass | delivery_commit: 4cb297d（master tip，ff-only线性；reviewed提交即交付提交，零重写零range-diff需要） | canonical: docs/specs/auto-graphics/gallery-node-editor-tutorials.md @sha256 e53401a506c6273b6caa2246689857de3c09b7c2fe19785d107c4cf4119f3915（landed核验，status: candidate沿仓库既定约定；spec.json/派生索引/legacy ledger零写入） | archive_path: docs/plans/archived/018-autographics-gallery-node-editor-tutorials.md（status: archived，git mv+docs提交@45a71c2入默认分支） | cleanup: fresh wt-guard clean×3→本树/分支/detached auto-ui+auto-lang siblings/空组目录删→plan-artifacts/plan-018 scope删→registry刷新 | 部署观察（explicit stale-artifact item，沿017先例）：交付面=gallery内容/共享工具/spec文档，无生产release二进制/web bundle消费方 | batch_regression_due_check: `.last-batch-regression.json`状态见本收据后记（017交付后due已递regress，本Plan落地后再核） | completion_kind: delivered | holds: ①D-02 OS探针20/34阶段真实OS投入输入取证（owner=auto-ui/OS政策，沿009/040具名pending，本Plan未扩豁免；手工逐原步骤绑定新项目/runner可补真实交互）②AG009 D-03旧runner 498ce814本机缺失（owner=AG009历史gap持有者，legacy scene仅指纹主张不结清） | final_counts: T-01..T-10 10/10，AC-01..09全闭（AC-08/09本轮闭合；AC-03含D-02具名pending保持开放沿040句式），活源22/22实算（+2本Plan贡献），净增入口0 | 批回归due核查：18非5倍数；`.last-batch-regression.json`若48h内且无漏记merge则不due——见registry refresh记录。
2026-11-04 / stage: review | review_scope: final | reviewer_identity/limitations: 独立fresh-context评审者（目标会话经Agent机制分派的独立上下文agent_f6ff4250-8f1d-4b6a-9bed-fd9cd286fb08，无实现会话共享记忆；裁决全部自主重跑/重读工件重建，不采信执行者摘要；2,460,770 tokens/59工具调用/约9分钟） | plan_id: ag-examples/PLAN-018 | plan_revision: r1 | outcome: pass（reviewed） | worktree_path: D:/autostack/.wt/ag-018/ag-examples | branch: codex/plan-018-dev | reviewed_commit: 4cb297dc26233cf64736a624faee81ff768a25b1（树完全清洁，评审前后git status均空；收据重写幂等） | base_commit: f822aaa（恰4提交4a6486f/ae43dc0/2b9e49b/4cb297d；无symlink） | dependency_revisions: auto-ui@fc82061c detached + auto-lang@2f558fc9 detached（ag-018组）；generator 43dbff1b/runner a8609f11实测=锁pin；canonical 1daa7111核验；SDK681快照（评审信任锁记录交叉注册表/verifier，未重跑prepare_sdk——如实记录） | spec_inputs: SD候选docs/specs/auto-graphics/gallery-node-editor-tutorials.md（逐事实对树核验通过）；不冲突其它canonical spec | acceptance_results: AC-01 pass/AC-02 pass（评审者自写逐值比对）/AC-03 pass（040先例忠实应用：非OS层全绿，OS层D-02具名pending不claim）/AC-04 pass/AC-05 pass/AC-06 pass（22/22独立重数）/AC-07=本评审pass/AC-08/09正确merge未勾 | pending_closeout_gates: T-08落主（冻结定向门/消费身份核）、T-09 canonical/归档/导航（R-1归档链接届时有效、R-3 AC-03措辞沿040句式在此执行）、T-10 fresh guard/对账/清scope | findings: R-1（低/非阻断）README+SD §3指向归档后路径（T-09使其有效）；R-2（信息/非阻断）frontmatter status滞后（merge校正）；R-3（信息/非阻断）AC-03归档措辞建议040句式（T-09执行） | evidence: 评审自跑命令7组全exit0（详单D:/autostack/plan-artifacts/plan-018/ag-examples/t07-review/） | next: merge（T-08，绑定reviewed r1/4cb297d）
2026-11-04 / stage: work | plan_id: ag-examples/PLAN-018 | plan_revision: r1 | outcome: pass（execution_done：T-01..T-06完成6/10，work面全绿） | worktree: D:/autostack/.wt/ag-018/ag-examples | branch: codex/plan-018-dev | base_commit: f822aaa | code_commit: 4cb297d（T-06）←2b9e49b（T-05包门）←ae43dc0（T-04电池+收据）←4a6486f（T-03产品/锁/注册） | dependency_revisions: auto-ui@fc82061c detached + auto-lang@2f558fc9 detached（ag-018组，SDK681 from-snapshot PASS 681/17；generator 43dbff1b/18,891,264B；runner a8609f11/91,160,576B） | task_ids: T-01..T-06 | evidence: 最终头全量verify PASS（保真2/2+再生2/2+040冻结交叉2/2+变异红4/4+CLI负控5/5+smoke绿2/2+篡改拒/恢复绿2/2+错源负控2/2+driver电池7/7+收据重写幂等）+verify_g04_packages 24腿全绿+gallery validate绿+单测6/6+26/26+test_gallery失败名集=master逐名同（15预存在未触）+fresh archive检出validate绿 | work-owned AC: AC-01✓（纯声明双入口活源/无用户VM/类E保）AC-02✓（逐值保真+冻结双向映射+2D序+变异红）AC-03✓（E01..E11义务族按层闭合：非OS层=消息/Auto/GPU/保存/包全绿；真实OS投入输入阶段=D-02具名pending不claim不删项，沿040交付先例"诚实pending"——相关AC未闭项即该pending族本身，§10 D-02持开）AC-04✓（基线/副本不混：SaveAs副本所有权/基线字节不变/副本搬迁再开/故障保last-good/20轮owner）AC-05✓（040实际交付fc82061c+独立final收据+SDK681+原锁681面+完整G04双入口包24腿+其它pin冻结）AC-06✓（SD候选/教程真实步骤/来源与活回执/22/22实算） | open findings: 无契约内未闭环finding | named gaps（非阻断，SD+包门+README具名）: D-02 OS探针20/34阶段pending（政策沿009/040，手工逐原步骤绑定项目/runner可补）；AG009 D-03旧runner本机缺失（legacy scene仅指纹主张） | regression gate: 批量全回归未在本阶段运行（owner=review/merge沿工作流；017交付后批回归due已由regress持有） | next_responsible_role: review（T-07同树独立final，绑定r1/code 4cb297d+锁040/runner a8609f11/generator 43dbff1b/SDK681快照/SD候选）
2026-11-04 / stage: work | plan_id: ag-examples/PLAN-018 | plan_revision: r1 | outcome: executing（T-03/T-04完成4/10；T-05 go） | worktree: D:/autostack/.wt/ag-018/ag-examples | branch: codex/plan-018-dev | base_commit: f822aaa | code_commit: ae43dc0（T-04）←4a6486f（T-03） | dependency_revisions: auto-ui@fc82061c detached + auto-lang@2f558fc9 detached（ag-018组；SDK681 from-snapshot PASS；generator 43dbff1b/18,891,264B+runner a8609f11/91,160,576B源构建） | task_ids: T-03,T-04 | evidence: T-03产品/锁/注册全落树+validate至收据前绿；T-04全量verify PASS+收据12源hash=提交字节+fresh检出绿+单测绿+预存在失败名集不变 | blockers: 无work面blocker；剩余=T-05包/搬迁/坏件恢复，T-06 SD+计数 | next_responsible_role: work（T-05）
2026-11-04 / stage: work | plan_id: ag-examples/PLAN-018 | plan_revision: r1 | outcome: executing（T-01/T-02完成2/10；T-03 go） | worktree: D:/autostack/.wt/ag-018/ag-examples | branch: codex/plan-018-dev | base_commit: f822aaa（树clean） | code_commit: 未提交（T-01/T-02为冻结+先证，无树写入；T-03起落树） | dependency_revisions: auto-ui@fc82061c detached + auto-lang@2f558fc9 detached（ag-018组sibling；SDK681 from-snapshot PASS 681文件/17包；generator 43dbff1b/18,891,264B+runner a8609f11/91,160,576B源构建） | task_ids: T-01,T-02 | evidence: T-01九义务E01..E09=L313-345/双scene SHA=§4/20-34分母+17旧说明订正点/root锁73e8d724+17锁SHA/gallery validate绿/活源20\/22实算/scope登记in-flight；T-02接线2\/≤2：双项目对040冻结产品scene+closure字节等、identity仅provenance两串异（g05同形）、逐值保真+2D序、五负控5/5、verify_plan040 --controls+full PASS（原生GPU smoke+篡改拒+恢复）、driver 7/7绿 | blockers: 无work面blocker；剩余=T-03作者模块/产品/锁/注册，T-04全电池，T-05包/SaveAs/搬迁，T-06 SD+计数 | next_responsible_role: work（T-03）

2026-11-03本批规划预检（非实施/独立final）：UI040/AG018/AG019均0..10节、drafting/r1/0-10、10T/9AC/6V-S/1SD，work6/review1/merge3，十任务未勾；依赖DAG无环，040不等016/017，018完整迁移等040，019候选等040、完整同版消费等016/017/018实际交付及必要独立证据。独占取号后两仓活动/archived/archive本地号唯一，UI next041、AG next020。289个所涉本地引用核验286可解析，余3为存量非AG主题036/037导航断链（含共享索引他会话WIP），不属本批、不代写修复；新增/修改AG引用可解析，历史attachments未作为新证据。原verify_g04九require/2d20与3d34及全部原双维对象逐项承接，明确039既有has_behavior:false静态路径与040尚待全链先证的边界，未把它误判为全无混合能力。按metadata/generated/Node活源实算19/22，余g04两维/g05三维；`python tools/gallery.py validate --all`退出0，12逻辑项/22入口/许可一致。本轮AG016/017合同字节和现有源码/消费锁/生成物保持；未创建新树/材料scope/探针/素材/提案canonical Spec，未构建/GPU/OS自动化/创建agent/发布/打tag。规划文档白名单空白检查通过；以上仅规划结构/现有目录验证，不是新作者编辑、统一候选或M2验收go。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 040准确公共纯场景路径和项目化check参数未交付 | T-02硬核，不预设一定有新profile/不读tip |
| D-02 | 原OS20/34阶段现政策取证限制 | T-01核、T-04实际完成或相关AC未闭；不删分母/不擅自动化 |
| D-03 | AG017的合入先后与总计数 | T-06/merge读实际metadata/src/generated，+2是本Plan贡献，22是总分母 |

开工材料唯一`D:/autostack/plan-artifacts/plan-018/ag-examples/`并登记owner/用途/在途；临时probe/输出/包/外部消费者/外置target归此scope。同号他仓不动，merge摘要折Plan后逐项对账全部实际输出/删除自有scope与构建物，具名未解决问题持有owner/理由/关闭条件。禁止attachments/第二暂存区/链接，清树先fresh `bash D:/autostack/wt-guard.sh <路径>`，不覆盖其它WIP。
