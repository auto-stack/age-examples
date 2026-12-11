# 机器人姿态与外壳变形

原创机械体的骨骼动作与一个 Expansion Morph Target 同时作用于模型。作者的 time_scale=0.0 固定动作时间。

从示例仓根目录调用 PLAN-177 的 Windows 发行播放器。

```powershell
age-scene-player.exe examples/threejs/webgl_animation_skinning_morph/src webgl_animation_skinning_morph.png --particles-skinning --effects-command '{"command":"SetModelPose","id":"actor_mesh","clip":"Idle","blend_to":"Run","blend_weight":0.5,"morph_weights":[1.0],"seconds":0.25}'
```

`--effects-json PATH` 可导出粒子或姿态检查数据。`--send Restart` 恢复场景初始姿态。

资产均为原创 CC0-1.0。清单记录每个文件的 SHA-256。使用纯 Python 标准库重新生成资产。

```powershell
python tools/generate_threejs_w2_3_assets.py --out 资产输出目录
```

[示例清单](example.json) · [r187 覆盖表](../../../docs/design/threejs-r187-coverage.md)
