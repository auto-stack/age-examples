# Gallery 精灵与帧动画入口 Node 作者形式（ag-examples PLAN-010）

Status: delivered by ag-examples PLAN-010 r1（实现/验收提交见计划归档收据；本文件
只描述实际交付并在本仓验证的内容消费，不声称任何未实现的引擎能力；引擎侧
typed 图像/帧/sprite 端口定义见 auto-ui 仓 `node2d-sprites-and-frame-animation`
Spec，本仓是其固定内容消费者）。

## 0. 范围

G09 两入口（`g09/atlas`、`g09/character`）的活源从 PLAN-002 时代的根级
sprites2d 直写脚本（`atlas/main.at`、`character/main.at` 的 `ag_char_bind` /
`ag_sprite_frame` / `ag_action_held` 整数动作槽）迁移到固定 auto-ui/PLAN-022
交付（consumer commit c6aa63a，source-build 锁
`engine-locks/auto-ui-022.json`）的 sprites-2d 作者形式：作者维护
`{atlas,character}/src/*.at`（普通 `use` 模块、组件局部
`model/view-2d/on`、`image2d.png` typed 图像 + `frame2d.at` 具名帧表、
`character2d` 叶子 `image:`/`frame:`/`flip:` 绑定），`generated/<variant>/`
（scene/6 + world.at + identity.json + closure/ + assets/<sha>.png）只由
锁定的 `node2d-lower --profile sprites-2d`（generator sha256 32dfb5de…）
再生成，手改被 scene/identity/closure 多重绑定拒绝。其中
`assets/<sha>.png` 是加载器规范布局的产品字节：与本仓其余 generated 产物
不同，这四份 PNG（sha 即文件名，与 src/assets 副本和 CC0 许可逐字节绑定）
作为交付内容入库（gitignore 例外，沿 auto-ui 022 上游同样提交参考产品），
新检出免物化即可 validate/launch。历史根级
`scene.agscene` + `main.at`/`main-alt.at`（计划 §4 冻结的 raw SHA）与
002 时代回执按原字节成为历史，不再是活入口源；example 级锁保持 004 消费者
形状不动（g12 同型），两个 subentry 的 `variants.engine_lock` 逐字节选择
022 锁。

每个入口两个显式声明变体（不增分母，12 逻辑项/22 入口净增 0）：`main`
（默认）与 `alt`，仅 cadence 不同（atlas phase wrap >5→>2、character run
phase wrap >1→>2），运动逐值相同（C07 实测）。

## 1. 原 18 项与新链映射

原 verify_g09 十八项 oracle 名称逐字保留（9 atlas + 9 character；计划 §5.3
逐字清单），由 `checks/node2d_sprites/gallery_runtime.rs` +
`tools/verify_node2d_sprites.py` 执行，回执
`previews/g09-sprites-and-frames/acceptance-node2d-sprites{,-b}.json`（每
subentry 恰一 receipt 文件、恰 9 个 required oracle、runner sha ==
022 锁 pin）。逐项关闭条件：

- A01（main frame/flip 左右像素）：初始 [0,0,32,32] 不翻转；held Right 一
  tick 后 frame [32,0,32,32] + flip，左/右采样 [28,176,204]/[246,104,32]
  （对独立 PNG 解码）。
- A02（透明边界下 underlay）：精灵透明边界在 GPU 采样到黑色 underlay
  [0,0,0,255]（声明序即绘制序）。
- A03（半 alpha CPU/GPU 合成）：源 [255,255,255,128] 像素经独立
  linear-light 合成与 GPU 采样容差 3 吻合。
- A04（alt 同 tick cadence）：同输入同 tick，alt frame [64,0,32,32] +
  flip，左/右 [132,56,214]/[224,52,126]。
- A05（flip 负控）：`flip: 0` 固定夹具在同一 oracle 下左右颜色对调被拒。
- A06/A07（typed slot 重生/旧代）：render2d spawn→frame 写（generation 1、
  [64,0] flip）→despawn/respawn（generation 2、文档默认帧恢复）→旧 token
  写具名 fault 33、last-good 保持。
- A08/C06（Pause/Step/Stop/Save/reopen/fresh）：暂停零推进、中性 Step 恰
  一 tick、Stop 恢复文档默认 sprite、重开新 Run tick0 + 默认帧。
- A09（alpha 负控）：harness 重编码不透明高光 PNG（场景资产身份同步改写）
  后同一像素 oracle 拒绝原期望、吻合 [255,255,255,255]。
- C01/C02/C05（idle/run/facing、jump/fall/land、碰撞/相机）：五姿态帧选择
  与原 vy 时序逐值（jump 5.0/speed 2.0/gravity 9.0/clearance 0.002）、
  follow camera bounds x[0,30] y[-4,12] 视口 12x8、右行 120 tick 停于
  platform 西缘（<4.0）。
- C03（五姿态 GPU 像素）：idle/run-a/run-b/jump/fall 具名点 × 独立解码 ×
  线性合成 × 容差 3 全吻合。
- C04（旧 capture 负控）：idle 采样冒充 run-a 必须失配。
- C07（main/alt 同运动）：相同输入三 tick 位置逐值相同（<1e-5）、仅帧
  cadence 不同（main [32,0] vs alt [64,0] 中段帧）。
- C08（错空中姿态负控）：上升选 run-a 的夹具被 GPU 像素 oracle 拒绝。
- C09（32/33 预算）：character 31 + 1 pad 读恰过 32 池；再 +1 第 33 计费
  具名 fault 10（QueryBudget）。

另列具名控制（不抵扣 18 项）：pair 组件状态隔离（同定义双实例独立
phase/pose/flip 共享 PNG）、runtime 越界 ordinal→退化矩形→具名 fault 42
（last-good 保持）、v04 20 轮 owner fresh（tick0/空槽/文档默认 sprite/
场景绑定字节稳定/共享 PNG 重生后仍渲染）、v06 world+资产一字节损坏→载入
具名拒绝→精确恢复→绿 Run。

## 2. 准入与身份

沿 008/009 消费合同：subentry `variants` 显式选择
`engine-locks/auto-ui-022.json` + 各自 `acceptance_receipt`；
`node_authoring` 注册表 `g09/atlas`/`g09/character` 条目逐字节 pin
锁/交付/generator/runner（runner sha256 4d41e176…，prepare_sdk
--from-snapshot 的 681 文件受检版本化快照）；任何被用 src 变化使身份失效，
需逐字节再生与重验收。alt 产品由 `src/main-alt.at` 直降（entry stem 喂
document_id `plan022-sprites-2d-main[-alt]` 与 closure 根名，world 字节
不受 stem 影响——实测）。单包（`verify_packages --only g09`，模块
`verify_g09_node2d_packages`）携带两入口全部 src/四产品/原 PNG/manifest/
配方/CC0/022 锁/历史 004 锁/两 node2d 回执/002 历史回执/
checks/node2d_sprites（含 7 个具名负控夹具）/工具/单测/过滤 catalog 与逐
文件 manifest；A→B 后 22 oracle ×2 真跑、四变体公开 CLI launch、closure
冷再生逐字节、六类坏件拒绝→精确恢复、错误 runner/未声明变体拒绝；历史
根级文件与 002 回执指纹逐字节保持（004-era runner 不重建，legacy 不做实际
Run 主张，gap 具名、不豁免不删项）。

## 3. provenance

本文件由 ag-examples PLAN-010 T-06 建立：实现/验收证据链见 `docs/plans/
archived/010-…md` §9（T-02 固定 consumer 先证 11/11 再生 + 6 负控 + 冷
A→B 11/11 + pinned-engine GPU flow 22 行 0 失败；T-05 本仓 22 oracle 0
失败 ×3 轮 + 8 次公开 launch；`verify_g09_node2d_packages` A→B 全组）；
内容复用边界沿本仓 `gallery-node2d-basics.md`/`gallery-node2d-queries.md`
与 auto-ui 仓 node2d sprites Spec，不在本文件重述。
