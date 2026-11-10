# AGE 综合示例：基础 UI、2D、3D 同应用（M2-10 / AG021 SD-01 交付）

Status: delivered（ag-examples PLAN-021 delivered `9afe257`；canonical 已落主，
来源/边界由 PLAN-024 于 2026-11-07 只读对账更新，PLAN-025 于同日把消费候选
重钉到 auto-ui `5a53b789`（含 PLAN-065/066）并完成去补槽；实际 SHA256 见 §6。
只描述实际交付并验证的示例与消费配方；不新增引擎能力，也不倒改
048/049/054/065/066 的归档与 canonical。）

## 0. 范围

`showcases/ui-2d-3d/` 是一个真实 Auto 应用：一个原生窗口里同时呈现基础 UI
控件（row/column/text/button）、二维图元与三维几何；区域可声明在 root def
与普通 `use` 组件内，随实例化获得独立身份；`if` 条件卸载整棵子树（含区域）
时其它实例/root 区域继续活跃。全部业务由 Auto `model/msg/on` 执行；Rust 仅
承担编译/平台控件与渲染/调度与输入适配。

- 消费引擎（PLAN-025 重钉）：auto-ui `5a53b789`，即 `PLAN-054` delivery +
  `PLAN-064` fix `9c13cca4` 之后叠加 `PLAN-065` `55c20a86`（≤2 文字槽生成修复）
  与 `PLAN-066` `5a53b789`（原生输入/碰撞/寿命）的 master tip；canonical
  `docs/specs/auto-graphics/node-mixed-regions-lifecycle.md`（sha256
  `4753cd65…`），auto-lang `30b396d72`，SDK `7b987ca8…`/681。
- 生成器：`node2d-lower --profile node-ui-mixed-regions`；产物 schema
  `autographics.node-ui-mixed-regions/2`；身份链 = 行为源 sha = ui.json
  `world_sha256` = identity 绑定。
- 本仓固定锁 `engine-locks/auto-ui-054.json`；公开入口
  `tools/run.py --engine <mixed_regions_window.exe>`（未修改的 054 交付窗口
  入口，metadata 驱动装配）。

## 1. 应用结构（实际交付）

| 文件 | 内容 |
|---|---|
| `src/main.at` | root `Showcase`：2 文字槽（count/clicks）+ 2 按钮（推进/复位）+ `view-2d layer2d` + `view-3d layer3d` + `Pair` |
| `src/pair.at` | 普通组件：两个同定义 `Dial` 实例（a/b），`if .show` 卸载 a 的整棵呈现；bool 文字槽（**2 槽**：按钮 + `text shown`） |
| `src/dial.at` | 普通组件：局部 `value`/`label` + 按钮 + `view-2d dial` 区域（点击回传自身状态） |
| `generated/mixed-regions/` | 提交产物：`ui.json`/`world.at`/`closure/`/`identity.json`（行为源 sha `59f954df…`，PLAN-025 去补槽后重生成） |

冻结形状（054 v2 + 065 生成修复）：实例 ≤8（root 计入）、元素 ≤32/def、文字/按钮共 4 槽
×64B/def、容器子 ≤8、队列 64、每回调 1000 steps/cumulative 100k；区域
≤4/def、场景元素 ≤8/区域、边长 ≤640；**活动区域全应用合计 ≤4**（本示例恰为
4：root 2 + Dial a/b 各 1；卸载 a 后 3，重挂回 4）。

## 2. 覆盖（G-M01..09 / M2-10）

| ID | 本示例证据 |
|---|---|
| G-M01 | 正常 Auto 模块/`use`/具名引用；冷再生 `ui.json`/`world.at`/`closure/` 逐字节一致；行为源 sha 身份链 |
| G-M02 | 一个真实 OS 窗口同帧呈现 UI 文字/按钮 + 2D 图元 + 3D 几何（非拼图/外窗） |
| G-M03 | root 按钮 → Auto 状态 → UI 文字 + 2D quad 位移（像素新旧址）+ 3D cylinder 投影位移 |
| G-M04 | `layer2d`/`layer3d` 点击各自回传 UI 点击计数且不动 root 计数；按钮消费不穿透；Tab/Enter 适配器映射存在，应用级焦点遍历/原生捕获属 D-02 pending（本包未宣称） |
| G-M05 | 两个同定义 `Dial` 实例点击 2:1 状态隔离；显式 step N 次 = N 次 owner 推进（root `Life.Tick`） |
| G-M06 | 真窗 resize 480×560→640×640 后重读真实布局继续路由；本机 DPI scale=2.0 全程 posted 坐标=逻辑×scale；第二真实 scale 与 DPI 真切换已由 AG026 双档原生会话实证（2026-11-10，2.0⇄2.5 同窗真实 ScaleFactorChanged；N5 resize 新位命中 0→1、N6 跨档 1→2+oob 不变、逻辑布局跨档不变<0.4px，见 §7） |
| G-M07 | `if .show` 卸载 Dial a 的呈现/区域：live 4→3、b 与 root 区域继续；重挂=新挂载代次、实例状态保留、旧代次事件具名拒绝；Stop/新 Run `stale_rejected=1` |
| G-M08 | 冷包 A→B：B 无生产者根冷建 generator/window、冷再生字节一致、消费 `--check`、真窗探针、改 Auto 源 world 变化、坏件拒绝→精确修复 |
| G-M09 | 旧九项同版矩阵与 `verify_m2_release` 扩展（见 §4） |

## 3. 验收入口与证据

- `python showcases/ui-2d-3d/tools/run.py --check`：产物 schema/行为源身份。
- `python showcases/ui-2d-3d/tools/verify.py --controls --engine-root <auto-ui@5a53b789>
  --generator <node2d-lower.exe> --engine <mixed_regions_window.exe> --out <scope>`：
  身份/冷再生/源变更/生成负控（边长/区域数/场景元素/文字槽/实例数）/消费负控
  （坏 world、schema 漂移、v1 产物拒收）/8 例离屏 GPU 契约（每例单进程）/
  真窗 posted 探针（12 击、隐藏→重挂、resize、空闲零 Tick、5 step、stale=1）/
  054 交付入口在其冻结夹具上的控制。回执 `previews/ui-2d-3d/acceptance.json`。
  默认 `--out` 为临时目录（PLAN-025 起不再写已删除的旧 scope）。
- `python showcases/ui-2d-3d/tools/package.py --controls --out <scope>`：
  B 侧冷建/冷再生/探针/改源/坏件证明；zip 身份入回执。

## 4. M2-10 与原九项对账（AG021 T-06）

- M2-10 = 一个真实 Auto 应用内 UI+2D+3D 组合、双向状态/事件、布局/输入/实例/
  生命周期、独立离线消费；本节 §2/§3 是其证据面。
- 原 M2-01..09 的最终同版集（PLAN-025 重钉）：全部活锁与 node-authoring REGISTRY
  重钉到 `5a53b789`（含 065/066；auto-lang `30b396d72`、SDK681、本机重建
  generator `d41f41d9…`/runner `71a95437…`/window `93f82722…`/resource_meta
  `615ff446…`）；22 入口/47 变体/两游戏分母不变；12 个 Gallery 包门 + 两游戏包
  + showcase 包已在候选上逐项重跑（PLAN-025 §9 T-06）。`verify_m2_release`
  扩为 87 checks（两类游戏收据 `runner.sha256` 与 showcase
  `identity.runner_sha256` 均绑定，H-12 闭）。
- legacy 子阶段按 D-03 具名不重跑，并逐项给当前等价入口（明细见 PLAN-024
  `docs/specs/auto-graphics/age-m1-obligations.md` H-05/H-08）：g11/2d
  002-era inspect（2D 链由冻结回执 101 源 hash + 每轮 `gallery validate`
  覆盖）；g03/3d 与 g08/3d 的历史 root-lock exact-binary（当前 027/027-r2
  入口实跑，历史文件仅 fingerprint）；g08/2d directed 019 battery（当前 B08
  收据在候选上重签；可选 `--engine-019` 补跑）；g04/g05 legacy schema/4 与
  021 链 fingerprint-only、021 launcher 缺失（g05/2d 由包门 live oracle 电池
  代 launcher）。以上均不 claim legacy Run，也不因缺口删项。
- 019 的六项具名 hold（OS20/34、M1 tag、同会话 final 史限、D-05 批门、旧
  runner、g05 冷冻锁）逐项保留 owner/关闭条件，不因本示例绿自动关闭。

## 5. 非范围与具名边界

- 054 冻结：区域内 If/Group/Instance、坐标载荷事件、float 场景绑定、node 级
  `view` 与 view-2d/3d 并存、UI 贴 3D 曲面、多窗口、跨实例父→子直接消息。
- 064 边界：character3d 的注册 solid 行无论可见性都阻挡（043 隐形平台板回归由
  PLAN-064 修复）；parked spawn 模板/隐藏非 solid 行不阻挡（以 `ag_char3_solid`
  注册为准）。本示例不使用 objects2d/3d spawn 模板。
- 应用级 Tab/Enter 焦点遍历、原生焦点捕获、DPI 真切换与 1000-step/100k 预算
  边界属于 D-02 手工/授权门或 054 canonical 的引擎级证据；本示例只记录
  posted 鼠标、离屏契约与生成器上限，不把适配器映射冒充为应用级验证。
- 本示例无自定义 2D/3D 资产通道（过程化图元 + Iced 内置字形），不新增第三方
  素材/许可。
- 原生 SendInput/焦点捕获/DPI 真切换是手工/授权门；posted 与离屏分层记录，
  不互相冒充。
- 054 v2 生成器曾对“恰 ≤2 文字/按钮槽的 def”生成未声明的 `*_ui_text_b_*`
  引用（会话编译错误）。auto-ui PLAN-065 交付 `55c20a86` 修复；PLAN-025 T-03
  已实际消费：`Pair` 去掉占位第三槽后为 2 槽（按钮 + bool 文字），冷再生/
  编译/运行/2:1 与显隐断言全绿（H-15 关闭），不再保留规避性文字。
- 同进程多 GPU host 的 teardown 在本机驱动偶发退出异常；契约测试按每例一进程
  隔离执行。PLAN-025 候选树实测 `host_lifetime_flow` 1/1（8 host×20 轮 + tail，
  无 AV）、`mixed_regions_lifecycle_flow` 7/7；50 进程同版基线首轮因启动材料未
  物化失败（含 1 例 `wgpu-core` `0xC0000409`），材料化复跑再出现 2 例同签名
  panic（g01[8]/g10[7]），最终 50/50 绿且实际 0 次重放；首红与重放均保留在案
  （不把进程级偶发写成无条件通过）。

## 6. 来源、对账与未闭边界（PLAN-024/025，2026-11-07）

- PLAN-021 交付时本文件实际 SHA256（归一行尾/Git blob）：
  `d54bb5342e89018752d1e058f5f852fff9f699c39fafa50524aa73eeb71dc911`。
  归档 PLAN-021 的 merge 收据 canonical SHA 栏为空；该交付值由 PLAN-024 核出并
  记录，不改归档。PLAN-024 本次对账更新后的落主哈希由 merge 收据记录，本文件
  不自指。PLAN-024 §4 记录的归档 021 主检出磁盘实读哈希
  `a23aaef4…` 是 CRLF 末行渲染（35082 B；§4 已加注），Git blob/LF 归一为
  `1663f515…`（35081 B）；复算须先声明编码。
- 本示例消费锁 `engine-locks/auto-ui-054.json`（PLAN-025 重钉）：engine/delivery
  `5a53b789`、auto-lang `30b396d72`、SDK681、generator `d41f41d9…`、
  window `93f82722…`、canonical（054）`4753cd65…`。收据
  `previews/ui-2d-3d/acceptance.json` 记录同一组 identity、8 个契约 case、
  posted 真窗探针与 054 交付入口控制；window runner 绑定已由 manifest 门核。
- 当前知识/来源差额统一登记在 PLAN-024
  `docs/specs/auto-graphics/age-m1-obligations.md`；本文件只保留本示例面。
  PLAN-025 已闭：H-12（gate 87 checks）、H-13（054 canonical `4753cd65…` 入锁）、
  H-15（去补槽）；H-09①（≤2 槽）与 H-09②（候选树寿命）已闭。
  **仍未闭**：H-01/H-07（应用级真实 Tab/Enter/焦点捕获、第二真实 DPI scale、
  clip/越界独立断言），以及 T-08 独立 final；因此本文件不构成 AGE M1-ready 声明。
- 原生 SendInput/置顶/抢焦点自动化仍受 2026-10-28 暂停政策约束；posted 与离屏
  分层记录，不互相冒充。手工 `--manual` 配方与 checker 在 PLAN-025 scope。


## 7. 原生双真实 DPI 与逐项语义实证（PLAN-026，2026-11-10）

H-07 的应用级部分已在本示例的真实窗口上实证关闭（债务登记见 `docs/plans/
debts.md` DEBT-001，状态 CLOSED）：

- **会话**：公司本机 MateView 物理屏，用户在场授权；UIA 操作系统设置管线真实
  切档 2.0⇄2.5（注册表路径无效已实测排除），同一窗口经历真实
  `ScaleFactorChanged`；run_id `m1-mixed-regions-1794279621-1`；runner
  `mixed_regions_window` `1d0bad67…` 自绑候选 C（auto-ui `4ebc51ce`）。
- **逐项人工语义（N1..N6，观察人 zhaop）**：N1 Tab+Enter 恰一次激活、N2 越界
  点击零变化、N3 失焦后旧焦点 Enter 不重放、N5 resize 后新位命中 0→1、N6 跨
  档重复 1→2+oob 不变（逻辑布局跨档不变 <0.4px 实测）。N4 原"离窗取消"文本与
  引擎 canonical"按下即派发"冲突，经 auto-ui/PLAN-076（交付 `8b4ff336`，
  SD-01/SD-02）codified：区域交互命中即派发不可撤回、N4 收窄为"空白区按下→
  离窗→窗外释放无激活无区域点击"；AG026 凭 append-only 重判门（原 fail 结论
  逐字保留、候选/交付双绑定）重判 N4=pass。
- **应用级 clip/越界**：UI071 离屏 oracle `m1_native_evidence_support` 9/9 +
  每档真窗 ROI 行核验（physical==logical×行 scale、scissor 在区域内、越界点击
  计数恒等）。
- **判读入口**：`tools/verify_age_m1_dpi_native.py --bundle <session-bundle>`
  168 检查全绿（controls 25 行灵敏度）；strict 消费=
  `verify_m1_acceptance --strict-milestone --dpi-native <bundle-checked>`。
- **边界**：空白区取消路径未在候选 C runner 上原生复现（由交付引擎回归 +
  UI076 原生会话覆盖，见 bundle `rejudgment.json` coverage_boundary）；
  posted/离屏分层不回改，本节不冒充 posted 层证据。上文 §5/§6 的"H-07 未闭"
  表述为 2026-11-07 历史快照，以本节为准。
