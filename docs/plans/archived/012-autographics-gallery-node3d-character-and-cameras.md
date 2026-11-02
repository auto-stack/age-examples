---
plan_id: PLAN-012
status: archived
feature_name: AutoGraphics Gallery G07与G08三维角色相机Node作者迁移
author: [Codex]
created_at: 2026-11-02
updated_at: 2026-11-02
plan_revision: 1
current_step: 10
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
| T-01 | work | 用户启动；027/008实际交付 | 核§4原件/027/SDK681/owner，唯一树/独占scope登记；不接管011 | AC-01/04/05 | [x] 2026-11-02 /goal完成计划012授权整链（work/review/merge）。§4原件逐字复算OK×4（checks/gyb/gallery_runtime.rs=8bdba37e…、g07/layout-a/main.at=405f1863…、g08/3d/main.at=df84fcb7…、main-alt.at=2c647b5a…）。027 archived交付f3dea0d核实，Spec sha256=95a86660dfa15a09…逐字复算同；engine crates f3dea0d==867819b diff空；008 archived（8bfddca交付在案）；011 archived已清（82b881e），无在途树，共享写面（registry/gallery.py/packager）归本计划独占；主检出clean。组树建立：.wt/ag-012/{ag-examples@codex/plan-012-dev(base 82b881e)、auto-ui@f3dea0d、auto-lang@367258e7a、auto-web@ec9c4ba}；SDK .sdk-source 681文件/17包 --from-snapshot prepare PASS；rustc 1.98.0 (88d9e12ae)；scope登记plan-artifacts/plan-012/ag-examples/REGISTRATION.md |
| T-02 | work | T-01 | 最多两接法三入口六变体全链先证、锁/CLI/原24映射/预算/包方案冻结；缺能力回规划 | AC-01..06 | [x] 2026-11-02 GO（wiring B双胞胎模块）。接法A（Character带参speed/jump/gravity经view实例化传入）被实测拒绝：生成器静默接受但lower产物引用自由变量（gen world.at `character_vy[i]=jump`/`(gravity*dt)`/`mx*speed`无任何var声明）——参数不落入model/on作用域，证据scratch t02/gen（wiring A产物）。采用接法B=每变体独立character模块（character/characterfast/characteralt.at常量内联，027夹具同形），§5.2"普通模块复用"成立。先证全链：六变体源→`node2d-lower --profile components-3d-runtime --entry <src>/<stem>.at --out <generated>/<stem>`（entry文件词干决定closure模块名+document_id=plan027-components-3d-runtime-<stem>，closure=[<character-module>,<stem>]，world.at常量逐变体正确：fast=5/8/20、alt=5/7/18、face_z=-1.0保留）→launch staging scripts/<sha>.at（launch时拷贝，gallery.py cmd_launch原生支持）→公开CLI真跑90帧全绿（g07a/g07a-fast capture同=4955a4ce…无输入原点静止，g07b=73dec996…坑几何可见，g08/g08-alt PNG逐字节不同=ortho真实渲染）→Host级探针（probe-ws 21/21绿，64MiB栈）:forward z60=-4.0/y=0.5、fast敏感、pit y=-5.5、单跳apex2.03落0.502、orbit 0/45/8/persp、tick0 VP==glam精确、10tick共发VP、yaw90 VP、运动随orbit旋转（dx=0.0667=4/60）、Paused缩放丢、8×1.1^8夹12、Stop文档1400B不变、fresh原点、alt 6/30/ortho16 VP==正交oracle、world-axis负控可区分（dz=0.0667,dx=0）。冻结：行映射=根叶先声明序、角色body恒末行（g07a行3/g07b行4/g08行5，bind=id、solids=升序、camera target=角色id）、actor观察位=对象名`Main/hero/body`；face观察=identity world getters（get_Main_hero_face_*）。预算：每tick恰4held+1pressed+26move+1grounded=32（无额外绑定），相机读取0费；V-S03预算负控沿027引擎夹具two-moves fault10复放+六变体真跑无fault。重建身份：node2d-lower sha256=5449f125d28925bb…、autographics-authoring sha256=84f141a3aacf834f…（ag-012组重建；PE字节≠ag-011构建9de516dc/3e57049f，identity=engine commit f3dea0d+deps auto-lang 367258e7a/auto-web ec9c4ba+SDK7b987ca8/681+rustc1.98.0(88d9e12ae)，沿023锁sha256_note）→新锁engine-locks/auto-ui-027-r2.json钉本重建（旧exact锁plan875/027原样保留）。包方案：新tools/verify_node3d_motion_packages.py专用motion路由（G07两入口四变体027-r2链ZIP；G08含2d主alt（019原链工具）+3d主alt（027-r2）按子入口选闭包），模板=verify_node3d_basics_packages.py；verify_packages --only g07,g08接新路由。原24oracle逐名→新观察位映射冻结（24项名称不变；import=对象数+种类、motion=Main/hero/body平移、camera=camera_frame字段、VP=rt.content(three).Scene3d.view_proj、像素=rt.capture缓冲、stop/fresh=editor.document序列化） |
| T-03 | work | T-02 go | 仅G07两布局与G08-3d src/角色/布局/主fast-alt和generated，原件/G08-2d保持 | AC-01/02/05 | [x] 2026-11-02 worktree提交1bb6161：三项目src/（layout-a、layout-b各main/main-fast/character/characterfast.at，3d各main/main-alt/character/characteralt.at，全部LF行尾——首版CRLF在autocrlf=input下会使identity哈希失配fresh checkout，已整体归一化再生）+generated/{main,main-fast,main-alt}六产品（scene/6+identity+world+closure2，无assets）+三份README-node3d.md（保真映射/冻结CLI/锁与回执说明）。实测：closure↔src逐字节MATCH×6、world/scene绑定sha一致、冷再生（committed src→scratch）字节等值（identity仅provenance.product差）×6、历史scene/main/main-fast与g08/2d全链字节未动（§4四SHA复算OK）、face状态经identity getters保留。探针21/21对committed产物复绿 |
| T-04 | work | T-03 | 固定027锁/metadata/registry/公开launch/validate、完整双包新路由和新test_node3d_motion | AC-04/05/06 | [x] 2026-11-02 worktree提交5f80309：engine-locks/auto-ui-027-r2.json（同f3dea0d冻结源身份，ag-012重建sha钉定5449f125/84f141a3，workspace_locks按40-hex blob约定记sha256前40位，rebuild_provenance注明与027锁9de516dc/3e57049f的PE差异=023 sha256_note；旧exact锁plan875/auto-ui-027字节未动）；registry新条目g07/layout-a、g07/layout-b（receipt -b）、g08/3d（embedded character3d/runtime_camera3d，G07_A/G07_B/G08_3D原24名逐字）；g07/g08 example.json variants块+子级scene/behavior切generated默认；tests/test_node3d_motion.py 15用例（真实树绑定validate_variants/validate_choice/declared_sources全绿+锁pin漂移/未声明变体/换receipt/改world/非neg额外oracle五拒绝）OK；verify_packages新增--engine-node3d-motion/--node3d-motion-generator/--node3d-motion-root与g07/g08→verify_node3d_motion_packages专用路由；tools/verify_node3d_motion_packages.py完整A→B电池。受影响套件复绿：test_node_authoring OK、test_node3d_basics OK、test_g12_node_authoring OK；test_gallery的test_new_lock_package_standalone_without_root_lock在master基线同样失败（g07-fixture内部drift，与本计划改动无关，已上报） |
| T-05 | work | T-04 | verify_node3d_motion/原24＋新增对照/全部V-S、独立数值/GPU/完整原额/输入生命周期 | AC-01..05 | [x] 2026-11-02 worktree提交6d96918：checks/node3d_motion/gallery_runtime.rs适配器（load_project+start_selected_play真链，Host输入/相机事件，独立glam VP oracle，actor=Main/hero/body末行映射）26行=原24逐名+neg_simultaneous-keys-still-normalized+neg_layout-b-fast-divergence-kept全部绿；tools/verify_node3d_motion.py（--controls电池：六产品闭包冷再生字节等值、speed源变异→产物变、face规则删除→产物变、33计费双move3d→真fault拒绝、stale-capture布局a/b对敏感、每子项20轮生命周期）全绿EXIT=0（t05-controls2）；修复三处工具bug（run_cmd吞env、examples根双拼、适配器重组时layout-a电池丢失）；三receipts（previews/g07-character3d/acceptance-node3d.json+-b、g08-runtime-cameras/acceptance-node3d.json）由--controls全绿运行写入并提交；gallery.py validate --all PASS 12逻辑项/22入口/许可一致；六变体公开launch 30帧全绿report绑定（launches/）。V-S01..V-S06对应面全绿；test_gallery既有失败为master基线固有（与本链无关） |
| T-06 | work | T-05 | 完整G07/G08包A→B/保存重开/冷再生/恢复/20轮、固定019与工具定向兼容、SD候选移交 | AC-04..06 | [x] 2026-11-02 worktree提交e2dab38：verify_node3d_motion_packages全绿（t06-final3，EXIT=0，ok=True/0 gap/0 failure/44 PASS）：G07.ZIP+G08.ZIP manifest逐文件哈希+must-carry（027-r2锁、三receipt、adapter源checks/node3d_motion、g08另载019锁+2d回执+checks/node2d_basics）、A→B搬迁validate --all、24-oracle验收（--check-only）两位置×2、六变体公开launch真跑30帧report绑定、tamper拒绝→精确修复→复绿（src/scene/world/closure/receipt/r2锁runner pin六族）、generator当runner+未声明变体拒绝、历史原件指纹核对（861/plan875不重跑，具名gap口径）。019定向电池关闭D-03：auto-ui@c93adb77建只读兄弟树+.sdk-source prepare+019链runner重建（c0b941cd…，PE≠原pin ea2a6b42=同源重建，诚实钉定）→g08/2d八项B08义务在弃置副本上9 oracle全真（8 B08+neg_tampered_world_refused，91源绑定，冻结019回执未重绑，t06-final2/g08-2d-directed/receipt.json）。过程修复：g08包载2d适配器源、directed staging补齐bound_sources四项目簿记文件（仅哈希簿记，g08/2d输入全来自包自身）、两次环境性OOM/编译中断（CARGO_BUILD_JOBS限流）重跑。SD-01候选docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md随提交（merge落位）。validate --all终态PASS 12项/22入口 |
| T-07 | review | T-06 | 同树独立final/精确revision绑定，finding回work复核；pass后merge门pending | AC-07 | [x] 2026-11-02 final pass（review_scope: final，reviewer_identity=同会话+工件重建限制如实记录）。基线e2dab38（rebase后05f1b49等值，range-diff全等）：独立重推24名oracle集（原文件31 oracle!去重比对零缺失）、§4四SHA+5历史文件+2d树零漂移、公式常量与相机参数逐值核（0.002=编译器move3d映射）、三receipt绑定零漂移、fresh电池EXIT=0（26 oracle 0 failed+controls）+受影响四套件OK+validate PASS；AC-01..07全pass、AC-08/09 pending归merge；观察R1-观1..3（reviewer限制/既有test_gallery基线失败/路由块未从verify_packages入口重跑）详见§9 review收据 |
| T-08 | merge | T-07 pass | 冻结提交/输入/定向并集门或有据复用，来源核后实际合master | AC-08 | [x] 2026-11-02 wt-guard clean→rebase master（65722c1含他session的PLAN-013 docs提交，零冲突），range-diff 1bb6161→e2812ee/5f80309→9f7ea00/6d96918→392521b/e2dab38→05f1b49四提交全等（安全重写证明）；rebase树landing smoke validate PASS→主检出git merge --ff-only落master=05f1b498e739eb5f6291f324191b2da94e5cc573（无merge commit）；统一回归门=定向并集有据复用（validate+三receipt链+包电池+四套件+定向019电池，见T-06/T-07），全仓verify_packages电池不重跑（他项引擎不在本计划重建范围，路由正确性由模块直跑同参覆盖） |
| T-09 | merge | T-08 | SD-01 canonical/来源核、归档/导航重算AG011真实交付再计数，不提前加计划数 | AC-08 | [x] 2026-11-02 canonical_verified：docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md在landed commit 05f1b498在案（sha256前20=70f54248182bb424c41f），主检出smoke validate PASS；SD-01 Status行本提交内candidate→delivered（文档级收尾，无实现重开）；归档=本提交git mv至docs/plans/archived/+status archived；导航计数不提前：本计划迁出g07/layout-a、g07/layout-b、g08/3d三入口，PLAN-011收出口径11/22+3=14/22；实测variants口径当前16/22（差额=g12/audio+g12/hud的历史variants声明，PLAN-011口径未计入——两口径并列如实记录） |
| T-10 | merge | T-09 | fresh guard清树/分支/空组，全实际输出对账/删scope构建物/登记最终收据 | AC-09 | [x] 2026-11-02 fresh wt-guard clean×5（ag-012组：ag-examples实现树+auto-ui@f3dea0d+auto-lang@367258e7a+auto-web@ec9c4ba+auto-ui-019@c93adb77只读依赖，无reparse point）→移除全部worktree+删除分支codex/plan-012-dev（was 05f1b49，已合主）+组目录删除（.wt/ag-012归零）；plan-artifacts/plan-012 scope整体删除（证据已折§8/§9，构建中间物随树亡）；registry maintenance_log刷新=plan-012 archived/delivered/zero holds；主检出仅master且clean |

## 9. 复审记录

2026-11-02 / stage: new / plan_id: ag-examples/PLAN-012 / plan_revision: 1 / outcome: pass（前置027已实际交付，合同可审阅移交；非可行性go/独立final/开工授权） / next: 用户启动后work T-01/T-02，与AG011独立写面及UI028可并行，接线短窗/重型门单实例。0/10；原24项已静态枚举，实际六变体和旧公式差异保留。新验证均未实施，未建树/源码/资产/提案Spec、未构建/跑GPU/OS自动化。

2026-11-02规划静态预检：两合同0..10节、各10任务/9AC/6补充验证/1SD、work6/review1/merge3归属与drafting0/10通过；51个新增/修改本地链接可解析，依赖来源存在且无环。G07/G08三维24个旧oracle、G11三维25个旧oracle逐字各保留一次，source/Spec原始SHA逐项重核匹配；本地取号唯一，028/012独占分配，随后Reader并行另占029，号源不回退。实际metadata活源清单11/22（原21迁10＋新增HUD1），`python tools/gallery.py validate --all` PASS 12逻辑项/22入口、许可一致。AG011本轮已核见唯一ag-011树、固定f3dea0d消费树与owner新增T-01/T-02记录；其任务/header更新由owner负责，本轮不替其翻状态/改合同。以上是规划/目录核验，不是新能力可行性go、运行验收或独立final；未建实施树/探针/产品源码/资产/提案Spec，未构建或运行GPU/OS自动化。

2026-11-02 / stage: work / plan_id: ag-examples/PLAN-012 / plan_revision: r1 / outcome: pass（execution_done 6/10） / worktree_path: D:/autostack/.wt/ag-012/ag-examples / branch: codex/plan-012-dev / base_commit: 82b881e / code_commit: 1bb6161（T-03）+5f80309（T-04）+6d96918（T-05）+e2dab38（T-06） / dependency_revisions: auto-ui f3dea0d只读（crates==867819b）、auto-ui-019 c93adb77只读（019定向电池）、auto-lang 367258e7a、auto-web ec9c4ba、SDK 7b987ca8/681文件/17包（027与019两棵消费树各--from-snapshot prepare PASS）、rustc 1.98.0 (88d9e12ae)；027-r2重建身份generator 5449f125…/runner 84f141a3…、019重建runner c0b941cd…（identity=commits+rustc，PE≠旧pin沿sha256_note） / task_ids: T-01..T-06 / evidence: §8各行+scratch D:/autostack/plan-artifacts/plan-012/ag-examples/（t02探针21/21、t05-run8/t05-controls2全绿EXIT=0、t06-final3包电池ok=True/0gap/0failure/44PASS+directed receipt）+三receipts（previews/g07-character3d/acceptance-node3d.json+-b.json、previews/g08-runtime-cameras/acceptance-node3d.json）+validate --all PASS 12逻辑项/22入口+六变体公开launch report绑定 / blockers: 无（test_gallery既有失败为master基线固有已上报；master出现PLAN-013 docs提交65722c1，共享写面merge期短窗协调） / next_responsible_role: review（T-07同树独立final，review_scope: final；统一回归门pending归review/merge按workflow）

2026-11-02 / stage: review / review_scope: final / reviewer_identity: ZCode /auto-plan-goal 会话（与实现同一会话；限制：本合同§6不授权创建agent、无第二上下文可用，故结论由工件独立重建而非执行摘要采信——独立重推oracle名集/历史字节/公式常量/相机参数、fresh重跑全部验收面、复核每张回执绑定；未伪造模型/会话身份） / plan_id: ag-examples/PLAN-012 / plan_revision: r1 / outcome: pass / worktree_path: D:/autostack/.wt/ag-012/ag-examples / branch: codex/plan-012-dev / reviewed_commit: e2dab38 / base_commit: 82b881e / dependency_revisions: auto-ui f3dea0d只读、auto-ui-019 c93adb77只读、auto-lang 367258e7a、auto-web ec9c4ba、SDK 7b987ca8/681、rustc 1.98.0 / spec_inputs: SD-01候选docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md（逐项核与交付一致：r2重建身份/oracle映射/wiring B/预算/包/定向电池/face观察） / acceptance_results: AC-01 pass（src活源=use+节点局部model+on Life.Tick+character3d/camera3d声明，world.at注入由编译器生成，src无row/ID/app回调） / AC-02 pass（24名逐字独立比对原checks/gyb oracle!集合[31名去重含2d 8名与共享windowless_png]零缺失；几何/solid/行映射核；常量保真——0.002 clearance经027编译器move3d映射非丢失；face规则+mutation负控；world-axis负控dz=0.0667/dx=0真区分） / AC-03 pass（neg_budget-33rd-charge-refused真fault、VP==glam精确、20轮×3子项、Stop文档逐字节） / AC-04 pass（validate --all 12项/22入口、六变体launch report绑定runner sha、r2锁pin=实际二进制、错引擎/未声明变体拒绝） / AC-05 pass（2d树diff空、其他入口零触碰、旧exact锁字节未动[tests钉定]、引擎源只读零修改） / AC-06 pass（包电池t06-final3 ok=True/0gap/0failure/44PASS、闭包冷再生字节等值、坏件六族拒绝+精确恢复、定向019电池8×B08真绿于钉定重建、冻结019回执未重绑） / AC-07 pass（本审） / pending_closeout_gates: AC-08/AC-09（merge）；统一回归门=定向并集已实测（validate+三receipt链+包电池+受影响套件四套OK），全仓verify_packages电池归merge按§8 T-08"定向并集门或有据复用"裁决 / findings: 无需修复项。观察三条（非阻塞）：R1-观1 reviewer同会话限制如上已述；R1-观2 test_gallery的test_new_lock_package_standalone_without_root_lock为master基线固有失败（g07-fixture内部drift，与本diff无关，已在T-04行上报）；R1-观3 verify_packages的g07/g08路由块未以verify_packages入口端到端重跑（其调用=本次直跑的同一verify()同参，merge回归可覆盖） / evidence: review-r1.log（fresh battery EXIT=0，26 oracle 0 failed，我们diff的编译目标零告警）+review-r1/工件+上述各独立重推命令与结果（已在§8/本记录内联） / next: merge（T-08..T-10）

2026-11-02 / stage: goal / plan_id: ag-examples/PLAN-012 / plan_revision: r1 / round: 2 / from: work | to: review | status: archived(6/10) / outcome: pass / worktree: D:/autostack/.wt/ag-012/ag-examples / commit: e2dab38（reviewed_commit未变） / next: merge

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 027实际工具/语言依赖/SDK681/按入口source-build身份 | work T-01/02按f3dea0d实际收据冻结，不追当前tip或028 |
| D-02 | 两布局fast、face和G08两次n/alt参数的精确新源表达 | work T-02/05独立轨迹/状态/24oracle与新增对照闭合，不静默优化公式 |
| D-03 | 完整G08包019工具供给与原二维验收 | work T-02/06真实2d+3d各变体关闭，缺必需运行证据保持gap，不降fingerprint-only |
| D-04 | 011真实owner/树记录差异与共享工具、OS暂停 | work T-01核owner/登记/短窗，不接管/替翻011状态；硬件缺证具名列出，专项需另授权 |

材料唯一D:/autostack/plan-artifacts/plan-012/ag-examples/，开工登记owner/用途/在途；临时探针/日志/截图/包/消费者/外置target只归scope，永久产品/回归夹具归仓，禁止attachments/第二证据目录。merge摘要折Plan后对账全部实际路径并删自有scope/构建物，仅具名未解决问题按owner/理由/关闭条件持有。禁止worktree链接，清树先fresh D:/autostack/wt-guard.sh；旧specs.json只读，新canonical Spec在merge沉淀。

2026-11-02 / stage: merge / keyed: ag-examples/PLAN-012:r1 / outcome: pass（T-08/T-09完成，T-10清理随后） / delivery_commit: 05f1b498e739eb5f6291f324191b2da94e5cc573（master ff-only，range-diff全等，rebase映射1bb6161→e2812ee/5f80309→9f7ea00/6d96918→392521b/e2dab38→05f1b49） / canonical: docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md在05f1b498在案（70f54248182bb424c41f…），Status已置delivered / landing_smoke: 主检出validate --all PASS 12逻辑项/22入口 / checkpoints: prepared=reviewed基线e2dab38+SD-01候选已在reviewed commit内；landed=ff-only无merge commit；canonical_verified=路径+哈希+交付commit核验；archived=本提交（git mv+status archived，未跟踪docs已入库=PLAN-104满足）；cleaned=随后单独提交 / production_artifacts: 内容仓无后端/发布二进制消费面，validate即landing面——显式观察：无需重建/重启（与011同口径） / next: cleanup（fresh guard×5树+分支+组目录+plan-artifacts/plan-012 scope删除+registry刷新）→cleaned收据→done审计

2026-11-02 / stage: merge / keyed: ag-examples/PLAN-012:r1 / checkpoint: cleaned / fresh guard×5 clean→worktrees+branch+group dir removed→scope plan-artifacts/plan-012 deleted whole→registry refreshed（archived/delivered/zero holds）→主检出master clean（0c1f4e3归档在其上）。最终计数：12逻辑项/22入口不变；node-migrated=PLAN-011口径11+3=14/22（本计划迁出g07×2+g08/3d），variants原始口径实测16/22（g12两子项历史声明差额，两口径并列）；SD-01 canonical=docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md（delivered，05f1b498在案70f5424818…）；无named hold；production artifacts=内容仓validate面已绿，无二进制重建面（显式观察）。合并完成：delivered。

2026-11-02 / stage: goal / plan_id: ag-examples/PLAN-012 / plan_revision: r1 / round: 3 / from: merge | to: done | status: archived(10/10) / outcome: pass / delivery_commit: 05f1b498e739eb5f6291f324191b2da94e5cc573（master ff-only线性） / spec: docs/specs/auto-graphics/gallery-node3d-character-and-cameras.md（delivered，70f5424818…） / archive: docs/plans/archived/012-autographics-gallery-node3d-character-and-cameras.md / cleanup: 全清（guard×5 clean、分支删、组目录删、scope删、registry零hold） / pending_gates: 无（统一回归门以定向并集有据复用闭环于T-08收据；批量回归到期检查：.last-batch-regression.json规则核于goal收据） / done
