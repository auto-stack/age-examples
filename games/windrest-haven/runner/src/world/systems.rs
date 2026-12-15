//! World subsystems: rendering queries, audio DSP, VFS, navigation & ORCA.

use super::*;

impl World {
    pub fn active_zone(&self) -> &VillageMap {
        if self.current_map == "farm" {
            &self.map
        } else {
            self.zones.get(&self.current_map).unwrap_or(&self.map)
        }
    }

    pub fn refresh_area_space(&mut self) {
        let space = self.physics.evaluate_space_at(
            [self.player_x, self.player_foot_y - 0.225],
            [0.0, 0.0],
            0.0,
        );
        self.active_area_bus = space.audio_bus;
        self.active_area_damp = space.linear_damp;
    }

    pub fn sync_zone_physics(&mut self) {
        let zone = self.active_zone().clone();
        if let Ok((phys, body)) = build_zone_physics(
            &self.current_map,
            &zone,
            [self.player_x, self.player_foot_y - 0.225],
        ) {
            self.physics = phys;
            self.player_body = body;
        }
        self.area_overlap_events.clear();
        self.refresh_area_space();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw >= 20.0 && zh >= 11.25 {
            self.camera2d.bounds = Some([0.0, 0.0, zw, zh]);
        } else {
            self.camera2d.bounds = None;
        }
    }

    pub fn snap_camera(&mut self, view_w: f32, view_h: f32) {
        self.camera2d.view_size = [view_w, view_h];
        let zone = self.active_zone();
        let zw = zone.width as f32;
        let zh = zone.height as f32;
        if zw < view_w || zh < view_h {
            self.cam_x = (zw - view_w) * 0.5;
            self.cam_y = (zh - view_h) * 0.5;
            self.camera2d.position = [zw * 0.5, zh * 0.5];
            return;
        }
        self.camera2d.snap_to([self.player_x, self.player_foot_y - 0.6]);
        let rect = self.camera2d.visible_rect();
        self.cam_x = rect[0];
        self.cam_y = rect[1];
    }

    pub fn resolve_ground_tile_pair(
        &self,
        zone: &VillageMap,
        tx: usize,
        ty: usize,
        water_phase: usize,
    ) -> (String, Option<String>) {
        let key = zone.ground[ty][tx].as_str();
        let under = zone
            .under_ground
            .get(ty)
            .and_then(|r| r.get(tx))
            .map(String::as_str)
            .unwrap_or("grass_0");

        let fam = terrain_family(key);
        let Some(family) = fam else {
            return (key.to_string(), None);
        };

        let mut nb = [false; 8];
        for (i, [ox, oy]) in NEIGHBORS_8.iter().enumerate() {
            let nx = tx as isize + *ox as isize;
            let ny = ty as isize + *oy as isize;
            nb[i] = if nx < 0 || ny < 0 || nx >= zone.width as isize || ny >= zone.height as isize {
                true
            } else {
                terrain_family(zone.ground[ny as usize][nx as usize].as_str()) == Some(family)
            };
        }
        let mask = blob47_mask(nb);
        let idx = blob47_index(mask).unwrap_or(46);
        let overlay = if key.starts_with("soil_wet_") {
            format!("soil_wet_b{idx}")
        } else if key.starts_with("soil_dry_") {
            format!("soil_dry_b{idx}")
        } else if family == "water" {
            format!("water_f{}_b{idx}", water_phase % 3)
        } else {
            format!("{family}_b{idx}")
        };
        (under.to_string(), Some(overlay))
    }

    pub fn select_hotbar(&mut self, slot: usize) {
        if slot < 9 {
            self.selected_hotbar = slot;
        }
    }

    pub fn scroll_hotbar(&mut self, delta: i32) {
        let cur = self.selected_hotbar as i32;
        self.selected_hotbar = (cur - delta).rem_euclid(9) as usize;
    }

    pub fn toggle_backpack(&mut self) {
        self.backpack_open = !self.backpack_open;
        if self.backpack_open {
            if let Some(n) = self.scene_tree.get_mut(self.backpack_node) {
                n.local.scale = [0.84, 0.84];
            }
            self.tween_mgr.create_tween(self.backpack_node).tween_property(
                self.backpack_node,
                TweenProp::Scale,
                Some(TweenValue::Vec2([0.84, 0.84])),
                TweenValue::Vec2([1.0, 1.0]),
                0.20,
                TransitionType::Back,
                EaseType::Out,
            );
        } else {
            self.held_swap_slot = None;
        }
    }

    pub fn tween_plot(&mut self, idx: usize) {
        if let Some(&pid) = self.plot_nodes.get(idx) {
            if let Some(n) = self.scene_tree.get_mut(pid) {
                n.local.scale = [0.62, 0.62];
            }
            self.tween_mgr.create_tween(pid).tween_property(
                pid,
                TweenProp::Scale,
                Some(TweenValue::Vec2([0.62, 0.62])),
                TweenValue::Vec2([1.0, 1.0]),
                0.24,
                TransitionType::Back,
                EaseType::Out,
            );
        }
    }

    pub fn plot_scale(&self, idx: usize) -> [f32; 2] {
        self.plot_nodes
            .get(idx)
            .and_then(|&id| self.scene_tree.get(id))
            .map_or([1.0, 1.0], |n| n.local.scale)
    }

    pub fn backpack_modal_scale(&self) -> [f32; 2] {
        self.scene_tree
            .get(self.backpack_node)
            .map_or([1.0, 1.0], |n| n.local.scale)
    }

    pub fn fade_alpha(&self) -> f32 {
        self.scene_tree
            .get(self.fade_node)
            .map_or(0.0, |n| n.modulate[3])
    }

    pub fn hot_reload(&mut self) -> Result<usize, String> {
        let delta = self.hot_watcher.poll()?;
        if !delta.changed_scripts.is_empty() {
            self.vm = AutoVm::compile_project(&self.project_root)?;
        }
        let imap_path = self.project_root.join("assets").join("input_map.json");
        if imap_path.is_file() {
            if let Ok(doc) = InputMapDoc::load_file(&imap_path) {
                self.input_state.reload_map(doc);
            }
        }
        let changed = delta.changed_scripts.len()
            + delta.changed_json.len()
            + delta.changed_textures.len();
        if changed > 0 {
            self.hot_reload_count += 1;
        }
        Ok(changed)
    }

    pub fn swap_backpack_slots(&mut self, a: usize, b: usize) -> bool {
        self.backpack.swap_slots(a, b)
    }

    pub fn active_item_id(&self) -> Option<&str> {
        self.backpack
            .slots
            .get(self.selected_hotbar)
            .and_then(|s| s.as_ref())
            .map(|st| st.item_id.as_str())
    }

    pub fn item_icon_sprite(item_id: &str) -> &'static str {
        match item_id {
            "tool_hoe" => "icon_hoe",
            "tool_watering_can" => "icon_watering_can",
            "spirit_pickaxe" => "icon_pickaxe",
            "rice_seed" => "icon_rice_seed",
            "tea_seed" => "icon_tea_seed",
            "radish_seed" => "icon_radish_seed",
            "berry_seed" => "icon_berry_seed",
            "fresh_rice" => "icon_fresh_rice",
            "tea_leaf" => "icon_tea_leaf",
            "jade_radish" => "icon_jade_radish",
            "peach_berry" => "icon_peach_berry",
            "rice_cake" => "icon_rice_cake",
            "spirit_ore" => "icon_spirit_ore",
            "spirit_ingot" => "icon_spirit_ingot",
            "slime_gel" => "icon_slime_gel",
            "milled_rice" => "icon_milled_rice",
            "bamboo_rod" => "icon_pickaxe",
            "river_carp" | "brook_trout" | "golden_koi" => "icon_peach_berry",
            "fresh_egg" | "duck_egg" | "fresh_milk" | "large_milk" => "icon_milled_rice",
            "artisan_cheese" | "golden_mayo" | "osmanthus_cake" | "radish_milk_stew" | "cheese_tea" => "icon_rice_cake",
            "osmanthus_tea" => "icon_tea_leaf",
            _ => "icon_fresh_rice",
        }
    }

    pub fn collect_lights(&self) -> (CanvasModulate, Vec<PointLight2d>) {
        if self.current_map == "spirit_cave" {
            let curve = DayNightCurve2D::stardew_default().sample(0.88);
            let mut modulate = CanvasModulate {
                enabled: true,
                ambient: [
                    curve.ambient[0].min(0.24),
                    curve.ambient[1].min(0.28),
                    curve.ambient[2].min(0.42),
                ],
            };
            modulate.enabled = true;
            let mut l0 = PointLight2d::radial_shadowed(
                [6.5, 7.2],
                4.8,
                [0.45, 0.88, 1.0],
                1.3,
                ShadowFilter2D::Pcf5,
                0.24,
            );
            l0.height = 0.42;
            l0.shadow_color = [0.04, 0.06, 0.14, 0.82];
            let mut l1 = PointLight2d::radial_shadowed(
                [14.2, 7.0],
                5.4,
                [0.95, 0.72, 0.35],
                1.4,
                ShadowFilter2D::Pcf5,
                0.24,
            );
            l1.height = 0.42;
            l1.shadow_color = [0.05, 0.06, 0.12, 0.80];
            let mut l2 = PointLight2d::radial_shadowed(
                [16.0, 8.2],
                4.2,
                [0.48, 0.92, 0.96],
                1.2,
                ShadowFilter2D::Pcf5,
                0.22,
            );
            l2.height = 0.40;
            let mut player_lantern = PointLight2d::radial_shadowed(
                [self.player_x, self.player_foot_y - 0.55],
                5.0,
                [1.0, 0.86, 0.56],
                1.35,
                ShadowFilter2D::Pcf5,
                0.20,
            );
            player_lantern.height = 0.45;
            player_lantern.shadow_color = [0.04, 0.05, 0.12, 0.80];
            return (modulate, vec![l0, l1, l2, player_lantern]);
        }
        let t = if self.is_dusk { 0.78 } else { 0.50 };
        let curve = DayNightCurve2D::stardew_default().sample(t);
        let mut modulate = CanvasModulate {
            enabled: self.is_dusk,
            ambient: curve.ambient,
        };
        if !self.is_dusk {
            let tint = match self.clock.season {
                Season::Spring => [1.0, 0.99, 0.97],
                Season::Summer => [1.02, 1.0, 0.94],
                Season::Autumn => [1.02, 0.94, 0.84],
                Season::Winter => [0.88, 0.94, 1.04],
            };
            modulate.ambient = tint;
            modulate.enabled = self.clock.weather != Weather::Sunny || self.clock.season != Season::Spring;
        }
        if !self.is_dusk && self.current_map == "moon_festival" {
            modulate.ambient = [0.76, 0.78, 0.94];
            modulate.enabled = true;
        }
        let mut lights = Vec::new();
        for ent in &self.active_zone().entities {
            if let Some([lx, ly]) = ent.lantern {
                let mut l = PointLight2d::radial_shadowed(
                    [lx, ly],
                    4.6,
                    [1.0, 0.82, 0.45],
                    1.3,
                    ShadowFilter2D::Pcf5,
                    0.22,
                );
                l.height = 0.45;
                l.shadow_color = [0.06, 0.08, 0.16, 0.78];
                lights.push(l);
            }
        }
        if self.current_map == "farm" {
            for [gx, gy] in [[8.45, 7.1], [9.9, 7.1], [29.8, 7.6], [32.9, 7.2]] {
                let mut l = PointLight2d::radial_shadowed(
                    [gx, gy],
                    4.2,
                    [1.0, 0.80, 0.48],
                    1.2,
                    ShadowFilter2D::Pcf5,
                    0.22,
                );
                l.height = 0.45;
                l.shadow_color = [0.06, 0.08, 0.16, 0.78];
                lights.push(l);
            }
        }
        (modulate, lights)
    }

    pub fn collect_occluders(&self) -> Vec<LightOccluder2D> {
        let mut occs = Vec::new();
        if self.current_map == "spirit_cave" {
            for node in &self.ore_nodes {
                if !node.mined {
                    occs.push(LightOccluder2D::rect(
                        format!("ore_{}", node.id),
                        [node.x - 0.42, node.y - 0.42],
                        [node.x + 0.42, node.y + 0.06],
                    ));
                }
            }
            return occs;
        }
        let (_, lights) = self.collect_lights();
        for (idx, ent) in self.active_zone().entities.iter().enumerate() {
            let Some(c) = ent.coll else {
                continue;
            };
            if ent.is_bridge
                || ent.sprite.is_empty()
                || ent.sprite.contains("fence")
                || ent.sprite.contains("bridge")
                || ent.sprite.contains("lamp")
                || ent.sprite.contains("lantern")
                || ent.sprite.contains("cottage")
                || ent.sprite.contains("house")
                || ent.sprite.contains("building")
                || ent.sprite.contains("shop")
                || ent.sprite.contains("smithy")
                || ent.sprite.contains("mill")
            {
                continue;
            }
            // Keep light origins safely outside solid occluder rectangles so lamps are never self-occluded.
            let contains_light = lights.iter().any(|l| {
                l.position[0] >= c[0] - 0.08
                    && l.position[0] <= c[2] + 0.08
                    && l.position[1] >= c[1] - 0.08
                    && l.position[1] <= c[3] + 0.08
            });
            if !contains_light {
                occs.push(LightOccluder2D::rect(
                    format!("{}_{idx}", ent.sprite),
                    [c[0], c[1]],
                    [c[2], c[3]],
                ));
            }
        }
        occs
    }

    /// Merges vertically contiguous creek boxes on `farm` into reflective water zones,
    /// leaving wooden bridges unmasked so bridges reflect naturally onto the water below.
    pub fn collect_water_reflection_regions(&self) -> Vec<WaterReflectionRegion> {
        if self.current_map != "farm" {
            return Vec::new();
        }
        let mut sorted = self.map.water_colliders.clone();
        sorted.sort_by(|a, b| {
            a[0].total_cmp(&b[0])
                .then_with(|| a[2].total_cmp(&b[2]))
                .then_with(|| a[1].total_cmp(&b[1]))
        });
        let mut merged: Vec<[f32; 4]> = Vec::new();
        for c in sorted {
            if let Some(last) = merged.last_mut() {
                if (last[0] - c[0]).abs() < 1e-3
                    && (last[2] - c[2]).abs() < 1e-3
                    && (last[3] - c[1]).abs() < 1e-3
                {
                    last[3] = c[3];
                    continue;
                }
            }
            merged.push(c);
        }
        merged
            .into_iter()
            .take(16)
            .map(|mut b| {
                // Keep bridge railings above/below y=12..15 out of the reflection mask.
                if (b[3] - 12.0).abs() < 0.25 {
                    b[3] = 11.25;
                }
                if (b[1] - 15.0).abs() < 0.25 {
                    b[1] = 15.15;
                }
                WaterReflectionRegion {
                    min: [b[0] + 0.15, b[1]],
                    max: [b[2] - 0.15, b[3]],
                    tint: [0.22, 0.56, 0.84, 0.10],
                    wave_amp: 0.007,
                    wave_freq: 36.0,
                    wave_speed: 3.2,
                    reflect_alpha: 0.36,
                }
            })
            .collect()
    }

    /// Generates GPU-instanced meadow grass blades (`MultiMesh2dPipeline`) across outdoor
    /// grass tiles, colored per season so 1 draw call animates the entire homestead breeze.
    pub fn collect_meadow_multimesh(&self) -> Vec<MultiMesh2dInstance> {
        if self.current_map != "farm"
            && self.current_map != "qingxi_town"
            && self.current_map != "bamboo_pasture"
            && self.current_map != "moon_festival"
        {
            return Vec::new();
        }
        let zone = self.active_zone();
        let (col_a, col_b) = match self.clock.season {
            Season::Spring => ([0.34, 0.72, 0.30, 0.90], [0.48, 0.82, 0.38, 0.94]),
            Season::Summer => ([0.26, 0.66, 0.28, 0.90], [0.38, 0.78, 0.34, 0.94]),
            Season::Autumn => ([0.74, 0.60, 0.26, 0.90], [0.86, 0.68, 0.30, 0.94]),
            Season::Winter => ([0.68, 0.80, 0.78, 0.88], [0.78, 0.88, 0.88, 0.92]),
        };
        let mut out = Vec::with_capacity(640);
        for ty in 0..zone.height {
            for tx in 0..zone.width {
                let key = zone.ground[ty][tx].as_str();
                if !key.starts_with("grass") {
                    continue;
                }
                let blocked_by_entity = zone.entities.iter().any(|e| {
                    let cx = tx as f32 + 0.5;
                    let cy = ty as f32 + 0.5;
                    let in_coll = e.coll.is_some_and(|c| {
                        cx >= c[0] - 0.15 && cx <= c[2] + 0.15 && cy >= c[1] - 0.15 && cy <= c[3] + 0.15
                    });
                    let in_visual = !e.sprite.is_empty()
                        && !e.is_bridge
                        && cx >= e.x - e.w * 0.44
                        && cx <= e.x + e.w * 0.44
                        && cy >= e.foot_y - e.h * 0.85
                        && cy <= e.foot_y + 0.10;
                    in_coll || in_visual
                });
                if blocked_by_entity {
                    continue;
                }
                for sub in 0..2usize {
                    let seed = (tx * 73 + ty * 139 + sub * 37) as f32;
                    let ox = 0.25 + ((seed * 0.618).fract()) * 0.55;
                    let oy = 0.32 + ((seed * 0.381).fract()) * 0.55;
                    let bx = tx as f32 + ox;
                    let by = ty as f32 + oy;
                    if (bx - self.player_x).hypot(by - self.player_foot_y) < 0.75 {
                        continue;
                    }
                    let tint = if (tx + ty + sub) % 2 == 0 { col_a } else { col_b };
                    out.push(MultiMesh2dInstance {
                        pos: [bx, by],
                        size: [0.09, 0.22 + (sub as f32) * 0.05],
                        rotation: ((tx + sub) as f32 * 0.7).sin() * 0.08,
                        uv_rect: [0.0, 0.0, 1.0, 1.0],
                        color: tint,
                        wind_phase: bx * 0.55 + by * 0.35,
                    });
                    if out.len() >= 960 {
                        return out;
                    }
                }
            }
        }
        out
    }

    /// True if `ent` is an overhead house eave or tree canopy currently occluding the player.
    pub fn is_entity_occluding_player(&self, ent: &MapEntity) -> bool {
        let is_canopy = matches!(
            ent.sprite.as_str(),
            "farmhouse" | "shop_building" | "peach_tree" | "willow" | "bamboo"
        );
        if !is_canopy {
            return false;
        }
        self.player_foot_y < ent.foot_y - 0.10
            && self.player_foot_y >= ent.foot_y - ent.h * 0.88
            && (self.player_x - ent.x).abs() <= ent.w * 0.46
    }

    /// Uniform `CanvasGroup2dPass` alpha (`0.52`) when the player walks behind any eave or canopy.
    pub fn player_behind_eave_fade(&self) -> f32 {
        if self
            .active_zone()
            .entities
            .iter()
            .any(|e| self.is_entity_occluding_player(e))
        {
            0.52
        } else {
            1.0
        }
    }

    /// Creek water surface rectangles `[cx, cy, w, h]` sampled by `BackBufferCopy2d` + `ScreenRefraction`.
    pub fn collect_creek_refraction_rects(&self) -> Vec<[f32; 4]> {
        self.collect_water_reflection_regions()
            .into_iter()
            .map(|r| {
                [
                    (r.min[0] + r.max[0]) * 0.5,
                    (r.min[1] + r.max[1]) * 0.5,
                    (r.max[0] - r.min[0]).max(0.2),
                    (r.max[1] - r.min[1]).max(0.2),
                ]
            })
            .collect()
    }

    /// Parallel sunset `DirectionalLight2D` for outdoor zones at dusk.
    pub fn collect_directional_lights(&self) -> Vec<DirectionalLight2D> {
        if !self.is_dusk || (self.current_map != "farm" && self.current_map != "qingxi_town") {
            return Vec::new();
        }
        vec![DirectionalLight2D {
            direction: [0.80, 0.60],
            color: [1.0, 0.78, 0.50],
            intensity: 0.82,
            shadow_enabled: true,
            shadow_color: [0.05, 0.07, 0.16, 0.78],
            shadow_max_distance: 12.0,
            ..Default::default()
        }]
    }

    /// Frustum-culled meadow grass (`MultiMesh2dInstance`) inside `cam_rect = [l, t, w, h]`.
    pub fn collect_culled_meadow_multimesh(&self, cam_rect: [f32; 4]) -> Vec<MultiMesh2dInstance> {
        let [l, t, w, h] = cam_rect;
        self.collect_meadow_multimesh()
            .into_iter()
            .filter(|m| {
                m.pos[0] >= l - 0.5
                    && m.pos[0] <= l + w + 0.5
                    && m.pos[1] >= t - 0.5
                    && m.pos[1] <= t + h + 0.5
            })
            .collect()
    }

    /// Frustum-culled `JiggleChain2d` silk lantern tassels inside `cam_rect = [l, t, w, h]`.
    pub fn collect_visible_lantern_jiggles(&self, cam_rect: [f32; 4]) -> Vec<&JiggleChain2d> {
        if self.current_map != "farm" {
            return Vec::new();
        }
        let [l, t, w, h] = cam_rect;
        self.lantern_jiggles
            .iter()
            .filter(|j| {
                j.anchor[0] >= l - 1.0
                    && j.anchor[0] <= l + w + 1.0
                    && j.anchor[1] >= t - 1.0
                    && j.anchor[1] <= t + h + 1.0
            })
            .collect()
    }

    pub fn collect_postfx_config(&self) -> PostFx2dConfig {
        let water_regions = self.collect_water_reflection_regions();
        if self.current_map == "spirit_cave" {
            return PostFx2dConfig {
                enabled: true,
                bloom_enabled: true,
                bloom_threshold: 0.65,
                bloom_intensity: 0.62,
                vignette_strength: 0.34,
                vignette_radius: 0.78,
                saturation: 1.06,
                contrast: 1.05,
                temperature: -0.05,
                water_regions,
            };
        }
        if self.is_dusk {
            return PostFx2dConfig {
                enabled: true,
                bloom_enabled: true,
                bloom_threshold: 0.68,
                bloom_intensity: 0.58,
                vignette_strength: 0.26,
                vignette_radius: 0.82,
                saturation: 1.05,
                contrast: 1.04,
                temperature: 0.08,
                water_regions,
            };
        }
        PostFx2dConfig {
            enabled: matches!(
                self.current_map.as_str(),
                "farm" | "qingxi_town" | "bamboo_pasture" | "moon_festival"
            ),
            bloom_enabled: true,
            bloom_threshold: 0.80,
            bloom_intensity: 0.22,
            vignette_strength: 0.08,
            vignette_radius: 0.90,
            saturation: 1.02,
            contrast: 1.01,
            temperature: 0.0,
            water_regions,
        }
    }

    pub fn seasonal_gpu_particle_config(&self, cam_center: [f32; 2]) -> GpuParticles2dConfig {
        let (preset, count, size_range) = match self.clock.season {
            Season::Spring => (GpuParticlePreset::SpringPetals, 240, [0.04, 0.075]),
            Season::Summer => (GpuParticlePreset::SummerFireflies, 180, [0.035, 0.07]),
            Season::Autumn => (GpuParticlePreset::AutumnLeaves, 240, [0.045, 0.08]),
            Season::Winter => (GpuParticlePreset::WinterSnow, 320, [0.03, 0.065]),
        };
        let mut cfg = GpuParticles2dConfig::preset(preset, cam_center, [11.5, 6.5], count);
        cfg.size_range = size_range;
        cfg
    }

    pub fn interactable_highlight_sprite(&self) -> Option<(String, [f32; 2], [f32; 2])> {
        let mut best: Option<(f32, String, [f32; 2], [f32; 2])> = None;
        let max_d2 = 2.6 * 2.6;
        if self.current_map == "spirit_cave" {
            for node in &self.ore_nodes {
                if node.mined {
                    continue;
                }
                let dx = node.x - self.player_x;
                let dy = node.y - self.player_foot_y;
                let d2 = dx * dx + dy * dy;
                if d2 <= max_d2 && best.as_ref().is_none_or(|b| d2 < b.0) {
                    best = Some((d2, "ore_vein".into(), [node.x, node.y - 0.72], [1.5, 1.5]));
                }
            }
            return best.map(|(_, k, c, s)| (k, c, s));
        }
        for ent in &self.active_zone().entities {
            if ent.sprite == "shipping_bin" || ent.sprite == "well" || ent.sprite == "kitchen_hearth" || ent.sprite == "festival_fair_table" {
                let dx = ent.x - self.player_x;
                let dy = ent.foot_y - self.player_foot_y;
                let d2 = dx * dx + dy * dy;
                if d2 <= max_d2 && best.as_ref().is_none_or(|b| d2 < b.0) {
                    let cy = ent.foot_y - ent.h * 0.5;
                    best = Some((d2, ent.sprite.clone(), [ent.x, cy], [ent.w, ent.h]));
                }
            }
        }
        best.map(|(_, k, c, s)| (k, c, s))
    }

    pub fn tr(&self, key: &str) -> String {
        self.i18n.tr(key)
    }

    pub fn toggle_locale(&mut self) -> &str {
        let next = if self.i18n.active_locale == "zh_CN" {
            "en"
        } else {
            "zh_CN"
        };
        let _ = self.i18n.set_locale(next);
        let key = format!("dialogue.elder_{}", self.talk_line.min(TALK_LINE_COUNT - 1));
        self.dialogue_rich_text.set_text(self.i18n.tr(&key));
        &self.i18n.active_locale
    }

    pub fn town_plaza_nav_polygon(&self) -> NavPolygon2d {
        // Walkable L-corridor plaza wrapping the Qingxi Town lantern kiosk, with a central well hole
        NavPolygon2d {
            vertices: vec![
                [2.0, 3.0],
                [18.0, 3.0],
                [18.0, 9.0],
                [9.5, 9.0],
                [9.5, 14.0],
                [2.0, 14.0],
            ],
            holes: vec![vec![[6.2, 5.4], [8.0, 5.4], [8.0, 7.2], [6.2, 7.2]]],
            navigation_layers: 1,
        }
    }

    pub fn town_plaza_nav_region(&self) -> NavigationRegion2d {
        NavigationRegion2d::from_nav_polygon(&self.town_plaza_nav_polygon())
            .expect("valid holed town plaza nav polygon")
    }

    #[cfg(test)]
    pub fn world_nav_map(&self) -> NavigationMap2d {
        let plaza = self.town_plaza_nav_polygon();
        let east_bank = NavPolygon2d {
            vertices: vec![[21.0, 4.0], [26.0, 4.0], [26.0, 12.0], [21.0, 12.0]],
            holes: Vec::new(),
            navigation_layers: 2,
        };
        let bridge = NavigationLink2D {
            id: "qingxi_footbridge".into(),
            start: [17.6, 6.2],
            end: [21.4, 6.2],
            bidirectional: true,
            cost: 1.0,
            navigation_layers: 3,
        };
        NavigationMap2d::from_docs(&[plaza, east_bank], vec![bridge], self.town_obstacles.clone())
            .expect("valid world navigation map")
    }

    pub fn step_npc_crowd_avoidance(&mut self, dt: f32, follow_paths: bool) {
        let mut agents = Vec::with_capacity(1 + self.town_npcs.len());
        let mk_goal = |ag: &NpcAgent| {
            if follow_paths {
                ag.current_path
                    .first()
                    .map(|&[cx, cy]| [cx as f32 + 0.5, cy as f32 + 0.5])
                    .unwrap_or(ag.pos)
            } else {
                ag.pos
            }
        };
        agents.push(RvoAgent2d {
            id: self.elder_agent.id.clone(),
            pos: self.elder_agent.pos,
            vel: [0.0, 0.0],
            goal: mk_goal(&self.elder_agent),
            radius: 0.40,
            max_speed: 1.8,
        });
        for npc in &self.town_npcs {
            agents.push(RvoAgent2d {
                id: npc.id.clone(),
                pos: npc.pos,
                vel: [0.0, 0.0],
                goal: mk_goal(npc),
                radius: 0.40,
                max_speed: 1.8,
            });
        }
        let mut crowd = RvoCrowd2d {
            agents,
            ..Default::default()
        };
        let town_nav = if self.current_map == "qingxi_town" {
            Some(self.town_plaza_nav_region())
        } else {
            None
        };
        crowd.step_with_obstacles(dt, town_nav.as_ref(), &self.town_obstacles);
        if let Some(elder) = crowd.agents.first() {
            self.elder_agent.pos = elder.pos;
            self.elder_pos = elder.pos;
        }
        for (npc, rvo) in self.town_npcs.iter_mut().zip(crowd.agents.iter().skip(1)) {
            npc.pos = rvo.pos;
        }
    }

    #[cfg(test)]
    pub fn lighting_at_point(&self, point: [f32; 2]) -> [f32; 3] {
        let (modulate, lights) = self.collect_lights();
        evaluate_light_at(modulate.ambient, &lights, point)
    }

    #[cfg(test)]
    pub fn load_asset_bytes_via_vfs(&self, rel: &str) -> Result<Vec<u8>, String> {
        DirAssetSource::new(&self.project_root).read_bytes(rel)
    }

    pub fn zone_bus_effect(&self) -> BusEffectPreset {
        match self.active_area_bus.as_deref() {
            Some("CaveReverb") => BusEffectPreset::CaveReverb,
            Some("WaterDamp") => BusEffectPreset::UnderwaterLowpass,
            _ => match self.current_map.as_str() {
                "spirit_cave" => BusEffectPreset::CaveReverb,
                _ => BusEffectPreset::Dry,
            },
        }
    }

    pub fn audio_listener(&self) -> AudioListener2d {
        AudioListener2d {
            position: [self.player_x, self.player_foot_y],
            pan_range: 10.0,
        }
    }

    pub fn collect_spatial_emitters(&self) -> Vec<AudioStreamPlayer2d> {
        let mut emitters = Vec::new();
        match self.current_map.as_str() {
            "farm" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "farm_creek_water".into(),
                    sound_key: "sfx_water".into(),
                    position: [24.4, 13.5],
                    max_distance: 14.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.72,
                    bus: AudioBus::Ambience,
                });
                emitters.push(AudioStreamPlayer2d {
                    id: "farm_bell_post".into(),
                    sound_key: "sfx_talk_open".into(),
                    position: [15.0, 12.0],
                    max_distance: 14.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.65,
                    bus: AudioBus::Sfx,
                });
            }
            "spirit_cave" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "cave_crystal_hum".into(),
                    sound_key: "sfx_dusk".into(),
                    position: [10.5, 8.2],
                    max_distance: 16.0,
                    attenuation_exp: 1.3,
                    base_volume: 0.80,
                    bus: AudioBus::Ambience,
                });
                for node in &self.ore_nodes {
                    if !node.mined {
                        emitters.push(AudioStreamPlayer2d {
                            id: format!("cave_{}", node.id),
                            sound_key: "sfx_harvest".into(),
                            position: [node.x, node.y],
                            max_distance: 12.0,
                            attenuation_exp: 1.5,
                            base_volume: 0.75,
                            bus: AudioBus::Sfx,
                        });
                    }
                }
            }
            "qingxi_town" => {
                emitters.push(AudioStreamPlayer2d {
                    id: "town_lantern_plaza".into(),
                    sound_key: "sfx_talk_open".into(),
                    position: [10.0, 9.0],
                    max_distance: 15.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.60,
                    bus: AudioBus::Ambience,
                });
            }
            _ => {
                emitters.push(AudioStreamPlayer2d {
                    id: "interior_hearth".into(),
                    sound_key: "sfx_dusk".into(),
                    position: [8.0, 4.5],
                    max_distance: 12.0,
                    attenuation_exp: 1.5,
                    base_volume: 0.55,
                    bus: AudioBus::Ambience,
                });
            }
        }
        emitters
    }

    pub fn spatial_event_origin(&self, ev: &AudioEvent) -> Option<([f32; 2], AudioBus)> {
        let [fx, fy] = self.facing.unit();
        match ev {
            AudioEvent::Footstep(_) | AudioEvent::Jump => {
                Some(([self.player_x, self.player_foot_y], AudioBus::Sfx))
            }
            AudioEvent::Plant | AudioEvent::Water | AudioEvent::Harvest => Some((
                [self.player_x + fx * 0.9, self.player_foot_y + fy * 0.9],
                AudioBus::Sfx,
            )),
            AudioEvent::AttackSwing | AudioEvent::OreMined | AudioEvent::EnemyDefeated => Some((
                [self.player_x + fx * 1.1, self.player_foot_y + fy * 1.1],
                AudioBus::Sfx,
            )),
            AudioEvent::TalkLine(_) | AudioEvent::GiftGiven => {
                Some(([self.player_x + fx, self.player_foot_y], AudioBus::Sfx))
            }
            AudioEvent::FishCast | AudioEvent::FishCatch => {
                Some((self.fishing.bobber_pos, AudioBus::Sfx))
            }
            _ => None,
        }
    }

}
