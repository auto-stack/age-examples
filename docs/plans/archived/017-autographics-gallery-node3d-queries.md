---
plan_id: PLAN-017
status: archived
feature_name: AutoGraphicsGalleryG05三维查询Node迁移
author: [Codex]
created_at: 2026-11-03
updated_at: 2026-11-03
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-039, ag-examples/PLAN-009]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node3d-queries.md]
touched_goals: [GOAL-008]
affects: [gallery-g05]
---

# PLAN-017：G05/3d查询示例新作者迁移

## 0. 变更摘要

只把既有G05/3d的segment/sweep/segment-changed活入口改为普通Node/use/局部model-msg-on与具名资源/引用/typed查询；保原多part GLB、动态父组、三维几何和二维诊断标记、原九类验收及完整双维包。引擎缺口归[UI039](../../../auto-ui/docs/plans/039-autographics-node3d-queries-and-mixed-markers.md)，本仓不补引擎。原G05/2d固定021及其源/生成物/锁/回执保持。drafting r1、0/10，暂不实施。

## 1. 目标

1. 原三变体/局部逻辑由真实Auto执行，通过Node/use复用；作者不持数字row/parent/VM模块ID。
2. 原GLB全部part、同callback父组/目标写后查询、snapshot不随后写变化、hit/point二维标记和3D门保持；不换模型/删标记/加假Player或相机。
3. 原九义务逐名有新链CPU/GPU/保存及负控证据，changed reach4→2的源与实际行为差异均可观察。
4. G05完整混合版本包/公开三变体/单项离线A→B冷再生/坏件恢复，固定消费UI039实际交付。净增入口0，成功后19/22→20/22按活源实算。

非目标：G04教程、完整G3、声音/HUD、升级2d或其它Demo、改空间数值/费用或新物理、额外Gallery逻辑项/平台/资源管理框架。

## 2. 架构方案

新`examples/g05-queries/g05-3d/src/`普通组件模块→UI039锁定lower→`generated/{segment,sweep,segment-changed}/`→现有公共loader/VM/Host。单世界3D查询和2D诊断层由UI039有限profile提供；同源/资源/模块闭包通过identity/scene/closure复验，不用旧脚本直注替代作者链。

拟唯一树`D:/autostack/.wt/ag-017/ag-examples`、`codex/plan-017-dev`；不创建。AG016游戏与本计划独立，不等待035；T-01可独立准备，T-02完整新链硬等039实际交付/独立final/Spec/准确工具。共享gallery/打包注册表按owner短窗，GPU/窗口重门机器单实例，target/scope不共用。

## 3. 技术栈

已有路径：`examples/g05-queries/{example.json,README.md,g05-3d/{scene.agscene,segment.at,sweep.at,variants/segment-changed.at,assets/}}`；`tools/verify_examples.py::verify_g05`、`tools/{gallery,verify_g05_packages,verify_node2d_queries}.py`及`checks/node2d_queries/`。拟新增3d/src、generated、`checks/node3d_queries/`、`tools/verify_node3d_queries.py`、固定engine-lock与node_authoring注册/3d活回执；T-02/03冻结准确路径，不批量升级root旧锁。

## 4. 需求分析与背景调查

用户2026-11-03授权继续下一阶段规划，沿“引擎/完整游戏/Demo并行、旧预算验收不减”，未授权本批实施。规划基线ag-examples `92dba6f7dd764415f87451593a63e75637accbcf`。AG009已交付062081d，canonical `docs/specs/auto-graphics/gallery-node2d-queries.md`与原`verify_g05`九条require已读取；原v3/v4规范来自auto-lang `spatial-query-profile.md`、`segment-query-profile.md`、`swept-aabb-profile.md`，准确行为沿UI039 §5.2，本合同不重定义算法。

| 原3d输入 | SHA256 |
|---|---|
| scene.agscene | `576d2d547840eba3c5160dc8160ba7b88362d2547da15e095f33773373164d71` |
| segment.at | `6f335214a4c38a69510acd594649768b0e135cf0e6e0f921f05056f4cb346bba` |
| sweep.at | `7fd1d07d37abed3afb987859a5fd64c663c520ab9ef198284f9ee225cd61a231` |
| variants/segment-changed.at | `f1b85e349fb16597e50b92f6b3949731c1b567585287b58b2f1a3f4db8edc2cd` |

GLB `42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671`/1528B、一个3D父组、3模型叶/门/2个2D quad。当前新语法19/22（015交付80e0b65后实算），本期只迁g05/3d一个入口。旧精确runner498ce814…本机缺失为AG009 D-03，不能把历史回执或新039 Run冒充旧runner重跑；迁移不得删旧来源/锁/历史回执或擅自结清该gap。

## 5. 详细设计

### 5.1 原内容和作者组织

三维根/查询逻辑与GLB资源、动态组、诊断层按局部性拆Node/use，参数名自由。具名资源/叶/父组引用及typed cast/sweep，Life.Start初始化、Life.Tick真实处理input与请求位移、查询后用Auto算显式clearance和标记；准确语法来自039交付，不预写伪API。固定静态scale/yaw/pitch/RGBA/visible/parent、原顺序或明确row双向映射，不能以ID变化让hit marker展示错误。

原moving group=(1,0,0)，actor local(-3,0,0)/scale(.4,.7,.5)/yaw.2/pitch.15；target scale(.2,.8,.5)/yaw-.1/pitch.1，far target local(6,0,0)，原门(0,1,2)/scale(.3,1,.3)。marker/point marker原位置(-100,50,0)/(-150,100,0)、scale(10,10,1)、原黄/青色与二维投影保持。所有object数值和GLB逐值/字节对账，不仅这几个摘要点。

segment：reach4（changed仅reach2）；输入仅space3，组按x/z输入*3*dt移动；target x先0，query读五字段，再写.5后旧point重读不变，再query更新结果和marker/door。sweep：speed10、clearance.002，dx=input.x*speed（原无dt乘数，不能改成速度积分），父组原写保持，sweep后Auto按t/overlap/clearance裁移，随后origin重读保持snapshot；dx=0时保原标记更新门。原query计费分别27/23及实际变换费用由039实测锁，本内容重验不做免费getter。

### 5.2 原九义务逐项映射

原名来自`verify_examples.py::verify_g05`，九项均必留，新的可执行验证由T-04建立。

| 原ID | 原require/分母 | 新链可观察oracle |
|---|---|---|
| Q01 | segment probe passed | 真Auto三维segment/最近hit与独立f32/实际GPU标记、全部part几何吻合 |
| Q02 | segment phase14 | 原14阶段按实际语义逐项映射：保存/重开/更新/停止/暂停/步进/公开输入与像素；现行OS限制的具体项具名pending，不拿CPU部分充14/14 |
| Q03 | segment-trace非空 | 至少原trace范围的逐点hit/node/t/point/normal/源身份，不只日志行数；独立oracle数值核验 |
| Q04 | segment SaveAs导出存在 | 新链真实SaveAs/关开/再Run，资源/脚本/闭包完整且可搬迁，坏件拒绝→修复→再Run |
| Q05 | sweep probe passed | 正负位移/初始overlap/切触/零位移/clearance实际Auto+GPU/独立oracle；不隐式引入move-and-slide |
| Q06 | sweep phase14 | 与Q02同标准逐阶段列出，原输入/Pause/Step/Stop恢复与保存行为不丢 |
| Q07 | changed合法一致 | reach2三变体公开选路/完整新链正确 |
| Q08 | changed source hash不同 | 真作者source/生成world身份变化且几何同一，reach4vs2至少一个原位置hit/t/door/marker行为真不同 |
| Q09 | partial必须失败 | 未完成探针/不完整输出不充pass；stale/错kind13/第33计费10及坏closure具名拒绝，last-good保持 |

OS输入/焦点/14阶段当前政策核实列T-01/D-02；如果暂不能跑，则该具名项pending并报告覆盖边界，不删项/不偷改为全通过，final按既有允许边界裁定，不自动扩AG009旧豁免。runtime等价观测单列，不伪称OS实跑。

### 5.3 原域、包和来源

finite f32/all-mesh世界AABB、最近t/ordinal/法线轴规则、samecallback dirtyworld、immutable snapshot、query attempt/callback失效与错误沿原v3/v4/039。共享32credits（cast8/sweep16/getter1/AABB1）、8状态Node/128row、原源码/VM/资源/time包络全保持；不以换模型/停输入/减少getter或漏标记达到预算。20轮fresh/Stop和资源owner/外部pin释放、新Run重建/无每tick重扫上传。

039 actual delivery/独立final/实际canonical、generator/runner/SDK681/双锁语言源/hash受检后才写新engine-lock与3d variants/node_authoring注册，未知变体/错引擎具名拒绝。旧2d继续其021锁/全部src/generated/closure/回执指纹，root旧锁及其它入口逐字节冻结；允许本Plan修共享工具真实bug但不能跟升这些消费身份。19→20按实际metadata/src/generated核，不按Plan完成数估M2。

一个完整G05包同时含新3d全部三变体/资源许可/闭包/固定工具和旧2d所有原内容/固定021工具闭包；过滤catalog/锁/工具收齐，A→B无生产者checkout/target/cache/网络/其它Demo。B新3d与原2d都真Run/冷再生、原2d冻结指纹不变。旧缺runner仅历史3d边界，不允许豁免仍活的021链；不能再沿旧verify_g05_packages仅指纹3d当完整新3d包通过。包坏源/GLB/锁/缺模块具名拒绝→原字节修复→同入口真Run；逐项记录包与源/引擎实际尺寸。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node3d-queries.md | 3d旧v3/v4直写→普通Node/use/具名资源/动态组/双维诊断/typed查询，原九义务/三变体/混合包/固定消费 | 迁一个入口不增分母，原2d保持 | AC-01..06 |

## 6. 测试设计

全部拟执行。T-03/04建立`python tools/verify_node3d_queries.py --controls --engine <039runner> --generator <039lower> --out <本scope>`，扩`verify_g05_packages.py`的新3d/原2d完整双链门；`python tools/gallery.py validate --all`及实际受影响`tests/test_gallery.py`命名用例。公开launch g05/3d三声明变体，不能用私有Host入口绕过锁。

| case | AC | owner_stage | 入口/区分oracle | 覆盖界限 |
|---|---|---|---|---|
| V-S01 | AC-01/02 | work | 新verifier/独立checks：原scene逐值/GLB全部part、组/world/有效visible/row映射、局部use组件/具名refs及Start/Tick；换圆柱/删GLB一part变异红 | 几何与作者链，不只结构parse |
| V-S02 | AC-02/03 | work | Q01..09逐名，独立f32 segment/sweep slab oracle＋真实VM/GPU；先写target0/旧point重读/写.5后重query、dx正负/零/初始overlap/clearance及二维marker点/3D door像素 | 原v3/v4有限域，不放宽误差或改图 |
| V-S03 | AC-03/04 | work | 27/23原路径实测/共享32边界与33拒绝、stale/错kind13、wrong dim/group/坏几何/非有限具名拒绝；changed4→2真差异/冻结源变异失效 | 原错误/预算和各Node共池，不另开额度 |
| V-S04 | AC-03/05 | work | Q02/06逐阶段证据、Pause/Step/Stop/render-only及20轮fresh/owner释放/新链SaveAs/关开/实际编辑；丢2D层/冻结snapshot/重复Tick实际变异红 | OS输入缺证如实pending，不伪14阶段 |
| V-S05 | AC-05/06 | work | 完整混合G05包A→B、新3d三变体＋原2d三变体冷链/实际Run、坏件拒绝恢复、双向错锁/未知变体拒绝、021源/锁/回执指纹不变 | 原旧runner不可用gap留历史，新两条活链必须真跑 |
| V-S06 | AC-04/06 | work | gallery validate、共享工具受影响命名case、许可/SDK681/新锁/SD核，重数19/22且交付时20/22；其余入口指纹保持 | 全Gallery/全AG里程碑pending，不全套GPU |

work持实现/验证；review同树独立上下文逐AC/原九义务/SD/diff/遗漏延期workaround/告警，绑定提交/r1/工具与输入，finding回work同员复核；merge冻结来源/定向并集后落主。不能把同实现会话重跑写独立final；无授权不建agent/第二树。

## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | g05/3d三变体普通Node/use/局部状态事件/具名资源typed query为唯一活作者源，真实Auto业务无硬编码ID | V-S01 |
| AC-02 | work | 原GLB全部part/父组/所有对象变换/二维marker/三维门保真，动态写后查询与snapshot正确 | V-S01/02 |
| AC-03 | work | 原Q01..09逐名证据与changed真差异/故障反例，OS/历史runner限制不隐瞒 | V-S02..04 |
| AC-04 | work | 原费用/VM/资源数值域与最高路径保持，固定039真实消费/两图681/许可/身份齐 | V-S03/06 |
| AC-05 | work | 新链20轮/保存关开/SaveAs、完整双维G05包A→B冷Run/坏件恢复，活2d021链保持且实跑 | V-S04/05 |
| AC-06 | work | SD候选/操作/实际进度与锁回执完整，其它入口和旧历史指纹保持；净增0 | V-S05/06 |
| AC-07 | review | 同树独立上下文final逐原义务/AC/SD/身份与具名gap，finding闭环pass | T-07 |
| AC-08 | merge | 冻结门/身份核后落主，SD canonical/归档/导航实算20/22，原2d不跟升 | T-08/09 |
| AC-09 | merge | fresh guard清自有树/分支/空组、全输出对账/摘要折Plan/删scope/登记hold | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户另行启动；AG009已交付；不等039 | 核原三变体/九义务/GLB许可/2d冻结全集/owner与OS政策，唯一树/scope登记；只做准备 | AC-01/04/06 | [x] 2026-11-04 四输入SHA逐件=§4（scene 576d2d54/segment 6f335214/sweep 7fd1d07d/changed f1b85e34）；GLB sha=文件名/1528B/MIT（licenses/42c9da67….LICENSE，自绘PLAN-838测试几何，origin 8b12632d）；Q01..Q09逐名核自tools/verify_examples.py::verify_g05(L348-401)；2d冻结指纹11 src .at+README-node2d+acceptance-node2d(5f2e5db5)+3 identity+锁auto-ui-021(6e582575)全录；root锁73e8d724（runner 498ce814 pin本机缺失=AG009 D-03保持冻结）+17锁逐件SHA；gallery validate --all exit0（12逻辑/22入口/6锁/许可一致；19/22基线沿r1预检，T-06重数）；owner=引擎auto-ui（039交付8f577a34落主/归档/canonical 117bb3da核验）/内容本仓；OS phase-14+旧runner不可用=D-02/D-03具名pending，039 spec §6九义务新链映射为消费基面；树D:/autostack/.wt/ag-017/ag-examples（codex/plan-017-dev，base 709715a）+scope plan-artifacts/plan-017/ag-examples/登记.retention/policy.json；039形式输入=spec §1/§2拼写+sight3d场景形（id1..6+组10，3d叶默认tint 0.9/0.3/0.2=原值，标记行后置）+夹具q3-seg（原值逐项同）+039依赖auto-lang 2f558fc9 |
| T-02 | work | T-01；039实际delivery/独立final/Spec/工具硬门 | 冻结新源锁及refs/双维/组语法；原场景完整三变体最大两接线候选先证，失败回引擎owner不减验收 | AC-01..05 | [x] 2026-11-04 039交付核=8f577a34为auto-ui master祖先+归档+canonical 117bb3da锁定树逐字节=合并回执；SDK681 from-snapshot+verify-only PASS（681文件/17包）；ag-017组sibling auto-ui@8f577a34 detached+auto-lang@2f558fc9 detached；node2d-lower e971c24a/18,905,088B+autographics-authoring bedb482e/91,160,064B源构建；引擎冒烟gates7/7+flow8/8绿（3.25s单线程）；接线先证候选1/≤2全过：三变体exit0（api 3/4/3=原v3/v4/v3）、逐值保真PASS（6对象+组translation/scale/yaw/pitch/rgba/visible/parent/resource全同，行映射组10→1/actor 1→2/target 2→3/door 3→4/far 5→5/marker 4→6/point 6→7=identity.json roles零基序数movers0/actor1/target2/door3/far4/marker5/point6）、GLB产品内字节等、changed源sha真异、A→B闭包+GLB冷再生字节等；语义保真对照夹具三处恢复原样：sweep无dt乘数、父组同值写保持（local×3读+place写）、origin重读snapshot门+marker.show(snapshot_ok)；segment point_marker.x用第二查询point（原L25）；far显式scale(0.2,0.8,0.5)（夹具省略=默认1,1,1非原值）；engine-locks/auto-ui-039.json落树（schema/1，scene schema autographics.scene/6，行为api按内容派生3/4记录）；证据plan-artifacts/plan-017/ag-examples/t02-wiring/ |
| T-03 | work | T-02 go | 新作者模块与生成三产品、显式3d variants/新锁/活回执与注册，原2d/其它pin不动 | AC-01/02/04 | [x] 2026-11-04 三产品generated/{segment,sweep,segment-changed}/落树（world/scene/identity/closure2/assets，逐字节=T-02先证）；example.json g05/3d切engine-locks/auto-ui-039.json+三变体声明（默认segment），原3d scene/scripts与root锁逐字节保留；registry LOCK_039常量+Q3D 39名oracle集+g05/3d条目（receipt=acceptance-node3d-queries.json，readme=README-node3d-queries.md），validate_choice接受内容派生api对behavior/3|4（PLAN-039 §4，字符串路径原严格性不变）；项目README-node3d-queries.md（保真/行映射/操作）+example README双链更新；validate当前唯一红=回执未落（T-04），注册表导入/条目/39名集自检过 |
| T-04 | work | T-03 | 新verifier/独立oracle/原Q01..09、GPU标记/几何/预算/负控与20轮 | AC-02..04 | [x] 2026-11-04 tools/verify_node3d_queries.py exit0（--controls五控制组：3变体再生逐字节/变异移动world+scene/缺模块定位拒绝无半写/闭包+GLB A→B/篡改场景绑定）+checks/node3d_queries/gallery_runtime.rs 38 oracle全绿（17.5s单线程，receipt=previews/g05-queries/acceptance-node3d-queries.json，24源绑定）：独立f32 slab/sweep oracle按冻结v3/v4 profile逐条转写（非对称Minkowski=移动件raw box偏移、leave=1.0端点钳、XYZ法线优先、start_overlap原点含入判23/23费用钉、stale槽、changed reach4vs2背走真差（-90/门开 vs -105/门闭）、错kind=behavior/4下runtime 13、33计费sticky 10、坏closure拒→恢复→绿、SaveAs导出真Run、20轮fresh、双面GPU（3D GLB+2D标记类/位置、changed 15px位移））；行映射=identity roles逐项断言；保真修正91ab300=原v3脚本目标写轴0（x 0→0.5），初版沿039夹具误写z=0.5，已恢复原轴并再生产品+oracle后写模型改x+0.5+changed单tick真差（reach4 hit -90/门开 vs reach2 miss -105/门闭）+GPU期望全oracle驱动；registry Q3D对齐38名；gallery validate --all PASS 12/22 |
| T-05 | work | T-04 | SaveAs/保存关开/编辑恢复、完整G05双维包A→B冷Run/冷再生/坏件与错锁拒绝恢复 | AC-03/05/06 | [x] 2026-11-04 verify_g05_packages exit0（32 PASS）：双链混合包manifest（两锁/两回执/两oracle/双src/双generated/两README）+A/B validate绿+legacy 3d与全2d链指纹=repo逐字节+6次新3d真launch（3变体×A/B，钉定039 runner，report绑定）+双链闭包+GLB冷再生逐字节（2d跨版本字节稳定=039 generator降层冻结2d产品）+9坏件拒→精确修复（2d/3d src/world/closure/GLB/两锁）+双向错锁拒绝（039 runner于冻结021锁/越pin引擎于039锁）+未知变体双拒+2d活链=自身oracle电池重跑绿（唯example.json具名漂移=PLAN-011/013兄弟演进规则）；具名限制=精确021 launcher随009树清理移除（launcher级2d launch以oracle电池替代，锁保持冻结）；共享工具扩展=gallery.py打包携带checks/node3d_queries+launcher按变体scene doc派生v3/v4 cli api（PLAN-039内容派生行为/3|4骑冻结v3/v4 runtime）；runner重钉6e3a0c60（driver树测试重链扰动T-02构建，同源同命令仅重链身份）+回执重盖+validate绿；SaveAs/保存关开/编辑恢复=oracle Q04导出真Run+Q09坏件拒恢复+20轮fresh+mutation控制（T-04证据复用，相关代码/依赖未变） |
| T-06 | work | T-05 | 受影响共享工具验证、SD候选/操作/锁/源与剩余gap，迁移计数实际清单 | AC-04/06 | [x] 2026-11-04 tests/test_node3d_queries.py 15 OK（注册表pin含内容派生api对/锁身份/真树variants校验/零基role映射/嵌入保真漂移对账/closure=src/per-sub源集/回执严格性×6/篡改绑定）；test_node_queries 15 OK（declared_sources改per-sub绑定=PLAN-011兄弟规则）；test_node_authoring OK；test_gallery 88测3f+12e=pristine master基线同签名（预存在非本计划面）；SD候选docs/specs/auto-graphics/gallery-node3d-queries.md落worktree（范围/变体/行映射/九义务映射/准入身份/混合包合同/两具名launcher gap/provenance）；迁移计数实际metadata重算=20/22（legacy余g04/2d,g04/3d）；verify_node3d_queries --check-only幂等绿；净增入口0 |
| T-07 | review | T-06 | 同树独立final，finding返work/同员受影响复核 | AC-07 | [x] 2026-11-04 独立fresh-context评审（Agent机制独立上下文，无实现会话记忆，580万token/78调用/约106min）pass：自跑电池exit0（5控制+38/0+check-only回执匹配）+包门exit0（32 PASS）+validate双树PASS+三套件绿+test_gallery失败名集md5双树一致=预存在+逐值对真legacy scene核验+x轴修正真实性独立证明+oracle按冻结profile逐条比对=忠实转写+期望自scene+GLB派生非硬编码+具名gap判诚实；5发现全低/信息（R-1 SD点值→T-09刷新/R-2注释残片保持/R-3预存在/R-4 oracle中心vs origin理论差异不可观察/R-5回执点值）；无ledger/specs.json写/无symlink/无scope外文件 |
| T-08 | merge | T-07 pass | 冻结定向门/实际消费身份核，落master | AC-08 | [x] 2026-11-04 wt-guard clean；rebase=up to date（master未动）；ff-only落master（无merge commit）：c7e894d（SD点值刷新=review R-1建议的docs-only descendant，恰2行delta核验）+273b070（closeout repair=三GLB force-add+ignore例外，字节=验收绑定已核哈希，g02/g09先例同类）；消费身份=锁039 pin 6e3a0c60/launcher按变体scene doc派生v3|v4；master烟测validate PASS+真launch frames=30 error=null runner 6e3a0c60 |
| T-09 | merge | T-08 | SD canonical/归档/导航20/22实算与其它pin保持 | AC-08 | [x] 2026-11-04 canonical=docs/specs/auto-graphics/gallery-node3d-queries.md落主（sha256 26ca1fc88ed1d822b3a0ea6097f9b7ad602acd129a8194197bf1aa4e84ea85bf @c7e894d，R-1点值刷新后）；导航=应用自动派生（无手写索引/无specs.json写）；计数20/22实算在案；其它pin冻结核验=review frozen-set diff空（021/旧3d/root锁/历史回执逐字节） |
| T-10 | merge | T-09 | fresh guard/所有输出路径对账及scope清理/具名hold登记 | AC-09 | [x] 2026-11-04 fresh wt-guard clean→删树（ag-examples工作树+codex/plan-017-dev+auto-ui/auto-lang detached sibling+空组目录）；输出对账=全部证据折本Plan后plan-artifacts/plan-017 scope整删（delete-at-merge裁定）；registry刷新+具名hold登记（见§9 merge收据）；构建中间物随树亡不回收 |

## 9. 复审记录

2026-11-03 / stage: new / plan_id: ag-examples/PLAN-017 / plan_revision: 1 / outcome: pass（可审阅合同，用户启动后T-01可准备），blocked（T-02完整新链待UI039实际交付与独立证据） / next: work T-01，T-02先核依赖门。0/10。新39/17端口/工具/源码/包均未实现；本轮只合同/设计/导航，无建树/材料scope/素材复制/探针/canonical Spec/构建/GPU/OS自动化/agent。

2026-11-03本批规划预检（非实施/独立final）：三合同均0..10节、drafting/r1/0-10、10T/9AC/6V-S/1SD，work6/review1/merge3，10任务均未勾；依赖DAG无环，UI039不等035、AG016完整接线等035/相关来源证据、AG017完整迁移等039，各准备阶段独立。两仓独占取号后活动/archived/archive本地号唯一，UI next040（036..038他路线保留）、AG next018；271个所涉管理文档本地链接可解析（历史attachments不作新证据）。原G05九require/三变体及真实场景脚本已逐项承接；原G3八项/原关卡/声bank span/完整预算保留。按实际metadata的声明变体/generated文件和Node作者源交叉计数19/22，剩G04两维/G05三维；仅通用node_authoring注册表计16，另G11/2d与G12双入口属各自旧新作者接线，不漏计。`python tools/gallery.py validate --all`退出0：12逻辑项/22入口、许可一致。UI035最新主checkout收据e6ca119f/权威树65f5ce47为3任务完成、T-04实质进行中，未接管；034/015同实现会话复核限制如实记录，不冒称独立pass。未创建本批树/源码/素材/探针/提案canonical Spec/材料scope，无构建/GPU/OS自动化/agent。以上只证明规划结构与现有目录一致，未来CLI/先证/oracle均未执行。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | ~~039实际profile/CLI/typed引用/组/有限双出口及费用身份未交付~~ **已关闭2026-11-04** | T-02已锁真实交付：039 8f577a34落主/归档/canonical 117bb3da核验，engine-locks/auto-ui-039.json冻结profile/CLI/typed引用/双出口/费用身份（spec §1..4），未用tip/未用旧v3直注 |
| D-02 | 原14阶段OS输入准入与旧runner不可达 | T-01逐项核政策，T-04/05列实际覆盖/具名未证；AG009历史gap不自行豁免新必需证据 |
| D-03 | 共享包工具支持混合021/039版本 | T-01核现有实现，T-05收齐双工具/源闭包并真实运行，两内容owner短窗协调 |

开工材料唯一`D:/autostack/plan-artifacts/plan-017/ag-examples/`，登记owner/用途/在途；临时日志/探针/包/外部消费者/外置target统一此scope。同号他仓scope不动，merge必要摘要折Plan后全部输出对账/删自有scope和构建物，仅具名未解决问题持有（owner/理由/关闭条件）。禁止attachments/第二暂存区/worktree链接，清树先fresh `bash D:/autostack/wt-guard.sh <路径>`；不覆盖其他WIP。

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-017 | plan_revision: r1 | outcome: executing（T-01/T-02完成2/10；T-03 go） | worktree: D:/autostack/.wt/ag-017/ag-examples | branch: codex/plan-017-dev | base_commit: 709715a | code_commit: c66955c（src三变体+resources+engine-locks/auto-ui-039.json；原3d输入/2d集/root锁零改动） | dependency_revisions: auto-ui@8f577a34 detached + auto-lang@2f558fc9 detached（ag-017组；SDK681 from-snapshot+verify-only PASS 681/17；node2d-lower e971c24a+authoring bedb482e源构建；gates7/7+flow8/8冒烟绿3.25s） | task_ids: T-01,T-02 | evidence: T-01四输入SHA=§4/GLB=MIT许可在位/Q01..Q09核自verify_g05 L348-401/2d冻结指纹+17锁全录/gallery validate绿12逻辑22入口/scope登记.retention；T-02接线先证候选1/≤2过：三变体exit0（api 3/4/3=原v3/v4/v3）逐值保真PASS（行映射组10→1/actor1→2/target2→3/door3→4/far5→5/marker4→6/point6→7，零基roles=movers0/actor1/target2/door3/far4/marker5/point6）GLB字节等/changed sha异/A→B冷再生字节等；语义保真=sweep无dt+父组同值写+origin重读门+marker.show(snapshot_ok)+point_marker.x用第二查询+far显式scale；D-01已关闭 | blockers: 无work面blocker；剩余=T-03产品/variants/注册，T-04全电池，T-05包/SaveAs，T-06 SD+计数 | next_responsible_role: work（T-03）

2026-11-04 / stage: goal | plan_id: PLAN-017 | plan_revision: r1 | round: 1 | from: drafting | to: executing | status: executing | outcome: pass（work阶段：T-01/T-02完成2/10；039硬门已过并锁auto-ui-039.json；完整接线先证候选1全过，原值/原语义逐项保真） | worktree: D:/autostack/.wt/ag-017/ag-examples | commit: c66955c（codex/plan-017-dev） | next: work（T-03：三产品落generated+example.json 3d variants+registry注册+活回执）

2026-11-04 / stage: work | plan_id: ag-examples/PLAN-017 | plan_revision: r1 | outcome: pass（execution_done：T-01..T-06完成6/10，work面全绿） | worktree: D:/autostack/.wt/ag-017/ag-examples | branch: codex/plan-017-dev | base_commit: 709715a | code_commit: b6f190e（T-06）←ccbf271（T-05包门）←91ab300（T-04保真修正）←0b826af（T-04电池）←6bcf087（T-03产品/注册）←c66955c（T-01/T-02锁+先证） | dependency_revisions: auto-ui@8f577a34 detached + auto-lang@2f558fc9 detached（ag-017组，SDK681 from-snapshot PASS；generator e971c24a/18,905,088B；runner 6e3a0c60/91,160,064B重钉，重链说明在锁内） | task_ids: T-01..T-06 | evidence: 38 oracle电池+5控制组exit0×2修订（receipt=previews/g05-queries/acceptance-node3d-queries.json，24源绑定，check-only幂等绿）；保真修正91ab300（原v3目标写轴0恢复）；verify_g05_packages exit0/32 PASS（双链包A→B/6真launch/双冷再生/9坏件/双向错锁/2d活链oracle电池+PLAN-011/013具名漂移）；三test套件绿（test_gallery=基线同签名预存在）；SD候选落worktree；计数20/22实算 | work-owned AC: AC-01✓（src唯一活源/无硬编码ID）AC-02✓（逐值保真+行映射双向断言+保真修正）AC-03✓（Q01..Q10逐名+具名gap）AC-04✓（23/23费用钉/VM包络/681/许可/身份）AC-05✓（20轮/导出恢复/双链包A→B/活2d链oracle电池）AC-06✓（SD候选/锁回执完整/其它pin冻结/净增0） | open findings: 无契约内未闭环finding | named gaps（非阻断，SD+包门具名）: D-02 OS探针phase pending（政策沿009）；D-03旧runner本机缺失；exact 021 launcher随009树清理移除 | regression gate: 批量全回归未在本阶段运行（owner=review/merge沿工作流；016交付后批回归due已由regress持有） | next_responsible_role: review（T-07同树独立final，绑定r1/code b6f190e+锁039/runner 6e3a0c60/generator e971c24a/SDK681快照/SD候选）

2026-11-04 / stage: goal | plan_id: PLAN-017 | plan_revision: r1 | round: 2 | from: executing | to: execution_done | status: execution_done | outcome: pass（work阶段完成6/10：039链锁定+完整迁移+38 oracle+双链包门全绿；T-07 review为下一阶段） | worktree: D:/autostack/.wt/ag-017/ag-examples | commit: b6f190e（codex/plan-017-dev） | next: review（T-07同树独立final）

2026-11-04 / stage: review | review_scope: final | reviewer_identity/limitations: 独立fresh-context评审者（目标会话经Agent机制分派的独立上下文 agent_1e84b256，无实现会话共享记忆；裁决全部自主重跑/重读工件重建，不采信执行者摘要；580万token/78工具调用/约106分钟） | plan_id: ag-examples/PLAN-017 | plan_revision: r1 | outcome: pass（reviewed） | worktree_path: D:/autostack/.wt/ag-017/ag-examples | branch: codex/plan-017-dev | reviewed_commit: b6f190e57dcd553a293631f43a460e1a43ee129a（树完全清洁，复核两次） | base_commit: 709715a | dependency_revisions: auto-ui@8f577a34 detached + auto-lang@2f558fc9 detached（=锁）；generator e971c24a/runner 6e3a0c60实测=锁pin；canonical 117bb3da核验；SDK frozen恰681文件 | spec_inputs: SD候选docs/specs/auto-graphics/gallery-node3d-queries.md（worktree冻结副本，逐事实对树核验：行映射/计数/oracle名/哈希/具名gap全符）；不冲突2d兄弟spec、不越PLAN-039 spec能力声明 | acceptance_results: AC-01 pass（src全读：具名refs/typed查询，作者码零数字行ID）；AC-02 pass（对真legacy scene逐值核验+行映射；x轴修正真实性独立证明=夹具写z而原v3写轴0，91ab300恢复 intentional有档；sweep语义逐行=原script）；AC-03 pass（自跑电池exit0：5控制+38/0，新回执与已提交仅3行墙钟/PID点值差，无契约断言差）；AC-04 pass（23/23×120精确、33计费sticky10、VM守护、registry=锁=实测二进制）；AC-05 pass（自跑包门exit0/32 PASS：6真launch+双向错锁+2d活链oracle电池绿+具名漂移唯example.json）；AC-06 pass（SD逐事实符、validate双树PASS、计数20/22实算、净增0）；AC-07 pass（本评审：独立上下文、首次final、0修复循环）；AC-08/09正确保持merge未勾 | pending_closeout_gates: T-08落主（冻结定向门/消费身份核）、T-09 canonical/归档/导航（R-1两处SD点值刷新建议在此执行）、T-10 fresh guard/对账/清scope | findings: R-1（低/信息）SD两处run点值与收据不符（SD已标注随run记录非合同断言，合同界<8000us/<100000步全run满足；建议T-09刷新，不阻断）；R-2（低/信息）segment-changed.at L8悬挂注释残片（cosmetic，修则触发整链身份失效不值，保持记录）；R-3（低/信息/预存在）validate锁计数显示6/18=master同输出；R-4（低/信息）sweep oracle零向y/z含入用mover中心vs冻结v4用origin，实验室位形不可观察且停位交叉核验独立兜底；R-5（信息）回执嵌墙钟/PID点值故跨run字节等不可恒，持久身份由check-only强制且绿；预存在=test_gallery 3f+12e失败名集md5双树一致（4020b7ed，g10/g09/g11路由面，本diff未触）；无ledger/specs.json写/无attachments/无symlink/无scope外文件 | evidence: 评审自跑命令13组全exit0（详单在其报告(e)节）；工件t07-review/{verify-run.log,verify/receipt.json,packages-run.log,packages/} | next: merge（T-08，绑定reviewed r1/b6f190e）

2026-11-04 / stage: goal | plan_id: PLAN-017 | plan_revision: r1 | round: 3 | from: execution_done | to: reviewed | status: reviewed | outcome: pass（review阶段：独立final pass，AC-01..07全过，5发现全低/信息性，AC-08/09留给merge） | worktree: D:/autostack/.wt/ag-017/ag-examples | commit: b6f190e（codex/plan-017-dev） | next: merge（T-08..T-10）

2026-11-04 / stage: merge | plan_id: ag-examples/PLAN-017:r1 | outcome: pass | delivery_commit: 273b070（master tip，ff-only线性；c7e894d=SD点值刷新docs-only descendant经恰delta核验，273b070=closeout repair三GLB force-add+ignore例外，字节=24源验收绑定已核哈希、g02/g09先例同类；rebase up-to-date无range-diff需要） | canonical: docs/specs/auto-graphics/gallery-node3d-queries.md @sha256 26ca1fc88ed1d822b3a0ea6097f9b7ad602acd129a8194197bf1aa4e84ea85bf（landed核验，status: candidate沿仓库既定约定；spec.json/派生索引零写入） | archive_path: docs/plans/archived/017-autographics-gallery-node3d-queries.md（status: archived，git mv+docs提交入默认分支） | cleanup: fresh wt-guard clean→ag-examples工作树/codex/plan-017-dev/auto-ui+auto-lang detached siblings/空组目录删→plan-artifacts/plan-017 scope删（证据已折入本Plan）→registry刷新 | 部署观察（explicit stale-artifact item）：本Plan交付面=gallery内容/共享工具/spec文档（examples+tools+checks+tests+docs），无生产release二进制/web bundle消费方；batch regression due check：见.last-batch-regression.json状态（016交付后due已递regress，本Plan落地后再核） | completion_kind: delivered | holds: ①D-02 OS探针phase-14准入（owner=auto-ui/OS政策，沿009具名pending，本Plan未扩豁免）②D-03 旧runner 498ce814本机缺失（owner=AG009历史gap持有者，不结清）③exact 021 launcher fefbd349随009树清理移除（owner=009 merge清理的既成事实，2d活证据走oracle电池）④R-2 segment-changed.at L8注释残片（cosmetic，owner=本Plan记录，修复需整链身份失效不值得，保持） | 10/10 tasks, 9 AC pass（AC-08/09本轮闭合）, 批回归due移交regress

2026-11-04 / stage: goal | plan_id: PLAN-017 | plan_revision: r1 | round: 4 | from: reviewed | to: archived | status: archived | outcome: pass（merge阶段：交付273b070落master ff-only、SD canonical 26ca1fc8 landed核验、归档9fbf14f、清理全绿=树/分支/双sibling/组目录/scope 30,335文件15.6GB删/registry刷新4具名hold；master validate PASS+真launch烟测绿；批回归due已移交regress） | worktree: （已删）D:/autostack/.wt/ag-017/ag-examples | commit: 9fbf14f（master tip） | spec: docs/specs/auto-graphics/gallery-node3d-queries.md @26ca1fc8 | archive: docs/plans/archived/017-autographics-gallery-node3d-queries.md | pending gates: 批量全回归（due，owner=regress主checkout单实例） | 完成审计：目标"完成计划017"全部交付物逐项对盘核验（10/10任务、9 AC、SD/归档/清理/烟测/线性历史）
