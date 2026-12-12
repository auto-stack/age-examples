# Voxel Sunlit Sandbox (`Stage 4`)

光影体素沙盒切片：结合 Greedy Meshing 与顶点体素 AO（`voxelChunk3d` + `SetVoxel` 实时建造/挖掘）、Clustered 集群火把光源（`clusteredLights3d`）、动态 WGSL 湖面着色器（`customMaterial3d` `water`）以及天空盒/高度雾/ACES Bloom 后处理，三端（AV / AC / A2R）同像素输出。
