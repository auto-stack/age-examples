# AGE W1-1 Three.js 官方几何与实例化示例复刻（age-examples PLAN-033）

Status: delivered in `age-examples` `PLAN-033`（消费 `auto-ui/PLAN-163` 与 `auto-lang` `306a82d9a1` 正式交付 `IF-AGE-GFX-AV/W1-1`，完成轨道 A 首批 4 个 Three.js r187 官方示例 AV 复刻、CC0-1.0 离线标定纹理清单与独立 CPU/GPU Oracle 验收）。

## 0. 消费基线与 r187 覆盖口径

- **上游锁定交付**：
  - `auto-lang` `master` HEAD：`306a82d9a1612314d580cb7c6a9cf8cc47b89dbb`（`std::age_math3d` + `age3d.procedural-instancing.v1` AV 批量执行）
  - `auto-ui` `master` HEAD：`6e77f64a5e70f35e221a9d0c780c4cea4af90e01`（代码+Spec `e86257d9`，归档 `PLAN-163`）
  - `age-examples` 基线 HEAD：`68e9091`
  - 冻结 r187 目录：[threejs-r187-coverage.md](../../design/threejs-r187-coverage.md)（commit `7e89746a687bb88271253698fa108b1dd59825d0`，SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）。
- **目录与 M1 分母隔离**：`examples/threejs/` 为后 M2 Three.js 轨道 A 独立命名空间；`tools/gallery.py` 沿用 `examples/m2/`、`examples/m3/` 豁免约定保持 M1 Gallery（`12 logical IDs, 22 subentries, 6 engine locks`）零变动。
- **AG022 口径纪律**：完整同语义全端覆盖计数保持 **0 / 621**；本规范仅登记下述 4 项在 **AV 阶段（`--instancing`）** 的机制复刻、离线 Oracle 与具名保留边界。

## 1. 四项轨道 A 复刻示例与实测证据

统一验收命令（零编译 `--controls`，`age-scene-player.exe` release 构建 `45,505,536 bytes`）：
`python tools/verify_threejs_w1_1.py --backend av --controls --out <scope> --player-bin <age-scene-player.exe>`

| r187 # / ID | 上游 HTML SHA-256 | 复刻路径 | 实测指标（`draw_calls` / `instances` / `mesh_uploads`） | 关键渲染帧 PNG SHA-256（`480x320`） | 独立 Oracle 与实测耗时 |
|---|---|---|---|---|---|
| 28 / `webgl_geometry_cube` | `022a3727ba58f70020ab9a48ac27d510e4881426f75db6d5838f044e1ed18430` | `examples/threejs/webgl_geometry_cube/` | `1` / `1` / `1` | `t0`: `3f7b3365...`<br>`step4`: `037a4509...`<br>`edit(0.55)`: `596ec046...` | `V-CUBE` `2.751s`：CPU ray-box + Lambert sRGB 误差 `<= 4/255`（`t0` 2 面、`step4` 3 面、`motion.at` 改速 3 面）；四角背景 `(44,50,61)` |
| 23 / `webgl_geometries` | `5f6d3a380d650a9c0a50d9603c34be4506a6e96fa1396f47a745f16462622b73` | `examples/threejs/webgl_geometries/` | `7` / `7` / `7` | `7344a64b...` | `V-GEOMS` `2.954s`：覆盖 `box`/`sphere`/`cylinder`/`cone`/`capsule`/`plane`/`torus` 全部 7 种 W1-1 原语；CPU 投影 7 ROI 全命中且色相/方向受光梯度正确；删 `prim_box` / `prim_torus` 负控回落天空色且 `draw_calls == 6` |
| 43 / `webgl_instancing_dynamic` | `1bb7cdf50e4d63065ec00435aa3f912fbc6329ffdfa104118ca557cf91593d92` | `examples/threejs/webgl_instancing_dynamic/` | `1` / `1000` / `1` | `t=0`: `5a97fad6...`<br>`t=0.5`: `af8767bf...`<br>`t=1.0`: `d9ee397a...` | `V-INST-DYN` `4.252s`：`math3d` 波浪矩阵 + 逐实例颜色随 `--tick` 演化，两帧间像素变化占比 `31.04%` / `31.32%`，中心区均通道变化 `30.84`，零网格重传 |
| 44 / `webgl_instancing_performance` | `241ca59d6decbeb027fb17a13a89b364c626141bbb18fabda594a832e7514e2d` | `examples/threejs/webgl_instancing_performance/` | `src(1000)`: `1` / `1000` / `1`<br>`bench/instanced16`: `1` / `16` / `1`<br>`bench/naive16`: `16` / `16` / `1` | `perf1000`: `62c01731...` | `V-INST-PERF` `3.841s`：`N=1000` 单 DrawCall（冷 `0.9615s` / 热 `0.9517s`）；`N=16` 同源对照 `1` vs `16` DrawCall（`0.6884s` vs `1.0677s`），像素差异 `max_abs_pixel_diff == 0` |

## 2. 原创离线资产与许可清单

由纯 Python 标准库脚本 `tools/generate_threejs_w1_1_assets.py` 确定性生成（`CC0-1.0` 自有原创离线资产，无外部第三方贴图再分发）：

| 示例 | 文件 | 规格 | 许可 | SHA-256 |
|---|---|---|---|---|
| `webgl_geometry_cube` | `assets/uv_calibration_quadrants.png` | `256x256` RGBA8 四象限+箭头标定图 | `CC0-1.0` | `61054382257a20525bccf498ca53e94c491e6e01f730663436800fd5a3436506` |
| `webgl_geometries` | `assets/uv_grid_calibration.png` | `256x256` RGBA8 8×8 UV 格标定图 | `CC0-1.0` | `6d61c133d8a9428634f5ceb7821066d8976cae87bfd1a5687a690625064ee5e5` |
| 两例共用 | `assets/LICENSE.txt` | `313 bytes` (LF) | `CC0-1.0` | `ccd914cc99d7051b196f897f9981e1e08074ae2a3ecf5afd2ebaf0447e1cb495` |

## 3. 负控恢复、仓外冷跑与回归门

- `V-COVER`（`0.715s`）：冻结 `threejs-r187-coverage.md` SHA-256、4 例 `example.json` 元数据、资产 manifest SHA-256、缺例/篡改 PNG 负控及 `tools/gallery.py validate --all`（`12/22/6` PASS）。
- `V-RECOVER-COLD/neg-recover`（`2.745s`）：坏原语名 `kind: "pyramid"`（`procedural-kind` + 上一合法 PNG SHA-256 保旧 + 修复后冷重跑逐字节恢复）、`count: 16385`（`procedural-budget`）、`NaN` 变换（`procedural-nonfinite`）、`--instancing --ac-modules`（`instancing.backend-unsupported`）、缺失 `main.at` 及缺失标定 PNG 资产恢复全部闭合。
- `V-RECOVER-COLD/cjk-cold`（`3.656s`）：将 4 例工程完整复制到仓外中文+空格路径（`<temp>/AGE 复刻测试 W1-1 冷跑 ...`）离线渲染，PNG SHA-256 与统计 JSON 与仓内运行逐字节一致。

## 4. 具名保留边界（Named Retained Gaps）

以下上游 r187 能力明确不在 `W1-1` / `PLAN-033` 闭合，按后续波次路线推进，绝不虚标：
1. **`primitive3d` 纹理贴图槽（`albedo_map`）**：底层 7 种程序化几何已产出规范 `[0, 1]` UV0 且 CC0 UV 标定 PNG 已随仓清单受控；`view-3d` 原语作者 Schema 当前使用线性 RGB `color`，`albedo_map` 纹理采样绑定留待后续波次闭合。
2. **环境光/IBL 与相机控制**：`RoomEnvironment` / `PMREMGenerator` 留待 `W1-2`；`OrbitControls` / lil-gui 交互控件留待 `W2-1`（当前采用默认固定相机与预设角速度/tick 驱动）。
3. **非一级几何与加载器**：`ParametricGeometry`、`LatheGeometry`、`IcosahedronGeometry`、`CircleGeometry`、`RingGeometry`、`BufferGeometryLoader`、`MeshNormalMaterial` 及 MSAA 记为保留差异。
4. **AC / A2R 三端对齐**：本包为 AV 首发验收（`--instancing` 下传 `--ac-*`/`--a2r-*` 具名返回 `instancing.backend-unsupported`）；AC 与 A2R 同源三端及轨道 B 社区 AI 3D 游戏整包复刻留待 Wave 1 收口门统一闭合。
