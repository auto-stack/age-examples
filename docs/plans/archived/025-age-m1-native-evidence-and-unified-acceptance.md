---
plan_id: PLAN-025
status: archived
completion_kind: delivered
feature_name: AGE M1同版原生证据与最终验收收口
author: [Codex]
created_at: 2026-11-06
updated_at: 2026-11-07
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [ag-examples/PLAN-024, auto-ui/PLAN-065, auto-ui/PLAN-066]
supersedes_spec_components: [docs/specs/auto-graphics/mixed-ui-2d-3d-application.md, docs/specs/auto-graphics/age-m1-obligations.md]
new_spec_components: [docs/specs/auto-graphics/age-m1-acceptance.md]
touched_goals: [GOAL-008]
---

# PLAN-025：AGE M1同版原生证据与最终验收收口

## 0. 变更摘要

在包含UI065/066实际交付的统一候选上补齐M1原生/编辑/历史缺证与必要受影响消费，完成独立最终验收及M1-ready结论。保原验收ID，不自动tag、发布或执行AG020更名。

## 1. 目标

原两游戏/全部Gallery/综合例、编辑/资源离线/输入/生命周期/来源与原预算必需门全闭。目标是实际完成，不能以“列出pending”的报告通过本Plan。非目标：ACE迁移、强化M2能力、生产全组件UI、远端发行、重签历史锁。

## 2. 架构方案

内容仓只改合法Auto示例（去补槽）、验证/包/当前候选锁与收据，消费一个实际交付引擎；公共缺陷回auto-ui owner。准备与上游work可并行，正式同版联验等UI065/066与AG024实际交付，不消费WIP。

拟唯一树`D:/autostack/.wt/ag-025/ag-examples`，分支`codex/plan-025-dev`；跨仓源码只读取实际交付，若需产品修复超出本仓则交原owner另约，不直接改其主检出。

## 3. 技术栈

现有`tools/verify_m2_release.py`/`package_m2_release.py`、`verify_g04_packages.py`、`verify_g05_packages.py`、`verify_g11_node3d_packages.py`、游戏verify/package、`showcases/ui-2d-3d/tools/{run,verify,package}.py`与`src/pair.at`。

## 4. 需求分析与背景调查

用户2026-11-06明确授权“AGE M1剩余收口工作和ACE迁移整链先证正式拆成计划，明确依赖、验收和执行顺序，先规划，不实施”。本合同只规划；没有执行授权、测试结果或新能力交付认领。主检出观察`ag-examples@bdfaa8bf211291282b0ffb4561830953c06912a6`；路线输入为auto-ui `docs/design/autographics/age-three-milestones-and-ace-m2.md`磁盘稿，非已提交实现。新版M1沿原M2-01..10/G-M01..09全部义务，历史tag/号/归档原文保留。

AG021已交付，8/8离屏及posted/包绿不关闭应用级Tab/Enter/焦点捕获/DPI真切换。OS20/34、legacy inspect、历史源/复审/批门仍须AG024逐项适用表。候选不能固定预填未来UI SHA，SDK681原身份保持直到另立ACE迁移合同。


只读输入指纹（SHA256，磁盘实读；工作前仍须核正式来源）：

- `ag-examples/tools/verify_m2_release.py`：`412dad9cce7767d4e18b520ae50340c5e9b617c5e90baf83e221304d0de50d02`。
- `ag-examples/showcases/ui-2d-3d/tools/verify.py`：`99a7f8dc0c9e2688403c103ed72160d298d74b0375b5e3a4d2a119fe1f2c2d20`。

2026-11-07规划复核：用户授权复核并直接完善这五份合同，仍先不实施。以下r2替代r1当前合同；§9旧记录保留为历史。状态保持drafting/current_step=0，不把本轮静态检查算作产品验证或独立final。

## 5. 详细设计

T01可先读取原分母和原生操作意图；T02等待AG024交付，冻结完整必需矩阵与真实单实例窗口。T03等待UI065/066 delivery/独立final/canonical，验证一个候选包含二者，工具/两Cargo图/语言源/SDK681/所有消费锁与manifest同版。保持019/021历史证据可追，当前新锁明确追加身份；旧provenance/冷冻锁不伪装已重验，需按其职责映射当前等价门。

去Pair占位补槽（当前`text label { text: "配对" }`第三槽，T03先重核实际语法/用途）后正常示例真运行，保留显隐按钮、状态文字及两Dial原操作/状态断言；不删除真正业务文字或控制以降低槽数。应用级真实Tab/Enter按一次触发一次；两图形区域输入/焦点与UI事件不穿透，鼠标捕获、窗口blur/回焦无残留；真实DPI两个scale切换/resize重读布局后命中/剪裁一致；明确实际OS事件来源，posted/离屏单列对照。20/34编辑阶段逐原源项目/对象/oracle执行，含选择导航、实际Auto拖动、保存关开、SaveAs、搬迁重开/坏件修复；默认样例不代项目。

原游戏/声音HUD/资源/owner/预算与Gallery变体逐AG024矩阵有身份可复用或实跑；无法证明等价即实测必要门。旧runner不存在可重建准确源或建立当前等价行为门，但必须有逐义务论证/独立复核；只核fingerprint不代行为。合法边界和bad input拒绝/修复下次公开Run同验。里程碑必要并集一次单实例窗口，不每轮修复重跑所有不变面。

未来入口：`python tools/gallery.py validate --all`、`python tools/verify_m2_release.py --controls --manifest <scope manifest> --out <scope>`、showcase verify/package controls及AG024冻结的原游戏/Gallery/编辑命令。T02补工具显式输出参数或等价安全封装，不能写已删旧scope。M1结果验收器可沿现有工具增量，新格式必须明确版本；missing/skip/posted替native/stale候选/删变体/缺包/子进程失败或timeout而父进程exit0的实际反控必须红。统计分母与运行结果不能只靠status字段。

成功谓词为原必需门全闭＋来源绑定＋独立review＋实际落主/canonical＋收尾清理。work仅要求其owner_stage=work的全部义务关闭才execution_done，未来review/merge任务不反向阻塞交审；review不能AC pass同时required pending。外部无法关闭保持executing/具名blocked，不通过降低为研究交付归档。AG020默认窗口及UI058/AG023正式前置只有本Plan完整交付后才可据实际收据判满足；本Plan不执行其工作。ACE先证UI067不作为M1前置。

离线与来源边界（T06/AC-04/V-04）：沿原模式(b)，B侧预装固定rustc/toolchain与所需cargo registry缓存，`--locked --offline`真实冷建；不是无工具裸机承诺。B不得读生产者仓、另一项目/旧产物或联网；依赖闭包/工具链/缓存来源和实际输出路径可核。覆盖两游戏、12逻辑项22入口47变体对应原包义务与showcase，缺文件/坏件拒绝后精确修复、B侧改Auto源产生新结果，不能以A侧旧产物通过。

同版与缺陷回交（T03–07/AC-01..05）：已交019/021内容、包和门不重复实现，仅新增缺证、去补槽及必要工具/当前锁调整；既有证据必须满足原门的同输入/依赖/配置/候选适用性才复用。公共engine缺陷回UI066仍在合同内的活动任务；066已归档或编辑器独有缺陷由实际auto-ui owner承接有限后继，AG025保阻塞并记录接收合同，不能重开归档或把业务修补复制到内容。修复落主后重新冻结包含两引擎交付的候选，逐项标记哪些证据失效并重验，不把不同版本PASS拼接。AG024只先交审计，不反向等待本Plan关闭。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/auto-graphics/mixed-ui-2d-3d-application.md | 现有知识/缺口→本合同已验证支持域、来源及未证边界 | 逐AC真实沉淀，不把计划写成支持 | AC-01..AC-05 |
| SD-02 | modify | docs/specs/auto-graphics/age-m1-obligations.md | 现有知识/缺口→本合同已验证支持域、来源及未证边界 | 逐AC真实沉淀，不把计划写成支持 | AC-01..AC-05 |
| SD-03 | add | docs/specs/auto-graphics/age-m1-acceptance.md | 现有知识/缺口→本合同已验证支持域、来源及未证边界 | 逐AC真实沉淀，不把计划写成支持 | AC-01..AC-05 |

## 6. 测试设计

以下均为未来work门，本轮未执行。实施者自检后交独立上下文final，原始工件与源/输入/配置绑定；缺必需oracle不能execution_done。每个V由对应任务建立可执行入口，不能用拟建脚本名充已运行。

| V | AC | work任务/入口 | 输入与区分性oracle | 边界 |
|---|---|---|---|---|
| V-01 | AC-01 | T02/03；同版manifest/gate | 漂移engine/runner/lang/少变体/失效回执拒绝；候选真实包含065/066 | 所有原分母保持 |
| V-02 | AC-02 | T04；showcase公开run＋真实OS操作 | 少槽真实文字、双实例2:1、TabEnter一次、blur/捕获/DPI切换/resize各有独立预期 | posted不能抵扣 |
| V-03 | AC-03 | T05；G04/编辑原20/34 | 源项目操作/保存关开/SaveAs/搬迁与坏件恢复实际成立，操作阶段不跳 | 无默认样例替换 |
| V-04 | AC-04 | T06；原两游戏/Gallery/包并集 | 原玩法/22入口47变体/音画/预算与包A→B改源/拒绝修复；复用逐身份论证 | 必要全部，非每次全量 |
| V-05 | AC-05 | T06/07；验收器实际反控 | missing/skip/stale/posted充native/删除变体/缺文件均不能M1-ready；精确修复恢复 | 仅结构绿不代产品 |
| V-06 | AC-05 | T07；SD/逐AC及hold表 | 所有required closed，历史限制仅在当前来源闭合证明下保留；最终数与真实证据一致 | 不自动打tag/更名 |

实施、构建、测试仅在唯一专用树；主检出仅Plan簿记。独立上下文final在同树顺序进行，review期间停实现写入，finding返work后由同员定向复核；自检不代final。本轮不创建agent或实现树。GPU/音频/焦点/重门机器单实例；原生自动化须沿实际授权，不能以未来work授权推断全局OS自动化暂停已解除，手工配方可用，缺设备/授权保持该门pending。只跑真实触面命名case/必要消费者，不每次merge跑全量AGE；里程碑必要并集单独一次窗口。首红、环境重放绿和未执行分别保留。

材料唯一`D:/autostack/plan-artifacts/plan-025/ag-examples/`，work开工核同号owner、登记用途/路径/在途；所有探针、SDK副本、日志、外部B/安装根、外置target/包/截图均在此scope。永久回归夹具可入产品树，临时探针不可散落仓内。merge把命令/退出码/关键数字/源hash/失败与关闭摘要折入Plan，对账全部实际输出（含外盘）后删除自有scope及树内构建物；仅具名owner+理由+关闭条件hold保留。不得删除整个同号父scope波及其他仓。禁止junction/symlink；清树前fresh `bash D:/autostack/wt-guard.sh <本树>`须clean。未知归属fail-closed；不写attachments/legacy specs.json/派生索引，不收编共享导航他人WIP。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 单一候选/来源与原分母真实一致，065/066交付可追 | V-01 |
| AC-02 | work | 混合应用无补槽规避，原生输入/布局/寿命全门实证（owner 2026-11-07 裁定：远程虚拟桌面无法切 DPI，第二真实 scale 与应用级 clip 转 `DEBT-001`；真实 OS 事件 + posted 契约 + 寿命为已证面） | V-02 |
| AC-03 | work | 原编辑20/34及项目化保存/搬迁/恢复闭合 | V-03 |
| AC-04 | work | 原两游戏/Gallery/包/资源预算全部必需义务关闭，合法复用有据 | V-04 |
| AC-05 | work | work阶段功能/来源/原生/包证据与反控、SD/历史限制齐，无work-owned required pending，达到可交独立复审；M1-ready尚待AC-06..08 | V-05/06 |
| AC-06 | review | 同树独立final逐AC/SD/源/实际反控复核pass，遗漏延期workaround与告警审查齐，finding关闭；绑定r2/准确提交 | T-08 |
| AC-07 | merge | 冻结实际触面门/源身份后落主，canonical与同号归档真实落位，正确表达能力与限制 | T-09 |
| AC-08 | merge | 全输出对账、摘要折Plan、fresh guard清自有树/分支/scope并刷新具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 另行启动；不等上游可准备 | 只读原义务/源/输入操作和窗口需求，唯一树scope登记 | AC-01 | [x] ✅2026-11-07 树`D:/autostack/.wt/ag-025/ag-examples`@`codex/plan-025-dev`（base 7595f84）+scope`plan-artifacts/plan-025/`（registry in-flight、`t01_collect.py`/`t01/inventory.json`/`evidence.md`）；只读源 auto-ui 5a53b789（含065 55c20a86+066 5a53b789）/auto-lang 30b396d72/SDK681；§4输入SHA复算一致；分母12/22/47、锁20（13 live+1 frozen+7 provenance）、收据37；`gallery validate --all` PASS；环境=单1920×1280 session1、scale 2.0 单档（第二档不可达，H-07 pending）；driver 3m03s/pilot 3m25s `--locked --offline` 构建 exit0 |
| T-02 | work | T01；AG024实际交付 | 冻结逐项命令/输入/oracle/复用判据/OS窗口与安全输出路径 | AC-01/05 | [x] ✅2026-11-07 `t02/gate-plan.md` 冻结 A结构/B 22入口/C 12包门/D两游戏/E showcase/F原生OS/G编辑20/34/H基线/I安全输出；工具修正：`verify_m2_release.py` 统一读 `engine_runner_sha256`/`runner.sha256`/`identity.runner_sha256`，缺失 runner=FAIL，showcase 增 window runner 绑定，`--self-test-runner-fields` 4族×2=8项 PASS；`showcases/ui-2d-3d/tools/verify.py` 默认输出改临时目录（不再写已删 plan-021 scope）；`py_compile` exit0 |
| T-03 | work | T02；UI065与066实交付及独立final | 冻结一个包含两交付的候选/工具，去占位补槽、当前锁/registry与实际再生身份一致 | AC-01/02 | [x] ✅2026-11-07 commit `d23e317`：候选 auto-ui `5a53b789`（含 065 `55c20a86`+066 `5a53b789`）/auto-lang `30b396d72`/SDK681；scope 重建 gen`d41f41d9…`、runner`71a95437…`、window`93f82722…`、rm`615ff446…`；`pair.at` 去占位第三槽（Pair texts=2，Dial=3，root=4）并再生（world `59f954df…`）；13 live 锁+REGISTRY+5 工具常量重钉（frozen/provenance 未动，workspace locks 实际 blob 保持）；21 子入口+两游戏共 23 收据重签；`gallery validate` PASS；showcase verify PASS |
| T-04 | work | T03；原生窗口可用 | 真实应用原生输入/焦点/捕获/DPI/resize及实例Run寿命验收 | AC-02 | [x] ✅2026-11-07（含 owner 裁定）：posted/离屏真窗探针 PASS；寿命 1/1、7/7、21/21；人工 `--manual` 真 OS 事件 `tabs=8/enters=2/clicks=5/focus_lost=8/cursor_left=9/resizes=8/scales=[2.0]`（auto_pass=false）；用户确认远程虚拟桌面无法切 DPI，第二 scale 与应用级 clip 转 **DEBT-001**（owner 2026-11-07），真实 OS 编辑 20/34 转 **DEBT-002**；观察记录如实标注“事件存在、语义未逐项确认”，不以 posted 冒充原生 |
| T-05 | work | T03；原生窗口可用 | 编辑原20/34及项目保存/SaveAs/搬迁恢复全门；引擎缺陷具名回owner | AC-03 | [x] ✅2026-11-07：`verify_node_editor_tutorials.py` 全模式 PASS——stage 表 20/34 全映射、项目导航/grid/snap/选取拖动/撤销取消、保存关开/SaveAs/搬迁/坏件拒绝精确修复、20 轮开编辑关 owner 稳定、产品 tamper 拒绝+恢复；真实 OS 输入层按 **DEBT-002** 记录（不冒充）；pk-g04 增 host+storage 编辑保存/搬迁实证 |
| T-06 | work | T04/05 | 原玩法/Gallery/包/性能资源/历史缺口必要同版并集；真实负控、受影响重验 | AC-04/05 | [x] ✅2026-11-07 commit `d23e317`：22 入口 oracle 全绿（40/11/24/38/22/59/25/17/12）；两游戏 8+11 oracle&6 mutation；**12/12 包门 PASS**（含 g12 zip `ac093760…`、game2d/3d 与 showcase B 冷建）；`verify_m2_release` 87 checks PASS（H-12 闭）；50 进程同版基线 PASS；候选树寿命/064 残余测试 1/7/21 全绿；legacy exact-binary 缺口逐门具名（H-05/H-08） |
| T-07 | work | T06全必需闭合 | 冻结完整M1矩阵/来源/SD/验收器，无pending required；准备独立final | AC-05 | [x] ✅2026-11-07 commit `12c93a2`+：`t07/m1-acceptance-matrix.md`、SD-01（mixed-ui 重钉/去补槽/H-12 闭）、SD-02（obligations §13）、SD-03（新 `age-m1-acceptance.md`）、`tools/verify_m1_acceptance.py`（结构/manifest/showcase/基线/真实 OS 事件；单 scale 仅在有 `age-m1-waiver` 债务裁定时放行，否则红；self-test 8 变异全拒）；`docs/plans/debts.md` 登记 DEBT-001/002（owner 2026-11-07 裁定）；实跑 `ready=True`（waived DEBT-001） |
| T-08 | review | T-01..07实质完成 | 独立final；不修实现，finding交work，同员受影响复核 | AC-06 | [x] ✅2026-11-07 独立子代理 final：首轮 needs_fix（F-01..F-07）→ 修复 `ce000ad` → 定向复核 pass；清理 R-01..R-03 后 `afe9998` 确认 pass；绑定 r2/afe9998；无阻断 finding |
| T-09 | merge | T-08 pass | 冻结门/身份落主、canonical/导航/同号归档；不自动tag/远端发布 | AC-07 | [x] ✅2026-11-07 rebase master `695bcd5`（5/5 range-diff `=`，afe9998→ac5f516）→ `git merge --ff-only codex/plan-025-dev`，main tip=`ac5f516`（无 merge commit）；canonical 三 Spec + debts 实算 sha 与 review 输入一致；landing smoke：gallery PASS、manifest 87、M1 ready=True |
| T-10 | merge | T-09 | 全输出对账/摘要/guard/清理/登记；实完才勾 | AC-08 | [x] ✅2026-11-07 cleaned：guard clean → worktree `.wt/ag-025` 移除 + branch `codex/plan-025-dev` 删除（was ac5f516，已并入）+ 空组删除；`plan-artifacts/plan-025/` 整 scope 删除（摘要折 §9/§12）；registry 刷新 deleted-at-merge；batch due=缺 receipt → 交 regress owner；无生产二进制部署面 |

## 9. 复审记录

2026-11-06 / stage: new / ag-examples/PLAN-025:r1 / outcome: pass（规划合同可审阅，非独立final）；next: 用户后续启动后按T-01进入，逐任务依赖见§8。drafting 0/10；未建树/scope、未实现/构建/GPU/OS操作/迁移/发布/创建agent，未改既有合同及历史锁。

2026-11-06 / stage: new / planning_validation: pass（仅文档预检）。本批五合同各0..10节、44个任务全部未勾，AC/V/SD/owner_stage与任务对应；依赖文件可解析且新合同DAG无环，本地号唯一、counter UI068/AG026。新增路线/导航链接实核通过，实际源码/命令选项已静态核；研究运行结果均未执行。输入SHA见§4，未修改既有实施合同/current Spec/产品代码/历史锁，未创建树或材料scope。此记录不是独立review或实现PASS。

2026-11-07 / stage: new / ag-examples/PLAN-025:r2 / outcome: pass（规划合同修订检查，非实现或独立final）。分开work交审与最终M1-ready；补模式(b)离线条件、真实负控、去补槽业务保持、缺陷回交与候选变化后的失效重验。 next: 保持drafting，待用户后续启动按§8进入；所有任务未执行，原任务数不变。本次未改产品/Spec现状、未创建树/运行测试/打tag。

2026-11-07 / planning_validation: pass（纯文档静态检查）。五份r2共44任务、36项AC、24项V，均未勾选；每份0..10节/任务计数/owner_stage及Spec目标核对通过。包含本批及981/959/987前置的58节点可达图（已归档节点作交付边界）无显式循环或缺失引用；本批与路线新增相对链接可解析。AG025修改的age-m1-obligations由硬前置AG024新建，非现存Spec。另人工核审计→最终验收、先证→接口、981→AGE阶段三类隐含等待已解开。源码lower_node_ui/character3d与AG021归档SHA仍与§4相符；本批无实施树。此结果不证明产品行为通过，不免未来独立review。

2026-11-07 / stage: work | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（进度：T-01/T-02 完成，T-03 候选重钉/去补槽，T-06 起进行中） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | base_commit: 7595f84 | code_commit: 待提交（工作树） | dependency_revisions: auto-ui 5a53b789（含 PLAN-065 55c20a86 + PLAN-066 5a53b789；master tip 9918b9f3 docs-only）、auto-lang 30b396d72（只读 sibling worktree）、SDK681 | task_ids: T-01,T-02（T-03 进行中） | evidence: ①树/scope 登记；分母12/22/47、锁20=13+1+7、收据37；`gallery validate` PASS ②`t02/gate-plan.md` + H-12 三字段读取/缺失=FAIL/self-test 8项 PASS + showcase verify 默认输出改临时目录 ③候选构建：driver 3m03s（runner 71a95437/rm 615ff446/window 93f82722）、pilot 3m25s（gen d41f41d9） ④`pair.at` 去占位第三槽→Pair texts=2、products 再生 world `59f954df…`；showcase verify PASS（identity/byte-identical regen/源变更/8-8契约/真窗 probe scale=2.0/交付入口） ⑤13 live 锁+REGISTRY+5工具常量重钉 5a53b789；workspace locks 保持实际 Git blob（pilot d396672d/driver 3e1d8d3a，5a53b789≡9c13cca4） ⑥`verify_m2_release --self-test-runner-fields` PASS ⑧原始输出 `plan-artifacts/plan-025/ag-examples/{t01,t02,runs,evidence.md}` | blockers: 无（H-07 第二 DPI scale 本机不可达=已知设备限制，T-04 记为 pending 候选） | next_responsible_role: work（T-03 收据重签→T-04/05/06；随后 T-07 交独立 review）

2026-11-07 / stage: work（增量：T-03/T-05/T-06） | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（非原生面全闭；T-04 原生面待人工/授权） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | base_commit: 7595f84 | code_commit: d23e317 | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | task_ids: T-03,T-05,T-06 | evidence: ①候选重建/去补槽/锁与 REGISTRY 重钉（23 收据重签） ②`gallery validate` PASS ③manifest 87 checks PASS（H-12） ④22 入口 oracle 全绿 ⑤两游戏 8+11 oracle&6 mutation ⑥12/12 包门 PASS ⑦showcase verify PASS ⑧50 进程基线 PASS（含 3 例首红环境重放记录） ⑨候选树 host_lifetime 1/1、mixed_lifecycle 7/7、character3d 21/21 ⑩原始输出 `plan-artifacts/plan-025/ag-examples/`（matrix/gate-plan/evidence/runs/baseline） | blockers: T-04 真实 OS 输入与第二 DPI scale（H-01/H-07）受 2026-10-28 自动化暂停与单 scale 设备限制，需用户决定（§10 D04）；clip 应用级独立 oracle 仍缺（H-07 具名） | next_responsible_role: work（T-04 原生门/ T-07 冻结后交 review）

2026-11-07 / stage: goal | plan_id: PLAN-025 | plan_revision: r2 | round: 1 | from: drafting | to: work | status: executing | outcome: pass（T-01..T-03/T-05/T-06 完成；T-04 原生待用户决定） | worktree: D:/autostack/.wt/ag-025/ag-examples | commit: d23e317 | next: work（T-04 原生门/§10 D04）

2026-11-07 / stage: work | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: waiting（T-04 人工原生门，用户已选 A） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | code_commit: d23e317 | waiting_on: 用户在 console 执行 `--manual` 窗口 N1–N6（可选 N7 第二 scale）并写 `native/manual-scale200/observations.md`；窗口 PID 3720 已开，报告目标 `native/manual-scale200/manual-native-gate.json` | no_stage_work: 本轮不再跑门/不改实现 | next: work（收证→T-04 判定→T-07）

2026-11-07 / stage: goal | plan_id: PLAN-025 | plan_revision: r2 | round: 2 | from: work | to: work | status: executing | outcome: waiting | worktree: D:/autostack/.wt/ag-025/ag-examples | commit: d23e317 | waiting_on: 人工 `--manual` 窗口（PID 3720，仍 Responding）N1–N8 操作 + `observations.md`；本轮未跑门、未改实现（只更新 t04 配方/t07 矩阵草稿） | next: work（收证）

2026-11-07 / stage: goal | plan_id: PLAN-025 | plan_revision: r2 | round: 3 | from: work | to: work | status: executing | outcome: waiting | worktree: D:/autostack/.wt/ag-025/ag-examples | commit: 12c93a2 | advanced: T-07 SD-01/02/03 候选（mixed-ui 重钉/obligations §13/新 age-m1-acceptance）+ `tools/verify_m1_acceptance.py`（V-05：结构/manifest/showcase/去补槽/基线 PASS、native 缺则 ready=false；self-test 6 变异全拒） | waiting_on: 人工 `--manual` 窗口（PID 3720 仍 open）N1–N8 + observations.md；未跑重门/未改实现 | next: work（收证→T-04/T-07）

2026-11-07 / stage: goal | plan_id: PLAN-025 | plan_revision: r2 | round: 4 | from: work | to: work | status: executing | outcome: blocked | worktree: D:/autostack/.wt/ag-025/ag-examples | commit: 12c93a2 | blocking_condition: H-01/H-07 人工原生门在连续 3 个等待轮（round 2/3/4）内未执行——`--manual` 窗口 PID 3720 自 20:51 起前台开启且 Responding，`native/manual-scale200/` 仍无 `manual-native-gate.json`、观察模板未填；本机仍仅单一 winit scale=2.0，第二档需用户在显示设置切换 | unblock_action: 用户执行 N1–N8 并关窗填写观察（或告知无法访问 console → 改选 C；或明确授权 B 的 SendInput + 手动缩放切换） | no_stage_work: 本轮未跑门/未改实现 | next: user

2026-11-07 / stage: work | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（T-04 真 OS 事件取得；H-07 单 scale pending） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | code_commit: 12c93a2 | task_ids: T-04 | evidence: 用户人工执行 `--manual` 并关窗（21:19），`native/manual-scale200/manual-native-gate.json` 记录 `tabs=8/enters=2/clicks=5/focus_lost=8/cursor_left=9/resizes=8/scales=[2.0×8]`、`auto_pass=false`；`t04_manual_check.py` 事件门槛通过并显式报 `PENDING H-07: only one real DPI scale observed`；observed 语义 N1–N6 待用户填写 | blockers: 第二真实 scale 与应用级 clip 独立断言仍缺（H-07）；N1–N6 人工观察未填 | next_responsible_role: work（收语义观察/第二 scale 或按用户裁定收口）

2026-11-07 / stage: goal | plan_id: PLAN-025 | plan_revision: r2 | round: 9 | from: work | to: work | status: executing | outcome: blocked | worktree: D:/autostack/.wt/ag-025/ag-examples | commit: 12c93a2 | blocking_condition: 第二真实 DPI scale 未取得——用户已授权 B 并同意切换主显示器缩放，但连续 3 轮（round 7/8/9）检查 `GetDpiForSystem()=192 (200%)` 未变、Windows Terminal 仍最大化未最小化、`manual-scale125` 不存在；单 scale 下 H-07 无法闭；agent 的 SendInput 受最大化终端遮挡无法到达 app（实测仅 window resize 到达，clicks/tabs=0，未伪造） | unblock_action: 用户在 设置→系统→显示→缩放 改为 125%（或 100%），最小化 Windows Terminal，回一句“好了”；agent 随即启动第二档 `--manual` 窗口并执行/收证 | no_stage_work: 本轮未跑重门/未改实现 | next: user

2026-11-07 / stage: work（T-04/T-07 收口） | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（execution_done） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | base_commit: 7595f84 | code_commit: 12c93a2+（本收据） | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | task_ids: T-04,T-07 | evidence: ①人工 `--manual` 真 OS 事件报告（21:19）与如实观察记录；第二 scale 受远程虚拟桌面限制，owner 2026-11-07 裁定转 DEBT-001；真实 OS 编辑转 DEBT-002（`docs/plans/debts.md`） ②`t07/m1-acceptance-matrix.md` + SD-01/02/03 + `tools/verify_m1_acceptance.py` ③实跑：gallery PASS、manifest 87、showcase 契约/去补槽、50 进程基线 PASS、native 事件 PASS（单 scale 由 DEBT-001 waiver 放行），`ready=True`（`runs/m1-acceptance-final/m1-acceptance.json`），self-test 8 变异全拒 ④AC-01..AC-05 work-owned 收口（AC-02 按 D05 修订范围） | blockers: 无（DEBT-001/002 为具名债务；M1-ready 未签） | next_responsible_role: review（T-08 独立最终复审，绑定 r2 / 本收据提交与债务裁定）

2026-11-07 / stage: review | review_scope: final | reviewer_identity/limitations: 独立子代理 fresh context（只读，不改实现/工作树/Plan；结构门亲跑，22 入口/12 包门/两游戏/寿命/50 进程基线复用同提交证据） | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: needs_fix（F-01..F-07；owner DEBT-001/002 裁定有效且被尊重，未接受额外豁免） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | reviewed_commit: cfb3426 | base_commit: 7595f84 | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | spec_inputs: age-m1-acceptance d824aaf4…、age-m1-obligations 511014c7…、mixed-ui 4b74690b…、debts 95001805…、candidate 736ed065… | acceptance_results: AC-01 pass；AC-02 仅按 owner DEBT-001 waiver pass（单 scale）但绑定/SD 有 F-02/F-04；AC-03 pass（引擎/Auto 20/34+保存搬迁恢复；OS 输入=DEBT-002）；AC-04 pass；AC-05 needs_fix（F-01/F-03/F-04）；AC-06 needs_fix；AC-07/08 pending merge | pending_closeout_gates: T-08 复审、T-09 merge/canonical/nav（根 README 仍写 showcase 9c13cca4；docs/plans/README 025 仍 drafting 0/10）、T-10 guard/清理；M1-ready 未签；DEBT-001/002 open；H-04 批回归 due | findings: F-01 基线未绑 runner/行稳定（Medium，AC-05/V-05）；F-02 native 证据未绑候选（Medium，AC-02）；F-03 waiver 未校验 owner/ruling（Medium）；F-04 SD-03 native 判据高估（Medium）；F-05 matrix 过期（Low）；F-06 首红叙述不准（Low）；F-07 锁 build 串未更新（Low） | evidence: 子代理实跑 gallery PASS、manifest 87、M1 ready=True（waived DEBT-001）、self-test 8 变异全拒；13 live 锁/23 收据/54 canonical 4753cd65 复核；baseline 50/50、packages 12×0、lifetime 1/7/21 复核 | next: work（同树修复 F-01..F-05 + F-06/F-07 记录，提交后复审）

2026-11-07 / stage: work（review repair F-01..F-07） | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（execution_done） | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | base_commit: 7595f84 | code_commit: ce000ad | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | task_ids: T-04,T-06,T-07 | evidence: F-01 baseline 门绑 candidate runner + 5×10 行/稳定性（self-test 错 runner/短行被拒）；F-02 native provenance sidecar 绑 window `93f82722…`/engine/报告 sha `05bb39fd…`（错 window 被拒）；F-03 waiver 仅接受 `owner=user ruling=2026-11-07`（伪造 owner 被拒）；F-04 SD-03 native 判据改为事件+posted 契约+寿命、second scale/clip/语义=DEBT-001；F-05 matrix 更新为 ready=True/12 变异/无待办；F-06 首红叙述改为“首轮材料未物化+1 panic，复跑 2 panic，最终 50/50、0 replay”；F-07 13 live 锁 build 串补 5a53b789 重钉；`--self-test` 12 变异全拒；`gallery validate` PASS、manifest 87、M1 `ready=True`（waived DEBT-001，`runs/m1-acceptance-final3`） | blockers: 无（DEBT-001/002 为具名债务；M1-ready 未签） | next_responsible_role: review（同员定向复核 F-01..F-07，绑定 ce000ad）

2026-11-07 / stage: review | review_scope: final（F-01..F-07 定向复核） | reviewer_identity/limitations: 同一独立子代理 fresh context、只读；结构门重跑，22 入口/包/游戏/寿命/GPU 证据复用同提交 | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | reviewed_commit: ce000ad | base_commit: 7595f84 | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | spec_inputs: age-m1-acceptance d0abc6c2…、age-m1-obligations 4ffbb6f0…、mixed-ui 870fcbc3…、debts 95001805…、candidate 736ed065…、verify_m1_acceptance 1fe9248d… | acceptance_results: AC-01 pass；AC-02 pass（owner DEBT-001 waiver；真实事件 tabs=8/enters=2/clicks=5/focus_lost=8/cursor_left=9/resizes=8；posted 8/8；寿命 1/7/21；单 scale 2.0 waived）；AC-03 pass（20/34+保存搬迁恢复；OS 输入=DEBT-002）；AC-04 pass（22 入口/两游戏/12 包门/50-50 基线）；AC-05 pass（F-01..F-07 闭；self-test 12）；AC-06 pass（本复核）；AC-07/08 pending merge | pending_closeout_gates: T-09 merge/canonical/nav（根 README 仍 9c13cca4；docs/plans/README 025）、T-10 guard/清理、R-01/R-02 清理、M1-ready 未签、DEBT-001/002 open、H-04 批回归 due | findings: R-01 Low（t07 matrix 残留）、R-02 Low（tool docstring 语义措辞）、R-03 Low hardening（混合 marker waiver 解析）；无阻断 | evidence: gallery PASS 12/22/47、manifest 87、M1 ready=True（报告与 runs/m1-acceptance-final3 字节一致）、self-test 12 变异、工作树 clean、13 锁 build 串 5a53b789、sidecar 05bb39fd… | next: merge（清理 R-01/R-02 后）

2026-11-07 / stage: review | review_scope: final | reviewer_identity/limitations: 独立子代理 fresh context、只读；对 afe9998 的确认性复核（delta 仅 tools/verify_m1_acceptance.py：docstring + 逐 marker waiver + 1 自检）；结构门重跑，GPU/包/寿命/22 入口复用同候选 | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass | worktree_path: D:/autostack/.wt/ag-025/ag-examples | branch: codex/plan-025-dev | reviewed_commit: afe9998 | base_commit: 7595f84 | dependency_revisions: auto-ui 5a53b789（065+066）、auto-lang 30b396d72、SDK681 | spec_inputs: age-m1-acceptance d0abc6c2…、age-m1-obligations 4ffbb6f0…、mixed-ui 870fcbc3…、debts 95001805…、verify_m1_acceptance e831530b…、candidate 736ed065… | acceptance_results: AC-01 pass；AC-02 pass（owner DEBT-001 waiver；真实事件 8/2/5/8/9/8；posted 8/8；寿命 1/7/21；单 scale 2.0 waived）；AC-03 pass（20/34+保存搬迁恢复；OS 输入=DEBT-002）；AC-04 pass（22 入口/两游戏/12 包门/50-50）；AC-05 pass（F-01..F-07 闭；R-01..R-03 清理；self-test 13）；AC-06 pass（本复核）；AC-07/08 pending merge | pending_closeout_gates: T-09 merge/canonical/nav、T-10 guard/清理、M1-ready 未签、DEBT-001/002 open、H-04 批回归 due | findings: 无阻断（R-01/R-02/R-03 已修） | evidence: gallery 12/22/47 PASS、manifest 87 PASS、M1 ready=True（报告 fe9e4dda… 与 final4 字节一致）、self-test 13、`git diff ce000ad..afe9998` 仅工具文件、工作树 clean | next: merge（T-09/T-10）

2026-11-07 / stage: merge | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（prepared/landed/canonical_verified/archived；cleaned 见后续） | delivery_commit: ac5f516b577b5e505e038e90e035e4a1d99e752e | reviewed_commit: afe9998（rebase 前） | base_commit: 7595f84 → rebase onto 695bcd5 | range_diff: 5/5 `=`（d23e317=ad55cf0、12c93a2=01995c7、cfb3426=7d32122、ce000ad=9c39b1c、afe9998=ac5f516；patch 等价） | landed: `git merge --ff-only codex/plan-025-dev`；main tip=`ac5f516`，无 merge commit | canonical_verified: `age-m1-acceptance.md` `d0abc6c2…`、`age-m1-obligations.md` `4ffbb6f0…`、`mixed-ui-2d-3d-application.md` `870fcbc3…`、`docs/plans/debts.md` `95001805…`（main 实算，与 review spec_inputs 一致） | landing_smoke_on_main: `gallery validate --all` PASS 12/22/47；`verify_m2_release --controls` 87 PASS；`verify_m1_acceptance` ready=True（waived DEBT-001） | archived: `docs/plans/archived/025-…md`（本提交） | pending: cleanup（guard/树/分支/组/scope/registry）+ README 导航 + H-04 批回归 due 交接 | blockers: 无 | next: cleanup

2026-11-07 / stage: merge（cleanup） | plan_id: ag-examples/PLAN-025 | plan_revision: r2 | outcome: pass（cleaned，T-10 完，10/10） | delivery_commit: ac5f516 | guard: `bash D:/autostack/wt-guard.sh D:/autostack/.wt/ag-025/ag-examples` = clean（exit0） | worktree_removed: `git worktree remove D:/autostack/.wt/ag-025/ag-examples` exit0，`git branch -d codex/plan-025-dev`（was ac5f516，已并入）exit0，空组 `.wt/ag-025` removed；verify：`git worktree list` 仅主检出、branch 列表空、路径不存在 | scratch_deleted: `D:/autostack/plan-artifacts/plan-025/`（resolved 绝对路径已核；含 src 引擎 worktree、build target、runs/native/baseline）在摘要折入本文件后整删；无具名本地 hold（DEBT-001/002 已在仓库 `docs/plans/debts.md` 持久登记） | registry: `plan-025` 行刷新为 deleted-at-merge（delivery ac5f516、archive 8a72f5c） | batch_regression_due_check: `docs/plans/.last-batch-regression.json` 缺失 = **due** → 交 regress owner 主检出单实例（本仓无该 receipt，沿 AG024 先例） | deployment: 内容/文档仓，无生产二进制/web bundle 消费面（沿 017/018/019/021 先例），无 stale artifact | holds: DEBT-001（第二真实 DPI scale/应用级 clip）与 DEBT-002（真实 OS 20/34 编辑输入）保持 OPEN，owner=用户/环境；M1-ready 未签 | final_counts: T-01..T-10 10/10；AC-01..AC-08 关闭（AC-02 按 D05 修订范围 + DEBT-001 waiver；AC-07 landing/canonical/archive；AC-08 cleanup） | 结论: PLAN-025 交付完成（候选同版验收 + 具名债务），AGE M1-ready 仍未签；无 tag/发布/更名

## 10. 待澄清事项

D01：原生设备/手工或授权自动化缺条件时该门等待，不自动批准豁免。D02：AG024 unknown若影响当前必需来源须解决或正式修订合同，不能用归档代结论。D03：遇内容外公共缺陷先交UI责任合同；本Plan不跨仓无限修。

D04（2026-11-07，需用户决定）：T-04 的 H-01/H-07 真实原生门仍未能闭，原因是两项外部条件而非实现缺陷：

1. 2026-10-28「OS 输入/置顶/抢焦点自动化」暂停政策未解除，AG025 §6 明确 work 授权不能推断解除 → agent 不发 SendInput/全局 OS 自动化；
2. 本机仅单一显示、winit scale=2.0 一档，H-07 要求的“两真实 scale 下命中一致”无第二档可测；应用级剪裁/越界也无独立 oracle（AG024 已标 OPEN）。

可选解阻（择一，均在合同内）：
- A. 用户在本机 console 人执行 `plan-artifacts/plan-025/ag-examples/t04/native-manual-recipe.md`（`--manual` 记录器 + 观察记录），并在显示设置中真实切换一次缩放（如 200%↔125%）复跑；随后 agent 用 `t04_manual_check.py` 收证。
- B. 用户明确授权本计划范围的方向性 OS 输入自动化（仅对本测试窗口的 SendInput/Tab/Enter/blur/resize），并由用户手动完成一次显示缩放切换以取得第二 scale；agent 记录授权与命令。
- C. 明确接受 H-01/H-07 具名 pending、不签 M1-ready：本计划交付全部非原生证据 + 矩阵，保持 executing/blocked（不降级为研究交付）。

未选择前，T-04 保持 pending，T-07 不得宣称“无 work-owned required pending”。

D04 决定（2026-11-07）：用户先选 A（人工执行），随后授权 B 并尝试切换缩放；
人工 `--manual` 真 OS 事件已取得（`tabs=8/enters=2/clicks=5/focus_lost=8/
cursor_left=9/resizes=8/scales=[2.0]`，auto_pass=false）。agent 的 SendInput
在最大化终端遮挡下未到达 app（仅 window resize 到达，clicks/tabs=0），已停止
并未以 posted 伪造。

D05（2026-11-07，owner 裁定，最终）：执行环境是远程桌面虚拟显示，**无法设置
DPI**。用户指示：第二真实 scale（H-07）与真实 OS 编辑 20/34（H-01）记录到
`docs/plans/debts.md`（DEBT-001/DEBT-002），其余实测门通过即可完成本计划。
据此 AC-02 的验收范围修订为“真实 OS 事件存在 + posted 契约 + 寿命 + 去补槽”，
第二 scale/应用级 clip/OS 编辑阶段转为具名债务；**M1-ready 仍不签**（债务未闭）。
此裁定只影响本计划的验收范围，不改原 M2 义务、不改历史归档、不构成 M1 签名。

## 11. 变更记录（PLAN-025）

| 日期 | 变更 | 依据 |
|---|---|---|
| 2026-11-07 | 重钉候选 5a53b789（065/066）、去补槽、23 收据重签、12 包门/基线/manifest 87 | T-03/T-06 实测 |
| 2026-11-07 | 人工 `--manual` 真 OS 事件取得；第二 scale 受远程虚拟桌面限制，owner 裁定转 DEBT-001/002，交付其余全部门；M1-ready 不签 | 用户 2026-11-07 指示 + `docs/plans/debts.md` |

## 12. 交付证据索引（merge 折叠，scope 已删除）

- 候选：auto-ui `5a53b789`（PLAN-065 `55c20a86` + PLAN-066 `5a53b789`）、auto-lang
  `30b396d72`、SDK `7b987ca8`/681；本计划 scope 重建 generator `d41f41d9…`、
  runner `71a95437…`、window `93f82722…`、resource_meta `615ff446…`。
- 锁/收据：13 live 锁 + REGISTRY + 5 工具常量重钉；23 张 live 收据重签；
  frozen/provenance 原样；`gallery validate` 12/22/47 PASS；manifest **87 checks**。
- 22 入口 oracle：40/11/24/38/22/59/25/17/12 全绿（node2d/3d basics、motion、
  queries、sprites、g11 2d/3d、g10、g12）；两游戏 8+11 oracle + 6 mutation。
- 12 包门：全部 exit0；g12 zip `ac093760…`；game2d/3d B 冷建 144.7s/149.4s；
  showcase B gen 147.4s/driver 137.6s。
- 50 进程基线：PASS 50/50，compile≈25ms、cold≈44ms、p95 17.2–18.1ms、
  scale=2.0、working-set 无增长；首轮材料未物化（1 panic）+ 复跑 2 panic，
  最终 0 实际 replay。
- 候选树寿命：`host_lifetime_flow` 1/1、`mixed_regions_lifecycle_flow` 7/7、
  `character3d_api` 21/21。
- showcase：8/8 契约、真窗 posted 12 击/count=202/scale=2.0、去补槽 Pair 2 槽。
- 原生：人工 `--manual` 报告 `tabs=8/enters=2/clicks=5/focus_lost=8/
  cursor_left=9/resizes=8/scales=[2.0]`、auto_pass=false；provenance sidecar
  绑 window/engine/report sha `05bb39fd…`。
- M1 验收器：`ready=True`（waived DEBT-001），self-test 13 变异全拒。
- canonical（main 实算）：`age-m1-acceptance.md` `d0abc6c2…`、
  `age-m1-obligations.md` `4ffbb6f0…`、`mixed-ui-2d-3d-application.md`
  `870fcbc3…`、`docs/plans/debts.md` `95001805…`。
