---
plan_id: PLAN-035
status: archived
feature_name: AGE W1-3 Three.js 材质贴图、透明混合、ToneMapping 与 HDR Bloom 示例复刻（轨道 A 第三批）
author: [Antigravity]
created_at: 2026-12-10
updated_at: 2026-12-10
plan_revision: 2
current_step: 10
total_steps: 10
depends_on: [age-examples/PLAN-034, auto-ui/PLAN-165]
supersedes_spec_components: []
new_spec_components: [docs/specs/auto-graphics/threejs-w1-3-materials-and-postfx.md]
touched_goals: [GOAL-008]
---

# PLAN-035：AGE W1-3 Three.js 材质贴图、透明混合、ToneMapping 与 HDR Bloom 示例复刻（轨道 A 第三批）

## 0. 变更摘要

2026-12-10 完成全部 `10/10` 步并经独立只读复审 **`pass`**，已以 `--ff-only` 合入 `age-examples` `master`（`1bb2668`）并归档。本计划固定消费已合入 `master` 归档的 [auto-ui/PLAN-165](../../../auto-ui/docs/plans/archive/165-age-w1-3-materials-blending-and-hdr-bloom.md)（`auto-lang` `0f5dacd52f`、`auto-ui` `edc21f24` / `3b284a55`），在 `examples/threejs/` 下交付 **`W1-3` 对应的 5 个 Three.js r187 官方示例 AV 复刻、CC0-1.0 原创离线程序化纹理与独立 Oracle**（[threejs-w1-3-materials-and-postfx.md](../../specs/auto-graphics/threejs-w1-3-materials-and-postfx.md)）。

## 1. 目标

消费 `auto-ui/PLAN-165` 交付的 `age3d.materials-postfx.v1`（`albedo_map` / `normal_map` / `roughness_map` / `metallic_map` / `emissive_map` / `normal_scale`、`opacity` / `transparent` / `blending` 与 `postfx3d`），完成以下 5 个 r187 轨道 A 示例的 Auto/AGE AV 复刻：

| r187 # / ID | 上游 HTML SHA-256（r187 `7e89746a68`） | 核心机制与 Oracle 验证点 | 具名保留差异 |
|---|---|---|---|
| 149 / `webgl_materials_normalmap` | `60d920cef908de10d41e946cf0b28c3ff8dff431e310274ba0626f3307983d3b` | `normal_map` + `normal_scale` + `roughness_map`/`albedo_map` 驱动切线空间表面凹凸高光变化（`ScaleZero` vs `StrongBump`） | 外部 `LeePerrySmith.glb` 用精细程序化球体+自有 CC0 程序化法线/粗糙度 PNG 替代 |
| 132 / `webgl_materials_blending` | `1cea23c77de561d18886dfe3612b7907276c9f46d08a2286b971bde5c6739df6` | `blending`（`"normal"` / `"additive"` / `"multiply"`）与 `opacity` 排序叠加，严格对比不透明底板与三类透明前景混色 | 自有 CC0 程序化柔和 Alpha 标定 PNG 替代外部贴图 |
| 208 / `webgpu_tonemapping` | `a45985a37e268f9b6da4b457cf8853bf14ca440c5496893f0e00782c333b4994` | `postfx3d.tonemapping`（`"none"` / `"linear"` / `"reinhard"` / `"aces"` / `"agx"`）与 `exposure` 对高亮度 HDR 场景色调压缩对比 | 外部 `VeniceSunset` / `RoyalEsplanade` HDR 用程序化高能量灯+`sky3d` 替代 |
| 144 / `webgpu_postprocessing_bloom` | `298e5809e048ab7b344e0c059a559bcfcae2fd8f2fae5d5b70262d7dcbbe154c` | `postfx3d` 多级 HDR Bloom 泛光扩散，对比 `BloomOff` vs 高强泛光光晕向外扩散像素增量 | 外部 `PrimaryIonDrive.glb` 改用程序化环+球组合 |
| 145 / `webgpu_postprocessing_bloom_emissive` | `c5c189ae139746d82a3f2ba1b39141bacc3a92f35d1356fed5c49ed093ee46b4` | `emissive_map` + HDR Bloom 选择性发光纹路与暗底对比（`NoBloom` vs `GlowPulse`） | 自有 CC0 程序化自发光纹路 PNG + 多网格布局替代 |

配套建立 [tools/verify_threejs_w1_3.py](../../../tools/verify_threejs_w1_3.py)（`--backend av --controls`，单项 `<= 10.0s`，零编译）与离线纹理生成器 [tools/gen_w1_3_textures.py](../../../tools/gen_w1_3_textures.py)，保持 [tools/gallery.py](../../../tools/gallery.py) `validate --all`（`12/22/6`）及 [PLAN-033](033-age-w1-1-threejs-geometry-and-instancing-examples.md) / [PLAN-034](034-age-w1-2-threejs-lighting-and-environment-examples.md) 回归全绿，严格维持 `r187_full_coverage_count = 0 / 621`。

## 2. 验收标准与关闭记录

- `AC-01`..`AC-07` 全部满足：
  - **独立复审**：`Independent PLAN-035 Reviewer`（只读 `research` 子代理 `96a54586-a660-44e0-8799-1df888b0c74c`）逐一审计全部 25 个提交文件、`0/621` AG022 口径、7 张 CC0 纹理哈希与规范数值，重跑全套校验全绿，结论 **`pass`**。
  - **合入 `master` 直接复测**（commit `1bb2668`，使用已重编 release `age-scene-player.exe`）：
    - `verify_threejs_w1_3.py --backend av --controls`：**9/9 子测试全部 PASS**（`total_s = 25.825s`，`max_case_s = 3.938s <= 10.0s`，含仓外中文+空格路径 5 例逐字节复现）。
    - `verify_threejs_w1_2.py --backend av --controls`：**9/9 回归全部 PASS**（`total_s = 26.418s`，`max_case_s = 4.793s`）。
    - `verify_threejs_w1_1.py --backend av --controls`：**7/7 回归全部 PASS**（`total_s = 22.075s`，`max_case_s = 4.545s`）。
    - `tools/gallery.py validate --all`：**PASS**（`12 logical IDs, 22 subentries, 6 engine locks`）。
  - 严格保持 `r187_full_coverage_count = 0 / 621`；已清理 `ag-035` 工作树与临时分支。
