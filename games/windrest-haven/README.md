# 《风栖桃源》（Windrest Haven）

基于 **AGE (`agp::render2d::oblique2d`)** 与 **ACE AutoVM (`ace-core` / `ace-lowering` / `ace-av-core`)** 的国风高像素 3/4 斜俯视角村落展示工程。

## 画面与技术特色

- **AGE 公共 3/4 斜俯视角管线**：消费 `auto-ui` 的 `agp::render2d::oblique2d`（`Oblique2dRenderer` + `SpriteAnimClip`），支持四通道渲染（`Ground` → `Overlays` → `Y-Sorted Entities` → `Atmosphere`）与 `2048×2048` 锐利像素图集。
- **真实 ACE AutoVM 驱动**：`src/{village,crops,farmer,main}.at` 由原生宿主在启动时实时通过 `compile_age_package` → `lower_checked_owned` → `verify_mir` → `encode_abc` → `verify_abc` 编译为字节码，在 `ace_av_core::execute_entry` 上驱动移动、朝向、4 拍行走动画、播种/浇水/采摘动作动画、村长交谈动画与作物生长交互。
- **完整 5 套角色动作与特效动画**：走动（4 向 9 帧跨步摆臂）、播种（弯腰撒种 + 金色谷种抛洒粒子）、浇水（木勺倾水 + 碧蓝水花飞溅粒子）、采摘（弯腰挥镰 + 高举金黄稻束 + 升起稻穗与星芒粒子）、村长交谈（主角与村长双帧对话动作 + 跳动气泡 `...` + 江南宣纸中文对话框逐字显示）。
- **江南音乐、分材质音效与对话语音（`agp::audio`）**：基于 AGE 引擎 `agp::audio::AudioEngine`（`kira 0.9`），播放 125 BPM 轻快欢愉的江南丝竹春日配乐（`bgm_village.wav`），按草地/青石板/木桥触发差异化脚步声、播种/浇水/采摘/昼夜风铃音效，以及村长 3 句自然温厚老者男声中文配音（`voice_elder_{0..2}.mp3`，播放时自动压低背景音乐 ducking）。
- **零 Python 原生启动**：直接双击 `WindRestHaven.exe`、`launch.cmd` 或 `cargo run --release` 启动窗口。

## 操作说明

- `W / A / S / D` 或方向键（或 Xbox 手柄左摇杆 / 十字键）：8 向移动（支持墙体与溪流滑移碰撞）
- `1–9` / 鼠标滚轮（或手柄 `LB / RB`）：切换 1–9 随手物品栏（锄头 / 水壶 / 灵石镐 / 稻种 / 茶种 / 玉萝卜种 / 桃莓种）
- `Tab` / `I`（或手柄 `Y`）：打开 / 关闭 27 格可视化行囊面板（附带 `Tween2D` 弹性弹出，左键点击两格互换整理）
- `Space` / `E`（或手柄 `A`）：与村长/NPC 交谈、开垦/播种/浇水/采摘（带 120ms 输入缓冲与 `Tween2D` 作物弹跳）、靠近农舍木床睡眠、靠近商店柜台买种
- `J` / `Left Shift`（或手柄 `B`）：跳跃（2.5D 高度轴 + 120ms 输入缓冲，可跃过竹篱笆与矿洞深涧）
- `X`（或手柄 `X`）：灵石矿洞挥镐/攻击（挖矿与战斗）
- `C / G`：制作米糕（`craft_rice_cake`）/ 锻造灵石锭（`craft_spirit_ingot`）
- `B`：放入出货箱；`N`：过夜睡眠结算（推进季节/天气并雨天自动浇水）
- `P / O`：买入稻种 / 卖出灵矿
- `V`：演示切换四季与天气；走进农舍/杂货铺/矿洞大门或路边自动切图（带 `AnimationPlayer2D` 幕布淡入淡出），也可按 `F1–F5` 快速直达 5 大场景
- `K / L`：Save v2 原子存档 / 校验读档
- `T`（或手柄 `Back`）：切换 **晨光（Morning） / 暮色（Dusk）** 光照氛围
- `F6`：实时热重载 `src/*.at` 逻辑脚本与 `assets/input_map.json`（保留当前位置、场景、金币与背包状态）
- `M`：静音 / 恢复全部音乐、音效与语音
- `F12`：保存当前窗口截图
- `Esc`：关闭面板 / 对话，或退出游戏

## 快速运行（零 Python）

```powershell
# 方式 1：直接启动原生可执行文件
.\games\windrest-haven\WindRestHaven.exe

# 方式 2：通过 launch.cmd 或 cargo 直接运行
.\games\windrest-haven\launch.cmd
cargo run --release --manifest-path games/windrest-haven/runner/Cargo.toml -- --window

# 运行单元测试（含 .at 源码变异验证）
cargo test --manifest-path games/windrest-haven/runner/Cargo.toml
```
