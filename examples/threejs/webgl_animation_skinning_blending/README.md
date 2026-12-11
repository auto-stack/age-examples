# 测绘员动作混合

原创双足测绘员的 Idle、Walk、Run 动作用九个关节。SetModelPose 可以独立选择混合目标与采样时间。

从示例仓根目录调用 PLAN-177 的 Windows 发行播放器。

```powershell
age-scene-player.exe examples/threejs/webgl_animation_skinning_blending/src webgl_animation_skinning_blending.png --particles-skinning --effects-command '{"command":"SetModelPose","id":"actor_mesh","clip":"Idle","blend_to":"Walk","blend_weight":0.5,"seconds":0.25}'
```

`--effects-json PATH` 可导出粒子或姿态检查数据。`--send Restart` 恢复场景初始姿态。

资产均为原创 CC0-1.0。清单记录每个文件的 SHA-256。使用纯 Python 标准库重新生成资产。

```powershell
python tools/generate_threejs_w2_3_assets.py --out 资产输出目录
```

[示例清单](example.json) · [r187 覆盖表](../../../docs/design/threejs-r187-coverage.md)
