---
plan_id: PLAN-004
status: drafting
feature_name: AutoGraphics Gallery G10b节点动画与视觉朝向
author: [Codex]
created_at: 2026-10-30
updated_at: 2026-10-30
plan_revision: 1
current_step: 0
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

用户2026-10-30授权规划G10b及声音/HUD后继，分仓管理、暂不实施。本轮只取号/合同/来源只读审计/引用，不建树/生成或复制资源/改工具/编译/GPU/OS/agent/发布。

本仓调查HEAD `1cb640a7584d8b1cd483eb940b1867297a688fde`；[003已交付](archived/003-autographics-gallery-textured-models.md)代码4816807，固定005消费；006当前executing r2，候选profile21/110/CLI node-animation3d、ag_visual_pose及聚合输入均非本项delivery依据。候选原件四clip/44channels/337samples，尚需T-01核当时真实交付。

权威：[G10a](../../../auto-lang/docs/specs/auto-graphics/gallery-textured-models.md)、[资产](../../../auto-lang/docs/specs/auto-graphics/scene-assets.md)、[游戏分母](../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)。本Plan SD以auto-lang知识仓为根；来源/指纹/新服务分仓见[共同基线](attachments/004/planning/followup-baseline.md)及[引擎设计](../../../auto-ui/docs/design/autographics/m2-public-audio-and-hud.md)。本轮不发布新canonical能力。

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
| T-01 | work | 用户启动、006实际delivery、003已交付 | 核consumer/SDK/锁/原件/owner，建唯一ag-004树 | AC-01 | [ ] |
| T-02 | work | T-01 | gallery-g10b-contract冻结原件/clip/input/ROI/预算与G10整项升级，公开整链先证 | AC-01..04 | [ ] |
| T-03 | work | T-02通过 | animation项目/Auto/alt/原件/许可与README，不改旧textures源 | AC-02/03 | [ ] |
| T-04 | work | T-03 | G10新锁/strict工具/当前双入口acceptance/包006路由，旧G10a验收兼容适配 | AC-02/04 | [ ] |
| T-05 | work | T-04 | verify_g10b/checks真Auto/像素/输入/生命周期/负控V-02/03 | AC-03/04 | [ ] |
| T-06 | work | T-05 | 两入口A→B/坏件修复、旧G10a九case新验/旧项定向、提交/SD | AC-01..05 | [ ] |
| T-07 | review | T-06 | 同树独立final review，merge门pending | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 冻结门/复用审计，通过才合本仓 | AC-07 | [ ] |
| T-09 | merge | T-08 | SD/ledger/索引、本仓归档与实际两入口delivery | AC-08 | [ ] |
| T-10 | merge | T-09 | wt-guard clean清唯一树/分支/空组、保恢复材料 | AC-08 | [ ] |

## 9. 复审记录

2026-10-30 new r1：`stage: new | plan_id: ag-examples/PLAN-004 | plan_revision: 1 | outcome: blocked | next: 等006实际delivery后用户启动T-01/T-02`。0/10，仅规划；G10整项升级范围在本合同显式认领，旧G10a字节/005历史证据不重写。本轮未建树/复制或生成素材/运行验收。

2026-10-30 文档预检：本批五Plan各0..10节、10个T/8个AC/5个V和S、职责/SD/依赖入口完整，87个本地链接可解析；编号/计数一致、依赖无环。9份固定原始文件与Git对象逐字节一致。仅只读身份/文档检查，未解码/播放/生成bank-font/运行GPU；预计32和式/资源数不是通过证据，此结果非独立final review。

## 10. 待澄清事项

无新增方向问题；006未交付，准确clip/profile/selector/资源身份与实际consumer在T-01/02冻结，不用候选接口装作已可用。若006不支持必需原件/组合，带反例回new/上游，不在内容仓修引擎。G12a/b各由005/006另立消费合同，不反向等待。
