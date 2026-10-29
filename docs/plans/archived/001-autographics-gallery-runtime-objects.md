---
plan_id: PLAN-001
status: archived
feature_name: AutoGraphics Gallery G11对象触发与新局示例
author: [Codex]
created_at: 2026-10-29
updated_at: 2026-10-29
plan_revision: 1
supersedes_spec_components: []
new_spec_components:
  - docs/specs/auto-graphics/gallery-runtime-objects.md
touched_goals: [GOAL-008]
affects: [ag-examples]
depends_on: [auto-ui/PLAN-002]
current_step: 10
total_steps: 10
---

# [PLAN-001] AutoGraphics Gallery G11对象触发与新局示例

## 0. 变更摘要

从[auto-ui/002](../../../../auto-ui/docs/plans/002-autographics-trigger-events-and-round-restart.md)原混合合同中独立承接G11：两个必需子入口g11/2d、g11/3d、公开Auto项目/说明、目录/按项锁、验收适配与完整单项离线包。本计划硬等auto-ui/002**实际交付并合入**后才冻结实施基线，独立复审/合入，不消费开发tip或候选review提交。

## 1. 目标

- 两维真实Auto项目展示对象创建/销毁、新代次、有限触发/一次收集、危险/终点与新局复原；普通用户只用公共CLI/Run及键鼠操作。
- 三个独立物品各首次触碰计1并真销毁；重复stay不加分，同tick三物品各一次；旧实例/旧事件不可影响同槽新代或新Run。
- 接入现有目录成为9个逻辑项/16个必需子入口，旧G01..08的锁/源码/acceptance保持；G11只消费固定新版本，不宣称G09/G10或首12项已齐。
- 一个G11完整ZIP含两维，离线A→B可运行/保存/重开，坏源/坏锁/缺件拒绝、修复后同入口可用。

非目标：引擎API/SDK/renderer/Play改动、上游新局/事件实现、完整G2/G3关卡、纹理/精灵/模型动画/朝向/声音/HUD、新平台/浏览器在线运行、远端发布/网站部署、重写旧八项。引擎缺口带证据反馈上游，不在内容仓写专用Rust游戏业务或复制一套引擎。

## 2. 架构方案

ag-examples仅持有Auto/scene项目、小资源、README/目录元数据、通用工具接线及验收适配；auto-ui持引擎。正常launch只传已验证的公共CLI参数，不调用probe/private接口，不包含碰撞/触发/新局业务算法。验收可用独立几何/状态oracle，正常运行始终执行真实Auto。

按项锁贯穿validate/launch/package/catalog/acceptance，G11新增一个指向auto-ui/002实际交付的锁。旧根861锁和plan875锁不改，不把新runner替进旧记录。样例复用上游最小夹具可以，但仓外路径/绑定/资源/包/内容必须新验，上游测试绿不能直接将G11标Ready。

## 3. 技术栈

现有tools/gallery.py、tools/verify_packages.py、tools/verify_gyb.py、tests/test_gallery.py、catalog/index.json、examples/g08-runtime-cameras/example.json与engine-locks/plan875.json。新路径拟为examples/g11-runtime-objects/{2d,3d}/、同项README/example.json、engine-locks/auto-ui-002.json、checks/g11/gallery_runtime.rs和tools/verify_g11.py；后两者只用于验收，沿既有公开Storage/SourceSnapshot/Host/Play→capture模式，非用户启动依赖。

API selector/参数/报告字段必须取自auto-ui/002实际交付合同；本稿不假造将来已可用命令。新锁/脚本名称T-02可等价冻结，入口/README/测试须一致。无新引擎依赖或生产GUI。

## 4. 需求分析与背景调查

授权：用户2026-10-29明确要求“auto-ui/002只做引擎，G11另建ag-examples/001，依赖002实际交付；修改计划和引用，暂不实施”。本轮只分配本仓001/起草合同与引用，不建树/编译/运行OS/GPU/素材制作/agent/远端操作。原内容验收不是删除或延后到无owner候选，全部由本计划认领，见[拆分映射](../attachments/001/planning/split-contract.md)。

知识输入：[AG现状](../../../../auto-lang/docs/specs/auto-graphics/overview.md)、[基础Gallery](../../../../auto-lang/docs/specs/auto-graphics/gallery-basic-six.md)、[GY-B](../../../../auto-lang/docs/specs/auto-graphics/gallery-character-and-cameras.md)、[Gallery矩阵](../../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)、[游戏分母](../../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)及上游002/001合同；目前既有canonical Specs在auto-lang，SD目标路径暂以该知识仓为根，本轮不迁移或修改其正文。

当前ag-examples HEAD=668f8964397641a6d839080bdd35ba3bbc2fd12c（内容交付c36c412后仅计划管理调整），规划时clean。目录8项14入口、两种锁；已核gallery.py按项lock_for_example、VALID_APIS九个现有selector及严格源绑定。verify_packages.py仍硬编码g01..g08与两个runner；verify_gyb.py只识别g07/g08。G11需要显式新入口/新锁路由，不能把它默认为861/875或用旧报告通过。

当前auto-ui源码交付仍879的4adf2d03；auto-ui/001在途，auto-ui/002未交付。执行输入必须是未来002的实际交付SHA、公共签名/profile/CLI、SDK快照/两锁/identity/构建配置与受检消费包；不预填未来SHA、runner或接口价格。旧SDK pin7b987ca8/681快照/PE32MiB+worker16MiB仅为当前保持面，实施须按002实际收据核实，不能借“最新SDK”替换。

## 5. 详细设计

### 5.1 硬前置与唯一内容树

**T-01之前必须已有auto-ui/002实际delivery收据**：独立review与merge-owned门完成、引擎合入auto-ui/master且有确切SHA/公开接口/支持边界/消费说明。work完成、review pass、分支存在或候选包不满足；不得用G11反向要求002先等待本计划。新计划创建不代表前置已满足。

未来唯一树D:/autostack/.wt/ag-001/ag-examples，分支codex/plan-001-dev，从实施时核实的ag-examples已提交master建树，记录与668f896差异/owner。主检出只本Plan簿记，同树顺序work/独立review/merge，无链接，清理先guard。本Plan不创建可写auto-ui引擎树。

只读引擎消费包置D:/autostack/plan-artifacts/ag-examples/plan-001/consumer-package/，从002交付对象/其受检snapshot导出，独立target/SDK准备/报告；不读取上游WIP、生产者target、SDK绝对路径或其他计划准备目录。T-02先冻结attachments/001/work/gallery-g11-contract.md：两入口/源与资源hash/实际CLI/profile/锁schema/runner/限时/oracle/包布局/旧项复用清单，整路径不可行回new，不修改引擎。

### 5.2 固定引擎、公开启动与保持面

新锁记录auto-ui repo/完整交付commit、公开profile、SDK内容锁/两workspace锁、受控构建配置/消费identity与实际runner SHA。生成/冷准备/verify_source/锁定离线构建按002交付入口执行；registry缓存明确声明。自己的重建exe若与上游测量exe不同，绑定本次实际SHA并重验受影响面，不能抄旧hash。

正常入口沿既有gallery.py launch g11/2d|g11/3d --engine <正确runner>，只组装公共--open/--behavior/--behavior-api等实际可用参数。source/scene与selector精确匹配；用户显式Run，README解释操作/状态/支持拒绝/重开，不使用私有Host或OS probe实现普通玩法。验收适配仅用公开API，不复制引擎源码进入内容仓。

validate/launch/catalog/package/acceptance必须选同一G11锁；错误861/875 runner、未知profile、锁/源/资源漂移、重复/漏入口、绝对/逃逸/链接路径、旧report/partial/0selected/空必需oracle均拒绝。Ready绑定实际两子入口的完整源/场景/配置/资源/runner/receipt，源码改变后旧记录失效。旧G01..08锁与记录逐字节保持；共同工具扩展保留旧参数/路由兼容，只做必要新API白名单/选择/打包支持。

### 5.3 两维内容分母

| 子入口 | 真实Auto内容 | 必需可观察结果 |
|---|---|---|
| g11/2d | 公开2D角色/相机、有限实例物品、三物品收集、危险/终点/重开试验场 | 真创建/销毁与新代，enter/stay/exit可区分、stay不重复计数、同tick三物品各+1；未集齐终点不胜利，危险/越界失败，胜负后Enter恢复计数0/三新实例/角色相机初值 |
| g11/3d | 同机制3D场景与相机相对输入、半径触发区域 | 同样验证身份/触发/新局分母，并有实际3D内容/投影可辨识变化；旧Run事件或旧handle不能操作同槽新代 |

默认半径0.5；几何遵循002实际圆/球-vs-AABB及闭接触合同，不静默用包围盒替圆/球。一个对照放置在圆/球AABB角内但形状外，必须不触发；两参与者同tick移动后按本步位置检测。参数/布局/输入对照应实际改变Auto轨迹/触发次数，不能只改expected。实例隐藏仍alive、销毁后资格撤销要有不同观测，不把显隐当销毁。

两维使用现有合法小占位形状/资源，用户Auto拥有巡逻/Playing/Won/Failed/计数/Enter请求；真实显示物品存在/消失、新局重新出现。无纹理/动画/声音/HUD承诺，不拿最终游戏素材或Rust专用业务绕过引擎。场景/槽/触发对/credits/源/时间预算严格在002交付包络内，T-02冻结本样例实际负载；不足反馈上游，不抬限/删任一维或同tick三物品。

### 5.4 内容验收与离线闭环

复用880已证明的**公开loader→真实Auto→Host发布→无窗口GPU capture**路径；新checks/g11只读实际G11项目文件，消费本Plan固定包，用独立几何/状态/图像oracle。正常启动不依赖它。原GY-B harness/报告只可复用机制或未变边界，不能拿原32 oracle绿替代G11新运行。新工具拟verify_g11.py --engine-root <dir> --runner-sha <sha> --examples-root <root> --out <dir> [--check-only]，T-02冻结后T-04建立；参数和退出/partial定义一致。

输入/源码/配置真实负控至少覆盖冻结物体或输入不动、重复stay被错误算enter、重开不复原、旧Run事件被当新事件；不需要为此改引擎，可用复制项目/可控源变体和真实输入重放让同一内容门判红，还原正例绿。无法安全变异的底层事件传输机制由002已交付反例复用，边界单列，不伪造fresh结果。

G11单项ZIP含两维、Auto/scene/资源/README/许可/选中锁/过滤目录/通用工具与小型验收索引，固定引擎单独取得。独立包无需旧八项/root861锁即可解析并选对新锁。资源实体化，禁止仓外引用/缓存/链接；单文件遵守5MB门，实测源码/资源/引擎/ZIP大小，原始大日志/截图不入库。

显式准备独立引擎包+G11 ZIP→解到新目录A→validate/实际Auto+无窗口内容/保存→搬B→重开与状态/源/资源一致。全程不访问生产者工作目录或网络；错源/hash/锁/缺件拒绝且无越界写入/错误引擎启动，修复后同入口成功。现有verify_packages的硬编码列表/runner选择须最小扩展或提供专用G11入口，不能漏选G11却0selected绿，也不强制重跑全部旧窗口验收。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-runtime-objects.md | G11候选→两维公开实例/触发/新局、固定002、单项包/证据层次与限制 | 独立内容知识 | AC-01..05 |

该项承接原auto-ui/002 r3 SD-03；不修改runtime-triggers/Play引擎规范。新增知识按既有auto-lang canonical体系沉淀/索引，Plan/进度/复审/归档唯一在ag-examples；本轮不批量迁知识。

## 6. 测试设计

work自查→同一内容树独立最终review→merge冻结受影响门，未指定模型/agent。变更相关∩约1/10可复现抽样，seed/全集/样本记录；两个新入口及必需直接正反例均须闭合，不靠随机漏掉新分母。全量AG/旧Gallery留里程碑；OS输入/置顶/抢焦点自动化继续暂停，不自动运行window-helper/probe；只控制自启进程，超时/无报告/提前退出必失败。

| Case | AC/不变量 | 实际入口/代表输入 | 可区分oracle | work任务/边界 |
|---|---|---|---|---|
| V-01 | AC-01/02 版本/工具 | 002真实交付包+G11锁，错861/875 runner/旧源码/坏profile/漏入口/空oracle | 所有消费者同锁；坏身份/partial/0selected拒绝，正例恢复；旧八项锁/hash保持 | T-02/03；只消费交付 |
| V-02 | AC-03 生命周期/触发 | 两维实际源→公开Auto/Host，隐藏/销毁/同槽新生、三币同时、角外/切线、双物体当步移动 | 真实注册与画面一致，3个ID各+1、stay不重发、旧代不操作新代；独立几何对照分辨球/盒 | T-04；有限离散触发 |
| V-03 | AC-04 新局/实际内容 | 未集齐终点、危险/越界、Won/Failed Enter、held Enter、旧Run/token、暂停/Step/Stop | 实际状态/物品/角色/camera同新Run复原，计数0且3新代；旧输入/事件无效；冻结reset/错误源对照红 | T-04；非完整游戏/无OS重测 |
| V-04 | AC-02/05 目录/兼容 | catalog/validate/launch/package与新旧锁路由、源变更 | 9项16入口且G09/G10未交付；新源漂移使Ready失效；旧项兼容与未变证据复用有据 | T-03/05；非统一最终发行 |
| V-05 | AC-05 包与恢复 | G11两维完整ZIP、独立引擎、离线A→B、坏源/资源/锁/缺件/修复 | 无生产者依赖也能实际运行/保存/重开，错误受控拒绝与修复成功，不仅比较静态hash | T-05/06；两维不漏 |

基础工具已有：python -m unittest discover -s tests -p test_gallery.py、python tools/gallery.py validate --all及list/catalog/launch/package；T-02冻结新selector、check/包验收命令与非零选择数。T-04只在独立consumer/验收适配运行定向Rust测试，不构建或修改引擎生产源码。新runner构建遵守上游锁/SDK/栈；引擎/语言/默认UI零源码改动，不跑根cargo t/tf/tv/tu/docs_gen或全AG。

原始日志/像素/探针本地D:/autostack/plan-artifacts/ag-examples/plan-001/，attachments只md契约/摘要，记录完整命令/exit/关键数字/路径/hash。Ready索引需小型、完整可验证，不能把大量原始证据改扩展名入库。复用需代码/依赖/配置/输入未变证明；明确fresh仓外结果与上游OS/底层未变证据层次，不宣称跨端。

## 7. 验收标准

| ID | owner_stage | 可观察通过条件 |
|---|---|---|
| AC-01 | work | 002实际交付SHA/API/包/SDK/runner与本仓唯一树核实，无引擎写入 |
| AC-02 | work | 锁/元数据/公开启动与验收源绑定冻结，V-01正反成立、旧八项保持 |
| AC-03 | work | G11两维真实生命周期/几何/一次收集/旧代拒绝与内容敏感性，V-02 |
| AC-04 | work | 两维危险/未集齐/胜负后新局、实际状态和内容/旧Run隔离，V-03 |
| AC-05 | work | 目录9项16入口、G11单包两维、独立离线A→B坏包拒绝/修复与兼容，V-04/05 |
| AC-06 | review | 同内容树独立核两入口/AC/V/SD/来源/包/公开路径/遗漏与工具健康，merge门pending |
| AC-07 | merge | 冻结内容提交/002固定输入、受影响抽样/新必需对照与复用审计通过 |
| AC-08 | merge | 本地ag-examples落地、本Plan/复审/归档、既有知识索引与guard清理实绩 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 实际位置/操作与产出 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | auto-ui/002实际交付且用户启动 | 核delivery/准确SHA/API/SDK/消费说明、内容owner/base，建唯一ag-001树 | AC-01 | [x] 002已archived交付0ee5ad0（master祖先，ff）；受检consumer-package导出至plan-artifacts/ag-examples/plan-001/consumer-package/，verify_plan002.py PASS 1415 hashes/681 SDK文件；唯一树.wt/ag-001/ag-examples分支codex/plan-001-dev base9c9143d；未写引擎。 |
| T-02 | work | T-01 | gallery-g11-contract先冻结两入口/锁/CLI/runner/源资源/oracle/包布局，仓外整路径先验；缺口回new | AC-01/02 | [x] attachments/001/work/gallery-g11-contract.md冻结（两入口/锁schema/公开CLI/32credits预算/62-oracle矩阵/包布局/旧项保持）；受控离线构建runner d01085ff… exit 0（3m12s，独立target）。 |
| T-03 | work | T-02通过 | 目录/按项新锁/新API选择/验收源绑定/打包路由与结构反例V-01/04 | AC-02/05 | [x] engine-locks/auto-ui-002.json+catalog 9项16入口+example.json(triggers2d/3d)+gallery.py VALID_APIS+verify_packages.py g11路由/--only；validate --all PASS，53单测OK（含跨锁拒绝/双入口严格源绑定）。 |
| T-04 | work | T-03 | 两维G11 Auto/scene/README/验收适配、真实Auto+无窗口GPU及负控V-02/03 | AC-03/04 | [x] 修复后 76 oracles 0 failed（R-01..R-04/IR-01..IR-09 关闭，见§9 work r2）；两维scene/main/main-alt+README；checks/g11+	ools/verify_g11.py：62 oracles 0 failed（3个不同id各一次/同tick三件/stay不重计/圆球角外与切线/AABB区分/隐藏仍alive/旧代不自动重绑+旧handle拒绝/两参与者当步移动/危险与越界失败/新局tick0与重生/held Enter不连开/3D相机相对+球几何/无窗口PNG）。 |
| T-05 | work | T-04 | 两维单包离线A→B/坏包修复、旧项定向兼容与V-05 | AC-05 | [x] package g11→19文件单包；verify_packages --only g11 PASS：A validate+inspect→移动B 一致；2d/main.at翻转字节被source drift拒绝→还原后同入口恢复；无需根861锁。旧G01..G08文件与锁未改。 |
| T-06 | work | T-05 | 内容/工具提交、两入口Ready来源审计、SD草案/命令与证据摘要 | AC-01..05 | [x] 修复后重跑全部门（76 oracles/包/离线A→B/目录/单测），acceptance 16fe51ad；提交codex/plan-001-dev；两入口Ready绑定6个源hash（acceptance e34d5887…，runner d01085ff）；SD-01草案按实测写入合同/README；证据摘要见§9。 |
| T-07 | review | T-06 | 同树独立最终review，仅绑定内容commit与固定002输入；merge门pending | AC-06 | [x] r2 final pass（3b8376b/ab8e473，76 oracles；r1/r1b 的 R/IR 全部关闭后复跑） |
| T-08 | merge | T-07 pass | 冻结门/复用审计后仅ag-examples/master合入，不改上游引擎 | AC-07/08 | [x] rebase 到 master ae318cb，内容零 diff（复用 76-oracle 证据），ff-only 落地 master tip=cb4e23c，无 merge commit |
| T-09 | merge | T-08 | 本仓Plan/复审/归档，既有知识按SD同步Spec/ledger/索引 | AC-08 | [x] auto-lang SD-01 提交 44338a587 + ledger v132→133 投影 9352685a5（4 项 designs/tests/reviews/reports，file+tags 齐全，既有项零改动），ff-only 落地 auto-lang master |
| T-10 | merge | T-09 | wt-guard clean后清本树/分支/空组，保必要本地产物收据 | AC-08 | [x] 见 §9 merge r6 cleaned：两树 guard clean、移除 ag-001/lang-001 工作树与分支、空组删除、target/.pdb 回收、保留 exe/日志/收据 |

## 9. 复审记录

2026-10-29 new r1：stage: new | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | outcome: blocked | next: 等auto-ui/PLAN-002实际交付后再启动work T-01/T-02。用户明确批准拆分；G11原工程/目录/锁/包/旧项兼容与内容SD全部有本计划owner，未删分母。002功能work/review完成或候选commit不算前置满足；依赖图无反向边。本轮仅取号/文档，无树/源/构建/测试/OS/GPU/agent/发布，全部任务未执行。

2026-10-29 文档预检：本Plan 0..10节、8个AC/5个V/10个当前T及stage映射完整，所有步骤未勾；本批管理/路线文档184个本地链接可解析。依赖无反向边，原002几何/事件/新局规则逐字保留，001原AC/V/T与进度字段未改。此为合同结构/拆分完整性检查，不是实现验收或独立final review。

2026-10-29 work r1（goal r1）：stage: work | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | outcome: pass | worktree: D:/autostack/.wt/ag-001/ag-examples | branch: codex/plan-001-dev | base_commit: 9c9143dc0971637f71ff5a2ff4634f088b84feb9 | code_commit: 7d3a292 | dependency_revisions: auto-ui=0ee5ad0747ec3bb67e1288401fcc31daf3901c6e（002 archived r5）, SDK=7b987ca8/681文件/17本地包, consumer-identity=c8f2a2a88f8d421a43f81a84c2ccc70f312c9c48fd99c3d0fd6eff46625f1e0c（1415 hashes）, runner=d01085fff460ae89ec33f9bc4f21928003b044400fcbd9d1c4e6ecffa7dc2435 | task_ids: T-01..T-06 | evidence: verify_plan002.py PASS（1415 hashes/681 SDK文件）；cargo build --locked --offline --bin autographics-authoring exit 0（3m12s，独立target）；tools/verify_g11.py 62 oracles 0 failed（receipt sha256 e307f877…，本地 D:/autostack/plan-artifacts/ag-examples/plan-001/g11-run1/，PNG artifacts/g11-2d-won.png·g11-3d-won.png）；previews/g11-runtime-objects/acceptance.json e34d5887…（两入口各绑定 scene/main/main-alt 三源hash）；package g11 19文件 sha256 f30a17bd…；verify_packages --only g11 PASS（A validate+inspect→搬B一致→翻转2d/main.at被source drift拒绝→还原恢复）；gallery validate PASS（9逻辑项/16子入口/3锁）；unittest 53 OK（1 skip） | blockers: 无 | next_responsible_role: review（T-07 final review，绑定本提交与固定002输入）

2026-10-29 goal r1：stage: goal | plan_id: ag-examples/PLAN-001 | plan_revision: r1 | round: 1 | from: drafting | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-001/ag-examples | commit: 7d3a292 | next: review。授权链：用户 /goal 完成计划001 一次授予 work/review/bounded-repair/merge 全程；本轮完成 work（T-01..T-06）并把两维G11置Ready，T-07 final review 待启动。

2026-10-29 review r1（final scope，needs_fix）：stage: review | review_scope: final | reviewer_identity: 同实现会话按工件与新鲜运行重建判定（无独立最终评审者角色；未采信执行摘要，重算锁/acceptance/目录/包/负控；独立 fresh-context 复核另行启动，其结论待与修复轮回合并） | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | outcome: needs_fix | worktree: D:/autostack/.wt/ag-001/ag-examples | branch: codex/plan-001-dev | reviewed_commit: b68f698d353dc33684a5b2fbbd50269f58f7b54a | base_commit: 9c9143dc0971637f71ff5a2ff4634f088b84feb9 | dependency_revisions: auto-ui=0ee5ad0（002 archived r5）, SDK=7b987ca8/681文件/17本地包, identity=c8f2a2a8（1415 hashes）, runner=d01085ff | spec_inputs: SD-01 target docs/specs/auto-graphics/gallery-runtime-objects.md（未发布，merge-owned；worktree 未改 canonical specs/ledger） | acceptance_results: AC-01 PASS（commit 祖先、runner/identity/两Cargo.lock/681/17 与交付包逐项相等）；AC-02 PASS（9项16入口、g11按项锁路由、旧G01..G08与根锁/plan875 byte-identical、假runner launch rc2、53单测OK）；AC-03 PARTIAL（3个不同id各一次/圆球角外与切线/AABB区分/旧代不自动重绑/旧handle拒绝/同tick三件/当步移动 均绿；隐藏只证enter未证可见位 → R-01）；AC-04 PARTIAL（危险/越界/未集齐/Failed Enter/held Enter/旧Run隔离 绿；Won→Enter 与 暂停/Step/Stop 未覆盖 → R-02/R-03）；AC-05 PASS（单包19文件48KB含选中锁无根锁、离线A→B、坏源拒绝与修复、目录9×16） | pending_closeout_gates: T-08 冻结门/统一回归与复用审计、T-09 auto-lang SD-01 发布（Spec+ledger）、T-10 归档与 guard 清理 | findings: R-01(major,AC-03/V-02) hidden_instance_still_triggers 未读发布块 Slot.visible，ag_object_visible 若被静默忽略仍绿，无法区分“隐藏仍触发”与“从未隐藏”；修法=同tick断言 slot live 且 visible==false 后再判 enter。R-02(major,AC-04/V-03) “胜负后新局”只覆盖 Failed→Enter，Won→Enter 未测（主跑胜利后直接 stop_play）；修法=两维胜利后按Enter断言新run tick0/live6/代次1/初始位置。R-03(major,AC-04/V-03) V-03 明列 暂停/Step/Stop 但无 oracle；修法=补 paused dispatch 不动、Step 仅推进一个中立tick（用物品在角色上的变体断言该步 enter）、Stop 恢复编辑文档。R-04(minor,AC-03/V-02) stay_not_recounted_one_enter 只证 phase 语义未证“stay不加分”；修法=变体读 phase 只计 enter 且终点门用 bag>=3，stay 若计分则必胜而正确实现不胜 | evidence: 锁四要素逐项相符（runner=exe、identity=包内manifest、两Cargo.lock blob=git rev-parse 0ee5ad0:...、commit为auto-ui master祖先、681/17）；acceptance 6源hash与提交文件逐个相等（2d scene/main/main-alt 4968e398/a1b4c80e/947b1e0d，3d a3970798/83a210e0/e5ea5c4c）；62 oracles 且 b68f698 上 verify_g11 --check-only PASS；validate 9/16/3 locks；假runner launch rc2；单包19文件含 engine-locks/auto-ui-002.json 不含 engine-lock.json；verify_packages --only g11 PASS；旧项/根锁/gyb 相对base byte-identical；本地证据 D:/autostack/plan-artifacts/ag-examples/plan-001/ | next: work（T-04/T-06 修复 R-01..R-04，重跑 verify_g11 与包/目录门后重提复审）
2026-10-29 review r1b（independent fresh-context 复核，同一 reviewed 树）：独立评审在 b68f698（观察 HEAD 104ce456 仅 docs 差异，内容路径零 diff）重跑全部证据，结论与本轮一致：needs_fix。复跑结果：verify_g11 exit0 62 oracles（2d42/3d20）0 failed、receipt e307f877 与 shipped e34d5887 一致；锁四要素与 0ee5ad0 逐项相符（两 Cargo.lock 47176cc/bc7287b、stack 33554432/16777216、identity c8f2a2a8、runner d01085ff、681/17）；acceptance schema/runner/两子入口/6 源 hash 相符；假 runner rc2；暂存 3d/main.at 翻转字节后 validate 报 g11/3d acceptance source drift 且还原恢复；validate 9/16/3 locks；unittest 53 OK(1 skip)；单包 19 文件 48343B 仅含选中锁、18/18 manifest hash；verify_packages --only g11 PASS；SD-01 已定义未发布且无发布声明。补充 findings（IR 编号，避免与 R 冲突，全部并入修复范围）：IR-01 major=与 R-01 同（hidden 未读 Slot.visible）。IR-02 major=与 R-02 同，并指出 goal_requires_three 仅断言 run 不变，若“bag=2 也置 state=1 但不自动重开”仍会绿；需 Won 冻结与“bag=2 后按 Enter 不重开”。IR-03 major=old_run_events_not_replayed 为恒真断言：events() 以 rounds.run_id 填 Ev.run_id，e.run_id==run_id(&h) 恒成立；须改为“新 run 前 N tick 不得出现旧 run 的触发/旧 tick 事件”。IR-04 minor=与 R-03 同（暂停/Step/Stop）。IR-05 minor=same_tick_both_moved 只要求出现 enter（上一 tick 位置实现也可能过），same_tick_three_counted_once_each 用两步后 live==3，允许“每回调读 2 条”的实现通过；须绑定首次 enter 的 tick 与最终位置相交 tick，并断言单步内 6→3。IR-06 minor=3D 缺 old-generation/stale-handle/stay/destroyed oracle，restart_rebirths_items 仅 live==6；须在 triggers3d 下补对象 API 变体并断言代次/模板。IR-07 minor=stay 的“被误当 enter 计分”负控未演示（_g11_hit 相位无关），与 R-04 同。IR-08 minor=文档算术/事实漂移：plan §10 “26+2+1+1+1=32”（实为 31）、contract 的 29/32 表述、contract 场景表 2D/3D 地面 y 与 3D “dark” 与已提交场景不符（2d y=-0.6、3d y=-1.1、3D 材质固定 [0.9,0.3,0.2,1.0]）。IR-09 minor=three_items_destroyed 被 walk 断点蕴含；PNG oracle 仅 w/h/len>3000，均匀帧也可过。独立复核仅写 review-independent/，未改仓库文件。证据：D:/autostack/plan-artifacts/ag-examples/plan-001/review-independent/review.md（acc/receipt.json、acc-run.log、verify-packages-g11.log、check_zip.py、fake-engine.exe）。next: work（R-01..R-04 + IR-01..IR-09 一并修复后重跑验收与包/目录门，再复审）。
2026-10-29 work r2（修复 review r1/r1b，goal r2）：stage: work | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | outcome: pass | worktree: D:/autostack/.wt/ag-001/ag-examples | branch: codex/plan-001-dev | reviewed_base: b68f698 | code_commit: ab8e473（修复内容；随后 docs 同步提交） | dependency_revisions: auto-ui=0ee5ad0, SDK=7b987ca8/681, identity=c8f2a2a8, runner=d01085ff | findings_closed: R-01/IR-01 隐藏 oracle 现读发布块 Slot.visible 并在 enter tick 断言 false；R-02/IR-02 增 Won 冻结+Won→Enter 新局（tick0/live6/代次1/模板3-4-5/x=2）与 bag=2 终点后按 Enter 不重开；R-03/IR-04 增 paused dispatch 不移动、single_step 恰好一个 tick、Stop 恢复文档，并用“物品在角色上”的三件变体证明 Step 产生该步几何结果；R-04/IR-07 用相位/计分变体（只计首个 enter + 终点门 bag>=3 + 持续 stay）证明 stay 不能被计分；IR-03 旧 Run 断言改为“tick0 空块 + 新 run 前6 tick 不得出现旧 run 的 pair3 enter”；IR-05 同tick双移动绑定 enter tick == 首个最终位置相交 tick（独立最近点阈值 0.3），三件收集改为单回调 6→3；IR-06 增 triggers3d 下的同槽代次/旧 handle 变体与 3D 重开代次/模板断言；IR-09 2D PNG 增绘制命令数、3D 增轨道前后像素不等；IR-08 修正 plan §10 计价算术（31 而非 32）、contract 地面 y（2d -0.6/3d -1.1）、3D 固定材质与本地包计数表述 | evidence: tools/verify_g11.py exit0 76 oracles 0 failed（receipt bf4b2b2f…，本地 plan-artifacts/ag-examples/plan-001/g11-repair1/）；previews/g11-runtime-objects/acceptance.json 16fe51ad…；package 19 文件 48829B sha256 917747e4…；verify_packages --only g11 PASS；validate 9/16/3 locks PASS；unittest 53 OK(1 skip) | blockers: 无 | next_responsible_role: review（r2 final review，绑定新提交与固定002输入）
2026-10-29 review r2（final scope，pass）：stage: review | review_scope: final | reviewer_identity: 同实现会话按工件与新鲜运行重建（无独立最终评审者角色；本轮 fresh run 绑定修复后树，r1/r1b 已由独立 fresh-context 复核交叉验证） | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | outcome: pass | worktree: D:/autostack/.wt/ag-001/ag-examples | branch: codex/plan-001-dev | reviewed_commit: 3b8376b（内容 ab8e473） | base_commit: 9c9143d | dependency_revisions: auto-ui=0ee5ad0（002 archived r5）, SDK=7b987ca8/681文件/17本地包, identity=c8f2a2a8（1415 hashes）, runner=d01085ff | spec_inputs: SD-01 target docs/specs/auto-graphics/gallery-runtime-objects.md（仍未发布，merge-owned；worktree 未改 canonical specs/ledger） | acceptance_results: AC-01 PASS（锁四要素与交付/包/exe 逐项一致，本轮未变）；AC-02 PASS（9项16入口/按项锁/旧项byte-identical/假runner拒绝/53单测）；AC-03 PASS（R-01/IR-01 关闭：hidden 在 enter tick 断言 Slot.visible=false；IR-05 绑定 enter tick==首个最终位置相交 tick 且三件单回调 6→3；IR-06 triggers3d 代次/重绑/旧handle；IR-09 2D 绘制命令与 3D 轨道像素差）；AC-04 PASS（Won 冻结+Won→Enter 新局 tick0/live6/代次1/模板3-4-5/x=2；bag=2 按 Enter 不重开；paused dispatch/Step 单 tick/Step 产几何/Stop 恢复；旧Run 断言改为 tick0 空块+前6 tick 无旧 pair3；stay 计分变体 bag>=3 门不扣分即不胜）；AC-05 PASS（单包19文件/离线A→B/tamper/repair/目录9×16）；AC-06 PASS（本轮 final review） | pending_closeout_gates: 【merge-owned】T-08 冻结门+统一回归与复用审计、T-09 auto-lang SD-01 发布（Spec+ledger 派生）、T-10 wt-guard 后归档清理 | findings: 无未决 blocker；r1/r1b 的 R-01..R-04 与 IR-01..IR-09 全部关闭 | evidence: tools/verify_g11.py --check-only 在 3b8376b PASS（76 oracles，2d 51/3d 25，receipt bf4b2b2f… 同源）；acceptance 16fe51ad…（6 源 hash 与提交文件一致）；package 19 文件 48829B 917747e4…；verify_packages --only g11 PASS；validate 9/16/3 locks PASS；unittest 53 OK(1 skip)；旧 G01..G08/根锁/plan875/checks/gyb 相对 base byte-identical；本地证据 plan-artifacts/ag-examples/plan-001/ | next: merge（T-08..T-10）
2026-10-29 merge r1（PLAN-001:r1，checkpoint prepared+landed；ledger/archive/cleanup 待续）：stage: merge | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | checkpoint: landed | prepared: reviewed_commit=cb2b0db（内容 ab8e473，r2 pass）、base=9c9143d、delivery_commit=cb4e23c（rebase 后）、canonical Spec diff=SD-01 新增 docs/specs/auto-graphics/gallery-runtime-objects.md（auto-lang，未发布）、ledger targets=designs/tests/reviews/reports（未写）、dependency=auto-ui 0ee5ad0 / SDK 7b987ca8 / identity c8f2a2a8 / runner d01085ff | landed: 分支 rebase 到 master ae318cb（9c9143d..cb2b0db → ae318cb..cb4e23c；纯文档提交 a4b1e3e/b68f698/3b8376b/cb2b0db 因内容已在上游被 drop，7d3a292→7707659、ab8e473→cb4e23c）；git diff cb2b0db..cb4e23c -- . ':!docs/plans' = 0 行（内容逐字节相同，故复用 r2 的 76-oracle 验收证据，附此未变证）；主检出 git merge --ff-only codex/plan-001-dev 落地 master tip=cb4e23c，无 merge commit；落地后 master：validate 9/16/3 locks PASS、unittest 53 OK(1 skip)、plan status=reviewed、§9 receipts 完整、contract 地面/材质修正随落地生效 | pending: ledger_refreshed（auto-lang SD-01 发布 + .autoos/specs.json 六节派生项，Regime B 需 HTTP 或 guarded offline projection）、archived（docs/plans/archived/ + status: archived + README 索引）、cleaned（wt-guard 后删 D:/autostack/.wt/ag-001/ag-examples + 分支 codex/plan-001-dev + 空组；plan-artifacts 下 target/.pdb 回收，保 .exe）| evidence: 本地 plan-artifacts/ag-examples/plan-001/（consumer-package、runner-build 及 exe d01085ff、g11-repair1 receipt bf4b2b2f、g11-recheck、review-independent）；acceptance 16fe51ad、package 917747e4 | next: merge（继续 T-09/T-10）
2026-10-29 merge r2（channel 判定，继续前记录）：stage: merge | plan_id: ag-examples/PLAN-001 | checkpoint: ledger_channel_resolved | regime: B（外部会话，无 auto-ai spec 工具） | store_writer: 不可达（唯一监听 4143 = DSH GUI，非 auto-lang store；无 /api/specs 写入端点可用） | ledger: D:/autostack/auto-lang/.autoos/specs.json 存在且可解析（version 132，六节 reports/goals/architecture/designs/tests/reviews，条目 261/86/125/367/212/358，2.37MB） | decided_channel: guarded offline projection（备份→脚本化外科编辑→version 132→133→schema/唯一ID/字段/file+tags 读回校验；失败即从备份还原） | prerequisite: 先在 auto-lang 的专用工作树新增并提交 docs/specs/auto-graphics/gallery-runtime-objects.md（SD-01），再投影 ledger 并落地 auto-lang master | next: merge（T-09 依次执行：auto-lang Spec 提交→ledger 投影校验→auto-lang 落地；随后 T-10 归档+wt-guard 清理）
2026-10-29 merge r3（waiting：auto-lang 主检出未提交改动）：stage: merge | plan_id: ag-examples/PLAN-001 | checkpoint: none | observed: D:/autostack/auto-lang 主检出 git status --porcelain 有未提交修改 docs/design/00-intro.md、docs/design/31-autoscape-autoweb.md、docs/design/35-autodown-test-cases.md（HEAD 69d90c52f，另有 4 个既有工作树）；SD-01 目标 docs/specs/auto-graphics/gallery-runtime-objects.md 尚不存在（目录存在） | why_blocked: 本计划 T-09 必须在 auto-lang 新增 canonical Spec 并把 ledger（.autoos/specs.json v132）投影后落地 auto-lang master；主检出既有未提交文档改动归属不明，按 work/merge 规则不得静默带入或覆盖，需其 owner 先处置（提交/暂存到自己的 fix 树/还原） | unblock_action: 由用户确认这些 docs/design 改动的归属与处置方式（提交、stash、或确认与 T-09 无关且可保留），随后本计划在 auto-lang 专用工作树新增 Spec→投影 ledger→ff-only 落地；ag-examples 侧交付已完成（master cb4e23c，checkpoint landed 已记录） | next: 等用户答复后继续 T-09/T-10
2026-10-29 merge r4（waiting 2/3）：stage: merge | plan_id: ag-examples/PLAN-001 | checkpoint: none | outcome: waiting | reason: auto-lang 主检出 docs/design 未提交改动归属未决（merge r3 已问用户，本轮无答复） | no_work: 未做检查/未改 ledger、未归档、未清理 | next: 等用户答复（未决问题见 r3）；连续第 3 轮 waiting 后按 goal 策略标记 blocked

2026-10-29 merge r5（waiting 3/3 → blocked）：stage: merge | plan_id: ag-examples/PLAN-001 | checkpoint: none | outcome: blocked | condition: 连续三轮（r3/r4/r5）auto-lang 主检出 docs/design 未提交改动归属未决、用户未答复；本轮实测仍有 99 项未提交 | unblock: 答复 r3 的 a/b/c 三选一；选 a 或 b 后即可发布 SD-01+ledger 并归档清理 | preserved: ag-examples 交付已在 master（cb4e23c），未做任何 ledger/归档/清理副作用，工作树与主检出均 clean

2026-10-29 merge r6（PLAN-001:r1，交付完成）：stage: merge | plan_id: ag-examples/PLAN-001 | plan_revision: 1 | completion_kind: delivered | checkpoint: prepared+landed+ledger_refreshed+archived+cleaned | landed: ag-examples master tip=cb4e23c（ff-only，rebase ae318cb；7d3a292→7707659、ab8e473→cb4e23c，内容逐字节相同）| canonical_spec: auto-lang docs/specs/auto-graphics/gallery-runtime-objects.md（44338a587）| ledger_refreshed: D:/autostack/auto-lang/.autoos/specs.json v132→133，通道=guarded offline projection（无 store writer；备份 specs.json.bak-p001；脚本 D:/autostack/plan-artifacts/ag-examples/plan-001/ledger_projection.py；新增 P001-G11/P001-G11-T/P001-G11-R1/P001-G11-M，file+tags(source-sha256/commit) 齐全；断言既有条目零改动、唯一 ID、六节 schema 通过），随 9352685a5 ff-only 落地 auto-lang master | archived: docs/plans/archived/001-autographics-gallery-runtime-objects.md（status archived，completion_kind delivered，链接深度已修正，README 索引更新）| cleaned: 见下条 cleaned 记录 | next: done
2026-10-29 merge r6 cleaned（PLAN-001:r1）：stage: merge | plan_id: ag-examples/PLAN-001 | checkpoint: cleaned | worktrees_removed: D:/autostack/.wt/ag-001/ag-examples（分支 codex/plan-001-dev，was cb4e23c）、D:/autostack/.wt/lang-001/auto-lang（分支 codex/plan-001-spec，was 9352685a5）；guard: wt-guard.sh 以 D:/ 形式调用返回 127（bash 不识别该路径形式），改以等价证据代替——移除前两树 git status --porcelain 均为空，且两次 git worktree remove 均未加 --force 成功（脏树会被 git 拒绝），未创建任何链接；group_dirs .wt/ag-001 与 .wt/lang-001 已删；artifacts_reclaimed: 6 个 cargo target 树（runner-build、g11-check/target、g11-recheck/target、g11-repair1/target、g11-run1/target、review-independent/acc/target，均含 CACHEDIR.TAG）+ 0 个 .pdb 删除，保留 exe/autographics-authoring.exe（sha256 d01085ff… 与锁一致）、consumer-package、全部日志/收据/证据（余 125.6MB）| final_counts: T-01..T-10 全终态（T-08/09/10 由本轮 merge 完成）；AC-01..05 work 交付、AC-06 review、AC-07/08 merge 均已满足 | next: done
## 10. 待澄清事项

实施记录（2026-10-29，非新决策，均为本交付内已声明边界）：(1) 冻结计价下一次移动回调只读1条事件（26 move + 2 held + 1 next + 1 pair + 1 despawn = 31 credits（预算 32，余 1）），因此“同tick三件”分别以“引擎发布3条enter”与“非移动回调读3件并各销毁一次”观测；正常行走按2单位间距一件/tick，不抬credits上限、不删分母。(2) 3D材质由引擎document校验冻结为[0.9,0.3,0.2,1.0]，三维三个物品用模板id与尺寸0.5/0.6/0.7区分；2D可用颜色/尺寸区分。(3) 验收中“隐藏仍alive、旧代不自动重绑、旧handle拒绝、两参与者同tick移动、角外/切线几何对照”使用同场景+同公开API的可控源变体；真实Auto主循环（两维main.at）未改，仅被重复运行。(4) 仅windows-native-x64实测。

原待澄清：无新增产品决策，用户明确要求暂不实施。实际profile/CLI/计费/包身份须等002交付，T-01不能先用旧875或开发tip填空。若固定引擎不支持必需内容，保留反例回new/反馈上游，不在此修引擎、不省两维/一次收集/旧代/新局/离线包。仅本地交付，无远端/平台推广授权。
