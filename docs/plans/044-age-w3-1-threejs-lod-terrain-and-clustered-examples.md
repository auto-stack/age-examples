---
plan_id: PLAN-044
status: executing
feature_name: AGE W3-1 Three.js 官方大规模场景、地形拾取与 Clustered 光照示例复刻（轨道 A 第七批）
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 4
total_steps: 4
depends_on: [age-examples/PLAN-043, auto-ui/PLAN-186]
supersedes_spec_components: []
new_spec_components: [docs/reports/044-age-w3-1-threejs-lod-terrain-and-clustered-examples.md]
touched_goals: [GOAL-008]
---

# PLAN-044：AGE W3-1 Three.js 官方大规模场景、地形拾取与 Clustered 光照示例复刻（轨道 A 第七批）

## 0. 变更摘要

2026-12-12 首版执行合同，`executing` / `1/4`。作为 [auto-ui/PLAN-186](../../../../auto-ui/docs/plans/186-age-w3-1-lod-terrain-voxel-and-clustered-lights.md) 的内容仓协同 Plan，在 `examples/threejs/` 落地 `W3-1` 对应的 3 个 Three.js r187 官方示例复刻与 `tools/verify_threejs_w3_1.py`。

## 1. 目标

消费 `auto-ui/PLAN-186` 交付的 `age3d.large-scene-perf.v1`，使用纯 Auto 声明式源码落地以下 3 例 AV 复刻，严格保持 `threejs-r187-coverage.md`（SHA256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）不被修改及 `r187_full_coverage_count = 0 / 621`：

1. `#8 / webgl_batch_lod_bvh`（`dcf45639b0789841748f5425f7731e2d36842f79a284d3788e7ed59b532e2820`）
2. `#37 / webgl_geometry_terrain_raycast`（`f583b757839640cdb45daaf7896e656ca1bbd6fbc5fb2ab680bf9a9531725a1f`）
3. `#63 / webgpu_lights_clustered_city`（`dd45526e9da82fa7764e118ae5feefe3050f0d5f6b2e0de9d747ebd67f47440e`）

## 2. 验收与回归

- `python tools/verify_threejs_w3_1.py --out <outside-dir> --controls` 全绿（含正控、负控保旧、仓外中文空格冷跑、`gallery.py validate --all` `12/22/6`）。
- Wave 2 `verify_threejs_w2_1..3.py --controls` 零回归。
