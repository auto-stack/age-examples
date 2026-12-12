# 3DGS Museum Hybrid (`3DGS × Mesh × Transmission`)

3D Gaussian Splatting 与传统网格混合渲染展馆切片：将 32,768 个经 4 趟 GPU Radix Sort 排序的各向异性高斯藏品（`splat3d`）置于共享 `Depth32Float` 深度的不透明大理石展台与遮挡石柱之间，叠加物理玻璃折射展柜（`transmissionMaterial3d`）、动态关键帧 Morph 雕像（`keyframeRig3d`）及 Clustered 展厅聚光灯（`clusteredLights3d`），三端（AV / AC / A2R）同像素输出。
