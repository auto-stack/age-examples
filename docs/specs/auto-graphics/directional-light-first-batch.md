# AGE 正式方向光、硬阴影与首批独立验收（ag-examples PLAN-030）

Status: delivered by ag-examples PLAN-030（消费 `auto-ui/PLAN-080` 正式公共 typed 光影端口，同源多模块 Auto 工程经 AV、AC `ac.mod/1` 与 A2R `a2r.mod/1` 三端零回退执行，独立 CPU Lambert / ray-AABB Oracle 实测闭合）。

## 0. 范围与 r187 基线边界

`examples/m2/directional-light/` 是普通 Node 3D 光影正式样例，与 M1 Gallery（`12/22/6`）及 `catalog/index.json` 相互独立。

- 上游消费：`auto-ui/PLAN-080`（`LightParams::admit`、`admit_declared`、`LightError`、`MeshPipeline`、`MeshStore`、`DeviceToken`）、`auto-lang/PLAN-979`、`auto-lang/PLAN-981`。
- `threejs-r187-coverage.md`（SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）完整同语义覆盖保持 **0/621**；本批仅对 `webgl_shadowmap`（`G3-C01..C03`）与 `webgl_geometry_cube`（`G3-C04`）建立 **partial** 映射，未覆盖多灯、PBR、透明、CSM/PCSS、外部 glTF/HDR 或浏览器 WebGL。

## 1. 单源多模块结构（`examples/m2/directional-light/src/`）

共 4 个普通 Auto 模块（`example.json` 声明，无 Rust 光影业务复写）：

1. `resources.at`：声明原创 MIT 程序化网格路径（`assets/{receiver_plane,caster_cube,tilted_plane}.json`）与固定环境光系数 `0.25`。
2. `light.at`：纯 Auto 光参数常量与步进辅助（`light_tick_step() = 0.1`、`max_directional_lights() = 1`、`clamp_energy_step`）。
3. `scene.at`：局部 Node 组件 `Marker`（含 `hits` 模型与 `Ping` 消息），在主场景实例化为 `marker_a` 与 `marker_b`，用于验证 2:1 实例局部事件隔离。
4. `main.at`：根节点 `LightRig`，持有方向 `(dir_x, dir_y, dir_z)`、能量 `energy`、颜色 `(col_r, col_g, col_b)`、阴影开关 `shadow_on`、遮挡物偏移 `(caster_x, caster_y, caster_z)`、灯数 `light_count`、非均匀缩放开关 `scale_mode` 与错误测试开关 `bad_nan`，响应 `Life.Tick` 及方向/能量/颜色/阴影/遮挡/双灯/坏值/`PingA`/`PingB`/`Reset` 消息。

## 2. 六项首批能力（`G3-C01..G3-C06`）

| ID | 覆盖范围 | 独立 Oracle 与验证入口 |
|---|---|---|
| `G3-C01` | 多模块 Node 声明、源码 span 错误诊断、单灯上限、第二灯 `Unsupported` 拒绝与 2:1 `Marker` 局部事件 | `V-BACKEND` + `V-RECOVER` |
| `G3-C02` | 有限非零三维方向/归一、energy `0/0.5/1`、固定 ambient `0.25`、平行 Y-up 正控、暖色 `(1,0.5,0.25)` 与坏值拒绝 | `V-LIGHT`（独立 CPU Lambert sRGB 每通道容差 `<= 3/255`） |
| `G3-C03` | 单张 `2048² Depth32Float` 硬阴影、移动遮挡物/反转方向、阴影开关与禁 shadow pass 负控 | `V-SHADOW`（独立 ray-AABB 解析交点） |
| `G3-C04` | 原创平面 + 立方体 opaque 平色、非均匀缩放 `(2,1,0.5)` 逆转置法线与受影/亮面 ROI | `V-LIGHT` + `V-SHADOW` |
| `G3-C05` | 同源 AV / AC (`ac.mod/1`) / A2R (`a2r.mod/1`) 真实生成编译运行、改 `light_tick_step` 三端结果同变、无 VM 回退 | `V-BACKEND` + `V-LIGHT` + `all/V-PARITY` |
| `G3-C06` | 坏光/坏资产保旧与修复后冷 Run、20 轮 Run/Stop/resize、`DeviceToken` epoch、warm mesh 零重传、仓外中文空格冷包与真窗口键鼠 | `V-RECOVER` + `package_directional_light.py --verify-b` |

## 3. 验收与冷包工具链

- `tools/verify_directional_light.py --prepare-only`：一次性构建 debug runner 并预编译 `main` 与 `tick25` 源改变体的 AC/A2R 产物。
- `tools/verify_directional_light.py --backend all --controls`：零编译运行全部门禁与三端逐帧一致性对比，单用例均 `<= 10.0s`。
- `tools/package_directional_light.py --verify-b`：生成 `directional-light-av-source.zip`、`directional-light-ac-cold.zip` 与 `directional-light-a2r-portable.zip`（均不含 `.rs`/`.pdb`/`target/`），并在仓外中文空格路径、干净环境变量下验证冷启、真实 OS 窗口按键改光及坏资产修复恢复。
