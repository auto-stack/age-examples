# W2-3 Three.js 粒子与蒙皮示例

四个轨道 A 示例固定消费 `IF-AGE-GFX-AV/W2-3`，通过 `age-scene-player --particles-skinning` 运行。冻结 r187 覆盖清单声明 `0 / 621` 完整覆盖。

| 示例 | 作者行为 | 验收 |
|---|---|---|
| [webgl_points_billboards](../../../examples/threejs/webgl_points_billboards/README.md) | 固定种子的 1024 个星形 Billboard，Orbit 绕目标转过 90°。 | 两帧均为一次绘制。两帧独立可见的精灵的宽高比最多为 1.5，像素覆盖至少占裁片面积的 45%。每帧超过 300 个，连通分量面积中位数为 5 至 12 像素。 |
| [webgpu_particles](../../../examples/threejs/webgpu_particles/README.md) | 加色火花和 Alpha 烟羽共用 HDR Bloom 与深度。 | 在 0.2 秒和 1.2 秒，两发射器中位高度各增加超过 0.35 米。火花缩小、烟羽扩大，中位尺寸各变化超过 0.04 米，透明度和加权亮度逐渐衰减。后一帧重复运行的检查数据与 PNG 完全一致。关闭 Bloom 保持粒子状态，产生可见亮度差，开启时更亮。 |
| [webgl_animation_skinning_blending](../../../examples/threejs/webgl_animation_skinning_blending/README.md) | 九关节双足测绘员具有 Idle、Walk、Run。显式姿态命令控制混合目标、权重和相位。 | 固定相位 0.25 秒，将 Idle 到 Walk 的权重设为 0、0.5、1。中间权重改变超过 400 个四肢区域像素，全权重覆盖更多，两档混合像素差均位于四肢裁片 x=195..285、y=105..235，三种姿态都保留九个有限且单位尺度的关节矩阵。Run 产生独立画面。 |
| [webgl_animation_skinning_morph](../../../examples/threejs/webgl_animation_skinning_morph/README.md) | 九关节机械体的骨骼动画与 Expansion 外壳变形叠加。 | 在同一姿态与关节矩阵下，显式权重 0→1 改变至少 700 个头部或上躯干像素，差异限定在 x=200..280、y=70..170。作者设置 `time_scale: 0.0` 后，额外推进 1.2 秒产生相同 PNG 和见证。 |

原画面的外部人物、机器人和精灵贴图由原创资产替代。生成器 `tools/generate_threejs_w2_3_assets.py --out <目录>` 仅使用 Python 标准库。透明精灵为 48×48 RGBA，采用程序化径向弱化及形态纹理。双足与机械体由程序化刚性加权网格、逆绑定矩阵及局部关节动画组成。两个 GLB 各有九个关节、三个材质和三个动作片段。机械体另含一个外壳变形目标。五个资产均按 CC0-1.0 提供，生成配方与 SHA-256 可在各示例清单回读。

`python tools/verify_threejs_w2_3.py --backend av --controls --out <目录>` 重生成全部资产并核对冻版清单。容量 16385、目标计数不符与缺失 GLB 具名拒绝，分别在已有成功 PNG、effects、stats 和 camera 输出上核对全部哈希。仓外中文及空格路径的模型回放得到相同的四类产物。独立核对完整命令须在 10 秒内完成。

[路线图](../../../../auto-ui/docs/design/autographics/age-3d-enhancement-roadmap.md) · [r187 覆盖表](../../design/threejs-r187-coverage.md)
