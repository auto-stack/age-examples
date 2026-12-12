# Report 047: AGE W3-4 Three.js 轨道 A（3D Gaussian Splatting）

- **Plans**: `auto-ui/PLAN-189`, `age-examples/PLAN-047`
- **Capability**: `age3d.gaussian-splat.v1`
- **Example**: `examples/threejs/webgpu_gaussian_splat` (r187 #43)

## 实测验证结果

1. **`verify_threejs_w3_4.py --controls` (`4.388s`, PASS)**:
   - `webgpu_gaussian_splat`: `32768` 个各向异性三维高斯（`sculpture` 预设），`draw_calls = 3`（圆盘石基座 + 前置红石柱 + 高斯批次）。
   - `gpu_radix` 4 趟 4-bit GPU Radix Sort vs `none` 像素差异 `sort_diff = 1737800`。
   - 共享 `Depth32Float` 深度缓冲混合遮挡（`depth_test: true` vs `false`）像素差异 `depth_diff = 2580752`。
   - 位姿变换与相机环绕（`SetSplatPose` + `--look 60,-10 --step 0.25`）像素差异 `orbit_diff = 9496114`；`Restart` 复位与初始 PNG 逐字节一致。
   - 负向对照：`count: 600000`（超 `524288` 上限）与 `sort_mode: "cpu_slow"` 均被诊断拦截并保留原 PNG。
   - 冷启动中文含空格路径（`仓外 高斯泼溅 / 样例 路径`）与标准路径输出完全一致；M1 Gallery `[12, 22, 6]`；`threejs-r187-coverage.md` 未修改（`0, 621`）。
2. **`verify_threejs_w3_3.py --controls` (`6.685s`, PASS)**: W3-3 无回归。
3. **单元测试 / 集成测试**:
   - `auto-lang` `ace-av --test conformance plan189_` (`2 passed; 0 failed`)、`plan188_` (`2 passed; 0 failed`)
   - `auto-ui/agp` `plan189_gaussian_splat` (`3 passed; 0 failed`：含 `.splat`/`.ply`/`.spz` 解析与非法输入拒绝、32K GPU Radix Sort + 视差、不透明石柱共享深度遮挡)、`plan188_advanced_sim_render` (`2/2 PASS`)、`plan187_compute_and_wgsl` (`3/3 PASS`)、`plan186_large_scene` (`4/4 PASS`)、`plan164_lighting_env` (`5/5 PASS`)、`plan165_materials_postfx` (`5/5 PASS`)
   - `auto-ui/autographics-auto-driver` `plan189_w3_4` (`1/1 PASS`)、`plan188_w3_3` (`1/1 PASS`)、`plan187_w3_2` (`1/1 PASS`)、`plan186_w3_1` (`2/2 PASS`)
