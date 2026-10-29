# ag-examples 计划管理

本仓独立编号从001开始；本地下一号见`.next-id`。跨仓身份写作`ag-examples/PLAN-NNN`。

本仓首份计划 [001：Gallery G11](archived/001-autographics-gallery-runtime-objects.md) 已 delivered（status archived；9 个逻辑项/16 子入口；硬前置 [auto-ui/002 已归档](../../../auto-ui/docs/plans/archived/002-autographics-trigger-events-and-round-restart.md) delivery `0ee5ad0`；SD-01 已发布 auto-lang docs/specs/auto-graphics/gallery-runtime-objects.md + ledger v133）。当前新增 [002：G09精灵与帧动画](002-autographics-gallery-sprites-and-frame-animation.md)（drafting r1，0/10）：g09/atlas和g09/character两个必需入口，计划完成后10逻辑项/18子入口；仅消费auto-ui/004实际交付（本轮已见e0fce138与归档/Spec收据，T-01仍核输入/冻结门/consumer），不等待005/006。示例/素材/验收细化见[规划合同](attachments/002/planning/g09-content-contract.md)。目前仅规划，未制作素材、修改内容或启动实现。

下一份本地新号为003，取号时重新核`.next-id`及活动/归档最大号；外仓legacy不计。

## 外仓历史

- [旧auto-lang/PLAN-880交付记录](legacy/auto-lang/archive/880-autographics-gallery-character-and-cameras.md)：archived/delivered，保持旧编号，不重开。
- [旧880冻结合同](legacy/auto-lang/attachments/880/work/gallery-contract.md)。

这些是外仓历史输入，不占用本仓001，也不参与本地取号最大值。原迁入位置/来源hash可从本仓提交`b3ade0c51d1349d184e7ed63e46ad971d34079a4`读取。

## 管理规则

- 活动合同/进度/复审与归档在本仓主检出`docs/plans/`；本地归档目录沿001实际约定为`archived/`（取号同时兼扫历史`archive/`）。
- 取号只扫描本仓活动/归档的本地Plan；排除`legacy/`、附件和指引。独占核`.next-id`与本地最大号后创建，不覆盖。
- 引擎与内容分别立合同：auto-ui/002只做引擎，ag-examples/001只做G11。下游固定消费上游实际交付，不复制状态机、不形成循环依赖。
- 四阶段new/work/独立review/merge沿用；源码实施在唯一worktree，同树顺序复审，禁止链接、清理先guard。
- 001已经实际交付；其初始拆分分母见[拆分契约](attachments/001/planning/split-contract.md)。002本轮仅创建计划/素材候选/验收合同，未建树、制作素材或运行实现测试。
