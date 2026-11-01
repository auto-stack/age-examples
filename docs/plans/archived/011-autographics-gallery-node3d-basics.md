---
plan_id: PLAN-011
status: archived
feature_name: AutoGraphics Gallery G02与G03三维内容Node作者迁移
author: [Codex]
created_at: 2026-11-01
updated_at: 2026-11-01
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [auto-ui/PLAN-024, auto-ui/PLAN-027, ag-examples/PLAN-008]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/gallery-node3d-basics.md]
touched_goals: [GOAL-008]
affects: [g02-main, g03-3d, gallery-launch, gallery-validation, gallery-package]
---

# PLAN-011：G02/G03三维内容迁入Node作者形式

## 0. 变更摘要

仅迁移g02/main、g03/3d两个既有入口，活源改为普通use、node/view-3d、具名GLB/内置模型资源和显式group组件；静态场景不强迫model/on/Tick/用户VM。保原资源/几何/材质/层级/变体/十一项原检查、来源验证和完整G02/G03单项离线包，净增0。

drafting r1、0/10；用户仅授权规划、暂不实施，不建树/源码/探针/资产，不构建/跑GPU/创建agent。见[分仓设计](../../../auto-ui/docs/design/autographics/node3d-runtime-and-gallery-migration.md)。G02可固定024先证，G03与本计划整体实施/交付硬等027内置模型能力实际交付，不能拿圆柱替原Player/Mob。

## 1. 目标

1. 可读的模块/组件/具名资源引用生成原场景，作者不手写资源/父子数字ID；声明结构与运行Document分开，纯场景不虚构游戏逻辑。
2. G02原1528B双部件GLB/红绿像素与MIT不变；G03原Player/Mob几何/材质与层级不变，保main/v-parent/v-hidden。
3. 原四+一+六共十一检查义务逐项保持，并补圆柱替换必拒的几何保真反例。所有观察走新活源生成/真实公开消费链。
4. 两项完整离线包跨位置真Run/保存重开/仅闭包冷再生/坏件恢复；G03/2d继续固定019，未迁入口/旧锁不跟升。

非目标：引擎/SDK/auto-ui实现修改、3D角色/相机/触发/查询/动画/纹理、重新制资产、改变场景几何/材质/输入/预算、反向同步源码/编辑器教程、ACE/AOT/ECS/跨端、完整M2或全Gallery认证。010不构成功能前置，不能接管其在途树。

## 2. 架构方案

普通Auto作者模块/组件/资源symbol→固定交付generator与typed资源→scene/identity/closure（静态behavior=null）→Gallery按子入口锁/prepare/validate/launch/package→真实Host/GPU。024支持静态平色外部GLB与层级，027补原内置模型的声明透传；两者是引擎所有权，本仓只能消费已交付契约。

G02可用024显式兼容模式或交付027中024冻结兼容能力，T-02冻结每入口实际版本，不追开发tip。G03/3d必须027，G03/2d保019原锁/源码/回执，整项包按子入口分发固定工具/闭包。不能以新工具随便接受旧exact锁，或旧场景GPU截图冒充新链。

拟唯一实施/同树顺序复审树D:/autostack/.wt/ag-011/ag-examples，codex/plan-011-dev，当前未创建。引擎/语言/SDK仅固定只读消费树，不做补丁；target/report/consumer独占。010共享registry/gallery.py/packager按实际owner短窗顺序接线，GPU/窗口重型门同机单实例。

## 3. 技术栈

已核examples/g02-glb/{example.json,g02-main/scene.agscene,assets}、examples/g03-hierarchy/{example.json,g03-2d/,g03-3d/scene.agscene,g03-3d/variants/}、tools/{gallery,gallery_node_authoring,verify_examples,verify_packages}.py及现有tests/test_node_authoring.py、test_gallery.py。

拟新增两项目src/资源/组件/三维根、generated/<variant>/、固定引擎锁/新acceptance、tools/verify_node3d_basics.py、tests/test_node3d_basics.py及必要checks/node3d_basics/gallery_runtime.rs（新路径，T-02依实际公共端口冻结）。不创建另一编译器、GLB decoder或Rust场景业务。永久作者/回归材料归项目；临时探针/截图/包只在计划scope。

## 4. 需求分析与背景调查

用户2026-11-01授权分仓规划G02/G03三维迁移和auto-ui角色/相机Node接线，保原预算和验收、同步导航，暂不实施。本轮仅本仓Plan/号源/导航；不改010合同/实现，不联系agent/chat。

观测基线ag-examples4784d0c：008交付8a01a34，009交付062081d，006交付e574b58，均归档/独立review/实际合入/清理；010 executing、2/10，ag-010唯一树在途。目录实际12逻辑项/22入口，原21已迁8个+新增HUD=9/22，剩13。UI024交付64166db，Spec SHA9451cf0f3c6a82505caa771b54728f1a6fb06a2ff74343052dd164dd2aee155a；027是本轮新草案，没有实际交付SHA。

权威：[Gallery二维消费](../specs/auto-graphics/gallery-node2d-basics.md)、[UI024](../../../auto-ui/docs/specs/auto-graphics/node3d-foundation.md)、[UI027合同](../../../auto-ui/docs/plans/027-autographics-node3d-character-and-runtime-camera.md)、旧[场景资源](../../../auto-lang/docs/specs/auto-graphics/scene-assets.md)、[层级](../../../auto-lang/docs/specs/auto-graphics/scene-hierarchy.md)。最终引用以现有文件核对，不拿状态/勾选单独证明交付。

原SHA256：tools/verify_examples.py=00b298188027cc54c564aa508fa1dc1ba2f38505e37696b1300a049f058a2add；G02scene=e118a0c935f259aa08b27a0286c0697a6d7b74334ad8c8ace929a7c34276494b；G03/3d scene=b20e9723fc4a94a77a803ff3793ba6f1de0e214a4bedd2e7711c78948bded185；G02 GLB=42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671、1528B/MIT，原许可位于licenses/同SHA.LICENSE。

关键前置修正：原G03是Kind::Player/Mob，不是024夹具的圆柱。原内置GLB含doubleSided/roughness0.5，超出024 plainGLB域；不能改文件/放宽decoder或仅比层级坐标宣称保真。027新增静态原内置模型透传才满足本合同，G03及整体交付必须等实际交付。此修正服务“原几何/验收保持”，不在本仓补引擎或更改验收。

## 5. 详细设计

### 5.1 进入与有界先证

T-01开工前核024/027 actual delivery/Spec/独立final/冻结/清理及source-build真实工具、SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467/681内容锁/依赖锁/工具链。历史对象缺失仅用受检固定副本，不换SDK。核010实际owner和共享文件写面；不得把它的旧drafting叙述当无人开工。

允许另获启动后、027未交付时仅对G02做T-01资料/固定024可行性准备；不据此进入完整T-03..06或提前标T-01全完。T-02最多两种已交付引擎接法，G02主入口和G03三变体都必须走作者源→生成→prepare→公开Run/inspect/GPU→包冷再生，冻结准确CLI/profile/typed资源/映射/费用/十一项oracle与模型几何保真。缺能力带反例回引擎规划，禁止内容侧绕过。

### 5.2 作者组织、原件和变体

G02普通use导入具名Model3D资源与组件，原GLB字节/部件/颜色/transform/遮挡/MIT固定，资源symbol由编译器映射，不手填SHA作业务ID。保原asset-manifest/许可/资源identity，必要路径定位变化须明示，原旧场景/收据由Git与清楚历史定位保留。

G03普通组件组织两个显式group（旧20→21）和两个具名原内置模型叶子（旧1 Player、旧2 Mob）。旧root group20 position(.5,0,0)、child21(.5,1,0)、Player local(0,0,0)、Mob local(.8,0,0)，两叶scale(1,1,1)，原yaw/pitch/材质/光照/视图保持；deep world=(1.8,1,0)。父x+2变体deep.x=3.8，hidden祖先变体deep invisible。Node组合不自动成为group，主/父移/隐藏由普通模块或参数共享声明，不拷三套业务模型。

具名内置视觉引用只透传原Kind与原模型/材质。原player.glb SHA05d8588e8032a674e309ccb4d04578fb578b8da1629096b1036f628593801942/52392B，mob.glb SHA8a82adb5bfba8c22f9c1a0d692e4d25c2f9055cb7e6f6acd6f61ac169079818c/63828B。它们来自固定引擎原资产/许可闭包，不是新普通GLB资产；不复制重编码、更换模型/材质或给静态叶强加角色/相机。空场景行为不暗设用户VM/Tick，基本静态入口可以纯view；组件有状态能力仍属于引擎通用契约。

G03/2d src/generated/变体/固定019/历史回执逐字保持；新registry/metadata仅接g03/3d。整个G03包必须保2d并真实按其旧固定新作者链启动/验证；不得只打3d包却称完整G03。

### 5.3 十一项原验收逐项映射

| 义务 | 原函数/断言族 | 新链关闭条件 |
|---|---|---|
| O01 | verify_g02 bounded Run | 新源生成入口实际Run pass |
| O02 | verify_g02 red pixels | 原800宽capture每x/y步长2采样，rr>150且rr>gg+60且rr>bb+60，count>20 |
| O03 | verify_g02 green pixels | 同采样，gg>150且gg>rr+60且gg>bb+60，count>20 |
| O04 | verify_g02 document equality | inspect Document==Run后Document，真实Stop恢复 |
| O05 | tamper_negative GLB | 原GLB单字节变异→实际inspect非零/具名拒绝；精确恢复后再次Run |
| O06 | verify_g03 deep world | base deep world x/y=(1.8,1)误差1e-3，补z=0与模型身份几何验证 |
| O07 | verify_g03 parent translate | v-parent deep.x=3.8，其他原相对关系保持 |
| O08 | verify_g03 ancestor hidden | v-hidden deep visible=false，隐藏祖先语义真实生效 |
| O09 | verify_g03 bounded runs | base与hidden都实际Run通过 |
| O10 | verify_g03 different capture | base/hidden真实新capture字节不同，不复用旧图 |
| O11 | verify_g03 document equality | 原base inspect==Run后Document/Stop恢复，无写回作者源 |

全部消费新源/实际入口，不能把十一项折成两个banner。新增几何/材质/资源/来源/恢复反例另列，不抵扣旧义务；换圆柱虽可能过O06..11也必须被新增oracle拒绝。独立几何预期来自固定旧资产解析/原渲染观察，不调用被测新kind映射代码自证。

### 5.4 原额、来源闭包、完整单包

保024原plainGLB域/三维层级f32/ancestor visibility。静态behavior=null不计空间32池，不能宣称“所有查询免费”；如实际选择有状态v1则保其无空间池规则，禁止偷偷切角色profile。沿128场景对象+group/8有状态Node/512潜在mesh、GLB raw8MiB/JSON1MiB/128nodes/16primitives、65536vertices/primitive/262144vertices与786432indices/asset、8资源32MiB raw/CPU-GPU各64MiB、8文件32MiB与原VM/CPU/8ms目标，不因多模块各给一份预算。

新锁按子入口绑定真实已交付source/SDK681/依赖锁/toolchain/构建参数/generator/runner实际hash、模块/资源许可闭包与收据oracle集合；旧exact模式继续严格。固定源重建与原认证exe区别记录，不用任意JSON/当前tip/仅字面SHA作为来源证明，不持有旧exe当永久产品门。

两个独立单项ZIP：G02完整入口/原GLB/许可/声明/生成物/闭包；G03完整2d+3d及所有变体/两固定源锁/工具/新与必要旧回执。过滤catalog与manifest不能循环绑定包自身/receipt；沿006已交付LF与checkout-stable打包规则，不倒退为mtime敏感ZIP。A→B无生产者源/target/网络，实际各入口各变体公开launch/inspect/Run/GPU，SaveAs关开新Run、仅src/resource闭包冷再生逐字相等，helper/GLB/license/lock/record坏件具名拒绝→还原→同入口再Run；G03/2d按原受影响观察复验。缺固定工具或必需旧路径真实证据保持gap，不静默降成fingerprint-only。

### 规范增量

| delta_id | add/modify/retire | docs/specs/... target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/auto-graphics/gallery-node3d-basics.md | G02/G03-3d旧JSON活源→普通Node/use/symbol、纯静态新固定来源链与十一旧义务/模型几何/完整包；2d固定019不变 | 明确迁移内容和引擎能力边界，不把生成产物当作者源 | AC-01..06/08 |

## 6. 测试设计

新工具/夹具/命令扩展均待T-03..06建立执行。未指定实现/内部/最终review人选；未来开工核owner，独立final在同权威树不同上下文顺序完成，internal pass不代final；本次不创建agent。

| ID/AC/owner_stage | 不变量/合法与非法输入 | 实际入口、区分oracle和覆盖边界 |
|---|---|---|
| V-S01 / AC-01/02 / work | 两静态入口/普通use/三个G03变体合法，缺module/cycle/错资源kind非法 | 固定node2d-lower→scene/identity/closure/真实prepare，声明无ID，behavior=null且无假角色；非法无半写。source-only再生逐字相等 |
| V-S02 / AC-02/03 / work | O01..11，parent/hidden相同原资产，伪旧capture非法 | 新verify_node3d_basics→真实公开Host/GPU/inspect；独立坐标/原像素阈值/文档前后值，新capture与对应变体绑定 |
| V-S03 / AC-02/03 / work | 原Player/Mob与原GLB合法，替圆柱/改材质/重编码/损坏GLB非法 | 原资产SHA/模型几何/材质独立指纹＋实际GPU/geometry对照；替圆柱必须真实失败，不能只比kind名称 |
| V-S04 / AC-04/05 / work | 锁/SDK/模块/许可/实际工具来源齐；错profile/旧runner/缺license/partial receipt非法 | gallery validate/prepare/launch＋新test_node3d_basics，真实闭包与工具绑定、拒绝→恢复Run。旧exact与G03/2d固定019逐字保留 |
| V-S05 / AC-04/06 / work | G02/G03两个完整包，A→B/各入口变体/SaveAs/冷再生，坏helper/资源/锁/记录 | verify_packages新增三维路由（T-04）＋固定新验收；B不用生产者目录/target/网络，manifest全闭、真Run和恢复，不只hash检查 |
| V-S06 / AC-03/05/06 / work | 原资源/静态预算与20轮Run/Stop/关开/最后owner；旧2d/其他项受影响兼容 | 新checker实际Host计数/资源账/文档与工具定向回归；无额外用户VM/预算、无泄漏。只覆盖两迁移入口与G03包，不是全AG/OS硬件准入 |

现有命令：`python tools/gallery.py validate --all`；`python tools/verify_examples.py --engine <fixed-runner> --only g02`（原oracle定位，新路由T-04按真实端口扩展）。新命令提案：`python tools/verify_node3d_basics.py --controls`、`python -m unittest discover -s tests -p test_node3d_basics.py`、`python tools/verify_packages.py --only g02`及`--only g03`追加各固定工具参数；目前后三维路由/新checker不存在，T-02/04冻结准确CLI/输出并实现，不能把提案命令写成已通过证据。

按原AG affected-case政策，T-02核共享修改后补受影响test_gallery/test_node_authoring/包用例；不为merge跑全AG/G04 OS教程，不静默自动键鼠/焦点。冻结提交/输入做定向并集或有据复用；计真实执行/条件排除/未执行及准备/冷编译/运行/清理耗时，原样本/分母不减。

## 7. 验收标准

| AC | owner_stage | 可观察关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | G02/main、G03/3d活源为use/Node/view-3d/具名资源/组件，声明无ID/手写JSON，静态不强制VM/角色 | V-S01 |
| AC-02 | work | 原GLB/许可/内置模型几何材质/层级/三变体保真，真实新链通过十一旧义务及圆柱替换必拒 | V-S02/03 |
| AC-03 | work | 完整新源运行/GPU/资源/生命周期在原包络内，全部新负控真拒绝且恢复再可用，不减样本或阈值 | V-S02/03/06 |
| AC-04 | work | 公开launch/validate与按子入口固定新source-build，真实工具/SDK/闭包/收据互绑、错源拒绝 | V-S04/05 |
| AC-05 | work | G03/2d源/锁/回执及其他入口保持，G03完整包实际保2d+3d；旧exact不放宽，无内容侧引擎补丁 | V-S04/06 |
| AC-06 | work | G02/G03两个完整离线包A→B/所有入口变体/SaveAs/冷再生/坏件拒绝→恢复再Run，SD-01候选移交 | V-S05/06 |
| AC-07 | review | 同树独立final逐AC/实际diff/SD/警告/遗漏延期workaround审查，finding回work复核pass，绑定revision | T-07 |
| AC-08 | merge | 冻结定向门/来源核后实际合主，SD-01 canonical核字节/来源、归档/导航按实际入口计数，净增0 | T-08/09 |
| AC-09 | merge | fresh guard清自有树/分支/空组，全实际输出对账/摘要折Plan/删scope构建物、具名hold登记 | T-10 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 写面/可验证结果 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户启动；024/027实际交付；008已交付 | 核来源/SDK/owner/唯一树及scope登记，允许的G02提前准备不冒充整体门完成 | AC-01/04/05 | [x] 2026-11-02 /goal授权整链（work/review/merge）。D-01消解实测：027已交付f3dea0d（master ff线性，10/10归档，canonical spec sha256=95a86660dfa15a09…逐字复算），engine crates f3dea0d==master 867819b（diff空，仅docs超前）；024 64166db/spec 9451cf0f逐字；008/010 archived，主检出clean（2fcbaa7仅010回执docs）。组树建立：.wt/ag-011/{ag-examples@codex/plan-011-dev(base 2fcbaa7)、auto-ui@f3dea0d、auto-lang@367258e7a（T-01行b1a4871aa经实测--locked失败后改用027最终work回执pin）、auto-web@ec9c4ba}；SDK .sdk-source 681文件/17包 --from-snapshot prepare+verify PASS；source-build：node2d-lower sha256=9de516dcc288f9aa98ae746890a9635dd25f71775a82c8d71b8a1654dde99431、autographics-authoring sha256=3e57049f70bf66903a648fe515f5238cf11421587fea6f4dbf8c3a7c6ba0fa95（均--locked --offline，rustc 1.98.0 (88d9e12ae)，CARGO_TARGET_DIR在plan-artifacts/plan-011/ag-examples/target-*）；scope登记plan-artifacts/plan-011/ag-examples/REGISTRATION.md。010无在途树，共享文件写面归本计划独占 |
| T-02 | work | T-01 | 最多两接法两入口/三变体全链先证，冻结CLI/typed模型/十一oracle/几何负控/来源/完整包方案 | AC-01..06 | [x] 2026-11-02 GO（单一接法：两入口均用027交付的components-3d-runtime profile——027明示该profile保持024全部静态能力含model3d，G02经实测同链成立，D-02如此关闭）。scratch探针plan-artifacts/plan-011/ag-examples/t02/：G02（原GLB字节、model:resources.g02_glb、position(0,0.6,0)）+G03三变体（group3d root_3d(.5,0,0)/child_3d(.5,1,0)父20→21、player3d leaf_player(0,0,0)、mob3d deep_mob(.8,0,0)）+cyl替换负控，5产品全部生成（scene/6、behavior:null、identity generator=autographics-node2d-pilot plan027 components-3d-runtime、doc前缀plan027-components-3d-runtime-<entry-stem>、G03变体经staged main.at闭包模块恒为main）。冻结CLI：node2d-lower --profile components-3d-runtime --entry <dir>/main.at --out <dir>；runner --report r.json --open scene --frames N（RUST_MIN_STACK=16777216）/ --inspect scene。实测：inspect world deep_mob=(1.7999999523,1.0,0.0)/v-parent 3.7999999523/v-hidden deep_mob+leaf_player visible=false（祖先隐藏AND）；G02 bounded run red=55/green=55（与原877收据55/55逐字同）且O04文档相等；G03 base/hidden真Run capture c40572b7…/a534281a…与原链收据逐字节相同（模型/材质/层级/框架全保真）；O05坏GLB单字节inspect exit1具名set hash/length拒绝→精确恢复→再Run绿capture回到77846987…；cyl替换负控capture 8ad74300…≠base（632个2px样本不同）——几何保真oracle=对冻结原链capture哈希的GPU实测对照，非kind名称比对。冷再生（仅closure+assets按declared路径）scene/closure/assets逐字节相等，identity仅provenance.product标签差（沿023已记录约定）。费用观察：cold_frame 63ms/p50 16.5ms（仅记录，非门）。十一项全部新链实测关闭 |
| T-03 | work | T-02 go | 仅G02/G03-3d src模块/资源/组件/变体与generated；原件/2d字节保持 | AC-01/02/05 | [x] 2026-11-02 worktree提交：g02-main/src/{main,resources}.at（model3d badge、typed资源symbol、声明../assets/<sha>.glb原字节就地）+generated/main产品（scene/6+identity+closure2+assets/<sha>.glb副本，.gitignore例外行+force-track沿g09/upstream-022约定）；g03-3d/src/{main,v-parent,v-hidden}.at（group3d root_3d/child_3d=旧20/21、player3d/mob3d具名内置叶=旧Kind1/2，变体=单声明差）+generated/{main,v-parent,v-hidden}。五closure↔src逐字节MATCH；历史scene/variants字节未动（e118a0c9/b20e9723复核）。T-03 verify 20/20：O01..O11全过、g02红绿55/55且capture=原链77846987…、g03 base/hidden capture=c40572b7/a534281a（与原链逐字节同）、坏GLB拒→恢复→再Run绿、冷再生（由committed src）逐字节等（identity仅provenance.product差） |
| T-04 | work | T-03 | 固定源锁/metadata/registry/公开launch/validate与两项完整包路由，新测试 | AC-04/05/06 | [x] 2026-11-02 engine-locks/auto-ui-027.json（f3dea0d/SDK 681=冻结快照prepare+verify PASS/gen 9de516dc/runner 3e57049f/产品scene+identity sha/规范sha95a86660）；registry登记g02/main(O3D_G02)+g03/3d(O3D_G03)、per-entry readme、纯场景GLB资产绑定（fields/byte_length/hash/identity声明/根license）；gallery.py：launch资产检查优先loader规范名<sha>.<fmt>、027包携带test_node3d_basics.py；verify_packages：g02/g03→专用node3d包路由（--engine-node3d/--node3d-generator，拒绝静默跳过）；README-node3d.md×2、catalog 11/22、README工具行（2fcbaa7观察关闭）。两项受限适配（理由见§9 work回执）：(1)declared_sources按子入口收窄+冻结g09聚合集继续接受（frozen receipt不可重发——019重建实测PE不等533f0568≠e5f2ec42，原件已随ag-008树删除）；(2)registered receipt的example.json整文件哈希不再作门（registry对子声明的字节钉定更严且独立门保持；链关键文件全哈希门保持）。validate --all PASS 12项/22入口/6锁；launch冒烟四变体全绿经公开gallery.py launch（g02=77846987、g03 main=c40572b7、v-parent=bdd92a69、v-hidden=a534281a）；受影响套件全绿：test_gallery 26、test_node_authoring 26（受影响断言更新至011成员事实）、test_node3d_basics新28、test_g12_node_authoring 13 |
| T-05 | work | T-04 | 新verify_node3d_basics、V-S与O01..11/几何负控/实际GPU/原额/生命周期 | AC-01..05 | [x] 2026-11-02 tools/verify_node3d_basics.py：O01..O11逐字（公开CLI，runner sha锁绑定）+20轮fresh生命周期（neg_lifecycle-drift-refused，文档/capture逐字节稳定）+负控族（neg_cylinder-substitution-refused=scratch源变异player3d/mob3d→cylinder3d经固定generator再生后capture 8ad74300…≠冻结原链capture，几何对照非kind名比对；neg_stale-capture-sensitivity；neg_cold-regen-<choice>-byte-identity×4仅closure+declared assets）。收据previews/{g02-glb,g03-hierarchy}/acceptance-node3d.json（oracle名+passed+runner sha+facts-only摘要+sources逐文件sha绑定）。实测21 oracle全PASS×2轮（per-sub收窄后重出）。适配说明：checks/node3d_basics/gallery_runtime.rs未建——这是对本仓checks/<item>/gallery_runtime.rs适配器约定（PLAN-008 448eac3起node2d_basics及此后每个node-authoring波次均交付一个）的具名偏离，非先例遵循；接受面=公开runner CLI（V-S02"真实公开Host/GPU/inspect"由公开CLI关闭，R1独立复跑绿）；适配器可选后续计划补 |
| T-06 | work | T-05 | 完整包A→B/保存重开/冷再生/恢复、定向兼容及SD-01移交摘要 | AC-04..06 | [x] 2026-11-02 tools/verify_node3d_basics_packages.py BATTERY_EXIT=0（39 PASS/0 FAIL，日志plan-artifacts/plan-011/ag-examples/t06-battery.log）：g02.zip+g03.zip各自完整单包（manifest哈希全对账、必须文件齐含027锁/两代回执/verify工具/tests/许可）；A→B搬迁后validate --all、十一项验收×2（B侧含负控族=cold regen逐字节等）、四变体公开launch全从包内独立成立；坏件src/scene/closure/GLB/license/lock/receipt具名拒绝→精确恢复→validate再绿；generator冒充runner与未声明变体具名拒绝；历史内容指纹逐字节等（861/019链不重跑，具名gap=精确旧runner不可字节复现019重建实测533f0568≠e5f2ec42，不冒充legacy Run）。修复三处实测发现：包过期zip拒绝（电池改为每轮fresh）、验收工具--only-scope单例根、license字节钉定（license_pin_drift，g02 MIT记录）。LF纪律：本计划触及文本全部LF化（打包LF归一使CRLF盘上回执在B漂移；autocrlf检出脆弱性记§9观察）。SD-01候选=docs/specs/auto-graphics/gallery-node3d-basics.md（merge落位）。g03/2d源/锁/回执逐字未动 |
| T-07 | review | T-06 | 同树独立final/精确revision绑定，finding回work复核，pass后merge门pending | AC-07 | [x] 2026-11-02 独立通用代理final R1（1ba5c0f）：AC-01..07全pass（独立复跑check-only+validate+29测试+电池日志核验），findings F-R1-01（major，§8 T-05/§9(4)记录含失实先例表述——checks/node2d_basics适配器实为PLAN-008 448eac3交付）+F-R1-02/03（nit）；R1修复21b93e5（F-R1-01记录更正于主检出Plan、F-R1-02 O02直接门定冻结capture）→R2复审pass绑定21b93e5（F-R1-01/02关闭、F-R1-03处置接受，独立--controls全绿复跑，零回归）；AC-08/09 merge门pending |
| T-08 | merge | T-07 pass | 冻结提交/输入/受影响并集或有据复用，来源核后实际合master | AC-08 | [x] 2026-11-02 wt-guard clean；rebase onto master d643e4b（并发PLAN-012 docs提交），git range-diff 2fcbaa7..21b93e5 vs d643e4b..f35236d 四段全等（83071e4→4f932ca、a47158b→c39f509、1ba5c0f→4d767d5、21b93e5→f35236d）；主检出 git merge --ff-only codex/plan-011-dev，master tip=f35236dc90c385cc4c506967dc7499b8cb131e59（ff线性，无merge commit）；landing smoke=主检出 gallery.py validate --all PASS 12项/22入口/6锁（生成产品+回执随交付落地，含force-tracked GLB）；受影响定向门=T-04/05/06实测（R2在21b93e5复跑绿），无重复全量 |
| T-09 | merge | T-08 | SD-01 canonical/来源核、归档/导航真实计数，重算AG010实际状态，不提前加计划数 | AC-08 | [x] 2026-11-02 SD-01 canonical=docs/specs/auto-graphics/gallery-node3d-basics.md 随4d767d5落主，sha256=676ceb1a5ed9bb747d69627698b8101319773972a81e3990818135275b37742c；导航真实计数=catalog platform_note 11/22 node-migrated（随交付落地）；AG010实际状态=archived（master 264c824/d4bbc70收据，无在途树，共享registry/gallery.py/packager写面已归本计划）；不写派生JSON/不手写specs.json |
| T-10 | merge | T-09 | fresh guard清树/分支/空组，全部输出对账/删scope与构建物/登记摘要 | AC-09 | [x] 2026-11-02 fresh wt-guard clean×7（ag-011组4树+ag-011-legacy019组3树，无reparse point）→移除全部worktree（ag-examples实现树+auto-ui/auto-lang/auto-web只读依赖×2组）+删除分支codex/plan-011-dev（was f35236d，已合主）+两个组目录删除（.wt下ag-011*归零）；plan-artifacts/plan-011 scope整体删除（证据已折§8/§9，构建中间物随删）；registry刷新=ag-examples/PLAN-011 archived/issues_clear/zero holds（autocrlf检出脆弱性为§9观察非hold）；主检出仅master且clean，最终计数=12逻辑项/22入口，11/22 node-migrated |

## 9. 复审记录

2026-11-01 / stage: new / plan_id: ag-examples/PLAN-011 / plan_revision: 1 / outcome: blocked（完整实施硬前置027尚未实际交付；合同草案可审阅） / next: 用户启动且027实际交付后work T-01/T-02，另获启动可先做§5.1限定G02资料/先证准备。0/10。原十一义务已静态展开，G03原内置模型缺口显式承接；无实施树/源码/资产/提案Spec/构建/GPU/agent，不把规划检查当新运行通过。

2026-11-02 / stage: work / plan_id: ag-examples/PLAN-011 / plan_revision: r1 / outcome: pass（execution_done 6/10） / worktree_path: D:/autostack/.wt/ag-011/ag-examples / branch: codex/plan-011-dev / base_commit: 2fcbaa7 / code_commit: 1ba5c0f（T-03 83071e4、T-04/05 a47158b、T-06 1ba5c0f） / dependency_revisions: auto-ui f3dea0d只读（引擎crates==master 867819b）、SDK 7b987ca8/681文件/17包（--from-snapshot prepare+verify PASS）、auto-lang 367258e7a、auto-web ec9c4ba、rustc 1.98.0 (88d9e12ae) / task_ids: T-01..T-06 / evidence: §8各行+三提交；generator sha256=9de516dc…、runner sha256=3e57049f…（--locked --offline，CARGO_TARGET_DIR在plan-artifacts scope）；O01..O11十一义务新链全绿（g02红绿55/55==原收据、capture 77846987==原链；g03 base/hidden capture c40572b7/a534281a==原链）；圆柱替换负控capture 8ad74300≠base；20轮生命周期双入口稳定；包电池39 PASS/0 FAIL；validate --all PASS 12项/22入口/6锁；受影响套件test_gallery 26+test_node_authoring 26+test_node3d_basics 29+test_g12_node_authoring 13全绿 / blockers: 无 / next_responsible_role: review（T-07同树独立final；统一回归门pending归review/merge按workflow）

2026-11-02 / stage: merge / plan_id: ag-examples/PLAN-011 / plan_revision: r1 / outcome: pass（landed+canonical_verified+archived+cleaned 全部核验） / delivery_commit: f35236dc90c385cc4c506967dc7499b8cb131e59（master ff线性在先4f932ca/c39f509/4d767d5，range-diff四段全等） / canonical_spec: docs/specs/auto-graphics/gallery-node3d-basics.md sha256=676ceb1a5ed9bb747d69627698b8101319773972a81e3990818135275b37742c（随4d767d5落主） / archive_path: docs/plans/archived/011-autographics-gallery-node3d-basics.md / navigation: catalog 11/22 node-migrated / cleanup: done（fresh guard×7 clean→7树全移、分支删、组目录×2删；plan-011 scope整删；registry刷新zero holds） / landing_observation: 本仓为示例内容仓，无生产部署产物消费本交付（runner/generator二进制为构建中间物随树删除，消费者按锁pin自建），无需重建/重启 / next: cleaned补记
2026-11-02 / stage: review / review_scope: final / reviewer_identity: 独立通用代理（两会话R1+R2，同权威树D:/autostack/.wt/ag-011/ag-examples只读，非实现会话自检；实现会话身份=ZCode /auto-plan-goal） / plan_id: ag-examples/PLAN-011 / plan_revision: r1 / outcome: pass / worktree_path: D:/autostack/.wt/ag-011/ag-examples / branch: codex/plan-011-dev / reviewed_commit: 21b93e5（R1审1ba5c0f，修复后R2绑定21b93e5） / base_commit: 2fcbaa7 / dependency_revisions: auto-ui f3dea0d只读、SDK 7b987ca8/681、auto-lang 367258e7a、auto-web ec9c4ba / spec_inputs: docs/specs/auto-graphics/gallery-node3d-basics.md（SD-01候选，R1 5d逐项核与代码/锁/日志一致） / acceptance_results: AC-01..07 pass（R1独立证据：基线37文件diff范围、冻结字节sha逐字、oracle阈值与原verify_examples逐字、独立复跑check-only/validate/29测试、电池日志BATTERY_EXIT=0/39 PASS、锁pin=实测二进制sha；R2复跑--controls全绿） / pending_closeout_gates: AC-08（T-08/09 merge合主+canonical核）、AC-09（T-10 guard清树）、统一回归门按workflow归merge / findings: F-R1-01 major已关（Plan记录更正，无附带改动）、F-R1-02 nit已关（O02直接门定冻结capture，R2独立复绿）、F-R1-03 nit处置接受（example.json哈希留作traceability，scoped非门已有PLAN-011注释，drop会破坏validate集合等值） / evidence: R1/R2报告全文在agent输出存档；关键数字已折§8各行与本回执 / next: merge（T-08..T-10）
2026-11-02 work阶段受限适配与named observations（同授权内，未改验收/范围/预算）：(1) g03例子成双注册子入口后，冻结g03/2d回据的example.json整文件绑定失真——declared_sources按子收窄+legacy聚合集仍接受；registered回据的example.json哈希不再单独作门（registry对子声明字节钉定更严，链关键文件全哈希门保持）；重发回据路径被实测否定：019链重建PE不等（533f0568≠e5f2ec42，符合023锁sha256_note"identity=commit+rustc非PE字节"），原件随ag-008树删除，frozen receipt不可重发。(2) license字节钉定为新增registry守卫（§5.4坏件族要求，原链仅存在性检查）。(3) autocrlf检出脆弱性：文本源哈希绑定对检出换换自状态敏感（本计划触及文件已LF化盘面；既有frozen回据同暴露，未改动）。(4) checks/node3d_basics/gallery_runtime.rs未建——对本仓checks/<item>/适配器约定（PLAN-008 448eac3交付checks/node2d_basics/gallery_runtime.rs，此后每个node-authoring波次均有一个）的具名偏离，非先例遵循；接受面=公开runner CLI（V-S02由公开CLI关闭，R1独立复跑绿），适配器可选后续计划补。
2026-11-01规划静态预检：两合同0..10节、各10任务/9AC/6补充验证/1SD、work/review/merge归属、drafting0/10、独占取号后本地ID唯一且依赖无环；新增/修改48个本地链接可解析。原GYB24名逐字各保留一次，G02/G03十一原义务逐项展开，源/模型实际SHA复核一致。实际元数据新作者入口为9/22（原21迁8＋新增HUD1），`python tools/gallery.py validate --all` PASS 12逻辑项/22入口，许可一致。仅静态规划/目录检查，不是新链实现/可行性go/独立final；未运行构建、GPU或OS自动化，未创建实施树/源码/资源/提案Spec。auto-ui/026由并行Reader路线先占，本轮重新独占取027；内容独占取011；各下一号以当前.next-id重核，不覆盖他线。

## 10. 待澄清事项

| ID | 事项 | owner/关闭动作 |
|---|---|---|
| D-01 | 027静态内置模型/新CLI/typed symbol的实际交付 | work T-01核独立final/落主/Spec/冻结/清理，固定实际来源，不追tip；缺失阻断完整实施 |
| D-02 | G02用024或新版本中024兼容能力的最终锁 | work T-02全链先证后冻结每入口，模型/验收/预算不变，不能忽略真正的027前置 |
| D-03 | G03/2d固定019与新3d完整离线供给 | work T-02/06真包/工具/各变体运行关闭；必需来源/运行缺证具名gap，不默降fingerprint-only |
| D-04 | 010共享registry/包/验证路由及OS暂停 | work T-01/04核实际owner/短窗；不修改010合同，必需OS证据缺失单列另请求专项授权 |

材料唯一D:/autostack/plan-artifacts/plan-011/ag-examples/，开工登记owner/用途/在途；探针/日志/截图/包/消费者/外置target只归该scope，不入attachments或第二暂存区。merge摘要折本Plan后删除自有scope/全部实际输出与构建中间物；仅具名未解决问题登记owner/理由/关闭条件持有。禁止worktree链接，清树先fresh D:/autostack/wt-guard.sh；旧specs.json只读，canonical Spec在merge沉淀，不手写派生索引。
