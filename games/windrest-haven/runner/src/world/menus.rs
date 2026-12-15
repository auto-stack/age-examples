//! Commercial UI menu navigation, multi-slot saves, creek fishing mini-game,
//! NPC gifting/friendship reactions, and quest log progression (`W2D-18`).

use super::*;

impl World {
    pub fn refresh_save_slots(&mut self) {
        self.save_slots = list_save_slots(&self.save_dir, 3);
    }

    pub fn open_screen(&mut self, screen: MenuScreenKind) {
        self.active_screen = screen;
        self.backpack_open = matches!(screen, MenuScreenKind::Backpack);
        match screen {
            MenuScreenKind::Title => {
                self.menu_focus = UiFocusNav::new(4, 1);
            }
            MenuScreenKind::SaveSlots => {
                self.refresh_save_slots();
                self.menu_focus = UiFocusNav::new(3, 1);
                self.menu_focus
                    .select(self.active_save_slot.saturating_sub(1));
            }
            MenuScreenKind::Backpack => {
                self.menu_focus = UiFocusNav::new(27, 9);
                self.menu_focus.select(self.backpack_cursor);
            }
            MenuScreenKind::Shop => {
                self.menu_focus = UiFocusNav::new(self.shop_catalog.len(), 1);
            }
            MenuScreenKind::Crafting => {
                let count = self.crafting_book.recipes().count();
                self.menu_focus = UiFocusNav::new(count, 1);
            }
            MenuScreenKind::QuestLog => {
                self.menu_focus = UiFocusNav::new(self.quests.entries.len(), 1);
            }
            MenuScreenKind::Cooking => {
                let count = self.cooking_book.recipes.len();
                self.menu_focus = UiFocusNav::new(count, 1);
            }
            MenuScreenKind::FestivalFair => {
                self.menu_focus = UiFocusNav::new(2, 1);
            }
            MenuScreenKind::WorldMap => {
                self.menu_focus = UiFocusNav::new(7, 1);
            }
            MenuScreenKind::PastureBoard => {
                self.menu_focus = UiFocusNav::new(2, 1);
            }
            MenuScreenKind::InGame | MenuScreenKind::Fishing => {
                self.menu_focus = UiFocusNav::new(0, 1);
            }
        }
    }

    pub fn menu_move(&mut self, dx: i32, dy: i32) {
        self.menu_focus.move_dir(dx, dy);
        if self.active_screen == MenuScreenKind::Backpack {
            self.backpack_cursor = self.menu_focus.selected;
        }
        self.audio_events.push(AudioEvent::UiMove);
    }

    pub fn menu_cancel(&mut self) {
        match self.active_screen {
            MenuScreenKind::SaveSlots => self.open_screen(MenuScreenKind::Title),
            MenuScreenKind::Fishing => {
                self.fishing.cancel();
                self.open_screen(MenuScreenKind::InGame);
            }
            MenuScreenKind::InGame => self.open_screen(MenuScreenKind::Title),
            _ => self.open_screen(MenuScreenKind::InGame),
        }
        self.audio_events.push(AudioEvent::UiMove);
    }

    pub fn menu_confirm(&mut self) -> Result<String, String> {
        let sel = self.menu_focus.selected;
        match self.active_screen {
            MenuScreenKind::Title => match sel {
                0 => {
                    self.open_screen(MenuScreenKind::InGame);
                    self.last_banner = "Entered WindRest Haven".into();
                    Ok(self.last_banner.clone())
                }
                1 => {
                    self.open_screen(MenuScreenKind::SaveSlots);
                    Ok("Opened Save Slots".into())
                }
                2 => {
                    let next_loc = if self.i18n.active_locale == "zh_CN" {
                        "en"
                    } else {
                        "zh_CN"
                    };
                    let _ = self.i18n.set_locale(next_loc);
                    self.last_banner = format!("Locale -> {next_loc}");
                    Ok(self.last_banner.clone())
                }
                _ => Ok("quit_requested".into()),
            },
            MenuScreenKind::SaveSlots => {
                let slot = (sel + 1).clamp(1, 3);
                self.active_save_slot = slot;
                let p = save_slot_path(&self.save_dir, slot);
                if p.is_file() {
                    self.load_from_slot(slot)?;
                    self.open_screen(MenuScreenKind::InGame);
                    self.last_banner = format!("Loaded Save Slot {slot}");
                } else {
                    self.save_to_slot(slot)?;
                    self.refresh_save_slots();
                    self.last_banner = format!("Saved to Slot {slot}");
                }
                Ok(self.last_banner.clone())
            }
            MenuScreenKind::Shop => {
                let offer = self
                    .shop_catalog
                    .get(sel)
                    .cloned()
                    .ok_or_else(|| "shop: empty selection".to_string())?;
                self.buy_from_shop(&offer.item_id, 1)?;
                self.last_banner = format!("Bought 1x {} (-{}g)", offer.item_id, offer.buy_price);
                Ok(self.last_banner.clone())
            }
            MenuScreenKind::Crafting => {
                let recipe_id = self
                    .crafting_book
                    .recipes()
                    .nth(sel)
                    .map(|r| r.id.clone())
                    .ok_or_else(|| "craft: empty selection".to_string())?;
                self.crafting_book
                    .craft(&recipe_id, &mut self.backpack, &self.item_registry)?;
                self.last_banner = format!("Crafted {recipe_id}");
                Ok(self.last_banner.clone())
            }
            MenuScreenKind::QuestLog => {
                let qid = self
                    .quests
                    .entries
                    .get(sel)
                    .map(|q| q.id.clone())
                    .ok_or_else(|| "quest: empty selection".to_string())?;
                if let Some(reward) = self.quests.claim(&qid) {
                    self.gold += reward;
                    self.last_banner = format!("Claimed {qid} (+{reward}g)");
                    self.audio_events.push(AudioEvent::ShopTrade);
                    Ok(self.last_banner.clone())
                } else {
                    self.last_banner = "Quest in progress or already claimed".into();
                    Ok(self.last_banner.clone())
                }
            }
            MenuScreenKind::Fishing => {
                let _ = self.fishing.hook_bite();
                Ok("Fishing action".into())
            }
            MenuScreenKind::Cooking => {
                let recipe_id = self
                    .cooking_book
                    .recipes()
                    .nth(sel)
                    .map(|r| r.id.clone())
                    .ok_or_else(|| "cooking: empty selection".to_string())?;
                self.cook_and_eat(&recipe_id)
            }
            MenuScreenKind::FestivalFair => {
                let res = self.auto_populate_and_judge_fair()?;
                Ok(format!("Fair {:?} ({} pts)", res.rank, res.total_score))
            }
            MenuScreenKind::WorldMap => {
                let zones = [
                    "farm",
                    "cottage",
                    "qingxi_town",
                    "shop_interior",
                    "spirit_cave",
                    "bamboo_pasture",
                    "moon_festival",
                ];
                let z = zones.get(sel).copied().unwrap_or("farm");
                self.warp_to_zone(z)?;
                self.open_screen(MenuScreenKind::InGame);
                self.last_banner = format!("Fast traveled to {z}");
                Ok(self.last_banner.clone())
            }
            MenuScreenKind::PastureBoard => {
                if sel == 0 {
                    let count = self.feed_and_pet_all_animals();
                    Ok(format!("Fed & petted {count} pasture animals"))
                } else {
                    let n = self.collect_all_animal_produce()?;
                    Ok(format!("Collected {n} pasture produce items"))
                }
            }
            MenuScreenKind::Backpack | MenuScreenKind::InGame => Ok("ok".into()),
        }
    }

    pub fn save_to_slot(&mut self, slot: usize) -> Result<PathBuf, String> {
        fs::create_dir_all(&self.save_dir)
            .map_err(|e| format!("save_dir {}: {e}", self.save_dir.display()))?;
        let p = save_slot_path(&self.save_dir, slot);
        self.save_v2(&p)?;
        self.active_save_slot = slot;
        self.refresh_save_slots();
        self.last_banner = format!("Saved Slot {slot}");
        Ok(p)
    }

    pub fn load_from_slot(&mut self, slot: usize) -> Result<(), String> {
        let p = save_slot_path(&self.save_dir, slot);
        self.load_save_v2(&p)?;
        self.active_save_slot = slot;
        self.sync_zone_physics();
        self.snap_camera(20.0, 11.25);
        self.refresh_save_slots();
        self.last_banner = format!("Loaded Slot {slot}");
        Ok(())
    }

    pub fn is_near_water(&self) -> bool {
        let px = self.player_x;
        let py = self.player_foot_y;
        self.active_zone().water_colliders.iter().any(|c| {
            let nx = px.clamp(c[0], c[2]);
            let ny = py.clamp(c[1], c[3]);
            (px - nx).hypot(py - ny) <= 1.8
        })
    }

    pub fn start_fishing(&mut self) -> Result<(), String> {
        let [fx, fy] = self.facing.unit();
        let bobber = [self.player_x + fx * 1.4, self.player_foot_y + fy * 1.4];
        let fish_id = match self.clock.season {
            Season::Autumn => "golden_koi",
            Season::Winter => "brook_trout",
            _ => "river_carp",
        };
        let seed = u64::from(self.clock.day) * 131 + u64::from(self.fish_caught) * 17 + 42;
        self.fishing.cast(bobber, seed, fish_id);
        self.active_screen = MenuScreenKind::Fishing;
        self.audio_events.push(AudioEvent::FishCast);
        self.last_banner = "Cast Bamboo Rod...".into();
        Ok(())
    }

    pub fn step_fishing(&mut self, dt: f32, hold_reel: bool) -> FishingPhase {
        let prev = self.fishing.phase;
        let phase = self.fishing.step(dt, hold_reel);
        if prev != phase {
            match phase {
                FishingPhase::Caught => {
                    let fish = self
                        .fishing
                        .last_caught
                        .clone()
                        .unwrap_or_else(|| "river_carp".into());
                    self.backpack
                        .add_item(&fish, 1, ItemQuality::Normal, &self.item_registry);
                    self.fish_caught += 1;
                    self.quests.advance("catch_fish", 1);
                    self.audio_events.push(AudioEvent::FishCatch);
                    self.last_banner = format!("Caught {fish}!");
                }
                FishingPhase::Escaped => {
                    self.last_banner = "The fish slipped away...".into();
                }
                _ => {}
            }
        }
        phase
    }

    pub fn gift_nearest_npc(&mut self, explicit_item: Option<&str>) -> Result<GiftResult, String> {
        let item_id = match explicit_item {
            Some(id) => id.to_string(),
            None => self
                .active_item_id()
                .map(str::to_string)
                .ok_or_else(|| "gift: hotbar slot empty".to_string())?,
        };
        if matches!(
            item_id.as_str(),
            "tool_hoe" | "tool_watering_can" | "spirit_pickaxe" | "bamboo_rod"
        ) {
            return Err(format!("gift: cannot gift tool {item_id:?}"));
        }

        let mut best: Option<(String, String, f32)> = None;
        if self.elder_agent.map_id == self.current_map {
            let d = (self.elder_agent.pos[0] - self.player_x)
                .hypot(self.elder_agent.pos[1] - self.player_foot_y);
            if d <= 3.5 {
                best = Some((
                    self.elder_agent.id.clone(),
                    self.elder_agent.name.clone(),
                    d,
                ));
            }
        }
        for npc in &self.town_npcs {
            if npc.map_id != self.current_map {
                continue;
            }
            let d = (npc.pos[0] - self.player_x).hypot(npc.pos[1] - self.player_foot_y);
            if d <= 3.5 && best.as_ref().is_none_or(|b| d < b.2) {
                best = Some((npc.id.clone(), npc.name.clone(), d));
            }
        }
        let (npc_id, npc_name, _) =
            best.ok_or_else(|| "gift: no villager within range".to_string())?;

        if self.backpack.remove_item(&item_id, 1) == 0 {
            return Err(format!("gift: missing {item_id:?} in backpack"));
        }
        let res = self.friendships.give_gift(&npc_id, &item_id)?;
        if npc_id == "elder" {
            self.elder_agent.friendship = res.total_points;
            self.quests.advance("befriend_elder", 1);
        } else if let Some(npc) = self.town_npcs.iter_mut().find(|n| n.id == npc_id) {
            npc.friendship = res.total_points;
        }
        self.audio_events.push(AudioEvent::GiftGiven);
        let reaction = match res.preference {
            GiftPreference::Loved => "Thank you so much! I truly cherish this!",
            GiftPreference::Liked => "What a thoughtful gift, thank you!",
            GiftPreference::Neutral => "Thanks for thinking of me.",
            GiftPreference::Disliked => "Oh... thank you anyway.",
        };
        let msg = format!(
            "[b][color=#FFD166]{npc_name}[/color][/b] [color=#FF7799](Heart {})[/color]\n{reaction}",
            res.hearts
        );
        self.dialogue_rich_text.set_text(msg);
        self.dialogue_rich_text.skip();
        self.active_action = ACTION_TALK;
        self.action_timer = 0.0;
        self.last_banner = format!("Gifted {item_id} -> {npc_name} (Heart {})", res.hearts);
        Ok(res)
    }
}
