# 点云与相机朝向精灵

Orbit 相机观察 1024 个同一纹理的 Billboard，固定种子保留粒子身份。

从示例仓根目录调用 PLAN-177 的 Windows 发行播放器。

```powershell
age-scene-player.exe examples/threejs/webgl_points_billboards/src webgl_points_billboards.png --particles-skinning --look 523.5988,0 --step 0.1
```

`--effects-json PATH` 可导出粒子或姿态检查数据。`--send Restart` 恢复场景初始姿态。

资产均为原创 CC0-1.0。清单记录每个文件的 SHA-256。使用纯 Python 标准库重新生成资产。

```powershell
python tools/generate_threejs_w2_3_assets.py --out 资产输出目录
```

[示例清单](example.json) · [r187 覆盖表](../../../docs/design/threejs-r187-coverage.md)
