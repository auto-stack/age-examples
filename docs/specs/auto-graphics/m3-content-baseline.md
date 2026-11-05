# M3内容准备基线

2026-11-05 / SD-01 / PLAN-022 r1。交付需求研究，不新增游戏、引擎能力或API兼容承诺。

## 当前知识

国风第一切片方向为俯视移动/交互/种植/生长/收获。地图8×8、两田、种子2、运行时间30s一阶段、纯2D画面和≤16 scene行/≤4 model实例均为提案，留给后继合同确认与实测；2DHD为升级选项。详见[第一切片](../../design/games/farming-first-slice.md)的状态、事件、普通Auto草图、正反例与素材候选表。草图不是可编译源码。原创小图尚未生成/授权，hash pending；无外部素材发行资格认领。

three.js固定r187 annotated tag456a78fd22f4ce11d929fd62c8579b83be06008a / commit7e89746a687bb88271253698fa108b1dd59825d0；files.json 18318 bytes，SHA256 5e518c4631e06ba21da8d491833e3c0b5e027959d194d32db1bb57e4269beb8b。14分类、621出现/621唯一，无重复；[完整逐项映射](../../design/threejs-r187-coverage.md)保留全部条目、源码hash、机制/资源与平台/证据/owner。完整同语义已覆盖数为0，不将邻近能力当全覆盖。MIT源码许可不覆盖全部外部资产，未获取资源均保持许可pending。

## 真实依赖和支持边界

消费auto-ui UI055交付255350a27b989ea5ff1f3fa17e7d0d98b3729fd9，[canonical](../../../../auto-ui/docs/specs/auto-graphics/topdown2d-feasibility.md) SHA256 c185f8f2df252951bb57332c6f8803aa687c02a6acf51e6faa967359d0cbaac8；研究源220115df62040f113bc689f0500af80fc11569a3、作者编译器a0750086c57c809a586884ac8b0519e8c162979b，旧SDK7b987ca8b12f2eec3c076a1bfbf3ff4663aa8467/681文件。归档[UI055](../../../../auto-ui/docs/plans/archived/055-age-m3-topdown2d-feasibility-and-capacity.md)可重建研究语义。

通用对象无地面5行原型bounded-go（27 credits）；完整铺地8×8/69行和12×8/101行t=0不移动，角色移动+查询35>32 fault10，均no-go。16×16/261行超过128行而拒绝，model实例根+7可接受/根+8拒绝。旧SDK数组256→0、257→1及bool show ABI缺口不得隐去。UI055未证sprite组合、外部资产、存档、OS键盘或2DHD；CPU Tick与暂停帧提交不是GPU FPS。

## 最小后继与分工

首批仅两个机制族：二维可遍历地图/query/sprite组合；三维基础网格与单方向光/阴影小集合。二维优先关闭地面渲染/碰撞层分离、上下输入/同tick交互/原额成本账及数组安全；保留满铺反例、无地面正控和近/错目标。三维以原创平面/立方体、光/遮挡变化及关灯像素/深度对照验证，不依赖未授权HDR/模型。auto-ui负责公共能力/端口/预算与释放，ag-examples负责内容闭包/许可/独立操作oracle；平台owner须后继确认。光影/API/预算无本轮产品交付，不预取号或创建正式实施合同。

M2两游戏/12逻辑项22入口47变体及其既有验收不变；M3正式产品依阶段前置，M4正式AutoUI/ACE融合不混入。canonical记录本研究结论和提案身份，不能作为已交付游戏/完整three.js支持声明。
