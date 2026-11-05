---
plan_id: PLAN-021
status: drafting
feature_name: AGE新语法基础UI二维三维综合应用与M2补充验收
author: [Codex]
created_at: 2026-11-04
updated_at: 2026-11-05
plan_revision: 2
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-049, auto-ui/PLAN-054, ag-examples/PLAN-019]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/mixed-ui-2d-3d-application.md]
touched_goals: [GOAL-008]
affects: [showcases, content-tools, m2-acceptance]
---

# PLAN-021：新语法UI＋2D＋3D综合应用与M2-10验收

## 0. 变更摘要

新增独立综合示例`showcases/ui-2d-3d/`（新目录），在**一个真实Auto应用/原生窗口**用Node/use/model/msg/on与view/view-2d/view-3d组合基础控件、二维和三维呈现；双向状态/事件、布局/输入、实例/Run隔离、公开启动和离线包闭环。它验收新M2-10，并在054实际交付新候选上保原M2九项/两游戏/Gallery原分母及兼容证据，不重开AG019或用其旧hash冒充新版本绿。drafting/r2/0-10，仅规划。

[引擎组合设计](../../../auto-ui/docs/design/autographics/m2-mixed-ui-2d-3d-composition.md) · [本仓综合应用设计](../design/mixed-ui-2d-3d-application.md)。

## 1. 目标

- 易读正常Auto源码：root UI与局部model/msg/on内聚，2D/3D内容/可复用组件通过普通use拆模块，具名资源/事件，无手填数字绑定，无Rust业务。
- 单窗口可看见真实文字/按钮和两个真实渲染区域；UI→Auto→2D/3D，局部图形交互→UI；同定义两个组件独立状态，同一应用多出口不重复Tick。
- 原生输入、resize/DPI/焦点、条件挂卸/Stop/新Run、坏件恢复/源码修改和独立离线包可真实复验；M2-10有明确正反例和独立final。
- 最终同版候选及原M2-01..09保持/适用性有可审阅矩阵；019原交付及holds不被改写为全面M2完成。

非目标：新增引擎/语言实现、替两游戏重做玩法、扩大Gallery逻辑ID/22入口/47变体、生产全套UI/主题、复杂文本编辑/IME、任意UI三维网格采样/多窗口、跨端/ACE/AOT/ECS、目录更名020、远端发布/自动tag或省原预算/验收。

## 2. 架构方案

内容仓只写正常Auto应用/必要自有小资产、manifest/固定引擎锁与本项目run/verify/package配方，消费auto-ui/054实际交付新候选（含048/049兼容与独立核验）。不追开发tip、不复制UI业务或修引擎。拟唯一实施树`D:/autostack/.wt/ag-021/ag-examples`、`codex/plan-021-dev`；实际消费前同组auto-ui/auto-lang只读固定交付源；不创建链接/第二内容权威树。本轮不建树。

项目位于新增`showcases/`综合应用区；examples/仍12逻辑项22入口的小Demo，games/仍两完整游戏，不伪装G13或借新增示例改变原迁移分母。计划仍共用本仓本地号。公开入口和离线包从项目源闭包定位，不暗依其它示例目录/生产者target。

## 3. 技术栈

Auto Node/use/具名资源与048/049已交付基础UI/有限嵌入及054待交付组件区域能力，固定SDK681/源码构建身份；可复用已有`tools/{gallery,gallery_node_authoring,verify_m2_release,package_m2_release}.py`的验证/锁/打包帮助和两游戏的项目独立组织方式。不造通用内容平台。拟新公共命令`python showcases/ui-2d-3d/tools/run.py --engine <已验引擎>`、`verify.py --controls`、`package.py --out <scope>`（均未来T-03..05创建/冻结，当前不存在，不称已运行）。

## 4. 需求分析与背景调查

2026-11-05 r2：用户授权规划下一批。049已delivery b7f01267、Spec SHA前16=8967cc6c8cf87f0a，但明确不支持非root区域/条件挂卸代次，MixedHost仍依固定reg2/reg3/Main#布局key；048/049 final均记实现同会话。这些不足不能靠内容改名/不隐藏区域/新截图代G-M07关闭。新增UI054先补实际公共接线并在独立上下文核新候选与复用必需面，AG021 T-03硬等其真实交付；T-01/02仍可独立准备。r1原合同hash前16=674c2848101dda36保Git来源，G-M01..09/AC-01..09/V-S01..06/T-01..10及原玩法分母不减。当前048/049归档/canonical不改，也不倒签旧复审；新候选来源以054实际交付后冻结。

2026-11-04用户明确M2应含新语法下基础UI/2D/3D同应用，授权先核查/改设计路线/分仓规划，不实施新计划，不打断019。核验时019已独立完成：delivery3daf2eb/独立R2绑定65cee42/归档与guard清树/全部scope删；最终收据是“原合同边界内本地候选就绪，不称M2完成”，OS20/34、M1标签映射、历史review、批门/旧runner等holds仍具名。

AG基线be3e861，019 canonical `docs/specs/auto-graphics/m2-unified-release.md` SHA256=601a457ab52edfec499873fe0caf975580844cbd0dc6873f09de21fb80d39ceb。其engine=fc82061cd12a77b8422c4d4b47d5862ee9af7b37、lang=2f558fc93f7a287307cab001d48f9fe4966f9eb9、SDK7b987ca8…681；12逻辑/22入口/47变体和两游戏，019工具gate77/77及离线配方是基线，不预填054新engine/runner/generator SHA。

已读本仓`docs/specs/auto-graphics/m2-unified-release.md`和两`games/platformer-*.md`、`docs/design/games-and-demos.md`，UI `node-authoring-consumption.md`/有限双出口Spec及048/049合同；目前没有Node混合UI综合应用Spec。源SHA256前16：019归档1d8e991170ec3969、verify_m2_release85984e01f865581e、package_m2_release537d22b30b9e4d28。r1调查时UI基线2a830d6c的NodeDecl无普通view、原Iced demo业务为Rust；这些是2026-11-04历史观察。r2以本节新增e02ca9f8/已交付048与049及054缺口核查为当前依据，不把旧“尚未交付”当现状。

## 5. 详细设计

T-01/02可独立做原素材/合同/界面与测试数据准备，固定019原oracle/原hold和依赖证据清单，不能用引擎WIP提前接线；T-03正式源码接线与之后验证硬等054实际交付/独立上下文final/canonical/048与049复用面独立核验/真实工具和SDK来源。缺口回引擎owner，不在内容仓写解释器/Rust行为或私改SDK。

示例最小结构：`src/app.at`含root model/msg/on和普通UI view；`src/{world2d,world3d,controls,resources}.at`按实际054交付语法拆分。root UI row/column放文字、动作按钮及view-2d/view-3d；两个同定义计数组件分别实例化。至少“推进/复位”类按钮由作者Auto事件修改共享应用状态，二维图元位置和三维几何变换同时可见；两个区域的局部输入各能回传状态，UI显示当前目标/计数。所有业务由Auto执行，允许引擎代管平台焦点/控件输入，但不能Rust硬编码示例名或数值。

UI文字包含静态中文标签和动态整数/布尔格式化；普通资源为自制小图元/网格/必要字形与许可闭包，固定版本。布局变化/窗口resize至少一个DPI对照，实际viewport/scissor与点击坐标一致；只在命中/获焦区域处理图形动作，已被按钮消费的输入不穿透；Tab/Enter可激活按钮。一个逻辑步更新每owner一次；同定义实例A/B局部值不串，重绘/布局不额外Tick。挂卸一区域不误销毁另一区合法owner，Stop/新Run屏蔽陈旧输入；不增加Life.Frame或复杂文本输入。

固定G-M01..09原义务：01新语法/模块/具名引用；02同窗三类真实内容；03 UI→Auto→双场景；04 两图形局部输入→UI与焦点不穿透；05 双实例隔离/一次Tick；06 布局/resize/DPI/剪裁；07 条件挂卸/Run/错误恢复与资源owner；08 冷包A→B/真实源码修改/坏件修复后Run；09 原M2-01..09同版兼容矩阵＋M2-10实际证据/独立final。不能用多个进程/外部窗口合图或将HUD当按钮代02/03/04。

预算按实际profile分别记账：原game的32credits/同owner回调、8状态Node/128行/物理32保持；新UI/混合档原1000 VM steps/回调/累计100k、8实例/32元素/def/4文字槽×64B/队列64及054明确活区域域保持。steps、credits与时长不同单位，不把旧game费用泛化为UI档或静默抬额。样例规模在T-02清单、T-03消费054实际支持表核；最高合法轨迹与容量反例分开，不靠隔帧跳过模块/丢消息满足预算。

**新候选和旧验收**：019及其旧commit/锁/回执在Git原身份永久保留，不改归档合同/canonical或历史源。T-03选择054实际交付候选作为扩展M2最终候选，活项目新锁/registry与manifest需按实际消费显式更新（不自动追tip），新app、两游戏与Gallery纳入最终同版集；原profile/API不偷升级。T-02/06按旧代码→新代码/来源/输入逐项对照，原oracle未变且输入/实现/配置身份等价可证的才具名复用019证据，标旧版本证据而非重签新hash；受影响或等价无法证明的门在新候选真重验。沿019工具增量扩manifest支持新app和M2-10，不把仅77/77结构门代替实际运行。原两游戏/22入口及必需变体不删，旧021冷冻负控/provenance保持既定分类。若无法在本合同触面内证明原必需行为/预算保持，具名交引擎修复/必要重规划，不无限扩修或宣布M2完成。

**包与身份**：新综合项目单项包含完整src/源模块、生成产物/identity、资源/许可、准确固定引擎/SDK源闭包与可复建工具配方；沿019离线模式(b)前提（已具toolchain和registry缓存）明确声明，不假装裸机无工具可运行。B无A源根/target/网络/其它项目，真实冷建/启动，改Auto业务重启有变化。坏模块/图映射/资产/半写identity受控拒绝，精确修复后下一相同公开入口Run恢复，不能只修JSON后看文件存在。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/mixed-ui-2d-3d-application.md | 无同应用综合例→固定054实际交付新候选/原九项保持＋新增M2-10/G-M01..09、包/操作/实际覆盖与holds | 明确基础UI混用能力而不重签019 | AC-01..06 |

原019 OS20/34、旧runner/历史同会话review/M1标签与批门等，在T-02/06逐项登记实际输入/owner/关闭oracle及是否当前必需；必需而未证就保持M2未就绪。历史记录保留、可证等价复用与正式豁免是不同结论，不能因019已归档自动免除；M1标签不得重打/改SHA。AG020更名不属M2功能完成门，不等M3/M4才判M2。

## 6. 测试设计

实施者自检后同树独立上下文final，不开第二review树；new不创建agent。拟新`showcases/ui-2d-3d/tools/verify.py --controls`、项目冷包门与现有`python tools/verify_m2_release.py --controls`增量；T-03..06使新增命令可运行，当前全未执行。只跑修改触面/必要旧消费者；最终同版集门需要时在一次明确M2收口窗口跑原必要并集，不将每修复/merge变全AG套件，不能靠省原oracle过关。GPU/焦点/重门单实例；原OS政策保持，必需按钮/Tab/焦点/resize真窗口由手工脚本或另有授权自动化，离屏注入分层报告，不能冒称真OS。

| case | AC | owner_stage | 实际入口/数据与可区分oracle | 边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | G-M01..03，run真实窗口：按一次按钮Auto状态+1、二维位移/三维变换/文字一致；改源增量再Run变2；真实几何/控件结构和像素双核 | 不准Rust业务、截图/外窗合成 |
| V-S02 | AC-02/03 | work | G-M04..06，区域点击/Tab-Enter/resize/DPI与越界，焦点目标回传UI；按钮消费不漏到场景，非命中区无事件；独立预期坐标/像素 | 原生/离屏分别取证，不能猜固定屏幕坐标 |
| V-S03 | AC-03/04 | work | G-M05/07，两个同定义A两次/B一次保持2/1；N Tick=N推进；挂卸/重排/20轮Stop-Run、旧消息拒绝、last-owner计数 | 模块/视图不复制owner/配额 |
| V-S04 | AC-04/05 | work | G-M07/08，真实profile budget正边界/超界，篡改闭包/错view/资源/代次拒绝，恢复后下一公开Run绿；A→B无旧根/网络冷再生启动 | SDK681/source/tool lock严格，不假装当前tip |
| V-S05 | AC-05/06 | work | G-M08，package A→B冷建/启动/真实改源码/再Run、缺件坏件拒绝和修复，独立项目闭包不读examples/其它游戏 | 模式(b)toolchain/cache前提显式，非空机安装器 |
| V-S06 | AC-01/06 | work | G-M09，扩展verify_m2_release真实篡改负控，M2-01..10逐条/旧两游戏22入口47变体同版身份/新旧证据等价与受影响重验，SD候选/hold表 | 019原记录不变；未证必需门不称M2完成 |

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 054准确来源及048/049复用面独立核验与正常新语法模块/具名引用同应用三呈现齐，G-M01/02/09 | V-S01/06 |
| AC-02 | work | G-M03/04双向Auto状态和真实UI/双场景交互正确，无Rust业务替代 | V-S01/02 |
| AC-03 | work | G-M04..06输入/焦点/布局/多实例/一次Tick有真实可区分证据 | V-S02/03 |
| AC-04 | work | G-M07寿命/故障/原预算/资源owner正确，旧事件与坏件受控且下次Run恢复 | V-S03/04 |
| AC-05 | work | G-M08公共启动/冷包/修改源码/独立搬迁恢复完整闭环，真实来源闭合 | V-S04/05 |
| AC-06 | work | G-M09及M2-01..10真实矩阵/同版候选/原分母/具名旧限制与SD齐；新必需证据不足不能pass | V-S05/06 |
| AC-07 | review | 同树独立final逐AC/SD/源及实际应用/负控复核pass，finding同员复核 | T-07 |
| AC-08 | merge | 冻结门/身份核后落主，canonical/同号归档/扩展M2真实结论，020时机引用更新 | T-08/09 |
| AC-09 | merge | 全实际输出对账/摘要折Plan/guard清树/scope构建物清理、hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；独立于054准备 | 核019真实交付/oracle/holds、最小app结构/素材/许可/owner和政策；唯一树/scope登记 | AC-01/06 | [ ] |
| T-02 | work | T-01；只读准备，不读054WIP | G-M01..09与M2-10详细操作/独立预期、原九项新候选影响/复用判据及资源清单；不接引擎开发tip | AC-01/03/06 | [ ] |
| T-03 | work | T-02；054实交付/独立final/canonical/048与049复用面独立核验和工具身份齐 | 固定准确新候选与支持域，正常Auto模块/资源/UI＋双维和公开入口，当前锁/registry同版改动最小化 | AC-01/02/05 | [ ] |
| T-04 | work | T-03 | G-M01..07真实应用/原生交互/输入/预算/多实例寿命与实际反例，修内容接线、不跨仓补引擎 | AC-02..04 | [ ] |
| T-05 | work | T-04 | G-M08独立包A→B冷建运行/源码改动/搬迁坏件修复下次Run，许可与source锁 | AC-04/05 | [ ] |
| T-06 | work | T-05 | G-M09原九项同版保持/必需受影响复验＋M2-10真实矩阵，扩manifest/SD候选/具名未证边界 | AC-01/06 | [ ] |
| T-07 | review | T-06 | 同树独立final逐原/新分母与实际应用/包，finding返work同员有界复核 | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结触面门/源核后实际落主，不反复全套GPU | AC-08 | [ ] |
| T-09 | merge | T-08 | canonical/同号归档/导航和扩展M2真实完成或未证结论，不自动tag/发布/目录迁移 | AC-08 | [ ] |
| T-10 | merge | T-09 | fresh guard清自有树和全部实际输出/scope，摘要/hold登记 | AC-09 | [ ] |

## 9. 复审记录

2026-11-05 / stage: new / ag-examples/PLAN-021:r2 / outcome: pass（准备合同可审阅，T-01/02可进），blocked（T-03及后续待UI054实际交付/独立final/canonical及复用048/049必需面的独立核验）；next: 后续另行启动后T-01。r2只增实际引擎前置、修订消费版本/真实支持与预算单位映射，G-M/AC/V-S/T稳定ID和全部原验收保留；r1记录以下只保历史、不作现行启动门。当前仍drafting0/10，未建树/应用/材料scope/探针/构建/GPU/实现/发布，不接管任何在途实现。


2026-11-04 / stage: new / ag-examples/PLAN-021:r1 / outcome: pass（合同可审阅，T-01/02可准备），blocked（正式接线T-03及后续须049真实交付/来源门）；next: 后续另行启动后T-01。drafting0/10，仅新合同/设计路线，无应用目录/源码/素材/生成物/实施树/scope/探针/构建/GPU/OS自动化/发布；不改019归档或canonical。

2026-11-04 / stage: new / planning_validation: pass（仅合同/来源核查）。四份当前合同0..10节、各10T（work6/review1/merge3）/9AC/6V-S/1SD与owner_stage齐、任务全未勾，依赖按仓限定无环（UI048→049→AG021→020），本地号唯一/next UI050、AG022；暂存白名单42个新增/修改本地链接可解析，三仓白名单空白检查通过。现有`python tools/gallery.py validate --all` exit0，12逻辑/22入口/许可保持；019归档SHA前16=1d8e991170ec3969、canonical=601a457ab52edfec逐字节未变。未构建/执行任何新profile/窗口/GPU或故障探针；新UI/混合应用验证均待work，不能当已实现证据。没有新实施树/应用目录/scope/目录迁移/agent；保留其它路线WIP，未改源码/资产/SDK/消费锁或任何归档合同。

## 10. 待澄清事项

D-01：049虽已交付但存在上述支持与复审边界；054未交付，准确语法/CLI/协议/新候选hash、预算映射及独立核验待T-03核，不能由内容猜能力。D-02：原生/OS必需证据T-01/04按现政策手工或明确授权核，缺证保持pending不减分母。D-03：旧九项在新候选的等价可复用范围由T-02影响表＋T-06真实复验闭合，公共缺陷回engine owner，必要replan，不跨仓无限修。D-04：原019六holds与新M2完成关系逐项真实判断，不改历史标签/旧runner锁或用新app绿消债。

材料唯一`D:/autostack/plan-artifacts/plan-021/ag-examples/`（不碰同号auto-ui/021），开工登记owner/用途/在途；target/外部B/SDK安装副本/ZIP/截图/原日志均scope，不散落项目/其它盘/attachments。永久示例/回归夹具/canonical按仓维护。merge摘要折Plan后所有实际路径对账，guard清自有树，删scope构建物；具名owner/理由/关闭条件hold例外。不创建worktree链接或新权威仓，不自动迁age-examples根。
