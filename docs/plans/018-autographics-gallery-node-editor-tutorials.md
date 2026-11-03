---
plan_id: PLAN-018
status: drafting
feature_name: AutoGraphicsGalleryG04双维编辑教程Node迁移
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-03
plan_revision: 1
current_step: 0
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
| T-01 | work | 用户另行启动；可独立于040准备 | 原九义务/20-34/场景与许可/旧锁/OS政策/owner冻结；唯一树/scope登记 | AC-01/05 | [ ] |
| T-02 | work | T-01；040实交付/独立final/Spec/工具硬门 | 固定来源、最多两等价接线完整双项目先证、准确profile/CLI/ID映射，缺口回引擎owner | AC-01..05 | [ ] |
| T-03 | work | T-02 go | 作者模块/双生成工程/040新消费锁与显式活路由，原历史/其它pin不动 | AC-01/02/05 | [ ] |
| T-04 | work | T-03 | 新verifier/checks/原九项与20-34/项目化Auto与GPU/保存负控，必需未证具名待闭 | AC-02..04 | [ ] |
| T-05 | work | T-04实际门满足 | 完整双维G04包A→B/冷再生/编辑保存搬迁/坏件恢复/20轮owner与共享工具定向验证 | AC-03..05 | [ ] |
| T-06 | work | T-05 | SD候选/教程操作/来源/证据摘要与活源实际计数，不预加未完成AG017 | AC-05/06 | [ ] |
| T-07 | review | T-06 | 同树独立final及finding修复后同员复核 | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结定向门/来源核后实际合master | AC-08 | [ ] |
| T-09 | merge | T-08 | canonical/归档/导航实际进度与来源核 | AC-08 | [ ] |
| T-10 | merge | T-09 | fresh guard/全部实际输出对账/清理/摘要及具名hold登记 | AC-09 | [ ] |

## 9. 复审记录

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-018 / plan_revision: 1 / outcome: pass（合同可审阅；用户启动后T-01可准备），blocked（T-02完整迁移待040实交付/准确接口与独立证据） / next: work T-01。0/10。读原scene与verify_g04九require，未迁源码/改metadata/生成包；无树/材料scope/探针/构建/GPU/OS自动化/agent/canonical Spec。

2026-11-03本批规划预检（非实施/独立final）：UI040/AG018/AG019均0..10节、drafting/r1/0-10、10T/9AC/6V-S/1SD，work6/review1/merge3，十任务未勾；依赖DAG无环，040不等016/017，018完整迁移等040，019候选等040、完整同版消费等016/017/018实际交付及必要独立证据。独占取号后两仓活动/archived/archive本地号唯一，UI next041、AG next020。289个所涉本地引用核验286可解析，余3为存量非AG主题036/037导航断链（含共享索引他会话WIP），不属本批、不代写修复；新增/修改AG引用可解析，历史attachments未作为新证据。原verify_g04九require/2d20与3d34及全部原双维对象逐项承接，明确039既有has_behavior:false静态路径与040尚待全链先证的边界，未把它误判为全无混合能力。按metadata/generated/Node活源实算19/22，余g04两维/g05三维；`python tools/gallery.py validate --all`退出0，12逻辑项/22入口/许可一致。本轮AG016/017合同字节和现有源码/消费锁/生成物保持；未创建新树/材料scope/探针/素材/提案canonical Spec，未构建/GPU/OS自动化/创建agent/发布/打tag。规划文档白名单空白检查通过；以上仅规划结构/现有目录验证，不是新作者编辑、统一候选或M2验收go。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 040准确公共纯场景路径和项目化check参数未交付 | T-02硬核，不预设一定有新profile/不读tip |
| D-02 | 原OS20/34阶段现政策取证限制 | T-01核、T-04实际完成或相关AC未闭；不删分母/不擅自动化 |
| D-03 | AG017的合入先后与总计数 | T-06/merge读实际metadata/src/generated，+2是本Plan贡献，22是总分母 |

开工材料唯一`D:/autostack/plan-artifacts/plan-018/ag-examples/`并登记owner/用途/在途；临时probe/输出/包/外部消费者/外置target归此scope。同号他仓不动，merge摘要折Plan后逐项对账全部实际输出/删除自有scope与构建物，具名未解决问题持有owner/理由/关闭条件。禁止attachments/第二暂存区/链接，清树先fresh `bash D:/autostack/wt-guard.sh <路径>`，不覆盖其它WIP。
