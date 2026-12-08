---
plan_id: PLAN-032
status: done
feature_name: 风栖桃源（Windrest Haven）国风高像素村落展示工程
author: [Antigravity]
created_at: 2026-12-08
updated_at: 2026-12-08
design_doc: docs/design/games/fengqi-haven.md
---

# PLAN-032：《风栖桃源》（Windrest Haven）国风高像素村落展示工程

## 1. 目标

在 `games/fengqi-haven/` 建立独立的国风高像素 3/4 斜俯视角村落展示工程，采用 AI 生成像素素材 + 确定性图集打包 + AGE（`agp` wgpu）四通道 Y-Sort 渲染，输出 4 张 `1280×720` 实机截图并支持 `--window` 交互游玩。不修改 `games/farming/`（PLAN-029）或 `auto-ui`。

## 2. 执行任务

- [x] T-01：创建独立 worktree `plan-032`、设计文档 `docs/design/games/fengqi-haven.md` 与本计划
- [x] T-02：并行生成 6 组国风高像素原始素材（地面、农舍、茶亭、植物、道具作物、角色）与 9 帧行走动画图集并人工目视复核
- [x] T-03：编写 `tools/pack_assets.py`，完成边框连通去背、去溢色、像素网格对齐并打包 `terrain.png` / `structures.png` / `props.png` / `actors.png` 与 `atlas.manifest.json`
- [x] T-04：编写 `tools/build_map.py`（36×26 江南稻村地图）、声明式 Auto 源码 `src/*.at` 与 `game.json`
- [x] T-05：实现 `runner/`（消费 `agp::render2d::oblique2d` 四通道 Y-Sort 渲染 + `ace-core`/`ace-lowering`/`ace-av-core` 实时 AutoVM 执行 `src/*.at` + 零 Python 原生启动 `FengqiHaven.exe`）
- [x] T-06：运行单元测试（6/6 通过，含 `.at` 速度变异测试）、采集 `1280×720` 实机截图与行走动画对比图并目视验收

## 3. 验收门禁

1. `cargo test` 全绿（地图加载、Y-Sort 排序、碰撞滑移、播种→浇水→收获状态机）。
2. 4 张 `1280×720` 实机截图（`fengqi_homestead.png`、`fengqi_bridge_teahouse.png`、`fengqi_ysort_occlusion.png`、`fengqi_dusk_lanterns.png`）全部经视觉核验清晰无误。
3. `games/farming/` 与 `d:/autostack/auto-ui` 零改动。

## 后续扩展：完整 5 套动作与交谈动画（已验证）
- 新增 `assets/actors.png` (`512×512`) 10 帧动作/交谈精灵：`farmer_plant_0..1`、`farmer_water_0..1`、`farmer_harvest_0..1`、`farmer_talk_0..1`、`elder_talk_0..1`。
- 新增 `assets/ui.png` (`512×512`) 粒子与中文对话 UI：`fx_seed`、`fx_water_drop`、`fx_harvest_sparkle`、`fx_rice_popup`、`bubble_talk_0..2`、`dialogue_box`、`dialogue_line_0..2`。
- `src/{crops,farmer,main}.at` 新增 `interact_action_kind`、`action_duration_ms`、`action_frame_idx`、`npc_talk_frame_idx`、`bubble_dot_frame`，由 ACE AutoVM 实时驱动。
- 8 项单元测试全部通过（含 `farming_actions_trigger_timed_animations_and_particles` 与 `elder_conversation_animates_and_advances_dialogue`），`FengqiHaven.exe` 实机截屏验证通过。

## 后续扩展：完整游戏音频与村长中文语音（已验证）
- 引擎侧在 `auto-ui` (`PLAN-156`) 新增公共模块 `agp::audio::AudioEngine`（`kira 0.9.6`），支持循环 BGM、One-Shot SFX、语音通道（自动 BGM ducking）、`M` 键静音与无音频设备安全降级。
- `tools/build_audio.py` 生成 23.04 秒无缝循环 125 BPM 轻快欢愉的江南丝竹春日配乐 `bgm_village.wav`（中阮节奏低音 + 扬琴八分音符琶音 + 梆子/小堂鼓轻快节奏 + 竹笛/古筝主旋律）及 8 个动作/材质音效。
- 村长 3 句中文对话配音升级为自然温厚老者男声 `assets/audio/voice_elder_{0,1,2}.mp3`（`zh-CN-YunjianNeural`，`rate=+5%`, `pitch=-12Hz`）。
- 全部 10 项 `fengqi-haven-runner` 单元测试（含 `voice_elder_{0..2}.mp3` 实文件解码与 `agp::audio` 播放验证）均通过。
