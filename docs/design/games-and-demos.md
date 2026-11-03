# AG内容仓：能力Demo与完整游戏分区

2026-11-03 v3，用户批准以ag-examples统一管理内容。取代“两款正式游戏各自另建Git仓”的组织约定；独立工程/公共引擎消费/资源许可与原M2、G2/G3验收保持。AG014完整2D游戏已交付；UI034/AG015已交付、UI035仍原owner实施；本轮仅规划AG016/017及引擎039，不建新实施树/源码/素材/探针。

## 目录和计划

| 位置 | 职责 |
|---|---|
| examples/ | 现有G01..G12能力Demo，保目录/锁/验收/22子入口；不批量搬到demos/ |
| games/platformer-2d/ | 完整G2程序/关卡/资源/锁/生成物/独立工具；[AG-014 r2](../plans/archived/014-autographics-complete-2d-platformer.md)已交付（canonical [platformer-2d Spec](../specs/games/platformer-2d.md)、引擎锁 auto-ui-032、离线包工具随工程） |
| games/platformer-3d/ | [AG016](../plans/016-autographics-complete-3d-platformer.md)完整G3预期位置；[游戏设计](g3-game-contract.md)已立，尚未创建工程；T-03等035实际交付 |
| tools/、licenses/ | 有明确版本/来源和调用边界的共享工具与许可，可复用；需要的内容须随单项离线包收齐 |
| docs/plans/、docs/design/ | Demo和游戏共用本仓号源、各自独立合同/设计；下一号按本仓独占重核 |

引擎代码/公共能力/引擎Specs仍在auto-ui。原G2-001已迁为ag-examples/PLAN-014，r2只改身份/组织/路径/闭包，不改九项玩法/预算与任务分母；旧本地ag-platformer-2d保历史/指引，不再接收新计划或实现。本轮不删除仓、移动Git历史或创建远端。

## 独立消费与发行

独立性以工程闭包为验收：每个游戏有源码、场景/生成物、资源manifest/许可/配方、依赖锁、公开启动、验收和完整离线包。共享素材按manifest实体化入包，共享脚本及其依赖也收齐；不能靠../examples、生产者路径、全仓checkout、cache或网络兜底。A→B包在仅自身闭包时仍真Run/编辑保存/冷再生/坏件恢复；小Demo也保持原单项离线义务。

每项目固定实际引擎/SDK/工具身份，不因同仓要求全体同时升级；M2最终统一版本另按原分母核验。游戏不伪装G13或小Demo迁移进度，当前Gallery19/22与两完整游戏交付状态分别记录。无需为同仓重写catalog、引入通用内容管理平台或合并所有验收。

## 当前批次与并行

[UI032](../../../auto-ui/docs/plans/archived/032-autographics-node2d-full-game-composition.md)、AG014完整2D、AG013 Demo已交付。UI034表现与AG015 G10亦已实际交付，035原owner实施3/10。下一批[查询与G3设计](../../../auto-ui/docs/design/autographics/node3d-queries-and-complete-game.md)立UI039＋AG016＋AG017，仅规划：游戏T-01/02可准备，完整接线等035实际delivery/独立证据与相关034hold核验；G05/3d T-01可准备，完整迁移等039实交付，不等游戏。034/015复审收据为同实现会话复核，不能据归档补写独立pass。

每计划每仓一棵权威树，同树不同上下文独立review；共享工具/registry/packager按owner短窗协调，target/报告/材料scope独占，GPU/窗口/音频重型门机器单实例。现有游戏/其他Demo固定版本不自动升级，新游戏/单项包仍须收齐共享依赖而不隐含借用其他目录。

[完整G2设计](g2-game-contract.md) · [三线总路线](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)。本轮不改canonical Specs、不启动任何计划。
