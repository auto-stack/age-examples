# AGE M1 验收合同（PLAN-025 SD-03）

Status: candidate（ag-examples PLAN-025 T-07 交付；由独立 final 复核后才可作为
落主知识。本文只描述**已验证的支持域、证据身份与未证边界**，不把计划本身写成
产品能力，也不替代原 M2-01..10/G-M01..09/G2/G3/Gallery 的既有合同。）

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
5. 不 tag、不发布、不更名（除非另有合同）。

## 1. 候选身份（2026-11-07）

| 项 | 值 |
|---|---|
| engine | auto-ui `5a53b789`（= `9c13cca4` + PLAN-065 `55c20a86` + PLAN-066 `5a53b789`） |
| language | auto-lang `30b396d72` |
| SDK | `7b987ca8` / 681 文件 / 17 本地包（受检快照；Git 对象不可达，按快照内容证明） |
| generator | `node2d-lower` `d41f41d9…`（本计划 scope 重建） |
| runner | `autographics-authoring` `71a95437…` |
| window | `mixed_regions_window` `93f82722…` |
| resource_meta | `615ff446…` |
| 054 canonical | `node-mixed-regions-lifecycle.md` `4753cd65…` |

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
| 原生 OS | 手工 `--manual` 配方（OS 输入自动化暂停时）+ 候选绑定的 provenance sidecar | 真实 OS 事件计数门槛（tabs/enters/clicks/focus/blur/resize）+ posted 契约分层 + Run 寿命；**第二真实 scale、应用级 clip 与逐项人工语义未闭 = DEBT-001**（open）；posted 不得抵扣，M1-ready 不签 |

## 3. 复用与失效

- 可跨候选复用：内容源/许可/长度 SHA、分母 12/22/47、条目 ID、静态树、
  历史收据身份（只读、不改签）。
- 不可复用：任何 oracle 结果、冷再生字节一致、包门 PASS、真窗探针、gate
  检查数、基线数字——全部绑 generator/runner/SDK/lang/candidate。
- 候选一变（引擎/语言/SDK/生成器/runner 任一），21 子入口+两游戏+showcase
  收据与 12 包门全部失效，须在同一冻结窗口重跑；不得用旧 SHA 冒新证据。

## 4. 当前未证边界（2026-11-07）

- **H-01**：真实 OS 的 20/34 编辑输入阶段（焦点、物理键鼠/滚轮、按钮流、
  text-focus 隔离、跨按钮捕获）未证；引擎侧 20/34 stage 表与 Auto 操作已证。
  该缺口登记为 **DEBT-002**，不因本次交付而关闭。
- **H-07**：应用级真实 Tab/Enter 一次一事件、blur/焦点捕获、第二真实 DPI
  scale、clip/越界独立断言未证；posted 真窗（scale=2.0）仅是分层证据。
  真实 OS 事件报告已取得并由 sidecar 绑定候选，但第二 scale/clip/逐项语义
  登记为 **DEBT-001**（owner 2026-11-07 裁定转债务），不因本次交付而关闭。
- **H-03**：新候选的独立 final 未做（属 review 阶段）。
- 历史限制（具名保留）：M1 tag 注释源不可读（H-02）、旧 exact runner 缺失
  （H-05/H-08）、048 ui-ab 再生成 drift（H-11）、批回归 due（H-04）。

## 5. 结论规则

在 §4 的 H-01/H-07 关闭并取得独立 final `pass` 之前，**不得**声明
`AGE M1-ready`，不得把本文件当成已签收据。关闭时必须提供：实际命令/操作、
独立预期、原始工件路径、绑定 commit/SHA，以及“posted/离屏/原生”分层标注。
