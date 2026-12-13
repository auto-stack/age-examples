# AGE内容仓：ag-examples → age-examples迁移设计

> **2026-12-13 状态**：物理目录已更名为 `D:/autostack/age-examples`，远端为 `auto-stack/age-examples`；更名在本计划之外由用户直接完成，未走本文的演练/维护窗口流程。当前引用补丁、身份页与遗留问题见 [PLAN-020 归档](../plans/archived/020-age-examples-repository-rename.md) 与 [仓库身份](../specs/repository/age-examples-identity.md)。下文为 2026-11-04 的原设计。

> **2026-11-04 当前M2补齐**：019已交付3daf2eb并归档清理，保原fc82061c候选/旧分母/holds，不称M2完成。用户新增M2-10：[基础UI/2D/3D同应用](mixed-ui-2d-3d-application.md)，按UI048→049→AG021仅规划；020已修订r2，默认019＋021及扩展M2必需门收口后维护窗口。以下早先状态由本条取代，019归档/canonical不改。

2026-11-04，设计v1；[正式命名决议](../../../auto-ui/docs/design/autographics/age-naming-and-content-repository.md)定义Auto Graphics Engine（AGE）/品牌AutoGraphics Engine；唯一执行合同[本仓020](../plans/archived/020-age-examples-repository-rename.md)，drafting/r2/0-10。本轮只规划，实际目录仍为`D:/autostack/ag-examples`。

| 保持项 | 规则 |
|---|---|
| 责任仓/内容 | 同一内容Git仓更名到`D:/autostack/age-examples`；examples/与games/分区保持，引擎仍在auto-ui |
| 历史计划 | 001起的本地号、plan_id、revision、交付SHA、标签和归档身份不变；`.next-id`连续，不从001重开 |
| 引用 | `ag-examples/PLAN-NNN`/AG-NNN保留历史别名；新当前责任路径可用`age-examples/PLAN-NNN`，仍是一份合同 |
| 协议与锁 | `ag-examples.*`/`autographics.*`schema、API、资源ID、实验目录和旧SDK/runner/source锁保持；产品命名不等于协议升级 |
| 历史路径 | 原合同/旧收据原路径保留为来源；更新当前有效入口，不批量重写档案、不保证旧绝对链接继续有效 |

默认切换窗口是**019＋021实际交付且扩展M2必需门收口后的维护窗口**，不是M2新增验收门。历史M1交付不自动触发现在更名；若后续明确选中间窗口再修合同。019与021→020顺序不形成循环依赖，020的候选/演练/真实切换分别设门。

未来开工先清点当前路径、Git对象/refs、用户工作、所有worktree/任务/占用、外部工具与应用项目。当前无remote，未来重新核查并保持配置；不自动更名/发布远端。Codex已有项目仍登记旧根，需先证公开支持的路径更新和恢复方式，不私改数据库、不自动删项目/聊天重建身份。

隔离临时副本按020演练新basename、读端消费、配置更新及“引用已合/根未动”和“根已动/配置未就绪”两种回退。work阶段只在唯一实施树修改当前有效引用并独立复审；merge短窗先落冻结补丁，guard清已合自有内容树，核只余主检出/无其它活动owner，再从中立cwd原生更名。禁止链接、覆盖已有目标、搬/删别人的树、复制后重新初始化或顺带抬原预算。

新根实测Git历史/关键内容身份、全部当前入口/两游戏索引、受影响冷再生/Run/单项打包/A→B/坏件恢复；保原分类、源码执行和oracle。瞬时移动前后同一仓HEAD/refs/用户文件相同；本计划正常新提交和自有合并分支清理显式记账。失败只回退本计划修改/目录/配置，不reset或clean用户工作。

临时材料未来仅在`D:/autostack/plan-artifacts/plan-020/ag-examples/`，途中不另开age-examples第二scope，跨仓材料按子目录分开；本轮不建scope。新根是永久用户仓，绝不能当缓存清理。归档仍是原PLAN-020，沉淀命名/别名/新根运行与恢复规程；当前Specs和历史合同不提前宣称迁移已完成。
