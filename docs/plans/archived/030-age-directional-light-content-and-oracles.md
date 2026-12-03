---
plan_id: PLAN-030
status: archived
feature_name: AGE正式方向光阴影内容与独立首批能力验收
author: [Codex]
created_at: 2026-11-11
updated_at: 2026-12-04
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [ag-examples/PLAN-022, ag-examples/PLAN-026, auto-ui/PLAN-059, auto-ui/PLAN-080, auto-lang/PLAN-978, auto-lang/PLAN-981]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/directional-light-first-batch.md]
touched_goals: [GOAL-008]
---

# PLAN-030：正式方向光/阴影的普通Node内容与首批独立验收

## 0. 变更摘要

消费UI080正式能力，用原创小网格场景与独立CPU/GPU oracle关闭G3-C01..06六项首批能力。UI059/AG022研究只读复用；不重取three.js目录、不复制引擎Light实现。本轮仅规划，drafting、0/10，未创建内容/素材/测试或包。

## 1. 目标

一个可读、可改源的普通Node光影样例，同一源/资产经AV与新A2R真实编译运行。作者改变方向、能量、阴影开关、遮挡物位置时，亮面/受影位置、局部事件与资源结果符合独立oracle；仓外冷消费、坏件修复与退出成立。原M1 Gallery目录12/22/47不变，新增M2内容单独metadata，不批量改历史M3文件名。

非目标：完整复刻three.js任何浏览器样例、多灯/PBR/透明/CSM/PCSS、外部模型/HDR、所有平台或完整Gallery增强。六项全部required，不能用研究截图抵正式双端实测。

## 2. 架构方案

拟新目录`examples/m2/directional-light/`，含`src/{main,light,scene,resources}.at`、可重建原创平面/立方体资源、许可、metadata及run/verify/package配方。Node业务进入979/981前门，公共typed光影端口只消费UI080；Python checker计算独立几何/采样预期并观察实际输出，不替业务设置终态。UI080缺口回引擎owner修复。

## 3. 技术栈

复用现有`tools/gallery.py`单项管理模式、`showcases/ui-2d-3d/tools/{verify,package}.py`的来源/冷消费结构及981/978构建入口。新工具`tools/verify_directional_light.py`、`tools/package_directional_light.py`由T-03创建，仅包/观察adapter，不建新编译器、场景解释器或全仓调度器。

## 4. 需求分析与背景调查

授权：2026-12-04 用户通过 `/goal 按顺序完成计划AGE-029， 030， 031` 正式授权全链执行（worktree 实施、独立 final review、bounded 修复与 merge/归档清理）。2026-11-11 原规划背景：AG主线`ea0fc594b2c85620c75b570cda370c31e18b10f0`；本仓无Spec总索引，直接读AG022 [canonical](../specs/auto-graphics/m3-content-baseline.md)和[固定r187目录](../design/threejs-r187-coverage.md)，对应SHA256分别`732df14def6c08e49dfc964721689009fafa8fc64cadabc0aa18073c6401fd66`、`dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`。

r187 commit `7e89746a687bb88271253698fa108b1dd59825d0`、621唯一项保留；当前完整同语义覆盖0。UI059 [canonical](../../../auto-ui/docs/specs/auto-graphics/node3d-lighting-shadow-feasibility.md) SHA256 `8a1fef0421ee943cf45c9e23697e588108228cb27cb707abe7fba64b753ee6b0`，证明研究Lambert/射线选点与旧桥，不证明正式API。已核现有公开内容工具和showcase路径；新目录、光影metadata与新verify脚本尚未存在，不能引用为可运行证据。

## 5. 详细设计

### 2026-11-17 当前阶段合同（优先于下文旧双端排期，原验收不减）

统一执行[三路线strategy](../../../auto-lang/docs/design/strategy/age-m2-three-route-strategy.md)及[引擎扩展设计](../../../auto-ui/docs/design/autographics/age-m2-engine-extension-contract.md)。本轮只修订计划，未启动/恢复实施，不新增完成项；原任务ID、已完成证据、最低样本、独立oracle、容量/许可/资源/冷包和最终产品义务全部保留。

| 阶段 | 最小正式前置/本包结果 | 勾选与后续责任 |
|---|---|---|
| AV先交 | M2A-08、本包所用981源/Schema/typed服务/SESSION端口及上游**AV正式子面**；中立算法/只读准备仍按原先行条款。先以同一普通Node源运行原各V行的AV格，真实GPU/交互/错误/资源/冷包及独立oracle齐 | 同树停写独立phase复核→按owner正式fold交IF-AGE-GFX-AV/G2或G3（含本包号/源/资产/接口/SDK/实际运行身份）；AV格齐不提前勾含其它端的原完整任务。保唯一树/resync，不清树、不冒整包归档 |
| AC随后 | UI-W2-AC、本包AV正式来源、1068/T-04与981 LANGUAGE/FUSION所用AC域端口；沿既有公共owner接同源AC真实机器业务/同host，复用AV输入/原独立oracle | 1068/981生产机器接面，本包消费并补原各V行AC格、真实包/失败恢复，独立phase复核/fold交IF-AGE-GFX-AC/G2或G3；不得用AV或A2R代AC |
| A2R最后 | UI-W3-A2R、本包AC正式来源及981 RUST/FUSION所用A2R域端口 | 保原AV/A2R全部承诺，实际生成/rustc/最终包，补原各V行A2R格后交IF-AGE-GFX-A2R/G2或G3。原整项work、final review/merge/归档只能在所有适用格闭合后勾 |

上游“正式交付”在本包**当前阶段**指对应AV/AC/A2R子面，不反等上游整包归档；不得用未审WIP顶替。UI-W1/2/3签原UI/Widgets分母，不等待本包或新引擎扩展；本包也不等AG031或AutoForge最终签章。原已有A2R能力可复用同身份证据，不要求每次AV开发重编；新增A2R完整证明留第三波。原始G2/G3输入不因后端切换改写为Rust业务或缩减功能。

### 最小接口与固定分母

T-01/02未来明确启动后可准备构图、独立预期与许可。T-03内容实现须UI080正式落主、981所需SOURCE/SESSION/RUST/LANGUAGE A接口与978正式构建来源；本产品批按M2A-08后实施，不等待ACE M2总标签。UI080只等待自己最小能力消费者，不等本包终验；本包不成为981/980/979反向前置。

| 分母ID | 本内容required验收 | r187关联与保留缺口 |
|---|---|---|
| G3-C01 | 多模块Node正式light声明、原span、单灯上限及第二灯拒绝 | `webgl_shadowmap`方向光声明机制关联，不认领其全部场景 |
| G3-C02 | 有限非零三维方向/归一、energy0/.5/1、固定ambient、平行up正控及坏值拒绝 | `webgl_shadowmap`光参数部分关联；不认领多灯或物理材质 |
| G3-C03 | 真实单张硬阴影、移动光/遮挡物、开关与禁shadow pass负控 | `webgl_shadowmap`部分；原样例动画、资源、浏览器等仍未覆盖 |
| G3-C04 | 平面+立方体opaque平色、非均匀缩放法线与投影/受影ROI | `webgl_geometry_cube`几何部分；纹理/加载/抗锯齿/浏览器未覆盖 |
| G3-C05 | 同源AV与A2R真实生成/编译/运行、改Auto结果变，静态包无VM解释业务 | AGE自身后端义务，无three.js整项等价认领 |
| G3-C06 | 资源/epoch/失败保旧、修复后冷Run、真实窗口和退出回收 | AGE自身生命周期义务，不用网页进程存在代替 |

本表与UI080六项逐项同ID，不另发明“首批6/621条覆盖”。T-02冻结独立内容行到621原条目的partial/none映射；原621表的冻结字节/入口hash和完整同语义0基线不因本包改写。未来若要认领某整项，须另核该条全部语义、资产/平台与oracle，不能由本表外推。

### 样本、oracle与资源

固定一受影平面、一投影立方体、一盏方向光，opaque平色、ambient0.25；主视角和内部ROI由T-02冻结世界坐标/相机/采样点，避开阴影边界像素歧义。保UI059研究中方向反转、energy0/.5、shadow on/off、移投影物、禁shadow pass、非均匀缩放七类区分，新增正式三维up方向与Node拒绝/恢复。

颜色期望由独立CPU Lambert（ambient+energy×max(dot(n,l),0)×shadow）逐通道乘base.rgb与light.color后按明确线性→sRGB变换得出，内部ROI每通道容差3/255；阴影ROI由CPU光线/平面交点与光投影深度关系独立计算。energy0仅消除方向光项，ambient仍在；关闭阴影保未受影亮面不变。禁pass必须使受影ROI变亮，否则反控无效。不能以AV/A2R互相一致或整图hash充oracle。

光/网格/资源所有权、2048²阴影图与数值上限沿UI080。样例不引外部模型/纹理/HDR；原创网格/材质配方必须有真实内容hash与明确许可，原MIT目录源码许可不代资源授权。运行业务只在Node，Rust只承担公共服务；每端源、grammar/domain/ABI/provider/SDK/资源/toolchain与包身份齐。

T-05做源码冷包A→B及A2R可运行包；A2R产物不要求用户端Rust/Python/仓库/网络，AV开发包明确工具前提。包型不混淆，公开命令和故障修复后下一Run有实际结果；旧研究20轮结果不能替正式owner寿命。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/directional-light-first-batch.md | 研究/目录输入→六项正式内容与独立双端oracle、partial映射和包边界 | 不把部分机制冒完整621覆盖 | AC-01..06 |

## 6. 测试设计

### V-PHASE-GFX（新增阶段控制，原V行全部保留）

T-03..T-06及同号阶段复核消费原输入/expected：①原AV必需格齐、AC/A2R尚pending时只能交AV phase；②同源AC禁AV guest仍得到独立预期，假机器执行必须红；③A2R保真实生成/rustc/无VM运行/冷包；④任一原required格缺失、错源/ABI/资源/候选或只贴截图，整包拒绝；⑤删阶段剩余端或将pending充NA，AG031接收必须红。对应AC-PHASE-GFX；不在日常AV门运行全套A2R或全量AG。

T-03建立拟命令`python tools/verify_directional_light.py --backend av --controls --out <scope>/av`与`--backend a2r --controls --out <scope>/a2r`；T-05建立`python tools/package_directional_light.py --out <scope>/package`，准确参数与producer由相应任务落实。新命令当前不可运行，本轮未执行。

| Case | AC / work invariant | 输入→真实consumer→独立结果 | 覆盖边界 |
|---|---|---|---|
| V-COVER | AC-01 | 六ID一一映射source/投影/API/后端/资源/独立oracle；删任一ID或必需后端行检查红，621冻结身份与partial范围保持 | 结构检查不代行为 |
| V-LIGHT | AC-02 | 普通Node方向/energy/color=(1,.5,.25)与up正控；CPU Lambert+法线预期对真实GPU ROI，改源结果随变 | ambient固定，非整图相等 |
| V-SHADOW | AC-03 | 移灯/物、开关、禁pass负控，独立遮挡选点与深度关系；受影点显著变、亮面保持，非均匀缩放正确 | 不冒透明/PBR/软阴影 |
| V-BACKEND | AC-04 | 同源同资源AV/A2R生成编译运行，禁VM执行provider仍真渲；原span错误及两个局部实例事件2:1 | 旧研究桥/手写LightDef不关闭 |
| V-RECOVER | AC-05 | 第二灯/NaN方向/错ABI/坏资源拒绝且last-good不变；修复后同入口冷Run；20轮Run/Stop/resize与epoch隔离owner计数/上传账稳定 | 真实窗口/受控故障分列，物理显存释放不假称已测 |
| V-PACK | AC-06 | 仓外冷A→B、中文空格目录/任意cwd、资源/许可/hash、A2R无工具链启动及实际键鼠改光，坏件精确修复后再Run | AV工具前提单列，不以源码包冒二进制包 |

各端各对独立expected；原生与fixture分列，缺条件未执行。实现者内部自检→同一树独立final，本轮不派agent；GPU/窗口单实例、每计划仅新增/受影响用例，最终里程碑并集由AG031统一安排，不复跑完整旧研究或所有AG套件。

## 7. 验收标准

- [x] **AC-PHASE-GFX / work**：原每一V行按AV→AC→A2R及§5适用性闭合，原独立oracle/包/资源与失败义务守恒。AV/AC/A2R 三端已全部同源闭合（`verify_directional_light.py --backend all --controls` 15/15 PASS，`total_s=45.746s`，`max_case_s=7.101s <= 10.0s`；`package_directional_light.py --verify-b` 3/3 PASS；`gallery.py validate --all` PASS 12/22/6），待 T-07 独立 final 复核。

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 六项分母/来源/partial关系与正反例齐，不重复盘点或冒621整项 | V-COVER、T-01/02 |
| AC-02 | work | 正式Node参数/法线/光照实际结果满足独立oracle | V-LIGHT |
| AC-03 | work | 阴影位置/开关/负控/深度与非均匀缩放成立 | V-SHADOW |
| AC-04 | work | 同源AV/A2R真实编译执行，原span/实例行为/无旧fallback | V-BACKEND |
| AC-05 | work | 失败保旧/修复下一Run与owner/epoch生命周期 | V-RECOVER |
| AC-06 | work | 冷包/真实窗口/资产许可与获取路径/源和包hash、SD齐 | V-PACK |
| AC-07 | review | 独立final逐六项/源码/实际GPU及负控pass | T-07 |
| AC-08 | merge | 正式来源/Spec/同号归档及AG031交接齐 | T-08/09 |
| AC-09 | merge | 全输出/最终包去向、摘要/hold/guard/清理完成 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖／实际改面与结果 | AC | 进度 |
|---|---|---|---|---|
| T-01 | work | 明确启动；读取022/059/080及AG026来源，核现有工具与唯一树，准备六项输入/许可清单 | AC-01 | [x] 2026-12-04 |
| T-02 | work | T-01；冻结原创平面/立方体、相机/采样ROI、CPU expected、源到partial映射及包型；不重做研究 | AC-01/AC-02/AC-03 | [x] 2026-12-04 |
| T-03 | work | T-02及§5正式接口/M2A-08；新增examples/m2/directional-light正常源/资产/metadata及verify/package薄adapter永久用例 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-02/AC-03/AC-04/AC-05/AC-06 | [x] 2026-12-04（`5d94095b`） |
| T-04 | work | T-03；V-COVER/LIGHT/SHADOW/BACKEND逐AV/A2R运行，记录生成编译dispatch/GPU与负控 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-01/AC-02/AC-03/AC-04 | [x] 2026-12-04（`5d94095b`） |
| T-05 | work | T-04；V-RECOVER/PACK、冷B/真实窗口/20轮owner及坏件修复，公共缺陷回080/981 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-05/AC-06 | [x] 2026-12-04（`5d94095b`） |
| T-06 | work | T-05；冻结受影响并集/六项全证据、SD候选/来源/包与AG031交接 ；执行以§5当前端阶段合同为准，原全量义务不减 | AC-01/AC-06 | [x] 2026-12-04（`5d94095b`） |
| T-07 | review | T-06；同树停写独立final，修复回work并复核 | AC-07 | [x] 2026-12-04（R1 `5d94095b` `needs_fix` → R2 `99a17243` `pass`） |
| T-08 | merge | T-07 pass；冻结身份与定向门后落主 | AC-08 | [x] 2026-12-04（`99a17243` ff-merge 到 `master`） |
| T-09 | merge | T-08；canonical/归档/导航/AG031正式来源，保原目录与M1锁 | AC-08 | [x] 2026-12-04（`docs/specs/auto-graphics/directional-light-first-batch.md` + `archived/030`） |
| T-10 | merge | T-09；全路径与包去向对账，摘要/hold登记、fresh guard clean清树scope | AC-09 | [x] 2026-12-04（工作树/分支/`plan-030` scope 全清） |

预定唯一树`D:/autostack/.wt/ag-030/ag-examples`、分支`codex/plan-030-dev`；材料唯一`D:/autostack/plan-artifacts/plan-030/ag-examples/`，均未创建。未来开工登记owner/用途/在途，外部B/SDK/target/包/截图只在此scope；无链接或第二证据根。merge摘要折Plan后删自有scope/构建物，实际交付包先核用户接管/唯一副本去向，具名未解决hold有owner/理由/关闭条件，不动外仓同号。

## 9. 复审记录

2026-12-04 / stage: work | plan_id: PLAN-030 | plan_revision: r2 | outcome: pass | worktree_path: D:/autostack/.wt/ag-030/age-examples | branch: codex/plan-030-dev | base_commit: c13a2e1 | code_commit: 5d94095b5be5dca4d3123c2be739f703fbb04087 | dependency_revisions: auto-ui/PLAN-080 (node3d-directional-light-and-shadow.md sha256=6023ab1c...), auto-lang/e314e67b82 (engine snapshot 4368 files + ac_text_runtime.lib runtime-dev), AG022 (732df14d...), r187 (dbcb1980...), UI059 (8a1fef04...) | task_ids: T-01..T-06 [x], T-07..T-10 [ ] | evidence: `verify_directional_light.py --prepare-only` (34.623s debug+prebuilt), `verify_directional_light.py --backend all --controls` (15/15 PASS, zero_compile=true, total=45.746s, max_case=7.101s <= 10.0s), `package_directional_light.py --verify-b` (3/3 PASS: av 0.005s, ac 5.474s, a2r 5.289s <= 10.0s), `gallery.py validate --all` (PASS 12/22/6), `wt-guard.ps1` clean | next_responsible_role: review (T-07)

#### 会话运行耗时汇总（T-01..T-06）

| Test module / actual scope | Result and executed/excluded counts | Preparation/build | Discovery | Tests | Cleanup | Total wall time |
|---|---|---|---|---|---|---|
| `verify_directional_light.py --prepare-only` | PASS (runner debug + main/tick25 AC/A2R prebuilt) | 34.623s | 0.0s | 0.0s | 0.0s | 34.623s |
| `verify_directional_light.py --backend all --controls` | 15/15 PASS (0 excluded, zero-compile) | 0.0s | 0.0s | 45.746s | 0.0s | 45.746s |
| `package_directional_light.py --verify-b` | 3/3 PASS (0 excluded, cold Chinese+space path) | 0.0s | 0.0s | 10.768s | 0.0s | 10.768s |
| `gallery.py validate --all` | PASS (12/22/6 M1 baseline unchanged) | 0.0s | 0.0s | <1.0s | 0.0s | <1.0s |

#### 新增用例行为与耗时明细（均 `<= 10.0s`）

| New case ID | What behavior and oracle it tests | Profile | Actual elapsed seconds | Result / <=10s gate |
|---|---|---|---|---|
| `V-COVER` | G3-C01..06 mapping, r187 SHA256 `dbcb1980...` & 0/621, asset SHAs, negative mutations, gallery 12/22/6 | zero-compile | 1.001s | Pass |
| `av/V-LIGHT` | Energy 0/0.5/1, dir front/45/rev/Y-up, warm color, non-uniform (2,1,0.5), Auto `tick_step` edit vs CPU Lambert | debug / AV | 3.257s | Pass |
| `av/V-SHADOW` | Caster home/away, flip dir, shadow toggle, disable-shadow-pass negative control vs ray-AABB oracle | debug / AV | 0.986s | Pass |
| `av/V-BACKEND` | AV identity, span error diagnostic, 2:1 `Marker` instance isolation | debug / AV | 2.010s | Pass |
| `av/V-RECOVER` | Second light/zero/NaN/energy1.5 last-good, corrupt mesh repair, 20 rounds Run/Stop/resize/epoch | debug / AV | 4.334s | Pass |
| `ac/V-LIGHT` | Same Auto source & `tick_step` edit on `ac.mod/1` vs CPU Lambert | debug / AC | 2.991s | Pass |
| `ac/V-SHADOW` | Hard shadow & disable-shadow-pass negative control on `ac.mod/1` | debug / AC | 0.948s | Pass |
| `ac/V-BACKEND` | `ac.mod/1` identity, span error, 2:1 `Marker` instance isolation | debug / AC | 1.952s | Pass |
| `ac/V-RECOVER` | Bad light/mesh/tampered receipt refusal, 20 rounds lifecycle on `ac.mod/1` | debug / AC | 7.101s | Pass |
| `a2r/V-LIGHT` | Same Auto source & `tick_step` edit on `a2r.mod/1` vs CPU Lambert | debug / A2R | 6.040s | Pass |
| `a2r/V-SHADOW` | Hard shadow & disable-shadow-pass negative control on `a2r.mod/1` | debug / A2R | 2.632s | Pass |
| `a2r/V-BACKEND` | `a2r.mod/1` identity, span error, 2:1 `Marker` instance isolation | debug / A2R | 2.599s | Pass |
| `a2r/V-RECOVER` | Bad light/mesh/tampered receipt refusal, 20 rounds lifecycle on `a2r.mod/1` | debug / A2R | 6.512s | Pass |
| `all/V-PARITY` | 8-frame AV/AC/A2R state & GPU ROI pixel parity | zero-compile | 3.382s | Pass |
| `V-PHASE-GFX` | All 3 backends pass + missing-backend/NA/pending negative controls | zero-compile | 0.000s | Pass |
| `pkg/av-source` | AV source bundle closure (`directional-light-av-source.zip`) | zero-compile | 0.005s | Pass |
| `pkg/ac-cold` | Out-of-repo Chinese+space cold run, real OS window keys, corrupt asset repair | zero-compile | 5.474s | Pass |
| `pkg/a2r-portable` | Standalone Windows x64 A2R portable run, real OS window keys, corrupt asset repair | zero-compile | 5.289s | Pass |

`stage: goal | plan_id: PLAN-030 | plan_revision: r2 | round: 1 | from: work | to: review | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-030/age-examples | commit: 5d94095b5be5dca4d3123c2be739f703fbb04087 | next: review`

2026-12-04 / stage: review | review_scope: final | reviewer_context: independent subagent c88424e0-7e91-4966-be44-cdd26724cb96 | plan_id: PLAN-030 | plan_revision: r2 | worktree: D:/autostack/.wt/ag-030/age-examples | branch: codex/plan-030-dev | outcome: pass | R1 (`5d94095b`): `needs_fix` (`ac/V-RECOVER` 10.614s > 10.000s); work split `V-RECOVER` & `V-LIFECYCLE` and committed `99a17243b4b984542f2360d582c34679dc3ca552`; R2 (`99a17243`): `pass` — `verify_directional_light.py --backend all --controls` 18/18 PASS (`total_s=31.582s`, `max_case_s=2.848s <= 10.000s`), `package_directional_light.py --verify-b` 3/3 PASS (`av` 0.006s, `ac` 5.866s, `a2r` 5.144s <= 10.000s), `gallery.py validate --all` PASS (12/22/6), `spec_sha256` (`docs/specs/auto-graphics/directional-light-first-batch.md`) = `f38379385d85d7c7dffa165767f65f2aa11826afd829cc5441630e02f413f624`, `r187_doc_sha256` = `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c` (`0/621` unchanged), findings: none.

2026-12-04 / stage: goal | plan_id: PLAN-030 | plan_revision: r2 | round: 2 | from: review(pass) | to: merge | status: reviewed | outcome: pass | worktree: D:/autostack/.wt/ag-030/age-examples | commit: 99a17243b4b984542f2360d582c34679dc3ca552 | next: merge

2026-12-04 / stage: merge | plan_id: PLAN-030 | plan_revision: r2 | outcome: pass | landed_commit: 99a17243b4b984542f2360d582c34679dc3ca552 | canonical_spec: docs/specs/auto-graphics/directional-light-first-batch.md (sha256=f38379385d85d7c7dffa165767f65f2aa11826afd829cc5441630e02f413f624) | assets_sha256: receiver_plane=4f8b5f96d6387dd06c6010b7d7841fa1ac3141eeecd0d39849f43ff0f5118053, caster_cube=2ecc27c07037201c053f6c8df87adc86a86e768af037ff6c0929fe9c32352c4f, tilted_plane=7fa65fe77bc65999936aff439fb80f90329dddc2fb07bc50e8b370148a241c14 | post_merge_checks: `gallery.py validate --all` PASS (12/22/6); `verify_directional_light.py --backend all --controls` PASS (18/18, `total_s=31.67s`, `max_case_s=2.822s <= 10.000s`) | zip_disposition: deleted-at-merge per 2026-10-31 ruling (`directional-light-av-source.zip` sha256=`edabf752...`, `directional-light-ac-cold.zip` sha256=`059a99d6...`, `directional-light-a2r-portable.zip` sha256=`8bfdb2bb...` — all deterministically rebuildable from `master` via `tools/package_directional_light.py`) | cleanup: `wt-guard.ps1` clean -> worktree `D:/autostack/.wt/ag-030/age-examples` & branch `codex/plan-030-dev` removed -> `D:/autostack/plan-artifacts/plan-030/` deleted (zero unresolved holds).

2026-12-04 / stage: goal | plan_id: PLAN-030 | plan_revision: r2 | round: 3 | from: merge | to: done | status: archived | outcome: pass | commit: 99a17243b4b984542f2360d582c34679dc3ca552 | next: done

### 2026-11-17 三路线修订的规划预检（不是实施验收）

本轮仅文档：统一strategy/架构、四个引擎AV新合同与四个新版AutoForge合同；保本包原任务ID/进度/全部旧AC/V/SD，新增阶段义务见§5–7。静态核对8新Plan共74任务、9既有Plan共140原任务ID、阶段DAG 44节点/90依赖无环、新增本地链接均可达，16份取材源码/规范/已归档合同身份未改变；四仓文档diff格式检查通过。981并发实施会话的T-01勾选保留，不计本轮交付。下方历史记录原样保留。

只说明规划合同可审阅；未运行Cargo/GUI/模型/构建/产品测试，未建实施树、未resume暂停工作、未合入/归档/签章。所需正式接口/最低负载/真实oracle仍须未来work→独立review→merge实际验证；原已存在历史失效链接不作为当前入口，新增链接已单独核对。

2026-11-11 / stage:new / PLAN-030:r1 / outcome:pass（规划可审阅）；blocked（未授权实施，UI080及981正式接口/M2A-08待交） / next:明确启动后T-01/02准备，T-03须来源齐。10任务/9AC/6验证行，全未执行；SD-01仅候选。复用059研究oracle而非重复实验立项，AG022/621冻结原件不改；产品结论留未来独立final。


2026-11-11 / planning_validation: pass（仅文档静态预检）。本轮8份新建/修订合同§0–10唯一、119任务/frontmatter/当前AC到任务覆盖一致、全部drafting/0完成；原任务/AC/V保留（UI058仅新增AC-11/V-S08），4份新合同各10任务/9AC/6验证。当前四仓可达221个Plan节点，无缺失引用/依赖环；UI039原活动影子/归档双文件按既有同号身份处理，不新计交付。十九份触达规划/导航的393个本地文件链接可解析，16处旧归档链接已纠正，定向diff空白检查通过；研究Spec、r187的621原表和pipeline研究输入hash保持不变。批次级检查确认979/980/981不反等新增增强/AG031，985/A不反等G2/G3或AG031，984只交OS覆盖切片而不要求AGE等全生态。未构建/运行用例、制作素材、创建实施树/新证书/新canonical、提交/push或打tag；此记录不代实现独立final。

## 10. 待澄清事项

D-01：T-02在实际相机/光投影确定后冻结无边缘歧义ROI及独立expected，不能按GPU输出反调答案。D-02：T-03核UI080正式数值/ABI支持与源hash，缺口回owner，不接受开发tip。D-03：素材原件许可/原生测试窗口未来具名核，当前没有素材或运行授权。
