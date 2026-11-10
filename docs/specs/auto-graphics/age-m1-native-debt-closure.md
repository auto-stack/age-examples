# AGE M1 原生债务收口（PLAN-026 SD-04，2026-11-10）

本文登记 AGE M1 两笔原生债务（DEBT-001 双真实 DPI/clip、DEBT-002 真实 OS
20/34 编辑阶段）的环境、原门/证据绑定、反控与关闭/未证边界，是
`verify_m1_acceptance --strict-milestone`（schema `ag-examples.m1-acceptance/2`）
判定 `milestone_ready` 的规范依据。债务登记原文见 `docs/plans/debts.md`。

## 0. 范围与判据

- 收口对象：M1 原生门 H-07（DEBT-001，已闭）与 H-01（DEBT-002，已闭）。
- 判据：每债务一份**当前候选绑定**的真实会话 bundle，由专属接收器当场重跑
  PASS；任何 waiver marker、历史收据、posted/离屏/合成通道都不得替代。
  auto_pass 恒 false；stage/检查表 PASS 只由 checker 对 recorded
  actual-vs-expected 的判定产生，永不由字段自报。
- 候选绑定：bundle 内 manifest 的 engine commit 必须等于验收候选
  （2026-11-10 起为 auto-ui `4ebc51ce`，见 `age-m1-acceptance.md` §1）；
  DEBT-001 另绑窗口 runner `mixed_regions_window`（现 `1d0bad67…`）、
  DEBT-002 另绑 runner pin `autographics-authoring`（现 `b237fb84…`）。

## 1. 环境要求（两债务通用）

- 本机物理桌面会话（非远程桌面）：远程 ToDesk 虚拟显示无法切档且其输入钩子
  吞第三方注入（F-04，已由 AG026 T-05 同机 SendInput 会话证实解除）。
- DPI 会话另需可真实切换两个 OS scale 的显示路径：注册表 LogPixels 在
  per-monitor V2 上无效（实测需注销），以 UIA 操作系统设置管线为准
  （125%⇄200%⇄250% 多轮，winit 探针实测吻合）；显示设置由环境 owner 操作，
  不推断全局授权。
- 输入通道：真实 OS 输入（授权自动化窗口或人工操作者），每动作留 trace；
  posted/合成样本只作 checker 灵敏度负控。

## 2. DEBT-001（双真实 DPI scale + 应用级 clip）——已闭

- **会话**：`m1-mixed-regions-1794279621-1`（2026-11-10，公司本机 MateView，
  观察人 zhaop，用户在场授权）：UIA 真实切档 2.0⇄2.5，同窗
  `ScaleFactorChanged` 实测；N1/N2/N3/N5/N6 全 PASS（toggle 恰一次、oob 零
  变化、失焦 Enter 不重放、resize 新位命中、跨档一致 + 逻辑布局跨档不变
  <0.4px）；应用级 clip/越界 = UI071 离屏 oracle 9/9 + 每档 ROI 行核验。
- **N4 语义收窄与重判**：原检查表"离窗取消"与引擎 canonical"命中即入队"
  冲突（F-N4-01）。auto-ui/PLAN-076（交付 `8b4ff336`，SD-01/SD-02）裁定保留
  canonical 按下即派发，N4 收窄为"空白区按下→离窗→窗外释放无激活无区域
  点击"；AG026 凭 append-only 重判门重判 pass——原 fail 结论逐字保留、
  codified 文本/交付 commit/候选 runner 三重绑定、coverage_boundary 具名
  （空白区取消路径由交付引擎回归 + UI076 原生会话覆盖）。
- **判读**：`tools/verify_age_m1_dpi_native.py --bundle <session-bundle>`
  168 检查全绿；灵敏度 = controls 25 行（21 原有类 + 重判 3 负控 + 1 正控）。
  bundle= `plan-artifacts/plan-026/ag-examples/session-bundle`（含
  `rejudgment.json`）。
- **结论**：DEBT-001 CLOSED（2026-11-10）；strict 消费入口
  `--dpi-native <bundle-checked>`。

## 3. DEBT-002（真实 OS 20/34 编辑阶段）——CLOSED（2026-11-10 AG026 T-08）

- **已交**（AG027 r2，全部工具永久入仓）：矩阵/配方
  `checks/node_editor_tutorials/native-stages.md`、会话基建
  `native-input/{input_driver,session_broker,run_matrix_2d}.py`
  （3D runner 按 2D 同构模式执行时物化）、checker
  `tools/verify_age_m1_editor_native.py`（--controls 负控）、候选冻结校准、
  posted 对照锚。
- **关闭（2026-11-10）**：GAP-AG027-01 已解——根因非引擎滚轮路径而是
  AG026 侧工具路由：broker console flash 清空 app keyboard_target→
  cancel_all（direct driver 调用保持）；VK 注入直达 winit（scan 码不触发）。
  G04 原生双会话执行完毕：2D 矩阵 18/18 + 3D 矩阵 7/7 全阶段（bundle=
  `plan-artifacts/plan-026/ag-examples/g04-native-session-v3`：obs/trace/
  manifest/evidence/reopen 齐全，90+140 真实输入动作全 native-os，exit
  document identity 恒等 62814c2c/bbca1812）；`verify_age_m1_editor_native
  --bundle` **PASS 350 checks** + `--controls` 23 行变异全拒。
- **关闭后**：strict 消费入口 `--editor-native <report>` 判定
  **DEBT-002=CLOSED**，strict `milestone_ready=true`（DEBT-001/002 均 closed、
  delivery_ready=true、exit 0）；历史 waiver 不参与关闭判定。

## 4. 反控（接收器灵敏度，长期有效）

- DPI 接收器：25 行 controls（缺档/同值/伪切换/伪 scale 来源/缺项/空结论/
  无观察人/posted 通道/伪 auto_pass/吞 timeout/fixture 改字节/runner 改字节/
  物理恒等式破坏/未缩放 bounds/越界在区内/行 scale 非真实档/缺 clip/旧
  schema/缺截图/重判改写原行/伪造重判/非交付语义文本重判/合规重判必须放行）。
- Editor checker：`--controls` 合成 bundle 灵敏度（缺阶段/posted 替代/坏件/
  恒等式破坏逐类红），合成样本永不记真实 stage PASS。
- Strict 里程碑：`--self-test-milestone` 4 变异（合成报告闭债/他候选 bundle/
  缺报告具名 pending/waiver 顶替）全拒。

## 5. 未证边界

- 空白区取消路径未在候选 C runner 上原生复现（由交付引擎回归 + UI076 原生
  会话覆盖；见 DPI bundle `rejudgment.json`）。
- DEBT-002 20/34+e 族阶段：已闭（见 §3 关闭记录；run_matrix 全阶段原生实证）。
- 独立 final（AG026 T-09）未做；本文不构成 AGE M1-ready 声明。
