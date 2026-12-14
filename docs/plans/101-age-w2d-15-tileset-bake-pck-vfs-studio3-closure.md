# PLAN-101: AGE Wave 2D-15 — TileSet v2 Baking, `.pck` VFS & Studio 3.0 Closure

> **Owner**: `age-examples` (`examples/2d/tileset_bake_pck_vfs_2d`, `games/windrest-haven`)  
> **Phase / Design**: Phase 3 Wave 5 (`W2D-15`), paired with engine `auto-ui` `PLAN-239`  
> **Worktree**: `D:\autostack\age-examples-w2d15` (`branch: plan-101-w2d15`)  
> **Status**: `IN_PROGRESS`

---

## 1. Objectives

1. **Track A (`examples/2d/tileset_bake_pck_vfs_2d/`)**:
   - Multi-atlas TileSet v2 (`atlas_stone.png`, `atlas_gold.png`) with baked `physics_polygons`, `nav_polygons`, `occluder_polygons`, `TileAlternative` variants (`flip_h`, `transpose`, `modulate`), and `ScenesCollectionSource` (`torch.prefab.json`).
   - `studio_script.json` exercising Studio 3.0 interactive viewport (`ViewportPanZoom`, `ViewportPick`, `DragGizmo`), debug overlay (`CaptureDebugOverlay`), `.scene2d.json` round-trip (`SaveScene2d`/`LoadScene2d`), and `.pck` packaging (`ExportPck`).
   - Isolated `.pck` boot via `age-2d-window --pck` from an empty directory with zero loose assets on disk.
2. **Track B (`games/windrest-haven/runner/src/world.rs`)**:
   - Wire `agp::assets::{AssetSource, DirAssetSource}` (`World::load_asset_bytes_via_vfs` + `World::load` reading manifest/map/tileset via `DirAssetSource`).
   - Add `#[cfg(test)]` TileSet v2 baking / `TileAlternative` / `ScenesCollectionSource` integration + **+4 unit tests** (`>= 73/73`, 0 compiler warnings).
3. **Grand Gate (`examples/2d/verify_w2d_15.py`)**:
   - Execute `age-2d-studio.exe` on a clean temporary copy of the demo, run `age-2d-window.exe --pck` in an isolated temp directory containing only the packed `.pck`, run WindRest Haven tests + zero-warning `--release` build, visually inspect all 3 PNGs via `read_file`.

## 2. Acceptance Checklist

- [ ] `verify_w2d_15.py` passes cleanly (`vfs_source_kind == "pck"`, baked polygons >= 2, `scene_tile_instances >= 1`, Studio 3.0 + isolated `--pck` PNGs non-blank & distinct).
- [ ] `windrest-haven-runner` passes `>= 73/73` unit tests with 0 warnings.
- [ ] All 3 PNGs visually verified via `read_file`.
- [ ] `PLAN-101` archived & merged `--no-ff` to `master`, `WindRestHaven.exe` synced, worktree cleaned up.
