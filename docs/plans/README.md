# AGE内容仓计划管理（当前目录ag-examples）

## AGE两阶段当前规划（2026-11-09）

用户新方向合并原M2图形增强与M3融合为AGE M2，恢复ACE接入/二维/三维/生产融合的并行规划，仍不实施。UI058/AG023已修订r2（各0/10），979 r5、980 r4、981 r7承共同前门/AV开发/A2R两游戏发行与生产融合；新增图形最终作者链消费981正式接口。国风首可玩切片/正式光影仍待冻结，不以研究或小例冒完成。AG020更名仍是独立维护，不计M1剩余。**用户裁定（2026-11-09）：M2 实施等 M1 收口（AG026 merge + DEBT-002 残余闭单）并完成 M1-ready 签章/tag 之后再启动；在此之前 M2 各计划保持仅规划。**

M2另有两项独立硬门：980完整传统AutoUI（原widget/store源、纯UI AV/A2R、全部既有组件/模式）与981完整AGE语法（五view/选择/条件/Start-Tick-Frame/新旧UI互操作），不能以两个游戏/少量基础控件代替；状态均草案，仍仅规划。

| M1计划 | 状态 | 当前结果/剩余 |
|---|---|---|
| [AG028 两游戏发行](archived/028-age-games-windows-binary-and-resource-release.md) | archived r1，11/11 | 两exe＋资源Windows便携ZIP已交，最终文件REL-DELIVERY-001持有待用户接管 |
| [AG027 OS编辑20/34](archived/027-age-m1-editor-native-stage-debt-closure.md) | archived/r2，10/10；交付4bfbb15 | 配方/checker/输入工具/校准/posted对照锚/findings落主；真实OS执行+真实负控=DEBT-002残余（非远程桌面会话一次闭单，见age-m1-editor-native-evidence §3/§5） |
| [AG026 双DPI与最终签章](archived/026-age-m1-dpi-native-debt-and-final-closure.md) | archived r1，10/11（交付9264fac） | DEBT-001/002已实证关闭、strict milestone_ready=true；T-11清理后按AC-08签M1-ready，不自动tag |

上游[UI071](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md)9/9、[UI072](../../../auto-ui/docs/plans/archived/072-age-games-standalone-windows-player.md)10/10已交。原024/025维持归档；**DEBT-001/002已于2026-11-10实证关闭**（AG026 T-08 strict里程碑 milestone_ready=true，交付9264fac，证据bundle具名持有于plan-artifacts/plan-026）；M1-ready待AG026 T-11清理收尾后按AC-08签，不自动tag/发布。两游戏发行作为用户追加成果已交，不替原生债务验收。

[完整路线](../../../auto-ui/docs/design/autographics/age-three-milestones-and-ace-m2.md)。本次只修订规划/排程，不修改实现或启动构建/测试，不重开归档Plan；原11-08暂停M2规划的说明对本轮文档修订不再适用。

本仓独立编号从001开始；本地下一号见`.next-id`。跨仓身份写作`ag-examples/PLAN-NNN`。正式产品名为Auto Graphics Engine（AGE）；[020更名计划](020-age-examples-repository-rename.md)仅规划未来age-examples目录，默认019＋021及扩展M2必需门收口后维护窗口；历史号/交付身份不变，号源连续。

本仓首份计划 [001：Gallery G11](archived/001-autographics-gallery-runtime-objects.md) 已 delivered（status archived；9 个逻辑项/16 子入口；硬前置 [auto-ui/002 已归档](../../../auto-ui/docs/plans/archived/002-autographics-trigger-events-and-round-restart.md) delivery `0ee5ad0`；SD-01 已发布 auto-lang docs/specs/auto-graphics/gallery-runtime-objects.md + ledger v133）。本仓第二份计划 [002：G09精灵与帧动画](archived/002-autographics-gallery-sprites-and-frame-animation.md) 已 delivered（10个逻辑项/18个必需子入口；G09 两入口绑定修复后的 PLAN-004 consumer，18/18 验收及 A→B 包门通过；全 Gallery/AG 仍 pending）。SD-01 已沉淀到 auto-lang 的 G09 消费规范与索引。当时下一本地号为024，现已创建024/025；最新号源见.next-id；新计划的执行/复审摘要折入计划文件；临时材料仅在统一plan-artifacts scope，merge即清理（具名问题持有除外），历史attachments链接仅作来源。

[003：G10a纹理模型与UV](archived/003-autographics-gallery-textured-models.md) 已 delivered（r1，内容4816807；一个必需入口g10/textures；原件/自制UV与实际遮挡/显隐、完整closure/许可/固定005按项锁/离线ZIP）。独立R2通过、九项实际Auto/GPU验收及离线A→B/修复门通过。SD-01已落auto-lang的gallery-textured-models.md及ledger142；本期清理以归档Plan最终收据为准。

G10a交付时为11逻辑项/19入口。[004：G10b节点动画与视觉朝向](archived/004-autographics-gallery-node-animation-and-facing.md)现已交付内容（a279797；独立R2通过），G10整项固定006并重验textures，其交付时为11逻辑项/20入口。原四clip/真实Auto输入/phase/yaw与双入口完整包通过；SD/ledger146已沉淀。归档清理以004最终收据为准；G12/首12项/全Gallery及全AG仍pending，声音/HUD消费由005/006认领。

## 直接后继与迁移状态

| 本仓Plan | 范围 | 硬前置 |
|---|---|---|
| [005 G12a](archived/005-autographics-gallery-audio-actions.md) | 已 delivered（12逻辑项/21入口；固定012实际delivery；独立final review pass bcc45a1；SD/ledger151已沉淀） | auto-ui/012已归档＋本仓004 |
| [006 G12b](archived/006-autographics-gallery-event-hud.md) | archived/r2，10/10；R1 needs_fix 2项（catalog元数据过时+catalog嵌入包致receipt失效）均按处方oracle关闭→pass；交付e574b58（11提交rebase重写+009 union，统一门46/46+六suites 30+18+18行绿、checkout-stable打包zip fcdb3045）；SD gallery-audio-and-hud.md沉淀本仓（0bc6220f）；该交付收据原记7/21+HUD新增=12项22入口，当前全仓迁移进度见下方22/22；D-04声学gap常驻；清理回执见计划 | auto-ui/023已交付32d7a81；本仓005/008已交付 |
| [007 G11/2d新语法迁移](archived/007-autographics-gallery-g11-2d-node-migration.md) | 已 delivered（r1，交付master 939f20c：2d迁017 node2d链，16作者模块/八世界与017冻结产物逐字节一致，51+8 oracle真链GPU全绿，双锁子入口/A→B包/恢复闭环；3d与002锁/旧回执逐字节保持；独立final review pass 810f99d；SD-01沉淀docs/specs/auto-graphics/gallery-g11-node2d.md；D-02旧002 runner具名负报告待用户裁决） | auto-ui/017已归档交付＋本仓001 |
| [008 二维Node首波迁移](archived/008-autographics-gallery-node2d-first-wave.md) | 已完成并合入master（archived/r1，10/10；交付8a01a34，归档248018a、收尾c9c672c）；G01/G03-2d/G06两布局/G08-2d共5入口，原36检查义务与变体保留，净增0；SD-01已沉淀本仓gallery-node2d-basics.md | 固定消费auto-ui/019实际交付＋本仓007；独立终审pass、冻结门及树/材料清理收据见归档计划 |
| [009 G05/2d新作者迁移](archived/009-autographics-gallery-node2d-queries.md) | archived/r1，10/10；交付062081d，独立final pass、九类原义务/39oracle和混合包21项通过、Spec/归档/清理齐；只迁一个入口，净增0，OS阶段具名pending | auto-ui/021实际交付＋本仓008已交付；不依赖006/010 |
| [010 G09两入口新作者迁移](archived/010-autographics-gallery-node2d-sprites-and-frame-animation.md) | archived/r1，10/10；交付8bfddca，独立final/原18oracle/包A→B27项/Spec与清理齐；原收据计数9/22保历史，当前源码清单22/22，迁移净增0 | auto-ui/022实际交付c6aa63a＋本仓008已交付；不依赖006/009 |
| [011 G02/G03三维新作者迁移](archived/011-autographics-gallery-node3d-basics.md) | archived/r1，10/10；交付f35236dc，独立final/原十一义务与几何保真/完整双包/归档清理齐；SD gallery-node3d-basics.md sha676ceb1a；旧收据11/22保历史，当前22/22，净增0 | 固定已交付UI027 f3dea0d；G03/2d仍019，主线落地身份与清理见归档 |
| [012 G07/G08三维角色相机迁移](archived/012-autographics-gallery-node3d-character-and-cameras.md) | archived/r1，10/10；交付05f1b498，原24项/六变体/完整G07/G08包、独立final/Spec/归档清理齐；三入口已迁，当前全仓22/22 | 固定UI027 f3dea0d；原模型/参数/锁保持，不自动跟升030/032 |
| [013 G11/3d具名组件迁移](archived/013-autographics-gallery-g11-3d-node-migration.md) | archived/r2，10/10；交付b48b304（ff-only），原25项/三同定义Coin局部状态/完整双维包、独立final/Spec 84dbeb0e/归档齐；g11/3d已迁，当前全仓22/22（017/018已交付） | 固定UI030 804d7303（独立final证据2026-11-02补录c29e84cf）；named reuse：002-inspect不重跑（D-03），2D链冻结收据逐次重验 |
| [014 完整2D平台游戏](archived/014-autographics-complete-2d-platformer.md) | archived/r2，已交付c141df8；独立final/实际落主/Spec f10f5260/完整离线包/归档清理齐，游戏不计Gallery分母 | 固定UI032 a8c04d22；保存关开/SaveAs的具名复用边界见归档收据，不自动跟升新3D能力 |
| [015 G10纹理/动画Node迁移](archived/015-autographics-gallery-g10-node-migration.md) | archived/r1，10/10；交付80e0b65（ff-only含F1资产修复），原17项真链GPU 17/17+6具名负控、包电池18/18、实际验收同树重跑全绿，复审收据注明同实现会话复核（非独立上下文final）；SD gallery-node3d-textures-and-animation.md sha166cdc18沉淀本仓；g10两入口已迁，当前全仓22/22（017/018已交付） | 固定UI034 93eaa907（其归档也注明同实现会话复核，相关独立证据待核）；034持名①②按其收据继续持有 |
| [016 完整G3三维游戏](archived/016-autographics-complete-3d-platformer.md) | 已交付55c39a2；独立final/落主/canonical platformer-3d.md（c98672422d581559）/归档/guard清理齐；游戏不计Gallery分母 | 固定035实际交付5903839e/语言8717bd5d3/SDK681；UI043是可选后继，不自动改锁 |
| [017 G05/3d新作者迁移](archived/017-autographics-gallery-node3d-queries.md) | 已交付273b070；独立final/真实38 oracle＋5控制/包门/canonical 26ca1fc8/归档清理齐，贡献+1净增0 | 固定039 8f577a34；原2d021链/AG009旧runner D-03与OS具名边界保持 |
| [018 G04双维编辑教程Node迁移](archived/018-autographics-gallery-node-editor-tutorials.md) | 已交付4cb297d；独立上下文final/双项目再生与包门/canonical e53401a5/归档45a71c2和清理收据齐，贡献+2净增0 | 固定040 fc82061c；原九义务/OS20与34阶段D-02分层记录保持，不把pending称已实跑 |
| [019 M2统一版本与独立发行联验](archived/019-autographics-m2-unified-release-validation.md) | 已交付3daf2eb/独立R2/归档清理；原候选fc82061c两游戏/22入口47变体同版、77/77结构门；原收据明确不称M2完成 | 原合同交付保历史，OS/标签/旧runner/批门等holds保持，不重开019 |
| [020 AGE内容仓更名](020-age-examples-repository-rename.md) | drafting/r2，0/10；同仓改根、历史号/SHA/schema保留，仅修订默认时机，暂不实施 | 默认019＋021及扩展M2必需门收口后维护窗口；不是021前置 |
| [021 新语法UI＋2D＋3D综合应用](archived/021-age-mixed-ui-2d-3d-application.md) | archived/r2，10/10；交付 `9afe257`，独立 final `e1495cb`；canonical `mixed-ui-2d-3d-application.md`（AG024 记录 `d379e51c…`）；AG025 已按候选 `5a53b789` 重钉并完成去补槽（Pair 2 槽） | 固定 054 交付；后续消费见 AG025 |
| [022 国风切片与three.js盘点（历史M3名）](archived/022-age-m3-farming-slice-and-threejs-inventory.md) | archived/r1，10/10；研究/目录需求输入已交，不重做；不等完整游戏/图形效果 | 合并M2复用055/022结论，国风首可玩切片/正式3D光影及首批能力合同仍待冻结 |
| [023 M2俯视组合小示例](023-age-m3-topdown2d-example.md) | drafting/r2，0/10；同源Node经AV/A2R、Player/两障碍/双Target/精灵/交互及源码冷包；保原M1分母 | T-03等UI058/981正式交付、AG022已交输入与AG026原M1门；不追tip、不扩旧生成器，未实施 |

引擎能力分别见[UI012声音](../../../auto-ui/docs/plans/archived/012-autographics-public-audio-and-accepted-cues.md)、[UI013 HUD](../../../auto-ui/docs/plans/archived/013-autographics-public-hud-and-presentation-state.md)。004/005均已交付（005交付master 5996d8f：g12/audio单入口，真实Auto动作/一次cue、混音PCM对照独立直读、native流、32/33边界、A→B双址runtime；SD/ledger151已沉淀auto-lang）；后继内容006及上游HUD的实际状态以各自Plan为准，完整源/资源/原额/验收边界见[共同规划输入](attachments/004/planning/followup-baseline.md)，不消费引擎tip或复用旧runner报告冒充通过。

017引擎能力与007内容迁移分仓管理，详见[二维迁移基线/原51项清单](attachments/007/planning/g11-2d-baseline.md)。007不等待006；二者共享Gallery工具按owner短窗协调，不重复新建G11逻辑项或升级3d引擎。

全量迁移见[逐入口路线](../../../auto-ui/docs/design/autographics/gallery-node-authoring-migration.md)。2026-11-04按实际Node源/生成物/metadata重算为**22/22**；AG017贡献+1、AG018贡献+2均已落主，入口净增0。两完整游戏不占分母；旧归档收据保各交付时计数，不据Plan数/源码迁移比例认领M2。

[M2路线](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)当前Gallery22/22，两完整游戏/019旧候选已交付，仍不能据归档称M2完成。048/049现已交付有限UI/混合切片；049组件区域/条件挂卸与独立复审面尚缺，本轮[UI054→AG021 r2](../../../auto-ui/docs/design/autographics/m2-closure-and-m3-first-wave.md)补公共接线与最终M2-01..10必需门；019原候选/holds保持。020仅M2收口后更名维护。新[AG022设计](../design/m3-content-baseline.md)和UI055可并行准备M3输入，正式产品能力另立约，原分母不加M3新目标。

下一份本地新号为024，取号时重新核`.next-id`及活动/归档最大号；外仓legacy不计。

## 外仓历史

- [旧auto-lang/PLAN-880交付记录](legacy/auto-lang/archive/880-autographics-gallery-character-and-cameras.md)：archived/delivered，保持旧编号，不重开。
- [旧880冻结合同](legacy/auto-lang/attachments/880/work/gallery-contract.md)。

这些是外仓历史输入，不占用本仓001，也不参与本地取号最大值。原迁入位置/来源hash可从本仓提交`b3ade0c51d1349d184e7ed63e46ad971d34079a4`读取。

## Demo与完整游戏

[同仓设计](../design/games-and-demos.md)：examples/保12逻辑项22入口小Demo，games/保两完整游戏，新增showcases/计划保综合应用，不扩Gallery分母。AG014/016与019均已交付；AG021补新M2-10及原九项新候选兼容，020更名后置。

## 管理规则

- 2026-10-31新规：新计划不写attachments（含md）；临时材料统一plan-artifacts/plan-NNN/<repo>/，merge前将必要摘要折入Plan并清理自有scope/构建中间物；仅具名未解决问题持有，旧specs.json只读。
- 活动合同/进度/复审与归档在本仓主检出`docs/plans/`；本地归档目录沿001实际约定为`archived/`（取号同时兼扫历史`archive/`）。
- 取号只扫描本仓活动/归档的本地Plan；排除`legacy/`、附件和指引。独占核`.next-id`与本地最大号后创建，不覆盖。
- 引擎与内容分别立合同：auto-ui/002只做引擎，ag-examples/001只做G11。下游固定消费上游实际交付，不复制状态机、不形成循环依赖。
- 四阶段new/work/独立review/merge沿用；源码实施在唯一worktree，同树顺序复审，禁止链接、清理先guard。
- 001已经实际交付；其初始拆分分母见[拆分契约](attachments/001/planning/split-contract.md)。002已合入并沉淀知识；其清理/批门收尾以原owner记录核实。003已按固定005交付完成内容、独立终审和冻结门；归档/清理收据以本仓003为准。

## 当前执行顺序（2026-11-05）

[完整状态表](../../../auto-ui/docs/design/autographics/plan-status-and-execution-order-2026-11-05.md)及[下一批设计](../../../auto-ui/docs/design/autographics/m3-next-wave-execution-order.md)。M2：UI054实施中未交付→AG021 T-03..10及全部必需门→M2结论；020之后维护更名。M3准备/研究：UI055、AG022 T-01..05、UI059可并行，AG022 T-06等055实际研究结果；UI058 T-01/AG023 T-01/02可准备，正式链为研究结论和M2收口→058→023。新计划均暂不实施；AG021原owner树/记录保持，不接管。
