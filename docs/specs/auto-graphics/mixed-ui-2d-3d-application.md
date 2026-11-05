# AGE 综合示例：基础 UI、2D、3D 同应用（M2-10 / AG021 SD-01 候选）

Status: candidate（ag-examples PLAN-021 T-03..T-06 实测交付；本稿为
`docs/specs/auto-graphics/mixed-ui-2d-3d-application.md` 的 SD-01 候选文本，
merge 阶段按收据落位。只描述实际交付并验证的示例与消费配方；不新增引擎
能力，也不倒改 048/049/054 的归档与 canonical。）

## 0. 范围

`showcases/ui-2d-3d/` 是一个真实 Auto 应用：一个原生窗口里同时呈现基础 UI
控件（row/column/text/button）、二维图元与三维几何；区域可声明在 root def
与普通 `use` 组件内，随实例化获得独立身份；`if` 条件卸载整棵子树（含区域）
时其它实例/root 区域继续活跃。全部业务由 Auto `model/msg/on` 执行；Rust 仅
承担编译/平台控件与渲染/调度与输入适配。

- 消费引擎：auto-ui `PLAN-054` delivery + `PLAN-064` fix `9c13cca4`，canonical
  `docs/specs/auto-graphics/node-mixed-regions-lifecycle.md`（sha256
  `1278171c…`），auto-lang `30b396d72`，SDK `7b987ca8…`/681。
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
| `src/pair.at` | 普通组件：两个同定义 `Dial` 实例（a/b），`if .show` 卸载 a 的整棵呈现；bool 文字槽 |
| `src/dial.at` | 普通组件：局部 `value`/`label` + 按钮 + `view-2d dial` 区域（点击回传自身状态） |
| `generated/mixed-regions/` | 提交产物：`ui.json`/`world.at`/`closure/`/`identity.json`（行为源 sha `d2e6e4db…`） |

冻结形状（054 v2）：实例 ≤8（root 计入）、元素 ≤32/def、文字/按钮共 4 槽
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
| G-M06 | 真窗 resize 480×560→640×640 后重读真实布局继续路由；本机 DPI scale=2.0 全程 posted 坐标=逻辑×scale |
| G-M07 | `if .show` 卸载 Dial a 的呈现/区域：live 4→3、b 与 root 区域继续；重挂=新挂载代次、实例状态保留、旧代次事件具名拒绝；Stop/新 Run `stale_rejected=1` |
| G-M08 | 冷包 A→B：B 无生产者根冷建 generator/window、冷再生字节一致、消费 `--check`、真窗探针、改 Auto 源 world 变化、坏件拒绝→精确修复 |
| G-M09 | 旧九项同版矩阵与 `verify_m2_release` 扩展（见 §4） |

## 3. 验收入口与证据

- `python showcases/ui-2d-3d/tools/run.py --check`：产物 schema/行为源身份。
- `python showcases/ui-2d-3d/tools/verify.py --controls --engine-root <auto-ui@9c13cca4>
  --generator <node2d-lower.exe> --engine <mixed_regions_window.exe>`：
  身份/冷再生/源变更/生成负控（边长/区域数/场景元素/文字槽/实例数）/消费负控
  （坏 world、schema 漂移、v1 产物拒收）/8 例离屏 GPU 契约（每例单进程）/
  真窗 posted 探针（12 击、隐藏→重挂、resize、空闲零 Tick、5 step、stale=1）/
  054 交付入口在其冻结夹具上的控制。回执 `previews/ui-2d-3d/acceptance.json`。
- `python showcases/ui-2d-3d/tools/package.py --controls --out <scope>`：
  B 侧冷建/冷再生/探针/改源/坏件证明；zip 身份入回执。

## 4. M2-10 与原九项对账（AG021 T-06）

- M2-10 = 一个真实 Auto 应用内 UI+2D+3D 组合、双向状态/事件、布局/输入/实例/
  生命周期、独立离线消费；本节 §2/§3 是其证据面。
- 原 M2-01..09 的最终同版集：全部活锁与 node-authoring REGISTRY 重钉到
  `9c13cca4`（PLAN-064 修复后的 054 消费面；auto-lang `30b396d72`、SDK681、
  本机重建 generator/runner/resource_meta）；22 入口/47 变体/两游戏分母不变；
  12 个 Gallery 包门 + 两游戏包 + showcase 包已在候选上逐项重跑（见 PLAN-021
  §9 T-06 逐项表），仅 g11/2d 的 002-era legacy inspect 阶段按 D-03 具名不重跑
  （2D 链由每轮 validate 的冻结回执绑定覆盖）。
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
- 054 v2 生成器对“恰 ≤2 文字槽的 def”会生成未声明的 `*_ui_text_b_*` 引用
  （会话编译错误）；本示例 `Pair` 用 3 槽规避并具名报 054 owner，不作为隐藏
  行为或验收捷径。
- 同进程多 GPU host 的 teardown 在本机驱动偶发 AV；契约测试按每例一进程隔离
  执行，不把进程级不稳定写成测试通过。
