# PLAN-044 交付报告（W3-1 轨道 A 三例复刻）

本次交付完成 AGE Wave 3 首包 `W3-1` 对应的 3 个 Three.js r187 官方示例 AV 复刻，消费 `auto-ui/PLAN-186` 交付的 `age3d.large-scene-perf.v1` 引擎与前门契约，严格保持 `docs/design/threejs-r187-coverage.md`（SHA-256 `dbcb198074f435e33cd8b9e787092cb9f0512d58ccd255e0a38169e26ef1c90c`）未修改及 `r187_full_coverage_count = 0 / 621`。

## 示例与验证指标

| r187 条目 | 示例目录 | 实测关键指标（`verify_threejs_w3_1.py --controls`） |
|---|---|---|
| `#8 / webgl_batch_lod_bvh` | `examples/threejs/webgl_batch_lod_bvh` | 4,096 实例视锥剔除至 2,752 可见，3 级 LOD 合批 `draw_calls <= 6`；二元 AABB BVH 拾取访问 321 节点（vs 4,096 暴力） |
| `#37 / webgl_geometry_terrain_raycast` | `examples/threejs/webgl_geometry_terrain_raycast` | 72×72 fBm 地形双点击相距 `11.599` 米；`voxelChunk3d` 贪心网格压缩率 `87.5%`（536 → 67 quads），`SetVoxel` 体素+1并改变像素 |
| `#63 / webgpu_lights_clustered_city` | `examples/threejs/webgpu_lights_clustered_city` | 128 盏动态彩色点光源分箱着色，步进与减灯对照（128 vs 16）像素变化显著 |

## 回归与负控结果

- `verify_threejs_w3_1.py --controls`：5.082s 全绿（含 `gallery.py validate --all` `12 logical IDs, 22 subentries, 6 engine locks`、仓外中文+空格路径冷跑、`count: 257` 与非法 `lod_distances` 拒止保旧）。
- Wave 2 轨道 A 回归：`verify_threejs_w2_1.py --controls`（6.815s）、`verify_threejs_w2_2.py --controls`（6.734s）、`verify_threejs_w2_3.py --controls`（6.321s）全部通过，零退化。
