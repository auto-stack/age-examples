//! Gameplay loop: farming, combat, NPCs, shops, crafting, warps, and `step`.

use super::*;

impl World {
    pub fn craft_rice_cake(&mut self) -> Result<(), String> {
        self.crafting_book
            .craft("make_rice_cake", &mut self.backpack, &self.item_registry)?;
        Ok(())
    }

    pub fn ship_crafted_goods(&mut self) -> u32 {
        let n = self.backpack.count_of("rice_cake");
        if n > 0 {
            let removed = self.backpack.remove_item("rice_cake", n);
            self.shipping_bin
                .add_item("rice_cake", removed, ItemQuality::Normal, &self.item_registry);
            removed
        } else {
            0
        }
    }

    pub fn warp_to_zone(&mut self, zone: &str) -> Result<(), String> {
        let target_pos = match zone {
            "farm" => [self.map.spawn.x, self.map.spawn.y],
            "cottage" => [8.0, 9.4],
            "qingxi_town" => [3.2, 11.0],
            "shop_interior" => [8.0, 9.4],
            "spirit_cave" => [6.0, 14.5],
            "bamboo_pasture" => [14.5, 4.0],
            "moon_festival" => [14.0, 4.2],
            _ => return Err(format!("windrest.warp: unknown zone {zone:?}")),
        };
        self.current_map = zone.into();
        self.player_x = target_pos[0];
        self.player_foot_y = target_pos[1];
        self.warp_cooldown = 0.65;
        self.sync_zone_physics();
        self.snap_camera(20.0, 11.25);
        self.audio_events.push(AudioEvent::ZoneWarp);
        let _ = self.anim_player.play("zone_fade");
        self.signal_bus.emit(
            self.fade_node,
            "zone_warped",
            SignalPayload::Str(self.current_map.clone()),
        );
        Ok(())
    }

    pub fn can_cross_cave_chasm(&self, next_x: f32) -> bool {
        if self.current_map != "spirit_cave" {
            return true;
        }
        if next_x >= self.cave_chasm_x[0] && next_x <= self.cave_chasm_x[1] {
            self.player_elev.z >= 0.45
        } else {
            true
        }
    }

    pub fn attack_or_mine(&mut self) -> bool {
        self.audio_events.push(AudioEvent::AttackSwing);
        self.player_stamina = (self.player_stamina - 2).max(0);
        let mut hit = false;
        for enemy in &mut self.cave_enemies {
            if !enemy.alive {
                continue;
            }
            let dist = (enemy.x - self.player_x).hypot(enemy.y - self.player_foot_y);
            if dist <= 2.4 {
                enemy.hp -= 15;
                if enemy.kind == "cave_bat" {
                    enemy.hp -= 5;
                }
                hit = true;
                if enemy.hp <= 0 {
                    enemy.alive = false;
                    self.player_hp = (self.player_hp - 3).max(1);
                    self.dialogue_flags.insert(format!("defeated_{}", enemy.id));
                    self.backpack
                        .add_item("slime_gel", 1, ItemQuality::Normal, &self.item_registry);
                    self.backpack
                        .add_item("spirit_ore", 1, ItemQuality::Normal, &self.item_registry);
                    self.audio_events.push(AudioEvent::EnemyDefeated);
                }
                break;
            }
        }
        if hit {
            return true;
        }
        for node in &mut self.ore_nodes {
            if node.mined {
                continue;
            }
            let dist = (node.x - self.player_x).hypot(node.y - self.player_foot_y);
            if dist <= 2.4 {
                node.hp -= 1;
                hit = true;
                if node.hp <= 0 {
                    node.mined = true;
                    self.dialogue_flags.insert(format!("mined_{}", node.id));
                    self.backpack
                        .add_item("spirit_ore", 2, ItemQuality::Normal, &self.item_registry);
                    self.audio_events.push(AudioEvent::OreMined);
                }
                break;
            }
        }
        hit
    }

    pub fn buy_from_shop(&mut self, item_id: &str, count: u32) -> Result<u64, String> {
        let Some(offer) = self.shop_catalog.iter().find(|o| o.item_id == item_id) else {
            return Err(format!("shop: unknown offer {item_id:?}"));
        };
        let total = offer.buy_price * u64::from(count);
        if self.gold < total {
            return Err(format!("shop: need {total}g, have {}g", self.gold));
        }
        self.gold -= total;
        self.backpack
            .add_item(item_id, count, ItemQuality::Normal, &self.item_registry);
        self.audio_events.push(AudioEvent::ShopTrade);
        Ok(total)
    }

    pub fn sell_to_shop(&mut self, item_id: &str, count: u32) -> Result<u64, String> {
        let Some(def) = self.item_registry.get(item_id) else {
            return Err(format!("shop: unknown item {item_id:?}"));
        };
        let removed = self.backpack.remove_item(item_id, count);
        if removed == 0 {
            return Err(format!("shop: insufficient {item_id:?}"));
        }
        let earned = u64::from(def.sell_price) * u64::from(removed);
        self.gold += earned;
        self.audio_events.push(AudioEvent::ShopTrade);
        Ok(earned)
    }

    pub fn craft_spirit_ingot(&mut self) -> Result<(), String> {
        self.crafting_book
            .craft("smelt_spirit_ingot", &mut self.backpack, &self.item_registry)?;
        Ok(())
    }

    pub fn talk_to_npc(&mut self, npc_id: &str) -> Result<String, String> {
        let target_name = if npc_id == "elder" {
            self.elder_agent.friendship += 10;
            if let Some(n) = self.friendships.npcs.get_mut("elder") {
                n.points = self.elder_agent.friendship.clamp(0, 1000);
            }
            self.elder_agent.name.clone()
        } else if let Some(npc) = self.town_npcs.iter_mut().find(|n| n.id == npc_id) {
            npc.friendship += 10;
            if let Some(n) = self.friendships.npcs.get_mut(npc_id) {
                n.points = npc.friendship.clamp(0, 1000);
            }
            npc.name.clone()
        } else {
            return Err(format!("npc: unknown {npc_id:?}"));
        };
        self.dialogue_flags.insert(format!("met_{npc_id}"));
        self.audio_events.push(AudioEvent::TalkLine(0));
        Ok(format!(
            "{target_name} ({:?} {:?}): Welcome to Windrest Haven!",
            self.clock.season, self.clock.weather
        ))
    }

    pub fn cycle_season_weather_demo(&mut self) -> (Season, Weather) {
        self.clock.season = self.clock.season.next();
        self.clock.weather = match self.clock.season {
            Season::Spring => Weather::Rain,
            Season::Summer => Weather::Sunny,
            Season::Autumn => Weather::Breeze,
            Season::Winter => Weather::Snow,
        };
        if self.clock.weather == Weather::Rain {
            for plot in &mut self.map.plots {
                if plot.stage > 0 {
                    plot.watered = true;
                }
            }
        }
        self.audio_events.push(AudioEvent::WeatherChanged);
        (self.clock.season, self.clock.weather)
    }

    pub fn check_and_warp(&mut self) -> bool {
        if let Some(w) = check_warp(&self.warps, &self.current_map, [self.player_x, self.player_foot_y]).cloned() {
            self.current_map = w.to_map;
            self.player_x = w.target_pos[0];
            self.player_foot_y = w.target_pos[1];
            self.warp_cooldown = 0.65;
            self.sync_zone_physics();
            self.snap_camera(20.0, 11.25);
            self.audio_events.push(AudioEvent::ZoneWarp);
            let _ = self.anim_player.play("zone_fade");
            self.signal_bus.emit(
                self.fade_node,
                "zone_warped",
                SignalPayload::Str(self.current_map.clone()),
            );
            true
        } else {
            false
        }
    }

    pub fn sleep_overnight(&mut self) -> u64 {
        let earned = self.shipping_bin.settle_shipping_bin(&self.item_registry);
        self.gold += earned;
        let slept_min = self.clock.sleep_to_next_day(u64::from(self.clock.day) + 1);
        if self.clock.day > 28 && self.clock.day % 28 == 1 {
            self.clock.season = self.clock.season.next();
        }
        self.clock.weather = match (self.clock.day + self.clock.season as u32) % 4 {
            1 => Weather::Rain,
            2 => Weather::Breeze,
            3 => if self.clock.season == Season::Winter { Weather::Snow } else { Weather::Sunny },
            _ => Weather::Sunny,
        };
        if self.clock.weather == Weather::Rain {
            for plot in &mut self.map.plots {
                if plot.stage > 0 {
                    plot.watered = true;
                }
            }
        }
        self.player_stamina = 100;
        self.player_hp = 100;
        self.friendships.reset_daily_gifts();
        self.rice_mill.tick_minutes(slept_min);
        let _ = self.livestock.advance_day(&self.item_registry);
        self.workshop.advance_hours((slept_min as f32) / 60.0);
        if self.is_dusk {
            self.is_dusk = false;
            self.audio_events.push(AudioEvent::DuskChanged(false));
        }
        let _ = self.anim_player.play("zone_fade");
        self.signal_bus.emit(
            self.fade_node,
            "day_started",
            SignalPayload::Int(i64::from(self.clock.day)),
        );
        earned
    }

    pub fn save_v2(&self, path: &Path) -> Result<String, String> {
        let mut npc_friendship = self.friendships.points_map();
        let mut npc_positions = BTreeMap::new();
        npc_friendship.insert(
            "elder".into(),
            self.friendships
                .npcs
                .get("elder")
                .map(|n| n.points)
                .unwrap_or(0)
                .max(self.elder_agent.friendship),
        );
        npc_positions.insert("elder".into(), self.elder_agent.pos);
        for npc in &self.town_npcs {
            let pts = self
                .friendships
                .npcs
                .get(&npc.id)
                .map(|n| n.points)
                .unwrap_or(0)
                .max(npc.friendship);
            npc_friendship.insert(npc.id.clone(), pts);
            npc_positions.insert(npc.id.clone(), npc.pos);
        }
        let payload = SaveV2Payload {
            clock: self.clock.clone(),
            gold: self.gold,
            current_map: self.current_map.clone(),
            player_pos: [self.player_x, self.player_foot_y],
            backpack: self.backpack.clone(),
            shipping_bin: self.shipping_bin.clone(),
            machines: vec![self.rice_mill.clone()],
            dialogue_flags: self.dialogue_flags.clone(),
            npc_friendship,
            npc_positions,
        };
        save_atomic(path, &payload)
    }

    pub fn load_save_v2(&mut self, path: &Path) -> Result<(), String> {
        let payload = load_verified(path)?;
        self.clock = payload.clock;
        self.gold = payload.gold;
        self.current_map = payload.current_map;
        self.player_x = payload.player_pos[0];
        self.player_foot_y = payload.player_pos[1];
        self.backpack = payload.backpack;
        self.shipping_bin = payload.shipping_bin;
        if let Some(m) = payload.machines.into_iter().next() {
            self.rice_mill = m;
        }
        self.dialogue_flags = payload.dialogue_flags;
        self.friendships.apply_points_map(&payload.npc_friendship);
        if let Some(&f) = payload.npc_friendship.get("elder") {
            self.elder_agent.friendship = f;
        }
        for npc in &mut self.town_npcs {
            if let Some(&f) = payload.npc_friendship.get(&npc.id) {
                npc.friendship = f;
            }
            if let Some(&pos) = payload.npc_positions.get(&npc.id) {
                npc.pos = pos;
            }
        }
        Ok(())
    }

    pub fn jump(&mut self) -> bool {
        if self.active_action == ACTION_TALK {
            return false;
        }
        let jumped = self.player_elev.jump(9.0);
        if jumped {
            self.audio_events.push(AudioEvent::Jump);
        }
        jumped
    }

    pub fn toggle_dusk(&mut self) {
        self.is_dusk = self.vm.toggle_dusk(self.is_dusk);
        self.audio_events.push(AudioEvent::DuskChanged(self.is_dusk));
    }

    pub fn drain_audio_events(&mut self) -> Vec<AudioEvent> {
        std::mem::take(&mut self.audio_events)
    }

    #[cfg(test)]
    pub fn soil_plot_cardinal_mask(&self, tx: usize, ty: usize) -> u8 {
        let has_plot = |x: isize, y: isize| -> bool {
            if x < 0 || y < 0 {
                return false;
            }
            self.map
                .plots
                .iter()
                .any(|p| p.tx == x as usize && p.ty == y as usize)
        };
        let x = tx as isize;
        let y = ty as isize;
        cardinal_mask(
            has_plot(x, y - 1),
            has_plot(x + 1, y),
            has_plot(x, y + 1),
            has_plot(x - 1, y),
        )
    }

    pub fn surface_step_sfx(&self) -> &'static str {
        for ent in &self.map.entities {
            if ent.is_bridge
                && (self.player_x - ent.x).abs() <= ent.w * 0.5
                && self.player_foot_y >= ent.foot_y - ent.h
                && self.player_foot_y <= ent.foot_y
            {
                return "sfx_step_wood";
            }
        }
        let tx = (self.player_x.floor() as isize).clamp(0, self.map.width as isize - 1) as usize;
        let ty = ((self.player_foot_y - 0.1).floor() as isize)
            .clamp(0, self.map.height as isize - 1) as usize;
        let ground_key = self.map.ground[ty][tx].as_str();
        let canonical = if ground_key.starts_with("stone_") {
            "stone_0"
        } else if ground_key.starts_with("dirt_") {
            "dirt_0"
        } else if ground_key.starts_with("soil_wet_") {
            "soil_wet_0"
        } else if ground_key.starts_with("soil_dry_") {
            "soil_dry_0"
        } else {
            "grass_0"
        };
        if let Some(tile) = self.terrain_tileset.tile_by_name(canonical) {
            if let Some(PropValue::Str(sfx)) = tile.props.get("step_sfx") {
                if sfx == "sfx_step_stone" {
                    return "sfx_step_stone";
                }
            }
        }
        "sfx_step_grass"
    }

    pub fn close_talk(&mut self) {
        if self.active_action == ACTION_TALK {
            self.active_action = ACTION_NONE;
            self.action_timer = 0.0;
            self.talk_line = 0;
            self.audio_events.push(AudioEvent::TalkClose);
        }
    }

    pub fn water_phase(&self) -> usize {
        self.vm.water_frame(self.elapsed)
    }

    pub fn near_elder(&self) -> bool {
        (self.player_x - self.elder_pos[0]).hypot(self.player_foot_y - self.elder_pos[1]) <= 2.4
    }

    pub fn elder_sprite(&self) -> &'static str {
        match self
            .vm
            .npc_talk_frame(self.action_timer, self.active_action == ACTION_TALK)
        {
            1 => "elder_talk_0",
            2 => "elder_talk_1",
            _ => "elder_s_0",
        }
    }

    pub fn bubble_sprite(&self) -> &'static str {
        match self.vm.bubble_dot_frame(self.elapsed) {
            1 => "bubble_talk_1",
            2 => "bubble_talk_2",
            _ => "bubble_talk_0",
        }
    }

    fn spawn_action_fx(&mut self, action: i32, tx: f32, ty: f32) {
        match action {
            ACTION_PLANT => {
                for i in 0..7 {
                    let offset = (i as f32 - 3.0) * 0.14;
                    let sx = (self.player_x + tx) * 0.5 + offset * 0.4;
                    let sy = self.player_foot_y - 0.55;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_seed",
                        x: sx,
                        y: sy,
                        vx: (tx + offset - sx) * 2.1,
                        vy: -1.1 - ((i % 3) as f32) * 0.35,
                        gravity: 5.4,
                        age: 0.0,
                        max_age: 0.52,
                        size: 0.30,
                    });
                }
            }
            ACTION_WATER => {
                for i in 0..9 {
                    let spread = (i as f32 - 4.0) * 0.18;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_water_drop",
                        x: tx + spread * 0.35,
                        y: ty - 0.45 - ((i % 3) as f32) * 0.12,
                        vx: spread * 1.4,
                        vy: -1.45 - ((i % 2) as f32) * 0.45,
                        gravity: 6.2,
                        age: 0.0,
                        max_age: 0.58,
                        size: 0.32,
                    });
                }
            }
            ACTION_HARVEST => {
                let mut drop_elev = ElevationState::new(0.0).with_restitution(0.58);
                drop_elev.vz = 6.2;
                drop_elev.grounded = false;
                self.loot_drops.push(LootDrop {
                    sprite: "fx_rice_popup",
                    x: tx,
                    y: ty,
                    vx: 0.45,
                    vy: 0.15,
                    elev: drop_elev,
                    age: 0.0,
                });
                self.fx_particles.push(FxParticle {
                    sprite: "fx_rice_popup",
                    x: tx,
                    y: ty - 0.45,
                    vx: 0.0,
                    vy: -1.25,
                    gravity: 0.6,
                    age: 0.0,
                    max_age: 0.72,
                    size: 0.78,
                });
                for i in 0..6 {
                    let angle = (i as f32) * std::f32::consts::TAU / 6.0;
                    self.fx_particles.push(FxParticle {
                        sprite: "fx_harvest_sparkle",
                        x: tx + angle.cos() * 0.25,
                        y: ty - 0.35 + angle.sin() * 0.18,
                        vx: angle.cos() * 1.35,
                        vy: angle.sin() * 0.9 - 0.85,
                        gravity: 1.4,
                        age: 0.0,
                        max_age: 0.62,
                        size: 0.40,
                    });
                }
            }
            _ => {}
        }
    }

    pub fn step(&mut self, ix: f32, iy: f32, dt: f32) {
        self.buffs.step(dt);
        self.livestock.step_wander(dt, self.elapsed);
        let chunk_delta = self
            .chunk_streamer
            .update([self.player_x, self.player_foot_y]);
        self.active_streamed_chunks = chunk_delta.active_count;
        self.update_layered_bgm_targets(dt);

        let dt = dt.clamp(0.0, 0.1);
        self.elapsed += dt;
        self.warp_cooldown = (self.warp_cooldown - dt).max(0.0);

        // Update floating peach petals
        let mw = self.map.width as f32;
        let mh = self.map.height as f32;
        for p in &mut self.petals {
            p.phase += dt * 1.8;
            p.x += (p.vx + p.phase.sin() * 0.18) * dt;
            p.y += p.vy * dt;
            if p.x > mw {
                p.x -= mw;
            }
            if p.y > mh {
                p.y -= mh;
            }
        }

        // Update action FX particles & dusk fireflies
        for fx in &mut self.fx_particles {
            fx.age += dt;
            fx.vy += fx.gravity * dt;
            fx.x += fx.vx * dt;
            fx.y += fx.vy * dt;
        }
        self.fx_particles.retain(|fx| fx.age < fx.max_age);
        self.fireflies_emitter.enabled = self.is_dusk;
        if self.is_dusk && self.fireflies_emitter.active_count() == 0 {
            self.fireflies_emitter.burst(8);
        }
        self.fireflies_emitter.step(dt);
        self.action_notifies.extend(self.action_anim.step(dt));
        self.elder_agent.step_schedule(&self.clock, &self.nav_grids, dt);
        self.elder_pos = self.elder_agent.pos;
        for npc in &mut self.town_npcs {
            npc.step_schedule(&self.clock, &self.nav_grids, dt);
        }
        self.step_npc_crowd_avoidance(dt, false);
        let eff = self.zone_bus_effect();
        self.audio_dsp.set_bus_effect(AudioBus::Ambience, eff);
        self.audio_dsp.set_bus_effect(AudioBus::Sfx, eff);
        let listener = self.audio_listener();
        self.creek_stream.update_spatial(listener, dt, 1.0, eff);
        if self.duckling_sheet_loaded {
            let (p, _) = self.duckling_follow.advance(dt, &mut self.duckling_curve);
            self.duckling_pos = p;
        }
        let breeze = [
            2.4 * (self.elapsed * 2.1).sin() + 1.4,
            0.35 * (self.elapsed * 3.3).cos(),
        ];
        for jc in &mut self.lantern_jiggles {
            jc.step(dt, breeze);
        }

        // Step 2.5D elevation axis for player & bouncing loot drops
        self.player_elev.step(dt, 0.0);
        for drop in &mut self.loot_drops {
            drop.age += dt;
            drop.x += drop.vx * dt;
            drop.y += drop.vy * dt;
            drop.elev.step(dt, 0.0);
            if drop.elev.grounded {
                drop.vx *= 0.80;
                drop.vy *= 0.80;
            }
        }
        self.loot_drops.retain(|d| d.age < 6.0);

        // Advance watered crops via ACE AutoVM (`crops.at`)
        for plot in &mut self.map.plots {
            let next_stage = self.vm.crop_next_stage(plot.stage, plot.age, dt, plot.watered);
            let next_age = self.vm.crop_next_age(plot.stage, plot.age, dt, plot.watered);
            plot.stage = next_stage;
            plot.age = next_age;
        }

        // Active action/conversation state machine
        let has_move_input = ix.abs() > 0.001 || iy.abs() > 0.001;
        let mut allow_move = true;
        if self.active_action == ACTION_TALK {
            if has_move_input {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
                self.audio_events.push(AudioEvent::TalkClose);
            } else {
                self.action_timer += dt;
                self.dialogue_rich_text.step(dt);
                self.is_moving = false;
                allow_move = false;
            }
        } else if self.active_action != ACTION_NONE {
            self.action_timer += dt;
            self.is_moving = false;
            allow_move = false;
            if self.action_timer >= self.vm.action_duration_secs(self.active_action) {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
            }
        }

        // Movement & facing via ACE AutoVM (`farmer.at`) + rapier2d sliding & elevation clearance
        let _ = self
            .physics
            .set_body_pos(self.player_body, [self.player_x, self.player_foot_y - 0.225]);
        self.refresh_area_space();
        let evs = self.physics.step_area_overlaps();
        if !evs.is_empty() {
            self.area_overlap_events.extend(evs);
        }
        if allow_move && has_move_input {
            let damp_scale = (1.0 / (1.0 + self.active_area_damp.max(0.0))) * self.buffs.speed_multiplier();
            let dx = self.vm.step_dx(ix, iy, dt) * damp_scale;
            let dy = self.vm.step_dy(ix, iy, dt) * damp_scale;

            if let Ok(mv) =
                self.physics
                    .move_character_2d(self.player_body, [dx, dy], self.player_elev.z, dt)
            {
                if self.can_cross_cave_chasm(mv.pos[0]) {
                    self.player_x = mv.pos[0];
                    self.player_foot_y = mv.pos[1] + 0.225;
                }
            }
            self.refresh_area_space();

            if self.warp_cooldown <= 0.0 {
                let _ = self.check_and_warp();
            }

            self.facing = Facing::from_i32(self.vm.next_facing(ix, iy, self.facing.as_i32()));
            self.is_moving = true;
            let wf = self.vm.walk_frame(self.walk_timer, true);
            if (wf == 1 || wf == 2) && wf != self.last_walk_beat {
                let sfx = self.surface_step_sfx();
                self.audio_events.push(AudioEvent::Footstep(sfx));
            }
            self.last_walk_beat = wf;
            self.walk_timer += dt;
        } else {
            self.is_moving = false;
            self.last_walk_beat = 0;
            if !has_move_input {
                self.walk_timer = 0.0;
            }
        }

        // Smooth Pixel-Perfect Camera2d follow + small interior centering
        let zone = self.active_zone();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw < 20.0 || zh < 11.25 {
            self.cam_x = (zw - 20.0) * 0.5;
            self.cam_y = (zh - 11.25) * 0.5;
        } else {
            self.camera2d.follow([self.player_x, self.player_foot_y - 0.6], dt);
            let cam_rect = self.camera2d.visible_rect();
            self.cam_x = cam_rect[0];
            self.cam_y = cam_rect[1];
        }
        self.scene_tree.step(dt, &mut self.signal_bus);
        self.tween_mgr
            .step(dt, &mut self.scene_tree, &mut self.signal_bus);
        self.anim_player
            .step(dt, &mut self.scene_tree, &mut self.signal_bus);
    }

    pub fn target_plot_index(&self) -> Option<usize> {
        let (dx, dy) = match self.facing {
            Facing::South => (0.0, 0.85),
            Facing::North => (0.0, -0.85),
            Facing::East => (0.85, 0.0),
            Facing::West => (-0.85, 0.0),
        };
        let reach_x = self.player_x + dx;
        let reach_y = self.player_foot_y - 0.15 + dy;
        let mut best: Option<(usize, f32)> = None;
        for (i, plot) in self.map.plots.iter().enumerate() {
            let cx = plot.tx as f32 + 0.5;
            let cy = plot.ty as f32 + 0.5;
            let dist_sq = (cx - reach_x).powi(2) + (cy - reach_y).powi(2);
            if dist_sq <= 1.15 && best.is_none_or(|(_, bd)| dist_sq < bd) {
                best = Some((i, dist_sq));
            }
        }
        best.map(|(i, _)| i)
    }

    pub fn interact(&mut self) -> bool {
        if self.active_action == ACTION_TALK {
            if self.talk_line + 1 < TALK_LINE_COUNT {
                self.talk_line += 1;
                self.action_timer = 0.0;
                self.dialogue_rich_text
                    .set_text(self.i18n.tr(&format!("dialogue.elder_{}", self.talk_line)));
                self.audio_events.push(AudioEvent::TalkLine(self.talk_line));
            } else {
                self.active_action = ACTION_NONE;
                self.action_timer = 0.0;
                self.talk_line = 0;
                self.audio_events.push(AudioEvent::TalkClose);
            }
            return true;
        }

        if self.current_map == "farm" && self.near_elder() {
            let dx = self.elder_pos[0] - self.player_x;
            let dy = self.elder_pos[1] - self.player_foot_y;
            self.facing = Facing::from_i32(self.vm.next_facing(dx, dy, self.facing.as_i32()));
            self.active_action = ACTION_TALK;
            self.talk_line = 0;
            self.action_timer = 0.0;
            self.is_moving = false;
            self.walk_timer = 0.0;
            self.dialogue_rich_text.set_text(self.i18n.tr("dialogue.elder_0"));
            self.audio_events.push(AudioEvent::TalkLine(0));
            return true;
        }

        if self.current_map == "cottage" {
            // Bed rest at west side of Cottage sleeps overnight
            if (self.player_x - 2.6).hypot(self.player_foot_y - 4.2) <= 2.3 {
                let _ = self.sleep_overnight();
                return true;
            }
            // Rice Mill in Cottage converts fresh_rice -> milled_rice
            if (self.player_x - 5.6).hypot(self.player_foot_y - 3.8) <= 2.3 {
                if self.rice_mill.ready {
                    let _ = self
                        .rice_mill
                        .collect_ready(&mut self.backpack, &self.item_registry);
                } else if self.backpack.count_of("fresh_rice") >= 1 {
                    let _ = self.backpack.remove_item("fresh_rice", 1);
                    let _ = self.rice_mill.start_processing("milled_rice", 1, 60);
                }
                return true;
            }
            // Kitchen Hearth at north-east opens Adaptive Cooking UI
            if (self.player_x - 11.0).hypot(self.player_foot_y - 3.5) <= 2.4 {
                self.open_screen(MenuScreenKind::Cooking);
                return true;
            }
            return false;
        }

        if self.current_map == "bamboo_pasture" {
            return self.care_nearest_pasture_or_artisan();
        }

        if self.current_map == "moon_festival" {
            if (self.player_x - 14.0).hypot(self.player_foot_y - 10.6) <= 3.2 {
                self.open_screen(MenuScreenKind::FestivalFair);
                return true;
            }
            return false;
        }

        if self.current_map == "shop_interior" {
            if (self.player_x - 8.0).hypot(self.player_foot_y - 5.5) <= 2.8 {
                let _ = self.talk_to_npc("merchant_su");
                // Purchase next crop seed cycling Rice -> Tea -> Radish -> Berry when affordable
                let offer_idx = (self.clock.minutes_of_day as usize + self.backpack.count_of("tea_seed") as usize) % 4;
                let seed_id = ["rice_seed", "tea_seed", "radish_seed", "berry_seed"][offer_idx];
                let _ = self.buy_from_shop(seed_id, 1);
                return true;
            }
            return false;
        }

        if self.current_map == "spirit_cave" {
            return self.attack_or_mine();
        }

        if self.current_map != "farm" {
            return false;
        }

        if let Some(idx) = self.target_plot_index() {
            let held_id = self.active_item_id().map(str::to_string);
            let held_crop = held_id.as_deref().and_then(CropKind::from_seed_id);

            let (old_stage, old_watered, old_crop) = {
                let p = &self.map.plots[idx];
                (p.stage, p.watered, p.crop_kind)
            };

            if old_stage == 3 {
                let tx = self.map.plots[idx].tx;
                let ty = self.map.plots[idx].ty;
                self.map.plots[idx].stage = 0;
                self.map.plots[idx].age = 0.0;
                self.harvested = (self.harvested + 1).min(99);
                self.last_harvest_notice = self.i18n.tr_n(
                    "harvest.crop_one",
                    "harvest.crop_other",
                    self.harvested as i64,
                    &[("item", old_crop.harvest_item_id())],
                );
                self.backpack.add_item(
                    old_crop.harvest_item_id(),
                    1,
                    ItemQuality::Normal,
                    &self.item_registry,
                );
                self.quests.advance("harvest_crops", 1);
                self.active_action = ACTION_HARVEST;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.camera2d.add_trauma(0.25);
                self.spawn_action_fx(ACTION_HARVEST, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Harvest);
                self.tween_plot(idx);
                self.signal_bus.emit(
                    self.plot_nodes.get(idx).copied().unwrap_or(NodeId::INVALID),
                    "crop_harvested",
                    SignalPayload::Str(old_crop.harvest_item_id().to_string()),
                );
                return true;
            }

            if old_stage == 0 {
                let (plant_crop, cost_item) = if let Some(ck) = held_crop {
                    (ck, ck.seed_item_id())
                } else if self.seeds > 0 {
                    (CropKind::Rice, "rice_seed")
                } else {
                    return false;
                };
                if self.backpack.count_of(cost_item) == 0 && !(cost_item == "rice_seed" && self.seeds > 0) {
                    return false;
                }
                let _ = self.backpack.remove_item(cost_item, 1);
                if cost_item == "rice_seed" {
                    self.seeds = self.seeds.saturating_sub(1);
                }
                let plot = &mut self.map.plots[idx];
                plot.stage = 1;
                plot.crop_kind = plant_crop;
                plot.age = 0.0;
                let tx = plot.tx;
                let ty = plot.ty;
                self.active_action = ACTION_PLANT;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.spawn_action_fx(ACTION_PLANT, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Plant);
                self.tween_plot(idx);
                return true;
            }

            if !old_watered {
                let plot = &mut self.map.plots[idx];
                plot.watered = true;
                let tx = plot.tx;
                let ty = plot.ty;
                self.map.ground[ty][tx] = format!("soil_wet_{}", (tx + ty) % 2);
                self.active_action = ACTION_WATER;
                self.action_timer = 0.0;
                self.is_moving = false;
                self.walk_timer = 0.0;
                self.action_anim.set_state("tool_use", Some("idle".into()));
                self.spawn_action_fx(ACTION_WATER, tx as f32 + 0.5, ty as f32 + 0.5);
                self.audio_events.push(AudioEvent::Water);
                self.tween_plot(idx);
                return true;
            }
            return false;
        }

        // Hoe on empty farm grass creates a new tilled plot (live Blob47 soil AutoTile!)
        if self.active_item_id() == Some("tool_hoe") {
            let (dx, dy) = match self.facing {
                Facing::South => (0.0, 0.85),
                Facing::North => (0.0, -0.85),
                Facing::East => (0.85, 0.0),
                Facing::West => (-0.85, 0.0),
            };
            let tx = (self.player_x + dx).floor() as isize;
            let ty = (self.player_foot_y - 0.15 + dy).floor() as isize;
            if (4..=22).contains(&tx) && (13..=20).contains(&ty) {
                let ux = tx as usize;
                let uy = ty as usize;
                if self.map.ground[uy][ux].starts_with("grass_")
                    && !self.map.plots.iter().any(|p| p.tx == ux && p.ty == uy)
                {
                    self.map.ground[uy][ux] = format!("soil_dry_{}", (ux + uy) % 2);
                    self.map.plots.push(FarmPlot {
                        tx: ux,
                        ty: uy,
                        stage: 0,
                        watered: false,
                        age: 0.0,
                        crop_kind: CropKind::Rice,
                    });
                    let new_idx = self.map.plots.len() - 1;
                    if let Ok(pid) = self.scene_tree.spawn(
                        format!("plot_{new_idx}"),
                        None,
                        Transform2D::identity(),
                        NodeKind2D::Node2D,
                    ) {
                        self.plot_nodes.push(pid);
                        self.tween_plot(new_idx);
                    }
                    self.active_action = ACTION_PLANT;
                    self.action_timer = 0.0;
                    self.audio_events.push(AudioEvent::Plant);
                    return true;
                }
            }
        }
        false
    }

    pub fn player_sprite_and_flip(&self) -> (&'static str, bool) {
        if self.active_action != ACTION_NONE {
            let frame = self.vm.action_frame(self.active_action, self.action_timer);
            let flip = self.facing == Facing::West;
            return match self.active_action {
                ACTION_PLANT => (if frame == 0 { "farmer_plant_0" } else { "farmer_plant_1" }, flip),
                ACTION_WATER => (if frame == 0 { "farmer_water_0" } else { "farmer_water_1" }, flip),
                ACTION_HARVEST => (if frame == 0 { "farmer_harvest_0" } else { "farmer_harvest_1" }, flip),
                ACTION_TALK => (if frame == 0 { "farmer_talk_0" } else { "farmer_talk_1" }, flip),
                _ => ("farmer_s_0", false),
            };
        }
        let step_idx = self.vm.walk_frame(self.walk_timer, self.is_moving);
        match self.facing {
            Facing::South => match step_idx {
                1 => ("farmer_s_1", false),
                2 => ("farmer_s_2", false),
                _ => ("farmer_s_0", false),
            },
            Facing::North => match step_idx {
                1 => ("farmer_n_1", false),
                2 => ("farmer_n_2", false),
                _ => ("farmer_n_0", false),
            },
            Facing::East => match step_idx {
                1 => ("farmer_e_1", false),
                2 => ("farmer_e_2", false),
                _ => ("farmer_e_0", false),
            },
            Facing::West => match step_idx {
                1 => ("farmer_e_1", true),
                2 => ("farmer_e_2", true),
                _ => ("farmer_e_0", true),
            },
        }
    }

    pub fn update_layered_bgm_targets(&mut self, dt: f32) {
        let tag = format!("{}:{}", self.current_map, self.is_dusk);
        if self.bgm_tag != tag {
            self.bgm_tag = tag;
            let explore = if self.current_map == "spirit_cave" || self.current_map == "moon_festival" {
                0.20
            } else if self.is_dusk {
                0.35
            } else {
                1.0
            };
            let dusk = if self.is_dusk && self.current_map != "spirit_cave" && self.current_map != "moon_festival" {
                0.85
            } else {
                0.0
            };
            let combat = if self.current_map == "spirit_cave" { 1.0 } else { 0.0 };
            let festival = if self.current_map == "moon_festival" { 1.0 } else { 0.0 };
            self.layered_bgm.transition_to(
                &[
                    ("explore", explore),
                    ("dusk", dusk),
                    ("combat", combat),
                    ("festival", festival),
                ],
                1.2,
            );
        }
        self.layered_bgm.step(dt);
    }

    pub fn bgm_layer_weights(&self) -> BTreeMap<String, f32> {
        self.layered_bgm.weights()
    }

    pub fn feed_and_pet_all_animals(&mut self) -> usize {
        let ids: Vec<String> = self
            .livestock
            .animals_in_zone("bamboo_pasture")
            .into_iter()
            .map(|a| a.id.clone())
            .collect();
        let mut touched = 0usize;
        for id in ids {
            let _ = self.livestock.feed_animal(&id);
            if let Ok(res) = self.livestock.pet_animal(&id) {
                if !res.already_petted {
                    self.animals_petted += 1;
                    self.audio_events.push(AudioEvent::AnimalPetted);
                }
                touched += 1;
            }
            if let Some(a) = self.livestock.animals.iter().find(|x| x.id == id) {
                self.fx_particles.push(FxParticle {
                    sprite: "fx_heart",
                    x: a.pos[0],
                    y: a.pos[1] - 0.9,
                    vx: 0.0,
                    vy: -0.75,
                    gravity: 0.0,
                    age: 0.0,
                    max_age: 0.9,
                    size: 0.45,
                });
            }
        }
        self.last_banner = format!("Fed & petted {touched} pasture animals");
        touched
    }

    pub fn collect_all_animal_produce(&mut self) -> Result<usize, String> {
        let ids: Vec<String> = self.livestock.animals.iter().map(|a| a.id.clone()).collect();
        let mut collected = 0usize;
        for id in ids {
            if let Some(st) = self
                .livestock
                .collect_produce(&id, &mut self.backpack, &self.item_registry)?
            {
                self.animal_produce_collected += st.count;
                self.quests.advance("pasture_care", 1);
                collected += 1;
            }
        }
        if collected > 0 {
            let _tier = self.livestock.animals.first().map_or(0, |a| {
                self.vm
                    .livestock_quality_tier(i32::from(a.friendship), i32::from(a.mood))
            });
            self.audio_events.push(AudioEvent::Harvest);
            self.last_banner = format!("Collected {collected} fresh pasture products");
        }
        Ok(collected)
    }

    pub fn care_nearest_pasture_or_artisan(&mut self) -> bool {
        let pos = [self.player_x, self.player_foot_y];
        if let Some(aid) = self.livestock.find_nearest_in_zone("bamboo_pasture", pos, 2.5) {
            let _ = self.livestock.feed_animal(&aid);
            if let Ok(res) = self.livestock.pet_animal(&aid) {
                if !res.already_petted {
                    self.animals_petted += 1;
                    self.audio_events.push(AudioEvent::AnimalPetted);
                }
            }
            if let Ok(Some(_)) =
                self.livestock
                    .collect_produce(&aid, &mut self.backpack, &self.item_registry)
            {
                self.animal_produce_collected += 1;
                self.quests.advance("pasture_care", 1);
            }
            return true;
        }
        if let Some(sid) = self.workshop.find_nearest_in_zone("bamboo_pasture", pos, 2.4) {
            if let Ok(Some(_)) =
                self.workshop
                    .collect_station(&sid, &mut self.backpack, &self.item_registry)
            {
                self.artisan_collected += 1;
                self.audio_events.push(AudioEvent::ArtisanReady);
                return true;
            }
            if let Ok(true) = self.workshop.load_station(&sid, &mut self.backpack) {
                return true;
            }
        }
        self.open_screen(MenuScreenKind::PastureBoard);
        true
    }

    pub fn run_artisan_cycle(&mut self, station_id: &str, advance_hours: f32) -> Result<bool, String> {
        let loaded = self.workshop.load_station(station_id, &mut self.backpack)?;
        self.workshop.advance_hours(advance_hours);
        if let Some(st) =
            self.workshop
                .collect_station(station_id, &mut self.backpack, &self.item_registry)?
        {
            let _bonus = self
                .vm
                .artisan_bonus_price(200, st.quality as i32);
            self.artisan_collected += st.count;
            self.audio_events.push(AudioEvent::ArtisanReady);
            self.last_banner = format!("Crafted artisan {} ({:?})", st.item_id, st.quality);
            return Ok(true);
        }
        Ok(loaded)
    }

    pub fn cook_and_eat(&mut self, recipe_id: &str) -> Result<String, String> {
        let out = self
            .cooking_book
            .cook(recipe_id, &mut self.backpack, &self.item_registry)?;
        self.player_stamina = (self.player_stamina + out.stamina_restore).min(100);
        self.player_hp = (self.player_hp + out.hp_restore).min(100);
        self.dishes_cooked += 1;
        if let Some(b) = out.buff.clone() {
            self.buffs.apply_buff(b);
        }
        self.fx_particles.push(FxParticle {
            sprite: "fx_buff_star",
            x: self.player_x,
            y: self.player_foot_y - 1.2,
            vx: 0.0,
            vy: -0.6,
            gravity: 0.0,
            age: 0.0,
            max_age: 1.0,
            size: 0.55,
        });
        self.audio_events.push(AudioEvent::DishCooked);
        self.last_banner = format!("Cooked {} (speed {:.2}x)", out.stack.item_id, self.buffs.speed_multiplier());
        Ok(self.last_banner.clone())
    }

    pub fn auto_populate_and_judge_fair(&mut self) -> Result<FairJudgment, String> {
        self.clock.season = Season::Autumn;
        self.clock.day = 16;
        let candidates = [
            ("fresh_rice", ItemQuality::Gold, FairCategory::Crop, 110),
            ("tea_leaf", ItemQuality::Iridium, FairCategory::Crop, 140),
            ("large_milk", ItemQuality::Gold, FairCategory::AnimalProduct, 190),
            ("fresh_egg", ItemQuality::Silver, FairCategory::AnimalProduct, 85),
            ("artisan_cheese", ItemQuality::Gold, FairCategory::Artisan, 230),
            ("osmanthus_tea", ItemQuality::Gold, FairCategory::Artisan, 210),
            ("golden_koi", ItemQuality::Iridium, FairCategory::Fish, 260),
            ("spirit_ingot", ItemQuality::Normal, FairCategory::Mineral, 260),
            ("cheese_tea", ItemQuality::Normal, FairCategory::Cooking, 320),
        ];
        for (idx, (id, quality, category, sell_price)) in candidates.into_iter().enumerate() {
            self.festivals.submit_display_slot(
                idx,
                FairDisplaySlot {
                    item_id: id.into(),
                    quality,
                    category,
                    sell_price,
                },
            )?;
        }
        let res = self.festivals.evaluate_fair("moon_harvest_fair")?;
        let _code = self.vm.fair_rank_code(res.total_score as i32);
        self.gold += res.gold_reward;
        if res.rank == FairRank::First {
            self.quests.advance("moon_fair_champ", 1);
        }
        self.audio_events.push(AudioEvent::FairJudged);
        self.last_banner = format!(
            "Moon Fair {:?}: {} pts (+{}g)",
            res.rank, res.total_score, res.gold_reward
        );
        Ok(res)
    }
}
