---
plan_id: PLAN-043
status: archived
feature_name: AGE Wave 2 收口门（二）：轨道 B 物理/FPS 综合游戏复刻与 W2 AV/AC/A2R 三端总验收
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-040, age-examples/PLAN-041, age-examples/PLAN-042, auto-ui/PLAN-178]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/wave2-closing-gate-and-track-b-games.md]
touched_goals: [GOAL-008]
---

# PLAN-043：AGE Wave 2 收口门（二）：轨道 B 物理/FPS 综合游戏复刻与 W2 AV/AC/A2R 三端总验收

## 0. 变更摘要

2026-12-10 `r2` 修订（`drafting` / `0/10`，尚未创建工作树、编写游戏源码或运行门禁）：依据 [AGE 3D 旗舰示例游戏演进路线图](../../../../auto-ui/docs/design/autographics/age-3d-flagship-games-roadmap.md) 已冻结的 `D-01 = B`（阳光海滨彩虹赛道）与 `D-02`（直接在 Wave 2 `PLAN-043` 按旗舰标准落地，保留旧 `neon_tunnel_runner` 不删除），将原两款轨道 B 游戏升级对齐至 Stage 1（高速 3D 赛车漂移）与 Stage 2（CS 枪感 × Quake 立体机动 FPS）旗舰规格。

参照 Wave 1 收口门 [PLAN-036](036-age-w1-closing-gate-track-b-and-three-backend.md) 成功范式，固定消费 [auto-ui/PLAN-178](../../../../auto-ui/docs/plans/archive/178-age-w2-ac-a2r-three-backend-parity.md) 与轨道 A 三批内容 `PLAN-040/041/042`，完成 **Wave 2 轨道 B 社区 AI 3D 游戏综合复刻 + 全套 W2 能力 AV / AC / A2R 三端总验收**。

## 1. 目标

1. **落地 2 款 Wave 2 轨道 B 旗舰级可玩 3D 游戏（`showcases/ai-3d-games/`，同时完整保留旧 `neon_tunnel_runner` 不删除）**——均配置 `game.json` 支持零参数独立 `.exe` 直启与完整交互 HUD：
   * **Stage 2 旗舰 `arena_fps_bot`（立体战术竞技场 FPS — CS 枪感 × Quake 立体机动）**：融合 CS（明朗阳光建筑几何、掩体对枪、精致第一人称枪模 Viewmodel 后坐力）与 Quake III / `OpenArena` / `Xonotic` 立体多层空间及 **Jump Pad 能量跳板**高空 360° 拉枪体验；整合 `FirstPerson` 指针锁定视角、`rapier3d` `characterController3d`（台阶/斜坡/跳跃/跳板触发）、射线命中与投射弹丸判定、`particleEmitter3d` 枪口火花与击中爆炸粒子，以及硬表面战术机甲/带骨骼动画 CC0 巡逻机器人靶标。
   * **Stage 1 旗舰 `arcade_rally_3d`（高速 3D 赛车漂移 — 阳光海滨彩虹赛道，`D-01 = B`）**：参考《马力欧赛车》/`SuperTuxKart` 明快全年龄视觉（晴朗蓝天碧海、彩虹/海滨高架大坡道、鲜艳刚体车漆与四轮独立转向/滚动、加速带），整合 `rapier3d` `vehicleController3d` 四轮悬架与漂移手感、带甩尾侧倾（Roll）与氮气动态 FOV 拉宽的阻尼 `Follow` 相机、跳台坡道 Trigger 检查点计时与尘埃/刹车火花/氮气尾焰 Billboard 粒子 + HDR Bloom。
2. **建立 Wave 2 统一三端总门禁 `tools/verify_wave2_gate.py --controls`**：
   * 覆盖 `W2-1`、`W2-2`、`W2-3` 代表性跨切例及 2 款轨道 B 游戏多交互姿态在 **AV / AC（`--ac-modules` + `--ac-load`）/ A2R（`--a2r-modules` + `--a2r-load`）** 下的逐像素（`max_channel_diff <= 2`）与物理 witness 一致性对比。
   * 执行 AC/A2R 收据篡改与缺失预编译目录负向控制、回归 `verify_threejs_w2_1..3 --controls`（13 个 W2 轨道 A 例）、`verify_wave1_gate.py --controls`（Wave 1 三端 15 例 + `neon_tunnel_runner`）与 `tools/gallery.py validate --all`（严格保持 `r187_full_coverage_count = 0 / 621`）。

## 2. 架构方案

目录组织：
* `showcases/ai-3d-games/arena_fps_bot/`（`src/`, `assets/` 原创 CC0 骨骼模型/贴图, `game.json`, `showcase.json`, `README.md`）
* `showcases/ai-3d-games/arcade_rally_3d/`（`src/`, `assets/`, `game.json`, `showcase.json`, `README.md`）
* `tools/verify_wave2_gate.py`（复用 `verify_wave1_gate.py` 架构，并行调度代表例、轨道 B 游戏多态、负控与回归套）

## 3. 需求分析与锚定来源

* **基线身份**：`age-examples@2153756`。
* **锚定参考**：
  * [AGE 3D 旗舰示例游戏演进路线图](../../../../auto-ui/docs/design/autographics/age-3d-flagship-games-roadmap.md)（`r2`，已冻结 Stage 1 `D-01 = B` 阳光海滨彩虹赛道与 `D-02` 直接纳入 Wave 2 `PLAN-043` 旗舰标准落地、保留 `neon_tunnel_runner`）。
  * Three.js r187 `#1 / games_fps`（冻结 SHA256 `693a33bedc395d5a5b3f9f08108c9d14df8604db30e3cdcf47ebbc501b399cc3`）与 `SuperTuxKart` / `Urban Terror` / `OpenArena` 等开源 MIT/CC0 玩法规格（严禁搬运外部无许可模型或贴图）。
  * 直接继承 `PLAN-037..039` 沉淀的 `age-3d-window` 零参数 `game.json` 直启与 `.gitignore` `*.exe` 约定，两款游戏均可开箱即玩。

## 4. 验收标准

| AC | owner_stage | 可观察关闭条件 | 对应验证 |
|---|---|---|---|
| AC-01 | work | `arena_fps_bot` 与 `arcade_rally_3d` 均使用纯 Auto + 原创 CC0 离线资产实现完整闭环玩法，支持 `game.json` 零参数 `.exe` 启动与 `Restart` | T-02..T-04 |
| AC-02 | work | `verify_wave2_gate.py --controls` 验证 W2-1/2/3 代表例与两款轨道 B 游戏在 AV / AC / A2R（含 `--ac-load`/`--a2r-load`）渲染 `max_channel_diff <= 2` | T-05/T-06 |
| AC-03 | work | 负控（AC/A2R 收据篡改、缺失加载目录）精确拒止；`verify_threejs_w2_1..3`、`verify_wave1_gate.py` 及 `gallery.py validate --all`（`0 / 621`）全绿 | T-06 |
| AC-04 | work | 撰写 `docs/specs/auto-graphics/wave2-closing-gate-and-track-b-games.md` 并干净提交 `ag-043` 工作树 | T-07 |
| AC-05 | review | 独立只读 `research` 子代理复审 `PASS` | T-08 |
| AC-06 | merge | `--ff-only` 合入 `master`、主仓复跑 `verify_wave2_gate.py --controls` 通过，归档并更新索引与路线图，清理 `ag-043` | T-09/T-10 |

## 5. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | `auto-ui/PLAN-178` 与 `PLAN-040..042` 均已归档 | 创建 `D:\autostack\.wt\ag-043`（`plan-ag-043-dev`），锁定 `release/age-scene-player.exe` 与 `release/age-3d-window.exe` | AC-01 | [x] |
| T-02 | work | T-01 | 为 `arena_fps_bot` 与 `arcade_rally_3d` 生成离线 CC0 资产（贴图/骨骼靶标）与 `game.json`/`showcase.json` | AC-01 | [x] |
| T-03 | work | T-02 | 编写 `arena_fps_bot` 与 `arcade_rally_3d` 完整可玩 Auto 源码并冒烟验证桌面试玩与爆炸/物理/拾取体验 | AC-01 | [x] |
| T-04 | work | T-03 | 用 `age-3d-window.exe` 验证两款游戏零参数实窗交互与 `Restart` 状态复位 | AC-01 | [x] |
| T-05 | work | T-04 | 编写 `tools/verify_wave2_gate.py`（W2 代表例 + 游戏多态 AV/AC/A2R + 负控 + W1/W2 全回归） | AC-02/03 | [x] |
| T-06 | work | T-05 | 执行 `python tools/verify_wave2_gate.py --controls` 全绿通过 | AC-02/03 | [x] |
| T-07 | work | T-06 | 撰写 `wave2-closing-gate-and-track-b-games.md` Spec 并干净提交工作树 | AC-04 | [x] |
| T-08 | review | T-07 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-05 | [x] |
| T-09 | merge | T-08 pass | `--ff-only` 合入 `age-examples` `master` 并在主仓复跑 `verify_wave2_gate.py --controls` | AC-06 | [x] |
| T-10 | merge | T-09 | 归档 `PLAN-043`、更新索引与路线图（标记 Wave 2 里程碑完成），清理 `ag-043` 工作树与分支 | AC-06 | [x] |

预定唯一工作树：`D:\autostack\.wt\ag-043`（分支 `plan-ag-043-dev`，尚未创建）。

## 6. 执行记录

T-01 冻结合约 r2 与旗舰路线图，保留原创资产、赛车海滨主题与旧隧道游戏的既定决策。前置 PLAN-040、041、042 与 178 已归档。工作树 C:/Users/zhaop/.codex/worktrees/ag-043/age-examples，基线 c45aff681b643172099a2dfbd7a58e6301237214，分支 codex/ag-043-wave2-closing-gate。批准 Plan Git blob eca527c18ae54cd33613fda85ee0d208d3fdf9d4。

发行工具及两份运行支持库已校验，发行副本与精确身份在 D:/autostack/plan-artifacts/age-examples-043/engine-lock.json。播放器 SHA-256 0AAEF3405B437F4A97B246E0D45D6C25A3869D16EA7F14850A8AFDD32C084414，窗口 SHA-256 DAB2354AAF73F16FC53FDE54441AF340E6722AC8B8ABDE82C4EF1CC612C7B6EE。

T-02 两款独立游戏说明和 CC0 素材清单已生成。原创新车模型包含车体、座舱、扰流板等五种材质。机器人模型使用八关节与 Idle、Patrol、Stagger 三段动作，纹理和粒子图均离线生成。用冻结发行播放器在 AV 下实测了两份作者组合。

T-03 作者场景实测发现上一发行中独立移动的第一人称相机无法跟随 Rapier 角色。使用两个配套工作树补齐角色相机锚定、跟随车辆朝向与横滚、带独立深度的相机空间图形、传感器速度和事件粒子。两款游戏逻辑仍由 Auto 源声明并验证。配套 Rust 源码、规范和固定组证明随候选验收。

T-03 两款纯 Auto 游戏实现已提交。竞技场三次射线命中结束回合，右键弹丸的 Sensor 命中和 24 粒子爆发通过，跳板将角色抬至 3.572399 米，第一人称相机同步偏移。赛车四段检查点实测顺序正确，速度由 6.0 增至 15.170731 米/秒，加速尾焰 36 粒子。腾空帧为 3.608889 米且四轮离地，制动转向的四轮取向不同。离线音效新增 CC0 校验。

T-04 发行候选构建中。开发版 Windows 私有桌面已验证两个零参数入口、按键行动及 R 重置。修订后的高 DPI 截图证据中，FPS 移动和重置相对初帧平均 RGB 差分别为 5.5529 和 0.0380，赛车为 10.9435 和 2.3897。早期复跑收据保留了截图取样和进程句柄修正。

T-05 门禁草案已运行 14 个三端状态。基线判据已校对：同轴离地的两只轮子在对称姿态可以同转角，分别验证几何位置和制动转向轮转动。AC/A2R 四项负控均具名拒绝且保持已有文件。Wave 1 与三批轨道 A 控制正在重跑。

T-04 冻结发行构建 1753.480003 秒。AutoUI e1d4889bda72893b05e663fe6d51f3d35ce3bedf，AutoLang 9b59d8f4bf6485a8e86d1412edc986710c55a5fd。播放器 SHA-256 CD7CD5D5DF3757969CB7893A10A8F090D49FDF20ED22A930E3A07F71729FF7CB，窗口 SHA-256 771896B53937022B1021E463D88DFDAF66209D0EE749939761166BAEBC9D4DF5。去掉开发工具环境变量后，两个本地游戏均以零参数在 Windows 实窗进入，约 1.404 秒与 1.199 秒。实际窗口接受射击、移动及重置并正常退出，收据保存在 windows-release-candidate。

T-05 14 个游戏与示例状态已完成 AV/AC/A2R 预备及冷载对照，开发版的 42 张配对 PNG 字节一致。四条收据篡改及空目录负控均按具名诊断拒绝并保留已有输出。W2-1..3 三批控制分别耗时 9.876、10.877、6.650 秒，全通过。W1 调试版组合的一次 V-POINTS 实测 10.047 秒，超出既有 10 秒门槛；发行候选保持原限额重跑。T-06 正在执行发行工具的完整总门禁。

T-06 发行播放器全门禁 254.148000 秒通过。14 个状态共 42 张三端配对 PNG 的最大通道差均为 0，交互、物理、特效见证相同。四项负控全保旧输出，CC0 素材十件逐一验哈希。Wave 1 三端门禁 173.503288 秒通过，Wave 2 三批轨道 A 控制分别为 5.863988、5.908832 和 5.156113 秒。Gallery 0.853552 秒通过，冻结计数 0 / 621。前次开发版 W1 计时超出保持原收据，本轮释放环境与原门槛下通过。

T-07 实施及三份规范冻结，补齐已审用例的源/资产、场景能力、真实控制、预编译收据和错误身份。Scope 为批准 r2 blob eca527c18ae54cd33613fda85ee0d208d3fdf9d4。待 T-08 独立只读复审。

T-08 首轮 needs_fix，弹丸门禁需要调用实际发射路径，并明确确认竞技场回合与赛车圈时完成。修订采用与实窗共用的发射事务，校验离轴方向、实体碰撞和第四发命中后墙。完整圈与漏过港区对照在同一区域分别测出 194 和 0 个计时灯像素。修订播放器和窗口构建 119.811906 秒。

T-06 修订发行门禁用时 246.750949 秒，15 组交互状态的 AV/AC/A2R 最大像素差 0，104 份配对文件见证一致，四项负控保留原输出。Wave 1 与三批 Wave 2 轨道 A 分别 169.897453、5.483044、5.884901、5.054013 秒，全通过。Gallery 0.822563 秒，0 / 621。两份修订发行窗体分别在 0.897533 和 0.999608 秒出现，并接受输入、重置和正常关闭。

T-08 定向独立复审 PASS。绑定 Examples 71cc241485ec8f4ac37574f3d950f2b460d57e5d、AutoUI d1d8d84d9858bfe536e70a21ff24b72531cad2d8、AutoLang 9b59d8f4bf6485a8e86d1412edc986710c55a5fd。AutoLang 机械重基到只有 Plan 记录变化的 4657403ae9376189e312955f18138fdd532324b3，候选为 63d640a61add7e9e42a10b0ae6fbcdf1b10fd4e2，range-diff 等价且规范 blob 一致。修订播放器 SHA-256 3AD88089C0E183C8C93E2FC13549C5761B6D62DFF6AF42E371CF2CFA65A95352，窗口 SHA-256 266A2C17E94034363B5B4153C07EC94259F382F7047118AA3B8F811B71A29659。[独立终审](../../reviews/043-age-w2-closing-gate-track-b-and-three-backend.md)

T-09 覆盖源、AV、原生、A2X 和 lowering 的明确并集已在冻结语言候选上开始显式准备。组超时、Linux 排除与运行时配置沿用仓库固定义。快进合入、默认分支发行和复验仍待。

## 交付收据

T-09 三仓 `--ff-only` 到主线。

- `auto-lang` `63d640a61add7e9e42a10b0ae6fbcdf1b10fd4e2`。
- `auto-ui` `d1d8d84d9858bfe536e70a21ff24b72531cad2d8`。
- `age-examples` `c1eb367984c81977768a01cf0e24c7ade1b9ae67`。

主仓 `verify_wave2_gate.py --controls` 312.955 秒通过，15 组状态三端最大像素通道差 0，四项负控、Wave 1、13 个 Wave 2 轨道 A 示例与 Gallery 通过，r187 完整覆盖 0 / 621。两款 Windows 发行零参数启动、输入、重置与退出已复验。AutoLang 固定组原始结果和存量差异详见交付报告。

T-10 归档计划并更新索引、增强路线图与旗舰路线图。工作树与材料清理在归档后以独立收据落档。

[交付报告](../../reports/043-age-w2-closing-gate-track-b-and-three-backend.md) · [独立复审](../../reviews/043-age-w2-closing-gate-track-b-and-three-backend.md)。

### 清理完成

归档提交 `8f55b939f19a9dcbb26ff81fc30e6cb8b6bb542c`。增强及旗舰路线图提交 `7326173006d69525b53cb1f15d76c2c03f169d5f`。三个已合入工作树均通过新鲜路径守卫后移除，三个开发分支及空组目录已移除。

计划工作材料的 23631 个文件、12678546110 字节从活动材料目录移入 Windows 回收站。已校验两款主仓游戏启动器及发行播放器、窗口文件的 SHA-256。主仓发行、复盘及基线证据保留在注册归档 `age-examples-043-fixed-and-release.zip`，SHA-256 `26de7955266f968b3fbec59a46b87cfe20f37b9b7ca7ac3b030d8ebe4b22176d`。固定组 5068 项都有终态，21 项已有失败待对应维护计划处理。
