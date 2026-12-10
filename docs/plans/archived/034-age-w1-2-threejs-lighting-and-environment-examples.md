---
plan_id: PLAN-034
status: archived
feature_name: AGE W1-2 Three.js 光照、天空、IBL 与雾效示例复刻（轨道 A 第二批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-033, auto-ui/PLAN-164]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w1-2-lighting-environment.md]
touched_goals: [GOAL-008]
---

# PLAN-034：AGE W1-2 Three.js 光照、天空、IBL 与雾效示例复刻（轨道 A 第二批）

## 0. 变更摘要

2026-12-10 完成全部 `10/10` 步并经独立只读复审 **`approved`**，已以 `--ff-only` 合入 `age-examples` `master`（`d8068b6`）并归档。本计划固定消费已合入 `master` 归档的 [auto-ui/PLAN-164](../../../auto-ui/docs/plans/archive/164-age-w1-2-lighting-sky-ibl-and-fog.md)（`auto-lang` `db9d8718e4`、`auto-ui` `af914315` / `9b049e83`），在 `examples/threejs/` 下交付 **`W1-2` 对应的 6 个 Three.js r187 官方示例 AV 复刻与独立 Oracle**（[threejs-w1-2-lighting-environment.md](../../specs/auto-graphics/threejs-w1-2-lighting-environment.md)）。

## 1. 目标

消费 `auto-ui/PLAN-164` 交付的 `age3d.lighting-env.v1`（`hemisphereLight`、`directionalLight`、`pointLight`、`spotLight`、`sky3d`、`envLight`、`fog3d`、`camera3d` 及 `metallic`/`roughness`/`emissive`），完成以下 6 个 r187 轨道 A 示例的 Auto/AGE AV 复刻：

| r187 # / ID | 上游 HTML SHA-256（r187 `7e89746a68`） | 核心机制与 Oracle 验证点 | 具名保留差异 |
|---|---|---|---|
| 61 / `webgl_lights_hemisphere` | `e79713c62965513d9a020de4f389314aaf6d184170ab39466becaef0af32a70c` | `hemisphereLight` 上/下半球朝向色温梯度 + `directionalLight` + `sky3d` + 线性雾 + `ToggleHemi` | 外部 `Flamingo.glb` 用纯 Auto 胶囊/多体程序化代理替代；AC/A2R 后置 |
| 69 / `webgpu_lights_pointlights` | `df7d3bf9bc2d6ff7e6b38c0cff7ce8bbd6686d8a9a43110471c70f32b4222a12` | 4 彩色 `pointLight` + 物理衰减 + 自发光指示球 + `instancedMesh` `--tick` 环绕 + `ShiftLights` | 外部 `WaltHead.obj` 用精细 `sphere` + `torus` 组替代；AC/A2R 后置 |
| 73 / `webgpu_lights_spotlight` | `02ada0ac1033b938a9af60a43a93abfd91bef2e5cb0f3adc5f053dec206a1bd1` | `spotLight` 聚光锥角 `angle` 与半影 `penumbra` 径向衰减对比（`TightCone` `penumbra=0.0` vs `WideSoft`） | 外部 `Lucy.ply` 用 `cylinder` + `cone` + `sphere` 雕像替代；阴影贴图记为保留差异 |
| 197 / `webgpu_sky` | `a2726dec5915e7453f6ebfe6e30129a229db9fefc13ef6c228f6c3915c8b5c7b` | `sky3d` Preetham 大气散射（`HighNoon` / `Sunset` / `Hazy`）+ `envLight(kind: "sky")` | `OrbitControls` / GUI 改用 `--send` 消息切换预设太阳角度 |
| 97 / `webgpu_materials_envmaps` | `1dd791707cee269e27b98ad081ea019f1f2e36ea42874aaf04d26b506d1ef395` | `envLight`（`"room"` / `"sky"` / `"studio"`）驱动不同 `metallic`/`roughness` 球阵的环境反射与 `DimEnv` | 采用 `PLAN-164` 程序化解析 IBL（无网络 HDR cube PNG 下载） |
| 41 / `webgpu_fog_height` | `75419bb102d8b7a0c1f103a292d85e558c9d8cc5feabb8b04a79431711258468` | `fog3d(mode: "height")` 对比低海拔浓雾立方体与高海拔无雾立方体（及 `ClearFog` / `linear` / `exp2` 对照） | `MeshPhongNodeMaterial` 改用 `age3d.lighting-env.v1` GGX 表面 |

配套建立 [tools/verify_threejs_w1_2.py](../../../tools/verify_threejs_w1_2.py)（`--backend av --controls`，单项 `<= 10.0s`，零编译），并保持 [tools/gallery.py](../../../tools/gallery.py) `validate --all`（`12/22/6`）与 [PLAN-033](033-age-w1-1-threejs-geometry-and-instancing-examples.md) 回归全绿。

## 2. 验收标准与关闭记录

- `AC-01`..`AC-07` 全部满足：
  - **独立复审**：`Independent PLAN-034 Reviewer`（只读 `research` 子代理 `ca3a3456-93ee-403a-b1b1-f880f1f53faf`）逐一审计全部 20 个文件、`0/621` AG022 口径与规范数值，重跑全套校验全绿，结论 **`approved`**。
  - **合入 `master` 直接复测**（commit `d8068b6`，使用落地 `release age-scene-player.exe`）：
    - `verify_threejs_w1_2.py --backend av --controls`：**9/9 子测试全部 PASS**（`total_s = 29.079s`，`max_case_s = 5.178s <= 10.0s`，含仓外中文+空格路径 6 例逐字节复现）。
    - `verify_threejs_w1_1.py --backend av --controls`：**7/7 回归全部 PASS**。
    - `tools/gallery.py validate --all`：**PASS**（`12 logical IDs, 22 subentries, 6 engine locks`）。
  - 严格保持 `r187_full_coverage_count = 0 / 621`；已清理 `ag-034` 工作树与临时分支。
