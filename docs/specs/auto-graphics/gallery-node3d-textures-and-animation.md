# Gallery G10 纹理与动画双入口 node3d-presentation 作者形式（ag-examples PLAN-015）

Status: delivered by ag-examples PLAN-015 r1（master ff-only 合主；交付/归档
收据见 docs/plans/archived/015-autographics-gallery-g10-node-migration.md。
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧
能力定义见 auto-ui 仓 `gallery-node3d-textures-and-animation` Spec（PLAN-034
交付 93eaa907，Spec sha256 93e9ae2a191fed645ffb9dc84a3547370b849a9caa01a1b0
10bd6f906a151d8d，独立上下文 final review 记录于 auto-ui 归档收据 2026-11-03），
本仓是其固定内容消费者，§6 消费合同即本迁移接口。）

## 0. 范围

只迁移既有两入口 `g10/textures` 与 `g10/animation`：活源改为普通 Auto 模块
作者形式（components-3d-presentation profile）。作者维护
`textures|animation/src/*.at`（`textured3d.glb`/`animated3d.glb` 具名资源、
node/view-3d 局部组件、`on Life.Tick`/`Life.Start`、具名 `use` 模块、
`clips.<资源>.<名|序数>`/`refs.<叶>.pose` typed 引用；作者不写数字
scene/slot/pair/clip 索引），`textures|animation/generated/<stem>/`
（scene/6 + identity.json + world.at + closure/ + assets/<sha>.glb|png）只由
锁定的三步 CLI 产物再生成。历史文件 `textures|animation/scene.agscene`、
`main.at`、`main-alt.at`、`textures/asset-manifest.json`、
`textures/checker-alt.png`、原始 `assets/` 目录按字节保留为历史并受
tests/test_g10_node3d.py 哈希钉死，不再是活入口源；冻结的
`tools/gallery_g10a.py`/`gallery_g10b.py`/`checks/g10a|g10b` 保持其历史身份。
活源数随导航重算，不预加未交付项。

## 1. 锁与工具身份（engine-locks/auto-ui-034.json）

`g10/textures` 与 `g10/animation` 消费 `engine-locks/auto-ui-034.json`：
engine commit/delivery 93eaa907a99e4aa52c7544e6ac32ae57d4640c31、SDK pin
7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467/681 文件/17 本地包、workspace locks
三件（40-hex 约定）、generator node2d-lower（034 构建，sha256 6d514b0a…）+
resource-meta（4d42517b…）+ runner autographics-authoring（e89083d3…）、
auto-lang 593c33480、rustc 1.98.0。根 example engine lock 保持
`engine-locks/auto-ui-006.json` 作为示例历史根身份；两 subentry 各自以
`variants.engine_lock` 选择 034 锁（g11 先例）。旧 006/005 锁面只降为历史，
不再被任何活入口消费；AG014 及其他 Demo 锁不跟升。

## 2. 作者面与生成

冻结三步 CLI（canonical spec §2）：`node2d-lower --profile
components-3d-presentation --entry <src>/<stem>.at --out <gen>/<stem>` →
`resource-meta --entry <src> --request … --out resources.json` → 同 lower 命令
`--resources resources.json` 出产品。entry 文件词干决定 closure 入口模块名与
document_id 后缀；再生必须经同一 CLI 字节等（identity.json 允许
provenance.product 出目录标签差异）。src 内资产按 URI 相对布局再材料化
（`assets/`、`uv/`、`assets/Textures/colormap.png`；字符 GLB 声明
`uri:Textures/colormap.png`），为只读副本并逐字节等同冻结原件；原始
`assets/` 目录不新增不改动（旧校验器的 exact 集合检查继续成立）。

- textures main/alt 唯一差异是 toggle 幅度（`0.8 - .cx` / `1.6 - .cx`），
  精确复现原 `x=amplitude*(tick%2)` 与 tick2 隐/tick3 复显；无假
  character/相机。
- animation main/alt 唯一差异是相位率（`phase + dt` / `+ dt * 2.0`）；运动、
  相机相对朝向、jump/grounded、clip 选择（idle1/walk2/air3 具名）、yaw 弧度、
  r40 球触发保持原值；生成输入面是单计费 `ag_actions_snapshot`（原 32 分支
  预算不变）。

## 3. 验收与收据

原 17 项（textures 9 + animation 8，`tools/gallery_g10a|g10b.py` ORACLES
逐字；重复名按 subentry 保留）在真 Auto/Host/GPU 单实例电池逐项成立
（`checks/g10_node3d/` = 034 交付 oracle 电池逐字移植；数学/阈值/轨迹不变；
产品面经 G10_NODE3D_* 环境解析）。驱动：`tools/verify_g10_node3d.py` ——
结构校验 → 专项作者夹具真实三步生成（frozen/missvis/neutral/extra-read +
altimage 字节替换）→ A→B 再生字节等控（identity mod provenance.product）→
cargo `--test-threads=1` 电池 → 精确 oracle 行映射 + 具名负控（neg_*）→
双收据 `previews/g10-textured-models/acceptance-node3d.json`（恰
g10/textures）与 `acceptance-node3d-b.json`（恰 g10/animation）。已交付的
034 持名①（共享 store 离屏互异待可出像素环境复核）按其收据继续持有，
本电池在对应 oracle detail 具名记录，非静默。

## 4. 包

`tools/verify_g10_node3d_packages.py` 双入口包电池：ZIP→A（manifest 摘要、
validate --all、17 项收据 re-bind、仅闭包三步再生×4 字节等、双入口
launch）→A→B 深路径（validate+re-bind+再生）→坏件族具名拒绝（作者源/生成
world/闭包副本/收据/034 锁 runner pin）→精确修复→同入口可用。
`tools/verify_packages.py --only g10` 走该专用路由；006 时代的
verify_g10a/b_packages 活包路由随迁移退役（005/006 runner 已消亡、旧 exact
锁禁止重建 pin；历史文件由测试哈希钉、冻结旧收据随包）。

## 5. 原件/预算保持

Kenney 上游 3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0、platform/coin/flag 原
GLB、colormap、character（7112f6a0…/87624B，8 节点、static/idle/walk/jump
四 ordinal、44 LINEAR、无 skin）、UV 探针（f9a8f156…/3692B + 非对称
6cc32916…/332B + checker-alt c2d29668…/279B）字节/URI/轨道不变；8 份按 SHA
许可文件与绑定 hash 保持。raw 并集恰 8 身份/150787B（≤32MiB）；closure id
内容寻址与原场景一致（47fc0bef/76657e13/239a4ea3/663f8482/6da9227e）。
