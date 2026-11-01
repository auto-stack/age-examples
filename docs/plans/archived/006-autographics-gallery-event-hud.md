---
plan_id: PLAN-006
status: archived
feature_name: AutoGraphics Gallery G12b事件HUD与G12新Node作者路线
author: [Codex]
created_at: 2026-10-30
updated_at: 2026-11-01
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-023, ag-examples/PLAN-005, ag-examples/PLAN-008]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-audio-and-hud.md]
touched_goals: [GOAL-008]
affects: [g12-audio, g12-hud, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-006 r2：G12事件HUD与新Node作者形式

## 0. 变更摘要

沿原G12b玩法/图声/预算/包验收，改为普通Auto use、node/model/view-2d/on、匿名msg与Life.Start/Life.Tick；不再新增手写app_start/app_update或整数ID业务。新增g12/hud，并将已交付g12/audio一并迁入同一固定引擎的新作者链；保其玩法/素材和全部八项原oracle。

[UI023前置](../../../auto-ui/docs/plans/023-autographics-node2d-audio-and-hud.md)补声音/HUD的Node能力，硬等它实际交付，底层013已交付不等于作者能力齐全。drafting r2、0/10，仅修订规划，不建树/生成源码或资产/运行GPU或音频/agent。分仓边界见[共同设计](../../../auto-ui/docs/design/autographics/node-audio-hud-and-gallery-followups.md)。

## 1. 目标

1. 保原一个2D角色、静态平台、三个不同物品真实一次收集/销毁、危险与界外失败、集齐才赢、0..3及Playing/Won/Failed、fresh Enter重开；visual/声音/HUD在原同次逻辑接受规则下验证。
2. Player局部model/on持走跳，Coin局部持已收集状态，父Node处理计数/结果，HUD组件通过typed属性/事件协作；资源通过symbol与普通use复用，不把全部状态搬回根或由Rust补玩法。
3. G12整项固定UI023实际delivery：audio入口保持原主/alt玩法与八项验收，hud入口新作者源；完整source/资源/许可/来源与双入口ZIP可离线。
4. 总库存12项21入口→12项22入口（仅新增HUD）；旧audio是迁移一项，HUD是新增一项，不混淆迁移分母。

非目标：引擎/SDK实现、G05/G09/G10/3D迁移、字体/声音重新制作、完整敌人游戏、新平台/网站/发布、生产AutoUI/IME/CJK/深度UI、ACE/AOT/ECS/多呈现、调32或削减验收。UI021/022和AG009/010不是本计划功能前置。

## 2. 架构方案

作者模块/组件/具名资源→固定UI023公共准备→scene7/audio2d与scene8/hud2d的生成产物/实际Auto闭包/来源→Gallery明确逐入口模式→公共CLI/Play/Host/GPU/PCM。内容仓只组织项目和验收，不复制lowering/资源decoder，不依据文件名或Rust计分。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-006/ag-examples、codex/plan-006-dev；只读固定023/SDK consumer与独占target/report。原005交付保持归档，旧audio源/scene/acceptance按历史字节保留；新活源放src/，生成目录独立，不覆盖历史以使旧收据失真。禁止链接，清理先fresh guard。

## 3. 技术栈

现有examples/g12-services/audio/{main,main-alt}.at、scene/bank/source/许可、checks/g12a/gallery_runtime.rs、tools/verify_g12a.py、gallery.py、gallery_node_authoring.py及008公开准备/验证/包机制。UI013原服务与UI023未来准确接口是引擎所有。

拟新增audio/src/普通共享组件与两个声明变体、audio/generated/，hud/src/及hud/generated/与固定TTF/OFL引用，checks/g12b/gallery_runtime.rs、tools/verify_g12b.py、tests/test_g12_node_authoring.py和显式023锁/双入口新acceptance。路径/命令由T-02按实际023消费合同冻结；本轮未创建任何项目/素材/检查器。

## 4. 需求分析与背景调查

用户2026-11-01授权修订AG006为新语法，必要时另立引擎前置并建立下一轮内容计划，暂不实施；本修订由r1→r2，原AC-01..08/T-01..10 ID保留，新增Node作者与旧audio迁移义务，不删原验收。r1完整正文在Git d88243c:docs/plans/006-autographics-gallery-event-hud.md，rawSHA1f92dfe938afdc29f55529cba982e3484fffd2b3b26f8e81bbdba44a2a7bb9a1；当时从未实施，无可复用新实现证据。

只读基线ag-examples d88243c；005 delivery5996d8f、008 delivery8a01a34/cleanup c9c672c已实际交付，当前12项21入口/迁移6/21。UI0138b1e799与01278632af已交付；020在自己的ui-020树执行，尚未交付，不接管。main无ag-006活动树。023只草案，不能现在以013替代它实施。

权威：[既有G12消费](../../../auto-lang/docs/specs/auto-graphics/gallery-audio-and-hud.md)、[公共HUD](../../../auto-lang/docs/specs/auto-graphics/public-hud.md)、[公共音频](../../../auto-lang/docs/specs/auto-graphics/public-audio.md)、本仓[008消费](../specs/auto-graphics/gallery-node2d-basics.md)与023合同。旧auto-lang Spec作为只读历史来源；新消费知识在本仓，派生JSON/ledger不写。

原audio/main.at SHA570d9daa079ee470b1700987b3143d48da5045c7250b9bed70934e0f9a35b620；checks/g12a/gallery_runtime.rs SHAe2c60275d29604d45cd3730bbe50f2c3716c4478706ff33b38db4e496226f231；gallery_node_authoring.py SHA82270ec084e6655cee833ab1001b1a164fe9b611abcb3c2cadba4226ddba8522。原32注释省列event_pair且原32/33 oracle为独立循环，T-02须实测真实业务全分支，不拿注释/历史passed当本次可行性。

## 5. 详细设计

### 5.1 进入门与先证

T-01硬等023独立final pass/冻结门/master实际delivery、Node声音/HUD Spec/公开消费身份/清理收据；核固定SDK7b987ca8/681内容锁、依赖/工具/runner实际身份和009/010共享工具owner。不能改013/012旧锁容纳任意重建exe；历史对象不可达只用受检固定副本。

T-02最多两种023已支持的组织接法，先完整证明audio原行为与hud最坏收集/失败/重开链，包括图形、文字、真实PCM/native及全部调用成本。冻结本Plan§9准确CLI/profile/schema/组件/四槽/资源、八旧oracle与新HUD义务映射、独立轨迹/字形ROI/PCM和包契约；缺引擎能力回023或独立后继，不在内容仓写parser/宿主玩法/免费getter。未闭合不得标execution_done。

### 5.2 Node组织与原内容保持

- audio入口的Player拥有vy/grounded/air/armed，原Right-only输入、speed2.5、jump4.5、gravity12及原先减gravity再move的顺序保留；旧主/alt仅coin gain1.0→0.5，两个真实Coin位置/圈触发radius0.4/clearance0.002/平台/相机/坐标颜色原值逐项固定。不能趁迁移加Left、改成G09物理或把两币改三币。
- hud入口按r1三个间距足够的实例物品、有限静态平台、危险/界外/终点，三个不同ID首次有效收集加1并真销毁，stay不重复；未集齐终点不赢，危险/界外Failed，集齐有效终点Won。胜败fresh Enter重开，held不连开，三新实例/计数0/角色相机/ordinal/HUD同局恢复；移动/触发N→N+1沿旧语义。
- model/view/on优先局部内聚：Player走跳、Coin一次事件/消亡、ScoreHud文字/显隐分别在其Node；父级持全局关卡结果、按typed msg聚合计数。普通use共享资源/组件/helper，同类型Coin状态隔离，根同名哨兵/错误receiver反例。全有状态实例仍≤023继承的8，不把装饰都变为额外状态Node；确切布局/拓扑T-02冻结。
- 声音由Auto事件选择jump/coin/必要land与gain，全Run一个精确递增ordinal；HUD由Auto生成0/1/2/3、Playing/Won/Failed。通过023公开typed服务/回调末一次收口，不手写旧ag_*数值ID、不按截图或Host分数补文字。bundle/输入/触发getter全部原价。
- 不要求首次HUD例实现任意动态Node树；依已有有限typed对象/条件销毁端口，销毁不是visible=false，模板仍停泊玩法线外避免静态模板阻挡。HUD是viewport overlay，不是生产UI或world深度文本。

### 5.3 原素材、HUD与原验收分母

沿005原bank SHA b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d（90060B、44100Hz stereo PCM16、22504frames），三cue jump[0,7403)/coin[7403,20046)/land[20046,22504)与完整原Ogg/量化audit/CC0来源保持；不重新编码。HUD仅023/013冻结Lilita One 26828B SHA4444c23631884f411aa7f2fee35061b1756a9927940c62d2a5572acf470b3ffa，OFL/RFN4391B SHA31d45880a38de46bc81835329c0c7d964609751e65add92769ea0095ad92c05b，不用系统字体或改名重绘。

每Run恰四槽、各≤32 ASCII32..126/总128；有限anchor/offset/size16..48/rgba/hidden/empty严格受检。游戏viewport内新鲜GPU字形独立于world camera；letterbox/DPI/resize/clip、不覆盖编辑区/条带、坏字符拒绝保持。原8身份32MiB raw、CPU/GPU各64MiB、8文件32MiB/4atlas上限连同预留/残留/外部pin计账，资源目标≤1MiB需实际测量，不是新额度。

八项audio原oracle逐字保留，在新作者链重新闭合，不以其它测试抵扣：

| ID | 原oracle名 | 新链关闭条件 |
|---|---|---|
| A01 | scene7_cue_bank_identity | audio仍scene7、原bank/三个cue内容/许可与实际共享PCM身份 |
| A02 | real_action_cues_one_shot_pcm | 新Auto真实jump/首次coin/land→独立PCM16对照≤2e-5 |
| A03 | held_and_stay_never_repeats | 原输入/重复停留/已销毁两币不重发 |
| A04 | native_stream_observed | 本服务真实默认输出stream产生非零PCM；manager存在或frames>0但全零不足 |
| A05 | pause_step_stop_new_run_lifecycle | SuppressedByStep/不补播/Stop静音与新Run/旧Run拒绝 |
| A06 | alt_gain_changes_real_pcm | 新作者main/alt仅coin gain变化，实际PCM差异正确 |
| A07 | cue_rejections_named | 重ordinal/错cue/gain等实际负控具名拒绝 |
| A08 | charged_calls_32_pass_33_refused | 原边界保留，另新增真实最坏业务分支成本检查 |

原HUD r1义务均保留并具名：H01三不同ID一次收集/0..3；H02未齐不赢/集齐Won/危险与界外Failed；H03真实字形与同次Auto状态/PCM；H04Enter fresh/held不连开/三实例与ordinal复原；H05主alt改变危险位置或收集顺序且实际结果不同；H06viewport/letterbox/DPI/resize/clip；H07preaccept坏件last-good且无新声；H08postaccept设备Fault不重播/不承诺撤PCM；H09Pause/Step/Stop/旧Run与owner；H10完整32/33/资源账；H11双入口离线A→B保存关开/冷再生；H12坏font/bank/license/source/lock/record拒绝→恢复再真Run。新增组件/身份负控另计，不能用同一banner当八项或十二项全过。

### 5.4 预算、消费、保持与包

最坏HUD收集候选1snapshot+26move+1grounded+1next+1pair+1despawn+1bundle=32，goal需phase但不despawn；包括所有Node调度/事件/绑定和收口的实际成本T-02测。audio旧语义可在023公开音频模式由一次有限声音收口等价表达，不能改cue时序/内容或用免费getters。多事件排队/每tick有限处理仍保持原义务，无新完整游戏go结论；UI011 no-go不因此被覆盖。原VM/CPU/时限/源码/managed包络保持，8ms目标/native deadline分列，超额回规划。

整项固定023实际source-build消费；两入口API分别audio2d/hud2d、显式新锁/新acceptance，generator/runner/SDK/锁/工具链/资源许可闭包/报告实际绑定。audio原012锁与005收据和旧文件作历史逐字节保留，不冒用旧绿；其余11逻辑项不升级。只扩023明确支持的TTF/HUD/新作者模式，partial/empty/duplicate/stale/错runner/错variant拒绝，无自动fallback。

单完整G12 ZIP含两个入口的src/全部变体/生成Auto与scene/closure/素材许可/固定锁/受检工具/过滤catalog/manifest；engine可按固定来源独立带入。A解包→validate/两入口全部主alt真实Auto/GPU/PCM→搬B同样运行；SaveAs/关开/新根重开与只持闭包冷再生。实际修改font/bank/license/source/lock/record后拒绝，精确还原同入口再真Run。B不得借主检出/生产者target/系统font/网络。

计数：本计划迁移现有audio一个入口并新增hud一个，净增1入口、不增逻辑项；当前6/21仅在实际交付后按现场重算（其它迁移可先落地），保留原21项迁移账与新增HUD来源，禁止把规划计入完成。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-audio-and-hud.md | 本仓尚无G12消费Spec→023固定Node音频/HUD双入口/原素材/八旧oracle与H01..12/完整包；链接旧auto-lang只读来源 | 归本仓管理新的实际内容知识，不改写旧012历史 | AC-01..05 |

## 6. 测试设计

拟tools/verify_g12b.py（覆盖双入口而非只hud）--engine-root <fixed023> --generator <tool> --runner <exe> --build-record <record> --examples-root <A/B> --out <scope> --controls/--check-only，tests/test_g12_node_authoring.py与定向test_gallery/test_node_authoring。现有verify_g12a/checks可抽可复用断言，通过具名来源映射观察生成源，禁止全靠Rust注入旧手写业务替换新Node源。准确命令/非零case数/超时T-02冻结，当前未运行。

| V/S | AC / owner_stage / T | 输入→真实路径/范围 | 区分oracle/关闭条件 |
|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/02/04 | 固定023/两入口/所有use与src变体→公共准备/身份/目录/launch | 正确模式完整来源；错013runner/空partial重复oracle/资源或模块漂移拒绝，旧其它项保持 |
| V-02/S-02 | AC-03 work T-03/05 | 新HUD真实收集/危险/界外/未齐终点/主alt→Auto/Host/GPU | H01..06独立状态轨迹/字形ROI，错误接收方/错字/旧capture/相机带动HUD负控可区分 |
| V-03/S-03 | AC-03/04 work T-05 | audio新源主alt/事件/cue/真实native及HUD同接受 | A01..08与H03/05/07/08；独立bank PCM≤2e-5，非零native而非manager自报，重复/非法cue拒绝 |
| V-04/S-04 | AC-04 work T-02/05 | 完整32/33/资源/Step/Stop/Enter/20短轮/旧Run/pre-post故障 | H04/07..10与A05/08，完整生成Auto计量；合法外部pin不早释，不能以独立循环替代业务峰值 |
| V-05/S-05 | AC-05 work T-06 | 双入口全主alt单包A→B/冷再生/保存重开/六类坏件修复 | H11/12，B真实Auto/GPU/PCM不借外部；恢复后同入口可用，manifest逐文件bytes/hash |
| V-06/S-06 | AC-02/04 work T-04/06 | 公共registry/prepare/launch/package写面与未迁移项/旧历史 | 新旧分路严格，旧锁/素材/收据字节保持；定向旧consumer通过，不扩大升级范围 |

work自查→同一权威树独立上下文final review→merge冻结门；本轮不创建agent/chat。只测新增/受影响完整定向集，OS抢焦点暂停，GPU/native单实例，无设备保持gap，不能模拟健康充绿。无全AG/根Cargo门。

所有临时consumer/SDK/target/PCM/PNG/ZIP/log唯一D:/autostack/plan-artifacts/plan-006/ag-examples/，开工登记owner/用途/在途，不写attachments含md。执行合同/SD/命令exit/证据/移交摘要折入Plan§9；merge对账全部实际输出路径后删自有scope及构建物。仅具名未解决问题按owner/理由/关闭条件登记持有，不保最近5/每exe，不碰同号他仓scope；派生ledger/索引不手写。

## 7. 验收标准

| ID | owner_stage | 可观察结果 |
|---|---|---|
| AC-01 | work | 023/005/008真实delivery、资源/来源与T-02全链/最坏预算先证；内容不补引擎 |
| AC-02 | work | 两入口Node活源/use/局部组件/具名资源、新锁/strict身份及12项22入口，V-01/06 |
| AC-03 | work | 原HUD玩法H01..06/图声状态一致与原audio八oracle逐项新验，不降像素/PCM标准，V-02/03 |
| AC-04 | work | H07..10原额/生命周期/故障/owner、旧audio保持与其它项兼容，V-03/04/06 |
| AC-05 | work | 双入口全变体单包A→B/保存关开/冷再生/坏件恢复实核，H11/12，V-05 |
| AC-06 | review | 同树独立逐AC/V/S/SD/八旧项/H01..12/遗漏/格式/warnings复审，绑定提交，零未处置finding |
| AC-07 | merge | 冻结实际输入/定向门或有据复用后合本仓，完整游戏/全AG/发行仍pending |
| AC-08 | merge | 本仓Spec/来源/归档/准确计数沉淀；fresh guard/clean清树分支空组、所有材料对账删除/登记 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物与验证 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 后续启动、023实际交付 | 核固定consumer/005/008/SDK/素材及009/010 owner，建唯一ag-006树 | AC-01 | [x] 2026-11-01：023实际交付核验（master 32d7a81 ff-only祖先、SD canonical node2d-audio-and-hud.md sha 0eeb158a@32d7a81、archived 10/10、清理完毕guard clean+组空+scope删+registry登记）——components-2d-game生成器/Hud2V1一次收口（≤4 cue+4槽1计费）/真实GPU字形/PCM逐位/A→B消费合同全交付。005 delivery 5996d8f、008 8a01a34+cleanup c9c672c均在当前master祖先链（merge-base实证）。素材冻结核验：audio bank assets/b0b740dc….wav sha前缀相符、main.at=570d9daa（§4逐字）、checks/g12a/gallery_runtime.rs=e2c60275（§4逐字）、tools/gallery_node_authoring.py=82270ec0（§4逐字）、verify_g12a.py=a5ad9ec5（新观察）；HUD字体Lilita One 4444c236在023 samples/public_hud/fonts逐字相符（OFL license.txt同在）。009/010仍drafting且.wt无ag-009/ag-010树（.wt仅edit-029/lang-905/lang-906/os-052/ui-022他会话）→G12b内容窗口归006。ag-006组建成：ag-examples@29abaa7分支codex/plan-006-dev（无链接状态clean）+只读固定引擎auto-ui@32d7a81（detached；023交付tip）。scratch登记plan-artifacts/plan-006/ag-examples/README.md | AC-01 |
| T-02 | work | T-01 | 最多两种新作者组织的audio/HUD完整先证，§9冻结玩法/八旧项/H01..12/CLI/计量/包 | AC-01..04 | [x] 2026-11-01：GO（双入口真实编译/执行，探针测试audio_cpu 4/4+audio_pcm 2/2+hud_cpu 6/6+hud_gpu 3/3全rc=0；引擎树瞬态t006_*.rs探针5个已删净、引擎git status全净、历史文件未动main.at仍570d9daa）。**Entry A audio迁移**：原常数tick精确——settle=1、jump+coin单bundle恰t=91（rows(1,coin)(2,jump)；门控收集恰32计费）、land cue恰t=134（4.5/12飞行）、coin2恰t=164、ordinals 1..4严格递增；诚实发现=原main.at本无胜/败条件（读源证实）——保留：state恒0、count 0→2；once-only stay/重越净；fresh-Run重启ordinals归1。PCM逐位：三cue对bank切片0 LSB/delta 0.000e0；链混0.000e0；alt coin比率恰0.500000000、jump/land主alt字节同一；A01身份=原cue表/bank。**Entry B hud新**：g1=51/g2=127/g3=258（+fanfare bundle(3,0)(4,1)）、Won恰311（ordinal 5）；hazard Failed@97、越界Failed@102（latch一次、接收方下标正确）；fresh-Enter重启=边沿锁restart、held不可再触发、fresh Run全恢复实例/count/ordinals/HUD；GPU=新鲜字形\"0\"→\"3\"/\"Playing\"→\"Won\"→\"Failed\"、viewport锚定、**HUD锚边固定（dx 0.0/0px）跨越427.7px角色扫掠**、5 rows全由真实mixer Played。**32/33（A08）**：A每形态恰32（walk/jump/land/collect/collect+land）+1→fault10@t=1、+1-on-cues恰t=91 fault、naive不门控对照@91 fault；B +1→t=1、+1-on-cues→51、**派生pad-in-walk-line变体34计费fault（count 0无latch）**——证明goal区须构造上先集不可达（level用jump-proof屋顶走廊由coin3门控）。产品身份：audio主/alt world字节同一42456729（scene仅coin gain 1.0→0.5差异）、hud world 9b301b24；身份链4向钉+22 closure entries核（scratch verify_t02_identity.py亲跑PASS）。**§9冻结合同**=scratch t02/freeze-draft.md：每入口目录布局/文件集、authoring拼写（含**池化fn cue接线**=handler调兄弟helper、helper体携带game_cue(n)原样过具名handler作用域校验=已交付语法内唯一jump/land cue挂接法=接法1）、产品shas、gallery形态（g11-pattern variants.engine_lock子条目+新engine-locks/auto-ui-023.json+verify_g12b.py/checks/g12b）、每oracle CLI、A01..A08与H01..H12全映射含案例数（A04/A05/A07+H07/08/09/12引擎已证由T-05/06复跑；余内容侧自有）。**四项具名澄清（非阻塞，评审 scrutiny）**：①非region cue挂接已由池化fn接法闭合（或未来引擎on:\"cue\"扩展=另立）；②同Run原位重启不可能（despawn token复活=fault33/r_ord回退=fault52/再Start=fault31）——fresh-Run重启即Plan §5.2本义且已证；③closeout请求gain钉0.5→原gain以比率保持（A06差分正确已证；绝对电平与旧链差异留给review裁量）；④组布局=引擎workspace需auto-lang/auto-web/auto-down/auto-man兄弟——探针曾用主检出junction已由协调者 remediate：四junction删除换成钉ver detached只读worktree（auto-lang 174652b5c/auto-web ec9c4ba/auto-down 7c4d5cb/auto-man 1eeac78）=T-04须在Plan钉定语言修订。工作树仅??probe/{audio,audio-alt,hud}/未跟踪（T-03种子）+历史零触碰；scratch t02/（commands.log 1874条/measurements/freeze-draft/world-src/probe-tests种子） | AC-01..04 |
| T-03 | work | T-02 go | audio原玩法迁新Node及hud新项目/组件/变体、原素材/许可，不覆盖历史 | AC-02/03 | [x] 2026-11-01：提交573bd1c（61文件）。产品目录=examples/g12-services/audio-node/（迁移入口：main.at/main-alt.at/coin.at/player.at/resources.at+generated/{main,main-alt}/）与hud/（新入口：+zone.at、generated/与generated-alt/）；产品由组引擎@32d7a81的node2d-lower components-2d-game**再生成**而非复制：audio主/alt world字节同一42456729（冻结钉保持；scene仅cues[1].gain 1.0→0.5差异；alt从staged入口目录名为main.at降层——直接main-alt.at入口会改closure名+scene document_id，配方记录于lock）、hud world 9b301b24（冻结钉）、hud新增H05 alt=main-alt.at（world 313cf127，唯一字节差=hazard zx 7.5→3.5危险前移——服务H05\"主alt改变危险位置且实际结果不同\"）；冷再生字节等值+identity链4向（provenance.product出目录标签除外）；资产=原bank b0b740dc字节同（90060B）+字体4444c236（26828B）+OFL 31d45880（4391B）逐字+bank-license.txt（Kenney CC0溯源注）。冻结验证：examples/g12-services/audio/**未动（main.at仍570d9daa）、probe/已折删、git status净 | AC-02/03 |
| T-04 | work | T-03 | 新023锁/双入口registry与严格来源/Ready/launch/package，V-01/06 | AC-02/04 | [x] 2026-11-01：提交48489c1（12文件+1858/−80）。engine-locks/auto-ui-023.json：engine=32d7a810、spec=0eeb158a、sdk=7b987ca8/681文件/17包、workspace locks d7738d27/bc7287b5/a0bd796d、generator node2d-lower sha 8c5ef160+依赖钉（auto-lang 174652b5c3/auto-web ec9c4bac/auto-down 7c4d5cbb）+池化fn cue接线登记consumer_verified+runner sha f8856ae2（prepare_sdk PASS证据）。registry（tools/gallery_g12b.py+gallery.py接入）：12项22入口——g12/audio**原位迁移**（project=audio-node、variants main/main-alt、lock 023、receipt acceptance-node2d.json）+g12/hud新（variants main/alt、receipt acceptance-node2d-hud.json——strict schema每文件恰一sid故双receipt，记录为freeze草图的有意偏离）；迁移不重复计数：历史audio/项目+012锁+005 receipt字节冻结为历史，stale-record规则保留variants声明子条目的legacy记录不记绿；registry钉：每choice的world/scene/identity shas、全cue表（原bank身份）、bank行90060B/44100/2ch/22504、字体+OFL+4槽、closure→authored来源（alt origin=main-alt.at）、项目资产字节、必需oracle预钉（8 legacy A名逐字/H01..H12，额外须neg_*）；状态均blocked待T-05 receipts。tools/verify_g12b.py：**41控制0失败4跳过亲跑**（跳过=--generator/--runner/--build-record二进制控制，T-05/06供参后跑45）；具名拒绝实证（world/scene/closure/bank篡改、lock漂移）。checks/g12b/gallery_runtime.rs沿g12a形态编译并过staged冷B smoke（8 oracles+Hud2V1 settle+bank/font身份）；tests/test_g12_node_authoring.py新。旧兼容：gallery validate --all PASS（22子条目、许可一致）、verify_g12a.py全battery --no-write绿（22 oracles 0失败）、tests 88/26/18/12全OK；launch=四变体经钉定runner净跑（frames=120/error=null）+launch时资产物化（gitignored如scripts/）；package g12→117文件ZIP含023锁 | AC-02/04 |
| T-05 | work | T-04 | 八旧项/H01..10真实Auto/字形/PCM/native/生命周期/预算/负控，V-02..04 | AC-03/04 | [x] 2026-11-01：提交a73705b（checks/g12b/gallery_runtime.rs全oracle battery+verify_g12b --suites；含c13修复=集/源字典比较改为真hash复验gallery-strict）+a0d41eb（previews/g12-services/acceptance-node2d.json+acceptance-node2d-hud.json+example.json Ready翻转）。30 oracle rows：audio_pcm（scene7_cue_bank_identity/real_action_cues_one_shot_pcm×3/alt_gain_changes_real_pcm）、audio_cpu（held_and_stay_never_repeats×2/charged_calls_32_pass_33_refused）、hud_cpu（H01×2/H02×2/H04/H05/H10×2/H11闭包冷载）、engine_lifecycle（native_stream_observed/pause_step_stop_new_run_lifecycle×2/cue_rejections_named+H07/H08/H09/H12）、hud_gpu（H03/H06×2）——g12/audio receipt恰8个legacy名、g12/hud恰H01..H12，零额外，runner钉f8856ae0（023锁），62 sources每receipt hash绑定。tick表钉定：audio主settle=1/jump+coin单bundle t=91 rows(1,coin)(2,jump)/land 134/coin2 164/ordinals 1..4/A03 fresh cb 254 ord 2/+1-on-cues与naive恰91 fault10/walk 30/+2@32/+3 fault；hud主g1=51/g2=127（hazard jump walked 82）/g3=258（bundle(3,coin)+(4,win)）/Won=311/hazard Failed=97/oob Failed=102/pad-in-walk-line变体fault 10@34（count 0无latch）/H05 alt同输入Failed@35 count 0 vs 主coin@51→Failed@97 count 1（真实分歧）。GPU=walked 310至Won/5 rows全Played/扫18.0 world units/锚边dx 0.0/4.0px（win）与0.0px（fail）/count 15px→state 81px静止；诚实注记：H03左锚边dx实测4.0px vs 探针0.0（stride-4网格量化；冻结容差≤4.0内保持）。PCM=每cue对独立PCM16 oracle逐位（0 LSB delta 0.000e0）/链混≤2e-5/alt coin比率恰0.500000000/jump/land主alt字节同一。A04 native=970/970非零帧/ring head 970帧匹配/0 deadline miss/设备ToDesk Virtual Audio——D-04声学gap逐字具名。双入口blocked→ready；verify_g12b全量45/45（T-05代理跑）；gallery validate --all PASS（12 IDs/22子条目/6 locks）；verify_g12a --no-write绿（22 oracles）；tests/test_gallery.py 88 OK；引擎树终态净@32d7a81（引擎已证oracles经引擎公有证据路径同名引用，零引擎树瞬态）。**具名留白（诚实）**：H11全ZIP A→B battery=T-06（package_ab按名拒绝未声称）；A07 faults 53/54内容层复跑、50..57族+V-01生成器负控引引擎交付证据（钉定生成器二进制）；H06 letterbox/DPI/resize矩阵引引擎宿主面（t04_game_media）、内容层复测win+fail路径锚定合同。**协调者复核+b5e2391修复**：发现lock_generator_binary/lock_runner_binary以PE二进制sha作身份=不可复现（同源两次构建d742bd4f≠17ce0b07实证）；修复=身份改绑engine commit+rustc工具链钉（1.98.0 88d9e12ae）、二进制sha降为provenance注记；协调者亲跑：修复后43控制0失败（--generator供参）+--check-only 41/0对shipped receipts+audio_pcm suite 6行绿（引擎.sdk-source按tracked frozen快照prepare=681文件PASS后；partial suite正确拒写receipt）。scratch t05/ | AC-03/04 |
| T-06 | work | T-05 | 双入口全变体A→B/修复/冷再生/旧兼容，SD与移交折Plan，V-05/06 | AC-01..05 | [x] 2026-11-01：提交3142cb2（事故恢复：**外部进程在任务中途删除整个plan-artifacts/plan-006/**——非retention政策行为，T-04钉定二进制被毁；恢复=从同一钉树32d7a81+sdk-source 681+rustc 1.98.0=钉+依赖精确钉重建generator/runner、provenance shas按锁自身身份政策重钉（generator 20e5f8c9/runner dc0eb0f6）、**全部验收证据现场重新产出**（不携带历史绿）+launch-stable声明源+确定性包字节）+768d8c6（package_ab suite=checks/g12b体+verify_g12b编排+previews/g12-services/package-g12.json+README终态）。**package_ab（AC-05/H11闭合）**：单次调用EXIT=0——ZIP 106文件sha 295f30c4（字节可复现）→A解包+validate+4变体真GPU launch+18/18 battery rows→B**全新解包**（不借生产者checkout/target/系统字体/网络）→validate、lock类具名拒→恢复→绿、整根重定位→validate、4 launch、18/18 rows（身份链/真CPU run/PCM对bank oracle逐位/alt比率恰0.500000000/save-as关开×2/new-root）、closure-only冷再生×4字节等值；B侧hash==冻结钉（audio 42456729×2/hud 9b301b24/hud-alt 313cf127）。**H12六类**（打包副本上）全部具名拒→精确还原→同入口绿：source=behavior source closure identity、font=hud_invalid: fixed font bytes、bank=audio_invalid: declared hash/length、license=hud_invalid: font license identity、record=byte_length漂移同source、lock=gallery validate \"…does not match the verified PLAN-023 consumer identity\"+真重启绿。**计数（§5.4现场重算）**：legacy入口node迁移7/21（计划前6/21）+g12项新增1入口⇒12逻辑项不变/22入口（净+1）——README载明算术。**SD-01候选**scratch t06/sd-01-candidate.md（220行，020/023体例；四T-02澄清、D-04 gap逐字、A01..A08/H01..12映射表含案例数）。**终回归**：全battery 5 suites 30/30 rows+package_ab 18+18 rows+**46/46 controls** EXIT=0；交付tip --check-only EXIT=0（shipped acceptance+package receipt对fresh merge匹配、zip sha复现）；gallery validate --all PASS（12/22/6）；verify_g12a --no-write 22/22；单测88/26/18/13 OK；引擎树净@32d7a81；冻结产品/历史零触碰。内容侧工具顺修：多launch声明集稳定性+确定性zip时间戳（c14 controls每次live重导包zip）。协调者复核：4提交在树、--check-only 42/0亲跑、树净。scratch事故注记：t02..t05原始证据随删除消亡，其耐久摘要已折本文件§8/§9各行为准（Plan文件即耐久证据家）；t06/存（SD候选/handoff.md）

2026-11-01 / stage: work | plan_id: PLAN-006 | plan_revision: r2 | outcome: pass（T-01..T-06全work任务完成，execution_ready→execution_done） | worktree: D:/autostack/.wt/ag-006/ag-examples | branch: codex/plan-006-dev | base_commit: 29abaa7 | code_commit: 573bd1c(T-03)→48489c1(T-04)→a73705b+a0d41eb(T-05)→b5e2391(身份控制修复)→3142cb2+768d8c6(T-06终态tip 768d8c6) | dependency_revisions: auto-ui 32d7a81（023交付，detached只读）、auto-lang 174652b5c3/auto-web ec9c4ba/auto-down 7c4d5cb/auto-man 1eeac78（detached只读钉） | task_ids: T-01..T-06 | evidence: §8各任务行+scratch t02/t0304/t05/t06（t02..t05原始材料遭外部删除，摘要以本文件行为准） | 门禁汇总=协调者逐任务复验：verify_g12b controls 42/0（--check-only对shipped receipts亲跑）+T-05代45/45全量、audio_pcm suite 6行亲跑、gallery validate --all、verify_g12a --no-write 22、tests 88/26/18/13 | blockers: 无（四T-02澄清已折SD候选；D-04声学gap逐字保留；scratch删除事故已恢复且全部证据live重产） | AC-01..05全关（AC-01=T-01/T-02先证；AC-02=T-03产品+T-04锁/registry；AC-03=T-02/T-05 oracle逐项；AC-04=T-05生命周期/故障+T-04严格来源；AC-05=T-06 package_ab+H12六类） | next_responsible_role: review（T-07同树独立final，AC-06）；merge门=统一回归（verify_g12b全量+ suites+package_ab）在冻结baseline归merge裁量。授权沿用户/goal整链（work/review/有界修复/merge）+round2续令。

2026-11-01 / stage: review | review_scope: final | reviewer_identity: fresh独立子代理上下文（非人工；局限=机器可检证据，D-04声学gap保持具名） | plan_id: ag-examples/PLAN-006 | plan_revision: r2 | outcome: needs_fix（恰1低危F-R1-01） | worktree: D:/autostack/.wt/ag-006/ag-examples | branch: codex/plan-006-dev | reviewed_commit: 768d8c64e63a…（tip，树净） | base_commit: 29abaa7fc9e8… | dependency_revisions: auto-ui 32d7a810（实证=引擎HEAD）、auto-lang 174652b5c3/auto-web ec9c4bac/auto-down 7c4d5cbb/auto-man 1eeac78全detached钉、零junction | spec_inputs: 023 authoring spec @32d7a81（sha 0eeb158a，控制PASS）、SD-01候选 sha256 0bc6220faa4b2110de23f96d003ce9ba517864a54d05dd4469065aba44649118、T-02 freeze draft证实外部已删（耐久摘要在§8） | acceptance_results: AC-01..05全PASS（评审者亲跑：verify_g12b controls 44-45/0七次、5 suites逐个30行绿、全battery --check-only无漂移+package_ab 18+18行EXIT=0、gallery validate --all PASS 12/22/6、verify_g12a 22 oracles 0败、单测88/26/18/13 OK）；字节钉全exact（main.at 570d9daa、bank 90060B、字体/OFL、worlds 42456729×2字节同一/9b301b24/313cf127唯一delta=zone_zx 7.5→3.5、scenes仅gain）；历史audio路径对base diff为空；计数自example.json重算=7/21迁移、21 legacy+hud NEW=22、README算术相符；receipts恰8 legacy A名逐字+恰H01..H12零额外、runner dc0eb0f6==锁钉==盘上t06重建二进制；事故恢复自洽（rustc钉==实际工具链、receipts与本tip fresh battery字节匹配、b5e2391身份控制以两个不同PE构建证明可复现）；四T-02澄清全部判定与Plan/引擎spec一致（含(c)：A06断言比率0.500000000容差1e-6、PCM oracle=真独立RIFF解析器逐位0 LSB满足≤2e-5）；SD候选每可检主张匹配现实、suite行表与评审者运行恰合、零aspirational；§5.2语义对历史源逐项复现。自有反例（scratch副本已删）：closure字节翻转→具名拒、lock spec-sha漂移→FAILED: lock_authoring_spec、错误runner launch+未声明变体→具名拒exit 2、authored源翻转→origin具名拒、audio-main新输入驱动451 ticks（空隙/双跳/半空按/墙壁held）→零fault/state==0/count单调≤2/ordinals严格递增/真despawn | findings: F-R1-01（low；AC-02元数据/AC-06遗漏格式）：catalog/index.json title（行3）与platform_note（行219）仍"21 entries/21 subentries/HUD pending"——交付后过时（validate实时计数不受影响）；关闭oracle=改两串22/ready+gallery validate --all保持PASS 12/22/6+归档目录外grep净 | pending_closeout_gates: merge统一回归（T-08）、SD canonical落位（T-09）、归档/计数/清理（T-09/T-10） | next: work关F-R1-01（数分钟）→review重判AC-06 pass→merge。Plan文件未由评审编辑。

2026-11-01（F-R1-01修复+R2轮）：work提交c914956=catalog/index.json title/platform_note更新为22/ready（7/21迁移算术入note；validate --all复验PASS 12/22/6；归档目录外grep净——评审者更正：非归档命中仍存在但均非finding=字节冻结历史README受005 receipt hash绑定/004 005附件为期间文档/tests fixture串；闭包claim措辞过宽、实质正确；重序列化丢EOF换行=外观级不传播）。**评审R2复核暴露新F-R2-01（medium；AC-05 receipt validity at tip/AC-06 binding）**：catalog/index.json嵌入打包G12 ZIP（cmd_package原样携带顶层title/platform_note）→c914956改变了包字节→verify_g12b在c914956=45 run/1 FAILED（package_receipt）/EXIT=1；钉定：shipped receipt zip 295f30c4/catalog manifest 7d2650df==768d8c6过滤catalog；fresh重打包=zip 5b9f305769fd6e6a/catalog aa5c612b；其余105 manifest hash全匹配；根因联合=评审者闭包oracle误断"catalog非验收消费源"（oracle缺陷承认）+发现客观。**关闭oracle执行（协调者70d142b）**：钉定二进制完整无损（runner dc0eb0f6/generator 20e5f8c9于t06/target/debug）；verify_g12b live（无--check-only）--suites package_ab重产package-g12.json（zip 5b9f3057/catalog aa5c612b恰如钉定）→controls 46 run/0 failed/0 skipped；全battery六suites --check-only EXIT=0交付tip；validate --all PASS 12/22/6；树净仅receipt 2+/2−；锁零改动（盘上runner仍匹配dc0eb0f6 provenance钉）。教训入账：catalog=嵌入包的验收消费源，元数据修复须重产package receipt。F-R1-01关闭确认+F-R2-01修复完成，待评审终receipt。

2026-11-01 / stage: review | review_scope: final（终receipt） | reviewer_identity: fresh独立子代理（非人工；局限=机器可检证据；D-04声学gap保持具名=仅虚拟设备观察） | plan_id: ag-examples/PLAN-006 | plan_revision: r2 | outcome: pass | worktree: D:/autostack/.wt/ag-006/ag-examples | branch: codex/plan-006-dev | reviewed_commit: 70d142bcc8b74d4c9b54d4277ddd9f49d6392e2a | base_commit: 29abaa7fc9e878751470a406dd47240457063805 | dependency_revisions: auto-ui 32d7a810（detached实证）、auto-lang 174652b5c3/auto-web ec9c4bac/auto-down 7c4d5cbb/auto-man 1eeac78（实证、零junction） | spec_inputs: 023 spec 0eeb158a@32d7a81；SD-01候选 0bc6220f（评审实证准确） | acceptance_results: AC-01..05+AC-06全PASS于tip链（verdict.md详：字节钉exact、30+18+18 oracle rows live绿、receipts恰名绑定、计数12项/22入口独立重算7/21迁移、事故恢复自洽、五个评审反例具名严格、两findings恰按处方oracle关闭）；F-R1-01闭@c914956、F-R2-01闭@70d142b、零open；70d142b spot-diff恰package-g12.json 2+/2−=两钉行（zip sha 295f30c4→5b9f3057、catalog 7d2650df→aa5c612b）、46 controls 0 failed EXIT=0、全六suite --check-only 30+18+18行绿双绑定无漂移、validate PASS 12/22/6、树净、两验收receipt字节不变（ca88f54b/7b2aa4ed 62源绑定完好）、runner仍在盘匹配provenance钉 | pending_closeout_gates（pending非failed）: AC-07/T-08 merge统一回归、AC-08/T-09 SD-01 canonical落位+计数簿、T-10归档/fresh guard/清理 | evidence: t07/review/（verdict.md+commands.log R1..R41+novel-receipt.json） | next: merge（T-08）。

2026-11-01 / stage: merge | plan_id: PLAN-006:r2 | outcome: pass | prepared: reviewed 70d142b+SD候选逐字节落docs/specs/auto-graphics/gallery-audio-and-hud.md（sha 0bc6220f=评审绑定）worktree提交681901c（docs-only后裔） | rebase: master前进（29abaa7→6d8eb22含009查询迁移1f74c0e落地+本计划docs簿记），11提交重写：T-04处gallery.py包内容union冲突恰一处（009的021-lock ridealong∪006的023-lock ridealong，独立规则并存），余全净；union触代码→rebased tip刷新受影响验证=统一门全量（46 controls 0 failed+六suites 30+18+18行，package_ab live重产zip/receipts为交付内容） | 落地冒烟两轮打包修复：主检出重打包hash漂移→(1)c5e5987文本条目LF归一+条目mtime全钉（bank/font/ogg字节exact不动）；(2)c32de95 catalog条目源mtime残留钉死；zip fcdb3045跨checkout字节复现→receipts重产e574b58→主检出--check-only 42/0（package_receipt绿）+validate 12/22/6+verify_g12a --no-write绿=主检出known-good | landed: git merge --ff-only codex/plan-006-dev→master tip=e574b58（无merge commit） | canonical_verified: docs/specs/auto-graphics/gallery-audio-and-hud.md sha256 0bc6220f@master | archived: docs/plans/archived/006-… status:archived 提交f093815（registry 006行archived；本次工作树编辑全程入提交——023轮的git mv unstaged教训已吸收并双端验证） | cleaned: 见§8 T-10行 | 计数：10任务10/10，AC-01..08全关，交付e574b58；迁移7/21+HUD新增=12逻辑项/22入口与主检出validate一致 | AC-01..05 |
| T-07 | review | T-06 | 同树独立final逐项复审，finding回work，pass后merge门pending | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 冻结提交/输入与定向门/有效复用，实际合master | AC-07 | [x] 2026-11-01：prepared=reviewed 70d142b+SD候选逐字节落docs/specs/auto-graphics/gallery-audio-and-hud.md（sha 0bc6220f=评审绑定）worktree提交681901c（docs-only后裔）。master并发前进（009查询迁移1f74c0e落地+本计划docs簿记），rebase 11提交：T-04处gallery.py包内容union冲突一处（009的021-lock ridealong块∪006的023-lock ridealong块，两规则独立并存），余全净；**union触及代码→按技能在rebased tip刷新受影响验证**：统一门全量亲跑=verify_g12b 46 controls 0 failed+六suites 30+18+18行（含package_ab live重产：009新增工具经通用tools glob+62源绑定进包→zip/receipts现场重产为交付内容的一部分，receipts三文件 10+/8− 提交e5e4219）。**落地冒烟暴露打包checkout敏感性（两轮修复）**：主检出重打包hash漂移→①packager文本条目LF归一+全条目mtime钉（c5e5987）→②catalog条目源mtime残留钉死（c32de95）→zip fcdb3045字节跨checkout复现；receipts重产e574b58；主检出--check-only 42/0+validate 12/22/6+verify_g12a --no-write绿=主检出known-good。git merge --ff-only codex/plan-006-dev→master tip=e574b58（无merge commit）；canonical spec@master 0bc6220f复验 | AC-07 |
| T-09 | merge | T-08 | 本仓SD/来源/归档导航、audio迁移与HUD新增分开记账，不写派生JSON | AC-08 | [x] 2026-11-01：SD-01 canonical于交付链（0bc6220f@9431f5b后继e574b58未触）；归档导航=README registry 006行→archived/r2 10/10（迁移7/21+HUD新增=12项22入口分开记账、勘误/修复摘要）；本计划移docs/plans/archived/且status:archived（行锚定替换）；计数=§8 T-06行现场重算（7/21+1）与README/主检出validate一致；零派生JSON/零ledger写 | AC-08 |
| T-10 | merge | T-09 | fresh guard清树分支空组、实际输出全对账删scope/登记、最终计数/hash | AC-08 | [x] 2026-11-01：fresh guard clean后 git worktree remove --force ag-006/ag-examples（未跟踪仅gitignored构建残留随树消亡）+branch -d codex/plan-006-dev（was e574b58已landed）+五依赖树注销prune（auto-ui@32d7a81/auto-lang@174652b5c/auto-web@ec9c4ba/auto-down@7c4d5cb/auto-man@1eeac78）+空组rmdir（.wt现仅ag-examples主/edit-029/lang-906/os-052他会话）；plan-artifacts/plan-006全删（delete-at-merge；SD候选已landed canonical；t02..t05原始材料先前遭外部删除事故——耐久摘要以本文件§8/§9为准）；registry .retention/policy.json增ag-examples/PLAN-006行（cleaned/无holds）；交付后观察：本仓为库/内容研究仓无驻留生产二进制交付面（005/008同例）；批量回归due=本仓无.last-batch-regression.json（程序属auto-lang）不适用；10任务10/10，AC-01..08全关，交付commit e574b58 | AC-08 |

## 9. 复审记录

2026-10-30 / stage: new / plan_revision: 1 / outcome: blocked / next: 当时等013/005交付。历史仅规划0/10；原10任务/8AC/五V-S文档预检通过，不是实现或独立终审，完整正文见§4 Git来源。旧r1的013-only手写脚本路线、attachments/md与ledger写入/保材料做法被本r2替代，不再作为当前执行指令；原玩法/阈值/图声/包分母保留。

2026-11-01 / stage: new / plan_id: ag-examples/PLAN-006 / plan_revision: 2 / outcome: blocked（023尚未实际交付） / next: 后续用户启动且023交付后T-01/T-02。用户授权本次修订与前置规划，未授权实施。AC-01..08/T-01..10因新作者/消费依赖与现政策更新，新增旧audio迁移义务，原验收不降；0/10，未生成font/bank/项目/探针或运行图声。

2026-11-01规划预检：四合同0..10节、各10任务及work/review/merge归属、006保8AC/其它各9AC、各6组V-S/1SD与drafting0/10通过；新增正文/共同设计32个本地链接可解析，本仓编号独占分配后复扫唯一（UI下一024、AG下一011），依赖无环。G09原18名与G12音频原8名逐字各保留一次，G05原九require族保留；均是静态合同检查，不是新实现/可行性go/独立终审。本轮未创建实施树或提案Spec、未运行新增产品验证。

2026-11-01 / stage: goal / plan_id: PLAN-006 / plan_revision: 2 / round: 1 / from: start / to: user / status: drafting / outcome: blocked / worktree: none / commit: - / next: user。/goal"完成计划006"为本链授权（work/review/有界修复/merge），但T-01硬门未开：实测auto-ui/PLAN-023仍drafting r1、0/10（main 9e347d3、无archived/023分支/023树，.wt仅edit-029/lang-904/os-052），无冲突relay运行；依D-01不得凭013或草图实施，故本轮零实施写入。解除条件见§10 D-05。

2026-11-01 / stage: goal / round: 1 / to: done / outcome: blocked（用户裁定） / next: user。用户选择"006保持阻塞，到此为止"：023另行交付，本次goal不实施006任何阶段；现场保留（drafting r2、0/10、无树无分支、D-05记录裁定与重启条件）。023实际交付后以同一目标重启即可从T-01续起。

2026-11-01 / stage: goal | plan_id: PLAN-006 | plan_revision: 2 | round: 2 | from: user | to: work | status: drafting→T-01开启 | outcome: pass（D-05解除条件达成） | worktree: none→ag-006组创建中 | commit: - | next: work(T-01/T-02)。023实际交付核验：auto-ui master 32d7a81（13提交ff-only、range-diff 13/13全等）+SD canonical docs/specs/auto-graphics/node2d-audio-and-hud.md sha 0eeb158a@32d7a81+archived 10/10+清理完毕（guard clean、组空、scope删、registry登记）；023交付内容=components-2d-game生成器+Hud2V1准入+一次收口（≤4 cue+4槽，1计费）+真实GPU字形/PCM全oracle矩阵+source-build A→B消费合同——即AG006 T-01/T-02所需的Node声音/HUD作者能力。用户/goal续令"先交付023后回006"已由023合并完成兑现；本goal按D-05重启006执行链。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 023准确Node服务/槽/字符串/资源/公开准备与实际delivery | T-01核已交付Spec，T-02冻结，不凭013或草图实施 |
| D-02 | 三Coin/goal/failure/HUD的有限拓扑与完整callback峰值 | T-02按原≤8实例/32池先证；无法闭合回引擎/规划，不能删事件或提预算 |
| D-03 | source-build二进制与native设备实际可用性 | T-01/05核真实来源和非零PCM，无设备/错身份具名阻塞，不冒充历史认证 |
| D-04 | 009/010并行共享工具与库存 | T-01/T-04核owner短窗与实际分母；内容可以独立准备，共享接线顺序落地 |
| D-05 | T-01硬门：023仍drafting r1 0/10未交付，006无法开工（D-01禁止凭013/草图实施） | 2026-11-01用户裁定：006保持阻塞，023另行交付；交付后以同一目标重启本goal即从T-01/T-02续起（§9 round1 receipt 476534c为准）。绕开023属改目标/验收，须用户明示 |
