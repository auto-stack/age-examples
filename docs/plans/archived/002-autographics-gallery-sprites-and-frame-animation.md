---
plan_id: PLAN-002
status: archived
feature_name: AutoGraphics Gallery G09精灵与帧动画
author: [Codex]
created_at: 2026-10-29
updated_at: 2026-10-29
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-004, ag-examples/PLAN-001]
affects: [ag-examples]
supersedes_spec_components: []
new_spec_components:
  - docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md
touched_goals: [GOAL-008]
---

# PLAN-002：Gallery G09精灵与帧动画

## 0. 变更摘要

在ag-examples独立认领G09两个必需子入口：`g09/atlas`图集采样/透明/翻向，`g09/character`真实Auto角色idle/run/jump/fall联动。包含自制小图、来源/许可/派生身份、目录/按项锁、公开启动、无窗口真实验收及两入口同一单项ZIP离线A→B。不做引擎能力；硬等auto-ui/004实际交付合入后才实施。

## 1. 目标

- 新增C09一个逻辑项、两个2D必需入口，目录从9项16入口变为10项18入口；G10/G12仍未交付，首12项尚未完成。
- 普通用户通过gallery公共launch/Run操作，真实Auto选择帧与flip；采样图可判透明/层序/颜色/UV，角色四状态以可辨识姿态呈现，不用数字标签或日志代替画面。
- 小型自制PNG及完整项目可编辑/保存/重开；坏帧、坏图/尺寸/身份、源漂移与错runner必须受控拒绝，补齐正确内容后同入口恢复。
- 保持G01..08/G11全部原锁、项目/资产、acceptance字节；只补通用工具的scene/5、PNG与sprites2d支持，验收不能反向升级旧项。

非目标：引擎/SDK/renderer/Play修改、G10纹理或节点动画、Kenney角色转换、正式2D关卡/敌人AI/收集胜负、声音/HUD、3D billboard、Web/移动/生产AutoUI融合、远端发布/网站部署。上游缺口带反例反馈004 owner，不在内容仓复制Rust游戏业务。

## 2. 架构方案

内容仓持Auto/scene/PNG/制作说明/许可/README与通用目录/验证/包路由。normal launch仅传受检公共CLI参数；验证适配可用public Storage→SourceSnapshot→Host/Play→SurfaceRuntime capture，正常运行不依赖checks/probe/private接口。真正状态机/运动/选帧在main.at，Rust适配只投递有限输入并观察状态/像素。

唯一实现/顺序复审树拟`D:/autostack/.wt/ag-002/ag-examples`，分支`codex/plan-002-dev`；从实施时核实的ag-examples/master创建，主检出只Plan簿记。固定引擎consumer只读，自有SDK准备/target/报告目录，不共用ui-004/ui-005。禁止junction/symlink，移树必须先`bash D:/autostack/wt-guard.sh <tree>`输出clean；Git Bash路径不识别时改用同脚本的`/d/autostack/wt-guard.sh`等价路径，不能用“git树干净/普通remove成功”替代reparse扫描。

## 3. 技术栈

已核存在：`tools/{gallery,verify_packages,verify_g11}.py`、`tests/test_gallery.py`、`checks/g11/gallery_runtime.rs`、`catalog/index.json`、`engine-locks/auto-ui-002.json`、`examples/g11-runtime-objects/{example.json,README.md}`。当前gallery只接受scene/2..4及GLB，VALID_APIS无sprites2d；包路由也没有G09，必须逐接缝适配，不能只填目录。

拟新增（尚不存在）：`examples/g09-sprites-and-frames/{example.json,README.md,atlas/,character/}`，每入口scene.agscene/main.at/main-alt.at和本地assets；`engine-locks/auto-ui-004.json`；`checks/g09/gallery_runtime.rs`、`tools/verify_g09.py`；`previews/g09-sprites-and-frames/acceptance.json`（小型摘要）；每图`licenses/<sha>.LICENSE`。具体公开签名/selector以004实际delivery为准，T-02冻结等价准确路径/参数。

## 4. 需求分析与背景调查

用户2026-10-29明确授权“现在先规划ag-examples/002＝G09，整理示例、素材及验收合同”。本轮仅本仓取号/Plan/规划附件与相关引用，不建实施树、不生成素材/源项目、不改工具/引擎、不运行窗口/GPU/Cargo/agent、不发布远端。批准的是规划，不是自动实施。

现有ag-examples master `15498109fcb917eaa129787ecf81fabda7251171` clean；[001已归档交付](001-autographics-gallery-runtime-objects.md)，内容合入`cb4e23cfb3840f2fa9e822b19cf474b7d8a309be`，后续Spec/ledger/归档/清理簿记进入当前HEAD。当前9逻辑项/16入口，G11固定auto-ui/002，根861/875/002三锁保持。

auto-ui调查HEAD `207e4bff8d20bab28cab88a9d99ff17ebaa48e8a`，[004](../../../../auto-ui/docs/plans/archived/004-autographics-public-images-and-sprite-frames.md)在本轮核对期间由reviewed转为archived/delivered：实际代码交付`e0fce13810f9e1af28182950d62cfce8722aa30a`已进入master（调查时新HEAD `17ff63942d9d12c085deb203142f808c74bfc34b`），SD/ledger v134已落地，清理收尾仍在另一owner继续。交付与reviewed 0e6e361的experimental树一致，不能拿review候选代替实际delivery SHA。已发布公共合同见[图片与精灵Spec](../../../../auto-lang/docs/specs/auto-graphics/sprites-and-image-resources.md)：sprites2d/profile20/109、scene/5、ag_sprite_frame/slot/bound及有限PNG。T-01仍须核冻结门回执/consumer/runner/SDK与实际输入，不能由archived或进度勾选单独推断；本轮不接管其清理。最新来源/各文件SHA及素材合同见[规划附件](../attachments/002/planning/g09-content-contract.md)。

知识权威暂在auto-lang：[overview](../../../../auto-lang/docs/specs/auto-graphics/overview.md)、[基础Gallery](../../../../auto-lang/docs/specs/auto-graphics/gallery-basic-six.md)、[G11消费](../../../../auto-lang/docs/specs/auto-graphics/gallery-runtime-objects.md)、[Gallery矩阵](../../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)、[G2-08分母](../../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)。本Plan SD路径以现有知识仓为根；merge沉淀新增消费知识，本轮不改canonical Specs/搬迁全部历史。

## 5. 详细设计

### 5.1 硬前置与首任务

T-01同时满足001已交付与004实际delivery：004独立review/merge-owned门完成、引擎已合auto-ui/master、确切SHA/两锁/SDK闭包/identity/runner构建与消费说明可核。work完成、review pass、候选consumer或master仅有Plan簿记都不够。004欠缺则本Plan保持drafting，准备文档不算实施；不等待005/006。

T-02先形成`attachments/002/work/gallery-g09-contract.md`，复核上游已交付public CLI（004已交付`--behavior-api sprites2d`）、scene/5字段/PNG域/编辑命令、frame与flip、Pause/Step/Stop/新Run默认值和实际价格。用临时自制图在独立consumer整路径试验两入口，冻结场景坐标、tick序列、像素ROI与独立期待值；同时证实character motion+action/grounded+一次sprite setter在32credits内。若不足或公共入口不支持必需内容，保留反例回new/上游，不能用Rust选状态、删fall/flip或抬预算。

### 5.2 示例与素材合同

规划附件是本节细化，不建立第二套任务清单；冲突以本Plan §5..8为当前合同，修改语义须增revision。

- **g09/atlas**：3帧非对称自制RGBA图，包含左红右蓝、独立帧标记、透明及半透明区域；通过Auto固定tick换矩形/flip，棋盘/平色背景揭示alpha和命令层序。放大到非1:1视图验证nearest/clamp，镜像只改UV。`main-alt.at`改变帧停留周期（如8→4 ticks）导致相同输入/采样tick真实画面不同，不能仅改标题。
- **g09/character**：一个2D公共角色、平地/墙/平台与跟随相机，使用自制5格角色图（idle1、run2、jump1、fall1）。真实Auto由输入/角色垂直阶段选择姿态、fixed tick选run格；左右运动决定flip，停止保留最后方向。idle/run/jump/fall图形轮廓必须可辨识，不能只换颜色/数字。上升与下降使用不同帧，空中不得继续run；触地回idle/run，松手不滑动。相同输入的碰撞/最终支撑不随帧/flip改变。alt只调合法run cadence，四状态/方向规则保持。

自制素材不等于正式游戏美术，不从缺失858清单推造Kenney原件身份；未来游戏角色转换仍属后继工作。允许引擎诊断fixture作临时可行性输入，但产品图必须在本仓具备明确作者/来源/许可与可复现制作源/配方，不能当作最终角色美术复用声明。atlas也必须在Auto app_start声明组合profile要求的合法静止角色/地面/运行相机，图集叶可与角色叶分开；不能把sprites2d误当成不需character/camera配置的轻profile。该约束已从004源码character2d_v1.at::_ag_char_freeze（未bind即error25）和sprite_frames/main.at观察到，T-02按实际delivery确认。两入口PNG运行域沿004：8bit RGB/RGBA、无交错/无APNG，边长<=2048、单raw<=8MiB、解码<=16MiB；最终按004实际交付核对。目标仅两种原始图身份（同图跨项目复制不算Registry新身份）、默认必要资源总量<=1MiB；生成前无真实文件/SHA/压缩包大小，不能填伪hash。具体图与manifest在T-03制作测量，超目标先解释回new，不删必需姿态。

本期新自制两图采用CC0-1.0并附完整许可/真实制作来源；本轮没有生成或发行图像。每图记录作者/许可原文/源或制作配方与工具版本/导出参数、原始与派生SHA/长度/尺寸/色型/帧表；每入口项目`assets/<sha>.png`和同SHA许可完整随包。无网络下载/制作源大包依赖；运行ZIP至少包含所有实际运行字节与必要许可，制作源/配方单独随小文件保存，不借用生产者目录。

### 5.3 工具、身份与目录

G09新按项锁只指004实际交付SHA/SDK/两Cargo锁/stack/源identity与实际runner SHA，非根锁严格绑定两个入口全部实际消费的scene/Auto/PNG/运行帧配置（含alt）与许可清单；只绑定main.at不够。许可文件位于仓根licenses，T-02须冻结受检root-relative license_sources或等价逐文件hash清单及T-04消费校验；禁止把../licenses逃逸路径塞进现有example-relative sources。仅检查许可文件存在不够。验收空oracle、漏入口/漏必需case、错runner/旧报告/源或图漂移不得Ready。10项18入口只是完整通过后的结果，不能先标Ready再补证据。

扩展gallery.validate_scene按schema/锁能力明确处理scene/5 PNG的宽高/format/长度/SHA与sprite frame引用；保留旧scene2..4/GLB的拒绝边界，不能全局任意允许PNG字段。更换format但保留后缀、错误尺寸/帧、非regular/路径逃逸/链接均拒绝；相同SHA异声明不能被缓存掩盖。selector从实际交付核对后加入sprites2d；normal launch只公共CLI，不发probe/私有Host旗标。

package维持一个G09 ZIP含atlas+character与两类图/许可/按项锁/过滤catalog/启动工具，sha去重不能丢一个入口所需文件。verify_packages补显式G09 runner路由（建议`--engine-g09`或等价按项锁选择）、`--only g09`独立执行；不能依赖旧861 runner才能验新包，也不能缺新runner自动跳过。现有verify_g11式adapter可复用结构，但必须本项真实source/PNG/identity和ROI，不能改名复制绿报告。

### 5.4 事务、离线与保持面

两个项目分别公开打开/Run/Pause/neutral Step/Stop、新Run；Pause帧不推进，Step只一逻辑步，Stop回编辑默认帧，fresh Run回Auto初始状态。资源/坏输出/prepare错误不发布半组，位置/相机/帧/flip全旧或全新；具名故障后Stop/修复再Run可恢复。动态slot/旧代次/20轮底层纹理owner的上游不变证据可严格绑定004复用，本项至少演示受检一实例sprite更新/销毁后模板默认恢复与旧句柄拒绝（放atlas有限Auto控制变体）；无需重复建设G11完整玩法。

离线A→B必须从实际单项ZIP与固定独立引擎closure，在与生产者路径隔离条件下验证两入口真实Auto/实际像素、保存、关闭、重开后再运行；`--inspect`/静态hash只作辅助，不能冒充帧动画在B成功。执行验收工具的构建依赖可放独立测试目录，公开使用包不能要求用户编译checks。坏PNG/缺许可/脚本漂移/错锁各非零拒绝，恢复精确字节后同入口可用。引擎包可单独固定带入，明确列出离线所需文件，报告运行内容/源码/压缩ZIP/引擎各自实测字节，不把引擎大小算进1MiB素材目标。

G01..08/G11原内容/三锁/acceptance不改；共享工具受影响旧case可复现约1/10抽样，新AC全部必要正反例必跑。不可因工具适配重打旧项验收/升级引擎；如确需变更旧内容，应回new显式说明。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target（auto-lang知识仓） | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md | 无G09消费合同→双入口/公共Auto选帧/自制PNG/许可与来源/严格身份/离线/10项18入口/平台界限 | Gallery C09落地，非引擎规范重写 | AC-01..05 |

不改004引擎规范，仅以精确delivery回链其支持域；知识索引与overview/plans关联在merge按SD追加，不批量改现有Spec正文。

## 6. 测试设计

`tools/verify_g09.py`/`checks/g09/gallery_runtime.rs`由T-05建立。实际验证入口为`python tools/verify_g09.py --engine-root <PLAN-004固定consumer> --runner <锁定runner> --runner-sha <锁中SHA> --out <独立本地证据目录>`，并分别使用`--no-write`与`--check-only`；包门由`python tools/verify_packages.py --only g09 ...`执行。T-05修复轮对GPU姿态像素/负控做定向复验，不重跑全套Gallery/AG；该全量门仍留在计划里程碑。

| V/必需补充case | AC/owner_stage/启用任务 | 真实路径/代表输入 | 区分性oracle与关闭条件 | 覆盖边界 |
|---|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/04 | 004 delivery锁→catalog/scene5/PNG/许可/公开CLI；错002runner、错schema/format/尺寸/SHA/越界帧、漏入口、空oracle/缺case、漂移后旧acceptance | 正控两入口可选；每个错误非零/具名拒绝，无静默降级/跳过；恢复原字节Ready可重验 | 静态结构不能替代像素；旧profile保持 |
| V-02/S-02 | AC-03 work T-03/05 | atlas真Auto帧0/1/2、flip0/1、透明/半透明/层序/非整比例放大、alt cadence | 独立CPU像素/alpha合成期望与GPU多ROI/帧序对应；冻结frame/去flip/去alpha对照必红还原绿，不能靠报告字段改变 | nearest/clamp支持域，无滤波扩展 |
| V-03/S-03 | AC-04 work T-03/05 | character真实输入 idle→run-a/run-b→rise→fall→land，两向/松手/墙边/相机跟随、alt cadence | 各姿态新鲜GPU捕获的多点像素与解码PNG独立期望、Auto状态/同tick位移相符；左右run与idle验证镜像；wrong-air-run、反向与旧截图复用对照红；改帧不改碰撞轨迹/支撑 | 不是完整G2关卡、无敌人/计分 |
| V-04/S-04 | AC-03/04 work T-05 | Pause/neutral Step/Stop、新Run；sprite实例销毁/同槽新代/旧handle；候选图失败 | 帧冻结/一步/初值恢复、旧代拒绝、新代默认；候选失败位置/相机/帧全last-good，修复后真Run可恢复；上游owner复用绑定清楚 | 不强制重跑004全套20轮/GPU owner，未变可复用 |
| V-05/S-05 | AC-05 work T-06 | 单ZIP两入口，固定引擎包隔离A→B，坏PNG/缺许可/源漂移/错锁/补齐恢复；旧项受影响抽样 | B实际Auto+GPU+保存/关闭/重开再运行；包manifest每文件SHA实核，二入口均非0selected；旧内容/锁/acceptance字节不变 | 仅Windows x64，非跨端/远端发布；inspect/hash不足以闭合 |

每case写实际来源SHA/输入tick/窗口less尺寸/ROI/容差与可观察期望，正反/源变异运行结果有exit与非零选择数；坏case导致整体非零，不能在汇总里标pass。新增必需V/S全部覆盖，旧面只变更相关∩约1/10可复现seed抽样，全量Gallery/AG留里程碑pending。

work自查→同一内容树独立上下文最终review→merge冻结受影响门。用户未指定模型/agent，不新建第二review树；review pass显式merge-owned门pending。OS输入/置顶/抢焦点自动化继续暂停，不调用窗口helper/probe；公共启动argv/实际公开loader/无窗口真实GPU证明本项路径，不宣称新增OS人工实测。只管理本次PID、GPU机器单实例。根引擎/语言/生产UI零源码改动，不跑根cargo t/tf/tv/tu/docs_gen或全AG。

原始图片/日志/探针输出/consumer交付副本放本地`D:/autostack/plan-artifacts/ag-examples/plan-002/`，attachments只md契约/摘要；运行资源PNG属产品素材，按小资产政策进examples/assets，不以“证据”名义规避目录政策。小型acceptance摘要入库，原始截图/录屏不批量入库。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 004实际交付/SDK/两锁/runner/consumer与本仓唯一树已核，T-02整链预算/支持域成立；不写引擎 |
| AC-02 | work | 10项18入口结构/按项锁/scene5 PNG/完整来源许可与严格acceptance/公共CLI，V-01；旧9项字节保持 |
| AC-03 | work | atlas透明/采样/层序/帧序/flip/alt真实像素敏感，生命周期/失败/实例对照闭合，V-02/04 |
| AC-04 | work | character四状态/左右/松手/落地与真实Auto motion/camera同tick，碰撞独立、Pause/Step/Stop/新Run正确，V-03/04 |
| AC-05 | work | 两入口同ZIP、素材实测身份/大小、独立离线A→B真运行保存重开、坏包恢复/兼容与V-05；Windows边界明确 |
| AC-06 | review | 同树独立核AC/V/S/SD/许可/完整source binding/包/公开路径/遗漏与warnings/fmt，无未处置finding，merge门pending |
| AC-07 | merge | 冻结内容提交/固定004输入，受影响门/新必需对照/复用审计通过后合ag-examples/master；全量里程碑pending |
| AC-08 | merge | 本仓Plan/复审/归档、SD/ledger/索引沉淀，实际guard clean后清树/分支/空组及恢复收据；不抹掉其他路线WIP |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与实际改面 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动、004实际delivery、001已交付 | 核实际输入/owner/master/三旧锁与内容hash，建唯一ag-002树，冻结只读consumer | AC-01 | [x] |
| T-02 | work | T-01 | gallery-g09-contract：两入口/素材/帧表/价格/坐标tick/ROI/新锁/CLI/包布局，临时图整链先证，不足回new | AC-01..04 | [x] |
| T-03 | work | T-02通过 | 制作两个自有PNG/制作源或配方/逐SHA许可与帧清单；两项目scene/Auto骨架，实际大小测量 | AC-02..04 | [x] |
| T-04 | work | T-03 | catalog/example/新锁、gallery schema5/PNG/selector/身份门、测试与包显式runner路由V-01 | AC-02/05 | [x] |
| T-05 | work | T-04 | 两入口main/alt/README、checks/g09+verify_g09真Auto+GPU/生命周期/负控V-02..04；R1修复加入八种姿态的GPU像素比对与旧帧/空中run反控 | AC-03/04 | [x] 定向复验18/18，wrong-air-run及旧idle复用均产生像素不匹配 |
| T-06 | work | T-05 | 单ZIP离线A→B/坏包修复、旧项定向兼容/identity、Ready与许可完整审计/提交/SD草案V-05 | AC-01..05 | [x] 新ZIP 31文件；A/B各18/18，PNG/许可/锁破坏拒绝且精确恢复通过 |
| T-07 | review | T-06 | 同树独立review固定内容commit+004锁/消费闭包，merge门pending | AC-06 | [x] 独立R4 final pass，审查提交`d1b4f9baf6f83575af4c669efa9b17f507d9003d`；R2/R3旧结论已由后续收据标记superseded |
| T-08 | merge | T-07 pass | 冻结受影响门/有效复用，通过才合本仓master，无上游引擎写入 | AC-07 | [x] R4审查后的修正提交`d1b4f9baf6f83575af4c669efa9b17f507d9003d`已ff-only落到ag-examples/master；主检出复验通过 |
| T-09 | merge | T-08 | 本仓归档/交付SHA、既有知识仓SD/ledger/overview/plans索引按owner规则沉淀 | AC-08 | [x] auto-lang/master=`674871e2a3bcc1a9cf594ac7446f3c1d1129ecbb`，v139台账与SD-01/overview/plans/GOAL-008已ff-only落地；独立复核及范围守卫通过 |
| T-10 | merge | T-09 | Git Bash成功执行wt-guard clean后清唯一树/分支/空组，保必要本地恢复材料 | AC-08 | [x] worktree/branch/空组及artifact清理完成；清理收据已核验 |

## 9. 复审记录

2026-10-29 new r1：`stage: new | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: pass | next: 用户启动work T-01核004实际交付输入/门与consumer，再T-02`。合同起草完成不是功能验收；0/10，未建树/生成图/修改示例或工具/运行上述测试。001已交付；004在本轮由reviewed转为实际delivered（e0fce138），已更新归档/Spec引用，T-01仍负责消费身份/冻结门与owner核验，不等005/006。新目录/资源/夹具为未来产物，不预填runner/素材SHA。

2026-10-29 合同预检：0..10节、10个T/8个AC/5个V与S、职责/依赖/SD引用、两个必需入口/10项18入口算术、必需角色/相机配置与许可根路径身份接缝检查通过；本批17个本地链接可解析，11个基线文件指纹未变，本仓本地号唯一/next003。004并行交付后链接已改归档，实际e0fce138是master祖先且experimental树与reviewed 0e6e361零diff；未将此只读检查冒充冻结门/runner消费验收。此为文档预检，非实现测试或独立final review；新素材与验收命令尚未执行。

2026-10-29 work T-01（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: progress | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: auto-ui delivery e0fce13810f9e1af28182950d62cfce8722aa30a (ancestor of master a226962eae3caf319ebe3e1a2b91ed380eab40cb; final review 0e6e361 pass; archived merge pass and cleanup receipt present); auto-lang delivery dc2820437; PLAN-001 delivery cb4e23c (ancestor of this master) | task_ids: T-01 | blockers: none | next_responsible_role: work (T-02)`。T-01：PLAN-004归档记录含final PASS、delivery e0fce138与wt-guard clean清理收据；auto-ui的experimental consumer subtree在e0fce138与当前master逐字节相同、无本地改动，故后续只读绑定此交付输入。归档review绑定1432文件identity、681 SDK files/17 packages及两Cargo.lock，最终consumer内17项测试与identity gate均通过；PLAN-001已交付且其cleanup已归档。本仓当前master df4e4f0；原Gallery基数仍为9逻辑项/16入口。三把既有锁SHA-256：engine-lock.json `73e8d724…6bf28754`、engine-locks/auto-ui-002.json `99d92326…5c7591c6`、engine-locks/plan875.json `3b667d52…77d4e55f`；catalog/index.json `52113e30…aa9ccd6`；G11 acceptance `2e692f3f…92817c272`，G11 example/README/main/alt与2D/3D scene源哈希均记录（未修改）。唯一工作树已建立并验证干净；auto-ui主检出有不相关docs WIP，但004交付源目录干净，读取consumer不触碰该WIP。当前门只确认交付源和归档消费收据；T-02须在独立artifact consumer重新冻结SDK/runner身份并试跑整链，不能沿用旧runner SHA或计划候选SHA。校验摘要：`docs/plans/attachments/002/work/t01-baseline.md`（13个文件SHA-256均逐一比对，摘要SHA-256 `c75c4a84781670ec8321856e2e4b52b8240bde7aa940688f31c365728176562e`）。

2026-10-29 goal round 1：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 1 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: work`。

2026-10-29 work T-01 解阻检查（r1）：上条T-01记录仅证明工作树、计划基线与上游归档收据；在冻结消费包前运行`python tools/verify_source.py`，exit 1，`tools/verify_plan004.py`报缺失`autographics-auto-driver/research/authoring-native-7624.agscene`。PLAN-004 `research/plan004-identity.json`仍将该文件列为1432-file identity的一部分，预期SHA-256=`18ef9a0ee6ea4fa38a37840e4a5d3d4d58579a5268d17b0dde18caa44287cd54`；文件不在e0fce138交付树/当前master，`rg --files --hidden D:\autostack`也无副本，不能重建原字节。故回退T-01勾选/current_step=0；T-02依赖此门，未创建runner/consumer、未改auto-ui或运行Plan实现测试。工作树保留且干净，仍在唯一指定路径。需要auto-ui范围决策：修复交付source/identity使`verify_source.py`恢复通过，或由上游owner先完成该修复。`docs/plans/attachments/002/work/t01-baseline.md`（13项锁/内容哈希逐一核验；摘要SHA-256 `c75c4a84781670ec8321856e2e4b52b8240bde7aa940688f31c365728176562e`）；失败证据为`docs/plans/attachments/002/work/t01-consumer-blocker.md`（SHA-256 `17f676be35ab627d00edabcd37bcabe67218fc4968def6ca619bfbe2d0850520`）。

2026-10-29 work T-01：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: blocked | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | task_ids: T-01 | evidence: python tools/verify_source.py exit 1; attachment t01-consumer-blocker.md sha256 17f676be35ab627d00edabcd37bcabe67218fc4968def6ca619bfbe2d0850520 | blockers: upstream PLAN-004 consumer identity is not reproducible from delivered source | next_responsible_role: user/upstream owner`。

2026-10-29 goal round 2：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 2 | from: work | to: work | status: executing | outcome: waiting | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: user`。

2026-10-29 goal round 3：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 3 | from: work | to: work | status: executing | outcome: waiting | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: user`。恢复审计重查当前tree、identity与交付输入后，§10的上游scope决策仍未获答复；可用本地证据不含缺失fixture，继续T-02将绕过PLAN-004已声明的identity gate。本轮只追加等待收据，不改实现或运行检查。

2026-10-29 goal round 4：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 4 | from: work | to: work | status: executing | outcome: blocked | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: user`。再次实测缺失fixture仍不存在，`python tools/verify_source.py` exit 1；相同上游交付身份阻塞已连续三轮无用户scope决定。精确解阻动作仍为：授权扩展范围修复/复核auto-ui PLAN-004 source identity，或等待auto-ui owner发布能通过`verify_source.py`的交付。

2026-10-29 work T-01 恢复（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: progress | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: PLAN-004 delivery e0fce138; identity fix 0261ae9; SDK 7b987ca8; auto-lang dc2820437 | task_ids: T-01 | evidence: original and fresh consumer source verification pass; controls reject edit/delete/unlisted/wrong-pin | blockers: none | next_responsible_role: work (T-02)`。原路径`python tools/verify_source.py` exit 0（1431 identity hashes、681 SDK files、479 packages、29 path edges、forbidden=0）；`python tools/verify_plan004.py --controls` exit 0（修改/删除/任意未列/错pin拒绝，PID探针忽略）。fresh consumer `D:/autostack/plan-artifacts/ag-examples/plan-002/consumer-plan008-r2` 的`python tools/verify_source.py` exit 0且parsed identity files map与原路径相等。原路径manifest字节hash `e95648b3…` 与consumer `f59502b4…` 不同（JSON序列化不同，文件映射相等）；按各自运行验证结果绑定输入，不声称字节相同。摘要`docs/plans/attachments/002/work/t01-unblocked-verification.md` SHA-256 `9642093d2797e3a8c7ac350b7466fa69a4df94a774ecb7328130593a44b2b0a3`。T-01 closed；T-02负责在此consumer构建隔离runner并冻结真实runner SHA/消费门。

2026-10-29 work T-02（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: progress | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: PLAN-004 identity fix 0261ae9dacf786beb6dceb630be6af267f242625; consumer plan004-identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb | task_ids: T-02 | evidence: isolated native runner SHA c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4; probe exit 0; 31/32 pass and 33 returns QueryBudget | blockers: none | next_responsible_role: work (T-03)`。契约与复跑细节：`docs/plans/attachments/002/work/gallery-g09-contract.md` SHA-256 `53220aef63e07dec75a18fe0c62d6e9e8ee19c92546e56c581092e33f8c61b7`。公开 selector 为`--behavior-api sprites2d`（与`--behavior`配对，`--open`载场景）；测试以 Storage→SourceSnapshot→Host/Play→GPU ROI，不做窗口/UI自动化。160×32 RGBA8、5格临时PNG，经scene/5保存重开；tick2 主/alt分别取frame x32/x64且flip改变左右色，角色31 credits包含move(26)、动作读(3)、grounded(1)、sprite setter(1)，32过/33被API QueryBudget拒绝。T-02完成，T-03开始正式PNG、许可与两项目骨架。

2026-10-29 work T-03（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: progress | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | task_ids: T-03 | evidence: deterministic atlas/character PNGs (258/735 bytes), actual scene+Auto consumer smoke exit 0, full CC0 per SHA | blockers: none | next_responsible_role: work (T-04)`。摘要`docs/plans/attachments/002/work/t03-assets.md` SHA-256 `97f1e6c2c9fa456aca234c5b2267aeeb335a58528874c3897de9b9be45b1ed41`。两图/manifest/许可完整文件哈希、帧表、实际 GPU ROI、角色运动和预算结果均见摘要；素材在两个独立scene/5项目内，产品Ready仍由后续严格路由/验收门决定。T-03完成，T-04开始catalog/example/按项锁与严格身份/许可适配。

2026-10-29 goal round 5：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 5 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: work`。

2026-10-29 goal round 6：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 6 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: work`。

2026-10-29 goal round 7：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 7 | from: work | to: work | status: executing | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | next: work`。

2026-10-29 work T-04..T-06（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: 5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae | dependency_revisions: auto-ui PLAN-008 identity fix 0261ae9dacf786beb6dceb630be6af267f242625; PLAN-004 fresh consumer identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb; runner c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4 | task_ids: T-04,T-05,T-06 | evidence: Gallery tests 60 pass/1 pre-existing skip; validate 10 IDs/18 entries; acceptance 16/16 oracles and 16 source hashes; final ZIP 31 files/75,614 bytes SHA-256 0b6915d4c9a8cc97f06ff471d768edb339b14c2e040ead4c52cd2a0be3982900; offline A/B each 16/16 actual Auto/GPU oracles; PNG/license/lock/source tamper refused and exact repair passed | blockers: none | next_responsible_role: final review (T-07)`。正式 acceptance 的fresh `--check-only` exit 0，receipt `D:/autostack/plan-artifacts/ag-examples/plan-002/t06-check-final2/receipt.json` SHA-256 `f5624d41c89016f740659d6b44f218e704cb5cf804934837aa960f02f4ef1414`；最终包A/B收据分别为`D:/autostack/plan-artifacts/ag-examples/plan-002/t06-final-ab5/A/receipt.json` SHA-256 `b01fd722cb29664460138e20fe983a887e7f7759a495b2ee9349dfe5d3a48c6f`与`.../B/receipt.json` SHA-256 `2eb178f31236f877b3e90e599e65fc396af6e15942ef2f9354c7b543b30066e2`。T-06首轮最终包复验暴露角色实时播放触发auto-Pause的竞态及汇总器未传播A/B失败；适配器现于每个动作tick入队后立即请求Pause，包门也会将runtime失败非零返回。最终代码重跑A/B通过。收据绑定PNG、两个完整CC0许可、选定引擎锁和行为源；逐文件ZIP manifest复核通过，源/图/许可/锁恢复后均重新验证通过。许可字节统一为LF；提交后的G09 acceptance源哈希与Git对象一致。旧Gallery静态验收及G01/G07包路由保留用例通过；旧示例/三把原锁未改。T-04/T-05/T-06完成；Plan work-owned AC通过，无未处置实现Finding；独立review与merge-owned门仍待T-07/T-08。

2026-10-29 goal round 8：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 8 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: 5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae | next: review`。

2026-10-29 review r1（final）：`stage: review | review_scope: final | reviewer_identity/limitations: 同一实现会话；未另开独立review会话，按主Plan、固定提交、源码、上游复用证据与新鲜实测重建结论 | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: needs_fix | worktree_path: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | reviewed_commit: 5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: auto-ui PLAN-004 content 0ee5ad0747ec3bb67e1288401fcc31daf3901c6e + identity fix 0261ae9dacf786beb6dceb630be6af267f242625, runner c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4, identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb (1431 files); PLAN-001 cb4e23cfb3840f2fa9e822b19cf474b7d8a309be; auto-lang Spec baseline dc28204370eded3aad203ef4f53a8c3dc89c4126 | spec_inputs: overview 4c7fec8c…, gallery-basic-six dac05502…, gallery-character-and-cameras e42edf7c…, gallery-runtime-objects 583abcd3…, sprites-and-image-resources a3a6a108…; new target absent at baseline; GOAL-008 exists | acceptance_results: AC-01 pass, AC-02 pass, AC-03 pass, AC-04 partial, AC-05 pass, AC-06 needs_fix; V-01 pass, V-02 pass, V-03 partial, V-04 pass via G09 lifecycle/stale-handle oracles plus exact locked PLAN-004 fail_resource/last-good/recovery evidence, V-05 pass | pending_closeout_gates: T-08 affected frozen regression/package A-B gates; T-09 canonical Spec/ledger/index; T-10 clean guard and unique worktree cleanup; full Gallery/AG remains Plan milestone pending | findings: F-PLAN-002-R1-01 (major, original verification coverage gap, AC-04/V-03/T-05; T-06 dependent evidence reopened) | evidence: fresh `verify_g09.py --check-only` exit 0, 16/16 oracles (atlas 9, character 7), 16 source hashes, 2 license hashes; receipt SHA256 f5624d41c89016f740659d6b44f218e704cb5cf804934837aa960f02f4ef1414; acceptance SHA256 f8b96dd376a262df888b08efd30f5d0846891fb662ef0e7d5b9faf764c16dda2; T-06 tests/ZIP/A-B receipts retained in work record; frozen SD-01 `attachments/002/work/t07-frozen-spec-delta.md` SHA256 5d176e8e4018854007da06213f9d1f8b4a84a4ae6bd05ce69b6f2bb1ac3ecf34; findings/review package `attachments/002/work/t07-review.md` SHA256 3cfc4d106e21ee8aa8b490b7940d2dbeb0bd9f372abbabec77433e73427c63db | next: work (T-05/T-06)`。

F-PLAN-002-R1-01 关闭要求：`checks/g09/gallery_runtime.rs::run_character` 当前以 Host 解析出的 frame rect/flip 与位置判定角色状态；`save_capture` 只落 GPU 文件。没有 run 状态 capture，也没有角色 idle/run/jump/fall/land 的 GPU 像素/轮廓 oracle 或旧截图复用负控，所以现有 7/7 character oracle 可在画面未正确渲染但 metadata 正确时通过。按复审摘要重放固定 commit 的 `verify_g09.py --check-only` exit 0（16/16）仍可重现此覆盖缺口。预期增加真实角色帧像素/轮廓与 Auto 状态、位置/相机同 tick 绑定的 oracle，含错误帧/旧截图负控；先对新 work commit 跑 `verify_g09.py --no-write` 与 `--check-only`，随后重建 acceptance 和 ZIP，并重跑 T-06 损坏恢复及离线 A→B。此为验收覆盖finding，不是已确认的引擎或素材故障。详见 `attachments/002/work/t07-review.md`。

2026-10-29 goal round 9：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 9 | from: review | to: work | status: executing | outcome: needs_fix | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: 5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae | next: work (T-05/T-06, F-PLAN-002-R1-01)`。

2026-10-29 goal round 10：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 10 | from: review | to: work | status: executing | outcome: progress | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: 5b3f4b9a0f7008a7beecf2a9dcf0993563ce5aae | next: work (T-05/T-06, F-PLAN-002-R1-01)`。已重新读主Plan与T-07 finding，确认唯一实现树仍为干净 `codex/plan-002-dev`，未改变上游依赖或验收语义。修复范围仅为 V-03 角色实际GPU像素/轮廓观察、run状态采样与旧帧复用反控；T-05/T-06保持未完成，T-07复审证据因新提交将失效。

F-PLAN-002-R1-01关闭：finding → invariant：每个角色姿态oracle必须观察该Auto状态/同tick产生的新GPU像素，Host frame/position metadata不能代替实际画面；affected states：idle、run-a/run-b、left-run、left-idle、jump、fall、landing；fix与永久用例：`checks/g09/gallery_runtime.rs::run_character`从新鲜capture采五个姿态点，对照从当前PNG独立解码并按实测背景合成的期望值，同时覆盖run双帧、左右镜像；`character_reused_capture_negative_control`以旧idle像素冒充run-a必须失配，`character_wrong_air_run_negative_control`将run帧注入jump必须失配；current result：`verify_g09.py --no-write`与`--check-only`均exit 0，最终18/18（atlas 9、character 9）、16个源哈希/2个许可哈希；各姿态五点实测值等于期望，两个反例均显示`matches=false`；剩余缺口：该Finding关闭，T-08受影响冻结门待merge阶段执行，全Gallery/AG仍按计划pending。证据摘要`attachments/002/work/t07-repair-r1.md` SHA-256 `cc25b44278352bacea50865ceb12e1103f6e353c7e60e7b602fca56f1fce7a7e`；最终check receipt `D:/autostack/plan-artifacts/ag-examples/plan-002/repair1-final-check/receipt.json` SHA-256 `da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`；acceptance SHA-256 `fd1bd9e9d38c2b4f3a9d9d27f5ac6bbb1fbfb74369e62175091dbe168c7e5315`。

2026-10-29 work T-05/T-06 repair close（PLAN-002:r1）：`stage: work | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | code_commit: 0216a6cedea12e6c927e5d471ba979483ca56848 | dependency_revisions: auto-ui PLAN-004 content 0ee5ad0747ec3bb67e1288401fcc31daf3901c6e + identity fix 0261ae9dacf786beb6dceb630be6af267f242625; consumer identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb; runner c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4; PLAN-001 cb4e23cfb3840f2fa9e822b19cf474b7d8a309be; auto-lang dc28204370eded3aad203ef4f53a8c3dc89c4126 | task_ids: T-05,T-06 | evidence: `python tools/verify_g09.py --no-write` exit 0; final `--check-only` exit 0, 18/18 (9 atlas, 9 character), 16 source hashes/2 license hashes, receipt SHA-256 da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7; `python -m unittest test_gallery.SpriteProfileRoutingTest` 7 passed; `python tools/gallery.py validate --all` 10 IDs/18 entries/4 locks passed; repaired ZIP 31 files/75,978 bytes SHA-256 a6a0cc2b2a718bc5b16bb38e197579ef3f576c2190af7cfc9ab33a34057a2d12; offline A/B 18/18 each; A receipt SHA-256 4a796016bec946342f31dc75df57dbc8e48192114265738096764624e60d04c4, B receipt SHA-256 bd51db9f45ed193799acc077657451256eaa517e031de62d94b5afcded300be4; PNG/license/lock tamper refused, exact restore passed; acceptance SHA-256 fd1bd9e9d38c2b4f3a9d9d27f5ac6bbb1fbfb74369e62175091dbe168c7e5315 | blockers: none | next_responsible_role: final review (T-07)`。此轮只修复V-03验收盲区；gallery入口/消费者/素材/许可语义及固定PLAN-004依赖未改变。全Gallery/AG按Plan保留pending。

2026-10-29 goal round 10 completion：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 10 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: 0216a6cedea12e6c927e5d471ba979483ca56848 | next: review (T-07)`。上方round 10 progress记录保留为修复启动时的恢复检查点；本条绑定修复后完成证据及handoff。

2026-10-29 review r2（final）：`stage: review | review_scope: final | reviewer_identity/limitations: 同一goal thread/实现会话，未另开独立review会话；从主Plan、固定提交、代码、固定依赖与新鲜运行/包回执重建结论 | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | reviewed_commit: 0216a6cedea12e6c927e5d471ba979483ca56848 | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: auto-ui PLAN-004 content 0ee5ad0747ec3bb67e1288401fcc31daf3901c6e + identity fix/master 0261ae9dacf786beb6dceb630be6af267f242625; consumer identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb (1431 files); runner c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4; PLAN-001 cb4e23cfb3840f2fa9e822b19cf474b7d8a309be; auto-lang Spec baseline dc28204370eded3aad203ef4f53a8c3dc89c4126, current relevant Spec inputs unchanged | spec_inputs: overview 4c7fec8c…, gallery-basic-six dac05502…, gallery-character-and-cameras e42edf7c…, gallery-runtime-objects 583abcd3…, sprites-and-image-resources a3a6a108…; proposed target absent and GOAL-008 exists; frozen SD-01 snapshot remains `attachments/002/work/t07-frozen-spec-delta.md` SHA-256 5d176e8e4018854007da06213f9d1f8b4a84a4ae6bd05ce69b6f2bb1ac3ecf34 | acceptance_results: AC-01 pass, AC-02 pass, AC-03 pass, AC-04 pass, AC-05 pass, AC-06 pass; V-01 pass, V-02 pass, V-03 pass, V-04 pass via G09 lifecycle/stale-handle and exact locked PLAN-004 last-good/failure/recovery evidence, V-05 pass | pending_closeout_gates: T-08 merge-owned frozen gates/landing, T-09 canonical Spec+derived ledger/index, T-10 clean guard and worktree cleanup; full Gallery/AG remains Plan milestone pending | findings: none | evidence: fresh `verify_g09.py --no-write` and `--check-only` exit 0, 18/18 (atlas 9, character 9), 16 source hashes/2 license hashes; receipt SHA-256 da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7; acceptance SHA-256 fd1bd9e9d38c2b4f3a9d9d27f5ac6bbb1fbfb74369e62175091dbe168c7e5315; isolated reversed-facing mutation fails at `character_idle_run_left_right`, receipt SHA-256 3194c6cad33dcd2c74674260f50028401d705881dc091dd69c4137295e18b8a3; repaired offline A/B gate exit 0, 18/18 each, PNG/license/selected-lock tamper refused and exact restore accepted, A receipt SHA-256 7ede11dc4828aa449280ba9dc803cb90f1ca9fa4713497b8ee5c20c999d69ed6, B receipt SHA-256 883e90acb3b3a83dc0d4cbc18de3a5da82d89e16ae28c0453072d41988e5d1fb; ZIP 31 files/75,978 bytes SHA-256 a6a0cc2b2a718bc5b16bb38e197579ef3f576c2190af7cfc9ab33a34057a2d12; formatter review found no repository formatter config and same rustfmt diff in existing G11, compiler warnings remain in unchanged locked auto-lang-core; review summary `attachments/002/work/t07-review-r2.md` SHA-256 2995336eb70056d9854b1f9e1e94af199d21d855f85215b02aee7bad937bdcaa | next: merge (T-08..T-10)`。

2026-10-29 goal round 11：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 11 | from: review | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-002/ag-examples | commit: 0216a6cedea12e6c927e5d471ba979483ca56848 | next: merge (T-08..T-10)`。

2026-10-29 independent final audit r3（PLAN-002）：`stage: review | plan_revision: 1 | outcome: pass | reviewed_commit: 0216a6cedea12e6c927e5d471ba979483ca56848 | reviewer: 独立只读复核角色 | findings: none`。复核者核对八种角色姿态的五点实际GPU像素期望、旧idle帧复用与错误空中run负控、反向朝向负控、A/B回执、ZIP全部18个产品/许可哈希及SD-01元数据；所有收据与冻结提交相符。限制：reviewer只读审阅现存回执，没有在复核阶段重跑GPU/package或全档；这些合并门由下方T-08新鲜执行。

2026-10-29 merge T-08（PLAN-002:r1）：实现提交`0216a6cedea12e6c927e5d471ba979483ca56848`以`git merge --ff-only codex/plan-002-dev`合入ag-examples/master，master与交付提交同点。冻结PLAN-004为content `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e` + identity修复/master `0261ae9dacf786beb6dceb630be6af267f242625`；fresh consumer identity为1431项/SHA-256 `f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb`，SDK 681文件、闭包479包/29条local path edges、零禁止依赖；runner `c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4`。合并门：`python -m unittest discover -s tests -p test_gallery.py` 60项（59 pass、1既有skip）；`gallery.py validate --all` 为10 ID/18入口/4锁；G09 `--no-write` 与 `--check-only` 均18/18且回执SHA-256为`da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`；`verify_packages.py --only g09`真实离线A/B各18/18，PNG/许可/按项锁篡改均拒绝、精确恢复通过，回执分别为`b232004be1311f7c676992eb551ea29b655cd2d75ecc1a5d5cfcaa62380b0dbb`与`6d928d98044985953fb034428926c221aa51402da4564477d085cf171a7fb98a`；ZIP 31文件/75,978字节/SHA-256 `a6a0cc2b2a718bc5b16bb38e197579ef3f576c2190af7cfc9ab33a34057a2d12`。旧G01..08/G11样例、三个旧锁和acceptance逐路径diff为空；全Gallery/AG、跨平台和OS键鼠门仍依计划pending。T-08通过。

2026-10-29 收据更正（PLAN-002:r1，append-only）：上述 T-07 review r2、独立审计 r3、T-08 初次落地及本次更正前的T-05/T-06记录，均按当时锁定值记载；后续交叉核对发现引擎锁错误地把 auto-ui PLAN-002 内容提交 `0ee5ad0747ec3bb67e1288401fcc31daf3901c6e`记作 PLAN-004 delivery。`0ee5ad0`实际属于 auto-ui PLAN-002；PLAN-004真实delivery为`e0fce13810f9e1af28182950d62cfce8722aa30a`，身份探针修复后的auto-ui master为`0261ae9dacf786beb6dceb630be6af267f242625`。因此0216a6c上的R2/R3审查、T-08初次落地和ZIP `a6a0cc2b...a2d12`及其A/B回执只作历史记录，已被修正锁/验证器提交`d1b4f9baf6f83575af4c669efa9b17f507d9003d`取代；T-07 R4独立复核和修正后T-08最终落地尚待完成。修正后的新鲜门及包回执列于下方最终R4/T-08记录。

2026-10-29 merge T-08 单测补证（PLAN-002:r1）：在干净工作树 `D:/autostack/.wt/ag-002/ag-examples` 的提交`d1b4f9baf6f83575af4c669efa9b17f507d9003d`上重新运行`python -m unittest discover -s tests -p test_gallery.py`，exit 0，60项（59 pass、1既有skip），包含错误 PLAN-004 delivery pin 的拒绝断言。完整输出保存在本地附件 `D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/unittest-d1b4-rerun.log`，SHA-256 `8cbadfe5e3ab4538734093ab7ed773c72ff79bfc9969e08e7bd85caf392b030c`。该收据绑定修正提交，替代对0216a6c单测运行的旧引用。
修正来源与冻结门摘要：`../attachments/002/work/t08-corrected-provenance.md`，SHA-256 `4e7e67697f29770eed3fe7347c185f7cf36628969791fc23b6719f53169b0374`。

2026-10-29 review R4（final，独立只读复核）：`stage: review | review_scope: final | plan_id: ag-examples/PLAN-002 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-002/ag-examples | branch: codex/plan-002-dev | reviewed_commit: d1b4f9baf6f83575af4c669efa9b17f507d9003d | base_commit: df4e4f014a21bd7a7fe4a847b183bc551b328e1d | dependency_revisions: PLAN-004 delivery e0fce13810f9e1af28182950d62cfce8722aa30a; identity-fixed auto-ui master 0261ae9dacf786beb6dceb630be6af267f242625; identity f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb; runner c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4; PLAN-001 cb4e23cfb3840f2fa9e822b19cf474b7d8a309be | acceptance_results: AC-01..AC-06 pass; V-01..V-05 pass; SD-01 provenance/links pass | evidence: corrected lock and validator pin PLAN-004 e0fce + identity master 0261ae; all 18 ZIP product/license hashes match; 10 logical IDs/18 entries/4 locks; final ZIP 31 files/75,997 bytes/SHA-256 66858a09c6fa85978f51feddcbf15c571aa664a47db9ac5a5e507a329bdd86de; verify_g09 18/18 receipt da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7; package A/B 18/18, receipts 971f7088387097ee9ee5c65d209b1adc74d24bc1f9d85eefda2189763841100e / b9b042be9568b5d4e4adb77b20baaae20ed43fe0c48e7b753890c38e522421c5; fresh unittest on d1b4, 60 run/59 pass/1 skip, log SHA-256 8cbadfe5e3ab4538734093ab7ed773c72ff79bfc9969e08e7bd85caf392b030c; final ledger v138 SHA-256 2893511f5816bba1e3c06b19c83cbe16c41e9ac31e7c490c7c85daf113f5f359, read-back/scope guard matches v137 backup; reviewer independently inspected fresh receipts and code/Spec/ledger bindings, did not rerun GPU/package gates; findings: none | pending_merge_gates: ff-only landing, T-09/T-10, due auto-lang batch regression | next: merge`。评审摘要：`../attachments/002/work/t08-corrected-provenance.md`，SHA-256 `75d45529e6f52f81c822f59cb713feec6cfb118315f86567ef71473075268ca5`。

2026-10-29 merge T-08 corrected final（PLAN-002:r1）：R4 pass后，`git merge --ff-only codex/plan-002-dev`将ag-examples/master从`0216a6cedea12e6c927e5d471ba979483ca56848`快进至`d1b4f9baf6f83575af4c669efa9b17f507d9003d`，master与交付提交同点；只改正G09 engine lock、delivery-pin validator及其错误pin负例断言，既有Gallery/旧锁/旧acceptance未改。d1b4上新鲜门：test_gallery 60项（59 pass/1既有skip，log SHA-256 `8cbadfe5e3ab4538734093ab7ed773c72ff79bfc9969e08e7bd85caf392b030c`）；validate --all 10逻辑项/18入口/4锁；G09 no-write/check-only均18/18，receipt `da0749fab7976f270f807d70fe424c8c03fb9eef6f7823161c94151236d011c7`；包A/B各18/18，PNG/许可/按项锁篡改拒绝、精确恢复通过，receipts `971f7088387097ee9ee5c65d209b1adc74d24bc1f9d85eefda2189763841100e` / `b9b042be9568b5d4e4adb77b20baaae20ed43fe0c48e7b753890c38e522421c5`；ZIP 31文件/75,997字节/SHA-256 `66858a09c6fa85978f51feddcbf15c571aa664a47db9ac5a5e507a329bdd86de`。主检出落地复验`python tools/gallery.py validate --all`通过，`python -m unittest discover -s tests -p test_gallery.py` 60项（59 pass/1 skip），log SHA-256 `4dcb62e73b214cee3d39cc03c39c9b8dd6ff9f6adbf8a874f7113d28a4c2be5c`。全Gallery/AG、跨平台与OS键鼠门仍为后续里程碑；T-09/T-10继续。

2026-10-29 merge T-09（PLAN-002:r1）：canonical Spec、索引关联与台账已在auto-lang/master快进落地，auto-lang/master由`26b43882cd4b43295f1be3ebdf30848ac4407624`以`--ff-only`到`674871e2a3bcc1a9cf594ac7446f3c1d1129ecbb`。文件：`docs/specs/auto-graphics/gallery-sprites-and-frame-animation.md`（新建）、`docs/specs/auto-graphics/overview.md`、`docs/specs/auto-graphics/plans.md`、`docs/specs/goals.md`（GOAL-008）、`.autoos/specs.json`；`docs/specs/INDEX.md`再生62 projects、Git内容无差异。账本v138→v139，写入`AGEX-P002-SD-01`/`TESTS`/`REVIEW-R4`/`MERGE`四项，final SHA-256 `91a87dbb4fe10d312ad01dc310fe42c5b7adfdcd363b8eac85c85b1956c8052a`；基线master账本v138备份`plan-artifacts/ag-examples/plan-002/merge-r1/specs.json.bak-master-26b438-v138` SHA-256 `c520695d9e090458f8d80b2407b5a431dda95ef446a5fbd4cb79adbfbf009d80`。去掉恰好四个P002条目并恢复version 138后与备份对象完全一致，保留新近PLAN-003记录。writer不可达，使用受守卫离线投影；收据`plan-artifacts/ag-examples/plan-002/merge-r1/ledger-finalization-receipt.json` SHA-256 `c2d150f2fea1608bf4b12d1d7abefc86f6a86396955ce7ef3488f4d00c674227`，其中rebase提交`674871e2a3bcc1a9cf594ac7446f3c1d1129ecbb`及range-diff/主账本备份SHA均已绑定。`spec-index.py`运行成功；Spec lint在干净合并树1 error/35 warnings、主检出带现有文档WIP时1 error/33 warnings，均无新G09 Spec断链（原有缺失`design/project.md`错误及既有路径告警保留）。T-10与到期auto-lang batch gate尚待完成。

2026-10-29 goal round 12：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 12 | from: merge | to: user | status: archived | outcome: blocked | worktree: none (worktree and branch cleanup verified) | commit: 6e49ab945301f1bf1e40eb0112c980afc101aeeb | next: user`。T-10缓存清理被本地命令策略在执行前拒绝；未删除任何目录。阻塞证据：`D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/target-cleanup-blocker.json`，SHA-256 `c0b9f4f26d1e1ed82b5b70d3ea88e38488d63b8ace5e824438c39aefe5439f8e`。后续批量回归尚未运行，需先完成T-10清理。

2026-10-29 merge T-10 cleanup（PLAN-002:r1）：用户确认在文件资源管理器删除清单中的18个缓存目录。复核全部18路径均不存在；Plan artifact目录下剩余含`CACHEDIR.TAG`的target缓存0个，`.pdb`文件0个。回收缓存87,849,384,294字节、PDB 8,653,258,752字节。保留EXE副本2,424个/3,017,527,808字节，按保留清单逐项复核2,424/2,424 SHA-256一致；固定三份最终runner/probe副本SHA也复核一致。收据`D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/target-cleanup-receipt.json` SHA-256 `ebd1bf19ec769d38dac4ac05cefb22b2d949e38710e2149f619ce66251acb1d3`。T-10完成；auto-lang到期批量回归仍为pending，尚未宣称整体merge pass。

2026-10-29 goal round 13：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 13 | from: merge | to: merge | status: archived | outcome: pass | worktree: none (Plan worktree/branch/group cleanup and artifact cleanup verified) | commit: d1b4f9baf6f83575af4c669efa9b17f507d9003d | next: merge`。用户已解除T-10外部阻塞；清理收据为`target-cleanup-receipt.json`（SHA-256 `ebd1bf19ec769d38dac4ac05cefb22b2d949e38710e2149f619ce66251acb1d3`）。下一步完成清理后产物观察与到期auto-lang批量回归。

2026-10-29 merge landing-artifact observation（PLAN-002:r1）：交付区间`df4e4f014a21bd7a7fe4a847b183bc551b328e1..d1b4f9baf6f83575af4c669efa9b17f507d9003d`涉及28个文件，产品面为Gallery Python CLI/锁/示例内容，唯一Rust路径`checks/g09/gallery_runtime.rs`是验收测试harness；未改后端`crates/`、服务依赖仓或前端源。auto-lang T-09只写Specs/索引/ledger文档元数据（`.autoos/specs.json`为知识台账），没有运行代码输入。因此PLAN-002没有令后端release binary、依赖repo release binary或生成的Vue `gen/front/vue/dist`变陈旧，无需构建/重启；本次是内容仓交付，不是部署。到期auto-lang批量回归仍待运行。

2026-10-29 merge T-09 current read-back：auto-lang/master后续前进至`3b87715f686fbde0e880bf3c3004db531661c78d`；Gallery G09 Spec仍存在，当前ledger v140仍含`AGEX-P002-SD-01`、`AGEX-P002-TESTS`、`AGEX-P002-REVIEW-R4`、`AGEX-P002-MERGE`四项。本计划知识沉淀在后续ledger更新中保留；全局`.last-batch-regression.json`仍为last_covered_plan_id=880 / covered_commit=`03f851505`。

2026-10-29 user-directed batch-regression waiver（PLAN-002:r1）：用户明确指示本计划不需要运行`cargo t`、`cargo tv`，并进一步授权不运行到期批量档`cargo tf`、`cargo tt`、`cargo tb`，按“这些档位不受本计划影响”处理。此为本计划的明确门禁豁免，**不是测试通过记录**；本计划没有把未运行的档位记为pass，也未修改全局批量回归收据。由于PLAN-885与PLAN-887仍在全局上次覆盖点之后，全局批量档仍标记为due，留待后续回归调用处理。

2026-10-29 goal round 14：`stage: goal | plan_id: PLAN-002 | plan_revision: r1 | round: 14 | from: merge | to: done | status: archived | outcome: pass | worktree: none (delivery, archive, worktree and artifact cleanup verified; batch gate explicitly waived by user) | commit: d1b4f9baf6f83575af4c669efa9b17f507d9003d | next: done`。门禁豁免如上；所有PLAN-002范围内剩余工作已完成，未声称批量档通过。

## 10. 待澄清事项

无新增方向决策；用户已指定本仓002承接G09。004实际交付SHA/CLI/scene5/PNG域/价格/runner由T-01/T-02冻结，若上游合同变化不符合本计划必需语义，回new而不是追tip。素材全自制，因此Kenney/旧858缺失清单不成为本Gallery的输入前置，也不宣称该来源风险已解决。G10a/b、声音/HUD和完整游戏另立后继，本轮未取其编号。

历史阻塞记录（已解，2026-10-29）：原路径身份生成器曾把窗口探针写出的`research/authoring-native-<PID>.agscene`误收进清单；该项已按精确路径模式修复并由用户确认合入auto-ui/master `0261ae9dacf786beb6dceb630be6af267f242625`。原路径及fresh consumer复验通过，详情见下方解阻记录和§9收据。

阻塞已解（2026-10-29）：用户报告PLAN-008修复已合入auto-ui/master `0261ae9dacf786beb6dceb630be6af267f242625`。在交付原路径与AG-002 consumer副本均复验成功，详情见§9恢复收据和附件`attachments/002/work/t01-unblocked-verification.md`。不再等待用户决策，T-01已完成。

PLAN-002清理阻塞（2026-10-29）：T-10的worktree/branch/空组清理及guard已完成；artifact清理尚未执行。清理目标为`D:/autostack/plan-artifacts/ag-examples/plan-002/`内18个含`CACHEDIR.TAG`的Cargo缓存目录（约87.8 GB）及其中3,102个PDB（约8.65 GB）。清理前已将全部2,424个EXE（约3.02 GB）逐文件复制并比对SHA-256，清单`D:/autostack/plan-artifacts/ag-examples/plan-002-retained-exes/preservation-manifest.json` SHA-256 `3f9066d25ad597badcd788512882e93a92906bbb7c77af9d7c8b9eeee4c4629`。本地命令策略在执行前拒绝两次递归删除尝试（`blocked by policy`）；未使用其他删除方式，缓存和PDB保持完整。阻塞收据：`D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/target-cleanup-blocker.json`，SHA-256 `c0b9f4f26d1e1ed82b5b70d3ea88e38488d63b8ace5e824438c39aefe5439f8e`，内含18个精确目录路径。T-10保持未勾选；需用户在文件资源管理器删除收据所列缓存目录后，方可复核清理并运行到期的auto-lang批量回归。

阻塞解除与清理完成（2026-10-29）：用户已手动删除上述18个缓存目录。清理成功收据`D:/autostack/plan-artifacts/ag-examples/plan-002/merge-r1/target-cleanup-receipt.json` SHA-256 `ebd1bf19ec769d38dac4ac05cefb22b2d949e38710e2149f619ce66251acb1d3`取代阻塞收据；T-10现已勾选。到期auto-lang批量回归仍待完成。
