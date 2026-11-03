# G2完整2D游戏设计

2026-11-02 v2。以[原G2样本矩阵](../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)与[M2-01..09](../../../auto-lang/docs/design/autographics/m2-editor-and-public-game-prototypes.md)为验收分母，执行合同见[AG-014](../plans/archived/014-autographics-complete-2d-platformer.md)。路线权威见[三线设计](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)。正式游戏已交付c141df8、位于本仓games/platformer-2d；现有examples/能力Demo保持原布局。下文保设计目标和分阶段组织历史，实际能力/验收及保存关开/SaveAs具名复用边界以[canonical](../specs/games/platformer-2d.md)和归档收据为准，不把它当未实施计划。组织边界见[Demo与完整游戏同仓设计](games-and-demos.md)。

## 玩法与组织

dt=1/60，x向右/y向上；关卡x[0,30]/y[-4,12]，玩家出生(2,1)、半尺寸(.4,.5)。地面三段x[0,8]/[10,18]/[20,30]、y[-1,0]，上层平台x[12,15]/y[1,1.25]；两侧x=0/30墙、y=10顶，y=-3越界失败。敌人在x11..17/y.5以1单位/s巡逻、接触失败；三币(4,1)/(13,2.25)/(24,1)，终点(28,1)/半径.5。玩家speed4/gravity20/jump8/clearance.002；相机12×8跟随夹界。准确几何厚度/触发形状和原轨迹从原样本与UI011逐值冻结，不借素材外观改变碰撞。

Playing/Won/Failed；地跳、无二段跳，三个不同Coin首次收集真销毁，未齐触终点不胜；终局冻结，fresh Enter接受新Run，重生并清空计数，held不连开、旧Run句柄/声音不泄漏。玩家idle/run/jump/fall与最后非零朝向，敌人持续巡逻且视觉可辨；jump/coin一次音效，HUD n/3和胜败。不增加强制胜败音效挤占四请求域。

普通use组织root、Player、Enemy、三同定义Coin、Goal、Boundary（8个有状态Node），各局部model/msg/on与Life.Start/Tick；资源和纯平台模板独立复用。根显式协调时序，资源用具名引用；下层生成ID不进入作者业务。声明树不约束运行存储。本计划不扩大Life.Frame/多呈现/ECS/ACE范围。

## 三线和接口门

AG-014 T-01..04可独立准备玩法、资源、纯Auto函数/状态机与声明草稿，不要求UI032先落主；不能把未交付签名当现成能力。UI032 T-02形成文档化接口后可据其冻结revision对齐草稿，仍不读开发tip；完整生成、运行及正式依赖锁从T-05开始，必须核UI032真实交付/独立review/冻结/Spec/工具/SDK681。游戏不依赖AG013。

UI032负责公共精灵＋对象＋触发＋声音/HUD组合及必要有限操作，游戏只消费；不足带具体反例回规划，不写游戏专用Rust或内容侧编译器。32 credits是公共服务单位、32 lifecycle是物理写、8状态Node/8对象slot/8pair各自计数，不能互换。每Tick运动/巡逻/必要事件/音画真实发生，不用停走/停敌人/漏第三币/延迟事件或改地图凑预算。

## 资源、编辑与发行

T-03形成可辨识玩家/敌人帧、币/目标和原声音/HUD资源。固定Kenney候选版本3fa8a04b1c01ab23db43123d4ce814a34c3fc7f0及其已核许可/配方可复用；缺历史源先恢复并核对，不用当前上游替换。可独立原创派生但记录作者/许可/配方/输入输出哈希，不能靠新素材更改玩法。资源随项目闭合，小资源随Git，运行身份≤8/原始≤32MiB、单件≤8MiB、CPU/GPU各≤64MiB；内容默认≤1MiB、引擎实测外游戏内容包增量≤2MiB是原规划目标，若超标说明并回规划，不能删必要表现。

公开项目启动、编辑/保存/SaveAs/关开新Run、改Auto玩法有真实差异、A→B完整离线ZIP、空缓存/仅闭包冷再生/缺失损坏拒绝→恢复→同入口再Run全部必需。编辑器Document与作者源码是不同层；保存编辑Document后重开应保持，显式再生覆盖行为另说明，不承诺自动反写Auto或双向同步。

最终同一个正式程序完整通过G2-01..09，真实可玩→失败重开和获胜重开，必要像素/帧/PCM/HUD/owner与来源齐；引擎最小夹具、Gallery、截图或预录轨迹不能替代。游戏完成不等整个M2完成；最终两游戏/Gallery仍须同一实际引擎/SDK版本及原全部分母。2D稳定闭环后再交付3D完整游戏，其表现/音画能力已在三线设计中分片规划。

## 同仓独立工程

examples/保留小Demo，games/platformer-2d/为完整2D游戏，未来games/platformer-3d/另约；共用docs/plans/本地编号。各游戏源码、关卡、依赖锁、资源manifest/许可、生成物、启动/验收/打包入口按工程闭合，离线包包含明确共享依赖。移除其余Demo及生产者checkout后仍能独立运行，不隐含读取相邻文件；同Git仓不要求同一时刻升级所有消费锁。完整游戏不计入Gallery十二项/22入口迁移分母。

AG014与AG013各一权威worktree/分支和材料scope，公共目录/launcher/packager/helper写面按owner短窗；先约定公共接口并固定实际来源，不共享开发tip、输出或GPU窗口。原G2-001退为指引，不能在旧仓另行开工。所有玩法/预算/验收与UI032实际交付门保持。

2026-11-03后继：034/035补公共3D表现和音画，AG015只迁G10两个Demo入口；本G2仍固定032，不自动升级或扩大其验收。正式G3游戏另立，不预占编号。
