# ag-examples 计划管理

本仓独立编号从001开始；本地下一号见`.next-id`。跨仓身份写作`ag-examples/PLAN-NNN`。

目前尚无本地新序列计划；下一份为001，再后为002、003…。

## 外仓历史

- [旧auto-lang/PLAN-880交付记录](legacy/auto-lang/archive/880-autographics-gallery-character-and-cameras.md)：archived/delivered，保持旧编号，不重开。
- [旧880冻结合同](legacy/auto-lang/attachments/880/work/gallery-contract.md)。

这些是外仓历史输入，不占用本仓001，也不参与本地取号最大值。原迁入位置/来源hash可从本仓提交`b3ade0c51d1349d184e7ed63e46ad971d34079a4`读取。

## 管理规则

- 活动合同/进度/复审与归档在本仓主检出`docs/plans/`；本地归档目录为`archive/`。
- 取号只扫描本仓活动/归档的本地Plan；排除`legacy/`、附件和指引。独占核`.next-id`与本地最大号后创建，不覆盖。
- 跨仓计划由主责任仓持一份合同；引擎主责的auto-ui/PLAN-002同时含G11接线，不在本仓复制第二份状态机。
- 四阶段new/work/独立review/merge沿用；源码实施在唯一worktree，同树顺序复审，禁止链接、清理先guard。
- 本次只有编号/文档归属更正，没有新内容开发或运行测试。
