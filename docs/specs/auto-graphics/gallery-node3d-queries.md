# Gallery 三维查询入口 Node 作者形式（ag-examples PLAN-017）

Status: candidate（worktree 冻结副本；merge 时落位 canonical。实现/验收提交见
计划归档收据；本文件只描述实际交付并在本仓验证的内容消费，不声称任何未实现的
引擎能力；引擎侧 typed 查询/同根双出口能力定义见 auto-ui 仓
`node3d-queries-and-mixed-markers` Spec（PLAN-039 交付，consumer commit
8f577a34），本仓是其固定内容消费者。）

## 0. 范围

G05/3d（`g05/3d`）的活源从 PLAN-877 时代的 v3/v4 直写脚本（`segment.at`
`ag_cast_*` / `sweep.at` `ag_sweep_*`）迁移到固定 auto-ui/PLAN-039 交付
（source-build 锁 `engine-locks/auto-ui-039.json`）的 queries-3d 作者形式：
作者维护 `g05-3d/src/*.at`（普通 `use` 模块、单双出口根 node 的
`model/view-3d/view-2d/on`、`query3d.segment(...)` / `query3d.sweep(...)`
typed 结果、具名 `refs.<叶/组>` 行引用），`g05-3d/generated/<variant>/`
（scene/6 + world.at + identity.json + closure/2 + assets/<sha>.glb）只由
锁定的 `node2d-lower --profile queries-3d`（generator sha256 e971c24a…）
再生成，手改被 scene/identity/closure 三重绑定拒绝。旧 v3/v4 脚本、legacy
scene JSON 与 root 锁按原字节保留为 provenance（本计划不删旧来源/锁/历史
回执，AG009 D-03 不由本迁移结清）；`g05/2d` 及其 021 锁/回执指纹逐字节
不动。

三个显式声明变体（12 逻辑项/22 入口净增 0；迁移计数 19→20/22，余
G04 两维）：`segment`（默认，model `var reach = 4.0`）、`sweep`（
`var speed = 10.0`、`var clearance = 0.002`；原 v4 逐值语义——请求位移
`input.x * speed` 无 dt 乘数、父组同值写先于查询（samecallback
dirtyworld 约定）、Auto 按 t/overlap/clearance 裁移、origin 写后重读
snapshot 门、dx=0 保原 marker 更新门）与 `segment-changed`（仅
`var reach = 2.0`，Q08/Q10 真实差异对照）。行为 api 按生成内容派生
（PLAN-039 §4）：segment/changed→`autographics.behavior/3`、sweep→
`autographics.behavior/4`，与原 v3/v4/v3 脚本族一致；launcher 按所选
变体 scene doc 派生 runner CLI 名（v3/v4）。

原场景逐值复现：动态父组（translation (1,0,0)）、三个 GLB 叶
（actor local (-3,0,0)/scale (0.4,0.7,0.5)/yaw 0.2/pitch 0.15；target
scale (0.2,0.8,0.5)/yaw −0.1/pitch 0.1；far (6,0,0) 同 target scale）、
hit door（(0,1,2) scale (0.3,1,0.3) visible=false）、两个 2D 诊断标记
（marker (−100,50) scale (10,10) 黄 (1,1,0.1,1)；point marker (−150,100)
青 (0.2,0.8,1,1)）与多 part GLB（sha 42c9da67…/1528B，MIT，
licenses/<sha>.LICENSE）逐字节。固定 lower 行映射（legacy doc id →
generated doc id）：组 10→1、actor 1→2、target 2→3、door 3→4、far 5→5、
marker 4→6、point 6→7；identity.json roles 记录零基查询序数
movers0/actor1/target2/door3/far4/marker5/point6。原标记公式
（−100+node*5, 50+t*10 / −150+point.x, 100+normal.x*5）逐字保持——
hit 序数在 actor/target/door 上与 legacy 数值重合，far 命中显示迁移序数
（marker x −75→−80），双向映射由验收 oracle 断言。对象显示名以作者标识符
记录（生成 doc name=标识符），GLB 资产清单 name=资源符号名
（parts_glb）；几何/变换/颜色/显隐/父组值不受影响。

## 1. 原九义务与新义务映射

原 verify_g05 九类 require（Q01..Q09）逐项迁到新链，另加 Q10（changed
实际行为差异）与 Q11（公开选路）（oracle 名称即义务 ID；
`checks/node3d_queries/gallery_runtime.rs` + `tools/verify_node3d_queries.py`
执行，回执 `previews/g05-queries/acceptance-node3d-queries.json`，38 个
required oracle）：

- Q01/Q05（segment/sweep probe passed）= CPU 会话（独立 f32 slab/swept
  oracle，从冻结 v3/v4 profile 文本逐条转写、不调用 Auto 实现；sweep 的
  Minkowski 扩张用移动件 raw box 偏移（旋转非对称：lo 侧减 cb[hi]、hi 侧
  减 cb[lo]）、leave=1.0 端点钳、XYZ 法线优先、原点含入判 start_overlap）
  + 真实 GPU 双面（3D 面 GLB part 渲染、2D 面诊断标记类与 oracle 驱动的
  屏幕位置）全吻合；sweep 零请求 miss、单 dx=10 tick 收敛停于
  target_face−mover_raw_hi−clearance、停后不穿透、反向全位移、起始
  overlap t0 双向阻挡（引擎侧真实重定位 + 位移规则）。
- Q02/Q06（phase 14）= 运行时等价观测（render-only settle 零推进、单
  Step 恰一 tick、暂停零推进、20 轮 Stop/fresh 重建绿）；OS 探针阶段
  （键盘/焦点/画布还原）具名 pending（OS 自动化暂停，沿 009 政策），
  不伪称实跑、不删项。
- Q03（非空 trace）= 走查 checkpoint 逐点记录 hit/node/t/point/normal 并
  对独立 oracle 核验（组位移/目标 z 相位/远目标接管全相位覆盖）。
- Q04（saveas 导出）= 导出副本（scene+world+GLB 闭包）重开真 Run 绿 +
  坏字节副本载入具名拒绝（closure identity）→ 精确恢复 → 同入口真 Run
  再绿。
- Q07（changed 合法一致）= changed 变体全链绿且其生成场景几何与 segment
  逐值相同。
- Q08（changed source 真变）= world sha 不同且 identity source 绑定不同
  且场景几何相同。
- Q09（partial 拒绝）= 具名负控四件：stale token 重读 13、cast token 上
  sweep getter 13（behavior/4 准入下为 runtime 13；/3 准入下该符号不存在
  ——v4 为 v3 超集）、第 33 计费 sticky fault 10、坏闭包载入拒绝。
- Q10 = 同位单 tick：reach4 后写命中（marker x −90、door 1）vs reach2
  端点不及（node −1 → marker x −105、door 0）；GPU marker x 实测 15px
  位移、y 55 vs 60。
- Q11 = 三变体各为显式声明根且原语正确（segment/changed→behavior/3
  cast、sweep→behavior/4 sweep、参数 r_reach=4/2、r_speed=10/
  r_clearance=0.002），gallery launch 只接受声明变体与锁 pin runner，
  未声明变体与错锁引擎具名拒绝（双向：039 runner 于冻结 021 锁拒、
  越 pin 引擎于 039 锁拒）。
- BUDGET = segment 23 空间计费/tick（cast 8+point 1+stale point 1+cast
  8+hit/node/t/point/normal 5）、sweep 23/tick（sweep 16+七 getter 含
  origin 重读）×120 tick 精确（行读/行写不计费，沿冻结原价，无免费
  getter）；VM 守护 steps 7915<100000、slices 8≤120；稳态 tick 墙钟
  max<8000us 宿主帧帽（实测 max 2583us，点值随 run 记录非合同断言）。
- V01 = identity 链（generator plan039 queries-3d、api、world sha、
  closure 2、roles 行映射）+ 三变体对原场景保真快照逐值核对。

## 2. 准入与身份

沿 008 消费合同：subentry `variants` 显式选择
`engine-locks/auto-ui-039.json` + `acceptance_receipt:
acceptance-node3d-queries.json`；`node_authoring` 注册表 `g05/3d` 条目
逐字节 pin 锁/交付/generator/runner（runner sha256 6e3a0c60…，
prepare_sdk --from-snapshot 的 681 文件受检版本化快照，历史 7b987ca8
commit 对象不可达不换 tip；039 final review 的同会话限制如实记录沿 034
先例，不称独立 pass）；注册表接受内容派生 embedded_api 对
（behavior/3|4，字符串条目保持原严格单值路径）；任何被用 src 变化使身份
失效，需逐字节再生与重验收。混合单包（`verify_g05_packages`）同载新 3d
全部 src/生成物/闭包/新锁/工具/oracle 与 2d 全部冻结链/021 锁/回执及
legacy 3d 项目/root 锁/历史回执，A→B 迁移后 3d 三变体真 Run、双链
closure 冷再生逐字节（039 generator 对冻结 2d 产品跨版本字节稳定）、
坏件拒绝→精确恢复、双向错锁拒绝；legacy 3d 与 root 锁/历史回执及全 2d
链指纹逐字节保持。具名 gap：exact 旧 runner 498ce814… 本机不存在
（D-03，legacy 3d 不做实际 Run 主张）；exact 021 launcher fefbd349… 随
009 工作树清理移除（launcher 级 2d launch 以该链自身 oracle 电池重跑
替代，example.json 漂移沿 PLAN-011/013 兄弟演进规则具名）。

## 3. provenance

本文件由 ag-examples PLAN-017 T-06 建立：实现/验收证据链见 `docs/plans/
archived/017-…md` §9（T-02 接线先证+A→B、T-04 38 oracle+5 控制组、
T-05 `verify_g05_packages` 32 组 A→B）；查询数值语义沿 auto-ui 仓
`node3d-queries-and-mixed-markers.md`（PLAN-039）与 auto-lang 仓
segment/swept profile Spec，不在本文件重述。
