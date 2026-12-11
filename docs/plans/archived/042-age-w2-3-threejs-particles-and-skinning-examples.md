---
plan_id: PLAN-042
status: archived
feature_name: AGE W2-3 Three.js Billboard 粒子与骨骼蒙皮/变形官方示例复刻（轨道 A 第六批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 1
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-040, auto-ui/PLAN-177]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w2-3-particles-skinning.md]
touched_goals: [GOAL-008]
---

# PLAN-042：AGE W2-3 Three.js Billboard 粒子与骨骼蒙皮/变形官方示例复刻（轨道 A 第六批）

## 0. 变更摘要

2026-12-10 首版执行合同，`drafting` / `0/10`。本计划仅规划，尚未创建工作树、生成离线 `.glb`/纹理、编写示例或运行脚本。

作为 [auto-ui/PLAN-177](../../../../auto-ui/docs/plans/archive/177-age-w2-3-billboard-particles-and-skinned-mesh.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 **`W2-3` 对应的 4 个 Three.js r187 粒子与骨骼动画官方示例复刻及自有 CC0 离线资产闭包**。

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

* **基线身份**：`age-examples@2153756`；冻结目录来源 [threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)。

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
| T-01 | work | `PLAN-177` 落主及用户授权 | 创建 `D:\autostack\.wt\ag-042`（`plan-ag-042-dev`），核对 `PLAN-177` 产物与 r187 清单 | AC-01 | [x] |
| T-02 | work | T-01 | 编写 `tools/generate_threejs_w2_3_assets.py` 并生成确定性 CC0 粒子贴图与带骨骼/Morph `.glb` | AC-01/02 | [x] |
| T-03 | work | T-02 | 编写 `webgl_points_billboards`、`webgpu_particles`、`webgl_animation_skinning_blending`、`webgl_animation_skinning_morph` | AC-02 | [x] |
| T-04 | work | T-03 | 编写 `tools/verify_threejs_w2_3.py` 并运行全部粒子/骨骼/变形 Oracle | AC-03 | [x] |
| T-05 | work | T-04 | 运行负控恢复、仓外冷跑、W1/W2-1/`gallery.py` 回归 | AC-04 | [x] |
| T-06 | work | T-05 | 起草 `SD-01` Spec 与资产许可清单并干净提交工作树 | AC-05 | [x] |
| T-07 | review | T-06 | 独立只读 `research` 子代理复审并闭环全部发现 | AC-06 | [x] |
| T-08 | merge | T-07 pass | 主仓复跑并 `--ff-only` 合入 `master` | AC-07 | [x] |
| T-09 | merge | T-08 | 沉淀 Spec、更新索引与路线图并归档至 `archived/042` | AC-07 | [x] |
| T-10 | merge | T-09 | 清理 `ag-042` 工作树、分支与临时验证目录 | AC-07 | [x] |

预定唯一工作树：`D:\autostack\.wt\ag-042`（分支 `plan-ag-042-dev`，尚未创建）。

## 7. 执行记录

PLAN-177 引擎已快进至 auto-ui@15a92881dee6d2922ac96c08154127f17d6f89be 和 auto-lang@46542df760e456ef3f6b8b562be3f35e4b2e4417。已建立并附加 C:/Users/zhaop/.codex/worktrees/ag-042/age-examples，基线 4412551e5aeee08100fed8a56c3684302bbb3c89，分支 codex/ag-042-particles-skinning。D:/autostack/plan-artifacts/ag-042 已登记，已从引擎独立验证范围接续原创资产及其重生成证据。四条 r187 冻结入口及五个资产 SHA-256 已核对。T-01 的发行身份等待主线重建。

工作树已起草四个纯 Auto 项目、纯标准库 CC0 生成器和独立 Oracle。源文件、两个 GLB、三张 PNG 和预算负控均使用离线路径。

真实 debug 播放器逐例完成四个样例及所有反控。火花和烟羽 8.110 秒，骨骼与变形和冷路径 9.209 秒，90° Billboard 和预算反控 3.778 秒，动作混合 6.107 秒。变形例的 base、time_scale 冻结和中文空格路径的 PNG、effects、stats、camera 四件文件各自逐字节一致。首版素材提交 346bf1d，施工树继续补齐发行版锁和 Oracle。

T-01 固定主线 Windows 发行工具。播放器 SHA-256 1B30A32983BD4FCDF5834F02CA82A856305FA9B43684A59BA24E240D11D4AA51，窗口 SHA-256 63E226B6F1F7530109F8123D04394D2F3BDC10B7E7CAB44140FCF5A34507EAAC。实际编译源 auto-ui@2bf04cdeaee010442d0042efd2b8f7aee75b13a9 和 auto-lang@b66b12c721d261498a3169560650953aea7c23d2，包含两仓 PLAN-177 已审交付。T-02 的两件 GLB 与三张 PNG 从标准库生成器逐字节回读。T-03 四例在修复版 debug 播放器上完成真实渲染。正式发行版核对及 Wave 1 回归在等待单实例执行槽。

T-04 使用固定发行播放器从四个实际源项目运行对照和反控。完整验证命令在 6.355 秒内通过，脚本内部 6.198 秒。Billboard 保持 1024 实例和一次绘制，骨骼姿态、外壳变形和 Bloom 对照均通过。W2-2 发行复跑也已通过，耗时 7.380 秒。

T-05 三项具名反控分别拒绝 16385 容量、错误 Morph 数量及缺失 GLB。四类既有产物未变化。中文空格路径回放与静止姿态的四项 SHA-256 相同。W2-1 8.174 秒、W2-2 7.380 秒、Wave 1 总门 209.045 秒、Gallery 0.919 秒，均通过。阶段资源等待 327.123、0.446、32.148、0.558、0.416 秒，单独记录。

T-06 冻结候选 0790e73264007b412a0132fbb1d3eda648fee396 与 SD-01 Git blob d9d815dd9f73acefce552a585e0de7b0e5f2e5b4。五件原创资产的标准库重生成与许可清单匹配。17 次发行播放器调用耗时 0.637 至 2.004 秒，三项具名拒绝均符合预期。90° 两帧各有 572／619 个近圆精灵，面积中位数均为 8 像素。动作混合 0.5／1 对比初始帧分别改变 1194／1931 像素，Morph 改变 1595 像素且关节变换一致。工作树干净，等待 T-07 独立复审。

T-07 初次独立复审 needs_fix。实际示例结果满足视觉阈值，原精灵判据可能接受细条，骨骼与形变仅按纵向区域过滤可能误接受无关画面变化。重开 T-04 至 T-06，为两项图像验收补齐形状与二维裁片。Bloom 加固亮度方向。

修订候选 149547d8e7e7b9984aa29e3970398eeb55c8f9c4 与 SD-01 Git blob 8d7df731e215b1ba008322312530b4328377ec1f 已冻结。发射器形状判据使用宽高比例和裁片占比，301 个 2×6 细条的反例被排除。两个动画判据增加确定的 480×320 二维裁片。迟帧的加权粒子亮度下降，开启 Bloom 的净画面亮度增加。固定发行复跑完整控制 5.746 秒通过，脚本内部 5.597 秒。Wave 1、W2-1、W2-2 与 Gallery 的输入和判据沿用已验记录。

T-07 受影响项独立复审 PASS，绑定修订候选 149547d8e7e7b9984aa29e3970398eeb55c8f9c4。独立重算真实两帧的 521／582 个合格精灵、二维裁片、亮度方向和四件冻结产物，批准 Spec blob 8d7df731e215b1ba008322312530b4328377ec1f。

T-08 主线从 4412551e5aeee08100fed8a56c3684302bbb3c89 快进至 b09a86eeb1c75f61f9b99048e657fc74deb0c0da。规范 Git blob 与独立复审精确一致。主线以冻结发行播放器复跑四例和控制，共 5.209 秒。Gallery 以相同原始入口核对 12/22/6，耗时 1.069 秒。

T-09 发布规范、报告与归档计划。Guard 清理回执由 T-10 完成。[交付报告](../../reports/042-age-w2-3-threejs-particles-and-skinning-examples.md) · [独立复审](../../reviews/042-age-w2-3-threejs-particles-and-skinning-examples.md)

T-10 清理回执。专属工作树和登记范围均通过 Windows Guard。Git 已合入分支、专属工作树与空父目录已删除，暂存范围清理 494 个文件、6087174 逻辑字节。工作树及暂存范围回读均不存在。AutoUI 的归档链接与已交付标记由 c53740ec 更新。
