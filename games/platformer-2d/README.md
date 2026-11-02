# platformer-2d（ag-examples/PLAN-014）

完整2D平台游戏：一个普通Auto程序（`src/main.at` 入口，8个状态Node：
Game + Hero + Crawler + 3×Shard + Gate + Brink），在原G2-01..09固定关卡上
完成跑/跳/收集/巡逻敌人/胜负/重开、idle-run-rise-fall帧与朝向、jump/coin
一次声音、n/3与终局HUD。引擎由 auto-ui/PLAN-032 实际交付
（`autographics.components2d/1`）供应；本目录不写任何Rust玩法。

## 布局

- `src/` — 作者模块（main/hero/crawler/shard/gate/brink/resources/textkit）；
  `src/assets/` — 图集/声音bank/字体/许可/manifest/level.json
- `generated/platformer/` — 固定生成器产物（world.at + scene.agscene +
  identity.json + closure/），`node2d-lower --profile components-2d-runtime`
  再生必须字节一致
- `tools/verify_game2d.py` — 验收驱动（身份门/再生一致/静态负控/骨架pin/
  oracle电池/6具名变异探针）
- `tools/package_game2d.py` — 离线ZIP打包与生产者无关B侧证明
- `tools/make_atlas.py` — 英雄图集派生配方（原创像素画，确定性字节）
- `checks/platformer_runtime.rs` — 独立oracle（VM路线/预算/败线 + 真实
  Host GPU/PCM/HUD/重开 + 坏件恢复）

## 验证与运行

```bash
python games/platformer-2d/tools/verify_game2d.py --controls \
  --engine <autographics-authoring.exe> \
  --generator <node2d-lower.exe> \
  --engine-root <pinned auto-ui experimental dir>

# 公开启动（真实Host加载项目并渲染一帧，闭包校验）。首次需先物化
# 启动blob（scripts/<world-sha>.at 与 assets/<sha>.<ext>，gitignore约定，
# 提交字节在 src/assets 与 closure/assets）
python games/platformer-2d/tools/verify_game2d.py --materialize
<autographics-authoring.exe> --inspect games/platformer-2d/generated/platformer/scene.agscene
```

引擎身份锁定在 `engine-locks/auto-ui-032.json`（auto-ui 交付 commit、
SDK681 pin、生成器/runner 字节身份）。凭证写入
`previews/platformer-2d/acceptance.json`（仅事实，无绝对路径）。

## 离线包

```bash
python games/platformer-2d/tools/package_game2d.py --controls --out <dir> \
  --engine-root <pinned auto-ui> --lang-root <pinned auto-lang>
```

ZIP 含作者/生成物/锁/工具入口/资源manifest/许可/配方/操作说明与引擎源闭包；
B侧（无生产者树/target/网络）冷建生成器、冷再生字节一致、冷物化SDK构建
runner、`--inspect` 公开启动、胜/败/重开真Run、坏件具名拒绝→恢复→再Run。

## 操作

←/→ 移动，空格/跳 = 一次接地跳，Enter（终局）= 新一局。集齐3枚晶片抵达
大门获胜；触碰敌人或坠入深渊失败。窗口为 1200×800 逻辑分辨率，相机12×8
跟随并夹界。
