# platformer-3d（ag-examples/PLAN-016）

完整G3三维平台探索收集游戏：一个普通Auto程序（`src/main.at` 入口，8个
状态Node：Game + Player + 3×Coin + Hazard + Goal + Boundary），在原
G3-01..08固定关卡上完成相机相对四向移动/单跳/地墙顶支撑、三币一次收集、
危险与坠落失败、集齐抵终点获胜、终局fresh Enter全新局；idle/walk/jump
clip与朝向、jump/land/coin一次声音、n/3与结果HUD。引擎由
auto-ui/PLAN-035 实际交付（`autographics.components3d/1`，components-3d-
audio-hud链）供应；本目录不写任何Rust玩法。

## 布局

- `src/` — 作者模块（main/player/coin/hazard/goal/boundary/resources/
  hudmap）；`src/assets/` — 原件GLB/色图/声bank/字体/许可/manifest/level.json
- `generated/platformer/` — 固定生成器产物（world.at + scene.agscene +
  identity.json + closure/），三步链（`node2d-lower --profile
  components-3d-audio-hud` → `resource-meta` → 同命令 `--resources`）
  再生必须字节一致
- `tools/verify_game3d.py` — 验收驱动（锁身份门/三步再生一致/静态负控/
  注释独立/骨架pin/完整oracle电池/6具名变异探针）
- `tools/package_game3d.py` — 离线ZIP打包与生产者无关B侧证明
- `checks/platformer3d_runtime.rs` — 独立oracle（真Host接线/胜路线+
  PCM位精确ledger/hazard失败/早终点/单跳轨迹/20轮churn/坏件恢复/
  保存关开SaveAs + 命名变异探针）

## 验证与运行

```bash
python games/platformer-3d/tools/verify_game3d.py --controls \
  --engine <autographics-authoring.exe> \
  --generator <node2d-lower.exe> \
  --resource-meta <resource_meta.exe> \
  --engine-root <pinned auto-ui experimental dir>

# 公开启动（真实Host加载项目并渲染一帧，闭包校验）。首次需先物化
# 启动blob（scripts/<world-sha>.at 与 assets/<sha>.<ext>，gitignore约定，
# 提交字节在 src/assets 与 generated 闭包）
python games/platformer-3d/tools/verify_game3d.py --materialize
<autographics-authoring.exe> --inspect games/platformer-3d/generated/platformer/scene.agscene
```

引擎身份锁定在 `engine-locks/auto-ui-035.json`（auto-ui/PLAN-035 交付
commit 5903839e、canonical spec d7272516…、SDK681快照来源、生成器/
resource_meta/runner 字节身份）。凭证写入
`previews/platformer-3d/acceptance.json`（仅事实，无绝对路径）。

## 离线包

```bash
python games/platformer-3d/tools/package_game3d.py --controls --out <dir> \
  --engine-root <pinned auto-ui> --lang-root <pinned auto-lang>
```

ZIP 含作者模块/生成物/锁/工具入口/资源manifest与许可/冻结关卡契约/
操作说明与引擎源闭包（driver/AGP/pilot/dialect/compiler + lang crates +
frozen SDK snapshot）；B侧（无生产者树/target/网络）冷建三个工具、三步
链冷再生字节一致、冷物化SDK构建runner、`--inspect` 公开启动、接线与
hazard路线真Run、坏件具名拒绝→恢复→同入口再绿。

## 操作

WASD/方向键 = 相机相对四向移动（对角归一），空格 = 一次接地跳，鼠标左拖
= 环绕，滚轮 = 缩放（距离[4,12]、俯仰[15°,75°]夹界），Enter（终局）=
新一局。集齐3枚金币抵达旗帜获胜；触碰危险区（x[14,16]×z[3,5]）或坠入
间隙失败。失焦清空按键与拖拽；结束后重复按键不跨局生效。

## 引擎事实适配（035 canonical §6）

- 场景圆柱皆为角色sweep物理盒（visible无关）：平台碰撞=隐形solid圆柱
  （原8×1×8 AABB），危险体积=隐形标记+sphere bind（1.2）
- 坑失败无y读取口（交付角色面仅move3d/grounded/support）：每间隙一枚
  覆盖标记（r=4.0 @ (9,-3.5,4)/(19,-3.5,4)，z 0..8全覆盖；行走者
  ≥4.24、跳跃者>4.28恒不触发，坠落者mid-fall必触发）
- 币GLB视觉是物理盒：半宽≥0.17使0.55收集球先于盒面触发；收集后视觉
  隐藏并停放场外（无隐形盒残留）
- goal旗帜是物理盒：win判定=作者taken==3门控的goal_hit（fire球1.8，
  原r0.5为设计契约记录于level.json）
- 币视觉位置/可见为交付的动态叶面（收集后 .alive=0 + x停放-50）
