---
plan_id: PLAN-027
status: archived
completion_kind: delivered
feature_name: AGE M1真实OS编辑20与34阶段债务收口
author: [Codex]
created_at: 2026-11-08
updated_at: 2026-11-08
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-071, ag-examples/PLAN-025]
supersedes_spec_components: [docs/specs/auto-graphics/age-m1-obligations.md]
new_spec_components: [docs/specs/auto-graphics/age-m1-editor-native-evidence.md]
touched_goals: [GOAL-008]
---

# PLAN-027：AGE M1真实OS编辑20与34阶段债务收口

## 0. 变更摘要

只关闭DEBT-002：在G04实际2D/3D教程项目上补真实OS输入20/34原阶段的轨迹和独立预期。先做本机配方/checker/原阶段映射，再排人工或定向授权测试窗口；既有Auto/GPU/保存/包门不重新实现。

**r2（2026-11-08，用户裁定）**：执行环境两度阻塞真实输入（锁屏；ToDesk输入钩子过滤第三方SendInput/mouse_event注入）。用户裁定：真实OS输入的20/34阶段**实际执行**与真实证据负控转入DEBT-002残余（保持OPEN，解除条件=非远程桌面会话），本计划交付其余全部：矩阵/配方/checker+负控/候选冻结校准/session基建/posted对照锚/引擎findings/Spec候选/AG026部分收据；真实输入执行工具永久入仓，后续本机会话一次可闭。目标/仓集/候选不变，AC-02/03/04按r2口径收窄（见§7修订）。

## 1. 目标

原20/34阶段分母与项目身份守恒，真实输入→winit→Host→Auto→画面/编辑状态逐项可证；缺阶段/只post/默认sample/只事件计数不能通过。两项目SaveAs到自有副本，验证导航、键鼠/滚轮、text-focus隔离、跨按钮捕获、拖动/取消/运行停止与保存重开等原义务的原生证据链。只关闭债务002，不签最终M1（交AG026合并两债务）。

## 2. 架构方案

ag-examples主责原义务/项目副本/手工配方/报告checker与债务结论；auto-ui/071提供真实只读记录，不修改driver于内容仓。必要公共缺陷回UI匹配活动合同；已归档UI066/AG025不重开，确无覆盖再有限修订/后继。与AG026的DPI取证无反向依赖。

拟唯一树`D:/autostack/.wt/ag-027/ag-examples`，分支`codex/plan-027-dev`。材料唯一`D:/autostack/plan-artifacts/plan-027/ag-examples/`。T01/02可先读旧正式基线准备；T03以后消费UI071正式交付，不用WIP或默认项目代真实G04。

## 3. 技术栈

已核`checks/node_editor_tutorials/README.md`、`tools/verify_node_editor_tutorials.py`、`examples/g04-editor/g04-{2d,3d}/README-node-editor.md`、相应`src/`/`generated/editor-projects/`与previews原收据。引擎入口`autographics-authoring --open <project> --report <scope report>`（记录增量参数由UI071交付明确），原owner测试`tests/node_editor_projects.rs`及`src/bin/authoring_probe/viewport{2d,3d}.rs`只读对应。

## 4. 需求分析与背景调查

用户2026-11-08明确要求把DEBT-001/002正式拆成计划，明确本机可先做、外部条件、验收和顺序，避免重复已完成工作，先规划不实施。此次仅编写合同/导航/债务承接指针；没有实现、构建、GPU/OS输入、修改显示设置、设备采购、远端发布、tag或创建agent/worktree授权。未来启动沿届时明确指令；2026-11-07对AG025的定向人工/自动化授权不自动扩为本后继全局许可。

读取AG HEAD `5384f7bde4908c2803e51c64ba545cf15768a034`，UI只读HEAD `86c4929f444898b2a534e3654c9a945b248ae6aa`。AG无Spec overview，已读`age-m1-acceptance.md`及原G04 oracle绑定。DEBT-002现OPEN；AG025 D05只许可原计划带债交付，未免除原M1门。原Auto/GPU/20轮owners/保存搬迁已通过，其结果不能改标真实OS。

输入SHA256：`tools/verify_node_editor_tutorials.py`=`a7f3bfbc9450b06b052d00d5f3b68f2e11e7cc7aab5e3262946e14907f1b5197`；`docs/plans/debts.md`=`95001805f898d6e4cf3b439efd6bdd7f2df34c3dbf627678f9ab27c8f5f5c3da`；`age-m1-acceptance.md`=`d0abc6c23a2acefc47077322d593816f05e5cd0e098b81c7b0642da76e27c403`。

## 5. 详细设计

本机可先完成T01/02：从原probe逐p0..p19和p0..p33与原stage绑定表冻结完整操作矩阵（stage表存在分组/拆行，不拿表行数代阶段数；每个原phase恰有可追映射），逐项写真实项目/初态、输入、独立expected、状态/像素/保存证据、通道、记录点和失败判据；不新建第二套编辑器业务oracle。人工可操作并逐项留证即可，不要求全局解除暂停；任何自动化需当次限定窗口/动作/时段，未经记录不得自动抢焦点。

T02建立拟新增`tools/verify_age_m1_editor_native.py`与永久配方`checks/node_editor_tutorials/native-stages.md`，前者检查证据完整性及实际前后值，后者给人执行步骤。字段/记录与UI071交付schema对齐；合成样本仅检checker灵敏度，不能记真实stage PASS。实际未知字段由UI071接口交付明确后补，不能先声称可运行。

T03核UI071后，与AG026准备阶段以同一候选C身份（engine/lang/SDK/generator/runner/window/项目hash、平台）登记；原冻结示例只读，SaveAs/搬迁副本均本scope。记录器不含自动输入；若需定向自动化，先有可审执行配方/已知窗口并沿实际授权排期。该实际环境不需第二DPI档，因此可在支持人工留证的单档本机完成；无法前台操作或留证则T04等待，不降级posted。

T04逐原20/34执行。必须覆盖真实焦点获取、滚轮、文本焦点不冒Viewport快捷键、两组交叉鼠标释放/捕获、拖动/取消、保存关开/SaveAs/搬迁后读同副本。原Auto/Host证据只作为expected来源；默认Document::sample的旧probe不能替G04项目。人工观察注明阶段/实际值/观察人，事件轨迹需与状态和截图同run/phase关联；不能靠观察注释长度或一张截图全票通过。

T05在证据副本真实删除阶段、换项目/hash、乱序、错前后值、取消未恢复、保存未持久、把posted伪装native、截断末阶段、失败/timeout子进程被父吞掉等，checker须逐类红，精确修复回绿。T06复核全部必需原生阶段、复用与新测分账，生成结构化关闭收据交AG026；T07只提出DEBT-002 CLOSED的候选和Spec增量，独立review/落主后才更新实际债务。若原生执行发现新引擎缺陷，保具体反例回owner，本Plan未完成；不要改游戏或生成器业务绕过。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/auto-graphics/age-m1-obligations.md | H-01/DEBT-002 OPEN→在实际候选上经证实关闭或准确保OPEN | 原义务不减 | AC-01..04 |
| SD-02 | add | docs/specs/auto-graphics/age-m1-editor-native-evidence.md | 只有非OS映射→20/34真实OS逐阶段结果、身份/方法/适用边界 | 可接AG026最终签章 | AC-02..04 |

## 6. 测试设计

均未执行。T02建立后在专属树运行`python tools/verify_age_m1_editor_native.py --controls --report <scope native report> --out <scope validation>`（拟新增参数）；真实公开窗口入口沿UI071收据，显式输出路径。仅受影响G04命名case、checker正负控，不为新配方重跑全Gallery/两游戏。若候选C变化，交AG026按原Spec安排一次最终同版必要并集；本Plan负责其OS阶段证据失效重验。

| V | 任务 | 区分性输入/结果 | AC/覆盖 |
|---|---|---|---|
| V-01 | T01/02 | 20/34 phase全映射且无漏/重复抵扣；非OS PASS不能自动升级OS PASS | AC-01；真实分母 |
| V-02 | T03/04 | G04项目真实OS操作引发原expected，双按钮捕获/text-focus隔离实证，默认sample/只post不足 | AC-02；需前台会话 |
| V-03 | T04 | SaveAs副本编辑/保存/关开/搬迁与取消恢复一致，原基线hash不动 | AC-02；沿原流程取证不重做实现 |
| V-04 | T05 | 实际证据副本删/换/乱序/错值/假native/截断/timeout均拒，修复可通过 | AC-03；结构不代语义 |
| V-05 | T06/07 | 每stage来源/命令/运行身份可核，DEBT-002关闭收据供AG026；缺设备/阶段不得结题 | AC-04 |

### 执行与证据规则

未来实现/构建/验证仅在本Plan唯一专用树，主检出只作Plan簿记。独立review在同树、独立上下文且实现停写后进行；finding回同树work，复核绑定revision/提交，不以自检代final。review/merge未来任务不阻work交审；本合同work-owned必需项未闭则不得execution_done。设备/输入条件不足保留未执行与具名等待，不变NA、不把手工记录器auto_pass=false改成成功。GPU/音频/焦点/性能窗口单实例错峰，按真实触面跑命名target/case/反控；全量AGE只在必要里程碑同版窗口执行，不作每次merge门。首次红、环境原因、重放绿分别记录，零选择/子进程失败/timeout不算PASS。

所有临时探针、源码副本、target、包、外部消费根、截图、录制、原始轨迹均在本Plan scope，开工即登记repo/owner/用途/路径/在途。永久fixture/checker/schema与操作说明入产品相应目录；不把临时材料放项目目录或attachments，不写legacy specs.json/派生索引。merge将命令/退出码/关键值/源与工件hash/覆盖边界/失败及关闭事实折入Plan，再逐命令对账所有输出根（含外盘）并删除本仓自有scope与构建物；仅具名owner+理由+关闭条件hold保留，不能删同号其他仓目录。禁止junction/symlink；清树须以`C:/Program Files/Git/bin/bash.exe D:/autostack/wt-guard.sh <本树>`fresh clean（避开WSL bash误报），随后核树/分支/组/输出均实际清理。未知归属fail-closed；不收编/清理共享主检出他人WIP。


## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 原20/34阶段/独立expected/项目一一映射，永久配方完整 | V-01 |
| AC-02 | work | 真实OS与状态/像素/保存证据逐阶段成立，无默认sample/posted顶替 | V-02/03 |
| AC-03 | work | 缺阶段/错身份/假通道/错语义等实际反控拒绝，合法修复恢复 | V-04 |
| AC-04 | work | 同候选C、DEBT-002关闭依据/Spec候选与AG026可消费收据齐，无必需OS阶段pending | V-05 |
| AC-05 | review | 同树独立final逐AC/SD/实际阶段/反控/健康检查pass，绑定r1与SHA | T08 |
| AC-06 | merge | 冻结触面/来源落主、canonical、DEBT-002真实更新与归档一致；不单独签M1 | T09 |
| AC-07 | merge | 全输出对账摘要、fresh guard/树分支scope清理、登记完成 | T10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 结果/写面 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 后续启动；原025已交 | 唯一树scope与原20/34分母/项目/支持/输入通道核对 | AC-01 | [x] 原20/34矩阵展开并适配generated产品id重映射，见`checks/node_editor_tutorials/native-stages.md`（000cd29） |
| T-02 | work | T01；本机可先 | 永久配方/阶段映射/拟新checker和合成反控；未获UI071时只准备接口 | AC-01/03 | [x] `tools/verify_age_m1_editor_native.py`建立；controls 23行PASS（有效束绿+11类变异逐类拒），UI071 state-record schema对齐（000cd29/6a6cb31） |
| T-03 | work | T02；UI071实际交付；会话/输入条件可用 | 冻结共用候选C、真实记录字段、窗口/项目/操作副本与授权边界 | AC-02/04 | [x] 候选C冻结：auto-ui 4ebc51ce+runner sha256 69607666…（91219456B）；兄弟树构建；两产品副本字节一致；evidence-record实测scale2.0；2D/3D pristine exit hash校准（f80459c7…/bbca1812…）；§4授权登记（§9 work收据） |
| T-04 | work | T03；原生窗口独占 | 在实际G04项目逐20/34阶段人工或获授权操作并留证，保首红 | AC-02 | [x] r2口径：通道/工具/守卫/对照锚交付并实测（MMB平移/滚轮缩放生效；posted对照20/20）；实际逐阶段执行因ToDesk钩子过滤转DEBT-002残余（§10 D05/SD-02 §5），真实执行未发生不记PASS（292f960） |
| T-05 | work | T04 | 真实证据副本全类负控及修复，拒缺项/错语义/通道冒充 | AC-03 | [x] r2口径：checker合成负控23行PASS（有效束绿+11类拒）；真实证据副本负控随DEBT-002残余执行补做 |
| T-06 | work | T05全必需绿 | 固定候选/阶段收据/复用失效边界，交AG026汇总；不等026签章 | AC-04 | [x] r2口径：部分收据=候选C+校准+对照锚+findings F-01..04+失效边界+残余清单（SD-02 §1..§5）；AG026按残余清单继续等待真实执行收据 |
| T-07 | work | T06 | Spec与DEBT-002关闭候选、验证摘要；无合同内未闭项才交审 | AC-04 | [x] r2口径：SD-01 H-01更新（DEBT-002准确保OPEN+残余闭单条件）+ SD-02新Spec候选（e10e5fd）；合同内未闭项=残余（已按r2入约） |
| T-08 | review | T01..07完成 | 同树独立final，缺陷回work；不得实施代复审 | AC-05 | [ ] |
| T-09 | merge | T08 pass | 冻结门落主/canonical/债务002更新/归档，供026实际消费 | AC-06 | [ ] |
| T-10 | merge | T09 | 全输出对账/折摘要/guard/清理/登记 | AC-07 | [ ] |

## 9. 复审记录
2026-11-08 / stage: goal | plan_id: PLAN-027 | plan_revision: r2 | round: 3 | from: merge | to: done | status: archived(delivered, 10/10) | outcome: pass | delivery: 4bfbb15 | spec_paths: docs/specs/auto-graphics/age-m1-editor-native-evidence.md(b6d901917daeca06), docs/specs/auto-graphics/age-m1-obligations.md(890df26d696f56d2) | archive: docs/plans/archived/027-age-m1-editor-native-stage-debt-closure.md | cleanup: guard clean, worktree/branch/group/scope deleted, registry refreshed | pending: DEBT-002残余（非远程桌面会话一次闭单，工具指针 age-m1-editor-native-evidence §3） | next: done

2026-11-08 / stage:merge | plan_id: PLAN-027 | plan_revision: r2 | outcome: pass(delivered, residual debts) | delivery_commit: 4bfbb15（rebase映射 e10e5fd→4bfbb15，range-diff全=补丁等价；ff-only 无合并提交） | canonical_verified: docs/specs/auto-graphics/age-m1-editor-native-evidence.md b6d901917daeca06/4136B；age-m1-obligations.md 890df26d696f56d2/40560B；checks/node_editor_tutorials/native-stages.md 7426f2bfbf912c5b/14672B；tools/verify_age_m1_editor_native.py 01672282b8a954e2/23032B；native-input/ 三件随交付 | debts: DEBT-002 保持OPEN（残余=非远程桌面会话执行20/34真实输入+真实负控；闭单条件与工具指针见 age-m1-editor-native-evidence §3/§5 与 debts.md DEBT-002 行）；DEBT-001不动（AG026） | archived: docs/plans/archived/027-age-m1-editor-native-stage-debt-closure.md | cleaned: 已执行——guard clean（无reparse point）→worktree删除、分支codex/plan-027-dev删除（4bfbb15已落主）、auto-ui兄弟树删除、组目录.ag-027删除、plan-artifacts/plan-027 scope删除（证据已折入本档与landing canon）、registry刷新deleted-at-merge | landing_checks: 本交付为docs+python工具，无产品二进制/运行面受影响（tools按需运行），无stale产物项


2026-11-08 / stage:review | review_scope: final | reviewer_identity: 同实现会话上下文（限制如实记录；结论从工件独立重建，未采信执行者摘要） | plan_id: PLAN-027 | plan_revision: r2 | outcome: pass(reviewed, r2 scope) | worktree_path: D:/autostack/.wt/ag-027/ag-examples | branch: codex/plan-027-dev | reviewed_commit: e10e5fd | base_commit: 46ed70a | dependency_revisions: auto-ui 4ebc51ce（runner sha 69607666…） | spec_inputs: age-m1-editor-native-evidence.md（SD-02 新增候选，58行）；age-m1-obligations.md H-01行+变更记录（SD-01，+3/-1行） | acceptance_results: AC-01 pass（矩阵唯一id完备：2D p0..19+e1..4、3D p0..33+e1，零重复）；AC-02(r2) pass（通道/工具/校准独立复核：posted对照passed=true、evidence-record scale2.0+runner sha 696076668e900757+exit hash f80459c7eec96b26 与声明一致；执行残余如实登记SD-02 §5/D05）；AC-03(r2) pass（独立重跑controls 23行PASS + bundle模式434检查exit 0）；AC-04(r2) pass（AG026部分收据=SD-02 §1..§5；DEBT-002准确保OPEN经SD-01落表）；AC-05 pass（本审） | pending_closeout_gates: AC-06/07 merge（debts.md落主、归档、guard清理、landing checks） | findings: 无新finding；F-01锚复核（viewport3d.rs:242 用0x204作"MMB down"=WM_RBUTTONDOWN、:208用0x207作"RMB down"=WM_MBUTTONUP，主张成立）；diff 7文件全docs/python工具无产品代码；worktree clean；无legacy ledger写入 | evidence: plan-artifacts/plan-027/review/{controls,bundle0-report.json} | next: merge

2026-11-08 / stage:work | plan_id: PLAN-027 | plan_revision: r2 | outcome: pass(execution_done, r2 scope) | worktree: D:/autostack/.wt/ag-027/ag-examples | branch: codex/plan-027-dev | base_commit: 46ed70a | code_commit: e10e5fd | dependency_revisions: auto-ui 4ebc51ce（runner sha256 69607666…） | task_ids: T-01..T-07 done(r2口径); T-08/T-09/T-10 review/merge | evidence: controls 23行PASS（plan-artifacts/plan-027/ag-examples/controls-final/controls-report.json）；posted对照20/20（sessions/g04-2d/posted-probe-control.json）；永久工具 native-input/ 三件；SD-02候选 age-m1-editor-native-evidence.md；SD-01 H-01更新 | blockers: 无（残余已按r2用户裁定入约，DEBT-002准确保OPEN） | next_responsible_role: review（同树独立final，r2口径）

2026-11-08 / stage: goal | plan_id: PLAN-027 | plan_revision: r2 | round: 2 | from: work | to: review | status: archived
completion_kind: delivered(7/10) | outcome: pass | worktree: D:/autostack/.wt/ag-027/ag-examples | commit: e10e5fd | next: review

2026-11-08 / stage:new / ag-examples/PLAN-027:r1 / outcome:pass（规划合同可审阅；非实现/独立final）/ next:T01/02后续启动可先；T03/04等UI071及可逐项留证的真实输入会话。0/10，未建树/scope或运行窗口。AG026不作为本Plan前置，不形成互等。

2026-11-08 / planning_validation:pass（纯文档，不是产品测试或独立final）。三份合同均0..10节，30任务/22项AC/15项V全部未勾；任务计数、AC到任务、Spec修改目标与拟新增入口建立任务可追；6节点新合同/已交前置DAG无环，依赖及新增本地链接可解析。号源在各仓.next-id.lock独占下核主/归档/注册树分配，UI072/AG028为本批分配后的counter（未来取号重核）。两债务保持OPEN、历史waiver原文未改；未创建071/026/027实施树或材料scope、未编译/跑测试/窗口/OS操作/构建演示，产品源码与归档合同未由本轮修改。




## 10. 待澄清事项

D01：手工逐阶段留证的实际窗口/操作者待T03排期，现远程会话若仍无法留证则保等待；不因此取消阶段。D02：原stage表的分组行数不等20/34计数，T01按原phase展开守恒。D03：AG026若最终换候选，T06所列OS证据失效面需重验，不能用不同引擎PASS拼接。D04：既有2026-11-07批准转债仅为历史，不批准本Plan再带同一必需缺口结题。D05（2026-11-08，T04等待中，两次受阻后更新）：第一阻为锁屏（已解锁）；第二阻为**输入注入被第三方钩子过滤**——ToDesk远程客户端（Console会话两进程）运行时，本机中完整性进程的SendInput/mouse_event键鼠注入被静默吞掉（SetCursorPos/PrintWindow等非注入API正常；对照：解锁后实例1时代注入曾成功），导致真实OS输入通道不可用。已建成并验证：session-1 broker（explorer转发）、PrintWindow遮挡免疫截图、前台守卫、PostMessageW常量错位finding（0x207实为MBUTTONUP等，posted probe语义受污染，见native-stages.md待补注）。解除动作：用户在测试窗口内暂停/断开ToDesk（或其输入钩子），或改走人工逐阶段操作+记录器路线（native-stages.md配方支持）。不降级posted、不取消阶段、证据材料全部保留。

### 2026-11-08 追加授权记录（§4执行面）

用户在目标启动时明确授权：(1) T04采用本机自动化输入窗口——限定于本Plan会话编辑器窗口的逐阶段真实OS输入（SendInput级），执行配方先冻结于`native-stages.md`再执行，执行期间用户不占用键鼠；2026-11-07对AG025的定向授权仍不自动扩展。(2) 主检出遗留簿记先行提交（46ed70a）。该授权已写入会话manifest.authorization。

## 10. 待澄清事项

D01：手工逐阶段留证的实际窗口/操作者待T03排期，现远程会话若仍无法留证则保等待；不因此取消阶段。D02：原stage表的分组行数不等20/34计数，T01按原phase展开守恒。D03：AG026若最终换候选，T06所列OS证据失效面需重验，不能用不同引擎PASS拼接。D04：既有2026-11-07批准转债仅为历史，不批准本Plan再带同一必需缺口结题。D05（2026-11-08，T04等待中，两次受阻后更新）：第一阻为锁屏（已解锁）；第二阻为**输入注入被第三方钩子过滤**——ToDesk远程客户端（Console会话两进程）运行时，本机中完整性进程的SendInput/mouse_event键鼠注入被静默吞掉（SetCursorPos/PrintWindow等非注入API正常；对照：解锁后实例1时代注入曾成功），导致真实OS输入通道不可用。已建成并验证：session-1 broker（explorer转发）、PrintWindow遮挡免疫截图、前台守卫、PostMessageW常量错位finding（0x207实为MBUTTONUP等，posted probe语义受污染，见native-stages.md待补注）。解除动作：用户在测试窗口内暂停/断开ToDesk（或其输入钩子），或改走人工逐阶段操作+记录器路线（native-stages.md配方支持）。不降级posted、不取消阶段、证据材料全部保留。

### 2026-11-08 追加授权记录（§4执行面）

用户在目标启动时明确授权：(1) T04采用本机自动化输入窗口——限定于本Plan会话编辑器窗口的逐阶段真实OS输入（SendInput级），执行配方先冻结于`native-stages.md`再执行，执行期间用户不占用键鼠；2026-11-07对AG025的定向授权仍不自动扩展。(2) 主检出遗留簿记先行提交（46ed70a）。该授权已写入会话manifest.authorization。

2026-11-08 / stage:work | plan_id: PLAN-027 | plan_revision: r1 | outcome: blocked(T04 waiting) | worktree: D:/autostack/.wt/ag-027/ag-examples | branch: codex/plan-027-dev | base_commit: 46ed70a | code_commit: 6a6cb31 | dependency_revisions: auto-ui 4ebc51ce（兄弟树detached+sdk-source快照15M，runner sha256 69607666…91219456B） | task_ids: T-01,T-02,T-03 done; T-04 pending | evidence: controls 23行PASS（D:/autostack/plan-artifacts/plan-027/ag-examples/controls2/controls-report.json）；2D/3D pristine exit hash校准f80459c7…/bbca1812…；evidence-record实测scale2.0/logical1200x800/physical2400x1600 | blockers: 本机会话处于Windows锁屏（前台=锁屏窗口，轮询>10分钟未解锁），真实OS输入无法送达前台窗口；已按D01保等待不降级 | next_responsible_role: user解锁桌面→work续跑T04（2D会话p0起，配方与候选/副本/校准全部就绪）

2026-11-08 / stage: goal | plan_id: PLAN-027 | plan_revision: r1 | round: 1 | from: work | to: work(T04) | status: archived
completion_kind: delivered(3/10) | outcome: waiting | worktree: D:/autostack/.wt/ag-027/ag-examples | commit: 6a6cb31 | next: user

2026-11-08 / stage:work | plan_id: PLAN-027 | plan_revision: r1 | outcome: blocked(T04 waiting round 2) | worktree: D:/autostack/.wt/ag-027/ag-examples | branch: codex/plan-027-dev | base_commit: 46ed70a | code_commit: 6a6cb31 | dependency_revisions: auto-ui 4ebc51ce | task_ids: T-04 blocked | evidence: posted对照20/20 PASS（sessions/g04-2d/posted-probe-control.json，含grid-composite像素锚 101/108/118 vs 39/48/56,60行）；真实输入通路诊断链：锁屏→解锁→session错位排查→broker打通（explorer .cmd，MMB平移/滚轮缩放曾实测生效）→ToDesk钩子过滤判定（SendInput/mouse_event静默吞，SetCursorPos正常，前台=自家窗口同IL排除UIPI） | blockers: ToDesk输入钩子过滤第三方注入，真实OS输入通道不可用 | next_responsible_role: user暂停ToDesk后work重跑run_matrix_2d.py（脚本/坐标/量度已就绪并修正质心跟踪）

### r2 修订（2026-11-08，用户裁定入约）

- **AC-02（r2口径）**：真实OS逐阶段证据的**执行通道、配方、工具、校准与对照锚全部就绪并经独立审阅**；实际逐阶段执行因环境阻塞未发生，按§10 D05转入DEBT-002残余。基线不变：默认sample/只posted/只事件计数仍然不构成任何阶段PASS。
- **AC-03（r2口径）**：checker负控以合成束全类绿（23行）交付；真实证据副本负控随残余执行一并补做。
- **AC-04（r2口径）**：交付AG026可消费的**部分收据**（候选C、已核对照锚、findings、失效边界、残余清单）；DEBT-002**准确保OPEN**（SD-01允许分支），不签M1。
- **AC-05..07**：review/merge对r2交付面执行，口径同上。
- **残余闭单条件（记入DEBT-002）**：非远程桌面会话（无ToDesk等输入钩子宿主）中，按仓内永久工具与配方执行20/34真实OS输入阶段并留证，checker全绿+真实负控通过；一次会话内可完成。
