---
plan_id: PLAN-012
status: drafting
feature_name: AutoGraphics Gallery G07与G08三维角色相机Node作者迁移
author: [Codex]
created_at: 2026-11-02
updated_at: 2026-11-02
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-027, ag-examples/PLAN-008]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md]
touched_goals: [GOAL-008]
affects: [g07-layout-a, g07-layout-b, g08-3d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-012：G07/G08三维角色与运行相机迁入Node作者形式

## 0. 变更摘要

固定消费已交付UI027 components-3d-runtime，把g07/layout-a、g07/layout-b、g08/3d三入口及全部原变体迁到普通use、Node局部model/view-3d/on/Life.Tick、具名角色/solid与相机引用。保原几何/数值/输入/玩法、预算与24项旧oracle、完整G07和G08单项离线包，净增0。

[共同设计](../../../auto-ui/docs/design/autographics/node3d-instances-triggers-and-gallery-motion.md)。drafting r1、0/10，暂不实施；不建树/源码/探针/资产、不构建/跑GPU/自动键鼠、不创建agent。与AG011内容及UI028引擎无功能前置，固定027实际交付，不追后续tip；共享工具owner短窗协调，不接管011。

## 1. 目标

1. 三维控制器局部状态/逻辑内聚，普通use复用组件与helper，不手写app_start/app_update/scene数字ID；G07固定方向基且无运行相机，G08才相机相对运动。
2. 两布局main/main-fast及G08 main/main-alt原变量/公式/几何/输入与相机语义保持，可独立阅读/选择/运行，原观察都走新作者链。
3. 原G07九＋二、G08/3d十三共24oracle逐名保持，主变体差异/预算负控/真实GPU和来源闭包齐。
4. 完整G07两入口四变体、完整G08含原固定019二维及新三维各主alt，公开启动/验证、A→B/SaveAs/冷再生/坏件恢复。

非目标：引擎/SDK实现修改、G02/G03/G11/其他项迁移、3D实例/触发/查询/动画/纹理/声音HUD、重新设计控制公式/物理、动态Node树、多呈现/Life.Frame、反向源码同步、ACE/AOT/ECS/跨端、抬额或完整M2交付。不能将引擎夹具绿代内容验收。

## 2. 架构方案

普通模块/局部Character控制器与view-3d/可选camera3d→固定027 generator→scene/6+真实Auto/identity/closure→Gallery按子入口新source-build/prepare/launch→原Host/GPU。沿027 typed refs.body.move3d/grounded与六动作，G08读取camera3d basis；Root只组织布局/相机，不代管全部角色model。

拟唯一实施与同树顺序复审树D:/autostack/.wt/ag-012/ag-examples、codex/plan-012-dev，当前不存在。固定027/语言/SDK消费树只读，不写引擎。AG011用户告知在途，本轮随后已核见唯一ag-011树与固定f3dea0d消费树，合同任务进度待owner同步；开工仍核真实owner，禁止据导航drafting重复建树/接管；registry/gallery.py/packager共享写入按owner短窗串行。与UI028/011可分别推进独立写面，真实GPU/窗口单实例。

## 3. 技术栈

已核examples/g07-character3d/{example.json,layout-a/,layout-b/}两布局main.at/main-fast.at/scene，examples/g08-runtime-cameras/{example.json,2d/,3d/main.at,3d/main-alt.at,3d/scene.agscene}，checks/gyb/gallery_runtime.rs与tools/{verify_gyb,gallery,gallery_node_authoring,verify_packages}.py；现有019/021/022/023 source-build和共享包工具。

固定上游：pilot --profile components-3d-runtime、fixtures/components3d-runtime/{g07a,g07a-fast,g07b,g08,g08-alt}/、generated-components3d-runtime/，driver tests/node3d_runtime_flow.rs。夹具仅作已验证消费端口，不复制其收据冒充Gallery通过。

拟新增三项目src/布局/角色模块、generated/<variant>/、固定027锁/新acceptance、tools/verify_node3d_motion.py、checks/node3d_motion/gallery_runtime.rs、tests/test_node3d_motion.py（均新路径，T-02按实际公共端口冻结）。永久例/回归归仓，临时输出不入项目。

## 4. 需求分析与背景调查

授权：用户2026-11-02要求规划027交付、AG011在途后的下一阶段，沿上一轮分仓/保原预算验收/暂不实施。本轮仅Plan/设计/编号/导航簿记，不改在途011合同、不联系agent/chat。

基线ag-examples2fcbaa72f734ee4df40006cb3577b40334cd3106；AG010实际交付8bfddca，原18oracle/包27项/独立final/归档清理收据齐。目录实际12逻辑项22入口、11新作者（原21已迁10＋HUD新增1），尚未迁11；010部分回执/导航的9/22已过时，保历史而以代码/metadata计数更新。011用户告知开发中，合同仍drafting0/10；本轮初核尚无登记，随后已核见唯一ag-011树/固定f3dea0d消费树，不因此替owner勾任务/翻状态；本计划不等待其交付。

auto-ui基线867819bf21266593d2e8f57ae5626de0436083fb；027实际delivery f3dea0d（独立final/冻结/归档清理齐）；[Spec](../../../auto-ui/docs/specs/auto-graphics/node3d-character-and-runtime-camera.md) SHA95a86660dfa15a09206baac45d8901a9f515fbe871cbdc676a210afed14ff621。generator/driver确切source/toolchain/依赖T-01按交付收据冻结，不追028开发tip。025已交付，不是本迁移的功能依赖。

权威：[旧G07/G08消费](../../../auto-lang/docs/specs/auto-graphics/gallery-character-and-cameras.md)、[3D角色](../../../auto-lang/docs/specs/auto-graphics/game-character3d.md)、[运行相机](../../../auto-lang/docs/specs/auto-graphics/runtime-game-cameras.md)、本仓[008按项来源](../specs/auto-graphics/gallery-node2d-basics.md)。

原SHA256：checks/gyb/gallery_runtime.rs=8bdba37eef19ca3a9c0d7c52987374600ef190c6777f14c112c2a6917f4dd891；G07/layout-a/main.at=405f18631d83c86489ba11d8cb9af8fb0d90ae8e86648c42c4fc72e93fccf066；G08/3d/main.at=df84fcb7eaa177b002985f018f975c338f25e127dd33a51d526aa8f2f8c5d0f3、main-alt.at=2c647b5a223a6813aae9060196b46fd97785fc1e477c99b85c216b0e2ddd1955。其余原scene/main-fast与G08/2d全部源/锁/回执T-01逐文件冻结，不能以修改metadata后回执绿替原基线。

## 5. 详细设计

### 5.1 进入和有界先证

T-01核027 actual delivery/Spec/独立final/冻结/清理、SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467的681文件内容锁与两依赖图/工具链，历史对象缺失只用受检固定副本，不换当前SDK。核011实际owner/唯一树登记与共享工具写面，T-01才建本计划唯一树/材料scope。

T-02最多两种027已有组件接法，完整三入口六变体源→生成/identity/closure→prepare/公开launch→真实Auto/Host/GPU→离线包先证，冻结准确CLI/命名/metadata/锁/引用映射、原24oracle与新增layout-b fast观察、真实Tick成本/数值/源码闭包。六变体=两G07布局各main/main-fast＋G08/3d main/main-alt；全G08包另保2d main/alt。缺端口/超预算带反例回引擎规划，不在内容仓改编译器或偷偷简化玩法。

### 5.2 作者组织与逐值保真

- Character自己的model/on持speed/jump/gravity/vy/grounded/face_x/face_z，普通use共享物理helper/组件；不把model散回Root。布局/速度变体用合法参数或普通模块复用，生成产物只读再生，作者不写row/ID或app回调。原face字段未画模型朝向，也须保状态更新规则/观察，不能因027夹具没存就删原字段。
- G07两布局保持原场景对象/scale/visibility/solid/墙坑几何；两main均speed4/jump8/gravity20，两个main-fast均原速度5，其他参数/公式按各原文件保留。固定F=(0,0,-1)/R=(1,0,0)语义，不能加运行相机或改为相机相对移动。
- 原jp=pressed Jump、若旧grounded则vy=jump，再vy-=gravity*dt；四held，mx=Right-Left、mz=Back-Forward，对角n=.70710678，mx/mz各乘n；有非零方向时原face_x/z更新，move(dx,vy*dt,dz,.002)，grounded getter后才清vy。一次move，不引入帧率依赖/宿主时间/隔帧输入。
- G08/3d保实际源码的两次n：先mx/mz乘n，再wx=fx*mz+rx*mx、wz=fz*mz+rz*mx，dx/dz再乘n；facing=world方向×.70710678。yaw0 Forward实际+z、yaw90+x，不能按文档直觉翻向或迁移时修正。主speed4/jump8/gravity20/orbit8/45/perspective；alt speed5/jump7/gravity18/orbit6/30/ortho16，绝非只改镜头。
- G07通过character3d/1，G08通过runtime_camera3d/1；相机配置/六动作/输入边沿清理/中性Step、同Run/tick frame-camera共同发布、Pause丢zoom/Stop文档恢复/新Run初态沿027。角色位置只由move拥有，view不能再次place造成多计费/冻结错误。
- G08/2d全部src/generated/main+alt/019锁/回执字节保持，完整G08包按2d与3d选择固定工具/闭包，不整项升到027。其他入口不跟升，AG011产物不被本计划重写。

### 5.3 原24项oracle逐字承接

| 入口 | 原oracle（逐名，全保） |
|---|---|
| g07/layout-a（9） | `import_layout_a`、`forward_moves_on_z`、`supported_on_ground`、`windowless_png`、`frozen_input_still`、`speed4_to_5_sensitive`、`diagonal_normalized`、`x_wall_stops`、`jump_edge_once` |
| g07/layout-b（2） | `import_layout_b`、`pit_fall_divergence` |
| g08/3d（13） | `orbit_config_from_source`、`vp_identity_tick0`、`forward_and_copublished_vp`、`yaw90_viewport`、`world_motion_rotates_with_orbit`、`orbit_changes_pixels`、`paused_zoom_dropped`、`zoom_clamps_at_ceiling`、`stop_restores_document`、`restart_at_original_position`、`alt_projection_config`、`alt_vp_ortho`、`neg_world_axis_source_distinguished` |

从实际checks/gyb断言读原阈值、动作轨迹、样本数/帧数与条件，T-02记录新观察位置，不缩小原位移/像素/VP/支撑阈值。另补两个G07 main-fast同输入速度对照/布局b原几何差异、face状态、source变异/闭包/输入同时按键/32边界负控，不抵扣24。完整G08包2d相关八旧oracle也按实际受影响固定019链复验，但不能混入本次迁移的24项报数。

### 5.4 原额、来源与完整包

全组件共享32空间credits/callback：四held4＋pressed1＋move26＋grounded1=32，camera basis/orbit reads原本0；support多读仍1，任何新绑定/typed包装/face呈现写/重复采输入均真实计费，不给单个Node新额度。保body half(.4,.5,.4)、v5接触与fused支撑、128行稀疏/64密集批准口径与127注册solid初始化拒绝，不把128行当任意128solids。

沿027/024：8有状态Node、128scene对象+group、512潜在mesh、原GLB/资源域与8身份32MiB raw/CPU-GPU各64MiB、用户/managed源码原限及1000steps/2ms slice、100000steps/120resumes/250ms callback、init30s/tick2s、8ms pump目标。含初始化/六变体/Jump/grounded/左右前后/两键同时/相机事件和恢复实测，准备/冷编译/运行耗时分列；不抬额度/改预算单位或删守护。

固定027交付源/SDK681/依赖锁/工具链/参数、generator与runner实际hash、全部模块/资源许可/生成物roles互绑；区分原认证exe与固定源码重建，旧exact锁严格保留，不写任意SHA自证来源。metadata显式选择六三维变体，partial/empty/旧收据/错profile/错工具/模块变异具名拒绝。

两个完整单项ZIP：G07两入口四变体，G08含2d主alt与3d主alt。全部src/生成scene-world-identity/closure/资源许可/按项锁/验证工具/回执/过滤catalog/manifest齐；沿006/010已交付LF/checkout-stable/真实物化资产，不回归mtime或遗漏gitignore产品资源。A→B不借生产者源/target/网络，每入口每变体公开launch/inspect/真Run/GPU，SaveAs关开新Run、仅闭包冷再生逐字相等；helper/world/lock/record坏件拒绝→精确恢复→同入口再Run。缺019固定工具/必需2d运行证据保持gap，不静默降成fingerprint-only或只打3d包。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md | 旧G07/G08-3d直接脚本→普通Node/use/局部控制器、具名角色/相机、固定027实际消费/原24oracle/完整包；G08-2d固定019不变 | 内容迁移有独立验收/来源与预算边界，不等同引擎夹具通过 | AC-01..06/08 |

## 6. 测试设计

新case/工具T-03..06建立执行，本轮均未跑。无用户指定实现/内部/final人选；未来开工核owner，同权威树顺序、独立final不同上下文，internal pass不代final，本合同不授权创建agent。

| ID/AC/owner_stage | 不变量、合法/非法输入与状态 | 实际入口/区分oracle/边界 |
|---|---|---|
| V-S01 / AC-01/02 / work | 三入口六变体普通模块/局部状态/typed角色相机，缺helper/错引用/隐藏ID注入非法 | 新test_node3d_motion＋实际027 generator/prepare，world/scene/identity/closure可再生、状态与目标正确、坏输入具名拒绝无半写 |
| V-S02 / AC-02/03 / work | 原24oracle/两个layout-fast/face与全部原几何和公式；错世界轴/一次n/错alt参数非法 | 新verify_node3d_motion→真Auto/Host/GPU＋独立f32/AABB/glamVP/像素断言；变异必须真失败，不复用旧capture或仅读常量 |
| V-S03 / AC-03/04 / work | 完整六变体/所有控制分支32共享池；第33计费/第二move/额外绑定写非法 | 真实生成Auto/VM与Host预算错误、阶段计量/输入轨迹，32pass33fault10，VM/资源/owner不超原包络；不靠孤立循环代完整业务 |
| V-S04 / AC-03/05 / work | Pause/Step/Stop/fresh/blur输入清理、orbit/zoom/clamp/坏candidate | 新checker实际Host事件/真GPU、独立VP/同tick角色相机/Document-Undo与原状态，拒绝错配保持last-good；不冒称OS键鼠焦点实跑 |
| V-S05 / AC-04/05/06 / work | 新027source-build/旧019分项锁，错源/模块/收据/partial/闭包篡改 | gallery validate/prepare/launch＋typed新测试/新验收，actual工具与源闭包绑定；G08/2d/其他入口原字节与实际适用旧观察保持 |
| V-S06 / AC-05/06 / work | 两个完整包/全入口变体A→B/SaveAs/冷再生/坏件恢复/20轮 | verify_packages新增motion路由（T-04）＋真generator/runner/Host/GPU；B无生产者目录与网络，闭包逐字、恢复再Run、最后owner/无泄漏；非全AG/跨端 |

现有定位入口：`python tools/gallery.py validate --all`、`python tools/verify_gyb.py --engine-root <fixed-root> --runner-sha <actual-sha> --out <scope>`（旧GYB新链路由需T-04适配，不复用旧receipt冒充）。新`python tools/verify_node3d_motion.py --controls`、`python -m unittest discover -s tests -p test_node3d_motion.py`、`python tools/verify_packages.py --only g07,g08`加实际019/027工具与独占输出参数；新工具/包路由尚不存在，准确CLI/输出由T-02冻结、T-04/05实现，期望24具名oracle全绿及负控真拒绝，不接受partial。

共享工具改动补受影响test_gallery/test_node_authoring与包case，G08-2d按固定019原八项观察定向复验；不跑全AG/G04 OS教程/引擎全量。GPU/窗口机器单实例，OS键鼠/焦点自动化仍暂停，必需缺证列gap。冻结提交/输入并集或有据复用，计真实执行/条件排除/未执行，不拿skip计PASS。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 三入口活源普通use/Node局部model/view-3d/on/Life、typed refs，不手写ID/app回调；G07不强制运行相机 | V-S01 |
| AC-02 | work | 六原变体/几何/face/公式及24旧oracle逐名保持，新增layout-b fast与错n/错轴/错alt负控有真实区分 | V-S01/02 |
| AC-03 | work | 完整业务/相机/生命周期原额，32pass33拒绝，独立数值/GPU/原样本阈值与last-good/Document保持，无隐式停输入 | V-S02..04 |
| AC-04 | work | 公开launch/validate/六变体、固定027真实source-build/SDK/工具/闭包/收据互绑、错源拒绝 | V-S03/05 |
| AC-05 | work | G08/2d固定019源/锁/回执/适用旧八oracle保持，其他入口不跟升，无内容侧引擎修改或exact锁放宽 | V-S04..06 |
| AC-06 | work | 完整G07/G08包全入口变体A→B/保存重开/仅闭包再生/坏件恢复/20轮，SD候选和未执行边界移交 | V-S05/06 |
| AC-07 | review | 同树独立final逐AC/实际diff/SD/告警/遗漏延期workaround审查，finding回work复核pass，绑定revision/输入 | T-07 |
| AC-08 | merge | 冻结定向门/来源核后实际合主，SD-01 canonical核字节/来源、归档/导航按实际入口计数，净增0 | T-08/09 |
| AC-09 | merge | fresh guard清树/分支/空组，全实际输出对账/摘要折Plan/删scope构建物，具名hold/最终hash登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动；027/008实际交付 | 核§4原件/027/SDK681/owner，唯一树/独占scope登记；不接管011 | AC-01/04/05 | [ ] |
| T-02 | work | T-01 | 最多两接法三入口六变体全链先证、锁/CLI/原24映射/预算/包方案冻结；缺能力回规划 | AC-01..06 | [ ] |
| T-03 | work | T-02 go | 仅G07两布局与G08-3d src/角色/布局/主fast-alt和generated，原件/G08-2d保持 | AC-01/02/05 | [ ] |
| T-04 | work | T-03 | 固定027锁/metadata/registry/公开launch/validate、完整双包新路由和新test_node3d_motion | AC-04/05/06 | [ ] |
| T-05 | work | T-04 | verify_node3d_motion/原24＋新增对照/全部V-S、独立数值/GPU/完整原额/输入生命周期 | AC-01..05 | [ ] |
| T-06 | work | T-05 | 完整G07/G08包A→B/保存重开/冷再生/恢复/20轮、固定019与工具定向兼容、SD候选移交 | AC-04..06 | [ ] |
| T-07 | review | T-06 | 同树独立final/精确revision绑定，finding回work复核；pass后merge门pending | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结提交/输入/定向并集门或有据复用，来源核后实际合master | AC-08 | [ ] |
| T-09 | merge | T-08 | SD-01 canonical/来源核、归档/导航重算AG011真实交付再计数，不提前加计划数 | AC-08 | [ ] |
| T-10 | merge | T-09 | fresh guard清树/分支/空组，全实际输出对账/删scope构建物/登记最终收据 | AC-09 | [ ] |

## 9. 复审记录

2026-11-02 / stage: new / plan_id: ag-examples/PLAN-012 / plan_revision: 1 / outcome: pass（前置027已实际交付，合同可审阅移交；非可行性go/独立final/开工授权） / next: 用户启动后work T-01/T-02，与AG011独立写面及UI028可并行，接线短窗/重型门单实例。0/10；原24项已静态枚举，实际六变体和旧公式差异保留。新验证均未实施，未建树/源码/资产/提案Spec、未构建/跑GPU/OS自动化。

2026-11-02规划静态预检：两合同0..10节、各10任务/9AC/6补充验证/1SD、work6/review1/merge3归属与drafting0/10通过；51个新增/修改本地链接可解析，依赖来源存在且无环。G07/G08三维24个旧oracle、G11三维25个旧oracle逐字各保留一次，source/Spec原始SHA逐项重核匹配；本地取号唯一，028/012独占分配，随后Reader并行另占029，号源不回退。实际metadata活源清单11/22（原21迁10＋新增HUD1），`python tools/gallery.py validate --all` PASS 12逻辑项/22入口、许可一致。AG011本轮已核见唯一ag-011树、固定f3dea0d消费树与owner新增T-01/T-02记录；其任务/header更新由owner负责，本轮不替其翻状态/改合同。以上是规划/目录核验，不是新能力可行性go、运行验收或独立final；未建实施树/探针/产品源码/资产/提案Spec，未构建或运行GPU/OS自动化。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 027实际工具/语言依赖/SDK681/按入口source-build身份 | work T-01/02按f3dea0d实际收据冻结，不追当前tip或028 |
| D-02 | 两布局fast、face和G08两次n/alt参数的精确新源表达 | work T-02/05独立轨迹/状态/24oracle与新增对照闭合，不静默优化公式 |
| D-03 | 完整G08包019工具供给与原二维验收 | work T-02/06真实2d+3d各变体关闭，缺必需运行证据保持gap，不降fingerprint-only |
| D-04 | 011真实owner/树记录差异与共享工具、OS暂停 | work T-01核owner/登记/短窗，不接管/替翻011状态；硬件缺证具名列出，专项需另授权 |

材料唯一D:/autostack/plan-artifacts/plan-012/ag-examples/，开工登记owner/用途/在途；临时探针/日志/截图/包/消费者/外置target只归scope，永久产品/回归夹具归仓，禁止attachments/第二证据目录。merge摘要折Plan后对账全部实际路径并删自有scope/构建物，仅具名未解决问题按owner/理由/关闭条件持有。禁止worktree链接，清树先fresh D:/autostack/wt-guard.sh；旧specs.json只读，新canonical Spec在merge沉淀。
