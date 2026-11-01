---
plan_id: PLAN-010
status: drafting
feature_name: AutoGraphics Gallery G09精灵与角色帧动画新Node作者迁移
author: [Codex]
created_at: 2026-11-01
updated_at: 2026-11-01
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-022, ag-examples/PLAN-008]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md]
touched_goals: [GOAL-008]
affects: [g09-atlas, g09-character, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-010：G09两入口迁入Node精灵与帧动画作者形式

## 0. 变更摘要

固定消费[UI022](../../../auto-ui/docs/plans/022-autographics-node2d-sprites-and-frame-animation.md)实际交付，将g09/atlas、g09/character及各main/alt改为普通use、node/model/view-2d/on/Life.Tick、具名图像/帧资源与typed渲染引用；帧/姿态来自Node自己的Auto状态。

保原两张PNG/许可/配方、主alt区别、真实走跳/相机/全部18项原验收和单项离线包，净增0。drafting r1、0/10，仅规划，不建树/生成源码或素材/构建/GPU/agent；见[分仓设计](../../../auto-ui/docs/design/autographics/node-audio-hud-and-gallery-followups.md)。

## 1. 目标

1. 精灵/角色组件的phase/facing/pose/vy/grounded和事件局部内聚，多文件普通use复用资源/组件/helper，作者不写资源ID/slot序号或app回调。
2. 原PNG采样/透明/半alpha/flip/帧选择、碰撞与camera、主alt同运动不同cadence在真实新源链逐项保持。
3. 原9＋9=18个oracle逐字承接、typed对象销毁重生/旧代和实际GPU负控保留，不降为图片存在/日志检查。
4. 明确新旧锁/来源模式，公开启动两入口全main/alt、完整单包A→B/保存重开/冷再生/损坏恢复，现有21入口分母不变。

非目标：精灵/PNG decoder/语法引擎实现、G05/G12/3D/纹理模型迁移、多角色/动态Node子树/新物理、重绘或重新生成素材、宿主墙钟/自动动画器/Life.Frame、生产UI/ACE/AOT/ECS/发布、抬预算或删验收。

## 2. 架构方案

普通Auto组件与具名Image/帧表→固定022公共准备/020共享组件表示→原sprites2d生成项目/Auto/closure/角色映射→Gallery严格注册与公开CLI/Host/GPU。业务运动/输入/姿态/帧节奏均由真实Auto；检查器独立PNG/UV/linear alpha计算expected，不调用被测帧选择代码。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-010/ag-examples、codex/plan-010-dev；固定引擎/SDK只读、target/report独有，主检出只簿记。禁止链接，清理先fresh guard。009/006不是功能前置，共享工具接线按owner短窗顺序合入。

## 3. 技术栈

现有examples/g09-sprites-and-frames/{atlas,character}/{main,main-alt}.at、scene/assets/asset-manifest、source/配方与root许可；checks/g09/gallery_runtime.rs、tools/verify_g09.py、verify_packages.py的G09路由；008已交付gallery_node_authoring.py/prepare/来源/包机制。

拟新增两项目src/组件/资源/主alt声明入口、generated/<variant>/、checks/node2d_sprites/gallery_runtime.rs、tools/verify_node2d_sprites.py、tests/test_node_sprites.py与固定022锁/新acceptance。准确目录/CLI/typed端口T-02按022实际Spec冻结，本轮不创建项目文件。

## 4. 需求分析与背景调查

用户2026-11-01要求建立下一轮迁移计划，前文指定G05/2d与G09两入口；暂不实施。原AG002已交付的是旧sprites2d内容，本计划仅其作者形式迁移，不重开002。022依赖020实际交付，010再依赖022；不追开发tip、不等待009/006，也不把本计划加入AG008前置。

基线ag-examples d88243c（008 delivery8a01a34/cleanup c9c672c），12逻辑项/21入口、迁移6/21；auto-ui695ce0b，022为草案。权威：[022合同](../../../auto-ui/docs/plans/022-autographics-node2d-sprites-and-frame-animation.md)、本仓[008消费](../specs/auto-graphics/gallery-node2d-basics.md)、旧[图像资源](../../../auto-lang/docs/specs/auto-graphics/sprites-and-image-resources.md)/[G09消费](../../../auto-lang/docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md)与实际G09源/README/checks。

原PNG：atlas SHA95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1，96×32/258B raw/12288B decoded，三32×32帧；character SHA8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df，160×32/735B raw/20480B decoded，五32×32帧。原CC0许可SHA分别203e1a7fe8bdc911f2cf316ed15524f29609c9aea1570485ff2cecd504e01fdb、18f4ad513a717b421bee861681fc6c5d2468bc715a9fda1a7b82b2169e766596。

原atlas/main.at SHA2b89445204b88dd115cbf019564e72609223027ad05343775e7be8686891d9b5；character/main.at SHAc051989bfaf353ec870a2e7c92d173103988a2741a60c3fbdb7179c5c26adf06；checks/g09/gallery_runtime.rs SHA9d7ce60243e3b373f689c458a1f08bd0c5229b5ba55aaf76f908a2e89a3bd7a8。metadata当前无Gallery main-alt选择，原README走公开runner override；迁移后补显式Gallery变体，不虚称旧元数据已有。

## 5. 详细设计

### 5.1 硬门与先证

T-01核022独立final pass/冻结门/master实际delivery/Spec/清理及020共享组件、SDK7b987ca8/681内容锁、依赖锁/实际工具/runner，核009/006 owner。SDK历史对象缺失只用受检固定副本，不升级。

T-02最多两种022支持接法，先证明atlas main/alt→实际frame/flip/透明/半alpha，Player局部规则→五pose/走跳/camera，以及typed slot重生/旧代。冻结§9：公共CLI/profile/资源/局部model顺序、18项→新源观察映射、全Tick费用/独立GPU oracle与完整包；缺能力回022/规划，不在内容仓补编译器或Rust动画。

### 5.2 作者组织与逐值保真

- 两入口main/alt由正常声明模块/参数共享组件，不复制整份model回根；普通use共享Image/帧表/物理helper。frame/flip绑到本Node局部状态，由022合并到原一次写；附到已有character/shape叶子，不额外碰撞主体。具名资源/帧/typed渲染instance取代作者整数ID；generated JSON/Auto只读再生，旧scene/script/acceptance逐字节保留为历史。
- 原几何/颜色/PNG/rect/图层/alpha次序、underlay和相机原值固定；原nearest/clamp/sRGB/linear alpha，flip只U镜像、不翻碰撞盒，不重新压缩PNG。Image/帧命名可读但编译器映射，不允许改帧坐标凑测试绿。
- 保原held Right后Left赋值，所以两键同按flip由Left最终决定；axis=0不等于未按键/idle。每个held只按原次数采，不能axis之后重复held导致额外33再免费化。
- Atlas主phase0..5取三帧，alt只改cadence；Character保Jump/held→用当步vy算dx/dy→move/真实grounded→以该步vy/grounded选pose/phase→sprite写→grounded清vy或gravity9×dt。jump5/speed2；主run0/1、alt0..2，完全相同输入的运动必须一致，只帧节奏不同。
- Life.Tick为固定逻辑时钟，无Life.Frame/宿主时间；view绑定不能在vy更新后重选空中pose。Player owns vy/grounded/facing/phase/pose，根不是代执行容器；可追加两个同定义表现组件隔离测试，但不改变主例一个物理角色玩法。
- 原slot销毁重生/旧代测试本来是注入真实Auto服务的专项夹具，不是主业务动态Node树。用022 typed模板/instance端口的新Node夹具重现同义观察；不能保留仅旧ag_*注入而声称新作者链通过，或以“非目标动态树”删两项。

### 5.3 原18项清单（逐字承接）

| ID | 原oracle名 | 新链关闭条件 |
|---|---|---|
| A01 | atlas_main_frame_flip_left_right | 新Auto帧/左右flip与不对称像素相符 |
| A02 | atlas_transparent_underlay_layer_order | 透明边下真实underlay/图层顺序 |
| A03 | atlas_half_alpha_cpu_gpu_composite | 独立linear-space alpha与GPU半透明像素 |
| A04 | atlas_alt_cadence_same_tick | 相同tick main/alt原节奏差别 |
| A05 | atlas_flip_negative_control | 实际固定flip错误输入被oracle拒绝 |
| A06 | atlas_destroy_respawn_default_sprite | typed实例真销毁重生、模板默认frame/flip恢复 |
| A07 | atlas_stale_handle_rejected | 旧Run/slot/generation写真实拒绝，不改新实例 |
| A08 | atlas_pause_step_stop_fresh_run | 中性Step/Stop/default/fresh/保存关开语义 |
| A09 | atlas_alpha_negative_control | 实际坏alpha输入被像素oracle拒绝 |
| C01 | character_idle_run_left_right | 真实输入/grounded与idle/run/facing对应 |
| C02 | character_jump_fall_land | jump/fall/land五pose选择与原vy时序 |
| C03 | character_pose_gpu_pixels | 新鲜GPU ROI与独立PNG/frame/UV对应 |
| C04 | character_reused_capture_negative_control | 旧capture不能冒充当前pose |
| C05 | character_collision_and_camera | 原碰撞/支撑/相机同tick投影保持 |
| C06 | character_pause_step_stop_fresh_run | 真实生命周期/重开恢复、无旧局状态 |
| C07 | character_main_alt_same_motion | 相同输入运动相同而cadence不同 |
| C08 | character_wrong_air_run_negative_control | 空中错误run pose实际被拒 |
| C09 | character_budget_32_pass_33_refused | 原32/33边界保留且完整业务成本另实测 |

每项必须消费新作者生成源/真实Host与对应对象，不能让一条自报success代表九项。负控必须实际变异并走判定器返回失败；原变异拒绝作为具名正通过，新增同类型状态隔离/资源/来源负控另列，不抵扣18项。

### 5.4 原额、资源/来源与单包

原sprites2d世界共享32/callback、每frame写1、最多32写不变；atlas候选held2+move26+grounded1+frame1=30，character另pressed1=31。全部handler/呈现绑定/typed转换都需计量，初始化/alt/每pose/slot分支T-02实测，不能拿草算或边界循环代完整业务通过。原VM/CPU/时限/源码/managed/128节点/8slot与8ms目标分别记录，无一Node一配额。

旧PNG支持域/准入完整沿022：静态8bit RGB/RGBA/noninterlace，1..2048边、raw≤8MiB/decodedRGBA≤16MiB，APNG/palette/gray/16bit/溢出/截断/错header拒绝。8资源身份/32MiB raw、CPU/GPU各64MiB、8sprite绑定与8文件32MiB、候选预留/历史/外部owner共享原账，warm不重传、不为两个实例复制纹理。内容复用受检服务，不自建decoder或相信manifest自报尺寸。

两入口各显式main/main-alt公开变体和固定022 source-build锁，继承020/022实际module/resource/license/roles closure、generator/runner/依赖锁/toolchain/报告绑定，错误profile/旧runner/缺资源/partial/duplicate/stale oracle拒绝；旧004/008身份修复锁、002历史收据不修改。其它10逻辑项不跟升，迁移净增0。

单完整G09 ZIP包含两个入口全部src/主alt/生成scene+Auto+完整资源closure、原两PNG/asset-manifest/配方/CC0、固定新/历史锁/必要工具/新acceptance/过滤catalog/逐文件manifest。A→B两入口四变体实际新Auto/GPU/碰撞/相机/18项、保存关开新Run和仅闭包冷再生；PNG/frame/license/helper/lock/record篡改拒绝→精确恢复同入口再真Run。B不借生产者源/target/网络，不自动fallback。

当前迁移6/21，只有本计划实际交付才新增两个已迁入口（届时按其它实际交付重算）；main/alt、slot专项夹具不另算必需入口。006/009可独立准备，gallery.py/registry/package共享接线按owner短窗顺序落地，不共用target/报告。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md | 旧G09脚本→固定022的局部Node/具名帧/四变体/原18项/来源与完整包，保002历史 | 本仓沉淀新作者内容消费 | AC-01..06 |

## 6. 测试设计

拟tools/verify_node2d_sprites.py --engine-root <fixed022> --generator <tool> --runner <exe> --build-record <record> --examples-root <A/B> --out <scope> --controls/--check-only，checks/node2d_sprites/gallery_runtime.rs、tests/test_node_sprites.py及受影响共享tests，verify_packages --only g09显式新路由。T-02冻结准确命令/非零case/超时，当前未运行。真实图像expected由原PNG独立解码/UV/flip/linear alpha算式产生，不复制被测姿态公式或只比capture hash不同。

| V/S | AC / owner_stage / T | 输入→真实路径/范围 | 区分oracle/关闭条件 |
|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/02/04 | 固定022/普通use/typed图像帧/主alt→准备/来源/公开launch | 正确PNG/资源/模式接受，缺模块/错帧/坏许可/旧runner/empty partial重复oracle拒绝 |
| V-02/S-02 | AC-03 work T-03/05 | atlas原输入/两个cadence/透明与半alpha→真实Auto/Host/GPU | A01..05/09逐项独立像素判定，实际flip/alpha负控可区分 |
| V-03/S-03 | AC-03 work T-03/05 | character原全pose/左右同按/走跳/相机/主alt→真实Auto/新鲜GPU | C01..05/07/08，独立轨迹/PNG像素与旧capture/错空中pose负控，运动不因cadence改变 |
| V-04/S-04 | AC-04 work T-05 | typed spawn/despawn/旧代、Pause/Step/Stop/fresh/32/33/资源owner | A06..08/C06/09新作者链闭合，完整Tick成本/最后owner/温资源不复制，旧代不能写新实例 |
| V-05/S-05 | AC-05 work T-06 | 双入口四变体包A→B/保存重开/冷closure/六类坏件修复 | 全18项与真Auto/GPU在隔离消费可用，manifest逐文件实核，恢复后同入口继续可用 |
| V-06/S-06 | AC-06 work T-04/06 | 新旧Ready/工具/锁/历史收据与其它项定向兼容 | 不改002/004历史、不升级其它项，来源/资源/报告身份准确、净增0 |

work自查→同树独立上下文final review→merge冻结门，无指定模型，本轮不创建agent/chat。只测新增/受影响完整定向集与负控，无全AG/根Cargo；GPU/窗口重型门机器单实例，OS抢焦点继续暂停。

临时consumer/SDK/target/PNG/ZIP/log唯一D:/autostack/plan-artifacts/plan-010/ag-examples/，开工登记owner/用途/在途，禁止attachments含md。合同/SD/命令exit/关键数字/移交摘要折Plan§9；merge对账全部实际输出后删自有scope/构建缓存，仅具名未解决问题按owner/理由/关闭条件持有，不覆盖同号他仓材料/不手写派生JSON。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 022/008实际delivery、依赖/资源/身份与完整先证，不在内容补引擎 |
| AC-02 | work | 两入口四公开变体的普通use/局部Node/具名图像帧与严格消费，V-01 |
| AC-03 | work | A01..05/09与C01..05/07/08真实Auto/独立GPU和物理/主alt保真，V-02/03 |
| AC-04 | work | A06..08/C06/09 typed重生/旧代/生命周期/原额/owner与完整成本，V-04 |
| AC-05 | work | 双入口四变体完整单包A→B/保存重开/冷再生/坏件恢复，V-05 |
| AC-06 | work | 其它项/历史源锁回执保持、共享工具兼容、净增0，V-06 |
| AC-07 | review | 独立逐AC/V/S/SD/18原项/遗漏/格式/warnings复审绑定提交，零未处置finding |
| AC-08 | merge | 冻结定向门或有据复用后实际合master/本仓Spec/归档导航/真实迁移数 |
| AC-09 | merge | fresh guard/clean/祖先核后清树分支空组、全路径材料删除/登记/10任务计数准确 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与验证 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 后续启动、022实际交付 | 核固定consumer/SDK/原PNG/许可/依赖与006/009 owner，建唯一ag-010树 | AC-01 | [ ] |
| T-02 | work | T-01 | 最多两接法atlas/character/typed slot整链，冻结18项/CLI/数值/计量/包 | AC-01..06 | [ ] |
| T-03 | work | T-02 go | 两项目普通Node/use/局部逻辑/具名帧/四变体迁移、原素材不改 | AC-02/03 | [ ] |
| T-04 | work | T-03 | 新022锁/strict registry/Ready/来源/启动/包、新旧消费分路 | AC-02/06 | [ ] |
| T-05 | work | T-04 | 全18项新源真实Auto/独立GPU/typed slot/原额/生命周期负控 | AC-03/04 | [ ] |
| T-06 | work | T-05 | 双入口四变体A→B/保存重开/冷再生/坏件恢复/定向兼容、SD移交折Plan | AC-01..06 | [ ] |
| T-07 | review | T-06 | 同树独立final逐18项复审，finding回work，pass标merge门pending | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结提交/输入、定向门或有据复用后实际合master | AC-08 | [ ] |
| T-09 | merge | T-08 | 本仓SD/来源/归档导航、18项摘要与真实迁移计数，不写派生JSON | AC-08/09 | [ ] |
| T-10 | merge | T-09 | fresh guard清树分支空组、输出全对账/删scope/登记及最终计数/hash | AC-09 | [ ] |

## 9. 复审记录

2026-11-01 / stage: new / plan_id: ag-examples/PLAN-010 / plan_revision: 1 / outcome: blocked（022尚未实际交付） / next: 后续用户启动且022交付后T-01/T-02。0/10，仅规划，18项来自现有真实oracle名；未创建项目/素材/新检查器、构建/GPU或agent。原AG002保持已归档终态，无新迁移完成计数。

2026-11-01规划预检：四合同0..10节、各10任务及work/review/merge归属、006保8AC/其它各9AC、各6组V-S/1SD与drafting0/10通过；新增正文/共同设计32个本地链接可解析，本仓编号独占分配后复扫唯一（UI下一024、AG下一011），依赖无环。G09原18名与G12音频原8名逐字各保留一次，G05原九require族保留；均是静态合同检查，不是新实现/可行性go/独立终审。本轮未创建实施树或提案Spec、未运行新增产品验证。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 022实际资源/帧/typed slot/组件接口与公开CLI/身份 | T-01/02只按正式交付冻结，不追开发tip |
| D-02 | 完整Tick/绑定时序与主alt/同按/slot专项新源映射 | T-02先证原18项，不复制旧手写ag_*业务过门或删slot两项 |
| D-03 | 新source-build本机工具、双入口包/冷重生的实际可用性 | T-01/06真实身份和A→B，不能用历史exe/旧绿充当 |
| D-04 | 006/009共享registry/package接线与单机GPU时段 | T-01/04核真实owner短窗，独占target/report，无功能循环依赖 |
