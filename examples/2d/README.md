# AGE 2D 能力示例集（`examples/2d/`）

本目录收录 AGE 2D 引擎各核心能力的独立、离线、可自动化验证的示例工程（轨道 A）：

| 示例 | 验证能力 | 入口文件 |
|---|---|---|
| `tilemap_square_dynamic` | 3/4 斜俯视角多图层（`Ground`/`Overlay`/`YSort`/`Canopy`）、动态改图与动画水体 | [project.json](tilemap_square_dynamic/project.json) |
| `tilemap_isometric` | 2:1 菱形等距投影、精确鼠标格点拾取与等距深度排序 | [project.json](tilemap_isometric/project.json) |
| `autotile_terrain` | 4-bit（16 格栅栏）+ 8-bit Minimal Blob（47 格耕地）+ Terrain 自动拼接 | [project.json](autotile_terrain/project.json) |

## 生成资产与运行回归

```powershell
# 重新生成确定性离线像素图集与示例工程配置
python examples/2d/tools/make_2d_assets.py

# 运行 W2D-1A 自动化回归门禁
python examples/2d/verify_w2d_1a.py
```
