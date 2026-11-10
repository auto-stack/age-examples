# AGE M1 验收合同（PLAN-025 SD-03）

Status: delivered / AGE M1-ready（2026-11-10，AG026 独立 final 两轮后 pass，
交付 9264fac、归档 a008be1、清理收据 70d6e36；用户本日显式授权核验后打
`v0.6-AGE-M1` 标签）。本文只描述**已验证的支持域、证据身份与未证边界**，不把计划本身写成
产品能力，也不替代原 M2-01..10/G-M01..09/G2/G3/Gallery 的既有合同。

## 0. 范围与判据

AGE M1 的验收对象是“原 M2 功能面在新 AGE 候选上的同版交付”，不新增能力：

- 原 `M2-01..10`、`G-M01..09`（M2-10 内部）、`G2-01..09`、`G3-01..08`；
- Gallery `12 逻辑项 / 22 子入口 / 47 声明变体`及 12 个独立包门；
- 两完整游戏的玩法/音画/HUD/预算与 A→B 离线包；
- `showcases/ui-2d-3d`（M2-10）的 UI+2D+3D 组合与离线消费；
- 来源/证据绑定（锁、收据、canonical、SDK、工具/二进制身份）与独立复审。

`AGE M1-ready` 的成立条件（缺一不可）：

1. 上述原必需门在**一个**候选上全闭（不得拼接异版绿）；
2. 证据绑定到实际 commit/SHA 与接受者 runner；历史限制只在“当前等价入口
   对同一义务有区分 oracle”时保留，且逐项具名；
3. 同树独立 final `pass`（绑定 plan_revision 与 reviewed commit）；
4. canonical/src/Spec 与实际交付一致并落主；归档/清理收据齐；
5. tag、发布、更名分别遵守显式授权；本次用户指令只授权核验通过后的 M1 tag。

## 1. 候选身份（2026-11-10 AG026 更新为候选 C；2026-11-07 AG025 原钉见文末历史行）

| 项 | 值 |
|---|---|
| engine | auto-ui `4ebc51ce`（候选 C；UI071 clip oracle 交付 a20fa04d 已含；UI076 交付 `8b4ff336` 为其后嗣且交互/派发语义零变化——N4 语义收窄+记录器 scale 轨迹修复，diff 审计仅触及记录器/检查表文本/校验器） |
| language | auto-lang `30b396d72`（不变） |
| SDK | `7b987ca8` / 681 文件 / 17 本地包（不变） |
| generator | `node2d-lower` `495d8f8e…`（4ebc51ce 树重建） |
| runner | `autographics-authoring` `b237fb84…`（活锁 runner 身份即 authoring 二进制） |
| window | `mixed_regions_window` `1d0bad67…`（= AG026 双档会话 bundle 自绑 runner） |
| resource_meta | `fe13c3a5…` |
| 054 canonical | `node-mixed-regions-lifecycle.md` `0fc74890…` |
| workspace locks | pilot `d396672d…` / driver `3e1d8d3a…`（Git blob，`5a53b789` 与 `4ebc51ce` 相同——依赖锁文件未变） |

历史（AG025 原钉，2026-11-07）：engine `5a53b789`（= `9c13cca4` + PLAN-065 `55c20a86` + PLAN-066 `5a53b789`）、generator `d41f41d9…`、runner `71a95437…`、window `93f82722…`、resource_meta `615ff446…`、canonical `4753cd65…`。候选一变（`5a53b789`→`4ebc51ce`）触发本文件 §3 失效规则；AG026 T-06 已于 2026-11-10 一次同版窗口在候选 C 重测原必要并集并全绿（13 活锁+5 工具常量重钉、22 入口 10/10 oracle、12 包门、两游戏各 6 变异、showcase 8 契约+posted 真窗、manifest 87 checks、50 进程基线、寿命 1/1+7/7+21/21）。

## 2. 验收门目录

| 门 | 入口 | 通过判据 |
|---|---|---|
| 结构/分母 | `python tools/gallery.py validate --all` | 12/22/47；6 锁与许可一致；收据→runner 绑定；删变体/锁漂移红 |
| 同版 manifest | `python tools/verify_m2_release.py --controls --manifest <cand> --out <scope>` | 13 活锁→候选；REGISTRY==锁；23 活收据（含两游戏 `runner.sha256`、showcase `identity.runner_sha256`）→候选 runner；frozen/provenance 原样；showcase 8 契约/真窗/交付入口；分母 22/47；当前 87 checks |
| 22 入口 oracle | `verify_node2d_basics` / `verify_node3d_basics` / `verify_node3d_motion` / `verify_node3d_queries` / `verify_node2d_sprites` / `verify_node_editor_tutorials` / `verify_g11_node2d` / `verify_g11_node3d` / `verify_g10_node3d` / `verify_g12b` | 逐入口冻结 oracle 名集全绿 + 再生/源变更/负控；收据重签候选 runner |
| 12 包门 | `verify_*_packages.py`、`package_game2d/3d.py`、`showcases/ui-2d-3d/tools/package.py` | A→B 冷建、搬迁、闭包再生、坏件拒绝+精确修复、错 runner/未声明变体拒绝 |
| 两游戏 | `verify_game2d/3d.py --controls` | 8/11 oracle + 6 mutation + 包闭环 |
| M2-10 | `showcases/ui-2d-3d/tools/verify.py --controls` | 8 契约（每例单进程）+ 真窗 posted 探针 + 交付入口控制 + 包门 |
| 同版基线 | `t06_baseline.py`（50 进程） | 绑定候选 runner；document/capture 稳定；资源不随重复增长；首红与重放分别保留 |
| 原生 OS | `verify_m1_acceptance --strict-milestone --dpi-native <bundle-checked> --editor-native <report>`（PLAN-026 T-07 起，schema `ag-examples.m1-acceptance/2`）；历史 /1 形态（`--manual` 配方 + provenance sidecar）保留不回退 | 双债务各自**当前候选绑定**实证 bundle 经接收器当场重跑 PASS：DEBT-001=AG026 双档原生 bundle（N1..N6 逐项+双真实 scale+应用级 clip+越界独立断言）；DEBT-002=AG027 G04 原生 20/34 会话 bundle。旧 waiver marker 只记 `waived_debts`、**永不**贡献 milestone_ready；posted/synthetic 不得抵扣 |

## 3. 复用与失效

- 可跨候选复用：内容源/许可/长度 SHA、分母 12/22/47、条目 ID、静态树、
  历史收据身份（只读、不改签）。
- 不可复用：任何 oracle 结果、冷再生字节一致、包门 PASS、真窗探针、gate
  检查数、基线数字——全部绑 generator/runner/SDK/lang/candidate。
- 候选一变（引擎/语言/SDK/生成器/runner 任一），21 子入口+两游戏+showcase
  收据与 12 包门全部失效，须在同一冻结窗口重跑；不得用旧 SHA 冒新证据。

## 4. 当前未证边界（2026-11-10 AG026 更新）

- **H-01**：**已闭（2026-11-10，AG026 T-08）**。真实 OS 20/34 编辑输入阶段
  （焦点、物理键鼠/滚轮、按钮流、text-focus 隔离、跨按钮捕获）由 G04 原生
  双会话实证：执行阻塞 GAP-AG027-01 已解（r3 键盘路由根因=broker console
  flash 清空 app keyboard_target→cancel_all；VK 注入直达 winit，scan 码不
  触发）；2D 矩阵 18/18 + 3D 矩阵 7/7 全阶段（bundle=
  `plan-artifacts/plan-026/ag-examples/g04-native-session-v3`，obs/trace/
  manifest/evidence/reopen 齐全，90+140 真实输入动作全 native-os 通道，exit
  document identity 恒等）；`verify_age_m1_editor_native --bundle` **PASS
  350 checks** + `--controls` 23 行变异全拒。strict 消费入口=
  `verify_m1_acceptance --strict-milestone --editor-native`，
  **DEBT-002=closed**。
- **H-07**：**已闭（2026-11-10，AG026）**。两个真实 DPI scale（2.0⇄2.5 同窗
  真实 ScaleFactorChanged，UIA OS 管线切档、用户在场授权）、应用级 clip/越界
  独立 oracle（clip-oracle 9/9 + 每档 ROI 行）、N1..N6 逐项人工语义全 PASS；
  N4 经 UI076 codified 语义（SD-01/SD-02）append-only 重判 = pass。证据=
  `plan-artifacts/plan-026/ag-examples/session-bundle`（runner 1d0bad67 自绑
  候选 C），strict 消费入口=`verify_m1_acceptance --strict-milestone
  --dpi-native`。coverage_boundary 具名：空白区取消路径未在候选 C runner 上
  原生复现，由交付引擎回归 + UI076 原生会话覆盖（bundle rejudgment.json）。
- **H-03**：**已闭（2026-11-10，AG026 T-09）**。轮 1 在 3b389fe 发现
  F-AG026-01/02，修复 1e0d752 后独立轮 2 `pass`；落主 9264fac 与复审
  基线代码/Spec/债务内容一致，归档与清理收据见 AG026 §9 round 14/15。
- 历史限制（具名保留）：M1 tag 注释源不可读（H-02）、旧 exact runner 缺失
  （H-05/H-08）、048 ui-ab 再生成 drift（H-11）、批回归 due（H-04）。

## 5. 结论规则

当前结论（2026-11-10）：H-01/H-07/H-03 均已闭，独立 final `pass`、落主、
归档与清理完成；最终 `landing-smoke-r2/m1-acceptance-milestone.json` 为
`delivery_ready=true`、`milestone_ready=true`、`pending=[]`，两债务各自
`closed=true`，故冻结候选 C 达到 **AGE M1-ready**。标签绑定 §1 的语言/引擎
提交和 ag-examples 签章文档提交；不把三个仓库此后的 HEAD/WIP 纳入本次验收，
也不宣称 ACE 或 AGE M2 已完成。签章证据哈希与跨仓身份见 AG026 §9 签章记录。

任何后继候选仍须满足独立 final `pass` 与 §3 失效规则。strict 里程碑
模式（`ag-examples.m1-acceptance/2`）对每债务要求当前候选绑定的实证 bundle
并当场重跑接收器/checker；任何 `docs/plans/debts.md` waiver marker 只记
`waived_debts`，不构成关闭。关闭时必须提供：实际命令/操作、独立预期、原始
工件路径、绑定 commit/SHA，以及“posted/离屏/原生”分层标注。
