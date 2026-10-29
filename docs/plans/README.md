# ag-examples 计划管理

2026-10-29：按用户裁定，计划在所属代码/内容仓的主检出管理，源码实施仍在独立worktree。

- 活动合同、进度、复审与归档均在本仓docs/plans/；归档目录为docs/plans/archive/。
- 跨仓计划由主责任仓持一份合同，其他仓只留指引，不复制状态机。
- 导入的原编号保留，不重编号、不回收auto-lang已取号；跨仓引用必须带仓名。
- 后续本仓取号以本地.next-id和活动/归档最大号复核，独占分配、创建不覆盖；不再到auto-lang创建本仓新计划。仓间号码可能相同，以“仓名/PLAN-NNN”区分。
- 四阶段沿用new→work→独立review→merge；一Plan每仓一权威实现树，同树顺序复审，worktree禁止链接、清理先guard。
- 计划簿记允许本仓主检出；源码修改/构建/测试在合同指定worktree，禁止把此迁移当作实现授权。
- AG继续固定旧SDK/独立experimental workspace及最新受影响测试政策；完整AG留里程碑，OS抢焦点自动化暂停。
- 原始非Markdown证据保留本地，不以此次文档迁移复制原始日志/截图/target。

## 当前记录

- [880-autographics-gallery-character-and-cameras.md](archive/880-autographics-gallery-character-and-cameras.md)：archived / delivered（未重开）。

## 来源保全

- `docs/plans/archive/880-autographics-gallery-character-and-cameras.md` ← `auto-lang/docs/plans/archive/880-autographics-gallery-character-and-cameras.md`；原字节SHA-256 `5a1f6b5f37c2354fb801550c00eae23159da0192d6ea49c9c045bbbbd598fa8b`。
- `docs/plans/attachments/880/work/gallery-contract.md` ← `auto-lang/docs/plans/attachments/880/work/gallery-contract.md`；原字节SHA-256 `6fa00bc0a4fd5c8c9516c0a95b99c7c49b1e26d2c53c2cd86bd228f645bf3850`。

旧Specs/设计的当前存放位置由各Plan明确跨仓引用；本次没有批量迁移历史知识，也没有建立第二套同名canonical Specs。
