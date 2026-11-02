# ag-examples 计划管理

本仓独立编号从001开始；本地下一号见`.next-id`。跨仓身份写作`ag-examples/PLAN-NNN`。

本仓首份计划 [001：Gallery G11](archived/001-autographics-gallery-runtime-objects.md) 已 delivered（status archived；9 个逻辑项/16 子入口；硬前置 [auto-ui/002 已归档](../../../auto-ui/docs/plans/archived/002-autographics-trigger-events-and-round-restart.md) delivery `0ee5ad0`；SD-01 已发布 auto-lang docs/specs/auto-graphics/gallery-runtime-objects.md + ledger v133）。本仓第二份计划 [002：G09精灵与帧动画](archived/002-autographics-gallery-sprites-and-frame-animation.md) 已 delivered（10个逻辑项/18个必需子入口；G09 两入口绑定修复后的 PLAN-004 consumer，18/18 验收及 A→B 包门通过；全 Gallery/AG 仍 pending）。SD-01 已沉淀到 auto-lang 的 G09 消费规范与索引。下一本地新号为015；新计划的执行/复审摘要折入计划文件；临时材料仅在统一plan-artifacts scope，merge即清理（具名问题持有除外），历史attachments链接仅作来源。

[003：G10a纹理模型与UV](archived/003-autographics-gallery-textured-models.md) 已 delivered（r1，内容4816807；一个必需入口g10/textures；原件/自制UV与实际遮挡/显隐、完整closure/许可/固定005按项锁/离线ZIP）。独立R2通过、九项实际Auto/GPU验收及离线A→B/修复门通过。SD-01已落auto-lang的gallery-textured-models.md及ledger142；本期清理以归档Plan最终收据为准。

G10a交付时为11逻辑项/19入口。[004：G10b节点动画与视觉朝向](archived/004-autographics-gallery-node-animation-and-facing.md)现已交付内容（a279797；独立R2通过），G10整项固定006并重验textures，其交付时为11逻辑项/20入口。原四clip/真实Auto输入/phase/yaw与双入口完整包通过；SD/ledger146已沉淀。归档清理以004最终收据为准；G12/首12项/全Gallery及全AG仍pending，声音/HUD消费由005/006认领。

## 直接后继与迁移状态

| 本仓Plan | 范围 | 硬前置 |
|---|---|---|
| [005 G12a](archived/005-autographics-gallery-audio-actions.md) | 已 delivered（12逻辑项/21入口；固定012实际delivery；独立final review pass bcc45a1；SD/ledger151已沉淀） | auto-ui/012已归档＋本仓004 |
| [006 G12b](archived/006-autographics-gallery-event-hud.md) | archived/r2，10/10；R1 needs_fix 2项（catalog元数据过时+catalog嵌入包致receipt失效）均按处方oracle关闭→pass；交付e574b58（11提交rebase重写+009 union，统一门46/46+六suites 30+18+18行绿、checkout-stable打包zip fcdb3045）；SD gallery-audio-and-hud.md沉淀本仓（0bc6220f）；该交付收据原记7/21+HUD新增=12项22入口，当前全仓迁移进度见下方16/22；D-04声学gap常驻；清理回执见计划 | auto-ui/023已交付32d7a81；本仓005/008已交付 |
| [007 G11/2d新语法迁移](archived/007-autographics-gallery-g11-2d-node-migration.md) | 已 delivered（r1，交付master 939f20c：2d迁017 node2d链，16作者模块/八世界与017冻结产物逐字节一致，51+8 oracle真链GPU全绿，双锁子入口/A→B包/恢复闭环；3d与002锁/旧回执逐字节保持；独立final review pass 810f99d；SD-01沉淀docs/specs/auto-graphics/gallery-g11-node2d.md；D-02旧002 runner具名负报告待用户裁决） | auto-ui/017已归档交付＋本仓001 |
| [008 二维Node首波迁移](archived/008-autographics-gallery-node2d-first-wave.md) | 已完成并合入master（archived/r1，10/10；交付8a01a34，归档248018a、收尾c9c672c）；G01/G03-2d/G06两布局/G08-2d共5入口，原36检查义务与变体保留，净增0；SD-01已沉淀本仓gallery-node2d-basics.md | 固定消费auto-ui/019实际交付＋本仓007；独立终审pass、冻结门及树/材料清理收据见归档计划 |
| [009 G05/2d新作者迁移](archived/009-autographics-gallery-node2d-queries.md) | archived/r1，10/10；交付062081d，独立final pass、九类原义务/39oracle和混合包21项通过、Spec/归档/清理齐；只迁一个入口，净增0，OS阶段具名pending | auto-ui/021实际交付＋本仓008已交付；不依赖006/010 |
| [010 G09两入口新作者迁移](archived/010-autographics-gallery-node2d-sprites-and-frame-animation.md) | archived/r1，10/10；交付8bfddca，独立final/原18oracle/包A→B27项/Spec与清理齐；原收据计数9/22保历史，当前源码清单16/22，迁移净增0 | auto-ui/022实际交付c6aa63a＋本仓008已交付；不依赖006/009 |
| [011 G02/G03三维新作者迁移](archived/011-autographics-gallery-node3d-basics.md) | archived/r1，10/10；交付f35236dc，独立final/原十一义务与几何保真/完整双包/归档清理齐；SD gallery-node3d-basics.md sha676ceb1a；旧收据11/22保历史，当前16/22，净增0 | 固定已交付UI027 f3dea0d；G03/2d仍019，主线落地身份与清理见归档 |
| [012 G07/G08三维角色相机迁移](archived/012-autographics-gallery-node3d-character-and-cameras.md) | archived/r1，10/10；交付05f1b498，原24项/六变体/完整G07/G08包、独立final/Spec/归档清理齐；三入口已迁，当前全仓16/22 | 固定UI027 f3dea0d；原模型/参数/锁保持，不自动跟升030/032 |
| [013 G11/3d具名组件迁移](013-autographics-gallery-g11-3d-node-migration.md) | execution_done/r2，6/10；本批Demo线，保原25、三同定义Coin局部状态与完整双维包；T-01..T-06全关（D-01解除→030独立final证据补齐auto-ui c29e84cf；内容7724b76+接线4d4aec4；validate 12项/22入口PASS；node3d收据28 oracles 0 failed；双维包A→B全绿） | work全绿待T-07同树独立final（AC-07）；merge门T-08..10 pending；named reuse：002-inspect不重跑（D-03口径），2D链冻结收据逐次重验 |
| [014 完整2D平台游戏](014-autographics-complete-2d-platformer.md) | drafting/r2，0/10；原G2-001迁入，games/platformer-2d独立工程，完整G2九项/原额/离线闭包保持；暂不实施 | T-01..04准备可与UI032/AG013并行；T-05完整接线硬等UI032实际交付/独立review/Spec/工具，不追tip |

引擎能力分别见[UI012声音](../../../auto-ui/docs/plans/archived/012-autographics-public-audio-and-accepted-cues.md)、[UI013 HUD](../../../auto-ui/docs/plans/archived/013-autographics-public-hud-and-presentation-state.md)。004/005均已交付（005交付master 5996d8f：g12/audio单入口，真实Auto动作/一次cue、混音PCM对照独立直读、native流、32/33边界、A→B双址runtime；SD/ledger151已沉淀auto-lang）；后继内容006及上游HUD的实际状态以各自Plan为准，完整源/资源/原额/验收边界见[共同规划输入](attachments/004/planning/followup-baseline.md)，不消费引擎tip或复用旧runner报告冒充通过。

017引擎能力与007内容迁移分仓管理，详见[二维迁移基线/原51项清单](attachments/007/planning/g11-2d-baseline.md)。007不等待006；二者共享Gallery工具按owner短窗协调，不重复新建G11逻辑项或升级3d引擎。

全量迁移见[逐入口路线](../../../auto-ui/docs/design/autographics/gallery-node-authoring-migration.md)。2026-11-02最新逐入口活源16/22（原21迁15＋新增HUD1），剩六；清单g01、g02、g03双维、g05/2d、g06双布局、g07双布局、g08双维、g09两入口、g11/2d、g12/audio与hud。AG012已交付05f1b498；旧9/22/11/22/13/22/14/22回执保历史，差异按源清单对账，不改归档。AG013未交付不预加。

[M2游戏优先三线设计](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)：引擎UI032＋本仓[完整2D游戏AG014](014-autographics-complete-2d-platformer.md)＋本仓AG013 r2并行准备；游戏完整接线等032真实交付，Gallery不等游戏。030已合入804d7303，但其review注明同实现会话，独立上下文final证据待补；013 T-02保门，内容仓不补引擎/写数字pair绕过。GPU/窗口/音频重型门机器单实例，工具共享短窗。3D表现/音画分片已设计，完整3D游戏在2D稳定闭环后交付；Gallery未迁六入口仍滚动规划，不预取一串号，不删原预算/验收。本轮仅合同和导航，无实现。

下一份本地新号为015，取号时重新核`.next-id`及活动/归档最大号；外仓legacy不计。

## 外仓历史

- [旧auto-lang/PLAN-880交付记录](legacy/auto-lang/archive/880-autographics-gallery-character-and-cameras.md)：archived/delivered，保持旧编号，不重开。
- [旧880冻结合同](legacy/auto-lang/attachments/880/work/gallery-contract.md)。

这些是外仓历史输入，不占用本仓001，也不参与本地取号最大值。原迁入位置/来源hash可从本仓提交`b3ade0c51d1349d184e7ed63e46ad971d34079a4`读取。

## Demo与完整游戏

[同仓设计](../design/games-and-demos.md)：examples/保现有小Demo，games/承接完整游戏；统一使用本仓Plan号。原G2-001唯一活动合同已迁为AG014，旧仓仅指引。游戏各自有依赖锁/启动/资源/验收和离线闭包，包不隐含依赖其他Demo；游戏不计入16/22迁移分母。AG013在途进度/owner沿原合同，本次不接管或重置。

## 管理规则

- 2026-10-31新规：新计划不写attachments（含md）；临时材料统一plan-artifacts/plan-NNN/<repo>/，merge前将必要摘要折入Plan并清理自有scope/构建中间物；仅具名未解决问题持有，旧specs.json只读。
- 活动合同/进度/复审与归档在本仓主检出`docs/plans/`；本地归档目录沿001实际约定为`archived/`（取号同时兼扫历史`archive/`）。
- 取号只扫描本仓活动/归档的本地Plan；排除`legacy/`、附件和指引。独占核`.next-id`与本地最大号后创建，不覆盖。
- 引擎与内容分别立合同：auto-ui/002只做引擎，ag-examples/001只做G11。下游固定消费上游实际交付，不复制状态机、不形成循环依赖。
- 四阶段new/work/独立review/merge沿用；源码实施在唯一worktree，同树顺序复审，禁止链接、清理先guard。
- 001已经实际交付；其初始拆分分母见[拆分契约](attachments/001/planning/split-contract.md)。002已合入并沉淀知识；其清理/批门收尾以原owner记录核实。003已按固定005交付完成内容、独立终审和冻结门；归档/清理收据以本仓003为准。
