# AGE M3俯视二维基础组合示例

2026-11-05，设计v1。唯一内容合同[AG023](../plans/023-age-m3-topdown2d-example.md)；引擎归[UI058](../../../auto-ui/docs/plans/058-age-topdown2d-queries-and-sprites.md)。本轮只规划，未创建新示例目录/源码/素材/材料scope或实施树。

拟在examples/m3/topdown-2d独立展示正常Auto Node/use/model/msg/on/Life.Tick：一个Player、两静态障碍、两个同定义Target有自己的局部状态/事件，具名PNG帧资源；四/八向同速、一sweep首次停墙、最近/同距/超距交互、两Target状态2/1与重启恢复。GPU位置/帧与查询在同Tick一致，修改Auto速度后真实运行变化。不要求自动slide或完整种田业务/存档/2DHD/混合UI。

AG023 T-01/02可做源码意图、素材许可、独立操作oracle准备；正式接线T-03等UI058实际交付/独立final/canonical/来源、AG022实际需求/容量输入与M2必需门真实收口，不追tip，不在内容补引擎。UI055/AG022需求研究已交付（[AG022 canonical](../specs/auto-graphics/m3-content-baseline.md)），产品能力仍待证，058必须先证最小链能在原32credits/状态8/128行等包络成立；不能删最低对象、隔帧跳交互或私抬预算换绿。

新M3内容独立metadata/单项冷包，不变M2原Gallery12逻辑项/22入口47变体、两游戏锁和原all验证分母。模式(b)工具链/registry缓存前提明示，B仅本包源/资源/许可/准确引擎SDK闭包，冷建再生启动/改源码/坏件拒绝修复下次Run均验。正常项目资源小量随Git，大资源不纳本例。

并行/全状态见[本批路线](../../../auto-ui/docs/design/autographics/m3-next-wave-execution-order.md)和[全计划状态](../../../auto-ui/docs/design/autographics/plan-status-and-execution-order-2026-11-05.md)。当前内容根ag-examples；020若先真实更名，解析新根并保原仓身份/计划号，不重建项目仓。公共引擎/SDK只读，研究与实现材料scope独占，GPU/窗口单实例，独立final/冻结/guard清理规则保持。
