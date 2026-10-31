---
plan_id: PLAN-008
status: archived
feature_name: AutoGraphics Gallery二维新作者形式首波迁移
author: [Codex]
created_at: 2026-10-31
updated_at: 2026-11-01
plan_revision: 1
current_step: 6
total_steps: 10
depends_on: [auto-ui/PLAN-019, ag-examples/PLAN-007]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node2d-basics.md]
touched_goals: [GOAL-008]
affects: [g01, g03-2d, g06, g08-2d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-008：G01/G03二维/G06/G08二维迁入 Node 作者形式

## 0. 变更摘要

固定消费[auto-ui/019](../../../auto-ui/docs/plans/019-autographics-node2d-scenes-character-camera.md)实际交付，迁移5个已交付入口：g01/main、g03/2d、g06/layout-a、g06/layout-b、g08/2d。作者维护普通use和node/model/view-2d/on/Life/msg及具名资源/引用，JSON/运行Auto可继续为只读构建产物。保原内容、变体、几何、输入和验收；本次不新增逻辑项或必需入口。

全量21入口的波次和待补能力见[共同设计](../../../auto-ui/docs/design/autographics/gallery-node-authoring-migration.md)。本轮仅drafting0/10，硬等019实际交付；不生成示例/场景/素材、不建树/运行器/GPU或agent。

## 1. 目标

1. 纯场景与有逻辑示例都能用Node作者源表达；G01/G03不强制添加游戏角色/碰撞/伪Tick，G06保无运行相机，G08显式跟随camera。
2. G01五种显示状态、G03二维层级/变体、G06两布局/fast与走跳、G08主alt/相机共发布及全部原检查真实迁到新来源链，不用图片/日志或Rust业务替代。
3. 按子入口固定新能力、来源/资源/生成器/runner身份与验收；其它入口与旧锁继续原模式，不整仓追最新引擎。
4. 公开准备/启动/变体、Ready/目录/单项包离线A→B和坏件恢复可用；本机固定源码重建明确记录实际身份，不冒充已经删除的旧锁exe。

非目标：3D/G04编辑器教程/G05查询/G09PNG/G10GLB与动画/G12音画迁移、修改引擎/SDK/转译器、原额/数值/物理改变、完整平台游戏/新关卡、自动重启OS抢焦点测试、源码与编辑器双向同步、多呈现/ACE/AOT/ECS、新平台/发布。未交付g12/hud不算既有入口，AG006后续显式修订，不由本计划接管。

## 2. 架构方案

各示例的Auto声明/组件/逻辑和资源symbol→固定019公共工具准备→对应原运行profile的scene及可选用户Auto/closure/identity→Gallery逐入口严格验证→公共CLI/Auto/Host/GPU。内容仓不实现语法解析/lowering、不按main关键字生成玩法、不在检查器中补重力/计分；导入共享模块应使用正常use。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-008/ag-examples、codex/plan-008-dev。019及语言/SDK只读固定consumer，不共享其开发target/报告；主检出计划簿记，禁止链接，清树先fresh guard。AG006若开始，仅按其实际共享gallery工具写面协调，不把其交付设为前置；017/007都保持已归档终态。

## 3. 技术栈

已存在：examples/{g01-shapes,g03-hierarchy,g06-character2d,g08-runtime-cameras}/下example.json/scene与原脚本；tools/gallery.py的子入口variants路由、tools/{verify_examples,verify_packages,verify_gyb}.py、checks/gyb/gallery_runtime.rs、tests/test_gallery.py及test_g11_node2d.py，原previews回执和engine-lock.json/plan875.json。

拟新增：各逻辑项src/普通模块与声明变体、generated/<entry>/受检产物；tools/gallery_node_authoring.py（或等价共用模块）、tools/verify_node2d_basics.py、tools/verify_node2d_basic_packages.py、checks/node2d_basics/gallery_runtime.rs、tests/test_node_authoring.py、相应acceptance-node2d.json和新019锁。确切路径/字段/命令在T-02由上游正式交付冻结，当前未创建。

## 4. 需求分析与背景调查

用户2026-10-31要求其它旧例都改新形式并补支持；依设计+Plan流程本轮完成总迁移设计及首波合同供审阅，未授权跳过合同审查直接改全部实现/发布。只做计划/设计/取号/导航，未重新开启OS输入自动化。独占本仓最大007/.next-id008，分配008/下一009；UI018由其它路线占用，前置实际为019。

当前master dbb4b75（007交付939f20c、独立pass810f99d），12逻辑项21入口，只有g11/2d是Node新链。UI当前观察4e9acd52596c69f380447ef0608ef256439802e4，017已交付9a8a5be；019仅草案，本计划不能直接实施。AG006仍drafting且不在现有21入口内。

权威：[本仓G11迁移Spec](../../specs/auto-graphics/gallery-g11-node2d.md)、[历史基础六项](../../../auto-lang/docs/specs/auto-graphics/gallery-basic-six.md)、[角色与相机](../../../auto-lang/docs/specs/auto-graphics/gallery-character-and-cameras.md)，各原README、实际metadata/源与checks；G01/G03无behavior，G03 README关于observer的文字与当前二维文件不一致，以当前源码/入口和原实际检查为迁移基线，不创造“旧脚本”历史。

raw SHA256：verify_examples.py 00b298188027cc54c564aa508fa1dc1ba2f38505e37696b1300a049f058a2add；gallery.py aa81de9df12e8463402d5e3ad79711e040367c099f55df2493b15b3866967eb5；verify_packages.py 3fe456f7772895696e1607550cc45f6f74ffdd423934831b24bc490f8f0f7174；checks/gyb/gallery_runtime.rs 8bdba37eef19ca3a9c0d7c52987374600ef190c6777f14c112c2a6917f4dd891；catalog d214ae436c5ef2c1aa27074340e09eaf7acb63884d8b3bc1472d1605bf28b485。

原源指纹：G01 scene ff20607cd8e51283a368640f1b097194d0f4a6032a50681abf083b9eb5bf5a2e；G03二维scene b5ba7d6270dba588f3738aec265da451144e6df39952c2c3b4b6acf01957b40c；G06 layout-a/main c2155ae3722c9d92ba5c2d8f78ee34a7dbb356cb9d012b291f6befb719df4d9b；G08二维main cf08e7d7cee7baff1dbd2a2796152013404ba0879c250130daa30e1a0c7bf886。以上仅来源观察，不是新链通过证据。

## 5. 详细设计

### 5.1 进入与先证

T-01硬等019final独立pass/冻结门/master实际commit及Spec/清理收据；核生成器/SDK681/两图依赖锁、正式模式与source-build消费身份、当前AG006 owner和实际库存。旧二进制不在盘不得记“已核可运行”，不得改旧锁让不同hash悄悄通过。

T-02先用固定019consumer准备并真实运行首波三类（视觉/层级、走跳、相机）及源变体，冻结本Plan§9的内容合同：准确布局/CLI/profile/身份、全部原断言→新入口映射、像素/几何/输入独立oracle与保持清单。上游缺口返回019或独立后继，内容仓不能补引擎或削减验收。

### 5.2 五入口与素材

| 入口 | 新作者组织 | 必须保留的行为/变体 |
|---|---|---|
| g01/main | 纯视觉根view-2d、可复用图元组件、颜色/网格symbol；无Player/Tick必要性 | 原四对象、base与v-color/v-position/v-order/v-visible共五种状态；alpha排序与等alpha数组序、隐藏黄块及重显 |
| g03/2d | 根与嵌套group/组件，translation/visible声明 | root(20,10)+child(10,-5)+leaf(5,0)→world(35,5)，父x+20→(55,5)；祖先隐藏与Stop文档恢复 |
| g06/layout-a | 关卡Node复用Player和静态solid资源/几何，Auto model/on持vy/grounded | 原台阶布局、speed4/fast5、jump8/gravity20、左右/Jump一次沿、ground/wall/ceiling/final-support，无双跳/缓冲跳 |
| g06/layout-b | 同一Player定义与另一布局入口，真正共享use模块 | 原坑道几何和布局差异；同输入对照、main-fast变体保持，不以复制Rust逻辑实现 |
| g08/2d | 可复用Player+显式camera2d和配置变体 | 原主rect[0,30]×[-4,12]/view12×8；alt[4,26]×[-2,10]/view8×6；夹界/letterbox/同tick共发布 |

本波资源仅既有程序化图元/颜色，无新增外部PNG/GLB/字体/声音/许可。原精确坐标/大小/颜色/固体成员/输入次序/相机参数逐文件固定；允许生成ID重排，但通过具名来源映射定位原对象，不让ID成为作者业务代码。G01可见性不是条件销毁，G03场景parent与Node状态owner不混为一个全局model。

原JSON/旧脚本作为历史可字节保留，不再作迁移入口活源；作者只维护src。各variant是声明入口/合法参数对照，不能在Gallery字符串替换产物；generated由固定工具再生，改变被用模块/资源/variant使旧Ready失效。纯场景可无用户world脚本，metadata/validator明确nullable合同，不添加无意义角色或隐藏tick。

### 5.3 原验收分母逐项展开

不能从旧acceptance的verify_examples单banner推导只有一个检查。下列为本轮只读枚举的**36个检查义务**，实际数据/执行路径与T-02冻结的精确ID绑定；新增负控另计，不抵扣旧项。

| 保留ID | 原producer/检查语义（每个分号子项各一项） | 新链关闭责任 |
|---|---|---|
| B01-01..12 | verify_g01的12个require点：base运行成功；五capture两两不同；蓝块可见；半透明红圆可见；绿圆可见；黄块隐藏；base等alpha混合；order翻混合层；color蓝消失；color绿增；position重叠消失且蓝保留；visible黄出现 | T-04/05，经Node源变体→真实GPU保原阈值/比较式 |
| B03-01..06 | verify_g03二维6项：深叶world和；父移动带动；祖先隐藏world flag；base/hidden运行均成功；隐藏capture不同；Run后文档不变 | T-04/05，父子不靠手工flatten坐标伪造 |
| B06-01..06 | verify_g06每布局3项×2：原完整交互结果；phase10完整性；started/d-down/moved-right/jumped/blur-cleared/stopped/completed事件集合完整 | T-02冻结路由不变性/逻辑Host回放及历史OS证据适用范围；新源玩法必须新测，不能自造OS事件报告 |
| B06-07..10 | verify_g06其余4项：两布局几何真不同；layout-a位移原范围；fast完整结果；speed4→5位移差>0.05 | T-04/05真实相同输入对照，保原断言而非README中的近似位移数字 |
| B08-01..08 | G08/2d原8项名：tick0_clamp；follow_within_clamp；co_published_same_tick；letterbox_bars；windowless_png；paused_no_motion；alt_config_projection；alt_letterbox_differs | T-04/05，经真实新源Auto/camera/GPU与独立投影公式 |

G06原OS硬件路由证明与新作者逻辑证明分开：本轮不启动--character-check等抢焦点探针。只有原routing输入生产/消费及相关配置完全未变、可追溯时才可具名复用其历史证据；新生成源码走真实公共Host/input路径、阶段/动作结果与Auto状态重新验证。不能把合成输入称为新OS实跑；若不变性不足且必须实际OS闭合，该case保持gap交用户专项授权，不删分母、不提前execution_done。新增布局跳跃/支撑独立数值对照比旧浅探针更深，不降低原严格性。

### 5.4 启动、锁、目录与保持

沿019审定的精确版本化消费合同，新增019源身份锁/必要本地build记录，只为这五入口显式选择。原root/875/002/017锁不改，G03/3d和G08/3d仍继承原锁与旧回执。复用并泛化现g11-node2d子入口路由的公共结构，不能靠放宽所有metadata/验收字段让新项通过；未声明variant、错profile/source/build/runner、空/partial/duplicateoracle、过期输出一律拒绝。

新入口公开launch用对应scene与可选行为，主/alt/fast等从声明variant表选择。source-build模式只接受实际受控准备/构建形成的完整来源记录，绑定正在运行的exe和报告，显式标本机重建，不能自动fallback或冒称历史runner；G11旧exact-binary路径不被顺手弱化。019不能交付此契约时等待，不自行改锁或复制编译器。

各迁移项新增明确acceptance-node2d记录，绑定全部src/variant/closure/scene/可选world/资源、工具与运行身份及上述检查集合；旧acceptance作历史和未迁移子入口证据，不冒用旧绿。旧共享README中被迁移部分精准更新，其余示例/3D/锁/素材/回执按T-01快照保持。

当前仍12项21入口；若AG006先新增hud则T-01按实际22记账，本波净增0。迁移进度1/21→6/21只可在五入口实际交付后宣布，不能把当前规划当已经6个完成。

### 5.5 单项离线包与恢复

G01/G03/G06/G08分别一个完整单项包：新二维src/变体/产物/来源、原对应三维（G03/G08）、所需新旧锁/回执、工具/check源/说明/过滤catalog和manifest。场景资源零外部新增；固定工具/引擎另取且按来源模式核验。不把计划构建输出、源码安装副本或日志当永久仓内附件。

每包A解包→validate/真实新二维Run及全部主变体→搬至B→同样运行。G03/G08未迁移三维沿原源/锁适用性审查、必要受影响公共启动/inspect验证，不得删掉三维以规避旧runner供给问题；若旧exact二进制缺失，具名标gap并按合同取得可验版本/用户明确裁决，不擅自放弃该子项或把历史passed当本次Run。

源/helper/输出/锁/本地build记录/variant实际篡改后拒绝→精确还原→同一入口实际恢复Run；B不读取主检出、生产者target、网络或未声明资产。source-only冷准备重生成以固定019工具完成，manifest逐文件bytes/hash实核，重复/逃逸/链接拒绝。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node2d-basics.md | 五个旧入口→固定019的Node作者链/可选脚本/变体、36检查映射、显式来源模式、混合维度包与保持边界 | 本仓沉淀实际内容消费，不改历史语言仓旧Spec | AC-01..06 |

## 6. 测试设计

拟T-04/05创建python -m unittest discover -s tests -p test_node_authoring.py；python tools/verify_node2d_basics.py --engine-root <fixed019> --generator <tool> --runner <exe> --build-receipt <record> --only g01,g03-2d,g06,g08-2d --out <scope> --controls及--check-only；T-06创建tools/verify_node2d_basic_packages.py或等价verify_packages --only路由。CLI由T-02按019实际交付冻结，准确case集合/非零数量必须列明；目前均未创建/运行。

| V/S | AC / owner_stage / T | 输入→真实入口/边界 | 区分oracle与关闭条件 |
|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/02/04 | 五入口+所有variant、固定019/SDK/来源记录、错tool/profile/runner/源/旧报告 | 每入口正确模式/完整闭包；缺/空/duplicate/partial/错variant均拒绝；不改变未迁移路径 |
| V-02/S-02 | AC-03 work T-03/05 | G01五源状态、G03深层/parent/hidden→Node生成/Host/GPU | B01-01..12+B03-01..06实际保留；假flatten/强制角色/alpha误排序/隐藏当despawn反例可区分 |
| V-03/S-03 | AC-03/04 work T-03/05 | 两G06布局与fast、左右/Jump/边沿/支撑→真实Auto和公开Host输入 | B06十义务逐项关闭，独立离散f32轨迹/顶点/几何对照；无双跳/缓冲、错grounded/Right-only拒绝；OS证据真实标记 |
| V-04/S-04 | AC-03/04 work T-03/05 | G08主alt/resize/Pause/Step/Stop→相机/角色/viewport/GPU | B08八项逐字承接，clamp与条带独立算式，不把capture哈希不同当投影正确 |
| V-05/S-05 | AC-04 work T-05 | 原额度、32/33、初始化/走/跳/落、生命周期、旧入口保持 | 完整tick成本/原VM守护与错身份负控，实际前后状态；backlog观察未定因不冒称性能已解决 |
| V-06/S-06 | AC-05/06 work T-04/06 | 四单包A→B、冷重生、每个variant与坏件恢复、目录/公开launch/旧3D | 真实新源Run+几何/像素/报告和实际身份闭合；净增0，混合包不遗漏旧3D；受影响旧工具测试/内容hash核 |

work同树自查→独立上下文final review→merge冻结门，不新建agent/chat，不指定模型，不用同会话自查代终审。只跑本Plan新增/受影响完整定向集与必要负控；全AG/Gallery里程碑pending。GPU/窗口/声音重型门单实例，OS抢焦点自动化继续暂停。

临时材料唯一D:/autostack/plan-artifacts/plan-008/ag-examples/，开工登记owner/用途/在途，所有consumer/SDK/target/ZIP/log/截图显式放此处。禁止attachments含md与第二套证据目录，执行合同/验证/handoff/SD摘要直接折入本Plan§9；merge收尾删除自有scope和中间构建物，核所有命令实际输出目录，具名问题持有须owner/理由/关闭条件及登记。同号他仓目录不覆盖、不删未知物。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 019实际交付/Spec/依赖/来源消费与完整三类先证，本仓不补引擎；V-01 |
| AC-02 | work | 五入口纯Auto作者源/use/组件/资源与所有变体、可再生产物/可选脚本/准确身份；V-01 |
| AC-03 | work | B01十二+B03六+B06十+B08八共36义务在新链逐项关闭，保图像/几何/玩法/主alt及真实Auto/GPU；V-02..04 |
| AC-04 | work | 预算/VM/生命周期/输入与OS证据边界准确，无未授权豁免或guard放宽，V-03..05 |
| AC-05 | work | 四完整单包A→B、全部新变体/坏件精确恢复/固定工具冷再生与旧混合维度保持，V-06 |
| AC-06 | work | 目录/Ready/launch/report/source-build路由正确、迁移净增0、未迁移内容锁/回执保持及受影响旧consumer回归，V-01/06 |
| AC-07 | review | 独立逐36义务/AC/V/S/SD/遗漏/格式/warnings审查，零未处置finding，绑定最终提交 |
| AC-08 | merge | 冻结定向门或有据复用、实际合master、本仓SD/归档/导航与真实迁移计数沉淀 |
| AC-09 | merge | guard/clean/祖先核后的树分支空组清理、全部材料目录对账/删除/具名持有和最终10任务计数准确 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与验证 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 后续用户启动、019实际交付 | 核source/SDK/工具runner与owner/库存，建唯一ag-008树，固定五入口源/全部变体/36义务 | AC-01 | [x] 2026-11-01：019实际交付核验（archived 10/10；实现8209713非docs源与master逐字节同；两Spec sha 0dc10c47/f6689bf1@c93adb7）；库存12项/21入口快照、AG006仍drafting无活动树；§4九基线指纹逐一相符；建组.wt/ag-008：ag-examples@912bd70分支codex/plan-008-dev + 只读019 consumer auto-ui@8209713 + auto-lang@98270a4f5 + auto-web@f29c7d1（detached，全clean）；受控重建：SDK prepare_sdk --from-snapshot PASS 681文件（engine-root导出）、node2d-lower e5f2ec42（pilot Cargo.lock git-blob 95466ad7=017锁同值）与 runner ea2a6b42（driver Cargo.lock d7738d27=017锁同值），source-build记录D:/autostack/plan-artifacts/plan-008/ag-examples/records/source-build-record.json | AC-01 |
| T-02 | work | T-01 | 三类主变体真实消费先证，Plan§9冻结CLI/来源模式/各项映射/OS证据边界/包与保持；不足反馈上游 | AC-01..06 | [x] 2026-11-01：三类真实消费先证全绿——13世界（g01×5 scene-2d/g03×3 scene-2d/g06×3 character-2d/g08×2 camera-2d）由固定生成器降低成功；四类公开CLI真跑exit 0且报告绑runner sha；负控：错profile带定位拒绝（scene-2d root must be view-2d only）、篡改world被场景绑定拒绝、再生确定性（两次regen逐字节等且等于提交产物）。合同冻结见§9（CLI/布局/身份/36义务映射/OS证据边界/包决策） | AC-01..06 |
| T-03 | work | T-02 go | 编写五入口Auto模块/共享组件/资源与全部变体，固定019工具再生，禁止手写产物 | AC-02/03 | [x] 2026-11-01：五入口20个Auto作者模块全部提交（g01-main 7、g03-2d 4、g06共享2d 5——同一walkjump.at Player被两布局经普通use消费、g08 4），几何/颜色/坐标/相机参数=dbb4b75原值；13个generated世界仅由锁定生成器再生（--controls下逐字节等价）；旧scene JSON/脚本字节保留为历史不删 | AC-02/03 |
| T-04 | work | T-03 | 显式子入口source-build/strict来源/Ready/variant/公开launch/catalog/package接入及正反控 | AC-02/05/06 | [x] 2026-11-01：engine-locks/auto-ui-019.json + 四个example.json显式variants（engine_lock/acceptance_receipt/default/choices）+ tools/gallery_node_authoring.py逐入口注册表（锁pin/choices/embedded api/必需oracle名/receipt名，g06两子入口分收据acceptance-node2d[-b].json）+ gallery.py路由（g11/2d字节冻结构造不动，纯场景choice无behavior、launch按choice选择、包携带019锁/回执/check源/测试）；test_gallery 86全绿（g11回归不受影响） | AC-02/05/06 |
| T-05 | work | T-04 | 36义务逐项新链验证与GPU、原额/生命周期/输入边界、旧保持，新回执不复写旧证明 | AC-03/04 | [x] 2026-11-01：36义务逐项新链关闭——tools/verify_node2d_basics.py 9组controls全PASS（13世界再生等价/变异敏感/缺模块定位拒绝/错profile拒绝/closure A→B/tamper检出/构建记录绑定/双公开CLI smoke）+ checks/node2d_basics/gallery_runtime.rs 40 oracle全PASS（B01×12经GPU网格类+原布局几何点探针测blend/flip/uncover；B03×6经hierarchy::derive与真跑；B06×10经公开Host输入回放+独立离散f32轨迹oracle含layout-b真掉坑与speed4→5恰30·dt；B08×8经camera_frame/letterbox/capture；V05预算恰30/33rd fault10、20周期生命周期；neg_tampered_world_refused）——五份acceptance-node2d[-b].json落盘，--check-only逐字复验通过；OS探针未启动，D-02边界按§9冻结执行 | AC-03/04 |
| T-06 | work | T-05 | 四包A→B主/全部变体、旧3D保持/运行可用性审查、冷再生/坏件恢复/旧工具回归、SD与work移交折入Plan | AC-01..06 | [x] 2026-11-01：四包A→B全绿（verify_node2d_basic_packages：manifest逐文件hash无逃逸；A解包validate--all；每入口全部声明变体真实Run绑019 runner；搬B后validate+main Run；closure冷再生逐字节；src/world/锁pin篡改拒→精确还原→复验恢复；019 runner被g03/3d、g08/3d拒）。混合维度诚实：g03/3d与g08/3d内容+历史回执随包保留；旧exact二进制不在盘=D-03具名gap（不冒充、不删除、不以历史passed充本次Run）。tests/test_node_authoring.py 26全绿。SD-01候选docs/specs/auto-graphics/gallery-node2d-basics.md已备 | AC-01..06 |
| T-07 | review | T-06 | 同树独立final逐36/AC/V/S/SD/遗漏，finding回work，pass列冻结门pending | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结内容/引擎/身份/输入，定向门或严格复用后合master | AC-08 | [ ] |
| T-09 | merge | T-08 | 新Spec/来源/迁移计数/归档导航，证据摘要折入Plan，不写外仓Spec/旧账本 | AC-08/09 | [ ] |
| T-10 | merge | T-09 | fresh guard后清树分支空组，逐命令输出路径对账、删自有scope及构建缓存/刷新登记与完成hash | AC-09 | [ ] |

## 9. 复审记录

2026-10-31 / stage: new / plan_id: ag-examples/PLAN-008 / plan_revision: 1 / outcome: blocked（实施硬前置019尚未交付；规划已完成） / next: 019实际交付并获后续启动后work T-01/T-02。本仓独占分配008/下一009；已只读枚举五入口/原变体/36义务和21入口波次。本轮仅计划/设计/导航；无源码/产物/素材、构建/GPU/OS/新agent或实施树，不把旧banner与历史OS绿充作新链证据。

2026-10-31文档预检：0..10节、10任务/9AC/6组V-S/1SD、全部本地Markdown链接、唯一号源、drafting0/10及hard dependency方向通过；五入口确为当前catalog子集，36义务由原12/6/每布局3加4/8逐项展开，未用单banner替验收。临时材料路径及折叠/删除政策符合2026-10-31新规，未创建attachments；git文档diff核验不构成代码/性能/GPU测试或独立复审。

2026-11-01 / stage: work（T-02合同冻结） / plan_id: ag-examples/PLAN-008 / plan_revision: r1 / outcome: pass / 冻结内容如下——(1) CLI：node2d-lower --profile scene-2d|character-2d|camera-2d --entry <project>/src/<entry>.at --out <project>/generated/<variant>（scene-2d无world.at；scene/6+identity.json+closure/）；(2) 布局：g01-main/src、g03-2d/src各自扁平；g06与g08各用唯一共享2d/src项目（g06两布局入口共用同一walkjump.at Player文件——真共享非拷贝，resources.at同文件）；(3) 身份：场景behavior.source绑生成world sha256/bytes；identity.json重复之并带closure清单与roles具名映射；launch按需物化scripts/<sha>.at；旧锁/root 875/002/017与旧回执不动，迁移入口显式选auto-ui-019.json source-build模式（generator/runner二进制sha+workspace Cargo.lock+rustc记录于source-build record；无fallback不冒充旧exe）；(4) 36义务映射：B01-01..12→g01/main回执（GPU网格类+原布局几何点探针：pure-red(-30,10)/pure-blue(8,-8)/overlap六点，映射px=400+wx,py=190-wy实测校准）；B03-01..06→g03/2d；B06-01..06→两布局各3（阶段序列+事件集），B06-07..10+V05→layout-a回执；B08-01..08→g08/2d；oracle名=义务ID；(5) OS证据边界（D-02）：历史--character-check OS探针回执只绑旧字节，本轮不启动任何抢焦点探针；新链以公开Host输入回放关闭同一义务（started/input-right-held/moved-right/jumped/apex-bounded/input-cleared/stopped/completed），并有比旧浅探针更深的独立数值oracle；如未来需真实OS硬件路由证据须专项用户授权；(6) 包与保持：四包按gallery package（019锁+全部回执+check源+测试+过滤catalog）；g03/3d、g08/3d内容与历史回执保留，旧runner缺失=D-03具名gap。

2026-11-01 / stage: work | plan_id: ag-examples/PLAN-008 | plan_revision: r1 | outcome: pass (T-01..T-06 全work任务完成，execution_ready) | worktree_path: D:/autostack/.wt/ag-008/ag-examples | branch: codex/plan-008-dev | base_commit: 912bd706f4fe8e53a9f49950d6c138fb7d1c6187 | code_commit: a7f0d829bf4b0c0be525c17a0a8da9b60abc3fe1 | dependency_revisions: auto-ui 8209713（019实现，detached只读）+ auto-lang 98270a4f5 + auto-web f29c7d1（detached只读，全clean）；SDK 7b987ca8/681（engine-root导出from-snapshot PASS） | task_ids: T-01,T-02,T-03,T-04,T-05,T-06 | evidence: 五入口20模块+13再生世界（commit a7f0d82）；verify_node2d_basics 9 controls+40 oracles全PASS、5收据+--check-only复验；verify_node2d_basic_packages四包全PASS（D-03两gap具名）；gallery validate --all PASS 12/21/6锁；test_node_authoring 26 + test_gallery 86 + test_g11_node2d 18 全绿；source-build record与raw材料D:/autostack/plan-artifacts/plan-008/ag-examples/（merge收尾删除） | blockers: 无（D-03 gap按合同具名保留，不阻交付） | next_responsible_role: review（T-07独立final逐36义务/AC/V/S/SD）。授权沿/goal整链授权。

stage: goal | plan_id: PLAN-008 | plan_revision: r1 | round: 1 | from: drafting | to: work | status: archived | outcome: pass | worktree: D:/autostack/.wt/ag-008/ag-examples | commit: a7f0d829bf4b0c0be525c17a0a8da9b60abc3fe1 | next: review

2026-11-01 / stage: review | review_scope: final | reviewer_identity: 独立子代理上下文（同宿主会话派生的fresh上下文，非人工；无实现会话记忆，全部证据自行重算/重跑；限制=未做生成器/runner的源码级可复现重建，改以record/lock/在线身份拒绝三路交叉验证二进制身份） | plan_id: ag-examples/PLAN-008 | plan_revision: r1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-008/ag-examples | branch: codex/plan-008-dev | reviewed_commit: a7f0d829bf4b0c0be525c17a0a8da9b60abc3fe1 → 修复后终基线 4eec918 | base_commit: 912bd706f4fe8e53a9f49950d6c138fb7d1c6187 | dependency_revisions: auto-ui@8209713 + auto-lang@98270a4f5 + auto-web@f29c7d1 只读 | spec_inputs: SD-01 候选 docs/specs/auto-graphics/gallery-node2d-basics.md（逐claims核对实际行为，无未实现声称） | acceptance_results: AC-01..06 全pass（独立重算：两Spec sha、generator/runner sha、Cargo.lock blob+sha256、SDK pin全部相符；20模块逐值对照字节保留的旧scene/script原值；36义务ID逐项落在正确收据且oracle强度≥原检查——B01几何点探针真blend/flip/uncover、B06公开Host回放+独立f32逐tick oracle、B08独立clamp/letterbox算式；预算恰30/33rd fault10、20周期生命周期；全路径grep无OS探针；四包A→B复审全过含D-03 gap具名；validate --all PASS 12/21/6净增0；三套件26/86/18全绿；--check-only五收据逐字复验；三负控亲测全拒）AC-07=本轮 | findings: F-R1-01(P3, delivery_commit字面量第8位抄写错c→7)已修复@4eec918并经同一reviewer受影响面复审关闭（diff恰2文件1字符+记录串；收据字节不变因绑定不含该字面量；三路一致性与真实施行使核验） | evidence: D:/autostack/plan-artifacts/plan-008/ag-examples/review-probe/（复核探针） | pending_closeout_gates: merge冻结定向门/SD-01沉淀/归档导航/树清理与plan-artifacts删除 | next: merge (T-08..T-10, reviewed基线4eec918)

stage: goal | plan_id: PLAN-008 | plan_revision: r1 | round: 2 | from: review | to: merge | status: archived | outcome: pass | worktree: D:/autostack/.wt/ag-008/ag-examples | commit: 4eec918 | next: merge

2026-11-01 / stage: merge | plan_id: ag-examples/PLAN-008:r1 | outcome: pass（进行中→archived 前各检查点如下） / worktree: D:/autostack/.wt/ag-008/ag-examples | branch: codex/plan-008-dev | prepared: reviewed基线4eec918（worktree clean，wt-guard clean；SD-01已随实现提交在分支内，无需额外docs-only descendant） | landed: rebase onto master（bookkeeping 1773c67/1470dfd先行）；range-diff 全等证明 a7f0d82=448eac3、4eec918=5e101ca（安全重写）；git merge --ff-only → master tip 5e101ca；落主后smoke发现LF规范化使收据绑定的4个example.json源hash漂移（rebase重写working文件行尾）→worktree全量重跑oracle（40/40逐行相同，仅4个example.json hash重绑）→8a01a34再ff-only落地，master tip=8a01a34834ec07eb3c9d7184775488bc38249059，无merge commit；落主smoke全绿：gallery validate --all PASS 12项/21入口/6锁、test_node_authoring 26 OK、test_gallery 86 OK、test_g11_node2d 18 OK | canonical_verified: docs/specs/auto-graphics/gallery-node2d-basics.md sha256 98d46d6bd915268a73acf4fefcd30b766b2519dc4eed645a38f2e69b37f1ffe7（5130 bytes）@8a01a34；引擎能力边界=auto-ui PLAN-019两Spec（0dc10c47…/f6689bf1…），本仓只沉淀内容消费 | archived: docs/plans/archived/008-autographics-gallery-node2d-first-wave.md status:archived（内链按归档父目录修复） | next: cleaned→收尾

2026-11-01 / stage: merge / plan_id: ag-examples/PLAN-008:r1 / outcome: pass / consolidated: PLAN-008:r1 全检查点实证——prepared=reviewed 4eec918（guard clean）；landed=rebase后 range-diff 全等（a7f0d82=448eac3、4eec918=5e101ca）→ ff-only master；落主后smoke发现LF规范化漂移→worktree全量重跑（40/40 oracle逐行相同，仅4个example.json hash重绑）→8a01a34 ff-only再落地，交付链 448eac3(实现)→5e101ca(F-R1-01修复)→8a01a34(收据重绑)，master tip=8a01a34834ec07eb3c9d7184775488bc38249059，无merge commit；canonical_verified=docs/specs/auto-graphics/gallery-node2d-basics.md sha256 98d46d6bd915268a73acf4fefcd30b766b2519dc4eed645a38f2e69b37f1ffe7@8a01a34（引擎能力边界=auto-ui PLAN-019两Spec 0dc10c47…/f6689bf1…，本仓只沉淀内容消费，不改历史语言仓Spec）；archived=docs/plans/archived/008-…md status:archived（内链按归档父目录修复，提交248018a）；cleaned=fresh wt-guard全4树clean（ag-examples/auto-ui@8209713/auto-lang@98270a4f5/auto-web@f29c7d1）→worktree remove×4+branch -d codex/plan-008-dev（was 8a01a34已landed）+空组rmdir；plan-artifacts/plan-008全删（40465文件约21.6GB，含engine构建target与records）并刷新.retention/policy.json（ag-examples/PLAN-008 cleaned，无具名持有，document路径实证存在）；交付后观察=本仓为内容/示例库，无驻留生产二进制/daemon/web bundle交付面（017/019同例）；019 source-build模式的generator/runner二进制属计划内受控重建，按合同随计划材料消亡，engine-locks/auto-ui-019.json记录其sha/构建方式供本机复建，不冒充历史exe；批量回归due核=本仓无.last-batch-regression.json程序（属auto-lang），008非5倍数，不适用。10/10任务，AC-01..09全部关闭；迁移进度6/21（g11/2d+本波5），净增0。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 019准确模式、可选world、typed服务、source-build身份及交付 | 上游019 T-02..merge实际冻结；本计划T-01/02只消费实际版本 |
| D-02 | G06历史OS证据可复用的真实不变性及新源逻辑回放 | T-02逐义务冻结；缺必需证据保持gap，专项真实OS需届时用户授权，不擅自恢复抢焦点 |
| D-03 | 未迁移G03/G08三维旧runner可用性、历史锁与包烟测闭合 | 已核（2026-11-01）：旧exact二进制不在盘，按合同具名gap随包保留内容+历史回执，不冒充、不删除；如需活体三维烟测须用户专项授权复建 |
| D-04 | AG006并行工具owner与库存可能变化 | T-01/T-04短窗核实际diff、净增0，不接管006或改其未授权AC |
| D-05 | 独立终审上下文/GPU窗口 | T-06按届时授权交接，缺证据不标reviewed |

本轮仅规划；后续W2..W6不预取编号，按实际交付/成本再拆适中合同。
