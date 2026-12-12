---
plan_id: PLAN-046
status: executing
feature_name: AGE W3-3 Three.js 轨道 A（IK、物理折射与关键帧动画）
author: [Antigravity]
created_at: 2026-12-12
updated_at: 2026-12-12
plan_revision: 1
current_step: 4
total_steps: 4
depends_on: [age-examples/PLAN-045, auto-ui/PLAN-188]
supersedes_spec_components: []
new_spec_components: [docs/reports/046-age-w3-3-threejs-ik-transmission-and-keyframes.md]
touched_goals: [GOAL-008]
---

# PLAN-046: AGE W3-3 Three.js 轨道 A（IK、物理折射与关键帧动画）

## 交付清单

1. `examples/threejs/webgl_animation_skinning_ik` (r187 #4)：3D NavMesh + 代理寻路 + 双骨与 CCD 多关节 IK 跟踪。
2. `examples/threejs/webgl_materials_physical_transmission` (r187 #152)：物理玻璃/水晶折射、色散、Beer-Lambert 厚度吸收与 SSAO/DOF PostFX。
3. `examples/threejs/webgl_animation_keyframes` (r187 #1)：层级关键帧时钟与顶点 Morph Target 混合微缩场景动画。
4. `tools/verify_threejs_w3_3.py` + 报告 `docs/reports/046-...md`。
