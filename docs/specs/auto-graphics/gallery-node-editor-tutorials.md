# Gallery 编辑教程双入口 Node 作者形式（ag-examples PLAN-018）

Status: candidate（worktree 冻结副本；merge 时落位 canonical。实现/验收提交见
计划归档收据；本文件只描述实际交付并在本仓验证的内容消费，不声称任何未实现的
引擎能力；引擎侧 editor-projects 入口能力定义见 auto-ui 仓
`node-editor-projects.md` Spec（PLAN-040 交付，consumer commit
fc82061c），本仓是其固定内容消费者。）

## 0. 范围

G04 两个编辑教程子入口（`g04/2d`、`g04/3d`）的活源从 PLAN-877 时代的
schema/4 JSON 工程（`g04-{2d,3d}/scene.agscene`）迁移到固定 auto-ui/PLAN-040
交付（source-build 锁 `engine-locks/auto-ui-040.json`）的 editor-projects
作者形式——039 queries-3d 静态双出口机制的身份孪生，纯声明支持域：作者维护
`g04-{2d,3d}/src/main.at`（单根 node 的 `view-3d`/`view-2d` 双出口，标记
`player3d/mob3d/cylinder3d/shape2d`，无 `model` state、无 `on`、无用户
VM/假角色/空 Tick ⇒ `behavior:null`），`generated/editor-projects/`
（scene/6 + identity.json + closure/1）只由锁定的
`node2d-lower --profile editor-projects`（generator sha256 43dbff1b…）
再生成，手改被 scene/identity/closure 绑定拒绝；带 stateful/Life 的源在该
入口具名拒绝（编辑工程走运行档 profile，不属本档）。

两工程各自保有**两个维度**（不按入口名删另一维）：2d 工程 = 校准 3D
player/mob 行 + 四个屏幕空间 2D 对象；3d 工程 = player/mob/helper cylinder
行 + 两个 2D 对象。原对象逐值保留（kind/translation/scale/yaw/pitch/rgba/
visible；parent/resource 恒 null，标记词汇无 parent/yaw——原值本就全
0/null），固定双向 ID 映射（040 Spec §2；2d 原→生成 1→3,2→4,3→1,4→2,
5→5,6→6；3d 1→4,2→5,3→1,4→2,5→3），二维等 alpha 绘制序 = 原 2D-kind 相对
顺序。交付产品对 040 冻结夹具产品 scene+closure 字节等（identity.json 仅
out 目录派生的 provenance.product/consumer 两串异，沿 g05 先例形状）；
文档身份为 profile 冻结串（document_id `plan040-editor-projects-main`）。
旧 schema/4 scene JSON、root 锁、历史回执及其它 17 锁按原字节保留为
provenance（AG009 D-03 不由本迁移结清）。

单一显式声明变体（每入口一个：`editor-projects`；12 逻辑项/22 入口净增
0；迁移计数 20→22/22——G04 两维是最后两个 JSON 活源，本计划交付后全部
22 个 gallery 入口均为 Node 活源，AG017 先交付已计 20 基线）。

## 1. 原九义务与新义务映射

原 verify_g04 九 require（E01..E09）逐项迁到新链，另加 E10（保存/重开/
SaveAs 副本持久化——原 2d 20 阶段 probe 无保存阶段）与 E11（基线字节
冻结再生控制）（oracle 名称即义务 ID；
`tools/verify_node_editor_tutorials.py` 执行 + driver
`node_editor_projects` 电池持有项目编辑 oracle，回执
`previews/g04-editor/acceptance-node-editor-tutorials-{2d,3d}.json`，
各 17/11 个 oracle；绑定表见 `checks/node_editor_tutorials/README.md`）：

- E01/E06（项目实际编辑证据）= driver 电池：2D nav/grid/pick/drag/undo/
  redo/cancel + 实际 GPU 合成读回；3D grid-composite/occlusion/axes/snap/
  save-reopen/play-restore——真实 Editor 消息（epoch/revision/view
  revision 邮票）+ 实际 Auto 交互（pointer 手势、interaction::axes、
  snap 3px）+ 真实 GPU 表面读回，全部绑定本计划交付的产品字节（T-02
  字节等 + E11 再生控制）。
- E02/E07（20/34 阶段分母）= driver `original_stage_table_is_fully_mapped`
  全表映射；**真实 OS 投入输入阶段（焦点获取、物理键鼠/滚轮/按钮流、
  text-focus 隔离、跨按钮捕获）具名 pending（D-02，沿 009/040 政策），
  不伪称 20/20、34/34 实跑，不删项**；非 OS 层（消息/Auto/GPU）全绿。
  3d 的默认文档 34 阶段 probe 保留为历史对照（不代跑，历史回执原字节）。
- E03（probe records≥2）= 同电池的阶段/消息记录覆盖（非 OS 层）；原
  20 阶段 probe 的 records 属 OS 层 pending。
- E04/E08（partial 拒绝）= 已执行负控腿：字节截断产品载入具名拒绝 +
  精确恢复绿、保真变异（删维/漏 helper/错值/换 kind）先降低后拒绝、
  错来源绑定拒绝（legacy schema/4 sha ≠ 产品 sha）；1 帧部分 probe 拒绝
  需真实 OS 输入，D-02 具名 pending 不 claim。
- E05/E09（正常启动）= gallery 公开入口（launch 路由 + 锁 pin runner
  校验）对两生成项目 30/60 帧真启动，report 绑定 runner 身份。
- E10 = driver SaveAs 副本（副本编辑态新根重开、基线字节不变、副本不伪
  装基线）+ 保存故障四注入（Prepare/Write/Flush/BeforeReplace 保
  last-good、修复落账）+ 20 轮 open/edit/save/reopen 资源 owner 结算
  （uploads 零增长、历史零残留、导航帧不重传静态 mesh）；包级
  `verify_g04_packages` 另证：从 B 产品编辑的独立用户副本经
  保存→关闭→重开**且文件系统搬迁后**编辑态保持。
- E11 = 提交 src 由锁定 generator 再生对提交产品逐字节（identity 仅
  provenance 两串差）；对 040 冻结夹具产品 scene+closure 字节等交叉核。
- 负控族 = CLI 五具名拒绝（stateful/Life、子 node 双 view、未知标记
  属性、动态标记表达式、重复行名）+ 每产品篡改/恢复 + 每侧错来源。

保持的预算/包络：原 128 场景行、viewport 导航/aux grid 128 线/16KiB、
4096 quad、3px 阈值/snap、原 Auto 交互/资源限额与 owner 边界（纯场景无
用户 VM，无新运行 credit 池）——沿 039/040 静态档既有包络，本内容不改
引擎。基线/副本界限：提交 src/generated 是只读再生基线；教程指引先
SaveAs 独立可编辑副本；保存的是用户编辑接受态，不暗写源/基线；再生成
基线是另一显式动作，不静默覆盖用户副本。

## 2. 准入与身份

沿 008 消费合同：两 subentry `variants` 显式选择
`engine-locks/auto-ui-040.json` + 各自身收据
`acceptance-node-editor-tutorials-{2d,3d}.json`（校验要求收据恰单子入口，
故分文件）；`node_authoring` 注册表 `g04/2d`、`g04/3d` 条目逐字节 pin
锁/交付（fc82061c）/generator（43dbff1b）/runner（a8609f11，prepare_sdk
--from-snapshot 的 681 文件受检快照，历史 7b987ca8 commit 对象不可达不换
tip；040 final review 为独立 fresh-context subagent pass，如实记录沿其
收据）；pure-scene 条目（embedded_api=None）禁止声明 behavior；任何被用
src 变化使身份失效，需逐字节再生与重验收。混合单包（`verify_g04_packages`）
同载 editor-projects 全部 src/生成物/闭包/新锁/工具/绑定文档/单测与
legacy schema/4 场景/root 锁/历史回执，A→B 迁移后两入口真启动、closure
冷再生逐字节、六类坏件拒绝→精确恢复、双向错锁拒绝（040 runner 于冻结
021 锁拒、越 pin 二进制于 040 锁拒）、未声明变体拒绝、编辑保存搬迁再开
绿、随包独立 verifier 自 B 重跑绿；legacy 场景/root 锁/历史回执指纹逐
字节保持。具名 gap：exact 旧 runner 498ce814… 本机不存在（AG009 D-03，
legacy scene 不做实际 Run 主张）；OS 探针层 20/34 阶段 D-02 具名 pending。

## 3. provenance

本文件由 ag-examples PLAN-018 T-06 建立：实现/验收证据链见 `docs/plans/
archived/018-…md` §9（T-02 接线先证 2/≤2 + 字节等，T-04 全量 verifier +
17/11 oracle 双收据，T-05 `verify_g04_packages` 24 腿 A→B）；editor-projects
入口的语义/拒绝域/身份串沿 auto-ui 仓 `node-editor-projects.md`
（PLAN-040）与 `node3d-queries-and-mixed-markers.md`（PLAN-039，双出口
机制），不在本文件重述。
