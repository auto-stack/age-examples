---
plan_id: PLAN-045
status: executing
feature_name: AGE W3-2 Three.js Compute 粒子与 Soft Particles 示例复刻（轨道 A 第八批）
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 4
total_steps: 4
depends_on: [age-examples/PLAN-044, auto-ui/PLAN-187]
supersedes_spec_components: []
new_spec_components: [docs/reports/045-age-w3-2-threejs-compute-and-particles-examples.md]
touched_goals: [GOAL-008]
---

# PLAN-045: AGE W3-2 Three.js 轨道 A（Compute 粒子与 Soft Particles）

## 交付清单

1. `examples/threejs/webgpu_compute_points`（对应 Three.js r187 #24 `webgpu_compute_points.html`）：131,072 GPU Compute 涡旋粒子 + 可调自定义 WGSL 全息中心核心 + 计数/自定义材质命令切换。
2. `examples/threejs/webgpu_particles_soft`（对应 Three.js r187 #132 `webgpu_particles_soft.html`）：深度软边界烟雾/能量粒子（`soft_quads` + 对比地形/建筑遮挡软淡出）+ 水面/卡通自定义 WGSL 材质展示。
3. `tools/verify_threejs_w3_2.py`：渲染对比、软边界对比、`customMaterial3d` 错码保旧回退验证、冷启动 CJK+空格路径测试、负向对照、冻结覆盖矩阵检查与报告 `045-...md`。
