# age-examples 仓库身份

> SD-01，来源 [PLAN-020](../../plans/archived/020-age-examples-repository-rename.md)（2026-12-13 归档）。

| 项 | 当前值 |
|---|---|
| 本地根 | `D:/autostack/age-examples`（旧根 `D:/autostack/ag-examples` 已不存在，不留链接或替身目录） |
| 远端 | `git@github.com:auto-stack/age-examples.git`，`origin` |
| 产品名 | Auto Graphics Engine（AGE）；品牌 AutoGraphics Engine；AG / ag-examples 是可搜索的历史别名 |
| 历史 | 同一 `.git`：全部 Plan 号、交付 SHA、分支与标签原样保留，未重写历史、未重打标签 |
| 协议标识 | `ag-examples.catalog/1`、`ag-examples.engine-lock/1`、`ag-examples.acceptance/1`、`ag-examples.game/1`、`ag-examples.asset-source/1` 等是协议名，不随目录更名 |
| 代码与规范路径 | `autographics.*`、`experimental/autographics-*`、`docs/specs/auto-graphics`、`G01..G12` 入口 ID 不变 |
| Plan 身份 | `plan_id: PLAN-NNN` 不变；旧记录中的 `ag-examples/PLAN-NNN` 与 `age-examples/PLAN-NNN` 指同一份合同 |

## 规则

- 当前导航、设计文档和工具中的路径使用新根 `age-examples`；归档计划、历史收据和已冻结交付里的旧路径原样保留，不回填改写。
- 仓库内工具按自身文件位置解析根（`Path(__file__).resolve().parents[1]`），不得写死目录名。
- 跨仓引用内容仓时使用新根；目标计划已归档的，链接指向 `docs/plans/archived/` 或 `docs/plans/archive/` 下的实际文件。
