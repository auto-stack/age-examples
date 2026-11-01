# G12 Gallery 音频与 HUD 双入口消费（ag-examples PLAN-006 SD-01 候选）

Status: candidate（ag-examples PLAN-006 T-03..T-06 实测交付；本稿为
docs/specs/auto-graphics/gallery-audio-and-hud.md 的 SD-01 候选文本，
merge 阶段按收据落位。只描述实际交付并验证的内容事实，不声称任何未实现的
引擎/语言/硬件能力；引擎能力一律链接 auto-ui 已落位 Spec。）

## 0. 范围

本仓（ag-examples）此前没有 G12 消费 Spec：G12 的历史知识只存在于 005 的
验收收据与 012 锁。本 Spec 补齐实际交付面：G12 双入口（g12/audio 迁移 +
g12/hud 新增）运行在 **auto-ui/PLAN-023 固定交付**（commit
`32d7a810dd0d52c8eeba8dcdae0eb51e781c0d18`）的
`node2d-lower --profile components-2d-game` 链上，消费
`autographics.scene/8` + `autographics.hud2d/1`（引擎侧能力见
auto-ui `docs/specs/auto-graphics/node2d-audio-and-hud.md`，本仓不重述其
语言/运行时/硬件语义）。交付内容（全部实测）：双入口的作者源与全部变体、
四个生成产品（Auto world + scene + identity + closure）、原素材与许可、
固定 023 锁与严格 registry、旧八项 A01..A08 与新 H01..H12 验收分母、
完整单包（ZIP）A→B 电池。执行证据（只述实测，命令为
`python -I tools/verify_g12b.py --engine-root <auto-ui> --generator
<node2d-lower> --runner <autographics-authoring> --build-record <record>
--suites …`）：45+ 控制组（字节钉/身份链/闭包清单/媒体合同/历史冻结）、
5 个 oracle 套件 30 行（独立轨迹/字形 ROI/PCM 逐位/native）、package_ab
电池（A/B 两个解包根各 18 行 pab_* + 8 次真实 runner 启动 + 四产品仅闭包
冷再生逐字节 + 六类坏件恢复）。

非范围（不冒称）：引擎新增能力（本仓零引擎改动；内容层缺口具名，见 §1/§3）、
历史 scene/7 audio 入口的任何变化（字节冻结，005 收据与 012 锁保持）、
其余 11 逻辑项（不升级）、真实声学输出（§4 D-04 常驻 gap）、绝对原始
amplitude（§3 gain 比率）。语言只读来源链接：生成器语言依赖钉在
auto-lang `174652b5c3` / auto-web `ec9c4bac9` / auto-down `7c4d5cbb2`
（detached 只读组工作树，023 锁 `generator.language_dependencies`）。

## 1. 声明面 / 项目面（T-03 交付，控制组实测）

- 工程布局：每入口一个项目目录，作者模块在项目根（`audio-node/`：
  `main.at`/`main-alt.at`/`player.at`/`coin.at`/`resources.at`；`hud/`：
  另加 `zone.at`）。生成产品在 `generated/`（main）与 `generated-alt/`/
  `generated/main-alt/`，各含 `world.at` + `scene.agscene` +
  `identity.json` + `closure/`。closure 是**完整冷输入**：模块逐字节等于
  作者文件（入口模块按 choice 记录来源 origin：alt 产品的 closure
  `main.at` 来自 `main-alt.at`）+ `assets/`（bank/font/license 三件）。
  项目根 `assets/` 额外带 `bank-license.txt`（= 根 licenses/ 的 CC0 银行
  许可原件），使 example 的 license_sources 仍被迁移入口消费。
- 原素材逐字节保持：bank `b0b740dc…`（90060B/44100Hz/2ch/22504 帧）三个
  cue jump[0,7403)/coin[7403,20046)/land[20046,22504)；HUD 字体 Lilita
  One `4444c236…`（26828B）+ 内嵌 OFL/RFN `31d45880…`；不重编码、不用
  系统字体。
- 变体：audio main/alt 的 world **逐字节相同**（冻结 lowering 恒等），
  scene 只差 coin cue gain 1.0→0.5；hud main/alt 的 world 只差一个危险区
  字面量（zx 7.5→3.5，H05），同输入产生不同真实结局。
- **T-02 澄清 1（pooled-fn cue 接线，冻结）**：非区域 cue（jump/land 输入
  与落地沿）经模块池化 helper fn 携带生成的 closeout 调用原文接线
  （`audio-node/player.at` 的 `fn cue_jump() { game_cue(0) }` 以兄弟改名
  进生成 world 为 `fn player_cue_jump()`）。这是内容层约定，引擎不校验：
  helper 体内 cue id 打错可编译、收口时 preaccept 具名 fault 53。候选
  引擎后继（authoring `cue` 语句或 `on: "cue"` 触发类）已在 T-02 具名，
  本仓不写 parser/宿主玩法补丁。

## 2. Registry / 锁 / 消费（T-04 交付）

- `examples/g12-services/example.json` 两个 subentry（`g12/audio`、
  `g12/hud`），各 `variants`（023 锁 + 各自 acceptance_receipt + default +
  choices 恰=main/alt），status `ready`。strict 校验
  （`tools/gallery_g12b.py`）：锁钉、choices、产品字节钉（world/scene/
  identity 三件套 ×4 全部等于 023 锁 identity.products）、closure 来源
  映射、媒体合同（bank 行 90060/44100/2ch/22504、cue 表 id=下标、hud.font
  sha 钉、license 恒等、恰四槽）、资产字节恒等；无任何 fallback。
- `engine-locks/auto-ui-023.json`：engine commit/delivery 32d7a81、SDK 钉
  7b987ca8（681 文件/17 本地包）、三 workspace lock、generator
  （node2d-lower + components-2d-game + 语言依赖三钉 + 再生控制）、runner
  身份（engine commit + rustc 1.98.0 钉；二进制 sha 为 provenance 注记
  —— Windows PE 不可字节再生，2026-11-01 T-06 期间外部进程误删计划暂存
  区后按同树+同工具链重建并全量重跑，见 §8）。
- 消费：`gallery launch` 按入口锁核对 runner 二进制 sha256（不匹配即具名
  拒绝），launch 时把冻结 world 物化到 `scripts/<sha>.at`、closure 资产
  物化到 `assets/<sha256>.<ext>`（加载器规范名，gitignore，从不提交）。
  验收收据 `previews/g12-services/acceptance-node2d{,-hud}.json` 以
  62 个消费源哈希严格绑定，任何被用源变化使 Ready 失效（gallery validate
  强制）。
- 计数（Plan 006 §5.4 交付后现场重算）：21 个旧 subentry 中 **7** 个
  node 迁移（g01/main、g03/2d、g06/layout-a、g06/layout-b、g08/2d @019，
  g11/2d @017，g12/audio @023）；新增 g12/hud 挂在既有 g12 逻辑项 →
  **12 逻辑项不变、22 入口（净 +1）**，迁移前基线为 6/21。

## 3. 预算 / 计量（T-05 实测，收据逐行）

- **T-02 澄清 3（gain 比率冻结）**：生成 closeout 行携带生成器常量请求
  gain 0.5，author cue gain（0..1，>1 具名拒绝）叠乘。原 main/alt 发射
  gain（1.0/0.5）以**比率**保持：渲染 coin 幅度比实测 0.500000000
  （1e-6 容差，两侧均对 bank 切片逐位）。绝对原幅不可复现（需 authoring
  emit-gain 面，引擎缺口已具名），接受比率保持决策。
- A08/H10 计量表（32/33 实测，+1 即具名 fault 10）：
  audio——walk/收集/落地每个业务 tick 恰 32 绿；每 tick +1 恰 t=1 fault 10
  （latch）；walk-only 30（+2 池内绿、+3 fault）；cue tick +1 恰首个收集
  t=91 fault（不门控 naive 同 t=91）。hud——基线至首收集绿（t=51）；每
  tick +1 恰 t=1；cue tick +1 恰 t=51；pad 入 walk 线派生变体恰首个 pad
  重叠 t=34（count 0）fault 10 = 33 边界实测（30 walk+poll+pair+
  closeout），证明出货关卡把 goal 结构性不可达（roof 走廊门，
  pad_alive==1 && ord==2 全程断言至 t=241）。资源账：7 状态实例+root
  （≤8）、6 物件槽（≤8）、3 触发对（≤8）、3 cue（≤8）、4 槽、bundle
  ≤4 puts；VM/guard 全绿。

- **T-02 澄清 2（fresh-Run 重启语义，冻结）**：同 Run 原地复位在交付引擎
  上不可表达（销毁 token 复活 = 具名 fault 33；r_ord 回退 = fault 52 +
  mixer ordinal 拒绝；app_start 重跑双生成 = fault 31）。交付与验收的
  重启 = fresh Run：stop/fresh 后模型全量重建（count/state/ord 归零、
  实例复活、ordinal 重启 1、无旧 Run 泄漏）——A05/H04/H09 实测闭合。
  用户可见 Enter→新局若需单 Run 内完成，属引擎能力缺口（023 已记录
  候选：生成的 restart 触发类），本仓不模拟。

## 4. 生命周期 / fault / native（T-05 实测）

- A05：SuppressedByStep（step 包抑制/无声/ordinal 已花/resume 无重播）、
  Stop 静音、fresh Run 新 id 全重建、旧 Run 包被新 mixer 拒（packet run
  id）。H09 在 hud 产品同形复验（Stop run 0 / HUD '0'/'Playing' 重建 /
  Run 2 首 collect ordinal 1）。
- H07 preaccept：unknown-cue 派生变体在收口 audio 单元进 mixer 前具名
  fault 53（恰在收集 tick），last-good 保留（帧/HUD/角色、设备流健康、
  无新 voice）；精确还原即绿。H08 postaccept：经交付 `Mixer::output_fault`
  注入（cpal 错误回调同钩；真实设备 Fault 不可安全诱导——引擎文档）：
  具名 `audio_fault` latch、Run voice 停、此后静音（已出 PCM 不撤回、
  无补播）；替换流绿且 ordinal 归 1。
- native（A04）：真实默认设备开流消费生成链首个收口包：970/970 帧非零、
  ring head 对 resampled slice ≤1e-6 逐帧相符、0 deadline miss。
  **D-04 具名 gap（原样保留）**：观察设备为 ToDesk 远程桌面**虚拟**
  扬声器——观察覆盖提交进已开流的采样（post-routing/post-quantization），
  不覆盖声学输出；声学/物理设备维度保持具名 gap，不主张任何硬件输出。

## 5. 诊断合同（全部具名，不 panic；T-05/T-06 实测）

- 载入/准予：`behavior source closure identity`（坏件拷贝/byte_length
  漂移）、缺 `scripts/<sha>.at` 具名 io 错、`hud_invalid: fixed font
  bytes`、`hud_invalid: font license identity`、`audio_invalid: declared
  hash/length`；错 runner（V1 准入编译期 `Undefined symbol:
  ag_action_pressed`）。
- world/mixer：fault 10（计费越 32/33）、50（双 bundle/双 present2d）、
  51（>4 puts）、52（ordinal 重复/回退）、53（cue 越界）、54（gain 越
  [0,1]；非有限值不可达 54——VM 除零陷阱/会话调用门两形均具名）、56
  （文本越 32 字或 ASCII 域）、57（bundle 后混写）、31（slot>7）；
  mixer `audio_invalid: ordinal/cue identity/gain/packet identity-domain/
  bounded length`；降层负控（未知 cue 名/cue 越 bank/gain 越域，生成器
  对真实 bank 校验）。
- **H12 六类坏件（T-06 在包副本上逐类实核）**：source/font/bank/license/
  record 五类由真实载入路径具名拒绝 → 字节精确还原 → 同入口真 Run 绿；
  lock 类由 gallery validate 具名拒绝（PLAN-023 consumer identity 漂移）
  → 精确还原 → validate 绿 + 同入口真实 runner 启动绿。

## 6. 消费与身份 / 完整包（T-06 实测）

- 身份链每产品四向绑定：world sha == scene `behavior.source`（sha+
  byte_length）== identity.json（user_source/provenance）== 023 锁产品钉；
  closure 逐模块/逐资产与 identity 清单哈希符合且等于作者源。
- **单完整 G12 ZIP**（`gallery package g12`）：两入口 src 全变体、生成
  Auto+scene+closure、素材与许可（根 bank 许可 + 项目内 OFL 内嵌副本）、
  固定 023/012 锁、受检工具（tools/*.py + checks/g12b + 单元测试）、
  过滤 catalog（恰 g12 一项）、逐文件 manifest。ZIP 于受控树可字节再生
  （控制组 c14 现场重打包比对）。
- **A→B 电池（package_ab 套件）**：A 解包→validate --all→两入口全部
  main/alt 变体真实 runner 启动（GPU/身份绑定）→package_ab rust 电池
  （四产品身份链 + CPU 真跑 + PCM 独立 bank oracle 逐位 + save-as/close/
  reopen×2/新根重开）；B 由**同一 ZIP 全新解包**于不同根（不借主检出/
  生产者 target/系统字体/网络）：validate→lock 类坏件具名拒绝→精确
  还原→整包搬新根重开（validate 绿）→四变体真实启动→rust 电池再跑
  （含六类坏件五类）→四产品**仅 closure/ 冷再生逐字节**（world/scene/
  identity/closure 全等）。
- 冷再生唯一输入 = 产品 closure/（入口模块名恒 main.at + assets/ 三件）；
  身份任一环节被改即具名失效，无自动 fallback。

## 7. 验收映射（work-owned；A01..A08/H01..H12 行数 = T-05 收据实测行数）

| AC | 可观察结果 | 证据 |
|---|---|---|
| AC-01 | 固定 023/005/008 真实交付、素材来源与 T-02 先证；内容不补引擎 | §0/§1；023 锁 identity.consumer_verified |
| AC-02 | 双入口活源/变体/严格锁与 registry；12 项 22 入口 | §2；控制组 c01/c07/c08 |
| AC-03 | H01..06 与八旧项新链重闭（像素/PCM 不降标准） | §3/§4 套件行 |
| AC-04 | H07..10 原额/生命周期/故障/owner + 旧历史保持 | §4/§5；c09 历史冻结控制组 |
| AC-05 | 双入口全变体单包 A→B/保存关开/冷再生/坏件恢复 | §6；package_ab 收据 |

| ID | oracle 名 | 套件 | 行数 |
|---|---|---|---|
| A01 | scene7_cue_bank_identity | audio_pcm | 1 |
| A02 | real_action_cues_one_shot_pcm | audio_pcm | 3 |
| A03 | held_and_stay_never_repeats | audio_cpu | 2 |
| A04 | native_stream_observed | engine_lifecycle | 1 |
| A05 | pause_step_stop_new_run_lifecycle | engine_lifecycle | 3 |
| A06 | alt_gain_changes_real_pcm | audio_pcm | 2 |
| A07 | cue_rejections_named | engine_lifecycle | 1 |
| A08 | charged_calls_32_pass_33_refused | audio_cpu | 1 |
| H01 | H01 | hud_cpu | 2 |
| H02 | H02 | hud_cpu | 2 |
| H03 | H03 | hud_gpu | 1 |
| H04 | H04 | hud_cpu | 1 |
| H05 | H05 | hud_cpu | 1 |
| H06 | H06 | hud_gpu | 2 |
| H07 | H07 | engine_lifecycle | 1 |
| H08 | H08 | engine_lifecycle | 1 |
| H09 | H09 | engine_lifecycle | 1 |
| H10 | H10 | hud_cpu | 2 |
| H11 | H11（closure-only 冷载，T-05）+ package_ab 全电池（T-06） | hud_cpu / package_ab | 1 + 18×2 |
| H12 | H12（六类，产品树，T-05）+ 六类包副本实核（T-06） | engine_lifecycle / package_ab | 1 + 5 + lock |

（T-05 合计 30 行全绿；T-06 pab_* 36 行 + lock 类验证层拒绝。）

## 8. provenance

本候选由 ag-examples PLAN-006 T-06 建立：事实沿 T-02 freeze draft（pooled
-fn 接线、fresh-Run 重启、gain 比率 0.5、junction→钉定组工作树四项澄清
逐条收入 §1/§3）、T-03 产品交付（573bd1c）、T-04 锁/registry/严格来源
（48489c1）、T-05 oracle 电池与收据（a73705b/a0d41eb）与 T-06 package_ab
电池（本稿落位时提交）。事件记录：2026-11-01 T-06 进行中，外部进程删除了
D:/autostack/plan-artifacts/plan-006/ 全部暂存（含 T-04 构建的二进制；
.retention policy 无本计划条目，非 merge 清理）。处置：自同一钉定引擎树
（32d7a81 + .sdk-source 681 + rustc 1.98.0 钉 + 三语言依赖钉）重建
generator/runner，锁内 provenance sha 与 registry 常量按 §2 政策更新，
全部验收（5 套件/控制组/launch/package_ab）在本轮**实跑重产**——无任何
历史绿被沿用。引擎侧能力链接：auto-ui `docs/specs/auto-graphics/
node2d-audio-and-hud.md`（023 SD-01 已落位）。merge 阶段本稿落位
docs/specs/auto-graphics/gallery-audio-and-hud.md。
