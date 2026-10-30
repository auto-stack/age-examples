---
plan_id: PLAN-004
status: archived
feature_name: AutoGraphics Gallery G10b节点动画与视觉朝向
author: [Codex]
created_at: 2026-10-30
updated_at: 2026-10-30
plan_revision: 1
completion_kind: delivered
delivered_commit: a27979788ca835f85e19b1778d9653e83573c3d6
knowledge_commit: d7ebd1813e5eec6f077cb6e464f3e068012eb9be
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-006, ag-examples/PLAN-003]
supersedes_spec_components: [docs/specs/auto-graphics/gallery-textured-models.md]
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-004：Gallery G10b节点动画与视觉朝向

## 0. 变更摘要

消费006实际交付，在既有G10逻辑项补`g10/animation`：固定原始无skin character四clip与Auto驱动phase/yaw、相机相对运动、实际动画/朝向/阴影与碰撞独立。G10整项统一升级固定006消费，重新验证原textures入口，单ZIP包含textures+animation；不修引擎或混入声音/HUD。

## 1. 目标

真实Auto选择static/idle/walk/jump、fixed dt推进phase与视觉朝向，旧截图或状态日志不能代动画。G10a原内容保持、在新引擎下重验；两个入口全部通过后才标G10阶段齐备。当前11项19入口增至11项20入口，G12/最终Gallery收敛仍pending。

非目标：节点动画/聚合输入引擎实现、skin/morph/CUBIC/混合树/根运动、新角色源或删原clip、完整3D游戏、声音/HUD、新平台/远端发布、生产UI融合。

## 2. 架构方案

内容/许可/小Auto程序/验收adapter在ag-examples，引擎固定只读。普通launch经公共CLI，Rust checks仅投递输入、观察状态/原始GLB独立参考与GPU，不代选clip/yaw或计算游戏运动。

唯一实现/顺序复审树拟`D:/autostack/.wt/ag-004/ag-examples`，分支`codex/plan-004-dev`；主检出簿记，006实际delivery后再创建。自有consumer/SDK准备/target/报告，与006/012/011隔离，禁止链接，清理先Git Bash wt-guard clean。

## 3. 技术栈

已核`examples/g10-textured-models/{example.json,textures/}`、`tools/{gallery,verify_g10a,verify_packages}.py`、`checks/g10a/gallery_runtime.rs`及source/license绑定。新路径拟为同项`animation/{scene.agscene,main.at,main-alt.at,assets/}`、`engine-locks/auto-ui-006.json`、`checks/g10b/gallery_runtime.rs`、`tools/verify_g10b.py`与增量acceptance；实际API/selector/schema/clip序号按006交付冻结。

## 4. 需求分析与背景调查

2026-10-30 执行授权：用户 `/goal 完成技能AG-004` 授予本Plan work→review→有界repair→merge/规范/归档/guard清理全链；沿用r1目标/验收/预算/仓库范围。auto-ui/006已实际交付c681663e6ff392d70471abbec560e9d9daf12622并归档（10/10，独立R2 pass、冻结34/34、清树完成）；不再沿用下文规划时的未交付状态。AG主检出f0b86670c65a8e136b7e227938bf3013c1a3a4b5 clean，唯一实施树D:/autostack/.wt/ag-004/ag-examples、codex/plan-004-dev，同基线创建，无其它AG树。已导出独立source-only consumer，后续SDK准备/构建/证据独享D:/autostack/plan-artifacts/ag-examples/plan-004；引擎只读。

用户2026-10-30授权规划G10b及声音/HUD后继，分仓管理、暂不实施。本轮只取号/合同/来源只读审计/引用，不建树/生成或复制资源/改工具/编译/GPU/OS/agent/发布。

本仓调查HEAD `1cb640a7584d8b1cd483eb940b1867297a688fde`；[003已交付](003-autographics-gallery-textured-models.md)代码4816807，固定005消费；006当前executing r2，候选profile21/110/CLI node-animation3d、ag_visual_pose及聚合输入均非本项delivery依据。候选原件四clip/44channels/337samples，尚需T-01核当时真实交付。

权威：[G10a](../../../../auto-lang/docs/specs/auto-graphics/gallery-textured-models.md)、[资产](../../../../auto-lang/docs/specs/auto-graphics/scene-assets.md)、[游戏分母](../../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)。本Plan SD以auto-lang知识仓为根；来源/指纹/新服务分仓见[共同基线](../attachments/004/planning/followup-baseline.md)及[引擎设计](../../../../auto-ui/docs/design/autographics/m2-public-audio-and-hud.md)。本轮不发布新canonical能力。

## 5. 详细设计

T-01硬等006独立review/冻结门/master实际SHA/SDK/两锁/identity/runner与消费说明，核003代码/Spec/收尾和共享工具owner；未实际交付不追tip。T-02先写`attachments/004/work/gallery-g10b-contract.md`冻结所有路径/clip表/输入/phase单位/价格/ROI/两入口升级与包门，真实公开Auto/原件整链先证，不足回new/上游。

原始character.glb固定Kenney commit3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0、SHA7112f6a0…、87624B与原colormap/CC0声明不变；保原4clip，不合并/重排/删轨道。自然玩法idle/walk/jump，static由初态或明确源对照可见；主/alt只改变合法phase speed/clip选择参数，真实图形必须变化。Auto由真实4向/Jump输入快照计算相机相对方向、phase/yaw，站立保方向；Host不读velocity代选姿态。阴影/颜色同pose，视觉yaw/动画不改既定碰撞/支撑；Pause/Step/Stop/新Run初态与旧Run/slot身份检查完整。

**按项升级选择明确**：现有锁粒度是G10整个example，故本Plan将G10 engine.lock从005切至实际006的新锁，不引入子入口级锁系统。原`engine-locks/auto-ui-005.json`字节保留，其它10逻辑项及五旧锁不升级；textures工程/素材/Auto字节保持，原九个G10a必需oracles必须在006下新验并追加当前验收报告。旧003收据保持历史，不篡改为006证据；新G10单包使用一个006 runner，避免一项两个隐式生产者。

G10新acceptance逐入口绑定真实scene/Auto/GLB/PNG/closure/许可与实际006identity，exact必需case/runner/source不匹配不Ready；不能只在标题去掉pending。当前G10a的G10固定005校验/verify_g10a与包路由必须显式版本化选择锁，不放宽任意pin或复制旧绿报告。源/旧图/冻结pose、反向yaw、删轨道与错Run要有可区分负控。G10b atlas/clip颜色与轮廓从原JSON/BIN独立参考，不复用生产采样器自证。

资源按006实际原帽（8身份/32MiB raw、64MiB CPU/GPU、8文件32MiB、clip/key/primitive/node/instance上限）计全history/pending/current。原G10a正常6身份与角色/共图的并集、alt保留峰值T-02实核，不因跨项目切换获得免费cache；原件动画大小不代表包大小。所有小资源/原文许可/来源与实际派生hash随Git，raw验证PNG本地保留。

单G10 ZIP包含两个完整项目/全部资源闭包与许可/过滤目录/一个新锁/启动工具，两入口在隔离A→B都真实Auto/GPU、保存、关闭、重开再运行。坏源/clip/图/许可/closure/锁→拒绝→还原→同入口恢复；manifest每文件hash核实，inspect不替代动画。代码交付后G10两个入口齐备，但不冒称G12/首12项/统一发行和全AG里程碑完成。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target（auto-lang） | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | modify | docs/specs/auto-graphics/gallery-textured-models.md | G10a单入口pending动画→固定006两入口/原clip/phase/yaw/共同包，保005历史收据 | C10两阶段消费完整 | AC-01..05 |

## 6. 测试设计

T-04/05建立`python tools/verify_g10b.py --engine-root <006-consumer> --runner-sha <lock> --examples-root <repo-or-package> --out <own-artifacts> --controls`与`--check-only`，并适配现有verify_g10a及`verify_packages.py --only g10`的006显式路由。T-02冻结真实参数/完整case集合/ROI，当前未执行。

| V/S | AC/owner_stage/T | 输入→实际消费者 | 区分oracle与关闭条件 | 边界 |
|---|---|---|---|---|
| V-01/S-01 | AC-01/02 work T-01/04 | 006实际锁/两个入口/原件/许可，错005runner/空或漏oracle/漂移 | exactly两入口正确消费同锁，坏输入非零、其它旧项不变 | 结构不能替代动画 |
| V-02/S-02 | AC-03 work T-03/05 | 四原clip、0/mid/end/loop/one-shot、phase参数对照、共asset不同实例 | 新鲜GPU轮廓/marker及独立原数据矩阵；冻结旧图/去轨道/错clip必红还原绿 | 无skin/CUBIC/混合树 |
| V-03/S-03 | AC-03/04 work T-05 | 相机相对四向/跳/停/yaw边界、触地/碰撞、Pause/Step/新Run/旧代 | 输入确改运动与朝向，动画开关不改同输入的碰撞/支撑；色图/阴影同pose，整last-good | 非完整G3关卡 |
| V-04/S-04 | AC-04 work T-04/06 | 原G10a九oracle在006重验、旧10项/五锁/acceptance对照、预算与identity | G10a源字节不变，新验收绑定006；旧项不跟升，原额度全账 | 不要求全AG回归 |
| V-05/S-05 | AC-05 work T-06 | 单ZIP两项目隔离A→B、坏clip/图/源/锁/许可修复 | 两地真Auto/动画/保存关开再Run，manifest实核，不借生产者/网络 | 引擎可独立固定带入 |

work自查→同树独立上下文review→merge冻结定向门，不新建agent/chat。只变更相关/旧约1/10可复现抽样，新AC必要正反例不抽；OS抢焦点暂停、GPU单实例，raw报告/PNG本地plan-artifacts/ag-examples/plan-004，attachments仅md。引擎/SDK/根代码只读，不跑根Cargo/全AG。

复审还需核新改面无未处置新增warning、格式正确、无杂散debug输出；既有SDK警告按原来源单列，不借本内容/服务计划批量修无关路线。实现/内部自查/最终review同树顺序，未指定模型，独立上下文不是另开同步代码树。

## 7. 验收标准

| ID | owner_stage | 结果 |
|---|---|---|
| AC-01 | work | 006实际delivery/owner与T-02原件整链先证，不改引擎 |
| AC-02 | work | G10两个入口/一个新锁、完整来源许可和strict identity、11项20入口，V-01 |
| AC-03 | work | 原四clip/真实Auto相机相对输入/phase/yaw/动画像素与阴影碰撞独立，V-02/03 |
| AC-04 | work | 生命周期/原额/旧G10a新验收与其它旧项保持，V-03/04 |
| AC-05 | work | 两入口完整单包离线A→B、坏件恢复与新Run，V-05 |
| AC-06 | review | 独立核AC/V/SD/原件/两入口升级/负控和遗漏，merge门pending |
| AC-07 | merge | 固定006输入/冻结内容门通过后合本仓，全AG里程碑pending |
| AC-08 | merge | SD/ledger/索引/归档、guard clean清树/分支/空组和恢复收据 |

## 8. 执行步骤

| ID | owner_stage | 依赖 | 操作/产物 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动、006实际delivery、003已交付 | 核consumer/SDK/锁/原件/owner，建唯一ag-004树 | AC-01 | [x] 独立1477源码/681SDK消费构建，006/003 delivery祖先核验通过 |
| T-02 | work | T-01 | gallery-g10b-contract冻结原件/clip/input/ROI/预算与G10整项升级，公开整链先证 | AC-01..04 | [x] 公开消费1/1与原四clip独立GPU1/1（均有明确过滤），见2026-10-30执行checkpoint |
| T-03 | work | T-02通过 | animation项目/Auto/alt/原件/许可与README，不改旧textures源 | AC-02/03 | [x] 025997b/7950509原件/项目/Auto/alt/完整许可 |
| T-04 | work | T-03 | G10新锁/strict工具/当前双入口acceptance/包006路由，旧G10a验收兼容适配 | AC-02/04 | [x] a98ca21 RF-01共同身份提升anyReady，两个check-only入口前置/末尾校验，混合状态永久回归13/13 |
| T-05 | work | T-04 | verify_g10b/checks真Auto/像素/输入/生命周期/负控V-02/03 | AC-03/04 | [x] 当前动画8/8，含实际公开源朝向GPU/旧Run及slot/完整resident预算 |
| T-06 | work | T-05 | 两入口A→B/坏件修复、旧G10a九case新验/旧项定向、提交/SD | AC-01..05 | [x] a98ca21原24状态重放、4坏CLI构建前拒+2合法实际9/8、修复包24CLI与manifest核验；旧未变运行/SD保留 |
| T-07 | review | T-06 | 同树独立final review，merge门pending | AC-06 | [x] 独立R2 pass绑定a98ca21，RF01关闭；T08冻结门仍pending |
| T-08 | merge | T-07 pass | 冻结门/复用审计，通过才合本仓 | AC-07 | [x] 冻结门/审计通过，a279797主干ff-only交付，range-diff五提交全部等价 |
| T-09 | merge | T-08 | SD/ledger/索引、本仓归档与实际两入口delivery | AC-08 | [x] ecd9d6010/d7ebd1813规范/ledger146；ccad58f实际归档与44本地链接通过 |
| T-10 | merge | T-09 | wt-guard clean清唯一树/分支/空组、保恢复材料 | AC-08 | [x] 用户手动删除后实盘核cache/PDB0；253 EXE/128唯一与3497证据hash保全，cleanup-receipt通过 |

## 9. 复审记录

2026-10-30 new r1：`stage: new | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: blocked | next: 等006实际delivery后用户启动T-01/T-02`。0/10，仅规划；G10整项升级范围在本合同显式认领，旧G10a字节/005历史证据不重写。本轮未建树/复制或生成素材/运行验收。

2026-10-30 文档预检：本批五Plan各0..10节、10个T/8个AC/5个V和S、职责/SD/依赖入口完整，87个本地链接可解析；编号/计数一致、依赖无环。9份固定原始文件与Git对象逐字节一致。仅只读身份/文档检查，未解码/播放/生成bank-font/运行GPU；预计32和式/资源数不是通过证据，此结果非独立final review。

2026-10-30 work T01/T02 checkpoint：`stage: work | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: progress | worktree_path: D:/autostack/.wt/ag-004/ag-examples | branch: codex/plan-004-dev | base_commit: f0b86670c65a8e136b7e227938bf3013c1a3a4b5 | dependency: auto-ui actual delivery c681663e6ff392d70471abbec560e9d9daf12622 | next: work T03..06`。主检出clean后创建唯一树；006已独立R2/冻结34case/归档清理、003已交付收尾，不追候选tip。source-only export验证1477源/SDK681/17包29边479metadata/两锁通过；消费身份e2994efa1b1ee6d55f79de7bd194bf59c1745c41f60b6c8bbaac7a67197e7243。原包目录下独立offline/locked构建成功，正式消费EXE复制到本期delivery固定SHA25693bc1bf5c89989d185b9d660f95386b0ad6fe85675a4d94608f29596608f1720（target内EXE可由Cargo重新链接，消费始终核固定副本）。T02 `cargo test --locked --offline --target-dir <own target> --test node_animation_consumer bound_original_project_cold_save_move_reopen_and_input_sensitive_user_source -- --test-threads=1 --nocapture` exit0，1pass/1filtered：60tick真实输入、Auto速度变异、保存搬迁冷重开，6370steps/7slices、managed80021、warm mesh/texture0；t02-consumer.log SHA2564e2904039fe210dd7d0375d9a78415c33a0c632beb4665630e4c6f1fb9f21afa。`--test node_animation_pixels original_four_clips_phase_boundaries_and_independent_shared_instances_match_source_vertices_and_gpu_rois` exit0，1pass/4filtered：43596原JSON/BIN参考顶点max_error2.50e-7、2074207稳定GPU探针、原四clip21状态/共享实例，擦轨道错误644/1277/215均被检出；t02-pixels.log SHA2561ef7ca3ae7ac905b698e38cee09fbc1a5802be35f518845f658bed74e33b456d。两日志在D:/autostack/plan-artifacts/ag-examples/plan-004，非最终Gallery验收。合同位于实施树attachments/004/work/gallery-g10b-contract.md，SDK旧146warning不改，未生成独立review/merge结论；T03..06实施与真实Gallery专项继续。

2026-10-30 work T03..06 / readiness：`stage: work | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-004/ag-examples | branch: codex/plan-004-dev | base_commit: f0b86670c65a8e136b7e227938bf3013c1a3a4b5 | code_commit: 7950509 (025997b implementation; 7ad6777 contract) | dependency_revisions: auto-ui c681663/e299 identity, SDK7b987ca unchanged | task_ids: T01..06 | next_responsible_role: independent final review T07`。work-owned AC01..05通过，无开放实现finding/缺失oracle/合同方向问题；T07..10保持未完成，merge冻结门/规范/ledger/归档清理仍pending。scope/AC/预算未删弱，用户全链授权继承。

当前公开Gallery原四clip、main/alt phase0.2/0.4与冻结0画面不同、真实四向/跳/停/相机朝向和独立GPU参考、同pose阴影（87196probe/2171shadow，0误差，冻结263/禁阴影2171均拒）、同输入240tick物理/相机/事件对照、Pause/neutralStep/fresh初像、坏clip46/旧Run/复用slot33/prepare失败保完整last-good与像素、保存关闭搬迁冷重开全部通过。四clip参考43596顶点/max_error2.50e-7、2074207稳定像素probe、擦轨道644/1277/215；明确采样原JSON/BIN，参考未调用生产sampler。原G10a九oracle在006全部新验；新动画八oracle当前通过。实际六closure同时驻留原纹理/动画/合法alt并启动真实Auto Run，raw8/150787B、pose预留32592B、CPU含pose1186261B/expectedGPU1159692B；当前动画6275steps/8slices，更新60tick暖mesh/texture上传零增量。未变006 engine的20轮owner/CPU边界证据按原源码逐路径复用，不重跑全AG/root或006整组。

`verify_g10.py --engine-root <own consumer>/experimental --runner <own delivery>/autographics-authoring.exe --out <current> --cargo-target <own target> --controls` exit0，17/17；后补完整resident/pose计账的`verify_g10b.py --out <current-residency>` exit0，8/8，textures及其源码/配置未变证据保留。textures receipt SHA2562d2ad1d842f80ff0838afead240f73a5f555b457dba4cb3eab434648bf9a6da7；current-residency receipt SHAd1b44b8b8435452c32b83494281b1fa10df8e9fca130a5bb772e667c94a90770。结构新12/12（cb344ed823562ea63db0a014991f8ffb56b5f8cd1fb84b0648c3fc4520164be6）、旧loader有序每十取一+受影响inventory共7/7（7b875e8a390312193d6cc5dc1a54e5a3991077ac1f9f48089a084290e85ea681），fmt/py_compile/diff检查通过，无新增交付warning，SDK既有146warning保持。110份受保护旧项/旧textures/历史锁/旧acceptance与f0b8667 Git原blob逐字节相同，protected-inputs.json SHAe77dbdad363ca3225c04ca82c7de781452d15256429a796bca99c4a3b4b788f0。

`verify_packages.py --only g10 --engine-g10 <own delivery runner> --engine-g10-root <own consumer>/experimental --g10-evidence <package> --g10-target <own target>` exit0；单ZIP55成员（manifest列54），A、B、B-repaired各textures9+animation8实际Auto/GPU/SaveAs/关闭/冷重开/新Run，17类资源/原clip/源码/bound-source/closure/许可/锁/空漏重复额外proof负控均拒并还原再Run。package/package-receipt.json SHA118718d610f0f5e16b3f6e24acfb004cdc34ff22223749adec017b2a515abf8e，测试ZIP SHA3c6810e3bc06fd0dc74dff91605ebd694ccf1ad13f822d3d3635c149abb72ffd。最终delivery/g10.zip SHA5b07bf847052d8bc5a3a8099dbf60b867a39f933f9a9bcbbe0850da14cc9985a只在tools/verify_g10b_packages.py移除一行尾空白，AST逐项相同，其它53成员原字节相等，新manifest每成员hash重验；等价审计delivery/archive-equivalence.json SHA19524cd944118e00566f3c54608569ad8de23ea8564cea637d182aacae592f83。不把这次格式修正当重跑新功能的理由；独立review需核等价与当前交付baseline，T08冻结门仍归merge。所有原始日志/PNG/probe/consumer/ZIP保留D:/autostack/plan-artifacts/ag-examples/plan-004，未纳入Git；小产品资产/许可和md摘要已提交。wt-guard当前clean（无reparse），工作树实施clean。

SD-01候选完整规则位于实施树docs/plans/attachments/004/work/spec-delta.md，更新auto-lang/gallery-textured-models；保005历史收据，新增当前006两入口/原四clip/phase/yaw/共同包/严格验收及原预算，全AG/G12保持pending；尚未写canonical/ledger。

2026-10-30 goal round1：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 1 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: 7950509 | next: independent final review T07`。实施已完成6/10；独立复审上下文授权需按§10核实，不能把本实施上下文自查当独立AC06。

2026-10-30 review entry / waiting：`stage: review | review_scope: final | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: blocked | worktree_path: D:/autostack/.wt/ag-004/ag-examples | baseline_commit: 7950509 | reviewer_context: unavailable under explicit no-new-agent constraint | next: user authorization for independent read-only subagent, or another authorized independent context`。已提出§10窄授权问题，未获答；未执行最终review、未给pass、未合入。不能把实施上下文内部验收冒充AC06。用户问题待答期间没有继续跑检查或改实现；goal仍active，未提前标blocked/complete。

2026-10-30 goal round2：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 2 | from: review | to: user | status: execution_done | outcome: waiting | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: 7950509 | next: user`。具体解阻是允许一个独立只读复审子代理或提供已授权的独立复审上下文；现有实施/合入全链授权不重问。等待期间无工作/检查，等待轮数1；host尚不满足连续三turn同阻塞阈值。

2026-10-30 goal round3 / continuation audit：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 3 | from: user | to: user | status: execution_done | outcome: waiting | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: 79505098a295b1178b9da6bda690983a602d3730 | next: user`。重新读取主Plan§9/10与worktree事实：独立复审窄授权未获答，实施HEAD未变且clean，T07..10仍待。前一goal turn包含实施与验收的实质进展；本turn只有阻塞复核，归类no progress（不是verified wait，无确认活跃复审进程/工具handle）。未新建agent、未跑检查、未改实现、未合入；没有不依赖该授权的剩余必要工作。同一阻塞连续goal turn计数2，尚未达到host三turn阈值，goal保持active。已有问题继续待答，不重复请求授权或改写成功标准。

2026-10-30 goal round4 / blocked audit：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 4 | from: user | to: user | status: execution_done | outcome: blocked | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: 79505098a295b1178b9da6bda690983a602d3730 | next: user`。再次回读§10，无新增授权答复；实施HEAD仍相同、clean。前一goal turn为no progress，本turn也只有阻塞复核，不是活跃进程等待；同一独立复审授权阻塞已连续出现三个goal turns（首次提出+两次continuation）。无其它不依赖该决定的必要剩余工作，不得绕过AC06、创建未授权agent或先合入。因此按host阈值将goal设blocked，不标complete；T01..06成果、工作树、EXE/ZIP/证据保持完整，T07..10未完成。解阻方式仍为用户明确允许一个同树只读独立复审子代理，或提供另一个已授权的独立复审上下文，再恢复本goal。

2026-10-30 用户解阻授权：用户明确回复“允许独立子代理复审”。该授权覆盖原§6“不新建agent/chat”对本次独立最终复审子代理的限制，沿用唯一ag-004实施树、只读实现、不新建chat/checkout，后续受影响复审亦可沿用该独立上下文。原work→review→有界repair→merge/沉淀/归档/清理全链授权不变。实施基线79505098a295b1178b9da6bda690983a602d3730且clean；T07授权阻塞已解除，移交独立复审，主实施者暂停实现写入。host goal当前仍记录blocked；本用户解阻后继续已授权工作，不伪称host已自动转active。

2026-10-30 independent final R1：`stage: review | review_scope: final | reviewer_identity: /root/ag004_final_review（独立子代理上下文，未另建chat/checkout；实现暂停） | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: needs_fix | worktree_path: D:/autostack/.wt/ag-004/ag-examples | branch: codex/plan-004-dev | reviewed_commit: 79505098a295b1178b9da6bda690983a602d3730 | base_commit: f0b86670c65a8e136b7e227938bf3013c1a3a4b5 | dependency_revisions: auto-ui c681663e6ff392d70471abbec560e9d9daf12622/source e2994efa…/SDK7b987ca8…/runner93bc1bf5… | acceptance_results: AC01/03/04 pass, AC02 fail, AC05 partial, AC06未闭合 | pending_closeout_gates: T08冻结门、AC07/08及T08..10 pending | findings: RF-01 P1 | next: work修T04/T06并提交，同树本独立上下文仅受影响复审`。

首轮已覆盖全部AC/V/S/SD及许可/原件/身份/两入口升级/预算/生命周期/包路由风险，无未检查的必需领域。RF-01可复现：textures=research、animation=ready并刷新当前源绑定后，Ready仍接受错runner/schema/acceptance license map/额外entry；共同身份只在textures-ready分支检查。24状态矩阵含合法正控，两入口都ready及仅textures-ready均正确拒错共同身份，仅animation-ready失守。实际`verify_g10b.py --check-only --examples-root <review-r1/isolated> --out <check-only-gap> ...` 对动画Ready但shipped oracles=[]返回exit0/PASS8/8；最终验证受all-ready条件跳过。两个verifier共有条件已检查；coordinator当前both-ready写入/验证/失败恢复路径源码无新增缺口，未做额外rollback故障注入。修复范围是原strict Ready/验收门合同，不新增玩法或规模承诺。

独立新跑`verify_g10b.py --check-only --controls` exit0/8oracle、`verify_g10a.py --check-only` exit0/9oracle，均actual GPU且1Rust test/0filtered；43596原JSON/BIN参考顶点max2.4979e-7、2074207stable probes，删轨道644/1277/215、错yaw1341/1380/1486/1458、冻结shadow263/禁shadow2171均区分；同输入240tick物理/相机/events、last-good/旧Run/slot/Pause/Step/fresh、真实6closure8raw150787B/pose32592B/CPU1186261/GPU1159692及warm0通过。结构12/12、旧抽样7/7、110受保护文件对Git base字节一致；格式与diff通过，无新增warning，仅SDK原146。engine/SDK配置不变，006既有20轮owner/CPU边界证据有据复用。包A/B/修复各17原始source/runtime log hash、当前源图及断言已逐项核验；delivery54成员manifest逐hash，与实际testedZIP仅一Python尾空白差异且AST相同，其它53原字节相同。已知Ready缺口不再浪费全包/全AG/006全套重跑。

完整[独立复审报告](../attachments/004/review/final-r1.md) SHA256 `39808500a3b657c3ab59b400dae8af9c10f3fd09013b18cbcf897e3447392a19`；原始反例、正控、24状态矩阵、运行与来源日志/收据/冻结SD在 `D:/autostack/plan-artifacts/ag-examples/plan-004/review-r1`，`evidence-hashes.json` SHA256 `65a2aed1f4c07d92fc0d79e8061b724b9254cf9573e264165bb5d0ddf0931f02`。SD01候选SHA `5b306a2d878e9025c2a8a7e81d633563b36686b42070df8ec6f6efc8e21652df` 已冻结，严格Ready文本待RF01闭合，其余目标/历史边界一致；auto-lang四Spec完整hash与HEAD eb6ecc9见报告。技能源 `C:/Users/zhaop/.codex/skills/auto-plan-review/SKILL.md` SHA256 `761da77e4f780ee8d9ed3b7ac4a31c1d5361cd4bcc1f921cee64a3ac841dc2ab`。进入/退出实施HEAD相同clean；新增仅review md未提交，未改实现。未合入/发布canonical或ledger/清树。T04/T06重开，T01/T02/T03/T05维持完成，current_step=4/10；T07仍未完成，T08明确pending，r1语义不变。

2026-10-30 repair cycle1 / RF-01 closure：`stage: work | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-004/ag-examples | branch: codex/plan-004-dev | repair_base: 79505098a295b1178b9da6bda690983a602d3730 | code_commit: a98ca21ca4bd2ecf271b5b663bd11821feb3bc0b | findings: RF-01 closed by work, independent R2 pending | task_ids: T04/T06 restored | next: same independent context affected final R2`。同树有界repair1，r1/目标/AC/原预算不变。共同schema/runner/license/exact-entry-set在任一Ready时检查，两个入口各自oracle/source在各自Ready时检查；非Ready入口可合法为空。两独立verifier在check-only先验交付proof，再真实运行，退出时按selected005/006 validator检查任一Ready；coordinator publication/rollback未改。

永久四状态/共同字段/缺额外入口/各自oracle-source回归pre-fix5处实际失败（repair-r1-red.log SHA78b256e5380206f77e1797f4a0b69850b33f1883bb1681599b5de155c39be9ed），post-fix受影响class13/13 exit0（SHA3c5fec9eedcdaba3a6a23eb8bc3093b91cf1f0b8b5d1e82b0718387e8980a486）。原独立status matrix24重建全部符合（62d4eb95b580801e60f4de96492b0e3a1f98efb907b5ed9d130b70555cc6e8ff）；两个verifier对两个坏mixed Ready输入共4调用均非零且ws不存在（构建前拒），还原后分别textures-only/animation-only、非Ready兄弟空oracle的真实Auto/GPU9/8均exit0（cli-replay.json SHA19d7103f6d4461740458f21815be7947d9c55b7df517650ee9a76066f55d9afe）。新的修复ZIP55成员SHAe7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b，54manifest逐SHA及当前文件相同；嵌入普通gallery CLI24正反控/精确恢复全过（package-controls.json SHA707cfcf794089966ec70085f45b1be057e7bbe21d2ff180e814176dbb28e9017）。与pre-repair archive仅3个校验工具+test_gallery变更，其余成员/两个产品/GLB/PNG/Auto/SDK/引擎/独立数学GPUharness/current source maps均未变，故原A/B/repaired各17运行及GPU/物理/生命周期/owner/旧样本证据按影响保留；未重复全包运行或全AG/006全套。py_compile/diff exit0，无新增warning。

修复摘要[repair-r1](../attachments/004/work/repair-r1.md)，原始replay.py、package-controls.py、命令日志与hashes在D:/autostack/plan-artifacts/ag-examples/plan-004/repair-r1；R1输入/错误收据保留不重写。SD01 SHA5b306a2d...未变，canonical/ledger未写。work-owned AC01..05完成，开放实现finding/覆盖缺口/合同决策为空，T01..06为6/10；独立R2/T07及mergeT08..10 pending。已commit clean，交回原独立上下文，不以work closure替代最终pass。

2026-10-30 goal round5/6：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 6 | from: review needs_fix(RF01)→work repair1 | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: a98ca21ca4bd2ecf271b5b663bd11821feb3bc0b | next: same independent affected final R2`。round5独立R1完成风险覆盖并提供新的有效反例，round6已按同机制/兄弟路径修复并提交、仅受影响检查，不是无进展重试。原用户授权/解阻授权继续有效，无新增用户问题；host goal仍为旧blocked记账，未声称已active或完成。

2026-10-30 independent final R2 / RF-01 closure：`stage: review | review_scope: final | reviewer_identity: /root/ag004_final_review（同一独立上下文；实现暂停，无新chat/checkout/agent） | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-004/ag-examples | branch: codex/plan-004-dev | reviewed_commit: a98ca21ca4bd2ecf271b5b663bd11821feb3bc0b | base_commit: f0b86670c65a8e136b7e227938bf3013c1a3a4b5 | repair_base: 79505098a295b1178b9da6bda690983a602d3730 | dependency_revisions: auto-ui c681663e6ff392d70471abbec560e9d9daf12622/source e2994efa…/SDK7b987ca8…/runner93bc1bf5… unchanged | spec_inputs: 四Spec与SD均同R1原hash | acceptance_results: AC01..06 pass, V01..05/S01..05/SD01 pass | findings: RF-01 closed/no new finding | pending_closeout_gates: T08冻结定向门与复用审计、AC07/08/T08..10全部pending | next: merge owner冻结门后合入/规范沉淀/归档/guard cleanup`。

独立R2仅覆盖修复影响：固定新包普通CLI六合法状态（含blocked/ready兄弟）×11控制=66符合预期，原R1四状态24反例/正控全部闭合；任一Ready必检共同身份/精确entry set，每Ready检自身oracle/source，非Ready空proof保持合法。新包两个独立check-only工具对两种mixed Ready、缺自身oracle/source共8调用全exit1且无ws（构建前拒）。work当前版本的合法mixed实际textures9/animation8原始receipt/runtime/source日志hash、当前harness与实际输入source maps独立复核有效，未因角色变化重复17GPU。coordinator未改，但本次直接执行其真实main并注入child receipt，两个控制实际观察非法combined proof写入→真实gallery拒绝→旧proof逐字节恢复/原无proof文件删除；这两项证明回滚，不冒称GPU运行。结构13/13、diff/source验证通过。source1477、SDK681/17local/479packages/29edges及固定runner/identity精确hash再核通过，无新增warning。

修复候选 `D:/autostack/plan-artifacts/ag-examples/plan-004/repair-r1/g10.zip` SHA256 `e7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b`：55成员/54manifest每SHA及当前文件精确一致；相对历史delivery/g10.zip只有3工具+test_gallery变化，其余50成员字节相同。历史delivery路径尚未替换，T08必须明确冻结/选择修复候选。原素材/Auto/scene/engine/SDK/harness/coordinator均未变，故R1完整原四clip/输入/像素/阴影/240tick物理/生命周期/8身份驻留预算/owner/110旧文件/旧7抽样，以及A/B/修复各17实际运行等证据按明确影响继续适用，不重跑全包/全AG/006整组。SD01候选SHA `5b306a2d878e9025c2a8a7e81d633563b36686b42070df8ec6f6efc8e21652df` 未变且已重冻结，严格Ready规则现有充分证据，历史005与当前006、原预算、全AG/G12 pending边界保留；仍未发布canonical/ledger。

完整[独立R2报告](../attachments/004/review/final-r2.md) SHA256 `8a2fe8ac6aa770ccc8cc64513b93099ebe01c61f72ac50ab8943f306822ce67d`。本地重放/日志/收据/冻结SD在 `D:/autostack/plan-artifacts/ag-examples/plan-004/review-r2`，`evidence-hashes.json` SHA256 `ba472918a47cc2da40d122c89bf128b59a694202a4acc8bbd03c15a9adf38f4e`。进入/退出HEAD均a98ca21，实施clean，仅新增review md未commit；R1原始证据未重写。技能源及独立身份限制同R1。主Plan reviewed7/10，T07完成，T08/T09/T10仍未完成；final pass不等于实际delivery，冻结门/合入/SD与ledger/索引/归档/guard清树/恢复收据均归merge继续执行。

2026-10-30 goal round7：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 7 | from: review | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-004/ag-examples | commit: a98ca21ca4bd2ecf271b5b663bd11821feb3bc0b | next: frozen merge gate / T08..10`。同一独立上下文R2通过，RF01关闭，无开放问题。原用户解阻与全链授权继续有效；T07已完成7/10，不把review pass当实际交付。

2026-10-30 merge prepared / frozen gate pass：reviewed a98ca21，文档后代ff3ef6aeee477d1a1843a66ab52d6373970a084e仅提交R2 md，不改代码/输入/依赖。明确选择R2核验的修复ZIP e7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b并复制到delivery/g10.zip，原5b07包保存delivery-pre-repair.zip。54成员逐hash/当前checkout、runner93bc与review-r2/repair-r1所有hash锚实盘复核通过，专属consumer verify_source再核1477/SDK681/17包29边479metadata exit0。T08冻结门按影响复用当前R2的66状态/8坏check-only/2真实回滚/13结构与work当前mixed9/8运行正控；assets/Auto/scene/harness/engine/SDK逐项未变，原A/B/repaired各17、GPU/物理/生命周期/owner证据仍有效，不为角色变化重复全套。merge-gate/receipt.json为本次冻结实盘审计（D:/autostack/plan-artifacts/ag-examples/plan-004）。

R1/R2报告原CRLF原字节分别保留review-r1/report-raw.md与review-r2/report-raw.md（原SHA398085.../8a2fe8...），Git LF文件SHA分别e0bd849dca57576abec941bd92f329a1a547edd512ba67c8cdb32d95d7294861 /6831e9276ea24fb67b48abaf83fb3de3564baf0705d52661be8271e01b7e6947，避免清树后原始hash与Git换行混淆。auto-lang sibling tree D:/autostack/.wt/ag-004/auto-lang/codex/ag-004-specs已从当时master45faf7437建立，源码只读，仅准备规范/台账。两仓其它owner文档WIP保留。

一次磁盘满使raw报告拷贝/Git add未完成；原文件完好，随后D盘恢复15.8GB空闲，已重试成功并核原字节。尝试删除本Plan PDB腾空间被执行策略拒绝（仅返回blocked by policy），没有删除，也不换方式绕过。允许的合入/规范/归档/工作树收尾继续；最后目标缓存/PDB清理若仍受限，须保留EXE/恢复映射并交用户手动完成，不先勾T10。

2026-10-30 merge delivered / deposit：`stage: merge | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | prepared: verified | landed: verified | ledger_refreshed: verified | archived: commit verification pending | cleaned: pending | delivery_commit: a27979788ca835f85e19b1778d9653e83573c3d6 | canonical_commit: ecd9d601095c1482e5942bbba9f68972c42c0cf3 | knowledge_commit: d7ebd1813e5eec6f077cb6e464f3e068012eb9be`。主干13f1b5a仅提交本Plan簿记，开发树rebase后5个提交range-diff逐项=：7ad6777→e90a314、025997b→e343b7c、7950509→c63764f、a98ca21→eab69a4、ff3ef6a→a279797；原reviewed代码/配置/输入逐字节不变，有pre-landing.bundle与landing-range-diff.txt恢复锚。clean guard后ff-only合master，无merge commit；主目录gallery validate exit0（11项20入口5锁），工作树clean。

规范仅在同组auto-lang树准备，四Spec当前内容与独立review输入核对；SD01批准正文原样进入gallery-textured-models.md，旧003/005完整合同在明确历史节保留，project/goals/plans导航反映当前两入口，G12/全Gallery/全AG及GOAL008 in_progress保留。spec-index62项目/14既有未分组警告，索引无实质diff；文档/metadata-only按AGENTS禁止根cargo t/docs_gen，未运行。ecd9d6010规范与d7ebd1813台账分别ff-only入auto-lang/master，保留其它owner全部WIP文档。

台账通道guarded offline projection：无本session spec store工具、配置的127.0.0.1:8080不可达，无musk进程；不是HTTP写成功。精确backup ledger-before.json SHAcf77747b3d5af7eb69e68460628bc8baa87c433424667ede6150db219e7694a7。脚本JSON读改写、原文span局部替换，version145→146仅+1；仅更新现有当前设计AGEX-P003-SD-01/测试AGEX-P003-TESTS与GOAL008，新增AGEX-P004-REVIEW-R2/AGEX-P004-MERGE历史。5项file/tags/hash/commit齐备，新/修改项符合SpecItem字段；1462无关item原文及全部section元数据/其它顶层逐字节保持，旧兼容字段不强行回填。主目录ledger回读SHA291a2ed1ceccd004a4de79fe3e027b77af1498cec9aa391d406444c96d9202d1/version146通过。第一次检查把旧无关legacy条目也要求新factory全字段，未持久化、精确恢复；修正为只强校新/修改项并严格保留其它原文后成功，未删改旧条目。ledger-projection.json和canonical-preparation.json保留完整校验。

当前交付包delivery/g10.zip SHAe7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b与固定runner93bc1bf5…/1477源/681SDK明确绑定。生产backend/daemon/Vue bundle不消费此内容仓和知识文档，未触生产程序，无本期重建/重启要求；交付runner已独立保存，不依赖最终要回收的target。归档采用本仓archived约定，实际链接/任务计数/文档commit后核验，再guard移除两树/分支/空组；target/PDB因策略拒绝不可自动删除，将先保全所有EXE及映射，未完成时明确T10 pending，不伪称目标完成。

2026-10-30 archive/guard closeout / cache cleanup pending：实际归档commit ccad58f6b3e4aa932c8c7f25ee509a8f2027cb31在master，status archived/completion_kind delivered，44个实际本地Markdown链接全部存在、T09完成、current_step9/10。content a279797与knowledge d7ebd1813为各自主干祖先，canonical批准正文/ledger146/hash已回读；ag-examples主检出clean，auto-lang其它owner全部WIP保留。两个专属树删除前均fresh wt-guard clean/no reparse、实施clean、HEAD已是主干祖先；D:/autostack/.wt/ag-004/{ag-examples,auto-lang}、codex/plan-004-dev/codex/ag-004-specs及空组均实际移除，final-ag-guard.log/final-lang-guard.log记录保留。landed-content.bundle/landed-knowledge.bundle均git bundle verify通过，pre-landing.bundle/range-diff保留原复审恢复点。

T10只余构建缓存/PDB回收。此前执行策略拒绝本Plan PDB删除，禁止换方式绕过。未再尝试删除缓存。当前唯一本Plan cargo cache为D:/autostack/plan-artifacts/ag-examples/plan-004/target-engine（CACHEDIR.TAG实读，9930906551B），318份PDB/1431101440B全部在该cache内。所有253条原EXE路径已逐SHA复制并复核到retained-exe/<SHA>.exe（128唯一内容）；原→保留位置/字节/hash及3497个非cache原文件指纹都在cleanup-recovery.json，SHAb1ac2619ae4c0f20e947d70291d5308470d7215a29360879d3c9fb59a69c6d29。交付delivery/g10.zip SHAe7428355…与delivery/autographics-authoring.exe SHA93bc1bf5…独立于cache保留，所有原始源码/SDK/日志/PNG/反例/报告/备份/包均保留。用户只需手动删除精确target-engine目录，回复完成后复核目录缺失/PDB0/所有EXE与证据hash仍在，才能勾T10、记录merge pass并完成goal；不得因主体已交付而提前算10/10。

批门只读due-check保留batch-due-check.json；上次覆盖887、2026-10-29T15:53:56Z，当前不足48h，无新>887且五整除已归档项，当前不due。纯知识/内容改动不跑根cargo t/docs_gen/全AG；既有用户不重复全批裁定保留。生产backend/daemon/Vue bundle无本期内容消费者，未变代码无需重建或重启；固定AG交付EXE已经本期构建并原hash保留。

2026-10-30 goal round8：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 8 | from: merge | to: user cleanup | status: archived | outcome: blocked | worktree: removed after clean guards | commit: a27979788ca835f85e19b1778d9653e83573c3d6 | next: user manually removes exact target-engine, then verify T10 only`。T01..09已完成；旧独立复审授权阻塞已解决，当前为新的清理策略阻塞，不能与旧等待计数混算。host仍保留旧blocked状态，不提前标complete、不新建goal；当前这次cache阻塞为首次，未再次调用update_goal blocked。所有可授权独立工作已完成，解阻动作精确且EXE已保全。

2026-10-30 用户手动删除后T10 / PASS：实盘target-engine不存在，Plan artifacts内Cargo cache标记0/PDB0，回收9930906551B缓存（其中318 PDB）。253条EXE保留映射/128唯一内容逐SHA全部通过，3497份非cache原始源码/SDK/PNG/日志/负控/报告/备份/包逐SHA保持。delivery/g10.zip仍e7428355adaf6411d53d27bf6cffefab0c048200fcecdab192ac53975835a99b；runner仍93bc1bf5c89989d185b9d660f95386b0ad6fe85675a4d94608f29596608f1720，删除cache后由该独立副本对当前main的textures/animation各公开--inspect exit0；主目录validate exit0/11项20入口5锁。cleanup-receipt.json SHA256fa6358ed3705704acb74b33ffc14a7955aa98fb696be64dda3651f6673a651f2；恢复映射和原始阻塞记录保留。两棵树/分支/空组仍不存在；交付及知识提交主干祖先关系已核。未重跑未变的GPU/包/owner门。

并发完成审计：同期auto-ui/PLAN012的f0bd812ab追加GOAL008导航、8c326a1a0把ledger推进147。G10目标/project/plans三Spec仍与本期原hash完全一致，原GOAL008行完整内容在新追加前保留（仅行末空白/竖线改为追加分隔）；当前147的五个G10相关item完整JSON与本期146投影逐项相同、file/tags完备，GOAL008仍in_progress。保留并发更新，未把goals或ledger回退。两次初始完成审计因goals全文hash和行尾空白严格比较中止，均未写文件；确认是上述合法追加后按本期实际影响范围审计通过，不放宽G10合同/验收。批门再次只读检查不足48h、无>887新五整除归档项，不due；生产backend/daemon/Vue不消费本期内容/知识变更，无需本期重建/重启。

`stage: merge | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | completion_kind: delivered | outcome: pass | delivery_commit: a27979788ca835f85e19b1778d9653e83573c3d6 | canonical_commit: ecd9d601095c1482e5942bbba9f68972c42c0cf3 | knowledge_commit: d7ebd1813e5eec6f077cb6e464f3e068012eb9be | canonical: auto-lang/docs/specs/auto-graphics/gallery-textured-models.md (+project/goals/plans) | ledger: deposit146/current147 five affected IDs verified | archive: docs/plans/archived/004-autographics-gallery-node-animation-and-facing.md | cleaned: verified; trees/branches/group/cache/PDB absent; EXEs/evidence retained | pending_merge_owned_gates: none`。T01..10全部完成10/10，AC01..08闭合，无开放finding/待答问题；G12/full Gallery/full AG仍为原合同后继范围。

2026-10-30 goal round9：`stage: goal | plan_id: PLAN-004 | plan_revision: r1 | round: 9 | from: user/merge | to: done | status: archived | outcome: pass | worktree: none; guarded cleanup and manual cache deletion verified | commit: a27979788ca835f85e19b1778d9653e83573c3d6 | next: done`。以实际目录缺失、保留hash与删除后公开消费证明解阻；全链完成，最终簿记提交后更新goal complete。

## 10. 待澄清事项

当前无待办。手动删除已由实盘证据复核完成；T01..10、独立复审、合入、规范/台账、归档与清理全部通过。此前006前置、复审授权与清理阻塞已解决，下文仅保留历史。

无新增方向问题；006未交付，准确clip/profile/selector/资源身份与实际consumer在T-01/02冻结，不用候选接口装作已可用。若006不支持必需原件/组合，带反例回new/上游，不在内容仓修引擎。G12a/b各由005/006另立消费合同，不反向等待。

2026-10-30 T07待答：本Plan§6/AC06明确要求独立上下文最终review，同时§6写明“不新建agent/chat”。当前只有实施上下文，auto-plan-review亦要求无适用授权不得另建agent/task。请用户明确是否允许一个独立子代理在唯一ag-004实施树只读复审（不建新chat/checkout、不改实现）。允许后追加授权记录并顺序复审；此前不得自称独立pass或合入。T01..06全部已通过，现需此窄授权，不重问既有实施/merge范围。

2026-10-30 已解答：用户已明确允许独立子代理复审，T07窄授权阻塞解除。上文规划时“006未交付”仅历史状态，当前实际交付/消费身份见§4/9。
