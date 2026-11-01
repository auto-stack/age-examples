# Gallery 二维查询入口 Node 作者形式（ag-examples PLAN-009）

Status: delivered by ag-examples PLAN-009 r1（实现/验收提交见计划归档收据；本文件
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧 typed
查询能力定义见 auto-ui 仓 `node2d-queries` Spec，本仓是其固定内容消费者）。

## 0. 范围

G05/2d（`g05/2d`）的活源从 PLAN-877 时代的 v3/v4 直写脚本（`segment.at`
`ag_cast_*` / `sweep.at` `ag_sweep_*`）迁移到固定 auto-ui/PLAN-021 交付
（consumer commit 1bec52f，source-build 锁 `engine-locks/auto-ui-021.json`）的
queries-2d 作者形式：作者维护 `g05-2d/src/*.at`（普通 `use` 模块、node-local
`model/view-2d/on`、`query2d.segment(...)` / `query2d.sweep(...)` typed 结果、
具名 `refs.<实例>` 行引用），`g05-2d/generated/<variant>/`（scene/6 + world.at +
identity.json + closure/9）只由锁定的 `node2d-lower --profile queries-2d`
（generator sha256 a6c104d7…）再生成，手改被 scene/identity/closure 三重绑定
拒绝。旧 v3/v4 脚本与 scene JSON 按原 raw SHA（计划 §4 冻结）成为历史，不再是
活入口源；`g05/3d` 与 root 锁字节保持不动。

三个显式声明变体（不增分母，12 逻辑项/21 入口净增 0）：`segment`（默认，
model `var reach = 20.0`）、`sweep`（`var speed = 100.0`、`var clearance =
0.02`，无 dt 于请求位移、Auto 显式裁距/符号、overlap 停、零请求保原 marker
更新门、origin 快照写后重读不变式）与 `segment-changed`（仅 `var reach =
10.0`，Q08/Q10 真实差异对照）。原六对象（actor circle、AABB target、hit
marker/door、point marker、Far target）的 kind/translation/scale/rgba/
visible/parent 在三个生成场景逐值复现；components 合同强制的恰一
character2d（相机锚点，停在走廊外 (-1000,-1000)）恒为 scene id 1/序数 0，
故 legacy 序数 n 映射为迁移序数 n+1（identity.json roles 具名记录）。camera2d
bounds (-400,-190,400,190) / view (800,380) 逐字复现 legacy 默认 800x380
原点 1:1 视图（GPU 实测 world(wx,wy)→canvas(wx+400,190−wy)）。

## 1. 原九义务与新义务映射

原 verify_g05 九类 require（Q01..Q09）逐项迁到新链，另加 Q10（changed 实际
行为差异）与 Q11（公开选路）（oracle 名称即义务 ID；
`checks/node2d_queries/gallery_runtime.rs` + `tools/verify_node2d_queries.py`
执行，回执 `previews/g05-queries/acceptance-node2d.json`，39 个 required
oracle）：

- Q01/Q05（segment/sweep probe passed）= CPU 会话（独立 f32 slab/swept
  oracle，从冻结 v3/v4 profile 文本实现、不调用 Auto 实现）+ 真实 GPU 双链
  全吻合：起点闭区间切触 t=1.0（node=2、px=-20、nx=-1）、tick21 边界起点
  t0、内部 t0、tick64 miss、tick66 远目标 t=1.0 接管、X 法线 ±1、垂直输入
  miss；sweep 零请求 miss、收敛停于 face−clearance（-25.02）、反向全位移、
  起始 overlap t0 双向阻挡（含 dx≠0）。
- Q02/Q06（phase 14）= 运行时等价观测（render-only settle 零 tick、单 Step
  恰一 tick、暂停零推进、20 轮 Stop/fresh 重建绿）+ 各几何状态实际观察；
  OS 探针阶段（键盘/焦点/画布还原）具名 pending（OS 自动化暂停），不伪称
  实跑、不删项。
- Q03（非空 trace）= 12 个走查 checkpoint 逐点记录 hit/node/t/point/normal
  并对独立 oracle 核验（trace 行含迁移序数与 legacy+1 映射）。
- Q04（saveas 导出）= source-build 导出副本重开真 Run 绿 + 坏字节副本载入
  具名拒绝（`behavior source closure identity: scripts/<sha>.at`）→ 精确
  恢复 → 同入口真 Run 再绿。
- Q07（changed 合法一致）= changed 变体全链绿且其生成场景几何与 segment
  逐值相同。
- Q08（changed source 真变）= world sha 5783bee9… ≠ 48c8ba5e… 且 identity
  source 绑定不同且场景几何相同。
- Q09（partial 拒绝）= 具名负控四件：stale token 重读 13、cast token 上
  sweep getter 13、第 33 计费（3 cast+9 getter）sticky fault 10、坏闭包载入
  拒绝。
- Q10 = reach20 t=1.0 hit（marker x -90）vs reach10 miss（marker x -105），
  GPU marker 位移实测 310→294 px；门 door 1 vs 0。
- Q11 = 三变体各为显式声明根且原语正确（segment/changed→v3 cast、sweep→
  v4 sweep），gallery launch 只接受声明变体与锁 pin runner，未声明变体与
  错锁引擎具名拒绝。
- BUDGET = segment 13 空间计费/tick（cast 8+5 getter）、sweep 23/tick
  （sweep 16+6 getter+origin 重读）×120 tick 精确；VM 守护原额实测 steps
  3334<100000、slices 4≤120；整 tick 墙钟逐 run 实测记录于验收收据（T-02 探针
  run 稳态 avg≈734-763us max≈951-969us 冷启 722-898us；T-05 交付 run 稳态 avg
  764us max 909us 冷启 746us——点值随 run 记录，非合同断言）；合同断言为
  稳态 max<8000us 宿主帧帽，各 run 均满足；变换/可见写/绑定费沿
  原价，无免费缓存。

## 2. 准入与身份

沿 008 消费合同：subentry `variants` 显式选择 `engine-locks/auto-ui-021.json`
+ `acceptance_receipt: acceptance-node2d.json`；`node_authoring` 注册表
`g05/2d` 条目逐字节 pin 锁/交付/generator/runner（runner sha256 fefbd349…，
prepare_sdk --from-snapshot 的 681 文件受检版本化快照，历史 7b987ca8 commit
对象不可达不换 tip）；任何被用 src 变化使身份失效，需逐字节再生与重验收。
混合单包（`verify_packages --only g05`）携带新 2d 全部 src/生成物/闭包/新锁
/工具/回执与旧 3d 完整项目/旧锁/历史回执及过滤 catalog，A→B 迁移后三变体
真 Run、closure 冷再生逐字节、坏件拒绝→精确恢复，`g05-3d` 与 root 锁/历史
回执指纹逐字节保持（D-03 具名 gap：exact 旧 runner 498ce814… 本机不存在，
legacy 3d 不做实际 Run 主张、不豁免不删项）。

## 3. provenance

本文件由 ag-examples PLAN-009 T-06 建立：实现/验收证据链见 `docs/plans/
archived/009-…md` §9（T-02 探针 56 oracle、T-05 39 oracle+5 控制组、
`verify_g05_packages` 21 组 A→B）；legacy 边界沿本仓首波 Spec
`gallery-node2d-basics.md` 与 auto-lang 仓 segment/sweep profile Spec，不在
本文件重述。
