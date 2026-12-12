# AGE内容设计索引

## AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线（2026-12-12，当前）

| 设计 | 范围 |
|---|---|
| [AGE 后 M2 2D 能力增强与《风栖桃源》旗舰路线图](../../../auto-ui/docs/design/autographics/age-2d-enhancement-roadmap.md) | 2026-12-12 target-state r1：四波 2D 引擎/工具与旗舰演进（`TileSetV2`/`AutoTile`/`AutoBump`/等距/2.5D 跳跃/`rapier2d`/光影/背包/`age-2d-studio`），首批立项 `PLAN-196` / `PLAN-054` |
| [《风栖桃源》（WindRest Haven）](games/windrest-haven.md) | 2D 旗舰作品（`games/windrest-haven/`），演进目标为国风《星露谷物语》级完整 2D 游戏 |

## AGE M2三路线当前入口（2026-11-17，仅规划）

| 设计 | 范围 |
|---|---|
| [统一strategy](../../../auto-lang/docs/design/strategy/age-m2-three-route-strategy.md) | R1生产UI替代、R2首批后2D/3D增强、R3新版AutoForge；A/B和三波有向交接 |
| [共同架构](../../../auto-lang/docs/design/autographics/age-m2-three-route-architecture.md) | 单一Schema/Node、typed资源/事件/FFI、阶段来源与真实验收边界 |
| [引擎详细合同](../../../auto-ui/docs/design/autographics/age-m2-engine-extension-contract.md) | UI099–102四有界AV合同；AC/A2R由981/1068既有owner承接，AG031增量required |
| [AutoForge产品架构](../../../auto-forge/docs/design/architecture.md) | 工程/源码往返/隔离预览/恢复/Agent不可信提案；新仓独立产品 |
| [AutoForge首批执行路线](../../../auto-forge/docs/strategy/roadmap.md) | 001→002→003先AV整包，004先AC阶段再A2R，不反卡985/A或AG031 |

UI080已归档10/10，保有限单方向光/硬阴影的实际已交范围；旧M3/M4文件名和下方日期状态为历史映射，当前调度以上述入口及Plan实际正式来源为准。

| 设计 | 状态 |
|---|---|
| [M3俯视二维组合小例](m3-topdown2d-example.md) | AG023草案；准备可先，正式接线等UI058/AG022实际交付与M2收口，原分母保持 |
| [AGE全计划状态及顺序](../../../auto-ui/docs/design/autographics/plan-status-and-execution-order-2026-11-05.md) | 逐项真实来源/未完成合同/并行与前置 |
| [M3内容首轮输入](m3-content-baseline.md) | AG022需求研究已交付：种田切片提案/素材pending与621项r187差距；已消费UI055真实边界，见[canonical](../specs/auto-graphics/m3-content-baseline.md) |
| [M3二维/2DHD与复杂三维增强](../../../auto-ui/docs/design/autographics/m3-2d-3d-capability-roadmap.md) | 首轮UI055/AG022研究已交付，固定国风切片提案/three.js目录差距；未交付游戏/图形能力 |
| [M4与现有AutoUI融合](../../../auto-ui/docs/design/autographics/m4-autoui-integration-roadmap.md) | 原M3融合顺延；ACE Schema与旧编译器替换前置保持，001起UI Demo在auto-ui推进，仅方向 |
| [新语法UI/2D/3D综合应用](mixed-ui-2d-3d-application.md) | AG021/r2/2-10（原owner准备记录），正式接线依UI054实交付/独立核验，保原分母/M2-10；本轮仅修订设计 |
| [AGE名称与内容仓更名](age-examples-rename.md) | 020 r2/0-10，默认019＋021及扩展M2必需门收口后；保历史身份，暂不实施 |
| [Demo与完整游戏同仓](games-and-demos.md) | 2026-11-03 v4；examples/与games/分区，统一计划号、独立工程/离线闭包 |
| [完整2D游戏](g2-game-contract.md) | AG014已交付c141df8、固定032；实际边界见canonical和归档收据，完整3D AG016已交付55c39a2 |
| [G10纹理/动画新作者迁移](../../../auto-ui/docs/design/autographics/node3d-presentation-audio-and-g10-migration.md) | 原批次快照；034/AG015已交付，当前22/22，复审来源限制与持名hold按收据核；035/039已交付 |
| [完整G3三维游戏](g3-game-contract.md) | AG016已交付55c39a2/独立final/canonical/归档清理；固定035，原八项/关卡/预算保持 |
| [三维查询与上一批三线](../../../auto-ui/docs/design/autographics/node3d-queries-and-complete-game.md) | 历史批次；UI039/AG016/AG017均已交付，原2d锁与具名边界不动 |
| [M2编辑教程与发行收口](../../../auto-ui/docs/design/autographics/m2-editor-and-release-convergence.md) | UI040/AG018已交付；AG019旧合同候选已交付，原OS分层/预算分母保持 |
| [同版独立发行合同](m2-unified-release-contract.md) | AG019已交付3daf2eb，原候选/分母/holds保持；新UI混用由AG021补，不重开019 |
| [资源对象组件与Node诊断](../../../auto-ui/docs/design/autographics/node-resource-components-and-source-diagnostics.md) | UI043/044均已交付，旧消费锁不自动升级，不成为本仓当前M2前置 |

## 两游戏可玩二进制发行（2026-11-08，状态更新）

[共同设计](../../../auto-ui/docs/design/autographics/games-windows-player-and-release.md)：UI072已交付5fd25be8（archived10/10）；AG028已交付归档（r1，交付48b0d00c，11/11）：Windows x64的2D/3D完整exe＋资源ZIP、许可/校验/中文操作说明与QA/试玩门已交，最终两ZIP按REL-DELIVERY-001 hold待用户取得。原014/016玩法不重做，旧inspect/源码ZIP不冒预编译发行。本次只更新状态，未接管在途实施。
