```markdown
# 完成计划 PLAN-027（AGE M1 真实OS编辑20/34阶段债务收口）

## Context

PLAN-027（`docs/plans/027-age-m1-editor-native-stage-debt-closure.md`，status: drafting，r1，0/10）只关闭 DEBT-002：在实际 G04 2D/3D 教程项目上，为原 20/34 编辑阶段补真实 OS 输入的逐阶段轨迹与独立预期。前置 **UI071 已交付归档**（编辑器宿主 `--evidence-record` 只读记录接口，schema `autographics.m1-native-evidence/1`），DEBT-002 在 `docs/plans/debts.md` 保持 OPEN。

用户授权（本次记录进 §4/首条 goal 收据，后续阶段继承）：
1. **T04 本机自动化输入窗口**：授权在限定测试窗口内由执行方用真实 OS 输入通道（OS 级输入→真实 winit→Host→Auto→画面/编辑状态）驱动 G04 项目逐阶段执行并经 `--evidence-record` 留证；窗口/动作范围先写入计划再执行，执行期间用户不占用键鼠。
2. **先提交主检出遗留簿记**再开工。

## 执行链（auto-plan-goal 编排：work → review → (repair)* → merge → done）

### 第 0 步：开工前状态固化
- 在 master 提交遗留簿记：`docs/plans/026-*.md`、`docs/plans/027-*.md`、`docs/plans/debts.md`（DEBT-002 后继指针）、`README.md`、`docs/design/README.md`、`docs/plans/.next-id`，提交信息 `docs(plan-026/027): planning contracts, debt pointer and navigation bookkeeping`。
- 重读 PLAN-027 frontmatter/§9/§10，确认无 relay 冲突；主检出无代码 WIP。

### 第 1 步：work 阶段（auto-plan-work，T01..T07）
- 建唯一树 `D:/autostack/.wt/ag-027/ag-examples`，分支 `codex/plan-027-dev`；材料唯一 `D:/autostack/plan-artifacts/plan-027/ag-examples/`（登记 repo/owner/用途/路径）。
- **T01**：从原 probe 源（`src/bin/authoring_probe/viewport{2d,3d}.rs`、`tests/node_editor_projects.rs` 原阶段表）展开守恒的完整 20/34 phase 操作矩阵（不拿表行数代阶段数），逐项冻结真实项目/初态/输入/独立 expected/证据通道/失败判据。
- **T02**：新增 `tools/verify_age_m1_editor_native.py` checker + 永久配方 `checks/node_editor_tutorials/native-stages.md`，字段与 UI071 已交付 schema 对齐（engine 侧 `m1_evidence` validator：`auto_pass` 恒 false、缺结论/身份保持 pending、failure→fail）；合成样本只测 checker 灵敏度，不记真实 PASS。
- **T03**：冻结共用候选 C（engine commit/lang/SDK/generator/runner/window/项目 hash/平台），SaveAs 两项目自有副本，登记自动化窗口与授权边界（引用本次授权）。
- **T04**：在限定窗口内对实际 G04 2D/3D 项目逐 20/34 阶段执行真实 OS 输入（焦点获取、滚轮、text-focus 隔离、跨按钮捕获、拖动/取消、保存关开/SaveAs/搬迁重开），全程 `--evidence-record` 留证，保首红。
- **T05**：对真实证据副本做全类负控（删阶段/换 hash/乱序/错前后值/取消未恢复/保存未持久/posted 伪装 native/截断/timeout 被吞）逐类红、精确修复回绿。
- **T06/T07**：结构化关闭收据交 AG026 消费；提出 SD-01（`age-m1-obligations.md` H-01/DEBT-002 状态）与 SD-02（新增 `docs/specs/auto-graphics/age-m1-editor-native-evidence.md`）Spec 增量候选；无未闭项才交审。
- 阶段收据与 goal 收据逐轮追加 §9（append-only）。

### 第 2 步：review 阶段（auto-plan-review）
同树独立 final（`review_scope: final`），逐 AC/SD/阶段/负控/健康检查，绑定 r1 与实际 SHA；finding 回 work 有界修复（≤3 轮）。

### 第 3 步：merge 阶段（auto-plan-merge）
- 落主：SD-01/SD-02 canonical、DEBT-002 实际更新（ debts.md，保持历史 waiver 原文不动）、Plan 归档 `docs/plans/archived/`、导航更新。
- 清理：全部输出根逐命令对账后删除本计划 scope；`C:/Program Files/Git/bin/bash.exe D:/autostack/wt-guard.sh` fresh clean 后删树/删分支/删组目录；landing checks 记录。

## 关键文件
- 计划合同：`docs/plans/027-age-m1-editor-native-stage-debt-closure.md`（主检出簿记面）
- 新增 checker：`tools/verify_age_m1_editor_native.py`；新增配方：`checks/node_editor_tutorials/native-stages.md`（均在 027 worktree）
- Spec 增量：`docs/specs/auto-graphics/age-m1-obligations.md`（modify）、`docs/specs/auto-graphics/age-m1-editor-native-evidence.md`（add）
- 债务更新：`docs/plans/debts.md` DEBT-002（merge 阶段落主时）
- 记录接口参考（只读）：auto-ui `docs/specs/auto-graphics/m1-native-evidence-support.md`、`src/m1_evidence.rs`

## 验证
- 每任务按 §6 命令在专属树运行（checker `--controls`、真实窗口显式 `--report`/`--evidence-record` 输出路径）；V-01..V-05 对照 AC-01..04。
- 负控全类红→修复回绿；默认 sample/只 posted/只事件计数不通过。
- 独立 final pass 绑定 r1+SHA 后才 merge；merge 后核对：delivery commit 在 master、canonical 存在、归档完成、树/分支/scope 清理干净、主检出干净。

## 停止条件（沿技能合同）
- repair ≤3 轮；连续两轮 final 红需先诊断再修；无进展两轮即停。
- 引擎公共缺陷回 auto-ui 活动合同，本计划不跨仓修、不改业务绕过——此时报 blocker。
- 若自动化窗口中发现无法前台留证的阶段，该阶段保具名等待，不降级 posted。
```