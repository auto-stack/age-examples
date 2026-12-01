# 综合示例：基础 UI + 2D + 3D 同应用（PLAN-021 / M2-10，054 v2）

一个真实 Auto 应用在一个原生窗口里同时呈现**基础 UI 控件**、**二维图元**与
**三维几何**：普通 `view` 的 row/column/text/button 与 `view-2d` / `view-3d`
嵌入区域组合；区域可声明在**普通 use 组件**内并随实例化获得独立身份；条件
呈现卸载整棵子树（含区域）时另一实例与 root 区域继续活跃。所有业务
（按钮、区域点击、计数、Tick）由 Auto `model/msg/on` 执行，Rust 仅承担
平台/呈现/输入适配。

- 合同：[PLAN-021](../../docs/plans/021-age-mixed-ui-2d-3d-application.md)（r2）
- 引擎（实际交付消费）：auto-ui `PLAN-054` + `PLAN-064` @ `9c13cca4`，
  规范 `docs/specs/auto-graphics/node-mixed-regions-lifecycle.md`
- 生成器：`node2d-lower --profile node-ui-mixed-regions`
- 固定锁：[engine-locks/auto-ui-054.json](../../engine-locks/auto-ui-054.json)

## 目录

| 路径 | 内容 |
|---|---|
| `src/main.at` | root `Showcase`：计数/点击计数 + 推进/复位按钮 + `view-2d layer2d` + `view-3d layer3d` + `Pair` |
| `src/pair.at` | 普通组件：两个同定义 `Dial` 实例（a/b），`if .show` 条件挂卸 a 的整棵呈现；bool 文字槽 |
| `src/dial.at` | 普通组件：局部状态 + 按钮 + `view-2d dial` 区域（区域点击回传自身状态） |
| `generated/mixed-regions/` | 提交的 v2 产物：`ui.json`（`autographics.node-ui-mixed-regions/2`）、`world.at`、`closure/`、`identity.json` |
| `tools/run.py` | 公开启动：校验固定引擎 SHA 后用 054 交付窗口入口打开 |
| `tools/verify.py` | 验收：身份/冷再生/源变更/负控/消费入口/离屏契约/真窗口探针 |
| `tools/package.py` | 离线包 A→B |
| `checks/` | 示例级验收 harness（离屏契约 + 真窗口 posted 探针） |
| `showcase.json` | 机器可读项目清单 |

`showcases/` 是独立综合示例区：**不改变** Gallery 12 逻辑项 / 22 入口 / 47 变体，
也不替代两个完整游戏；不进入 Gallery 分母。

## 使用

```powershell
# 公开启动（真实窗口）
python showcases/ui-2d-3d/tools/run.py --engine <mixed_regions_window.exe>

# 全量验收（需要固定 auto-ui 源码树 @ 9c13cca4 + 重建 generator/engine）
python showcases/ui-2d-3d/tools/verify.py --controls `
  --engine-root <auto-ui@9c13cca4> `
  --generator <node2d-lower.exe> --engine <mixed_regions_window.exe>

# 离线包 A→B（见 package.py 文档串）
python showcases/ui-2d-3d/tools/package.py --out <DIR> --engine-root <auto-ui@9c13cca4> --lang-root <auto-lang@30b396d72>
```

重新生成产物：

```powershell
<node2d-lower.exe> --profile node-ui-mixed-regions --entry src/main.at --out generated/mixed-regions
```

再生必须字节一致（`ui.json`/`world.at`/`closure/`；`identity.json` 仅
`provenance.product` 随输出目录名变化）。

### Windows AC 离线包

AC 发布锁绑定原生成产物、预编译模块、机器回执及 `mixed_regions_window.exe`。
解包后用锁指定的 Windows x64 运行器启动。指定帧数时会同时记录实际装载的后端。

```powershell
python showcases/ui-2d-3d/tools/package.py --out <out> --ac-release <release>/ac-release.json
# 在解包目录执行
python tools/run.py --engine <mixed_regions_window.exe> --ac-release ac-release.json --frames 120 --report <report-dir>
```

## 覆盖（M2-10 / G-M01..09）

同窗三类真实内容；root 按钮 → Auto → UI 文字 + 2D 位移 + 3D 变换；两个区域
点击各自回传 Auto（共享点击计数）且与按钮互斥；两个同定义组件实例隔离
（`Dial` a/b 各自 value）；**区域级条件挂卸**：`if .show` 卸载 a 的呈现/区域，
b 与 root 区域保持；重挂为新挂载代次、实例状态保留、旧代次事件具名拒绝；
显式 `step` 恰一次 owner 推进（root Life.Tick），重绘/layout 不代 Tick；
真实窗口 resize 后按重读布局继续路由（本机 DPI scale=2.0 实测）；
Stop/新 Run 拒绝旧代事件；坏 `world.at` / 错 schema 被消费入口具名拒绝，
精确修复后同一入口恢复。活区域全应用恰为 4（054 上限边界）。

## 具名边界

- 054 冻结切片：区域内仍不支持 If/Group/Instance/坐标载荷/float 绑定；
  本示例不声明这些。
- 每 def 文字/按钮共用 4 个 64B 槽：root 四槽为 count/clicks/推进/复位；
  `Pair` 用 2 槽（显隐按钮 + bool 文字）、`Dial` 3 槽（含静态中文标签与 bool 文字）。
- 054 生成器对 **≤2 文字槽的 def** 曾生成未声明的 `*_text_b_*` 引用（编译期
  `Undefined variable`）；auto-ui/PLAN-065 `55c20a86` 已修复并由 AG025 T-03
  实际消费：本示例不再保留占位第三槽，`Pair` 2 槽编译/运行/2:1 断言全绿
  （H-15 关闭；见 PLAN-025）。
- 原生 SendInput/焦点捕获/DPI 真切换为手工/授权门；posted 与离屏分层记录。
- 混合切片无自定义 2D/3D 资产通道（过程化图元 + Iced 内置字形）。
