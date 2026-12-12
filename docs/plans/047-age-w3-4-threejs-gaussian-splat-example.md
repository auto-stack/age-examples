---
plan_id: PLAN-047
status: completed
feature_name: AGE W3-4 Three.js 轨道 A（3D Gaussian Splatting）
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 4
total_steps: 4
depends_on: [age-examples/PLAN-046, auto-ui/PLAN-189]
supersedes_spec_components: []
new_spec_components: [docs/reports/047-age-w3-4-threejs-gaussian-splat-example.md]
touched_goals: [GOAL-008]
---

# PLAN-047: AGE W3-4 Three.js 轨道 A（3D Gaussian Splatting）

## 交付清单

1. `examples/threejs/webgpu_gaussian_splat` (r187 #43)：32,768 各向异性高斯点云（`splat3d`）+ GPU Compute 投影/Radix Sort + 与不透明 Mesh 台座及穿插石柱共享深度遮挡。
2. `tools/verify_threejs_w3_4.py`（`--controls` `4.388s` PASS）+ 报告 `docs/reports/047-age-w3-4-threejs-gaussian-splat-example.md`。
3. `verify_threejs_w3_3.py --controls`（`6.685s` PASS）回归通过；`threejs-r187-coverage.md` 未修改（`0, 621`）。
