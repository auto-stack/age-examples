# Plan 117: Phase 8C AGE Studio 5.0 WYSIWYG End-to-End Verification

- **Engine Dependency**: `auto-ui` `PLAN-255` (`4d0a8cf1`) — Studio 5.0 UI Layout Editor, Asset Browser, Live Debug Overlays, Web+PCK Exporter.
- **Target Repo**: `age-examples` (`examples/2d/verify_p8c.py`)

## Deliverables
1. `examples/2d/verify_p8c.py`:
   - Stages Pure-Auto `games/windrest-haven/` runtime files into a clean temporary directory.
   - Drives `age-2d-studio.exe`: `ScanAssets` -> Debug Overlays (`colliders`, `navmesh`, `lights`, `gizmos`) -> `LoadUiTree` / `AddUiChild` / `MoveUiNode` / `SaveUiTree` -> `ExportWebBundle` (`game.pck`, `manifest.json`, `index.html`).
   - Verifies ZERO `.rs`/`Cargo.toml`/`.exe` in `manifest.json`, boots `out_web/game.pck` directly via `age-2d-window.exe --pck`, captures 4x 1280x720 PNGs (`p8c_01_assets_browser.png`, `p8c_02_debug_overlays.png`, `p8c_03_ui_wysiwyg_editor.png`, `p8c_04_exported_pck_play.png`), and chains `verify_p8b.py`, `verify_p8a.py`, and `verify_p7c.py`.
2. Visual inspection of all 4 PNGs via `read_file`, archive plan, merge `--no-ff`, and post-merge full-chain run on `master`.

## Verification Results (Completed)
- `verify_p8c.py --auto-ui d:\autostack\auto-ui`: **ALL GATES PASSED** (`assets_scanned=47`, `ui_nodes=159`, `web_bundle=3` files [`game.pck`, `manifest.json`, `index.html`], 4x 1280x720 distinct PNGs, Studio-edited `S5` UI badge verified live in booted `game.pck`, plus full regression chain `verify_p8b.py`, `verify_p8a.py`, `verify_p7c.py`).
- Visual inspection of all 4 PNGs (`p8c_01_assets_browser.png` .. `p8c_04_exported_pck_play.png`) via `read_file` verified all 4 studio dock panes + center viewport, live WYSIWYG UI boxes, yellow selection highlight, and live `S5` badge in runtime.
