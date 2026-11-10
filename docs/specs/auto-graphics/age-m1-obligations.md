# AGE M1 原义务、来源与证据差额表（PLAN-024 审计）

Status: candidate（ag-examples PLAN-024 T-05 审计交付；AG025 T-02 据此冻结同版验收
矩阵，T-03 已把当前候选重钉到 auto-ui `5a53b789`（含 PLAN-065/066）并完成去补槽。
本表只登记实际核到的来源、证据身份、可复用范围与差额，不新增运行 PASS，
不把审计当最终验收，不签 AGE M1-ready。）

> 2026-11-07 PLAN-025 T-03 重钉摘要：当前候选 = auto-ui
> `5a53b7895b899fa39f75e09a586cf0a63bbb8e29`（= `9c13cca4` + PLAN-065
> `55c20a86` + PLAN-066 `5a53b789`）+ auto-lang `30b396d72` + SDK681；本计划
> scope 重建 generator `d41f41d9…`、runner `71a95437…`、window `93f82722…`、
> resource_meta `615ff446…`；54 canonical `4753cd65…`。下文的 `9c13cca4`
> 证据身份保留为历史；当前候选的实测结果见 §13 与 PLAN-025 §9。H-09①/H-12/
> H-13/H-14/H-15 已在当前候选上闭合；H-01/H-07 原生门已于 2026-11-10
> 实证关闭（见下 T-06/T-08 摘要）。
>
> 2026-11-10 AG026 T-06 重钉摘要（候选 C；按 age-m1-acceptance §3 失效规则
> 一次同版窗口在候选 C 重测原必要并集并全绿）：当前候选 = auto-ui
> `4ebc51cefa2b0e97e24997407bc6a19b45caf630`（UI071 clip oracle 交付
> a20fa04d 已含；UI076 交付 `8b4ff336` 为其后嗣，交互/派发语义零变化）+
> auto-lang `30b396d72` + SDK681（不变）；generator `495d8f8e…`、runner
> `b237fb84…`、window `1d0bad67…`、resource_meta `fe13c3a5…`、54 canonical
> `0fc74890…`；workspace Cargo.lock blob ids 与 `5a53b789` 相同。
> **H-07 已闭**（AG026 双档原生 bundle：两真实 scale 2.0⇄2.5 同窗真实切换、
> 应用级 clip/越界独立 oracle、N1..N6 逐项人工语义；N4 经 UI076 codified
> 语义 append-only 重判 pass，接收器 168 检查全绿）；**H-01 已闭**（AG026
> T-08：GAP-AG027-01 已解——r3 键盘路由根因=broker console flash 清空
> keyboard_target→cancel_all，VK 注入直达 winit；G04 原生双会话 2D 18/18 +
> 3D 7/7，bundle g04-native-session-v3 完整装配；editor checker bundle PASS
> 350 checks + controls 23 行变异全拒；strict 里程碑 DEBT-002=closed）。
> 历史重钉段保留为记录。

## 0. 范围、权威与结论

- 用户 2026-11-06 授权把 AGE M1 剩余收口与 ACE 整链先证正式拆成计划、先规划；
  PLAN-024 的交付是**纯只读对账 + 文档沉淀**，不运行 GPU/原生窗口，不判 M1-ready。
- 本表沿原 `M2-01..10`、`G-M01..09`、`G2-01..09`、`G3-01..08`、Gallery
  `12 逻辑项 / 22 子入口 / 47 声明变体`及独立包/资源/来源义务**原样保留分母**，
  不重定义、不删项、不用本表自身当运行证据。
- 权威分层：`engine-locks/` 与 `previews/` 是当前候选的活身份；各 Plan 归档与
  各单项 Spec 的“交付时身份”是历史权威；本表是**当前跨内容义务/来源索引**与
  AG025 的执行清单。历史 tag/归档/收据不改写、不倒签。
- 审计基线：ag-examples `bdfaa8bf211291282b0ffb4561830953c06912a6`（主检出与
  worktree `D:/autostack/.wt/ag-024/ag-examples`、`codex/plan-024-dev` 同基）；
  auto-ui `b4094acd`（`9c13cca4` 为其祖先）；auto-lang `9876190`。
- 当前内容候选（AG021 交付面）：auto-ui `9c13cca4` + auto-lang `30b396d72` +
  SDK681。本表 2026-11-07 在该候选上重跑了只读结构门：
  `gallery.py validate --all` PASS（12/22/6 锁）与
  `verify_m2_release.py --controls` PASS（84 checks）。
- **结论：原功能主体已在 9c13cca4 上交付并有当前身份证据；AGE M1 仍未签。**
  未闭项集中在：真实原生输入/焦点/DPI、编辑 OS 20/34 取证、M2-01 同版可比基线、
  UI065 补槽消费、UI066 交付、证据绑定缺口（见 §4/§8）。这些由 AG025 按其合同
  关闭；本表的 `OPEN/REVERIFY` 项不得被“已归档/有 84 checks/有离屏探针”替代。

## 1. 分母不变量（审计核到）

| 维度 | 值 | 来源（逐项核） | 核对方式 |
|---|---|---|---|
| Gallery 逻辑项 | 12 | `catalog/index.json.logical_ids` | `gallery.py validate --all` / 本表脚本 |
| Gallery 子入口 | 22 | `examples/*/example.json.subentries`、`catalog/index.json.subentries` | 两处各 22，逐 ID 相等 |
| Gallery 声明变体 | 47 | 各子入口 `variants.choices` | 逐子入口求和 47 |
| G2 行为合同 | 9（G2-01..09） | `docs/specs/games/platformer-2d.md` §0/§2 | 逐 ID 映射 §5 |
| G3 行为合同 | 8（G3-01..08） | `docs/specs/games/platformer-3d.md` §0/§2 | 逐 ID 映射 §5 |
| 原 M2 项 | 10（M2-01..10） | PLAN-019 §5.2、PLAN-021 §5 | 逐 ID 映射 §3 |
| M2-10 内部义务 | 9（G-M01..09） | PLAN-021 §5、mixed-ui canonical §2 | 逐 ID 映射 §4 |
| 活锁 | 13 | 10 Gallery 锁 + 两游戏锁 + showcase 锁 | 全部 `engine.commit=9c13cca4` |
| 冻结/历史锁 | 1 冻结 + 7 provenance | `verify_m2_release.PROVENANCE_LOCKS/FROZEN_LOCKS` | 分类见 §2.3 |
| 收据文件 | 37 | `previews/*/acceptance*.json` | 23 live-governed + 12 历史 + 1 冻结 + 1 目录外 |
| live 收据 oracle | 352（其中 313 在候选 runner 上） | 22 子入口收据逐项求和 | 39 属 g05/2d 冻结收据 |
| 独立包门 | 12 | 9 Gallery 包门 + 两游戏包 + showcase 包 | 见 §7 |

## 2. 来源身份与可证性（T-03）

### 2.1 当前内容候选（活身份）

| 项 | 值 | 核到的方式 | 可证边界 |
|---|---|---|---|
| auto-ui engine（当前，AG025 重钉） | `5a53b7895b899fa39f75e09a586cf0a63bbb8e29`（含 065 `55c20a86` + 066 交付） | `git rev-parse`（auto-ui master tip） | 可证 |
| auto-lang | `30b396d720f5b3e12730bbd8b0a26bdb3e7f89f4` | `git cat-file -t`=commit | 可证 |
| SDK pin | `7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467` / 681 文件 / 17 本地包 | 锁记录 + `sdk/frozen` 快照 `prepare_sdk --from-snapshot` | **commit 对象在 auto-lang 不可达**；只能证明受检快照的 681/17 内容，不能证明该 SHA 的 Git 对象内容 |
| generator `node2d-lower`（AG025 重建） | `d41f41d969130a067b58b51eca016cc056dda8179402d351691dc5d907f90c2c` / 19,908,096 B | 13 活锁 + 21 收据记录 | 本机按需重建；门在消费者侧按 SHA 拒错 |
| runner `autographics-authoring`（AG025 重建） | `71a9543745a790d71e51d63664f9de54831feec1c2bb8fc141fc79011a8f3c2e` / 91,134,464 B | 21 子入口收据 + 两游戏收据 | 同上 |
| resource_meta（AG025 重建） | `615ff4469fcd9c7160af10aab19fa98702346a45004801bae83774d3ea1c5be1` / 15,621,632 B | 034/035 锁记录 | 同上 |
| showcase window `mixed_regions_window`（AG025 重建） | `93f8272289f1b17f6add2f8f3473151d592f0aa26f332fe567853700a5278dc0` / 75,198,464 B | 054 锁 + showcase 收据 identity | per-build variance 先例；以锁/收据为准 |
| workspace locks | pilot `d396672d…` / driver `3e1d8d3a…`（Git blob，5a53b789 与 9c13cca4 相同） | `git rev-parse <commit>:<path>` | 可证 |
| canonical（054，当前） | `node-mixed-regions-lifecycle.md` `4753cd65…` @5a53b789 | 5a53b789 blob 实算 | 当前候选内可证 |
| canonical（019 交付） | `m2-unified-release.md` `601a457a…` @`3daf2eb` | `bdfaa8bf:…` blob 实算 | 交付时值；本次对账更新后的落主 SHA 由 merge 收据记录 |
| canonical（021 交付） | `mixed-ui-2d-3d-application.md` `d54bb534…` @`9afe257` | `bdfaa8bf:…` blob 实算 | 021 merge 收据 SHA 栏为空，本表核出交付值；同上 |

候选 C（2026-11-10 AG026 T-06 重钉，当前活身份）各行值见本文件头部 2026-11-10
重钉摘要；本表保留 AG025 行作为历史身份记录，不就地改写。

### 2.2 原 M1 历史 tag（不可证部分）

| 项 | 值 | 结论 |
|---|---|---|
| 历史 tag | auto-lang `ag-v0.6-m1`（annotated，tag 对象 `de42b9f6…`） | 存在 |
| tag peel | `679681b3db9f1b82dbe9ad6a6733245bc3c82d36`（PLAN-851 末次提交，2026-10-26） | 存在且为 commit |
| tag 注释源 | `11911a4a6d809bfd515f745b77d00bc8f04f6ba9` | **auto-lang、auto-ui 均 `cat-file` 不可读**；与 peel 的内容等价**未证** |
| 处理 | 不重打 tag、不改 SHA、不伪称映射已闭 | 历史来源限制；**不是当前候选的必需来源**（当前候选由 auto-ui/auto-lang 现源构建）。M2-01 的兼容内容另按内容重验，见 M2-01 |

### 2.3 锁分类与收据绑定

| 类 | 数量 | 成员 | 判定 |
|---|---|---|---|
| live | 13 | 017/019/022/023/027/027-r2/030/032/034/035/039/040/054 | 全 `engine.commit=9c13cca4`、gen `6352ffb6`、lang `30b396d72`；runner 除 054 为 window `990b3ce0` 外均 `3874a0a8` |
| frozen | 1 | `auto-ui-021.json`（g05 门负控腿设计） | 保持 exact；g05/2d 收据 `fefbd349` 冻结，当前行为由 g05 包门的 live oracle 电池另行重跑 |
| provenance | 7 | `engine-lock.json`、002/004/005/006/012、plan875 | 历史 commit 原样保留；gate 逐项要求 `!= 候选` |
| 收据 | 23 live-governed | 21 子入口收据 `engine_runner_sha256=3874a0a8` + 两游戏收据 `runner.sha256=3874a0a8` | 两游戏收据字段名不同，当前 gate **未读**（H-12） |
| 收据 | 1 冻结 | g05/2d `fefbd349` | 由 frozen 021 锁管辖 |
| 收据 | 12 历史 | 例级 `acceptance.json`（498ce814×6、6c461c35×2、c960feb×1、93bc1bf×1、d01085f×1、b089d10×1） | 历史身份，不得改签为新证据 |
| 收据 | 1 目录外 | `previews/ui-2d-3d/acceptance.json` | showcase 由 gate §6 单独核 engine/契约/真窗；其 `identity.runner_sha256` 当前未被 gate 读取（H-12） |

### 2.4 不可证/不可复现登记

- `11911a4a`（M1 tag 注释源）：对象缺失；`679681b3` 与它是否内容等价不可证。
- SDK `7b987ca8`：Git 对象不可达；只可证 `sdk/frozen` 快照 681/17 内容。
- 旧 runner `498ce814`（根锁）、021 launcher `fefbd349`、002/017/861/plan875 era 的 exact runner：
  二进制不在本机；只能给身份/指纹/当前等价入口，不能声称 legacy Run。
- PLAN-019 的 50 进程基线 raw 与 scope：merge 已删；只剩 Plan §9 摘要（50/50 valid）。
- PLAN-021 scope（88.90 GB）：merge 已删；只剩 Plan §9/§10 摘要与 Git 身份。
- 048 ui-ab 再生控制：master 上自 049 起 drift（committed `3c85ca6e` vs regen `526e40e6`），
  048 driver 消费者 3/3 绿；具名 hold（H-11）。
- 输入哈希的 EOL 敏感：归档 021 在主检出磁盘为 CRLF 末行（`A23AAEF4…`，35082 B），
  Git blob/LF 为 `1663F515…`（35081 B）；**同一内容两种 SHA**。PLAN-024 §4 已就此加注；
  本表后续一律以 Git blob/归一化内容为准，复算须先声明编码。

## 3. M2-01..10 对账

状态词：`CUR`=当前候选上有身份绑定证据；`REVERIFY`=新候选（UI065/066 后二进制变化）
必须重跑或重签；`OPEN`=必需但当前无等价证据；`HIST`=历史限制，已有等价当前入口。

| ID | 原义务（原文摘要） | 当前证据身份（9c13cca4） | 复用判据 | 差额/必须重验 | owner/关闭入口 | 状态 |
|---|---|---|---|---|---|---|
| M2-01 | 853–855 优化/M1 兼容保持项按原收据逐项对照；同版冷启动/运行/资源/原样本预算与可比边界 | 22 入口身份/冷再生字节一致；7 provenance 锁原样；gate 84；853/854/855 均 archived/delivered | 内容源/许可未变部分可复用身份；数值基线不可复用（raw 已删） | **无当前同版可比基线**（019 50/50 raw 已删）；M1 tag 注释源不可证（H-02/H-14） | AG025 T06 新基线 + 逐项对照；tag 仅记录 | OPEN |
| M2-02 | 同版 2D/3D 视口导航/grid/snap/选取拖动/取消/不同 DPI/保存；原 20/34 阶段与真实项目证据；OS 未证保 pending | g04 driver 17/11 oracles + `original_stage_table_is_fully_mapped`；E10 SaveAs/搬迁；非 OS 层全绿 | 非 OS 层可复用；OS 层不可 | **真实 OS 输入阶段（焦点/物理键鼠滚轮/按钮流/text-focus/跨按钮捕获）未证**；20/34 不 claim | UI066（引擎原生输入）+ AG025 T04/T05（实际项目/编辑） | OPEN |
| M2-03 | 同版公共 Node/use/局部状态事件/对象销毁/角色/相机/必要音画/HUD/错误与旧 Run 拒绝；无 Rust 业务/截图替代 | node2d/node3d basics、motion、queries 2d/3d、sprites、g11 2d/3d、g12/gyb 收据全绿；`old_run_events_not_replayed`、`stale_handle_operation_is_rejected` 在案 | 内容/渲染/生命周期可复用；重签在 AG025 | 重签与重跑受影响面；无内容侧缺口 | AG025 T06 | CUR/REVERIFY |
| M2-04 | G2 九项完整游玩/失败重开/胜利重开，必要动画/音效/HUD 及编辑改变真实成立 | platformer-2d controls：8 oracle tests + 6 mutation probes + 包门 | 内容源不变可复用；runner 变即失效 | 新候选重跑一局 | AG025 T06 | CUR/REVERIFY |
| M2-05 | G3 八项/原地图/参数/三币/相机/两类终局重开/音画在同候选真实成立 | platformer-3d controls：11 oracle tests + 6 mutation probes + 包门；历史 5/11 红由 064 修复（H-10） | 同上 | 新候选重跑；保留 064 回归控制 | AG025 T06 | CUR/REVERIFY |
| M2-06 | 两游戏各自 A→B 外部独立工程无需专用 Host 补丁；真实修改 Auto 玩法重启有变化；运行/编辑工具同候选 | `package_game2d/3d --controls`、`g12 package_ab`、showcase package 均 PASS（AG021 T-06） | 冷建/搬迁行为随二进制变化必须重跑 | 新候选重跑 B 侧冷建/改源/坏件恢复 | AG025 T06 | CUR/REVERIFY |
| M2-07 | 每游戏/每 Gallery 项完整固定资源/许可/长度 SHA 与单项源码资源包离线运行、搬迁保存关开、坏件拒绝修复再 Run | 9 Gallery 包门 + 两游戏包 + showcase 包；资源/许可随包；legacy 子阶段具名（§8 H-05/H-06/H-08） | 包内容身份可复用；运行腿随二进制变化 | 新候选重跑包门；legacy 只做具名等价映射 | AG025 T06 | CUR/REVERIFY |
| M2-08 | 代码/SDK/工具/二进制/输入/实际像素和 PCM/预算/owner/独立复审/冻结合入证据绑定；未闭具名项不写成 M2 pass | AG021 独立 final `e1495cb` pass；gate 84；21 收据真跑重签 | 评审结论只对 9c13cca4 候选有效 | **gate 未核两游戏/showcase 收据的 runner 字段（H-12）**；新候选须重新独立 final | AG025 T02/T07/T08 | OPEN/REVERIFY |
| M2-09 | 首 12 逻辑项 22 必需子入口与所有声明变体、两游戏固定索引、分类/Ready 真实且同一引擎 SDK；不拼接异版旧绿 | `gallery validate --all` PASS（12/22/47）；22 入口再生身份；gate 分母 22/47 | 结构分母可复用；regen 随二进制变化 | 新候选重跑 validate + regen | AG025 T06 | CUR/REVERIFY |
| M2-10 | 一个真实 Auto 应用内 UI+2D+3D 组合、双向状态/事件、布局/输入/实例/生命周期、独立离线消费 | showcase verify 8/8 契约 + posted 真窗探针 + 交付入口控制；showcase package B 冷建/改源/坏件 | 契约/包结构可复用；运行随 runner/生成器变化 | **去补槽**（H-15）+ 真实原生门（H-07）；新候选重跑 | AG025 T03/T04/T06 | CUR/REVERIFY |

## 4. G-M01..09（M2-10 内部义务）

证据面：`showcases/ui-2d-3d/tools/verify.py --controls` 的 8 例离屏契约
（`previews/ui-2d-3d/acceptance.json.contract.cases`）与真窗 posted 探针
（`windows.ag021_harness`），加上 `package.py --controls` 的 B 侧。

| ID | 义务（PLAN-021 §5 / mixed-ui §2） | 当前证据 | 差额 | owner | 状态 |
|---|---|---|---|---|---|
| G-M01 | 正常 Auto 模块/`use`/具名引用；冷再生字节一致；行为源 sha 身份链 | identity `user_source_sha256=d2e6e4db…`；`regeneration=byte-identical`；`gallery validate` | 随生成器变化重跑 | AG025 T03/T06 | CUR |
| G-M02 | 一个真实 OS 窗口同帧 UI 文字/按钮 + 2D 图元 + 3D 几何（非拼图/外窗） | 真窗探针 `passed=true`、posted 12 击；交付 054 入口控制 | 需真实原生门（posted 不代 OS） | AG025 T04 | CUR + OPEN |
| G-M03 | root 按钮 → Auto 状态 → UI 文字 + 2D quad 位移 + 3D cylinder 投影位移 | `ui_button_drives_text_and_both_root_regions=ok` | 随 runner 重跑 | AG025 T06 | CUR |
| G-M04 | 两区域点击各自回传 UI 计数且不动 root；按钮消费不穿透；Tab/Enter 适配器映射；应用级焦点遍历/原生捕获 pending | `region_inputs_feed_ui_without_reaching_the_button=ok`；`resize_keeps_real_layout_and_routing=ok` | **应用级真实 Tab/Enter/焦点捕获未证**（H-07） | UI066 + AG025 T04 | CUR + OPEN |
| G-M05 | 两个同定义 Dial 实例 2:1 隔离；显式 step N = N 次 owner 推进 | `same_def_component_instances_are_isolated=ok`；`explicit_steps_advance_once_and_redraw_never_ticks=ok`；真窗 count/clicks | 去补槽后重验 2:1 | AG025 T03/T06 | CUR |
| G-M06 | 真窗 resize 480×560→640×640 后重读真实布局继续路由；实际 viewport/scissor 与点击坐标一致（**剪裁**）；DPI scale=2.0 posted=逻辑×scale | `resize_keeps_real_layout_and_routing=ok`；`scale_factor=2.0`；`resize_clicked=true` | **DPI 真切换**未证（两 scale 环境/授权）；**应用级剪裁/越界无独立断言**（resize 契约 case 只验 logical 640×640/4 active/routing；054 canonical 9c13cca4 无 clip 文本；auto-ui `public_hud.rs:1415` 仅 HUD 锚点级，不可替代）→ 标 **OPEN**，归 H-07 | UI066 + AG025 T04（H-07） | CUR + OPEN |
| G-M07 | `if .show` 卸载 a 的整棵呈现/区域；live 4→3，b/root 继续；重挂新代次、状态保留、旧代次事件拒绝；Stop/新 Run stale=1；**Run/Stop 错误恢复与资源 owner 结算** | `conditional_unmount_releases_one_region_and_keeps_the_other=ok`；`hidden_active=3`；`remount_epoch=6`；`stale_rejected=1` | 随 runner 重跑；错误恢复/资源 owner 由 G-M08 坏件恢复与 054 canonical/contract case 覆盖，稳定 owner 结算归 AG025 T06 | AG025 T06 | CUR |
| G-M08 | 冷包 A→B 无生产者根冷建 generator/window、冷再生字节一致、`--check`、真窗探针、改源 world 变、坏件拒绝→精确修复 | `package.py --controls` PASS（AG021 T-06：B 冷建 gen 133.5s/driver 116.6s） | 随二进制重跑 | AG025 T06 | CUR |
| G-M09 | 旧 M2-01..09 同版兼容矩阵＋**M2-10 实际证据/独立 final**；`verify_m2_release` 扩展 | gate 84；T-06 矩阵；M2-10 行 §3；AG021 独立 final `e1495cb` | 需补收据 runner 绑定（H-12）；新候选独立 final 归 H-03/AG025 T08 | AG025 T02/T07/T08 | CUR + OPEN |

## 5. G2-01..09 / G3-01..08

oracle 出处：`games/platformer-2d/checks/platformer_runtime.rs`（8 tests）、
`games/platformer-3d/checks/platformer3d_runtime.rs`（11 tests），经
`tools/verify_game2d.py` / `verify_game3d.py` 的 `--controls` 在候选 runner 上执行，
另有 6 mutation probe/游戏与包门。契约原文见两游戏 Spec §2。

| ID | 义务 | oracle 族（关键用例） | 当前证据 | 状态 |
|---|---|---|---|---|
| G2-01 | 真实输入→位移（释放停止、blur 无遗留） | `host_frames_hud_foe_camera_pixels_and_fresh_run`、`scene_identity_rows_and_level_contract` | 2d controls 8/8（9c13cca4） | CUR |
| G2-02 | 接地一次跳（空中再按无二跳） | 同上 + `stage_game`/`step_play` | 同上 | CUR |
| G2-03 | 地墙顶阻挡与坑败 | `vm_fail_routes_and_won_freeze`、`host_frames…` | 同上 | CUR |
| G2-04 | 三币各首次 +1 且真销毁 | `first_collect_tick`、`vm_win_route_budget_and_enter` | 同上 | CUR |
| G2-05 | 敌人连续巡逻端点折返、接触失败（收集不停敌人） | `vm_fail_routes_and_won_freeze`、`host_frames…` | 同上 | CUR |
| G2-06 | 集齐抵目标胜/未齐不胜/终局 fresh Enter 新 Run | `vm_win_route_budget_and_enter`、`host_frames…` | 同上 | CUR |
| G2-07 | 相机跟随夹界 | `host_frames_hud_foe_camera_pixels_and_fresh_run` | 同上 | CUR |
| G2-08 | 帧与朝向对应真实状态（透明空图/错帧/反朝向负控） | `sprite_visual`、mutation `wrongframe` | 同上 | CUR |
| G2-09 | 每事件恰一次声音与 n/3 终局 HUD（重声/漏声/错计数负控） | `host_pcm_route_bit_exact`、`bank_oracle`、2d mutations `resound`（另 `misscoin/wrongframe`） | 同上 | CUR |
| G3-01 | 相机相对四向移动/对角归一/失焦清输入 | `wiring_boots_walks_collects_once_fails_and_restarts` | 3d controls 11/11（9c13cca4） | CUR |
| G3-02 | 单跳/地墙顶支撑/两间隙单跳跨越（空中无二段） | `single_jump_only_trajectory`、`sim_jump_arc` | 同上 | CUR |
| G3-03 | 三币一次收集、真销毁（非只隐藏） | `win_route_three_coins_goal_fresh_enter_and_pcm`、`first_collect_ticks` | 同上 | CUR |
| G3-04 | 危险与坠落失败、早终点不胜 | `hazard_fail_route_and_freeze`、`early_goal_does_not_win` | 同上 | CUR |
| G3-05 | 集齐抵终点获胜、终局 fresh Enter 新局 | `win_route_…`、`restart_via_enter` | 同上 | CUR |
| G3-06 | idle/walk/jump 与朝向 | `frame_audio_full`、`scene_identity_rows_and_level_contract` | 同上 | CUR |
| G3-07 | jump/land/coin 一次声音、每请求 PCM 位精确 | `win_route_…pcm`、`frame_audio_full`、`bank_oracle` | 同上 | CUR |
| G3-08 | n/3 与胜败 HUD、预算不抬 | `win_route_…`、`churn_20_rounds_owner_release`、mutations `extrawrite/wronghud` | 同上 | CUR |

## 6. Gallery 12 逻辑项 / 22 子入口 / 47 变体

`runner` 列取收据 `engine_runner_sha256`。22 行求和 = 22 子入口、47 变体、352 oracle
（其中 g05/2d 的 39 属冻结收据，313 在候选 runner 上）。

| 子入口 | 变体 | 锁 | 收据 | oracle | runner | 状态 |
|---|---|---|---|---|---|---|
| g01/main | 5 | auto-ui-019 | acceptance-node2d | 12 | 3874a0a8 | CUR |
| g02/main | 1 | auto-ui-027 | acceptance-node3d | 8 | 3874a0a8 | CUR |
| g03/2d | 3 | auto-ui-019 | acceptance-node2d | 6 | 3874a0a8 | CUR |
| g03/3d | 3 | auto-ui-027 | acceptance-node3d | 12 | 3874a0a8 | CUR |
| g04/2d | 1 | auto-ui-040 | acceptance-node-editor-tutorials-2d | 17 | 3874a0a8 | CUR |
| g04/3d | 1 | auto-ui-040 | acceptance-node-editor-tutorials-3d | 11 | 3874a0a8 | CUR |
| g05/2d | 3 | auto-ui-021（frozen） | acceptance-node2d | 39 | fefbd349 | FROZEN（当前行为由 g05 包门 live battery） |
| g05/3d | 3 | auto-ui-039 | acceptance-node3d-queries | 38 | 3874a0a8 | CUR |
| g06/layout-a | 2 | auto-ui-019 | acceptance-node2d | 11 | 3874a0a8 | CUR |
| g06/layout-b | 1 | auto-ui-019 | acceptance-node2d-b | 3 | 3874a0a8 | CUR |
| g07/layout-a | 2 | auto-ui-027-r2 | acceptance-node3d | 17 | 3874a0a8 | CUR |
| g07/layout-b | 2 | auto-ui-027-r2 | acceptance-node3d-b | 6 | 3874a0a8 | CUR |
| g08/2d | 2 | auto-ui-019 | acceptance-node2d | 8 | 3874a0a8 | CUR |
| g08/3d | 2 | auto-ui-027-r2 | acceptance-node3d | 16 | 3874a0a8 | CUR |
| g09/atlas | 2 | auto-ui-022 | acceptance-node2d-sprites | 9 | 3874a0a8 | CUR |
| g09/character | 2 | auto-ui-022 | acceptance-node2d-sprites-b | 9 | 3874a0a8 | CUR |
| g10/textures | 2 | auto-ui-034 | acceptance-node3d | 12 | 3874a0a8 | CUR |
| g10/animation | 2 | auto-ui-034 | acceptance-node3d-b | 11 | 3874a0a8 | CUR |
| g11/2d | 2 | auto-ui-017 | acceptance-node2d | 59 | 3874a0a8 | CUR |
| g11/3d | 2 | auto-ui-030 | acceptance-node3d | 28 | 3874a0a8 | CUR |
| g12/audio | 2 | auto-ui-023 | acceptance-node2d | 8 | 3874a0a8 | CUR |
| g12/hud | 2 | auto-ui-023 | acceptance-node2d-hud | 12 | 3874a0a8 | CUR |

## 7. 独立包/资源/离线消费面

12 个包门（9 Gallery + 两游戏 + showcase）均在 9c13cca4 上由 AG021 T-06 重跑 PASS。
命令为当前工具的真实 CLI；`<C>` 由 AG025 冻结的新候选构建提供
（runner/generator/resource_meta/engine-root），不得指向旧 scope 或生产者 WIP。

| 门 | 覆盖 | 命令（当前工具） | 最近证据 | 具名边界 |
|---|---|---|---|---|
| node2d_basic | g01、g03/2d、g06×2、g08/2d（5 入口） | `python tools/verify_node2d_basic_packages.py --engine <C-runner> --generator <C-gen> --out <scope>` | AG021 T-06 PASS | legacy 子阶段见 H-08 |
| node3d_basics | g02、g03/3d（2） | `python tools/verify_node3d_basics_packages.py --engine <C-runner> --generator <C-gen> --out <scope>` | PASS | 861/019 exact runner 未重建（H-05） |
| node3d_motion | g07×2、g08/3d（3） | `python tools/verify_node3d_motion_packages.py --engine <C-runner> --generator <C-gen> --engine-root <C-root> --out <scope>` | PASS（1 具名 gap） | 可加 `--engine-019/--engine-root-019` 关闭 g08/2d directed 019；不加则收据记 gap（H-08） |
| g04 | g04/2d、g04/3d（2） | `python tools/verify_g04_packages.py --engine <C-runner> --engine-wrong <wrong> --engine-root <C-root> --generator <C-gen> --out <scope>` | PASS | legacy schema/4 fingerprint-only；498ce814 缺失（H-05） |
| g05 | g05/2d（冻结）、g05/3d（2） | `python tools/verify_g05_packages.py --engine-3d <C-runner> --engine-wrong <wrong> --engine-root <C-root> --generator <C-gen> --out <scope>` | PASS | 021 launcher 缺失；2d 由 live battery 代 launcher（H-05/H-06） |
| g09 | g09/atlas、g09/character（2） | `python tools/verify_g09_node2d_packages.py --engine <C-runner> --generator <C-gen> --engine-root <C-root> --out <scope>` | PASS | 002-era 004 runner 未重建；fingerprint-only |
| g10 | g10/textures、g10/animation（2） | `python tools/verify_g10_node3d_packages.py --engine <C-runner> --generator <C-gen> --resource-meta <C-rm> --engine-root <C-root> --out <scope>` | PASS | 034 pin 历史；exact-binary 不 claim |
| g11-3d | g11/2d（冻结 receipt）、g11/3d（2） | `python tools/verify_g11_node3d_packages.py --engine <C-runner> --generator <C-gen> --engine-root <C-root> --out <scope>` | PASS | 002-era inspect 不重跑；2D 由 101 源 hash/receipt 绑定（H-08） |
| g12 | g12/audio、g12/hud（2） | `python tools/verify_g12b.py --engine-root <C-root> --generator <C-gen> --runner <C-runner> --suites package_ab --out <scope>` | PASS（zip `767f5819…`） | — |
| platformer-2d | G2 九项 | `python games/platformer-2d/tools/package_game2d.py --controls --out <scope> --engine-root <C-root> --lang-root <C-lang>` | PASS | per-build runner variance；B 侧仍冷建两二进制；不传 `--generator/--engine`（argparse 无此二项，见下注） |
| platformer-3d | G3 八项 | `python games/platformer-3d/tools/package_game3d.py --controls --out <scope> --engine-root <C-root> --lang-root <C-lang>` | PASS | 035 原件 9 件逐件锁 |
| showcase | M2-10 | `python showcases/ui-2d-3d/tools/package.py --controls --out <scope> --engine-root <C-root> --lang-root <C-lang>` | PASS（zip `72b7888c…`） | B 冷建 gen 133.5s/driver 116.6s |

工具入口漂移（记录，不在本 docs-only 合同修）：
`games/platformer-2d/tools/package_game2d.py` 与 `package_game3d.py` 的模块
docstring 仍广告 `--generator/--engine`，实际 argparse 只有
`--controls/--out/--engine-root/--lang-root`；docstring 与 argparse 的漂移由工具
owner 在后续工具变更中修正（或实现该可选入口）。本表与 §10 一律按 argparse，
不把 docstring 当可执行入口。

## 8. Holds 登记（T-04）

每条必须有 owner、当前适用性、真实入口、区分性关闭 oracle。`阻M1` 为“未闭则
不得签 M1”的判定；`否` 仅表示已有等价当前入口或属过程门，不等于自动豁免。

| H | 事项 | owner | 当前适用性 | 现有入口 | 关闭 oracle | 拟新增/阻塞 | 阻M1 |
|---|---|---|---|---|---|---|---|
| H-01 | OS 20/34 真实输入阶段（焦点获取、物理键鼠/滚轮/按钮流、text-focus 隔离、跨按钮捕获） | UI066（引擎）+ AG025 T04/T05（内容/编辑）→ AG027 r2（配方/checker/工具/校准已交，见 age-m1-editor-native-evidence） | 原 M2-02 必需；当前仅非 OS 层与 stage 表映射；AG027 r2 后配方/工具/对照锚就绪但**真实执行未发生** | AG027 永久配方 `native-stages.md` + `verify_age_m1_editor_native.py` + `native-input/`；posted 对照锚只作 expected 来源 | 真实 OS 通道逐阶段触发 + 独立预期（选中/命中/剪裁/保存），posted 不得抵扣；checker bundle 全绿 + 真实证据负控通过 | **AG027 残余（DEBT-002 保持 OPEN）**：非远程桌面会话（无 ToDesk 等输入钩子宿主）一次会话执行；findings F-01/F-02 回 auto-ui 评估 | 是 |
| H-02 | M1 tag 注释源 `11911a4a` 不可读、与 peel `679681b3` 等价未证 | auto-lang 历史来源（记录档） | 历史来源限制；非当前候选必需源 | `git for-each-ref refs/tags/ag-v0.6-m1` | 保持不可证记录；不重打 tag/不改 SHA | 无需新入口；M2-01 内容另重验 | 否 |
| H-03 | 034/035/039 final 为同实现会话复核 | auto-ui 归档历史（记录档） | 历史复审限制；当前内容候选已有 AG021 独立 final `e1495cb` | 归档 §9 | AG025 T08 对受影响面独立 final；不复用旧限制当新证据 | 无 | 否（若 AG025 独立 final pass） |
| H-04 | D-05 批量回归门 | regress（`.last-batch-regression.json`） | 过程质量门，不属 M2-01..10 功能分母 | 无收据（文件缺失 = due） | 主检出单实例批回归 due-check/收据 | 交 regress owner；不自动跑语言 `cargo t all` | 否（过程，须具名随档） |
| H-05 | 旧 runner `498ce814`、021 launcher `fefbd349`、002/861/plan875 exact runner 不在本机 | AG009/021 历史 + AG025 T06 | 只影响 legacy Run 主张；当前入口有等价面 | g04/g05/g09/g11 包门的 fingerprint/替代 battery | 当前等价入口在同一内容上全绿；legacy 只做身份/指纹，不 claim Run | 无（不得重建冒充 exact pin） | 否（须逐项等价论证） |
| H-06 | g05 冻结 021 锁 + 7 provenance 锁 | ag-examples（设计保持） | 负控腿/历史身份必需 | `verify_m2_release` 的 frozen/provenance 分支；g05 包门 live battery | 锁字节不变 + 负控拒绝 + 2d live battery 绿 | 无 | 否 |
| H-07 | 021 D-02 应用级 Tab/Enter、原生焦点捕获、DPI 真切换、剪裁/越界不穿透 | UI066（引擎路由/scale）+ AG025 T04 | 原 M2-02/M2-10/G-M04/G-M06 必需 | 无真实 OS 入口；posted 探针仅负对照 | 真实 Tab/Enter 一次一事件、blur/捕获无残留、两真实 scale 下命中一致、混合区域 viewport/scissor 与越界点击独立断言 | AG025 T04 建立手工/授权门；clip 具名缺失 oracle | 是 |
| H-08 | 021 D-03 legacy inspect 子阶段（g11/2d 002-era、g03/3d 与 g08/3d exact-binary、g08/2d directed 019、g04/g05 fingerprint/021 launcher） | AG025 T06 | 历史限制；当前 22 入口有 live receipt/包门 | 各包门 + frozen receipt 101 源 hash + `gallery validate`；motion 门可 `--engine-019` | 逐项写“原测试→当前等价入口→区分 oracle”；无法等价则阻对应门 | g08/2d directed：可建 auto-ui `c93adb77` runner 后补跑；其余保持具名 | 否（须逐项论证） |
| H-09 | 021 D-06 具名观察：①少文字槽生成缺陷 ②同进程 GPU teardown AV ③窗口二进制 per-build variance | auto-ui（①UI065 已交付 `55c20a86`；②UI066） | ①修复已交付、内容消费待 AG025 T03 ②引擎寿命门 ③记录先例 | ①UI065 门 ②UI066 T05 ③锁 | ①去补槽后编译/运行/2:1 绿 ②同进程 8 host/20 Run 无 AV 或具名阻塞 ③锁记录实际 SHA | ①AG025 T03 ②UI066 ③无 | 是（①②；③否） |
| H-10 | 064 残余：父隐藏 solid、内部 trap 恢复、Session 跨文档、127/128 注册、多 GPU host AV | UI066 | 引擎支持域必需；当前 064 已修隐形 solid 单例 | UI066 T03/T04/T05 新命名门 | 各边界独立轨迹/拒绝/恢复；修复前反例可区分 | UI066 交付后 AG025 T03 消费 | 是（若影响合法域） |
| H-11 | 048 ui-ab 再生控制自 049 起 drift（committed `3c85ca6e` vs regen `526e40e6`） | auto-ui node-ui 后续 plan | auto-ui 引擎侧具名 hold；048 driver 消费者 3/3 绿 | `verify_plan048`（auto-ui） | 未来若再生 ui-ab，重冻结产物并同步控制 | 不在 ag-examples 修 | 否 |
| H-12 | `verify_m2_release` 未核两游戏/showcase 收据的 runner 字段（游戏用 `runner.sha256`、showcase 用 `identity.runner_sha256`） | AG025 T02/T07（ag-examples 工具） | M2-08 证据绑定完整性 | 当前 gate 输出：两游戏收据被 `continue` 跳过；showcase 记“out-of-catalog” | gate 读取三类字段 + 错 runner 负控红；84→N checks 记录 | AG025 扩 gate 字段别名与负控 | 是（证据绑定） |
| H-13 | canonical `node-mixed-regions-lifecycle.md`：9c13cca4 为 `1278171c…`，master/UI065 已 `5aadd45b…` | AG025 T03 | 新候选必须与引擎 canonical 一致 | `git cat-file` 两树实算 | 新候选锁/SD 记录 5aadd45b（或 UI066 后代）且引擎交付包含 | AG025 冻结新候选时更新 | 是（一致性） |
| H-14 | 019 同版 50 进程基线 raw/scope 已删，仅 Plan 摘要 `50/50 valid` | AG025 T06 | 原 M2-01 必需的可比基线 | 无当前入口（原 `t04_m2_baseline.py` 已删） | 新同版基线（等价安全法）+ 原样本预算/冷启动/运行/资源边界入档 | AG025 重建基线入口并记录命令/数字 | 是（M2-01） |
| H-15 | showcase `Pair` 用第二文字槽 `配对` 规避 054 少槽生成缺陷 | AG025 T03（内容） | 原 D-06 反例；UI065 已修 | `showcases/ui-2d-3d/src/pair.at` + `verify.py`/`package.py` | 去掉 `text label` 后 2 槽 def 编译/运行绿、2:1 与显隐断言保持、无占位内容 | AG025 去补槽并消费 UI065 `55c20a86` | 是（AC-02） |
| H-16 | 计划导航过时：`docs/plans/README.md` 021 行仍 `executing/r2, 2/10` 且链接非归档路径 | merge/AG025 导航 | 当前知识一致性（非产品门） | README 行 | 021 行改 delivered/archived 且链接存在；024/025 行随各自交付更新 | merge 收尾更新 | 否 |
| H-17 | 021 merge 收据 canonical SHA 栏为空 | merge 知识 | 元数据完整性 | 归档 §9 | 本表记录实际 `d54bb534…`（见 §2.1 与 mixed-ui §6） | 无 | 否 |
| H-18 | 输入哈希 EOL 敏感（CRLF vs LF） | AG024（本表）/AG025 复算 | 来源可复现性 | 本表 §2.4 | 复算声明编码；归档 021 以 Git blob `1663f515…` 为归一值 | AG025 复算沿用归一规则 | 否 |

## 9. 复用/重验判定规则

1. **身份判据**：证据只在同 `engine_commit + auto_lang + sdk_pin/files + generator + runner (+resource_meta)`
   下可复用。AG025 的新候选包含 UI065 `55c20a86` 与 UI066（待交付），generator/runner
   必然重建，**当前 21 个 live 收据、12 个包门、两游戏 controls/包、showcase verify/package
   的 runner 绑定全部失效**，必须在一次冻结候选窗口内重跑或重签。
2. **可跨候选复用**：内容源字节/许可/长度 SHA、分母 12/22/47、条目 ID、静态树结构、
   锁分类与历史收据身份（只读、不改签）。它们证明“内容未变/分母未缩”，不证明“行为在
   新候选通过”。
3. **不可复用**：任何 oracle 结果、冷再生字节一致、包门 PASS、真窗探针、mutation 探针、
   gate 84，均绑 runner/生成器；候选变更即失效。
4. **历史限制**（H-02/H-03/H-05/H-08/H-11）：只有在“当前候选来源闭合 + 当前等价入口
   对同一义务有区分 oracle”时才可归历史；否则阻对应门。
5. **不得**：用 84 checks/`validate` 结构绿替代运行；用离屏/posted 替代原生；
   用旧 SHA 冒新证据；用 Plan 数量/文件行数代替 oracle。

## 10. AG025 执行交接（T-05）

### 10.1 输入

- 本表、`docs/plans/archived/019-…`、`docs/plans/archived/021-…`、
  `docs/specs/auto-graphics/m2-unified-release.md`、`mixed-ui-2d-3d-application.md`。
- 当前活锁/收据（§2.3）、12 包门工具（§7）、两游戏 Spec、showcase 工具。
- auto-ui UI065 交付 `55c20a86`（canonical `node-basic-ui 0a3e8616`、
  `node-mixed-ui-2d-3d b1d3989e`、`node-mixed-regions 5aadd45b`）与 UI066（待交付）。

### 10.2 命令矩阵（冻结候选后）

| 目的 | 命令 | 区分 oracle | 现在状态 |
|---|---|---|---|
| 结构分母 | `python tools/gallery.py validate --all` | 12/22/47、锁/许可一致；删变体/锁漂移红 | 2026-11-07 PASS |
| 同版 manifest | `python tools/verify_m2_release.py --controls --manifest <manifest> --out <scope>` | 锁→候选/registry==锁/收据→runner/分母/provenance/ showcase 契约；混旧候选或错 runner 红 | 2026-11-07 PASS 84（须先补 H-12 字段） |
| 22 入口 oracle | `python tools/verify_examples.py --engine <C-runner> [--only gNN]` + 各专项 verify 工具（g04/g05/g09/g10/g11/g12/gyb） | 逐入口 oracle 名集/源绑定；篡改/坏件/旧 Run 拒绝 | AG021 T-06 重签 21 收据 |
| 12 包门 | §7 逐条命令 | A→B 冷建/搬迁/坏件修复/错锁拒绝；漏文件/坏件红 | AG021 T-06 PASS |
| 两游戏 | `package_game2d/3d --controls`（§7） | 8/11 oracle + 6 mutation + 包闭环 | PASS |
| showcase | verify 见 mixed-ui §3（`python showcases/ui-2d-3d/tools/verify.py --controls --engine-root <C-root> --generator <C-gen> --engine <C-window> --out <scope>`）；package 见 §7 | 8 契约 + posted 真窗 + B 冷建/改源/坏件 + 去补槽后 2:1 | PASS（旧候选） |
| 原生 OS | AG025 T04/T05 手工/授权配方（H-01/H-07） | 真实 Tab/Enter/焦点/捕获/两 scale/resize/剪裁与越界点击各自预期；posted 不抵扣 | **未建立/未跑** |
| 编辑 20/34 | AG025 T05 逐原源项目/对象/阶段 + SaveAs/搬迁/坏件 | stage 表 + 真实项目操作 + 保存重开 | **未跑（OS 层）** |
| 同版基线 | AG025 T06 重建（H-14） | 冷启动/运行/资源/原样本预算与可比边界；50 进程等价法 | **未跑** |

### 10.3 新候选冻结与失效面

1. 冻结一个**同时包含** UI065 `55c20a86` 与 UI066 实际交付的 auto-ui commit；重建
   generator/runner/resource_meta/window，记录实际 SHA（per-build variance）。
2. 更新 13 活锁 + `gallery_node_authoring.REGISTRY` + 工具内嵌 pin + 21 子入口收据
   + 两游戏收据 + showcase 收据；provenance/frozen 锁保持 exact。
3. canonical 记录 `node-mixed-regions-lifecycle.md` 的新 SHA（≥`5aadd45b`）与 UI066 SD。
4. 重跑 §10.2 的 12 包门/两游戏/showcase/manifest；逐项标记复用/重验，禁止“两异版绿拼同版”。
5. 独立 final 绑定新候选/新 revision；H-01/H-07/H-10/H-12/H-13/H-14/H-15 任一未闭
   不得判 M1-ready。

### 10.4 阻断与 owner

- UI066 未交付 → 新候选不成立；AG025 T03 等待。
- H-01/H-07 原生设备/授权不具备 → 该门 pending，不得豁免。
- H-14 同版基线未建 → M2-01 不成立。
- H-12 gate 字段未补 → M2-08 证据绑定不完整。
- 公共引擎缺陷（非内容）回 auto-ui 现活动合同；AG024/AG025 不跨仓修、不重开归档。

## 11. 明确未签 M1

本表核到的只是“原功能主体已在 9c13cca4 交付 + 当前身份证据 + 差额清单”。
AGE M1-ready 的定义（原功能/输入/编辑/包/来源必需门全闭 + 独立 final +
实际主线/canonical 一致）**未满足**：截至 2026-11-07 PLAN-025 T-03 重钉后，
H-01/H-07 的真实原生面（OS 20/34 输入、应用级 Tab/Enter/焦点捕获、第二真实
DPI scale、clip/越界独立断言）仍 pending；H-03 的独立 final 待 T-08。故不签
M1、不 tag、不发布、不更名。当前候选的逐门实测见 §13。

## 12. 变更记录

| 日期 | 变更 | 依据 |
|---|---|---|
| 2026-11-07 | 建立本表：分母/来源/锁/收据/包门/holds/AG025 交接；重跑 `gallery validate` 与 `verify_m2_release --controls` | PLAN-024 T-01..T-05；PLAN-019/021 归档；auto-ui 9c13cca4；auto-lang 30b396d72；SDK681 |
| 2026-11-08 | H-01 更新：AG027 r2 交付配方/checker/工具/校准与 posted 对照锚，真实执行转 DEBT-002 残余（非远程桌面会话一次闭单）；findings F-01..F-04 登记 | PLAN-027 r2；age-m1-editor-native-evidence（SD-02 候选） |

## 13. PLAN-025 T-03 同版重钉与实测（2026-11-07）

候选：auto-ui `5a53b789`（065 `55c20a86` + 066 `5a53b789`）、auto-lang
`30b396d72`、SDK681；scope 重建 gen `d41f41d9…`/runner `71a95437…`/
window `93f82722…`/rm `615ff446…`；54 canonical `4753cd65…`；13 live 锁与
REGISTRY 重钉，frozen/provenance 未动；23 张 live 收据重签。

| 面 | 实测（候选） | 结论 |
|---|---|---|
| 结构分母 | `gallery validate --all` 12/22/47、6 锁 | PASS |
| 同版 manifest | `verify_m2_release --controls` **87 checks**（H-12 闭） | PASS |
| M2-01 基线 | 50 进程（5 场景×10）：compile≈25ms、cold≈44ms、p95 17.2–18.1ms、scale=2.0、ws 无增长；首轮另因 g10/game2d 启动材料未物化而失败（g03-3d[2] 1 例 wgpu-core 0xC0000409），材料化后复跑 g01[8]/g10[7] 再各 1 例同签名 panic，最终 50/50 PASS 且 0 次实际 replay；首红/重放分列 | PASS（H-14 闭） |
| M2-02 编辑 | 20/34 stage 表全映射、导航/grid/snap/拖动/撤销/保存关开/SaveAs/搬迁/坏件恢复；20 轮 owner 稳定；**OS 输入层 pending** | PARTIAL（H-01） |
| M2-03..07/09 | 22 入口 oracle、两游戏 8/11+6 mutation、12 包门 A→B、结构分母 | PASS |
| M2-08 | gate 87 收据/runner 绑定；独立 final 待 T-08 | PASS（binding） |
| M2-10 / G-M01..09 | 去补槽（Pair 2 槽）、8 契约、posted 真窗（scale=2.0、12 击、count=202）、包门；G-M02/04/06 原生面 pending | PASS（非原生）/PARTIAL（H-07） |
| H-09①/②/③ | 2 槽修复已消费；候选树 8host×20 轮 1/1；per-build SHA 入锁 | 闭 |
| H-10 064 残余 | 候选树 `character3d_api` 21/21 + lifecycle 7/7 | 闭 |
| H-12/H-13/H-14/H-15 | gate 87；canonical `4753cd65`；基线 PASS；去补槽 | 闭 |
| H-01/H-07 | 真实 OS 输入自动化暂停未解除；单 scale；clip 无独立应用级 oracle；手工配方/checker 已备 | **pending，阻 M1** |
| H-16 导航 | 待 merge/README 更新 | 非产品门 |
