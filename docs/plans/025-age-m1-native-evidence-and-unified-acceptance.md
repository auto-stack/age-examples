---
plan_id: PLAN-025
status: drafting
feature_name: AGE M1同版原生证据与最终验收收口
author: [Codex]
created_at: 2026-11-06
updated_at: 2026-11-07
plan_revision: 2
current_step: 0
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
| AC-02 | work | 混合应用无补槽规避，原生输入/布局/寿命全门实证 | V-02 |
| AC-03 | work | 原编辑20/34及项目化保存/搬迁/恢复闭合 | V-03 |
| AC-04 | work | 原两游戏/Gallery/包/资源预算全部必需义务关闭，合法复用有据 | V-04 |
| AC-05 | work | work阶段功能/来源/原生/包证据与反控、SD/历史限制齐，无work-owned required pending，达到可交独立复审；M1-ready尚待AC-06..08 | V-05/06 |
| AC-06 | review | 同树独立final逐AC/SD/源/实际反控复核pass，遗漏延期workaround与告警审查齐，finding关闭；绑定r2/准确提交 | T-08 |
| AC-07 | merge | 冻结实际触面门/源身份后落主，canonical与同号归档真实落位，正确表达能力与限制 | T-09 |
| AC-08 | merge | 全输出对账、摘要折Plan、fresh guard清自有树/分支/scope并刷新具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 另行启动；不等上游可准备 | 只读原义务/源/输入操作和窗口需求，唯一树scope登记 | AC-01 | [ ] |
| T-02 | work | T01；AG024实际交付 | 冻结逐项命令/输入/oracle/复用判据/OS窗口与安全输出路径 | AC-01/05 | [ ] |
| T-03 | work | T02；UI065与066实交付及独立final | 冻结一个包含两交付的候选/工具，去占位补槽、当前锁/registry与实际再生身份一致 | AC-01/02 | [ ] |
| T-04 | work | T03；原生窗口可用 | 真实应用原生输入/焦点/捕获/DPI/resize及实例Run寿命验收 | AC-02 | [ ] |
| T-05 | work | T03；原生窗口可用 | 编辑原20/34及项目保存/SaveAs/搬迁恢复全门；引擎缺陷具名回owner | AC-03 | [ ] |
| T-06 | work | T04/05 | 原玩法/Gallery/包/性能资源/历史缺口必要同版并集；真实负控、受影响重验 | AC-04/05 | [ ] |
| T-07 | work | T06全必需闭合 | 冻结完整M1矩阵/来源/SD/验收器，无pending required；准备独立final | AC-05 | [ ] |
| T-08 | review | T-01..07实质完成 | 独立final；不修实现，finding交work，同员受影响复核 | AC-06 | [ ] |
| T-09 | merge | T-08 pass | 冻结门/身份落主、canonical/导航/同号归档；不自动tag/远端发布 | AC-07 | [ ] |
| T-10 | merge | T-09 | 全输出对账/摘要/guard/清理/登记；实完才勾 | AC-08 | [ ] |

## 9. 复审记录

2026-11-06 / stage: new / ag-examples/PLAN-025:r1 / outcome: pass（规划合同可审阅，非独立final）；next: 用户后续启动后按T-01进入，逐任务依赖见§8。drafting 0/10；未建树/scope、未实现/构建/GPU/OS操作/迁移/发布/创建agent，未改既有合同及历史锁。

2026-11-06 / stage: new / planning_validation: pass（仅文档预检）。本批五合同各0..10节、44个任务全部未勾，AC/V/SD/owner_stage与任务对应；依赖文件可解析且新合同DAG无环，本地号唯一、counter UI068/AG026。新增路线/导航链接实核通过，实际源码/命令选项已静态核；研究运行结果均未执行。输入SHA见§4，未修改既有实施合同/current Spec/产品代码/历史锁，未创建树或材料scope。此记录不是独立review或实现PASS。

2026-11-07 / stage: new / ag-examples/PLAN-025:r2 / outcome: pass（规划合同修订检查，非实现或独立final）。分开work交审与最终M1-ready；补模式(b)离线条件、真实负控、去补槽业务保持、缺陷回交与候选变化后的失效重验。 next: 保持drafting，待用户后续启动按§8进入；所有任务未执行，原任务数不变。本次未改产品/Spec现状、未创建树/运行测试/打tag。

2026-11-07 / planning_validation: pass（纯文档静态检查）。五份r2共44任务、36项AC、24项V，均未勾选；每份0..10节/任务计数/owner_stage及Spec目标核对通过。包含本批及981/959/987前置的58节点可达图（已归档节点作交付边界）无显式循环或缺失引用；本批与路线新增相对链接可解析。AG025修改的age-m1-obligations由硬前置AG024新建，非现存Spec。另人工核审计→最终验收、先证→接口、981→AGE阶段三类隐含等待已解开。源码lower_node_ui/character3d与AG021归档SHA仍与§4相符；本批无实施树。此结果不证明产品行为通过，不免未来独立review。

## 10. 待澄清事项

D01：原生设备/手工或授权自动化缺条件时该门等待，不自动批准豁免。D02：AG024 unknown若影响当前必需来源须解决或正式修订合同，不能用归档代结论。D03：遇内容外公共缺陷先交UI责任合同；本Plan不跨仓无限修。
