# 完整2D平台游戏 platformer-2d（ag-examples PLAN-014）

Status: delivered by ag-examples PLAN-014 r2（工作树交付提交见归档收据；
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧
能力定义见 auto-ui 仓 `node2d-full-game-composition` Spec（交付 a8c04d22，
Spec sha ffbb5752…；独立上下文 final review pass 绑定 c98aeec7/r2），
本仓是其固定内容消费者。）

## 0. 范围

`games/platformer-2d/` 是独立公共项目（非 Gallery 入口，不进 22 入口锁，
与 examples/ 互不计入对方验收分母）：一个普通 Auto 程序承载原 G2-01..09
完整玩法——固定关卡/输入/参数、三币/敌人/目标、idle/run/jump/fall 与朝向、
jump/coin 一次声音、n/3 与胜败 HUD、失败/获胜后 fresh Enter 新一局。作者
面 = `use`/`node`/`model`/`view-2d`/`msg`/`on Life.Tick` 与 components2d
块（audio/cue/hud/trigger/patrol/atlas），无 Rust 玩法、无作者数字
slot/pair/scene ID、无私有运行入口。

消费 `engine-locks/auto-ui-032.json`：engine commit/delivery a8c04d22、
canonical Spec sha ffbb5752…、SDK 7b987ca8/681 文件/17 包、依赖 auto-lang
835816fa3；generator node2d-lower（`--profile components-2d-runtime`，构建
sha256 da3de31a…）、runner autographics-authoring（构建 sha256
2bf7cb0c…）。identity = commits + rustc 而非 PE 字节；任何被消费 src 模块
变化都使产物失效，再生必须经该生成器字节一致（identity.json 仅
provenance.product 外目录标签可不同）。

## 1. 作者组织（八状态节点、三同定义 Shard、生成骨架分工）

恰八个有状态 Node：Game（根）+ Hero + Crawler + 三个同定义 Shard + Gate +
Brink；纯 terrain 固体与六个模板行不占状态槽。根 model 恰声明 profile
冻结的 `state`（0=Playing/1=Won/2=Failed；生成的巡逻门与终局 Enter 读它）
与计数 `coins`；角色定义 Hero 恰声明冻结的 `pose`（0 idle/1 run/2 rise/
3 fall）与 `facing`（1 右/-1 左）。Shard 的 `present` 局部字段既是触发
guard 又是一次性收集状态，`obj.despawn(.handle)` 单元素批销毁（1 credit），
不是只隐藏。数值参数（出生坐标、材质）经 node 参数与 resources 模块具名
绑定；Hero 的位解码/姿态选择在本地纯 helper（snap_axis/snap_jump/
pose_for）。

生成骨架（components-2d-runtime 冻结面）拥有：每回调恰一次
`ag_actions_snapshot` 存 `r_snap`（`input.snapshot()` 读缓存）、整 Tick
事件快照 poll（pair→接收者 + 作者 guard）、Crawler 连续巡逻（Playing 态
每回调恰一次 `ag_object_move`，区间 11..17/y 0.5/速度 1）、终局 fresh
Enter（`r_state != 0` 且 pressed N → `ag_round_request`）与 kind=0 收口
bundle（四帧 + flip + ≤4 声音 + 四槽 HUD，整体 1 credit）。冻结根字段
ord/np/p0..p3/snap 与生成 fn 名（sfx_play/cmp_*）为保留名。

## 2. 原关卡合同（逐值冻结）

dt=1/60、x 右/y 上、bounds x[0,30]/y[-4,12]；spawn(2,1)、角色半宽
(.4,.5)；地面 x[0,8]/[10,18]/[20,30]×y[-1,0]，平台 x[12,15]/y[1,1.25]，
墙 x0/30、顶 y10、坑 fail y=-3（隐藏 Brink 区 x[8,20]）；shard
(4,1)/(13,2.25)/(24,1) 半径 0.5，gate(28,1) 半径 0.5；speed4、gravity20、
jump8、clearance .002；相机 12×8 跟随夹界 (0,-4,30,12)。场景 14 行
（角色 + 七固体 + 六模板）；模板停放在 x=-30 且不进 solid；level.json
（src/assets/）是这些数值的独立数据源，oracle 以其对照生成 scene 行与
生成 world 的 SoA 行。

九项行为合同（G2-01..09）与区分反例逐项沿原样本：真实输入→位移（释放
停止、blur 无遗留）、接地一次跳（空中再按无二跳）、地墙顶阻挡与坑败、
三币各首次+1 且真销毁（不能只 hide）、敌人连续巡逻端点折返且接触失败
（收集不停敌人）、集齐到目标胜/未齐不胜/终局 fresh Enter 新 Run、相机
跟随夹界、帧与朝向对应真实状态（透明空图/错帧/反朝向负控）、每事件恰一
次声音与 n/3 终局 HUD（重声/漏声/错计数负控）。预算：walk tick 31
（+1 恰 32 池、+2 具名 fault 10）、collect tick 恰 32（+1 在首次收集
具名 fault 10）为 oracle 双钉；音画计同一个公共池，不得为过门少运动/
少事件/静音。声音在原 jump/coin 一次事件一次之外，将共享 bank 既有
span 显式标注为 fanfare/defeat 终局线索（同 bank、零新增音频字节、收口
bundle ≤4 行 1 credit，胜路线 oracle 钉 defeat=0）——沿引擎 032 冻结 G2
夹具的同构 cue 面，不是新增胜败音效资产。

## 3. 资源、许可与验证闭包

- `src/assets/hero-atlas.png`：本游戏原创 128×32 四帧（32×32，idle/run/
  rise/fall 依次 x=0/32/64/96），由 `tools/make_atlas.py` 确定性派生
  （sha256 23ae4032…，帧两两字节不同、非全透明），配方随包。
- `src/assets/jbl-sfx.wav`：共享受检声音 bank 的字节等值副本
  （b0b740dc…，90060B/44100Hz/2ch/22504 帧；pickup[0,7403)/
  fanfare[7403,20046)/defeat[20046,22504)/leap[0,7403)），
  `LICENSE-sfx.txt`（字节等值 bank-license）随包。
- `src/assets/LilitaOne-Regular.ttf` + `LICENSE-LilitaOne.txt`：Lilita
  One（OFL/RFN），字节等值受检副本（4444c236…/31d45880…）；OFL 许可文本
  同时是 components2d audio 块消费的 license 文件并进 scene HUD 许可。
- `manifest.json` 逐项记录原始来源/许可/路径/字节/SHA/像素尺寸/decoded
  内存/配方；`level.json` 记录冻结关卡与规则。

## 4. 验证与交付身份

`python games/platformer-2d/tools/verify_game2d.py --controls --engine …
--generator … --engine-root …`（新路径 CLI）：引擎身份门（锁三钉）、冷再生
字节一致、注释独立性（LF 保持）、缺根 state 具名拒绝、骨架 pin/ban、
六具名语义变异探针（gravity30/speed6/winatfirst/misscoin/wrongframe/
resound 全部行为分歧）与 oracle 电池（checks/platformer_runtime.rs，经
pinned driver+AGP 物化适配器单实例）：VM 胜路线 + 32 池预算钉 + 败线
（敌触/坑）+ Won 冻结 + Enter 请求；真实 Host GPU 帧/flip/HUD 字形/敌
巡逻像素/相机夹位与揭示、PCM 经真 mixer 逐位等于 bank×gain、胜路线 +
fresh Run（计数/状态/出生点/tick 基复位、6 实例复原）、坏件拒收→精确
恢复→再 Run。凭证 = previews/platformer-2d/acceptance.json（仅事实）。

公开启动 = `autographics-authoring --inspect
games/platformer-2d/generated/platformer/scene.agscene`（闭包校验真实加载
+ Host 渲染）。`python games/platformer-2d/tools/package_game2d.py
--controls --out … --engine-root … --lang-root …` 构建完整离线 ZIP（游戏
闭包 + 引擎源闭包 + 冻结 SDK 快照 + 许可/配方/操作说明）并在无生产者
树/target/网络的 B 证明：冷建生成器、冷再生字节一致、冷物化 SDK 构建
runner、公开启动、胜/败/重开真 Run、坏件具名拒绝→恢复→同入口再 Run。

游戏交付不冒称整个 M2 完成；引擎能力与价目不在此改写，缺口回引擎规划。

## 5. Windows 便携二进制发行（ag-examples PLAN-028 增补）

本游戏另交付**二进制便携发行候选**（与上述源码重建闭包不同制品类）：
`platformer-2d-windows-x64-<build-id>.zip`，解压双击 `Platformer2D.exe`
即玩（无 Rust/Python/源码/网络）。包身份、布局、运行时复结合同、QA 证据
类与边界统一见 `docs/specs/games/windows-portable-release.md`（SD-01；
本节只记本游戏事实）。

- player.json：`{schema: age-game-player/1, game_id: platformer-2d,
  scene: data/scene.agscene, profile: components2d, display: {title:
  "Platformer 2D（平台跳跃）", 1600×760}}`。
- 内容闭包 = 本 Spec §1..3 的原玩法/资源（sha 不变；打包完整性断言
  逐资产 sha 与 identity closure/scene 引用对账）；2D 闭包 8 modules +
  4 assets（图集 23ae4032…、音bank b0b740dc…、字体 4444c236…、
  LilitaOne 许可 31d45880…）。
- 实测证据（plan-028 scope 留档）：结构/隔离（净化 env、外部 cwd、
  中文+空格路径、只读根）/七类负控具名拒绝+精确修复再启动/内置 QA 链
  （失败线→Enter 重开→resize 自恢复→设备 PCM）/胜线真实输入驱动
  （oracle 胜路线冻结物理调度回放：跳台+三币+门+Won 冻结+fresh Enter
  0/3+exit 0，2026-11-08）。
- 本节不改变 §0..4 的任何已交身份；发行候选不冒称 M1/M2 签章。
