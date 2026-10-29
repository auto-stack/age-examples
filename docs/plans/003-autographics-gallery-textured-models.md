---
plan_id: PLAN-003
status: drafting
feature_name: AutoGraphics Gallery G10a纹理模型与UV
author: [Codex]
created_at: 2026-10-29
updated_at: 2026-10-29
plan_revision: 1
current_step: 0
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

用户2026-10-29授权“同时规划ag-examples的G10a后继计划，暂不实施”。本轮只本仓003/附件/索引及跨仓路线引用，不复制素材、生成GLB/PNG/Auto/scene、建树、编译/GPU/窗口/agent或发布。2D整链预算由[auto-ui/011](../../../auto-ui/docs/plans/011-autographics-g2-full-loop-budget-feasibility.md)独立认领；两份无互相完成依赖。

本仓基线`6e49ab945301f1bf1e40eb0112c980afc101aeeb`，[002已合入/归档](archived/002-autographics-gallery-sprites-and-frame-animation.md)，代码d1b4f9b、知识auto-lang 674871e2、清理/批门收据仍有待核记录。T-01核共享工具写者与已落地内容，不从status或current_step单独推断全部收尾完成。目前10项18入口/四锁，源码/PNG/许可严格绑定、包G09已有真实Auto/GPU A→B路径。

上游[005](../../../auto-ui/docs/plans/005-autographics-textured-models-and-uv.md)当前executing r3、T-03已闭合，唯一ui-005树；GPU/事务/consumer/最终审查合入尚待完成。r2经用户批准支持opaque双面；r3原件TANGENT先检但不加法线贴图，保留原始GLB。固定源已恢复3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0，见[005固定来源收据](../../../auto-ui/docs/plans/attachments/005/work/fixed-source.md)；本Plan不再把旧858清单缺失当成需换来源理由。来源/素材表与工具指纹见[规划合同](attachments/003/planning/g10a-content-contract.md)。

权威知识仍在auto-lang：[overview](../../../auto-lang/docs/specs/auto-graphics/overview.md)、[静态资产](../../../auto-lang/docs/specs/auto-graphics/scene-assets.md)、[PNG资源](../../../auto-lang/docs/specs/auto-graphics/sprites-and-image-resources.md)、[Gallery G09](../../../auto-lang/docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md)、[Gallery矩阵](../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)。005纹理Spec尚未交付的差异以Plan为提案，不能用候选接口证明本项已可运行；本轮不修改canonical Spec。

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
| T-01 | work | 用户启动、005实际delivery、002已落地且共享写者协调 | 核005/SDK/两锁/consumer/来源/owner/真实002收尾，建唯一ag-003树 | AC-01 | [ ] |
| T-02 | work | T-01 | gallery-g10a-contract：公开入口/schema/原件/材质/资源/计价/ROI/新锁/包，独立consumer整链先证 | AC-01..04 | [ ] |
| T-03 | work | T-02通过 | 原件与CC0来源清单、自制UV GLB/PNG/recipe、项目scene/Auto/alt与实际大小 | AC-02/03 | [ ] |
| T-04 | work | T-03 | 新锁/目录与阶段说明、G10 closure验证/许可/源码身份、测试及包runner路由V-01/03 | AC-02/04/05 | [ ] |
| T-05 | work | T-04 | checks/g10a+verify_g10a、public Auto/实际纹理UV与生命周期/负控V-02/03 | AC-03/04 | [ ] |
| T-06 | work | T-05 | 单ZIP离线A→B/坏件恢复/兼容/资源峰值与Ready来源审计、提交/SD草案V-04/05 | AC-01..05 | [ ] |
| T-07 | review | T-06 | 同树独立final review固定内容与005输入；merge门pending | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 冻结定向门/有效复用审计，通过才合本仓master | AC-07 | [ ] |
| T-09 | merge | T-08 | 本仓Plan归档，按SD沉淀auto-lang知识/ledger/索引并记实际partial范围 | AC-08 | [ ] |
| T-10 | merge | T-09 | Git Bash wt-guard clean后清本树/分支/空组，保本地恢复材料 | AC-08 | [ ] |

## 9. 复审记录

2026-10-29 new r1：`stage: new | plan_id: ag-examples/PLAN-003 | plan_revision: 1 | outcome: blocked | next: 等auto-ui/005实际delivery后用户启动T-01/T-02`。0/10，本轮只规划/素材身份读取，不建树/复制或生成资源/改工具/运行实际验收。G10a不等006/011，但不能用005 tip进行正式内容实现/冻结；G10b仍后继。

2026-10-29 文档预检：两份计划各0..10节、10个T/8个AC/5个V与S、work/review/merge职责、依赖/SD/来源边界完整；本批48个本地链接可解析，本仓编号唯一/取号计数一致。G10a六个固定来源文件长度/SHA与Git源commit只读复核一致。未执行probe/内容/CPU/GPU/实现测试，此结果不是独立final review或功能通过。

## 10. 待澄清事项

无新增产品决策。005仍在实施，实际delivery/schema/入口/支持域/runner/identity由T-01/T-02核准，不预填未来SHA；合法原件所需双面和切线边界沿005已授权r3，不自行删字段。阶段展示/closure表示按本文结果冻结最小工具接线，不能静默扩大为资源编辑器或动画。G10a失败用反例反馈引擎owner，不能抬预算、换当前素材或把纹理降级平色过门。
