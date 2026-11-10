---
plan_id: PLAN-026
status: archived
feature_name: AGE M1双DPI原生债务与最终签章收口
author: [Codex]
created_at: 2026-11-08
updated_at: 2026-11-10
plan_revision: 1
current_step: 11
total_steps: 11
depends_on: [auto-ui/PLAN-071, ag-examples/PLAN-025, ag-examples/PLAN-027]
supersedes_spec_components: [docs/specs/auto-graphics/age-m1-acceptance.md, docs/specs/auto-graphics/age-m1-obligations.md, docs/specs/auto-graphics/mixed-ui-2d-3d-application.md]
new_spec_components: [docs/specs/auto-graphics/age-m1-native-debt-closure.md]
touched_goals: [GOAL-008]
---

# PLAN-026：AGE M1双DPI原生债务与最终签章收口

## 0. 变更摘要

关闭DEBT-001的两个真实DPI档、应用级clip与N1–N6逐项人工语义，消费AG027已闭DEBT-002收据，在一个最终候选上形成严格M1-ready证据链。原AG025不重开；其带waiver的ready=True不作为本Plan最终通过。

## 1. 目标

- 本机先准备永久DPI配方、证据接收器/负控、候选与来源合同，不等待设备才能规划/编写工具。
- 外部取得同一实际应用在两个真实OS scale下的事件/布局/像素/状态证据；应用clip消费UI071正式oracle并在适用真实scale上核验，N1..N6都有独立前后值和逐项观察。
- 最终结合AG027正式交付、原候选门与独立review，实际关闭两债务后才签AGE M1-ready；不自动tag/发布/更名。

非目标：重新实现两游戏/Gallery/编辑器/065/066、改预算/引擎或ACE、用模拟DPI或豁免缩分母、把演示程序分发作为本债务验收新增门。

## 2. 架构方案

AG026拥有双DPI接收/checker、两债务统一结果及当前Spec/债务状态；UI071拥有观测接口/应用clip，AG027拥有OS编辑阶段，用户/设备owner提供能切换两个实际scale的环境。前期与AG027并行；只在T06最终集成时等待AG027实际交付，AG027不等本Plan。frontmatter为整包依赖并集，非T01阻塞条件。

拟唯一树`D:/autostack/.wt/ag-026/ag-examples`，分支`codex/plan-026-dev`；材料唯一`D:/autostack/plan-artifacts/plan-026/ag-examples/`。外部测试机的持久临时材料也只能用该任务明确的同一逻辑scope映射，并登记机器/真实绝对路径，禁止散落盘符或第二未登记副本；merge逐路径回收/对账。跨仓产品只消费正式交付。

## 3. 技术栈

已核`showcases/ui-2d-3d/tools/{run,verify,package}.py`、`tools/verify_m1_acceptance.py`、`tools/verify_m2_release.py`、`docs/plans/debts.md`、`age-m1-acceptance.md`、showcase生成物与`engine-locks/auto-ui-054.json`。当前公开run.py只传ui/world，不暴露manual参数；真实手工记录器在引擎`mixed_regions_window --manual --ui <ui.json> --world <world.at> --report <scope>`，未来经UI071收据重核准确命令。T02需提供持久内容侧配方/封装，不引用已删除plan025临时脚本。

## 4. 需求分析与背景调查

用户2026-11-08明确要求把DEBT-001/002正式拆成计划，明确本机可先做、外部条件、验收和顺序，避免重复已完成工作，先规划不实施。此次仅编写合同/导航/债务承接指针；没有实现、构建、GPU/OS输入、修改显示设置、设备采购、远端发布、tag或创建agent/worktree授权。未来启动沿届时明确指令；2026-11-07对AG025的定向人工/自动化授权不自动扩为本后继全局许可。

AG HEAD `5384f7bde4908c2803e51c64ba545cf15768a034`；无Spec overview，直接读实际m1 acceptance/obligations/mixed应用与debts。AG025已交ac5f516，候选engine5a53b789/lang30b396d72/SDK681，原两游戏/22入口/12包/87manifest/50进程等非原生门已有证据；人工报告只有scale=2.0与事件数，auto_pass=false，不能认领逐项语义或双scale已证。用户已明确远程虚拟显示无法切DPI，当前无第二档，不要求agent在本机会话反复尝试不可用设置。

输入SHA256：verify_m1_acceptance.py=`e831530b582aa8d47361e8a75284d927c5487a4d8210326cf3c8e64d669bb551`；debts.md=`95001805f898d6e4cf3b439efd6bdd7f2df34c3dbf627678f9ab27c8f5f5c3da`；age-m1-acceptance.md=`d0abc6c23a2acefc47077322d593816f05e5cd0e098b81c7b0642da76e27c403`。Spec尚写H-03独立final未做/candidate，为旧快照，实际AG025 final/落主已完成；未来SD纠正为绑定的真实收据，不倒签历史。

## 5. 详细设计

T01/02本机可先：列原N1..N6、clip、DPI、OS编辑门和旧证据的唯一映射；两游戏玩法/资源/包能力不重做。建立拟永久`checks/m1-native/dpi-recipe.md`和`tools/verify_age_m1_dpi_native.py`（T02实现），规定真实scale来源、机器/平台、run/window实例、候选C/内容/工具SHA、操作前后值、布局bounds、合成ROI、人工逐项观察/操作者、原事件轨迹与文件内容hash。项目源码/生成物/二进制身份不得由报告自报即可信，接收器须计算实际文件hash并追到消费进程。

T03消费UI071正式交付，与AG027冻结共同候选C。优先保持原engine/lang/SDK；若记录支持改变任何候选身份，则按现行age-m1-acceptance §3完整失效规则，由T06一次里程碑窗口重测原必要同版并集（22入口、两游戏、showcase、12包及原基线/manifest），不是重做功能，也不每个小任务重复全量。不能仅凭源码diff小跳过明确失效门。无身份变化的原证据须逐输入/配置/原门适用性证明再复用，原已删scope不要求复活；需要新实测时重新按本scope物化。

T04外部前置必须同时满足：可实际切换两个不同OS scale的显示环境（不限恰125%/200%，以OS/winit真实读数为准），同一平台与受支持GPU/工具链、能操作和逐项留证的会话、明确人工/定向自动化范围。只提供环境参数/设备照片不够。必须在同机同一实际应用窗口经历一次真实scale变更，记录变更前后OS/winit实际读数、窗口尺寸、布局与命中更新；仅分别重启两次应用只能证明两档静态支持，不能关闭原“真实DPI切换”义务。记录器可读实际ScaleFactorChanged事件或经平台确认的等价真实变化，不接受仅改报告数值。显示设置由环境owner操作，本Plan不推断授权全局更改。无条件则T04/05等待，不能结题或自动再转债。

T05在两个真实scale各验：Tab/Enter每次恰一次，外侧点击不变，失焦后旧焦点Enter不激活，离窗取消在途按下，resize重读布局命中新位置，UI/2D/3D相应计数/像素保持；实际scale变更后的同类命中/clip一致。N1..N6逐项前后值+人观察，不以事件数阈值/注释长度或auto_pass字段代结论。UI071单档ROI结果仅支撑oracle机制，不能填第二真实档PASS。比例模拟/posted/离屏可作控制但通道不可升级。

T06仅在AG027正式交付后，将其同候选C的20/34证据、双scale和clip合并，再按C身份触发原必要并集。T07增量修订现有verify_m1_acceptance，设计版本化strict输出（新schema拟`ag-examples.m1-acceptance/2`，旧/1保历史语义）：分别表达`delivery_ready`、`milestone_ready`、`waived_debts`及每债务实际关闭状态；strict里程碑模式不得因旧waiver/comment marker把OPEN债务置PASS。新参数拟`--strict-milestone --dpi-native <report> --editor-native <report>`，由T07建立，不声称当前可用。只新增与两债务相关的证据接入/负控，不复制原结构/manifest系统。两债务未闭、错误工程/候选、缺一真实scale、缺clip、缺任一OS phase、伪模式/旧报告/吞timeout必须拒；确实修复的输入可过。

T08形成SD/严格M1-ready候选、当前debts关闭候选和AG025真实final来源纠正，明确与演示可玩性差额分别记载；未来review/merge完才认领最终M1。AG026/027只更新各自负责债务段落，debts.md与导航公共文件串行按正式SHA交接；保2026-11-07历史裁定，不改成从未存在豁免。未闭required不能final pass。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/auto-graphics/age-m1-acceptance.md | 带债务交付/旧H03快照→实际双债关闭、严格M1结论、历史交付与签章分离 | 防ready=True误读 | AC-01..05 |
| SD-02 | modify | docs/specs/auto-graphics/age-m1-obligations.md | H-01/H-07仍OPEN→逐原义务同候选真实关闭 | 分母守恒 | AC-03/04/05 |
| SD-03 | modify | docs/specs/auto-graphics/mixed-ui-2d-3d-application.md | 单档posted/计数→原生逐项语义、双真实DPI与clip实证 | 当前能力实证 | AC-02/03 |
| SD-04 | add | docs/specs/auto-graphics/age-m1-native-debt-closure.md | 无最终原生闭环→环境、原门/证据绑定、反控、关闭与未证边界 | 可复核签章 | AC-03..05 |

## 6. 测试设计

均未执行。T02新增checker后可跑`python tools/verify_age_m1_dpi_native.py --controls --report <scope report> --out <scope checked>`（拟新）；T07建立strict入口后运行`python tools/verify_m1_acceptance.py --candidate <scope candidate.json> --out <scope strict> --strict-milestone --dpi-native <report> --editor-native <report> --self-test`（新增参数未实现）；原manifest/showcase verify与AG025摘要中的同版命令在T03/06核真实参数和安全输出，不能用旧script名字充已执行。

| V | work任务 | 输入与区分性oracle | AC/边界 |
|---|---|---|---|
| V-01 | T01/02 | 每原N项/两债务有具体已有/拟建入口与建立任务；只synthetic/单scale明确不闭外部门 | AC-01 |
| V-02 | T03/05 | C身份绑定真实winit/OS两档、UI/2D/3D前后值/ROI及N1..N6逐项实证，错bounds/事件数够但行为错仍失败 | AC-02/03；需要外部环境 |
| V-03 | T06 | AG027同候选20/34真实收据＋原同版门符合身份失效规则；旧候选收据/改名报告拒绝 | AC-04 |
| V-04 | T07 | 真实证据副本缺scale/clip/phase/语义/工具文件/hash/来源、只waiver、假native、子进程失败timeout逐类红；修复后真绿 | AC-04/05；父exit0不足 |
| V-05 | T08 | 两债务真闭、严格milestone_ready=true、独立review交接齐；保历史与演示边界，不自动tag | AC-05 |

### 执行与证据规则

未来实现/构建/验证仅在本Plan唯一专用树，主检出只作Plan簿记。独立review在同树、独立上下文且实现停写后进行；finding回同树work，复核绑定revision/提交，不以自检代final。review/merge未来任务不阻work交审；本合同work-owned必需项未闭则不得execution_done。设备/输入条件不足保留未执行与具名等待，不变NA、不把手工记录器auto_pass=false改成成功。GPU/音频/焦点/性能窗口单实例错峰，按真实触面跑命名target/case/反控；全量AGE只在必要里程碑同版窗口执行，不作每次merge门。首次红、环境原因、重放绿分别记录，零选择/子进程失败/timeout不算PASS。

所有临时探针、源码副本、target、包、外部消费根、截图、录制、原始轨迹均在本Plan scope，开工即登记repo/owner/用途/路径/在途。永久fixture/checker/schema与操作说明入产品相应目录；不把临时材料放项目目录或attachments，不写legacy specs.json/派生索引。merge将命令/退出码/关键值/源与工件hash/覆盖边界/失败及关闭事实折入Plan，再逐命令对账所有输出根（含外盘）并删除本仓自有scope与构建物；仅具名owner+理由+关闭条件hold保留，不能删同号其他仓目录。禁止junction/symlink；清树须以`C:/Program Files/Git/bin/bash.exe D:/autostack/wt-guard.sh <本树>`fresh clean（避开WSL bash误报），随后核树/分支/组/输出均实际清理。未知归属fail-closed；不收编/清理共享主检出他人WIP。


## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 本机配方/checker/候选与原义务映射齐，旧临时文件不是唯一入口 | V-01 |
| AC-02 | work | 接收UI071真实应用clip与无干扰取证接口，绑定实际工程/工具 | V-02 |
| AC-03 | work | 两真实scale与N1..N6逐项原生语义/clip闭合，DEBT-001有实际关闭证据 | V-02 |
| AC-04 | work | AG027已交并与C一致；原必要门按真实身份复用或一次同版重验；全类实际负控灵敏 | V-03/04 |
| AC-05 | work | strict里程碑判据不接受旧waiver顶替，两债务无required pending，SD/来源与签章候选可交独立复审 | V-04/05 |
| AC-06 | review | 同树独立final逐AC/SD/输入与实际反控复核pass，遗漏延期workaround/健康检查齐，绑定r1与SHA | T09 |
| AC-07 | merge | 冻结门后落主，canonical/两债务关闭/同号归档准确；最终M1-ready还须AC-08实际收尾，不自动tag发布 | T10 |
| AC-08 | merge | 全输出对账/摘要、fresh guard/树分支scope清理与登记实际完成 | T11 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 结果/写面 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 后续启动；025已交；不等071/027 | 登记唯一树scope，核两债务/原N项/已有收据与来源，列候选变化影响 | AC-01 | [x] 树`D:/autostack/.wt/ag-026/ag-examples`(branch codex/plan-026-dev, base 3ba4c27)+scope`plan-artifacts/plan-026/ag-examples/`登记；输入SHA审计：verify_m1_acceptance.py=e831530b✓、age-m1-acceptance.md=d0abc6c2✓与§4一致，debts.md现=7f968d24（AG027落主更新DEBT-002指针，≠规划快照95001805，差异已解释）；原门映射入`checks/m1-native/dpi-recipe.md`§1 |
| T-02 | work | T01；本机可先 | 持久DPI配方/收证checker与合成反控，接口未交只准备 | AC-01 | [x] `checks/m1-native/dpi-recipe.md`+`tools/verify_age_m1_dpi_native.py`（--bundle/--controls；实测runner二进制/fixture副本/ROI截图hash）；controls 20行PASS（valid绿+19变异类逐类拒，exit 0），报告`plan-artifacts/plan-026/ag-examples/controls/controls-report.json` |
| T-03 | work | T02；UI071实交付 | 冻结与027共用候选C/字段/工具、clip oracle与真实命令；不要求027先完 | AC-02 | [x] 候选C冻结（recipe §3）：engine=auto-ui 4ebc51ce（UI071 a20fa04d祖先已验；≠AG025记录5a53b789→按acceptance§3失效规则由T06一次同版窗口重测原必要并集）、auto-lang 30b396d72、SDK681、fixture冻结值9388f6e7/9c18df00、离屏clip oracle命令与UI071§4真实命令接面；AG027收据依赖同4ebc51ce，共用已核；UI071已交付a20fa04d（9/9） |
| T-04 | work | T03；外部双scale和真实输入会话可用 | 核实际环境/输入授权/操作者/记录方案，真实scale资格，不改全局设置 | AC-03 | [x] 真实scale资格实测通过（2026-11-10）：用户接入MateView物理显示器并授权自动切档；注册表路径（LogPixels/Win8DpiScaling）实测无效（per-monitor V2需注销），**UIA操作系统设置管线切档成功**（125%⇄200%⇄250%多轮，winit探针实测1.25/2.0精确符合 logical×scale）；环境/授权/操作者/记录方案齐（runbook+launcher+截图辅助）；候选C runner sha以会话实测1d0bad67为准（cargo test重建bin，报告自绑一致） |
| T-05 | work | T04；原生窗口独占 | 两档实际输入、布局/clip和N1..N6逐项语义；外部不具备则等待 | AC-03 | [x] 双档原生会话执行完毕（2026-11-10，全自动SendInput+UIA切档，用户在场授权/观察）：**N1/N2/N3/N5/N6 全PASS**（N1 toggle激活恰一次p1隐藏；N2 oob零变化；N3失焦Enter不重放；N5 resize后新位置命中0→1；N6跨档1→2+oob不变，逻辑布局跨档不变性<0.4px实测）；**N4=具名发现F-N4-01**（strip区域内按下+离窗释放仍派发StripHit+100：区域交互按下载派发，winit捕获期CursorLeft被抑制致cancel_all不可达；dry-run-1与gauge按针位移双证据）→ 路由auto-ui；bundle=manifest/clip-oracle/observations/clip/报告+21行负控PASS+接收器157绿/2红(恰N4发现)；**2026-11-10 N4重判完成（消费UI076交付8b4ff336，SD-01/SD-02 codified语义）**：接收器增append-only重判门（`rejudgment.json`：原fail结论逐字保留+codified文本逐字绑定+PLAN076交付40hex+候选runner sha绑定+观察人一致+coverage_boundary具名；controls 25行=valid+23负控（含tampered/spoof-pass/wrong-text 3新类）+rejudgment-accept正控），重判依据=会话cp8-12原生canonical对照（strip按下即派发+离窗不撤回）+引擎回归m1_n4_empty_press双路径绿（交互代码4ebc51ce..8b4ff336 diff审计零变化）+UI076原生验证会话；bundle重跑**168检查全绿**（controls4 25行PASS，接收器ed71cba），N4=pass（coverage_boundary：空白区路径未在候选C runner上原生复现，由交付引擎回归+UI076原生会话覆盖）；DEBT-001证据链闭合，关单文字落T-08 |
| T-06 | work | T05；AG027正式交付 | 对齐20/34与C；按身份规则复用或安排一次最终同版必要并集 | AC-04 | [x] 2026-11-10 同版并集一次窗口完成（commit 7a52079，全部候选C=4ebc51ce）：**重钉**13活锁+5工具常量（gen=node2d-lower 495d8f8e、runner=authoring b237fb84——活锁runner身份即authoring二进制（单文件报告），driver二进制为窗口形报告不属pin、首电池3项3D红即此因，已修；window=mixed_regions 1d0bad67与DPI bundle一致、resource_meta fe13c3a5、canonical spec 0fc74890；Cargo.lock blob ids两候选相同无需改）；**22入口**10/10 oracle脚本绿+收据重签+gallery validate 12/22/47 PASS+g12b六套件(audio_pcm/audio_cpu/hud_cpu/engine_lifecycle/hud_gpu/package_ab)+controls绿+g04教程full绿；**12包门**全绿（node2d_basic/node3d_basics/node3d_motion/g04/g05/g09/g10+g10a+g10b(聚合器--only g10)/g11n2d/g11n3d/g12(package_ab)）；**两游戏**game2d/game3d identity+冷再生+静态负控+6变异全绿；**showcase M2-10** 8契约+真窗posted探针+交付入口绿；**manifest 87 checks PASS**（与AG025同分母）；**基线**5场景×10进程PASS（off/on交替、identity/像素稳定、资源趋势无增长；raw=plan-artifacts t06/baseline/）；**寿命**1/1+7/7+21/21绿（候选树实测）。具名边界：聚合器g05腿与legacy g01-g08 exact-binary legs需冻结021/861/plan875历史二进制（盘上无）=D-03/H-05/H-08既有具名边界，各单独门以named-gap记录且对应实门全绿；AG027 20/34对齐=C同源4ebc51ce（T03已核），其实际执行仍OPEN见T-08 |
| T-07 | work | T06 | 原验收器增strict版本、双债结构化接收与实际正负控；保旧delivery语义 | AC-04/05 | [x] 2026-11-10 `verify_m1_acceptance.py`增`--strict-milestone --dpi-native <report> --editor-native <report>`输出schema `ag-examples.m1-acceptance/2`：delivery_ready/milestone_ready分离、每债务独立closure状态；DEBT-001=接收器当场重跑verify_age_m1_dpi_native（候选engine+window双绑定）；DEBT-002=editor checker当场重跑（候选engine+runner双绑定）；旧waiver marker仅记waived_debts**永不**贡献milestone_ready；旧/1语义与ready输出不变（13变异self-test不回退），新增milestone self-test 4变异（合成报告闭债/他候选editor bundle/缺报告具名pending/waiver顶替）全拒；修复/025遗留默认out路径（改临时目录） |
| T-08 | work | T07全必需闭 | SD/债务关闭/严格签章候选与摘要，无work-owned未闭项才交审 | AC-05 | [x] 2026-11-10 完成（89cbb90+ea8347e→**3b389fe**→修复**1e0d752**）：debts.md **DEBT-001=CLOSED**（关闭证据链+waiver marker降格为历史裁定记录，DEBT-002不据此豁免）+**DEBT-002=CLOSED**（GAP-AG027-01已解=r3键盘路由根因broker console flash清空keyboard_target→VK注入直达winit；G04原生双会话2D矩阵18/18+3D矩阵7/7，bundle=`plan-artifacts/plan-026/ag-examples/g04-native-session-v3`完整装配obs/trace/manifest/evidence/reopen；editor checker bundle **PASS 350 checks**+controls 23行变异全拒）；**SD-01**=acceptance spec候选C身份§1+§2原生门行改strict入口+§4边界（H-01/H-07均闭）+§5结论规则（waiver不构成关闭）；**SD-02**=obligations重钉摘要（H-07闭/H-01闭）；**SD-03**=mixed-ui新§7原生双DPI与逐项语义实证；**SD-04**=新建age-m1-native-debt-closure.md（§3 DEBT-002=CLOSED）。**T-08收口修正**=①验收器baseline钉显式化（candidate-c.json新增`baseline_runner_sha256`=1530fe55…（m2-baseline实测），baseline_problems改比该钉而非authoring钉）②editor bundle manifest engine_commit补全40hex（4ebc51cefa…，同一commit身份）③/1 native sidecar物化（scale-run/provenance.json实测sha+observations.md逐项含N4重判）。**独立final复审（T-09轮1）needs_fix→修复完成**：F-AG026-01三份spec级联同步（H-01/DEBT-002→已闭，1e0d752）；F-AG026-02 editor manifest auto_lang槽修正（495d8f8e=generator短哈希错标→真钉30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4）。**strict里程碑端到端全绿**（t08-strict+t08-strict-r2，exit 0）：gallery 12/22 PASS+manifest 87 checks+showcase identity/de-slot+50进程baseline+native门scales=[2.0,2.5]；**milestone_ready=true delivery_ready=true pending=[]**，DEBT-001/002均closed（验收器当场重跑dpi-native-rerun/editor-native-rerun全绿）；自检13+4变异全拒无回归。AC-05满足→交审T-09复核 |
| T-09 | review | T01..08实质完成 | 同树独立final，finding回work，不能以旧025 final抵本轮 | AC-06 | [x] 2026-11-10 独立final复审完成（两轮）：**轮1（3b389fe）=needs_fix**，独立子代理上下文核验 AC-01..05 全 pass（含端到端重放 EXIT=0、输出与 t08-strict 字节一致、self-test 13+4 变异全拒），发现 F-AG026-01（SD-01/02/04 未级联 DEBT-002/H-01 已闭）与 F-AG026-02（editor manifest auto_lang 槽错标 generator 短哈希）→ work 修复（1e0d752 仅三份 spec + manifest 字段修正 30b396d7…，重验 350 checks+strict 重跑全绿）；**轮2（1e0d752）=pass**：两 finding 闭合、无新红项、strict 重跑 EXIT=0 milestone_ready=true；AC-06 逐项复核（T-01..08 证据链、SD 增量、双债关闭、负控灵敏、D01 一致性）全绿，绑定 r1+1e0d752 |
| T-10 | merge | T09 pass | 冻结门/来源落主、canonical/债务与导航/归档；清理完成后才报告最终M1-ready | AC-07 | [x] 2026-11-10 落主完成（master **9264fac**，ff-only 无合并提交，65 文件 3588+/488-）：rebase 映射 1e0d752→9264fac、3b389fe→1ceb5df、17db4d6→2cd7def、1c8e34c→8d2f809 等 16 提交，range-diff 15/16 全等+第13仅吸收主检出 D01 文档编辑（代码/spec/debts 内容与复审基线一致）；canonical=SD-01 age-m1-acceptance.md 1fd61db5…、SD-02 age-m1-obligations.md 1f13073c…、SD-03 mixed-ui f8235cdf…、SD-04 age-m1-native-debt-closure.md 9363f656…、debts.md 360f4c95…；主检出 landing smoke（strict 里程碑重跑）**EXIT=0 milestone_ready=true 双债 closed**；主检出 WIP 处置=broker 滞留改动经用户裁定丢弃（与分支同字节）、plan-023 修订/.zcode/scene.agscene 他人 WIP 未动 |
| T-11 | merge | T10 | 全部实际输出对账/折摘要/guard/清理/登记，含外部机器scope | AC-08 | [x] 2026-11-10 清理完成：worktree `.wt/ag-026/ag-examples` wt-guard clean 后移除、分支 codex/plan-026-dev 删除（master 仅剩主检出，无并发写入）；plan-artifacts/plan-026 按 delete-at-merge 裁定大部删除（~87GB t06 构建目录/探针/日志/脚本，摘要已折入本计划 §8/§9），**具名 hold 保留债务关闭证据**（session-bundle、g04-native-session-v3、t08-strict(+r2)、landing-smoke(+r2)、controls*4、bundle-checked-r7.json、t06/candidate-c.json+t06/baseline——strict 验收器重跑与规范引用所必需；t06/baseline 因清理脚本误删于 2026-11-10 重跑再生：50 进程 PASS、runner 1530fe55、strict 再验证 EXIT=0，记录于 round 15）；候选 C 依赖树 `.wt/ag-026/{auto-ui,auto-lang}` 保留（window 1d0bad67/authoring b237fb84/m2-baseline 1530fe55）；registry 已刷新（具名 hold+owner+closure）；主检出 landing smoke 全绿（EXIT=0，双债 closed）；生产面=无运行服务，验收工具链落主即可用（依赖候选二进制 hold 保留）；最终 M1-ready 按 AC-08 待用户显式签章/tag，不自动 |

## 9. 复审记录

2026-11-10 / stage:merge | plan_id: PLAN-026 | plan_revision: r1 | round: 15 | outcome: pass(cleaned) | completion_kind: delivered | worktree: D:/autostack/.wt/ag-026/ag-examples（wt-guard clean 后移除） | branch: codex/plan-026-dev（已删除，was 9264fac） | delivery_commit: 9264fac | archive: docs/plans/archived/026-age-m1-dpi-native-debt-and-final-closure.md（a008be1） | cleanup: plan-artifacts/plan-026 大部删除（~87GB），**具名 hold 保留**=债务关闭证据（session-bundle/g04-native-session-v3/t08-strict(+r2)/landing-smoke(+r2)/controls*4/bundle-checked-r7.json/t06/candidate-c.json+t06/baseline）+候选 C 依赖树 .wt/ag-026/{auto-ui,auto-lang}（registry 已登记 owner=ag-examples maintainers、closure=持久归档或后继重建）；**t06 误删恢复**：清理脚本保留清单匹配失误致 t06 整体删除（含 candidate-c.json 与 baseline.json），当日重建 candidate-c.json（内容=原读+recipe+收据，字段全量核验）+重跑 50 进程基线（t06_baseline_rerun.py，verdict PASS/50/runner 1530fe55，5场景×10 off/on 全 stable）+strict 里程碑再验证（landing-smoke-r2，EXIT=0 milestone_ready=true 双债 closed） | landing_checks: 主检出 landing smoke EXIT=0；生产面=无运行服务（验收工具链落主可用，候选二进制 hold 保留）；最终 M1-ready 按 AC-08 待用户显式签章/tag 不自动 | evidence: 见 T-11 行与 round 14 | next: done（计划完成；M1-ready 签章/tag 为后续用户指令） |

## 9. 复审记录

2026-11-10 / stage:merge | plan_id: PLAN-026 | plan_revision: r1 | round: 14 | outcome: pass(landed) | worktree_path: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | delivery_commit: **9264fac**（master ff-only，无合并提交） | base_commit: 86824c9 | rebase_map: 1e0d752→9264fac、3b389fe→1ceb5df、17db4d6→2cd7def、1c8e34c→8d2f809（16 提交；range-diff 15/16 全等，1 提交差异=吸收 master D01 文档编辑，代码/spec/debts 内容与复审基线一致） | canonical_verified: SD-01 age-m1-acceptance.md sha256 1fd61db5f74541c905c49fc6f4d7d7df4b2922f5c7578638bfe1a8da51276078；SD-02 age-m1-obligations.md 1f13073c5ae8994167793150c3216f6cb3858c5dd2386d4c5dbc87a93f05d69a；SD-03 mixed-ui-2d-3d-application.md f8235cdf10dcba19b7dacc690ebba7dcf2a445b2b581c0a9dc2e33a47a9868ea；SD-04 age-m1-native-debt-closure.md 9363f6563449f3a1cb4e08fdc2f5c4059e0e2f42c63273fb3644e9a4b8f462e1；debts.md 360f4c95caeb379b3652016a6492a727b3d20d6c83cfb2588a8a80141004393f（全部在 delivery commit） | landing_smoke: 主检出 strict 里程碑重跑全绿 EXIT=0（gallery 12/22、manifest 87、baseline 50、native scales=[2.0,2.5]、milestone_ready=true、DEBT-001/002 closed） | wip_disposition: broker 滞留改动经用户裁定丢弃（与分支同字节，无信息损失）；plan-023 修订/.zcode/scene.agscene 他人 WIP 未动 | pending: archive + cleanup(T-11) | next: archive → cleanup |

2026-11-10 / stage:review | review_scope: final(re-review) | plan_id: PLAN-026 | plan_revision: r1 | round: 13d(独立final轮2) | outcome: **pass** | reviewer: 独立子代理上下文（general-2，只读） | worktree_path: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | reviewed_commit: 1e0d752 | base_commit: 3b389fe | spec_inputs: SD-01 age-m1-acceptance.md / SD-02 age-m1-obligations.md / SD-04 age-m1-native-debt-closure.md（SD-03 mixed-ui 不属 finding） | acceptance_results: F-AG026-01 **pass**（三份 spec H-01/DEBT-002 全部同步已闭，GAP-AG027-01 仅以已解语境出现，与 debts.md:36 及 t08-strict-r2 里程碑一致）F-AG026-02 **pass**（manifest auto_lang=30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4 与 candidate-c.json 逐字一致；verify-out-r6 350 checks failed=[]；strict 独立重跑 EXIT=0、DEBT-001/002 closed、milestone_ready=true）| findings: 无阻断性；2 条信息性观察（obligations §8 T-04 历史登记快照行、age-m1-editor-native-evidence.md 属 PLAN-027 SD-02 历史残余定义——均历史语境不与现行矛盾，merge 可选归档标注） | evidence: git log/diff --stat 1e0d752 仅三份 spec 35+/27-；strict 重跑（%TEMP%\ag026-rereview-t09）EXIT=0 | next: **merge（T-10）** |

## 9. 复审记录

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 13c(修复) | outcome: pass(T-08修复复核就绪) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: 1e0d752 | task_ids: T-08（修复F-AG026-01/02） | evidence: **F-AG026-01修复**=三份spec级联同步（age-m1-acceptance §4 H-01→已闭+§5结论句改；age-m1-native-debt-closure §3标题→CLOSED+关闭记录（r3根因/会话bundle/350 checks）+§5边界改；age-m1-obligations 两段addendum H-01→已闭）；**F-AG026-02修复**=g04-native-session-v3/manifest.json candidate.auto_lang改回真钉30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4（原495d8f8e为generator短哈希错标，engine/runner绑定本就正确）；重验=editor checker bundle **PASS 350 checks**（verify-out-r6.json，EXIT=0）+strict里程碑重跑全绿（t08-strict-r2，milestone_ready=true、delivery_ready=true、DEBT-001/002 closed、EXIT=0） | findings: 无新红项 | next_responsible_role: review（T-09复核两finding闭合，绑定1e0d752） |

## 9. 复审记录

2026-11-10 / stage:review | review_scope: final | plan_id: PLAN-026 | plan_revision: r1 | round: 13b(独立final) | outcome: needs_fix | reviewer: 独立子代理上下文（general-1，与实现会话无共享上下文，只读按工件核验） | worktree_path: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | reviewed_commit: 3b389fe | base_commit: 17db4d6 | dependency_revisions: 候选C=auto-ui 4ebc51cefa2b0e97e24997407bc6a19b45caf630（authoring b237fb84、window 1d0bad67、m2-baseline 1530fe55、auto-lang 30b396d72、SDK681） | spec_inputs: SD-01 age-m1-acceptance.md / SD-02 age-m1-obligations.md / SD-03 mixed-ui-2d-3d-application.md / SD-04 age-m1-native-debt-closure.md | acceptance_results: AC-01 pass（候选身份跨candidate-c/session-bundle/g04/baseline一致，除F-2字段错标）AC-02 pass（clip-oracle 9/9+ROI行，bundle-checked-r7 168检查failed=[]）AC-03 pass（双档2.0⇄2.5同窗真实ScaleFactorChanged；N1..N6逐项；rejudgment append-only原fail逐字保留+codified+8b4ff336全40hex+observer一致）AC-04 pass（manifest 87 checks、50进程基线；--self-test 13变异全拒+--self-test-milestone 4变异全拒，EXIT=0）AC-05 pass（milestone_ready=true delivery_ready=true pending=[] waivers_count_toward_milestone=false；独立重放输出与t08-strict字节一致）AC-06前置 pass（T-01..08全[x]可复核；DEBT-001不因当前225%单档重开——归档双档bundle+当场重跑均绿，rejudgment无伪造） | findings: **F-AG026-01**（SD-01/SD-02/SD-04将DEBT-002/H-01记OPEN且解除路径=auto-ui滚轮修复，与debts.md:36 CLOSED及strict里程碑矛盾——3b389fe仅改debts.md+acceptor未级联spec；mixed-ui §7一致不属此）；**F-AG026-02**（g04 bundle manifest candidate.auto_lang=495d8f8e实为generator_sha256，auto-lang真钉30b396d7…缺失；checker仅查存在性不校验值；engine/runner绑定正确不影响DEBT-002闭单效力） | evidence: 提交链log+git diff 17db4d6..3b389fe仅2文件；自检13+4变异EXIT=0；端到端独立重放EXIT=0且5输出与归档字节一致；controls4=25行/v3 controls-out=23行各failed非空；DEBT-002 bundle 2D 24阶段+3D 35阶段、trace 90/140全native-os、exit doc sha恒等、auto_pass=False | next: work（修F-AG026-01/02后复核） |

## 9. 复审记录

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 13(r5收口) | outcome: pass(T-08完成，work-owned全闭) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | base_commit: 17db4d6 | code_commit: 3b389fe | dependency_revisions: 候选C=auto-ui 4ebc51ce（完整40hex 4ebc51cefa2b0e97e24997407bc6a19b45caf630；authoring runner b237fb84、window runner 1d0bad67、m2-baseline 1530fe55、auto-lang 30b396d72、SDK681） | task_ids: T-08 done | evidence: **strict里程碑端到端全绿**（2026-11-10，exit 0，t08-strict/m1-acceptance-milestone.json）：gallery validate 12/22/6-locks PASS、verify_m2_release --controls 87 checks、showcase identity/contract/window PASS、de-slot Pair 2 PASS、50进程baseline PASS（runner=1530fe55绑定）、native OS门 PASS（scales=[2.0,2.5]）；**milestone_ready=true delivery_ready=true pending=[]**，DEBT-001/002均closed（验收器当场重跑verify_age_m1_dpi_native→dpi-native-rerun.json、verify_age_m1_editor_native→editor-native-rerun.json 全绿）；DEBT-002证据链=G04原生双会话（2D矩阵18/18、3D矩阵7/7，bundle g04-native-session-v3：observations/trace/manifest/evidence/reopen齐全，90+140真实输入动作全native-os通道，exit document恒等62814c2c/bbca1812）、editor checker bundle PASS 350 checks（verify-out-r5.json）+controls 23行变异全拒；T-08收口修正=①acceptor baseline钉显式baseline_runner_sha256（candidate-c.json新增1530fe55…，baseline_problems改比该钉，m2-baseline为独立二进制非authoring钉）②editor bundle manifest engine_commit补全40hex（同一commit身份，checker 350 checks重跑PASS）③scale-run /1 sidecar物化（provenance.json实测sha 0b33314b…+observations.md逐项含N4重判引注）；自检13+4变异全拒无回归 | findings: 无新红项；收口过程发现并修=baseline runner绑定设计（baseline独立m2-baseline二进制≠authoring钉，原比较误绑）、editor bundle短哈希字面比较 | blockers: 无（T-09/10/11为review/merge-owned不阻交审） | next_responsible_role: review（T-09同树独立final，绑定revision r1+commit 3b389fe） |

## 9. 复审记录

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 12b(r3/r4会话) | outcome: pass(DEBT-002原生执行证据完成) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | base_commit: 61c784d | code_commit: 17db4d6（r3=1c8e34c、r4=17db4d6） | task_ids: T-08（DEBT-002证据段，相邻会话执行） | evidence: **键盘路由根因解决**（r3 1c8e34c）：broker console flash清空app keyboard_target→Focused(false)→cancel_all，direct driver调用保持；VK注入直达winit而scan码不触发；p10b修正region-hit点击后选区PASS；→2D矩阵**18/18全绿**（p0-p19+e1-e4）；run_matrix_3d全35阶段活跑+3D矩阵**7/7**；会话bundle g04-native-session-v3完整装配（obs/trace/manifest/evidence/reopen齐全，2D 90动作/3D 140动作全native-os）；editor checker **bundle PASS 350 checks**+controls 23行变异全拒（r4 17db4d6） | findings: 无（r3前Home/F候选引擎路由finding已随根因定位关闭；0bbde63清理临时broker cmd文件出index） | next_responsible_role: work（T-08收口续跑→strict里程碑→债务关单） |

## 9. 复审记录

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 12 | outcome: blocked(桌面争用持续+键盘路由待诊) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: 61c784d | task_ids: T-08（相邻会话执行） | evidence: 用户裁定并发语言层会话不占 GUI 桌面→恢复会话执行；坐标公式破案（crop==客户物理坐标，+209/+254 为框偏移重复计算→空画布 blur→键盘全死）；**黄色选择框实证**（0→5776px，区域点击选择成功）；scan-F(0x21) 实测可触发 view-focus（blob 7844→289,960≈6.08x），unicode-F 不触发（VK_PACKET 路径差异）；工具修复=VK 注入/broker 重试/HWND 刷新；**2D 矩阵推进至 9 阶段全绿后遭前台抢占**（p15b abort——并发 cargo 活动抢焦点，SetForegroundWindow 无法恢复）；Home/F 在 target=two 下仍不触发（候选引擎 finding，并发会话领域） | blockers: 桌面争用（并发会话 cargo/终端活动抢焦点）+ Home/F 键盘路由机制未决（候选拆给 auto-ui） | next_responsible_role: work（桌面真正空闲时段续跑：先解 p15b 前台保持→11/11→e 族→3D）
## 9. 复审记录

2026-11-10 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 11 | from: work(等待r2) | to: blocked(桌面资源) | status: executing(7/11) | outcome: blocked | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 0ca1ffc | note: 等待轮 3/3（截图证实桌面仍被并发 agent 会话占用——"把 handoff-autolang/README.md..."活跃做长时窗口机制诊断：SetWindowsHookEx/SubclassingAdapter/accesskit/240s sleep 循环，工作中 42 分）。按等待轮上限标记 **blocked**：G04 原生会话的桌面 SendInput 自动化在桌面被并发占用期间不可安全执行。checkpoint 全保留（worktree 0ca1ffc：2D 矩阵 8/11 实测+e 族+3D runner 35 阶段就绪；主检出 0357d59）。**解锁动作=桌面空闲时段以同目标恢复**：诊断 p10/p12/p19 Home/F 键盘路由→2D 11/11→e1-e4+3D 35 阶段活跑→双 bundle→verify_age_m1_editor_native PASS→DEBT-002 关单→T-08 签章→T-09 复审→T-10/T-11 落主→strict M1-ready | waiting_round: 3/3 | next: user（桌面空闲后恢复，或指定专用执行时段）
## 9. 复审记录

2026-11-10 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 10 | from: work(等待) | to: work(等待r2) | status: executing(7/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 0ca1ffc（p22 mode3d 字段） | note: 截图证实桌面仍被并发会话占用（"继续完成计划1000"活跃交付中，auto-lang cargo 测试执行）；等待轮 2/3；等待期小项完成=p22 观测补 checker NUMERIC 所需 mode3d 字段；无桌面可做工作已全部落地（e 族/3D runner/工具修复均 committed） | waiting_round: 2/3 | next: user（桌面空闲后自动续跑；或指令改变执行时段）
## 9. 复审记录

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 9 | outcome: blocked(G04会话执行中：2D矩阵8/11，剩余Home/F键盘路由诊断；**桌面争用**停止自动化) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: 44d5ae5（会话工具修复） | task_ids: T-08（相邻会话准备+首轮执行） | evidence: PLAN-078全链归档（auto-ui 8d289105，T-05独立复核PASS）；G04会话工具修复+2D矩阵实测8/11（v3 bundle=plan-artifacts/plan-026/ag-examples/g04-native-session-v3：p0/p1真实滚轮+Grid点击+网格复合PASS、p4/p5(1.098)/p8/p9/p10b/p15(Esc按住期间dragkey)/p17绿）；新增dragkey/扩展键Home/区域命中refocus/逻辑单位obs | findings: GAP-AG027-01=实测解除（非时序结论，直接测量）；runner五类首跑缺陷已修（broker引用/滚轮方向/refocus点击/Esc时序/单位）；**Home/F键盘命令在focus=two下仍不触发**（机制未决，Esc/鼠标正常） | blockers: **桌面争用**（另一会话/用户占屏，SendInput误伤风险→自动化停止）；恢复条件=桌面空闲+诊断p10/p12/p19键盘路由→2D 11/11→e族→3D runner→checker | next_responsible_role: work（桌面空闲时段续）

2026-11-10 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 8 | from: work(T-04/T-05收尾) | to: work(T-08被阻) | status: executing(7/11，T-08部分) | outcome: blocked(DEBT-002闭单需auto-ui修GAP-AG027-01+G04原生会话——用户决策点) | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 7a52079(T06)+ea8347e(T08 SD)+89cbb90(debts)（簿记=主检出Plan文件25752ed） | note: 用户确认UI-076完工并指示继续→本轮T-06同版并集全绿+T-07 strict验收器+T-08可做部分（debts DEBT-001关单+SD-01..04）全部落地；**最终解锁动作=auto-ui修复GAP-AG027-01（iced面板真实滚轮滚动/等价真实输入通路）→本机G04原生20/34+e族会话→editor checker PASS→strict milestone_ready=true→T-08签章候选摘要→T-09交审**；该修复属auto-ui仓scope，需用户立项（UI-076先例：/goal 完成计划NNN）；checkpoint全部保留可恢复 | next: user（立项决定）

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 7 | outcome: pass(T-06/T-07完成；T-08受阻于DEBT-002=auto-ui GAP-AG027-01) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: 7a52079（前序ed71cba=N4重判门） | dependency_revisions: 候选C=auto-ui 4ebc51ce（兄弟树detached；UI076交付8b4ff336为其后嗣，交互语义零变化diff已审）、auto-lang 30b396d72、SDK681 | task_ids: T-06,T-07 done | evidence: 见§8 T-06/T-07行（重钉身份gen 495d8f8e/runner b237fb84/window 1d0bad67/rm fe13c3a5/spec 0fc74890；22入口10/10+g12b六套件+教程full；12包门；game2d/3d各6变异；showcase 8契约+posted真窗；manifest 87；基线5×10 off/on PASS raw=plan-artifacts/plan-026/ag-examples/t06/baseline/baseline.json；寿命1/1+7/7+21/21）；strict验收器/2 self-test 13+4变异全拒 | findings: 无新红项；过程发现已修（活锁runner身份=authoring二进制非driver（目录形报告致3D oracle红）——记录于T-06行与verify_examples注释；g11_node3d adapter receipt merge-only需fresh --out重跑） | blockers: **DEBT-002 OPEN**：auto-ui修复GAP-AG027-01（iced面板真实滚轮滚动，使G04会话grid/snap/focus/reset按钮真实可达）→本机跑20/34+e族会话（F-04已解，T-05证实本机SendInput可用）→verify_age_m1_editor_native PASS→strict milestone_ready=true→T-08收口交审 | next_responsible_role: user裁定是否立auto-ui修复计划（如UI-076先例）→work续T-08（SD文本+DEBT-001关单可先做）

2026-11-10 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 6 | outcome: blocked(F-N4-01 路由 auto-ui；其余全绿) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: 4d86c59 | dependency_revisions: auto-ui 4ebc51ce（兄弟树detached，.sdk-source 681文件/17包PASS）, auto-lang 30b396d72（兄弟树detached） | task_ids: T-04,T-05 done(执行完毕；DEBT-001关单被F-N4-01阻塞) | evidence: 双档原生会话（2.0⇄2.5 真实OS管线切档，UIA+用户手动混合，同窗ScaleFactorChanged实测）；**N1/N2/N3/N5/N6 全PASS**（N1 toggle激活恰一次；N2 oob零变化diff None；N3失焦Enter不重放diff None；N5 resize新位置命中0→1；N6跨档1→2+oob不变，逻辑布局跨档不变性<0.4px实测）；**N4=F-N4-01**（strip按下+离窗释放仍+100：按下载派发，winit捕获抑制CursorLeft致cancel_all不可达；dry-run-1 cp15-16时序+会话2 gauge按针位移双证据）；bundle物化=manifest(2.0→2.5 from/to)+clip-oracle(9/9复跑绑定1d0bad67)+observations+clip(逻辑跨档不变<0.4px,ROI sha)+报告(结论已填,observer=zhaop)+接收器157绿/2红(恰N4)＋controls3 21行PASS；runner sha 1d0bad67（cargo test重建bin，实测=报告自绑）；会话A/dry-run归档于supplementary/ | findings: **F-N4-01**（区域交互按下载派发；leave-cancel在winit捕获期不可达→N4检查表语义冲突，owner=auto-ui，修复建议=m1_evidence/mixed_regions_window的held-capture路径加位置包含检查或改为release-inside派发）；**F-SCALE-02**（observe_window关窗时覆盖scales_observed→单次切档会话丢起始档，validator读[tier]误判单档；建议=merge替代replace；接收器已按checkpoint轨迹适配为workaround） | blockers: DEBT-001关单等auto-ui修复F-N4-01（+F-SCALE-02）；显示器已还原200%原始值 | next_responsible_role: auto-ui评估修复F-N4-01/F-SCALE-02→AG026重跑N4(或按修复后语义重判)→接收器全绿→DEBT-001关单→T-06..T-11

2026-11-09 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 369 | from: blocked | to: paused(user裁定) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d（簿记e3cb69c） | note: 用户首次在场回应（'这个计划为什么被阻塞了？'）并裁定：**暂停项目，明日在公司本机环境（真实显示器/可切双档）做DPI双档测试**；当前机唯一显示=ToDesk虚拟适配器200%，脚本路径（注册表LogPixels等）属全局设置且在per-monitor V2/虚拟显示上不保证真实ScaleFactorChanged，未采用；checkpoint全部保留，恢复条件与机器迁移注意事项见§10 D01 | next: user（明日公司本机会话）
2026-11-09 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 369 | from: blocked | to: paused(user裁定) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples（2bdbf1d+e145806） | note: 用户首次在场回应（'这个计划为什么被阻塞了？'）并裁定：**暂停项目，明日在公司本机环境（真实显示器/可切双档）做DPI双档测试**；当前机唯一显示=ToDesk虚拟适配器200%，脚本路径（注册表LogPixels等）属全局设置且在per-monitor V2/虚拟显示上不保证真实ScaleFactorChanged，未采用；checkpoint全部保留，恢复条件与机器迁移注意事项见§10 D01 | next: user（明日公司本机会话）

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 368 | from: work(T-04/T-05) | to: blocked | status: executing(3/11) | outcome: blocked | note: 目标循环反复re-poll无用户输入，维持blocked状态直至用户在场

2026-11-08 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 5b | outcome: blocked(维持；记录方案增强) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | code_commit: e145806 | evidence: 自助会话辅助交付——checks/m1-native/capture_session_shots.py（PrintWindow后台抓帧，F-04实测ToDesk不影响PrintWindow；去重帧+capture-index.jsonl；窗口关闭自停）+ start_dpi_session.cmd（一键启动截图辅助+--manual窗口）；接收器升级单次双档运行流（clip/N5/N6行级scale必须∈真实观察档；coverage计入tier.scales_observed；N5必需/N6可选bounds行几何核验；同widget跨档logical bounds ±2锁resize目标复现）；controls 21行PASS exit 0（新增wrong-row-scale类），plan-artifacts/plan-026/ag-examples/controls2/；recipe §4/§5/§6同步；runbook增自助模式 | blockers: 不变——交互会话待用户在场（§10 D01） | next_responsible_role: user回答D01（"开始会话"或给参数）→work执行T-05会话+接收器判读→review

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 5 | from: work(T-04/T-05) | to: blocked | status: executing(3/11) | outcome: blocked | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d（簿记fd1d8b7） | note: 连续第3个等待回合无用户应答→按caps标记blocked；阻塞条件与解锁动作见§10 D01；所有checkpoint保留（候选C兄弟树/接收器/runbook/收据链），同目标可恢复 | waiting_round: 3/3 | next: user

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 4 | from: work(T-04/T-05) | to: work(T-04/T-05) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d（簿记931cab7） | note: 本轮无新用户输入，未做阶段工作未跑检查（重读§9/§10无新答案）；等待条件不变：双档--manual交互会话需用户在场（真实键鼠+切scale+关窗）；无依赖就绪任务可推进（T-07锁于T-06） | waiting_round: 2/3 | next: user

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 3 | from: work(T-04/T-05) | to: work(T-04/T-05) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d（簿记e3cb69c） | note: AskUserQuestion两次无应答（会话参数+开始时机）；查公开SDK头10.0.26100.0无DISPLAYCONFIG_SOURCE_DPI_SCALE API→scale步进范围无只读查询途径，第二档资格只能会话内实测（接收器no-scale-change类兜底拒）；T-07依赖T-06不提前执行；无其他依赖就绪任务 | waiting_round: 1/3 | next: user

2026-11-08 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | round: 2 | outcome: waiting(交互会话待用户在场) | worktree: D:/autostack/.wt/ag-026/ag-examples（code未变，2bdbf1d） | branch: codex/plan-026-dev | dependency_revisions: auto-ui 4ebc51cefa2b（兄弟树.wt/ag-026/auto-ui detached，.sdk-source 681文件/17包PASS）, auto-lang 30b396d720f5（兄弟树.wt/ag-026/auto-lang detached） | evidence: runner构建75,307,008B sha256 e148de29…；fixture候选C再生成字节恒等REGEN-EXIT=0（ui.json 9388f6e7/8040B、world.at 9c18df00/7056B；注：generated-node-mixed-regions为git跟踪钉子产物，恒等核验同时证明候选C提交内容==冻结身份）；clip oracle m1_native_evidence_support 9/9 PASS exit 0；posted对照exit 0 passed=true实测scale_factor_observed=2.0（plan-artifacts/plan-026/ag-examples/posted-control/mixed-regions-native.json）；机器事实Console/ToDesk虚拟显示200%/F-04注入过滤；runbook=SESSION-RUNBOOK.md | blockers: T-04/T-05收尾需用户在场（四项参数：第二档/输入执行者/切换操作者/观察人署名；推荐值125%/用户手工/用户切/zhaop） | next_responsible_role: user在场按runbook完成一次交互会话→work执行T-05会话+接收器判读→review

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 2 | from: work | to: work(T-05) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d | next: user

2026-11-08 / stage:work | plan_id: PLAN-026 | plan_revision: r1 | outcome: blocked(T-04/T-05 waiting) | worktree: D:/autostack/.wt/ag-026/ag-examples | branch: codex/plan-026-dev | base_commit: 3ba4c27 | code_commit: 2bdbf1d | dependency_revisions: auto-ui 4ebc51ce（UI071 a20fa04d祖先已验）, auto-lang 30b396d72, AG027已交付（落主4bfbb15） | task_ids: T-01,T-02,T-03 done; T-04 pending | evidence: controls 20行PASS（plan-artifacts/plan-026/ag-examples/controls/controls-report.json）；配方/接收器/候选C冻结=checks/m1-native/dpi-recipe.md+tools/verify_age_m1_dpi_native.py；输入SHA审计（debts.md差异=AG027落主更新，已记录） | blockers: 真实双scale环境不具备（D01：远程虚拟显示单档2.0无法切换，用户2026-11-08确认），T-04/T-05保持具名等待不降级 | next_responsible_role: user/环境owner提供可真实切换两档的会话→work续跑T-04（配方/接收器/候选C/命令全部就绪）

2026-11-08 / stage: goal | plan_id: PLAN-026 | plan_revision: r1 | round: 1 | from: work | to: work(T-04) | status: executing(3/11) | outcome: waiting | worktree: D:/autostack/.wt/ag-026/ag-examples | commit: 2bdbf1d | next: user

2026-11-08 / stage:new / ag-examples/PLAN-026:r1 / outcome:pass（规划合同静态交接，非产品/独立final）/ next:T01/02可后续先启，T03等071，T04/05等实际双scale设备/可留证会话，T06才等027正式交付。0/11，未建树/scope、未改显示/输入/实现或运行测试。若外部条件长期不足保持未完成，不再用同一历史豁免结题。

2026-11-08 / planning_validation:pass（纯文档，不是产品测试或独立final）。三份合同均0..10节，30任务/22项AC/15项V全部未勾；任务计数、AC到任务、Spec修改目标与拟新增入口建立任务可追；6节点新合同/已交前置DAG无环，依赖及新增本地链接可解析。号源在各仓.next-id.lock独占下核主/归档/注册树分配，UI072/AG028为本批分配后的counter（未来取号重核）。两债务保持OPEN、历史waiver原文未改；未创建071/026/027实施树或材料scope、未编译/跑测试/窗口/OS操作/构建演示，产品源码与归档合同未由本轮修改。

2026-11-10 / G04 native session r3（键盘路由与保存链路破案，2D 矩阵 18/18 全绿）/ 主检出 34117d3、worktree 0bbde63。本轮实测结论：

1. **键盘命令根因定案（非引擎 finding）**：session_broker 的 explorer 控制台每次闪现 → 编辑器收到 `Focused(false)` → 应用清空内部 keyboard_target（autographics-authoring.rs Focused(false)→window_focus_lost→cancel_all）；SetForegroundWindow 只能恢复 OS 前台，无法恢复应用内部 focus（只有 press 能重设）。因此经 broker 的 Home/F（门控 keyboard_target==two）永远不触发；**直接调用 input_driver（交互桌面会话内，无控制台闪现）则 target 保留，F/Home 正常**。Esc 无门控（viewport.rs key() 无条件 cancel），故 dragkey 内 Esc 一直可用。
2. **scan 注入不达 winit、VK 注入可达**：`key` 命令从 scan code（含 EXTENDEDKEY）改 wVk 后，F（0x46）实测 9,834→366,519 px（≈6.08² 聚焦）、Home（0x24）实测复位 pristine。
3. **坐标公式**：blob 的 crop 坐标即客户物理坐标，正确点击 = `CX+crop_x`（+209/+254 是框偏移重复计算 → 空画布 → blur）。p10b 选择环实测 781 黄色像素（此前 "PASS" 是悬停噪声假阳性，改为环检测）。
4. **窗口 scale 不稳定**（2.0 与 2.25 因启动而异）：矩阵 SCALE 参数化（GetClientRect/1200）+ 每阶段 refresh()（窗口会中途漂移）。
5. **保存链路**：应用 "Save" 写 storage.path（--open 的文件），"Save as" 才写字段路径；此 iced 构建 Ctrl+A/Home/End/Backspace 均不达字段，点击光标位置不可控 → 迭代"点字段左缘+Delete 前向"收缩清空 + 打字；e1 拖拽目标按 (-35,10) 世界坐标换算屏幕增量。
6. **2D 矩阵 18/18 PASS**（p0..p19 + e1..e4：网格/平移/缩放/拖拽/Undo/Home 复位/F 聚焦/Esc 取消/文本隔离/e1-e4 保存族）。
7. **checker（tools/verify_age_m1_editor_native.py）会话装配缺口**：20 个 p 阶段全部需 obs（矩阵只记录检查点阶段）、p17 需 panel.zoom2d、e1 需顶层 row3.translation 二元组、trace.jsonl 需在 sub/ 下、manifest 项目 sha、evidence-record 的 scale 字段名（应用写 "scale"，checker 读 "scale_factor"）、数值按 scale 归一（p4/p8/e1 拖拽增量参数化）。此为下一轮装配范围。

2026-11-10 / G04 native session r4（checker 会话装配完成：**2D+3D 全量验收 PASS**）/ worktree 1c8e34c。本轮实测结论：

1. **checker 装配全绿**：`verify_age_m1_editor_native.py --bundle g04-native-session-v3` **PASS（350 checks）**，`--controls` **PASS（23 rows）**。装配要素：REQUIRED 阶段为扁平 p0..p19/p0..p33（p1b/p10b/p4b 非 checker 阶段，obs 行须删除）；每阶段 obs 须带 expected/actual/observer/channel/shots（shots 指向真实存在截图）；数值 actual 键在顶层（p4 记 `circle.dx/dy`、p5/p12/p17/p19 记 `zoom2d`、p8 记 `circle_translation`、e1 记 `row3.translation` 二元组）；trace.jsonl 写 bundle/{sub}/（driver 双写兼容旧根路径）；manifest.json 作者化（run_id/candidate engine 4ebc51ce + runner b237fb84 + auto_lang 495d8f8e + sdk 681 + window + authorization + projects 的 scene_sha256/expected_exit/expected_reopen）；evidence-record 适配 scale→scale_factor（同一实值换字段名）；e3 重开窗口单独写 evidence-record-reopen.json（--evidence 参数）；矩阵尾部最终 close 写 exit 记录。
2. **exit/reopen 文档哈希独立性**：应用 evidence-record 的 document_sha256 == 保存产物文件的 sha256（规范序列化往返一致，实测 62814c2c），因此 manifest 的 expected_exit/expected_reopen 可从会话自己的保存产物独立推导（非循环自证）。
3. **3D 面板差异**：3D 场景带脚本绑定区，viewport 区（Grid/Focus/Reset 行）在滚动内容**底部**——21 格滚动后 3D grid 行在逻辑 (839,660)（视觉校准 2026-11-10）；2D 面板 11 格即达。3D 平移/轨道/推进用 blob 相对位移判定（checker 无 3D 数值检查，仅 p22 mode3d + e1 snapped x）。
4. **2D 矩阵 18/18、3D 矩阵 7/7 全绿**；会话装配脚本 `assemble_2d_session.py` 产出 manifest 与证据适配。



## 10. 待澄清事项

D01：具体双scale机器/会话与时间由环境owner提供，当前远程单档无法满足，尚未安排且不据此创建自动化。**解锁动作（2026-11-08 work后）**：仅需提供可真实切换两个OS scale的本机会话（同窗经历一次真实ScaleFactorChanged）+定向授权与操作者，即可续跑T-04/T-05；其余前置全部就绪（UI071已交a20fa04d、AG027已交4bfbb15、候选C/配方/接收器/命令冻结于2bdbf1d）。**round-2更新**：用户已声明提供双scale会话+定向授权；自主前置全部完成（runner e148de29/fixture恒等/clip oracle 9/9/posted对照绿，scale=2.0实测）；剩余=用户在场按runbook（plan-artifacts/plan-026/ag-examples/SESSION-RUNBOOK.md）确认四项参数并完成一次10–15分钟交互会话；若切换实测失败则如实记录资格失败回到等待，不模拟。**round-5 BLOCKED（等待3回合无应答）**：唯一待决问题=**你是否现在（或何时）在场按runbook完成双档交互会话？**四项参数默认推荐：第二档125%/N1..N5你手工键鼠/scale切换你在显示设置操作/观察人zhaop。回答"开始会话"或给参数即解锁；不回答则保持blocked，checkpoint全部保留可恢复。**2026-11-10 修复计划已立项**：auto-ui/PLAN-076（drafting r1，0/7，0867e201）一个计划同时修 F-SCALE-02（observe_window 合并+开窗播种+晚读修正）与 F-N4-01（方案b：N4 检查表语义收窄为"空白区按下/离窗/窗外释放→无激活无区域点击"，canonical 按下即派发保留并 codify）。**会话执行完毕**：用户接入MateView物理屏幕并授权自动切档；注册表路径无效（需注销）、UIA管线切档成功（125/200/250多轮，探针实测吻合）；双档会话2.0⇄2.5完成，N1/N2/N3/N5/N6全PASS；N4=发现F-N4-01（按下载派发，离窗不可取消，owner auto-ui）+F-SCALE-02（scales_observed关窗覆盖，owner auto-ui）；**DEBT-001保持OPEN**，闭单条件=auto-ui修复两项发现后AG026重判N4（其余证据已齐，bundle与supplementary归档保留）；显示器已还原200%。**用户裁定（2026-11-09）**：项目**暂停**，待回到公司本机环境（真实显示器、可切双档、键鼠不受ToDesk过滤）再执行双档会话。恢复时若执行机器与当前不同：先同步本地分支 codex/plan-026-dev（2bdbf1d+e145806）并按冻结命令重建候选C runner（auto-ui 4ebc51ce+auto-lang 30b396d72+SDK快照）；同机则checkpoint原样可用。**2026-11-10 UI076已交付、N4已重判（解锁达成）**：auto-ui/PLAN-076全链交付（work 210fc93d→R2修复8b4ff336→merge 7ff17a62归档r1→清理61a2fbfd→goal完成8f720dfc，主检38/38 smoke）；用户确认完工并指示继续PLAN-026。AG026同日消费交付：接收器重判门+controls 25行绿+bundle 168检查全绿（ed71cba），N4=pass，**DEBT-001证据链闭合**（关单文字T-08落debts.md）；显示器保持还原200%，无新会话需求；T-06起按身份规则推进（engine现主8f720dfc祖先含候选C 4ebc51ce，交互语义等价，原必要并集按§3一次同版窗口执行）。**2026-11-10 T-06/T-07完成（候选C同版并集）**：22入口+12包门+两游戏+showcase+manifest 87+基线5×10+寿命1/1/7/7/21/21全绿于候选C（7a52079，证据见T-06行）；strict里程碑验收器/2已建（T-07行）。**DEBT-002仍OPEN**（AG027 r2口径）：闭单条件=非远程桌面会话完成G04原生20/34+e族会话并过`verify_age_m1_editor_native`；**新发现执行阻塞=GAP-AG027-01**（AG027交付的run_matrix_2d自带记录：iced面板不可被真实滚轮滚动，grid/snap/focus/reset按钮在fold下真实输入不可达，owner=auto-ui引擎修复；本机非ToDesk会话SendInput可用已被T-05会话证实，F-04环境阻塞已解）→ 需auto-ui修复面板真实滚轮滚动（或等价真实输入路径）后方可跑会话闭单；在修前T-08只能交付SD文本/DEBT-001关单，strict milestone_ready=false（DEBT-002 open具名pending），不签M1-ready。**2026-11-10 修复计划已立项**：auto-ui/PLAN-078（drafting r1，0/6，auto-ui master 6b012f99）修复GAP-AG027-01（编辑器面板真实滚轮滚动/等价真实输入通路，T-01有界调查+真实滚轮探针裁决根因）；用户建议号077已被archived/077占用，按分配规则取078。**2026-11-10 G04会话执行进展（T-08相邻，桌面自动化）**：PLAN-078全链交付归档（auto-ui master 8d289105：T-01调查=GAP-AG027-01经实测解除——面板真实滚轮滚动可用（6点差622×6/band132k；双向），T-02显式跳过（零代码），T-05独立复核PASS（复核意见：历史解释不完整但解锁仅凭实测成立，已锐化措辞），T-06归档+清理）。AG026会话准备落地（44d5ae5）：broker引用修复、input_driver增dragkey+扩展键Home、run_matrix_2d **p0/p1解封**（真实滚轮11格+Grid点击@client-logical(839,762)视觉校准+网格复合像素验证端到端PASS）、滚轮方向+120、区域命中refocus、obs逻辑单位。**2D矩阵首轮调试=8/11**（v3 bundle：p1网格复合PASS含真实滚轮+真实点击全链；p4/p5/p8/p9/p10b/p15/p17绿）。剩余3红=p10/p12/p19（Home/F键盘目标未达two的机制未决——区域点击已设focus但键盘命令仍不发，待续诊）。**新环境阻塞=桌面争用**（屏幕被另一 agent 会话活跃占用：完成计划1001，auto-lang/auto-ui worktree 构建中；SendInput 继续会误伤其终端——自动化立即停止，测试窗口已清理）。等待期非桌面工作已完成：e1-e4 保存族写入 run_matrix_2d（hotkey 组合键命令、校准按钮位、工件解析检查、close/relaunch/rename）、run_matrix_3d 全 35 阶段编排物化（blob 追踪+记录型观测，待活跑校准；p22 需按 checker NUMERIC 补 mode3d 字段）。解锁动作=桌面空闲时段续跑：诊断 Home/F 键盘路由→2D 矩阵 11/11→e1-e4→3D 35 阶段活跑校准→双 bundle→editor checker。D02：T04核能让同一应用窗口实际变更scale的会话；仅两次启动不同scale不足关闭切换门，不额外要求两台显示器或扩平台。D03：涉及UI记录支持的候选变化按现行Spec触发原门，若欲放宽失效规则须正式修订而非本Plan默认。D04：本次仅规划，无新豁免、无M1签名、无游戏演示程序构建。

**2026-11-10 T-08收口（双债全闭，D01解锁达成）**：GAP-AG027-01已解（r3键盘路由根因=broker console flash清空keyboard_target→cancel_all；VK注入直达winit，scan码不触发）；G04原生双会话执行完毕（2D矩阵18/18、3D矩阵7/7，bundle g04-native-session-v3完整装配）；editor checker bundle PASS 350 checks+controls 23行变异全拒；**strict milestone_ready=true**（t08-strict/m1-acceptance-milestone.json，DEBT-001/002均closed、delivery_ready=true、验收器当场重跑两接收器全绿、exit 0）。DEBT-001双档门**不因当前机器单档（225%）重开**：关单证据为归档session-bundle（2.0⇄2.5同窗ScaleFactorChanged实测+UI076重判门，bundle-checked-r7 168检查全绿），strict验收器本轮已当场重跑通过；当前显示器配置不影响归档证据效力（D01机器迁移条款：同机checkpoint原样可用）。work-owned T-01..T-08全闭→交T-09同树独立final复审（绑定revision r1+commit 3b389fe）；T-10/T-11落主合并待复审pass。
