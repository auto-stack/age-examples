# AGE内容仓：能力Demo与完整游戏分区

> **2026-11-05 当前收口与下批规划**：019原候选已交付/holds保持；048/049有限混合已交付但组件区域/条件挂卸与独立证据尚缺，本轮规划UI054→AG021 r2补公共接线及M2-01..10必需门，原G-M/玩法分母不减。020仅M2收口后维护更名；[AG022国风切片/three.js盘点](m3-content-baseline.md)已消费UI055交付M3需求研究输入，不变M2前置，游戏/图形能力另行实施。


2026-11-04 v5。Auto Graphics Engine（AGE）内容仍在ag-examples，examples/与games/统一管理，独立工程/公共消费/资源许可及原M2、G2/G3验收保持。AG014/016两游戏、AG017/018剩余Demo迁移均已交付，Gallery22/22；AG019原合同候选已交付3daf2eb。

> **目录更名后置**：[命名决议](../../../auto-ui/docs/design/autographics/age-naming-and-content-repository.md)采用AGE；[020](../plans/archived/020-age-examples-repository-rename.md)仅规划同一仓ag-examples→age-examples，默认M2/019实际交付后维护窗口，历史计划号和交付身份保持；本轮不移动目录。

## 目录和计划

| 位置 | 职责 |
|---|---|
| showcases/ui-2d-3d/（拟新增） | AG021综合UI/2D/3D应用，单独工程/包/M2-10，不计Gallery22入口；本轮尚未创建 |
| examples/ | 现有G01..G12能力Demo，保目录/锁/验收/22子入口；不批量搬到demos/ |
| games/platformer-2d/ | 完整G2程序/关卡/资源/锁/生成物/独立工具；[AG-014 r2](../plans/archived/014-autographics-complete-2d-platformer.md)已交付（canonical [platformer-2d Spec](../specs/games/platformer-2d.md)、引擎锁 auto-ui-032、离线包工具随工程） |
| games/platformer-3d/ | [AG016](../plans/archived/016-autographics-complete-3d-platformer.md)已交付55c39a2；canonical [platformer-3d Spec](../specs/games/platformer-3d.md)，固定035、独立启动/离线闭包 |
| tools/、licenses/ | 有明确版本/来源和调用边界的共享工具与许可，可复用；需要的内容须随单项离线包收齐 |
| docs/plans/、docs/design/ | Demo和游戏共用本仓号源、各自独立合同/设计；下一号按本仓独占重核 |

引擎代码/公共能力/引擎Specs仍在auto-ui。原G2-001已迁为ag-examples/PLAN-014，r2只改身份/组织/路径/闭包，不改九项玩法/预算与任务分母；旧本地ag-platformer-2d保历史/指引，不再接收新计划或实现。本轮不删除仓、移动Git历史或创建远端。

## 独立消费与发行

独立性以工程闭包为验收：每个游戏有源码、场景/生成物、资源manifest/许可/配方、依赖锁、公开启动、验收和完整离线包。共享素材按manifest实体化入包，共享脚本及其依赖也收齐；不能靠../examples、生产者路径、全仓checkout、cache或网络兜底。A→B包在仅自身闭包时仍真Run/编辑保存/冷再生/坏件恢复；小Demo也保持原单项离线义务。

每项目固定实际引擎/SDK/工具身份，不因同仓要求全体同时升级；M2最终统一版本另按原分母核验。游戏不伪装G13或小Demo迁移进度，当前Gallery22/22与两完整游戏交付状态分别记录。无需为同仓重写catalog、引入通用内容管理平台或合并所有验收。

## 当前批次与并行

AG014/016两完整游戏与UI040/AG017/018均已有实交付。当前[收口设计](../../../auto-ui/docs/design/autographics/m2-closure-and-m3-first-wave.md)由UI054→AG021 r2补混合公共能力与最终同版/M2联验，019旧收据保留；必需独立证据、OS分层与旧runner具名边界仍按原合同核，不自动把源码迁完或上游归档当M2 pass。

每计划每仓一棵权威树，同树不同上下文独立review；共享工具/registry/packager按owner短窗协调，target/报告/材料scope独占，GPU/窗口/音频重型门机器单实例。现有游戏/其他Demo固定版本不自动升级，新游戏/单项包仍须收齐共享依赖而不隐含借用其他目录。

[完整G2设计](g2-game-contract.md) · [三线总路线](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)。本轮不改canonical Specs、不启动任何计划。

[同版发行合同](m2-unified-release-contract.md)由AG019持有；当前22/22，AG017+1/AG018+2已落主，净增0，游戏不占分母。


## 后续M3／M4与内容归属

2026-11-04用户将[M3改为2D/2DHD与复杂3D增强](../../../auto-ui/docs/design/autographics/m3-2d-3d-capability-roadmap.md)，开始俯视角国风种田承载游戏可玩切片、按固定three.js目录逐项扩展能力示例。公共引擎/自身Specs归auto-ui，游戏/示例内容仍归本内容仓：games/、examples/、showcases/按用途独立闭包、固定消费真实交付，不追tip、不新建权威仓。新项目名、素材、规则和示例分母在后续合同冻结；本轮不预建源码/资源/项目目录。

原AutoUI/ACE正式融合顺延[M4](../../../auto-ui/docs/design/autographics/m4-autoui-integration-roadmap.md)，等Schema所需能力成熟与旧编译器替换实际启动后统一接入；examples/ui/001起UI Demo兼容在auto-ui推进。M2现有AG021/020合同、Gallery12项22入口47变体/两游戏分母不变；020按既定M2收口后维护窗口规划，不因M4等待再顺延M4，也不成为M3能力前置。

本轮只登记里程碑方向，不取号/建树/实施/迁目录；原M3融合路径留历史定位，未来目录真的更名age-examples后再同步当前责任路径，不重编号或重签历史交付。
