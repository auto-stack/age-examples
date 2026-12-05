---
plan_id: PLAN-031
status: archived
feature_name: AGE M2四线真实OS与增强同源联合验收签章
author: [Codex]
created_at: 2026-11-11
updated_at: 2026-12-06
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [ag-examples/PLAN-026, ag-examples/PLAN-023, ag-examples/PLAN-029, ag-examples/PLAN-030, auto-ui/PLAN-058, auto-ui/PLAN-080, auto-lang/PLAN-980, auto-lang/PLAN-981, auto-os/PLAN-064, auto-ui/PLAN-099, auto-ui/PLAN-100, auto-ui/PLAN-101, auto-ui/PLAN-102]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/age-m2-acceptance.md]
touched_goals: [GOAL-008]
---

# PLAN-031：AGE M2四线、真实OS与增强同源联合验收

## 0. 变更摘要

承接原路线的M2联合门，汇总E/G2/G3/F、OS真实桌面/App及增强后的同源AV/A2R结果，独立复审后才形成AGE M2-ready。复用981/985、OS064、AG026和各增强owner的验证，不重复实现游戏、Light、语言或桌面迁移。本轮仅规划，drafting、0/10；不是M2已交声明，也不授权运行/打标/发布。

## 1. 目标

在一个冻结候选身份集合上逐项关闭M2必需门，交付可独立核验的完整来源、适用性、资源/恢复、包与真实产品收据。AGE只分M1/M2；ACE M2-A/B沿语言合同，M2A-08是B实现前置收据，既不等于AGE M2-ready，也不要求等ACE整个M2标签或非AGE生态全部迁完。

非目标：新通用测试框架、重复全仓回归、替能力owner修实现、重新做M1功能、覆盖全部621条three.js、全平台或额外产品范围。本计划负责联合验收中的真实组合缺口，不能仅收别人自报PASS。

## 2. 架构方案

各owner普通源/实际构建运行→绑定源/grammar/ABI/SDK/资产/平台的行级证据→内容仓薄聚合接收器→required门与负控→真实增强混合应用/桌面/最终包→独立审计→正式来源/签章结论。语言执行、领域宿主、内容oracle和OS窗口/服务仍各守owner，不新造Node解析器或测试调度器。

## 3. 技术栈

复用本仓`tools/verify_m1_acceptance.py`的身份/严格门分离方法、`tools/verify_m2_release.py`的条目/包来源检查、`showcases/ui-2d-3d/tools/{verify,package}.py`及各计划已交checker。拟新增`tools/verify_age_m2.py`为M2薄聚合入口，类型拟`age.m2.acceptance/1`，由T-03实际建立；不改旧M1 `/1`、`/2`语义，不复用M1类型冒M2签章。

## 4. 需求分析与背景调查

2026-12-04 用户通过 `/goal 按顺序完成计划AGE-029， 030， 031` 授权实施；T-01..T-04 已在唯一树 `D:/autostack/.wt/ag-031/age-examples`（`5b1c51c1`）完成，T-05 实测受阻于 `M2-OS-REAL`（见 §9 与 §10 D-05；`M2-EXT-*/{ac,a2r}` 已由归档 `auto-lang/PLAN-1102` 与 `auto-lang/PLAN-1187` 交付）。2026-11-11 原规划背景：用户授权规划修订与未覆盖合同细化，仅文档，不运行产品/GPU/原生输入、建树、制作素材或发布。AG HEAD `ea0fc594b2c85620c75b570cda370c31e18b10f0`；三仓`v0.6-AGE-M1`分别指语言`30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4`、UI`4ebc51cefa2b0e97e24997407bc6a19b45caf630`、AG`ea0fc594b2c85620c75b570cda370c31e18b10f0`。AG026已11/11、独立pass、双债closed，严格milestone_ready=true；保留N4具名边界，不重开026或倒签旧报告。

本仓无Spec总索引，实际读[AGE M1验收](../specs/auto-graphics/age-m1-acceptance.md)、[AG022研究基线](../specs/auto-graphics/m3-content-baseline.md)、[当前路线](../../../auto-ui/docs/design/autographics/age-three-milestones-and-ace-m2.md)及980/981/984/OS064各当前§5–8。UI061/062/063交付`3efe4538`/`cae1632e`/`96236725`均为UI主线祖先；OS068仍executing，未来相关修复必须消费正式来源。UI079已交不能自动视为ACE传统UI迁移完成。

语言PLAN-1000有归档/独立复审与1006P/0F/0U收据，但其ACE M1正式tag未在本地发现；另有1005草案骨架，归原owner核，不因标题推定新缺陷或接管。945–948的M1-TAG继续按语言合同，不用AGE标签替代。本计划所需ACE A/B接口本轮均未交产品证据。

## 5. 详细设计

### r2：首批后四扩展与三端联合接收（2026-11-17）

本包仍10任务、0/10，仅规划。保原M2-BASE/E/UI-FULL/AGE-SYNTAX/G2/G3/F/OS-REAL/JOINT/REVIEW/DELIVERY全部义务；本轮将UI099–102明确列AGE M2增强required，**不加985/A前置**。AutoForge是独立产品，不作为本包hard gate；本包也不作为UI三波/图形能力producer交阶段接口的前置。

| 新增Gate | AV producer / 当前端正式输入 | AC/A2R承接/关闭条件 |
|---|---|---|
| M2-EXT-MAP | UI099：64²×2层、16²分块/同Tick查询精灵/可见集/预算及255/256/257非截断 | 1068/T-04＋981 LANGUAGE/FUSION交同源AC；981 RUST/FUSION交真A2R。三端分别对独立坐标/数量/ROI/资源/拒绝/恢复oracle |
| M2-EXT-ASSET | UI100：scene/TRS/primitive/material/依赖闭包/两node共享mesh/身份 | 同上，三端共享源/资产闭包，冷暖上传/坏依赖保旧、资源回收及冷包均闭 |
| M2-EXT-PBR | UI101：opaque GGX、1..4方向灯/一caster/颜色空间；原080保旧profile | 同上，每端独立解析`.97/pi`与GPU ROI、多灯贡献/超界/错误/恢复；不可拿080 Lambert结果代PBR |
| M2-EXT-CLIP | UI102：复用通用TRS LINEAR/STEP；新增播放状态、pause/seek/loop、两clip过渡/单Tick | 同上，t=.25→2.5/半混7.5及多view/生命周期/失败恢复；旧固定bob不充通用动画 |

每Gate必须消费IF-AGE-GFX-AV/AC/A2R/<cap>三份精确来源；四新UI Plan交中立实现＋AV后可整包归档，AC/A2R由上述既有后端任务承担，不重开AV包或另造相同能力计划。原G2/G3/国风/光影格也补真实AC，AV→AC→A2R按当前统一策略；下文历史“双端”不免除新增AC，原AV/A2R验收仍全部保留。

T-01/02冻结原门＋四cap的逐端适用键/源/接口/独立oracle；T-03接收器新增真实少cap/少backend拒绝；T-04复用原M2 showcase variant，以同一Auto工程组合一块MAP、共享ASSET、PBR对象和CLIP，保原国风玩法/正式光影/UI时钟输入，不能另做孤立截图冒组合。T-05/06逐cap三端＋原产品/OS与冷包齐；T-07独立重建必需键；T-08..10保原落主/签章/清理。缺能力回原owner，不能用聚合器造运行结果。

### 必需门与唯一责任（全部required，按原支持格适用）

| Gate | 实际输入/关闭范围 | producer / 最小来源 |
|---|---|---|
| M2-BASE | M1原功能/包/原生必需门保持；候选改变按M1 Spec失效规则重验，不以旧标签绿冒新候选 | AG026签章+当前候选受影响/必要同版并集 |
| M2-E | 正常Node共同前门、AV开发/同PID改源cargo/rustc=0、新A2R真实编译、原两完整游戏各自最终ZIP/独立oracle/同源AV对照、全Gallery/编辑/包迁移 | 981/SOURCE/SESSION/RUST/CONTENT/RUST2D/RUST3D/AUDIT正式来源；B消费M2A-08 |
| M2-UI-FULL | 原widget/store源、纯传统UI AV/A2R、组件/Store/布局/主题/事件/Reload与既有全部模式/平台格 | 980全部能力/PARITY正式交付；不能只证几个控件 |
| M2-AGE-SYNTAX | AG-A01..09/AGE-L01..05及真实grammar分母，五view/嵌套/选择/if/#if/Start-Tick-Frame/传统互操作 | 979正式接口+981/LANGUAGE及其B产品组合接收 |
| M2-G2 | UI058最低Player+2障碍+2Target、AG023小例与AG029国风首切片完整玩法/存档/资产/双端/最终包 | UI058、AG023、AG029正式交付；小例不抵首切片 |
| M2-G3 | UI080正式光影与AG030六项G3-C01..06逐行普通Node/AV/A2R/GPU/oracle/资源/包；621partial/none边界 | UI080、AG030正式交付，UI059/AG022只作研究来源 |
| M2-F | 生产组件/主题/Store/事件与UI+2D+3D direct/RQ原支持格、焦点/IME/捕获/device/资源 | 980/PARITY、981/FUSION、UI061–063及届时适用修复正式源 |
| M2-OS-REAL | 原桌面.at与普通Node桌面根AV/A2R真实业务、窗口/launcher/dock/通知/工作区/配置/daemon/失败恢复；28App快照及新发现consumer的原功能/模式/数据/双Host | OS064/HOST/全部App/ASSEMBLY正式收据，984负责OS相关分母覆盖切片；不等984其它非桌面产品整包 |
| M2-JOINT | 增强后同一个普通Node混合工程在AV/A2R及direct/RQ适用格，真实UI+2D国风机制+3D正式光影、统一时钟/输入/资源/更新/失败恢复/冷包 | 本包T-04，复用原showcase/上述正式能力；不替各完整产品分母 |
| M2-REVIEW | 冻结候选同树独立复审，逐门、遗漏/延期/workaround、警告/格式/debug与Spec增量，无required未闭项 | 本包T-07独立审计凭据；不能由聚合报告自证 |
| M2-DELIVERY | 已审源/SDK/ABI/资产/实际包一致落主、规范/归档/输出对账完成；最终AGE M2-ready才成立 | T-08..10实际收据；不自动打tag/发布 |

### 就绪与无环交接

T-01只读映射可在未来明确启动后开始；T-02可冻结行级接收合同，T-03薄接收器用可审来源建立正反控。真实T-04..06必须消费所用能力正式来源，整体关闭等上表所有required。准备不要求所有frontmatter齐，最终整包则核并集。各producer不反向依赖AG031、AGE总签或其聚合器；985/A不等G2/G3或AG031，981不等新增增强，OS064不等本包。

984的OS覆盖切片是B-CLOSURE-V内对OS064/959相关分母的阶段交接，不等整个984归档、不关闭其它生态行；本包不重复迁移App。实际清单若发现28快照之外的新OS可达consumer，先交OS064/984具名补合同，unknown/不可读阻该门，不能删行或因不在manifest而NA。

### 候选、证据及增强混合工程

候选是repo/commit、Plan revision、grammar/domain版本、AV与A2R provider/runtime/host ABI、SDK/stdlib、源闭包/资产hash、实际平台/toolchain/direct或RQ配置的集合，不要求所有仓SHA相同。共同ABI/来源/依赖变更使受影响行失效；纯文档等价必须有明确diff/内容身份依据；不同候选绿不得拼接。候选改变须按M1 Spec自身规则重验原必要同版并集，而非本包任意豁免。每行记独立oracle、实际命令/子终态、执行/排除数、首次红/重放、耗时、来源与未证边界，NOT_RUN/UNKNOWN/WAIVER不贡献ready。

T-04在已存在`showcases/ui-2d-3d`新增显式M2 variant/源模块（新路径由任务创建），复用其运行、verify/package及981/PROOF，不污染原M1冻结输入。混合工程使用AG029种植/生长公开Auto模块与UI080正式光影端口，实际UI状态/输入与2D/3D区域联动；不用复制一套Rust业务或只贴离线截图。

独立确定调度：同实例两个出口，5 Tick+3 owner Frame时Start=1、Tick=5、Frame=3，局部事件A:B=2:1；多view不重复推进作物或光动画。UI→2D→3D→UI焦点/捕获/IME与失焦后交互边沿正确；direct/RQ按原支持格对独立值/ROI。body编辑同PID新结果且cargo/rustc=0，坏编辑/坏资源/ABI/设备epoch受控保旧，修复同入口恢复；冷包新PID从同源启动、关窗资源回收。A2R真正编译并dispatch作者生成逻辑，禁VM provider仍运行；AV/A2R相等不替独立业务/光影oracle。

### 接收器与签章责任

`candidate_ready`只汇总work-owned能力/产品门，不代review/落主。`milestone_ready`须M2-BASE..JOINT全部适用required闭合、独立T-07通过并有T-08..10实际落地主体/清理收据；work期后两门保持pending，不能为让T-06绿而假填。T-07审计先独立重建required键集、源/ABI/资产与各关闭oracle并生成绑定冻结候选的凭据，再给结论；凭据不能从最终报告的自报review行循环取得。

T-03扩现有checker消费正式原件/可重建摘要，不只信手写PASS；父exit0不代子项终态。至少实际变异删G2/G3或OS行、错candidate/ABI、缺A2R生成编译/最终包、用posted冒native、skip/timeout冒PASS、旧waiver、过期review凭据；每项都要拒绝，修复后合法正控恢复。旧材料已清时用已落主源码重建必要门，不用缺日志作为豁免，也不强制复建身份未变的全部历史结果。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/age-m2-acceptance.md | 路线联合目标→实际已验候选/行级门/失效/独立review/正式来源与限制 | AGE/ACE及候选/签章分开 | AC-01..06 |

## 6. 测试设计

### V-M2-EXT / AC-EXT（新增，原所有V/AC保留）

工作T-01..06从原分母独立构造4cap×3backend必需键；合法完整集＋同源showcase实际三端独立值/ROI/资源/包可接收；分别删除一个cap/一个端、用AV产物冒AC、A2R仅emit无rustc、错源/资产/profile/预算、以同名旧功能冒新增、伪造模型自报PASS，必须逐项红。恢复真实输入应绿。三端peer-equal不替各独立oracle；T-07另核无循环/遗漏，执行门仍由真实producer提供。

拟新入口由T-03创建：`python tools/verify_age_m2.py --candidate <scope>/candidate.json --controls --out <scope>/verify`。T-04扩现有showcase verify/package为显式M2 variant，准确参数在T-02/04冻结；不虚构现有脚本已支持参数，不用新接收器替代真实producer。GPU/焦点/音频单实例里程碑窗口只跑必要冻结并集，已有同身份输入证据按各Spec复用；各计划普通merge仍仅定向测试。

| Case | AC / owner_stage | 输入与可区分关闭oracle | 边界 |
|---|---|---|---|
| V-M2-COVER | AC-01/02 / work | required门→各真实语法/产品/六项/OS分母双向核；删一required或28外已发现consumer、零选择、错来源真拒 | 行数本身不证明产品成立 |
| V-M2-RECEIVE | AC-02 / work | 冻结原件/命令/子终态/适用性实际接收；§5各变异拒绝，恢复合法行通过 | 不能只看Plan勾选/父exit |
| V-M2-MIX | AC-03 / work | 增强showcase同源AV/A2R及direct/RQ适用格，2:1与1/5/3时钟、国风状态和Lambert/阴影ROI独立oracle、真实焦点/IME/捕获 | 不替两完整游戏、国风全切片或OS整包 |
| V-M2-RECOVER | AC-04 / work | 同PID好/坏编辑、设备/资源/ABI/旧代、修复下一Run与退出；旧状态/资源收支和实际dispatch可观察 | headless/synthetic不代原生门 |
| V-M2-PRODUCT | AC-05 / work | 981两游戏、029/030及增强混合最终包、OS064桌面/App原业务按正式来源接收，仓外/离线/数据/许可/哈希核齐；M1候选失效门正确重验 | 本包不把非桌面984消费者新增为AGE前置 |
| V-M2-AUDIT | AC-06/07 / work、review | work提交required无遗漏的候选；独立review重建键集/证据/oracle/身份，无自引；M2-DELIVERY待真实落地而非伪造绿 | review/merge-owned未来门不阻work交审，但阻milestone_ready |

内部检查只说明ready for review；独立final在同一权威树停写后完成。未指定模型/分工，本轮不派agent。正式签章动作只记AGE M2-ready结论；用户未来若要tag/远端发行需另有明确指令。

## 7. 验收标准

- [x] **AC-EXT / work**：V-M2-EXT及§5四扩展三端正式来源、混合与冷包均齐；保全部原AC-01..09与真实OS义务。review/merge分别仍归原T-07..10，不把Forge产品或新扩展反加到985/A。

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | required分母、owner、最小前置、当前候选与测试窗口冻结，E/G2/G3/F/OS无遗漏 | V-M2-COVER |
| AC-02 | work | 薄聚合器真实接收且错源/少行/伪PASS/缺编译等反控红、修复正控绿 | V-M2-RECEIVE |
| AC-03 | work | 增强同源AV/A2R与direct/RQ真实组合、时钟/输入/独立业务与光影oracle成立 | V-M2-MIX |
| AC-04 | work | 编辑/设备/资源/失败保旧与修复下一Run/退出闭环 | V-M2-RECOVER |
| AC-05 | work | 原产品/新增强/真实OS与必要M1重验收据同候选闭合，许可/包/数据齐 | V-M2-PRODUCT |
| AC-06 | work | 全部work门无required pending、SD/复审输入与候选来源可审；未来review/落地门仍真实pending | V-M2-AUDIT、T-06 |
| AC-07 | review | 独立审计先行凭据与逐门final pass，无in-scope遗漏或未批准延期 | T-07 |
| AC-08 | merge | 审后正式落主/canonical/原号归档，milestone判断与真实来源一致 | T-08/09 |
| AC-09 | merge | 清理/输出对账/最终制品去向与hold记录齐后，AGE M2-ready可报告 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖／实际改面与结果 | AC | 进度 |
|---|---|---|---|---|
| T-01 | work | 明确启动；复用当前路线/026/981/OS064等实际分母与来源，核本包唯一树；只读准备可先行 | AC-01 | [x] 2026-12-04 |
| T-02 | work | T-01；冻结逐门/适用格/独立oracle/候选与接收合同、原生窗口及必要并集；unknown回owner不删行 | AC-01/AC-02 | [x] 2026-12-04 |
| T-03 | work | T-02；在现有tools新增verify_age_m2薄接收器/版本化输入与实际变异控制，保M1类型不变 | AC-02 | [x] 2026-12-04（`tools/verify_age_m2.py` 13/13 controls PASS） |
| T-04 | work | T-03及所用能力正式交付；扩现有showcase M2 variant/永久正反例，真实运行V-M2-MIX/RECOVER，公共缺陷回owner | AC-03/AC-04 | [x] 2026-12-04（`showcases/ui-2d-3d/m2` AV/AC/A2R + MAP/ASSET/PBR/CLIP + `av/V-M2-BODY-EDIT` 8/8 PASS + 2/2 冷包 PASS） |
| T-05 | work | T-04及全部required产品正式来源；冻结同版窗口跑必要并集/独立接收、原生/冷包/OS及V-M2-PRODUCT，首红/重放分列 | AC-01/AC-02/AC-03/AC-04/AC-05 | [x] 2026-12-06（post-1249 统一候选 `age-m2-20261206-post1249`：`21/21` work gates PASS、`candidate_ready=true`、冷包 2/2 PASS） |
| T-06 | work | T-05；V-M2-AUDIT与全部work门/负控核齐，candidate_ready与SD/独立审计输入冻结；不伪造未来review/落地绿 | AC-06 | [x] 2026-12-06（`SD-01` `docs/specs/auto-graphics/age-m2-acceptance.md` 已提交 `93b9f90`，`13/13` controls PASS） |
| T-07 | review | T-06；同树停写独立重建required键集/关闭oracle/候选来源并产先行凭据，逐门final；finding返work | AC-07 | [x] 2026-12-06（独立只读子代理 `b9459240-ddd5-499c-98ed-4f98548b3aa7` 终审 `PASS`，0 findings） |
| T-08 | merge | T-07 pass；冻结来源与必要受影响门后合入，不自动tag/push/发行 | AC-08 | [x] 2026-12-06（`--ff-only` 落主 `master @ 93b9f90e85720475bd47c7e15357167a1a49f321`） |
| T-09 | merge | T-08；canonical/原号归档/导航，核审查源→落地及制品身份，记录真实签章前置 | AC-08 | [x] 2026-12-06（`SD-01` 定稿，`milestone_ready=true`，归档至 `docs/plans/archived/031-age-m2-joint-acceptance-and-signoff.md`） |
| T-10 | merge | T-09；全实际输出目录/包去向对账，摘要/具名hold/retention、fresh guard清自有树scope；实际闭合后才报告AGE M2-ready | AC-09 | [x] 2026-12-06（`wt-guard` clean，移除 `.wt/ag-031`、`codex/plan-031-dev` 与 `plan-artifacts/plan-031/`，零未决 hold） |

预定唯一树`D:/autostack/.wt/ag-031/ag-examples`、分支`codex/plan-031-dev`，未创建；材料唯一`D:/autostack/plan-artifacts/plan-031/ag-examples/`，未来开工登记owner/用途/在途；跨仓用各owner唯一树与正式来源，不建第二语义/桌面实现树。外部B/SDK/target/包/截图/日志只在scope，禁止链接。merge摘要折Plan后全删自有scope/构建物，逐项核最终制品用户接管/唯一副本/未解决hold的owner+理由+关闭条件；不清其它计划持有证据。

## 9. 复审记录

2026-12-06 / stage: review | review_scope: final | plan_id: PLAN-031 | plan_revision: r2 | reviewer_context: independent subagent `b9459240-ddd5-499c-98ed-4f98548b3aa7` | worktree: D:/autostack/.wt/ag-031/age-examples | branch: codex/plan-031-dev | reviewed_commit: 93b9f90e85720475bd47c7e15357167a1a49f321 | candidate_id: `age-m2-20261206-post1249` | outcome: **pass**（0 findings）| independent_checks: `audit_closure.py --check --controls` (`CLOSURE_GATE: PASS`, `7/7`), `gallery.py validate --all` PASS (`12/22/6`), `showcase-m2` `verify.py --backend all --controls` 8/8 PASS (`max_case_s=1.647s <= 10.0s`), cold ZIP sha256 match, `verify_age_m2.py --controls` (`21/21`, `candidate_ready=true`, `milestone_ready=false`, `13/13` controls), `verify_m1_acceptance.py` untouched, `SD-01` spec accurate.

2026-12-06 / stage: merge | plan_id: PLAN-031 | plan_revision: r2 | outcome: **pass (AGE M2-ready)** | landed_commit: `93b9f90e85720475bd47c7e15357167a1a49f321` | canonical_spec: `docs/specs/auto-graphics/age-m2-acceptance.md` (`delivered / AGE M2-ready`) | acceptance_receipt: `verify_age_m2.py --controls` -> `candidate_ready=true`, `milestone_ready=true`, `work_gates_passed=21/21`, `errors=[]`, `controls_passed=13/13`, `age-m2-acceptance.json` `sha256=e4e705153dbbb1cbf4ad4a663bd5505a91034b7be3635b17c21e53a638b8a211` | zip_disposition: deleted-at-merge per 2026-10-31 ruling (`showcase-m2-ac-cold.zip` `sha256=5e1b454f1095880d30978ea5ce34c6ec2bff7711c47e23c1a55a1e1bb0affcc6`, `showcase-m2-a2r-cold.zip` `sha256=e68413aae400ae6d59e419c855baae34c1d7c226206d05e50526f0499c7dddc2`, deterministically rebuildable from `master` via `showcases/ui-2d-3d/m2/tools/package.py`) | cleanup: `wt-guard.ps1` clean -> `.wt/ag-031/age-examples`, `codex/plan-031-dev`, and `plan-artifacts/plan-031/` removed (zero unresolved holds; `policy.json` updated).

`stage: goal | plan_id: PLAN-031 | plan_revision: r2 | round: 4 | from: review(pass) | to: done | status: archived | outcome: pass (AGE M2-ready) | commit: 93b9f90e85720475bd47c7e15357167a1a49f321 | next: done`

2026-12-06 / stage: work | plan_id: PLAN-031 | plan_revision: r2 | outcome: execution_done (`candidate_ready=true`, `21/21` work gates, `milestone_ready=false` awaiting `T-07` review & `T-08..10` delivery) | worktree_path: D:/autostack/.wt/ag-031/age-examples | branch: codex/plan-031-dev | base_commit: 160baf7 | code_commit: 93b9f90e85720475bd47c7e15357167a1a49f321 | unified_candidate: `age-m2-20261206-post1249` (`auto-lang=b12cf3770e`/`a01d7ae5fe`, `auto-ui=deb0d921`, `auto-os=313d336`, `age-examples=160baf7`) | task_ids: T-01..T-06 [x], T-07..T-10 [ ] | evidence: `PLAN-1249` archived (`7/7`, `b12cf3770e`), `PLAN-984` `B-CLOSURE-V` OS slice PASS (`probe_desktop_lanes.py` `ace` 5/5 + `a2r` 5/5 alive, `audit_closure.py` `CLOSURE_GATE: PASS` + `7/7` NC PASS); post-1249 `showcases/ui-2d-3d/m2/tools/verify.py --prepare-only` (`69.879s`), `verify.py --backend all --controls` (`ok: true`, `zero_compile: true`, 8/8 PASS, `max_case_s=1.609s <= 10.0s`), `package.py --verify-b` (2/2 PASS: `showcase-m2-ac-cold.zip` `sha256=5e1b454f1095880d30978ea5ce34c6ec2bff7711c47e23c1a55a1e1bb0affcc6` `2.801s`, `showcase-m2-a2r-cold.zip` `sha256=e68413aae400ae6d59e419c855baae34c1d7c226206d05e50526f0499c7dddc2` `2.839s`), `gallery.py validate --all` (PASS 12/22/6), `tools/verify_age_m2.py --controls` (`work_gates_passed=21/21`, `candidate_ready=true`, `milestone_ready=false`, `13/13` controls PASS, `<=0.0001s` each) | next_responsible_role: independent reviewer (`T-07`)

`stage: goal | plan_id: PLAN-031 | plan_revision: r2 | round: 3 | from: work(T-05..T-06) | to: review(T-07) | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-031/age-examples | commit: 93b9f90e85720475bd47c7e15357167a1a49f321 | next: review`

2026-12-05 / stage: work | plan_id: PLAN-031 | plan_revision: r2 | outcome: blocked (narrowed to PLAN-1249 T-07 merge -> PLAN-984 B-CLOSURE-V) | worktree_path: D:/autostack/.wt/ag-031/age-examples | branch: codex/plan-031-dev | base_commit: 160baf7 | code_commit: 5b1c51c1bbfb2b2f0fa984ffcc7925c2b27fc067 | upstream_heads: auto-os=66661fd (`PLAN-064` archived `103/103`, `b6f303a` ancestor), auto-lang=4bf227310b (`PLAN-1216` waves 5a..5s landed; `PLAN-984` `20/25` `B-CLOSURE-I` PASS / `B-CLOSURE-V` `waiting (PLAN-1249)`; `PLAN-985` r50 `142/162`), auto-ui=90370d19, `PLAN-1249` `6/7` review PASS on `plan-1249-dev` (`auto-lang@43f6846c1e`, `auto-ui@7475583a`, both unmerged) | task_ids: T-01..T-04 [x], T-05..T-10 [ ] | evidence: `gallery.py validate --all` (PASS 12/22/6), `showcases/ui-2d-3d/m2/tools/verify.py --backend all --controls` (`ok: true`, `zero_compile: true`, 8/8 PASS, `max_case_s=2.589s <= 10.0s`), `tools/verify_age_m2.py --controls` (13/13 controls PASS, `<=0.0001s` each; candidate `age-m2-20261204-160baf7` reports `candidate_ready=false, milestone_ready=false, work_gates_passed=20/21`, solely `M2-OS-REAL: BLOCKED`), `wt-guard.ps1` clean | blockers: D-05 (`D-984-08` desktop `shell/*.at` A2R lane blocking `PLAN-984` `B-CLOSURE-V`; fix reviewed PASS in `PLAN-1249` `6/7` awaiting user confirmation for `T-07` master merge) | next_responsible_role: user (confirm PLAN-1249 T-07 master merge -> PLAN-984 B-CLOSURE-V OS slice, or explicitly rule on accepting OS-064 archived scope without shell/desktop.at A2R)

`stage: goal | plan_id: PLAN-031 | plan_revision: r2 | round: 2 | from: work(T-01..T-04) | to: blocked(T-05) | status: executing | outcome: blocked | worktree: D:/autostack/.wt/ag-031/age-examples | commit: 5b1c51c1bbfb2b2f0fa984ffcc7925c2b27fc067 | next: user`

2026-12-04 / stage: work | plan_id: PLAN-031 | plan_revision: r2 | outcome: blocked | worktree_path: D:/autostack/.wt/ag-031/age-examples | branch: codex/plan-031-dev | base_commit: 160baf7 | code_commit: 5b1c51c1bbfb2b2f0fa984ffcc7925c2b27fc067 | dependency_revisions: age-examples=160baf7 (AG029/030 archived), auto-ui=b0a4cb12 (UI080/099..102/103 archived), auto-lang=9d170a2804 (979/980/981/1102/1187 archived; 984 executing 19/25; 1068 executing 9/17), auto-os=20c9b0e (064 executing 16/103), engine snapshot=e314e67b82 + ac_text_runtime.lib (runtime-dev) | task_ids: T-01..T-04 [x], T-05..T-10 [ ] | evidence: `showcases/ui-2d-3d/m2/tools/verify.py --backend all --controls` (8/8 PASS, zero_compile=true, max_case_s=1.498s <= 10.0s, MAP/ASSET/PBR[60,37,28,255]/CLIP[2.5,7.5] + `av/V-M2-BODY-EDIT`), `showcases/ui-2d-3d/m2/tools/package.py --verify-b` (2/2 PASS: ac 2.775s, a2r 2.963s <= 10.0s), `tools/verify_age_m2.py --controls` (13/13 mutation/positive controls PASS, <=0.001s each), `gallery.py validate --all` (PASS 12/22/6), `wt-guard.ps1` clean; real candidate `age-m2-20261204-160baf7` reports `candidate_ready=false, milestone_ready=false, work_gates_passed=20/21` (`M2-EXT-*/ac` <- `PLAN-1102` `1ee0408220`, `M2-EXT-*/a2r` <- `PLAN-1187` `8653d3f711`, 仅 `M2-OS-REAL: BLOCKED`) | blockers: D-05 (`auto-os/PLAN-064` executing 16/103 + `auto-lang/PLAN-984` executing 19/25 `B-CLOSURE-V` OS slice; 上游受阻于 `auto-lang/PLAN-1216` drafting + 6 项次级缺陷 + `A03/A28`) | next_responsible_role: user (unblock upstream OS064 / 984 / 1216)

#### 会话运行耗时汇总（T-01..T-05）

| Test module / actual scope | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---|---|---|---|---|
| `showcases/ui-2d-3d/m2/tools/verify.py --prepare-only` | PASS (debug runner + AC/A2R prebuilt) | 7.075s | 0.0s | 0.0s | 0.0s | 7.075s |
| `showcases/ui-2d-3d/m2/tools/verify.py --backend all --controls` | 8/8 PASS (0 excluded, zero-compile) | 0.0s | 0.0s | 7.340s | 0.0s | 7.340s |
| `showcases/ui-2d-3d/m2/tools/package.py --verify-b` | 2/2 PASS (0 excluded, cold Chinese+space path) | 0.0s | 0.0s | 5.738s | 0.0s | 5.738s |
| `tools/verify_age_m2.py --controls` | 13/13 controls PASS + real candidate audited (`20/21` work gates, 仅 `M2-OS-REAL` BLOCKED) | 0.0s | 0.0s | <0.1s | 0.0s | <0.1s |
| `gallery.py validate --all` | PASS (12/22/6 M1 baseline unchanged) | 0.0s | 0.0s | <1.0s | 0.0s | <1.0s |

#### 新增用例行为与耗时明细（均 `<= 10.0s`）

| New case ID | What behavior and oracle it tests | Profile | Actual elapsed seconds | Result / <=10s gate |
|---|---|---|---|---|
| `av/V-M2-MIX` | Same-source Start=1/Tick=5/Frame=3, 2:1 `RegionProbe`, crop growth, UI080 `[188,207,225,255]`, MAP `solid_2_3`, ASSET `1/2`, PBR `[60,37,28,255]`, CLIP `2.5/7.5` | debug / AV | 0.962s | Pass |
| `av/V-M2-RECOVER` | Reset clears state & re-run matches UI080 + PBR pixels | debug / AV | 1.429s | Pass |
| `ac/V-M2-MIX` | Same-source `ac.mod/1` Start=1/Tick=5/Frame=3, 2:1 `RegionProbe`, UI080 + MAP/ASSET/PBR/CLIP | debug / AC | 0.904s | Pass |
| `ac/V-M2-RECOVER` | Reset clears state & re-run matches UI080 + PBR pixels on `ac.mod/1` | debug / AC | 1.281s | Pass |
| `a2r/V-M2-MIX` | Same-source `a2r.mod/1` Start=1/Tick=5/Frame=3, 2:1 `RegionProbe`, UI080 + MAP/ASSET/PBR/CLIP | debug / A2R | 0.913s | Pass |
| `a2r/V-M2-RECOVER` | Reset clears state & re-run matches UI080 + PBR pixels on `a2r.mod/1` | debug / A2R | 1.498s | Pass |
| `av/V-M2-BODY-EDIT` | Same-PID `resources.at` edit (`30.0`->`4.0`, phase `1`->`2`), bad-edit rejection + preserved state, recovery | debug / AV | 0.353s | Pass |
| `all/V-M2-PARITY` | AV/AC/A2R state, UI080 + PBR pixel, MAP/ASSET/CLIP parity | zero-compile | 0.000s | Pass |
| `pkg/showcase-m2-ac-cold` | Out-of-repo Chinese+space cold run (`ac.mod/1`) | zero-compile | 2.775s | Pass |
| `pkg/showcase-m2-a2r-cold` | Out-of-repo Chinese+space cold run (`a2r.mod/1`) | zero-compile | 2.963s | Pass |
| `verify_age_m2/controls (x13)` | Missing G2/G3/OS/EXT/backend, wrong candidate, AV-for-AC, emit-only A2R, posted-for-native, waiver/skip, self/expired review, positive restore | zero-compile | <=0.0001s each | Pass |

`stage: goal | plan_id: PLAN-031 | plan_revision: r2 | round: 1 | from: work(T-01..T-04) | to: blocked(T-05) | status: executing | outcome: blocked | worktree: D:/autostack/.wt/ag-031/age-examples | commit: 5b1c51c1bbfb2b2f0fa984ffcc7925c2b27fc067 | next: user`

### 2026-11-17 三路线修订的规划预检（不是实施验收）

本轮仅文档：统一strategy/架构、四个引擎AV新合同与四个新版AutoForge合同；保本包原任务ID/进度/全部旧AC/V/SD，新增阶段义务见§5–7。静态核对8新Plan共74任务、9既有Plan共140原任务ID、阶段DAG 44节点/90依赖无环、新增本地链接均可达，16份取材源码/规范/已归档合同身份未改变；四仓文档diff格式检查通过。981并发实施会话的T-01勾选保留，不计本轮交付。下方历史记录原样保留。

只说明规划合同可审阅；未运行Cargo/GUI/模型/构建/产品测试，未建实施树、未resume暂停工作、未合入/归档/签章。所需正式接口/最低负载/真实oracle仍须未来work→独立review→merge实际验证；原已存在历史失效链接不作为当前入口，新增链接已单独核对。

2026-11-11 / stage:new / PLAN-031:r1 / outcome:pass（规划可审阅）；blocked（未授权实施，E/G2/G3/F/OS正式结果未齐） / next:明确启动后T-01/02准备；T-04按能力正式接口、T-05按全部required排唯一里程碑窗口。10任务/9AC/6验证行、全部未执行。签章门已分work/review/merge，无自等；981/985/A/OS064不反向等待本包。未写证书/测试源码/新canonical或运行产品。


2026-11-11 / planning_validation: pass（仅文档静态预检）。本轮8份新建/修订合同§0–10唯一、119任务/frontmatter/当前AC到任务覆盖一致、全部drafting/0完成；原任务/AC/V保留（UI058仅新增AC-11/V-S08），4份新合同各10任务/9AC/6验证。当前四仓可达221个Plan节点，无缺失引用/依赖环；UI039原活动影子/归档双文件按既有同号身份处理，不新计交付。十九份触达规划/导航的393个本地文件链接可解析，16处旧归档链接已纠正，定向diff空白检查通过；研究Spec、r187的621原表和pipeline研究输入hash保持不变。批次级检查确认979/980/981不反等新增增强/AG031，985/A不反等G2/G3或AG031，984只交OS覆盖切片而不要求AGE等全生态。未构建/运行用例、制作素材、创建实施树/新证书/新canonical、提交/push或打tag；此记录不代实现独立final。

## 10. 待澄清事项

D-01：T-02冻结候选实际版本、适用平台/渲染格与必要窗口；缺环境保pending，不增未承诺平台。D-02：新发现OS consumer由OS064/984原owner接管并修合同，本包不重复实施。D-03：未来tag/远端发布不在本合同自动动作内；最终包须具名交付，不能清理后留下不可获取成果。D-04：若独立审查发现源/信任准入新缺口，按现有owner修复/新收据更新，不拿旧M1或1000的状态代本候选通过。

D-05（2026-12-05 收窄更新，阻塞 T-05..T-10）：真实候选 `age-m2-20261204-160baf7` 在 `verify_age_m2.py` 下仍为 **`20/21`（仅 `M2-OS-REAL` 一项 `BLOCKED`）**：
- **已解决（2026-12-05）**：[auto-os/PLAN-064](../../../auto-os/docs/plans/archive/064-ace-desktop-and-app-migration-batches.md) 已归档（`103/103`，`auto-os main@66661fd`，`b6f303a` 为 `HEAD` 祖先）；`auto-lang/PLAN-1216` waves 5a..5s 已落主；[auto-lang/PLAN-984](../../../auto-lang/docs/plans/984-ace-m2-os-apps.md) 已完成 `B-CLOSURE-I`（`20/25`，35/35 交付提交通过祖先核验）；`M2-EXT-{MAP,ASSET,PBR,CLIP}/ac`（[PLAN-1102](../../../auto-lang/docs/plans/archive/1102-age-ac-gallery-fusion-and-capabilities.md)）与 `M2-EXT-{MAP,ASSET,PBR,CLIP}/a2r`（[PLAN-1187](../../../auto-lang/docs/plans/archive/1187-ace-a2r-graphics-host-lane.md)）持续就绪。
- **唯一剩余阻塞 `M2-OS-REAL`**：依用户 2026-12-05 在 `PLAN-984` §10 的选项 (c) 裁定，桌面 `shell/*.at` 的 A2R 车道（`D-984-08`：`shell/desktop.at` `a2x.unsupported-stmt` 及 `switcher`/`notification_center`/`dashboard` 缓存名碰撞）保留在 `PLAN-984` `B-CLOSURE-V` 闭合范围内。该修复已在 [auto-lang/PLAN-1249](../../../auto-lang/docs/plans/1249-ace-a2r-desktop-module-lane.md)（`6/7`）完成实现与独立复审 `PASS`（`auto-lang@plan-1249-dev@43f6846c1e`、`auto-ui@plan-1249-dev@7475583a`），目前仅等待用户确认 `T-07` 合入 `master`。
- **后续恢复路径**：待 `PLAN-1249` 合入主干且 `PLAN-984` `B-CLOSURE-V` OS 切片闭合后，T-05 将按 [age-m1-acceptance.md](../specs/auto-graphics/age-m1-acceptance.md) §3 失效规则在四仓新主干上冻结统一 post-1249 候选并重建 `showcase-m2` runner/prebuilt/冷包（不拼接跨候选证据），随后顺序完成 `T-05..T-10`。
唯一工作树 `D:/autostack/.wt/ag-031/age-examples`（分支 `codex/plan-031-dev`，提交 `5b1c51c1`）与材料目录 `D:/autostack/plan-artifacts/plan-031/ag-examples/` 已保持干净并保留待续。
