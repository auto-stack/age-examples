---
plan_id: PLAN-023
status: archived
completion_kind: delivered
feature_name: AGE M2俯视二维组合与AV A2R同源示例
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-12-03
plan_revision: 5
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-058, auto-ui/PLAN-103, auto-lang/PLAN-981, auto-lang/PLAN-1189, auto-lang/PLAN-1193, ag-examples/PLAN-022, ag-examples/PLAN-021, ag-examples/PLAN-026]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/m3-topdown2d-example.md]
touched_goals: [GOAL-008]
affects: [m3-examples, topdown-content, offline-package]
---

# PLAN-023：AGE M2俯视移动、查询与精灵组合示例

## 0. 变更摘要

2026-12-03 r5当前（有界修订，目标/AC/任务ID/仓库范围不变）：`auto-ui/PLAN-103` 已归档 8/8（合入 `a3114d22`，SD-01 落 canonical `node2d-topdown-composition.md` `b16af1b0d49590f2`），其依赖的 `auto-lang/PLAN-1189`（AC `image2d.png` 准入）与 `auto-lang/PLAN-1193`（A2R PNG 准入、`a2r.hook.result.v1`、`age.instance.dispatch.v1`）均已归档，`D-04` 负轴 sweep 已在 `gfx_host_arms.rs:193-197` 修复。原 D-05 三处上游缺口全部解除。本修订把 AC/A2R 阶段的执行入口改为消费 PLAN-103 §「AG023 三端消费与冷包配方」，T-03..T-06 恢复可执行；AV 阶段证据保留但其中受源/引擎重钉影响的部分标记待复验。进度仍 2/10。

2026-11-11 r3当前：AG026已11/11签章，M1原必需门已闭。消费UI058正式交付及981/SOURCE/SESSION/RUST和所用LANGUAGE A切片正式来源，不等981整包B归档。原10任务/10AC/7验证行及最低样本/预算保留，国风完整首切片由AG029承接，光影AG030/联合AG031分责；本小例不扩种田/存档/素材范围，0完成、仅规划。

历史修订：2026-11-09 r2：归入[合并AGE M2](../../../../auto-ui/docs/design/autographics/age-three-milestones-and-ace-m2.md)二维线，消费UI058中立图形服务与981共同作者链，补同一Node源/资源的AV开发运行与A2R真实编译运行。原10任务/最低样本/图形预算/原M1兼容分母保留，新增AC-10/V-S07；旧文件名及拟目录m3仅为历史路径，不新增计划或批量更名，仍drafting、0/10，仅规划。

新增独立小示例`examples/m3/topdown-2d/`（拟新目录），固定消费UI058实际交付的俯视组合作者能力。正常Auto模块表达一个Player、两个障碍、两个同定义交互物、移动碰撞/最近交互与方向精灵，公开启动/源码修改/独立离线包闭环。不实现完整种田游戏。见[下一批设计](../../../../auto-ui/docs/design/autographics/m3-next-wave-execution-order.md)。本轮只规划。

## 1. 目标

提供可读的Node/use/具名PNG帧资源/model/msg/on/Life.Tick示例；两个Target自身持状态/事件，不将局部逻辑集中为一串Rust或整数ID。四/八向同速、停墙/最近目标/超距与双实例隔离、同Tick精灵正确且改Auto速度后真变化；重启恢复初态，坏件修复后相同公共入口可再Run。

不含种植生长收获完整业务、存档/背包、tilemap/大地图、声音/HUD/混合UI、2DHD、复杂相机/多角色或跨端。当前M1原Gallery12逻辑项/22入口47变体与两游戏验收/锁不变，本M2增强小例单独身份/分母，不能改旧all验证口径宣布M2全完成。国风第一可玩切片已由AG029冻结为独立drafting合同，本小例不替代。

## 2. 架构方案

内容归本仓，仅正常Auto源码/自制小资源/资源许可/metadata、项目run/verify/package配方；公共引擎/SDK只读、不跨仓修缺口。拟唯一树`D:/autostack/.wt/ag-023/ag-examples`，分支`codex/plan-023-dev`，固定依赖组内源或显式只读主路径，无链接。若020在此Plan执行间完成更名，按其真实根/同仓身份更新路径，不重建仓/号源。

## 3. 技术栈

复用已有`tools/gallery.py`/`gallery_node_authoring.py`及两游戏的独立源闭包/离线模式(b)配方；现有工具尚无本增强入口，T-03新增最小项目命令`python examples/m3/topdown-2d/tools/run.py --engine <已验交付根>`、`verify.py --controls`、`package.py --out <scope>`（未来入口，当前不存在/未跑，m3为历史路径名）。不复制旧平台游戏专用state/pose约束冒通用作者模型，不建通用内容管理系统。

## 4. 需求分析与背景调查

2026-12-02执行授权（`/goal 完成计划AG-023`）：用户通过 `/goal` 授权按 `/auto-plan-goal` 交付 `PLAN-023` 全链（workTree 创建/实施/独立复审/阶段合入）。前置实测核验（详见 `D:/autostack/plan-artifacts/plan-023/ag-examples/t01-t02-prep.md`）：`AG026`(`ea0fc59`)、`AG022`(`9a2f2c59`, spec `732df14d...`)、`AG021`(`9afe257`)、`auto-ui/PLAN-058`（r8 AV 面已归档 `c50c5ff3`，canonical `node2d-topdown-composition.md` `de0ef3c9eb8dff27...`）、`auto-lang/PLAN-981`（已归档，含跨模块 `ForNode` `3047b3481`）与 `M2A-08` 均已落主；**AV先交阶段前置全部齐备**。AC/A2R 阶段存在上游源码实测缺口：`auto-ui/PLAN-103`（承接 UI058 r8 转移的 AC/A2R 格、双后端配方与 `IF-TOPDOWN-TOUCH-ROUTE`）仍 `drafting 0/8`，`ace-a2x-rust/src/lower.rs:1458-1469` 拒 AGE host op `VT::Str` 形参，`ace-native/src/acmod_host.rs:392-431` 缺 `image2d.png`。按 §5「2026-11-17 当前阶段合同」先行交付 AV 阶段并保留唯一树，不跨仓代修、不以 AV 冒充 AC/A2R。

2026-12-03执行授权续（r5）：用户确认 `PLAN-103` 已归档并要求核对依赖、随后回复「继续」。沿用 2026-12-02 的 `/goal 完成计划AG-023` 授权范围（同一唯一树、同一目标与 AC、不跨仓改写）继续交付 AC/A2R 格；原 §10 D-05 的 A/B/C 裁定因上游已交付而不再需要，按 A 的既定路径（本树补 AC/A2R 格）执行。本轮只修订计划，未改代码。

上游实测事实（2026-12-03，只读）：`auto-ui` 主线 `ed7f9201`；配方工具 `experimental/autographics-auto-driver/tools/verify_plan103_dual_backend.py`（模式 `autographics.plan103.cold-bundle/1`）；canonical 配方节「AG023 三端消费与冷包配方」；持久工件 `D:/autostack/plan-artifacts/plan-103/{ac-prebuilt,a2r-prebuilt,ag023-cold-bundles}`；本机 `rustc 1.98.0 (88d9e12ae 2026-08-18)` 与配方一致。上游预编译模块绑定 UI058 夹具源（`Player`/`Target`，`main.at` `d39b786ee9850114…`），**不能**用于本包 `Scout`/`Lantern` 源，本包须自行预编译。`auto-ui` 主线 `sdk/overlay/overlay.json` 现锚定 `auto-lang e314e67b82`（1934 文件），与配方文本所记 `534855a917` / `1927 overlay` 不同，见 D-06。

2026-11-11当前授权：用户要求修正过时规划状态/981计数，并将国风首切片、正式光影与联合验收细化为可执行合同，复用已交研究、不重复立项；本轮只修改规划/导航，不启动实施、建树、制作素材、构建、运行或发布。既有其他会话WIP与归档/当前Spec保留。

用户2026-11-05授权下一批计划和状态/顺序，该轮未实施。以下2026-11-05观察为历史：AG主7aec742、019旧候选3daf2eb，两完整游戏/22入口已交付；AG021 executing/r2/2-10等待054，AG022 drafting0/10无需求/容量结论。UI058为本轮新草案，不把API/profile/字节hash提前写成既定实现。已读019 canonical、两游戏Spec、AG022合同、UI021/022/032支持域；本仓无本M3俯视内容Spec，SD拟新增，当前不写canonical。

2026-11-08的M2规划暂停为历史；2026-11-09用户提出合并M2/M3、并行ACE支持与2D/3D增强，本轮恢复规划修订但未授权素材/先证/实现/构建。055/AG022/AG021均已交，只复用研究和原oracle；UI058/981未交，不能拿旧SDK固定锁冒新链。正文原M2必需门均指当前AGE M1；最终依据AG026及实际残余债务收据，不能等待合并M2最终签章形成循环。

## 5. 详细设计

### 2026-11-17 当前阶段合同（优先于下文旧双端排期，原验收不减）

统一执行[三路线strategy](../../../../auto-lang/docs/design/strategy/age-m2-three-route-strategy.md)及[引擎扩展设计](../../../../auto-ui/docs/design/autographics/age-m2-engine-extension-contract.md)。本轮只修订计划，未启动/恢复实施，不新增完成项；原任务ID、已完成证据、最低样本、独立oracle、容量/许可/资源/冷包和最终产品义务全部保留。

| 阶段 | 最小正式前置/本包结果 | 勾选与后续责任 |
|---|---|---|
| AV先交 | M2A-08、本包所用981源/Schema/typed服务/SESSION端口及上游**AV正式子面**；中立算法/只读准备仍按原先行条款。先以同一普通Node源运行原各V行的AV格，真实GPU/交互/错误/资源/冷包及独立oracle齐 | 同树停写独立phase复核→按owner正式fold交IF-AGE-GFX-AV/G2或G3（含本包号/源/资产/接口/SDK/实际运行身份）；AV格齐不提前勾含其它端的原完整任务。保唯一树/resync，不清树、不冒整包归档 |
| AC随后 | UI-W2-AC、本包AV正式来源、1068/T-04与981 LANGUAGE/FUSION所用AC域端口；沿既有公共owner接同源AC真实机器业务/同host，复用AV输入/原独立oracle | 1068/981生产机器接面，本包消费并补原各V行AC格、真实包/失败恢复，独立phase复核/fold交IF-AGE-GFX-AC/G2或G3；不得用AV或A2R代AC |
| A2R最后 | UI-W3-A2R、本包AC正式来源及981 RUST/FUSION所用A2R域端口 | 保原AV/A2R全部承诺，实际生成/rustc/最终包，补原各V行A2R格后交IF-AGE-GFX-A2R/G2或G3。原整项work、final review/merge/归档只能在所有适用格闭合后勾 |

上游“正式交付”在本包**当前阶段**指对应AV/AC/A2R子面，不反等上游整包归档；不得用未审WIP顶替。UI-W1/2/3签原UI/Widgets分母，不等待本包或新引擎扩展；本包也不等AG031或AutoForge最终签章。原已有A2R能力可复用同身份证据，不要求每次AV开发重编；新增A2R完整证明留第三波。原始G2/G3输入不因后端切换改写为Rust业务或缩减功能。

T-01/02可按后续实施指令先准备作者意图、操作/oracle、素材许可/闭包清单；不在本轮实际制作。T-03实际源码接线等AG022已交输入、UI058正式交付/独立final/canonical和981所需A切片（SOURCE/SESSION/RUST及所用LANGUAGE）的独立复核/落主来源、版本化能力及host ABI、AV入口/A2R构建链，和AG026原M1必需门关闭收据。稳定合同只供准备，不追tip，不复制Rust玩法、旧Node生成器或自建语言后端；缺口回相应owner。UI058先消费981，本内容不成为981反向前置。

目录拟`src/{main,player,target,resources}.at`和必要小atlas；一个Player/两障碍/两个同定义Target，根/Player/两Target局部状态≤8总包络；自由命名和正常use，作者不手写行/slot ID。地图与对象布局在T-02按最小支持和AG022冻结小范围，原callback32credits/128行等不抬，不能通过删一个目标或关闭移动隔帧触发省额。一次sweep停墙，不把自动slide加入原能力承诺。Target当前最近且在范围时才接收事件，同距按已冻结稳定序；先后对A两次/B一次，各自状态2/1，不串到另实例。朝向/停走帧由Auto决定，GPU位置与查询同Tick；改源速度/局部事件后重新Run有真实可区分变化。

T-04真实Auto/受控输入＋GPU oracle并验证公共窗口运行，原生与fixture输入分层不冒充；T-05在模式(b)的工具链/registry缓存明确前提下冷包A→B，B无生产者根/target/网络/其他项目依赖，真再生/启动/改源码/坏源或坏图集拒绝→修复→下次同入口Run恢复。素材用自制可重建小PNG/帧表并随Git，许可/实际SHA齐；无大资产下载。

永久原M1 catalog/locks/metadata和原G项数量不变；本例metadata明确milestone=AGE-M2，历史m3路径不代表第三阶段，单项打包。必要共享工具改动须显式可选增强入口，旧`gallery.py validate --all`仍核原12/22，不靠扩大旧分母替本例验收。新增包/命令与独立预期由T-03实际建立；M2国风首可玩切片由AG029独占，仍待实施验收，不能从本例绿推导种植闭环或2DHD完成。

同一作者源/资产快照分别走AV与新A2R，T-03补现有拟议run/verify/package入口的后端选择与身份字段；T-04实跑A2R→Rust编译→运行及独立oracle，T-05在原源码冷包闭包中可重建两路径。工具链只属构建端条件；本小例不自动扩成AG028式两款独立便携游戏发行，不用AV包/旧VM包冒A2R。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/m3-topdown2d-example.md（历史路径名） | 无本增强例→合并M2正常Node同源AV/A2R最小例/源码冷包与实际边界，原M1目录不变 | 正常Auto作者与分仓可验证交付 | AC-01..06/10 |

### 2026-12-03 AC/A2R 阶段执行入口（r5，优先于下文旧双端排期；原验收不减）

依据 `auto-ui` canonical `node2d-topdown-composition.md` §「AGE 作者面与跨后端合同」与 §「AG023 三端消费与冷包配方」。本包只消费，不跨仓改写；下列事实分「已观察」与「待 work 探针确认」。

| 项 | 内容 | 性质 |
|---|---|---|
| 引擎基线 | `--engine` 指向 `auto-ui` 主线检出（≥ `a3114d22`），SDK 经 `python tools/prepare_sdk.py --verify-only` | 已观察工具与主线存在；PASS 结果待 work 实跑（D-06） |
| 预编译 | 本包 `Scout`/`Lantern` 源自行预编译：AC 产出 `.acmod.dll/.json/.ac-assets.json`（`ac.mod/1`，需 `ACE_TEXT_RUNTIME_LIB`）；A2R 产出 `.a2rmod.dll/.json/.a2r-assets.json`（`a2r.mod/1`，`ace-a2x-rust`→`rustc` cdylib，零 `.rs` 入包） | 入口形态参照上游 `plan103_t03_ac_full`/`plan103_t04_a2r_full` 的 `p103_prepare_*` ignored 用例；本包具体入口待 work 探针 |
| 显式根 | 入口模块多组件，须显式 `entry_node = Some("Scout")`；无根名或错根名具名拒 `source.age.component-shape` 且零产物 | 已观察（规范 + 上游 V-T6..T8） |
| 触碰路由 | AC/A2R 作者面 `instance.dispatch(row: i32, msg: str) -> i32`（`age.instance.dispatch.v1`，1 credit；AC 自动升 `ac.host.table/6`），宿主按 `checked_scene_instances` 解析行→实例；冻结故障 `not-an-instance`/`bad-instance`/`bad-message`/`stale-instance` | 本包 `main.at` 现由宿主按 `segment` 结果派发，未使用 `instance.dispatch`；是否三端共用一份源、以及 AV 是否同源支持该 op，**待 work 探针**（T-03 首项） |
| 预算 | 静态：单函数 gfx 调用点求和 >32 拒 `lower.age-gfx-credits`；动态：每回调共享池 32，`instance.dispatch` 计 1 | 本包 Tick 现为 32/32，加入 `dispatch` 后需重排预算，待 work 定稿 |
| 负轴 sweep | `D-04` 已修；`oracle.py` 的 slab 须同步 near/far 交换并补 `-X`/`-Y` 用例 | 本包待做 |
| 冷包 | `package.py` 增 AC/A2R 两个冷包及各自生产者无关 B 端验证（零生产仓、零 `target/`、零网络、零 `.rs`） | 本包待做；布局可复用 `autographics.plan103.cold-bundle/1` |

源若因触碰路由或预算而改动，AV 面的 `input_hash` 与 V-S01..S07 结果随之变化，原 `a6232e5` 的 AV 证据转为本包历史，须在同一树重跑后才可继续引用。

## 6. 测试设计

### V-PHASE-GFX（新增阶段控制，原V行全部保留）

T-03..T-06及同号阶段复核消费原输入/expected：①原AV必需格齐、AC/A2R尚pending时只能交AV phase；②同源AC禁AV guest仍得到独立预期，假机器执行必须红；③A2R保真实生成/rustc/无VM运行/冷包；④任一原required格缺失、错源/ABI/资源/候选或只贴截图，整包拒绝；⑤删阶段剩余端或将pending充NA，AG031接收必须红。对应AC-PHASE-GFX；不在日常AV门运行全套A2R或全量AG。

以下均为未来work验证合同，本轮未执行。实施者先自检；同一权威树由独立上下文final复审，不能用同实现会话重跑充独立。只跑真实受影响case/必要消费门，GPU/窗口焦点/音频重门按机器单实例；不为merge重复全量AGE，不改根语言时不跑根全仓。新路径/入口由任务建立后才可执行。

| case | AC | owner_stage | 输入/入口与可区分预期 | 覆盖边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新run/verify公开入口真运行；用非固定Node名字/use/符号帧，改Auto速度1→2位移实际翻倍 | 不消费WIP，不以截图代逻辑 |
| V-S02 | AC-02/03 | work | 四向/斜向同速/反向同时按/停止、墙与起始overlap，独立f32轨迹与GPU帧/位置一致 | 一次sweep停墙，不默加自动slide |
| V-S03 | AC-03/04 | work | A两次/B一次2/1、超距零事件/同距稳定序/Restart初态、完整同Tick峰值账及超界 | 不删目标/停移动/复制池 |
| V-S04 | AC-04/05 | work | 坏源/坏atlas/旧Ready拒绝→还原→下次公开Run正常，20轮Run资源释放 | 真实owner，不以进程退出代内容可重读 |
| V-S05 | AC-05/06 | work | 单项package A→B无producer/source借用/target/网络，冷建再生启动、改源可见变化/缺件恢复 | 模式(b)依赖前提明示，非空机安装器 |
| V-S06 | AC-01/06 | work | 核UI058/981正式来源、已交研究与原M1结论；旧gallery validate仍12/22，本增强例metadata/Spec/证据一致 | 本例纳合并M2增强分母，不回填或扩大原M1分母，不等本M2总签才开工 |
| V-S07 | AC-10 | work | T-03建立后端选择与永久case，T-04经UI058/981准确公开入口使同一Node源/资源在AV与A2R编译结果中执行；改速度1→2位移翻倍、双Target事件2:1、停墙/同距/超距和GPU位置分别对独立oracle，坏件修复后双路径真Run | 不手造HIR/手写Rust业务、不走旧生成器/AutoVM；T-05冷包证明可重建，未运行/emit-only不通过 |

## 7. 验收标准

- [x] **AC-PHASE-GFX / work**：原每一V行按AV→AC→A2R及§5适用性闭合，原独立oracle/包/资源与失败义务守恒。AV phase可以先正式交接，完整任务与整包最终仍须所有端；由V-PHASE-GFX、原T-03..06与T-07 final核验。

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | AG022/UI058/981与原M1实际来源门闭合，正常模块/具名资源新入口正确 | V-S01/06 |
| AC-02 | work | 真实Auto四八向移动/停墙/方向帧与源码修改行为变化 | V-S01/02 |
| AC-03 | work | 最近/同距/超距交互和两个同定义Target局部状态事件隔离正确 | V-S02/03 |
| AC-04 | work | 原预算/Run/owner与坏件修复下一次公共Run成立 | V-S03/04 |
| AC-05 | work | 单项冷包A→B/修改源再生与独立许可/依赖闭包齐 | V-S04/05 |
| AC-06 | work | 合并M2增强小例身份/SD/真实验收完整，原M1目录/锁/分母和义务不变 | V-S05/06 |
| AC-07 | review | 同树独立上下文final逐AC/SD/实际来源与代表性反例pass，finding返work同员有界复核 | T-07 |
| AC-08 | merge | 冻结触面门/来源核后实际落主、canonical及同号归档/导航，结论和实际支持域一致 | T-08/09 |
| AC-09 | merge | 全实际输出对账/必要源命令结果摘要折Plan/fresh guard清自有树与scope构建物，具名hold登记 | T-10 |
| AC-10 | work | 同一正常Node源与资产消费UI058/981，在AV和新A2R真实编译运行后分别满足独立玩法/画面/资源oracle；双入口/身份/源码冷包闭包齐，无旧解释器/生成器fallback | V-S07；T-03/04/05/06 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 后续另行启动；不等引擎新tip | 正常Auto源码意图/素材许可/验收预期、依赖和owner盘点，唯一树scope（2026-12-02已建 `D:/autostack/.wt/ag-023/ag-examples` 分支 `codex/plan-023-dev` base `ae5a368`、scope `D:/autostack/plan-artifacts/plan-023/ag-examples/`；核对 UI058 `c50c5ff3`/`de0ef3c9eb8dff27`、auto-ui `525a7017`、overlay `72b8c0a8f0`、AG022 `732df14d`、AG026 `ea0fc59`、`gallery.py validate --all` PASS 12/22/6，并记录 AC/A2R 上游缺口 PLAN-103） | AC-01/AC-06 | [x] |
| T-02 | work | T-01；准备可先行 | 最低场景/操作/独立oracle和资源闭包清单；不假定未交付语法（2026-12-02冻结 6 行场景 `ground(render-only)/scout/wall_east/wall_north/lantern_a/lantern_b`、7 字段≤8、32 credits/Tick、独立 f32 `tools/oracle.py`、自制 128×64 PNG `assets/atlas.png` 731B `sha256=ee5ce431c8c0dd8e...`＋MIT 许可 `assets/LICENSE.txt`） | AC-02/AC-03/AC-06 | [x] |
| T-03 | work | T-02；UI058当前端正式子面、981当前端所需正式切片、AG022输入与AG026已闭M1收据齐 | 正常Node模块/独立AGE-M2 metadata，AV/A2R公开run/verify后端选择/永久用例及准确来源，不扩旧生成器 ；执行以§5当前端阶段合同为准，原全量义务不减（**2026-12-03 三后端完成 @ `1bd4ca40`**：变基至 `master b97e602`、`tools/engine_snapshot.py` 锚定 `auto-ui ed7f9201` + `auto-lang e314e67b82` `prepare_sdk --verify-only` PASS `675+1934`（D-06 关闭）、`runner/src/lane_{av,ac,a2r}.rs` 接入单份源三后端与 `IF-TOPDOWN-TOUCH-ROUTE` `instance.dispatch`，AC/A2R 显式 `--prepare` + 零回退运行） | AC-01/AC-02/AC-03/AC-06/AC-10 | [x] |
| T-04 | work | T-03 | V-S01..07，AV运行/A2R真实编译运行对独立oracle，GPU/窗口/原预算/实例/Run/错误及旧catalog触面回归 ；执行以§5当前端阶段合同为准，原全量义务不减（**2026-12-03 三后端完成 @ `1bd4ca40`**：`oracle.py` 同步 D-04 双向 `clip_pair` 与 D-07 语义；`verify.py --prepare-only` 显式准备 `9.39s` 后，零编译日常 `verify.py --controls` **17/17 PASS**（`prep=1.4ms`，单用例 `0.658s..6.056s` 全 ≤10s），含负轴 `neg_axis_x/y`、篡改收据/DLL 拒、三端一致无回退 `V-S07`） | AC-02/AC-03/AC-04/AC-06/AC-10 | [x] |
| T-05 | work | T-04 | 单项源码包A→B双路径冷构建/修改源/坏件修复下一Run、许可与ABI/provider身份齐 ；执行以§5当前端阶段合同为准，原全量义务不减（**2026-12-03 三包完成 @ `1bd4ca40`**：`topdown-2d-offline.zip` mode-(b) 源码包冷建 `70.14s` 并实证 AV/AC/A2R 1x/GPU/2x/坏件恢复；`topdown-2d-ac-cold.zip`（174KB，33 文件，`2.80s`）与 `topdown-2d-a2r-cold.zip`（705KB，33 文件，`4.42s`）严证零 `.rs`/零 `target/`/零 producer 零编译直跑与篡改恢复） | AC-04/AC-05/AC-10 | [x] |
| T-06 | work | T-05 | 实际双后端矩阵/SD/来源及原M1兼容，交M2联合门；不称国风完整切片或整体M2完成 ；执行以§5当前端阶段合同为准，原全量义务不减（**2026-12-03 完成 @ `1bd4ca40`**：`example.json`/`README.md`/SD-01 `m3-topdown2d-example.md` SHA `adff761d...` 对齐上游 canonical `b16af1b0...`，如实登记 D-06/D-07 边界；`gallery.py validate --all` 仍 12/22/6） | AC-01/AC-06/AC-10 | [x] |
| T-07 | review | T-06 | 同树独立final，真实逐AC/SD/源和反例核验；finding同员有界复核（**2026-12-03 独立子 agent final pass @ `1bd4ca40`**，0 blocking findings，零编译 17/17 PASS ≤9.78s，四组独立对抗反例全证） | AC-07 | [x] |
| T-08 | merge | T-07 pass | 冻结受影响门/准确身份后落主，不扩大无关全套门（**2026-12-03 完成**：`wt-guard` clean，`git merge --ff-only codex/plan-023-dev` 线性落主至 `1bd4ca40800237f266b371e848130d76e5bf6f30`，无 merge commit；主线 `gallery.py validate --all` PASS 12/22/6） | AC-08 | [x] |
| T-09 | merge | T-08 | canonical/同号归档/导航与真实支持/未证边界，非产品研究不冒功能交付（**2026-12-03 完成**：主线 canonical `docs/specs/auto-graphics/m3-topdown2d-example.md` SHA `adff761dfbefab88...` 核验一致；`git mv` 归档至 `docs/plans/archived/023-age-m3-topdown2d-example.md`、相对链接可达、`docs/plans/README.md` 行已更新） | AC-08 | [x] |
| T-10 | merge | T-09 | 全路径对账/摘要折Plan/fresh guard清自有树与scope、hold登记（**2026-12-03 完成**：fresh `wt-guard` clean 后删除 `D:/autostack/.wt/ag-023/ag-examples`、分支 `codex/plan-023-dev` 与空组目录；折叠全部摘要后整删 `D:/autostack/plan-artifacts/plan-023/ag-examples/`（40,387 文件 / 15,005,865,426 字节，剩余 0，零 holds）并刷新 `.retention/policy.json`） | AC-09 | [x] |

## 9. 复审记录

### 2026-11-17 三路线修订的规划预检（不是实施验收）

本轮仅文档：统一strategy/架构、四个引擎AV新合同与四个新版AutoForge合同；保本包原任务ID/进度/全部旧AC/V/SD，新增阶段义务见§5–7。静态核对8新Plan共74任务、9既有Plan共140原任务ID、阶段DAG 44节点/90依赖无环、新增本地链接均可达，16份取材源码/规范/已归档合同身份未改变；四仓文档diff格式检查通过。981并发实施会话的T-01勾选保留，不计本轮交付。下方历史记录原样保留。

只说明规划合同可审阅；未运行Cargo/GUI/模型/构建/产品测试，未建实施树、未resume暂停工作、未合入/归档/签章。所需正式接口/最低负载/真实oracle仍须未来work→独立review→merge实际验证；原已存在历史失效链接不作为当前入口，新增链接已单独核对。

2026-11-11 / stage:new / PLAN-023:r3 / outcome:pass（状态/最小接口/去重边界修订）；blocked（实施未授权、UI058及981所需A来源待交） / next:明确启动后T-01/02，T-03按最小接口交付核门。原10任务/10AC/7验证行、0完成，不等981整包归档，不复制AG029首切片。M1签章来源见AG026/ea0fc59。


2026-11-09 / stage:new / r2：归合并M2二维线，补981依赖和原M1实际门，新增AC-10/V-S07；同源AV/A2R消费UI058，不复制前后端，不改原10任务/最低对象/图形预算或M1原分母。055/AG022研究不重做，国风首切片不被小例替代。drafting、0/10；仅规划，实施handoff blocked（无实施授权/接口未齐），非产品或独立final PASS。

规划静态核验：四份活动合同可达199份跨仓Plan，无缺失引用/依赖环；本包10任务、10AC、7验证行，原ID全保留且0完成，新增链接可解析；新例纳合并M2增强门，不改M1原12/22及两游戏分母。未构建/运行或制作素材。

2026-11-05 / stage: new / ag-examples/PLAN-023:r1 / outcome: pass（合同可审阅，dependency-ready任务见T-01）；后续依赖和真实先证门未满足时不得推进。当前drafting0/10；仅规划、没有新树/材料scope/源码/探针/构建/GPU/资产/canonical/SDK变更或agent。具体可执行边界见§5/§8，未把上游草案或WIP当交付。

2026-11-05 / stage: new / handoff: pass（T-01/02准备可进）；blocked（T-03等058/AG022实际交付、独立final/来源和M2必需门齐）。drafting/r1/0-10，全部任务未勾；本批仅规划，未授权或启动本批实施。

2026-11-05 / stage: new / planning_validation: pass（合同预检，不是独立final/实现认证）。三份新合同各11节/10T（work6/review1/merge3）/9AC/6V-S/1SD，依赖实际解析DAG无环、M3未成为M2前置；主/归档及注册树独占取号后核UI058/059、AG023唯一，next UI060/AG024。三仓当前白名单新增/修改本地链接均可解析（含UI008补录），空白检查通过；其中共享导航包含他路线WIP，仅选择本轮AGE行/章节暂存，不代其提交。状态表逐项34 UI＋23 AG＝57（49交付/8未完），49个所列delivery均为各自主HEAD祖先，UI039旧draft影子不重复计。初次表计数模式只匹配“UI编号]”而漏带中文标题的8行，修正为编号后允许标题后复核通过；不是实现红。固定e02ca9f8的pipeline/lower_components2d_runtime与本轮所记源码内容一致；历史canonical/归档及当前054/AG021合同未由本会话修改。现有`python tools/gallery.py validate --all` exit0，12逻辑/22入口/六旧锁与许可一致。未构建/运行本批新probe/GPU/原生输入/容量/代码，未创建本批树/材料scope/新canonical/资产/SDK或agent；研究未执行不充go，计划未实施不充功能交付。

2026-11-05 / planning_count_correction：末轮逐项归属核验补入UI008（004身份修复，0261ae9为主祖先），正确统计49已交付/8未完；仅修正路线簿记数字，不改任何目标/AC/依赖/预算或执行状态。


2026-11-11 / planning_validation: pass（仅文档静态预检）。本轮8份新建/修订合同§0–10唯一、119任务/frontmatter/当前AC到任务覆盖一致、全部drafting/0完成；原任务/AC/V保留（UI058仅新增AC-11/V-S08），4份新合同各10任务/9AC/6验证。当前四仓可达221个Plan节点，无缺失引用/依赖环；UI039原活动影子/归档双文件按既有同号身份处理，不新计交付。十九份触达规划/导航的393个本地文件链接可解析，16处旧归档链接已纠正，定向diff空白检查通过；研究Spec、r187的621原表和pipeline研究输入hash保持不变。批次级检查确认979/980/981不反等新增增强/AG031，985/A不反等G2/G3或AG031，984只交OS覆盖切片而不要求AGE等全生态。未构建/运行用例、制作素材、创建实施树/新证书/新canonical、提交/push或打tag；此记录不代实现独立final。

### 2026-12-02 AV先交阶段实施与独立 Phase 复审收据（IF-AGE-GFX-AV/AG023）

- **阶段工作收据**：`stage: work | plan_id: PLAN-023 | plan_revision: r4 | outcome: blocked (AV phase complete, AC/A2R blocked upstream by D-05) | worktree_path: D:/autostack/.wt/ag-023/ag-examples | branch: codex/plan-023-dev | base_commit: ae5a3682cb74d288fbd3809476eeb977adcf1059 | code_commit: a6232e50e953f03f7d05519af53317ffd5123906 | dependency_revisions: auto-ui UI058 c50c5ff3 (node2d-topdown-composition.md de0ef3c9eb8dff27), auto-ui HEAD 525a7017/c8d370d3 (只读, .sdk-source overlay auto-lang 72b8c0a8f0, overlay.json 9c113c10f5b74aff), AG022 9a2f2c59 (732df14d), AG026 ea0fc59, auto-ui/PLAN-103 drafting 0/8 | task_ids: T-01 [x], T-02 [x], T-03..T-06 AV phase complete (kept [ ] per §5 pending AC/A2R) | evidence: D:/autostack/plan-artifacts/plan-023/ag-examples/{t01-t02-prep.md, t04-verify-report.json, t05-package-report.json, pkg/topdown-2d-av-offline.zip (23210982B, sha256=d97d2f3b730caa29...)} | blockers: D-05 (AC/A2R upstream PLAN-103 drafting 0/8 + ace-a2x-rust VT::Str reject + ace-native missing image2d.png + IF-TOPDOWN-TOUCH-ROUTE) | next_responsible_role: independent AV phase reviewer -> user decision on AC/A2R`
- **本会话测试范围与新增用例耗时表（2026-11-14 规则，全部新增用例 ≤ 10s）**：
  - 准备阶段：`ensure_runner` 复用已编译 AV runner `prep=6.3ms`（首次离网全量依赖编译与冷 B 编译独立计，不计入日常单用例耗时）；冷 B 完整离线编译 `147.23s`（零 producer 根、零 `target/`、零网络；`dx_1x=0.1333332 -> dx_2x=0.2666669`, `ratio=2.000004`, `gpu_delta_px=[0.17, 0.0]`, 坏源/坏图集拒绝 `rc=1`→还原 `recovered_hash_matches=true`）。
  - `V-S01`（`0.894s`）：非固定节点 `Scout`/`Lantern`＋多模块 `use`＋自制图集＋改 Auto `speed` `8→16` 位移翻倍（`ratio=2.000004`, `input_hash` 改变）。
  - `V-S02`（`5.450s`）：真实 OS 键通道 `play.input.key -> sample`（四/八向归一、同时反向抵消、重复抑制、暂停清输入）＋`+X`/`+Y` 单次 sweep 停墙（`x=8.6`/`y=2.0`）＋GPU 6 帧质心误差 `<=0.5px` 且像素 RGB 匹配 Auto 选定方向/停走帧。
  - `V-S03`（`1.317s`）：起点 `(5.0,0.0)` 同距严格 `<` 选低序 `4`＋`lantern_a×2 / lantern_b×1` 经 `ForNode` 独立 `2:1`＋超距零事件＋32 credits 满额与第 33/48 credit sticky 拒＋Tick 重置。
  - `V-S04`（`1.757s`）：fault-33 死句柄拒、fault-13 跨 callback/Tick 过期 token 拒、stopped session 拒、20 轮连续全新 `Run` 确定性、坏源/坏图集拒绝→还原→同入口恢复。
  - `V-S05`（`2.206s`）：真实 OS `winit` 窗口 3 帧呈现（32 credits/Tick）＋`example.json`/MIT 许可/`atlas.png` SHA 一致。
  - `V-S06`（`1.081s`）：旧 `tools/gallery.py validate --all` 仍核原 12 逻辑 ID / 22 子入口 / 6 引擎锁（`examples/m3/` 独立 AGE-M2 命名空间隔离）。
  - `V-S07`（`0.133s`）：后端选择合同——AV 全绿，`--backend ac|a2r` 显式 fail-closed 退出码 `4` 并报 `PLAN-103` 阻塞（零回退 AV/AutoVM）。
- **独立上下文 AV Phase 复审收据（不同上下文子 agent，只读核验冻结提交 `a6232e50e953f03f7d05519af53317ffd5123906`）**：
  - `stage: review | review_scope: phase (AV) | plan_id: PLAN-023 | plan_revision: r4 | outcome: pass | worktree_path: D:/autostack/.wt/ag-023/ag-examples | branch: codex/plan-023-dev | code_commit: a6232e50e953f03f7d05519af53317ffd5123906 | blocking_findings: 0`
  - 独立复跑：`gallery.py validate --all` exit 0（12/22/6）；`verify.py --engine D:/autostack/auto-ui --controls` exit 0（`prep=8.2ms`；V-S01 `1.294s` / V-S02 `6.392s` / V-S03 `1.729s` / V-S04 `1.980s` / V-S05 `2.431s` / V-S06 `1.261s` / V-S07 `0.152s`，全 ≤10s）。
  - 独立对抗反例：①反例 A 删 `ground` 的 `layer: render-only` → 3 Tick 全部 `x=5.0, y=0.0, last_node=-2, sweep={hit:true, node:0, t:0.0, start_overlap:true}`（055 反例精确复现）；②反例 B `--backend ac|a2r` 均 exit `4` fail-closed，且直核上游 `auto-ui/docs/plans/103-...` (`drafting 0/8`)、`ace-a2x-rust/src/lower.rs:1458-1469` (`VT::Str` 拒)、`ace-native/src/acmod_host.rs:392-431` (缺 `image2d.png`)、`gfx_host_arms.rs:194-202` (`D-04` 负轴 `clip_pair`)；③冷 B ZIP `23210982B`（4379 项，零 `target/.git`）SHA `d97d2f3b730caa29...` 与 `t05-package-report.json` 一致。
  - 非阻塞卫生注记（留待 AC/A2R 波或终合前顺手清理，不改本次冻结提交 `a6232e5`）：`README.md:11` / `runner/src/main.rs:296` / `verify.py:9` 注释残余 `wall_south` 字样（代码已实测 `wall_north`）；`example.json:37` 记 `auto-ui 525a7017` 而冷 B 打包时 `auto-ui` HEAD 推进至无关 `c8d370d3`；`run.py --project <alt>` 无 `runner/` 时需同传 `--build-dir` 或改默认路径；AV 单 Tick `run_def` 零输入归位 `idle_south`（`oracle.py` 已显式钉死）。
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r4 | round: 1 | from: work+review(phase:AV) | to: user | status: executing (2/10; AV phase pass @ a6232e5) | outcome: blocked | worktree: D:/autostack/.wt/ag-023/ag-examples (retained clean per §5) | commit: a6232e50e953f03f7d05519af53317ffd5123906 | next: user`
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r4 | round: 2 | from: user | to: user | status: executing (2/10; AV phase pass @ a6232e5) | outcome: waiting (1/3) | worktree: D:/autostack/.wt/ag-023/ag-examples (retained clean per §5) | commit: a6232e50e953f03f7d05519af53317ffd5123906 | next: user`（重读 §10 无新用户裁定，`AskUserQuestion` 未获回复；按等待轮规则未执行 stage 工作与检查，继续等待用户就 D-05 在选项 A/B/C 中裁定）
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r4 | round: 3 | from: waiting | to: user | status: executing (2/10; AV phase pass @ a6232e5) | outcome: waiting (2/3) | worktree: D:/autostack/.wt/ag-023/ag-examples (retained clean per §5) | commit: a6232e50e953f03f7d05519af53317ffd5123906 | next: user`（重读 §10 无新用户裁定；按等待轮规则未执行 stage 工作与检查，等待第 2/3 轮）
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r4 | round: 4 | from: waiting | to: done(blocked) | status: executing (2/10; AV phase pass @ a6232e5) | outcome: blocked (waiting 3/3 cap reached) | worktree: D:/autostack/.wt/ag-023/ag-examples (retained clean per §5) | commit: a6232e50e953f03f7d05519af53317ffd5123906 | next: user`（连续 3 轮等待重读 §10 均无用户答复，按 `/auto-plan-goal` 3 轮等待上限将目标标为 blocked 并停机，完整保留 AV phase 独立复审 pass 检查点 `a6232e5`、干净工作树与冷包材料；待用户就 D-05 在选项 A/B/C 中裁定后可由同一目标续跑）
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r5 | round: 5 | from: user | to: work | status: executing (2/10) | outcome: pass (revision r5; D-04/D-05 closed by upstream PLAN-103 archive) | worktree: D:/autostack/.wt/ag-023/ag-examples (retained clean @ a6232e5) | commit: a6232e50e953f03f7d05519af53317ffd5123906 | next: work`

2026-12-03 | stage: new/revision | PLAN-023 r5 | outcome: pass（合同静态核对） | changed: frontmatter `plan_revision`/`depends_on`（增 `auto-ui/PLAN-103`、`auto-lang/PLAN-1189`、`auto-lang/PLAN-1193`）、§0、§4 授权续、§5 新增「2026-12-03 AC/A2R 阶段执行入口」、§8 T-03..T-06 备注、§10 关闭 D-04/D-05 并新增 D-06 | preserved: 目标、AC-01..10、V-S01..07、T-01..T-10 全部 ID 与进度（2/10）、AV 阶段全部收据、唯一树与分支、仓库范围 | evidence: `auto-ui` 主线 `ed7f9201` 上 `docs/plans/archived/103-...md`（`archived` 8/8，merge `a3114d22`）、`tools/verify_plan103_dual_backend.py`、canonical `node2d-topdown-composition.md` SHA-256 `b16af1b0d49590f26675c5bb75701a256ca84827e5cff89f39f484028892edbf`、`gfx_host_arms.rs:193-197` 双向 `clip_pair`、`plan-artifacts/plan-103/{ac-prebuilt,a2r-prebuilt,ag023-cold-bundles}`、本机 `rustc 1.98.0`；未运行 Cargo/Python 验证、未改代码 | next: work（T-03：变基 → 重钉引擎与 SDK → 触碰路由/预算探针 → AC 预编译与运行）

### 2026-12-03 三后端（AV + AC + A2R）完整实施收据（T-03..T-06 @ `1bd4ca40`）

- **阶段工作收据**：`stage: work | plan_id: PLAN-023 | plan_revision: r5 | outcome: execution_done (6/10; T-01..T-06 complete across AV/AC/A2R) | worktree_path: D:/autostack/.wt/ag-023/ag-examples | branch: codex/plan-023-dev | base_commit: b97e60297c97fc59073ed2518fc245f3662a5929 | code_commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | spec_delta_sha256: docs/specs/auto-graphics/m3-topdown2d-example.md = adff761dfbefab883f92c59fe6972600bd4d122e9e73243df501318a64447d83 | dependency_revisions: auto-ui PLAN-058 c50c5ff3 + PLAN-103 merge a3114d22 (verified head ed7f92016097dc1c, canonical node2d-topdown-composition.md sha256=b16af1b0d49590f26675c5bb75701a256ca84827e5cff89f39f484028892edbf), SDK overlay auto-lang e314e67b82aeed56 (675 base + 1934 overlay, overlay.json sha256=da7aaaf972d6a5c1..., prepare_sdk.py --verify-only PASS), ac_text_runtime.lib built from auto-lang e314e67b82 (--profile runtime-dev), rustc 1.98.0 (88d9e12ae 2026-08-18), AG022 732df14d, AG026 ea0fc59 | task_ids: T-01..T-06 [x], T-07..T-10 [ ] | evidence: D:/autostack/plan-artifacts/plan-023/ag-examples/{engine/engine-snapshot.json, t04-verify-report.json, t05-package-report.json, pkg/topdown-2d-offline.zip (25499203B, sha256=5fee0f8674eeac8a...), pkg/topdown-2d-ac-cold.zip (174388B, sha256=fb168279e0dfb79c...), pkg/topdown-2d-a2r-cold.zip (705047B, sha256=c5d7f26558fc9676...)} | wt_guard: clean | next_responsible_role: independent final reviewer (T-07)`
- **本会话测试模块/准备耗时表（2026-11-14 规则；外部机器 cargo 构建并发等待均已显式让行，零竞争重跑）**：
  - 显式准备阶段 `verify.py --prepare-only`（构建/校验 runner + 预编译 AC/A2R 1x 与 2x 变体）：`9.390s`（独立准备，不计入日常单用例）。
  - 零编译日常验收 `verify.py --controls`（`prep=1.4ms`，全程零 `cargo`、零 `rustc`、零编译，缺失 runner 或预编译模块直接 fail-closed）：17/17 PASS。
  - 冷包构建与无 producer B 端验证 `package.py --verify-b`（独立交付门）：`source_offline` 冷建 `70.14s`（B 端 `prepare ac 1.91s` / `prepare a2r 2.96s`；AV/AC/A2R 2x ratio 全 `2.000004`；GPU delta 全 `[0.17, 0.0]` px；旧预编译拒绝 `rc=1`；坏源/坏图集拒绝与三端恢复全绿）、`ac_cold`（33 文件，零 `.rs`，`verify_s=2.80s`，模块 SHA `92699671...`，篡改收据/DLL/图集/改源全拒并恢复）、`a2r_cold`（33 文件，零 `.rs`，`verify_s=4.42s`，模块 SHA `faf6a2ed...`，篡改收据/DLL/图集/改源全拒并恢复）。
- **新增/更新单用例耗时表（全部 ≤ 10s，冻结提交 `1bd4ca40` 实测）**：
  - `V-S01[av]` `1.026s` / `V-S01[ac]` `0.658s` / `V-S01[a2r]` `1.031s`：非固定节点 `Scout`/`Lantern`＋多模块 `use`＋自制图集＋改 Auto `speed` `8→16`（原生车道先证未预编译改动源码拒，再消费预编译 2x 变体实证位移翻倍与新身份）。
  - `V-S02[av]` `6.056s` / `V-S02[ac]` `4.564s` / `V-S02[a2r]` `5.197s`：真实 OS 键通道（四/八向归一、同时反向抵消、重复抑制、暂停清输入）＋单次 sweep 东/北墙首次接触停位＋GPU 质心 ≤1px 且采样像素 RGB 匹配方向/停走帧。
  - `V-S03[av]` `5.932s` / `V-S03[ac]` `0.748s` / `V-S03[a2r]` `2.221s`：起点 `(5.0,0.0)` 同距严格 `<` 选低序 `4`＋作者面 `instance.dispatch(row, "Touch")`（`IF-TOPDOWN-TOUCH-ROUTE`）独立 `2:1` 状态＋超距零事件＋冻结负对照拒绝＋重启归零＋32 credits 满额与第 33 credit sticky 拒/重置。
  - `V-S04[av]` `5.996s` / `V-S04[ac]` `2.176s` / `V-S04[a2r]` `3.260s`：fault-33 死句柄拒、fault-13 过期 token 拒、D-04 负轴 sweep（`neg_axis_x`/`neg_axis_y` 均命 `wall_east` 行 2）、20 轮连续全新 `Run` 确定性、坏源/坏图集拒→修复→恢复（AC/A2R 另含篡改收据 SHA 与篡改 DLL 字节拒→恢复）。
  - `V-S05[av]` `2.205s` / `V-S05[ac]` `3.023s` / `V-S05[a2r]` `1.990s`：真实 OS `winit` 窗口 3 帧呈现（32 credits/Tick）＋`example.json`/MIT 许可/`atlas.png` SHA 核对。
  - `V-S06` `1.283s`：M1 Gallery 兼容守恒 `gallery.py validate --all` 仍核原 12 逻辑 ID / 22 子入口 / 6 引擎锁。
  - `V-S07` `0.829s`：三后端同脚本一致性（轨迹、帧号、查询、派发、`lantern_hits=[1,1]` 全字段一致且对独立 oracle，三端身份 `package input hash` vs 互异 `module sha256`，零回退）。
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r5 | round: 6 | from: work | to: review(final) | status: execution_done (6/10) | outcome: pass (T-03..T-06 complete across AV/AC/A2R @ 1bd4ca40) | worktree: D:/autostack/.wt/ag-023/ag-examples (clean, wt-guard clean) | commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | next: review(final)`

### 2026-12-03 独立上下文 Final Review 收据（T-07 @ `1bd4ca40`）

- **复审收据**：`stage: review | review_scope: final | reviewer_identity: independent subagent context (GLM-5.3-Flash, strict read-only) | plan_id: PLAN-023 | plan_revision: r5 | outcome: pass | worktree_path: D:/autostack/.wt/ag-023/ag-examples | branch: codex/plan-023-dev | reviewed_commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | base_commit: b97e60297c97fc59073ed2518fc245f3662a5929 | dependency_revisions: auto-ui c50c5ff3/a3114d22 -> ed7f9201, auto-lang e314e67b82 (overlay da7aaaf9..., prepare_sdk PASS 675+1934), rustc 1.98.0, AG026 ea0fc594 | spec_inputs: docs/specs/auto-graphics/m3-topdown2d-example.md = adff761dfbefab883f92c59fe6972600bd4d122e9e73243df501318a64447d83 (aligned with upstream node2d-topdown-composition.md b16af1b0d49590f2...) | acceptance_results: AC-PHASE-GFX pass, AC-01..07 pass, AC-10 pass, AC-08/09 pending merge | pending_closeout_gates: T-08..T-10 | findings: 0 blocking (3 non-blocking hygiene notes) | next: merge`
- **独立零编译复跑（无 `--prepare`；披露机器资源竞争）**：
  - 首跑在宿主并发 4×`cargo` + 9×`rustc` 下 17/17 功能全过但 3 项 AV 耗时超 10s（`V-S02[av] 11.648s`/`V-S03[av] 10.878s`/`V-S04[av] 10.384s`，内建 10s 护栏退出 1）；等待约 105s 外部负载消退后复跑：**exit 0，`ALL 17 CASES PASSED (prep=4.2ms)`**——`V-S01[av/ac/a2r]` `1.132/0.796/1.100s`、`V-S02[av/ac/a2r]` `7.020/5.475/5.025s`、`V-S03[av/ac/a2r]` `5.907/0.576/2.379s`、`V-S04[av/ac/a2r]` `9.777/1.746/4.485s`、`V-S05[av/ac/a2r]` `2.182/2.329/2.305s`、`V-S06` `1.303s`、`V-S07` `1.272s`；`gallery.py validate --all` exit 0（12/22/6）。
- **独立对抗反例 A–D**：
  - A（删 `ground` 的 `layer: render-only`）：3 Tick 全阻 `(5.0,0.0)`、`last_node=-2, sweep={hit:true, node:0, t:0.0, start_overlap:true}`。
  - B（空 `--build-dir` 无 `--prepare`）：`0.321s` 立即 `rc=1` 拒（零 `cargo`/`rustc`）；空 `--prebuilt` 对 AC/A2R 均报 `age-topdown2d.prebuilt-missing`。
  - C（冷包核验）：三份 ZIP 字节与 SHA 与 `t05-package-report.json` 100% 匹配，零 `target/.git/.pdb`，AC/A2R 冷包严格零 `.rs`；独立用 B 端 runner 测 `a2r-cold.zip` 篡改 `.a2rmod.json`/`.a2rmod.dll` 均报 `a2r.module.mismatch` 拒绝，原位恢复后同哈希通过。
  - D（D-06/D-07 实核）：`prepare_sdk.py --verify-only` PASS `675+1934`；实查 `gfx_host_arms.rs:193-197` 与 `495-578` 并实测东行贴墙 `(8.6,0.0)` 后西行返回 `t=0, start_overlap=true`。
- **非阻塞注记**：①`V-S03[av]`/`V-S04[av]` 各自调一次 `controls --backend av`（每轮 20 次 `reset()`），高负载下接近 10s 线，后续卫生可合并复用；②`runner/Cargo.toml` 仍沿用二进制名 `age-topdown2d-av-runner` 且 `lane_a2r.rs:19-20/56` 存轻微注释残余；③`review-scratch/` 两份 JSON 报告随 T-10 一并清理。
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r5 | round: 7 | from: review(final) | to: merge | status: reviewed (7/10) | outcome: pass (T-07 final pass @ 1bd4ca40) | worktree: D:/autostack/.wt/ag-023/ag-examples (clean) | commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | next: merge`

### 2026-12-03 合并、Canonical 核验、归档与清理收据（PLAN-023:r5）

| Checkpoint | 状态与实证 |
|---|---|
| `prepared` | 复审基线 `1bd4ca40800237f266b371e848130d76e5bf6f30`（base `b97e60297c97fc59`），零脏文件、`wt-guard` clean，SD-01 `docs/specs/auto-graphics/m3-topdown2d-example.md` SHA-256 `adff761dfbefab883f92c59fe6972600bd4d122e9e73243df501318a64447d83` |
| `landed` | `git merge --ff-only codex/plan-023-dev` 线性落主，无 merge commit，`master` HEAD = `1bd4ca40800237f266b371e848130d76e5bf6f30`（24 files, +5568/-0）；复用 `1bd4ca40` 同基线 17/17 独立终审证据并在主线复跑 `python -I tools/gallery.py validate --all` exit 0（12 逻辑 ID / 22 子入口 / 6 引擎锁） |
| `canonical_verified` | 主线 `docs/specs/auto-graphics/m3-topdown2d-example.md` SHA-256 = `adff761dfbefab883f92c59fe6972600bd4d122e9e73243df501318a64447d83`，与上游 canonical `auto-ui/docs/specs/auto-graphics/node2d-topdown-composition.md`（`b16af1b0d49590f2...`）及 D-06/D-07 实测边界一致；零 `.autoos/specs.json` 或遗留账本写操作 |
| `archived` | `git mv` 归档至 `docs/plans/archived/023-age-m3-topdown2d-example.md`，`status: archived`、`completion_kind: delivered`，4 处相对链接已升阶并实测可达，`docs/plans/README.md` 对应导航行已更新 |
| `cleaned` | fresh `wt-guard.ps1` clean → 删除 worktree `D:/autostack/.wt/ag-023/ag-examples`、已合并分支 `codex/plan-023-dev`（原 `1bd4ca4`）与空组目录 `D:/autostack/.wt/ag-023`；全部证据摘要已折叠进本归档 Plan，整删 `D:/autostack/plan-artifacts/plan-023/ag-examples/` 及空父目录 `plan-023`（对账 `40,387` 文件 / `15,005,865,426` 字节，剩余 `0` 字节，`holds: []`，确认零外仓同号目录）；`D:/autostack/plan-artifacts/.retention/policy.json` 已更新登记 `deleted-at-merge` |

- **合并收据**：`stage: merge | plan_id: PLAN-023 | plan_revision: r5 | outcome: pass | delivery_commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | canonical_spec: docs/specs/auto-graphics/m3-topdown2d-example.md (sha256=adff761dfbefab883f92c59fe6972600bd4d122e9e73243df501318a64447d83) | archive_path: docs/plans/archived/023-age-m3-topdown2d-example.md | completion_kind: delivered | worktree_removed: D:/autostack/.wt/ag-023/ag-examples | scope_deleted: D:/autostack/plan-artifacts/plan-023/ag-examples/ (40387 files, 15005865426 bytes, remaining 0, holds []) | deployment_note: examples/m3/topdown-2d is an offline/developer AGE-M2 example with no running production daemon or release bundle to restart`
- **Goal 轮次收据**：`stage: goal | plan_id: PLAN-023 | plan_revision: r5 | round: 8 | from: merge | to: done | status: archived (10/10) | outcome: pass | delivery_commit: 1bd4ca40800237f266b371e848130d76e5bf6f30 | next: done`

## 10. 待澄清事项

D-04（2026-12-03 关闭）：上游已在 `auto-ui` `gfx_host_arms.rs:193-197` 对全部场景行与 tile 统一双向排序 `clip_pair`，并在 driver/AV/AC/A2R 四层以 V-T5 实证。本包剩余义务转为 `oracle.py` 同步与负轴用例（T-04），不再是对外缺口。

D-05（2026-12-03 关闭）：`auto-ui/PLAN-103` 已归档，`auto-lang/PLAN-1189`/`PLAN-1193` 已交付 `image2d.png` 准入、A2R `str` 形参与 `age.instance.dispatch.v1`。原 A/B/C 裁定不再需要，按 A 路径在本树补 AC/A2R 格。

D-06（2026-12-03 关闭）：已用 `tools/engine_snapshot.py` 在 scope 内按 `auto-ui ed7f9201` 的 `sdk/overlay/overlay.json`（SHA-256 `da7aaaf972d6a5c1...`）从 `auto-lang e314e67b82` 精确物化 overlay（主工作区 `.sdk-source` 为未提交忽略目录且早于 `overlay.json`，不触碰只读上游）。在 scope 引擎快照实跑 `python -I tools/prepare_sdk.py --verify-only` 得 `PASS pinned SDK: 675 base files + 1934 overlay files; 17 local packages; UI/Man/old package absent`。已在 `example.json` 与 SD-01 如实对照登记「PLAN-103 配方文本 `534855a917`（1927 overlay）vs 实际消费 `e314e67b82`（1934 overlay）」。

D-07（2026-12-03，上游 `auto-ui` 实测边界，只读不跨仓代修，不阻塞本包交付）：`NeutralGfxHost::sweep` 将 `enter` 钳位在 `0.0` 且将贴边接触（`lo_x <= ox <= hi_x`）计作 `start_overlap = true, t = 0.0`；在 D-04 双向 `clip_pair` 修复之后，实体一旦贴住墙面（例如 `scout` 东移贴至 `wall_east` 的 `x=8.6`），再沿任意方向（含背离墙面的 `-X` 或正交 `±Y`）做 `sweep` 都会立即命中同一堵墙并报 `t=0` 而被钉住（旧版因负向 `clip_pair` 漏检反方向障碍，此前掩盖了该行为）。复现：在 `auto-ui ed7f9201` 下将 `scout` 置 `(8.6, 0.0)` 后执行 `query2d.sweep(1, -0.1333, 0.0)` 返回 `{hit: true, node: 2, t: 0.0, start_overlap: true}`。处置：本包 `tools/oracle.py` 已按交付引擎精确同步该行为并在注释标明，SD-01 已如实披露，`V-S02` 在贴墙前验证负轴移动与双向停墙而不依赖贴墙后反向脱离；后续解除动作交 `auto-ui` owner 在 `NeutralGfxHost::sweep` 区分“贴边背离（dot > 0 / 分离方向）”与“穿透或迎墙”。

D-01：055/AG022研究已交；UI058 AV 已交（`c50c5ff3`），AC/A2R 已由 UI058 r8 转归 `auto-ui/PLAN-103`（见 D-05）；AG026原M1最终门已闭，实际接线不得读开发tip，缺口回owner。D-02：布局/输入绑定/小PNG和许可配方已由 T-02 冻结，未扩大完整游戏范围。D-03：历史m3目录/Spec名保路径稳定，元数据标AGE-M2；通用ACE后端与3D/国风新增能力不在本包重复立项。

D-04（2026-12-02，上游 `auto-ui` 实测边界，不跨仓代修）：`auto-ui/experimental/autographics-auto-driver/src/authoring/gfx_host_arms.rs:194-202` 的 `Collider::clip_pair` 对非 tile 行未按负方向交换 `(near, far)`，导致负轴（`dx<0`/`dy<0`）行碰撞 sweep 跳过非 tile 障碍。本包 AV 阶段已用 `+X`（`wall_east`）和 `+Y`（`wall_north`）双障碍实证首次接触停墙，负轴行碰撞修复归 `auto-ui` / `PLAN-103` owner。

D-05（2026-12-02，阻塞 T-03..T-06 的 AC/A2R 格与 T-07..T-10 整包终审/归档）：AV 阶段已全绿并通过独立 phase 复审（`a6232e5`，`IF-AGE-GFX-AV/AG023`）；但 AC/A2R 格与最终归档受跨仓上游缺口阻塞——①`auto-ui/PLAN-103`（承接 UI058 r8 的 topdown2d AC/A2R、双后端 AG023 配方与 `IF-TOPDOWN-TOUCH-ROUTE`）仍 `drafting 0/8`；②`ace-a2x-rust/src/lower.rs:1458-1469` 拒 AGE host op 的 `VT::Str` 形参（阻断 `render2d.spawn`/`frame`、`image2d.png`）；③`ace-native/src/acmod_host.rs:392-431` 缺 `image2d.png`。唯一树 `D:/autostack/.wt/ag-023/ag-examples`（`codex/plan-023-dev` @ `a6232e5`）与 `D:/autostack/plan-artifacts/plan-023/ag-examples/` 按 §5 保留干净。**解除动作需用户决策**：(A) 先授权交付上游 `auto-lang`（`VT::Str` / `image2d.png` / `IF-TOPDOWN-TOUCH-ROUTE`）与 `auto-ui/PLAN-103`，随后在本树补齐 AC/A2R 格并完成整包终审归档；或 (B) 仿照 `UI058 r8 → PLAN-103` 裁定将本包收口为 AV 面先合入主线并把 AC/A2R 格整体转交新建后继计划（同时确认如何处理主检出已有 11-11/11-17 未提交规划文档）；或 (C) 暂保 `executing` 等待上游落地后再续。

材料唯一`D:/autostack/plan-artifacts/plan-023/ag-examples/`，开工核跨仓同号owner并登记用途/在途；B/SDK副本/target/ZIP/截图/原日志均自有子scope。merge必要摘要折Plan后核所有实际输出，fresh guard清唯一树/删自有scope构建物，具名owner/理由/关闭条件hold例外；禁链接、不清外仓同号。
