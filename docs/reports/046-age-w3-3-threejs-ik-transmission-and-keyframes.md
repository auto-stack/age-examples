# Report 046: AGE W3-3 Three.js 轨道 A（IK、物理折射与关键帧动画）

- **Plans**: `auto-ui/PLAN-188`, `age-examples/PLAN-046`
- **Capability**: `age3d.advanced-sim-render.v1`
- **Examples**:
  1. `examples/threejs/webgl_animation_skinning_ik` (r187 #4)
  2. `examples/threejs/webgl_materials_physical_transmission` (r187 #152)
  3. `examples/threejs/webgl_animation_keyframes` (r187 #1)

## 实测验证结果

1. **`verify_threejs_w3_3.py --controls` (`6.655s`, PASS)**:
   - `webgl_animation_skinning_ik`: `navMesh3d` 产生 `4` 个寻路路点，`two_bone` 解析末端误差 `ik_aux_error = 0.0`，步进前后像素差异 `ik_step_diff = 52181`。
   - `webgl_materials_physical_transmission`: 开启物理折射 (`transmission = 0.95, ior = 1.54, dispersion = 0.65`) 对比不透明 (`0.0`) 像素差异 `transmission_diff = 1557904`；切换 SSAO/DOF 后处理像素差异 `ssao_dof_diff = 5770304`。
   - `webgl_animation_keyframes`: Hermite 关键帧步进像素差异 `keyframe_step_diff = 969594`；切换 Morph Target 权重（`0.95`）像素差异 `morph_diff = 233269`。
   - 负向对照：`arena_nav.cell_size = 0.05`（超 `16384` 网格预算）与 `main_arm.solver = "invalid"` 均被诊断拦截并保留原 PNG。
   - 冷启动中文含空格路径（`仓外 高级仿真 / 寻路 示例`）与标准路径输出完全一致；M1 Gallery `[12, 22, 6]`；`threejs-r187-coverage.md` 未修改（`0, 621`）。
2. **`verify_threejs_w3_2.py --controls` (`5.177s`, PASS)**: W3-2 无回归。
3. **单元测试 / 集成测试**:
   - `auto-lang` `ace-av --test conformance plan188_` (2/2 PASS), `plan187_` (2/2 PASS)
   - `auto-ui/agp` `plan188_advanced_sim_render` (2/2 PASS), `plan187_compute_and_wgsl` (3/3 PASS), `plan186_large_scene` (4/4 PASS), `plan164_lighting_env` (5/5 PASS), `plan165_materials_postfx` (5/5 PASS)
   - `auto-ui/autographics-auto-driver` `plan188_w3_3` (1/1 PASS), `plan187_w3_2` (1/1 PASS), `plan186_w3_1` (2/2 PASS)
