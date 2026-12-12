# Report 048: AGE Wave 3 Closing Gate（三端对齐 + 轨道 B 旗舰切片）

- **Plans**: `auto-ui/PLAN-190`, `age-examples/PLAN-048`
- **Capabilities**: `WAVE3_CAPABILITIES`（Wave 1 + Wave 2 + `age3d.large-scene-perf.v1`, `age3d.compute-custom-wgsl.v1`, `age3d.advanced-sim-render.v1`, `age3d.gaussian-splat.v1`）

## 1. 三端总门禁验收（`verify_wave3_gate.py --controls`，`35.478s` PASS）

10 组 AV / AC / A2R 三端对照全部达到 **最大通道差 `av_ac_diff = 0`、`av_a2r_diff = 0`** 且结构化见证（`witness`）完全一致：

| 组别 / 场景 | AV 秒 | AC 秒 | A2R 秒 | AV-AC MaxDiff | AV-A2R MaxDiff |
| --- | ---: | ---: | ---: | ---: | ---: |
| 轨道 A W3-1：`webgl_batch_lod_bvh` (`--large-scene`) | 1.137 | 2.614 | 1.711 | 0 | 0 |
| 轨道 A W3-2：`webgpu_compute_points` (`--compute-shader`) | 1.102 | 2.636 | 1.441 | 0 | 0 |
| 轨道 A W3-3：`webgl_materials_physical_transmission` (`--advanced-sim`) | 0.796 | 1.277 | 0.969 | 0 | 0 |
| 轨道 A W3-4：`webgpu_gaussian_splat` (`--gaussian-splat`) | 0.745 | 1.266 | 1.053 | 0 | 0 |
| 旗舰 1 Stage 3B：`xianxia_cloud_realm` (`--wave3`) | 0.667 | 1.200 | 1.400 | 0 | 0 |
| 旗舰 1 动作步进：`xianxia_cloud_realm` (`SetNavGoal` + `0.5s`) | 0.734 | 1.378 | 1.442 | 0 | 0 |
| 旗舰 2 Stage 4：`voxel_sunlit_sandbox` (`--wave3`) | 1.026 | 3.597 | 2.081 | 0 | 0 |
| 旗舰 2 体素挖掘：`voxel_sunlit_sandbox` (`SetVoxel`) | 0.923 | 3.506 | 2.133 | 0 | 0 |
| 旗舰 3 3DGS 混合：`splat_museum_hybrid` (`--wave3`) | 1.083 | 1.552 | 1.082 | 0 | 0 |
| 旗舰 3 深度/排序切换：`splat_museum_hybrid` (`SetSplatParams`) | 0.959 | 1.473 | 1.259 | 0 | 0 |

- **旗舰动作变化与复位**：`xianxia_diff = 142667`、`voxel_diff = 27582`、`splat_diff = 3137723`；`splat_museum_hybrid` `--send Restart` 后与初始 PNG 逐字节一致（`splat_restart_identical = true`）。
- **负控与冷启动**：`--ac-load` / `--a2r-load` 预编译三端 0 差异；中文含空格路径（`仓外 旗舰门禁 / 仙侠 沙盒`）PNG 与标准路径一致；缺失目录与 AC/A2R 收据篡改（`missing-ac`、`tamper-ac`、`tamper-a2r`）全部精准拒止且保留既有 PNG；Gallery 验证 `[12, 22, 6]`；`threejs-r187-coverage.md` 未修改（`0, 621`）。

## 2. 驱动集成测试与全量回归

- **驱动三端与 Wave 3 测试**（`autographics-auto-driver`）：
  - `plan190_w3_three_backend_parity`：`2 passed; 0 failed`（4.77s）
  - `plan189_w3_4`：`1 passed; 0 failed`（0.84s）
  - `plan188_w3_3`：`1 passed; 0 failed`（0.76s）
  - `plan187_w3_2`：`1 passed; 0 failed`（0.85s）
  - `plan186_w3_1`：`2 passed; 0 failed`（1.77s）
- **Wave 2 + Wave 3 全量 `--controls` 回归**（使用本次构建的 release `age-scene-player.exe`）：
  - `verify_threejs_w3_1.py --controls`：`7.811s` PASS
  - `verify_threejs_w3_2.py --controls`：`6.137s` PASS
  - `verify_threejs_w3_3.py --controls`：`6.048s` PASS
  - `verify_threejs_w3_4.py --controls`：`3.668s` PASS
  - `verify_threejs_w2_1.py --controls`：`6.475s` PASS
  - `verify_threejs_w2_2.py --controls`：`6.545s` PASS
  - `verify_threejs_w2_3.py --controls`：`5.464s` PASS
