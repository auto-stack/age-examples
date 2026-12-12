---
plan_id: PLAN-049
status: archived
feature_name: AGE F1 旗舰赛车 Prism Coast Rally 商业切片级可玩化重塑
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 8
total_steps: 8
depends_on: [age-examples/PLAN-043, auto-ui/PLAN-191]
paired_with: [auto-ui/PLAN-191]
design_doc: ../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md
supersedes_spec_components: []
new_spec_components: []
touched_goals: [GOAL-008]
---

# PLAN-049: AGE F1 旗舰赛车 `arcade_rally_3d`（Prism Coast Rally）可玩化重塑

> **状态**：`archived 8/8`。按 [AGE 3D 旗舰示例可玩化攻坚路线图（Route A）](../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md) 立项，已与 [auto-ui/PLAN-191](../../../auto-ui/docs/plans/archive/191-age-f1-rally-vehicle-hud-and-audio-runtime.md) 协同验收通过、归档并合入 `master`。

---

## 实施任务（8/8）

- [x] **T1 — 宽阔海滨彩虹闭环赛道重设计** (`showcases/ai-3d-games/arcade_rally_3d/src/main.at`：9.6m 连续 trimesh + 护栏墙、彩虹高架桥拱、双补充加速带、看台、灯塔、热带岛屿与 Jumbotron)
- [x] **T2 — 高辨识度赛车资产、AI 对手涂装与 PBR 贴图升级** (`coral-arrow.glb`, `rival-azure.glb`, `rival-gold.glb`, `rival-emerald.glb`, `256x256` PBR PNG + `assets/LICENSE.md` + `showcase.json`)
- [x] **T3 — 完整三圈竞速闭环、发车倒计时与 3 AI 竞速逻辑** (`3-2-1-GO!` 起步、顺序检查点、3 台确定性 AI 对手、实时排名与 1.5s 出界归位)
- [x] **T4 — 街机漂移蓄力（Mini-Turbo）、粒子特效与镜头张力** (`drift_sparks`, `tail_flare`, `suspension_dust`, 蓝/橙两段 Mini-Turbo 与氮气推进)
- [x] **T5 — 移除假 3D 数码管，全面接入 `IcedSurface` Rally 2D HUD 与多通道音效** (删除全部 `digit_0_0..digit_2_6` 假方块，接入 7 通道离线 `.wav` 音效)
- [x] **T6 — 独立零参数 `.exe` 构建与便携目录打包** (`arcade-rally-3d.exe` + `game.json`)
- [x] **T7 — 玩法级自动化回归与关键帧截图验收** (`verify_f1_rally_playable.py` PASS + `verify_wave2_gate.py --controls` 15 paired states `max_channel_diff=0` 261.764s PASS)
- [x] **T8 — 独立复审、人工试玩确认、归档与合并清理**
