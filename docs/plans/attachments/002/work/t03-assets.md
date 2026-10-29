# PLAN-002 T-03：G09 自制素材与项目骨架

日期：2026-10-29。绑定 PLAN-002 r1 / T-03。两份 PNG 与许可/配方进入唯一实施树；只在本机 plan-artifacts 运行过复验探针，没有复制截图或构建产物进仓。

## 两种自制 PNG

| 用途 | 原始 PNG SHA-256 | 字节 | 尺寸/格式 | 解码 raw bytes | 帧表 |
|---|---|---:|---|---:|---|
| atlas | `95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1` | 258 | 96×32 RGBA8 | 12,320 | x=0 ruby/cobalt；32 amber/cyan；64 magenta/violet；每格32×32 |
| character | `8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df` | 735 | 160×32 RGBA8 | 20,512 | x=0 idle；32 run-a；64 run-b；96 jump；128 fall；每格32×32 |

两图压缩前合计 993 bytes，PNG 解码 RGBA 合计 32,768 bytes（zlib 扫描线数据含每行滤镜字节为 32,832 bytes），远低于计划 1 MiB 素材目标。均为 PNG RGBA8、8-bit、非交错，atlas alpha 值为 0/128/255，character 为 0/255。逐 cell 掩码各不相同；character 五帧各有独立轮廓。图集保留2 px透明边缘和白色 alpha=128 高光带。

生成配方在 `examples/g09-sprites-and-frames/source/`：Python 3.14.2 标准库、PNG filter 0、zlib level 9。`generate_atlas.py` SHA-256 `e37e28385c19ec4076a7ed383ed92366f57338def5a9ada58a6ca50afa652d45`；`generate_character.py` `5d5b9fc60f9a9dbde928fc0b559da541e7d959756042944e37749fe45e0f785e`；共同 `png_writer.py` `61581292ef6816b2673dbbb05b153b16a6d29337971febaa2825ade622141541`。两脚本在不同输出文件复生后分别与入库 PNG byte-for-byte/SHA 一致。

每图有 `assets/asset-manifest.json`，记录原始PNG SHA/字节/尺寸/色型、frame rect、creator、source路径及生成器和helper源码 SHA。完整 CC0 1.0 Universal 法律文本与该资产来源/制作信息在 `licenses/<png-sha>.LICENSE`：atlas 7,916 bytes，SHA-256 `96b0fc88e7041cdc1f5e0deb0b822201807b7474eb9eee4aa2ca244a868bc531`；character 7,917 bytes，SHA-256 `f7b1ca96d359bf845619932cba93915e1a6af9b8092f2d9130de0aa874051e95`。许可文本取自[Creative Commons 官方 CC0 法律文本](https://creativecommons.org/publicdomain/zero/1.0/legalcode.txt)；素材由配方从空白像素画布生成，没有第三方图像、字体或调色板。

## 两个独立 scene/5 项目

- `examples/g09-sprites-and-frames/atlas/`：asset hash PNG、资产清单、scene/5、`main.at` 与 `main-alt.at`。场景角色 id=1、floor id=5、跟随相机；Auto按 action 翻向、固定 tick 更新三格。Alt 只改 cadence。
- `examples/g09-sprites-and-frames/character/`：独立的第二份 hash PNG、清单、scene/5、Auto main/alt。角色 quad id=1、地面 id=5、墙 id=6、低平台 id=7、跟随相机；Auto调用 action、`ag_char_move` 与其结果 token 的 `ag_char_grounded`，再用一次 `ag_sprite_frame` 选择 idle/run-a/run-b/jump/fall；Alt 只改 grounded run cadence。
- 两个项目的 scene `assets[]` 与 sprite binding 均指向各自实际 PNG SHA。T-03 未建立 `example.json`/catalog/锁，也不把任何入口标成 Ready；路由与严格验收在 T-04..T-06。

## 实际消费烟测

把产品 `main.at` 和 `main-alt.at` 的字节复制到独立 artifact probe，再由固定 fresh consumer 的公开 `Storage::load_project` 加载这两个产品 scene/PNG；通过 `SourceSnapshot::from_bytes_for(..., Api::Sprites2V1)`、Host/Play、离屏 GPU SurfaceRuntime 读 ROI，没有构造替代产品scene、没有窗口/UI自动化。命令 `cargo run --locked --offline`，隔离 `CARGO_TARGET_DIR=D:/autostack/plan-artifacts/ag-examples/plan-002/target-g09-t02`，exit 0。

```
atlas tick=2 frame_x=32 flip=true left=[28,176,204,255] right=[246,104,32,255] transparent_border=[39,48,56,255]
atlas-alt tick=2 frame_x=64 flip=true left=[132,56,214,255] right=[224,52,126,255] transparent_border=[39,48,56,255]
character 31-credit: idle tick1 x=2/y=0; right tick2 x=2.0333333/frame64; left tick3 x=2/frame32/flip; jump tick4 y=0.083333/frame96; fall tick38 y=1.429166/frame128; landed tick71 y=0.002/frame0
budget 32: Paused, tick1, no error; budget 33: Faulted, tick0, QueryBudget error code 10
```

完整本地运行输出在 `D:/autostack/plan-artifacts/ag-examples/plan-002/t03-probe/probe-output.txt`，SHA-256 `4786065b0853ce92e04f39b1ca75d1a4845e25387a75caace5eba0b6b697b0e8`；probe 源 SHA-256 `e05bd2f92555eca8e4fda5335aef7174731d270a6cfe227d2b7a1cf32d8c0ab4`。源使用实际项目脚本与场景。初次用临时探针旧色值比对正式atlas导致 oracle 失败；将 oracle 更新为由已核对源像素推导的正式颜色后，未改产品内容的完整复跑 exit 0。

T-03 交付完成；生命周期、alpha 高光独立ROI/CPU合成、图层、墙/平台碰撞不变性与失败/恢复仍未验收，留给 T-04/T-05。`examples/` 和 `licenses/` 是目前唯一受影响的产品目录；引擎/SDK/runner源码、catalog、旧示例/旧锁未改。
