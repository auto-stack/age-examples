# 完整G3三维游戏合同与内容组织

> 2026-11-03状态核验：UI035已交付5903839e/canonical，AG016仍drafting/r1/0-10无树；完整开工依原合同核必要独立来源与hold，不据导航“前置实质解除”修改合同。下文为原立约设计快照；本批UI040/AG018/AG019见[编辑/发行设计](../../../auto-ui/docs/design/autographics/m2-editor-and-release-convergence.md)。

2026-11-03 v1，target-state；唯一执行合同[ag-examples/PLAN-016](../plans/016-autographics-complete-3d-platformer.md)，drafting/r1、0/10，仅规划。根目录`games/platformer-3d/`尚未创建；内容与Demo共仓分区，游戏不计Gallery22入口，不新建Git仓。

## 1. 目标和来源

完整G3是可操作的三维平台探索收集游戏，作者写普通Auto Node/use/model/msg/on、Life.Start/Tick、具名资源和事件。原G3-01..08/关卡/输入/声画分母沿auto-lang [样本矩阵](../../../auto-lang/docs/design/autographics/m2-game-sample-matrix.md)和[原M2要求](../../../auto-lang/docs/design/autographics/m2-editor-and-public-game-prototypes.md)，详数在Plan §5.2/5.3。模型GLB/纹理/四clip和固定Kenney许可不换源；真实Auto持业务，Rust只承担公共引擎/验收oracle，不实现计分/胜败/运动脚本。

AG014完整2D游戏c141df8已交付；本期不重新做2D、不升级其032锁。UI034已交付93eaa907，UI035声音/HUD/完整3D公共组合仍3/10在途；035的永久最小夹具不是正式游戏。本期T-01/02独立准备原玩法/素材许可/模块草图/oracle/预算/包；T-03完整接线等035实际delivery/独立上下文final/canonical/工具和相关034证据/hold核验，绝不读开发tip。034/015历史同会话复核不改写为独立pass，035 owner合同/WIP不接管。

## 2. 一个程序与组件局部性

根＋Player＋3个同定义Coin＋Hazard＋Goal＋Boundary共8个状态Node。组件内聚局部model/事件和呈现，use拆文件；根显式维护总计和终局，Coin本地记身份/一次收集和销毁，重开重建所有局部状态及新Run代次。原固定三平台/三个币/危险/边界/终点与60Hz/speed4/gravity20/jump8保持。相机相对四向和归一、接地单跳、地墙顶支撑、早到终点不赢、收齐胜利、危险/掉落失败、终局fresh Enter、orbit/zoom夹界同一程序真实成立。

静态平台/资源/模板不为配额伪造状态；具名模型/clip/cue/font/对象引用由编译器解析成ID。角色idle/walk/jump、yaw、三种cue、n/3及结果HUD由普通Auto逻辑选择，不把032旧保留字段推广成3D语言。最终准确语法/服务收口按035实交付，不假定提案端口已存在。

## 3. 固定资源和预算

Kenney固定3fa8a04b…，character7112f6a0…/87624B、platform13352B、coin22124B、flag13276B、colormap10108B、soundbank b0b740dc…/90060B、Lilita字体26828B和OFL4391B按Plan逐件锁。bank44100Hz/2ch/22504frames，jump[0,7403)、coin[7403,20046)、land[20046,22504)；早期035行文名字次序由其§5.6订正，不能据错误顺序把coin/land互换。7运行资源身份263372B只是输入算术，不代表实际CPU/GPU/decoded/ZIP字节。

原32credits/世界callback，物理lifecycle写32，8状态/8slot/8pair、128总行/120base、mesh512、raw8身份/32MiB/单件8MiB、CPU/GPU各64MiB、动画/源VM/time、四声请求/8voice/8cue、四HUD槽每槽32ASCII/总128、字体atlas域全部保留。真实最高运动/跳落/收集/危险goal竞争/新局和初始化实测；不可达容量峰值单独夹具，不改关卡凑预算。用户源256/managed96/combined352KiB与原时间口径不变，无每组件额外预算。实际原资源目标≤1MiB、内容增加目标≤2MiB及压缩前后真实数按Plan核，不能删表现凑目标。

## 4. 可操作、可修改、可搬迁

`src/`持作者程序/资源配方/level manifest，`generated/`持锁定工具产物，项目内锁绑定035实际引擎/SDK681/语言/双锁/toolchain/generator/runner身份；验证工具与独立oracle在项目内组织，公开启动/操作说明随包。缺引擎能力回auto-ui原owner，不在内容仓加专用Host命令。

本游戏必须实证公开Run/修改Auto有可见变化、保存关开/SaveAs、真实GPU/PCM/native/HUD/20轮fresh与资源owner释放、错Run/坏件可恢复。A→B离线包收齐源码/生成物/闭包URI资源/许可证/配方/工具依赖/固定引擎运行或构建闭包，B无生产者树/target/cache/网络/其它Demo仍能冷再生和游玩胜败重开；故障拒绝→精确恢复→同入口真Run闭环。旧AG014保存复用收据不豁免新游戏组合。设备/OS缺证具名列出，不用注入输入或离线PCM绿冒充物理操作/听见。

## 5. 三线边界与收尾

引擎[UI039](../../../auto-ui/docs/plans/archived/039-autographics-node3d-queries-and-mixed-markers.md)和Demo [AG017](../plans/017-autographics-gallery-node3d-queries.md)与本游戏独立，039不等035、游戏不等039或AG017；内容工具交叠按owner短窗，真实GPU/窗口/音频门同机单实例。唯一树`D:/autostack/.wt/ag-016/ag-examples`仅在用户启动后创建，独立上下文review同树顺序进行，merge冻结与清理规则沿Plan。

游戏交付不等M2完成；未来须统一两游戏/Gallery实际引擎SDK、原编辑/资源发行/独立消费和M2-01..09里程碑，G04两维仍独立后继。本轮不创建实现目录/新canonical Specs、不动已有锁/素材/源码、不实施其它Plan。
