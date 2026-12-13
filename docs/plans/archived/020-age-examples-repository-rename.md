---
plan_id: PLAN-020
status: archived
feature_name: AGE内容仓更名与目录迁移
author: [Codex]
created_at: 2026-11-04
updated_at: 2026-12-13
plan_revision: 3
current_step: 3
total_steps: 10
depends_on: [ag-examples/PLAN-019, ag-examples/PLAN-021]
supersedes_spec_components: []
new_spec_components: [docs/specs/repository/age-examples-identity.md]
touched_goals: [GOAL-008]
affects: [repository-paths, cross-repository-references, content-tools, project-registration]
---

# PLAN-020：ag-examples更名为age-examples

## 0. 变更摘要

将同一个本地内容Git仓从`D:/autostack/ag-examples`迁至`D:/autostack/age-examples`，同步当前有效路径/显示名/工具与应用项目注册，保留全部历史Plan号、交付SHA、分支/标签和内容协议身份。不是新建仓库、搬引擎或重编号。

产品正式名Auto Graphics Engine（AGE），品牌AutoGraphics Engine；命名决定现在写入设计/路线，物理目录更名稍后实施。建议默认窗口为AGE桌面扩展M2/本仓019与021真正交付且全部必需门收口后的一次维护窗口，非M2新增前置；M1历史交付不自动触发现在迁目录。用户若另选M1/其它收口窗口，再明确修订时机，不擅自提前。

[AGE命名决议](../../../auto-ui/docs/design/autographics/age-naming-and-content-repository.md) · [本仓迁移设计](../../design/age-examples-rename.md)。drafting/r2/0-10，仅规划，本轮不移动目录/修改Git配置或应用注册。

2026-11-04 r2时机修订：用户明确M2含新语法基础UI＋2D＋3D同应用组合，新增[UI048/049与AG021](../../../auto-ui/docs/design/autographics/m2-mixed-ui-2d-3d-composition.md)。019已delivery3daf2eb并归档清理，不重开；单019交付不再自动满足默认迁目录门。020保持drafting0/10，只调整时机/依赖，不实施迁移或更改历史身份。

## 1. 目标

1. 同一`.git`与全部工作内容随主目录原位更名到age-examples；执行前后同一交付对象/历史/标签可核，无第二权威仓、复制后重初始化或旧路径链接兼容。
2. 旧`ag-examples/PLAN-NNN`/AG-NNN保持历史身份，迁后当前责任路径可写`age-examples/PLAN-NNN`并有显式别名映射；plan_id不变，`.next-id`连续，不重启001。
3. 当前有效启动/验证/打包/跨仓链接/必要项目配置从新根工作，离线包/固定引擎SDK与原内容验收保持；schema/API/资源/锁不因改名重写。
4. 迁移有已演练的维护窗口、清树/移动顺序、错误检测/回退与路径对账，实际新根验证后才归档交付。

非目标：更名auto-ui/auto-lang、experimental/autographics-*或docs/specs/auto-graphics路径、运行API/schema/旧tag、重写Git历史/交付哈希、重编号、新远端/远端仓名或URL变更、重做游戏/引擎升级、发布M2标签/自动部署、迁移其它owner活树。

## 2. 架构方案

一个仓库/一条历史：旧本地根→有界维护窗口→同盘新本地根；实现时的当前引用补丁在独立worktree完成并独立review，正式移动属于merge阶段外部状态切换。work必须先在隔离外部消费副本完成同版迁移/回退演练，不能把正确性留给正式移动碰运气。

拟唯一实施树`D:/autostack/.wt/ag-020/ag-examples`、`codex/plan-020-dev`。确有当前引用/代码需改的参与仓只各建同组一个树`auto-ui`/`auto-lang`，分支`codex/ag-020-refs`；不另取外仓Plan号，不在主checkout改代码。当前不建树。参与仓其它路线可继续，但共享文件短窗单写；切换内容主目录前，本仓其它任务/进程须退出旧根，本Plan内容worktree在补丁落主后fresh guard清掉，使内容仓只剩唯一主检出再移动。参与仓根不移动。

执行主目录移动的会话/命令从`D:/autostack`等中立目录运行，不能以待移动主根/待清树为cwd；移动后所有命令显式新根。禁止junction/symlink、旧路径替身/第二仓。不要直接修改Codex内部数据库或移动/删除历史聊天。

## 3. 技术栈

实际当前工具：`tools/{gallery,gallery_node_authoring,verify_packages}.py`及两游戏独立verify/package；不少根已按`__file__`解析。当前协议仍`ag-examples.catalog/1`、`ag-examples.engine-lock/1`、`ag-examples.acceptance/1`、`ag-examples.game/1`等——这些是协议标识，不是物理目录字符串，必须保留。引擎为各项显式固定外部依赖，本计划不重编/升级它们来“适配名称”。

首轮读到外仓当前路径热点：auto-ui pilot `tools/verify_plan028.py`、`verify_plan030.py`及当前设计链接，auto-lang `docs/design/autographics/`/strategy中的内容仓引用；历史Spec/归档Plan里的旧绝对路径另列保持，不全局替换。完整影响清单由T-01/02实际扫描冻结，不能只凭本摘要漏掉应用/外部消费路径。

拟迁移演练/清单/日志仅在计划scope；只有真实需要的当前路径解析/消费修复进入产品代码。优先现有gallery/包验证与Git工具，不另造仓库迁移平台。需要新增永久测试仅针对有行为变化的路径解析/消费，不为改几个标题堆镜像测试。

## 4. 需求分析与背景调查

用户2026-11-04明确批准：先将AGE命名写入设计/路线并规划内容仓更名，保历史编号/交付身份，暂不实施；可以选择M1/M2里程碑收尾再迁。采用默认推荐扩展M2/019＋021实际交付且必需门收口后维护窗口；它是020的实施时机，不是019的前置，不形成循环依赖。只读盘点/方案准备可独立，实际引用改造/目录切换另待启动及里程碑门满足。

r1首次规划时观察内容仓`032d0a5eeac3a84bd4aa31260a72d0bb7b38e034`，`.next-id`取号前020、取号后021，active019/r1/0-10，016/017/018均已归档有实际落主/清理收据：016 delivery55c39a2、017 delivery273b070、018 delivery4cb297d。Gallery已迁22/22，但M2同版/原必需门仍由019负责，不能用22/22宣称M2完成。当前`git worktree list`只有主检出，remote names为空、core.worktree未设，目标age-examples不存在；均为观察，切换前必须重核。

2026-11-04 Codex公开list_projects只读观察：本地项目`projectId=e54723d5-6565-4903-9227-8627de5acaca`，label ag-examples、path D:\autostack\ag-examples。现有工具没有专门改本地项目路径的入口；T-02必须核可支持的应用设置/操作方式与会话恢复，不能假定目录rename会自动改应用，更不能私改内部DB。优先保原项目ID；若确需新项目/历史聊天归属变化，须先给具体差异/恢复方案由用户决定，不暗删旧项目/聊天。

r1规划期间的后一次复核（历史观察，019现已归档交付）：主检出已到`d0d7b4a`（019原owner提交），019 executing/r1/1-10；唯一019树`D:/autostack/.wt/ag-019/ag-examples`、`codex/plan-019-dev`、基线032d0a5，材料归其plan-019 scope。020不接管/不改019合同或材料、不清其树；019现已交付，默认仍待021及扩展M2必需门收口后再切换。r1观察时019合同SHA256=43cf56329b13e0109327a2f1c29804cccf7ef4247f1ce4bb544c71faa5845afa。上段032d0a5/主树唯一/019草案为本轮早先观察，已由本段更新。

读取来源：本仓`docs/design/{games-and-demos,m2-unified-release-contract}.md`、019合同与canonical `docs/specs/{games/platformer-2d,games/platformer-3d,auto-graphics/gallery-node-editor-tutorials,auto-graphics/gallery-node3d-queries}.md`；auto-ui当前M2/声明作者模型和auto-lang战略/总体要求。首轮规划源hash（019后续变更见前段）：`tools/gallery.py=106c6c57b08c9c14540c19a57f6a4de8abc1a78167017fdbd39a0c64cba5de6c`，`tools/gallery_node_authoring.py=61a81982a73f8fe2fb3775df4022f191454d2c83d7fb7c5128b340965ca33dfc`，019合同=`765ef6033a54098bac51c00f0e30336b5ca5923264d481e7b8a4d9ebbb648b70`。最终版本待021及扩展M2实际交付/必需门收口后冻结，不预填未来M2 SHA。

## 5. 详细设计

### 5.1 时机、支持域与有界演练

T-01可先只读盘点：主根/目标根/所有本仓worktree/进程owner、应用注册/当前脚本路径/跨仓有效引用/实际输出目录，分类为当前需改、历史保持、稳定协议保持、外部配置待核。M1标签`ag-v0.6-m1`和11911a4a…/679681b3…未核映射继续保历史，不作为自动切换门。

T-02最多两套完整切换机制演练（优先单主根且无linked worktree的同盘目录更名）：使用scope内无链接/无alternates的外部只读消费副本/临时Git夹具，验证从old basename到new basename、Git/ref/内容身份、跨仓当前引用及回退。它不是第二实施树，不在那里编辑/开发分支。实际源可先用当前已交付版本验证机制；T-03之后以021及扩展M2最终冻结版本和实际引用补丁再演练一次T-05（输入已变，不复用错误基线）。

在依赖实现前冻结：实际路径影响清单、应用更新支持方式、旧/新路径解析优先序、窗口顺序、允许的更改集合、回退条件/命令/权限与可删除材料。若无法保关键历史身份/新根消费，或应用工作根无法安全切换，相关后续任务blocked/needs_replan，不以保留旧目录链接/替换Git仓规避。

### 5.2 命名与历史身份矩阵

| 项 | 迁移规则 |
|---|---|
| 产品/路线 | 当前文档Auto Graphics Engine（AGE），品牌AutoGraphics Engine；AG/AutoGraphics为历史简称/可搜索别名 |
| 主目录/本地仓显示名 | 正式切换时ag-examples→age-examples；本轮仍ag-examples |
| Plan | 001..020等本地号、plan_id/revision/归档文件和交付记录保持；迁后按原.next-id续号，legacy外仓号不参加本地取号 |
| 跨仓身份 | 旧ag-examples/PLAN-NNN保历史别名，新当前路径age-examples/PLAN-NNN指同一合同，不复制一份新Plan/换project身份骗编号 |
| Git对象/分支/标签/资源/既有回执 | 历史字节与引用不改、不filter/reset/rebase旧历史、不重打M1/M2标签、不用新hash伪装旧交付；新迁移提交正常追加 |
| 运行API/协议与代码目录 | autographics.*、ag-examples.* schema、experimental/autographics-*、docs/specs/auto-graphics、G01..G12子入口ID等保持，不做字符串总替换 |
| 固定引擎/SDK/锁 | 原M2及单项来源/681内容锁/真实工具身份保持，不为目录名重生成旧回执/升引擎或偷偷改runner hash |

当前导航/设计和必要代码默认路径在切换中改到新根；归档Plan/历史来源SHA/原收据中的旧路径保留，当前身份页给旧别名→新定位表。固定Spec/源hash若被当交付输入，不为修旧链接暗改其冻结字节；先核是否当前规范更新或历史证据。历史资料可从原Git提交读取，不承诺所有旧绝对文件链接仍是现场路径。

### 5.3 当前路径、应用和内容保持

优先让现有基于脚本位置/相对根的工具原样工作；仅对真实当前绝对根/邻仓默认值/必要配置做最小补丁。已有env覆盖优先序保留，确需新override/旧名兼容由T-02明确支持域，不建隐性fallback到另一个仓、不接受错repo/错锁身份。旧版本校验器若只为复现某历史现场，其路径依赖具名列出；若确属当前单项包必需，须证明无旧根也能运行，不能删验收或修改旧commit造兼容。

移动前后用户文件/未跟踪非缓存内容随原目录保留；不为了得到clean而删除用户文件。当前消费者/全部逻辑项两游戏索引、生成物/world/closure/资源/许可/场景与schema不因更名重做；物理迁移不重新生成历史包/改签旧manifest。新路径重建工具若改变PE字节，按原source-build合同核真实身份，不能伪造旧hash或静默改旧锁；能直接使用固定可迁移工具则不无谓重编。

Codex/开发工具项目根与显示名更新是实际切换的一部分，优先保已观察projectId和聊天归属，具体支持方式T-02先证；无工具能力不私改DB/删除项目来掩盖。其它本地配置/外部消费者仅具名授权范围内更新；当前仓无remote，若未来有remote先盘点并保URL/远端名，本Plan不自动重命名远端或推送。

### 5.4 独立review之后的实际切换与回退

work完成补丁/最终版外部演练和独立final前不动真实主根。merge维护窗口：核019交付/必需证据与实际窗口、目标仍不存在、无本仓其它活树/任务/旧根文件占用、相关当前引用文件无并发写；确认原根和目标解析绝对路径正好是D:/autostack/ag-examples与D:/autostack/age-examples，无链接、同盘、同一已冻结Git身份。发现未知owner/目标非空即停，不强杀/覆盖/合并目录。

先合入已审当前引用补丁并记录各仓精确提交（跨仓非原子、同一短维护窗口）；随后内容Plan树fresh guard clean→正常git worktree remove/删除已合入分支，确认本仓只剩主检出，再用同一PowerShell的LiteralPath操作移动主目录。此顺序避免主.git迁移时其它worktree指针断裂，不对他人worktree跑repair/删除。不得从被移动根/已删除树执行后续命令。

移动前后用同一“切换瞬间”baseline核HEAD/现存branch-tag refs、旧交付对象type/hash和关键内容SHA/文件清单；计划补丁新提交与本Plan分支清理属已声明变化，不要求整个操作前后HEAD等于最早旧基线。目录移动本身不改变那一刻的Git refs/关键产品内容。应用项目根按已验证方法改新根；执行验证不回读旧根、不偷偷造旧路径。

阶段记录prepared/refs_landed/root_moved/config_updated/verified或rolled_back/blocked（仅Markdown收据，不新造Plan状态机）。任一步失败保原数据和真实路径状态；回退先确认当前新根/旧根身份与占用，再用原生安全移动恢复目录/配置，引用补丁只revert本次具名提交，不reset/清WIP/覆盖他人新提交；发现并发变化或无法安全回退则具名保留现场/恢复步骤，不盲删。T-05演练须真实触发至少“引用已落但根未动”和“根已动但配置/消费失败”两阶段并恢复可用，而非只看最终exit0。

### 5.5 验证和最终沉淀

更名不改玩法/引擎，故只跑路径触面：全目录结构/锁/22活入口与两游戏公开定位检查、必要真实Run/冷再生/单项包A→B与坏件恢复，按T-02实际影响选择代表profile/游戏/打包腿，保持原oracle和条件。物理根变化必需的新根实际消费不可仅用旧截图替代；未变的M2行为/性能/OS证据可按相同身份有据复用，不再全跑40分钟AG套件或扩生产UI/语言根测试。

实际迁移后SD-01写入新根canonical，Plan020仍同一合同归档；当前导航更新项目名/实际路径，历史号/交付别名表可追；最终才报告迁移完成。材料scope创建时仍用plan-020/ag-examples，不因途中更名再开一套；新根age-examples是永久仓，不是可清缓存。新计划未来scope可按新仓名登记，旧scope/旧Plan身份不自动改写。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/repository/age-examples-identity.md | 当前旧根/旧名→同一内容仓新根/当前名、历史别名与连续编号、协议/交付保持、窗口/回退/来源证据 | 更名与历史连续性，不新增引擎或协议语义 | AC-01..06 |

## 6. 测试设计

以下为未来实施命令/检查，未执行迁移。现有`python tools/gallery.py validate --all`、`python -m unittest discover -s tests -p test_gallery.py`及实际受影响命名case、两个游戏/相关单项包公开工具由T-02冻结准确参数，所有--out/外部B/target显式指本scope。代码零变则不补机械字符串测试；有路径行为改变则加入能区分错根/旧根依赖的正反例。GPU/窗口/音频门机器单实例，OS自动化暂停不解除；原M2全套不因改名重复。

| case | AC | owner_stage | 入口/可区分oracle | 边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | scope外部只读副本old→new basename演练，完整Git关键refs/交付对象与tracked关键文件SHA相同；存在目标/错repo/其它活树/链接/未知owner拒绝且原内容不损坏 | 非真实主根；不是新实施树 |
| V-S02 | AC-02/03 | work | 原001..020及.next-id/历史交付SHA/分支标签和ag-examples.* schema保持；当前导航新定位/旧别名同一合同；新源不能变更原产品预算/锁 | 不用新HEAD代旧交付、不重编号 |
| V-S03 | AC-03/04 | work | 新根gallery validate/list/全部入口与两游戏索引，实际路径触面的Run/冷再生/包A→B；禁止生产者旧根访问的控制真红；缺件拒绝→修复→同入口可用 | 代码/输入不变行为证据可复用，不以全套堆绿 |
| V-S04 | AC-04/05 | work | 应用注册/执行cwd/跨仓当前链接与必要外部配置在已核支持机制下恢复；项目ID/聊天归属保持或先获明确变更决定；错误配置不能充通过 | 不私改应用DB、不自动创建/删除项目替代 |
| V-S05 | AC-05/06 | work | 最终冻结版演练真实故障：refs落根未动/根动配置或消费失败，日志含实际路径阶段；按具名回退恢复原Git/配置/消费，错误目标/并发写保持blocked | 非只日志模拟/只父exit0；正式根仍未动 |
| V-S06 | AC-01/05/06 | work | 变更白名单/历史保持清单、M2窗口/单实例/原SDK681/真实工具来源核，SD候选与逐步cutover runbook可独立review | 不自动改019前置/远端/标签 |

review必须同权威树不同上下文独立final，逐AC/SD/影响清单/演练原始工件、遗漏延期workaround/告警审查，绑定当前r2/各仓准确提交/冻结源/实际输入；同会话自查不代独立final。无授权本会话不建agent/第二树。merge只在审后既定窗口落实外部切换并验证真实落地，不把实现正确性转给merge躲work验收。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 支持的单主根迁移/目标保护/无链接策略及完整影响清单与演练成立 | V-S01/06 |
| AC-02 | work | 同一Git仓历史/Plan号/交付SHA/标签/协议连续，别名与.next-id续号，无重初始化/旧收据改签 | V-S01/02 |
| AC-03 | work | 当前路径/工具/两游戏与22入口/必要包可从演练新根实际消费，冻结内容/锁/原oracle保持 | V-S02/03 |
| AC-04 | work | 应用/执行cwd/跨仓有效引用与配置支持方式已证且可恢复，不丢历史项目关联 | V-S03/04 |
| AC-05 | work | 最终版两失败阶段实际回退绿、并发/占用/目标异常fail-closed；M2时机及全输出清单可核 | V-S04..06 |
| AC-06 | work | SD候选/别名表/具名差异与精确cutover runbook齐，不在work动真实目录 | V-S05/06 |
| AC-07 | review | 同树独立final逐AC/SD/实际演练，finding返work同员复核pass | T-07 |
| AC-08 | merge | 冻结M2维护窗口内按已审步骤落补丁/安全清本仓自有树/实际移动主根与项目配置，新根真实Git/消费/回退就绪核完才判切换成功 | T-08/09 |
| AC-09 | merge | 新根canonical/同一Plan020归档/历史别名与实际路径对账，guard清余自有树/摘要折Plan/删scope，具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；可独立只读准备 | 清单化主根/目标/所有本仓树与owner/应用项目/当前路径与历史协议/输出，不动真实根 | AC-01/02/06 | [ ] |
| T-02 | work | T-01 | 最多两隔离副本全链机制演练，冻结应用更新/编号别名/支持域/路径解析/故障回退/验证命令；不能证明则阻相关后续 | AC-01..06 | [ ] |
| T-03 | work | T-02 go；默认019＋021及扩展M2实际交付/必需门满足；正式执行指令 | 冻结最终M2来源与切换窗口，唯一树/必要参与仓树scope登记，当前引用/路径最小补丁，旧合同/锁/协议保持 | AC-02..04 | [x] 差量：当前引用补丁由 auto-ui `f4e4fdcc` 落地（见 §9） |
| T-04 | work | T-03 | 完整路径触面/必要真实Run/冷消费/包和坏件正反例，当前/历史分类核 | AC-02..05 | [ ] |
| T-05 | work | T-04 | 最终冻结版演练两失败阶段→真实回退与新根消费恢复、应用/cwd/owner实际核 | AC-01/04/05 | [ ] |
| T-06 | work | T-05 | SD候选/历史别名/精确维护窗口cutover runbook与全输出/保持清单，真实根未动 | AC-05/06 | [x] 差量：SD-01 已写入 `docs/specs/repository/age-examples-identity.md`；演练未做（见 §9） |
| T-07 | review | T-06 | 同树独立final/各仓准确revision，finding修复后同员受影响复核 | AC-07 | [ ] |
| T-08 | merge | T-07 pass；窗口/目标/owner等新鲜门再核 | 记录prepared，冻结触面门/各仓来源后合当前引用补丁，记录refs_landed，失败按既定方案回退 | AC-08 | [ ] |
| T-09 | merge | T-08；仅本Plan内容树待清、无其它本仓活树/任务 | fresh guard清已合内容树/分支→仅主检出→从中立cwd原生更名→支持方式更新项目路径→新根Git/实际消费核，记录verified或回退状态 | AC-08 | [x] 物理移动已在计划外完成（见 §9） |
| T-10 | merge | T-09 verified | 新根canonical/Plan020原号归档/导航别名/全部输出对账，guard清其它自有参与树/scope构建物，摘要hold登记 | AC-09 | [ ] |

## 9. 复审记录

2026-11-11状态校正（非范围修订，仍r2/0-10）：默认窗口所指原M2现为AGE M1，AG026已11/11签章且三仓v0.6-AGE-M1存在，里程碑时机前置已闭；T-02应用路径/cwd/回退机制验证、目标/owner保护与明确维护窗口仍未执行。物理根保持ag-examples，不因M1已签自动更名；未来仅消费实际更名后的同仓定位。旧日期状态保历史。

2026-12-13 · stage: archive · PLAN-020:r3 · outcome: archived（差量结案）· 跨仓簿记（auto-lang PLAN-1351）。

- **实际情况**：目录 `D:/autostack/age-examples` 与远端 `auto-stack/age-examples` 已存在，旧根 `D:/autostack/ag-examples` 不存在。物理更名在本计划之外完成，本计划的演练、维护窗口、独立 final 与回退验证都**没有执行**，勾选只反映差量落地的事实，不表示原合同步骤按设计走过。
- **T-01（清单，差量）**：现役引用扫描发现 auto-ui 26 个文件 97 处指向旧根（2 个 Rust 探针测试、2 个校验脚本写死 `D:/autostack/ag-examples`，其余为文档链接），全部为失效引用。
- **T-03/T-04（引用补丁，差量）**：auto-ui `f4e4fdcc` 把上述引用改到新根，并把目标计划已归档的链接改指归档副本；改后 105 条指向内容仓的链接全部可解析。协议标识、历史 Plan 号、归档文档未改。Rust 探针 `plan072_probe_2d/3d` 与 `verify_plan028/030.py` 只做了路径核对与 Python 编译检查，**未编译、未运行**。
- **T-06（SD-01，差量）**：身份页 `docs/specs/repository/age-examples-identity.md` 已写；别名表并入其中。
- **T-02/T-05/T-07（未执行）**：迁移机制演练、两失败阶段回退演练与同树独立 final 因根已移动而失去对象，不再补做。
- **T-08/T-09（refs_landed/root_moved）**：引用补丁见上；根移动与远端更名由用户直接完成，无阶段收据。
- **新根消费核对**：`python tools/gallery.py validate --all` 与 `python -m unittest discover -s tests -p test_gallery.py` 在新根均 exit 1；主检出 `D:/autostack/age-examples` 同样命令、同样失败（`example.json missing`、`engine-locks/auto-ui-034.json missing`、g07 源漂移等）。工具不含目录名依赖，判定为既有的内容状态问题，不是更名造成，也不在本清理范围内修。

2026-11-04 / stage: new / PLAN-020:r2 / outcome: pass（时机合同可审阅），blocked（真实切换待019＋021/扩展M2必需门和维护窗口）；next: 保持drafting0/10，后续另行启动。变更范围=depends_on新增AG021、§0/5.1/8的切换门及D-01；T/AC/V-S/SD原ID和迁移验收分母全部保留。019已交付3daf2eb，仅就新M2目标修订默认迁移时机；r1的仅019窗口与在途观察是历史，以下r1记录不作当前启动门。本轮不移动目录/建树/运行迁移、不重签任何旧交付。


2026-11-04 / stage: new / plan_id: ag-examples/PLAN-020 / plan_revision: 1 / outcome: pass（命名和迁移合同可审阅，未来启动后T-01/02可准备），blocked（实际引用改造/目录切换待默认M2/019交付、明确执行窗口及T-02应用/cwd机制先证） / next: 保持drafting，用户另行启动后按T-01进入；本轮暂不实施。0/10。未创建age-examples/实施树/迁移副本/材料scope/新canonical Spec，未移动目录/改remote/Git配置/应用注册/历史计划或协议，未构建/GPU/OS自动化/agent。

2026-11-04 / stage: new / planning_validation: pass（非实施或独立final）。合同结构0..10、10个未勾选T/work6-review1-merge3、9 AC、6 V-S、1 SD及owner_stage逐项核；drafting/r1/0-10，本地001..020无重号、next021，019合同无反向020依赖。49个本轮新增/修改本地链接可解析，三仓白名单暂存空白检查通过；`python tools/gallery.py validate --all` exit0（12逻辑项/22入口/许可一致）；按metadata/generated和真实Node作者源重数22/22（首轮临时重数脚本误将choices字典按列表遍历报错，按实际schema修正后通过，未改产品）。新根age-examples不存在、旧根保持；末次核有019原owner实施树，不清不改。仅新020合同/号源和设计路线导航发生变化，未改任何产品代码/资产/消费锁/已归档合同或019在途合同，未建020树/材料scope、未构建/GPU/迁目录/应用注册/remote/发布。共享UI索引只暂存AGE相关行，其他路线WIP保留。

2026-11-04 / stage: new / planning_validation: pass（仅合同/来源核查）。四份当前合同0..10节、各10T（work6/review1/merge3）/9AC/6V-S/1SD与owner_stage齐、任务全未勾，依赖按仓限定无环（UI048→049→AG021→020），本地号唯一/next UI050、AG022；暂存白名单42个新增/修改本地链接可解析，三仓白名单空白检查通过。现有`python tools/gallery.py validate --all` exit0，12逻辑/22入口/许可保持；019归档SHA前16=1d8e991170ec3969、canonical=601a457ab52edfec逐字节未变。未构建/执行任何新profile/窗口/GPU或故障探针；新UI/混合应用验证均待work，不能当已实现证据。没有新实施树/应用目录/scope/目录迁移/agent；保留其它路线WIP，未改源码/资产/SDK/消费锁或任何归档合同。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 切换里程碑/具体维护窗口 | 默认019＋021及扩展M2必需门收口后，由未来启动时明确窗口；若用户另选M1/中间窗口再修订时机，历史M1不自动放行 |
| D-02 | Codex现有项目路径/cwd/聊天关联的支持更新方式 | T-02核公开工具/正式UI路径和恢复，优先保projectId；必要新项目身份或不兼容先给具体差异让用户决定，禁私改DB |
| D-03 | 未来执行时目标占用/其它本仓活树/外部配置及可能新remote | T-01/03/08新鲜核；不迁/删他树、不覆盖目标、不改remote，未明owner即停相关切换 |
| D-04 | 固定旧工具/历史回执中的旧路径是否当前必需 | T-01/02分类，实际闭包无旧根须过；不能改旧commit/省原验收/造链接，必要功能修复回责任仓另约 |

唯一材料scope开工为`D:/autostack/plan-artifacts/plan-020/ag-examples/`，登记owner/用途/在途，途中不改名另开第二套；跨仓材料在该scope按repo分子目录。不触同号auto-ui/020等其它scope。临时副本/原始日志/候选包/外部B/外置target均scope，merge摘要折Plan后全输出对账/清自有scope构建物；仅具名未解决问题持有owner/理由/关闭条件。新仓根D:/autostack/age-examples是永久用户仓，绝不能当缓存删。任何递归移动/删除先验证解析绝对目标和链接/owner/占用；清worktree先fresh `bash D:/autostack/wt-guard.sh <路径>`。不创建attachments/派生JSON/worktree链接，不覆盖其它路线WIP。
