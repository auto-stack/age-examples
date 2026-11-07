# AutoGraphics M2 统一发行（SD-01 交付）

Status: delivered（PLAN-019 delivered `3daf2eb`；canonical 已落主，实际 SHA256
`601a457a…`。2026-11-07 PLAN-024 只读对账更新“历史 019 候选 / 当前活候选 / 残余指针”，
不改写 019 归档与历史收据。）

## 1. 候选身份

### 1.1 历史 019 交付候选（保持原身份，不重签）

- 引擎：auto-ui `fc82061cd12a77b8422c4d4b47d5862ee9af7b37`（PLAN-040 r1 实际交付 commit，
  独立 fresh-context final pass 绑定同一 commit；17/17 历史锁 pin 均为其祖先）。
- 语言：auto-lang `2f558fc93f7a287307cab001d48f9fe4966f9eb9`（含 835816fa3/8717bd5d3）。
- SDK：`7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467` / 681 文件 / 17 本地包（sdk/frozen
  快照冷物化；该 commit 对象在 auto-lang 不可达，只能证明受检快照内容）。
- 语言依赖：019 时的活锁钉 `2f558fc9…`（T-07 修复 F1 后由 `verify_m2_release` gate
  强制覆盖；021 冷冻锁的语言依赖保持 023 时代值作 provenance，具名）。
- 工具链：rustc 1.98.0 (88d9e12ae 2026-08-18)，windows-x64。
- 重建身份（per-build hash variance 先例，019 实际使用值）：generator `2139ac15…`、
  runner `7896725d…`、resource_meta `f32a9b24…`。
- 结构门：`verify_m2_release --controls 77/77`（019 收据值）。

### 1.2 当前活候选（PLAN-021 T-06 重钉，2026-11-07 实核）

- 引擎：auto-ui `9c13cca4df25b34f717d0918753b72f98cdffd7e`（PLAN-054 交付
  `2571556e` + PLAN-064 修复 `9c13cca4`；reviewed `95b254d2`；`9c13cca4` 为
  auto-ui master 祖先）。
- 语言：auto-lang `30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4`。
- SDK：同 §1.1 的 `7b987ca8…` / 681 / 17（`sdk/frozen` 快照）。
- 工具链：同 §1.1。
- 当前重建身份（AG021 实际使用值）：generator `6352ffb6…`（19,855,872 B）、
  runner `3874a0a8…`（91,035,648 B）、resource_meta `6bafaef6…`（15,638,528 B）、
  showcase window `990b3ce0…`（75,081,728 B；以 054 锁为准）。
- 活锁/收据：13 活锁（10 Gallery + 两游戏 + showcase）全钉上述候选；21 个子入口
  收据 `engine_runner_sha256=3874a0a8…` 真跑重签，g05/2d 收据按设计保持冻结
  `fefbd349…`；两游戏收据以 `runner.sha256=3874a0a8…` 绑定，showcase 收据以
  `identity.runner_sha256=990b3ce0…` 绑定（字段名差异与 gate 覆盖缺口见 §5）。
- 结构门：`verify_m2_release --controls 84 checks PASS`（2026-11-07 在
  `bdfaa8bf` 基/`codex/plan-024-dev` 树只读重跑）。
- 054 canonical：`docs/specs/auto-graphics/node-mixed-regions-lifecycle.md`
  `1278171c…`（9c13cca4 blob）；auto-ui master 已因 PLAN-065 `55c20a86` 前进为
  `5aadd45b…`，新候选须按 PLAN-025 T-03 更新。


## 2. 分母与证据

- Gallery 12 逻辑项 / 22 子入口 / 47 声明变体；两游戏（platformer-2d 九项、
  platformer-3d 八项）；全部活锁 + node-authoring REGISTRY + 工具内嵌 pin 钉候选。
- 活回执全部由 verifier 在候选上真跑重写；`verify_m2_release --controls` 77/77
  （锁→候选、registry==锁、活回执→候选、分母、provenance 保持）为 019 收据值；
  AG021 重钉后同一门在候选上为 84 checks PASS（见 §1.2）。
- 当前收据分类（2026-11-07 实核 37 文件）：23 live-governed（21 子入口
  `engine_runner_sha256=3874a0a8…` + 两游戏 `runner.sha256=3874a0a8…`）、
  1 冻结（g05/2d `fefbd349…`）、12 历史例级（498ce814×6、6c461c35×2、
  c960feb×1、93bc1bf×1、d01085f×1、b089d10×1）、1 目录外 showcase。
- 发行模式：(b) 固定源码闭包真离线重建（`--locked --offline`；B 侧=rustc 1.98.0
  + cargo registry 缓存；禁生产者面）。两游戏 B 侧冷建实测（125.6s/134.2s+115.7s）。


## 3. 具名未解决边界（不写成 ready 阻断项之外的隐藏债）

以下六项为 019 原 hold；2026-11-07 PLAN-024 逐项复核 owner/适用性/关闭 oracle，
相关明细与“当前等价入口”登记在 `docs/specs/auto-graphics/age-m1-obligations.md`
§8（H-01..H-10 等条目）。不因归档或新示例绿自动关闭。

- OS 层 20/34 编辑阶段：具名 pending（焦点获取/物理滚轮/键 post/text-focus 隔离/
  双按钮跨捕获；owner=auto-ui/OS 政策，沿 009/040）。关闭=手工按原阶段绑定
  新工程/runner 取证或用户明确授权 OS 自动化。AGE M1 还要求内容侧真实项目/编辑
  证据，owner=PLAN-025 T04/T05（H-01/H-07）。
- 历史 M1 tag 映射（注释源 11911a4a… vs peel 679681b…）：对象不可读、内容等价
  **未证**；不重打标签/不换 SHA。它**不是当前候选的必需来源**；M2-01 的兼容内容
  按内容另重验（H-02）。
- 034/035/039 final 为同实现会话复核（历史限制；040/016/017/018 已有独立 final
  先例）。当前内容候选另有 AG021 独立 final `e1495cb`；AGE M1 的独立 final 由
  PLAN-025 T08 对受影响面重做（H-03）。
- 旧 runner 498ce814 本机缺失（AG009 D-03）；021 launcher fefbd349 随 009 树清理
  移除。当前等价入口：g04/g05/g09/g11 包门的 fingerprint/替代 battery；g05/2d
  由包门 live oracle 电池代 launcher；legacy Run 不 claim（H-05/H-08）。
- 批门 D-05：owner=regress（`.last-batch-regression.json`；本档不宣称其关闭）。
  2026-11-07 复核该文件仍缺失 = due；属过程质量门，不属 M2-01..10 功能分母（H-04）。
- g05 包门内 021 锁保持冷冻（负控腿设计）；example 级历史回执（012/006/004 例锁）
  保持历史身份。当前 gate 逐项要求 provenance/frozen 锁 `engine.commit != 候选`
  并保留历史收据（H-06）。


## 4. 非目标

不新增语言/引擎能力、不改玩法/预算、不跨端/ACE/AOT、不远端发布/打 tag。
本地候选目录与索引见 `tools/package_m2_release.py` 产物（manifest/index/RECIPES）。

## 5. 当前残余与 AGE M1 指针（PLAN-024，2026-11-07）

- PLAN-019 交付时本文件实际 SHA256
  `601a457ab52edfec499873fe0caf975580844cbd0dc6873f09de21fb80d39ceb`
  （与 019 merge 收据一致；PLAN-024 未改写 019 归档）。本次对账更新后的落主哈希
  由 merge 收据记录，本文件不自指。
- 原 M2-01..10 / G-M01..09 / G2-01..09 / G3-01..08 / 12-22-47 / 12 包门的**当前**
  义务、证据身份、复用/重验判定与 holds 统一登记在
  `docs/specs/auto-graphics/age-m1-obligations.md`；本文件只保留 019 的发行面。
- 019 的“M2 本地候选在合同边界内就绪”结论**不变**；AGE M1 仍未签。当前差额至少：
  M2-01 同版可比基线（019 raw 已删）、M2-02 OS 20/34 真实输入、M2-08 证据绑定
  （`verify_m2_release` 未读两游戏 `runner.sha256` / showcase
  `identity.runner_sha256`）、054 canonical `1278171c` 与 UI065 后 `5aadd45b` 的
  候选更新。关闭顺序与命令矩阵见 `age-m1-obligations.md` §10 与 PLAN-025。
- 候选变更规则：UI065/UI066 交付后 generator/runner 必然重建，019/021 现有
  runner 绑定证据对新候选失效；必须在一个冻结候选上重跑 12 包门/两游戏/
  showcase/manifest 并重签收据，禁止把两个异版 PASS 拼成同版结论。

