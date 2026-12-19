# Plan 145: WindRest Haven — 国风竹简/宣纸木雕风 UI、物品详情卡、体力/血量双竖条与可食用道具闭环

> **Status**: Done
> **Repo**: `D:\autostack\age-examples` (`plan-145`)

## Deliverables
1. **HD Pixel-Art Bamboo-Scroll / Xuan-Paper Carved-Wood UI Skin (`games/windrest-haven/tools/build_bamboo_ui_skin.py`, `assets/ui_bamboo_scroll.png`)**:
   - `512×256` RGBA NinePatch atlas: rosewood/bamboo carved scroll with golden `回纹` corner ornaments, inner xuan-paper detail card, bamboo-slip buttons, cinnabar-gold active seal button, recessed/gilded item slots, and **hollow vertical bamboo-joint meter tube frame**.
2. **Rich Consumable Item Catalog (`games/windrest-haven/project.json`)**:
   - Registered `extra_atlases.ui_bamboo` and set `initial_hp: 120`.
   - Upgraded 22 items with Chinese names, `category`, `description`, `buy_price`, and quality-scaled `consumable` effects (`peach_berry`: +28/+18, `jade_radish`: +18/+10, `fresh_egg`: +16/+10, `fresh_milk`: +32/+20, `bamboo_tea_cake`: +55/+35 + speed_boost, `artisan_cheese`: +45/+30, `osmanthus_tea`: +40/+22 + farming_yield).
   - Placed `peach_berry` (x3, gold) at hotbar slot 8 (`index 7`) and `bamboo_tea_cake` (x1, normal) at hotbar slot 9 (`index 8`).
3. **Redesigned HUD, Vertical Vitals Dock & Backpack Detail Card (`ui/windrest_hud.json`, `scripts/{world,ui,adventure}_ctrl.at`)**:
   - Bottom-right Stardew-style vertical bamboo-joint Stamina (`体`) + HP (`命`) meters bound directly to engine values.
   - Split `9×3` backpack (`bag_sel_0..26`) + right xuan-paper Item Detail Card (`item_detail_icon`, `item_detail_name`, `item_detail_meta`, `item_detail_stats`, `item_detail_desc`, `btn_item_use`, `act_to_hotbar`, `act_ship_selected`).
   - Replaced hardcoded `ui_set_progress|stamina_bar|92` with real `add_stamina` / `sync_vitals_ui` across hoe/plant/water/harvest/mine/fish/attack.
   - Wired `U`/right-click (`key_use_item`) to eat held food directly from the hotbar.

## Verification
- Visual inspection of 4 self-boot screenshots (`01_hud_vitals.png`, `02_backpack_peach_detail.png`, `02b_drained_vitals.png`, `03_after_eat_peach.png`) confirmed:
  - Bamboo-joint vertical Stamina (`体 100` -> `体 60` -> `体 100`) and HP (`命 120`) tubes render cleanly with zero clipping.
  - Xuan-paper Item Detail Card renders `风栖桃莓 [金星]`, `分类: 水果 · 数量: 3 · 售价: 165g`, `+42 体力 · +27 生命`, description, and buttons with zero overlap.
  - Eating Peach Berry decremented stack `3 -> 2`, showed floating `+42 体 / +27 命`, and refilled stamina (`items_consumed: 1`, `pass_outs: 0`).
- `verify_p14a.py --auto-ui d:\autostack\auto-ui`: `ALL GATES PASSED` (`dock=[80, 158, 228, 256]`, `PNGs=4 (distinct=4)`).
