---
plan_id: PLAN-003
status: archived
feature_name: AutoGraphics Gallery G10a纹理模型与UV
author: [Codex]
created_at: 2026-10-29
updated_at: 2026-10-30
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-005, ag-examples/PLAN-002]
affects: [ag-examples]
supersedes_spec_components: []
new_spec_components:
  - docs/specs/auto-graphics/gallery-textured-models.md
touched_goals: [GOAL-008]
---

# PLAN-003：Gallery G10a纹理模型与UV

## 0. 变更摘要

独立内容计划消费auto-ui/005的实际交付，新增G10a一个必需入口`g10/textures`：固定Kenney静态模型与色图、非对称自制UV对照、颜色/采样/UV变换/双面与深度、完整资源闭包、公开启动与单项ZIP离线搬迁。G10b节点动画/朝向继续等待006另立内容Plan，不把G10a Ready算G10整体完成。

## 1. 目标

- 固定原件platform/coin/flag与Textures/colormap.png，通过正常公开CLI/编辑/Run展示纹理；自制UV夹具使漏图/错UV/漏KHR_texture_transform可被实际像素判别。
- 一个G10逻辑项先登记一个textures必需子入口，目录从10项18入口到11项19入口；明确G10a已验/待验、G10b pending、G12 pending、首12项未齐。
- 保留原始GLB/PNG身份与完整许可；坏资源/闭包/源/锁拒绝，修复后同入口恢复；一项ZIP在隔离位置A→B能实际运行、保存、关闭重开再运行。
- 旧G01..09/G11的项目/原锁/acceptance字节保持，只给通用工具补G10a的受检资源/按项锁/包/阶段展示接线。

非目标：005引擎/SDK/renderer/资源准入改动、character动画/skin/morph/G10b、完整PBR/mipmap/透明3D材质、运行UV writer、完整游戏、声音/HUD、新平台/网站/远端发布。不得通过删纹理/转换平色/删原件材质字段规避上游支持边界。

## 2. 架构方案

内容仓持原始运行资源、来源/许可、scene/Auto/README/元数据及验收适配；引擎consumer固定只读，所有准入/解码/渲染/保存沿005公共路径。普通启动只公共CLI，不调用checks/probe/private Host标记。少量Auto平移/显隐作源码参数对照，UV/材质在资源里定义，不假造公开运行UV接口。

唯一实现/顺序复审树拟`D:/autostack/.wt/ag-003/ag-examples`，分支`codex/plan-003-dev`。从实施时核实的本仓master创建，主检出只Plan簿记；独立consumer/SDK准备/target/报告，不借005/006/预算probe的树或缓存。禁止链接，Git Bash正确路径执行wt-guard得到clean后才能清树，不能用git clean状态替代扫描。

## 3. 技术栈

现有`tools/{gallery,verify_packages,verify_g09,verify_g11}.py`、`tests/test_gallery.py`、`catalog/index.json`、`engine-locks/auto-ui-004.json`、`examples/g09-sprites-and-frames/example.json`、`checks/g09/gallery_runtime.rs`和许可机制。现有PNG支持特化G09 sprite，不能直接当G10模型依赖图：G09要求每PNG绑定sprite/帧表；G10 PNG归模型closure，不得错误套用该要求。

拟新增（尚不存在）：`examples/g10-textured-models/{example.json,README.md,textures/}`含scene.agscene/main.at/main-alt.at及资源；`engine-locks/auto-ui-005.json`；`checks/g10a/gallery_runtime.rs`、`tools/verify_g10a.py`、`previews/g10-textured-models/acceptance.json`及逐SHA许可。新锁/scene schema/字段/selector必须取自005实际delivery，不能拿005候选schema6当发布保证。

## 4. 需求分析与背景调查

用户2026-10-29授权“同时规划ag-examples的G10a后继计划，暂不实施”。本轮只本仓003/附件/索引及跨仓路线引用，不复制素材、生成GLB/PNG/Auto/scene、建树、编译/GPU/窗口/agent或发布。2D整链预算由[auto-ui/011](../../../../auto-ui/docs/plans/011-autographics-g2-full-loop-budget-feasibility.md)独立认领；两份无互相完成依赖。

本仓基线`6e49ab945301f1bf1e40eb0112c980afc101aeeb`，[002已合入/归档](002-autographics-gallery-sprites-and-frame-animation.md)，代码d1b4f9b、知识auto-lang 674871e2、清理/批门收据仍有待核记录。T-01核共享工具写者与已落地内容，不从status或current_step单独推断全部收尾完成。目前10项18入口/四锁，源码/PNG/许可严格绑定、包G09已有真实Auto/GPU A→B路径。

上游[005](../../../../auto-ui/docs/plans/archived/005-autographics-textured-models-and-uv.md)当前executing r3、T-03已闭合，唯一ui-005树；GPU/事务/consumer/最终审查合入尚待完成。r2经用户批准支持opaque双面；r3原件TANGENT先检但不加法线贴图，保留原始GLB。固定源已恢复3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0，见[005固定来源收据](../../../../auto-ui/docs/plans/attachments/005/work/fixed-source.md)；本Plan不再把旧858清单缺失当成需换来源理由。来源/素材表与工具指纹见[规划合同](../attachments/003/planning/g10a-content-contract.md)。

权威知识仍在auto-lang：[overview](../../../../auto-lang/docs/specs/auto-graphics/overview.md)、[静态资产](../../../../auto-lang/docs/specs/auto-graphics/scene-assets.md)、[PNG资源](../../../../auto-lang/docs/specs/auto-graphics/sprites-and-image-resources.md)、[Gallery G09](../../../../auto-lang/docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md)、[Gallery矩阵](../../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)。005纹理Spec尚未交付的差异以Plan为提案，不能用候选接口证明本项已可运行；本轮不修改canonical Spec。

## 5. 详细设计

### 5.1 硬前置与首任务

实施T-01硬等005实际delivery：独立review/merge-owned门完成、代码已合auto-ui/master、有确切SHA/SDK/两锁/identity/runner和支持域/消费说明；work/review完成、分支存在或原件probe绿均不够。并核002实际内容/共享工具无在途writer；如仍清理/批门收尾，记录owner/路径与能否独立，不自动接管。G10a不等006或011，不让其反向成为005门。

T-02先写`attachments/003/work/gallery-g10a-contract.md`，冻结公开选择/正常命令、实际scene/closure字段、资源/材质/采样边界、各原件/自制图/fixture的身份与只读消费整链、像素ROI/独立参考及包路由。候选使用现有v1公共Auto平移/显隐；必须在005正式入口证明可组合，不能补私有UV API或直接调用probe正常运行。若关键内容不被005公开支持，保留原件/反例反馈上游并回new，不在内容仓修引擎。

### 5.2 内容与素材

`g10/textures`同场景含platform/coin/flag三个固定无动画原件及共用colormap；自制小型UV0 GLB夹具与非对称不透明PNG，使基准UV、offset/rotation/scale、重复/夹取采样差异清楚。夹具可有多primitive/材质，明确遮挡关系与正背面观察，不加载原始含动画character，不为本期删除其clip。main.at通过现有公共平移/显隐在两组已配置可见状态间变化；main-alt.at改变合法平移幅度/节奏，相同输入/tick真实内容变化，shader/UV仍静态资源配置。

固定源Kenney commit3fa8a04，原件字节保持：platform13352、coin22124、flag13276、colormap10108字节，共58860原始运行字节（不含许可/自制夹具/封装）；完整SHA见附件，均非最终包大小。图/模型CC0声明与源码MIT分别保留README/LICENSE原文，逐运行资源`licenses/<sha>.LICENSE`记录作者/源commit/blob/长度/SHA/依赖和许可归属；不把代码MIT当图像许可。自制GLB/非对称PNG采用CC0并保留小型制作源/配方/工具版本/导出参数；尚未生成，不填虚构hash。默认必需运行资源目标<=1MiB，所有图/GLB与实际PNG dimensions/alpha/extension/帧无关域均按005交付核验。

正常场景以三个GLB+共用colormap、自制UV GLB+checkerPNG为6个原始身份；同根换图反例/合法不同closure最多再一份checkerPNG，所有同时保留history/pending/current去重union仍<=8身份/32MiB raw、<=64MiB CPU/GPU、磁盘8文件/32MiB，不能把每个closure再给一份额度。T-02核实际primitive/节点/instance帽及峰值；若超限则回new，不删必需原件。

按005实际支持分列：opaque single/double sided、baseColorFactor×sRGB texture、UV0/KHR_texture_transform；原件TANGENT受检但不用于法线贴图，minFilter9987等归一基础linear/LOD0，不声称mipmap/PBR全功能。UV/材质正确性以自制非均匀图独立采样/多ROI作判据；原件colormap可见不单独证明UV变换支持。

### 5.3 闭包、身份与工具

G10新按项锁必须固定005实际delivery而非tip；包含完整source identity、SDK/锁/runner与平台。scene6是当前提案，T-02消费正式schema；根GLB原始SHA不变、root＋依赖边/PNG形成closure身份，工具核实际依赖bytes/URI或bufferView边/尺寸/closure，不只看root hash。同root不同合法PNG的两个closure不能串缓存；保存后不依赖原Textures导入目录。

gallery新G10资源路径必须与G09 sprites分开校验：受检model closure PNG不要求sprite绑定；旧schema/G09帧域/PNG身份与四旧锁继续保持。验收source binding包含scene/Auto main和alt/所有实际GLB/PNG/闭包清单/制作来源说明；根license_sources逐文件hash用安全root-relative检查，禁止../逃逸或仅exists。exact必需oracle集合/错runner/旧receipt/漏资源/源漂移/0selected都不能Ready。

包/验证扩展显式`--engine-g10a`/`--engine-g10a-root`或等价按项锁选择，`--only g10`无需旧861/875/G11/G09 runner；缺G10runner必须非零，不允许自动跳过。测试适配继承G09的真实Auto/GPU搬迁关闭链，实际入口和输出必须按本项绑定，不能复制旧图/绿报告。工具不得为了支持scene6全局放宽旧schema或把任意PNG均视作已验证。

### 5.4 分阶段目录与离线

当前只增加`g10/textures`，只有G10a子入口允许在通过后Ready；G10逻辑标题/说明和static JSON/HTML须明确“textures ready，animation/facing pending”。优先沿现有title/subentry.notes/platform_note输出，T-04确保导出不丢说明；不为凑数创建无实际scene的blocked动画入口，也不能把全部现存子入口绿推成整个C10完成。完成后的11逻辑项/19已登记必需入口是当前inventory，不等于首12项全部子入口齐备。G10b后继由006交付后另立Plan。

单G10a完整ZIP含textures项目/源/所有SHA资源/依赖映射/许可/新按项锁/过滤catalog/正常启动工具与小型acceptance。引擎固定closure单独带入，明列离线所需文件；在与生产者路径隔离的A/B，两次实际加载→真实Auto/Host/GPU→保存→关闭→重开→再运行，UV/颜色/原件和Auto参数变更仍正确。inspect/hash仅辅助。坏PNG、缺依赖/许可、错closure边/源/锁均具名拒绝，精确恢复后同入口恢复，不以“ZIP成员存在”代替manifest每字节hash核对。

原始10项/G01..09/G11项目/四锁/acceptance字节保持；仅共享工具受影响旧case可复现约1/10抽样，新AC必要正反例不抽掉。根引擎零源码写入，复用005底层20轮owner可行，但必须核实际代码/输入/配置未变，本项仍做公开项目生命周期/失败与A→B实测。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target（auto-lang知识仓） | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-textured-models.md | 无G10a内容→固定005消费/静态纹理与UV/来源/闭包/离线/11项19入口；G10b仍pending | Gallery C10第一阶段，不重写引擎Spec | AC-01..05 |

overview/plans等索引与ledger按本SD在merge追加，既有引擎Spec只回链005交付，不改其支持域或价格。

## 6. 测试设计

待T-04/05创建`tools/verify_g10a.py`与`checks/g10a/gallery_runtime.rs`：`python tools/verify_g10a.py --engine-root <005-delivery-consumer> --runner-sha <lock-sha> --examples-root <repo-or-extracted-root> --out <own-artifacts> --controls`及`--check-only`；新增G10包路由后`python tools/verify_packages.py --only g10 --engine-g10a <runner> --engine-g10a-root <consumer>`。T-02冻结实际参数/命名oracle/ROI/色彩空间与容差，当前未建立/执行。

已有入口`python -m unittest discover -s tests -p test_gallery.py`、`python tools/gallery.py validate --all`及list/catalog/launch/package；新case与共享受影响样本按冻结seed选择，0selected/空/重复oracle/漏必需case/过期runner/超时无报告拒绝。正常启动只公共CLI，Rust checks只是投递/观察，不改引擎/代业务。

| V/必需S | AC/owner_stage/启用任务 | 实际路径/输入 | 可区分oracle与关闭条件 | 边界 |
|---|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/04 | 005交付/源与新锁、11项19入口/partial说明、scene/closure/PNG/根license；错004runner/错边/坏源/漏case | 只有固定新锁可用；坏输入具名非零、旧项不放宽；G10b pending在JSON/HTML都保留 | 目录通过不替代纹理像素 |
| V-02/S-02 | AC-03 work T-02/03/05 | 固定原件3件与共图，UV基准/offset/rotation/scale/采样、正背面/遮挡，main/alt | 真实GPU多ROI/轮廓与独立CPU采样/几何相符；去纹理/UV变换/错色图、冻结Auto输出对照红还原绿 | 不承诺mipmap/透明/PBR/节点动画 |
| V-03/S-03 | AC-02/04 work T-04/05 | root相同PNG不同closure、缺图/错依赖/路径逃逸、候选prepare失败、Pause/Step/Stop | 身份不串用，坏候选保完整last-good，Stop/新Run初态；恢复实际字节后可重开 | 合法采样/双面规则依005交付 |
| V-04/S-04 | AC-05 work T-06 | 单ZIP隔离A→B，两次真实Auto/GPU保存关开再Run；坏PNG/许可/closure/锁/源→修复 | 每manifest file hash实核，原件/UV与参数变更在B仍可见，缺runner非零；不借生产者路径/网络 | 引擎可单独固定提供，验收依赖不作为用户运行必需 |
| V-05/S-05 | AC-04/05 work T-06 | 新工具旧项定向、资源峰值/实际大小、current identity与源/像素变异 | 旧10项/四锁/acceptance字节保持；无每closure独占免费额度，无0selected/partial绿 | 全Gallery/AG另归里程碑 |

work自查→同一唯一树独立上下文final review→merge冻结定向门，未指定模型/agent，不新建review树或chat；review pass必须显式merge-owned门pending。GPU机器单实例，OS抢焦点/置顶/键鼠自动化暂停；正常公共argv＋无窗口真实内容与上游未变证据分层说明，不声称新OS人工通过。根引擎/SDK/语言/生产UI零改，不跑根t/tf/tv/tu/docs_gen或全AG。

原始日志/图片/探针输出/consumer放`D:/autostack/plan-artifacts/ag-examples/plan-003/`；attachments只md契约摘要，产品小GLB/PNG进examples/assets并受大小门。小型完整acceptance入库，raw截图/大日志不批量提交；记录命令/exit/关键数字/本地路径/hash。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 005实际delivery/公共消费/SDK/两锁/identity/runner及本仓owner已核，T-02原件整链可行，不写引擎 |
| AC-02 | work | G10a目录/阶段状态/新锁/闭包/来源许可与严格source binding，V-01/03；G10b不误报完成 |
| AC-03 | work | 三原件纹理及自制UV/材质/采样/双面/深度、public Auto main-alt真实像素敏感，V-02 |
| AC-04 | work | 同root异图身份/失败last-good/生命周期、原预算与旧10项保持，V-03/05 |
| AC-05 | work | 完整单ZIP独立离线A→B真实运行保存重开、坏件修复/实际字节与范围边界，V-04/05 |
| AC-06 | review | 同树独立核AC/V/S/SD/原件/许可/闭包/像素/阶段误报/遗漏/工具卫生，无未处置finding，merge门pending |
| AC-07 | merge | 冻结内容commit/固定005输入受影响门/必需负控与有效复用审计通过后合本仓master |
| AC-08 | merge | 本仓归档/交付SHA、SD/ledger/索引、guard clean后清唯一树/分支/空组与恢复收据，保其他WIP |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动、005实际delivery、002已落地且共享写者协调 | 核005/SDK/两锁/consumer/来源/owner/真实002收尾，建唯一ag-003树 | AC-01 | [x] 005交付351919c、独立source/SDK/闭包/runner已核，见T01收据 |
| T-02 | work | T-01 | gallery-g10a-contract：公开入口/schema/原件/材质/资源/计价/ROI/新锁/包，独立consumer整链先证 | AC-01..04 | [x] |
| T-03 | work | T-02通过 | 原件与CC0来源清单、自制UV GLB/PNG/recipe、项目scene/Auto/alt与实际大小 | AC-02/03 | [x] |
| T-04 | work | T-03 | 新锁/目录与阶段说明、G10 closure验证/许可/源码身份、测试及包runner路由V-01/03 | AC-02/04/05 | [x] |
| T-05 | work | T-04 | checks/g10a+verify_g10a、public Auto/实际纹理UV与生命周期/负控V-02/03 | AC-03/04 | [x] |
| T-06 | work | T-05 | 单ZIP离线A→B/坏件恢复/兼容/资源峰值与Ready来源审计、提交/SD草案V-04/05 | AC-01..05 | [x] |
| T-07 | review | T-06 | 同树独立final review固定内容与005输入；merge门pending | AC-06 | [x] |
| T-08 | merge | T-07 pass | 冻结定向门/有效复用审计，通过才合本仓master | AC-07 | [x] |
| T-09 | merge | T-08 | 本仓Plan归档，按SD沉淀auto-lang知识/ledger/索引并记实际partial范围 | AC-08 | [x] |
| T-10 | merge | T-09 | Git Bash wt-guard clean后清本树/分支/空组，保本地恢复材料 | AC-08 | [x] |

## 9. 复审记录

2026-10-29 new r1：`stage: new | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: blocked | next: 等auto-ui/005实际delivery后用户启动T-01/T-02`。0/10，本轮只规划/素材身份读取，不建树/复制或生成资源/改工具/运行实际验收。G10a不等006/011，但不能用005 tip进行正式内容实现/冻结；G10b仍后继。

2026-10-29 文档预检：两份计划各0..10节、10个T/8个AC/5个V与S、work/review/merge职责、依赖/SD/来源边界完整；本批48个本地链接可解析，本仓编号唯一/取号计数一致。G10a六个固定来源文件长度/SHA与Git源commit只读复核一致。未执行probe/内容/CPU/GPU/实现测试，此结果不是独立final review或功能通过。

2026-10-29 执行授权与前置核验：用户“完成AG计划003”授权work→独立review→有界修复→merge/知识沉淀/归档/清理全链。UI-005已交付351919c76b4ef1d940fc7b8120254e321c41cba2，归档/清理最终审计80d9bbe；AG-002已归档且T10完成、批门由用户明确豁免，非运行通过。两仓主检出零代码WIP；auto-ui其它docs WIP不接管。本仓主基线8cfe3f0da2311b8a0d87803dff3d0152595d02f7。唯一实施树D:/autostack/.wt/ag-003/ag-examples，codex/plan-003-dev，根/分支断言通过，无适用AGENTS.md。已从005正式交付导出本计划独立consumer，1456 source hashes/SDK681/479packages/29edges检查通过，snapshot冷准备成功；正建立独立target/runner。原new blocked是已解除的上游前置，不再等待用户。T-01尚待新runner冻结。

2026-10-29 work T-01：`stage: work | plan_id: PLAN-003 | plan_revision: 1 | outcome: pass (T-01 only) | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | base_commit: 8cfe3f0da2311b8a0d87803dff3d0152595d02f7 | dependency_revisions: auto-ui351919c | evidence: independent package_consumer snapshot-only/prepare_sdk/verify_plan005 --controls exit0, 1456source/681SDK/479packages/29edges; native cargo build --locked --offline exit0 | blockers: none | next_responsible_role: work T-02`。输入收据`D:/autostack/plan-artifacts/ag-examples/plan-003/t01-inputs.json` SHA256 `72922a9902832494bc8b0067547a199ee9cc7fe0c08da5766655c45584673b86`；runner `844181264efe57684ede24e0eefc9b78cf5401922720be9179e0725c19e6dd4c`，identity `1e0aa531dd3ee2c966c4155059d4edd7858f495cc549bc3703879dc6c8f5efbb`。目标仍10步，当前1/10；独立临时可行性场景/夹具只在本Plan artifacts生成，真实Auto/GPU可组合性待验，尚未改产品内容或工具。

2026-10-30 work T-02..T-06（r1，pass）：`stage: work | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | base_commit: 8cfe3f0da2311b8a0d87803dff3d0152595d02f7 | code_commit: 52c6e84462bd2fcee4c5718b325fbb2b943d69d7 | dependency_revisions: auto-ui351919c76b4ef1d940fc7b8120254e321c41cba2, identity1e0aa531…1456, SDK681/479packages/29edges, runner84418126…6dd4c | task_ids: T-02..T-06 | acceptance_results: AC-01..05/V-01..05 pass | blockers: none | next_responsible_role: final review T-07`。

T-02独立可行性2/2通过，六面24ROI max_error1/tolerance2，真实Storage/Host/Auto v1/GPU/save；初次本地夹具调试的固定3D rgba、GPU逐mesh上传及保存目标目录已修正，未改上游支持域，日志保留。T-03三固定原件/共图58860B及来源README/LICENSE按原SHA保持；自制CC0六面GLB/8×8非对称PNG/alt/recipe，运行原始并集7身份63159B（正常6/62880B）。T-04新按项锁/独立closure PNG验证/逐SHA完整许可/source binding/分阶段JSON与HTML接线；9新增永久测试+6受影响旧样本15/15通过（`t04-scoped.log` SHA256 d84511569c98fc26d5a72eb0e4a7349e2e50ed0a2806f47d15063a0b3e7a974f），validate 11逻辑项/19入口/5锁。旧10项/四锁/acceptance逐路径diff为空。

T-05 `verify_g10a.py`最终9/9真实Auto/GPU oracle，20个源hash/7许可hash，含独立CPU24ROI、去KHR/冻结UV/无纹理、正背面/cull/深度、main/alt/冻结Auto、同root异PNG在共享实际GPU store、双阶段prepare故障保整帧/像素、Pause/Step/Stop/freshRun、Save/close/move/reopen/Run及坏cachedPNG修复。收据`D:/autostack/plan-artifacts/ag-examples/plan-003/t05-cache/receipt.json` SHA256 67a4f0482a648a3ab528cfb0820359c235e9ee9f52327989ec14dd0f2ff6647b，harness SHA256 1e7142f2886625968fa664062bdb8c9fa322b30f8d8b121ec469079114f7deb6，acceptance SHA256 4ae1db4a5d633e6cf196a4d858a9761a542de44f90ecd7a655b90c8dfe3620e9。实际Host资源并集CPU1089221/GPU1094312B，asset几何CPU40389/GPU45480B与图像预算分列，无每closure免费额度。底层20轮/owner复用005正式delivery351919c不变输入证据；本项新内容与公开生命周期全部实跑，未跑全AG或OS抢焦点自动化。

T-06最终ZIP42文件/121474B/SHA256 7fd534c7b5d1f5e3f12f9c74de2fa138b522fc6bf455d671f706605e0e21f365，隔离A/B/修复B各9/9真实Auto/GPU与保存关闭重开，manifest每字节hash校验，11PNG/缺图/许可/错边/escape/source/错锁/zero/missing/duplicate oracle负控拒绝，恢复后同入口Run通过。包收据`D:/autostack/plan-artifacts/ag-examples/plan-003/t06-work/package-receipt.json` SHA256 c245d1f74ab9d4ff314e3bacde1a161ade1bb12a270e7f2c11a3c1c7f4cf4fc4；A 2adc11938736a87f871b374b8d1c4362fd47f4602793a2a9c0f9a5a4634383e3，B 50d1ba9a9ec6ceb086bbd055c25a82593088ab6ff3dcf5fc18713dcf24b0b345，repair ccebd91c5d6e4cd6f6e3338282b8f00c20f647f77177af053468f8a39bf9f27c。前期t06-ab/t06-final是显示调整/新增共享GPU检查前的历史证据，由t06-work取代；正常CLI只公开argv，Rust测试侧harness不入用户必需运行资源。工作树clean，fmt/diff检查通过，已停止实现写入。未处置work finding/缺口/决策均为空；AC06独立终审、AC07冻结受影响门及AC08沉淀/归档/清理仍pending。SD-01冻结草案`attachments/003/work/t07-frozen-spec-delta.md` SHA256 d3b30ae50abe99fe1e8718285a1db8a1dbb0cd3d486ca58a3a9258c2b304b232。

2026-10-30 goal round 1：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 1 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-003/ag-examples | commit: 52c6e84462bd2fcee4c5718b325fbb2b943d69d7 | next: review`。

2026-10-30 pre-review work自查：在正式独立终审前发现verify_g10a仅核冻结snapshot身份，未逐次调用verify_source核实际.sdk-source。未削弱预算或支持域，提交fb6e79a2aa687cb4bef88ff65c8df729cab258fe补齐完整source/SDK/metadata preflight；受检SDK源码添加字节后在任何Cargo构建前具名拒绝，原字节恢复后check-only9/9通过。历史52c6e84及t06-work仍作未变功能证据，T06新包路由证据正在更新，故暂重开T06、状态executing/5完成，尚未启动独立final review、不计review修复周期。用户已明确授权只读子代理独立终审并继续合并/归档/清理；实现写入已再次冻结。

2026-10-30 work pre-review补证完成：`stage: work | plan_id: PLAN-003 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | base_commit: 8cfe3f0da2311b8a0d87803dff3d0152595d02f7 | code_commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | task_ids: T-06 | acceptance_results: AC01..05 complete | next_responsible_role: independent final review`。SDK受检源码实际篡改前置拒绝/恢复后9/9，SDK日志`D:/autostack/plan-artifacts/ag-examples/plan-003/sdk-negative.log` SHA256 221017e6ce3c12743215806651bd9650875090a59fb8cea19f0bc22179e38cd5、恢复收据`t06-sdk-restored/receipt.json` SHA256 d1064a9cdec921b15678f4fe3e721224024c4cdde3167ee46500fe132d689541。最终42文件ZIP SHA256 05e01f2e1e87a84f4b8e0daef1b8528774b64d1e8c617b79f639fc1ec1563ea9，121510B；新verifier入包后隔离A/B/repaired各9/9、11负控/byte manifest全部通过，`t06-sdk-ab/package-receipt.json` SHA256 4e8507bb7a0d7a30191632d71f4b10067873aea6218e6111dce298dcdd9bc38d。此为最终work包证据，取代t06-work包绑定；资源/原件/Auto/像素实现和SD均未变。树clean、实现停止写入、无已知work缺口；T07独立终审和T08..10冻结门/知识沉淀/清理pending。

2026-10-30 goal round 2（work入口自查补证）：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 2 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-003/ag-examples | commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | next: review`。

2026-10-30 independent final review R1：`stage: review | review_scope: final | reviewer_identity: /root/ag003_final_review (独立子上下文，用户明确授权；未参与实现) | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: needs_fix | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | reviewed_commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | base_commit: 8cfe3f0da2311b8a0d87803dff3d0152595d02f7 | acceptance_results: AC01 pass,AC02 partial(F01),AC03 partial(F02/03),AC04 partial(F03),AC05 partial(F01/02/03),AC06 needs_fix | findings: F-003-R1-01/02/03(P2) | pending_closeout_gates: T08冻结定向门/T09沉淀归档/T10guard清理 | next: work repair cycle1`。完整报告`D:/autostack/plan-artifacts/ag-examples/plan-003/review-r1.md` SHA25602a61a2b1055058ebc1b92260821a4fb993cc125967c6c17302ad9e40e2f2efa；摘要副本attachments/003/work/t07-review-r1.md。已核全部AC/V/S/SD，独立实际9/9、1456source/681SDK/479packages/29edges，源码/素材/许可/旧项字节与未变高风险面均过；不能用总体绿覆盖三项缺口。

F01：--only g10受未选中out/g09.zip与g11.zip旧runner检查影响。永久反例应覆盖单独/同时旧ZIP与selected/mixed缺runner，按selected路由全部前置。F02：普通scene六quad同z且分离，harness另施matrix重叠不能证明公开项目明确遮挡；须产品geometry实际重叠并经普通Storage/Host路径ROI及移除/反序近面控制验证。F03：所有成功路径只到tick1，tick2隐藏仅故障回滚，实际删除main显隐行后新鲜9/9仍过；须接受tick2隐藏/tick3恢复的状态和GPU，保存搬迁重开同样覆盖，重放原缺行反例变红。最小影响T03/T04/T05/T06重新开放，保留T01/T02；未变数值采样/原件/SDK/owner证据可复用，新布局/显隐与包绑定必须新验。

2026-10-30 goal round 3：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 3 | from: review | to: work | status: executing | outcome: needs_fix | worktree: D:/autostack/.wt/ag-003/ag-examples | commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | next: work cycle1`。

2026-10-30 work repair cycle1：`stage: work | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | base_commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | code_commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | task_ids: T03/T04/T05/T06 | acceptance_results: AC01..05 pass | findings: F01/02/03 closed in work | next_responsible_role: independent affected final review`。三finding→不变量→修复/永久case→当前结果/边界见`attachments/003/work/t07-repair-r1.md` SHA25688ddf135ad25bac73ca9ed307c8eceffe99a39f161394b4c111b1cc3eae38821。定向16/16；新normal public重叠4ROI/移除/反序控制、tick2隐藏/tick3恢复与重开、原独立缺显隐反例新鲜红/正常绿；9/9actualGPU/20sourcehash/7licensehash。三原件和旧10项/四锁/acceptance字节未改，预算和SDK边界未改。新GLB f9a8f156…9bee3，正常6raw62884B、alt后7raw63163B。实际onlyg10在旧G09/G11 ZIP均存在且无任何旧runner条件下A/B/repaired各9/9，11负控/实际manifest哈希全过；最终42文件ZIP SHA25650ac023e7aa02ff964a92be98b23eb6d2d7f7e93a7385c8407e5ec964a690f07，收据repair-r1-ab/package-receipt.json SHA2566ec0b7bf6346c54a0982fdd740338c0a611b83d7216c76c6f13217fa095af97a。当前6/10，树clean、实现停止写入，无已知work未闭缺口，独立复审/merge门仍pending。

2026-10-30 goal round 4：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 4 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-003/ag-examples | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: review`。

2026-10-30 independent affected final review R2：`stage: review | review_scope: final | reviewer_identity: /root/ag003_final_review (原独立上下文，未参与实现) | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-003/ag-examples | branch: codex/plan-003-dev | reviewed_commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | base_commit: fb6e79a2aa687cb4bef88ff65c8df729cab258fe | acceptance_results: AC01..06/V01..05/S01..05/SD01 pass | findings: F01/02/03 all closed | pending_closeout_gates: T08冻结受影响门/ff-only合入，T09规范/ledger/索引/归档，T10guard/恢复清单清理 | next: merge`。完整独立报告`D:/autostack/plan-artifacts/ag-examples/plan-003/review-r2.md` SHA256a59ea0b25f77bc1268c93777e0380e33661717b1c00109a11af5414b915ef721；SD冻结SHA2567cc5b4d6223b1e0babd96de95e1d504596701f834d336fce7bcd08cd3140611f。独立新鲜9/9、原缺显隐源反例新实际红、selected路由反例及正控、public scene重叠/同相机4ROI/移除近面/反序不变和重开tick2/3均通过，工作树clean/HEAD不变；其它R1未变源/SDK/原件/许可/采样/closure/owner证据明确复用。T07完成7/10，无未处置finding；pass不提前授权跳过merge-owned门。

2026-10-30 goal round 5：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 5 | from: review | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-003/ag-examples | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: merge`。

2026-10-30 merge prepared/landed/ledger_refreshed（r1）：冻结reviewed/content delivery均4816807835b484653c2c31b6fbfff9907aef1ebf，SD7cc5b4…未变。T08冻结门：unittest70（69pass/1既有skip），gallery11项/19入口/5锁、rustfmt/diff通过；独立R2当前check-only9/9及repair-r1-ab真实A/B/repaired各9与11负控的代码/harness/SDK/输入未变，按既定复用审计采用，不为换阶段重跑。新鲜Git对象逐产品源20hash、许可7hash及ZIP每成员hash实核，frozen-gate.json SHA25663b9a38672fdd7a48bb5b5246813326e81f966de951d266a1173e5289fe32422；R2runtime收据a90d8d0c…af18ac、repair-r1-ab包收据6ec0b7bf…af97a。code branch rebase master无需改写，guard clean；ag-examples/master以ff-only从8cfe3f0到4816807，无merge commit，原路径validate --all与公开CLI --inspect复验通过（landing-inspect.json SHA2560f8e036075ec9956173dd24c952dc6df09cb8c13641ff527776d38a0f38bba13）。旧10项/四锁/acceptance字节保持。

T09知识在同组auto-lang@codex/ag-003-specs从09cd2ebf2准备并以ff-only落地ff33292a1bc4ab018817953cdaaad5bafc263e95：新增docs/specs/auto-graphics/gallery-textured-models.md，更新overview/plans/GOAL-008，spec-index再生62projects且无Git语义diff。本次未改语言源码/Schema/generator，沿AGENTS CategoryA不跑根cargo/tests/docs_gen。spec-lint仍报既有design缺project.md一error及旧路径warning；worktree跨仓link因分组布局会误报，最终main布局单独核实，不伪称全局lint全绿。

派生ledger141→142，四新项AGEX-P003-SD-01/TESTS/REVIEW-R2/MERGE及既有GOAL-008，完整file/tags/schema；RegimeB guarded offline projection，无本会话spec工具，HTTP19999/api/specs返回{}而非ledger，无可达store writer。逐字节backup、原始JSON位置定点插入/修改、未触文本切片保留，删除四新项/恢复GOAL/version/section timestamps后对象完全等于backup；readback六section/ID/字段守卫通过。projection receipt SHA25666fa81c83d84ebc3a96e4ff5ef7e194146911056e560d8cdc8119c89368648e3，ledger finalSHA256951691355d75802680a0c275965a3c6f4089c2111ae5cb78036c27a8a8d55014；main既有其它docs WIP集合落地前后完全一致，未纳入、stash或丢弃。接下来实际归档并提交本仓docs，T10清理尚pending，不提前宣称cleaned。

2026-10-30 merge archive/worktree cleanup verified；artifact cleanup blocked：completion_kind delivered，归档docs提交2af6f1066357150606481afeb7a0f95f140ad35a，真实archive门（9/10、15个局部链接、代码祖先/线性历史）通过，收据merge/archive-gate.json SHA25620e7d797daf8620345faa767e9cb796e5735146ae366198d2e398e249bcbf875。两个工作树HEAD均已落地主分支且clean，新鲜Git Bash wt-guard各clean；路径resolve确认属于D:/autostack/.wt/ag-003后移除两个树/merged分支，空组已删除。交付ZIP与精确runner另存delivery/，EXE367条原路径映射/186个唯一内容逐hash另存executables/，manifest SHA256acdb6a8c9cd148e801fbd91bcf5e88d1497eb28f3e0d11c8c7b4c4f1f2cbed14。

最后T10缓存删除被exec_command自动审批/命令策略在执行前拒绝（blocked by policy），未删任何目录，未尝试其它删除方式。剩余两目录consumer/experimental/autographics-auto-driver/target（8961271455B）与t06-ab/target（4791167894B），合计13752439349B，全部467个PDB均在两缓存内。artifact根额外guard clean；原始源码/报告/图片/许可/ZIP与SDK均保留。用户需在文件资源管理器删除这两个精确目录后回复，才能只复核T10并完成；blocker收据cleanup-blocker.json SHA2565d50bfcded72074a4bb195b90f40929ef1928e424713ebdc771f1ea9a38518ac。

产物观察：本期ag-examples只有Python工具/模型内容/验收harness（Rust仅checks/g10a），auto-lang只有canonical docs/ledger；没有生产后端、依赖daemon或Vue bundle消费者需要重建/重启。本次不声称部署或OS人工通过。全AG/完整Gallery保持既定里程碑pending；知识仓根零Rust变更，沿CategoryA不跑根cargo t/tf/tv/tu/docs_gen。全局批收据已由原owner更新覆盖887/2026-10-29T15:53:56Z，本期不伪造新的批量绿报告。

2026-10-30 goal round 6：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 6 | from: merge | to: user | status: archived | outcome: blocked | worktree: removed and guarded | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: user (T10 cache removal only)`。host goal仍active，按规则第一次外部阻塞不提前标blocked；不标complete，等待用户解阻。

2026-10-30 goal round 7（等待审计2/3）：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 7 | from: user | to: user | status: archived | outcome: waiting | worktree: removed and guarded | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: user (T10 cache removal only)`。前一轮完成交付/归档/恢复副本，属实际进展，但最后清理被策略拒绝；本轮重读§10并只读核实两个精确target仍存在，无用户解阻回复。该项为同一外部阻塞的第二个连续goal turn，非进展，也非活跃进程的verified wait；未重试删除、未绕过策略、未重跑实现/验收测试。host goal保持active，T10和完成声明仍pending。

2026-10-30 goal round 8（等待审计3/3）：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 8 | from: user | to: user | status: archived | outcome: blocked | worktree: removed and guarded | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: user (T10 cache removal only)`。前轮只有状态复核/等待簿记，按目标规则归类no progress，非verified wait。本轮重读§10、确认两个精确target均仍存在且无用户解除阻塞回复；与round6/7为连续三轮相同外部阻塞。没有活跃工作/进程可等待，也不能在策略拒绝后换方式删缓存；其余交付/归档/恢复检查点已保存，无独立剩余工作。按host三轮阈值将goal标blocked，不标complete；用户手动删除清单两目录后恢复目标，仅核T10收尾。

2026-10-30 用户回复“已手动删除”后的T10复核：用户解阻意图已收到，但磁盘证据不满足关闭条件。两个原target仍完整存在，分别16222文件/8961271455B及8632文件/4791167894B，与删除前字节总数一致，467个PDB仍在；保留367条EXE映射/186个唯一文件及delivery ZIP/runner哈希复核通过。复核记录D:/autostack/plan-artifacts/ag-examples/plan-003/manual-deletion-recheck.json。未生成成功cleanup收据、未勾T10或声明goal完成；已请用户确认两个精确目录及资源管理器操作是否结束/报错，未重试策略拒绝的删除动作。

2026-10-30 merge T10 cleanup verified / PASS：用户再次确认目录删除完成后，独立复核两个target均已不存在，Plan artifacts下Cargo缓存target0、PDB0，回收13752439349B及其内467个PDB。保留EXE367条原路径映射/186个唯一内容逐SHA复核全部一致；最终delivery/g10.zip SHA50ac023e7aa02ff964a92be98b23eb6d2d7f7e93a7385c8407e5ec964a690f07及delivery/autographics-authoring.exe SHA844181264efe57684ede24e0eefc9b78cf5401922720be9179e0725c19e6dd4c完整。cleanup-receipt.json SHA256a22c54067e148c8e23faea259ae877cc9e6107169b9c1f78519966187c85cea2取代历史blocker；恢复manifest SHAacdb6a8c9cd148e801fbd91bcf5e88d1497eb28f3e0d11c8c7b4c4f1f2cbed14仍保留。只删除缓存，原始日志/图片/负控/SDK/源码/报告/ZIP完整保留。

清理后收尾审计：内容delivery4816807835b484653c2c31b6fbfff9907aef1ebf与知识deliveryff33292a1bc4ab018817953cdaaad5bafc263e95均仍为各自master祖先；两个Plan worktree/开发分支/空组均不存在；归档Plan与canonical G10a Spec实际存在，ledger142仍含四项P003记录与GOAL-008增量。独立R2报告SHA及冻结门收据绑定未变内容。保留runner不依赖已删除target即可公开--inspect当前G10a成功（retained-runner-inspect.json SHA2560f8e036075ec9956173dd24c952dc6df09cb8c13641ff527776d38a0f38bba13），主目录validate --all仍11项/19入口/5锁通过。生产产物观察仍无后端/daemon/Vue变更或待重建消费者；未重跑已通过的实现/发布门。

`stage: merge | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | completion_kind: delivered | outcome: pass | delivery_commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | canonical_commit: ff33292a1bc4ab018817953cdaaad5bafc263e95 | canonical: auto-lang/docs/specs/auto-graphics/gallery-textured-models.md (+overview/plans/GOAL-008) | ledger: v142, AGEX-P003-SD-01/TESTS/REVIEW-R2/MERGE | archive: docs/plans/archived/003-autographics-gallery-textured-models.md | cleanup: worktrees/branches/group removed with clean guards; target/PDB removed; linked EXEs preserved | pending_merge_owned_gates: none`。T01..10全部完成10/10，无本期剩余问题；G10b/G12/full Gallery/AG为既定后续范围，非本期未处置finding。

2026-10-30 goal round 9：`stage: goal | plan_id: PLAN-003 | plan_revision: r1 | round: 9 | from: user/merge | to: done | status: archived | outcome: pass | worktree: none; guarded cleanup and artifact retention verified | commit: 4816807835b484653c2c31b6fbfff9907aef1ebf | next: done`。此前用户报告删除但首次复核未通过的记录保留；本条以实际目录缺失和全部保留哈希完成解阻，不将用户意图替代完成证据。

## 10. 待澄清事项

无本期未决事项。T01..10全部完成；代码、独立R2、冻结门、canonical/ledger、归档提交、工作树/分支/空组清理和构建缓存/PDB回收均已核实。原策略拒绝的清理由用户手动完成，EXE/交付包/证据保留完整。G10b/G12/full Gallery/AG仍属后续里程碑。
