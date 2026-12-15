# AutoLang Scripting 2.0 Zero-Rust UI + RPG Demo (`W2D-20`)

Self-contained playable Boss Encounter UI demo authored 100% in AutoLang (`.at`) + declarative JSON (`age.game2d/2` + `UiTree2d`):

- `ui/hud.json`: Adaptive `UiTree2d` overlay (`cozy_wood` theme) scaling across `1280x720` and `800x480`.
- `scripts/controller.at`: Node-attached `(ctx str) str` hooks (`on_node_ready`, `on_ui_cmd`, `on_sig_cmd`) driving `@export` `boss_hp` state, `ProgressBar` & `Label` updates, `sword_hit`/`potion_sip`/`victory_fanfare` SFX, tilemap mutation (`victory_chest`), and `boss_defeated` signal cascade.

Run via isolated single-PCK gate:
```powershell
python examples/2d/verify_w2d_20.py
```
