---
plan_id: PLAN-049
status: drafting
feature_name: AGE F1 旗舰赛车 Prism Coast Rally 商业切片级可玩化重塑
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 0
total_steps: 8
depends_on: [age-examples/PLAN-043, auto-ui/PLAN-191]
paired_with: [auto-ui/PLAN-191]
design_doc: ../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-049: AGE F1 旗舰赛车 `arcade_rally_3d`（Prism Coast Rally）可玩化重塑

> **状态**：`drafting 0/8`。按 [AGE 3D 旗舰示例可玩化攻坚路线图（Route A）](../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md) 立项，协同 [auto-ui/PLAN-191](../../../auto-ui/docs/plans/191-age-f1-rally-vehicle-hud-and-audio-runtime.md) 推进。目标是将当前“仅能绕小方框跑且靠 21 个 3D 方块充当数码管”的测试切片，重塑为**画面明快惊艳、漂移喷射爽快、带 3 台 AI 竞速对手与完整 2D HUD / 多声效闭环**的独立可玩 3D 赛车切片。实施前须在 `.worktree/plan-049` 工作树执行。

---

## 实施任务（0/8）

- [ ] **T1 — 宽阔海滨彩虹闭环赛道重设计** (`showcases/ai-3d-games/arcade_rally_3d/src/main.at`)
  - 将窄方框拼装小圈升级为畅快的 **Prism Coast** 海滨高架闭环赛道：加宽路面与连续过渡坡道、彩虹海滨跨海高架桥、1 处近道飞跃跳台、3 处地面箭头加速带（Boost Pads）与高对比红白弯心路肩（Curbs）。
  - 丰富赛道环境地标与视觉层次：发光起终点龙门架、弯道箭头指示牌、灯塔、棕榈树、沙滩与远海波光水体、观赛看台与灯柱（GPU Instancing 批量铺设）。

- [ ] **T2 — 高辨识度赛车资产、AI 对手涂装与 PBR 贴图升级** (`showcases/ai-3d-games/arcade_rally_3d/assets/`, `tools/generate_wave2_showcase_assets.py` 或新脚本)
  - 升级玩家跑车 `.glb` 模型：分离流线车身、尾翼、座舱玻璃、发光前大灯与刹车尾灯组、独立前轮转向/四轮滚动节点；
  - 生成或导入 3 台不同鲜艳涂装的 AI 对手跑车（红/蓝/金）及更高分辨率的海岸沥青、路肩条纹、沙滩、水面/拱门 PBR 贴图；
  - 全部资产严格离线存储，并在 `assets/LICENSE.md` 登记完整 CC0 / 程序化原创来源。

- [ ] **T3 — 完整三圈竞速闭环、发车倒计时与 3 AI 竞速逻辑** (`showcases/ai-3d-games/arcade_rally_3d/src/main.at`)
  - 实现 `3 - 2 - 1 - GO!` 发车倒计时（发车瞬间按住油门触发完美起步加速）；
  - 构建沿赛道中心线与多车道的 **3 台 AI 对手车**（平滑样条推进 + 超车偏移 + 适度橡皮筋难度平衡）；
  - 实现防切弯顺序检查点校验、实时 `1st / 4` 排名计算、出界/翻车 1.5 秒自动归位到最近安全检查点、以及 3 圈冲线完赛与最佳单圈记录。

- [ ] **T4 — 街机漂移蓄力（Mini-Turbo）、粒子特效与镜头张力** (`showcases/ai-3d-games/arcade_rally_3d/src/main.at`)
  - 接入 `PLAN-191` 的漂移手刹与氮气物理：长按 `Space`/`Shift` 过弯进入漂移状态，按持续角速度蓄力 Tier 1（蓝色火花）→ Tier 2（橙色火花），松开触发 Mini-Turbo 瞬间喷射；过加速带或按 `E` 消耗氮气触发强加速；
  - 配齐 Billboard 轮胎烟雾、漂移蓝/橙火花、尾气氮气焰（HDR Bloom）、碰撞火花粒子，并联动追尾相机侧倾与高速 FOV 拉扯。

- [ ] **T5 — 移除假 3D 数码管，全面接入 `IcedSurface` Rally 2D HUD 与多通道音效** (`showcases/ai-3d-games/arcade_rally_3d/src/main.at`, `game.json`, `assets/*.wav`)
  - 彻底删除 `main.at` 中 `digit_0_0..digit_2_6` 与 `boost_backplate` 等 3D 方块假 HUD；
  - 配置 `game.json` 启用 `"hud": "rally"`，同步写入速度、圈数、名次、漂移蓄力、氮气、小地图坐标与圈速状态；
  - 补全离线合成/CC0 多通道 `.wav` 音效包：引擎转速循环（`drive_loop`）、轮胎漂移摩擦（`drift_loop`）、氮气喷射（`boost`）、倒计时提示音（`countdown`）、检查点/过圈提示（`checkpoint`）、碰撞闷响（`collision`）、冲线欢呼（`finish`）。

- [ ] **T6 — 独立零参数 `.exe` 构建与便携目录打包** (`showcases/ai-3d-games/arcade_rally_3d/`)
  - 使用包含 `PLAN-191` 改动的 release `age-3d-window.exe` 重打包 `arcade-rally-3d.exe` 与 `game.json`、`assets/`、`src/`，确保用户直接双击或零参数运行 `arcade-rally-3d.exe` 即可开跑。

- [ ] **T7 — 玩法级自动化回归与关键帧截图验收** (`tools/verify_f1_rally_playable.py`, `tools/verify_wave2_gate.py`)
  - 新增 `tools/verify_f1_rally_playable.py`：实际启动 `arcade-rally-3d.exe`，依次驱动**发车倒计时完成 → 直道加速 → 手刹漂移蓄力 → 释放 Mini-Turbo 喷射 → 检查点推进与圈速变化 → 出界/R 复位重启**，验证画面像素持续变化、无卡死/panic，并保存各关键阶段实机截图供人工直观查验；
  - 确认现有 `verify_wave2_gate.py --controls` 回归不退化（若其内含针对旧 `arcade_rally_3d` 像素/控件的断言，按新可玩版同步更新且不降低 AV/AC/A2R 三端对齐标准）。

- [ ] **T8 — 独立复审、人工试玩确认、归档与合并清理**
  - 完成独立复审清单并汇总实机截图报告；
  - 归档本 Plan 至 `docs/plans/archived/`，更新 `docs/plans/README.md`，合并至 `master` 并清理 `.worktree/plan-049`。
