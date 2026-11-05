---
plan_id: PLAN-022
status: drafting
feature_name: AGE M3国风种田切片与threejs覆盖基线
author: [Codex]
created_at: 2026-11-05
updated_at: 2026-11-05
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [auto-ui/PLAN-055]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/m3-content-baseline.md]
touched_goals: [GOAL-008]
affects: [m3-content-design, source-and-license-inventory, capability-matrix]
---

# PLAN-022：M3国风种田可玩切片与three.js覆盖基线

## 0. 变更摘要

只做M3内容/需求准备：形成俯视2D/2DHD国风种田首个可玩切片合同、素材/许可与容量输入；固定three.js r187目录逐项建立AGE能力差距/owner/依赖及首批候选。正式游戏/图形示例与引擎实现另立后继合同，不在此计划写游戏或渲染器。设计见[内容基线](../design/m3-content-baseline.md)。本轮drafting/r1/0-10，暂不实施。

## 1. 目标

1. 把国风种田方向收敛为可审阅的第一切片：地图/移动/交互/种植生长收获、必要状态/时间/存档和资源需求、正反例预期与独立源码草图；区分建议/待定与已确认方向。
2. 对固定three.js官方目录每一项登记所需能力、现有AGE来源/实际支持证据、缺口或平台条件、素材许可和责任，不省复杂条目凑覆盖率。
3. 消费UI055实际研究结果（含no-go），给出具体规模和最小引擎/内容后继建议及并行边界；只建议主题，不预取未来号，不把准备工作宣称游戏/全目录已经实现。

非目标：生成正式游戏代码/示例工程/新资产库、运行跨端或新3D效果、共享引擎/SDK写入、移目录/另建Git仓、改M2两个游戏/12项22入口47变体或AG021/020验收、AutoUI/ACE生产融合。

## 2. 架构方案

本仓持内容合同/来源许可/固定参考及当前设计，auto-ui持公共能力/容量研究。拟唯一准备树`D:/autostack/.wt/ag-022/ag-examples`、`codex/plan-022-dev`；确需引擎信息只读已交付版本或UI055交付结果，不借在途WIP。T-01..05可独立准备，T-06最终规模/依赖建议等UI055真实研究交付；若no-go仍据实给最小缺口/调整建议，不擅自扩预算。

永久输出拟`docs/design/games/farming-first-slice.md`、`docs/design/threejs-r187-coverage.md`（均新需求/设计文件，T-02/04创建）与SD-01；原始上游目录、探针/抓取/小资源副本与图稿仅计划scope，不放attachments/派生JSON索引。游戏未来仍games/，Demo仍examples/，综合验证仍showcases/；项目名与正式源码目录本计划不创建。

## 3. 技术栈

参考正常Auto Node/use/model/msg/on/view-2d/view-3d、现有AG019两游戏/示例来源与包配方，UI055研究支持表。three.js参考为官方[release r187](https://github.com/mrdoob/three.js/releases/tag/r187)，commit **7e89746a687bb88271253698fa108b1dd59825d0**（2026-11-05只读核对release/commit）。T-01复核tag→commit，固定该commit的`examples/files.json`/相关样例源码与LICENSE身份，不追dev；若不可达须报告，不默换版本。

对照的是图形/交互能力，不承诺JavaScript/WebGL API兼容；WebGPU/WebGL、DOM/CSS/XR/设备等平台条件分别记录。M2旧固定参考与现有素材/许可/锁字节不变。

## 4. 需求分析与背景调查

用户2026-11-05授权M2余量评估及下一批规划；既有M3决议是复杂二维/2DHD国风种田＋three.js能力覆盖，M4才正式AutoUI/ACE融合。早期`auto-lang/docs/design/strategy/autographics-forge-v06.md`只保方向，未有冻结的商业游戏合同；不得自行附加战斗/装备/符箓全部系统为第一切片必需。

AG基线f44f7e8；当前只有020/021草案，019 delivery3daf2eb及canonical SHA前16=601a457ab52edfec。UI055是本轮新研究，尚无性能/容量结论；UI054是独立M2前置，不把其接线工作混入M3内容准备。已读本仓`docs/specs/auto-graphics/m2-unified-release.md`与两游戏Spec、组织设计；UI `node2d-{queries,sprites-and-frame-animation,full-game-composition}`支持域。没有当前M3内容基线Spec，SD拟新增。

本轮官方release页核r187 commit7e89746…，官方dev目录仅用于发现类别而不作冻结数据；尚未获取r187目录原始SHA/精确项数，本Plan不编造数字或覆盖比例。依赖/素材合法性在实施T-01..04实际核，根MIT不自动覆盖全部示例外部资产。

## 5. 详细设计

T-01锁定本仓/引擎知识输入与r187来源：完整commit、tag映射、目录文件原始长度/SHA、分类/出现次数/唯一ID/重复关系、LICENSE及必要资源引用；最小源码/元数据抓取在scope，禁止整库大模型/音视频批量下载。raw目录统计与规范化表保可追关系，缺失/错源/不可达不静默忽略。

T-02整理两份可审阅画面/技术构成候选：纯2D俯视与2D精灵结合3D空间/光照的2DHD方向，给共享玩法/差异依赖和风险，不凭术语锁等距摄像机。提出首个小地图可玩种植收获闭环的正常Auto模块草图、状态/事件/资源表、输入/时间/存档边界、可恢复错误和原样本操作预期；背包/作物种类/时间推进/地图尺寸等明确“提案/待证”，新玩法实施合同才冻结验收，不当本轮已获完整商业游戏授权。

T-03逐项建立素材候选清单：自制可重建小图元/图集、授权来源、版本/内容hash/许可、衍生/署名、是否获取原件/待授权；小资源需核原件可临时获取，未取得或授权不清明牌pending，不能伪填hash。大资源只固定来源/版本/获取方式，首切片优先可离线合法小闭包，产品发行再由实施合同验收，不在准备Plan生成新素材产品。

T-04固定three.js目录全部条目→需要的几何/材质光影/模型动画/交互/后处理/性能或平台依赖→AGE当前Spec/源码/实际交付证据→已覆盖/部分/缺口/平台待证→owner/后继能力/建议优先级。`已覆盖`须实际同语义证据，M2相似截图或同名组件不足；“暂无证据”不得写不支持/已支持事实。重复机制可归并能力实现，但目录条目/变体映射完整，不删除Web/XR等难项充100%。不因页面数代逻辑条目或把API兼容当效果覆盖。

T-05在完整分母之上推荐首批不超过两个机制族（二维承载所需公共能力和三维一个机制小集合），每项给可区分oracle、素材闭包、平台/输入、正常Auto接口诉求、原预算适用与缺口。初步建议可先纯2D切片，2DHD保升级选项，但须解释真实依据，不将未定画面当已交付。场景规模/对象/费用在最终消费UI055后冻结为“支持范围/后继预算建议”，不擅自增加旧profile限额。

T-06实际读取UI055已交付研究版本/SD/源身份与go/bounded-go/no-go，对照本内容需求逐项列匹配/缺口/需后继验证；形成最小能力合同输入与内容下一步建议，不创建正式后继计划或预取号。若055 no-go，给可证明反例、最低修复面/风险，不替引擎写Rust业务。正式M3产品实现仍核阶段前置，准备不以M2尚未收口宣称M3能力上线。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/m3-content-baseline.md | 国风/三维方向未量化→第一切片提案/素材来源与r187完整覆盖差距、UI055实际输入、后继建议 | 首轮需求基线，不宣称功能/全覆盖完成 | AC-01..06 |

## 6. 测试设计

本研究以来源/合同/目录对账为验收，不运行新游戏或大GPU套件；T-01后记录实际取源/解析命令与exit。独立小脚本或第二次解析对照官方目录和Markdown表，验证全分母、重复关系与证据引用，不建通用平台/legacy ledger。仅对真实写面做检查，实施自检后同树独立上下文final，不能实现同会话自审充独立角色。本轮不创建agent/代码/原资产。

| case | AC | owner_stage | 输入/入口与可区分oracle | 边界 |
|---|---|---|---|---|
| V-S01 | AC-01/04 | work | r187 tag/完整commit/目录长度SHA和独立解析计数；调换来源或少一条目录时对账真失败，修复恢复 | dev不是锁，不下载大资产 |
| V-S02 | AC-02/03 | work | 首切片源码草图/状态事件表/操作正反例与两画面选项逐项可追，已确认/提案/待证不同列 | 没有游戏运行证据，不称玩法已实现 |
| V-S03 | AC-03/05 | work | 小素材原件/版本/许可与hash真核、缺件/许可不明保持pending；大素材可获取来源明确 | 根MIT不代外部资产许可，不做新资源发行 |
| V-S04 | AC-04/05 | work | 固定目录每项恰有规范化映射/重复关联，删难项/伪covered/丢平台条件可被交叉审阅或独立解析发现 | 不以机制族数量替代条目分母 |
| V-S05 | AC-01/06 | work | 055真实交付/go边界/no-go对照游戏规模和首批诉求，错版本/只读tip不成立；每缺口有owner/关闭验证建议 | 不是代055实现，也不改旧预算 |
| V-S06 | AC-02/06 | work | 两新设计/SD候选一致，后继≤2机制族有原oracle/来源/独立内容包/并行面，无偷加M2/M4或预取号 | 表和研究绿不等引擎/游戏交付 |

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 固定来源/目录身份、实际依赖和055结果可追，无编造数量或版本 | V-S01/05 |
| AC-02 | work | 国风首切片/2DHD选项/源码意图与交互正反例可审，范围和未定项明确 | V-S02/06 |
| AC-03 | work | 素材/许可/内容身份和获取状态可核，缺件未获权明牌不涂绿 | V-S02/03 |
| AC-04 | work | r187目录完整映射/重复/能力和平台状态正确，已覆盖有实际证据 | V-S01/04 |
| AC-05 | work | ≤2机制族首批候选有oracle/素材/资源和owner，未承诺API或无限规模 | V-S03/04 |
| AC-06 | work | 消费055实际结果，设计/SD与最小后继建议可独立审；无产品实现或改M2分母 | V-S05/06 |
| AC-07 | review | 同树独立上下文核取源/全目录/草图/证据，finding返work同员复核pass | T-07 |
| AC-08 | merge | 已审设计/研究知识落主、canonical/同号归档与边界/后继输入准确 | T-08/09 |
| AC-09 | merge | 全输出对账/源命令摘要折Plan、guard清树/自有scope构建物清理、hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 后续另行启动；不等055/054/AG021/020 | 固定来源/目录/r187核验、owner/素材和输入盘点，唯一树/scope登记 | AC-01/04 | [ ] |
| T-02 | work | T-01 | 国风第一切片/正常Auto草图/两画面选项/状态事件及正反例（新设计） | AC-02/03 | [ ] |
| T-03 | work | T-02 | 小资源许可/原件内容身份/获取状态，待定风险和独立闭包需求 | AC-03/05 | [ ] |
| T-04 | work | T-01，可与T-02/03独立 | 固定目录完整映射/能力/平台/证据/owner（新设计），独立解析对账 | AC-01/04 | [ ] |
| T-05 | work | T-02/03/04 | ≤2首批机制族的oracle/资源/能力依赖/并行面建议，不预取号 | AC-02/05 | [ ] |
| T-06 | work | T-05；055真实研究交付（含no-go） | 绑定准确研究结果/规模支持与最小引擎内容后继/SD候选 | AC-01/06 | [ ] |
| T-07 | review | T-06 | 同树独立研究final，取源/目录/数据与草图逐AC核，修复同员复核 | AC-07 | [ ] |
| T-08 | merge | T-07 pass | 冻结源/文档范围后落主，不跑无关GPU或提交raw目录/资产 | AC-08 | [ ] |
| T-09 | merge | T-08 | canonical/同号归档/导航与准确研究边界，不称全目录或游戏交付 | AC-08 | [ ] |
| T-10 | merge | T-09 | guard/所有输出对账/摘要折Plan/清自有scope、hold登记 | AC-09 | [ ] |

## 9. 复审记录

2026-11-05 / stage: new / ag-examples/PLAN-022:r1 / outcome: pass（准备合同可审阅，T-01..05可独立），blocked（T-06最终依赖建议待UI055实际研究交付）；next: 后续另行启动后T-01。drafting0/10，仅规划，未抓完整目录/测覆盖率/下载素材/创建游戏/SDK/renderer、未新树/scope/构建/GPU/agent/迁目录或发布。

2026-11-05 / stage: new / planning_validation: pass（合同预检，非实施/独立final）。三份新合同各11节/10T（work6/review1/merge3）/9AC/6V-S/1SD、drafting/r1/0-10与未勾任务齐；AG021 r2保同一分母，现场原owner已记录executing2/10及T-03等待054，未回退其进度。依赖DAG无环，M3研究不是M2前置；独占号源后重新扫描主/归档和注册树核新号054/055/AG022唯一，next UI056/AG023。三仓49处新增/修改本地链接可解析，白名单空白检查通过；现有`python tools/gallery.py validate --all` exit0，12逻辑项/22入口/许可保持。048/049归档与canonical、019归档/候选canonical逐字节内容未改（SHA前16分别dfbd9df1087d52a7/b7f5c867ee107c2a、7bda6f53faf16cae/8967cc6c8cf87f0a、1d8e991170ec3969/601a457ab52edfec）。未构建/运行新源码或GPU/原生输入/容量研究、未写新canonical/资产/锁、未创建树/scope/agent/发布或迁目录；ag-021已有树与材料属原owner，保留其WIP，本会话不代其提交执行进度或工作收据。第一次预检因AG021并发进入executing不再符合原drafting断言而停，按新证据更新导航后复核通过，不把这次状态变化归为实现测试红。

## 10. 待澄清事项

D-01：首切片精确规则/地图/对象/背包存档和2DHD画面是提案，T-02/06以需求和055证据形成后继合同输入，不能当当前完整游戏已授权实施。D-02：r187不可达/映射变更则具名停取源，不默换dev；其它license/素材不明不得冒真hash。D-03：055结果未交付时T-06保持未就绪，no-go据实收敛可作为准备交付。材料唯一`D:/autostack/plan-artifacts/plan-022/ag-examples/`（不碰auto-ui/022），取源/小素材/探针/原始表/图稿/日志均scope；开工登记owner/用途/在途，不散落仓目录/attachments。永久设计表/Spec是产品需求知识，不是原始日志。merge必要源码/命令与失败摘要折Plan、全部输出对账/fresh guard清树/删scope构建物，仅具名问题owner/理由/关闭条件hold可留；禁worktree链接、不迁age-examples根。
