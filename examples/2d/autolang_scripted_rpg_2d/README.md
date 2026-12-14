# autolang_scripted_rpg_2d (Phase 4A / W2D-16 Demo)

Zero-Rust-runner 2D mini-RPG written purely in **AutoLang (`.at`) + JSON + PNG** and packaged into a single `.pck`:
- [`scripts/rules.at`](scripts/rules.at): movement normalization, triangle-wave shrine spirit patrol, rune unlock logic (`command 3`), and chest interaction logic (`command 2`).
- [`scripts/main.at`](scripts/main.at): exports `on_ready`, `on_update_dx`/`on_update_dy`, `on_sensor_enter`, `on_interact`, `on_npc_patrol_x`/`on_npc_patrol_y`, and `on_hud_score`.
- Booted from an empty directory with only `scripted_rpg.pck` via `age-2d-window --pck scripted_rpg.pck`.

Verify:
```powershell
python ..\verify_w2d_16.py --skip-chains
```
