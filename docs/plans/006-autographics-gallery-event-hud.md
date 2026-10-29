---
plan_id: PLAN-006
status: drafting
feature_name: AutoGraphics Gallery G12b事件计数与公共HUD
author: [Codex]
created_at: 2026-10-30
updated_at: 2026-10-30
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-013, ag-examples/PLAN-005]
supersedes_spec_components: [docs/specs/auto-graphics/gallery-audio-and-hud.md]
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-006：Gallery G12b事件计数与公共HUD

## 0. 变更摘要

消费013实际HUD交付新增`g12/hud`，真实Auto三物品一次收集/0..3/Playing/Won/Failed、visual/音效/HUD同次接受、新Run复原。G12整项固定升级013，重验audio入口，完整单ZIP包含audio+hud。引擎不在内容仓实现。

## 1. 目标

新鲜GPU实际字形与真实Auto计数/状态/PCM一致，不用Iced编辑面板/DOM/日志或旧截图代替；坏件/错误身份拒绝、补齐恢复，字体/声音与项目完整离线。内容005后12项21入口增到12项22入口，G10/G12全部必需子入口通过才算矩阵齐备；统一引擎矩阵/发行和全AG/Gallery里程碑仍pending。

非目标：公共HUD/codec/typed packet、生产UI/交互/IME/CJK/深度UI、完整游戏/敌人系统、新平台/网站/远端发布。Rust适配不更新score/胜负或补声音。

## 2. 架构方案

game state/计分/胜负/声音ordinal/HUD文本由Auto产生；固定引擎只读，checks只投递/观察。正常gallery launch仅公共CLI/Run，GPU HUD在游戏surface，不拿旧Squash Score路径当新公共能力。

唯一实施/顺序复审树拟`D:/autostack/.wt/ag-006/ag-examples`、`codex/plan-006-dev`；013与内容005实际交付后核master创建。主检出簿记，自有consumer/SDK准备/target/报告，禁止链接；Git Bash wt-guard clean后清树，不覆盖其它WIP。

## 3. 技术栈

现有tools/gallery、verify_packages、source/license_sources/按项锁机制与G11/G09真Auto/GPU适配；未来005的`examples/g12-services/audio/`及verify_g12a。拟新增同项`hud/{scene.agscene,main.at,main-alt.at,assets/}`、`engine-locks/auto-ui-013.json`、`checks/g12b/gallery_runtime.rs`、`tools/verify_g12b.py`与双入口acceptance。正式API/selector/slot/bundle/TTF/schema取013真实delivery，不预设编号。

## 4. 需求分析与背景调查

用户2026-10-30授权G10b及公共声音/HUD后继规划、分仓、暂不实施。本轮只计划/来源/验收合同及引用，不建树、复制/生成资源/scene/Auto、编译/播放/GPU/OS/agent/发布。013和内容005尚未实施，不反向阻塞它们。

来源与指纹见[附件](attachments/004/planning/followup-baseline.md)，公共提案见[设计](../../../auto-ui/docs/design/autographics/m2-public-audio-and-hud.md)与[UI013](../../../auto-ui/docs/plans/013-autographics-public-hud-and-presentation-state.md)。权威：[G11](../../../auto-lang/docs/specs/auto-graphics/gallery-runtime-objects.md)、[G12矩阵](../../../auto-lang/docs/design/autographics/m2-gallery-and-capability-matrix.md)、[原游戏分母](../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)。SD以auto-lang既有知识仓为根，本轮不编辑canonical现状。

## 5. 详细设计

T-01硬等013独立review/冻结门/master实际SHA/SDK/两锁/current identity/runner与正式HUD/音频说明，以及内容005交付/共享工具无writer。T-02先写`attachments/006/work/gallery-g12b-contract.md`，冻结输入/Auto状态/触发读取/价格/字形ROI/PCM/viewport/新锁与双入口包，独立consumer公开整链先证；不足回new，不调32或由Rust计分。

hud入口为一个2D角色、有限静态平台、三个间距足够的真实实例物品、危险/界外失败区与集齐才赢的目标。每个不同ID首次有效触碰加1并真销毁，stay不重复；HUD依次0/1/2/3及Playing/Won/Failed，jump/coin/必要land cue各一次。胜败后fresh Enter开新Run，计数0、三新实例、角色/相机/ordinal/HUD一起复原，held Enter不连重开。几何N产生→N+1读取沿原语义；在读取那次candidate中计数/销毁/文字/声音共同接受，不额外排队错局。

移动回调正常每次一个事件，物品布局保证；收集分支读next/pair＋缓存handle/已收集标志，不需无用phase/source getter，例1 snapshot+26 move+1 grounded+1 next+1 pair+1 despawn+1 bundle=32；goal需要phase时不销毁，均须T-02真实校准。这不证明完整游戏并发尖峰已解决；G11同tick多事件/旧代证据只按未变边界复用或有限变体重验，不能删不同ID只一次语义。main-alt合法移动危险或改变收集顺序，实际HUD/PCM/结果须变化，不能只换字面文本。

字体只用013冻结的Lilita One原件、完整OFL/RFN与source SHA，不改字体后沿原名发行；bank来源/量化沿内容005。TTF/PNG/bank/cue/许可/制作来源严格绑定，全部计013原8身份/32MiB raw、CPU/GPU各64MiB、disk8文件32MiB；必要资源目标<=1MiB。实际长度/字节hash/atlas账/包大小T-03/06测量，不依赖系统font、缺字补空格或免费字体预算。

HUD位于游戏viewport固定角，不随world camera移动；letterbox/DPI/resize/clip/未知字符拒绝沿013。坏HUD/资源/prepare拒整个candidate且无新错误cue；postaccept设备故障具名Fault保最后接受图/HUD，不承诺撤回声音。Pause冻结、neutral Step仅一次可视tick且静音消费新cue，Resume不补播；Stop回default、fresh Run无旧文字/输入/voice队列。

**整项升级显式认领**：G12 engine.lock切至013实际新锁，原auto-ui-012.json保留；audio源/bank/许可字节保持，原所有必需音频oracles在013下新验，005收据保持历史。其它11逻辑项/锁/acceptance不跟升。只扩受检TTF/HUD与对应能力/metadata，不放宽任意codec/font/pin；错runner/partial/源漂移/漏oracle不能Ready。

两入口都通过才在title/notes/static JSON/HTML标audio/HUD ready；G10b须已有delivery，当前inventory12项22入口，不跳过统一引擎矩阵/发行/全AG。单完整G12 ZIP含两个项目/源/TTF/音频/许可/新锁/过滤目录/工具/小型acceptance，固定engine独立带入。隔离A→B两入口真Auto/GPU/PCM、保存关闭重开再Run；坏font/bank/许可/源/锁/slot→拒绝→精确恢复同入口可用，manifest每文件bytes实核，inspect/hash不代图声。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target（auto-lang） | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/auto-graphics/gallery-audio-and-hud.md | audio ready/HUD pending→固定013双入口/0..3及胜败/事件音效/TTF闭包/新Run与共同包，保012历史 | C12两阶段消费完整 | AC-01..05 |

## 6. 测试设计

T-04/05建立`python tools/verify_g12b.py --engine-root <013-consumer> --runner-sha <lock> --examples-root <root> --out <own-dir> --controls`和`--check-only`，适配verify_g12a及`verify_packages.py --only g12`的013显式路由；T-02先冻结实际参数/exact case/字形和PCM窗口/容差，当前未执行。

| V/S | AC/owner_stage/T | 实际输入→消费者 | 区分oracle/关闭条件 | 边界 |
|---|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/04 | 013/双入口/固定font-bank/许可/12项22入口，错012runner/坏slot/字形/错锁/漏case | strict源/根许可/能力门拒绝；完整case才Ready，旧项不跟升 | 目录不代图声 |
| V-02/S-02 | AC-03 work T-03/05 | 0→1→2→3、Playing/Won/Failed、未集齐终点/重复stay/三不同ID/主alt | 新鲜GPU数字/字形与真实Auto状态和PCM同接受步；旧截图/错字/冻结计分/多播负控红还原绿 | 不用日志/Iced label代HUD |
| V-03/S-03 | AC-03/04 work T-05 | world camera/viewport/resize、preaccept坏HUD/postaccept设备故障、Pause/Step/Stop/Enter/旧Run | 字位独立world；fresh0/三新实例/voice恢复、held不连开、Step静音不积压 | overlay非深度UI/完整游戏 |
| V-04/S-04 | AC-04 work T-04/06 | 原G12a全部case在013重验、32/33、font/atlas/PCM/warm及旧11项 | audio源不改而新锁验收完整，原额全账/暖不重建，旧项字节不变 | 全AG另里程碑 |
| V-05/S-05 | AC-05 work T-06 | 双入口完整ZIP隔离A→B、真Run保存关开/图声、坏font-bank许可源锁修复 | B不借生产者/系统font/网络，manifest实核，两入口非0selected且恢复可用 | 固定engine可另带 |

同树work自查→独立上下文review→merge冻结门，不新建agent/chat，review pass标merge门pending。新AC正反例完整，旧受影响约1/10可复现抽样；OS抢焦点暂停、GPU/音频设备单实例。raw PCM/PNG/log本地plan-artifacts/ag-examples/plan-006，attachments仅md；公共引擎/SDK只读，不跑根Cargo/全AG。

复审还需核新改面无未处置新增warning、格式正确、无杂散debug输出；既有SDK警告按原来源单列，不借本内容/服务计划批量修无关路线。实现/内部自查/最终review同树顺序，未指定模型，独立上下文不是另开同步代码树。

## 7. 验收标准

| ID | owner_stage | 结果 |
|---|---|---|
| AC-01 | work | 013/内容005实际delivery和T-02完整图声HUD预算先证，不改引擎 |
| AC-02 | work | 双入口/新锁/TTF-bank来源许可/strict case与源、12项22入口，V-01 |
| AC-03 | work | 真Auto一次计分/状态、GPU字形/PCM同candidate与viewport/主alt敏感，V-02/03 |
| AC-04 | work | 生命周期/前后故障/原额、原音频在013重验、其它旧项保持，V-03/04 |
| AC-05 | work | 双入口单包A→B真图声保存关开与损坏修复/实测字节，V-05 |
| AC-06 | review | 独立核AC/V/SD/图声/旧入口升级/阶段与遗漏，merge门pending |
| AC-07 | merge | 固定013和冻结内容门/复用审计过后合本仓，全AG/发行仍pending |
| AC-08 | merge | SD/ledger/索引/归档、guard clean清唯一树/分支/空组及恢复收据 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动、013/内容005实际delivery | 核consumer/SDK/锁/font/bank/owner，建唯一ag-006树 | AC-01 | [ ] |
| T-02 | work | T-01 | gallery-g12b-contract先冻结状态/价格/字形ROI/PCM/双入口升级/包，整链先证 | AC-01..04 | [ ] |
| T-03 | work | T-02通过 | hud项目/Auto/alt/font许可/README，不改audio旧源 | AC-02/03 | [ ] |
| T-04 | work | T-03 | G12新013锁、TTF/HUD/strict工具/当前双入口acceptance/包路由 | AC-02/04 | [ ] |
| T-05 | work | T-04 | verify_g12b/checks真Auto/字形/PCM/状态/生命周期/负控 | AC-03/04 | [ ] |
| T-06 | work | T-05 | 两入口A→B/坏件修复/旧音频新验/预算兼容、提交/SD | AC-01..05 | [ ] |
| T-07 | review | T-06 | 同树独立final review，merge门pending | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 冻结定向门/有效复用过后合本仓 | AC-07 | [ ] |
| T-09 | merge | T-08 | SD/ledger/索引/本仓归档与准确双入口delivery | AC-08 | [ ] |
| T-10 | merge | T-09 | wt-guard clean清树/分支/空组，保恢复材料 | AC-08 | [ ] |

## 9. 复审记录

2026-10-30 new r1：`stage: new | plan_id: ag-examples/PLAN-006 | plan_revision: 1 | outcome: blocked | next: 等013/内容005实际delivery后用户启动T-01/T-02`。0/10，仅规划；未制作font/bank/项目/运行图声验收。G12整项升013并重验audio显式认领，旧012锁/005历史收据不重写。

2026-10-30 文档预检：本批五Plan各0..10节、10个T/8个AC/5个V和S、职责/SD/依赖入口完整，87个本地链接可解析；编号/计数一致、依赖无环。9份固定原始文件与Git对象逐字节一致。仅只读身份/文档检查，未解码/播放/生成bank-font/运行GPU；预计32和式/资源数不是通过证据，此结果非独立final review。

## 10. 待澄清事项

无新增方向问题。013/内容005未交付，正式schema/API/TTF/slot/bundle与故障语义T-01/02核准，不能凭设计和式过门。011/完整游戏不因本内容自动标go；最终统一引擎矩阵/发行/跨端/生产UI仍后继，不预取编号。
