# Three.js r187 的 W2-1 拾取与相机示例

五个 AV 示例使用 [AGE W2-1 拾取与相机接口](../../../../auto-ui/docs/specs/auto-graphics/raycasting-and-camera-controls.md)。源码、几何和颜色由 Auto 生成，项目入口为各示例的 `src/main.at`。`example.json` 固定上游 r187 编号、入口哈希和适用后端，r187 全覆盖计数保持 `0 / 621`。

| 示例 | 交互与场景 |
|---|---|
| [webgl_interactive_cubes](../../../examples/threejs/webgl_interactive_cubes/README.md) | 五个可拾取立方体。移动指针显示黄色悬停，点击保留红色选中。空白点击保持当前选择。 |
| [webgl_instancing_raycast](../../../examples/threejs/webgl_instancing_raycast/README.md) | 40 × 25 个球。事件索引对应实例颜色函数，整批保持一次 draw call。 |
| [misc_controls_orbit](../../../examples/threejs/misc_controls_orbit/README.md) | 四边锥阵列及 `exp2` 雾。按住鼠标拖动，滚轮缩放，俯仰限制为 -1.26 至 -0.08 弧度。 |
| [misc_controls_pointerlock](../../../examples/threejs/misc_controls_pointerlock/README.md) | 平台与箱体，左键捕获指针，Esc 释放，WASD 水平移动。碰撞、重力和跳跃由 W2-2 验收。 |
| [misc_controls_fly](../../../examples/threejs/misc_controls_fly/README.md) | 固定噪声小行星带。WASD 前后与平移，R/C 升降，Q/E 横滚，鼠标转向。 |

```powershell
python tools/verify_threejs_w2_1.py --backend av --controls --out <scope> --player-bin <age-scene-player.exe>
```

验证脚本通过实际播放器同时读取像素、拾取载荷与 GPU 统计。中心立方体的正面命中点为 `(0, 0, 0.75)`，800×600 切换到 1280×720 并使用 1.5 倍缩放后复核同一点。阵列中心球的零基索引为 500，前后帧的差异限定在其投影区域。相机见证包括零输入逐帧相等、Orbit 拖拽与缩放、极角钳位、指针锁定门控、FPS 和 Fly 的近景像素面积及 Follow 追踪。

非法相机模式与整数 `pickable` 会具名拒绝，保持已有输出。恢复合法源码后重放得到相同帧和相机见证。仓外中文空格路径重放与正常路径逐字节一致。Gallery 原有 `12 / 22 / 6` 计数与 Wave 1 三端验证命令在交付时复跑。
