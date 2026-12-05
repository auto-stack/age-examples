# AGE M2 联合验收合同（PLAN-031 SD-01）

Status: delivered / AGE M2-ready (2026-12-06, landed `93b9f90e85720475bd47c7e15357167a1a49f321`, independent final review PASS via `b9459240-ddd5-499c-98ed-4f98548b3aa7`, `age-m2-acceptance.json` sha256 `e4e705153dbbb1cbf4ad4a663bd5505a91034b7be3635b17c21e53a638b8a211`, `milestone_ready=true`)

本文只描述 **AGE M2 已验证的支持域、统一候选身份、必需门来源与具名边界**，不替代各能力 owner 规范，也不以 `candidate_ready` 冒充 `milestone_ready`。

## 0. 范围与判据

AGE 只分 M1 与 M2（M1 见 [age-m1-acceptance.md](age-m1-acceptance.md)，`verify_m1_acceptance.py` 的 `/1` 与 `/2` 语义保持不变）。AGE M2 的验收对象是在同一个冻结统一候选上闭合全部 `required` 能力门、增强同源组合门与真实 OS 门：

- **核心门（9 项）**：`M2-BASE`、`M2-E`、`M2-UI-FULL`、`M2-AGE-SYNTAX`、`M2-G2`、`M2-G3`、`M2-F`、`M2-OS-REAL`、`M2-JOINT`；
- **四项扩展 × 三端（12 项）**：`M2-EXT-{MAP,ASSET,PBR,CLIP}/{av,ac,a2r}`（精确消费 `IF-AGE-GFX-{AV,AC,A2R}/<cap>`，其中 `ac` 必须为 `ac.mod/1` 且 `uses_av_guest=false`，`a2r` 必须为 `a2r.mod/1` 且 `rustc_compiled=true`）；
- **收口门（2 项）**：`M2-REVIEW`（同树停写独立复审）与 `M2-DELIVERY`（落主、Spec 定稿、归档与清理收据）。

`AGE M2-ready`（`milestone_ready=true`）的成立条件（缺一不可）：
1. `candidate_ready=true`：全部 `21/21` work 门在同一 `candidate_id` 上均为 `PASS`（禁止 `NOT_RUN`、`UNKNOWN`、`WAIVER`、`PENDING`、`SKIP`、`TIMEOUT`、`FAIL`、`BLOCKED` 与 `posted` 冒 `native`）；
2. `M2-REVIEW=PASS`：绑定当前 `candidate_id` 与冻结 `reviewed_commit` 的外部独立复审通过（`self_reported=false` 且含独立 `reviewer_context`）；
3. `M2-DELIVERY=PASS`：代码与 Spec 一致落主、Plan 归档、受控清理完成；
4. tag 与远端发行须另有明确用户指令，本合同不自动打标或推送。

## 1. 统一候选身份（`age-m2-20261206-post1249`）

| 项 | 值 |
|---|---|
| `candidate_id` | `age-m2-20261206-post1249` |
| `auto-lang` | `b12cf3770e`（代码基线 `a01d7ae5fe`，含 `PLAN-1249` 归档 7/7） |
| `auto-ui` | `deb0d921`（`master`，含 `PLAN-1249` 落主；`experimental/` 与 `6540e53c` 一致） |
| `auto-os` | `313d336`（`main`，含 `PLAN-064` 归档 `103/103` + `b6f303a` 祖先 + `V-SHELL-AGE` 18/18 + Galleries 4/4 + Vue 3/3） |
| `age-examples` | `codex/plan-031-dev` over `master@160baf7` |
| `auto-ui-tool.exe` (post-1249) | `sha256: 3effb9fba1fecf123b47adfe1a38c69956af60c7511222120f251dd7420944eb` |
| `showcase-m2-ac-cold.zip` | `sha256: 5e1b454f1095880d30978ea5ce34c6ec2bff7711c47e23c1a55a1e1bb0affcc6`（77,504,393 B，14 files，冷包 `2.801s`） |
| `showcase-m2-a2r-cold.zip` | `sha256: e68413aae400ae6d59e419c855baae34c1d7c226206d05e50526f0499c7dddc2`（77,734,002 B，18 files，冷包 `2.839s`） |

## 2. 必需门目录与薄聚合接收器

薄聚合入口：`python tools/verify_age_m2.py --candidate <cand.json> --controls --out <dir>`（schema `age.m2.acceptance/1`）。

| 门 | 最小来源 / 入口 | 独立判据 |
|---|---|---|
| `M2-BASE` | `ag-examples/PLAN-026`（`9264fac`）+ `python tools/gallery.py validate --all` | M1 基线保持，12 logical IDs / 22 subentries / 6 engine locks PASS |
| `M2-E` | `auto-lang/PLAN-981` + `ag-examples/PLAN-023,029` | 普通 Node 前门、同源三端、两游戏最终 ZIP 与独立 oracle |
| `M2-UI-FULL` | `auto-lang/PLAN-980` | 传统 AutoUI 组件/Store/布局/主题/事件完整交付 |
| `M2-AGE-SYNTAX` | `auto-lang/PLAN-979,981` | AGE 语法与五类 view/嵌套/选择/生命周期 |
| `M2-G2` | `ag-examples/PLAN-023,029`（`1bd4ca40` / `eb88c851`） | Topdown 2D + 国风农场首切片三端（`av`/`ac`/`a2r`）与最终包 |
| `M2-G3` | `auto-ui/PLAN-080` + `ag-examples/PLAN-030`（`99a17243`） | 正式方向光/阴影三端（`av`/`ac`/`a2r`）与 GPU ROI |
| `M2-F` | `auto-lang/PLAN-980,981` + `auto-ui/PLAN-061..063` | 混合焦点/IME/捕获与生产融合 |
| `M2-OS-REAL` | `auto-os/PLAN-064`（`103/103` `@313d336`）+ `auto-lang/PLAN-1249`（`7/7` `@a01d7ae5fe`/`deb0d921`）+ `auto-lang/PLAN-984` `B-CLOSURE-V` | 29 活跃应用 + `auto-kanban` 退役 + Node 根三端 + `shell/*.at` AV 5/5 & A2R 5/5 `alive` + `audit_closure.py` `CLOSURE_GATE: PASS`（7/7 NC PASS） |
| `M2-JOINT` | `showcases/ui-2d-3d/m2/tools/{verify,package}.py`（post-1249 重建） | 8/8 zero-compile PASS（`max_case_s=1.609s <= 10.0s`）：Start=1/Tick=5/Frame=3、2:1 `RegionProbe`、UI080 `[188,207,225,255]`、MAP `solid_2_3=true`、ASSET `1/2`、PBR `[60,37,28,255]`、CLIP `2.5/7.5`、同 PID `body-edit` 与坏编辑保旧恢复、2/2 中文+空格冷包 PASS |
| `M2-EXT-{MAP,ASSET,PBR,CLIP}/{av,ac,a2r}` | `UI099..102` + `PLAN-1102`（AC `ac.mod/1`）+ `PLAN-1187`（A2R `a2r.mod/1`） | 三端各自独立 oracle 与 ABI/编译门（12 项） |
| `verify_age_m2` 反控 | `tools/verify_age_m2.py --controls` | 13/13 变异/正控 PASS（删门/错候选/AV冒AC/仅emit A2R/posted冒native/waiver/skip/自审/过期复审均拒，恢复合法正控 PASS） |

## 3. 复用与失效规则

- 候选任一仓库/ABI/SDK/runner 改变后，受影响实证门须在同一冻结候选上重跑（本轮 `showcases/ui-2d-3d/m2` 已在 `age-m2-20261206-post1249` 上完整重建并重验）。
- `tools/verify_m1_acceptance.py`（`/1`、`/2`）保持原样不改，不用 M1 类型冒充 M2 签章。

## 4. 具名非阻塞边界

- **AC 桌面模块波次（`D-984-09`）**：依用户 `PLAN-984` §10 选项 (c) 裁定移交 `auto-lang/PLAN-986`（发行候选装配）。
- **遗留 VM 退役收口（`D-984-10`）**：`A02/auto-musk`（`MUSK_BACKEND=vm` opt-in）与 `A04/auto-term`（build-time path pins）交 `auto-lang/PLAN-987`。
- **`shell.at` 启动期静默退出抖动（`D-984-11`）**：既有约 1/10 概率启动抖动，已登记债务，不影响本次 5/5 实测通过。
- **three.js 621 研究边界与非目标**：621 `partial`/`none` 研究边界、AutoForge、非桌面 984 生态及未承诺平台不作为本包前置；`git tag` 与远端推送须另有明确指令。

## 5. 结论规则

本文件已于 2026-12-06 完成 `T-07` 独立终审（`PASS`，`b9459240-ddd5-499c-98ed-4f98548b3aa7`）、`T-08` 合入 `master`（`93b9f90e85720475bd47c7e15357167a1a49f321`）、`T-09` `verify_age_m2.py` 终验（`candidate_ready=true`, `milestone_ready=true`, `21/21` work gates, `errors=[]`, `13/13` controls, `age-m2-acceptance.json` sha256 `e4e705153dbbb1cbf4ad4a663bd5505a91034b7be3635b17c21e53a638b8a211`）及 `T-10` 清理收口，正式签章为 **`delivered / AGE M2-ready`**。
