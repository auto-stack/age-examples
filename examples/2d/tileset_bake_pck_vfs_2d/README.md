# tileset_bake_pck_vfs_2d (W2D-15 Gate Demo)

Demonstrates AGE 2D Wave 2D-15 capabilities:
1. **Multi-atlas `TileSetV2`** (`stone` + `gold`) with baked `physics_polygons`, `nav_polygons`, `occluder_polygons`, `TileAlternative` variants (`flip_h`, `transpose`, `modulate`), and `ScenesCollectionSource` (`torch.prefab.json`).
2. **`age-2d-studio` 3.0** interactive viewport pan/zoom/snap, hit-picking (`viewport_pick`), pointer gizmo drag (`drag_gizmo`), `.scene2d.json` round-trip, debug overlay capture, and `.pck` packaging (`export_pck`).
3. **Isolated single-file launch** via `age-2d-window --pck demo_bundle.pck` from an empty directory with zero loose assets on disk (`PckAssetSource`).

Verify:
```powershell
python ..\verify_w2d_15.py --skip-chains
```
