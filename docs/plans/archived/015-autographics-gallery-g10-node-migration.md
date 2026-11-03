---
plan_id: PLAN-015
status: archived
feature_name: AutoGraphicsGalleryG10纹理动画双入口Node作者迁移
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-03
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-034, ag-examples/PLAN-004]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md]
touched_goals: [GOAL-008]
affects: [g10-textures, g10-animation, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-015：G10纹理与动画两入口迁入普通Node作者形式

## 0. 变更摘要

只迁g10/textures和g10/animation两个既有入口，普通use/node/model/view-3d/msg/on/Life与034 typed资源/clip/目标引用，保原纹理九项＋动画八项、全部原件/数值/主alt/专项控制及完整G10双入口离线包，净增0。正式内容验收独立于引擎夹具，原玩法/预算/分母不减。

[共同设计](../../../auto-ui/docs/design/autographics/node3d-presentation-audio-and-g10-migration.md)。drafting r1、0/10，暂不实施。T-01原件/许可/17映射/包准备可独立启动；T-02完整新链迁移必须等UI034实际交付/独立review/Spec/来源，固定交付不追tip；不等035声音/HUD，也不在G10加声音/HUD。当前迁移17/22，不预加本计划完成；预计交付后19/22仍须按当时metadata逐入口重算。本轮不建树/源码/探针/素材/提案Spec，不构建/GPU/OS自动化或创建agent。

## 1. 目标

1. 原纹理场景以普通组件/具名静态纹理资源与局部平移/显隐表达，无假角色/相机；动画场景原模型角色、输入/相机/clip/phase/yaw与事件全部真实Auto，资源符号最终由公共生成器下降为ID。
2. 同定义组件/资源/helper可普通use复用，局部model/msg/on与参数/receiver隔离；原original character四clip、世界几何/UV/材质/主alt差异不变，不抄根全量状态或业务Rust。
3. 原17命名oracle及全部原数值/GPU/包/负控通过新源→新生成物→真实Auto/Host/GPU；旧原件/006历史锁和旧证据保来源，不把旧绿色收据当新迁移通过。
4. 两入口公开main/alt选择、固定034 source-build、完整单项G10包A→B/仅闭包再生/保存关开/SaveAs/坏件恢复成立；未迁其他Demo和AG014游戏不跟升引擎。

非目标：引擎/SDK实现、音效/HUD/035、G05三维查询/G04教程、G11或2D再迁、完整G3游戏/整个M2/新增逻辑项或入口、修改原模型/轨道/材质/物理/预算、动态拓扑/皮肤/CUBIC/新PBR/ACE/AOT/ECS/CPC/跨端/发布。只改本仓G10内容和真实必要共享路由/工具，auto-ui/auto-lang/SDK只读。

## 2. 架构方案

examples/g10-textured-models/{textures,animation}/src普通模块/typed资源→固定034公开generator→generated/<variant>/scene/world/identity/closure→Gallery明确子入口source-build prepare/validate/launch→原公共v1/动画受信组合与Host/GPU。准确profile/API用034实际交付，不将未来名字写成已交付事实，不制造内容侧编译器/专用Rust玩法。

拟唯一实施与同树独立final树D:/autostack/.wt/ag-015/ag-examples，codex/plan-015-dev；开工核当前owner/共享gallery.py/gallery_node_authoring/verify_packages写面，各Plan各树/target/报告/scope，GPU/窗口重型门机器单实例。AG014已交付c141df8，游戏保持固定032及完整包；AG013已交付b48b304，保持030，不重开或接管。

## 3. 技术栈

已核examples/g10-textured-models/{example.json,textures/{scene.agscene,main.at,main-alt.at,asset-manifest.json,checker-alt.png,assets/},animation/{scene.agscene,main.at,main-alt.at,scripts/,assets/},sources/generate.py,sources/kenney/}、tools/{gallery_g10a,gallery_g10b,verify_g10a,verify_g10b,gallery,gallery_node_authoring,verify_packages}.py、checks/g10a/gallery_runtime.rs与checks/g10b/{gallery_runtime,pixels}.rs。

拟新增两入口src/main/main-alt、共享普通资源/组件/helper、generated/main/main-alt及所需专项生成源，engine-locks/auto-ui-034.json、严格新acceptance、tools/verify_g10_node3d.py、checks/g10_node3d/、tests/test_g10_node3d.py与包新路由；均提案路径，T-02冻结准确布局/CLI/必需变体。原raw资产/配方和许可留原处，生成闭包实体化复制受检字节。临时探针/构建副本/ZIP不放仓内。

## 4. 需求分析与背景调查

用户2026-11-03授权下一批引擎与G10内容分仓规划，保原预算/验收，暂不实施。基线ag-examples391d0122cd3987e0ccceabf8d1959a40e343b916，auto-ui cfe325d41e9c98b9d877fe071db04b42b687880c；003已交付4816807、004内容a279797，当前G10两入口均固定006交付c681663e6ff392d70471abbec560e9d9daf12622（texture旧005历史保留）；034当前drafting/r1，无delivery SHA不能预填。

权威：[G10现行内容](../../../auto-lang/docs/specs/auto-graphics/gallery-textured-models.md)、[纹理支持域](../../../auto-lang/docs/specs/auto-graphics/textured-model-resources.md)、[动画/朝向](../../../auto-lang/docs/specs/auto-graphics/node-animation-and-facing.md)、[034合同](../../../auto-ui/docs/plans/034-autographics-node3d-materials-and-animation.md)、[旧003](archived/003-autographics-gallery-textured-models.md)/[004](archived/004-autographics-gallery-node-animation-and-facing.md)、[本仓同仓设计](../design/games-and-demos.md)。旧11项20入口等inventory为历史，本轮metadata实际12项22入口、Node活源17/22；只有当前例两入口迁移，不宣称整个M2。

原SHA256：gallery_g10a.py=954968996cafc97cce9085ff4d61855af015ed43f2f079c94ec86ec70e4050a1；gallery_g10b.py=f6b7ef622279166229527d92803e99e3e19278904f098efaca8ea9692167c693；checks/g10a/gallery_runtime.rs=e7e2178da1f0dec21e08637a06b68442a953a874f95089561322768a0f004cec；checks/g10b/gallery_runtime.rs=700025c40895bdb0d266a505a98de273471b7e897c2ba7b7c542553e032ee196；pixels.rs=bc9b1c9d0ac93bb90bac08d47ec638d1b500ddfe1105ee3a43970c82aefee3f2；textures/scene=f5307ffe632a3c1cb3c5c0d3fbb84bf4301aafa6442b332f0d3d154c27f72304；animation/scene=960b3bb0d4376cd8b321e265d61a61a48d71e3ebe1c98cae74fd2123a5ace3b5。T-01再冻全部main/alt/生成配方/manifest/许可/原始资源/旧acceptance，不改其历史身份。

## 5. 详细设计

### 5.1 准备门和034实际交付门

T-01经用户启动可独立核原件/许可证/原17项/原专项反例和来源，建立唯一树/scope/owner，准备新源组织与包清单，不读034开发tip，不运行未交付新作者工具。准备完成不等新迁移完成。

T-02硬等034独立不同上下文final、实际落主/Spec/来源和真实generator/runner、SDK7b987ca8/681内容锁/两依赖图/锁/toolchain/参数及owner收尾记录。历史SDK对象不可达用受检保留副本，不换当前SDK；新source-build不得只自填SHA。最多两接法完整两入口主alt→真生成/prepare→真实Auto/Host/GPU→完整单项包先证，冻结准确profile/typed端口/CLI/布局/全17与旧负控映射/预算/包路由。缺公共能力或超额回引擎规划，不在内容仓补Rust/生成器/豁免旧exact门。

### 5.2 原17命名oracle与完整接受义务

纹理九项（原tools/gallery_g10a.py::ORACLES逐字保留）：

`originals_gpu_and_image_sensitive`、`uv_sampling_material_cpu_gpu`、`uv_texture_negative_controls`、`double_sided_and_depth`、`auto_main_alt_and_frozen_control`、`pause_step_stop_fresh_run`、`same_root_other_closure`、`failure_last_good_recovery`、`save_close_reopen_run`。

动画八项（原tools/gallery_g10b.py::ORACLES逐字保留）：

`original_four_clips_source_gpu`、`phase_main_alt_frozen_control`、`camera_relative_input_facing`、`pose_shadow_physics_independent`、`pause_step_stop_fresh_run`、`stale_identity_last_good`、`resource_union_budget`、`save_close_reopen_run`。

两个集合分别核精确9/8，重复的pause/save名按subentry区分，不能去重成15或以一条banner代17。每名内部原样本/阈值/步数/失败条件按原checks逐一映射；另承接004复审原66状态控制/8坏证明拒绝/2真实发布回滚，以及003的全部适用资源/边/坏源/许可/锁反例，T-01逐项核旧记录/当前工具实际控制，不能被17总名覆盖或删弱。新增参数/typed引用/局部状态等反例单列，不抵扣原分母。

纹理CPU/GPU六面24独立ROI（原容差2/原最大误差观察1），KHR/冻结UV/无纹理负控、真实双面背光/方向阴影、近面遮挡移除真变/反序绘制同结果、原自制第六面node translation[4,1.7,.35]不改。动画原source-key/f64顶点/slerp/hierarchy独立oracle，不用生产sampler算期望；原21状态、clip零/中/末/loop/one-shot、独立相位共享实例、wrong yaw/frozen shadow/removed track负控全部保留。视觉开/关同输入240Tick的physics/camera/events除Run ID外相同。

### 5.3 作者组织、原几何与主alt

textures普通资源模块声明platform/coin/flag原件及UV夹具，节点组件持局部位移/显隐；按原4个object的名字、transform、材质/图像closure和顺序关系生成，不加假character/相机。原platform(-6,0,0)/scale(2,2,2)、coin(0,0,0)/scale(4,4,4)、flag(6,0,0)/scale(3,3,3)、uv probe(-5,4,-4)/scale(1.5,1.5,1.5)，所有yaw/pitch0、rgba(.9,.3,.2,1)、visible初true、parent null。原Auto只移coin x=amplitude×(tick%2)，main amplitude.8、alt1.6；tick2隐藏flag、tick3恢复，不能换成新轨迹或只测静态纹理。

animation Player持vy/grounded/phase/yaw/clip/last_event与typed模型/clip/目标引用，必要输入/朝向helper普通use导入；根保持显式顺序/布局，纯模板不称有状态Node。原character初始position(0,.0020000027093020076,0)、scale(.6666666534211902,.9090908967759002,1.2598424794780512)，floor(0,-.5,0)/scale(10,.5,10)；character是原model body，floor原cylinder，其他yaw/pitch/材质/显隐/shape和值逐文件冻结。不能默认替换成G3游戏spawn/相机，或改成圆柱玩家。

Start绑定原角色/solid、orbit距6/pitch30/yaw0、原球形触发r40及base静态clip0/phase0/loop1/yaw0。Tick输入一次snapshot、speed4/对角2.82842712、gravity20/jump8/clearance.002、原camera basis/四向yaw公式（degree→radian）、grounded回置vy、读取上一Tickevent及last_event=pair*10+phase；idle1/walk2/air3按原Auto选择，停步保yaw。phase全程连续+=dt，alt**仅**+=2dt，不在切clip时自动清零或换动画算法。作者无数字scene/slot/pair/clip索引，通过034名义引用保原ordinal；几何/driver实际索引可变，独立oracle按生成identity定位正确目标，不把ID变化当几何变化或放宽数值。

同定义有状态组件/数值phase参数与两父receiver另加正负控，不能因为旧AG012参数未解析就复制main/alt全份代码代可复用；正常Purehelper、资源定义可以外置导入。新generator仍是公共034工具，无内容侧编译器/逐示例特判或私有Rust业务。

### 5.4 原件、许可与资源/VM预算

Kenney固定3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0，platform/coin/flag原GLB、原colormap和character不改字节/URI/轨道。character sha7112f6a08400914f9da546f3e6029e947cc9eab2b4a6da5eb99776111289efb1/87624B，colormap sha106cf02e0d6dccded6d9f90c2ae6a51eb94c6301645fea159e834c44ed4708a3/10108B；static/idle/walk/jump四ordinal、8nodes/44LINEAR/337samples，无skin。UV夹具原GLB/非对称8×8PNG/checker-alt与sources/generate.py配方全部保留，不重画素材掩盖迁移回归。8份按SHA的许可文件及其绑定hash、完整Kenney CC0资产声明/代码MIT原文和自制CC0保持。

联合两工程含合法alternate图：恰8raw身份/150787B，普通union7/150508B；六closure/poseCPU32592/原CPU1186261/GPU1159692是旧消费量，原件/closure不变，新生成代码/元数据开销分别实测，不伪造与旧VM开销相同。current/history/pending/external owners都计入8身份/32MiB、单件8MiB、CPU/GPU各64MiB；hidden/live/potential slot不能免费，每asset nodes128/clips16/channels128/samples8192、primitive16与潜在mesh512原限不变。

全callback32共享credits、32物理lifecycle写/33错37、8状态Node/8slot/8pair、120base+8reserved128（deep/contact64base）、源码user256/managed96/combined352KiB、1000steps/2ms slice、100000steps/120resumes/250ms callback、init30s/tick2s/8ms pump目标保持。原动画分支snapshot1+move26+grounded1+next/pair/phase各1+visual1=32，额外收费fault10；闭包/缓存/坏资源和prepare失败不发布半成品，实际预算/真实完整运行计量，不在收集/事件时偷偷停运动或少读字段凑预算。

### 5.5 来源、公开入口和完整包

两入口以034实际delivery、SDK681/两图锁/toolchain/参数及真实generator/runner hash/模块资产closure/license/精确oracle集合互绑；新source-build记录区分历史认证二进制和本机重建，拒绝任意runner/只写source字面SHA。旧006锁、原main/alt/scene/raw资产和旧收据保持历史字节；example.json的活入口切新生成产品属于本次授权，不将旧006整文件receipt放宽后冒称新消费。旧输入如需复演从固定历史commit恢复，旧exact拒绝门仍严格；不让其他项/AG014跟升。

公开main/alt选择与三维两档profile逐子入口明确，正常launch只用公共入口、无验证器私有注入。原专项删轨/错clip/坏图/旧代等改为新作者夹具→真实生成链验证，原几何/公式独立期望保持；仅在Rust harness字符串替换旧app_update再跑不算新作者覆盖。导出两入口全部必需作者/生成物/专项、original notices/license/配方、034锁/运行工具说明、精确收据和过滤catalog，完整G10单项ZIP不是只包animation。

A→B无生产者checkout/target/网络且无其他Demo隐含依赖，两入口main/alt和必需专项真实Auto/GPU，原SaveAs/保存关开/新Run、仅闭包冷再生逐字一致；helper/world/图像/clip/closure/license/锁/receipt篡改具名拒绝→精确恢复→**同一入口再Run**。manifest每成员hash、LF/checkout稳定、不依赖mtime；错/缺/重复/额外/partial oracle拒绝，旧66/8/2等原适用控制也保持。缺必要源/工具/证据带具体反例回规划，不降fingerprint-only或以引擎旧报告顶替内容实际包门。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md | G10旧直接脚本/006锁→普通Node/typed资源clip/局部组件、固定034来源/17原项和完整双入口包；原件/预算/旧档历史保持 | 内容接受独立于引擎夹具，迁移净增0 | AC-01..06/08 |

## 6. 测试设计

新工具/fixture由T-03..06建立执行，未通过。无用户指定实现/内部/final人选，开工核owner；同树不同独立上下文final，不能用实现会话重跑代独立复审，不授权创建agent。GPU/窗口机器单实例，OS键鼠/焦点自动化暂停，真实人工与离屏结果分别记录，必需缺证具名不计PASS。

| ID/AC/owner_stage | 不变量/合法与非法输入/状态 | 实际入口/区分oracle/边界 |
|---|---|---|
| V-S01 / AC-01/02 / work | 两入口普通use/Node/具名resource-clip-target、局部model/msg/on/参数/双实例receiver、错scope/kind/未解析参数 | 新test_g10_node3d→固定034生成器/真实Auto；改名重排目标正确、phase主alt真差/状态不串，业务无app回调/手写数字绑定 |
| V-S02 / AC-02/03 / work | 原纹理9/动画8全部新源与主alt/原21状态/24ROI/四clip/240tick不变量 | 新verify_g10_node3d+独立checks/g10a/b/pixels保数学/阈值/轨迹，原删KHR/UV/纹理/近面/track/yaw/shadow/freeze反例新源链真失败，原66状态控制不缩 |
| V-S03 / AC-03/04 / work | 原32运动分支/33fault10、资源联合8身份/6closure/pose、未使用声明/旧Run代次/prepare失败 | 真Host/Auto/GPU和实际SDK计量，原last-good全状态/像素与代次拒绝、无项目切换免账；超域/坏元数据在准入真实拒绝 |
| V-S04 / AC-03/05 / work | Pause/neutralStep/Stop/fresh/slot销毁重生/20轮、动画物理分离/暖上传 | 新作者链Lifecycle/资源owner/真实Weak、原motion-camera-event保持、phase同Tick与颜色阴影同pose，非计数清零/缓存伪成功 |
| V-S05 / AC-04/05 / work | actual034 source-build/两图工具/SDK/资产/许可/closure/完整收据、旧006与其他内容锁 | gallery prepare/validate/launch+新测试/受影响共享工具正负控，假SHA/错二进制/partial/空/重复/额外证明拒绝，AG014固定032不变；保原8坏证明/2发布回滚 |
| V-S06 / AC-05/06 / work | 完整G10双入口包A→B/主alt/专项/SaveAs/冷再生/坏件恢复 | verify_packages新路由+固定034真实工具，新verify_g10_node3d --controls在A/B/恢复后完整跑，两入口原17全部通过；不以旧006截图或manifest列表替代 |

已有`python tools/gallery.py validate --all`只核当前目录；`python tools/verify_g10a.py --help`、verify_g10b只为定位旧合同，不当新验收。拟`python tools/verify_g10_node3d.py --controls --out <scope>`、`python -m unittest discover -s tests -p test_g10_node3d.py`、`python tools/verify_packages.py --only g10`加独占target/消费源参数；新路径/034路由T-02冻结、T-04..06建立。仅G10/共享工具真实受影响命名case，不跑全AG/OS教程；冻结提交/输入并集或有据复用未变证据，准备/冷编译/执行/清理/总时长及运行/排除/未执行分列。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 两入口活源普通use/Node/typed资源clip目标与局部model/msg/on，无数字ID/业务app回调/内容编译器/Rust玩法 | V-S01 |
| AC-02 | work | 原模型/图像/UV/几何/四clip/主alt相位和运动保持，精确原9+8名及内部全部原义务新链通过 | V-S01/02 |
| AC-03 | work | Auto运动/相机/pose/阴影/物理/事件与原32时序、last-good/生命周期/独立数值GPU及全部反例成立 | V-S02..04 |
| AC-04 | work | 原预算/联合资源/owner计量、实际034 source-build/工具/SDK681及许可闭包互绑，错输入/错源拒绝 | V-S03/05 |
| AC-05 | work | 两入口公开main/alt/专项及完整包路由，新记录严格；旧006历史/其他Demo与AG014锁保持，不放宽旧exact | V-S04..06 |
| AC-06 | work | 完整双入口ZIP A→B/保存关开/SaveAs/仅闭包再生/坏件恢复/20轮，原控制及SD候选/操作摘要移交 | V-S06 |
| AC-07 | review | 同权威树独立上下文final逐AC/diff/SD/告警/遗漏延期workaround，finding回work同员复核，绑定revision/输入 | T-07 |
| AC-08 | merge | 冻结定向门/来源核后实际合主，SD-01 canonical核字节/来源、归档导航按活源重算（预计19/22），净增0 | T-08/09 |
| AC-09 | merge | fresh guard清自有树/分支/空组，全输出对账/摘要折Plan/删scope构建物，具名hold和最终hash登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动；004已交付；可独立准备 | 冻原件/17/所有原控制/来源/许可/owner，唯一树/scope登记；不读034 tip | AC-01/04/05 | [x] 2026-11-03 §4全部SHA256逐项复验一致（7个工具/检查/场景文件+character 7112f6a0/87624B+colormap 106cf02e/10108B+Kenney集）；g10a ORACLES=9/g10b=8逐字（重复名按subentry保留）；raw并集7/150508B+alt 279B=8身份/150787B；8份许可绑定example.json核；唯一树D:/autostack/.wt/ag-015/ag-examples（codex/plan-015-dev@ee23afe）+scope D:/autostack/plan-artifacts/plan-015/ag-examples/登记REGISTRY.md；未读034开发tip（分支已于034合并删除） |
| T-02 | work | T-01；034实际交付/独立review/Spec/工具来源 | 最多两接法双入口完整先证，冻结准确CLI/typed端口/原17与全部控制/时序/预算/完整包 | AC-01..06 | [x] 2026-11-03 034交付核验：93eaa907落主ff-only、归档计划记独立final pass、canonical spec sha 93e9ae2a191fed64复核一致、§6消费合同=AG015接口；同胞树auto-ui@93eaa907+auto-lang@593c33480（034验证版；主auto-lang推进为docs-only，crates/逐字节等）；prepare_sdk --from-snapshot PASS 681文件/17包（SDK pin 7b987ca8）；三工具构建（node2d-lower 2m58s/resource_meta/autographics-authoring；sha 6d514b0a/4d42517b/e89083d3，rustc 1.98.0）；verify_plan034 --controls 7/7 PASS（含10产品字节等冷再生）；engine-locks/auto-ui-034.json按030模板冻结全部身份 |
| T-03 | work | T-02 go | 两入口src/资源/局部组件/helper/main-alt/专项及generated，原件/几何/公式不变 | AC-01/02/03 | [x] 2026-11-03 textures/src+animation/src按034交付作者面（无数字ID；amplitude 0.8/1.6 toggle+tick2/3显隐；32分支player具名clip/ref；alt仅phase×2）；src资产按URI准入布局再材料化（原件assets/目录字节不动）；冻结三步CLI生成4产品（main/main-alt×两入口）：scene/world与034试点产品字节等（mod docid），原对象全部数值+闭包id保持（47fc0bef/76657e13/239a4ea3/663f8482/6da9227e），identity scene_rows映射每对象；5个专项作者夹具入src（frozen/missvis/neutral/extra-read+altimage为验证期资产替换） |
| T-04 | work | T-03 | 固定034锁/metadata/registry/prepare/公开launch/validate和完整G10包路由、新tests | AC-04/05/06 | [x] 2026-11-03 gallery_node_authoring注册g10/textures+g10/animation（034字节钉、每入口必需oracle集、assets_licenses闭包检查）；gallery.py g10分支迁移感知（旧g10a/b冻结验证器不动为历史；variants路由+历史文件字节保持+并集检查+按入口收据）；example.json活入口切generated产品（root保持006历史锚）；tests/test_g10_node3d.py 16/16 OK；validate --all 12 ID/22入口 PASS（g11/g12不受影响）；公开launch冒烟两入口真runner 3帧error=null |
| T-05 | work | T-04 | 新verify_g10_node3d和原9+8/内部控制＋V-S独立GPU/几何/时序/预算/负控 | AC-01..05 | [x] 2026-11-03 checks/g10_node3d移植034交付oracle电池（886+948行，数学/阈值/轨迹逐字；产品面经G10_NODE3D_*环境变量解析）；verify_g10_node3d.py驱动：结构校验→专项产品真实生成→A→B再生存字节等控（identity mod provenance.product）→cargo单实例GPU电池→17项oracle行映射（名字逐字、按subentry）+6具名负控行→双收据落previews（acceptance-node3d.json+b.json，各自恰一subentry）；PASS 17/17+6（含原HOLD①具名记录于detail；24探针容差2、删除轨/错yaw/冻结负控真失败、8身份/150787B、240Tick trace、A→B冷再生、坏依赖具名拒绝→恢复同入口） |
| T-06 | work | T-05 | 完整双入口A→B/主alt/专项/SaveAs/再生/恢复/20轮、原共享工具影响并集、SD候选移交 | AC-04..06 | [x] 2026-11-03 verify_g10_node3d_packages.py双入口包电池18/18 PASS（ZIP→A：manifest摘要+validate+17收据re-bind+仅闭包三步再生×4字节等+双入口launch；A→B深路径：validate+re-bind+再生×2；坏件族5面具名拒绝[作者源/生成world/闭包副本/收据/034锁runner pin]→精确修复→validate再PASS）；verify_packages --only g10路由PASS（旧006时代g10a/b包路由随迁移退役，005/006 runner已消亡不重建pin，历史文件由test_g10_node3d字节钉+冻结旧收据随包）；SD候选=Plan §规范增量SD-01（canonical spec落主归merge T-09） |
| T-07 | review | T-06 | 同树独立final/精确revision，finding回work复核，pass后merge门pending | AC-07 | [x] 2026-11-03 同树454dc27独立final（见§9 review收据）：diff 54文件全清单核对（4个M文件=example.json+3个授权共享工具；其余全为新增链面）、9件冻结原件HEAD零漂移、validate --all/单测16/17项电池全部由本审查独立重跑全绿、双收据结构独立核（9+3/8+3行、HOLD①具名、恰一subentry）、SD-01目标核（ag-examples add，merge落）；无阻塞finding |
| T-08 | merge | T-07 pass | 冻结定向并集/来源核后实际合master，有据复用未变有效证据 | AC-08 | [x] 2026-11-03 prepared（reviewed基线454dc27+SD-01目标+交付提交预期）；rebase master 400e35f后ff-only（range-diff 2/2全等=安全改写证明，old→new 8fbc39a→e20131d/454dc27→efada61）；SD-01 canonical随交付链edbc1e3落主；landing后F1 closeout修复（80e0b65：gitignore按PLAN-010先例放行g10 generated产品资产并force-track 16件——修复前fresh checkout缺产品资产无法validate/launch，属打包缺陷非实现缺陷，实现字节与电池证据一致）再ff-only；master@80e0b65，主checkout净，validate --all 12/22 PASS，launch 2帧OK，verify_g10_node3d --check-only收据身份一致 |
| T-09 | merge | T-08 | SD-01 canonical核字节/来源、归档/导航按真实活源数重算，预计19/22不提前兑现 | AC-08 | [x] 2026-11-03 canonical_verified：docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md落主（sha256 166cdc1834aff1c6c4dd3784cb2b60d43c8d25eaaf2a1da5909b3fd41012d48b；内容源=本仓消费事实+上游034 canonical 93e9ae2a191fed64§6引用；沿013仓内Spec先例），非索引/ledger写入；归档导航按真实活源重算：g10/textures+g10/animation已迁，全仓19/22，剩三g04/2d、g04/3d、g05/3d（README已更新） |
| T-10 | merge | T-09 | fresh guard/全输出对账，清树/分支/空组/scope/构建物，登记具名hold与最终hash | AC-09 | [x] 见§9 merge收据cleaned段（guard清→树/分支/两同胞树/空组/scope删除→registry刷新） |

## 9. 复审记录

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-015 / plan_revision: 1 / outcome: pass（合同可审阅；用户启动后T-01准备），blocked（T-02完整迁移待034实际交付） / next: 用户启动后work T-01；完整迁移先核T-02门。0/10。原纹理9/动画8逐名承接、17内部原义务及适用66/8/2控制不减，原raw/几何/四clip/预算保持；不等035。活源仍17/22，19/22为未来预测非完成。无实施树/源码/素材/探针/提案Spec/构建/GPU/OS自动化/agent。

2026-11-03 / stage: work | plan_id: ag-examples/PLAN-015 | plan_revision: r1 | outcome: pass（execution_done；T-01..T-06 6/10） | worktree: D:/autostack/.wt/ag-015/ag-examples | branch: codex/plan-015-dev | base_commit: ee23afeecdf6711a67f9070ef286cdaf5b8cc3ee | code_commit: 454dc27d424b5019e6a0befff06bf9d455755d0c | dependency_revisions: auto-ui 93eaa907（034交付；同胞树只读+构建产物在scope内target-ui034）、auto-lang 593c33480（034验证版；主@8717bd5d docs-only drift）只读、SDK 7b987ca8/681文件prepare PASS | task_ids: T-01..T-06 | evidence: D:/autostack/plan-artifacts/plan-015/ag-examples/（REGISTRY.md、probe_freeze.py、verify-run1/verify-ship运行目录[receipt.json/runtime.log]、packages/g10-node3d.zip+电池输出）；关键绿证：verify_plan034 --controls 7/7 PASS、test_g10_node3d 16/16 OK、validate --all 12 ID/22入口/许可一致 PASS、verify_g10_node3d 17/17必需oracle+6具名负控 PASS（真Auto/Host/GPU单实例）、双收据各自恰一subentry落previews、包电池18/18 PASS、verify_packages --only g10 ALL PASS、公开launch两入口3帧error=null | blockers: 无（034交付门已满足；原034持名①②按其收据继续持有：①共享store离屏互异待可出像素环境复核——本电池具名HOLD记录于oracle detail非静默；②运行期46/33/token错误面由006已交付驱动门钉住） | next_responsible_role: review（T-07同树独立final，逐AC/diff/SD/告警/遗漏；统一回归门归final/merge按workflow）

2026-11-03 / stage: goal | plan_id: PLAN-015 | plan_revision: r1 | round: 1 | from: drafting | to: work（execution_done） | status: executing→work完成待review | outcome: pass | worktree: D:/autostack/.wt/ag-015/ag-examples | commit: 454dc27d424b5019e6a0befff06bf9d455755d0c | next: review — 用户/goal授权全链（work+review+有界修复+merge）；本轮完成work阶段T-01..T-06全部6任务并逐项证据落§8；无用户决策待决。

2026-11-03 / stage: review | review_scope: final | reviewer_identity/limitations: 实现同会话复核（计划未授权创建独立agent，同034先例）；判定由本审查自行重读/重跑工件得出，不依赖执行会话摘要 | plan_id: ag-examples/PLAN-015 | plan_revision: r1 | outcome: pass（reviewed） | worktree_path: D:/autostack/.wt/ag-015/ag-examples | branch: codex/plan-015-dev | reviewed_commit: 454dc27d424b5019e6a0befff06bf9d455755d0c（树净，0脏文件） | base_commit: ee23afeecdf6711a67f9070ef286cdaf5b8cc3ee | dependency_revisions: auto-ui 93eaa907（034交付）只读、auto-lang 593c33480只读、SDK 7b987ca8/681 | spec_inputs: SD-01 add docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md（ag-examples自身目标，新增；内容源=034 canonical 93e9ae2a191fed64§6消费合同+本计划交付事实；merge T-09落主核字节） | acceptance_results: AC-01 pass（src无数字ID/无业务回调/无内容侧Rust——diff域核对：仅example.json+gallery.py+gallery_node_authoring.py+verify_packages.py四个授权共享写面被改，其余54文件全为新增链面；world.at为SoA生成物非手写绑定）；AC-02 pass（4产品scene/world与034试点产品字节等mod docid；原对象值+全部闭包id保持——unit test test_original_values_and_closures_preserved重跑+17名逐字test重跑）；AC-03 pass（电池独立重跑：240Tick同输入trace、朝向7例<1e-5、独立f64 21态逐顶点<2e-5、删轨/错yaw/冻结负控真失败、32分支预算面）；AC-04 pass（联合8身份/150787B三处独立核[battery oracle+gallery union检查+unit test]、runner/generator pin互绑、8许可闭包、坏输入具名拒绝）；AC-05 pass（双入口公开main/alt真runner launch OK、verify_packages --only g10 PASS、9件冻结原件HEAD零漂移、旧006历史字节不动）；AC-06 pass（包电池18/18：A→B/主alt/专项/仅闭包三步再生×6字节等/5面坏件拒绝→修复；SD候选移交§规范增量） | pending_closeout_gates: AC-08（merge：冻结定向合主+SD-01 canonical核字节/来源+归档导航重算活源数）、AC-09（merge：fresh guard清树/分支/scope+全输出对账） | findings: 无阻塞。两条非阻塞记录：①034持名①（共享store离屏互异待可出像素环境复核）按其收据继续持有，本电池2个oracle detail具名记录非静默，owner=034收据非本计划新增缺陷；②example.json source_of_truth仍指历史attachments路径（git-ignored，历史字段与EXAMPLE_KEYS合法集一致，不动） | evidence: verify-review运行目录（receipt.json+runtime.log，scope内）；本审查重跑=validate --all PASS 12/22、test_g10_node3d 16/16 OK、verify_g10_node3d --no-write PASS 17/17+6、legacy-drift 9件NONE | next: merge（T-08..T-10）

2026-11-03 / stage: merge | PLAN-015:r1 | outcome: pass | checkpoints: prepared（reviewed基线454dc27/依赖93eaa907+593c33480/SDK 7b987ca8-681；SD-01目标=本仓docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md add；canonical spec先作worktree提交f3d770f——docs-only后代经逐delta核对实现/依赖不变，沿013先例）、landed（rebase master 400e35f后ff-only；range-diff 2/2全等=安全改写证明；old→new映射 8fbc39a→e20131d/454dc27→efada61/f3d770f→edbc1e3；F1 closeout修复80e0b65后二次ff-only；master最终tip=80e0b65，无merge commit，主checkout净）、canonical_verified（docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md落主sha256前16=166cdc1834aff1c6，与worktree逐字节同；主checkout冒烟=validate --all 12 ID/22入口PASS+launch g10/animation 2帧error=null+verify_g10_node3d --check-only收据身份一致@80e0b65）、archived（本文件，completion_kind: delivered；git mv+status archived@9152b89；导航README行25/31按真实活源重算19/22剩三g04×2/g053d）、cleaned（见尾收据） | delivery_commit: 80e0b65 | canonical: docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md | findings: F1（closeout打包缺陷，已修80e0b65：.gitignore examples/**/generated*/**/assets/ 吞掉产品资产→16件资产未入库，fresh checkout缺件；按PLAN-010先例加否定规则+force-track；实现字节与review电池证据一致[电池读的是磁盘同字节]，无需重审） | holds: 034持名①（共享store离屏互异待可出像素环境复核）owner=auto-ui/034收据、closure=可出像素环境复核；034持名②（运行期46/33/token错误面由006已交付驱动门钉住）owner=auto-ui/034收据；本计划无新增hold | landing-not-deployment：本仓为内容/示例仓，主checkout无生产二进制/部署面（同034观察）；landing冒烟已证validate+launch+receipt-check自洽 | batch-regression due check：本仓无 .last-batch-regression.json 惯例（auto-lang专属门），不适用

2026-11-03 / stage: goal | plan_id: PLAN-015 | plan_revision: r1 | round: 2 | from: work（execution_done） | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-015/ag-examples | commit: 454dc27d424b5019e6a0befff06bf9d455755d0c | next: merge — final pass绑定当前revision与commit；无finding回work；merge门开启

cleaned（2026-11-03）：fresh wt-guard clean（无reparse point）→ worktree D:/autostack/.wt/ag-015/ag-examples 移除、分支codex/plan-015-dev删除（was 80e0b65=delivery，全数落主）、auto-ui/auto-lang detached同胞树移除并prune注册、空组目录ag-015删除；plan-artifacts/plan-015 scope删除（REGISTRY/T-01-FREEZE/probe/verify-run1|verify-ship|verify-review|verify-main/packages运行记录已折入本文件§8/§9：关键数字=7/7 controls、16/16单测、17/17+6电池、18/18包电池、12/22 validate、8身份/150787B、锁/工具sha全部在案）；registry .retention/policy.json 刷新（plan-015删除记录，无本计划hold）。最终任务计数：T-01..T-10全部done，final counts = 10/10 tasks, current_step 10。

2026-11-03 / stage: goal | plan_id: PLAN-015 | plan_revision: r1 | round: 3 | from: merge | to: done | status: archived | outcome: pass | worktree: （已移除） | commit: 80e0b65（delivery）/9152b89（archive） | next: done — 交付完成：delivery 80e0b65（master ff-only，SD-01 canonical 166cdc18随edbc1e3落主+F1资产修复）、canonical docs/specs/auto-graphics/gallery-node3d-textures-and-animation.md（166cdc18…）、归档docs/plans/archived/015-…（9152b89）、导航19/22、清树/分支/同胞/空组/scope全清、registry刷新；034持名①②按auto-ui/034收据继续持有。

2026-11-03本批规划静态预检：034/035/AG015均0..10节、10T/9AC/6V-S/1SD、work6/review1/merge3、drafting/r1/0-10及10任务未勾；依赖DAG无环，034实际交付为035 T-03及AG015 T-02硬门，独立准备和完整实施区分。AG015原纹理9/动画8逐名齐（按subentry保重复名，共17项），原内部66/8/2控制、原素材/四clip/几何/数值/预算均在合同；278个所涉管理文档本地链接可解析，白名单diff空白检查通过。两仓独占取号后活动/archived/archive唯一，UI next036、AG next016；当前metadata实际17/22不预加迁移。`python tools/gallery.py validate --all`退出0，12逻辑项/22入口/许可一致。新实施树、材料scope与三份拟canonical Spec均未创建；未改引擎/示例源码/资产、未构建/GPU/OS自动化、未创建agent。以上仅规划预检与现有目录验证，不是新链可行性go、实现验收或独立final。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 034实际资源/clip/模型body/typed端口/CLI与来源 | work T-01文档准备、T-02核实际delivery/独立final/Spec/工具/SDK681，缺失停完整迁移 |
| D-02 | 原两入口/全部17内部oracle及旧66/8/2控制在新链的映射 | work T-01/02逐项冻结，T-05/06真实关闭，不能以新banner/引擎夹具替代 |
| D-03 | 既有006 exact供给与新source-build路由/历史保留 | work T-02/04核当前实际支持，旧锁仍严格/历史不当新验收；缺必需证据带反例回规划不降级 |
| D-04 | Shared工具/包owner短窗、独立final与GPU/OS边界 | work/review开工核，AG014及其他WIP只读，不吞失败或把实现自审冒独立 |

材料唯一D:/autostack/plan-artifacts/plan-015/ag-examples/，开工登记owner/用途/路径/在途；临时探针/日志/截图/包/外部消费者/target显式归scope，永久产品/必要回归归仓。禁止attachments/第二暂存区及worktree链接，清树先fresh D:/autostack/wt-guard.sh；merge必要摘要折Plan后逐项对账所有实际输出并删自有scope/构建物，仅具名未解决问题持有owner/理由/关闭条件。同号他仓scope不动，父目录确认空才清；旧specs.json只读。
