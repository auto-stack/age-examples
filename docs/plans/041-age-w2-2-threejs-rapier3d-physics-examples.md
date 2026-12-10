---
plan_id: PLAN-041
status: drafting
feature_name: AGE W2-2 Three.js Rapier3D 物理官方示例复刻（轨道 A 第五批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 0
total_steps: 10
depends_on: [age-examples/PLAN-040, auto-ui/PLAN-176]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w2-2-rapier3d-physics.md]
touched_goals: [GOAL-008]
---

# PLAN-041：AGE W2-2 Three.js Rapier3D 物理官方示例复刻（轨道 A 第五批）

## 0. 变更摘要

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、编写示例或运行脚本。

作为 [auto-ui/PLAN-176](../../../auto-ui/docs/plans/176-age-w2-2-rapier3d-physics-service.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 **`W2-2` 对应的 4 个 Three.js r187 Rapier3D 官方物理示例复刻与确定性 Oracle**。

## 1. 目标

固定消费 `auto-ui/PLAN-176` 交付的 `IF-AGE-GFX-AV/W2-2`（`physicsWorld3d`、`rigidBody3d`、`collider3d`、`characterController3d`、`vehicleController3d`），完成 4 例轨道 A 复刻：

1. `physics_rapier_basic`
2. `physics_rapier_instancing`
3. `physics_rapier_character_controller`
4. `physics_rapier_vehicle_controller`

配套独立验证脚本 `tools/verify_threejs_w2_2.py --backend av --controls --out <scope>`，验证自由落体/碰撞堆叠、256+ 实例物理同步 `draw_calls == 1`、斜坡/台阶角色运动、四轮悬架载具转向、Trigger 触发、确定性重复回放、负控与零回归。

## 2. 架构方案

目录组织：
* `examples/threejs/physics_rapier_basic/`
* `examples/threejs/physics_rapier_instancing/`
* `examples/threejs/physics_rapier_character_controller/`
* `examples/threejs/physics_rapier_vehicle_controller/`

全程序化几何与离线棋盘格 PBR 地面纹理（`CC0-1.0`），通过 `age-scene-player --physics` 输出帧像素与物理刚体/角色/载具状态 `witness` JSON，并由 Python Oracle 校验运动轨迹物理规律与重复确定性。

## 3. 需求分析与 r187 冻结条目核对

* **基线身份**：`age-examples@2153756`；冻结目录来源 [threejs-r187-coverage.md](../design/threejs-r187-coverage.md)。

| r187 ID | 冻结入口 SHA256 | r187 核心机制 | AGE W2-2 AV 复刻边界 |
|---|---|---|---|
| `#8 / physics_rapier_basic` | `20698a5545e896b7a119706e9d1d1a571d7f0fd6c3c0dadff8bc4d2334bcf6ca` | 地板 + 堆叠箱体/球体自由落体与碰撞反弹 | `physicsWorld3d` + `rigidBody3d` + `collider3d`（含倾斜下落与堆叠静止检查） |
| `#9 / physics_rapier_instancing` | `79a21e85873bcc8eaf3a14118dd81c5bf4120927c72f4d05ae3aa6a22933d524` | 实例化盒/球从高处落下随机堆叠与周期重生 | `instancedMesh` + 批量 `dynamic` 刚体同步，`draw_calls == 1` |
| `#11 / physics_rapier_character_controller` | `6668411b03d10da6d200635d86969d26b8ea64c47cd42f803ce5fe97420a5ac3` | 第一/三视角胶囊体角色走斜坡、上台阶、跳跃与碰撞推进 | `characterController3d` + `Follow` 相机 + Trigger 传感器区提示 |
| `#12 / physics_rapier_vehicle_controller` | `d29b84fde42702b3ea3b66121dcd6c78bc32568817c2d8e4e1cc1f7bef5d6737` | 四轮悬架射线载具在斜坡地面行驶、转弯、刹车 | `vehicleController3d` + 底盘与 4 轮分离建模 + `Follow` 相机 |

## 4. 测试与 Oracle 设计

`python tools/verify_threejs_w2_2.py --backend av --controls --out <scope>`：

| Case ID | 覆盖目标 | 验证内容与独立 Oracle |
|---|---|---|
| `V-COVER` | 目录与资产 | 核对 4 例 r187 SHA256、离线 CC0 纹理清单、W2-1/W1/`gallery.py` 零回归 |
| `V-PHYS-BASIC` | `physics_rapier_basic` | 验证箱体从 `y > 0` 自由下落至地面上方 `y = half_height` 稳定静止（无穿地）、重跑同帧像素哈希零差异 |
| `V-PHYS-INST` | `physics_rapier_instancing` | 256+ 实例落下后多帧位置方差减小并停在地面上，`draw_calls == 1` |
| `V-PHYS-CHAR` | `physics_rapier_character_controller` | 注入前进与跳跃输入，角色沿斜坡 `y` 升高且踩入 Sensor 区域触发 HUD/状态翻转，撞墙滑移不卡穿 |
| `V-PHYS-VEH` | `physics_rapier_vehicle_controller` | 油门前进位置增量 `> 0`、左转 `yaw` 偏转符合右手法则、车身四轮紧贴坡面不下陷 |
| `V-RECOVER-COLD` | 负控恢复与冷跑 | 负碰撞尺寸/超刚体数报错保旧；仓外中文+空格目录离线冷跑确定性哈希一致 |

## 5. 规范增量与验收标准

* **规范增量（`SD-01`）**：新增 `docs/specs/auto-graphics/threejs-w2-2-rapier3d-physics.md`，记录 4 例物理场景配方、确定性步长/Oracle 阈值与保留差异，严格保持 `r187_full_coverage_count = 0 / 621`。
* **验收标准（AC-01..AC-07）**：固定消费 `PLAN-176`；4 例全部运行并通过独立物理/像素/确定性 Oracle 与负控；Wave 1 + `PLAN-040` + `gallery.py` 零回归；独立 `research` 复审 `PASS` 后 `--ff-only` 合入归档。

## 6. 实施步骤

| T | owner_stage | 前置 | 动作 / 交付 | AC | 状态 |
|---|---|---|---|---|---|
| T-01 | work | `PLAN-176` 落主及用户授权 | 创建 `D:\autostack\.wt\ag-041`（`plan-ag-041-dev`），冻结 4 例 r187 清单与 `PLAN-176` 产物 | AC-01 | [ ] |
| T-02 | work | T-01 | 生成离线 CC0 棋盘测试纹理并编写 `physics_rapier_basic` / `physics_rapier_instancing` | AC-02 | [ ] |
| T-03 | work | T-01 | 编写 `physics_rapier_character_controller` 与 `physics_rapier_vehicle_controller` | AC-02 | [ ] |
| T-04 | work | T-02/03 | 编写 `tools/verify_threejs_w2_2.py` 并运行全部物理轨迹与像素确定性 Oracle | AC-03 | [ ] |
| T-05 | work | T-04 | 运行负控恢复、仓外冷跑、`verify_threejs_w2_1`、`verify_wave1_gate` 与 `gallery.py` 回归 | AC-04 | [ ] |
| T-06 | work | T-05 | 起草 `SD-01` Spec 与保留差异清单并干净提交工作树 | AC-05 | [ ] |
| T-07 | review | T-06 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-06 | [ ] |
| T-08 | merge | T-07 pass | 主仓复跑并 `--ff-only` 合入 `master` | AC-07 | [ ] |
| T-09 | merge | T-08 | 沉淀 Spec、更新索引与路线图并归档至 `archived/041` | AC-07 | [ ] |
| T-10 | merge | T-09 | 清理 `ag-041` 工作树、分支与临时验证目录 | AC-07 | [ ] |

预定唯一工作树：`D:\autostack\.wt\ag-041`（分支 `plan-ag-041-dev`，尚未创建）。
