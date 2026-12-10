# AGE W1-2 Three.js 官方光照、天空、IBL 与雾效示例复刻（age-examples PLAN-034）

Status: delivered in `age-examples` `PLAN-034`（消费 `auto-lang` `db9d8718e4` 与 `auto-ui` `af914315` / `9b049e83` 正式交付 `IF-AGE-GFX-AV/W1-2`，完成轨道 A 第二批 6 个 Three.js r187 官方示例 AV 复刻与独立 CPU/GPU Oracle 验收）。

## 0. 消费基线与 r187 覆盖口径

- **上游锁定交付**：
  - `auto-lang` `master` HEAD：`db9d8718e4`（`age3d.lighting-env.v1` 核心 Schema + `observe_lighting_env` AV 观察）
  - `auto-ui` `master` HEAD：`af914315`（代码 + Spec `SD-W12-01`），`9b049e83`（归档 [PLAN-164](../../../auto-ui/docs/plans/archive/164-age-w1-2-lighting-sky-ibl-and-fog.md)）
  - `age-examples` 基线 HEAD：`d44294e`
  - 冻结 r187 目录：[threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)（commit `7e89746a687bb88271253698fa108b1dd59825d0`，SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）。
- **目录与 M1 分母隔离**：6 个示例位于 `examples/threejs/`；`tools/gallery.py validate --all` 保持 M1 Gallery（`12 logical IDs, 22 subentries, 6 engine locks`）零变动。
- **AG022 口径纪律**：完整同语义全端覆盖计数严格保持 **0 / 621**；本规范仅登记下述 6 项在 **AV 阶段（`--lighting-env`）** 的机制复刻、独立 Oracle 与具名保留边界。

## 1. 六项轨道 A 复刻示例与实测证据

统一验收命令（零编译 `--controls`）：
`python tools/verify_threejs_w1_2.py --backend av --controls --player-bin <release age-scene-player.exe>`
工作树全套实测：`total_s = 26.321s`，`max_case_s = 4.72s`（9 项子测全部 `<= 10.0s`）。

| r187 # / ID | 上游 HTML SHA-256 | 复刻路径 | 实测指标（`draw_calls` / `instances` / `mesh_uploads`） | 关键渲染帧 PNG SHA-256（`480x320`） | 独立 Oracle 与耗时 |
|---|---|---|---|---|---|
| 61 / `webgl_lights_hemisphere` | `e79713c62965513d9a020de4f389314aaf6d184170ab39466becaef0af32a70c` | `examples/threejs/webgl_lights_hemisphere/` | `6` / `5` / `4` | `base`: `285f3895...`<br>`ToggleHemi`: `0d1b2569...` | `V-HEMI` `1.775s`：球体上下极冷蓝/暖橙半球照度响应、`--send ToggleHemi` 极性反转、远柱线性蓝雾混合 |
| 69 / `webgpu_lights_pointlights` | `df7d3bf9bc2d6ff7e6b38c0cff7ce8bbd6686d8a9a43110471c70f32b4222a12` | `examples/threejs/webgpu_lights_pointlights/` | `6` / `29` / `5` | `base`: `d44b3483...`<br>`ShiftLights`: `d3d20f24...`<br>`tick(0.5)`: `98a8ef45...` | `V-POINTS` `4.149s`：4 彩色点光、自发光指示球、`ShiftLights` 左右颊色移、`--tick 0.5` 环绕运动零重传 |
| 73 / `webgpu_lights_spotlight` | `02ada0ac1033b938a9af60a43a93abfd91bef2e5cb0f3adc5f053dec206a1bd1` | `examples/threejs/webgpu_lights_spotlight/` | `4` / `4` / `4` | `base`: `b2bbae52...`<br>`TightCone`: `ca7983e1...`<br>`WideSoft`: `36bcf230...` | `V-SPOT` `2.63s`：中心强亮 > 远边；`TightCone`（`penumbra=0.0`）硬边截断中环 vs `WideSoft` 平滑扩展 |
| 197 / `webgpu_sky` | `a2726dec5915e7453f6ebfe6e30129a229db9fefc13ef6c228f6c3915c8b5c7b` | `examples/threejs/webgpu_sky/` | `2` / `1` / `1` | `HighNoon`: `b476c80c...`<br>`Sunset`: `34ff963a...`<br>`Hazy`: `01e5a7d9...` | `V-SKY` `2.695s`：`HighNoon` 天顶蓝（`B>R`）、`Sunset` 暖金地平线（`R>B`）、`Hazy` 浑浊散射三帧全异 |
| 97 / `webgpu_materials_envmaps` | `1dd791707cee269e27b98ad081ea019f1f2e36ea42874aaf04d26b506d1ef395` | `examples/threejs/webgpu_materials_envmaps/` | `3` / `3` / `1` | `room`: `6286cfb0...`<br>`sky`: `5c5e3551...`<br>`studio`: `e2ed3286...`<br>`DimEnv`: `1250fae2...` | `V-ENVMAP` `3.295s`：纯 IBL 驱动光滑金属 > 粗糙金属亮度、陶瓷红球、`room`/`sky`/`studio` 三类全异与 `DimEnv` 变暗 |
| 41 / `webgpu_fog_height` | `75419bb102d8b7a0c1f103a292d85e558c9d8cc5feabb8b04a79431711258468` | `examples/threejs/webgpu_fog_height/` | `5` / `5` / `2` | `height`: `81b40d40...`<br>`ClearFog`: `bd46d3b4...`<br>`linear`: `dd19305c...`<br>`exp2`: `954a9144...` | `V-FOG` `3.346s`：低处红箱入雾变蓝（`B>R`）而高处红箱保持鲜红、`ClearFog` 恢复、`linear`/`exp2` 远距起雾 |

## 2. 负控恢复、仓外冷跑与回归门

- `V-COVER`（`0.81s`）：验证冻结 `threejs-r187-coverage.md` SHA-256、6 例 `example.json`（均保持 `0/621`）、缺文件/篡改 SHA 负控，以及 `tools/gallery.py validate --all`（`12/22/6` PASS）。
- `V-RECOVER-COLD/neg-recover`（`2.901s`）：非法 `fog3d.mode: "volumetric"`（`lighting-value` 拒绝 + 旧 PNG 保旧）、超限 17 `pointLight`（`lighting-budget`）、`--lighting-env --ac-modules`（`lighting-env.backend-unsupported`）、缺 `main.at` 拒绝与修复后逐字节恢复。
- `V-RECOVER-COLD/cjk-cold`（`4.72s`）：全部 6 例复制到仓外中文+空格临时目录（`<temp>/AGE 复刻测试 W1-2 冷跑 ...`）离线运行，6 项 PNG SHA-256 与仓内运行逐字节一致。
- W1-1 回归门：`python tools/verify_threejs_w1_1.py --backend av --controls` 全绿。

## 3. 具名保留边界（Named Retained Gaps）

1. **外部复杂网格资产**：原示例引用的 `Flamingo.glb`、`WaltHead.obj`、`Lucy.ply` 采用纯 Auto 程序化组合几何代理（遵循无外部未授权资产搬运规则）。
2. **环境贴图与阴影**：`webgpu_materials_envmaps` 采用 `age3d.lighting-env.v1` 解析程序化 IBL（`"room"` / `"sky"` / `"studio"`）；`directionalLight`/`spotLight` 实时阴影贴图、自定义 `ShaderMaterial`/`MeshPhongNodeMaterial` 节点与 `OrbitControls` GUI 留待后续波次。
3. **AC / A2R 三端对齐**：当前通过 `--lighting-env` AV 路径验证；AC 与 A2R 同源三端与轨道 B 社区 AI 3D 游戏整包复刻留待 Wave 1 收口门统一闭合。
