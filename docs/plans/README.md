# AGE内容仓计划管理（当前目录age-examples）

## AGE 后 M2 3D 增强：Three.js 能力复刻（2026-12-10）

依据 [AGE 后 M2 3D 架构设计](../../../auto-ui/docs/design/autographics/age-3d-threejs-wgpu-architecture.md) 与 [AGE 后 M2 3D 能力增强路线图](../../../auto-ui/docs/design/autographics/age-3d-enhancement-roadmap.md)，按轨道 A（`examples/threejs/` r187 官方复刻）与轨道 B（`showcases/ai-3d-games/` 社区 AI 3D 游戏复刻）逐波验证：

| 本仓 Plan | 范围与前置 | 状态 |
|---|---|---|
| [PLAN-033](archived/033-age-w1-1-threejs-geometry-and-instancing-examples.md) | W1-1 首批 4 个 r187 几何与实例化示例复刻（固定消费 [auto-ui/PLAN-163](../../../auto-ui/docs/plans/archive/163-age-w1-1-procedural-geometry-instancing-and-math3d.md) 正式交付） | archived r2, 10/10（`93fc980`；`threejs-w1-1-geometry-instancing.md`；AV `7/7 <= 4.20s` + M1 `12/22/6` 零回归，保留 `albedo_map`/IBL/`OrbitControls`/AC & A2R 边界） |
| [PLAN-034](archived/034-age-w1-2-threejs-lighting-and-environment-examples.md) | W1-2 第二批 6 个 r187 光照、天空、IBL 与雾效示例复刻（固定消费 [auto-ui/PLAN-164](../../../auto-ui/docs/plans/archive/164-age-w1-2-lighting-sky-ibl-and-fog.md) 正式交付） | archived r2, 10/10（`d8068b6`；`threejs-w1-2-lighting-environment.md`；AV `9/9 <= 5.18s` + `PLAN-033` `7/7` + M1 `12/22/6` 零回归，严格保持 `0/621`） |
| [PLAN-035](archived/035-age-w1-3-threejs-materials-and-postfx-examples.md) | W1-3 第三批 5 个 r187 贴图、透明混合、ToneMapping 与 Bloom 示例复刻（固定消费 [auto-ui/PLAN-165](../../../auto-ui/docs/plans/archive/165-age-w1-3-materials-blending-and-hdr-bloom.md) 正式交付） | archived r2, 10/10（`1bb2668`；`threejs-w1-3-materials-and-postfx.md`；AV `9/9 <= 3.94s` + `PLAN-034` `9/9` + `PLAN-033` `7/7` + M1 `12/22/6` 零回归，严格保持 `0/621`） |
| [PLAN-036](archived/036-age-w1-closing-gate-track-b-and-three-backend.md) | Wave 1 收口门：轨道 B 旗舰游戏 `neon_tunnel_runner` + W1 代表例 AV/AC/A2R 三端同源总验收（提交 `cd45ff4`，`verify_wave1_gate.py --controls` 144.63s 通过，AV/AC/A2R `max_diff = 0`；协同已归档 [auto-ui/PLAN-170](../../../auto-ui/docs/plans/archive/170-age-w1-ac-a2r-three-backend-parity.md)） | archived r1, 10/10 |
| [PLAN-037](archived/037-neon-tunnel-runner-playable-window-polish.md) | 旗舰 3D 游戏 `neon_tunnel_runner` 实窗可玩打磨与一键桌面启动器（提交 `521d22a`，`verify_wave1_gate.py --controls` 147.52s 通过；协同已归档 [auto-ui/PLAN-171](../../../auto-ui/docs/plans/archive/171-age-3d-interactive-game-window.md)） | archived r1, 7/7 |
| [PLAN-038](archived/038-neon-tunnel-runner-gameplay-and-visual-overhaul.md) | 旗舰 3D 游戏体验重塑：护眼深空配色、曲折隧道、双型陨石障碍与线性平滑转向（提交 `5d6c369`，`verify_wave1_gate.py --controls` 137.42s 通过；协同已归档 [auto-ui/PLAN-173](../../../auto-ui/docs/plans/archive/173-age-3d-window-smooth-steering-and-multi-obstacles.md)） | archived r1, 7/7 |
| [PLAN-039](archived/039-neon-tunnel-runner-explosion-fx-and-direct-exe.md) | 旗舰 3D 游戏四层 3D 撞击爆炸特效与可双击 `.exe` 直启（提交 `5383fcc`，`verify_wave1_gate.py --controls` 213.52s 通过；协同已归档 [auto-ui/PLAN-174](../../../auto-ui/docs/plans/archive/174-age-3d-window-direct-exe-and-explosion-fx.md)） | archived r1, 7/7 |
| [PLAN-040](archived/040-age-w2-1-threejs-raycasting-and-camera-examples.md) | W2-1 射线拾取与相机控制器 5 例 r187 轨道 A 复刻（固定消费 [auto-ui/PLAN-175](../../../auto-ui/docs/plans/archive/175-age-w2-1-raycasting-camera-controls-and-math3d.md)） | archived r1, 10/10 |
| [PLAN-041](archived/041-age-w2-2-threejs-rapier3d-physics-examples.md) | W2-2 Rapier3D 物理 4 例 r187 轨道 A 复刻（固定消费 [auto-ui/PLAN-176](../../../auto-ui/docs/plans/archive/176-age-w2-2-rapier3d-physics-service.md)） | archived r1, 10/10 |
| [PLAN-042](archived/042-age-w2-3-threejs-particles-and-skinning-examples.md) | W2-3 Billboard 粒子与骨骼蒙皮/变形 4 例 r187 轨道 A 复刻（固定消费 [auto-ui/PLAN-177](../../../auto-ui/docs/plans/archive/177-age-w2-3-billboard-particles-and-skinned-mesh.md)） | archived r1, 10/10 |
| [PLAN-043](archived/043-age-w2-closing-gate-track-b-and-three-backend.md) | Wave 2 收口门（二）：轨道 B 物理/FPS 游戏复刻（`arena_fps_bot` + `arcade_rally_3d`）与 W2 AV/AC/A2R 三端总验收（协同 [auto-ui/PLAN-178](../../../auto-ui/docs/plans/archive/178-age-w2-ac-a2r-three-backend-parity.md)） | archived r2, 10/10 |

## AGE 3D 旗舰 Demo 可玩化攻坚（路线 A，2026-12-12）

依据 [AGE 3D 旗舰示例可玩化攻坚路线图（Route A）](../../../auto-ui/docs/design/autographics/age-3d-flagship-playability-overhaul.md)，集中火力逐个打透四阶段旗舰切片至商业可玩切片标准：

| 本仓 Plan | 范围与前置 | 状态 |
|---|---|---|
| [PLAN-049](archived/049-age-f1-prism-coast-rally-playable-overhaul.md) | F1 旗舰赛车 `arcade_rally_3d`（Prism Coast Rally）可玩化重塑：宽阔海滨彩虹赛道、3 AI 对手、漂移蓄力 Mini-Turbo、真 2D HUD 与多声效闭环（协同 [auto-ui/PLAN-191](../../../auto-ui/docs/plans/archive/191-age-f1-rally-vehicle-hud-and-audio-runtime.md)） | archived, 8/8 |

### F1.8+ 赛车 World Tour 强化（2026-12-13）

依据 [AGE 3D 旗舰赛车 World Tour 体验强化设计](../../../auto-ui/docs/design/autographics/age-racing-world-tour-enhancement.md)，协同 `auto-ui/PLAN-211..215` 分五期扩展车辆建模、车库展厅、AI 对手与世界地貌赛道：

| 本仓 Plan | 范围与前置 | 状态 |
|---|---|---|
| [PLAN-069](archived/069-age-racing-ai-grid-and-builder-refactor.md) | `tools/rally/` 零差重构、9 名风格化 AI 车手、随机发车格与 6/6/4 差异化同场车数（协同 [auto-ui/PLAN-211](../../../auto-ui/docs/plans/archive/211-age-racing-ai-drivers-and-random-grid.md)） | archived, 4/4 |
| [PLAN-070](070-age-racing-high-detail-cars-and-wheels.md) | 9 款高精度经典超跑与专属锻造轮毂建模（协同 [auto-ui/PLAN-212](../../../auto-ui/docs/plans/212-age-racing-car-roster-overlay-and-audio.md)） | pending |
| [PLAN-071](071-age-racing-garage-showroom-scene.md) | 3D 聚光灯旋转车库展厅场景（协同 [auto-ui/PLAN-213](../../../auto-ui/docs/plans/213-age-racing-garage-showroom-and-flow.md)） | pending |
| [PLAN-072](072-age-racing-four-new-world-tracks.md) | 新增 4 条世界地貌赛道：沙漠(8车)/霓虹都市(10车)/草原(7车)/浮空群岛(5车)（协同 [auto-ui/PLAN-214](../../../auto-ui/docs/plans/214-age-racing-track-respawn-and-biomes.md)） | pending |
| [PLAN-073](073-age-racing-world-tour-polish-and-gate.md) | 撞击火花特效、World Tour 总门禁脚本与旗舰文档收口（协同 [auto-ui/PLAN-215](../../../auto-ui/docs/plans/215-age-racing-horizon-nfs-polish.md)） | pending |
| [PLAN-092](archive/092-age-racing-edge-anti-stuck-physics.md) | Racing HD Overhaul Phase 1：赛道边缘零摩擦防卡死护栏与引擎滑壁接入（协同 [auto-ui/PLAN-236](../../../auto-ui/docs/plans/archive/236-age-racing-edge-glide-and-asset3d-integration.md)） | archived, 3/3 |
| [PLAN-093](archive/093-age-racing-glare-free-8view-hd-cars.md) | Racing HD Overhaul Phase 2：去高光 8 视角平涂原画 + 2K 纯净材质图集与 Blender 硬表面 9 车重制 | archived, 3/3 |
| [PLAN-094](archive/094-age-racing-procedural-hd-tracks-and-biomes.md) | Racing HD Overhaul Phase 3：7 地貌概念原画、GPU 烘焙赛道 PBR 与 AGE 3D 程序化地标景物重建（7 关 World Tour 全绿 + Wave 2 `max_channel_diff=0`） | archived, 3/3 |

## AGE三路线执行合同更新（2026-11-17，仅规划）

[统一strategy](../../../auto-lang/docs/design/strategy/age-m2-three-route-strategy.md) / [公共设计](../../../auto-lang/docs/design/autographics/age-m2-three-route-architecture.md)为当前入口。原计划ID/已完成项保持；UI058 r4、AG023 r4、AG029 r2（executing 2/10、原暂停不自动恢复）、AG030 r2、AG031 r2：首批可AV正式phase交接，随后AC/A2R，原整项全验收不减。**UI080已归档10/10**，旧表仍pending的记录已过时；物理内容仓现age-examples，旧ag-examples是历史路径/身份。

| 新合同（全部drafting r1，0完成） | 范围与承接 |
|---|---|
| [UI099 AGE M2图块地图与分块图层AV扩展](../../../auto-ui/docs/plans/099-age-m2-tilemap-chunks-and-layers.md) | 中立实现＋AV整包；AC→A2R沿981/1068，AG031逐cap三端收；0/10 |
| [UI100 AGE M2场景资源与材质导入AV扩展](../../../auto-ui/docs/plans/100-age-m2-scene-assets-and-material-import.md) | 中立实现＋AV整包；AC→A2R沿981/1068，AG031逐cap三端收；0/10 |
| [UI101 AGE M2不透明基础PBR与多灯AV扩展](../../../auto-ui/docs/plans/101-age-m2-opaque-pbr-and-multi-light.md) | 中立实现＋AV整包；AC→A2R沿981/1068，AG031逐cap三端收；0/10 |
| [UI102 AGE M2动画播放状态与片段过渡AV扩展](../../../auto-ui/docs/plans/102-age-m2-transform-clips-and-state-transitions.md) | 中立实现＋AV整包；AC→A2R沿981/1068，AG031逐cap三端收；0/10 |

新版AutoForge四份首批合同在其独立仓[计划索引](../../../auto-forge/docs/plans/README.md)，不重复通用组件、原游戏/研究、语言/后端计划。新增cap/Forge不增加985/A前置，原UI-W1/2/3不等待所有cap。下方旧日期排期是历史快照，不能据此重开已交计划或倒置阶段依赖。

## AGE两阶段当前规划（2026-11-11）

AGE M1已完成AG026独立复审/落主/归档/清理，三仓v0.6-AGE-M1签章已核；DEBT-001/002均closed。原“等M1收口”时机门已闭，但本轮仍只规划、不自动启动实施/素材/构建/真实输入/实施树/发布。物理根仍ag-examples，AG020维护机制/窗口待执行。

AGE M2=E执行发行/G2二维/G3三维/F完整传统UI与生产融合，另核真实OS及增强联合门；不再单设AGE M3。语言979 r8/980 r7/981 r10/984 r7、OS064 r4仍drafting零进度；981十批34任务，原8/9批计数已修。UI058/AG023 r3保小例与原预算，新增国风/光影/联合范围见下表，复用UI055/059与AG022研究而非重复立项。

| 新增唯一合同 | 当前状态 | 边界 |
|---|---|---|
| [AG029国风首切片](archived/029-age-farming-first-playable-slice.md) | archived r2，10/10（`eb88c851`） | 纯2D两田种植/生长/收获/Save v1、原创MIT图集、同源AV/AC/A2R与Windows便携包已合入并归档 |
| [UI080公共光影](../../../auto-ui/docs/plans/archived/080-age-node3d-directional-light-and-shadow.md) | drafting r1，0/10 | 正式单方向光/硬阴影typed服务，复用059研究，不复制语言后端 |
| [AG030光影内容](archived/030-age-directional-light-content-and-oracles.md) | archived r2，10/10（`99a17243`） | 六项G3-C01..06独立CPU/GPU oracle、AV/AC/A2R同源三端与冷包已合入并归档，621整项覆盖0基线不变 |
| [AG031联合签章](archived/031-age-m2-joint-acceptance-and-signoff.md) | archived r2，10/10（`93b9f90e` / AGE M2-ready） | E/G2/G3/F+真实OS+增强混合、独立review与实际交付已合入并归档（`age-m2-acceptance.md`） |

981完成不自动等于AGE M2，ACE M2-A/B与AGE两期分别判定。980完整widget/store/各模式与981完整Node五view/时钟/传统组件互操作、OS064真实桌面/App均为硬门；小例、首帧或进程存在不替验收。当前最小接口/顺序见[完整路线](../../../auto-ui/docs/design/autographics/age-three-milestones-and-ace-m2.md)。

| M1计划 | 状态 | 当前结果/剩余 |
|---|---|---|
| [AG028 两游戏发行](archived/028-age-games-windows-binary-and-resource-release.md) | archived r1，11/11 | 两exe＋资源Windows便携ZIP已交，最终文件REL-DELIVERY-001持有待用户接管 |
| [AG027 OS编辑20/34](archived/027-age-m1-editor-native-stage-debt-closure.md) | archived/r2，10/10；交付4bfbb15 | 配方/checker/输入工具及原发现已交；DEBT-002后来由AG026真实双会话350检查关闭，027原归档不重开 |
| [AG026 双DPI与最终签章](archived/026-age-m1-dpi-native-debt-and-final-closure.md) | archived r1，11/11（交付9264fac、清理70d6e36、签章ea0fc59） | 双债实证关闭、strict milestone_ready=true，三仓v0.6-AGE-M1已核；本轮不再打标/发布 |

上游[UI071](../../../auto-ui/docs/plans/archived/071-age-m1-local-clip-and-native-evidence-support.md)9/9、[UI072](../../../auto-ui/docs/plans/archived/072-age-games-standalone-windows-player.md)10/10已交。原024/025维持归档；**DEBT-001/002已于2026-11-10实证关闭**（AG026 T-08 strict里程碑 milestone_ready=true，交付9264fac，证据bundle具名持有于plan-artifacts/plan-026）；AG026 T-11已清理并由用户授权完成M1-ready签章/tag，本轮不重复打标/发布。两游戏发行作为用户追加成果已交，不替原生债务验收。

[完整路线](../../../auto-ui/docs/design/autographics/age-three-milestones-and-ace-m2.md)。本次只修订规划/排程，不修改实现或启动构建/测试，不重开归档Plan；原11-08暂停M2规划的说明对本轮文档修订不再适用。

本仓独立编号从001开始；本地下一号见`.next-id`。跨仓身份写作`ag-examples/PLAN-NNN`。正式产品名为Auto Graphics Engine（AGE）；[020更名计划](020-age-examples-repository-rename.md)仅规划未来age-examples目录，默认019＋021及扩展M2必需门收口后维护窗口；历史号/交付身份不变，号源连续。

本仓首份计划 [001：Gallery G11](archived/001-autographics-gallery-runtime-objects.md) 已 delivered（status archived；9 个逻辑项/16 子入口；硬前置 [auto-ui/002 已归档](../../../auto-ui/docs/plans/archived/002-autographics-trigger-events-and-round-restart.md) delivery `0ee5ad0`；SD-01 已发布 auto-lang docs/specs/auto-graphics/gallery-runtime-objects.md + ledger v133）。本仓第二份计划 [002：G09精灵与帧动画](archived/002-autographics-gallery-sprites-and-frame-animation.md) 已 delivered（10个逻辑项/18个必需子入口；G09 两入口绑定修复后的 PLAN-004 consumer，18/18 验收及 A→B 包门通过；全 Gallery/AG 仍 pending）。SD-01 已沉淀到 auto-lang 的 G09 消费规范与索引。当时下一本地号为024，现已创建024/025；最新号源见.next-id；新计划的执行/复审摘要折入计划文件；临时材料仅在统一plan-artifacts scope，merge即清理（具名问题持有除外），历史attachments链接仅作来源。

[003：G10a纹理模型与UV](archived/003-autographics-gallery-textured-models.md) 已 delivered（r1，内容4816807；一个必需入口g10/textures；原件/自制UV与实际遮挡/显隐、完整closure/许可/固定005按项锁/离线ZIP）。独立R2通过、九项实际Auto/GPU验收及离线A→B/修复门通过。SD-01已落auto-lang的gallery-textured-models.md及ledger142；本期清理以归档Plan最终收据为准。

G10a交付时为11逻辑项/19入口。[004：G10b节点动画与视觉朝向](archived/004-autographics-gallery-node-animation-and-facing.md)现已交付内容（a279797；独立R2通过），G10整项固定006并重验textures，其交付时为11逻辑项/20入口。原四clip/真实Auto输入/phase/yaw与双入口完整包通过；SD/ledger146已沉淀。归档清理以004最终收据为准；G12/首12项/全Gallery及全AG仍pending，声音/HUD消费由005/006认领。

## 直接后继与迁移状态

| 本仓Plan | 范围 | 硬前置 |
|---|---|---|
| [005 G12a](archived/005-autographics-gallery-audio-actions.md) | 已 delivered（12逻辑项/21入口；固定012实际delivery；独立final review pass bcc45a1；SD/ledger151已沉淀） | auto-ui/012已归档＋本仓004 |
| [006 G12b](archived/006-autographics-gallery-event-hud.md) | archived/r2，10/10；R1 needs_fix 2项（catalog元数据过时+catalog嵌入包致receipt失效）均按处方oracle关闭→pass；交付e574b58（11提交rebase重写+009 union，统一门46/46+六suites 30+18+18行绿、checkout-stable打包zip fcdb3045）；SD gallery-audio-and-hud.md沉淀本仓（0bc6220f）；该交付收据原记7/21+HUD新增=12项22入口，当前全仓迁移进度见下方22/22；D-04声学gap常驻；清理回执见计划 | auto-ui/023已交付32d7a81；本仓005/008已交付 |
| [007 G11/2d新语法迁移](archived/007-autographics-gallery-g11-2d-node-migration.md) | 已 delivered（r1，交付master 939f20c：2d迁017 node2d链，16作者模块/八世界与017冻结产物逐字节一致，51+8 oracle真链GPU全绿，双锁子入口/A→B包/恢复闭环；3d与002锁/旧回执逐字节保持；独立final review pass 810f99d；SD-01沉淀docs/specs/auto-graphics/gallery-g11-node2d.md；D-02旧002 runner具名负报告待用户裁决） | auto-ui/017已归档交付＋本仓001 |
| [008 二维Node首波迁移](archived/008-autographics-gallery-node2d-first-wave.md) | 已完成并合入master（archived/r1，10/10；交付8a01a34，归档248018a、收尾c9c672c）；G01/G03-2d/G06两布局/G08-2d共5入口，原36检查义务与变体保留，净增0；SD-01已沉淀本仓gallery-node2d-basics.md | 固定消费auto-ui/019实际交付＋本仓007；独立终审pass、冻结门及树/材料清理收据见归档计划 |
| [009 G05/2d新作者迁移](archived/009-autographics-gallery-node2d-queries.md) | archived/r1，10/10；交付062081d，独立final pass、九类原义务/39oracle和混合包21项通过、Spec/归档/清理齐；只迁一个入口，净增0，OS阶段具名pending | auto-ui/021实际交付＋本仓008已交付；不依赖006/010 |
| [010 G09两入口新作者迁移](archived/010-autographics-gallery-node2d-sprites-and-frame-animation.md) | archived/r1，10/10；交付8bfddca，独立final/原18oracle/包A→B27项/Spec与清理齐；原收据计数9/22保历史，当前源码清单22/22，迁移净增0 | auto-ui/022实际交付c6aa63a＋本仓008已交付；不依赖006/009 |
| [011 G02/G03三维新作者迁移](archived/011-autographics-gallery-node3d-basics.md) | archived/r1，10/10；交付f35236dc，独立final/原十一义务与几何保真/完整双包/归档清理齐；SD gallery-node3d-basics.md sha676ceb1a；旧收据11/22保历史，当前22/22，净增0 | 固定已交付UI027 f3dea0d；G03/2d仍019，主线落地身份与清理见归档 |
| [012 G07/G08三维角色相机迁移](archived/012-autographics-gallery-node3d-character-and-cameras.md) | archived/r1，10/10；交付05f1b498，原24项/六变体/完整G07/G08包、独立final/Spec/归档清理齐；三入口已迁，当前全仓22/22 | 固定UI027 f3dea0d；原模型/参数/锁保持，不自动跟升030/032 |
| [013 G11/3d具名组件迁移](archived/013-autographics-gallery-g11-3d-node-migration.md) | archived/r2，10/10；交付b48b304（ff-only），原25项/三同定义Coin局部状态/完整双维包、独立final/Spec 84dbeb0e/归档齐；g11/3d已迁，当前全仓22/22（017/018已交付） | 固定UI030 804d7303（独立final证据2026-11-02补录c29e84cf）；named reuse：002-inspect不重跑（D-03），2D链冻结收据逐次重验 |
| [014 完整2D平台游戏](archived/014-autographics-complete-2d-platformer.md) | archived/r2，已交付c141df8；独立final/实际落主/Spec f10f5260/完整离线包/归档清理齐，游戏不计Gallery分母 | 固定UI032 a8c04d22；保存关开/SaveAs的具名复用边界见归档收据，不自动跟升新3D能力 |
| [015 G10纹理/动画Node迁移](archived/015-autographics-gallery-g10-node-migration.md) | archived/r1，10/10；交付80e0b65（ff-only含F1资产修复），原17项真链GPU 17/17+6具名负控、包电池18/18、实际验收同树重跑全绿，复审收据注明同实现会话复核（非独立上下文final）；SD gallery-node3d-textures-and-animation.md sha166cdc18沉淀本仓；g10两入口已迁，当前全仓22/22（017/018已交付） | 固定UI034 93eaa907（其归档也注明同实现会话复核，相关独立证据待核）；034持名①②按其收据继续持有 |
| [016 完整G3三维游戏](archived/016-autographics-complete-3d-platformer.md) | 已交付55c39a2；独立final/落主/canonical platformer-3d.md（c98672422d581559）/归档/guard清理齐；游戏不计Gallery分母 | 固定035实际交付5903839e/语言8717bd5d3/SDK681；UI043是可选后继，不自动改锁 |
| [017 G05/3d新作者迁移](archived/017-autographics-gallery-node3d-queries.md) | 已交付273b070；独立final/真实38 oracle＋5控制/包门/canonical 26ca1fc8/归档清理齐，贡献+1净增0 | 固定039 8f577a34；原2d021链/AG009旧runner D-03与OS具名边界保持 |
| [018 G04双维编辑教程Node迁移](archived/018-autographics-gallery-node-editor-tutorials.md) | 已交付4cb297d；独立上下文final/双项目再生与包门/canonical e53401a5/归档45a71c2和清理收据齐，贡献+2净增0 | 固定040 fc82061c；原九义务/OS20与34阶段D-02分层记录保持，不把pending称已实跑 |
| [019 M2统一版本与独立发行联验](archived/019-autographics-m2-unified-release-validation.md) | 已交付3daf2eb/独立R2/归档清理；原候选fc82061c两游戏/22入口47变体同版、77/77结构门；原收据明确不称M2完成 | 原合同交付保历史，OS/标签/旧runner/批门等holds保持，不重开019 |
| [020 AGE内容仓更名](020-age-examples-repository-rename.md) | drafting/r2，0/10；同仓改根、历史号/SHA/schema保留，仅修订默认时机，暂不实施 | 默认019＋021及扩展M2必需门收口后维护窗口；不是021前置 |
| [021 新语法UI＋2D＋3D综合应用](archived/021-age-mixed-ui-2d-3d-application.md) | archived/r2，10/10；交付 `9afe257`，独立 final `e1495cb`；canonical `mixed-ui-2d-3d-application.md`（AG024 记录 `d379e51c…`）；AG025 已按候选 `5a53b789` 重钉并完成去补槽（Pair 2 槽） | 固定 054 交付；后续消费见 AG025 |
| [022 国风切片与three.js盘点（历史M3名）](archived/022-age-m3-farming-slice-and-threejs-inventory.md) | archived/r1，10/10；研究/目录需求输入已交，不重做；不等完整游戏/图形效果 | 合并M2复用055/022结论；国风AG029、公共光影UI080/内容AG030、联合AG031已冻结drafting合同，均未实施 |
| [023 M2俯视组合小示例](archived/023-age-m3-topdown2d-example.md) | archived/r5，10/10；交付 `1bd4ca4`（AV+AC+A2R 同源三端、`IF-TOPDOWN-TOUCH-ROUTE` 2:1、17/17 零编译验收 ≤9.78s、三份冷包 A→B 零 `.rs`）；canonical `m3-topdown2d-example.md`（`adff761d…`）；保原 M1 12/22/6 分母 | 固定消费 `auto-ui/PLAN-058` + `PLAN-103`（`ed7f9201` / SDK `auto-lang e314e67b82`）、`AG022`/`AG026`；D-07 贴墙钉住边界已交 `auto-ui` owner |

引擎能力分别见[UI012声音](../../../auto-ui/docs/plans/archived/012-autographics-public-audio-and-accepted-cues.md)、[UI013 HUD](../../../auto-ui/docs/plans/archived/013-autographics-public-hud-and-presentation-state.md)。004/005均已交付（005交付master 5996d8f：g12/audio单入口，真实Auto动作/一次cue、混音PCM对照独立直读、native流、32/33边界、A→B双址runtime；SD/ledger151已沉淀auto-lang）；后继内容006及上游HUD的实际状态以各自Plan为准，完整源/资源/原额/验收边界见[共同规划输入](attachments/004/planning/followup-baseline.md)，不消费引擎tip或复用旧runner报告冒充通过。

017引擎能力与007内容迁移分仓管理，详见[二维迁移基线/原51项清单](attachments/007/planning/g11-2d-baseline.md)。007不等待006；二者共享Gallery工具按owner短窗协调，不重复新建G11逻辑项或升级3d引擎。

全量迁移见[逐入口路线](../../../auto-ui/docs/design/autographics/gallery-node-authoring-migration.md)。2026-11-04按实际Node源/生成物/metadata重算为**22/22**；AG017贡献+1、AG018贡献+2均已落主，入口净增0。两完整游戏不占分母；旧归档收据保各交付时计数，不据Plan数/源码迁移比例认领M2。

[M2路线](../../../auto-ui/docs/design/autographics/m2-game-first-three-lane-roadmap.md)当前Gallery22/22，两完整游戏/019旧候选已交付，仍不能据归档称M2完成。048/049现已交付有限UI/混合切片；049组件区域/条件挂卸与独立复审面尚缺，本轮[UI054→AG021 r2](../../../auto-ui/docs/design/autographics/m2-closure-and-m3-first-wave.md)补公共接线与最终M2-01..10必需门；019原候选/holds保持。020仅M2收口后更名维护。新[AG022设计](../design/m3-content-baseline.md)和UI055可并行准备M3输入，正式产品能力另立约，原分母不加M3新目标。

下一份本地新号为024，取号时重新核`.next-id`及活动/归档最大号；外仓legacy不计。

## 外仓历史

- [旧auto-lang/PLAN-880交付记录](legacy/auto-lang/archive/880-autographics-gallery-character-and-cameras.md)：archived/delivered，保持旧编号，不重开。
- [旧880冻结合同](legacy/auto-lang/attachments/880/work/gallery-contract.md)。

这些是外仓历史输入，不占用本仓001，也不参与本地取号最大值。原迁入位置/来源hash可从本仓提交`b3ade0c51d1349d184e7ed63e46ad971d34079a4`读取。

## Demo与完整游戏

[同仓设计](../design/games-and-demos.md)：examples/保12逻辑项22入口小Demo，games/保两完整游戏，新增showcases/计划保综合应用，不扩Gallery分母。AG014/016与019均已交付；AG021补新M2-10及原九项新候选兼容，020更名后置。

## 管理规则

- 2026-10-31新规：新计划不写attachments（含md）；临时材料统一plan-artifacts/plan-NNN/<repo>/，merge前将必要摘要折入Plan并清理自有scope/构建中间物；仅具名未解决问题持有，旧specs.json只读。
- 活动合同/进度/复审与归档在本仓主检出`docs/plans/`；本地归档目录沿001实际约定为`archived/`（取号同时兼扫历史`archive/`）。
- 取号只扫描本仓活动/归档的本地Plan；排除`legacy/`、附件和指引。独占核`.next-id`与本地最大号后创建，不覆盖。
- 引擎与内容分别立合同：auto-ui/002只做引擎，ag-examples/001只做G11。下游固定消费上游实际交付，不复制状态机、不形成循环依赖。
- 四阶段new/work/独立review/merge沿用；源码实施在唯一worktree，同树顺序复审，禁止链接、清理先guard。
- 001已经实际交付；其初始拆分分母见[拆分契约](attachments/001/planning/split-contract.md)。002已合入并沉淀知识；其清理/批门收尾以原owner记录核实。003已按固定005交付完成内容、独立终审和冻结门；归档/清理收据以本仓003为准。

## 当前执行顺序（2026-11-05）

[完整状态表](../../../auto-ui/docs/design/autographics/plan-status-and-execution-order-2026-11-05.md)及[下一批设计](../../../auto-ui/docs/design/autographics/m3-next-wave-execution-order.md)。M2：UI054实施中未交付→AG021 T-03..10及全部必需门→M2结论；020之后维护更名。M3准备/研究：UI055、AG022 T-01..05、UI059可并行，AG022 T-06等055实际研究结果；UI058 T-01/AG023 T-01/02可准备，正式链为研究结论和M2收口→058→023。新计划均暂不实施；AG021原owner树/记录保持，不接管。
