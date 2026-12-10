# AGE Wave 1 收口门与轨道 B 旗舰复刻 `neon_tunnel_runner`（age-examples PLAN-036）

Status: delivered in `age-examples` `PLAN-036`（固定消费 `auto-lang` `344ca261d9` 与 `auto-ui` `a2948227`/`5d9ff983` 归档交付 `PLAN-170`，完成轨道 B 社区 AI Three.js 3D 游戏整包复刻与 W1-1..W1-3 AV / AC / A2R 同源三端收口总验收）。

## 0. 消费基线与 r187 / M1 口径

- **上游锁定基线**：
  - `auto-lang` `master` HEAD：`344ca261d9`（`age-w1-ac-a2r-parity.md`）
  - `auto-ui` `master` HEAD：`a2948227` / `5d9ff983`（`w1-three-backend-parity.md`，归档 [PLAN-170](../../../auto-ui/docs/plans/archive/170-age-w1-ac-a2r-three-backend-parity.md)，含重建 `release/age-scene-player.exe`）
  - `age-examples` 基线 HEAD：`e2026bf`
- **零外部资产 & 严格口径**：
  - `neon_tunnel_runner` 完全零外部 `.glb` 模型与手工美术资产（`procedural_only: true`, `external_glb: false`），4 张 `64×64` RGBA8 CC0-1.0 纹理位于 `showcases/ai-3d-games/neon_tunnel_runner/textures/` 并锁定于 `showcase.json`。
  - M1 Gallery（`12 logical IDs, 22 subentries, 6 engine locks`）零变动；Three.js r187 目录（`docs/design/threejs-r187-coverage.md` SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）`r187_full_coverage_count` 严格维持 **`0 / 621`**。

## 1. 轨道 B 旗舰游戏：`showcases/ai-3d-games/neon_tunnel_runner/`

纯 Auto/AGE（`src/tunnel_math.at` + `src/main.at`）复刻社区 AI 霓虹隧道跑酷 3D 游戏原型，组合 Wave 1 全三波能力并以纯标量状态机保证 AV / AC / A2R 无文本依赖同源运行：

1. **W1-1 程序化几何 + 实例化（`age3d.procedural-instancing.v1`）**：`24` 环滚动脉冲霓虹圆环（`torus`）、`16` 条赛道边栏导轨（`box`）、`12` 道带三车道偏置的障碍门柱（`box`）与三件套程序化玩家飞船（`cone` 机身 + `box` 机翼 + 透明护盾球）。
2. **W1-2 多光源、雾效与动态相机（`age3d.lighting-env.v1`）**：随车道 `.ship_x` 联动的动态追尾相机、青蓝/品红双霓虹点光源、受击红色闪光点光源 `.hit_flare`、半球环境光/方向主光及线性纵深雾效 `fog3d`。
3. **W1-3 PBR 贴图、透明叠加与 HDR Bloom（`age3d.materials-postfx.v1`）**：CC0 离线金属表面漫反射/切线法线/电路自发光/粗糙度 PNG 贴图、可切换半透明 `additive` 能量护盾（`.Shield`）、ACES ToneMapping 与 HDR Bloom（`.postfx3d`）。
4. **可玩状态机（`Ready` / `Left` / `Right` / `Shield` / `Hit` / `Restart`）**：全态共 6 个 `draw_calls`、55 个GPU 实例、6 次初始网格上传；`Left+Shield` 较 `Ready` 变更 `116,989` 像素，`Right+Hit` 变更 `153,600` 像素，`Restart` 完整恢复 `Ready` 基线（`max_channel_diff = 0`）。

## 2. AV / AC / A2R 三端对齐总门实证（`tools/verify_wave1_gate.py --controls`）

统一验收命令：`python tools/verify_wave1_gate.py --controls`（实测 `total_s = 139.57s`，`release/age-scene-player.exe`）：

| 验证门 | 覆盖对象与命令参数 | `draw_calls` / `instances` | AC (`--ac-modules` / `--ac-load`) | A2R (`--a2r-modules` / `--a2r-load`) | 像素最大通道差 |
|---|---|---|---|---|---|
| `V-PARITY-W1-1` | `webgl_instancing_dynamic` (`--instancing --tick 0.35`) | `1` / `1000` | `1.615s` / `0.836s` | `1.215s` / `0.911s` | **0** / 255 |
| `V-PARITY-W1-2` | `webgpu_lights_pointlights` (`--lighting-env --send ShiftLights --tick 0.25`) | `6` / `29` | `1.774s` / `1.056s` | `1.510s` / `1.082s` | **0** / 255 |
| `V-PARITY-W1-3` | `webgpu_postprocessing_bloom_emissive` (`--postfx --send GlowPulse`) | `2` / `2` | `1.261s` / `0.746s` | `0.999s` / `0.781s` | **0** / 255 |
| `V-TRACK-B-GAME` | `neon_tunnel_runner`（`ready`、`left_shield`、`right_hit`、`restart` 四态 `--postfx`） | `6` / `55` | `2.075s` prep（四态 `load` 均 `0` diff） | `1.858s` prep（四态 `load` 均 `0` diff） | **0** / 255 |

- **`V-NEG-CONTROLS`**：
  - 缺失 `--ac-load` 目录具名拒绝（os error 2）。
  - 篡改 `main.acmod.json` `batch_reads[0].width`（`16 -> 3`）具名拒绝：`AC batch evaluator tunnel_rings.transform width 3 does not match expected 16`。
  - 篡改 `main.a2rmod.json` `batch_reads[0].symbol`（`a2r.batch.0.v1 -> a2r.batch.99.v1`）具名拒绝：`a2r.module.mismatch: invalid or repeated batch read 0`。
- **`V-REGRESSIONS`**：`verify_threejs_w1_1.py --controls`（`24.03s`，将原 `backend-unsupported` 断言升级为 AC 齐平与缺失 `--ac-load` 负控）、`verify_threejs_w1_2.py --controls`（`32.65s`）、`verify_threejs_w1_3.py --controls`（`28.91s`）15 个轨道 A 示例全绿，及 `tools/gallery.py validate --all`（`0.85s`，`12 logical IDs, 22 subentries, 6 engine locks`）零回归。
