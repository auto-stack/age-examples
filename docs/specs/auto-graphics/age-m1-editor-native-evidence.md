# AGE M1 编辑器原生取证路线（ag-examples PLAN-027 SD-02 候选）

Status: candidate（PLAN-027 r2 交付：路线/工具/校准/对照锚/finder 全部就绪；
**20/34 真实 OS 输入阶段尚未执行**——DEBT-002 残余，解除条件见 §5。
消费方：ag-examples AG026（部分收据）与 DEBT-002 后继执行会话。）

## 0. 范围与判据

永久配方 `checks/node_editor_tutorials/native-stages.md`（完整 20/34 阶段矩阵 +
保存族扩展 + 通道规则）＋ checker `tools/verify_age_m1_editor_native.py`
（bundle 判据，`--controls` 23 行：有效束绿 + 11 类变异逐类拒）＋ 输入工具
`checks/node_editor_tutorials/native-input/`（真实 SendInput 驱动、session-1
broker、2D 矩阵执行器）。本档只登记已交付可重建物与已证事实；不把任何
posted/合成通道升级为 native PASS，`auto_pass` 恒 false。

## 1. 已交付可重建物（r2）

| 件 | 身份 | 判据 |
|---|---|---|
| 阶段矩阵/配方 | `native-stages.md` §2/§3 | 原 probe 合同的逐阶段 expected；generated 产品 id 重映射已适配（2D 拾取目标= row 3 circle @(-55,0)；3D= row 1 player @(-1.5,0,0)） |
| checker | `tools/verify_age_m1_editor_native.py` | `--controls` 23 行 PASS（drop/reorder/posted-fake/wrong-value/auto-pass/缺观察人/缺截图/截断/吞failure/probe顶替/错exit hash 全拒）；`--bundle` 判 exit document hash 绑定声明期望 |
| 候选 C 校准 | auto-ui `4ebc51ce` + runner sha256 `69607666…`(91,219,456 B) | pristine exit content hash：2D `f80459c7…`、3D `bbca1812…`；evidence-record 实测 scale 2.0/logical 1200×800/physical 2400×1600 |
| posted 对照锚 | `--viewport2d-check` 于 schema/4 原场景 20/20 PASS | grid-composite 像素锚 line `[101,108,118,255]` vs gap/off `[39,48,56,255]`、60 线；center=(-40,20) 平移锚；**该锚只作 expected 来源，不抵扣 native** |
| session 基建 | `native-input/` 三件 | broker（explorer 转发 session 1）、PrintWindow 遮挡免疫截图、前台守卫、逐动作 trace.jsonl（channel=native-os） |

## 2. 通道事实（finder，owner=auto-ui 评估；归档交付不重开）

- **F-01** 原 probe PostMessageW 常量错位 2（0x204/0x205 实为 RBUTTONDOWN/UP、
  0x207/0x208 实为 MBUTTONUP/DBLCLK）：posted"RMB 平移 2D"实为中键走 2D 导航；
  posted 层按钮语义带此偏移。
- **F-02** 面板 scrollable 对真实滚轮无响应（6 点双向 delta 像素 diff 全负，
  posted 滚轮可滚）：Grid/Snap/Focus/Reset 按钮折叠于面板下方，真实输入不可达。
- **F-03** 真实路由：中键=2D 导航（`navigation_down`, surface==two）、
  右键=3D 导航/旋转（`navigation3d_down`, surface==three）。
- **F-04** 环境：ToDesk 输入钩子静默吞第三方 SendInput/mouse_event 注入
  （SetCursorPos/PrintWindow 不受影响）。

## 3. 执行协议（后续会话照此一次闭单）

1. 本机（无输入钩子宿主）会话：`session_broker.py launch --runner
   <候选C重建runner> --scene <基线字节副本> --bundle <scope>`。
2. `run_matrix_2d.py --bundle <scope>` 执行 2D 序列；3D 执行器按同型接线
   （§3 矩阵已冻结，含跨按钮捕获/Run/Stop/保存族）。
3. `verify_age_m1_editor_native.py --bundle <scope>` 全绿 + 真实证据副本
   全类负控（删阶段/换hash/乱序/错值/伪native/截断/timeout）红→修复绿。
4. 关单：DEBT-002 残余清除 + 本档升 delivered + AG026 最终集成。

## 4. 失效边界

候选 C 任一身份变化（engine commit/runner/SDK 快照）→ §1 校准与对照锚失效，
按 age-m1-acceptance §3 规则重钉；配方矩阵（阶段语义/expected 来源）不受
候选变化影响。F-01/F-02 的修复（auto-ui 侧）若改变输入路由，执行会话须
先重跑 posted 对照锚核 expected 仍成立。

## 5. 残余（DEBT-002 保持 OPEN 的精确范围）

20/34 真实 OS 输入阶段逐阶段执行 + 真实证据副本负控。前置：非远程桌面
会话（F-04 解除）。预计一次会话内完成；工具/坐标/校准/判据全部仓内就绪。
