# ag-examples 债务登记（AGE M1 原生门）

非合同的剩余风险/未闭门在此登记；登记条目不构成豁免，除非条目内明确记录
owner 裁定与关闭条件。PLAN-025 的 AGE M1 交付引用本文件。

---

## DEBT-001 AGE M1 第二真实 DPI scale 与应用级 clip 断言

- **后继状态（2026-11-08更新）**：[auto-ui/071 本机剪裁与取证支撑](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md) → [AG026 双DPI与最终收口](026-age-m1-dpi-native-debt-and-final-closure.md)。UI071已交付a20fa04d（9/9），本机合成clip/只读记录支撑已就绪；真实双scale/逐项语义仍待AG026外部门，本债务保持OPEN。

- **状态**：OPEN（PLAN-025 交付时登记）。来源：PLAN-024 H-07 / AG025 T-04。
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
- **缺口**：第二真实 scale 的事件/布局证据；应用级 clip/越界像素断言；
  N1–N6 的人工语义逐项确认（用户完成了真实操作，但未逐项记录数字）。
- **owner**：用户（环境/设备）；引擎侧 clip oracle 归 auto-ui owner。
- **关闭条件**：在能提供两个真实 DPI scale 的机器/会话上重跑 `--manual`
  门（两档事件 + 人观察），并为混合区域 clip/越界提供应用级独立 oracle
  （内容 harness 或引擎公开访问器）。
- **owner 裁定（2026-11-07）**：远程虚拟桌面无法设置 DPI；该门转为本债务，
  PLAN-025 以其余全部实测门交付，**不签 M1-ready**。

<!-- age-m1-waiver: DEBT-001,DEBT-002 owner=user ruling=2026-11-07 -->

---

## DEBT-002 AGE M1 真实 OS 20/34 编辑输入阶段

- **后继状态（2026-11-08更新）**：[auto-ui/071 记录接面](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md) → [AG027 OS编辑阶段收口](027-age-m1-editor-native-stage-debt-closure.md)，实际交付后供[AG026](026-age-m1-dpi-native-debt-and-final-closure.md)最终集成。UI071已交付；AG027现executing3/10，T01–03已完成，不等待AG026；T04实际OS阶段记录等待可用前台/解锁会话，阶段实测未闭，本债务保持OPEN。

- **状态**：OPEN（PLAN-025 交付时登记）。来源：PLAN-024 H-01 / AG025 T-05。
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
