---
plan_id: PLAN-016
status: archived
feature_name: AutoGraphics完整三维平台探索收集游戏
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-04
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-035, ag-examples/PLAN-014]
supersedes_spec_components: []
new_spec_components: [docs/specs/games/platformer-3d.md]
touched_goals: [GOAL-008]
affects: [games/platformer-3d]
---

# PLAN-016：完整G3三维平台探索收集游戏

## 0. 变更摘要

在本仓`games/platformer-3d/`交付一个真实Auto/Node多模块完整小游戏，承接原G3-01..08、原固定关卡与必要表现/声音/HUD/编辑/离线发行义务。引擎由UI035实际交付提供，本仓不写Rust玩法或补引擎。不同于引擎最小夹具和Gallery演示；游戏不计22个Gallery入口。[设计](../design/g3-game-contract.md) · [引擎合同](../../../auto-ui/docs/plans/035-autographics-node3d-audio-hud-composition.md)。drafting r1、0/10，暂不实施。

## 1. 目标

1. 同一可操作程序完成相机相对四向移动/跳跃/地墙顶支撑、三币一次收集、危险及坠落失败、集齐终点获胜、两类终局Enter全新局。
2. 普通Node/use/局部model-msg-on、具名资源与事件：Player、三同定义Coin等状态隔离，角色idle/walk/jump、朝向、jump/land/coin一次声音与n/3及结果HUD一致。
3. 原预算内真实Auto/Host/GPU/PCM/native/生命周期证据、公开运行和修改玩法可见变化，不能仅复制UI035测试报告。
4. 独立固定引擎/SDK锁、资源许可/配方、A→B完整离线工程闭包和新组合保存关开/SaveAs/坏件拒绝修复再运行。

非目标：新Git仓、迁移2D游戏或其他Demo锁、删原验收/抬预算、新射击/二段跳/斜坡/移动平台、公共引擎实现、跨平台或ACE/AOT/ECS/CPC。M2统一最终版本/全Gallery/里程碑总验另阶段，不冒称本游戏交付即M2完成。

## 2. 架构方案

`games/platformer-3d/src/*.at`及assets/level manifest→锁定UI035生成器/公开资源导入工具→`generated/platformer/`的scene/world/identity/closure→锁定driver公共启动→真实Auto业务与公共3D服务→GPU/PCM/HUD。根协调计数和终局，组件持各自局部状态/事件；声明树不限制运行数据布局。

拟唯一树`D:/autostack/.wt/ag-016/ag-examples`，分支`codex/plan-016-dev`；本轮不建。UI035/039实现树只读，不追tip；AG017可以独立准备，两个内容Plan只在共享tools/导航/锁注册短窗协调，游戏源码与查询示例不互写。GPU/窗口/音频重门机器单实例。

## 3. 技术栈

已有`games/platformer-2d/{README.md,tools/verify_game2d.py,tools/package_game2d.py,checks/platformer_runtime.rs}`可参考闭包/工具方式，不能复用其验收绿冒充G3。新路径：`games/platformer-3d/src/{main,player,coin,hazard,goal,boundary,resources}.at`、`src/assets/`、`generated/platformer/`、`tools/{verify_game3d,package_game3d}.py`、`checks/platformer3d_runtime.rs`及游戏内引擎锁/操作文档。准确文件可作同域等价拆分，T-03锁实际035 CLI/API后建立；不另造游戏引擎框架。

## 4. 需求分析与背景调查

用户已批准游戏/Demo同仓分区、引擎/完整游戏/Demo三线推进；2026-11-03授权继续下一阶段规划，未授权本批实施/建树/素材复制/构建/创建agent。本仓独占取号016（不是旧auto-lang/016），AG015已交付80e0b65，UI035实际3/10、T-04实质实施中（最新主checkout收据e6ca119f，树65f5ce47），不能按其drafting字段或候选profile声称引擎可完整消费。

规划基线ag-examples `92dba6f7dd764415f87451593a63e75637accbcf`，auto-ui `e6ef5381eefba74bb9d167347762ffecd7ff68d6`。已读取原auto-lang `docs/design/autographics/m2-game-sample-matrix.md`，SHA256 `d47b7c1fb95230777452f180ba040a618c27e5d5c28e16ceb182b970d6a00cb5`；原M2-01..09见`m2-editor-and-public-game-prototypes.md`。本仓AG014交付c141df8，canonical `docs/specs/games/platformer-2d.md` SHA `f10f5260e141eb4ed88e533cf40a9c6e825106dff68a47581ec29847b198b791`。UI034交付93eaa907，canonical `gallery-node3d-textures-and-animation.md` SHA `93e9ae2a191fed645ffb9dc84a3547370b849a9caa01a1b010bd6f906a151d8d`；UI035合同r1及T-01..03记录已读，其候选components3d/1与31/32先证不充最终交付。

**来源限制**：034/AG015归档收据写“实现同会话复核”，与导航“独立final”有差异；034持名GPU共享store等问题依原收据保留，未闭合即未闭合。本Plan T-03核UI035实际落主/独立上下文final、相关034上游作者链独立复审证据与所需未闭项；缺证留硬门pending，不能把本次规划或035旧同会话重跑称独立pass，也不接管重写历史归档。AG015不是游戏依赖；其独立复审问题不新增为游戏无关整项前置。

## 5. 详细设计

### 5.1 阶段依赖与完整作者程序

T-01/02可独立核原玩法/源资源许可/完整G3 oracle、模块草图和预算/离线包方案；不调用未交付035端口、不提交伪生成物。T-03完整接线硬等UI035实际delivery/准确canonical/独立final/SDK681及工具全部可锁，T-03开始先用新游戏完整路径证实原域可行；最多两组等价接线候选，目标/分母/预算不变，缺引擎能力具名回交owner或needs_replan，不在内容仓补Rust特例。

根+Player+3Coin+Hazard+Goal+Boundary恰八有状态Node（纯平台/资源/模板不占状态配额），msg事件具名，三Coin同定义本地collected/身份/receiver隔离。model和逻辑在组件内聚，普通use拆分、具名model/clip/cue/font/对象引用；作者不维护scene/slot/pair数字ID。根只做显式协调；运动/clip/phase/yaw、声音/文字、计分/胜败/新局由真实Auto决定，不依赖Rust识别Coin/Idle字段名或预录轨迹。最终拼写与服务调用按035真实交付冻结，非本Plan臆造端口。

### 5.2 原关卡与G3八项

固定60Hz dt=1/60，x/z水平y向上。spawn(2,1,2)，half宽/深.4、高.5；平台[0,8]、[10,18]、[20,28]×y[-1,0]×z[0,8]；危险[14,16]×[0,1]×[3,5]，y<-4失败；三币(4,1,4)/(12,1,2)/(24,1,4)，终点(26,1,6)，触发半径.5。speed4/gravity20/jump8/clearance.002；初相机distance8、[4,12]夹距、pitch[15°,75°]。WASD/方向键、空格、左拖环绕、滚轮缩放；相反方向轴抵消、失焦清输入/拖拽、仅Playing可移动跳跃，结束后fresh Enter新局，重复键不跨新局生效。

| 原ID | 同一游戏中的原关闭条件 | 区分反例 |
|---|---|---|
| G3-01 | 相机相对四向/对角归一、角色朝运动、静止保最后yaw | 环绕后沿世界轴、斜走更快、Idle重置yaw |
| G3-02 | 接地单跳/无空中二段、重力落地再跳 | 按住连跳、空中追加跳、下穿平台 |
| G3-03 | 原平台地墙顶/支撑、危险及越界失败 | 侧/顶/地穿透、危险遗漏；必要墙顶算法边界用公共补充夹具，不改原地图 |
| G3-04 | 三不同Coin首次+1并销毁、重复不加、早到goal不赢 | 同币多计、隐而未销毁、缺币获胜 |
| G3-05 | 失败/获胜冻结，Enter新Run恢复所有状态/资源及局部对象 | 只reset HUD、沿用旧输入/句柄/代次 |
| G3-06 | 跟随/环绕/缩放夹界，actor/camera同Tick | 编辑器相机代运行相机、旧Tick投影、越界翻转 |
| G3-07 | 原低多边形平台/角色/金币/旗帜可辨，idle/walk/jump、朝向/相位正确 | 换圆柱、缺贴图/错误clip、表现改物理 |
| G3-08 | jump/land/coin边沿各一次PCM/native声音，n/3与win/fail字形同状态 | 重复/漏声、三段cue映射错、画面文字与Auto不同步 |

胜利、危险失败、坠落失败、未齐终点、重复收集、两种终局重开都要真实执行；20轮fresh/Stop/新局及旧Run/在途结果隔离。用户可正常公开操作；测试输入回放仅用于复现，不能用截图/日志代玩法，也不能只拆成八个孤立Demo。

### 5.3 资源、原预算及源身份

锁Kenney `3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0`，角色原件SHA `7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1`/87624B，四clip static/idle/walk/jump、8node/44LINEAR channel/337sample/no skin。platform13352B、coin22124B、flag13276B、colormap10108B原URI/纹理闭包保留；原件不烘焙成替代碰撞物。银行90060B SHA `b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d`，44100Hz/2ch/22504frames：jump[0,7403)，coin[7403,20046)，land[20046,22504)；035早期名称顺序笔误以其§5.6订正为准。Lilita26828B SHA `4444c23631884f411aa7f2fee35061b1756a9927940c62d2a5572acf470b3ffa`，OFL/RFN4391B SHA `31d45880a38de46bc81835329c0c7d964609751e65add92769ea0095ad92c05b`。T-02逐件复核完整源/派生配方/CC0/MIT/OFL；小资源随Git，单件>5MB规则保持，未知许可不替换为当前别源。

原32credits/世界callback，不给每组件另开32；move26+inputSnapshot1+grounded1+eventsSnapshot1+despawnBatch1+present1=候选31，仅算术/035先证，游戏实际完整分支与初始化必须测。物理lifecycle写32/第33 fault37，收费第33 fault10；8状态Node/8slot/8pair、120base+8reserved128、deep/contact64base、mesh512。raw≤8身份/并集32MiB/每件8MiB、CPU/GPU各64MiB，clip16/channel128/sample8192/node128/primitive16。7原始身份263372B仅输入估计，不充实际decoded/GPU/owner内存。

user256/managed96/combined352KiB；1000steps/2ms slice，100000steps/120resumes/250ms callback，init30s/tick2s及8ms pump目标沿原口径，实测准备/冷编译/运行与全命令分开，不把8ms说成普适硬实时。声音≤4请求/callback/8voice/8cue，ordinal精确int1..2147483646；HUD四槽各≤32 ASCII32..126/总128、字体atlas≤4/边1024/每张4MiB/16..48px。实际最高合法路线与独立容量边界分列：原图不可达的三币同Tick用明确边界fixture，不移动币凑实测、不漏land/coin压峰、不添加超额必需终局cue。

资源并集含当前/history/pending/外部pin真实owners，20轮warm decode/upload0及最终释放核实；Pause冻结、neutral Step抑制声音无Resume积压，Stop/fault/newRun下一quantum无旧Run PCM。设备故障显式报告，虚拟PCM绿不冒充物理发声。逻辑accept后音频/GPU物理时钟不同，不承诺硬件原子同步；postaccept native错误按既有规则关闭旧声、不回放。

### 5.4 编辑、包与锁

项目内持准确引擎delivery/独立review/canonical哈希、SDK7b987ca8…/681内容锁、pilot语言来源、两依赖图锁/toolchain/生成器/runner/资源工具hash。初始锁等035真实交付填，不写开发tip候选。无历史SDK对象时按受检快照恢复并核681，不换tip。AG014及其它Demo保持原pin；最后M2统一版本另立合同。

公开启动、改Auto speed/关卡表现有真实变化；新链保存→关开→再Run、SaveAs到第二路径都必须本游戏实证，AG014历史“profile无关复用”不扩为此Plan豁免。A→B离线ZIP含源码/生成物/全部资源URI闭包/许可/配方/工具依赖/锁/固定引擎可重建或运行闭包/说明；B无生产者checkout/target/cache/网络/其它Demo仍冷建（如采用源码发行）、冷再生、真Run/胜败重开/保存搬迁。包内script/GLB/image/font/bank或闭包缺失/一字节坏件、错引擎均拒绝，精确恢复后同入口真Run。报告源资源、内容、引擎及ZIP压前后真实尺寸；原默认运行资源目标≤1MiB、游戏内容加引擎≤引擎实测+2MiB保持，超目标具名解释/回到合同，不能删表现凑数。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/games/platformer-3d.md | 尚无正式G3→原八项真实Auto游戏/固定源资源/原预算/操作/编辑/离线/证据边界 | M2-05/06/07/08内容交付，不代M2总验 | AC-01..06 |

## 6. 测试设计

拟命令：`python games/platformer-3d/tools/verify_game3d.py --controls --engine <035固定runner> --generator <035固定lower> --engine-root <固定engine源码> --out <本scope>`；`python games/platformer-3d/tools/package_game3d.py --controls --out <本scope> ...`。新路径/参数T-03/04建立冻结，不是已跑。复用2D验收框架时明确输入/engine/profile，不能重新引入游戏专用Host命令或将测试Rust业务替换Auto。

| case | AC | owner_stage | 入口/区分oracle | 边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新verify/checks：原G3八项同一程序，独立f32运动/相机/事件轨迹与真实Auto逐点，三Coin不同身份/一次/销毁/新局复位，危险/越界/胜利/早终点/双跳反例 | 035夹具仅参考，必须新游戏实际绿 |
| V-S02 | AC-02/03 | work | 实际Host GPU角色/纹理/clip/phase/yaw/相机ROI、HUD字形与状态；PCM独立span混音oracle/真实native；漏land/错coin span/冻结clip/错camera或HUD实际变异须红 | 声学/设备缺证具名pending，不用静音代pass |
| V-S03 | AC-03/04 | work | 原32合法最重分支/32/33拒绝、写32/33、资源/VM实测、4/5声请求与8/9voice、HUD32/33/128边界；无法在原图出现的容量fixture显式分开 | 预算不抬、地图不改，纯边界不代游戏路线 |
| V-S04 | AC-03/05 | work | Start/Tick/neutral Step/Pause/失焦/终局fresh Enter、20轮Stop/newRun与voice/atlas/mesh真实owner/合法外部pin，旧Run/ordinal拒绝与下一quantum无旧PCM | 实际OS输入证据与runtime注入分列，按现有准入取证 |
| V-S05 | AC-05/06 | work | 新verify/package：公开启动/改源码真实变化/新游戏保存关开与SaveAs、完整A→B离线冷链/胜败重开，坏件和错锁拒绝→修复→同入口再Run；缺包内工具/资源变异真红 | 不依赖其它Demo/父目录或旧报告 |
| V-S06 | AC-04/06 | work | 新游戏工具自检/负控及`python tools/gallery.py validate --all`，AG014/AG017共享工具实际交叠命名case与既有冻结指纹；锁/681/许可/SD逐项核 | 只测本Plan触面；全Gallery/全AG里程碑pending |

work产证；review同一权威树不同上下文独立final逐AC/diff/SD/遗漏延期workaround/告警、绑定提交/r1/固定依赖与输入。未授权本会话建agent，review身份由后续合法交接取得；同实现会话自查不能替代。merge冻审后跑有理由的定向并集，有效未变证据可复用，不连跑全AG/语言根。

## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 原G3八项同一完整可操作Auto游戏/原几何输入/两类终局重开全绿 | V-S01/04 |
| AC-02 | work | 普通多模块Node/局部状态事件/具名资源、三同定义Coin隔离，必要模型/动画/朝向/相机完整 | V-S01/02 |
| AC-03 | work | 真实GPU/PCM/native/HUD与Auto同状态、一次事件/故障/生命周期无旧局输出，反例敏感 | V-S02..04 |
| AC-04 | work | 原credits/物理写/源VM/资源/声HUD所有合法峰值及边界实测，无删玩法/抬预算 | V-S03/06 |
| AC-05 | work | 新游戏公开编辑变化/保存关开/SaveAs/20轮与完整离线闭包/坏件修复后再Run齐 | V-S04/05 |
| AC-06 | work | UI035真实冻结消费/相关上游独立证据与hold处理清楚，固定681/工具/许可/SD及命名gap完整 | V-S05/06 |
| AC-07 | review | 同树独立上下文final逐AC/SD/源身份，finding闭环后pass；缺必需证据不充完成 | T-07 |
| AC-08 | merge | 冻结门/源身份核后落主，SD-01 canonical核字节与来源、归档/导航，游戏不改Gallery分母 | T-08/09 |
| AC-09 | merge | fresh guard清树/分支/空组，所有输出路径对账/摘要折本Plan/删scope，具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；AG014已交付；不等035 | 核原八项/关卡/来源/owner/全预算/现有工具与公开操作证据政策，唯一树/scope登记 | AC-01/06 | [x] 2026-11-04 原m2矩阵字节核验=锁SHA d47b7c1f…；G3-01..08行与关卡行53逐项=Plan §5.2（spawn(2,1,2)/三平台/危险/三币/终点r.5/speed4/g20/j8/相机[4,12]×[15°,75°]）；来源9件SHA/字节逐件=锁（character 7112f6a0/87624、coin a3fb8f77/22124、flag 0ba84ff4/13276、platform 78c5ed4d/13352、colormap 106cf02e/10108、bank b0b740dc/90060 22504帧、Lilita 4444c236/26828、OFL 31d45880/4391、Kenney LICENSE 1062）；owner=引擎auto-ui(035已交付5903839e)/内容本仓；工具参考platformer-2d（verify/package/checks/锁/acceptance.json仅事实模式）；树`D:/autostack/.wt/ag-016/ag-examples`（codex/plan-016-dev，base 99fcdd8）+scope`D:/autostack/plan-artifacts/plan-016/ag-examples/`登记 |
| T-02 | work | T-01；不等035，不用tip | 资源/许可/URI/配方逐件锁、Node组织草图与原路线/独立oracle/预算/包合同准备，无伪端口生成物 | AC-01/02/04/06 | [x] 2026-11-04 工作树`games/platformer-3d/src/assets/`9件+manifest.json（逐件origin/sha256/byte_length/license/URI闭包/cue span订正序jump[0,7403)coin[7403,20046)land[20046,22504)）+level.json（原关卡冻结契约）+game.json（锁位=T-03 go后填035实际身份）；草图=plan-artifacts t02-sketch.md：8状态Node组织/模块表、路线可达（隙2<跳距3.2、z=2航道余量）、引擎事实接线决策（危险=隐形标记+sphere bind、goal r0.5为Auto距离判定与1.8火圈事实分列、ended轮询hero.Move先于status门、逐币清柄、恰一character3d相机bundle、events/sfx/HUD上限）、计费图30/31/32、oracle电池与A→B包合同；未写.at/生成物/端口伪物 |
| T-03 | work | T-02；UI035实际delivery/独立final/Spec/源锁/相关034证据硬门 | 固定工具与实际API，完整新游戏最多两接线先证，go后建立src/level/generated；不足needs_replan/回引擎owner | AC-01..06 | [x] 2026-11-04 go。硬门证据：035交付5903839e=master祖先+归档+canonical d7272516a359f56e字节核；同会话final按034先例如实记录（不称独立）；034保留①适用性具名（游戏AC走真实Host窗口面，离屏像素非AC输入）。锁定树：ag-016组auto-ui@5903839e detached+auto-lang@8717bd5d3 sibling；SDK681自交付提交内sdk/frozen受检快照prepare_sdk --from-snapshot恢复+--verify-only PASS（681文件/17本地包；钉git对象不可达=已记载历史对象情形）；工具构建=driver(resource_meta 6f93bef9/authoring 447b5114)+pilot(node2d-lower d9aefc02) --locked --offline，CARGO_TARGET_DIR在scope。完整新游戏先证（1候选，≤2上限内）：三步链生成成功（约束适配均具名：v1模板叶仅内置kind→币GLB视觉移至有状态Coin+交付的动态visible/position面；model3d叶皆物理盒→视觉半宽≥0.17使0.55球先于盒面触发，实测盒面z=3.52证实盒先于球并驱动修复；present同步需def有Life.Tick+位置表达式限model成员）。接线证明真Host双测绿7.26s：boot/rest@(2,·,2)/G3-01相机相对走/币运行时位/G3-04一次收集(0/3→1/3无重复)/jump cue边沿/land/void失败/终局冻结/fresh Enter新Run(计数状态位置复位)/GPU capture非空；冷再生字节等（scene+world逐字节、identity除provenance）。engine-locks/auto-ui-035.json冻结；src/level/generated/checks落树commit 0c656dd。无缺引擎能力项，不回owner |
| T-04 | work | T-03 go | 新游戏verify/checks，原八项/真实音画/最重预算/生命周期及负控全链验收 | AC-01..04 | [x] 2026-11-04 checks/platformer3d_runtime.rs 11测全绿91.09s（真Host单线程）：接线（boot/rest@(2,·,2)/相机相对走/币运行时位/一次收集/jump cue边沿/void失败/冻结/fresh Enter重开/GPU capture非空）、胜路线三币逐币恰一coin cue+jump×2+land≥2+无其他cue+3/3门控胜+重开再收集+逐请求PCM位精确（独立Mixer重渲染delta≤2e-5且i16 lsb=0，span=权威表）、hazard失败+冻结+重开、早终点不胜（G3-04，taken=2进goal火圈仍Playing）、单跳f32逐tick轨迹oracle（弧内连按无再冲量）、20轮fresh Run/Stop churn（旧Run事件句柄隔离/voices+run归零/native PCM nonzero）、坏件（零字节/单字节翻转）具名拒绝→恢复→再绿；tools/verify_game3d.py --controls exit 0（run9）：锁身份门/三步冷再生字节一致/注释独立/静态负控（改taken名具名拒绝）/骨架pin/6具名变异全真红（gravity30隙1坠坑、speed6首收集Tick位移、winatfirst首币即胜、nodespawn同币重计、wronghud计数字形失同步、extrawrite首移动Tick超32池故障）/oracle电池绿；预算实测=最重收集Tick无fault≤32 |
| T-05 | work | T-04 | 公开操作/编辑/新链保存关开SaveAs、离线A→B冷链/坏件恢复/20轮/资源owner及共享工具定向验证 | AC-03..06 | [x] 2026-11-04 保存关开：版本化闭包save→搬迁（无原路径依赖）→重开→真玩再收集1/3；SaveAs第二路径再开绿；坏件（保存闭包资产单字节翻转）具名拒绝→精确恢复→再开绿（oracle save_reopen_saveas_roundtrip）；20轮+资源owner在churn测（voices/run归零/audio manager存活）；编辑可见变化=变异电池具名发散（speed6/gravity30等真红）+winatfirst等玩法变化可见；公开启动=A/B双侧`--inspect`闭包校验closure_verified:true；离线A→B=package_game3d.py --controls exit 0（run2）：ZIP 7946文件/raw 66,894,458B/zip 19,326,953B sha256 ced7b365…，B侧无生产者树/target/网络冷建generator 113.1s+SDK物化与driver工具94.1s、三步链冷再生字节一致、公开启动、接线+hazard路线真Run、坏件具名拒绝→恢复→再绿；共享工具`python tools/gallery.py validate --all` exit 0（12逻辑项/22入口/许可一致，游戏不计入口） |
| T-06 | work | T-05 | SD候选/操作与独立发行文档、来源/预算/证据边界和剩余gap交接 | AC-05/06 | [x] 2026-11-04 SD-01候选=docs/specs/games/platformer-3d.md（0..4节：范围/035锁身份/8Node组织/原关卡逐值冻结+引擎事实适配均具名/资源9件逐件锁/验证闭包V-S01..06映射/证据边界与034保留①适用性）；README.md操作/布局/验证/离线包/引擎事实适配；previews/platformer-3d/acceptance.json（仅事实）；来源/预算/证据边界在SD §3/§4；剩余gap交接=声学人工走查与OS焦点自动化不在AC内（D-03具名pending）、034保留①owner=auto-ui、M2统一版本另阶段 |
| T-07 | review | T-06 | 同树独立final，finding返work后同员受影响复核 | AC-07 | [x] 2026-11-04 同树独立上下文final **pass**：独立fresh-context评审者（目标会话分派，无实现会话共享记忆，裁决全部自主重跑与工件重读重建）重跑电池11测绿96.08s、自建nodespawn变异端到端真红（mutant 2/3 vs base 1/3，变异世界sha 054665c6≠base cb1d4d2e）、重算ZIP sha256=ced7b365…逐字符合、9资产逐件重哈希=锁、m2矩阵sha d47b7c1f…与G3行/关卡行53逐项符、prepare_sdk --verify-only PASS 681/17、5903839e=auto-ui master祖先、SD锁数字=锁文件、SD事实抽查（币bind 0.55/双void标记r4.0/危险1.2/三cue span）=源码；发现=0契约内缺陷+2非阻断观察（O-1 run9日志简短—接受.json承载全量、O-2未用import告警）；设计r0.5 vs 交付bind 0.55为已具名引擎事实适配非缺陷；D-01/02/03处理如实训真；首次final，0修复循环 |
| T-08 | merge | T-07 pass | 冻结定向门与消费源身份核，实际落master | AC-08 | [x] 2026-11-04 rebase master→range-diff 4/4全等（a77c6f3→49ea928/0c656dd→373319a/d569965→685ddc5/b88d324→805f2a8）→ff-only落主805f2a8；落主smoke发现materialize工具fresh-checkout缺陷（GLB按资源符号键名无源字节）→closeout修复55c39a2（内容寻址自src/assets取源，fresh物化10 blob全sha=名，工具only、游戏产品/oracle字节不变证据复用）→再ff-only落主；主checkout gallery validate --all PASS+materialize绿 |
| T-09 | merge | T-08 | SD-01 canonical/归档/导航真实状态；保持Gallery22分母/其它pin | AC-08 | [x] 2026-11-04 SD-01 canonical=docs/specs/games/platformer-3d.md落主字节核（主=工作树 c98672422d581559…）；归档=git mv至docs/plans/archived/+status: archived+收据提交默认分支；Gallery22分母不变（validate 12/22）、AG014/其它pin未动 |
| T-10 | merge | T-09 | fresh guard、全部实际输出对账、scope/构建物清理和具名hold登记 | AC-09 | [x] 2026-11-04 三树fresh wt-guard clean（ag-examples工作树+auto-ui@5903839e+auto-lang@8717bd5d3均无reparse point）→工作树移除+分支codex/plan-016-dev删除（@55c39a2）+两同胞树摘除+空组.ag-016删除；plan-artifacts/plan-016 scope整删（45,837文件/22,218,455,516字节，含构建中间物随之消亡；证据已折入本文件收据）+registry刷新（plans/deletions/scopes/last_merge_cleanup/closed/merge_closeouts/history/last_merge_closeout）；具名hold=D-03声学/OS输入（在档）+034保留①（owner=auto-ui），无本地scope持有 |

## 9. 复审记录

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-016 / plan_revision: 1 / outcome: pass（合同可审阅；用户启动后T-01/02独立准备），blocked（T-03完整接线等035实际交付/独立证据/相关上游hold核验） / next: work T-01，完整实施前执行T-03依赖门。0/10。本轮未创建游戏源码/素材/生成物/树/scope/提案canonical Spec，未运行新链/构建/GPU/OS自动化/创建agent；不声称游戏或M2已交付。

2026-11-03本批规划预检（非实施/独立final）：三合同均0..10节、drafting/r1/0-10、10T/9AC/6V-S/1SD，work6/review1/merge3，10任务均未勾；依赖DAG无环，UI039不等035、AG016完整接线等035/相关来源证据、AG017完整迁移等039，各准备阶段独立。两仓独占取号后活动/archived/archive本地号唯一，UI next040（036..038他路线保留）、AG next018；271个所涉管理文档本地链接可解析（历史attachments不作新证据）。原G05九require/三变体及真实场景脚本已逐项承接；原G3八项/原关卡/声bank span/完整预算保留。按实际metadata的声明变体/generated文件和Node作者源交叉计数19/22，剩G04两维/G05三维；仅通用node_authoring注册表计16，另G11/2d与G12双入口属各自旧新作者接线，不漏计。`python tools/gallery.py validate --all`退出0：12逻辑项/22入口、许可一致。UI035最新主checkout收据e6ca119f/权威树65f5ce47为3任务完成、T-04实质进行中，未接管；034/015同实现会话复核限制如实记录，不冒称独立pass。未创建本批树/源码/素材/探针/提案canonical Spec/材料scope，无构建/GPU/OS自动化/agent。以上只证明规划结构与现有目录一致，未来CLI/先证/oracle均未执行。

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-016 | plan_revision: r1 | outcome: executing（T-01/T-02完成2/10；T-03硬门证据已集：035实际交付5903839e落主为master祖先+归档+canonical d7272516a359f56e核验、同会话final按034先例如实记录不称独立、SDK681摘要998fbe3e、034持名保留①适用性=游戏AC走真实Host窗口driver面（035 flow已证GPU/HUD diff+native PCM），离屏像素非游戏AC输入，保留①继续具名pending owner=auto-ui；保留②已由034 T-06闭合） | worktree: D:/autostack/.wt/ag-016/ag-examples | branch: codex/plan-016-dev | base_commit: 99fcdd8 | code_commit: a77c6f3（工作树src/assets/9件+manifest+level+game.json，无.at/生成物/端口伪物） | dependency_revisions: auto-ui master@529cd81（只读核对035交付/归档/canonical/SDK摘要），无detached兄弟树（T-03 go时按锁定checkout建） | task_ids: T-01,T-02 | evidence: 原m2矩阵sha256=d47b7c1f…00cb5字节等；G3-01..08+关卡行53与§5.2逐项符；9资产SHA/字节逐件=锁；工作树src/assets/9件+manifest.json+level.json+game.json；草图plan-artifacts/plan-016/ag-examples/t02-sketch.md（8Node组织/路线可达/引擎事实接线/计费30-31-32/oracle电池/A→B包合同/034保留适用性） | blockers: T-03剩余面=建锁定auto-ui树（detached@5903839e）+SDK681核+构建035固定工具+冻结engine-locks/auto-ui-035.json+完整接线先证（≤2候选） | next_responsible_role: work（T-03）

2026-11-04 / stage: goal | plan_id: PLAN-016 | plan_revision: r1 | round: 1 | from: drafting | to: executing | status: executing | outcome: pass（work阶段：T-01/T-02完成2/10，9资产/关卡/原八项/预算/工具/证据政策核验齐，树+scope登记，无伪端口物；T-03硬门证据集齐待go） | worktree: D:/autostack/.wt/ag-016/ag-examples | commit: a77c6f3（codex/plan-016-dev） | next: work（T-03：锁定树/工具/锁文件+完整接线先证）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-016 | plan_revision: r1 | outcome: pass（T-03 go：完整新游戏接线在交付035链真Host先证，1/≤2候选，3/10） | worktree: D:/autostack/.wt/ag-016/ag-examples | branch: codex/plan-016-dev | base_commit: 99fcdd8 | code_commit: 0c656dd（src 8模块+generated产品+checks+engine锁） | dependency_revisions: auto-ui@5903839e detached（ag-016组sibling，SDK681自sdk/frozen快照恢复verify PASS 681/17）+ auto-lang@8717bd5d3 detached（同组） | task_ids: T-03 | evidence: 接线双测绿7.26s（wiring_boots…/scene_identity…，adapter=plan-artifacts ws，RUST_MIN_STACK=16M单线程）；冷再生字节等；约束适配三项具名（模板kind/物理盒/present门）；探针日志与gen-probe在D:/autostack/plan-artifacts/plan-016/ag-examples/（gen-probe/a+regen、ws、target-driver/pilot/ws、t02-sketch.md） | blockers: 无（T-04/T-05/T-06为剩余work面：全G3电池/verify+package工具/公开操作A→B/SD+文档） | next_responsible_role: work（T-04..T-06）

2026-11-04 / stage: goal | plan_id: PLAN-016 | plan_revision: r1 | round: 2 | from: executing | to: executing | status: executing | outcome: pass（T-03 go完成3/10：完整新游戏接线真Host先证，engine锁冻结，产品落树；T-04..T-06剩余） | worktree: D:/autostack/.wt/ag-016/ag-examples | commit: 0c656dd（codex/plan-016-dev） | next: work（T-04全电池→T-05公开操作/离线包→T-06 SD+文档）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-016 | plan_revision: r1 | outcome: pass（execution_done：T-04/T-05/T-06完成6/10，work面全绿） | worktree: D:/autostack/.wt/ag-016/ag-examples | branch: codex/plan-016-dev | base_commit: 99fcdd8 | code_commit: d569965（电池+工具+文档）→b88d324（验证加固：双标记void/伺服探针/场景级HUD变异/raw-leg预算探针；verify run9 exit 0） | dependency_revisions: auto-ui@5903839e detached + auto-lang@8717bd5d3（ag-016组，SDK681快照已核） | task_ids: T-04,T-05,T-06 | evidence: oracle 11测绿91.09s；verify_game3d --controls exit 0（身份门/再生字节等/静态负控/注释独立/骨架pin/6变异真红/电池绿；日志plan-artifacts/plan-016/ag-examples/verify-run9.log）；package_game3d --controls exit 0（ZIP 19,326,953B sha ced7b365…，B侧六证全绿；package-run2.log+pkg-out/package-proof.json）；gallery validate --all exit 0；保存关开/SaveAs/坏件恢复在oracle；SD候选+README+acceptance.json落树 | blockers: 无work面blocker；剩余=T-07同树独立final（AC-07）、T-08..10 merge | next_responsible_role: review（T-07，绑定r1/code b88d324+锁035/SDK快照/三步链固定输入）
2026-11-04 / stage: review | review_scope: final | reviewer_identity/limitations: 独立fresh-context评审者（目标会话经Agent机制分派的独立上下文，无实现会话共享记忆；裁决全部自主重跑/重读工件重建，不采信执行者摘要）| plan_id: ag-examples/PLAN-016 | plan_revision: r1 | outcome: pass（reviewed）| worktree_path: D:/autostack/.wt/ag-016/ag-examples | branch: codex/plan-016-dev | reviewed_commit: b88d324（树完全清洁） | base_commit: 99fcdd8 | dependency_revisions: auto-ui@5903839e detached（=master祖先核验）+ auto-lang@8717bd5d3 + SDK681（prepare_sdk --verify-only PASS 681/17） | spec_inputs: SD-01候选docs/specs/games/platformer-3d.md（工作树冻结副本，锁数字=engine-locks/auto-ui-035.json，行为事实抽查=源码符） | acceptance_results: AC-01 pass（电池11测独立重跑绿96.08s：G3-01 dx=2.0±0.15/dz<0.05、G3-02 f32 sim 5e-3逐tick+弧中连按惰性、G3-03危险/坑失败+冻结<1e-4、G3-05 fresh Enter三复位）；AC-02 pass（8模块/scene8/components3d-1/恰一actor/4槽/三同定义币运行时位/一次收集）；AC-03 pass（ledger jump2/coin3/land≥2/other=0、3/3门控胜、PCM独立Mixer重渲染i16 lsb=0+delta≤2e-5期望自bank×gain独立计算、native PCM nonzero、GPU capture非空且跨轮不同）；AC-04 pass（最重收集Tick无fault、extrawrite构造性超池故障、评审自建nodespawn端到端真红mutant 2/3 vs base 1/3）；AC-05 pass（save→搬迁→重开→再玩/SaveAs二路径/坏件拒绝恢复、package-proof.json全数字符+ZIP sha重算逐字节合、gallery validate绿）；AC-06 pass（9资产重哈希=锁、m2矩阵sha d47b7c1f与G3行/关卡行53符、锁身份=交付、SD抽查符）；AC-07 pass（本评审：独立上下文、首次final、0修复循环） | pending_closeout_gates: T-08落主、T-09 canonical核/归档/导航、T-10 fresh guard/对账/清scope（merge所有） | findings: 无契约内缺陷；O-1（非阻断）run9日志简短——全量证据在previews/platformer-3d/acceptance.json+工具源码+评审自建变异重跑；O-2（非阻断）checks未用import告警；设计r0.5 vs 交付bind 0.55=已具名引擎事实适配 | evidence: 本评审重跑=ws电池11绿/target-review、nodespawn自建三步链+探针绿8.11s、ZIP sha256重算=ced7b365…、prepare_sdk --verify-only PASS | next: merge（T-08，绑定reviewed r1/b88d324）
2026-11-04 / stage: goal | plan_id: PLAN-016 | plan_revision: r1 | round: 3 | from: execution_done | to: reviewed | status: reviewed | outcome: pass（T-07同树独立上下文final pass：AC-01..07全pass、0契约缺陷+2非阻断观察；T-08..10 merge待） | worktree: D:/autostack/.wt/ag-016/ag-examples | commit: b88d324（codex/plan-016-dev） | next: merge（T-08..T-10）
2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-016:r1 | outcome: pass（进行中：落主+canonical已核，归档/清理收尾）| delivery_commit: 805f2a8→55c39a2（closeout修复后再ff-only落主；旧→新映射a77c6f3→49ea928/0c656dd→373319a/d569965→685ddc5/b88d324→805f2a8，range-diff 4/4全等=安全改写证明） | canonical: docs/specs/games/platformer-3d.md sha256前16 c98672422d581559（主=工作树字节等，落主提交内核验） | landing_smoke: 主checkout gallery validate --all PASS（12/22/锁一致）+verify_game3d --materialize 10 blob绿 | 检查点: prepared✓（评审基线b88d324+SD候选+落主预期）→landed✓（tip=delivery提交，ff-only零merge提交）→canonical_verified✓→archived（收尾中）→cleaned（待T-10）
2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-016:r1 | outcome: pass | delivery_commit: 55c39a2（ff-only落主，零merge提交；rebase 4补丁range-diff全等=安全改写证明，旧→新映射见T-08行；closeout修复55c39a2=materialize内容寻址取源，工具only、游戏产品/oracle字节不变证据复用） | canonical: docs/specs/games/platformer-3d.md sha256前16 c98672422d581559（主=工作树逐字节等，落主提交内核验） | archived: docs/plans/archived/016-autographics-complete-3d-platformer.md（status: archived，随本收据提交默认分支） | cleaned: wt-guard三树clean（工作树+两同胞树）→工作树/分支/同胞树/空组全删；plan-artifacts/plan-016整删45,837文件22.2GB（证据折入本文件，2026-10-31 delete-at-merge裁定）；registry已刷新 | 部署观察: 本Plan仅触games/platformer-3d内容+docs/specs候选+previews凭证，生产件（后端release二进制/daemon/gen前端bundle）非其消费者，无需重建重启 | 批量回归: 到期（.last-batch-regression.json缺失）→移交auto-plan-regress于main单实例执行 | smoke: 主checkout gallery validate --all PASS（12逻辑项/22入口/许可一致）+verify_game3d --materialize 10 blob绿（fresh自举） | 检查点: prepared✓→landed✓（tip=delivery提交）→canonical_verified✓→archived✓（含docs提交至默认分支）→cleaned✓（guard/删除/registry全证）| completion_kind: delivered | final_counts: 10任务10勾/9AC全pass（AC-01..07 work+review，AC-08/09 merge）/6V-S执行/1SD落地
2026-11-04 / stage: goal | plan_id: PLAN-016 | plan_revision: r1 | round: 4 | from: reviewed | to: archived | status: archived | outcome: pass（merge全检查点：rebase 4/4 range-diff全等→ff-only落主805f2a8→closeout修复55c39a2→canonical字节核c9867242→归档→cleaned三树guard/scope 45,837文件22.2GB/registry；主smoke gallery+materialize绿） | worktree: 已移除 | commit: 落主55c39a2 | next: done（批量回归到期具名移交auto-plan-regress）

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | UI035准确delivery/profile/CLI/canonical/工具/独立final尚未交付 | T-03硬核真实身份，不把其T-03候选components3d/1当终态 |
| D-02 | 034独立上下文复审证据缺口/相关GPU持名hold | T-03明确相关证据补齐位置、owner与适用性；缺必需证据不接管035/改档或自行豁免 |
| D-03 | 原资源/许可/真实设备与OS输入取证 | T-01/02核许可及现行准入，T-04/05真实验证；受限项保持具名pending而非静默删除 |

开工材料唯一`D:/autostack/plan-artifacts/plan-016/ag-examples/`，登记owner/用途/在途；临时日志/探针/包/外部消费者及外置target均此scope。同号auto-ui/016等其他scope不动。merge必要摘要折Plan，逐项对账所有实际输出并删自有scope/构建物；只具名未解决问题可持有（owner/理由/关闭条件）。禁止attachments/第二暂存区/worktree链接，清树先fresh `bash D:/autostack/wt-guard.sh <路径>`，其他WIP不覆盖。
