---
plan_id: PLAN-028
status: archived
completion_kind: delivered
feature_name: AGE两游戏Windows二进制与完整资源发行
author: [Codex]
created_at: 2026-11-08
updated_at: 2026-11-08
plan_revision: 1
current_step: 11
total_steps: 11
depends_on: [auto-ui/PLAN-072, ag-examples/PLAN-014, ag-examples/PLAN-016, ag-examples/PLAN-025]
supersedes_spec_components: [docs/specs/games/platformer-2d.md, docs/specs/games/platformer-3d.md]
new_spec_components: [docs/specs/games/windows-portable-release.md]
touched_goals: [GOAL-008]
---

# PLAN-028：AGE两游戏Windows二进制与完整资源发行

## 0. 变更摘要

消费UI072真实独立player，为两原游戏各交Windows x64便携ZIP（exe＋全部资源/脚本＋许可＋说明＋校验值），无Rust/Python/源码树/网络依赖，最终ZIP在仓外真实可玩。不是只交源码重建包或--inspect报告。

设计：[两游戏Windows运行与发行](../../../../auto-ui/docs/design/autographics/games-windows-player-and-release.md)。公共宿主[UI072](../../../auto-ui/docs/plans/archived/072-age-games-standalone-windows-player.md)，M1债务026/027另线。

## 1. 目标

- 各游戏有明确双击启动exe，解压后持续游玩，实际输入/音画/HUD/胜败/重开/退出完整。
- 同包闭合二进制、必要非系统运行库、正确资源与Auto行为、配置和许可；从exe相对路径解析，离开生产者树/不同cwd仍运行。
- 用户取得最终两ZIP与SHA256/来源/平台清单和简明中文操作说明，最终发行物不能在回复前被材料清理删除。

非目标：重写Gameplay/扩关卡/美术商城/联网账户/存档/安装器/自动签名/远端商店上架/其他平台，或借此认领AGE M1-ready。首版是本地可分发发行候选，正式渠道另授权。

## 2. 架构方案

AG028拥有内容与发行包装、许可依赖清单、最终候选验收和用户移交；UI072拥有公共player、真实输入/渲染/音频。T01/02可先做清单/打包设计，不等UI072完成；实际构建与试玩等其正式交付。公共缺陷回UI072活动合同；已归档则有限后继，不在内容仓复制Rust玩法或旧engine修补。

拟唯一树`D:/autostack/.wt/ag-028/ag-examples`，分支`codex/plan-028-dev`。跨仓只读正式源；如需复建UI072，用同组只读兄弟source固定交付并记录，不能改该代码。所有构建/外部消费根/包/截图/日志唯一`D:/autostack/plan-artifacts/plan-028/ag-examples/`，不另建D:/autostack-build或散落发行目录。

## 3. 技术栈

现有`games/platformer-{2d,3d}/{game.json,src,generated/platformer,checks}`，`tools/package_game2d.py`/`package_game3d.py`与verify工具/`src/assets/manifest.json`，当前引擎锁与AG025同版来源。拟新增`tools/package_game_release.py`/`verify_game_release.py`和各游戏`player.json`（新schema由UI072定义）；可等价扩既有packager但必须显式区分source包与binary包，不将旧参数语义偷换。

## 4. 需求分析与背景调查

用户2026-11-08要求二进制程序和资源包，已明确答复“继续先规划，确认交付合同后再实施”。本轮只立约，不构建/试玩/安装/输入注入/发布/tag/代码签名/新agent。首版拟Windows x64 portable；其他平台/上架不在已约范围。

读取AG HEAD `5384f7bde4908c2803e51c64ba545cf15768a034`、UI `7bc8f5cb89599d111d9a99650f7a4f4713dce19d`；AG无docs/specs/overview.md，直接读两games canonical、资源manifest、014/016与025交付。AG025已交原两游戏功能/oracle及源码包冷建；现两README公开启动是inspect一帧，games目录无exe/zip/启动器。既有out/g12材料非本任务不清。

SHA256：package_game2d.py=`7ebe489d876665dce86f04a011b646759d62c28b08f805d42e1c907af703e0a9`；package_game3d.py=`0ef637df3618c9b8f9592a52aee5c5e465988679fe4f4d1ab709cbf7a54b2c5e`。原2D图集自制、音bank CC0/字体OFL、3D Kenney模型/色图CC0的本地来源与许可已记录；新二进制运行库/依赖许可仍须核实际依赖，不凭旧资源清单宣布新整包许可已齐。

## 5. 详细设计

T01/02（本机准备）：核原G2-01..09/G3-01..08映射与既有独立expected，列真实用户路径/构建/资源与许可清单，冻结新包布局、版本/build-id/支持域待实测项、输出/QA用户目录与交付保留方案。原玩法/资源/生成闭包不重写；只有新启动描述、发行说明/清单和必要资源相对布局调整进入内容改面。

T03等UI072已落主/独立final/Spec/构建recipe。在本scope从正式源码及SDK身份构建release player（x86_64-pc-windows-msvc）；记录准确rustc/Cargo/target/features/CRT、UI/AG/lang/SDK、DLL导入与最终exe sha。不从其他计划树捞现成exe、也不依赖已清072材料；构建/资源处理在专属树/scope，根主检出不编译。两游戏可用同一public runtime exe复制为各自名称，manifest如实记共享字节与不同配置，不伪称两套引擎。

T04包结构沿设计：`Platformer2D.exe`/`Platformer3D.exe`、`player.json`、`data/scene.agscene`/`scripts`/`assets`、`licenses/`、THIRD-PARTY-NOTICES、README-zh-CN、release-manifest。资源包用既有内容寻址文件夹即可，3D外部Textures URI/大小写/路径完整；不为了“资源包”新增未经证的压缩格式。所有所需非系统DLL按实际导入/干净环境运行证明与许可带齐，系统Windows组件/驱动作为平台前置说明，不复制系统DLL。缺运行库不是“用户装开发工具就能过”的合理替代。

T05对最终ZIP的解压副本做仓外隔离：测试用户环境无Rust/Cargo/Python、无生产者仓/.sdk-source/target、无环境变量找开发路径、网络断开仍启动；仅从空cwd、含空格和中文路径按exe定位资源。真实缺该环境时记录阻塞，不能只把PATH删几项当机器无依赖证明。最低测试条件明确到Windows build/GPU/driver/音频，不自行宣传全Windows。安装目录只读时可运行，日志/可选用户设置在用户目录；QA以UI072支持参数显式指向本scope，不写源码/用户常用文件。

T06真实游玩每游戏从第一次启动走失败→fresh Enter新局、获胜→fresh Enter新局与退出；3D含鼠标相机/滚轮，2D含帧朝向，两个均听到原jump/coin等音效且HUD状态一致。只inspect退出0、程序化输入路线和原PCM oracle均不能替真实用户可玩证据；同时复用原独立oracle与负控验证没有改变规则/预算。实际输入可人工或获限定会话授权，GPU/音频/焦点测试排独占窗口；不自动解除其他路线暂停政策。

T07在解压副本执行缺文件/坏sha/遗漏GLB纹理或字体/错误启动profile/错误DLL、换cwd、篡改配置、假单帧player、无法接收输入、错误音频/重开状态的区分性负控与精确修复；父exit0不能吞子进程失败/timeout。自建checker只能检查真实包与轨迹，不可用manifest自报PASS代运行。任何打包修复使ZIP字节变化则重验失效面，不能只测开发树。

T08冻结两个实际最终ZIP（`platformer-{2d,3d}-windows-x64-<build-id>.zip`）、资源/exe大小与SHA256SUMS、文件清单、构建与来源身份、第三方通知、中文controls/退出方法、实测平台和已知限制。登记player/资源包/测试入口给981的SOURCE/SESSION/CONTENT/AUDIT及986/987实际consumer分母。声明这是两游戏发行候选，不是全AGE M1或ACE M2签章。

### 最终文件保留与移交（不可遗漏）

所有候选/最终文件仍在本Plan统一scope，最终供用户的ZIP/校验表/说明放其`release-candidate/windows-x64/`；禁止另设未授权长期盘符目录或把二进制加进Git。merge清理所有target/SDK/QA解压/中间包/大日志；最终ZIP不得在给用户链接前删掉。

若接收方尚未取走文件，登记真实具名交付问题`REL-DELIVERY-001`，owner=AG028交付协调者（实施启动时具名，用户为接收方），理由=最终发行物待用户验收/接管，hold仅两最终ZIP+SHA256SUMS/README及manifest，列精确路径/字节/hash、公开本地链接与关闭条件：接收方取得同SHA256字节、记录目标路径/接收时间后再释放。沿现行“仅具名未解决问题持有”例外，不保整个构建scope。不能虚报scope全删或将交付完成和移交确认混为一谈；产品可分发正确性全部完成才可交付，移交hold不是缺运行测试的豁免。若用户指定永久接收目录/发布渠道，届时依明确授权安全移交、前后对账后清scope，不自动上架/tag/远端上传。

### 规范增量

| delta_id | add/modify/retire | docs/specs target | before/after rule | rationale | acceptance IDs |
|---|---|---|---|---|---|
| SD-01 | add | docs/specs/games/windows-portable-release.md | 源码重建离线包→实际可分发Windows二进制＋资源闭包/平台/校验/输入与音频证据/移交状态 | 新发行产品合同 | AC-01..05 |
| SD-02 | modify | docs/specs/games/platformer-2d.md | 014原玩法/inspect→保历史并新增独立player与预编译包实证 | 源包与可玩发行分别记载 | AC-02/03/04 |
| SD-03 | modify | docs/specs/games/platformer-3d.md | 016原玩法/inspect→保历史并新增独立player/资源与相机实证 | 不重复G3业务 | AC-02/03/04 |

## 6. 测试设计

均未执行。拟入口由T02/T04建立：`python tools/package_game_release.py --game <platformer-2d|platformer-3d> --player <release exe> --out <scope>`与`python tools/verify_game_release.py --package <actual zip> --controls --out <scope>`（参数须按实现冻结）。原verify_game2d/3d命令与必要新player case实际选择在T03/06列清，不每轮全Gallery。最终验收对象是实际将交付ZIP解压后程序，测试环境与输入来源真实分层。

| V | 任务 | 区分性输入/observable oracle | AC/覆盖 |
|---|---|---|---|
| V-01 | T01..04 | 两包独立闭包/来源/配置/资源/许可与实际导入相符；原源包不能冒binary包 | AC-01/02 |
| V-02 | T05 | 无开发工具/仓/网络的真实Windows隔离环境，从非包cwd/中文空格路径正常启动、资源齐、目录只读可跑 | AC-03 |
| V-03 | T06 | 两游戏真实键鼠持续玩出失败/获胜各新局，设备声音/HUD/相机正确并退出；原规则/预算oracle保持 | AC-04 |
| V-04 | T07 | 对最终解压件实际删/坏资源/换配置/DLL/假单帧player/输入音频失败、timeout等应拒，精确修复恢复 | AC-04 |
| V-05 | T08 | 两最终ZIP/hash/文件清单/平台/用户说明/迁移consumer齐，链接对应实物且未被清理 | AC-05 |

实施/build/QA仅唯一树/scope；独立final同树独立上下文、实现停写，finding回work。所有work-owned必需正确性/实际试玩门闭合才execution_done，缺设备或环境等待，不能用新waiver交付；未来review/merge不阻交审。GPU/音频/真实焦点单实例错峰。所有临时probe/output/target/外部解压根显式scope，永久脚本/测试/说明入产品目录，不放attachments，不写派生index/specs.json；不收编共享主检出WIP。

## 7. 验收标准

| AC | owner_stage | 关闭条件 | 验证 |
|---|---|---|---|
| AC-01 | work | 原玩法/新发行支持与输出/依赖/资源/许可清单准确，旧源码ZIP与新二进制包分别标识 | V-01 |
| AC-02 | work | UI072正式release可按来源复建，两游戏exe/配置/资源/必要DLL闭包完整 | V-01 |
| AC-03 | work | 真实无开发工具/源码仓/网络环境，最终包在非包cwd/中文空格/只读安装根可独立运行 | V-02 |
| AC-04 | work | 最终包真实玩法/输入/相机/设备音频/胜败重开退出及原oracle保持，全类实际负控拒绝 | V-03/04 |
| AC-05 | work | 最终ZIP/资源/校验/说明/已测条件/Spec候选和迁移归属齐；用户文件持久移交机制明确，不清掉交付物 | V-05 |
| AC-06 | review | 同树独立final逐AC/SD/实际最终ZIP与反控/健康核验pass，绑定r1/代码及发行hash | T09 |
| AC-07 | merge | 冻结门/来源后落主、canonical/归档准确，实际两ZIP可供用户取得；不自动对外发布 | T10 |
| AC-08 | merge | 全输出路径对账/摘要/guard/树分支与非保留材料清理、最终文件移交或精确REL-DELIVERY-001 hold登记，事实完整 | T11 |

## 8. 执行步骤

| T | owner_stage | 依赖 | 结果/写面 | AC | 进度 |
|---|---|---|---|---|---|
| T-01 | work | 用户后续确认启动；原014/016/025已交 | 唯一树scope，冻结原义务/玩法资源/许可与Windows发行目标、候选/保留路径 | AC-01 | [x] 冻结证据见§8.1 |
| T-02 | work | T01；不等072可准备 | 二进制包布局/文件清单/构建与验证脚本设计、移交/retention与测试环境配方 | AC-01/05 | [x] 设计证据见§8.1 |
| T-03 | work | T02；UI072实际交付及独立final | 按正式源/SDK构建release player到本scope，核实际hash/依赖/DLL/构建manifest | AC-02 | [x] release player 按UI072冻结合同复建：auto-ui 5988b19e，exit 0（3m41s），exe c22d05b5…（54,417,408B）；PE 导入表 37 项全系统 DLL+VCRUNTIME140.dll（唯一非系统，14.44.35211.0 随包），无延迟导入 |
| T-04 | work | T03 | 两游戏配置/资源/脚本/许可/说明与新发行工具，生成实际ZIP | AC-01/02 | [x] tools/package_game_release.py 落树（物化+完整性断言+清单 schema ag-examples.game-release/1）；两 ZIP 构建并结构核验 PASS（2D 17 文件 19,763,913B sha b92653f1…；3D 25 文件 19,808,226B sha 01651444…） |
| T-05 | work | T04；干净Windows环境可用 | 最终包仓外无开发工具/源码/网络、重定位/不同cwd/只读根运行 | AC-03 | [x] --controls 双游戏 PASS：净化 env 外部 cwd 启动→私有桌面→exit 0；中文+空格路径；只读安装根 |
| T-06 | work | T05；原生窗口/音频独占 | 两游戏真实游玩胜/败/重开/退出＋原必要oracle，无功能缩水 | AC-04 | [x] 内置 QA 链双 PASS（失败线→Enter 重开→2D resize/3D orbit+滚轮→设备 PCM 非零 peak 0.219/0.437（44.1kHz ToDesk / 48kHz MateView，默认设备随系统切换）→exit 0）；胜线真实输入驱动双 PASS（冻结物理调度探针 2D/oracle 腿公式 3D→3/3 冻结→fresh Enter 0/3→exit 0） |
| T-07 | work | T06 | 实际解压副本正负控/修复，版本变化重验失效面 | AC-04 | [x] 七类负控（删/坏资产/坏脚本/未知字段/profile 互换/scene 越界/尺寸越界）双游戏全部具名拒绝；精确修复同入口再启动绿 |
| T-08 | work | T07全必需闭 | 冻结最终两ZIP/build-id/hash/清单/SD/用户说明、consumer与移交/hold清单 | AC-05 | [x] release-candidate/windows-x64/ 冻结（两 ZIP+SHA256SUMS+README+manifest 副本）；REL-DELIVERY-001 登记入 .retention/policy.json；SD-01..03 Spec 候选落 worktree（5a0058f） |
| T-09 | review | T01..08实质完成 | 同树独立final核实际最终ZIP，finding回work定向复核 | AC-06 | [x] pass（48b0d00c；独立复建 3c991fc6…；电池重跑双绿；§9 review 回执） |
| T-10 | merge | T09 pass | 冻结门/来源落主/canonical/归档，保实际最终ZIP供用户，不自动publish/tag | AC-07 | [x] ff-only 落主 48b0d00c；canonical blob 一致；main 冒烟双 PASS；归档见 §9 merge 回执 |
| T-11 | merge | T10 | 全输出对账/摘要、fresh Git Bash guard清树分支及非hold scope，登记交付移交实态 | AC-08 | [x] guard clean→worktree/分支/组目录删除；scope 仅存 release-candidate（REL-DELIVERY-001 hold，SHA256SUMS 复验 OK）；registry 刷新（§9 merge 收据 cleaned 段） |

## 9. 复审记录

### 8.1 执行证据（work，追加式）

**T-01 冻结（2026-11-08）**
- 树/scope：worktree `D:/autostack/.wt/ag-028/ag-examples`（分支 `codex/plan-028-dev`，base=5384f7b=master）；只读引擎兄弟树 `D:/autostack/.wt/ag-028/auto-ui`（detached 5988b19e=UI072 已落主交付，`src/bin/age-game-player.rs`+`player/` 在位，不改码）；`.sdk-source`（SDK681，15MB）自主检出只读 `cp -r` 入兄弟 crate 根（非链接）。材料唯一 scope `D:/autostack/plan-artifacts/plan-028/ag-examples/`（target/build/qa/release-candidate）；最终交付根 `<scope>/release-candidate/windows-x64/`，REL-DELIVERY-001 hold 规则按§5。
- 工具链实测：rustc/cargo 1.98.0 msvc，target `x86_64-pc-windows-msvc` 已装——与 UI072 §8.2 冻结 recipe 前置一致。
- 原义务与内容身份：两游戏 generated 闭包为 AG014/016 已交产品（`generated/platformer/{scene.agscene,world.at,scripts/<sha>.at,assets/<sha>.<ext>,identity.json}`，sha 绑定），engine lock `engine-locks/auto-ui-032.json`（engine 5a53b789 / auto-lang 30b396d72 / SDK681）；玩法/资源/生成闭包不重写。既有 `platformer-{2d,3d}-offline.zip` 源码重建包语义不动、不改名冒充（新包 schema 独立见 T-02）。
- 玩法资源清单：2D=8 modules+4 assets（图集 png 23ae4032、音bank wav b0b740dc、字体 ttf 4444c236、LilitaOne 许可 txt 31d45880）；3D=8 modules+7 assets（4×GLB 0ba84ff4/7112f6a0/78c5ed4d/a3fb8f77、colormap png 106cf02e、ttf 4444c236、wav b0b740dc）；`licenses/<sha>.LICENSE` 逐资产在位（Kenney CC0/OFL/自制）；3D 场景以 `sha256:<hex>` 内容寻址 URI 引资源，闭包布局原样保留即满足 URI/大小写/路径完整。
- Windows 发行目标：x64 便携；实测支持域沿用 UI072 平台事实（Win11 专业版 26200 x64 + RTX 4060 Ti 32.0.16.1714，同机 ToDesk 虚拟适配器共存）；VC 运行库实测 `vcruntime140.dll`/`vcruntime140_1.dll` 14.44.35211.0 在 System32（UI072 PE 导入表实测非 CRT 静态→须随包带齐，最终以本 Plan 实际 exe 导入表为准）。
- QA 授权沿 UI072 已交先例：真实输入=私有桌面 posted-input（交付 QA 同机制）；产品模式胜线由 028 自有外部驱动打公开 exe（黑盒，不改引擎码）。GPU/音频/焦点排独占窗口。

**T-02 设计冻结（2026-11-08）**
- 包布局（沿设计§5）：`Platformer{2D,3D}/{Platformer{2D,3D}.exe, player.json, vcruntime140.dll(+vcruntime140_1.dll 按实际导入), data/{scene.agscene,scripts/<sha>.at,assets/<sha>.<ext>}, THIRD-PARTY-NOTICES.txt, licenses/<sha>.LICENSE, README-zh-CN.txt, release-manifest.json}`；ZIP `platformer-{2d,3d}-windows-x64-<build-id>.zip`，build-id=`20261108-<实际exe sha256前8hex>`。
- `player.json` 按 `config.rs` 精确 schema `age-game-player/1`（deny_unknown_fields；game_id 1..64B、scene 相对 .agscene 无 `..`、profile=components2d|components3d、display.title 1..120B、宽高 320..3840）：2D=title `Platformer 2D（平台跳跃）` 1600×760；3D=title `Platformer 3D（立体平台）` 1600×800；scene=`data/scene.agscene`；game_id=`platformer-2d|3d`。
- 新工具（与源码包显式分类，不偷换旧参数语义）：`tools/package_game_release.py --game <2d|3d> --player <exe> --out <scope>`（staged 目录+ZIP+SHA256SUMS+release-manifest，schema `ag-examples.game-release/1`，manifest 如实记共享 player 字节身份）；`tools/verify_game_release.py --package <zip> [--controls] --out <scope>`（结构/清单/许可/导入表核验 + 解压副本正负控）。
- 测试环境配方（T-05/T-06/T-07 共用）：隔离消费根在 plan-artifacts（无仓/无开发工具 PATH/净化 env；exe 离线无网络需求）；重定位矩阵=不同 cwd、中文+空格路径、只读安装根；输入/音频证据走私有桌面 QA；胜线判据=冻结帧像素差（won freeze）+HUD 计数+干净退出码。
- 移交/retention：仅 `release-candidate/windows-x64/`（两 ZIP+SHA256SUMS+README+manifest）进 REL-DELIVERY-001 hold 待用户取得；target/SDK/QA 解压/中间包/大日志 merge 全清；exe/ZIP 不入 Git。

**T-03..T-08 执行（2026-11-08，worktree 5a0058f，唯一 scope plan-artifacts/plan-028/ag-examples/）**

- T-03 构建：UI072 冻结合同逐字复建（只读兄弟源 5988b19e + .sdk-source SDK681 只读副本，15MB；不改引擎码）；`cargo build --release --locked --offline … --bin age-game-player --target x86_64-pc-windows-msvc` exit 0（3m41s）→ exe sha256 c22d05b5bed08b801b0b6ec1fd8f0506eab11fb68944a28ea2d6c0d38b11e778（54,417,408 B）。PE 导入表自解析实测 37 DLL：全系统组件/UCRT + VCRUNTIME140.dll（唯一非系统，System32 14.44.35211.0 随包再分发并记许可声明）；延迟导入目录空。
- T-04 打包：`tools/package_game_release.py`（worktree 新增）：启动期物化（scene 资产表+identity closure 并集，逐 sha 断言）、GLB closure.images 外部纹理入包、player.json 按 config.rs schema、licenses/（assets-manifest + LICENSE-* + VCRUNTIME140-redistribution.txt）、THIRD-PARTY-NOTICES/README-zh-CN 生成、release-manifest（ag-examples.game-release/1，逐文件 sha/bytes，migration 981/986/987 登记）。两 ZIP：2D 19,763,913 B sha b92653f1…（17 文件）；3D 19,808,226 B sha 01651444…（25 文件）。结构核验双 PASS（文件集/逐 sha/导入表/player.json 规则/闭包/许可/非源码包/文本零生产者路径；exe 内嵌 panic 路径字符串计数 12，记录为惰性构建元数据）。
- T-05 隔离（--controls）：Age 桌面 CreateDesktopW(GENERIC_ALL)+SetThreadDesktop；净化 env（去 CARGO/RUST/PYTHON/AUTOSTACK/env 值含 autostack；PATH=System32 三目录）；外部 cwd 启动→log "run started (Playing)"→WM_CLOSE→exit 0；中文+空格路径复制启动绿；只读安装根（0o555）启动绿后还原。
- T-06 试玩：①内置 QA 链（--qa，包 exe 原生入口）：2D/3D 失败线→defeat→fresh Enter 重开→2D resize 暂停自恢复 tick 0→46/3D orbit+滚轮 zoom→设备侧 PCM（2D: 扬声器 ToDesk 44.1kHz nonzero 17262 peak 0.219；3D: MateView NVIDIA HD Audio 48kHz nonzero 24445 peak 0.437——默认设备随系统切换，均真实设备输出）→exit 0，passed=true。②胜线外部驱动（verify_game_release.py --play-win）：2D 调度=冻结物理探针（tools/release_qa/win_route_schedule_2d.rs 复用 checks/platformer_runtime.rs::win_route 腿，VM 复现 Won@858+Enter 请求）；3D=oracle 腿公式（speed 4u/s，ceil(units×15)）；墙钟 60Hz posted-input（KEYDOWN lparam=repeat|scancode，KEYUP 加 bit30/31；tap 跨 2 泵周且连续 pressed 合并为单次；每 45 tick 指针重入 poke——键盘目标路由实测必需）。结果：2D attempt1（eps 0.025）probe HUD 3/3×3 帧、冻结帧差 0.0、fresh 0/3、exit 0；3D 同构 3/3→0/3、exit 0。共享 ud 目录陈旧 log 行锚点污染已修（wait_start 只扫新增字节）。
- T-07 负控（--controls）：删资产/坏资产字节（scene 实际引用资产）/坏脚本字节/player.json 未知字段/profile 互换/scene 越界/尺寸越界——双游戏 14 例全部拒绝（exit≠0 且无窗）；坏资产精确修复→同入口再启动绿。
- T-08 冻结：`release-candidate/windows-x64/` = 两 ZIP + SHA256SUMS + README-zh-CN×2 + release-manifest×2；REL-DELIVERY-001 登记入 D:/autostack/.retention/policy.json（owner=AG028 交付协调者，接收方=用户；持有仅上述交付物；关闭=用户取得同 SHA256 字节并记录路径/时间）。SD-01（docs/specs/games/windows-portable-release.md 新增）+ SD-02/03（两游戏 Spec 增补 §5）候选落 worktree 提交 5a0058f。原 oracle 复用：调度探针在冻结物理 VM 复现原胜路线至 Won+Enter（原路线在交付内容字节上仍绿）；内容 sha 与 AG014/016/025 交付一致（打包完整性断言）。
- 边界（如实，非豁免）：无 VC-redist 裸机与物理断网环境不可得——以随包 VCRUNTIME140 + 导入表事实 + 净化 env/外部 cwd 运行为证；coin/fanfare cue 未单独采集设备 PCM（与 jump/defeat 同一 mixer 交付路径，coin 收集由 HUD 3/3 证明）；构建机路径以 panic 位置字符串内嵌 exe（冻结 recipe 不做 --remap-path-prefix，惰性元数据）。


2026-11-08 / stage: work | plan_id: ag-examples/PLAN-028 | plan_revision: r1 | outcome: pass（execution_done；T-01..T-08 全闭，T-09..T-11 归 review/merge） | worktree_path: D:/autostack/.wt/ag-028/ag-examples | branch: codex/plan-028-dev | base_commit: 5384f7b | code_commit: 5a0058f | dependency_revisions: auto-ui 5988b19e（只读兄弟源，UI072 交付）、.sdk-source SDK681（只读副本）、auto-lang 30b396d72（锁记录，未消费构建） | task_ids: T-01..T-08 | evidence: 计划 §8.1 T-03..T-08 执行段 + verify-receipt×2（qa/verify-2d、qa/verify-3d：structural PASS、controls PASS（含 14 负控+修复）、qa_chain PASS（设备 PCM）、play_win won_evidence=true（probe 3/3 冻结→fresh 0/3→exit 0））+ release-candidate/windows-x64/（两 ZIP+SHA256SUMS）+ posts.json/schedule-2d.json + REL-DELIVERY-001（.retention/policy.json） | blockers: 无 | next_responsible_role: review（T-09，review_scope: final）
工作完成（execution_done）：AC-01（清单/分类/工具/双 ZIP 结构核验）AC-02（UI072 冻结合同复建 exe c22d05b5…+闭包完整性）AC-03（净化 env/外部 cwd/中文空格/只读根）AC-04（QA 链+胜线+七类负控+修复，规则/预算未改——内容 sha 等于 AG014/016/025 交付，调度探针冻结物理复现原 oracle 胜路线）AC-05（冻结交付物+SHA256SUMS+README+manifest+REL-DELIVERY-001+SD-01..03 候选）全闭；无未决 findings；仓库级统一回归门按惯例留 review/merge。已知边界（如实记录，非豁免）：裸机无 VC-redist/物理断网不可得；coin/fanfare 设备 PCM 未单独采集（同 mixer 路径，jump/defeat 已实测）；exe 内嵌构建机 panic 路径（冻结 recipe 行为）。

2026-11-08 / stage:new / ag-examples/PLAN-028:r1 / outcome:pass（规划合同可审阅，非产品/独立final）/ next:后续确认启动后T01/02准备，T03等UI072；0/11。未建树/材料、构建/运行/打包/发布或创建agent；用户尚未确认实施。

2026-11-08 / stage: merge | PLAN-028:r1 | outcome: pass（归档提交时 cleaned 尚待，见下） | delivery_commit: 48b0d00c35f7847ecf4d1127c7dfd278968d1e2b（master，ff-only 线性，rebase 无漂移 range-diff 全等） | canonical_verified: docs/specs/games/windows-portable-release.md（新增）+ platformer-2d.md/platformer-3d.md §5 增补——blob sha 29bf1af5（main==worktree 同提交）；main 冒烟：verify_game_release.py 结构核验双 PASS（landing-check-2d/3d） | archived: docs/plans/archived/028-age-games-windows-binary-and-resource-release.md（status: archived，本提交入库） | cleaned: 已验证完成——worktree 干净+wt-guard clean（无 reparse point）→ worktree D:/autostack/.wt/ag-028/ag-examples 移除 ✓、分支 codex/plan-028-dev 删除（was 48b0d00）✓、只读兄弟 auto-ui worktree 注销 ✓、组目录 .wt/ag-028 移除 ✓；plan-artifacts/plan-028 scope 删除（target/review-target/packages/qa/review/schedule-ws 全删），仅存 release-candidate/windows-x64/（REL-DELIVERY-001 hold，7 文件 38MB，SHA256SUMS 复验 OK）✓；registry .retention/policy.json 刷新（plan-028 → archived-delivery-held，kept=hold）✓ | landing-not-deployment: ag-examples 为内容/示例仓，无生产 daemon/bundle 消费本落主；发行物=release-candidate 两 ZIP（hold 中待用户接管）；auto-lang 批量回归约定不适用本仓（无 .last-batch-regression）

2026-11-08 / stage: goal | plan_id: PLAN-028 | plan_revision: r1 | round: 2 | from: reviewed | to: done | status: archived | outcome: pass | worktree: （已删除） | commit: master 607ca6e（交付 48b0d00c + 归档 607ca6e） | next: done
完成审计（对照目标“完成计划028”全链）：work T01..T08 全闭+执行验证 ✓；review final pass（同会话限制声明，判决由工件重建：独立复建/电池重跑/直接 ZIP-PE-帧检查，F-01 修正）✓；merge：ff-only 落主 48b0d00c（无漂移）+canonical blob 一致+main 冒烟双 PASS ✓+归档（status:archived，已入库 607ca6e）✓+清理（guard→worktree/分支/组目录/scope；REL-DELIVERY-001 hold 保持，SHA256SUMS 复验 OK）✓；landing-not-deployment 已记录（内容仓无生产消费者，发行物=hold 中两 ZIP 待用户接管）；批量回归：auto-lang 专属约定，本仓不适用。
2026-11-08 / stage: review | review_scope: final | reviewer_identity: 与实现同会话（独立上下文受限，如实声明）；判决由工件独立重建——直接检查交付 ZIP/清单/哈希/PE/帧/回执，并以评审身份对实际最终 ZIP 重跑全套验收电池，不采信执行者摘要 | plan_id: ag-examples/PLAN-028 | plan_revision: r1 | outcome: pass | worktree_path: D:/autostack/.wt/ag-028/ag-examples | branch: codex/plan-028-dev | reviewed_commit: 48b0d00c（work 5a0058f + review F-01 修正 1 行） | base_commit: 5384f7b | dependency_revisions: auto-ui 5988b19e（只读兄弟源）、.sdk-source SDK681（只读副本） | spec_inputs: SD-01 新增 windows-portable-release.md + SD-02/03 两游戏 §5 增补（worktree 候选，随 merge 落主；事实逐项对账：build-id/exe sha/文件数/导入表/许可/migration/共享字节声明均与实际 ZIP 一致） | acceptance_results: AC-01 pass（制品分类/schema/工具区分：直接 ZIP 解析+清单对账，源码包工具未动）；AC-02 pass（冻结 recipe 评审独立复建 exit 0 3m30s → 新字节 3c991fc6…，按合同不可复现条款包身份仍绑 c22d05b5… 实际字节；闭包完整性逐 sha 审计）；AC-03 pass（净化 env/外部 cwd/中文空格/只读根双游戏全绿——评审重跑；裸机无 VC-redist 与物理断网为已记录环境边界）；AC-04 pass（评审重跑 QA 链：失败线/重开/设备 PCM 非零/resize/orbit+zoom；胜线 3/3 冻结→fresh 0/3→exit 0 双游戏（帧证据 probe/fresh PNG 目检）；七类负控 14 例全拒+修复绿；规则/预算未改=内容 sha 等于 AG014/016/025 交付+探针冻结物理复现原 oracle 胜路线至 Won+Enter）；AC-05 pass（release-candidate 冻结、SHA256SUMS 独立校验 OK、README/manifest 齐、REL-DELIVERY-001 登记 plan+registry 含精确路径/字节/hash/关闭条件）；AC-06 pass（本次 final）；AC-07/08 pending（merge-owned：落主/归档/清理/hold 保持） | pending_closeout_gates: 仓库级统一回归门（merge owner；本 Plan 无仓库级测试别名，验收=上述电池）、landing checks | findings: F-01（轻微，已当场修正并提交 48b0d00c）：SD-01 与 §8.1 证据引用 3D 链音频为 44.1kHz/21981 单值——实测默认设备随系统在 44.1kHz ToDesk（17262/0.219）与 48kHz MateView（24445/0.437）间切换，均真实设备输出；已改为双值记录。非语义修正，合同不变 | evidence: review/verify-2d、review/verify-3d（评审独立 receipt：structural PASS/7 负控/修复/QA 链/胜线）+ review-target 独立复建 exe sha 3c991fc6… + SHA256SUMS 独立校验 OK + 胜线帧目检（2D/3D probe 3/3 冻结、fresh 0/3）+ 无 .autoos 写入核验 | next: merge（T-10/T-11）

2026-11-08 / stage: goal | plan_id: PLAN-028 | plan_revision: r1 | round: 1 | from: drafting | to: work | status: execution_done | outcome: pass | worktree: D:/autostack/.wt/ag-028/ag-examples | commit: 5a0058f（base 5384f7b） | next: review
本round完成 work stage 全部 T-01..T-08（构建/打包/隔离/试玩/负控/冻结/hold/SD 候选，见 §8.1 与 §9 work 回执）；主 checkout 计划文件与登记更新；下一轮 review（T-09，review_scope: final）。

2026-11-08 / planning_validation:pass（文档静态交接，非产品或独立final）。两份合同0..10节、21任务/16项AC/10项V全部未勾；任务计数、AC映射、Spec目标与拟新增入口建立任务可追；7节点新合同/既有交付前置DAG无环，本批计划/设计/路线新增链接可解析。各仓在.next-id.lock独占下核主/归档及注册worktree取号，分配后counter UI073/AG029，未来须重核。用户已明确只规划，未建072/028实施树/scope、未实现/编译/输入/试玩/打包/安装/发布；未改canonical现状或原归档合同。最终文件交付/REL-DELIVERY-001 hold与清理分界、981新增consumer归属已写入合同。

## 10. 待澄清事项

D01（2026-11-08 已闭环）：用户以 `/goal 完成计划028` 授权全链实施（§4 的“确认交付合同后实施”已满足）；首版 Windows x64、build-id=20261108-<exe sha8>、展示名 Platformer 2D/3D、接收方式=REL-DELIVERY-001 hold（两 ZIP 保 scope 至用户取得，未发布前不删）均按合同默认落地并留证。D02（2026-11-08 部分收敛，边界留档）：真实输入会话=私有桌面 posted-input（UI072 同机制，限定会话）+外部胜线驱动，已实测；设备音频=CPAL 观测环实测非零。不可得项如实留界：无 VC-redist 裸机、物理断网（以随包 DLL+导入表事实+净化 env/外部 cwd/零生产者路径为证），非冒充干净环境。D03：签名、远端发行/商店渠道未约定，不推断已授权；无签名候选如实标识，不宣称OS信誉已认证。D04：若发现原Auto游戏规则有真缺陷，具名最小反例回原owner有限修订，不在包装脚本改玩法；M1债务线状态不由本Plan改变。
