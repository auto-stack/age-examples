# Report 045: AGE W3-2 Three.js 轨道 A（Compute 粒子与 Soft Particles）

- **Plans**: `auto-ui/PLAN-187`, `age-examples/PLAN-045`
- **Capability**: `age3d.compute-custom-wgsl.v1`
- **Examples**:
  1. `examples/threejs/webgpu_compute_points` (r187 #24)
  2. `examples/threejs/webgpu_particles_soft` (r187 #132)

## 实测验证结果

1. **`verify_threejs_w3_2.py --controls` (`7.672s`, PASS)**:
   - `webgpu_compute_points`: `count = 131072`、`active_particles = 131072`、步进前后像素差异 `compute_step_diff = 1293025`。
   - `customMaterial3d` 错码保旧回退：注入非法 WGSL 片段未崩溃，`compile_ok = false`、`fallback_active = true`、`compile_errors = 1`，保留上一版有效管线继续出图；随后注入合法 WGSL 片段成功恢复。
   - `webgpu_particles_soft`：`soft_quads` 开启深度淡出（`soft_depth_range = 1.5`）对比关闭（`0.0`）像素差异 `soft_fade_diff = 51565`，同步渲染 `water` 自定义 WGSL 水面。
   - 负向对照：`galaxy.count = 1048577` 与 `mist.mode = "invalid"` 均被诊断拦截并保留原 PNG，恢复后字节一致。
   - 冷启动中文含空格路径（`仓外 计算粒子 / 着色 示例`）与标准路径输出完全一致；M1 Gallery 检查 `[12, 22, 6]`；`threejs-r187-coverage.md` 未修改（`r187_full_coverage_count = 0, total = 621`）。
2. **`verify_threejs_w3_1.py --controls` (`7.035s`, PASS)**: W3-1 无回归。
3. **单元测试 / 集成测试**:
   - `auto-lang` `ace-av --test conformance plan187_` (2/2 PASS), `plan186_` (2/2 PASS)
   - `auto-ui/agp` `plan187_compute_and_wgsl` (3/3 PASS), `plan186_large_scene` (4/4 PASS), `plan164_lighting_env` (5/5 PASS), `plan165_materials_postfx` (5/5 PASS), `plan177_particles_and_skinning` (4/4 PASS)
   - `auto-ui/autographics-auto-driver` `plan187_w3_2` (1/1 PASS), `plan186_w3_1` (2/2 PASS), `plan175_w2_1` (4/4 PASS), `plan176_w2_2` (4/4 PASS), `plan177_w2_3` (2/2 PASS)
