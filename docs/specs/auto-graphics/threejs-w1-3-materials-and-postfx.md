# AGE W1-3 Three.js 官方材质贴图、透明混合、ToneMapping 与 HDR Bloom 示例复刻（age-examples PLAN-035）

Status: delivered in `age-examples` `PLAN-035`（消费 `auto-lang` `0f5dacd52f` 与 `auto-ui` `edc21f24` / `3b284a55` 正式交付 `IF-AGE-GFX-AV/W1-3`，完成轨道 A 第三批 5 个 Three.js r187 官方示例 AV 复刻与独立 CPU/GPU Oracle 验收）。

## 0. 消费基线与 r187 覆盖口径

- **上游锁定交付**：
  - `auto-lang` `master` HEAD：`0f5dacd52f`（`c3e1abb8a8` + `0f5dacd52f`，`age3d.materials-postfx.v1` 核心 Schema + `observe_lighting_env` AV 扩展 + 路径穿越静态防护）
  - `auto-ui` `master` HEAD：`edc21f24`（GPU PBR 贴图/透明排序/HDR Bloom 管线 + Spec `SD-W13-01`），`3b284a55`（归档 [PLAN-165](../../../auto-ui/docs/plans/archive/165-age-w1-3-materials-blending-and-hdr-bloom.md)）
  - `age-examples` 基线 HEAD：`d610d3f`
  - 冻结 r187 目录：[threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)（commit `7e89746a687bb88271253698fa108b1dd59825d0`，SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）。
- **离线原创程序化纹理（CC0-1.0）**：`tools/gen_w1_3_textures.py` 纯 Python 标准库确定性生成 `128×128` RGBA8 PNG 纹理并锁定于各 `example.json` 的 `assets.procedural_textures`（`external_assets: []`）。
- **目录与 M1 分母隔离**：5 个示例位于 `examples/threejs/`；`tools/gallery.py validate --all` 保持 M1 Gallery（`12 logical IDs, 22 subentries, 6 engine locks`）零变动。
- **AG022 口径纪律**：完整同语义全端覆盖计数严格保持 **0 / 621**；本规范仅登记下述 5 项在 **AV 阶段（`--postfx`）** 的机制复刻、独立 Oracle 与具名保留边界。

## 1. 五项轨道 A 复刻示例与实测证据

统一验收命令（零编译 `--controls`）：
`python tools/verify_threejs_w1_3.py --backend av --controls --player-bin <release age-scene-player.exe>`
工作树全套实测：`total_s = 25.044s`，`max_case_s = 3.819s`（9 项子测全部 `<= 10.0s`）。

| r187 # / ID | 上游 HTML SHA-256 | 复刻路径 | 实测指标（`draw_calls` / `instances` / `mesh_uploads`） | 关键渲染帧 PNG SHA-256（`480x320`） | 独立 Oracle 与耗时 |
|---|---|---|---|---|---|
| 149 / `webgl_materials_normalmap` | `60d920cef908de10d41e946cf0b28c3ff8dff431e310274ba0626f3307983d3b` | `examples/threejs/webgl_materials_normalmap/` | `2` / `2` / `2` | `default`: `9996a0412241`<br>`ScaleZero`: `29f312408351`<br>`StrongBump`: `d70e9daba6c1` | `V-NORMALMAP` `2.643s`：切线凹凸亮度对比 `ScaleZero(4.8)` < `default(93.43)` < `StrongBump(107.04)`，背景保持恒定 |
| 132 / `webgl_materials_blending` | `1cea23c77de561d18886dfe3612b7907276c9f46d08a2286b971bde5c6739df6` | `examples/threejs/webgl_materials_blending/` | `4` / `4` / `2` | `default`: `c851cbcf63b2`<br>`LowAlpha`: `3fde738308d3`<br>`FullAlpha`: `5edf9b7410b7` | `V-BLENDING` `2.738s`：`Additive(255.0)` > `Backdrop(187.87)` > `Multiply(133.41)`，`Normal` 混蓝且随 `LowAlpha`/`FullAlpha` 单调递进 |
| 208 / `webgpu_tonemapping` | `a45985a37e268f9b6da4b457cf8853bf14ca440c5496893f0e00782c333b4994` | `examples/threejs/webgpu_tonemapping/` | `3` / `2` / `2` | `aces`: `24fdf6a38883`<br>`DimExposure`: `5d2be0a9363d`<br>`BrightExposure`: `877fccfa10d1` | `V-TONEMAPPING/exposure` `2.659s`（`161.91 < 223.32 < 244.97`）+ `/curves` `2.966s`（`none`/`linear`/`reinhard`/`aces`/`agx` 五曲线摘要全异） |
| 144 / `webgpu_postprocessing_bloom` | `298e5809e048ab7b344e0c059a559bcfcae2fd8f2fae5d5b70262d7dcbbe154c` | `examples/threejs/webgpu_postprocessing_bloom/` | `2` / `2` / `2` | `default`: `ba4762028d0d`<br>`BloomOff`: `c5711a137644`<br>`SuperBloom`: `ead44c42bb00` | `V-BLOOM` `2.58s`：轮廓外侧光晕 `BloomOff(49.61)` 贴合背景 < `default(62.77)` < `SuperBloom(78.32)` |
| 145 / `webgpu_postprocessing_bloom_emissive` | `c5c189ae139746d82a3f2ba1b39141bacc3a92f35d1356fed5c49ed093ee46b4` | `examples/threejs/webgpu_postprocessing_bloom_emissive/` | `2` / `2` / `2` | `default`: `26b97d2d5792`<br>`NoBloom`: `fea5c08400ba`<br>`GlowPulse`: `1ff086b5e6a2` | `V-BLOOM-EMISSIVE` `2.751s`：选择性 `emissive_map` 边缘泛光 `NoBloom(27.59)` < `default(109.64)` < `GlowPulse(175.73)`，非自发光暗箱边缘维持 `36.45` 背景值 |

## 2. 负控恢复、仓外冷跑与回归门

- `V-COVER`（`1.123s`）：验证冻结 `threejs-r187-coverage.md` SHA-256、5 例 `example.json`（均保持 `0/621`）与全部 7 张 CC0 纹理 SHA-256、缺文件/篡改 SHA/篡改纹理负控，以及 `tools/gallery.py validate --all`（`12/22/6` PASS）。
- `V-RECOVER-COLD/neg-recover`（`3.819s`）：非法 `blending: "subtractive"`、路径穿越 `../escape.png` 与 `/abs/path.png`（`source.age.postfx-value`）、`--postfx --ac-modules`（`postfx.backend-unsupported`）、缺 `main.at` 拒绝与保旧恢复全绿。
- `V-RECOVER-COLD/cjk-cold`（`3.766s`）：全部 5 例连同纹理目录复制到仓外中文+空格临时目录（`<temp>/AGE 复刻测试 W1-3 冷跑 ...`）离线运行，5 项 PNG SHA-256 与仓内运行逐字节一致。
- W1-2 与 W1-1 回归门：`verify_threejs_w1_2.py --backend av --controls` 与 `verify_threejs_w1_1.py --backend av --controls` 全部 PASS。

## 3. 具名保留边界（Named Retained Gaps）

1. **外部复杂网格与 HDR 贴图**：原示例的 `LeePerrySmith.glb`、`PrimaryIonDrive.glb` 与 `VeniceSunset` / `RoyalEsplanade` HDR 贴图分别以精细程序化球体/平面/圆环、自有 CC0 离线 PNG 纹理集及 `sky3d` + 高能自发光光源替代（严格禁止未授权外部二进制资源搬运）。
2. **混合模式与后处理参数**：`webgl_materials_blending` 展示 `normal` / `additive` / `multiply` 三类混合模式，不覆盖 `subtractive` 与交互 GUI；各示例通过 `--send <Msg>` 切换关键展示态。
3. **AC / A2R 三端对齐**：当前通过 `--postfx` AV 路径验证；AC 与 A2R 同源三端及轨道 B 社区 AI 3D 游戏整包复刻留待 Wave 1 收口门统一闭合。
