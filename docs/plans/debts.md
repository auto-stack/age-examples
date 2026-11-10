# ag-examples 债务登记（AGE M1 原生门）

非合同的剩余风险/未闭门在此登记；登记条目不构成豁免，除非条目内明确记录
owner 裁定与关闭条件。PLAN-025 的 AGE M1 交付引用本文件。

---

## DEBT-001 AGE M1 第二真实 DPI scale 与应用级 clip 断言

- **后继状态（2026-11-08更新）**：[auto-ui/071 本机剪裁与取证支撑](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md) → [AG026 双DPI与最终收口](archived/026-age-m1-dpi-native-debt-and-final-closure.md)。UI071已交付a20fa04d（9/9），本机合成clip/只读记录支撑已就绪；真实双scale/逐项语义仍待AG026外部门，本债务保持OPEN。
- **状态（2026-11-10更新）**：**CLOSED**（AG026 T-05双档原生会话+消费UI076重判N4后关单；commit链=候选C会话bundle + 接收器重判门ed71cba + 同版并集7a52079）。历史快照：OPEN（PLAN-025 交付时登记）。来源：PLAN-024 H-07 / AG025 T-04。
- **动机/背景**：H-07 要求“两个真实 DPI scale 下命中/布局一致”和“应用级
  剪裁/越界独立断言”。当前执行环境是远程桌面虚拟显示：单一 1920×1280 逻辑
  显示、winit scale=2.0 一档；用户确认远程虚拟桌面**无法切换显示缩放**，
  本机也无第二显示器。应用级 clip 在AG025交付时只有 `auto-ui public_hud.rs` 的 HUD
  锚点级 scissor 断言，不能替代混合区域应用级证据。
- **已有证据**：showcase 8 契约 + 真窗 posted（scale=2.0、resize、routing、
  active 4→3→4）；人工 `--manual` 真 OS 事件报告
  （`plan-artifacts/plan-025/ag-examples/native/manual-scale200/manual-native-gate.json`，
  tabs=8/enters=2/clicks=5/focus_lost=8/cursor_left=9/resizes=8/scales=[2.0]，
  auto_pass=false）。
- **缺口**：无（原三项缺口全闭：第二真实scale事件/布局证据、应用级clip/越界断言、N1–N6逐项人工语义。coverage_boundary具名=空白区取消路径未在候选C runner上原生复现，由交付引擎回归+UI076原生会话覆盖，见bundle rejudgment.json）。
- **关闭证据（2026-11-10，AG026）**：公司本机MateView物理屏会话（用户在场授权；UIA管线真实OS切档2.0⇄2.5同窗ScaleFactorChanged实测；run_id=m1-mixed-regions-1794279621-1；runner=mixed_regions_window 1d0bad67自绑候选C 4ebc51ce）：**N1/N2/N3/N5/N6全PASS**（toggle恰一次、oob零变化、失焦Enter不重放、resize新位命中0→1、跨档1→2+oob不变+逻辑布局跨档不变<0.4px实测）+ 应用级clip/越界独立oracle（clip-oracle 9/9 + 每档ROI行核验）；**N4**经auto-ui/PLAN-076（交付8b4ff336，SD-01/SD-02 codified：区域按下即派发=canonical、N4收窄为空白区取消路径）凭append-only重判门重判=pass（会话cp8-12 canonical对照+引擎回归双路径绿+交互代码4ebc51ce..8b4ff336零变化diff审计）；接收器168检查全绿（controls 25行=3新负控+重判正控）。bundle=plan-artifacts/plan-026/ag-examples/session-bundle（含rejudgment.json）；strict消费入口=`verify_m1_acceptance --strict-milestone --dpi-native <bundle-checked>`。
- **owner**：用户（环境/设备）；引擎侧 clip oracle 归 auto-ui owner。
- **关闭条件**：已满足（见关闭证据）。历史文本保留追溯：在能提供两个真实 DPI scale 的机器/会话上重跑 `--manual` 门（两档事件 + 人观察），并为混合区域 clip/越界提供应用级独立 oracle。
- **owner 裁定（2026-11-07）**：远程虚拟桌面无法设置 DPI；该门转为本债务，
  PLAN-025 以其余全部实测门交付，**不签 M1-ready**。（历史裁定；2026-11-10实证关单后本债务不再依赖该豁免——PLAN-026 T-07 strict里程碑模式对任何waiver marker不采信，仅认当前候选绑定的实证bundle。）

<!-- age-m1-waiver: DEBT-001,DEBT-002 owner=user ruling=2026-11-07 -->
<!-- 历史裁定记录（AG025 F-03修复口径，owner=user ruling=2026-11-07）。2026-11-10起：DEBT-001已实证关单（上行）；DEBT-002仍OPEN且**不**被本marker豁免——strict里程碑（ag-examples.m1-acceptance/2）对waiver不采信，仅认当前候选绑定的实证bundle。 -->

---

## DEBT-002 AGE M1 真实 OS 20/34 编辑输入阶段

- **后继状态（2026-11-10更新）**：[auto-ui/071 记录接面](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md) → [AG027 OS编辑阶段收口](027-age-m1-editor-native-stage-debt-closure.md)（已归档，r2口径）→ [AG026](archived/026-age-m1-dpi-native-debt-and-final-closure.md) T-06同版并集已绿、T-07 strict验收器已建、T-08收口。**DEBT-002已CLOSED（2026-11-10 AG026 T-08）**：GAP-AG027-01执行阻塞已解（r3键盘路由根因=broker console flash清空app keyboard_target→cancel_all；VK注入直达winit，scan码不触发；p10b修正region-hit点击后选区PASS）；G04原生双会话执行完毕（2D矩阵18/18、3D矩阵7/7，bundle=`plan-artifacts/plan-026/ag-examples/g04-native-session-v3`，obs/trace/manifest/evidence/reopen齐全，90+140真实输入动作全native-os通道，exit document identity恒等）；`verify_age_m1_editor_native --bundle` **PASS 350 checks**+`--controls` **23行变异全拒**；strict里程碑（ag-examples.m1-acceptance/2）**milestone_ready=true**（DEBT-001/002均closed、delivery_ready=true、exit 0，报告=t08-strict/m1-acceptance-milestone.json，验收器当场重跑两接收器dpi-native-rerun/editor-native-rerun均绿）。

- **状态**：**CLOSED（2026-11-10 AG026 T-08，证据链见上行）**。历史快照：OPEN（PLAN-025 交付时登记）。来源：PLAN-024 H-01 / AG025 T-05。
- **动机/背景**：原 M2-02 要求真实 OS 的 20/34 编辑阶段（焦点获取、物理键鼠/
  滚轮、按钮流、text-focus 隔离、跨按钮捕获）。2026-10-28 起 OS 输入/置顶/
  抢焦点自动化暂停；远程会话下用户可手工操作但无法逐项留证。
- **已有证据**：`verify_node_editor_tutorials.py` 全模式 PASS：20/34 stage 表
  全映射、项目导航/grid/snap/拖动/撤销/取消、保存关开/SaveAs/搬迁/坏件恢复、
  20 轮 owner 稳定；g04 包门含 host+storage 编辑保存/搬迁。以上为引擎/Auto
  层证据，不是真实 OS 输入层。
- **缺口**：真实 OS 的 20/34 阶段输入轨迹与独立预期。
- **owner**：用户/授权测试会话。
- **关闭条件**：解除暂停或获授权的 OS 自动化/人工会话，逐阶段执行并记录
  真实输入轨迹与预期。

---

## 记录规则

- 新增条目用 `DEBT-NNN`；必须写来源、已有证据、缺口、owner、关闭条件。
- 只有明确写出的 owner 裁定才构成对本仓计划的验收放宽；不得由执行者自行
  推断豁免。
