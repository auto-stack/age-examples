# Plan 113: WindRest Haven Wave P7-B — Living Town (NPC Schedules, Portrait Dialogue, Gifting, Shop & Quests)

- **Wave**: `P7-B` (`P7-A` merged at `caa29a6`)
- **Target Repo**: `age-examples` (`games/windrest-haven/`, `examples/2d/verify_p7b.py`)
- **Zero-Rust Constraint**: 100% Pure AutoLang `.at` scripts + JSON data + `.pck` booted on generic `age-2d-window.exe`.

## Checklist
1. `tools/sync_auto_zones.py`:
   - Replace static town/shop NPC props with 4 live `NpcAgent`s (`elder_li`, `blacksmith_shi`, `herbalist_liu`, `merchant_su`) having daily `schedule` entries across `qingxi_town` and `shop_interior`.
   - Configure `npc_friendships` (loved/liked gifts + `actors.png` portrait rects), branching `dialogues` (`SetFlag`, `FriendshipDelta`, `GiveItem`), `shop_catalog`, and 3 village `quests`.
   - Register `scripts/town_ctrl.at` in `auto_scripts.node_scripts`.
2. `ui/windrest_hud.json` & `scripts/*.at`:
   - Add `panel_dialogue` (with `dlg_portrait` `TextureRect`, `dlg_speaker`, `dlg_text`, `b_dlg_0`, `b_dlg_1`, `b_dlg_gift`), `panel_shop`, and `panel_quests`.
   - Wire `town_ctrl.at`, `world_ctrl.at`, and `ui_ctrl.at` for NPC dialogue choices, gifting, shop buy/sell, and quest advance/claim.
3. Verification Gate (`examples/2d/verify_p7b.py`):
   - `sync_auto_zones.py --check`, Zero-Rust `.pck` export & isolated `age-2d-window.exe --pck`.
   - Verify NPC walking patrol along A* grid, portrait dialogue + choice effects (`dialogue_flags`), daily gifting (`npc_hearts >= 1`), shop buy & sell, and quest completion + gold claim.
   - Capture 5 screenshots (`p7b_01..05.png`) and visually inspect ALL 5 via `read_file`.
## Verification Outcome
- `verify_p7b.py`: **PASS** (`elder_pos=[8.5, 11.5], dlg=2, hearts=1, shop=2, quests=2/3, gold=720`, 5 distinct 1280x720 PNGs visually verified via `read_file`).
- Chained `verify_p7a.py --skip-chains`: **PASS**.
