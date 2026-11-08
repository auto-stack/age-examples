# windows-portable-release（ag-examples PLAN-028）

Status: delivered by ag-examples PLAN-028 r1（两游戏 Windows x64 便携二进制
发行候选；描述实际构建、实际打包并实际验证的制品与入口，不承诺未实测
平台，不签 AGE M1 / ACE M2。）

## 0. 范围与制品分类

本 Spec 描述 `games/platformer-{2d,3d}` 的**二进制便携发行**制品：解压即
玩、无 Rust/Python/源码树/网络依赖的 Windows x64 ZIP。它与既有源码重建
闭包（`games/*/tools/package_game{2d,3d}.py` 产 `platformer-*-offline.zip`
，需 Rust 工具链冷建）是**不同制品类**，schema/命名/工具显式区分，不得
互相冒名。

- 制品 schema：`ag-examples.game-release/1`（`release-manifest.json`）。
- 命名：`platformer-{2d|3d}-windows-x64-<build-id>.zip`；build-id =
  `20261108-<player exe sha256 前 8 hex>`。
- 打包工具：`python tools/package_game_release.py --game <2d|3d> --player
  <age-game-player.exe> --out <scope>`；校验工具：
  `python tools/verify_game_release.py --package <zip> --out <scope>
  [--controls|--qa-chain|--play-win]`。

## 1. 包布局与内容闭包

```
Platformer{2D|3D}/
  Platformer{2D|3D}.exe      # UI072 age-game-player（release, msvc）同字节复制品
  player.json                # schema age-game-player/1（game_id/scene/profile/display）
  vcruntime140.dll           # 唯一非系统 DLL（PE 导入表实测），14.44.35211.0 随包
  data/scene.agscene         # 原 AG014/016 已交内容（sha 绑定，不改玩法）
  data/identity.json         # 内容出处（closure/asset sha 表）
  data/scripts/<sha>.at      # world.at 物化（loader canonical 名）
  data/assets/<sha>.<ext>    # 内容寻址资源（3D GLB 外部纹理同闭包）
  licenses/                  # 逐资产许可 + assets-manifest.json + VC 再分发声明
  THIRD-PARTY-NOTICES.txt    # 第三方资源/运行时/引擎汇总
  README-zh-CN.txt           # 中文运行/操作/退出/已知限制/许可说明
  release-manifest.json      # 全量身份 + 逐文件 sha256/bytes
```

内容闭包完整性：打包器从提交字节物化 `scripts/`+`assets/`（scene 资产表
+ identity closure 并集，逐 sha 断言），场景 `sha256:` 引用逐项对账；资产
sha ⊆ `src/assets/manifest.json`（每资产出处+许可非空）。两游戏 exe 为同
一 player 运行时字节（共享身份如实记录，不伪称两套引擎）。

## 2. 运行时身份（PLAN-072 冻结合同复建）

- player：`experimental/autographics-auto-driver --bin age-game-player`，
  源 = auto-ui master `5988b19e`（PLAN-072 交付，r1 final pass）。
- 构建合同（冻结，实测 exit 0）：
  `cargo build --release --locked --offline --manifest-path
  experimental/autographics-auto-driver/Cargo.toml --bin age-game-player
  --target x86_64-pc-windows-msvc`（`.sdk-source` SDK681 只读就位；rustc/
  cargo 1.98.0 msvc）。
- 本次交付字节：`c22d05b5bed08b801b0b6ec1fd8f0506eab11fb68944a28ea2d6c0d
  38b11e778`（54,417,408 B）。跨构建不保证字节一致；包身份绑定实际字节。
- PE 导入表实测（37 项）：全部 Windows 系统组件/UCRT + **VCRUNTIME140.dll
  （唯一非系统项）→ 随包附带并记录版本/许可**；无延迟导入；d3d12/dxgi 由
  wgpu 运行时动态加载（不在导入表）。exe 内嵌 Rust panic/assert 位置字符
  串（构建机绝对路径，冻结 recipe 不做 --remap-path-prefix）——惰性构建
  元数据，无运行时依赖（隔离运行实测），不构成内容泄漏；文本/配置物零生
  产者路径（打包/校验双端强断言）。
- 迁移归属：age-game-player/player.json/release 构建/QA 入口 =
  auto-lang/PLAN-981 的 SOURCE/SESSION/CONTENT/AUDIT 消费者（登记于
  release-manifest.json.migration）；安装与旧 binary 清理由 986/987 接收。

## 3. 验收证据（2026-11-08 实测，plan-028 scope 留档）

实测平台：Windows 11 专业版 26200 x64 + NVIDIA RTX 4060 Ti（驱动
32.0.16.1714，同机 ToDesk 虚拟适配器共存）；未实测平台不承诺。

每游戏五类证据（verify_game_release.py 全链 PASS，两包 receipt 留档）：

1. 结构：zip/manifest/文件集/逐 sha 对账、exe 导入表 vs 随包 DLL、
   player.json schema 独立复核、内容闭包/许可覆盖、非源码包、零生产者
   路径（文本/配置物）、README 必备节。
2. 隔离（--controls）：净化 env（去全部开发工具 PATH/env）外部 cwd 启动
   →私有桌面窗口→干净退出 exit 0；中文+空格路径；只读安装根。
3. 负控：删资产/坏资产字节/坏脚本/未知字段/profile 互换/scene 越界/
   尺寸越界——七类全部具名拒绝（exit≠0 且不起窗）；精确修复后同入口
   再启动绿。
4. 交付 QA 链（--qa-chain，包 exe 内置 `--qa`）：真实 posted 键鼠、失败
   线→defeat 音→fresh Enter 重开（2D resize 暂停自恢复/tick 连续；3D
   orbit+滚轮 zoom）、设备侧 PCM 非零（44.1kHz/48kHz，peak 0.219/0.437，默认设备随系统切换））、
   exit 0。
5. 胜线（--play-win，外部真实输入驱动）：按冻结物理调度探针
   （tools/release_qa/win_route_schedule_2d.rs 复用 checks/oracle 腿）
   + oracle 腿公式（3D），墙钟 60Hz 回放真实 posted 键——两游戏各自
   收集 3 枚（HUD 3/3，字形分类）、won 冻结（输入持续反应零帧差）、
   fresh Enter 新局（HUD 复位 0/3、场景回出生）、exit 0。2D 附带跳台/
   爬虫/门全路径；3D 附带跳跃×2/币×3/目标。输入机制=交付 QA 同类
   posted-input + 指针重入（poke），私有桌面独占，无人工干预。

规则/预算未改：内容闭包字节 = AG014/016/025 已交 sha（打包完整性断言）
；调度探针在冻结物理 VM 复现原 oracle 胜路线至 Won+Enter（原路线在新
字节上仍绿）。

## 4. 已知限制与边界

- 仅实测上述单机单卡环境；无数字签名（SmartScreen 提示属预期，README
  说明）；音频需默认输出设备（无设备=具名错误，不静音冒充）。
- VC 运行库随包（app-local 优先于系统）；系统组件/驱动为平台前置。
- coin/fanfare cue 的设备侧 PCM 未单独采集（coin 触发与 jump/defeat 同
  一 begin_audio_run/mixer 交付路径，jump/defeat 已设备侧实测非零；
  胜线内 coin 收集由 HUD 3/3 证明）——留档为边界，非豁免。
- 干净无 VC-redist 机器与物理断网环境不可得（构建机 System32 常驻 VC
  运行库）：以随包 DLL + 导入表事实 + 净化 env/外部 cwd 运行为证，完整
  裸机证明留为环境边界（plan §10 D02）。

## 5. 交付与持有

最终候选 = `release-candidate/windows-x64/`（两 ZIP + SHA256SUMS + 中文
README 副本 + release-manifest 副本）。按 PLAN-028 §5：用户验收/接管前
以具名问题 `REL-DELIVERY-001` 持有（owner=AG028 交付协调者，接收方=
用户；关闭=接收方取得同 SHA256 字节并记录路径/时间），不随 merge 清理
消失；不自动发布/tag/上架。
