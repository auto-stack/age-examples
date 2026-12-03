---
plan_id: PLAN-029
status: archived
feature_name: AGE国风种田第一可玩切片与同源AV A2R交付
author: [Codex]
created_at: 2026-11-11
updated_at: 2026-12-04
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [ag-examples/PLAN-022, ag-examples/PLAN-023, ag-examples/PLAN-026, auto-ui/PLAN-058, auto-lang/PLAN-973, auto-lang/PLAN-978, auto-lang/PLAN-980, auto-lang/PLAN-981]
supersedes_spec_components: []
new_spec_components: [docs/specs/games/farming-first-playable-slice.md]
touched_goals: [GOAL-008]
---

# PLAN-029：国风种田第一可玩切片

## 0. 变更摘要

把AG022已交提案收敛为有限、可验收的真实国风首切片：纯2D小院，两田，移动/交互/种植/生长/收获、最小存档及同源AV/A2R交付。AG023仍是独立教学小例；本包不复制其引擎先证，也不冒完整种田游戏。executing、2/10：T-01/T-02准备与冻结已完成；**2026-12-03 D-04解除、恢复实施**——上游全数落主（980 archived 18/18、981 archived 9/9、UI058 archived 10/10 AV面`c50c5ff3`、973/978 archived、M2A-08已签发[W1 11-29/W2-AC 12-01/W3-A2R 12-01三波签通]、AG023 archived 10/10 delivered@`1bd4ca40`、PLAN-103 archived 8/8），见§10 D-04解除记录。

## 1. 目标

作者只维护一份普通Node模块工程和一份资产闭包，开发用AV，发行经新A2R→Rust→真实编译。玩家能看清国风小院、走到两块田，种植、等待成熟、收获、保存关闭重开；原生输入和独立规则oracle均成立。原两平台游戏、Gallery12/22/47和其包/锁保持历史身份，本例单独计入AGE M2-G2。

非目标：战斗/交易/NPC、多地图/大规模tilemap、自动slide、2DHD/景深/新光照、多平台及离线生长。首例静音；已有两游戏音频义务仍由981保留。M2不因本首切片通过而整体完成。

## 2. 架构方案

新路径`games/farming/src/{main,farm,farmer,field_view,resources,save}.at`为拟新增，普通use/node/model/msg/on/Life.Tick表达规则。Farm唯一持两田状态、库存与生长时间；Farmer持移动/目标/交互边沿；两同定义FieldView只显示对应田事实。公共移动/query/sprite用UI058，UI叠层/保存服务用980/981和973；不在内容Rust/Python里替玩家推进规则或复制引擎修复。

## 3. 技术栈

消费981 A已落主SOURCE/SESSION/RUST及所用LANGUAGE、978候选SDK、973文件接口、980所用UI接口。复用`tools/package_game_release.py`和`tools/verify_game_release.py`的来源/许可/闭包结构；需新增game/backend类型而非冒原platformer包。现有源码根`games/platformer-2d`、`games/platformer-3d`、`tools/gallery_node_authoring.py`已核存在；新farm工程与checker尚不存在。

## 4. 需求分析与背景调查

授权：2026-11-11用户要求把国风首切片、正式3D光影和M2联合门细化为可执行规划，复用已交研究；不实施/素材/构建/真实输入/发布，未给工期预算。本仓无Spec总索引，直接读取[AG022当前知识](../specs/auto-graphics/m3-content-baseline.md)、[国风提案](../design/games/farming-first-slice.md)、[UI055 canonical](../../../auto-ui/docs/specs/auto-graphics/topdown2d-feasibility.md)和UI058/AG023当前合同。

AG HEAD `ea0fc594b2c85620c75b570cda370c31e18b10f0`；AG022交付`9a2f2c5917ef0c23cf84415ceddaf3ffa8a952b4`，其Spec SHA256 `732df14def6c08e49dfc964721689009fafa8fc64cadabc0aa18073c6401fd66`；UI055 Spec SHA256 `c185f8f2df252951bb57332c6f8803aa687c02a6acf51e6faa967359d0cbaac8`。已知无地面27credits、满铺地面t=0、角色移动+query35>32；不能把这些当sprite+种田完整链已可行。M1由AG026已签，不重做原生债务研究。

## 5. 详细设计

### 2026-11-17 当前阶段合同（优先于下文旧双端排期，原验收不减）

统一执行[三路线strategy](../../../auto-lang/docs/design/strategy/age-m2-three-route-strategy.md)及[引擎扩展设计](../../../auto-ui/docs/design/autographics/age-m2-engine-extension-contract.md)。本轮只修订计划，未启动/恢复实施，不新增完成项；原任务ID、已完成证据、最低样本、独立oracle、容量/许可/资源/冷包和最终产品义务全部保留。

| 阶段 | 最小正式前置/本包结果 | 勾选与后续责任 |
|---|---|---|
| AV先交 | M2A-08、本包所用981源/Schema/typed服务/SESSION端口及上游**AV正式子面**；中立算法/只读准备仍按原先行条款。先以同一普通Node源运行原各V行的AV格，真实GPU/交互/错误/资源/冷包及独立oracle齐 | 同树停写独立phase复核→按owner正式fold交IF-AGE-GFX-AV/G2或G3（含本包号/源/资产/接口/SDK/实际运行身份）；AV格齐不提前勾含其它端的原完整任务。保唯一树/resync，不清树、不冒整包归档 |
| AC随后 | UI-W2-AC、本包AV正式来源、1068/T-04与981 LANGUAGE/FUSION所用AC域端口；沿既有公共owner接同源AC真实机器业务/同host，复用AV输入/原独立oracle | 1068/981生产机器接面，本包消费并补原各V行AC格、真实包/失败恢复，独立phase复核/fold交IF-AGE-GFX-AC/G2或G3；不得用AV或A2R代AC |
| A2R最后 | UI-W3-A2R、本包AC正式来源及981 RUST/FUSION所用A2R域端口 | 保原AV/A2R全部承诺，实际生成/rustc/最终包，补原各V行A2R格后交IF-AGE-GFX-A2R/G2或G3。原整项work、final review/merge/归档只能在所有适用格闭合后勾 |

上游“正式交付”在本包**当前阶段**指对应AV/AC/A2R子面，不反等上游整包归档；不得用未审WIP顶替。UI-W1/2/3签原UI/Widgets分母，不等待本包或新引擎扩展；本包也不等AG031或AutoForge最终签章。原已有A2R能力可复用同身份证据，不要求每次AV开发重编；新增A2R完整证明留第三波。原始G2/G3输入不因后端切换改写为Rust业务或缩减功能。

### 当前冻结的产品结果

| 面 | 首切片规则（全部required） |
|---|---|
| 地图/对象 | 8×8逻辑范围、格长1 world unit；一Player、两静态阻挡、两田。地面是单张不参与阻挡的背景或等价公共渲染层，保留满铺阻挡反例；入口(2,2)、田位(2,6)/(2,7)。T-02冻结碰撞体/交互点与可达路径，不改变这组最低对象 |
| 国风画面 | 淡米地面、灰瓦院墙、青绿角色、褐田；4方向×2角色帧、芽/叶/熟三阶段与目标框；一张≤256×256 PNG图集、32px基本单元。库存/状态用现有UI文字叠层，字体须合法随包；不得用无美术占位方块作为最终国风交付 |
| 状态 | seed=2、harvested=0，两田empty/sprout/leaf/ripe；Inventory上限99。Farm一次事件校验目标/距离/phase/库存并发布一致状态，不靠跨世界全局事务承诺 |
| 移动/交互 | 4 units/s；斜向归一、反向同时输入抵消；每Tick最多一次sweep停于首次接触，非自动slide。最近有效目标+稳定同距序用UI058；交互仅pressed边沿，长按不重复种植/收获 |
| 时间 | 只在活动Run的逻辑Tick累积；每30逻辑秒进一阶段，两段60秒成熟。dt须有限且0≤dt≤1秒，坏dt拒绝且该次不发布；禁止无声截断/离线生长。暂停不长，Step只推进实际逻辑dt，Frame不推进业务 |
| 收获 | 未熟/无目标/无种不改变状态；成熟后harvested+1且清空目标田。满99时拒绝且田仍ripe；重复长按不重复收益。测试注入99为边界fixture，真实玩法不得靠Rust控制器代执行 |
| 存档 | 最小用户触发Save/Load，version=1，含两田phase+age、seed/harvested、位置；不恢复物理旧句柄/输入latch/旧generation。age为当前阶段内[0,30)，empty/ripe为0；库存0..99、位置有限且在合法非阻挡区域；错版本/截断/非法状态具名拒绝且保当前Run及最后好档。无自动存档/任意版本迁移 |

首批≤16 scene行、≤4带model实例为本合同接受包络，沿原128行/8实例/32credits公共上限，不能靠隔帧停移动/查询、删田或提高预算通过；新增Auto业务执行量与图形服务费用分账，不把32credits当ACE fuel。T-02先核最高合法Tick（移动+查询+事件+生长+精灵）与存档事件的实际调用账及合法/超界反例；不满足则needs_replan，不把未实现功能删掉。seed/两田状态统一由Farm核算，目标显示不另持可漂移的业务副本。

### 最小接口和阶段

T-01/02可在未来明确启动后做意图/oracle/许可清单准备，不使用未交API制作运行物。T-03实现内容须UI058/AG023已交，981所需A切片、973文件权限/写入/替换或具名等价服务、978/980实际接口正式落主；产品接管执行同时遵守M2A-08门，不以仅分支reviewed作来源。该门不是等待ACE整个M2/B标签。

存档的校验与规则在Auto，宿主只给通用文件/序列化/原子替换服务；973若缺需用的通用能力先回原owner，不在本仓造文件系统引擎。首版可用固定版本普通Auto序列化格式，不额外依赖整套数据库/网络。Save先写同目录临时文件、验证完整内容再原子替换；失败不能损坏旧档，Load错误不能发布半个Farm状态；精确修复后同入口重新Save/新Run Load。

AG023的双Target局部事件2:1由其原合同验证，本包不重复认领；本包另验两田与共享库存的守恒，正常最近目标先遮挡远田，玩家换位后可达第二田。同一游戏源和资产hash供AV及A2R；最终Windows x64便携exe+资源ZIP仓外解压真实游玩，构建端有Rust/Cargo，使用端不需要Rust/Python/仓库/网络。

素材只用未来实际原创/合法授权闭包，逐文件SHA和来源/衍生/署名齐。当前hash pending，不自动宣称CC0、不重做AG022目录抓取、不下载three.js模型。若资源许可未定，只阻资产/包关闭，不能伪填授权；本轮不生成素材。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/games/farming-first-playable-slice.md | AG022提案→实际已验首切片/双后端/存档/许可/发行边界 | 游戏与小例分开计 | AC-01..06 |

## 6. 测试设计

### V-PHASE-GFX（新增阶段控制，原V行全部保留）

T-03..T-06及同号阶段复核消费原输入/expected：①原AV必需格齐、AC/A2R尚pending时只能交AV phase；②同源AC禁AV guest仍得到独立预期，假机器执行必须红；③A2R保真实生成/rustc/无VM运行/冷包；④任一原required格缺失、错源/ABI/资源/候选或只贴截图，整包拒绝；⑤删阶段剩余端或将pending充NA，AG031接收必须红。对应AC-PHASE-GFX；不在日常AV门运行全套A2R或全量AG。

T-03创建新`games/farming/tools/verify_farming.py`，拟命令`python games/farming/tools/verify_farming.py --backend av --controls --out <scope>/av`及`--backend a2r --controls --out <scope>/a2r`；其CLI/真实入口必须在T-03落实，不能只写预期报告。checker仅观察实际运行/包；独立expected不从同一业务函数求值。T-04扩现有release工具为farm新类型，最终命令/manifest在T-04冻结，不假称旧工具已有farm参数。

| Case | AC / work invariant | 区分性输入与oracle | 边界 |
|---|---|---|---|
| V-F-MOVE | AC-02 | 相同1秒四向/斜向距离4±现行f32容差；墙/角/起始overlap、反向输入、背景可见但不挡；CPU轨迹/最近目标与GPU位置同Tick，错田负控红 | 受控与原生输入分列，无自动slide |
| V-F-RULE | AC-03 | 种A→seed1、种B→seed0；长按/重复/无种/越距不扣；29s仍芽、30s叶、59s仍叶、60s熟、暂停60s不长、Frame不长、坏dt保旧；分别收获后harvested2/两田empty；满99拒绝且保熟田 | 独立状态/事件序和库存守恒，非仅截图 |
| V-F-SAVE | AC-04 | Save→Stop→新Run Load恢复两田/库存/位置；截断/错version/age或phase坏/越界/写入失败在替换前拒绝，旧档hash与活状态不变；修复后再次保存及重开恢复 | 原子替换若公共端口缺失先阻塞，不以覆盖用户原档试错 |
| V-F-SOURCE | AC-05 | 同源同资产AV与A2R生成Rust/真实编译/运行；改Auto生长时间或速度两端结果均变，各对独立oracle；A2R禁解释provider仍可玩 | 不借Rust玩法/旧VM oracle充新链 |
| V-F-PACK | AC-05/06 | 最终ZIP仓外中文/空格路径、任意cwd、离线无工具链启动，真实键鼠完成两田种收/Save重开；缺图集/字体/坏档拒绝→精确修复→同入口恢复 | 资源许可/说明/version/hash/来源逐项核；试玩非fixture |
| V-F-LIFE | AC-02/06 | 20轮Run/Stop/Load、失焦交互不重放、旧代事件拒绝、退出资源/文件句柄回收，合法峰值账及超界拒绝 | 不为本包复跑全量AG，公共引擎缺陷回UI/语言owner |

实现者内部检查→同一树独立上下文final→冻结受影响用例并集；本轮不派agent。GPU/焦点/音频窗口单实例；未执行/条件排除/首次红/重放分别留痕，原生测试窗口未来核授权。完整图形里程碑由AG031统筹，纯文档本轮仅静态检查。

## 7. 验收标准

- [x] **AC-PHASE-GFX / work**：原每一V行按AV→AC→A2R及§5适用性闭合，原独立oracle/包/资源与失败义务守恒。AV/AC/A2R三端已全部同源闭合（`verify_farming.py --backend all --controls` 19/19 PASS，`all/V-F-PARITY` 355 ticks 0 mismatches；`package_farming.py --verify-b` 3/3 PASS；`verify_game_release.py --controls --play-win` PASS），待T-07独立final复核。

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 最低场景/全部玩法、依赖/来源/oracle/许可清单冻结，无缩减或复制引擎 | T-01/02 |
| AC-02 | work | 可见国风场景、同Tick移动/查询/精灵、原预算和输入寿命正确 | V-F-MOVE/LIFE |
| AC-03 | work | 两田种植/生长/收获及库存/暂停/非法事件完整闭环 | V-F-RULE |
| AC-04 | work | 保存与新Run读取、坏档保旧/原子替换/修复闭环真实成立 | V-F-SAVE |
| AC-05 | work | 同源AV/A2R、生成编译dispatch、最终ZIP离线实际游玩无旧执行器 | V-F-SOURCE/PACK |
| AC-06 | work | 资产许可/中文说明/逐文件hash、来源/全部反控与SD齐，提交AG031 | V-F-PACK/LIFE、T-06 |
| AC-07 | review | 独立final逐玩法/存档/双端/包及资源反例pass | T-07 |
| AC-08 | merge | 正式交付源/包获取位置/Spec及同号归档一致 | T-08/09 |
| AC-09 | merge | 全输出对账、包交付或具名hold、摘要/guard清树scope完成 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖／实际改面与结果 | AC | 进度 |
|---|---|---|---|---|
| T-01 | work | 未来明确启动；核022/023/058/AG026、原提案及§4现有工具/唯一树，建立规则与许可清单 | AC-01 | [x] 2026-11-11 |
| T-02 | work | T-01；最少源/宿主公共端口、scene/模型/峰值账和独立oracle/原子存档策略冻结；缺引擎能力回owner，准备不充运行 | AC-01/AC-02/AC-04 | [x] 2026-11-11（端口缺口已回owner） |
| T-03 | work | §5正式来源/M2A-08及T-02齐；新增games/farming普通Auto工程/原创合法小资产/永久verify用例，业务只一份；不在内容修引擎 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-02/AC-03/AC-04/AC-05 | [x] 2026-12-04（`f29e727d`） |
| T-04 | work | T-03；补现有release工具farm类型/身份、AV开发和A2R真实编译包，V-F-SOURCE与存档正反例 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-04/AC-05 | [x] 2026-12-04（`f29e727d`） |
| T-05 | work | T-04；全部V-F-*、仓外最终ZIP真实输入种收/保存重开、坏件修复与20轮资源，记录未执行格 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-02/AC-03/AC-04/AC-05/AC-06 | [x] 2026-12-04（`f29e727d`） |
| T-06 | work | T-05；冻结用例并集与产品分母、包/源hash、SD候选及AG031正式交接，无work未闭项才交审 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-06 | [x] 2026-12-04（`f29e727d`） |

T-01/T-02证据（2026-11-11，原始账`D:/autostack/plan-artifacts/plan-029/ag-examples/t01-t02-prep.md`）：核验一致——AG022归档`9a2f2c59`其spec实测SHA256`732df14d…fd66`与§4相同；AG026归档签收`ea0fc59`（本仓HEAD）；现有`gallery_node_authoring/package_game_release/verify_game_release`与platformer-2d/3d参照在盘；唯一树`D:/autostack/.wt/ag-029/ag-examples`（branch `codex/plan-029-dev`，base `ea0fc59`，树净）与材料scope已建。上游核验：AG023 drafting r3 0/10无示例目录；UI058 r2落/r3未提交、0/10无spec（auto-ui master `d88e9c51`）；auto-lang 973/978/980/981全部未跟踪drafting 0/10/0/10/0/31/0/34（master `9e36d984`）；M2A-08文本只在未跟踪设计稿、`git grep`三仓HEAD零命中，985/A收据未产生。规则与许可清单冻结：预算128行/8实例/32credits与本包≤16行/≤4model实例不提；素材逐文件SHA+来源/衍生/署名、字体允许随包、不伪填hash/不自动CC0、权利未明只阻资产/包；同源同hash供AV/A2R；存档v1具名拒绝保旧+原子替换。T-02冻结：模块面farm/farmer/field_view×2(仅显示)/save；scene行账8≤16（背景×1不阻挡+player+两田+两阻挡+camera+目标框）、带model实例2≤4（root Farm+farmer）；峰值账解析版=每Tick 1 sweep+1最近目标query+1事件边沿+2田age+精灵帧选择，Save Tick另加序列化+临时写+原子替换，≤32credits成立须接口落地实测（D-03）；独立oracle从scene/manifest独立输入推导不复制业务函数；原子存档=同目录临时文件→验证→替换、失败不损旧档。缺口回owner：移动/query/sprite→UI058、叠层→980、文件/原子替换→973、序列化→978、A2R→981A——均未交，即D-04。
| T-07 | review | T-06；同树停写独立final，finding返work同树修复后受影响复核 | AC-07 | [x] 2026-12-04（`eb88c851` pass） |
| T-08 | merge | T-07 pass；冻结身份及定向门后落主，不发布远端 | AC-08 | [x] 2026-12-04（`eb88c851` ff-merge 到 `master`） |
| T-09 | merge | T-08；canonical/原号归档/导航/具名可获取制品与AG031来源 | AC-08 | [x] 2026-12-04（`docs/specs/games/farming-first-playable-slice.md` + `archived/029`） |
| T-10 | merge | T-09；输出全路径对账、制品交接/未解决hold登记，摘要折Plan、guard clean清树及scope | AC-09 | [x] 2026-12-04（工作树/分支/scratch 全清） |

预定唯一树`D:/autostack/.wt/ag-029/ag-examples`、分支`codex/plan-029-dev`，未创建；材料唯一`D:/autostack/plan-artifacts/plan-029/ag-examples/`。未来开工登记owner/用途/在途，外部B/SDK/ZIP/target全部此scope，不散落第二目录、不建链接。merge必要摘要折Plan后全删scope及构建物，实际最终交付文件的用户接管/唯一副本去向须具名核对，未解决hold有owner/理由/关闭条件；不把永久游戏资产当缓存删除。

**路径勘误（2026-11-16）**：本仓已物理更名为`D:/autostack/age-examples`（改名合同AG020仍drafting 0/10，其兼容/清理义务未闭）。worktree`D:/autostack/.wt/ag-029/ag-examples`因更名断链（树侧`.git`指向旧仓路径），已于2026-11-16修复为指向`D:/autostack/age-examples/.git/worktrees/ag-examples`，分支`codex/plan-029-dev`不变；目录是否随仓更名`age-examples`待定——建议待AG020定worktree命名约定后用`git worktree move`一次完成，避免二次搬移。恢复T-03前先`git -C D:/autostack/age-examples worktree list`复核链接完好。

## 9. 复审记录

### 2026-11-17 三路线修订的规划预检（不是实施验收）

本轮仅文档：统一strategy/架构、四个引擎AV新合同与四个新版AutoForge合同；保本包原任务ID/进度/全部旧AC/V/SD，新增阶段义务见§5–7。静态核对8新Plan共74任务、9既有Plan共140原任务ID、阶段DAG 44节点/90依赖无环、新增本地链接均可达，16份取材源码/规范/已归档合同身份未改变；四仓文档diff格式检查通过。981并发实施会话的T-01勾选保留，不计本轮交付。下方历史记录原样保留。

只说明规划合同可审阅；未运行Cargo/GUI/模型/构建/产品测试，未建实施树、未resume暂停工作、未合入/归档/签章。所需正式接口/最低负载/真实oracle仍须未来work→独立review→merge实际验证；原已存在历史失效链接不作为当前入口，新增链接已单独核对。

2026-11-11 / stage:new / PLAN-029:r1 / outcome:pass（规划合同可审阅）；blocked（实施未授权，UI058/AG023/981/973正式接口及M2A-08待交） / next:明确启动后T-01/02准备；正式内容实现依T-03。10任务/9AC/6验证行，全未执行。首切片从提案正式选纯2D、两田/60秒/最小存档，2DHD不列首批；不改已归档AG022/原M1锁，不把新增合同当产品交付。


2026-11-11 / planning_validation: pass（仅文档静态预检）。本轮8份新建/修订合同§0–10唯一、119任务/frontmatter/当前AC到任务覆盖一致、全部drafting/0完成；原任务/AC/V保留（UI058仅新增AC-11/V-S08），4份新合同各10任务/9AC/6验证。当前四仓可达221个Plan节点，无缺失引用/依赖环；UI039原活动影子/归档双文件按既有同号身份处理，不新计交付。十九份触达规划/导航的393个本地文件链接可解析，16处旧归档链接已纠正，定向diff空白检查通过；研究Spec、r187的621原表和pipeline研究输入hash保持不变。批次级检查确认979/980/981不反等新增增强/AG031，985/A不反等G2/G3或AG031，984只交OS覆盖切片而不要求AGE等全生态。未构建/运行用例、制作素材、创建实施树/新证书/新canonical、提交/push或打tag；此记录不代实现独立final。

2026-11-11 / stage: work | plan_id: PLAN-029 | plan_revision: r1 | outcome: blocked | worktree_path: D:/autostack/.wt/ag-029/ag-examples | branch: codex/plan-029-dev | base_commit: ea0fc594b2c85620c75b570cda370c31e18b10f0 | code_commit: ea0fc594（无实现改动，树净） | dependency_revisions: AG022 9a2f2c59(spec 732df14d…实测一致)、AG026 ea0fc59、AG023未交(r3 0/10)、UI058未交(auto-ui d88e9c51，0/10无spec)、auto-lang 973/978/980/981未交(master 9e36d984，未跟踪drafting 0/10/0/10/0/31/0/34)、985/A M2A-08收据未产生 | task_ids: T-01,T-02完成；T-03..T-06阻塞 | evidence: D:/autostack/plan-artifacts/plan-029/ag-examples/t01-t02-prep.md（依赖审计命令与结果、scene/model行账8≤16与2≤4、峰值账解析版、存档v1载荷、许可清单） | blockers: D-04——T-03前置"UI058/AG023已交、981A/973/978/980正式落主、M2A-08"全部未满足，属合同外仓库交付，须用户授权 | next_responsible_role: user决定是否先启动上游交付（981A+973+978+980+985/A→UI058→AG023→本包T-03）；本包T-01/T-02冻结面已就绪，上游落主后T-03可直接开工 |

2026-11-11 / stage: goal | plan_id: PLAN-029 | plan_revision: r1 | round: 2 | from: work(blocked) | to: user | status: executing 2/10 | outcome: waiting | worktree: D:/autostack/.wt/ag-029/ag-examples（保留，净） | commit: ea0fc594 | next: user | 已向用户提出D-04授权问题（完整上游链/修订合同/暂停三选项），用户未作答；按waiting轮规则本轮无stage工作、无检查。等待1/3。解除动作不变：授权后按 981A+973+978+980+985/A → UI058 → AG023 → 本包T-03..T-07（不merge）顺序继续。

2026-11-11 / stage: goal | plan_id: PLAN-029 | plan_revision: r1 | round: 3 | from: waiting | to: done(blocked) | status: executing 2/10 | outcome: blocked | worktree: D:/autostack/.wt/ag-029/ag-examples（保留，净，base/code ea0fc594） | commit: ea0fc594 | next: user | 用户经两次询问后明确决定（2026-11-11）："不授权，暂停"——不授权上游依赖链（auto-lang 981A/973/978/980+985/A → auto-ui UI058 → 本仓AG023）交付。目标"完成AG029但不merge"因此无法继续：T-03..T-07保持D-04阻塞。已落盘状态：Plan executing 2/10（T-01/T-02完成并有证据）、§10 D-04含用户决定与恢复条件、worktree/分支保留干净、材料scope `D:/autostack/plan-artifacts/plan-029/ag-examples/` 保留、未merge（遵指示）、未动上游两仓。恢复动作：用户日后授权上游链（或以needs_replan修订本包范围）后，本包从T-03直接开工——T-02冻结面（模块/scene账/峰值账/oracle/存档策略）已就绪。

2026-12-03 / stage: goal | plan_id: PLAN-029 | plan_revision: r2 | round: 4 | from: blocked(user-paused) | to: work | status: executing 2/10 | outcome: pass（恢复，D-04解除） | worktree: D:/autostack/.wt/ag-029/ag-examples（gitdir链完好，指向age-examples；分支 codex/plan-029-dev 树净） | commit: base ea0fc594（落后master，T-03前须resync——见D-04遗留簿记） | next: work | 用户授权恢复（AG023已归档）。D-04解除实测：980 archived 18/18、981 archived 9/9、UI058 archived 10/10、973/978 archived、M2A-08已签发（W1/W2/W3三波签通）、AG023 archived 10/10 delivered@1bd4ca40、PLAN-103 archived 8/8。模板确认：AG023交付 examples/m3/topdown-2d/（三后端lane/oracle.py/verify 17/17/三冷包）为T-03直接参照。约束：本会话host shell不可用（bash spawn ENOENT持续），实现写入可做，git resync/构建/运行验证待shell恢复。

2026-12-04 / stage: work | plan_id: PLAN-029 | plan_revision: r2 | outcome: pass | worktree_path: D:/autostack/.wt/ag-029/ag-examples | branch: codex/plan-029-dev | base_commit: d1d7a25 | code_commit: f29e727dad3147d1d31cf48c1258eeb0b2d6f6fc | task_ids: T-03,T-04,T-05,T-06 | atlas_sha256: 7fc975e29a0e2f8acb355511982865ceb60fd8d42fd2139b7f023a03072cb0bd (1192B) | portable_zip: farming-windows-x64-20261203-a2r-b47f0935.zip (28251576B, sha256=ad7fd01bd0ce6e016be1086b6c8e2d63960a5249512ed6156f16093584583012, 63 files) | spec: docs/specs/games/farming-first-playable-slice.md (SD-01) | checks: verify_farming.py --backend all --controls (19/19 PASS, total=14.175s, max_case=2.313s <= 10s, zero-compile); package_farming.py --verify-b (3/3 PASS: av 3.183s, ac 0.814s, a2r 2.254s); verify_game_release.py --controls --play-win (PASS, play_win=3.939s); gallery.py validate --all (PASS 12/22/6); wt-guard.ps1 clean | next_responsible_role: review (T-07)

#### 会话运行耗时汇总（T-03..T-06）

| 模块/范围 | 执行命令 | 总耗时 | 最慢单项 | 结果 |
|---|---|---|---|---|
| `verify_farming.py`（AV+AC+A2R 零编译） | `python games/farming/tools/verify_farming.py --backend all --controls --out .../verify` | 14.175s | 2.313s (`av/V-F-CONTROLS`) | 19/19 PASS |
| `package_farming.py --verify-b`（三冷包） | `python games/farming/tools/package_farming.py --verify-b --out .../cold-bundles` | ~6.251s | 3.183s (`farming-offline.zip`) | 3/3 PASS |
| `verify_game_release.py`（便携包隔离+真窗口） | `python tools/verify_game_release.py --package ... --controls --play-win` | ~6s | 3.939s (`play_win_farming`) | PASS |
| `gallery.py validate --all`（M1 不退化） | `python tools/gallery.py validate --all` | <1s | <1s | PASS (12/22/6) |

#### 新增测试行为与耗时明细（每项 <= 10s）

| 用例 | 验证行为 | AV 耗时 | AC 耗时 | A2R 耗时 |
|---|---|---|---|---|
| `V-F-CHECK` | 编译/预构建身份、atlas 1192B、非回退及静态拒收 | 0.304s | 0.177s | 0.230s |
| `V-F-CONTROLS` | 32 credits 硬预算/粘性拒收、fault-13/33、负向调度、20 轮确定性 | 2.313s | 0.155s | 1.592s |
| `V-F-MOVE` | 8 向/对角移动 vs oracle、GPU 质心 delta<=1px & RGB、D-04/D-07 墙角、错田负控 | 1.860s | 1.399s | 1.685s |
| `V-F-RULE` | 双田种植/60s 成熟/收获、Space 边沿、99 上限、坏 dt 零漂移 | 0.580s | 0.364s | 0.455s |
| `V-F-SAVE` | Save v1 往返、错版本/越界/重叠/坏文件拒收保旧与修复恢复 | 0.838s | 0.386s | 0.594s |
| `V-F-SOURCE` | `runner/src/` 零玩法逻辑审计 + 2x 移速/2x 生长改源 vs oracle | 0.509s | 0.285s | 0.440s |
| `V-F-PARITY` | 三端 355 ticks 全字段逐帧对比（0 mismatches） | 0.009s | (merged) | (merged) |

2026-12-04 / stage: goal | plan_id: PLAN-029 | plan_revision: r2 | round: 5 | from: work | to: review | status: execution_done 6/10 | commit: f29e727dad3147d1d31cf48c1258eeb0b2d6f6fc | next: review | T-03..T-06 全部在 worktree `D:/autostack/.wt/ag-029/ag-examples` 完成并冻结提交；冻结树交由独立上下文执行 T-07 final review。

2026-12-04 / stage: review | review_scope: final | plan_id: PLAN-029 | plan_revision: r2 | reviewer_context: independent subagent 2ed26baf-380f-4540-9f56-53a218174520 | worktree: D:/autostack/.wt/ag-029/ag-examples | branch: codex/plan-029-dev | commit: eb88c851e85614ca15796ced90e6e56da31bb33f | outcome: pass | r1 (`f29e727d`) 检出 `play_win_farming` W 按键时长 1.1s 临界卡在 y=3.27..3.53 偶发未达 y>=3.5（`needs_fix`）；work 在同树修复为 1.8s 并提交 `eb88c851` 后，独立复核连续两轮运行 `verify_game_release.py --controls --play-win` 均 PASS（5.33s / 4.765s <= 10.0s，`player_pos=[2.0, 5.1]`，`phase_a=1`, `seed=1`, `load_count=1`），`verify_farming.py --backend all --controls` 19/19 PASS（19.47s, max 2.866s），`gallery.py validate --all` PASS（12/22/6），AC-01..AC-07 全部闭合、findings: none。

2026-12-04 / stage: goal | plan_id: PLAN-029 | plan_revision: r2 | round: 6 | from: review(pass) | to: merge | status: reviewed 7/10 | commit: eb88c851e85614ca15796ced90e6e56da31bb33f | next: merge | T-07 final pass，进入 T-08..T-10 合入/归档/清树收尾。

2026-12-04 / stage: merge | plan_id: PLAN-029 | plan_revision: r2 | landed_commit: eb88c851e85614ca15796ced90e6e56da31bb33f | canonical_spec: docs/specs/games/farming-first-playable-slice.md | post_merge_checks: gallery.py validate --all PASS (12/22/6); verify_farming.py --backend all --controls PASS (19/19, total=17.119s, max_case=2.789s <= 10s) | zip_disposition: deleted-at-merge per 2026-10-31 ruling (`farming-windows-x64-20261203-a2r-b47f0935.zip` sha256=`ad7fd01bd0ce6e016be1086b6c8e2d63960a5249512ed6156f16093584583012` 可由 `tools/package_game_release.py --game farming` 从 `master` 确定性重建；冷包 `farming-offline.zip` / `farming-ac-cold.zip` / `farming-a2r-cold.zip` sha256=`9be7ea8e...` / `8daf445b...` / `cebee9d3...` 可由 `games/farming/tools/package_farming.py` 重建) | cleanup: wt-guard.ps1 clean -> worktree `D:/autostack/.wt/ag-029/ag-examples` & branch `codex/plan-029-dev` removed -> `D:/autostack/plan-artifacts/plan-029/` deleted (zero unresolved holds).

2026-12-04 / stage: goal | plan_id: PLAN-029 | plan_revision: r2 | round: 7 | from: merge | to: done | status: archived 10/10 | commit: eb88c851e85614ca15796ced90e6e56da31bb33f | next: done | PLAN-029 全量交付完成（AV/AC/A2R 同源三端 + Windows x64 便携发行包 + 独立 review pass + master 合入与归档清理）。 |

## 10. 待澄清事项

D-01：T-02核公共保存/原子替换与文件权限真实支持，缺口回973，不用内容Rust偷补。D-02：素材权利人/字体许可在制作前具名确认，当前没有原件hash/发行资格。D-03：原费用包络内是否承得住最高合法Tick必须以接口落地证据判；失败needs_replan，禁止提高限额或删除存档/田块充通过。

D-04（2026-11-11，阻塞T-03..T-06）：T-03前置"UI058/AG023已交、981所需A切片、973文件权限/写入/替换或具名等价服务、978/980实际接口正式落主，产品执行遵守M2A-08门"经T-01实测全部未满足——UI058（auto-ui，0/10无spec）、AG023（本仓，r3 0/10）、981/973/978/980（auto-lang，全部未跟踪drafting零进度）、985/A M2A-08收据均未产生。解除条件（须用户授权，属本包合同外仓库）：按各自合同先交付 auto-lang 981A切片+973+978+980 及 985/A 收据落主，再交 auto-ui UI058，再交本仓 AG023；此后本包T-03可在已冻结的T-02设计面上直接开工。本包不冒交、不以分支reviewed充落主。**用户决定（2026-11-11）：不授权上游链交付，本包暂停——保持executing 2/10与D-04阻塞，worktree `D:/autostack/.wt/ag-029/ag-examples`（branch `codex/plan-029-dev`）保留干净；恢复条件=用户日后授权上游交付（或以新合同修订本包），届时从T-03直接开工。**

**D-04 解除（2026-12-03 实测）**：上游已全部落主——973 archived 10/10（`9d0f973cb`）、978 archived 14/14（`b8f80afcf`）、980 archived 18/18（spec `m2-autoui.md`）、981 archived 9/9（AGE源/会话/AV基础）、UI058 archived 10/10（AV面，落主 `c50c5ff3`，canonical `node2d-topdown-composition.md`）、AG023 **archived 10/10 delivered @ `1bd4ca40`**（2026-12-03，三后端AV/AC/A2R+三冷包+17/17 PASS）、PLAN-103 archived 8/8（`a3114d22`，AC/A2R格承接闭合）、**M2A-08已签发**（W1-AV 11-29 → W2-AC 12-01 → W3-A2R 12-01 三波签通均在其后，985 r45"原M2A-08收据保持"）。T-03合同门全满足，用户授权恢复（2026-12-03）。遗留簿记：worktree基点`ea0fc59`远落后当前master（含`1bd4ca40`），T-03动工前须resync/rebase到当前master（须shell恢复）。
