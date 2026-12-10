---
plan_id: PLAN-041
status: archived
feature_name: AGE W2-2 Three.js Rapier3D 物理官方示例复刻（轨道 A 第五批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-040, auto-ui/PLAN-176]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w2-2-rapier3d-physics.md]
touched_goals: [GOAL-008]
---

# PLAN-041：AGE W2-2 Three.js Rapier3D 物理官方示例复刻（轨道 A 第五批）

## 0. 变更摘要

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、编写示例或运行脚本。

作为 [auto-ui/PLAN-176](../../../../auto-ui/docs/plans/archive/176-age-w2-2-rapier3d-physics-service.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 **`W2-2` 对应的 4 个 Three.js r187 Rapier3D 官方物理示例复刻与确定性 Oracle**。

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

* **基线身份**：`age-examples@2153756`；冻结目录来源 [threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)。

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
| T-01 | work | `PLAN-176` 落主及用户授权 | 创建专属 `ag-041` 工作树，冻结 4 例 r187 清单与 `PLAN-176` 产物 | AC-01 | [x] |
| T-02 | work | T-01 | 生成离线 CC0 棋盘测试纹理并编写 `physics_rapier_basic` / `physics_rapier_instancing` | AC-02 | [x] |
| T-03 | work | T-01 | 编写 `physics_rapier_character_controller` 与 `physics_rapier_vehicle_controller` | AC-02 | [x] |
| T-04 | work | T-02/03 | 编写 `tools/verify_threejs_w2_2.py` 并运行全部物理轨迹与像素确定性 Oracle | AC-03 | [x] |
| T-05 | work | T-04 | 运行负控恢复、仓外冷跑、`verify_threejs_w2_1`、`verify_wave1_gate` 与 `gallery.py` 回归 | AC-04 | [x] |
| T-06 | work | T-05 | 起草 `SD-01` Spec 与保留差异清单并干净提交工作树 | AC-05 | [x] |
| T-07 | review | T-06 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-06 | [x] |
| T-08 | merge | T-07 pass | 主仓复跑并 `--ff-only` 合入 `master` | AC-07 | [x] |
| T-09 | merge | T-08 | 沉淀 Spec、更新索引与路线图并归档至 `archived/041` | AC-07 | [x] |
| T-10 | merge | T-09 | 清理 `ag-041` 工作树、分支与临时验证目录 | AC-07 | [x] |

唯一执行工作树为 `C:/Users/zhaop/.codex/worktrees/ag-041/age-examples`，分支 `codex/ag-041-rapier-examples`。

## 7. 执行记录

PLAN-176 引擎已合入 `auto-ui@22502f4ea8e0dcd9357ee684a76c0b6525683bce` 和 `auto-lang@a33629782160493b438e16ffc086b3bac669415d`，两件发行工具正在按主线重建。PLAN-041 工作树从 `age-examples@bc2a746af01605b5c370e13abc2fd44fdfc02c97` 建立并已附至会话，暂存区登记为 `D:/autostack/plan-artifacts/ag-041`。四例 r187 HTML SHA256 和覆盖文档 SHA256 已核对，发行工具身份验证仍属于 T-01。

四个原程序化样例及独立核对脚本已在工作树准备。第一次 debug 核对识别出 `src` 项目源从上一级加载相对纹理资源。已将原创 CC0 棋盘放在示例 `assets/checker.png`，并更新资产清单及中文空格路径对照。最终验收使用主线发行工具。

四例和说明已提交 `33b10c4d10ae92d8990682bd5ba108534b0df9f2`，规范草案 blob `4e49f89400087a6caf72bc639cb6c90e8d3c7d67`。合流引擎的 debug 播放器通过当前四例、反控和冷路径，18 个播放过程各用时 0.874 至 3.892 秒，包装 9.049 秒。前一轮具备正确资产路径时功能通过，包装 12.811 秒。现将独立反控纳入同一执行池。坡道车辆在第 180 Tick 以四轮接地进入坡顶，侧移角色受阻于 `x≈6.367` 时仍沿墙移动超过 1 米。实际指示灯红通道中位数由 128 升至 255。

锁定 PLAN-176 发行工具 SHA256。播放器为 `B60DA9EDAA05758F37867CC6134C590FC2E9E567E9A6C99101808561EC6AFB7C`，窗口为 `CF51E7092147CB436FB66BC6F0354BF4C57AB71F227B31AA169FDDE7F263FACA`。发行版 `verify_threejs_w2_2.py --backend av --controls` 全部通过，内部 4.943 秒，完整命令 5.062 秒。实际播放和负控每项 0.623 至 1.512 秒。`gallery.py validate --all` 保持 12/22/6，完整命令 4.224 秒。W2-1 和 Wave 1 走查继续执行。

T-05 使用同一播放器复跑 `verify_threejs_w2_1 --controls`，6.229 秒通过。`verify_wave1_gate --controls` 在 188.541 秒通过，覆盖旧三端、既有 `neon_tunnel_runner`、负控及 Wave 1 样例。T-06 冻结 `33b10c4d10ae92d8990682bd5ba108534b0df9f2`。工作树干净，Spec 草案 blob `4e49f89400087a6caf72bc639cb6c90e8d3c7d67`，保留差异与原始资源校验和见四个清单。待 T-07 独立复审。

T-07 独立只读复审返回 needs_fix。发布负控从空前缀开始，缺少保旧见证。刹车需检验速度绝对值，以阻止高速倒退误通过。T-04 至 T-06 重开，并补齐 256 个箱体的落稳速度。

修订冻结于 `d2ec46ae6c8159dfc231c2b02b542d944a1e9e41`，规范 blob `4e623a3b5548ed448ace0cf39a2da582e6c1d7aa`。使用同一发行工具复验两项反控，两前缀先各由一次真实成功播放生成四件文件，再提交负尺寸或超预算输入并比较八个 SHA-256。新增逐箱速度上限，刹车以绝对速度核对。W2-2 独立核对实际 6.451 秒，完整命令 6.614 秒。既有 W2-1、Wave 1 与 Gallery 的代码及证据输入相同。工作树干净，待 T-07 受影响复审。

T-07 受影响的独立复审 PASS，绑定 d2ec46ae6c8159dfc231c2b02b542d944a1e9e41 与冻结 Spec。复核 8 件负控保旧产物和全部 768 个速度分量。刹车速度比 0.24075045。

T-08 主线从 bc2a746af01605b5c370e13abc2fd44fdfc02c97 快进至 b4721b180ccfe7189a63255f2269020b102a1926。主线规范与复审 Git blob 相同。发行播放器主线四例完整控制 6.204 秒通过，Gallery 1.040 秒通过并保有 12/22/6。

T-09 已发布规范、交付报告和复审记录。Guard 清理回执归 T-10。[交付报告](../../reports/041-age-w2-2-threejs-rapier3d-physics-examples.md) · [独立复审](../../reviews/041-age-w2-2-threejs-rapier3d-physics-examples.md)

T-10 清理回执。确认专属工作树干净且已合入，经 Windows Guard 清理工作树、已合入分支、空的父目录和登记的暂存目录。删除 510 个文件、5448127 逻辑字节。两个路径及专属分支均已回读为不存在。AutoUI 路线和索引的归档链接由 647f25ef 更新。
