> 外仓历史记录：`auto-lang/PLAN-880`，保持原archived终态/历史编号；不占ag-examples本地001起的新序列，不作为本地取号最大值。

# PLAN-880 Gallery Contract（T-02 冻结，2026-10-29）
> 管理记录迁移（2026-10-29）：本档案/附件现归ag-examples/docs/plans管理；保持archived终态、原plan_revision与全部历史验收记录。功能合同未重开；源文件原字节SHA见本仓docs/plans/README.md，历史提交保留在auto-lang。


状态：**冻结**。本合同是 work 阶段 T-03..T-05 的执行约束；变更须走 needs_replan/new。
基线：[879/880 规划基线](../../../../../../../../auto-lang/docs/plans/attachments/879/planning/baseline.md)；规划输入见 [Plan §4](../../../archive/880-autographics-gallery-character-and-cameras.md)。

## 1. 固定输入与身份（AC-01）

| 输入 | 身份 | 来源与补齐收据 |
|---|---|---|
| AG 树（唯一权威） | git `1cc68aba012f76951af2556763a5fb21be6a6c8b`（875 最终交付，含 874；auto-lang 仓 `autographics-dev` 历史可达） | `git archive` 导出到 `D:/autostack/plan-artifacts/plan-880/consumer-package/`（`experimental/{autographics-auto-driver, autographics-prototype}` + 根 `.cargo/config.toml` blob `992c9e1e`，32MiB PE 主栈构建配方） |
| 逐文件来源清单 | `plan-artifacts/plan-880/consumer-package/plan880-consumer-identity.json`（1385 文件 = 内容 704 + SDK 681 + .cargo 配置 1） | 本地生成脚本 `make_consumer_manifest.py`；核验：702 身份条目全覆盖、无孤儿、无缺失（ALL CHECKS PASS）；清单 sha256 `6f100c8831fec918127b12a801a27042c445ca57e20c096fbc95132d4c0f44a6` |
| plan875-identity.json（登记补齐件） | sha256 `fc0f0c894ac85081ac1ff68226040104a5ff9349e0aa9e3544397232796a58bd` | 875 保留 consumer 包原件；与 879 基线登记值一致 |
| SDK 保留副本 `.sdk-source` | 681 文件 / 17 本地包 | plan-875 保留包同名目录复制；`prepare_sdk --verify-only` PASS（本次导出实测） |
| 工作区锁 | auto-driver Cargo.lock blob `47176cc00bbfd7ea53bab4cf09fc1310bf687ff0`；prototype `bc7287b5c63e70d3fcacc8b6d08b82e9d2d33eb6` | 与 ag-examples 根 `engine-lock.json` 记录逐字节一致（861→875 未变） |
| ag-examples 内容仓 | master `6a223d9b3637ee1ce9a00335c8ee4f46d3832b26`，worktree `D:/autostack/.wt/lang-880/ag-examples`，分支 `codex/plan-880-dev` | git worktree add 实测 toplevel/分支/HEAD 全符 |

**身份偏差裁定（T-01 发现，不回 new 的理由）**：875 保留 consumer 包中 12 个文件
（`api/runtime_camera2d_v1.at`、`src/authoring/{host.rs,mod.rs}`、`src/authoring/host/{commands,panel,play_adapter}.rs`、
`src/bin/authoring/{cli,probes}.rs`、`tests/runtime_camera_api.rs`、`tools/{check_runtime_camera,package_consumer,verify_source}.py`）
为**无 Git 来源的第三态**（≠身份清单 ≠git@1cc68aba0 ≠auto-ui@4adf2d0——保留包是 R1 提交前的工作树快照）。
按基线"无来源件不可借用"：**880 消费包全部取 git@1cc68aba0 态，12 个第三态文件不消费**；
27 个 motion-evidence 证据日志取 git@1cc68aba0 新态（身份清单停留在 874 刷新，属清单过期而非内容问题）。
代价与对冲：880 的 runner 从 1cc68aba0 态新构建（875 证据由新跑的验收重建，不继承），T-02 整路径探针 + T-04 全套 V-02/03 即是新鲜验证。

## 2. 四入口与内容分母（AC-03/04/05）

目录最终形态：8 逻辑项 / 14 必需子入口；g01..g06 原样（各自原 pin 与 acceptance 记录不动）。

| 子入口 | scene（字节消费→仓内路径） | behavior（api） | 对照源 |
|---|---|---|---|
| `g07/layout-a` | `character3d/layout_a.agscene` `8f17c332…` → `examples/g07-character3d/layout-a/scene.agscene` | `main.at` `405f1863…`（`character3d`） | `main-fast.at` `6e9c25ef…` |
| `g07/layout-b` | `character3d/layout_b.agscene` `02549310…` → `layout-b/scene.agscene` | `main.at`（同上共享文件） | `main-fast.at` |
| `g08/2d` | `runtime-camera/two/layout_a.agscene` `41271e97…` → `examples/g08-runtime-cameras/2d/scene.agscene` | `main.at` `cf08e7d7…`（`camera2d`） | `main-alt.at` `e9354af5…` |
| `g08/3d` | `runtime-camera/three/layout_a.agscene` `46b2bb9c…` → `3d/scene.agscene` | `main.at` `df84fcb7…`（`camera3d`） | `main-alt.at` `2c647b5a…` |

场景全部 `autographics.scene/2`、零内嵌 behavior、零资产（validate_scene 现有路径直接覆盖）。
内容仓拥有路径/文档/元数据；**字节不改**（对照 = 源码变体文件，非编辑原文件）。
catalog 新能力：g07→`C07`（3D character），g08→`C08`（runtime cameras）；g07 子入口 dimension `3d`，g08/2d `2d`、g08/3d `3d`。

**期望值锚（来自已交付源/几何，独立公式只做 expected）**：
- G07：四向/对角归一 0.70710678、speed4 vs main-fast speed5 同 tick 位移比 >1.2（874 样式）、layout-a 不坠（min_y>-1）、layout-b 坠坑（min_y<-3）、z 墙 x=6、clearance 0.002、jump8/gravity20。
- G08/2d：rect x[0,30] y[-4,12] viewport 12x8 → 夹界中心 ∈[6,24]，800×380 面 letterbox 570×380、双侧 115px；alt 配置 rect x[4,26] y[-2,10] viewport 8x6 → 内容 506.67×380、边条 ≈146.67。
- G08/3d：orbit dist8/pitch45°/perspective、zoom 1.1/notch ∈[4,12]、drag 0.25°/px、yaw90°世界方向转 90°（basis 由 Host 计算经 publish、Auto 常数归一）、alt=dist6/pitch30°/ortho16；角色/相机同 tick co-publish；Pause/Stop/neutral 恢复。

## 3. 按项锁 schema（AC-02）

- 根 `engine-lock.json`（861）**逐字节不动**；schema 仍 `ag-examples.engine-lock/1`。
- 新文件 `engine-locks/plan875.json`，schema `ag-examples.engine-lock/1`（同一校验器），内容 = §1 固定输入：
  `engine.commit=1cc68aba0…`、`sdk_pin=7b987ca8…`、`sdk_files=681`、`sdk_local_packages=17`、
  `workspace_locks`（§1 两 blob）、`platform`（windows-x64/native-research/1200x800-logical/32MiB+16MiB 栈）、
  `runner.binary=autographics-authoring`、`runner.sha256=<T-02 实测新构建>`、`runner.build="cargo build --locked --offline --bin autographics-authoring"`、
  `runner.consumer_verified=[本计划实测收据]`、`identity.manifest="plan880-consumer-identity.json"` + 其 sha256（新增字段，可选段，校验器容忍缺省）。
- example.json 的 `engine.lock` 字段指向**仓根相对锁路径**：g01..g06 保持 `"engine-lock.json"`；g07/g08 = `"engine-locks/plan875.json"`。
- 解析规则（gallery.py 升级）：锁路径必须受控 root 内相对常规文件（复用 `is_regular`/逃逸检查，但以 root 为界）；拒绝绝对/`..`/反斜杠/链接/reparse/未知 schema/缺段/身份字段非法。
- **引擎-锁绑定拒绝**：`--engine` sha ≠ 本项锁 runner.sha256 → launch/validate/package/acceptance 一致拒绝（V-01 负控：861 runner 打 G08 拒、875 runner 冒 g06 拒）。

## 4. 真实 CLI（正常用户入口）

launch argv（数组传参，无 shell 拼接；与既有 `build_launch_argv` 同形）：
```
<engine> --open <scene绝对路径> --behavior <script绝对路径> --behavior-api character3d|camera2d|camera3d [--frames N] [--report PATH]
```
- 正常 launch **不加任何 probe 参数**；`--open` 打开编辑器不自动 Run；`--frames/--report` 无输入不证明玩法；`--inspect` 只证明加载/静态渲染。
- 工具只校验与传参；不嵌算法。用户玩法 = 打开 Run + 键鼠。
- README（每示例）：操作步骤/支持拒绝（错引擎、错 API）/源码对照（swap main↔main-fast 或 main↔main-alt 后重开 Run）/恢复（Stop 后重开）/平台边界（windows-x64，其余未测）/引擎获取（engine ZIP 或从固定输入自建）。

## 5. Runner 身份（T-02 实测冻结）

- 构建：`CARGO_TARGET_DIR=plan-artifacts/plan-880/target cargo build --locked --offline --bin autographics-authoring`（消费包内只读，产物外置；在包内 CWD 构建使根 `.cargo/config.toml` 生效，exit 0）。
- runner sha256：`6c461c35125d75f957a79421ce53fb37ac2c6eef47e7d107f6fa791c350d6b59`（debug/default profile + 32MiB PE 主栈配置；本计划一切验收记录只绑此 sha）。
- **T-05 修正**：首个构建（`df0a8077…`）缺根 `.cargo/config.toml`，主线程默认栈在 `--inspect` 解析 scene/2 时溢出；补入 blob `992c9e1e` 后重建为本 sha，验收全量重跑（oracle 不变、记录重钉）。
- 禁止抄 875 报告的 exe hash（875 收尾重建与原测量已不一致）；本计划一切验收记录只绑定上行实测 sha。
- 引擎源码零改动；不跑根 cargo t/tf/tv/tu/docs_gen；AG 全量套件不进合并门（里程碑档）。

## 6. 离线构建栈与补齐件

- 第三方 crate registry：本机 cargo 缓存是**明确前置**（`--offline` 实测通过即冻结该前置声明；引擎 ZIP 不含 registry）。
- 引擎 ZIP 内容 = 消费包源树（含 `.sdk-source` 681 件 + identity 清单）+ 预构建 `autographics-authoring.exe`（sha=§5）+ 构建说明。解包后可离线重建（`--locked --offline`）或直接用预构建 exe。
- 两个示例 ZIP（g07、g08）：含本项全部子入口/README/`engine-locks/plan875.json`/过滤后 catalog/工具/acceptance 记录/许可；**不含**旧六项与根 861 锁也必须可 validate/launch（锁解析不回落根锁）。
- A→B 搬迁：解到 A → validate + 无窗口运行 + 保存 → 搬 B → 重开语义与 hash 一致；错 hash/缺件/坏 lock 拒绝，修复后绿（V-05）。

## 7. 无窗口整路径 oracle（T-02 先验，已贯通）

探针模式（= 875 `tests/{character3d_samples,runtime_camera_host}.rs` 的公开消费面，外部 workspace 复用同一 API）：
```
Storage::load(<实际 .agscene>) → Document
Host::with_project(doc, assets, None)            # GpuDevice::new + SurfaceRuntime（OffscreenTarget，无窗口）
SourceSnapshot::from_bytes_for(name, bytes, Api::{Character3V1|Camera2V1|Camera3V1})
h.start_user_snapshot(snapshot) → h.play        # 真实 Run
step(): play.resume → char_held_restore(bits) → dispatch(Action::default()) → pause_play → settle(h.frame(None) until !pending, 31s 截止)
观测：h.play.camera_frame()/last.frames（角色位移）、h.rt.content(two).commands（letterbox bar draws）、
      h.rt.content(three).view_proj（对 glam 独立公式）、h.rt.capture(surface,label) → PNG 字节（无窗口 GPU 内容）
```
- 先验结论：**可行**（2026-10-29 实测：`wholepath-probe` 13/13 检查 PASS、exit 0——G07 两布局真跑（贴地/坠坑/归一/speed4→5 位移比 1.25）、G08/2d 夹界 (6,1)→follow∈[6,24]、letterbox 双 bar 115×380、PNG 800×380、G08/3d orbit dist=8/pitch=45°/perspective+相机相对位移、三张 PNG 落盘）。探针源码与输出：`plan-artifacts/plan-880/wholepath-probe/`、`wholepath-probe-out/`（本地证据）。
- 栈护栏（875 既有事实，本计划沿用）：相机装配组合解析深度超默认主栈——探针/验收体一律跑 64MiB 专用线程（`std::thread::Builder::stack_size(64<<20)`）；`runtime_camera3d` 的 `camera_frame().pitch` 单位为**度**。
- 边界：适配 workspace（`checks/gyb/`）是测试 oracle + 公共消费者，不进正常玩法；不改引擎/tests、不触 private 模块、不发 OS 事件；build 配置/依赖锁/源 hash 绑进验收记录。
- 期限：settle 31s/host deadline、launch 默认 timeout 120s、单适配测试文件 `--test-threads=1`。

## 8. 证据复用清单（OS 暂停政策下）

| 证据 | 复用方式 | 边界 |
|---|---|---|
| 874/875 真 OS 输入路由证据 | 仅用于"未改引擎/router + 字节相同样板"的能力来源，**注明旧 runner/项目身份** | 880 新包/新路径/新 runner 的验收不继承 OS 证据 |
| 875 `runtime-camera-reports/`（window/host/sampling JSON+PNG） | 参考值来源（期望锚推导），不冒充本次新证据 | 报告 sha 属 875 runner；880 记录只绑 §5 sha |
| 861 旧六项（G01..06） | 原样保留原 pin/acceptance | 无窗口抽样需记录所选项 + 未变复用依据 |
| 本次全部新证据 | 无窗口（本合同 §7 路径）+ PNG/JSON 落 `plan-artifacts/plan-880/` | attachments 只入 *.md 摘要/合同；仓内只放产品小预览与验收索引 |

未测项诚实登记：浏览器在线/移动端/远端发布 = 非目标；OS 窗口内真键盘鼠标路径 = 暂停，README/acceptance 分别列 fresh headless / 历史 OS 复用 / 未测平台。

## 9. 负控矩阵（V-01..V-05 共用）

冻结输入不动 G07（应不动）、speed4→5 位移变、世界轴源替 90° 基（红）、错 runner/错锁/逃逸路径/未知 API（拒）、
partial oracle/漏必需 oracle/0selected（不 Ready）、改源后旧 acceptance 失效、包坏 lock/缺件/错 hash（拒+修复绿）、
固定捕获假图像 vs 独立投影公式（红）。不可安全变异的私有发布机制不强改引擎，沿用 875 原子发布反例为未变证据。
