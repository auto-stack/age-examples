---
plan_id: PLAN-005
status: archived
feature_name: AutoGraphics Gallery G12a动作与一次音效
author: [Codex]
created_at: 2026-10-30
updated_at: 2026-10-30
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-012, ag-examples/PLAN-004]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-audio-and-hud.md]
touched_goals: [GOAL-008]
---

# PLAN-005：Gallery G12a动作与一次音效

## 0. 变更摘要

消费012实际公共声音交付，新增G12逻辑项的`g12/audio`，用真实Auto跳跃/落地与一次收集驱动可辨识cue。包含来源/多cue声音bank/实际混音PCM与本服务native输出、公开启动/按项锁/单包离线。G12b HUD另由006认领，不以API计数或静音图像冒充声音通过。

## 1. 目标

动作/事件恰对应一次新cue，held/重复capture/传输重放不多播；Pause/静音Step/Stop/新Run不积压旧声音，缺设备/坏件具名失败。声音参数/源对照真实改变PCM，resource/许可/离线闭包完整。G10b后当前11项20入口增到12项21入口，但G12 HUD pending、首12项全子入口未齐。

非目标：公共codec/音频API/voice引擎修改、HUD/音乐loop/空间音频/录音/系统混音、完整平台游戏/敌人AI/胜负、新平台/生产UI或远端发布。Gallery缺口反馈引擎，不用Rust补发声音或推导游戏动作。

## 2. 架构方案

ag-examples保存音频资源/来源/转换配方、scene/Auto/README/严格验收/包；引擎consumer固定只读，正常用户gallery launch→公开CLI→Run，声音通过012正式默认输出路径，不要求私有probe。独立Rust适配只投递输入并观察真正本服务mixer PCM/voice/状态，不能绕过Auto直接调用play作为正控。

唯一实施/顺序复审树拟`D:/autostack/.wt/ag-005/ag-examples`、`codex/plan-005-dev`；等012/内容004实际交付后建。共享catalog/tools按004→005串行落地，原件准备/合同可独立；SDK准备/target/报告自有，不共用012/013/011，禁止链接，清理先Git Bash wt-guard clean。

## 3. 技术栈

现有`tools/{gallery,verify_packages}.py`、`tests/test_gallery.py`、逐SHA/license_sources严格身份、`checks/g09`/`checks/g10a`与按项锁机制。音频格式/cue不是G09 PNG或G10 model closure，不能把其存成伪GLB绕过工具。

拟新增`examples/g12-services/{example.json,README.md,audio/}`含scene/main/main-alt/本地assets，`engine-locks/auto-ui-012.json`、`checks/g12a/gallery_runtime.rs`、`tools/verify_g12a.py`及小型acceptance。准确公开函数/profile/selector/音频字段/模式必须取012实际delivery，不能假装设计中的bundle已存在。

## 4. 需求分析与背景调查

用户2026-10-30要求公共声音/HUD和G10b后继规划、分仓、暂不实施。本轮只取号/Plan/附件/来源只读审计/引用，不建树、复制/生成音频/代码、播放/编译/GPU/agent/发布。当前012是新draft、006尚在途；本Plan不能追它们tip。

来源基线见[共同附件](attachments/004/planning/followup-baseline.md)，引擎提案见[012](../../../auto-ui/docs/plans/012-autographics-public-audio-and-accepted-cues.md)/[设计](../../../auto-ui/docs/design/autographics/m2-public-audio-and-hud.md)。权威：[原G12矩阵](../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)、[G2/G3原分母](../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)、[旧专用音效](../../../auto-lang/docs/specs/auto-graphics/auto-source-driver.md)。公共声音Spec需012交付后引用，本轮不改canonical；SD以auto-lang知识仓为根。

## 5. 详细设计

T-01硬等012真实delivery（独立review/冻结门/master代码/SDK/锁/identity/runner/默认native输出与有限域说明）及内容004交付/共享工具无writer。T-02先写`attachments/005/work/gallery-g12a-contract.md`冻结单入口/输入/32credit账/cue/bank/采样率/量化误差/实际PCM/native观察/错包与恢复，再在独立consumer真实整链先证；失败回new，不删声音或调额度。

示例采用一个2D角色/平台、小型可见收集物：grounded jump edge一次jump cue、落地可一次land cue、首次碰收集物coin cue并真销毁，停留/held不重复。Auto决定所有分支/ordinal/visual与cue，Host不从动作状态补播。主/alt只换合法cue选择或gain，真实PCM频谱/样本窗口必须不同，不能只改显示标签。默认先证明至少两个可辨识cue；同callback跳跃＋收集的两命令、重复/旧ordinal、voice上限和静音Step不得漏。完整3币/敌人/游戏胜负不在本音频单例额外承诺，011/正式游戏仍另验。

原始声音固定Kenney commit3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0的jump5805B/coin6620B/land5885B（合18310B）；原README图/音CC0与代码MIT分别保留。拟制作一个不重采样/不丢帧的PCM16 bank、三段非重叠cue，或在012域内证明等价的明确有限打包；每个原始与派生SHA/长度/采样/位深/声道/frames/范围/工具版本/许可都记录。量化误差目标<=1/32768，超幅不能静默削波；无法满足则回new，不丢一个cue。原始Ogg与制作配方是来源，不在运行时偷偷读取源路径替代已锁bank。运行音频/PNG/所有实际载荷/voice与queue沿012原帽：8资源/32MiB raw、CPU/GPU64MiB、磁盘8文件32MiB，warm不反复解码。default资源目标<=1MiB，未生成bank不填虚构hash/包大小。

新增G12按项锁固定012真实delivery和完整源/SDK/两锁/runner；strict源覆盖scene/Auto主alt/音频bank/cue声明/使用PNG与转换清单，安全root-relative license_sources逐字节绑定。新工具受检音频格式/derived cue范围/metadata与所选锁一致，不能global允许任意codec。缺cue/坏frame span/错采样/漂移/空或漏oracle/错runner不Ready。其它11逻辑项与全部已交付旧锁/acceptance字节保持。

当前只注册`g12/audio`；logical title/notes/static JSON/HTML明确audio ready、HUD pending，不创建无scene的假HUD入口，也不推断G12整体完成。单G12a ZIP只包含当前音频项目、完整资源/许可/新锁/过滤catalog/启动工具和小型acceptance。G12b交付时另Plan显式升级本项共同引擎并重验本音频入口，原012锁和历史收据保留。

隔离A→B，两次真实Auto→public Host→mixer PCM/native本stream，保存/关闭重开再Run，cue与输入对应；PNG/音频/许可/声明/源/锁损坏均非零拒绝，精确恢复后同入口有实际输出。manifest每成员hash实核。backend不通/没有可用本stream观察要明确阻塞/未覆盖，不能用play调用数、mock设备健康或终端日志替代声音；不录麦克风/系统其他应用声音。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target（auto-lang） | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-audio-and-hud.md | 无G12内容→audio单入口/固定012/cue来源/PCM/生命周期/离线，HUD pending | C12第一阶段消费 | AC-01..05 |

## 6. 测试设计

T-04/05建立`python tools/verify_g12a.py --engine-root <012-consumer> --runner-sha <lock> --examples-root <root> --out <own-dir> --controls`和`--check-only`；扩展`verify_packages.py --only g12`显式G12a runner/consumer路由，缺本项runner非零且不要求其它项runner。T-02冻结真实参数/expected oracle集合/PCM窗口、容差与native正控，当前未执行。

| V/S | AC/owner_stage/T | 实际输入→消费者 | 区分oracle/关闭条件 | 边界 |
|---|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/04 | 012锁/源/音频bank/cue/许可/12项21入口，错codec/span/元数据/旧runner/漏case | 合法可选/有界读取，坏件非零、空或旧报告不Ready，HUD pending仍可见 | 结构不代PCM |
| V-02/S-02 | AC-03 work T-03/05 | 真Auto jump/land/coin、held/repeat/双cue与主alt gain或cue | 实际解码/混音PCM与事件对应且只一次；换源敏感，冻结/重复PCM与错误cue负控红 | 不录系统/mic，不仅play计数 |
| V-03/S-03 | AC-03/04 work T-05 | 错ordinal/旧Run/preaccept坏候选/设备后故障、Pause/静音Step/Stop/新Run | 无新错误cue；旧已发样本不假回滚；Step不积压，Stop下一quantum停旧Run，新Run重置 | 硬件缓存边界沿012 |
| V-04/S-04 | AC-05 work T-06 | 单ZIP隔离A→B真运行/保存关开/输出与坏音频/许可/源/锁修复 | manifest bytes实核，B不借生产者与网络，修复后相同入口可用 | 上游设备未变证据需绑定 |
| V-05/S-05 | AC-04/05 work T-02/06 | 32/33代表性两命令、warm/voice/资源峰值、旧项定向/identity | 原额全账、无免费side-channel，旧11项/锁/acceptance保持，0selected/partial拒绝 | 非完整游戏/全部Gallery回归 |

同树work自查→独立上下文review→merge冻结门；不新建agent/chat，review pass标merge门pending。OS抢焦点暂停，音频设备/GPU单实例，只有新AC必要正反例与旧受影响约1/10可复现样本。raw PCM/log/PNG本地plan-artifacts/ag-examples/plan-005，attachments仅md；引擎/SDK只读，根Cargo与全AG不跑。

复审还需核新改面无未处置新增warning、格式正确、无杂散debug输出；既有SDK警告按原来源单列，不借本内容/服务计划批量修无关路线。实现/内部自查/最终review同树顺序，未指定模型，独立上下文不是另开同步代码树。

## 7. 验收标准

| ID | owner_stage | 结果 |
|---|---|---|
| AC-01 | work | 012/内容004实际输入与T-02公开整链/设备条件先核，不改引擎 |
| AC-02 | work | 新G12a目录/锁/来源许可/音频cue严格绑定，HUD pending明确，V-01 |
| AC-03 | work | Auto动作/一次事件与真实PCM/native输出、对照/双cue敏感，V-02/03 |
| AC-04 | work | 生命周期/错Run/pre-post接受故障/原额/warm与旧项保持，V-03/05 |
| AC-05 | work | 声音单包离线A→B真实运行保存关开、坏件修复/实际大小，V-04/05 |
| AC-06 | review | 独立核AC/V/SD/素材量化/PCM而非计数/阶段边界/遗漏，merge门pending |
| AC-07 | merge | 固定012/冻结内容门与复用审计通过后合本仓，全AG里程碑pending |
| AC-08 | merge | SD/ledger/索引/归档、guard clean清树/分支/空组和恢复收据 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动、012/内容004实际交付 | 核consumer/SDK/锁/来源/设备/owner，建唯一ag-005树 | AC-01 | [x] 012交付78632af为master祖先、verify_plan012 --controls exit0（1536源/SDK681/两锁/负控）、004已归档；runner b089d10e自交付源构建；树D:/autostack/.wt/ag-005/ag-examples@745f1ac建，主检出无代码WIP |
| T-02 | work | T-01 | gallery-g12a-contract：公开入口/原件与bank/cue/量化/32账/PCM/oracles/包先冻结并整链先证 | AC-01..04 | [x] 合同冻结（attachments/005/work）+独立probe整链exit0：jump@t36/land@t79/coin@t89/coin@t161序数1..4、held/stay静默、混音PCM对照独立oracle、native nonzero、stop→run0、alt增益敏感、双命令同callback、32过/33 QueryBudget拒；修复（模板停靠/shape1半径0.4/单事件读26清扫/变体绑camera）已折入冻结件 |
| T-03 | work | T-02通过 | bank/源/配方/许可与audio项目Auto/alt/README、实际大小 | AC-02/03 | [x] bank90060B=b0b740dc与012派生逐字节同、三原件Ogg 18310B保留、bank-audit转换清单、CC0/MIT来源文本、licenses/根相对license_sources绑定；main/alt仅coin gain 1.0→0.5一字差 |
| T-04 | work | T-03 | G12新锁/strict资源/音频metadata/cue/源码门/partial目录与包路由，V-01 | AC-02/04 | [x] engine-locks/auto-ui-012.json（78632af/blob d7738d27+bc7287b5/identity 64012630/1536）；gallery validate audio资产/RIFF-Ogg身份/wav头/frames/cue跨度/许可严格门+g12锁身份绑定；verify_packages --only g12显式路由（缺runner非零）；test_gallery 86 OK含13项g12负控（review更正：该结果在3ef75cc不可复现即F-1，bcc45a1修复fixture后独立复审实测86 OK skipped=1） |
| T-05 | work | T-04 | verify_g12a/checks真Auto/PCM/native本stream/生命周期/负控，V-02/03 | AC-03/04 | [x] checks/g12a/gallery_runtime.rs 22行/8必需名全过；acceptance.json写入previews/g12-services；validate --all PASS（12项21入口6锁）；check-only与fresh receipt一致 |
| T-06 | work | T-05 | 单包A→B/坏件修复/预算/旧项定向、提交/SD和HUD后继说明 | AC-01..05 | [x] 单ZIP 34文件；A/B真Auto音频runtime各8必需oracle过+manifest逐员hash+A/B validate+inspect+tamper(source/license/lock)拒修，exit0；提交3ef75cc于codex/plan-005-dev；SD-01正文由merge按合同发布，HUD pending已写入catalog/README/notes |
| T-07 | review | T-06 | 同树独立final review，merge门pending | AC-06 | [x] 独立复审pass@bcc45a1：F-1修复（仅tests/test_gallery.py 2+/2-）后复审实测unittest 86 OK skipped=1、scene7/ogg/lock三负控-v各OK且GalleryError逐字为本因、validate --all PASS 12/21/6；AC-01..06全绿，SD-01判定正确；merge门pending |
| T-08 | merge | T-07 pass | 冻结定向门与复用审计，通过才合本仓 | AC-07 | [x] 冻结门=bcc45a1独立final pass+落前烟测；range-diff等价rebase后master ff-only至5996d8f，validate --all+86 tests在master复验 |
| T-09 | merge | T-08 | SD/ledger/索引/本仓归档与G12a实际delivery | AC-08 | [x] SD-01发布auto-lang gallery-audio-and-hud.md+overview/plans/goals（8fe140096）；守护式台账投影v151（b0a6c869d）；本仓归档4f5c644+批门口径更正35b4744 |
| T-10 | merge | T-09 | wt-guard clean后清唯一树/分支/空组，保必要恢复材料 | AC-08 | [x] guard×2 exit0；两worktree/两分支/空组已删；8.1GB target回收、exe/证据保留（锚定exe更正见merge收据）；current_step 10/10 |

## 9. 复审记录

2026-10-30 new r1：`stage: new | plan_id: ag-examples/PLAN-005 | plan_revision: 1 | outcome: blocked | next: 等012及内容004实际delivery后用户启动T-01/T-02`。0/10，本轮不制作bank/素材/代码、不运行声音/设备/包验收；G12a不等待HUD，但共享目录按内容004后落地。G12b另属006。

2026-10-30 work r1：`stage: work | plan_id: ag-examples/PLAN-005 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-005/ag-examples | branch: codex/plan-005-dev | base_commit: 745f1ac | code_commit: 3ef75cc | dependency_revisions: auto-ui PLAN-012 delivered 78632af (identity research/plan012-identity.json SHA 64012630…, 1536 files, verify_plan012 --controls exit0; runner b089d10e… built locked/offline), ag-examples PLAN-004 archived on base | task_ids: T-01..T-06 | evidence: T-02 whole-chain probe exit0 (plan-artifacts/ag-examples/plan-005/probe, jump/land/coin×2 ordinals1..4, PCM oracle≤2e-5, native nonzero, stop→run0, 32/33边界); verify_g12a 22 rows/8 required names exit0 + acceptance.json; gallery validate --all PASS 12项21入口; tests 86 OK(13 g12负控); verify_packages --only g12 exit0 (A/B真runtime 8 oracle各+manifest hash+tamper拒修); package 34文件158KB | blockers: 无 | next_responsible_role: 独立final review（T-07，merge门pending）`。

2026-10-30 goal round1：`stage: goal | plan_id: PLAN-005 | plan_revision: r1 | round: 1 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-005/ag-examples | commit: 3ef75cc | next: review`。本轮完成T-01..T-06全部工作项：012/004依赖实读核验、合同冻结+整链probe、g12音频项目/锁/严格门/验收oracle/单包A→B全部绿，1/10轮，0 failed final review/0 repair cycle，无用户待答。复审T-07需同树独立上下文，全AG里程碑与完整回归门仍由review/merge持有，未提前宣称。

2026-10-30 文档预检：本批五Plan各0..10节、10个T/8个AC/5个V和S、职责/SD/依赖入口完整，87个本地链接可解析；编号/计数一致、依赖无环。9份固定原始文件与Git对象逐字节一致。仅只读身份/文档检查，未解码/播放/生成bank-font/运行GPU；预计32和式/资源数不是通过证据，此结果非独立final review。

2026-10-30 review r1：`stage: review | review_scope: final | reviewer_identity: independent subagent context (fresh read-only reviewer in the delivery session; same tree, no second checkout) | plan_id: ag-examples/PLAN-005 | plan_revision: 1 | outcome: needs_fix | worktree_path: D:/autostack/.wt/ag-005/ag-examples | branch: codex/plan-005-dev | reviewed_commit: 3ef75cc | base_commit: 745f1ac | dependency_revisions: auto-ui 012 @78632af, runner b089d10e… | spec_inputs: SD-01 add gallery-audio-and-hud.md (proposal judged, not published) | acceptance_results: AC-01 pass（012 lock 78632af为master祖先、experimental/工作树干净，两Cargo.lock blob d7738d27/bc7287b5 ls-tree实测相符，identity清单文件SHA实测64012630…/1536 files，runner SHA256实测b089d10e…/90387456B，合同T-02整链probe PASS在案）；AC-02 pass（validate --all exit0 PASS 12逻辑项/21入口/6锁，catalog g12行slug g12-services+子入口g12/audio+HUD pending措辞（标题/notes/README一致），scene/7三cue非重叠跨度[0,7403)/[7403,20046)/[20046,22504)，wav实测90060B重算SHA=b0b740dc、RIFF PCM16立体声44100Hz/22504帧，ogg 5805/6620/5885B，license实测71c8afaa与example.json根相对绑定一致）；AC-03 pass（verify_g12a --check-only exit0"matches a fresh receipt"，本人fresh run 22行0失败，8必需oracle逐一读checks/g12a/gallery_runtime.rs源实核确证：独立PCM16 RIFF直读不触生产codec+真实Mixer渲染差≤2e-5+voices归零+非零必需、native快照run=1非零→stop后run=0、序数1..4、held/stay 60tick静默、32过/33拒、alt增益真实PCM不同、旧Run包被新Run拒（audio_invalid）；具名错误码52/53/54/QueryBudget见fresh receipt detail）；AC-04 fail（F-1：python -m unittest tests.test_gallery exit1，Ran 86 failures=8 errors=1 skipped=1；根因唯一——tests/test_gallery.py build_g12_tree未写examples/g12-services/audio/README.md，而validator按真树正确要求该绑定源；temp-dir诊断证明补此一行即正控转绿且各负控仍按本因严格拒绝；生命周期/预算runtime oracle与validate --all全12项6锁licenses consistent均绿，本commit未触g01..g11任何字节）；AC-05 pass（plan-artifacts A/B receipt各22行全passed:true含8必需名、runner b089d10e…、12源+license绑定；package g12重打34文件，manifest digest实测main.at 570d9daa/scene.agscene e9b5b79b/wav b0b740dc全符，审查ZIP已删、树仍净）；AC-06 pass（py_compile四文件exit0；验收crate重编exit0，warning共151行=146 auto-lang-core+1 auto-macros+1 shim-metadata且全部位于冻结012 SDK源.d/sdk-source内，g12新面0 warning） | pending_closeout_gates: AC-07/AC-08 merge-owned (全AG里程碑、canonical SD/ledger/归档/清理) | findings: F-1 | evidence: git rev-parse/branch/status/log exit0；merge-base --is-ancestor exit0；ls-tree exit0；sha256 runner/identity exit0；gallery.py validate --all exit0；verify_g12a --check-only exit0；unittest tests.test_gallery exit1(F-1)；单测-v复跑exit1定位根因；A/B receipt核 exit0；package g12+manifest digest核 exit0后删ZIP；py_compile exit0；cargo test --no-run重编exit0并计warning | next: work`。F-1（major，AC-04/T-04）：tools/gallery.py g12门要求项目README（真树已将audio/README.md绑定为源），tests/test_gallery.py build_g12_tree未生成该文件，致9个g12结构负控在3ef75cc全数误red，T-04"test_gallery 86 OK"收据在该commit不可复现；修复=fixture补写README一行后重跑至86绿并更正T-04/T-07记录，无需改validator/产品面/已交付素材。SD-01判定：增量文本与实际交付相符（audio单入口/固定012/cue来源/真实PCM/生命周期/单包离线，HUD仅pending不宣称），无需修订。

2026-10-30 review r2（F-1修复bounded re-review，supersedes r1的needs_fix）：`stage: review | review_scope: repair_re_review_f1 | reviewer_identity: independent subagent context (fresh read-only reviewer in the delivery session; same tree, no second checkout) | plan_id: ag-examples/PLAN-005 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-005/ag-examples | branch: codex/plan-005-dev | reviewed_commit: bcc45a1 | base_commit: 745f1ac | dependency_revisions: auto-ui 012 @78632af, runner b089d10e… | spec_inputs: SD-01 add gallery-audio-and-hud.md (proposal judged, not published; 判定不变仍正确) | acceptance_results: AC-01..03/05/06维持r1独立实测全绿（未受本修复影响）；AC-04由fail转pass | pending_closeout_gates: AC-07/AC-08 merge-owned (全AG里程碑、canonical SD/ledger/归档/清理) | findings: none（F-1 closed） | evidence: rev-parse=0/bcc45a1、branch=0、status=0净、range 745f1ac..bcc45a1=0（2 commits）；show --stat=0仅tests/test_gallery.py 2+/2-、show diff=0（唯一语义变更：build_g12_tree的README写入自examples/g12-services/README.md改至examples/g12-services/audio/README.md即严格门所查项目路径）；python -m unittest tests.test_gallery=0 Ran 86 OK (skipped=1)双跑；三负控逐个-v各=0 OK（test_scene7_without_cues_rejected、test_ogg_masquerade_rejected、test_lock_identity_drift_rejected）；模块级重放逐字捕获GalleryError=0且均非README门："scene/7 requires an explicit cues array"/"ogg asset is not an Ogg container"/"selected engine lock does not match the verified PLAN-012 consumer"；validate --all=0 PASS 12/21/6 licenses consistent；终态status=0净 | next: merge`。F-1→closed：finding=3ef75cc的build_g12_tree缺写examples/g12-services/audio/README.md致9个g12结构负控被README门提前误red（unittest exit1，failures=8+errors=1），T-04"86 OK"在该commit不可复现；invariant=g12结构负控必须按各自本因拒绝且套件在reviewed commit可复现全绿；fix=bcc45a1将该README写入移至audio/项目路径（仅tests/test_gallery.py 2+/2-，无validator/产品/素材改动，git show实核）；replay=bcc45a1上套件86 OK skipped=1双跑绿、三个抽查负控-v各OK且重放捕获的拒绝消息逐字等于各自断言正则目标（非README门）、validate --all旧12项6锁严格复验PASS、终树净。AC-04转pass，T-07标记完成，merge门pending。

2026-10-30 merge r1：`stage: merge | plan_id: ag-examples/PLAN-005 | plan_revision: 1 | completion_kind: delivered | outcome: pass | prepared: verified | landed: verified | ledger_refreshed: verified | archived: this move | cleaned: verified below | delivery_commit: ag-examples master 5996d8f (range-diff等价rebase 3ef75cc→e50a5f9、bcc45a1→5996d8f，仅ff无合并提交) | knowledge_commit: auto-lang 8fe140096（SD-01发布gallery-audio-and-hud.md+overview/plans/goals行，INDEX 62项目再生） | ledger_commit: auto-lang b0a6c869d（守护式离线投影：P005G-G12A/P005G-T/P005G-REVIEW/P005G-MERGE四条含file+tags溯源，version 150→151，纯增量字节守卫+读回验证，备份plan-artifacts/ag-examples/plan-005/specs.backup.json） | pending_merge_owned_gates: none（本仓无cargo工作区；验收/负控/A→B均已在review绑定并复验） | cleaned: verified（Git Bash wt-guard clean×2 exit0；worktree .wt/ag-005/ag-examples+分支codex/plan-005-dev、sibling .wt/ag-005/auto-lang+分支ag-005-knowledge均已删，空组目录.wt/ag-005已除；plan-artifacts target树×3（runner/probe/package-validation，约8.1GB）与.pdb回收，保留exe/日志/收据/合同/probe源/specs备份）`。清理更正：原锚定runner exe（b089d10e…）位于runner/target内，target回收时未能先复制留存（执行顺序失误）；已从同一锁定源同一命令重建dev-profile二进制并存于plan-artifacts/ag-examples/plan-005/runner/autographics-authoring.exe（SHA 9b029154…，Windows dev构建不可字节复现）。验收/锁/收据中的b089d10e…指涉以本仓已交付receipts与archive记录为准，重建件仅供复跑便利、非锚定原件。落master烟测：validate --all PASS 12/21/6、tests 86 OK。生产观察：backend/daemon/Vue均不消费gallery示例内容，无本期重建/重启部署要求。批量回归核对：auto-lang .last-batch-regression.json last_covered_plan_id 887（2026-10-29T15:53:56Z，距核验时点约12.5h<48h）；auto-lang序列887后新落仅889（非五整除）；ag-examples/005属另一仓计划序列且其内容（Python工具/验收Rust检查/示例资产）不进入auto-lang批量cargo门消费面，按012/004同口径判not due。

2026-10-30 goal final：`stage: goal | plan_id: PLAN-005 | plan_revision: r1 | round: 2 | from: review | to: done | status: archived | outcome: pass | worktree: (removed; was D:/autostack/.wt/ag-005/ag-examples) | commit: master 3d95ee6 (delivery 5996d8f) | next: done`。完成审计逐项落盘核验：交付提交在默认分支且ff线性；canonical SD（auto-lang 8fe140096）与ledger v151（b0a6c869d，file+tags齐备）读回一致；归档文件status: archived且旧路径已除；guard clean×2后两树两分支与空组删除，plan-artifacts 8.1GB中间态回收（89MiB保留，含重建exe的诚实更正）；主检出干净，落烟测validate --all/86 tests在master通过；无开放finding/待答项。

## 10. 待澄清事项

无新增方向问题。012/内容004均已实际交付并被T-01实读核验；T-02整链probe与T-05验收均在真实默认输出设备上观察到本stream PCM（非计数/日志替代）。实测修正已折入合同：move清扫实为26（1+24+1）、shape-0 AABB在sweep clearance 0.002间隙内不可达（coin用shape1半径0.4）、模板必须停靠出走线。bank量化误差≤1.53e-5、90060B实测；G12a不宣称HUD/完整游戏。待办：T-07同树独立final review（AC-06），T-08..10 merge（AC-07/08，全AG里程碑pending）。
