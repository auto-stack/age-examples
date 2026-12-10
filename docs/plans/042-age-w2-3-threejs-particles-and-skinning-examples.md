---
plan_id: PLAN-042
status: drafting
feature_name: AGE W2-3 Three.js Billboard 粒子与骨骼蒙皮/变形官方示例复刻（轨道 A 第六批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [age-examples/PLAN-040, auto-ui/PLAN-177]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w2-3-particles-skinning.md]
touched_goals: [GOAL-008]
---

# PLAN-042：AGE W2-3 Three.js Billboard 粒子与骨骼蒙皮/变形官方示例复刻（轨道 A 第六批）

## 0. 变更摘要

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、生成离线 `.glb`/纹理、编写示例或运行脚本。

作为 [auto-ui/PLAN-177](../../../auto-ui/docs/plans/177-age-w2-3-billboard-particles-and-skinned-mesh.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 **`W2-3` 对应的 4 个 Three.js r187 粒子与骨骼动画官方示例复刻及自有 CC0 离线资产闭包**。

## 1. 目标

固定消费 `auto-ui/PLAN-177` 交付的 `IF-AGE-GFX-AV/W2-3`（`particleEmitter3d` 与 glTF `SkinnedMesh` + 多 Clip 混合 + Morph Targets），用地道 Auto/AGE 完成 4 例轨道 A 复刻：

1. `webgl_points_billboards`
2. `webgpu_particles`
3. `webgl_animation_skinning_blending`
4. `webgl_animation_skinning_morph`

严格遵循离线许可边界：使用纯 stdlib Python 生成**原创 CC0 粒子精灵 PNG（星光/光晕/烟雾）**与**原创 CC0 程序化构建的多骨骼双足/机械体带蒙皮与 Morph Target `.glb` 资产**（记录完整 SHA-256 资产清单，严禁未经许可搬运 Three.js `Soldier.glb` / `RobotExpressive.glb`）。配套 `tools/verify_threejs_w2_3.py --backend av --controls`。

## 2. 架构方案

目录组织：
* `examples/threejs/webgl_points_billboards/`
* `examples/threejs/webgpu_particles/`
* `examples/threejs/webgl_animation_skinning_blending/`
* `examples/threejs/webgl_animation_skinning_morph/`
* `tools/generate_threejs_w2_3_assets.py`（确定性离线 CC0 粒子贴图 + 带骨骼权重/动画剪辑/Morph Target 的 `.glb` 生成器）

## 3. 需求分析与 r187 冻结条目核对

* **基线身份**：`age-examples@2153756`；冻结目录来源 [threejs-r187-coverage.md](../design/threejs-r187-coverage.md)。

| r187 ID | 冻结入口 SHA256 | r187 核心机制 | AGE W2-3 AV 复刻边界 |
|---|---|---|---|
| `#190 / webgl_points_billboards` | `c26f1566bc4a027afd79202f6caee8abe3079cd6037fda281bf31c69f19f6faf` | 大规模精灵纹理点云 + `Orbit` 旋转视角始终正面朝向相机 | `particleEmitter3d`（`1000+` Billboard 静态/漂浮粒子，`draw_calls == 1`）+ `Orbit` 视角对比 + 原创 CC0 柔光精灵图 |
| `#131 / webgpu_particles` | `e3958d85a426462311b58543c95ff62a32eaf8faa98f1d35563c24a86624699d` | 烟雾/火焰粒子生命周期尺寸变化、透明/相加混合与上升重力曲线 | 双 `particleEmitter3d`（火焰 `additive` + 烟雾 `alpha`）+ `postfx3d` HDR Bloom 协同 |
| `#2 / webgl_animation_skinning_blending` | `f258936939ce2940dad1f8f21e6a9fba70edea5dd4a7327a51e93c77b113d8f8` | 骨骼角色多动画（`Idle`/`Walk`/`Run`）权重混合与平滑 Cross-Fade | 自研 CC0 多关节人偶 `.glb` + `model3d`（`clip` / `blend_to` / `blend_weight` / `time_scale`）+ 交互切换消息 |
| `#5 / webgl_animation_skinning_morph` | `f91f205125aba93ca5c248415c96f68366a410e68a41b0aa601e8cb89de46e1a` | 骨骼动画 + Morph Target 表情/形态变形混合 | 自研 CC0 骨骼+Morph 机器人 `.glb` + 按键/消息触发形态变形权重变换 |

## 4. 测试与 Oracle 设计

`python tools/verify_threejs_w2_3.py --backend av --controls --out <scope>`：

| Case ID | 覆盖目标 | 验证内容与独立 Oracle |
|---|---|---|
| `V-COVER` | 目录与资产许可 | 校验 4 例 r187 SHA256、自研 GLB/PNG SHA256 与 CC0 许可清单、`gallery.py validate --all`（`12/22/6`） |
| `V-BILLBOARD` | `webgl_points_billboards` | 相机旋转 `90°` 前后均呈现完整面向相机方形精灵轮廓，`draw_calls == 1`，零退化成侧边线 |
| `V-PARTICLES` | `webgpu_particles` | `t=0.2s` 与 `t=1.2s` 粒子升空、尺寸与亮度演化；确定性 `seed` 同帧哈希完全可复现 |
| `V-SKIN-BLEND` | `webgl_animation_skinning_blending` | 切换 `Idle` -> `Walk` 与 `blend_weight`（`0.0`/`0.5`/`1.0`）四肢轮廓像素明显不同且无骨架折断 |
| `V-SKIN-MORPH` | `webgl_animation_skinning_morph` | 驱动 `morph_weights` `0.0 -> 1.0` 后头部/躯干几何 ROI 按预期变形；`time_scale = 0.0` 冻结帧一致 |
| `V-RECOVER-COLD` | 负控恢复与冷跑 | 超 `16,384` 粒子、越界 Morph/缺失 GLB 准确报错保旧；仓外中文+空格路径冷跑与主仓同哈希 |

## 5. 规范增量与验收标准

* **规范增量（`SD-01`）**：新增 `docs/specs/auto-graphics/threejs-w2-3-particles-skinning.md`，记录自研 CC0 GLB/PNG 资产生成配方、4 例 Oracle 阈值及保留边界（如用原创 CC0 蒙皮模型替代外部专有角色资产），严格保持 `r187_full_coverage_count = 0 / 621`。
* **验收标准（AC-01..AC-07）**：固定消费 `PLAN-177`；全部 4 例与自有资产离线生成并通过独立 Oracle 与负控；Wave 1 + `PLAN-040` + `gallery.py` 零回归；独立 `research` 复审 `PASS` 后 `--ff-only` 合入归档。

## 6. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | `PLAN-177` 落主及用户授权 | 创建 `D:\autostack\.wt\ag-042`（`plan-ag-042-dev`），核对 `PLAN-177` 产物与 r187 清单 | AC-01 | [ ] |
| T-02 | work | T-01 | 编写 `tools/generate_threejs_w2_3_assets.py` 并生成确定性 CC0 粒子贴图与带骨骼/Morph `.glb` | AC-01/02 | [ ] |
| T-03 | work | T-02 | 编写 `webgl_points_billboards`、`webgpu_particles`、`webgl_animation_skinning_blending`、`webgl_animation_skinning_morph` | AC-02 | [ ] |
| T-04 | work | T-03 | 编写 `tools/verify_threejs_w2_3.py` 并运行全部粒子/骨骼/变形 Oracle | AC-03 | [ ] |
| T-05 | work | T-04 | 运行负控恢复、仓外冷跑、W1/W2-1/`gallery.py` 回归 | AC-04 | [ ] |
| T-06 | work | T-05 | 起草 `SD-01` Spec 与资产许可清单并干净提交工作树 | AC-05 | [ ] |
| T-07 | review | T-06 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 主仓复跑并 `--ff-only` 合入 `master` | AC-07 | [ ] |
| T-09 | merge | T-08 | 沉淀 Spec、更新索引与路线图并归档至 `archived/042` | AC-07 | [ ] |
| T-10 | merge | T-09 | 清理 `ag-042` 工作树、分支与临时验证目录 | AC-07 | [ ] |

预定唯一工作树：`D:\autostack\.wt\ag-042`（分支 `plan-ag-042-dev`，尚未创建）。
