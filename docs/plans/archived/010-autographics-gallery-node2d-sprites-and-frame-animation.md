---
plan_id: PLAN-010
status: archived
feature_name: AutoGraphics Gallery G09精灵与角色帧动画新Node作者迁移
author: [Codex]
created_at: 2026-11-01
updated_at: 2026-11-01
plan_revision: 1
current_step: 7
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

授权记录（2026-11-01）：`/goal 完成AG的计划010`＋/auto-plan-goal即用户对本计划全链授权——work（含唯一ag-010工作树创建）、review、合同内bounded repair、merge（canonical Spec、自动索引诊断非阻塞、归档、树清理、落地检查），后续阶段继承不重复询问；不改变目标/验收/范围/预算。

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
| T-01 | work | 后续启动、022实际交付 | 核固定consumer/SDK/原PNG/许可/依赖与006/009 owner，建唯一ag-010树 | AC-01 | [x] 2026-11-01：022实际交付核验（auto-ui master祖先c6aa63a归档10/10、canonical spec docs/specs/auto-graphics/node2d-sprites-and-frame-animation.md sha f997bae6…在案、RE-VERDICT pass）；008基线d88243c（交付8a01a34/cleanup c9c672c）为master祖先；006（cleaned 4784d0c）/009（archived）无在途竞争owner，docs/plans/仅010；共享gallery.py/registry/package接线已由006/009落地master。原素材逐hash核：atlas PNG 95a08525…(96×32)/character PNG 8fde96f6…(160×32)、CC0许可203e1a7f…/18f4ad51…、清单d2d3abd3…/5badccf1…与§4一致；原18项oracle源checks/g09/gallery_runtime.rs在案。唯一ag-010组建树：ag-examples codex/plan-010-dev@4784d0c＋auto-ui@c6aa63a（detached）＋auto-lang@b1a4871aa＋auto-web@ec9c4bac；SDK prepare_sdk --from-snapshot PASS（681文件/17本地包，engine树.sdk-source；sdk/frozen与.sdk-source逐字节等值）；rustc 1.98.0 (88d9e12ae)==锁pin。scratch D:/autostack/plan-artifacts/plan-010/ag-examples/登记README | AC-01 |
| T-02 | work | T-01 | 最多两接法atlas/character/typed slot整链，冻结18项/CLI/数值/计量/包 | AC-01..06 | [x] 2026-11-01：固定consumer先证两链全绿。源建工具（ag-010引擎树，CARGO_TARGET_DIR在scratch）：node2d-lower sha 32dfb5de8e35ab8d…、autographics-authoring sha 49cecd591764b823…（PE仅为provenance，身份=engine commit+rustc pin，沿006锁策略）。①生成器证明（t02-generator-proof.json）：11/11已交付022产品byte-identical再生（world/scene/closure；identity除provenance product/consumer出目录标签外全等）、6/6具名负控拒绝（frame rect/lit ordinal/image type/flip lit/unknown spawn/slot-9，无半写输出）、11/11闭包+assets冷A→B字节等值（B不借生产者树）。②GPU flow（ pinned树单实例单线程50.20s）：4 passed（18原项+pair+runtime-oob+v04+v06 receipt 22行0失败，副本flow-receipt-pinned-engine.json；注：flow默认artifacts路径为plan-022 scope，已复制入plan-010 scope，后续运行置PLAN022_ARTIFACTS于本plan scratch）。③冻结：CLI=`node2d-lower --profile sprites-2d --entry <entry>/src/<variant>.at --out <dir>`（直入src文件，不staged；entry stem喂document_id=plan022-sprites-2d-main[-alt]与closure根名main[-alt]，world字节不受stem影响——实测）；产品布局generated/<variant>/{world.at,scene.agscene,closure/,assets/,identity.json}；image声明路径assets/<file>.png相对src/解析；预算atlas 30=held2+move26+grounded1+frame1、character 31=+pressed1、32恰过/33=fault 10（022§3实测沿flow C09复现）；18项映射=022 §5逐字（本仓产品world sha：atlas main 7145d978…=022已交付同world、alt efb688c2…、character main b9b06856…、alt da6c96b8…——四产品与022参考byte-equal，注释归属改动不影响world字节） | AC-01..06 |
| T-03 | work | T-02 go | 两项目普通Node/use/局部逻辑/具名帧/四变体迁移、原素材不改 | AC-02/03 | [x] 2026-11-01：两入口src/迁移落地（atlas: main/main-alt/atlas_sprite/atlas_sprite_alt/resources+assets；character: main/main-alt/player/player_alt/resources+assets；PNG为历史字节逐hash等值副本95a08525/8fde96f6，帧表=原采样坐标，注释归属PLAN-010、代码=022 fixtures逐值）。四产品generated/{main,main-alt}由锁定生成器落：atlas main world 7145d978…/alt efb688c2…、character main b9b06856…/alt da6c96b8…——与022已交付参考产品world逐字节等值（scene绑定核验，bind_ok=4/4；文档id=plan022-sprites-2d-main[-alt]，stem实测不影响world字节）。历史根级scene/main/main-alt/清单/CC0零改动（git diff空） | AC-02/03 |
| T-04 | work | T-03 | 新022锁/strict registry/Ready/来源/启动/包、新旧消费分路 | AC-02/06 | [x] 2026-11-01：engine-locks/auto-ui-022.json（c6aa63a/SDK 681/workspace blob锁/generator 32dfb5de…/runner 4d41e176…/四产品world/scene/identity sha/7具名负控夹具来源）；gallery_node_authoring注册表g09/atlas+character条目（A09/C09逐字清单、main/alt choices、分receipt名）；example.json两subentry迁移声明（example级锁保持004历史、subentry级022、explicit main/alt、receipts分文件）；gallery.py g09重写（022子入口声明+历史字节冻结+许可/资产身份+sprites2d launch assets分支+包scripts-staging排除+022包材料分支），catalog刷新；gallery validate --all PASS（12逻辑项/22入口/锁一致）；四变体公开CLI launch真跑4/4绿（30帧/report runner==pin）。新旧分路：verify_g09.py历史链驱动原样保留（004锁/历史文件字节不动）；旧002回执保留previews/原字节 | AC-02/06 |
| T-05 | work | T-04 | 全18项新源真实Auto/独立GPU/typed slot/原额/生命周期负控 | AC-03/04 | [x] 2026-11-01：checks/node2d_sprites/gallery_runtime.rs（18原项逐字+pair/runtime-42/v04 20轮owner/v06损坏恢复四具名控制；期望=独立PNG解码×UV×linear-light，不调用被测代码）+ tools/verify_node2d_sprites.py（8控制：4产品字节等值再生/src变异移world+scene/缺模块具名拒绝/错profile具名拒绝/closure A→B/篡改检测/双runner smoke）+ 7具名负控夹具（022 fixtures逐字：flip-0/wrong-air/budget-32/33/pair/slot/runtime-oob）+ tests/test_node_sprites.py 10/10。实测（固定022 consumer+scratch target，单线程GPU）：22 oracle 0失败（18原项逐字全绿+4控制），3轮复跑一致；previews两receipts按subentry分文件落、62文件来源hash绑定；gallery validate强校验 receipts/sources 通过 | AC-03/04 |
| T-06 | work | T-05 | 双入口四变体A→B/保存重开/冷再生/坏件恢复/定向兼容、SD移交折Plan | AC-01..06 | [x] 2026-11-01：verify_g09_node2d_packages（--only g09显式新路由进verify_packages）A→B全组绿（27 PASS/exit 0，evidence packages2-run.log+package-g09-node2d.json）：单包119文件/逐文件manifest核；A提取validate --all+22 oracle真跑（包独占消费）+四变体公开CLI launch真跑；relocate B同全套（含8控制）；closure+assets冷再生×4字节等值（B不借生产者树）；六类坏件（src .at/生成world/closure模块/生成PNG/CC0许可/022锁runner sha）拒绝→精确恢复→再绿；错误runner与未声明变体拒绝；历史根级文件+002回执指纹逐字节等值（004-era runner不重建，legacy无实际Run主张，gap具名同g05 D-03型）。SD-01落docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md（仅实测面）。定向兼容：test_gallery 88测试中g09套件7/7绿（g07 fixture CRLF失败为master既有，与本计划无关）；test_node_sprites 10/10；verify_examples/verify_gyb零g09引用不受影响；其它10逻辑项未跟升，净增0（README/目录12项/22入口算术更新） | AC-01..06 |
| T-07 | review | T-06 | 同树独立final逐18项复审，finding回work，pass标merge门pending | AC-07 | [x] 2026-11-01：独立general-purpose子代理final @af94d7c（评审者全新上下文，只读，15组命令78工具调用；RE-VERDICT: pass）。评审者独立复跑：GPU verify_node2d_sprites --check-only exit 0（22 oracle 0失败、双receipts matches fresh、64来源绑定）；18项名逐字三方比对（计划§5.3=两receipts=注册表=历史checks/g09字面）零缺零重零多余；AC-01..06全pass（022锁身份/blob锁/681文件/c6aa63a为auto-ui master祖先；validate --all PASS 12/22；A→B 28 PASS exit 0含zip sha重算；历史hash 6/6+§4三sha；4 world sha==声明==pinned 022参考字节等值；测试7/7+10/10）；范围核查diff全在声明集、无.autoos、verify_g09.py与master逐字节等值；g07既有失败在master复现同因（不属本计划finding）。F-R1-01（P3注释/规格措辞）：生成产物assets为生成器物化gitignored字节而非committed——处置为注释+SD-01措辞修正（零行为变更，4f55618，diff纯注释/文档+validate --all复验PASS），评审者两修正选项取其b；无P1/P2。merge门pending：T-08冻结定向门 | AC-07 |
| T-08 | merge | T-07 pass | 冻结提交/输入、定向门或有据复用后实际合master | AC-08 | [x] 2026-11-01：master并发前进（他会话011规划4b9c708+本计划簿记）→rebase 6提交到master（404be38→a8593fa、707f7f4→dbadf41、d8ad46d→68e5a1b、51da4ea→a6351be、af94d7c→4f36255、4f55618→81b75de；**range-diff六对全等=安全重写证明**，无冲突无内容变化）→rebased tip定向门：gallery validate --all PASS 12/22＋test_gallery 88（唯一error=master既有g07 CRLF，评审者master复现同因）＋test_node_sprites 10/10；GPU验收与A→B包证据自af94d7c有据复用（range-diff全等=内容恒同，docs-only修正81b75de不触语义）。git merge --ff-only→master tip=81b75de（无merge commit）。**落地冒烟暴露F-R1-01真缺口**：主检出无生成产物PNG（gitignore吞掉）→validate失败→按评审者选项a升级处置：gitignore例外+四PNG入库（sha即名95a08525/8fde96f6，与receipts/锁逐字节同）＋措辞回落"committed bytes"（8bfddca）→主检出validate --all PASS=known-good。交付commit=8bfddca | AC-08 |
| T-09 | merge | T-08 | 本仓SD/来源/归档导航、18项摘要与真实迁移计数，不写派生JSON | AC-08/09 | [x] 2026-11-01：canonical spec docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md @8bfddca landed（主检出与分支字节一致，sha256 3124342bd7e34f0a5d49a8b9a9658acd20b2673bff550cdeba6ca7128ccd2b5a；18项摘要/准入身份/provenance在SD内）；归档导航=docs/plans/README.md 010行archived刷新+本文件git mv入archived/（status: archived）；真实迁移计数=9/22（12逻辑项/22入口净增0，README/catalog已随分支落地）；应用索引自动派生，零specs.json/派生JSON写 | AC-08/09 |
| T-10 | merge | T-09 | fresh guard清树分支空组、输出全对账/删scope/登记及最终计数/hash | AC-09 | [x] 2026-11-01：四树fresh guard全clean（ag-examples/auto-ui/auto-lang/auto-web，零reparse point）→worktree remove×4（worktree list 0项×4仓，ag-examples首删遇Windows句柄锁、注册已清后rm -rf余目录）→branch -d codex/plan-010-dev（was 8bfddca=landed祖先）→空组D:/autostack/.wt/ag-010 rmdir；plan-artifacts/plan-010全删（delete-at-merge，收据已折本文件；含t02-generator-proof.json、flow-receipt-pinned-engine.json、packages2-run.log、verify-run*/、packages2/、launch-probe/全部临时材料）；.retention/policy.json刷新（ag-examples/PLAN-010 archived+scope deleted，无具名持有）；主检出git status净。最终计数：10任务10/10，AC-01..09全关，交付8bfddca | AC-09 |

## 9. 复审记录

2026-11-01 / stage: new / plan_id: ag-examples/PLAN-010 / plan_revision: 1 / outcome: blocked（022尚未实际交付） / next: 后续用户启动且022交付后T-01/T-02。0/10，仅规划，18项来自现有真实oracle名；未创建项目/素材/新检查器、构建/GPU或agent。原AG002保持已归档终态，无新迁移完成计数。

2026-11-01规划预检：四合同0..10节、各10任务及work/review/merge归属、006保8AC/其它各9AC、各6组V-S/1SD与drafting0/10通过；新增正文/共同设计32个本地链接可解析，本仓编号独占分配后复扫唯一（UI下一024、AG下一011），依赖无环。G09原18名与G12音频原8名逐字各保留一次，G05原九require族保留；均是静态合同检查，不是新实现/可行性go/独立终审。本轮未创建实施树或提案Spec、未运行新增产品验证。

2026-11-01 / stage: goal | plan_id: ag-examples/PLAN-010 | plan_revision: r1 | round: 1 | from: start（blocked解除：022已交付） | to: work | status: executing | outcome: pass（T-01/T-02完成，2/10） | worktree: D:/autostack/.wt/ag-010/ag-examples（codex/plan-010-dev@4784d0c；引擎组auto-ui@c6aa63a/auto-lang@b1a4871aa/auto-web@ec9c4bac detached） | commit: 无新提交（本簿记在主检出） | next: work（T-03..T-06继续）。本轮：授权记录入§4；D-01..03关闭；T-01先证+建树、T-02先证+冻结（见§8两行证据）；源建生成器/运行器、11/11再生、6/6负控、11/11冷A→B、GPU flow 22行0失败；四产品已生成且与022参考byte-equal。

2026-11-01 / stage: work | plan_id: ag-examples/PLAN-010 | plan_revision: r1 | outcome: pass（execution_done，6/10） | worktree: D:/autostack/.wt/ag-010/ag-examples | branch: codex/plan-010-dev | base_commit: 4784d0c（master） | code_commit: af94d7c（T-06 part 2；线性T-01..T-06共5实现提交：404be38→707f7f4→d8ad46d→51da4ea→af94d7c） | dependency_revisions: auto-ui@c6aa63a（022交付，detached）、auto-lang@b1a4871aa、auto-web@ec9c4bac、SDK 681（.sdk-source==sdk/frozen逐字节） | task_ids: T-01..T-06 | evidence: ①T-02先证t02-generator-proof.json（11/11字节等值再生、6/6具名负控、11/11冷A→B）+pinned引擎GPU flow 22行0失败50.20s（flow-receipt-pinned-engine.json；注：flow默认artifacts路径为plan-022 scope，证据已复制入plan-010 scope，后续运行未再写入该scope）②T-05 verify_node2d_sprites 3轮全绿（8控制+22 oracle 0失败；acceptance-node2d-sprites{,-b}.json，64文件来源绑定）③T-06 verify_g09_node2d_packages 27 PASS exit 0（packages2-run.log；A/B各22 oracle+4 launch、冷再生×4、六坏件拒/修、2拒绝、历史指纹）④gallery validate --all PASS 12项/22入口、8次公开launch绿、test_gallery g09 7/7+test_node_sprites 10/10 | blockers: 无（观察：test_gallery g07 standalone fixture测试在master上同样失败——检出态CRLF产物，与本计划无关，不接管） | next_responsible_role: review（T-07同树独立final；merge冻结定向门=T-08）。修复循环计数：work↔review 0轮。scratch：D:/autostack/plan-artifacts/plan-010/ag-examples/（README登记；merge删自有scope）
2026-11-01 / stage: merge | plan_id: ag-examples/PLAN-010:r1 | outcome: pass（landed+canonical_verified；archived/cleaned见续） | prepared: reviewed基线af94d7c+非语义修正4f55618（评审RE-VERDICT pass绑定）；SD-01候选=落地spec同内容 | rebase: master并发前进（他会话011规划4b9c708+本计划簿记两笔）→6提交rebase到master，range-diff六对全等（404be38→a8593fa、707f7f4→dbadf41、d8ad46d→68e5a1b、51da4ea→a6351be、af94d7c→4f36255、4f55618→81b75de）＝安全重写证明，无冲突 | 冻结定向门（rebased tip实测）：gallery validate --all PASS 12项/22入口、test_gallery 88测试（唯一error=master既有g07 CRLF，评审者master复现同因不属本计划）、test_node_sprites 10/10；GPU验收（verify_node2d_sprites 22 oracle 0失败×3轮含评审者独立复跑）与包A→B（27项exit 0）证据自af94d7c有据复用（range-diff全等=内容恒同） | landed: git merge --ff-only codex/plan-010-dev→master tip=81b75de（无merge commit）；落地冒烟暴露生成产物PNG未入库（F-R1-01真缺口）→升级处置：gitignore例外+四PNG入库（95a08525/8fde96f6，sha即名）→8bfddca再ff落地；主检出validate --all PASS=known-good | canonical_verified: docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md @8bfddca sha256 3124342bd7e34f0a5d49a8b9a9658acd20b2673bff550cdeba6ca7128ccd2b5a（主检出==分支） | 交付后观察: 本仓为内容/研究仓无驻留生产二进制交付面（006/008/009同例）；批量回归due=本仓无.last-batch-regression.json机制（batch gate属auto-lang），010不适用 | next: archived→cleaned（T-10）。
2026-11-01 / stage: merge（续） | plan_id: ag-examples/PLAN-010:r1 | outcome: pass（archived+cleaned全核） | archived: docs/plans/archived/010-autographics-gallery-node2d-sprites-and-frame-animation.md status:archived（本文件，git mv保留历史，d4bbc70） | cleaned: 四树fresh guard clean→worktree remove×4（list 0项）→branch -d（was 8bfddca landed祖先）→组目录rmdir→plan-artifacts/plan-010删除→registry刷新（无具名未解决问题持有） | 10任务10/10完成 | 完成核对: ①merge pass（独立final RE-VERDICT pass @af94d7c+非语义修正）+交付8bfddca在master默认分支、ff无merge commit、线性史②canonical spec docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md sha 3124342b… @8bfddca在案（应用索引自动派生，未手写）③归档+导航（README 010行archived d4bbc70）④四树/分支/组/plan-artifacts清零实证⑤主检出净（本Plan零代码WIP；仓库内唯一未跟踪项为他会话011/024等规划材料，非本计划所有） | 报告: PLAN-010 r1 merge pass；delivery 81b75de+8bfddca；SD sha 3124342b…；archive docs/plans/archived/010-*.md；cleanup 0残留。

2026-11-01 / stage: review | review_scope: final | reviewer_identity: 独立general-purpose子代理上下文（全新会话，只读，非实现会话；limitation：非独立人类/模型角色，判定重建自工件+独立复跑而非实现者摘要——limitation同022先例） | plan_id: ag-examples/PLAN-010 | plan_revision: r1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-010/ag-examples | branch: codex/plan-010-dev | reviewed_commit: af94d7c | base_commit: 4784d0c | dependency_revisions: auto-ui@c6aa63a、auto-lang@b1a4871aa、auto-web@ec9c4bac、SDK 681 | spec_inputs: SD-01候选docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md@af94d7c + 022 canonical spec f997bae6… + 原G09 oracle源9d7ce602… | acceptance_results: AC-01..06独立复跑全pass（评审者自跑GPU check-only exit 0、22 oracle 0失败、18名逐字三方零差、A→B 28 PASS、历史hash 6/6、4 world sha==pinned 022参考、测试7/7+10/10、g07既有失败master同因复现）；F-R1-01（P3注释/规格措辞，assets为生成器物化gitignored非committed）→处置：注释+SD-01措辞修正4f55618（纯注释/文档零行为变更，worktree复验validate --all PASS）——pass绑定的交付基线=4f55618（=af94d7c+该非语义修正）；pending_closeout_gates: merge冻结定向门（T-08） | findings: 无未处置（F-R1-01已closed） | evidence: 评审者报告全文折本行及T-07行（15组命令/78调用） | next: merge（T-08..T-10）。

2026-11-01 / stage: goal | plan_id: ag-examples/PLAN-010 | plan_revision: r1 | round: 2 | from: work | to: review | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-010/ag-examples | commit: 4f55618（评审后非语义修正；被审内容=af94d7c+该修正） | next: merge（T-08 冻结定向门→合master、T-09 SD/归档、T-10 清理）。评审小结：独立final RE-VERDICT pass、0 P1/P2、1 P3已closed；工作计数work↔review 0轮修复（<3帽）。

2026-11-02 / stage: goal | plan_id: ag-examples/PLAN-010 | plan_revision: r1 | round: 3 | from: merge（续） | to: done | status: archived | outcome: pass（验证+路由轮，零阶段写入；本簿记一笔在主检出） | worktree: 无（四树已清） | commit: 交付8bfddca已在master（ff祖先实证） | next: done。完成审计（全部对盘实证，非凭收据）：①merge pass r1在案（§9两条merge收据）＋8bfddca为master唯一分支祖先（git merge-base --is-ancestor通过），ff线性史②canonical spec docs/specs/auto-graphics/gallery-node2d-sprites-and-frame-animation.md sha256实测3124342bd7e34f0a5d49a8b9a9658acd20b2673bff550cdeba6ca7128ccd2b5a==收据@8bfddca值③本文件archived/下status:archived（d4bbc70入库）＋README 010表行archived/r1 10/10④worktree list仅主检出、无codex/plan-010-dev分支、.wt/ag-010组目录与plan-artifacts/plan-010均不存在⑤主检出净（status空）。观察（不接管）：README第27行迁移路线叙述段（"010在途…9个为新作者形式"）系他会话4b9c708（011规划）所写、早于本计划交付，与表行不一致——非本计划收尾物，留011轮维护；本计划零代码WIP、无待决门。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 022实际资源/帧/typed slot/组件接口与公开CLI/身份 | 已关闭2026-11-01（T-01/T-02）：022正式交付c6aa63a归档核验，接口/CLI按022 canonical spec（sha f997bae6…）+T-02实测冻结，不追开发tip |
| D-02 | 完整Tick/绑定时序与主alt/同按/slot专项新源映射 | 已关闭2026-11-01（T-02）：18项映射=022 §5逐字，GPU flow 22行0失败实测（含主alt cadence/同按Left终决/typed slot重生与旧代fault 33/runtime 42） |
| D-03 | 新source-build本机工具、双入口包/冷再生的实际可用性 | 已关闭2026-11-01（T-01/T-02）：node2d-lower/autographics-authoring自pinned树源建成功，11/11冷A→B字节等值实测；双入口四变体包A→B由T-06对ag-examples产品复测 |
| D-04 | 006/009共享registry/package接线与单机GPU时段 | T-01/T-04核真实owner短窗，独占target/report，无功能循环依赖 |
