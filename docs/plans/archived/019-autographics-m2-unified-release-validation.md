---
plan_id: PLAN-019
status: archived
feature_name: AutoGraphicsM2统一引擎版本与独立发行联验
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-04
plan_revision: 1
current_step: 7
total_steps: 10
depends_on: [auto-ui/PLAN-040, ag-examples/PLAN-014, ag-examples/PLAN-016, ag-examples/PLAN-017, ag-examples/PLAN-018]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/m2-unified-release.md]
touched_goals: [GOAL-008]
affects: [gallery-release, games-release]
---

# PLAN-019：M2统一引擎版本与独立发行联验

## 0. 变更摘要

在两完整游戏及全部Gallery迁移实际交付后，固定**一个实际auto-ui引擎源码版本/一套SDK681与工具链来源集合**，让两游戏与首12项/22入口及全部必需变体在该基线真实运行/编辑/离线发行。逐项关闭原M2-01..09，形成可审阅的本地M2候选与证据矩阵；不把不同旧版本绿灯拼成M2，也不自动发布/推送/打标签。

[共同设计](../../../auto-ui/docs/design/autographics/m2-editor-and-release-convergence.md)。T-01可独立盘点；T-02候选构建先等UI040实际交付；T-03完整内容升级与联验等AG016/017/018实际交付和必要独立证据。drafting/r1、0/10，暂不实施。

## 1. 目标

1. 两游戏、Gallery所有活入口/声明变体显式固定同一个公共引擎commit及兼容工具来源集合，各profile/API保持其原身份，不强迫不同程序统一成同一profile或一个用户源。
2. G2-01..09、G3-01..08、G01..G12逐入口全部原oracle/资源/几何/预算、编辑/声音/HUD/生命周期及独立消费在统一基线下逐项成立。
3. 两游戏和每个单项包只持自身必要源码/资源/工具/锁闭包即可离线A→B运行/修改/保存/再开/故障修复；统一目录有固定两游戏索引和真实能力分类/状态。
4. 原M2-01..09、来源风险/独立复审/具名未解决项/性能资源实测一表对账；任何必需门未证保持候选未就绪，不造M2完成或新tag。

非目标：新增引擎/语言能力/游戏玩法、改预算或删样本、跨端/ACE/AOT/CPC/ECS、生产UI融合、远端发布/PKI/下载器/新内容平台。功能缺陷属于原owner或另立具名修复合同，不能借联验任务无限扩修。

## 2. 架构方案

各已交付作者源/资源闭包→同一冻结引擎版本内各自profile的lower/resource-meta→独立生成/准入→同一runner版本/SDK执行→每项目实际Auto/GPU/PCM/编辑/owner证据→固定manifest/过滤目录/独立离线包→B侧真实消费→M2逐条验收摘要。

拟唯一树`D:/autostack/.wt/ag-019/ag-examples`、`codex/plan-019-dev`；引擎与语言/兄弟依赖仅固定只读源码闭包，如需要兄弟树每仓唯一detached树，归本组，不写引擎/共享依赖，不追tip、不用链接。本轮不建。共享gallery/packager/锁/回执与AG016/017/018由owner短窗；只有独立准备可提前，完整内容不抢在途树。真实GPU/音频/窗口及里程碑全套按机器单实例/单独时段。

## 3. 技术栈

已有`tools/{gallery,verify_examples,verify_packages,gallery_node_authoring}.py`、各G项专项verifier/package、`games/platformer-2d/tools/{verify_game2d,package_game2d}.py`及game checks、engine-locks/逐entry variants/活回执。AG016/017/018未来交付的准确工具/路径是T-01..03待填，不伪称已存在。

拟新增`tools/{verify_m2_release,package_m2_release}.py`、永久受检release manifest/两游戏索引（优先复用现有catalog/metadata，不重复造平台）、明确同版锁/逐项目再生记录及本地候选发行配方。候选ZIP/原始证据在scope，不入库大二进制。T-02冻结实际CLI与打包模式，T-03..05建立可执行入口。

## 4. 需求分析与背景调查

用户已确认桌面M2是公共接口驱动的完整2D/3D两游戏＋编辑/必要表现音画/资源发行/Gallery闭环，同一最终版本；2026-11-03授权下一批规划，未授权本轮实现/里程碑执行/发布。内容统一ag-examples/games与examples分区，历史M2“两个仓外工程”按已裁定组织解释为**两个相互独立、可脱离生产者/其它项目消费的游戏工程**，不重新建Git仓或减少独立性分母。

规划基线AG `139e41d0da3c02af59bbd1009f14eaffe7134cd4`、UI `f83fd06f1b924fce98bd1f821bee9d413dfa8e7f`；G2交付c141df8/UI032 a8c04d22，UI035交付5903839e、039交付8f577a34，G10已迁/全活源19/22，AG016/017仍0/10无树。本批040/018仅合同，不能预填真实候选commit/runner/generator hash或22/22。

已读auto-lang `docs/design/autographics/{m2-editor-and-public-game-prototypes,m2-game-sample-matrix}.md`、`docs/specs/auto-graphics/{overview,editor-viewports,scene-play-session}.md`与UI `node-authoring-consumption.md`/035/039 canonical；当前各项锁以历史不同引擎commit与语言源消费，未统一不能算M2-06/09。035/039及034/AG015收据final同实现会话是已观察限制，AG016/017合同中的相关独立门未因其它导航称“实质解除”自动改掉；本Plan T-01核实际证据，不改历史、不自行批准例外。

M1 tag历史11911a4a6d809bfd515f745b77d00bc8f04f6ba9与实际peel679681b3db9f1b82dbe9ad6a6733245bc3c82d36未核等价。沿原收据核原M1保持项，缺映射具名保留，不重打标签/替换SHA/伪称映射已闭。若原保持义务内容可从原收据/保留件独立复验，据内容报告新复验而不要求伪造历史映射；必需内容本身缺证仍阻止就绪。

## 5. 详细设计

### 5.1 阶段与固定版本

T-01独立盘点每入口/变体/两游戏、实际工具/原oracle/源资产/锁/预算/未证OS与独立review/批门D-05；只读未交付合同，不锁开发tip。T-02等040实际落主/Spec/独立final后冻结候选：原则用040实际delivery commit（含035/039）；若另有已交付必要修复则明确选择一个包含它们的稳定commit，逐源差异/接受门有据，不用“latest”或滑动分支。固定pilot语言/auto-down等实际源码依赖、两独立Cargo图锁、SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467的681文件内容锁及受检快照来源、toolchain/平台/配置、runner/lower/resource-meta SHA。来源跨仓形成一组显式固定版本，不把“同一引擎版本”误解为合并pilot与driver依赖图。

先对已交付代表子集（纯编辑、2d完整组合、3d表现/音画、query）做最多两种统一消费/打包方案全链先证；AG016未交付时035夹具只证明引擎组合，不充正式3D游戏通过。输出模式可为受检Windows固定二进制运行闭包＋完整作者源码/资源，或可真正离线重建的固定源码闭包；T-02选定，明确B侧环境和运行时依赖，不能把Cargo网络/隐含全仓路径当离线。若选择源码冷建，所有源码/依赖及构建输入须实际具备；只靠未带依赖的Cargo.lock不成立。不要求通用安装器或将编译器一起当新产品。

T-03硬等040/AG016/017/018实际交付与各自必须独立review/完整证据，才能将活内容改锁到候选统一版本。保所有作者业务、原地图/输入/参数/资源原字节/变体/原profile/API。仅准确再生/身份/统一源工具接线；新生成hash可变但必须说明变化与实际语义对照，禁止手改生成产物造相等、免费适配或修Rust玩法。旧锁和回执保历史，活入口不混用旧runner。

### 5.2 原分母逐项联验

| M2原ID | 本期关闭的真实结果（不得以括号内历史绿灯顶替） |
|---|---|
| M2-01 | 原853–855优化/M1兼容保持项按原收据逐项对照；同版记录冷启动/运行/资源/原样本预算与可比边界，不据文件行数或新门数量过关 |
| M2-02 | 同版二维/三维视口导航/grid/snap/选取拖动/取消/不同DPI/保存，原20/34阶段与真实项目证据；OS暂停导致未证项保pending |
| M2-03 | 同版公共Node/use/局部状态事件/对象销毁/角色/相机/必要表现音画/错误和旧Run拒绝；无专用Rust业务/截图替代 |
| M2-04 | 正式G2游戏原九项同一程序完整游玩/失败重开/胜利重开，必要动画/音效/HUD及编辑改变真实成立 |
| M2-05 | 正式G3游戏原八项/原地图/参数/三币/相机/两类终局重开/音画在同一候选版本真实成立 |
| M2-06 | 两游戏各自A→B外部独立工程无需专用Host补丁，真实修改Auto玩法重启有变化；运行/编辑工具均是候选版本 |
| M2-07 | 每游戏/每Gallery项完整固定资源/许可/长度SHA与单项源码资源包离线运行、搬迁保存关开、坏件拒绝修复再Run |
| M2-08 | 代码/SDK/工具/二进制/输入/实际像素和PCM/预算/owner/独立复审/冻结合入证据绑定，未闭具名项不写成M2 pass |
| M2-09 | 首12逻辑项22必需子入口与所有声明变体、两游戏固定索引、分类/Ready真实且同一引擎SDK；不存在不同版本旧绿灯拼接/Blocked标Ready |

T-01把各专项工具内部实际断言/变体/负控展开为清单并保持原数目，不把一个“PASS”banner当一个oracle；冻结后新增真实缺项须具名补齐，不静默删分母。Gallery源迁移22/22与M2九项分别计；两游戏不计Gallery分子。原G2/G3几何/预算/原资源及音画/保存全部沿各合同，尤其035夹具可能有对原关卡的适配差异，必须按正式游戏原合同核，不将夹具修改自动外推为游戏需求变更。

### 5.3 预算、实际消费者与独立离线包

所有原32credits/物理写32/8状态Node/8slot/8pair/128总行、深度/mesh/源VM/时间/资源并集（含current/history/pending/外部pin）/音频请求voice与HUD/动画域保留。不同独立项目各有运行世界预算，不能多个模块各开32；同版消费不代表多个游戏同时运行或共享其预算。最高合法分支、原图可达轨迹与独立容量边界分开。CPU/GPU/native PCM/字形/Auto状态与Run/ordinal真实核，设备/声学/OS输入各层据实，不能靠注入命令计数推断实际输出。20轮newRun/Stop与暖decode-upload/真实owners遵原门。

项目包和本地候选目录只含明确必要闭包，静态catalog可链接两游戏和Gallery但不是浏览器在线执行。A包到B后限制生产者根/target/cache/网络及其它项目不可用（不通过删除/重命名用户主仓模拟），从包内来源和B侧声明环境实际启动/修改/保存搬迁/冷再生。依赖缺失/损坏world/GLB/image/bank/font/模块、错版本runner/generator/锁、旧验收回执不适用都拒绝→准确修复→下次读/同入口真Run；检查修复后可持久再读，不只当前fallback成功。

### 5.4 一次里程碑门与问题路由

本Plan显式是里程碑档：T-04/05在用户启动后的独立时段/机器单实例运行一次原AG里程碑并集和所有内容验收（确切命令/原样本/ignore/平台条件T-01/02冻结），不把每个修复/复审/merge变成再跑全套。必要失败修复后只重放真实影响面及独立反例；冻结身份不变的有效原证据可复用。准备/冷编译/发现/运行/清理/总时长、选中/执行/条件排除/未证分列，不缩原样本/原门到“≤60秒”。OS键鼠抢焦点自动化暂停保持，不因里程碑名字自动解除；必需项无法完成则M2候选未就绪。

基线红/新引入回归/环境首次红与隔离重放绿分列；具名finding含AC/原义务/版本输入/预期观察/已证原因或假设/关闭oracle/owner。内容的等价锁/闭包接线缺陷可在本Plan有界修；公共引擎/语言功能或原玩法变化回责任仓另约，不跨仓偷修。已知D-05批门交原owner，仅记录确切证据，不以AG里程碑自动宣称生产UI/语言批门已闭。来源/独立复审/历史M1差异按适用性实证判断；本Plan不重开归档、不改tag或自行批准豁免。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/m2-unified-release.md | 各项目异版交付→同一实际候选版本/固定源集合/完整分母/发行独立性及未证边界 | 原M2-01..09收口，不新增语言功能/远端发布 | AC-01..06 |

## 6. 测试设计

拟新`python tools/verify_m2_release.py --controls --manifest <候选清单> --out <本scope>`、`python tools/package_m2_release.py --controls --out <本scope> ...`由T-03/04建立；原各项verifier/game/package/engine命名门不改oracle。`python tools/gallery.py validate --all`为结构检查，不代22入口真运行。T-02冻结旧脚本使用的真实输出目录；含硬编码plan857等不属于自有scope的工具在提供显式路径/等价安全方式前不直接调用。

| case | AC | owner_stage | 入口与区分oracle | 证据边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新manifest验证：全部活锁/profile/两游戏/22入口/所有变体/SDK681/源码依赖/工具runner都指同一候选；混入旧引擎/漏变体/回执过期/候选变动实测拒绝 | 纯结构绿不代语义 |
| V-S02 | AC-02/03 | work | 原各G项专项门＋两个正式游戏门，在统一候选实际Auto/Host/GPU/PCM/HUD/编辑/owner/原预算逐项；冻结clip/漏coin/错camera或声音span变异可区分 | 保全部原义务与样本，原地图和容量fixture分开 |
| V-S03 | AC-03/04 | work | 两独立游戏包及12个单项Gallery包A→B（每项含其全部子入口/声明变体），冷再生/公开运行/修改源码真变化/保存关开SaveAs/胜败重开；禁止producer兜底的控制 | 源码冷建或固定二进制模式按T-02真实选定，不隐含Rust网络依赖 |
| V-S04 | AC-04/05 | work | 包缺文件/一字节坏资产模块/错锁或工具/错误Ready与stale receipt拒绝→精确修复→新根再次运行/再读；manifest遗漏与默认样例替换真红 | 不能只当前恢复或一张截图 |
| V-S05 | AC-03/05 | work | 原AG里程碑固定样本/实际定向并集，原性能资源/M1保持/2D20与3D34/全M2-01..09和owner/声学/OS边界对账 | 一次单实例里程碑档；未证必需项阻止M2-ready |
| V-S06 | AC-05/06 | work | 新本地发行候选目录/两游戏索引/12项22入口分类/分母/来源/独立复审记录和SD核；所有旧锁/回执历史不篡改 | 不远端发布、不创建/移动标签，不用Plan数量估M2 |

work产证；review同树独立上下文final从工件/消费者逐AC与全部原M2映射、SD/diff/遗漏延期workaround/告警审查，绑定r1/精确候选/工具/输入；同实现会话重跑不代独立final。用户未指定reviewer，不自动建agent/第二树。merge只处理冻结定向门/落主/Spec/归档清理，不把未实现或未跑项移成merge-owned躲验收。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 同一实际引擎候选/SDK681/工具与源码集合固定，各profile保身份、所有活锁明确，漂移/混版拒绝 | V-S01 |
| AC-02 | work | 正式G2九项/G3八项、Gallery22入口所有原变体/oracle在同版真实成立，无删分母/Rust业务/抬预算 | V-S01/02 |
| AC-03 | work | 原编辑/必要音画/原性能资源/生命周期与独立消费者实际证据、真实原预算最高分支齐 | V-S02/03/05 |
| AC-04 | work | 两游戏/12单项包离线A→B/改源码真变化/保存迁移/坏件恢复后下次再读和Run全部成立 | V-S03/04 |
| AC-05 | work | M2-01..09逐条关闭且无未证必需项，来源/历史标签风险/OS与声学/独立复审/批门适用性据实；不足只能未就绪 | V-S04..06 |
| AC-06 | work | SD候选/本地发行配方/固定索引与说明/精确身份及旧历史保持，未远端发布或打标签 | V-S06 |
| AC-07 | review | 同树独立上下文final逐M2/AC/原分母/SD/真实候选，finding闭环pass；非自审 | T-07 |
| AC-08 | merge | 冻结定向门/来源核后落主、canonical/归档/真实M2-ready结论与后续发布待用户指令 | T-08/09 |
| AC-09 | merge | fresh guard清自有树/分支/空组及兄弟树、全输出对账/摘要折Plan/删scope/登记具名hold | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；可独立准备 | 冻结原M2/全入口变体oracle/游戏合同/来源债/OS政策/owner/实际工具/待交付面，唯一树/scope登记 | AC-01/05 | [x] ✅2026-11-04 盘点完成：22入口/47声明变体/两游戏合同/20锁文件19异版commit漂移表/依赖5项全archived实核（040=fc82061c含独立final+SD，016锁035、017锁039、018锁040、014锁032）/M2-01..09→实际oracle工具映射/OS层20-34具名pending与D-05批门owner/来源债（M1 tag映射未核、034/035/039同会话final史限、021 launcher缺失、旧runner 498ce814缺失）；`gallery.py validate --all` exit0实测；唯一树`.wt/ag-019/ag-examples`@codex/plan-019-dev（base 032d0a5）+scope`plan-artifacts/plan-019/ag-examples/`（REGISTRY+t01-inventory.md/json+采集脚本）登记。证据：scope t01-inventory.md §1-7 |
| T-02 | work | T-01；040实际交付/独立final/Spec | 固定一个候选commit/完整来源集合/双图681与准确工具，最多两统一消费/离线模式子集先证，锁准确命令/输出/原里程碑分母 | AC-01/04/05 | [x] ✅2026-11-04 候选冻结完成：引擎=fc82061c（17/17锁pin祖先实测）、auto-lang=2f558fc9（含835816fa3/8717bd5d3）、SDK681 verify-only PASS×2、rustc 1.98.0(88d9e12ae)、workspace锁git-blob与040记录逐字合；候选三二进制构建（node2d-lower 2139ac15/runner 7896725d/resource_meta f32a9b24）；代表子集四成员全链先证全绿=g04 controls（保真2/2+再生2/2+变异4/4+拒绝5/5）、G2 controls exit0（含oracle电池8腿真GPU/PCM）、G3 controls exit0（11测，先--materialize）、g05包门30腿（6次3d真launch+双链6冷再生字节等+8坏件+双向错锁+2d电池）；**模式选定(b)固定源码闭包真离线重建**（B侧：Win-x64+rustc 1.98.0+cargo缓存，--offline，禁生产者面）；准确命令矩阵冻结（scope t02-command-matrix.md，--engine-root=experimental修正）；原里程碑分母沿T-01。探明T-03 write面=锁+REGISTRY常量+活回执三者同改。证据：scope t02-candidate-freeze.md |
| T-03 | work | T-02 go；016/017/018实际交付/必需独立证据齐 | 两游戏/全Gallery显式升级同一候选锁及准确再生/活回执/固定索引，不改业务/原资源，建立manifest工具 | AC-01/02/06 | [x] ✅2026-11-04 全量改钉完成：12活锁+gallery_node_authoring REGISTRY 24常量+verify_g10_node3d/gallery_g12b/gallery.py(G11_NODE2D)内嵌pin全部钉候选fc82061c/2139ac15/7896725d/f32a9b24；021+7 provenance锁冷冻保持；**活回执刷新战役11项全绿**（node2d_basics 40o/node3d_basics 11+20轮/node3d_motion 24+20轮/sprites 22o/3d_queries 38o/g11 59o+25电池/g10 17+6/g12a 22o/g12b五套件/g04 full含driver/两游戏controls——全部由verifier真跑重写回执，非手填；唯一例外=g12 example级acceptance.json恢复master历史件=012例锁provenance边界）；`gallery validate --all` PASS（22入口）；**verify_m2_release --controls 77/77 PASS**（锁→候选/registry==锁/活回执→候选/分母22+47/provenance保持）；commit d0cf711。证据：scope t03-receipt-runbook.md + runs/m2-manifest/report.json |
| T-04 | work | T-03 | 同版实际运行/编辑/音画/原预算/生命周期/原oracle与独立反例，一次里程碑并集按政策分层记录 | AC-02/03/05 | [x] ✅2026-11-04 同版联验完成：里程碑并集=战役11电池+两游戏controls+8单项包门（g04/g05/node2d_basic[D-03具名]/node3d_basic/g09/g11-2d/g11-3d[002/017具名]/g10[内嵌pin已修]）+M2-01同版50进程基线（等价安全法t04_m2_baseline.py，50/50 valid，raw+summary入runs/m2-baseline/）；编辑=g04 full driver 20/34分层（OS层15行具名pending沿040）；音画=G2/G3 PCM+g12a/g12b五套件；原预算=32池walk=31/collect=32等电池内；生命周期=20轮套件×4族；独立反例=变异/tamper/错锁/未声明变体全绿。M2-01可比边界如实记录（853原始raw已随merge删，内容义务逐项复验+同版新数值入档，M1 tag映射具名未核）。M2-06/07余=两游戏包+g12 package_ab（T-05）。证据：scope t04-m2-evidence-matrix.md |
| T-05 | work | T-04实际必需门满足 | 两游戏/每项包完整A→B与源码修改/保存搬迁/坏件修复后重读，独立消费与原分母对账 | AC-03..05 | [x] ✅2026-11-04 A→B全绿：package_game2d（B冷建generator 125.6s/公开launch closure_verified/胜败路线/坏件拒收恢复）+ package_game3d（B冷建generator 134.2s+SDK/driver 115.7s/坏件恢复）+ g12 package_ab 44/44（含repackage字节等zip 363088d3/123文件/B侧hash=活pin/六类坏输入）+ 8单项包门（T-04矩阵）——保存搬迁/坏件修复后重读/下次Run legs在各门内；源码修改真变化=controls变异腿。023锁workspace_locks/language_dependencies补钉候选树blob（g12b工具期望同步）；gallery validate+manifest 77/77仍绿；commit dd9c3ba |
| T-06 | work | T-05 | SD候选/本地候选配方/固定游戏索引/精确矩阵与源风险结论，缺必需证据不称M2-ready | AC-05/06 | [x] ✅2026-11-04 收口完成：SD-01候选`docs/specs/auto-graphics/m2-unified-release.md`（worktree，candidate状态；含具名未解决边界§3：OS20/34、M1 tag映射、同会话final史限、D-05批门、旧runner缺失、021冷冻——不写成M2完成）；本地候选发行目录`scope m2-release/`（package_m2_release assemble+`--controls` PASS：index含两游戏固定索引+12项/22子入口/47变体/锁引用、candidate身份、RECIPES永久重建配方、17包ZIP[mode-b源码闭包]）；g07/g08 motion包门补跑绿（24-oracle×2，1具名gap）→包面12/12；风险结论矩阵t06-risk-conclusions.md（逐项owner/关闭条件）；commit b9dabb1。**结论=M2本地候选在其合同边界内就绪；具名未解决项随档，OS层/M1映射等保持开放，未发布/未打tag** |
| T-07 | review | T-06 | 同树独立final，finding返work后同员受影响复核 | AC-07 | [x] ✅2026-11-04 R1独立fresh-context复审（agent-0，亲跑manifest/node2d_basics 40o/editor controls/driver 7-7/g04pkg 24腿/50基线raw全验/8历史锁字节核）：AC-01..06全pass面+**needs_fix F1**(11活锁language_dependencies候选外+gate不覆盖)/F2(023 ws_locks掉prototype)/F3(发行目录混编3commit+重复对)；修复轮（1f82e04 lang_deps改钉11锁+gate扩覆盖+039/040全hex；023恢复3条目；65cee42=12/12包门修复后commit重打包[磁盘满事故处置+rc=2瞬时复跑PASS]+m2-release重组14唯一包+BUILD-INFO）→**R2有界复核pass**（F1..F3独立重推全闭+负控tamper证gate活+8 provenance锁diff空+validate绿）；review.md/review-r2.md在scope t07-review/ |
| T-08 | merge | T-07 pass | 冻结定向门/来源核后实际合master，不重复全套无关测试 | AC-08 | [x] ✅2026-11-04 rebase干净(9/9无冲突,纯docs并行零重叠)→冻结定向门绿(validate PASS+manifest 77/77+两游戏--skip-driver全绿@3daf2eb)→ff-only落master(3daf2eb,线性)→合后validate PASS+g01/main真launch烟测30帧runner=candidate绿 |
| T-09 | merge | T-08 | canonical/归档/导航与M2-ready真实结论，不自动发布/打tag | AC-08 | [x] ✅2026-11-04 SD-01 canonical `docs/specs/auto-graphics/m2-unified-release.md` 落master @sha256 601a457ab52edfec499873fe0caf975580844cbd0dc6873f09de21fb80d39ceb（status: candidate沿仓库既定约定；spec.json/派生索引零写入）；归档`docs/plans/archived/019-…`（git mv+status: archived）；README 019行更新为已交付。**真实结论=M2本地候选在其合同边界内成立（统一候选fc82061c+2f558fc9+SDK681；22入口/47变体/两游戏同版联验+12/12包门+具名边界）；OS层20/34、M1 tag映射、同会话final史限、D-05批门保持具名开放→不构成"M2完成"声明；未发布未打tag，后续发布待用户指令** |
| T-10 | merge | T-09 | fresh guard/全部实际输出对账/清理scope及构建物，具名hold登记 | AC-09 | [x] ✅2026-11-04 wt-guard clean×4（本树+auto-ui+auto-lang+auto-ui-039）→worktree删+分支codex/plan-019-dev删（was 3daf2eb已并入）→三siblings删→空组.ag-019删；--skip-driver烟测改写两游戏回执已还原（交付 receipt=完整电池版）；全部实际输出对账（12门/14包/77检查/50基线/两final）已折本Plan§9，候选二进制与target随scope清；scope plan-artifacts/plan-019删除；批门due=本地无`.last-batch-regression.json`可核（owner=regress具名移交）；holds=6项具名（见merge收据） |

## 9. 复审记录

2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-019:r1 | outcome: pass | checkpoints: prepared=reviewed baseline 65cee42/R2 pass+SD delta冻结 | landed=master tip=delivery 3daf2eb（ff-only无merge commit；rebase 9/9纯docs并行零重叠无需range-diff补丁等价性——零代码改动重写） | canonical_verified=docs/specs/auto-graphics/m2-unified-release.md @601a457ab52edfec499873fe0caf975580844cbd0dc6873f09de21fb80d39ceb 于3daf2eb | archived=docs/plans/archived/019-…md status: archived + docs artifacts已提交默认分支（git status clean，线性） | cleaned=wt-guard clean×4→worktree/分支/三siblings/空组删→plan-artifacts/plan-019全scope删→registry(.retention/policy.json)刷新（closeout+6 holds登记） | delivery_commit: 3daf2eb（master tip） | 定向门: rebase后validate PASS+manifest 77/77+两游戏--skip-driver绿；合后validate PASS+g01/main真launch烟测30帧runner=7896725d绿 | 部署观察: 交付面=gallery内容/共享工具/spec文档，本仓无生产release二进制/web bundle消费方（沿017/018先例），无stale artifact | batch_regression_due_check: docs/plans/.last-batch-regression.json 缺失=**due**→移交regress owner主checkout单实例批回归（H4） | completion_kind: delivered | holds: ①OS层20/34（owner=auto-ui/OS政策）②M1 tag映射（记录档）③034/035/039同会话final（记录档）④D-05批门（regress）⑤旧runner缺失（AG009）⑥发布/tag待用户指令 | final_counts: T-01..T-10 10/10；AC-01..09关闭（AC-03含OS层具名pending） | 结论: M2本地候选合同边界内就绪；不称M2完成；未发布未打tag

2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-019:r1 | outcome: pass | delivery_commit: 3daf2eb（master tip，ff-only线性；rebase 9/9 干净——分支纯代码/回执/锁、master并行纯docs零重叠） | canonical: docs/specs/auto-graphics/m2-unified-release.md @sha256 601a457ab52edfec499873fe0caf975580844cbd0dc6873f09de21fb80d39ceb（status: candidate沿仓库既定约定；spec.json/派生索引/legacy ledger零写入） | archive_path: docs/plans/archived/019-autographics-m2-unified-release-validation.md（status: archived） | 定向门: rebase后validate PASS+manifest 77/77+两游戏--skip-driver绿；合后validate PASS+g01/main真launch烟测30帧runner=7896725d绿 | batch_regression_due_check: 见T-10收据 | completion_kind: delivered | holds: ①OS层20/34编辑阶段（owner=auto-ui/OS政策，沿009/040/016/017/018具名pending）②M1 tag映射11911a4a vs peel 679681b未核（记录档，不重打标签）③034/035/039同会话final史限（记录档）④D-05批门（owner=regress）⑤旧runner 498ce814/021 launcher fefbd349本机缺失（AG009历史gap，不claim legacy Run）⑥g05包门021锁+7 provenance锁冷冻保持 | final_counts: T-01..T-10 10/10；AC-01..09关闭（AC-03含OS层具名pending沿040句式）；统一候选下22入口/47变体/两游戏全部分母同版成立 | 结论: M2本地候选在合同边界内就绪；不称M2完成；未远端发布/未打tag；后续发布待用户指令

2026-11-04 / stage: review | review_scope: final R2（bounded） | reviewer_identity: 同agent-0独立上下文续审 | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（F1/F2/F3全闭，ready for merge） | reviewed_commit: 65cee42（树清洁） | per-F: F1=13活锁枚举亲验lang_deps=候选全hex（021具名豁免）+gate负控tamper证活+77/77；F2=023三条目恢复+候选树blob亲算bc7287b5逐字合；F3=14 zip唯一sha256+全零docs/specs路径+游戏包language_commit溯源证post-1f82e04+diff窗口唯SD docs-only+controls PASS；回归guard=8 provenance锁diff空+validate绿 | evidence: scope t07-review/review-r2.md + reruns/ | next: merge（T-08..T-10）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-07修复轮完成，提交65cee42；gate 77/77含language_deps覆盖；12/12包门在修复后commit重打包全绿[g09 round2 rc=2=磁盘满瞬时，round3复跑PASS]；m2-release重组=14唯一包[3内容重复去除]+controls PASS+BUILD-INFO） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: 65cee42 | dependency_revisions: 同前 | task_ids: T-07修复 | evidence: F1=11活锁lang_deps钉候选+gate扩覆盖（021冷冻具名豁免）；F2=023 workspace_locks恢复3条目（blob跨版本实测等值）；F3=最终commit窗口单次重打包+内容去重+commit一致性核验（包内零docs/specs路径，1f82e04..9808c02唯delta=SD docs-only文件→无功能混编） | blockers: 无 | next_responsible_role: review（R2有界复核agent-0，绑定65cee42）

2026-11-04 / stage: review | review_scope: final | reviewer_identity: Agent机制独立fresh-context子代理（无实现会话共享记忆；裁决全部自主重跑/重读工件重建） | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: needs_fix | reviewed_commit: b9dabb1（树完全清洁） | findings: F1(medium) 活锁017/019等language_dependencies仍指候选外commit且manifest gate不覆盖该字段（全档未具名）；F2(low) 023锁workspace_locks静默删prototype条目（blob跨版本实测相同，纯记录缺漏）；F3(low) 发行目录17 zip混编自3个commit且含内容重复对；I1/I2(info) 回执gate只看runner SHA/部分电池逐腿stdout未落盘 | reviewer_evidence: scope t07-review/review.md + reruns/（亲跑manifest 77/77、node2d_basics 40o、editor controls、driver 7/7、g04pkg 24腿、50基线raw全验、8历史锁字节核、tag/remote核） | limits: 未亲跑两游戏电池本体/只亲跑g04包门；OS自动化未尝试（政策） | next: work 有界修复（F1改钉+gate扩覆盖/F2恢复条目/F3最终commit单次重打包）后同员受影响复核

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（execution_done handoff，6/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: b9dabb1（树完全清洁） | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9 + SDK681（组siblings）+ 负控runner a1e66705@039树 | task_ids: T-01..T-06 | readiness: work-owned AC-01..06全关闭（V-S01 manifest 77/77 / V-S02 战役11电池+两游戏 / V-S03+V-S04 包面12/12含两游戏B侧冷建 / V-S05 里程碑并集+M2-01同版50进程 / V-S06 发行目录+SD候选+固定索引）；open in-contract findings=0；具名未解决项（OS20/34、M1 tag映射、同会话final史限、D-05批门、旧runner缺失）已具名随档不阻断work handoff；统一回归门=merge owner按工作流 | blockers: 无 | next_responsible_role: review（T-07同树独立上下文final，绑定r1/b9dabb1/候选fc82061c+2f558fc9+SDK681/工具输入）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-06收口完成，6/10；execution_done，work面全绿） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: b9dabb1 | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9 + SDK681 | task_ids: T-06 | evidence: SD候选+本地发行目录（assemble/controls PASS）+两游戏固定索引+风险结论矩阵；包面12/12（补g07/g08）；work-owned AC-01..06全有关闭证据（V-S01..06）；具名未解决项=OS20/34、M1 tag映射、同会话final史限、D-05批门、旧runner缺失——结论"M2本地候选边界内就绪，不称M2完成" | blockers: 无 | next_responsible_role: review（T-07同树独立上下文final）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-05 A→B全绿，5/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: dd9c3ba | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9 + SDK681 | task_ids: T-05 | evidence: 两游戏包B侧冷建真玩+坏件恢复绿；g12 package_ab 44/44；8单项包门绿（矩阵10/10）；023锁workspace/langdeps补钉；validate+manifest仍绿 | blockers: 无 | next_responsible_role: work（T-06 SD候选/本地发行目录/固定索引/来源风险结论）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-04同版联验完成，4/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: 43653f7 | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9 + SDK681 | task_ids: T-04 | evidence: 里程碑并集一次单实例串行完成=11电池+两游戏+8单项包门+50进程基线全绿；M2-01等价安全法50/50 valid（runs/m2-baseline/）；OS层20/34具名pending保持；M2-06/07余量显式留T-05（两游戏包+g12 package_ab）；证据矩阵t04-m2-evidence-matrix.md逐项映射M2-01..09 | blockers: 无 | next_responsible_role: work（T-05两游戏/余项包A→B）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-03全量改钉+活回执战役完成，3/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: d0cf711 | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9 + SDK681 | task_ids: T-03 | evidence: 12活锁+REGISTRY+工具内嵌pin全钉候选；11项回执刷新电池全绿（真跑重写）；gallery validate --all PASS；verify_m2_release --controls 77/77 PASS；业务/原资源零改（仅锁/registry/工具pin/回执）；g05包门021锁+7 provenance锁+example级历史回执冷冻具名 | blockers: 无 | next_responsible_role: work（T-04同版全量运行+一次里程碑并集）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-02候选冻结完成，2/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: 无提交（032/035/039锁+REGISTRY(039常量)+g05/3d回执之候选改钉为未提交先证脚手架，原件存scope *.orig.*） | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9（组siblings）+ SDK681 verify-only PASS + 负控runner=039树重建a1e66705（.wt/ag-019/auto-ui-039） | task_ids: T-02 | evidence: 候选=fc82061c（17/17 auto-ui锁pin祖先；plan875/engine-lock两pin属auto-lang孤儿史commit）；auto-lang 2f558fc9含835816fa3/8717bd5d3；候选三二进制sha实测；代表子集四成员全绿（g04 controls/G2 controls/G3 controls/g05包门30腿含6次3d真launch与双链冷再生字节等）；模式(b)选定+B侧环境声明；T-03 write面=锁+REGISTRY+回执三者同改（先证探明）；94测双树失败名集相同（预存在） | blockers: 无 | next_responsible_role: work（T-03全量改钉+manifest工具）

2026-11-04 / stage: work（T-02 interim-2） | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: executing（T-02先证3/4子集绿） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: 无提交（032/035锁临时改钉候选SHA之未提交脚手架，原件存scope） | dependency_revisions: 同interim-1 + 负控runner=039树重建a1e66705（.wt/ag-019/auto-ui-039） | task_ids: T-02（部分） | evidence: ✅G2 controls exit0（identity/冷再生字节等/负控/注释独立/骨架pin/6变异/oracle电池8腿含真GPU-PCM）；✅G3 controls exit0（同面+11测电池，先--materialize 10资产）；g04此前已绿；query代表g05全链包门后台运行；94测双树失败名集逐名相同（全为017已记录预存在） | blockers: 无 | next_responsible_role: work（T-02续：g05结果+模式选定+关T-02）

2026-11-04 / stage: work（T-02 interim） | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: executing（T-02候选冻结进行中，1/10→候选已立） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5 | code_commit: 无提交（worktree仅032锁临时改钉候选SHA之未提交先证脚手架，原件存scope auto-ui-032.orig.json） | dependency_revisions: auto-ui@fc82061c + auto-lang@2f558fc9（组siblings，detached）+ SDK681 verify-only PASS | task_ids: T-02（部分） | evidence: 候选=fc82061c（17/17 auto-ui锁pin为其祖先实测；plan875/engine-lock两pin属auto-lang历史孤儿commit，T-03改钉后仅作provenance）；auto-lang 2f558fc9含835816fa3/8717bd5d3实测；rustc 1.98.0(88d9e12ae)；候选三二进制已构建（node2d-lower 2139ac15/18,988,544B、runner 7896725d/91,160,064B、resource_meta f32a9b24/15,608,832B；generator与040记录值差~97KB已具名观察）；g04双维controls全PASS（保真2/2+再生2/2+变异4/4+拒绝5/5）；G2 controls后台运行中 | blockers: 无 | next_responsible_role: work（T-02续：G2/G3/g05先证+模式选定）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-019 | plan_revision: 1 | outcome: pass（T-01盘点完成，1/10） | worktree_path: D:/autostack/.wt/ag-019/ag-examples | branch: codex/plan-019-dev | base_commit: 032d0a5eeac3a84bd4aa31260a72d0bb7b38e034 | code_commit: 无（T-01只读盘点+scope文档，零仓库代码改动） | dependency_revisions: 只读核对 auto-ui@fc82061c(040交付)/a8c04d22(032)/5903839e(035)/8f577a34(039)、auto-lang 835816fa3/8717bd5d3/2f558fc9（均archived收据值，未建依赖树） | task_ids: T-01 | evidence: scope `D:/autostack/plan-artifacts/plan-019/ag-examples/`（REGISTRY.md、t01-inventory.md、机器可读t01-inventory.json、t01_collect_inventory.py）；`python tools/gallery.py validate --all` exit 0（12逻辑项/22入口/许可一致，worktree实测）；漂移实测=20锁文件/19异版引擎commit/20 runner SHA/SDK681全同 | blockers: 无（原T-02/T-03硬门的040/016/017/018已于2026-11-04全部archived，硬门清除——但候选选择仍须T-02逐源核实fc82061c包含面） | next_responsible_role: work（T-02候选冻结）

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-019 / plan_revision: 1 / outcome: pass（合同可审阅；用户启动后T-01可独立盘点），blocked（T-02待040真实交付，T-03完整消费待016/017/018真实交付及必需独立证据） / next: work T-01。0/10。原M2九项/G2九项/G3八项/Gallery12项22入口及全部原变体/oracle/预算保留，未执行同版联验或声称M2-ready；无树/材料scope/源码/锁/资产/生成物/探针/canonical Spec/构建/GPU/OS自动化/agent/发布/标签。

2026-11-03本批规划预检（非实施/独立final）：UI040/AG018/AG019均0..10节、drafting/r1/0-10、10T/9AC/6V-S/1SD，work6/review1/merge3，十任务未勾；依赖DAG无环，040不等016/017，018完整迁移等040，019候选等040、完整同版消费等016/017/018实际交付及必要独立证据。独占取号后两仓活动/archived/archive本地号唯一，UI next041、AG next020。289个所涉本地引用核验286可解析，余3为存量非AG主题036/037导航断链（含共享索引他会话WIP），不属本批、不代写修复；新增/修改AG引用可解析，历史attachments未作为新证据。原verify_g04九require/2d20与3d34及全部原双维对象逐项承接，明确039既有has_behavior:false静态路径与040尚待全链先证的边界，未把它误判为全无混合能力。按metadata/generated/Node活源实算19/22，余g04两维/g05三维；`python tools/gallery.py validate --all`退出0，12逻辑项/22入口/许可一致。本轮AG016/017合同字节和现有源码/消费锁/生成物保持；未创建新树/材料scope/探针/素材/提案canonical Spec，未构建/GPU/OS自动化/创建agent/发布/打tag。规划文档白名单空白检查通过；以上仅规划结构/现有目录验证，不是新作者编辑、统一候选或M2验收go。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | ~~尚无040最终候选及016/017/018完整产品~~ 2026-11-04已清：040=fc82061c、016/017/018/014全部archived含独立final | ~~T-01盘点~~已盘；T-02逐源核实fc82061c包含面后冻结候选，不读tip预填版本 |
| D-02 | 历史同会话final/034相关hold/旧runner不可达/M1标签映射与D-05批门 | T-01逐项适用性/owner/关闭oracle，影响必需验收则保持未就绪；不自动改历史或批准豁免 |
| D-03 | 里程碑真实OS/声学/设备与离线环境 | T-01/02明确原义务/准入/环境，T-04/05据实完成；不自动抢焦点或用静音/注入替实证 |
| D-04 | 统一消费发现公共功能缺陷或需要改变预算/玩法 | T-02/03/04具名停止相关支路/交责任仓另约，当前合同不授权跨仓实现或改分母 |

开工材料唯一`D:/autostack/plan-artifacts/plan-019/ag-examples/`，登记owner/用途/在途；候选ZIP/原始报告/探针/外部B消费者/源码闭包/外置target均此scope，不能散到其它盘符或项目目录。merge必要摘要折Plan后逐项核所有实际输出并删自有scope/构建物；本地发行包须有永久可重建配方/内容身份，不以“发布候选”无限持有缓存。仅具名未解决问题持有owner/理由/关闭条件，同号他仓不动，清树先fresh guard；禁止attachments/第二暂存区/worktree链接/派生JSON。
