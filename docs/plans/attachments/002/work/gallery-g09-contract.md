# PLAN-002 T-02：G09 消费合同与临时整链探针

日期：2026-10-29。绑定 PLAN-002 r1 / T-02。探针仅存在于本机 `D:/autostack/plan-artifacts/ag-examples/plan-002/t02-probe/`，不属于产品素材或提交内容。

## 已冻结的上游消费身份

- 独立 fresh consumer：`D:/autostack/plan-artifacts/ag-examples/plan-002/consumer-plan008-r2/experimental/autographics-auto-driver/`。`python tools/verify_source.py` 已通过，身份映射 1431 项、SDK 681 个文件，依赖闭包 479 个包、29 条本地路径边；T-01 的双路径复验与控制结果见 [`t01-unblocked-verification.md`](t01-unblocked-verification.md)。该 consumer 的 `research/plan004-identity.json` 文件 SHA-256：`f59502b49d40338e3b2c8b24f332afb449bca4ef06dcc0b60afab6be7d9cfdeb`；`Cargo.lock` SHA-256：`2b131d3dd33a968b43d53664cb8649d6c24225fa0f2c28c1add603be98a358db`。
- 使用隔离 target `D:/autostack/plan-artifacts/ag-examples/plan-002/target-g09-t02/` 构建，命令 `cargo build --locked --offline --bin autographics-authoring` 成功。runner `debug/autographics-authoring.exe` 为 86,521,344 bytes，SHA-256 `c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4`。本机 Windows stack 配置为 32 MiB，`RUST_MIN_STACK=16777216`。
- 公共 CLI 选择器确认值为 `sprites2d`。参数合同是 `--behavior-api sprites2d` 与 `--behavior <Auto文件>` 成对传入，可与 `--open <scene.agscene>` 同次启动；缺 `--behavior` 或非法 selector 会以 usage error 退出。没有执行窗口启动/点击自动化；上面是对真实 runner 的构建与 CLI 源码检查，运行探针走公开 `Storage`、`SourceSnapshot::from_bytes_for(..., Api::Sprites2V1)`、`Host`/Play、GPU SurfaceRuntime 像素读取。
- 临时消费项目按 scene/5 保存 PNG 注册表，随后通过 `Storage::load_project` 重开。临时自制图为 160×32 RGBA8、5 个 32×32 cell、246 bytes，PNG SHA-256 `0113f3e1484401cace8366f0f93e932496eff6c0fdd4c2ef895a4236bddd0f12`。解码 raw 上限实际 20,512 bytes（≤8 MiB）；图中含 3 px 全透明外框和 4 px、alpha=128 白带。T-02 实测了不透明颜色、透明外框、帧选择与 flip；半透明带的独立期望值/对照仍由 T-05 正式验收。

## 坐标、输入、tick 与 GPU ROI

- 临时 scene：角色 quad id=1，位置 `(2,0,0)`、scale `(0.8,1,1)`；地面 quad id=5，位置 `(15,-1,0)`、scale `(40,1,1)`。Auto 调 `ag_char_bind(1)`、`ag_char_solid(5)`、`ag_camera_follow_2d(1, 0, -4, 30, 12, 12, 8)`。角色初始底边与地面顶面相接；neutral 首 tick 后 y=0，保持 grounded。
- 输入 action 索引：0=left、1=right、2=jump。每次由暂停态发一个 neutral single step，再对指定输入发一步；角色主脚本的观察序列为 tick 1 grounded idle `(x=2,y=0,frame=0)`，tick 2 right `(x=2.0333333,frame=64,flip=false)`，tick 3 left `(x=2,frame=32,flip=true)`，tick 4 jump 上升 `(y=0.083333,frame=96)`，tick 38 fall `(y=1.429166,frame=128)`，tick 71 落地 idle `(y=0.002,frame=0)`。状态和位置均由实际 Play 输出读取，Auto 根据 action/垂直速度/grounded 自己选帧；Rust 只投递动作。
- Atlas `atlas-main.at` 在 tick 2 选择 x=32，`atlas-alt.at` 在相同 tick 选择 x=64，证明 cadence 参数改变实际 Auto 输出。两者输入 left 后均 `flip=true`。以 camera 投影后的角色中心 `c` 与 half-width `h=0.8×letterbox_scale_x×0.5` 为基准，采样 `c.x−0.55h`、`c.x+0.55h`；主脚本 RGB 分别为 `[24,200,220]` 与 `[24,220,24]`，alt 为 `[200,24,220]` 与 `[220,220,24]`。这些左右采样验证 flip 改 UV。
- 透明 ROI 为 `(c.x−0.90h,c.y)`，主/alt 均读到背景 `[39,48,56,255]`，没有采到不透明精灵边缘。期望值是 GPU 的实际 RGBA8 读数；T-05 另加 CPU alpha 合成 oracle、半透明像素、图层次序与对照变异。

## 价格与 API 边界

按真实 `api/behavior_motion_v5.at`、`api/character2d_v1.at`、`api/sprite2d_v1.at` 的 `_ag_cast_charge` 逐调用计价：`ag_char_move` = 1 wrapper + `ag_move_and_slide` 24 + 1 wrapper = 26；`ag_action_held`×2、`ag_action_pressed`×1、`ag_char_grounded`×1、`ag_sprite_frame`×1，各 1 credit，合计 31/32。额外一个 `ag_action_held` 后为 32，运行正常；再多一个成为 33，真实 Play 返回 error code 10 `QueryBudget` 并进入 Faulted，tick=0。T-02 程序把 Auto 源替换为控制变体，仅用于预算边界，不作为产品脚本。

## 复跑证据与未覆盖项

- 探针源 `t02-probe/src/main.rs` SHA-256 `32f1aaceb64e555feb8d7ae03114967143324465b5ea5781348ec9b137923531`；图像配方 `generate_probe_image.py` SHA-256 `22889a3093c1152a743ec0fdd1595e9eeb077570f66344aec49cf1563186caa8`。主/alt/character Auto 源 hash 分别为 `d3d7f008d4d69811e65bd8820960341b8199ebe659c8f5943bc0c49c47f25e60`、`a4bef5dde5495ad55e20a48c0143c62029d3d2b77b2703d4000ac157449cdb0c`、`390a1dcb333349e90b5af02a0b8b582a8448b1bb341cd58eb5946fcd3eff297f`。
- 通过命令：从该临时项目目录运行 `D:/autostack/plan-artifacts/ag-examples/plan-002/target-g09-t02/debug/plan002-t02-probe.exe`，exit 0。stdout/stderr 合并记录见本机 `t02-probe/probe-output.txt`，SHA-256 `b49c94774a71be13105b6c19a4845a0fb272f257a6617cf677582058b9167278`。
- T-02 已证明真实 consumer 可加载 scene/5 PNG、Auto profile/runner 选择有效、帧/flip/透明像素可观察、角色链满足 32-credit 限额。无窗口 UI、Pause/Stop/新 Run 用户操作、alpha 半透明/层序或正式素材许可验收；这些仍是后续 T-03/T-05/T-06 的工作。
