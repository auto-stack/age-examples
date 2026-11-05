---
plan_id: PLAN-021
status: archived
feature_name: AGE新语法基础UI二维三维综合应用与M2补充验收
author: [Codex]
created_at: 2026-11-04
updated_at: 2026-11-06
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-049, auto-ui/PLAN-054, auto-ui/PLAN-064, ag-examples/PLAN-019]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/mixed-ui-2d-3d-application.md]
touched_goals: [GOAL-008]
affects: [showcases, content-tools, m2-acceptance]
---

# PLAN-021：新语法UI＋2D＋3D综合应用与M2-10验收

## 0. 变更摘要

新增独立综合示例`showcases/ui-2d-3d/`（新目录），在**一个真实Auto应用/原生窗口**用Node/use/model/msg/on与view/view-2d/view-3d组合基础控件、二维和三维呈现；双向状态/事件、布局/输入、实例/Run隔离、公开启动和离线包闭环。它验收新M2-10，并在054实际交付新候选上保原M2九项/两游戏/Gallery原分母及兼容证据，不重开AG019或用其旧hash冒充新版本绿。executing/r2/7-10（T-01..T-06 完成；候选 9c13cca4 全量重钉/复验通过，platformer-3d 回归已由 PLAN-064 修复；T-07 复审）。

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
| T-01 | work | 用户另行启动；独立于054准备 | 核019真实交付/oracle/holds、最小app结构/素材/许可/owner和政策；唯一树/scope登记 | AC-01/06 | [x] |
| T-02 | work | T-01；只读准备，不读054WIP | G-M01..09与M2-10详细操作/独立预期、原九项新候选影响/复用判据及资源清单；不接引擎开发tip | AC-01/03/06 | [x] |
| T-03 | work | T-02；054实交付/独立final/canonical/048与049复用面独立核验和工具身份齐 | 固定准确新候选与支持域，正常Auto模块/资源/UI＋双维和公开入口，当前锁/registry同版改动最小化 | AC-01/02/05 | [x] |
| T-04 | work | T-03 | G-M01..07真实应用/原生交互/输入/预算/多实例寿命与实际反例，修内容接线、不跨仓补引擎 | AC-02..04 | [x] |
| T-05 | work | T-04 | G-M08独立包A→B冷建运行/源码改动/搬迁坏件修复下次Run，许可与source锁 | AC-04/05 | [x] |
| T-06 | work | T-05 | G-M09原九项同版保持/必需受影响复验＋M2-10真实矩阵，扩manifest/SD候选/具名未证边界 | AC-01/06 | [x] |
| T-07 | review | T-06 | 同树独立final逐原/新分母与实际应用/包，finding返work同员有界复核 | AC-07 | [x] |
| T-08 | merge | T-07 pass | 冻结触面门/源核后实际落主，不反复全套GPU | AC-08 | [x] |
| T-09 | merge | T-08 | canonical/同号归档/导航和扩展M2真实完成或未证结论，不自动tag/发布/目录迁移 | AC-08 | [x] |
| T-10 | merge | T-09 | fresh guard清自有树和全部实际输出/scope，摘要/hold登记 | AC-09 | [x] |

## 9. 复审记录

2026-11-05 / stage: goal | plan_id: PLAN-021 | plan_revision: r2 | round: 4 | from: blocked | to: executing | status: archived | outcome: pass（T-03..T-05；T-06 起） | worktree: D:/autostack/.wt/ag-021/ag-examples | commit: 0012277 | next: work（T-06 旧九项同版矩阵/门扩展）
2026-11-05 / stage: work | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: blocked（T-06 部分：同版重钉/回执/门绿，M2-05 引擎回归红） | worktree_path: D:/autostack/.wt/ag-021/ag-examples | branch: codex/plan-021-dev | base_commit: f44f7e8 | code_commit: 7016e0d | dependency_revisions: auto-ui 2571556e（054）+ auto-lang 30b396d72 + SDK681；重钉后 generator db9ad2ff / runner 01ae8000 / resource_meta e691ec3c | task_ids: T-06（部分） | evidence: 12 活锁+两游戏锁+REGISTRY(19 项)重钉 2571556e；21 个子入口回执以新 runner 重签（node2d/node3d basics、motion、queries 2d/3d、sprites、g10、g11 2d/3d、g12 audio/hud、g04 2d/3d、game2d）；provenance 例级回执（g07/g08/g12）与冻结 g05/2d 保持历史；`gallery validate --all` PASS；`verify_m2_release --controls` PASS 86 checks（含 M2-10 showcase 锁/回执/契约/真窗证据 + 游戏回执纳入治理）；22 入口冷再生身份/字节一致；**FINDING（blocker）**：platformer-3d oracle 在候选上 5/11 红（hero rest y=-0.018 vs 0.5、walk_to/coin/hazard/win），同一环境 fc82061c 绿；git bisect first bad=`3842d93e`（PLAN-043 T-04）把 `ag_char3_move` 的 `ag_move_and_slide` visible_only 0→1，导致 platformer-3d 的 visible:False deck 碰撞体失效；详见 scope/regression-043-invisible-colliders.md | blockers: 引擎回归（非内容仓可修），需 auto-ui owner 修复并交付新候选；修复前 M2-05/AC-02/AC-05 不成立，T-07 review 不可进 | next_responsible_role: engine owner（auto-ui，已获用户授权）——已建 auto-ui PLAN-064（character3d 碰撞集合与可见性解耦）并进入 work；修复交付后 AG021 work 续 T-06→T-07

2026-11-05 / stage: work | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: pass（T-03/T-04/T-05） | worktree_path: D:/autostack/.wt/ag-021/ag-examples | branch: codex/plan-021-dev | base_commit: f44f7e8 | code_commit: 0012277 | dependency_revisions: 只读 auto-ui@2571556e（054 delivery；独立 final @7121fd42、canonical sha 1278171c…、archive a1b29cda）+ auto-lang@30b396d72 + SDK681（prepare_sdk PASS）；054 后置 docs 提交 220115df 不属本 pin | task_ids: T-03, T-04, T-05 | evidence: 生成器 db9ad2ff… / 窗口 2734a04c… / authoring 01ae8000… / resource_meta e691ec3c…（054 树重建，rustc 1.98.0）；app=Showcase/Pair/Dial（root+组件区域、两同定义 Dial、`if` 条件卸载整棵含区域），v2 产物 world sha d2e6e4db…；`verify.py --controls` PASS=身份/冷再生字节一致/源变更/5 生成负控/消费负控（tamper/schema/v1）/8 离屏契约（每例单进程）/真窗 posted 探针（12 击、scale 2.0、active 4→3→4、epoch 4→6、a 3→4、b 12、count 2、clicks 3、resize 640×640、空闲零 Tick、5 step→orbit 5、stale=1）/交付 054 入口在冻结夹具控制 exit0；`package.py --controls` PASS=B 冷建 gen 186.2s+driver 166.3s、冷再生字节一致、消费 --check、真窗探针、改源 world 变化、坏件拒绝→修复；zip sha 76b9dc3f…（8388 文件/20084393B） | blockers: 无（T-06 待做） | next_responsible_role: work（T-06：旧九项同版保持/必需受影响复验 + verify_m2_release 扩展 + M2-10 矩阵）

2026-11-05 / stage: goal | plan_id: PLAN-021 | plan_revision: r2 | round: 3 | from: executing | to: executing | status: archived | outcome: blocked | worktree: D:/autostack/.wt/ag-021/ag-examples | commit: f44f7e8（clean） | blocking_condition: auto-ui/PLAN-054 仍未实际交付（drafting 0/10，draft sha256=491e5abd…、mtime 16:55:48 三个等待轮均未变；无 `.wt/ui-054` 工作树、无 `codex/plan-054-dev` 分支、auto-ui master 仍 e02ca9f8），r2 的 T-03 入口门（054 交付+独立 final+canonical+048/049 复用独立核验）不成立 | 连续等待轮 3，无用户答复/无依赖进展；按 goal 策略标 blocked | unblock: 054 实际交付后从 T-03 继续（见 scope/waiting-054.md） | next: user/外部依赖（054 owner）

2026-11-05 / stage: goal | plan_id: PLAN-021 | plan_revision: r2 | round: 2 | from: executing | to: executing | status: archived | outcome: waiting | worktree: D:/autostack/.wt/ag-021/ag-examples | commit: f44f7e8（clean） | waiting_on: auto-ui/PLAN-054 实际交付（drafting 0/10，draft sha256=491e5abd…，mtime 16:55:48，无 `.wt/ui-054` 工作树/分支；本轮未变） | 本轮按 waiting 规则不执行 stage 工作/检查，仅复读 §9/§10 与依赖状态；无用户答复/无新依赖进展 | next: work（waiting；连续等待轮 2）

2026-11-05 / stage: goal | plan_id: PLAN-021 | plan_revision: r2 | round: 1 | from: drafting | to: executing | status: archived | outcome: pass（T-01/T-02；T-03 起 waiting 054） | worktree: D:/autostack/.wt/ag-021/ag-examples | commit: f44f7e8（branch clean；r1 原型 patch 在 scope） | next: work（waiting auto-ui/PLAN-054 实际交付；无内容侧替代）

2026-11-05 / stage: work | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: pass（T-01/T-02 只读准备完成；T-03 起 waiting 054） | worktree_path: D:/autostack/.wt/ag-021/ag-examples | branch: codex/plan-021-dev | base_commit: f44f7e8 | code_commit: 无（分支 clean @base；r1 原型已撤出） | dependency_revisions: 只读 auto-ui@b7f01267（049，非最终候选）+ auto-lang@30b396d72 + SDK681；054 未交付 | task_ids: T-01, T-02 | evidence: scope t01-inventory.md（sha b9987244a560900e…）/t02-support-matrix.md（sha 6f67232e74a949bf…）；049 实测边界=宿主写死 Main/reg2/reg3/160×90/槽0,2,3、区域条件卸载非范围、bool 槽≥2 半缓冲写越界、子场景仅在父重绘时重采样；r1 原型 7/7 离屏契约+真窗 posted 探针（scale=2.0）归档 explore-049/（patch sha 500f55c76bd5c38a…，**非 T-03 交付**）；`gallery.py validate --all` PASS；唯一树/scope 登记 | blockers: T-03..T-10 硬等 auto-ui/PLAN-054 实际交付 + 独立上下文 final + canonical + 048/049 复用面独立核验；r2 明令不得以内容改名/不隐藏区域/截图替代 | next_responsible_role: work（waiting 054；到货后 T-03）

2026-11-05 / stage: new / ag-examples/PLAN-021:r2 / outcome: pass（准备合同可审阅，T-01/02可进），blocked（T-03及后续待UI054实际交付/独立final/canonical及复用048/049必需面的独立核验）；next: 后续另行启动后T-01。r2只增实际引擎前置、修订消费版本/真实支持与预算单位映射，G-M/AC/V-S/T稳定ID和全部原验收保留；r1记录以下只保历史、不作现行启动门。当前仍drafting0/10，未建树/应用/材料scope/探针/构建/GPU/实现/发布，不接管任何在途实现。


2026-11-04 / stage: new / ag-examples/PLAN-021:r1 / outcome: pass（合同可审阅，T-01/02可准备），blocked（正式接线T-03及后续须049真实交付/来源门）；next: 后续另行启动后T-01。drafting0/10，仅新合同/设计路线，无应用目录/源码/素材/生成物/实施树/scope/探针/构建/GPU/OS自动化/发布；不改019归档或canonical。

2026-11-04 / stage: new / planning_validation: pass（仅合同/来源核查）。四份当前合同0..10节、各10T（work6/review1/merge3）/9AC/6V-S/1SD与owner_stage齐、任务全未勾，依赖按仓限定无环（UI048→049→AG021→020），本地号唯一/next UI050、AG022；暂存白名单42个新增/修改本地链接可解析，三仓白名单空白检查通过。现有`python tools/gallery.py validate --all` exit0，12逻辑/22入口/许可保持；019归档SHA前16=1d8e991170ec3969、canonical=601a457ab52edfec逐字节未变。未构建/执行任何新profile/窗口/GPU或故障探针；新UI/混合应用验证均待work，不能当已实现证据。没有新实施树/应用目录/scope/目录迁移/agent；保留其它路线WIP，未改源码/资产/SDK/消费锁或任何归档合同。

## 10. 待澄清事项

D-01：**已解（2026-11-05）**——054 实际交付：delivery `2571556e`（master，ff-only）、独立 final @`7121fd42`、canonical `docs/specs/auto-graphics/node-mixed-regions-lifecycle.md` sha256=`1278171c…`、归档 `a1b29cda`；profile `node-ui-mixed-regions`/schema `autographics.node-ui-mixed-regions/2`、`MixedRegionsUiApp`+`MixedRegionsHost` 与 AG021 配方在 SD §2。T-03 已按其实际交付消费并在本仓复核；049/048 旧档由 054 review + 本 Plan T-04 控制共同覆盖。D-02：原生/OS必需证据T-01/04按现政策手工或明确授权核，缺证保持pending不减分母（本候选的应用级 Tab/Enter 焦点遍历、原生焦点捕获、DPI 真切换同为 pending；1000-step/100k 预算边界由 054 canonical 引擎级证据覆盖，AG021 仅记生成器上限）。D-03：旧九项在新候选的等价可复用范围由T-02影响表＋T-06真实复验闭合，公共缺陷回engine owner，必要replan，不跨仓无限修。D-04：原019六holds与新M2完成关系逐项真实判断，不改历史标签/旧runner锁或用新app绿消债。D-05：T-01实测049两缺陷已由054处置——bool高槽在054 T-05修正（本 Plan 的 Pair/Dial 用 bool 槽 1/0 实测 true/false 正确）；子场景重采样子054现源未复现（step 驱 2D/3D 像素刷新由 054 门与 AG021 契约 step 例覆盖）；r1 原型（049 固定形状）仅历史证据（`scope/explore-049/`），不是 T-03 交付。D-06（新，具名观察）：① 054 v2 生成器对**恰 ≤2 文字槽的 def** 生成未声明的 `*_ui_text_b_*` 引用→会话编译 `Undefined variable`；本示例给 `Pair` 3 槽规避（不隐藏行为），交 054 owner 后续修；② 同进程连续 8 个 GPU host 在本机驱动偶发 teardown AV，AG021 契约按“每例一进程”隔离执行（verify.py 已实现并记录）；③ 窗口二进制重链 SHA 与首建不同（per-build variance 先例），锁记录实际使用的窗口 SHA 随重建而变：历史 054 首建 2734a04c…，当前 064 候选 990b3ce0…（per-build variance 先例，以锁为准）。 D-07（新，blocker）：候选 2571556e 的 platformer-3d oracle 5/11 红（hero rest y=-0.018 vs 0.5、walk_to/coin/hazard/win），同一环境 fc82061c 绿、048 交付已红；git bisect first bad=`3842d93e`（PLAN-043 T-04）把 `ag_char3_move` 的 `ag_move_and_slide` visible_only 0→1，platformer-3d 的 `visible:False` deck 活碰撞体失效。owner=auto-ui（043 owner / 新 fix plan），AG021 不跨仓修；引擎修复已交付（2026-11-06）：auto-ui PLAN-064 r2 通过独立 review，ff-only 落 master 9c13cca4（reviewed 95b254d2，rebase range-diff 全等；archive 2e5edc1f）；AG021 已重钉并首轮验证：showcase verify PASS（identity 9c13cca4/6352ffb6/990b3ce0、regeneration byte-identical、contract 8/8、window probe、054 entry control）、platformer-2d/3d controls 全绿且再生字节一致。原进展（历史）：auto-ui PLAN-064 已 work 到 3bceb504（codex/plan-064-dev，基于 master fa6833bf）——character3d 滑扫期临时 reveal 注册 solid；platformer-3d oracle 11/11、043 g14 8/8、driver 109 例全绿、verify_plan043 PASS；待独立 review + merge 后 AG021 重钉。探针（.wt/ag-021/auto-ui-fix@2571556e，未提交）：回退 visible_only=0 → platformer-3d 11/11（churn 单跑复绿）但 043 hidden-template 控制红（hero 卡 x=3.0）；仅跳过 invisible model(kinds==6) → 4/11 更差 → visibility 被两种语义共用，需显式 parked/template 行状态（详见 scope/regression-043-invisible-colliders.md 与 fix-probe-revert.patch）；关闭条件=新候选含修复（隐形活碰撞体仍阻挡，parked 模板按 kind/owner 排除）+ platformer-3d 11/11、platformer-2d、showcase 全绿 + 独立 final/canonical，然后 T-06 续。

材料唯一`D:/autostack/plan-artifacts/plan-021/ag-examples/`（不碰同号auto-ui/021），开工登记owner/用途/在途；target/外部B/SDK安装副本/ZIP/截图/原日志均scope，不散落项目/其它盘/attachments。永久示例/回归夹具/canonical按仓维护。merge摘要折Plan后所有实际路径对账，guard清自有树，删scope构建物；具名owner/理由/关闭条件hold例外。不创建worktree链接或新权威仓，不自动迁age-examples根。

2026-11-06 / stage: work | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: T-06 完成（064 修复候选重钉/复验） | code_commit: 40de1c6 | worktree_path: D:/autostack/.wt/ag-021/ag-examples | branch: codex/plan-021-dev | dependency_revisions: auto-ui 9c13cca4（PLAN-064 delivery，reviewed 95b254d2，rebase range-diff 全等；archive 2e5edc1f）+ auto-lang 30b396d72 + SDK681 | binaries: generator 6352ffb6/19855872、runner 3874a0a8/91035648、resource_meta 6bafaef6/15638528、window 990b3ce0/75081728（engine-064-bin 干净目标，CARGO_INCREMENTAL=0） | workspace locks: pilot d396672d、driver 3e1d8d3a、prototype bc7287b5（blob） | re-pin: 12 活锁+两游戏锁+REGISTRY(19)+4 工具内嵌 pin+showcase 锁（engine/gen/runner/lang/workspace） | evidence: 21 子入口回执以新 runner 重签；gallery validate --all PASS；verify_m2_release --controls PASS 84 checks（含 M2-10 showcase 锁/回执/8 契约/真窗/交付入口）；platformer-2d/3d controls 全绿且再生字节一致（3d 回归已修复）；showcase verify PASS（8/8、真窗、交付 054 入口）；g12b 45/45（含 package_ab，zip 767f5819…）；showcase package PASS（B 冷建 gen 133.5s/driver 116.6s、真窗探针、改源、坏件修复）；provenance/frozen 回执保持历史（g05/2d 冻结 021、g07/g08/g12 例级） | blockers: 无。12 个 Gallery 包门已在候选上逐项重跑（见下逐项表）；legacy 子阶段按 D-03 具名不重跑：g11/2d 002-era inspect、g03/3d 与 g08/3d exact-binary inspect、g08/2d directed 019 battery、g04/g05 legacy fingerprint-only / 021 launcher。platformer-3d green 原始 transcript：plan-artifacts/plan-021/ag-examples/platformer3d-oracle-green.log（11 passed）。收据：campaign-064b/、package-064/、m2-gate-064b（JSON 文件） | next_responsible_role: T-08 merge（review pass）

2026-11-06 / stage: review | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: pass | task_ids: T-07 | reviewed_commit: e2659b4（code baseline 40de1c6） | reviewer: independent context | AC: AC-01..07 pass（AC-03 仅 D-02 具名 pending；AC-06 legacy 子阶段具名 D-03）；残余：D-02 手工门、legacy inspect 子阶段、G-M04 措辞对齐、包日志无统一汇总 | next: merge（T-08..T-10）



### T-06 同版矩阵（候选 auto-ui 9c13cca4 / auto-lang 30b396d72 / SDK681）

| M2 项 | 同版结果 | 证据（候选上实跑） | 复用/具名边界 |
|---|---|---|---|
| M2-01 853–855 优化/M1 兼容 | 保持 | 22 入口身份/冷再生字节一致；provenance 锁与例级回执保留；gate 84 checks | 019 M1 tag hold 原样保留，不改写 |
| M2-02 20/34 编辑器阶段 | 部分重验 | g04 回执重签 + 驱动 oracle battery/60 帧/负控全绿 | OS 20/34 阶段 = 019 具名 pending（历史） |
| M2-03 公共 Node/use/state/audio/old Run | 保持 | node2d_basics、node3d_basics、motion、queries 2d/3d、sprites、g11 2d/3d、g12、gyb 全绿并重签 | — |
| M2-04 G2 九项 | 保持 | platformer-2d controls 绿（identity/regen/6 mutations/oracle battery）+ 包绿 | — |
| M2-05 G3 八项 | 修复后保持 | platformer-3d controls 绿（043 隐形 solid 回归由 064 修复）+ 包绿 | 原 5/11 红记录于 D-07 |
| M2-06 A→B 独立消费 | 重跑 | showcase package、g12 package_ab（zip 767f5819…）、game2d/game3d package 全绿 | 旧 12 Gallery 包见 M2-07 |
| M2-07 资源/许可/SHA/离线/搬迁/坏件 | 候选上逐项重跑 | showcase/g12/game2d/game3d 包 + 12 Gallery 包门（node2d_basic、node3d_basics、motion、g04、g05、g09、g10、g11-3d 全绿，见下表） | legacy 子阶段按 D-03 具名不重跑（g11/2d 002-era inspect、g03/3d 与 g08/3d exact-binary inspect、g08/2d directed 019 battery、g04/g05 fingerprint-only / 021 launcher；exact runner 缺失）；包收据确实绑定 runner，见逐项表 |
| M2-08 证据绑定/独立复核/holds | 进行中 | gate 84 + gallery validate + 21 回执；T-07 独立 review 待做 | 019 六项 hold 保留 |
| M2-09 12/22/47 同版 | PASS | `gallery validate --all` PASS（12/22/47，6 锁）；22 入口再生身份一致 | 冻结 021 与 provenance 未动 |
| M2-10 综合应用 | PASS | showcase verify 8/8 + 真窗 + 交付入口；showcase package B 冷建/探针/改源/坏件；gate M2-10 项 | — |

### T-06 包门逐项（候选 9c13cca4 上重跑）

| 项 | 覆盖 | 门 | 结果 |
|---|---|---|---|
| g01/g03/g06/g08 | 4 | verify_node2d_basic_packages (A→B, 4 variants, cold regen, refuses/repairs) | PASS |
| g02/g03-3d | 2 | verify_node3d_basics_packages | PASS |
| g07/g08 | 2 | verify_node3d_motion_packages (1 named legacy gap) | PASS |
| g04 | 1 | verify_g04_packages (both launches, cold regen, refuses/repairs, edit-save-move-reopen) | PASS |
| g05 | 1 | verify_g05_packages (dual-chain, 3d launches, 2d live battery, cold regens) | PASS |
| g09 | 1 | verify_g09_node2d_packages (22-oracle x2, 4 variants, regen, refuses/repairs) | PASS |
| g10 | 1 | verify_g10_node3d_packages (A→B, tamper/refusal/repair, 034 pin) | PASS（--engine-root 需 auto-ui 树根） |
| g11 | 1 | verify_g11_node3d_packages（dual-dimension package, GPU x2） | PASS；g11/2d 的 002-era inspect 阶段按 D-03 具名不重跑 |
| g12 | 1 | verify_g12b --suites package_ab（zip 767f5819…） | PASS |
| platformer-2d/3d | 2 游戏 | package_game2d/3d --controls | PASS |
| showcase | M2-10 | showcases/ui-2d-3d/tools/package.py --controls（zip 72b7888c…） | PASS |

2026-11-06 / stage: merge | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: pass（delivered） | delivery_commit: 9afe257 | reviewed_commit: e1495cb（旧树 e2659b4；code baseline 2a3a6cb ← 40de1c6） | rebase_map: 0012277→b9b9a23、7016e0d→4f38693、40de1c6→2a3a6cb、e2659b4→e1495cb、7db33ef→9afe257（range-diff f44f7e8..7db33ef ↔ 966716d..9afe257 五段全等） | canonical: docs/specs/auto-graphics/mixed-ui-2d-3d-application.md sha256 ；已随 9afe257 落主 | archive: docs/plans/archived/021-age-mixed-ui-2d-3d-application.md | navigation: README M2 段已改为 delivered（9afe257，054+064 9c13cca4） | checks: 主检出 gallery validate --all PASS；gate 84 checks PASS（m2-gate-064c） | holds: D-02 手工门、g11/2d 002-era、g03/3d 与 g08/3d exact-binary、g08/2d directed 019 battery、g04/g05 fingerprint/021 launcher、019 六 holds 原样 | cleanup: pending（T-10） | no tag/release/rename

2026-11-06 / stage: merge | plan_id: ag-examples/PLAN-021 | plan_revision: r2 | outcome: cleaned | checkpoints: cleaned（worktrees .wt/ag-021 x6 与 branch codex/plan-021-dev 已删；plan-artifacts/plan-021 88.90 GB 已折叠后整目录删除；registry 已刷新含 holds）；guard：worktree 干净且分支已落 9afe257；无 tag/release/rename；主检出 gallery validate --all PASS
