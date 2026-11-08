# 完整G3三维平台探索收集游戏 platformer-3d（ag-examples PLAN-016）

Status: delivered by ag-examples PLAN-016 r1（交付提交见归档收据；只描述
实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧能力
定义见 auto-ui 仓 `node3d-audio-hud-composition` Spec（交付 5903839e，
Spec sha d7272516a359f56e…；final review pass 绑定 d0635873/r1，其同实现
会话限制按034先例如实记录、不声称独立上下文pass），本仓是其固定内容
消费者。）

## 0. 范围

`games/platformer-3d/` 是独立公共项目（非 Gallery 入口，不进 22 入口锁，
与 examples/ 互不计入对方验收分母）：一个普通 Auto 程序承载原 G3-01..08
完整玩法——固定关卡/输入/参数、相机相对四向移动/单跳/地墙顶支撑、三币
一次收集、危险与坠落失败、集齐抵终点获胜、终局 fresh Enter 新一局、
idle/walk/jump 与朝向、jump/land/coin 一次声音、n/3 与胜败 HUD。作者面 =
`use`/`node`/`model`/`view-3d`/`msg`/`on` 与 components3d 块
（presentation3d 的 audio/cue/hud、objects3d/triggers 池、character3d、
camera3d），无 Rust 玩法、无作者数字 slot/pair/scene ID、无私有运行入口。

消费 `engine-locks/auto-ui-035.json`：engine commit/delivery 5903839e、
canonical Spec sha d7272516a359f56e…、SDK 7b987ca8 钉/681 文件/17 包
（钉 git 对象不可达时自交付提交内 sdk/frozen 受检快照
prepare_sdk --from-snapshot 恢复并 --verify-only PASS；不换 tip）、依赖
auto-lang 8717bd5d3（同组 sibling，SDK 快照投影源）；generator
node2d-lower（`--profile components-3d-audio-hud`，构建 sha256
d9aefc02…）+ resource_meta（构建 sha256 6f93bef9…）+ runner
autographics-authoring（构建 sha256 447b5114…）。identity = commits +
rustc 而非 PE 字节；任何被消费 src 模块变化都使产物失效，再生必须经
三步链字节一致（identity.json 仅 provenance.product 外目录标签可不同）。

## 1. 作者组织（八状态节点、三同定义 Coin、生成骨架分工）

恰八个有状态 Node：Game（根）+ Player + 三个同定义 Coin + Hazard + Goal +
Boundary；Platform 视图节点、Marker/静态资源与模板行不占状态槽。根 model
声明 `taken`（0..3 计数，HUD slot0 text_field）与 `status`（0=Playing/
1=Won/2=Failed，HUD slot1 text_fn status_text）与批次句柄 b1/b2/b3/bn；
Player 局部声明 grounded/vy/phase/yaw/moving/was_air/ended，msg
Move(float)/Frozen/Ended；Coin 局部声明 h/alive/vx/vy/vz，msg Hit。三币
同一定义、身份隔离：各自 spawn 的 Marker 实例携带 bind（sphere 0.55），
根经 `events.snapshot()`（≤1/回调）+ pair 索引消费触发事件，整批
`objects.despawn_batch`（1..3 句柄一批 1 credit）销毁并按 .b1/.b2/.b3
回发 `Hit()`——视觉隐藏（交付的叶 visible `.alive` 绑定）与对象死亡同时
发生，不是只隐藏；句柄随批销毁，重复触发不可能。

生成骨架（components-3d-audio-hud 冻结面）拥有：Tick 前置恰一次
`ag_actions_snapshot` 输入包、kind=0 收口 bundle（姿态+四槽 HUD，整体
1 credit）、恰 5 行声音缓冲（第 5 行 n=5 送具名 fault 51）、终局 fresh
Enter（hero.Move 先于 status 门——ended 轮询顺序是交付事实；
`round.request()` 建新 Run）。运动/clip/相位/朝向/声音选择/计分/胜败/
新局全部为作者 Auto：`refs.body.move3d`（26 credits）/`grounded`、
`camera3d.forward_x/right_z/yaw` 相机相对合成、`clips.hero_glb.idle/walk/
jump` + `refs.body.pose(clip,phase,1,yaw)`（0 额外计费）、`sfx.play`。

## 2. 原关卡合同（逐值冻结）

dt=1/60、x/z 水平 y 向上（auto-lang m2 矩阵行53）：spawn(2,1,2)、角色
sweep 半 (.4,.5,.4)；平台 [0,8]/[10,18]/[20,28]×y[-1,0]×z[0,8]；危险
[14,16]×[0,1]×[3,5]；坑/越界失败 y<-4；三币 (4,1,4)/(12,1,2)/(24,1,4)、
终点 (26,1,6)、设计触发半径 0.5（记录于 src/assets/level.json）；speed 4/
gravity 20/jump 8/clearance 0.002；相机初始距离 8、距离夹 [4,12]、俯仰夹
[15°,75°]，左拖环绕、滚轮缩放，输入相对相机水平朝向、对角归一；WASD/
方向键、空格、终局 Enter；失焦清输入；仅 Playing 可移动跳跃，结束后
fresh Enter 新局，重复按键不跨局。两个 2 单位间隙由单跳跨越（空中无二段）。

引擎事实适配（035 Spec §6，均已具名验证）：圆柱皆角色 sweep 盒
（visible 无关）→ 平台碰撞 = 隐形 solid 圆柱（恰原 AABB），危险 =
隐形标记 + sphere 1.2；坑失败无 y 读取口（交付角色面仅 move3d/grounded/
support）→ 每间隙一枚覆盖标记（r=4.0 @ (9,-3.5,4)/(19,-3.5,4)，z 0..8
全覆盖；行走者 ≥4.24、跳跃者 >4.28 恒不触发，坠落者 mid-fall 必触发）；
model3d 叶皆物理盒 → 币 GLB 视觉半宽 ≥0.17 使 0.55 球先于盒面触发（实测
盒面 z=3.52 先于球，驱动该适配），收集后视觉停放场外；goal 旗帜为物理盒
→ win 判定 = 作者 taken==3 门控的 goal_hit（fire 球 1.8，设计半径 0.5 为
level.json 契约）；币视觉位置/可见 = 交付的动态叶面（`present` 需 def 有
Life.Tick、位置表达式限 model 成员）。

## 3. 资源、许可与验证闭包

原件 9 件逐件锁（src/assets/manifest.json，origin/SHA256/byte_length/
license）：Kenney 提交 3fa8a04b…（character.glb 7112f6a0…/87624B 四clip
8node/44LINEAR/337sample 无skin；platform 13352B/coin 22124B/flag 13276B/
colormap 10108B 原 `Textures/colormap.png` URI 闭包保留，不烘焙替代碰撞
物；CC0，LICENSE-Kenney.txt 随包）；共享声bank b0b740dc…/90060B
（44100Hz/2ch/22504帧，权威 span jump[0,7403)/coin[7403,20046)/
land[20046,22504)——035 早期名称顺序笔误以 §5.6 订正为准，CC0）；Lilita
字体 4444c236…/26828B + OFL/RFN 31d45880…/4391B。输入算术 263372B 不是
decoded/GPU/ZIP 实测；原预算（32 计费池/物理写/8状态8slot8pair/128行/
mesh512/raw 8 身份/CPU·GPU 64MiB/动画域/4 声请求 8voice 8cue/HUD 四槽
32·128/字体 atlas 域）全部保持不抬；最高合法分支实测 31/32（收集 Tick），
超预算具名拒绝由变异 extrawrite 验证为红。

验证闭包（V-S01..S06 → checks/platformer3d_runtime.rs + tools/
verify_game3d.py）：锁身份门（runner/generator/resource_meta 字节 = 锁钉、
SDK681）；三步链冷再生逐字节 + 注释独立 + 静态负控（改名 taken 具名拒绝）；
骨架 pin 与禁构；真 Host 电池 = 接线（boot/rest/相机相对走/一次收集/
jump cue 边沿/void 失败/冻结/fresh Enter 重开/GPU capture 非空）、胜路线
三币逐币恰一 cue + 双跳双落 cue + goal 3/3 门控胜 + 每请求 PCM 位精确
（独立 Mixer 重渲染，i16 lsb=0）、hazard 失败路线、早终点不胜（G3-04）、
单跳 f32 逐 tick 轨迹 oracle（弧中连按不再冲量）、20 轮 fresh Run/Stop
churn（旧 Run 事件/句柄隔离、voices/run 归零、真实 native PCM nonzero）、
坏件（零字节/单字节翻转）具名拒绝→精确恢复→同入口再绿、保存关开
（版本化闭包 save → 搬迁 → 重开 → 真玩再收集）、SaveAs 第二路径再开绿、
共享工具 `gallery.py validate --all` 保持绿（游戏不计入口）。命名变异
探针 6 具：gravity30（隙1坠坑）、speed6（首收集 Tick 位移）、winatfirst
（首币即胜）、nodespawn（同币重计）、wronghud（HUD init 失同步）、
extrawrite（超 32 池故障）——全部真红。

## 4. 证据边界与交付身份

本仓证据 = 真实 Host 窗口面 GPU capture/真实 native PCM
（audio_snapshot nonzero）与 f32/f64 独立 oracle；声学与人工走查、OS 焦
点自动化不在本 Plan AC 内，受限项按 D-03 具名 pending 不静默删除；034
持名保留①（离屏像素/共享 store GPU 互异）适用性已具名（游戏 AC 走真实
Host 窗口面，035 flow 已证该面 GPU/HUD/PCM），owner=auto-ui，继续按其归
档收据持有。离线包（tools/package_game3d.py）：ZIP 含作者闭包/原件/许可/
冻结关卡/锁/工具/引擎源闭包（driver/AGP/pilot/dialect/compiler + lang
crates + frozen SDK snapshot）；B 侧无生产者树/target/网络：冷建三工具、
三步链冷再生字节一致、冷物化 SDK 构 runner、`--inspect` 公开启动
（closure_verified true）、接线与 hazard 路线真 Run、坏件具名拒绝→恢复→
再绿；压前/压后真实尺寸入 package-proof.json。本 Spec 为 SD-01 候选，
merge 落 canonical；M2 统一最终版本/全 Gallery 里程碑另阶段，不因本游戏
交付而声称 M2 完成。

## 5. Windows 便携二进制发行（ag-examples PLAN-028 增补）

本游戏另交付**二进制便携发行候选**（与上述源码重建闭包不同制品类）：
`platformer-3d-windows-x64-<build-id>.zip`，解压双击 `Platformer3D.exe`
即玩（无 Rust/Python/源码/网络）。包身份、布局、运行时复结合同、QA 证据
类与边界统一见 `docs/specs/games/windows-portable-release.md`（SD-01；
本节只记本游戏事实）。

- player.json：`{schema: age-game-player/1, game_id: platformer-3d,
  scene: data/scene.agscene, profile: components3d, display: {title:
  "Platformer 3D（立体平台）", 1600×800}}`。
- 内容闭包 = 原 G3 玩法/资源（sha 不变）；3D 闭包 8 modules + 7 assets
  （4×GLB + colormap 106cf02e… + 字体 + 音bank；GLB 外部纹理经 scene
  资产表 closure.images 一并入包）。
- 实测证据（plan-028 scope 留档）：结构/隔离/七类负控+修复再启动/
  内置 QA 链（失败线→死亡冻结判据→Enter 重开→orbit+滚轮 zoom→设备
  PCM）/胜线真实输入驱动（oracle 腿公式调度回放：三币+两跳+目标旗，
  HUD 3/3→Won 冻结→fresh Enter 0/3+exit 0，2026-11-08）。
- 本节不改变既有身份；发行候选不冒称 M1/M2 签章。
