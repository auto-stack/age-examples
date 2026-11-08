---
plan_id: PLAN-023
status: drafting
feature_name: AGE M3俯视二维组合基础示例
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-08
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-058, ag-examples/PLAN-022, ag-examples/PLAN-021]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/m3-topdown2d-example.md]
touched_goals: [GOAL-008]
affects: [m3-examples, topdown-content, offline-package]
---

# PLAN-023：M3俯视移动、查询与精灵组合示例

## 0. 变更摘要

新增独立小示例`examples/m3/topdown-2d/`（拟新目录），固定消费UI058实际交付的俯视组合作者能力。正常Auto模块表达一个Player、两个障碍、两个同定义交互物、移动碰撞/最近交互与方向精灵，公开启动/源码修改/独立离线包闭环。不实现完整种田游戏。见[下一批设计](../../../auto-ui/docs/design/autographics/m3-next-wave-execution-order.md)。本轮只规划。

## 1. 目标

提供可读的Node/use/具名PNG帧资源/model/msg/on/Life.Tick示例；两个Target自身持状态/事件，不将局部逻辑集中为一串Rust或整数ID。四/八向同速、停墙/最近目标/超距与双实例隔离、同Tick精灵正确且改Auto速度后真变化；重启恢复初态，坏件修复后相同公共入口可再Run。

不含种植生长收获完整业务、存档/背包、tilemap/大地图、声音/HUD/混合UI、2DHD、复杂相机/多角色或跨端。M2原Gallery12逻辑项/22入口47变体与两游戏验收/锁不变，新M3示例单独身份/分母，不能改旧all验证口径宣布M3全完成。

## 2. 架构方案

内容归本仓，仅正常Auto源码/自制小资源/资源许可/metadata、项目run/verify/package配方；公共引擎/SDK只读、不跨仓修缺口。拟唯一树`D:/autostack/.wt/ag-023/ag-examples`，分支`codex/plan-023-dev`，固定依赖组内源或显式只读主路径，无链接。若020在此Plan执行间完成更名，按其真实根/同仓身份更新路径，不重建仓/号源。

## 3. 技术栈

复用已有`tools/gallery.py`/`gallery_node_authoring.py`及两游戏的独立源闭包/离线模式(b)配方；现有工具尚无本M3入口，T-03新增最小项目命令`python examples/m3/topdown-2d/tools/run.py --engine <已验交付根>`、`verify.py --controls`、`package.py --out <scope>`（未来入口，当前不存在/未跑）。不复制旧平台游戏专用state/pose约束冒通用作者模型，不建通用内容管理系统。

## 4. 需求分析与背景调查

用户2026-11-05授权下一批计划和状态/顺序，本轮未实施。AG主7aec742、019旧候选3daf2eb，两完整游戏/22入口已交付；AG021 executing/r2/2-10等待054，AG022 drafting0/10无需求/容量结论。UI058为本轮新草案，不把API/profile/字节hash提前写成既定实现。已读019 canonical、两游戏Spec、AG022合同、UI021/022/032支持域；本仓无本M3俯视内容Spec，SD拟新增，当前不写canonical。

2026-11-08用户排程裁定：当前只聚焦AGE M1收口及已约定的两游戏发行，暂不提前规划或执行AGE M2。本Plan属新版AGE M2（旧文档称M3），维持drafting和现有任务/验收，不启动T01/准备/预研/素材设计或实现、不新增M2立项。旧文中的“准备可先行”只说明技术依赖，不代表本轮授权；需用户后续明确恢复后再安排，不因M1完成自动开工。本条仅更新排程/授权记录，未改变目标/AC/接口合同，plan_revision保持1。

## 5. 详细设计

T-01/02可先准备正常源码意图、玩法操作/独立oracle、自制小图元图集和许可闭包清单；正式源码接线T-03硬等AG022实际需求输入、UI058实际交付/独立final/canonical/准确profile与工具及SDK681来源，以及AG021对M2全部必需门收口的真实结论。只消费准确交付，不追开发tip；研究no-go/引擎缺口时保持未就绪/交owner，不在内容造Rust玩法或默换SDK。

目录拟`src/{main,player,target,resources}.at`和必要小atlas；一个Player/两障碍/两个同定义Target，根/Player/两Target局部状态≤8总包络；自由命名和正常use，作者不手写行/slot ID。地图与对象布局在T-02按最小支持和AG022冻结小范围，原callback32credits/128行等不抬，不能通过删一个目标或关闭移动隔帧触发省额。一次sweep停墙，不把自动slide加入原能力承诺。Target当前最近且在范围时才接收事件，同距按已冻结稳定序；先后对A两次/B一次，各自状态2/1，不串到另实例。朝向/停走帧由Auto决定，GPU位置与查询同Tick；改源速度/局部事件后重新Run有真实可区分变化。

T-04真实Auto/受控输入＋GPU oracle并验证公共窗口运行，原生与fixture输入分层不冒充；T-05在模式(b)的工具链/registry缓存明确前提下冷包A→B，B无生产者根/target/网络/其他项目依赖，真再生/启动/改源码/坏源或坏图集拒绝→修复→下次同入口Run恢复。素材用自制可重建小PNG/帧表并随Git，许可/实际SHA齐；无大资产下载。

永久M2 catalog/locks/metadata和原G项数量不变；M3小例独立metadata标M3并单项打包。必要共享工具改动须显式可选M3入口，旧`gallery.py validate --all`仍核原12/22，不靠扩大旧分母替本例验收。新增包/命令与独立预期由T-03实际建立；M3后续完整国风游戏另立合同，不能从本例绿推导完整种田或2DHD完成。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/m3-topdown2d-example.md | 无M3俯视内容→固定UI058正常作者最小例/独立包与实际边界，原M2目录不变 | 正常Auto作者与分仓可验证交付 | AC-01..06 |

## 6. 测试设计

以下均为未来work验证合同，本轮未执行。实施者先自检；同一权威树由独立上下文final复审，不能用同实现会话重跑充独立。只跑真实受影响case/必要消费门，GPU/窗口焦点/音频重门按机器单实例；不为merge重复全量AGE，不改根语言时不跑根全仓。新路径/入口由任务建立后才可执行。

| case | AC | owner_stage | 输入/入口与可区分预期 | 覆盖边界 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新run/verify公开入口真运行；用非固定Node名字/use/符号帧，改Auto速度1→2位移实际翻倍 | 不消费WIP，不以截图代逻辑 |
| V-S02 | AC-02/03 | work | 四向/斜向同速/反向同时按/停止、墙与起始overlap，独立f32轨迹与GPU帧/位置一致 | 一次sweep停墙，不默加自动slide |
| V-S03 | AC-03/04 | work | A两次/B一次2/1、超距零事件/同距稳定序/Restart初态、完整同Tick峰值账及超界 | 不删目标/停移动/复制池 |
| V-S04 | AC-04/05 | work | 坏源/坏atlas/旧Ready拒绝→还原→下次公开Run正常，20轮Run资源释放 | 真实owner，不以进程退出代内容可重读 |
| V-S05 | AC-05/06 | work | 单项package A→B无producer/source借用/target/网络，冷建再生启动、改源可见变化/缺件恢复 | 模式(b)依赖前提明示，非空机安装器 |
| V-S06 | AC-01/06 | work | 固定上游delivery/独立final/canonical和M2结论核；旧gallery validate仍12/22，新M3清单/Spec/证据一致 | 不把新M3例加入M2完成分母 |

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | AG022/UI058/M2实际来源门闭合，正常模块/具名资源新入口正确 | V-S01/06 |
| AC-02 | work | 真实Auto四八向移动/停墙/方向帧与源码修改行为变化 | V-S01/02 |
| AC-03 | work | 最近/同距/超距交互和两个同定义Target局部状态事件隔离正确 | V-S02/03 |
| AC-04 | work | 原预算/Run/owner与坏件修复下一次公共Run成立 | V-S03/04 |
| AC-05 | work | 单项冷包A→B/修改源再生与独立许可/依赖闭包齐 | V-S04/05 |
| AC-06 | work | M3新例身份/SD/真实验收完整，M2原目录/锁/分母和义务不变 | V-S05/06 |
| AC-07 | review | 同树独立上下文final逐AC/SD/实际来源与代表性反例pass，finding返work同员有界复核 | T-07 |
| AC-08 | merge | 冻结触面门/来源核后实际落主、canonical及同号归档/导航，结论和实际支持域一致 | T-08/09 |
| AC-09 | merge | 全实际输出对账/必要源命令结果摘要折Plan/fresh guard清自有树与scope构建物，具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 后续另行启动；不等引擎新tip | 正常Auto源码意图/素材许可/验收预期、依赖和owner盘点，唯一树scope | AC-01/06 | [ ] |
| T-02 | work | T-01；准备可先行 | 最低场景/操作/独立oracle和资源闭包清单；不假定未交付语法 | AC-02/03/06 | [ ] |
| T-03 | work | T-02；UI058/AG022实际交付、独立final/来源及M2必需门齐 | 固定准确新profile/工具源、实现正常Auto模块与公开run/verify/独立M3 metadata | AC-01..03/06 | [ ] |
| T-04 | work | T-03 | 真实Auto/GPU/窗口和原预算/实例/Run/错误反例，旧catalog触面回归 | AC-02..04/06 | [ ] |
| T-05 | work | T-04 | 独立包A→B/源码修改再生/坏件恢复下一Run、资源许可身份齐 | AC-04/05 | [ ] |
| T-06 | work | T-05 | 真实验收矩阵/SD/固定来源与M2兼容结论，不称完整游戏交付 | AC-01/06 | [ ] |
| T-07 | review | T-06 | 同树独立final，真实逐AC/SD/源和反例核验；finding同员有界复核 | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结受影响门/准确身份后落主，不扩大无关全套门 | AC-08 | [ ] |
| T-09 | merge | T-08 | canonical/同号归档/导航与真实支持/未证边界，非产品研究不冒功能交付 | AC-08 | [ ] |
| T-10 | merge | T-09 | 全路径对账/摘要折Plan/fresh guard清自有树与scope、hold登记 | AC-09 | [ ] |

## 9. 复审记录

2026-11-05 / stage: new / ag-examples/PLAN-023:r1 / outcome: pass（合同可审阅，dependency-ready任务见T-01）；后续依赖和真实先证门未满足时不得推进。当前drafting0/10；仅规划、没有新树/材料scope/源码/探针/构建/GPU/资产/canonical/SDK变更或agent。具体可执行边界见§5/§8，未把上游草案或WIP当交付。

2026-11-05 / stage: new / handoff: pass（T-01/02准备可进）；blocked（T-03等058/AG022实际交付、独立final/来源和M2必需门齐）。drafting/r1/0-10，全部任务未勾；本批仅规划，未授权或启动本批实施。

2026-11-05 / stage: new / planning_validation: pass（合同预检，不是独立final/实现认证）。三份新合同各11节/10T（work6/review1/merge3）/9AC/6V-S/1SD，依赖实际解析DAG无环、M3未成为M2前置；主/归档及注册树独占取号后核UI058/059、AG023唯一，next UI060/AG024。三仓当前白名单新增/修改本地链接均可解析（含UI008补录），空白检查通过；其中共享导航包含他路线WIP，仅选择本轮AGE行/章节暂存，不代其提交。状态表逐项34 UI＋23 AG＝57（49交付/8未完），49个所列delivery均为各自主HEAD祖先，UI039旧draft影子不重复计。初次表计数模式只匹配“UI编号]”而漏带中文标题的8行，修正为编号后允许标题后复核通过；不是实现红。固定e02ca9f8的pipeline/lower_components2d_runtime与本轮所记源码内容一致；历史canonical/归档及当前054/AG021合同未由本会话修改。现有`python tools/gallery.py validate --all` exit0，12逻辑/22入口/六旧锁与许可一致。未构建/运行本批新probe/GPU/原生输入/容量/代码，未创建本批树/材料scope/新canonical/资产/SDK或agent；研究未执行不充go，计划未实施不充功能交付。

2026-11-05 / planning_count_correction：末轮逐项归属核验补入UI008（004身份修复，0261ae9为主祖先），正确统计49已交付/8未完；仅修正路线簿记数字，不改任何目标/AC/依赖/预算或执行状态。

## 10. 待澄清事项

D-01：UI058/055/AG022尚无实际结果，T-03不能先接WIP或硬编码端口；缺口回引擎owner。D-02：精确布局/输入和帧命名以实际交付支持冻结，不倒抬最小对象/预算。D-03：020实际更名若先发生，入口解析真实根并保历史身份，不另开仓/号。材料唯一`D:/autostack/plan-artifacts/plan-023/ag-examples/`，开工核跨仓同号owner并登记用途/在途；B/SDK副本/target/ZIP/截图/原日志均自有子scope。merge必要摘要折Plan后核所有实际输出，fresh guard清唯一树/删自有scope构建物，具名owner/理由/关闭条件hold例外；禁链接、不清外仓同号。
