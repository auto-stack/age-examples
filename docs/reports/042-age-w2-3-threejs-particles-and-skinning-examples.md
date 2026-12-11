# PLAN-042 r1 交付报告

四个 Three.js r187 样例已接入 `IF-AGE-GFX-AV/W2-3`。作者资产包含三张程序化粒子贴图与两件九关节 GLB。五件资产均为原创 CC0-1.0，可用 Python 标准库逐字节重生成。r187 完整覆盖计数保持 `0 / 621`。

| 场景 | 发行复验 |
|---|---|
| Billboard | 90° 轨迹前后均为 1024 个实例、一次绘制。长宽与面积约束下识别出 521／582 个精灵，中位面积为 8 像素。 |
| 火花与烟羽 | 两个发射器在 1.2 秒的中位高度均高于 0.2 秒，火花缩小、烟羽扩大。亮度下降，两次 1.2 秒回放文件一致。关闭 Bloom 时粒子状态不变且像素更暗。 |
| 测绘员动作 | 同一相位的半混合与全混合分别改变 1194 和 1931 个四肢区域像素，保留 9 个关节。 |
| 机械体变形 | Expansion 在头部与上躯干改变 1595 个像素，保持关节矩阵。冻结时间和中文空格冷跑的四类记录逐字节一致。 |

三项负控分别提交超容量粒子、错误的 Morph 权重数量和缺少 GLB 的项目。拒绝保留 PNG、effects、stats 和 camera 四类已发布文件。首轮审查的形状与裁片缺口已通过独立复审。

审定实施提交 `149547d8e7e7b9984aa29e3970398eeb55c8f9c4`，主线快进至 `b09a86eeb1c75f61f9b99048e657fc74deb0c0da`，规范 Git blob 为 `8d7df731e215b1ba008322312530b4328377ec1f`。

Windows 发行播放器 SHA-256 为 `1B30A32983BD4FCDF5834F02CA82A856305FA9B43684A59BA24E240D11D4AA51`，窗口 SHA-256 为 `63E226B6F1F7530109F8123D04394D2F3BDC10B7E7CAB44140FCF5A34507EAAC`。

修复版完整验证耗时 5.746 秒，主线复跑耗时 5.209 秒。W2-1 通过 8.174 秒，W2-2 通过 7.380 秒，Wave 1 全门通过 209.045 秒。Gallery 主线复跑通过 1.069 秒，保持 12 个逻辑项、22 个子项和 6 个引擎锁。

[示例规范](../specs/auto-graphics/threejs-w2-3-particles-skinning.md) · [独立复审](../reviews/042-age-w2-3-threejs-particles-and-skinning-examples.md) · [归档计划](../plans/archived/042-age-w2-3-threejs-particles-and-skinning-examples.md)
