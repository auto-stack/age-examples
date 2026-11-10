# AGE M1 双真实 DPI 原生证据配方（ag-examples PLAN-026）

Status: contract（PLAN-026 T-01..T-03 本机交付：原门映射、候选 C 冻结、bundle
合同与接收器判据。**两真实 scale 会话尚未执行**——DEBT-001 保持 OPEN，
执行前置见 §2/§7。消费方：AG026 T-04..T-06 会话与 T-07 strict 验收器。）

接收器：`python tools/verify_age_m1_dpi_native.py --bundle <dir> --out <report.json>`；
合成灵敏度负控：`python tools/verify_age_m1_dpi_native.py --controls --out <dir>`。

## 0. 范围与判据

只关 DEBT-001：**同一实际应用**在**两个真实 OS scale**下的事件/布局/像素/
状态证据 + 应用级 clip/越界独立断言 + N1..N6 逐项人工语义。分层规则沿
auto-ui `m1_evidence::validate`（UI071 交付）：

- `offscreen` / `posted-window` / `state-record` 是控制/绑定层，永不 native-pass；
- `native-manual` 在任一 N1..N6 结论缺失、观察人缺失、身份缺失或实际
  scale 档 <2 时保持 `pending`；结论只由观察人写，值恒 `"pass"`（其他非空
  字符串按引擎 validator 具名 blocked）；
- `auto_pass` 恒 false，出现 true 视为伪记录；`failure` 非空即 fail，
  不吞 timeout；
- 事件计数是证据不是判据（零计数与 N1 结论矛盾仍拒）；单一 scale 档永不
  闭第二档；模拟 scale/posted/离屏通道不可升级；
- **一次真实 scale 切换**必须发生在同一实际应用窗口实例内（winit
  `ScaleFactorChanged` 前后真实读数）；分别重启两次只证两档静态支持，
  不闭切换门。

## 1. 原门与旧证据唯一映射（T-01）

| 原义务 | 原来源 | 旧证据（不重开） | 本配方入口 |
|---|---|---|---|
| H-07 / N1–N5（Tab+Enter 恰一次、外侧点击不变、失焦旧焦点不激活、离窗取消按下、resize 命中新位置） | PLAN-066 T-02 手工检查表（`MIXED_MANUAL_CHECKLIST`） | AG025 `manual-native-gate.json`（scale=2.0 单档、事件数、`auto_pass=false`） | 每 scale 会话 `checklist_items` + `observations.json` N1..N5 行。N4 语义经 auto-ui/PLAN-076（交付 8b4ff336，SD-01/SD-02）收窄：区域交互按下即派发为 canonical（离窗不撤回已派发交互），N4 改为空白区按下→离窗→窗外释放无激活无区域点击；旧文本下记录的 fail 按交付语义凭 `rejudgment.json` 重判（§5） |
| N6（第二 DPI scale 重复） | 同上 | 无（AG025 未取得） | 切换后会话同类检查 + `tier.scales_observed` 双档 |
| 应用级 clip/越界 | G-M06；`public_hud.rs` HUD 锚点 scissor（不可替代） | UI071 离屏 oracle `m1_native_evidence_support`（已交付） | `clip-oracle.json` 收据 + 每 scale `clip.json` 真窗行 |
| DPI 真切换 | G-M06（scale=2.0 仅 posted） | 无（远程虚拟显示单档） | `manifest.scale_change` + 记录器 `window.scale_factor_changed` |
| OS 20/34 编辑阶段（DEBT-002） | AG027 配方/工具（已交） | AG027 r2 交付，真实执行仍 OPEN | 不属本 bundle；AG026 T-06 消费其正式收据 |

## 2. 真实 scale 来源与切换门（T-04 前置）

- scale 读数以 **OS 显示设置实际值 + winit 实际读数**为准
  （`window.scale`、`logical=physical/scale`）；`manifest.scales.*.source`
  必须为 `os-display-settings`，模拟/环境变量/posted 来源被接收器拒绝。
- 显示设置由环境 owner 操作；本 Plan 不推断授权全局更改，
  `manifest.authorization.{grant,operator}` 记录定向授权。
- 必须同机、同平台、受支持 GPU/工具链、可逐项留证的真实会话；
  一次会话内 OS scale A→B 真实变更，记录器捕 `ScaleFactorChanged`
  前后 winit 读数，`manifest.scale_change.same_window=true`。
- 无此环境则 T-04/T-05 保持具名等待，不得结题、不得再转债。

## 3. 候选 C 冻结身份（T-03，与 AG027 共用）

| 项 | 冻结值 | 会话时核验 |
|---|---|---|
| engine | auto-ui `4ebc51ce`（master HEAD，含 UI071 `a20fa04d` 祖先，已验） | 重建 runner 后接收器实测二进制 sha256 |
| language | auto-lang `30b396d72`（AG025 候选同版，对象存在已验） | 会话 manifest `candidate.auto_lang` |
| SDK | 681 文件快照（AG025 `7b987ca8` 身份沿_age-m1-acceptance §1_） | `prepare_sdk.py --from-snapshot` 同版重建 |
| 生成器 | `node2d-lower`（pilot scope） | 重建 `ui-m1-clip-forensics` fixture 字节恒等 |
| fixture ui.json | `9388f6e7da2373cd9742eee9a94ed7f452451880d4d5ba7049b2a9156b052cac` | bundle `fixtures/` 副本实测 == 冻结值 |
| fixture world.at | `9c18df0014dbf45da5affe4f9e97a3882f8c871b7d29f9f5fa6c346ecd1ce7a8`（7056 B） | 同上 |
| clip oracle | `cargo test -p autographics-auto-driver --test m1_native_evidence_support -- --test-threads=1`（cwd auto-ui driver 根） | `clip-oracle.json` 绑定候选 runner sha + fixture 冻结值 |

候选身份任一变化（engine/lang/SDK/生成器/runner）→ 按
`age-m1-acceptance` §3 完整失效规则由 T-06 一次里程碑窗口重测原必要
同版并集；本配方不放宽原失效规则。AG027 交付时依赖同为 auto-ui
`4ebc51ce`——两 Plan 共用候选 C。

## 4. 会话协议（T-04/T-05）

1. 候选 C 重建 runner + 重新生成 clip-forensics fixture（字节恒等），
   接收器实测 runner sha 写入 manifest。
2. scale A 会话：`mixed_regions_window --manual --ui <fixture>/ui.json
   --world <fixture>/world.at --report <显式目录>`；执行 N1..N5 并留证
   （计数/尺寸/文本 + 截图）。N5/N6 的 resize 目标逻辑尺寸须在两档复现
   （同 widget 跨档 logical bounds 一致由接收器核验，±2）。
3. 真实切换：环境 owner 调整 OS scale A→B；窗口在线接收
   `ScaleFactorChanged`；继续同窗执行切换后同类命中/clip 检查与
   N6 重复（或同机第二会话，但切换门仍以同窗事件为准）。
4. 每个 scale 会话物化 `sessions/<name>/`：记录器原始
   `manual-native-gate.json`（不改动）+ `observations.json`（N1..N6 行：
   expected/actual/conclusion/observer/channel/shots）+ `clip.json`
   （区域 logical/physical bounds、scissor、越界点击前后计数、ROI 截图
   与 sha）+ `shots/`。**单次在线切换流**可用一个会话目录：报告
   `tier.scales_observed` 携带两档，clip/N5 行携带各自 `"scale"` 字段
   （必须 ∈ 该次运行真实观察档，接收器核验）。
5. bundle 根：`manifest.json`（§5）+ `clip-oracle.json` + 可选
   `fixtures/` 副本（真实会话必须携带；接收器实测哈希）。
6. 会话机运行接收器 `--bundle`，全绿后负控抽验（§6 类）必须逐类红。
7. 自助会话辅助（T-04 记录方案交付）：`start_dpi_session.cmd <session-dir>`
   一键启动后台 PrintWindow 截图辅助 `capture_session_shots.py`
   （ToDesk 安全，F-04 实测不受影响；自动去重帧并写
   `shots/capture-index.jsonl`，窗口关闭自动停）+ `--manual` 窗口；
   观察人只需按 §2/§4 操作与关窗，随后会话物化（observations/clip/
   manifest/结论确认）由执行会话完成。

## 5. bundle 字段合同（`ag-examples.dpi-native-bundle/1`）

- `manifest.json`：`run_id`；`environment.{machine,platform,gpu}`；
  `authorization.{grant,operator}`；`observer`；`candidate.{engine_commit,
  auto_lang,sdk,window_runner_path,window_runner_sha256}`；
  `fixtures.{ui_json_sha256,world_at_sha256}`（== UI071 冻结值）；
  `scales.{a,b}.{value,source}`（source=`os-display-settings`，a≠b）；
  `scale_change.{event=ScaleFactorChanged,same_window=true,before,after}`
  （前后 winit 读数 + 每块 logical/physical 恒等式；切换瞬间物理尺寸不变，
  after.logical=物理/新scale）。关窗时窗口尺寸由会话自记，不做 manifest 钉扎；
  跨档 resize 一致性由 N5/N6 bounds 行核验。
- 会话记录 `manual-native-gate.json`：UI071 schema
  `autographics.m1-native-evidence/1`，`mode=native-manual`、`auto_pass=false`、
  无 `failure`、`window.{scale,logical,physical}` 恒等式（容差 0.5）、
  `project.bindings["ui.json#sha256"]/["world.at#sha256"]`== 冻结值、
  `candidate.runner.window_runner_sha256` == manifest、`tier.channel`
  非 control 层、`tier.scales_observed` 含本档、`os_events.tabs/enters ≥1`、
  `checklist_items.N1..N6.conclusion == "pass"`、`observer.name` 一致。
- `observations.json`：N1..N6 行，`expected/actual` 非空、`conclusion="pass"`、
  `observer` 一致、`channel=native-os`、shots 存在非空、结论与记录器一致；
  N5 行（及记录了第二档重复的 N6 行）actual 携带
  `widget/click_xy/logical_bounds/physical_bounds[/scale]`：
  点击落新 bounds 内、physical==logical×行 scale（缺省=会话档；行级
  `scale` 必须∈该次运行真实观察档）、同 widget 跨档 logical bounds 一致
  （±2）。
- `clip.json`：≥1 区域行 `region/logical_bounds/physical_bounds/scissor/
  oob_click{xy,counters_before,counters_after}/roi{capture,roi_sha256}`：
  physical 恒等式、scissor 在区域内、越界点击在所有区域外、前后计数
  相等、ROI 截图存在且接收器重算 sha 一致。
- `clip-oracle.json`：`passed=true`、`runner_sha256`== 候选、fixture 冻结值。
- `rejudgment.json`（可选，append-only）：对记录在案的人工 `fail` 结论按
  已交付语义修订重判。entries[]：`schema=ag-examples.dpi-native-rejudgment/1`、
  `session/item`（当前仅 N4）、`original_checklist_conclusion`/
  `original_observation_conclusion` 必须逐字等于 bundle 内原行且以 `fail`
  开头（原行不得改写，改写即篡改）、`codified_expected` 逐字等于交付文本
  （PLAN-076 SD-01）、`semantics_basis.{plan=auto-ui/PLAN-076,delivery_commit
  40hex}`、`evidence.candidate_runner_sha256`== 候选、`observer`== bundle
  观察人、`coverage_boundary` 非空（未覆盖面必须具名）、
  `rejudged_conclusion="pass"`。判语本身属 T-09 独立复审对象。

## 6. 判决与负控（接收器灵敏度，`--controls` 25 行）

valid 绿；以下逐类必须拒：`drop-session`（缺第二档会话）、`same-scale`
（两档同值）、`no-scale-change`（无同窗真实切换）、`simulated-scale`
（scale 来源非 OS）、`missing-item`（缺 N 行）、`empty-conclusion`（空结论）、
`no-observer`（无观察人）、`posted-fake`（posted 通道）、`auto-pass-true`（伪记录）、
`failure-swallowed`（吞 timeout）、`wrong-fixture-hash`（fixture 副本被改）、
`wrong-runner-sha`（二进制被改）、`runner-missing`（二进制不可测）、
`physical-mismatch`（窗口恒等式破坏）、`bounds-unscaled`（复制未缩放 bounds）、
`oob-inside`（越界点击落在区域内/计数变化）、`wrong-row-scale`（行 scale 非真实
观察档）、`missing-clip`（缺 clip 阶段）、`stale-legacy`（旧 schema 报告）、
`missing-shot`（截图缺失）、`rejudgment-tampered`（重判后原 fail 行被改写）、
`rejudgment-spoof-pass`（对已 pass 项伪造重判）、`rejudgment-wrong-text`
（引用非交付语义文本）。另 `rejudgment-accept` 为正向对照：格式合规、
原文逐字保留的重判必须放行（捆绑总绿）。

## 7. 失效与边界

- 候选 C 任一身份变化 → §3 失效规则；fixture 生成器变化 → bundle fixture
  冻结值随正式修订更新本档，不得就地改值充数。
- 本档不关 DEBT-002；AG026 T-06 消费 AG027 正式收据后才到最终集成。
- 真实会话前本档交付物 = 合同 + 接收器 + 合成负控；**没有**任何真实
  双档 PASS 可宣称，`auto_pass` 恒 false。
