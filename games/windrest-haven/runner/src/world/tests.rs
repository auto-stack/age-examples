use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn project_root() -> std::path::PathBuf {
        Path::new(env!("CARGO_MANIFEST_DIR")).parent().unwrap().to_path_buf()
    }

    #[test]
    fn loads_map_and_manifest_cleanly() {
        let world = World::load(&project_root()).expect("world load");
        assert_eq!(world.map.width, 36);
        assert_eq!(world.map.height, 26);
        assert_eq!(world.map.plots.len(), 12);
        assert!(world.manifest.sprites.contains_key("farmhouse"));
        assert!(world.manifest.sprites.contains_key("teahouse"));
        assert!(world.manifest.sprites.contains_key("farmer_e_2"));
    }

    #[test]
    fn ace_av_compiles_and_executes_auto_sources() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.is_dusk);
        world.toggle_dusk();
        assert!(world.is_dusk);
        world.toggle_dusk();
        assert!(!world.is_dusk);
        assert_eq!(world.vm.interact_stage(0, false, 3), 1);
        assert!(world.vm.interact_watered(1, false, 3));
        assert_eq!(world.vm.interact_seed_delta(0, false, 3), -1);
        assert_eq!(world.vm.interact_harvest_delta(3), 1);
        assert_eq!(world.vm.interact_action(0, false, 3), ACTION_PLANT);
    }

    #[test]
    fn mutating_farmer_at_speed_changes_ace_av_movement() {
        let base = project_root();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp = std::env::temp_dir().join(format!("windrest_mut_{nonce}"));
        fs::create_dir_all(tmp.join("src")).unwrap();
        for name in ["village.at", "crops.at", "ranch.at", "main.at"] {
            fs::copy(base.join("src").join(name), tmp.join("src").join(name)).unwrap();
        }
        let farmer_src = fs::read_to_string(base.join("src").join("farmer.at")).unwrap();
        assert!(farmer_src.contains("4.6"));
        fs::write(tmp.join("src").join("farmer.at"), farmer_src.replace("4.6", "9.2")).unwrap();

        let vm_base = AutoVm::compile_project(&base).unwrap();
        let vm_fast = AutoVm::compile_project(&tmp).unwrap();
        let dx_base = vm_base.step_dx(1.0, 0.0, 0.1);
        let dx_fast = vm_fast.step_dx(1.0, 0.0, 0.1);
        let _ = fs::remove_dir_all(&tmp);
        assert!((dx_fast - dx_base * 2.0).abs() < 1e-4, "expected 2x speed from farmer.at: {dx_base} vs {dx_fast}");
    }

    #[test]
    fn walk_animation_cycles_frames_while_moving() {
        let mut world = World::load(&project_root()).expect("world load");
        world.facing = Facing::East;
        assert_eq!(world.player_sprite_and_flip().0, "farmer_e_0");
        // Walk east in 1/16s increments to observe 8 FPS 4-beat cycle (0 -> 1 -> 0 -> 2)
        let mut seen = Vec::new();
        for _ in 0..8 {
            world.step(1.0, 0.0, 0.0625);
            seen.push(world.player_sprite_and_flip().0);
        }
        assert!(seen.contains(&"farmer_e_0"), "seen: {seen:?}");
        assert!(seen.contains(&"farmer_e_1"), "seen: {seen:?}");
        assert!(seen.contains(&"farmer_e_2"), "seen: {seen:?}");
        world.step(0.0, 0.0, 0.016);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_e_0");
    }

    #[test]
    fn sliding_collision_prevents_walking_into_creek_but_crosses_bridge() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 23.2;
        world.player_foot_y = 13.3;
        for _ in 0..45 {
            world.step(1.0, 0.0, 1.0 / 60.0);
        }
        assert!(world.player_x > 25.5, "should cross bridge over creek: x={}", world.player_x);

        world.player_x = 23.2;
        world.player_foot_y = 17.0;
        for _ in 0..45 {
            world.step(1.0, 0.0, 1.0 / 60.0);
        }
        assert!(world.player_x < 24.0, "creek bank should block crossing: x={}", world.player_x);
    }

    #[test]
    fn farming_plant_water_harvest_cycle_works() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        let seeds_before = world.seeds;
        assert!(world.interact(), "should plant seed on empty plot 9");
        assert_eq!(world.seeds, seeds_before - 1);
        assert_eq!(world.map.plots[9].stage, 1);

        assert!(world.interact(), "should water sprout on plot 9");
        assert!(world.map.plots[9].watered);

        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        let harv_before = world.harvested;
        assert!(world.interact(), "should harvest ripe plot 0");
        assert_eq!(world.harvested, harv_before + 1);
        assert_eq!(world.map.plots[0].stage, 0);
    }

    #[test]
    fn farming_actions_trigger_timed_animations_and_particles() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;

        // 1. Planting
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_PLANT);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_plant_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..5 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_plant_1");
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);

        // 2. Watering
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_WATER);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_water_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..4 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_water_1");
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);

        // 3. Harvesting
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_HARVEST);
        assert_eq!(world.player_sprite_and_flip().0, "farmer_harvest_0");
        assert!(!world.fx_particles.is_empty());
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.055);
        }
        assert_eq!(world.player_sprite_and_flip().0, "farmer_harvest_1");
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.06);
        }
        assert_eq!(world.active_action, ACTION_NONE);
    }

    #[test]
    fn elder_conversation_animates_and_advances_dialogue() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 1.2;
        assert!(world.near_elder());
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_TALK);
        assert_eq!(world.talk_line, 0);

        let mut elder_seen = Vec::new();
        let mut farmer_seen = Vec::new();
        for _ in 0..10 {
            world.step(0.0, 0.0, 0.07);
            elder_seen.push(world.elder_sprite());
            farmer_seen.push(world.player_sprite_and_flip().0);
        }
        assert!(elder_seen.contains(&"elder_talk_0"));
        assert!(elder_seen.contains(&"elder_talk_1"));
        assert!(farmer_seen.contains(&"farmer_talk_0"));
        assert!(farmer_seen.contains(&"farmer_talk_1"));

        // Advance lines 0 -> 1 -> 2 -> closed
        assert!(world.interact());
        assert_eq!(world.talk_line, 1);
        assert!(world.interact());
        assert_eq!(world.talk_line, 2);
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_NONE);

        // Walking exits conversation smoothly
        assert!(world.interact());
        assert_eq!(world.active_action, ACTION_TALK);
        world.step(0.0, 1.0, 0.05);
        assert_eq!(world.active_action, ACTION_NONE);
    }

    #[test]
    fn audio_events_emit_for_footsteps_farming_talk_and_dusk() {
        let mut world = World::load(&project_root()).expect("world load");

        // 1. Stone plaza footstep
        world.player_x = 18.0;
        world.player_foot_y = 13.0;
        world.step(1.0, 0.0, 0.05);
        let evs = world.drain_audio_events();
        assert!(evs.contains(&AudioEvent::Footstep("sfx_step_stone")), "evs={evs:?}");

        // 2. Wooden bridge footstep
        world.player_x = 25.5;
        world.player_foot_y = 13.3;
        world.step(1.0, 0.0, 0.05);
        assert_eq!(world.surface_step_sfx(), "sfx_step_wood");

        // 3. Dusk toggle event
        world.toggle_dusk();
        assert!(world.drain_audio_events().contains(&AudioEvent::DuskChanged(true)));

        // 4. Plant -> Water -> Harvest events
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Plant));
        for _ in 0..10 {
            world.step(0.0, 0.0, 0.07);
        }
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Water));

        world.active_action = ACTION_NONE;
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::Harvest));

        // 5. Talk voice line events + close
        world.active_action = ACTION_NONE;
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 1.2;
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(0)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(1)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkLine(2)));
        assert!(world.interact());
        assert!(world.drain_audio_events().contains(&AudioEvent::TalkClose));
    }

    #[test]
    fn all_game_audio_assets_decode_and_play_in_agp_mock_engine() {
        let root = project_root();
        let mut engine = agp::audio::AudioEngine::new_mock(44100);
        let aud = root.join("assets").join("audio");

        for key in [
            "bgm_village",
            "sfx_step_grass",
            "sfx_step_stone",
            "sfx_step_wood",
            "sfx_plant",
            "sfx_water",
            "sfx_harvest",
            "sfx_talk_open",
            "sfx_dusk",
        ] {
            engine
                .load_file(key, &aud.join(format!("{key}.wav")))
                .unwrap_or_else(|e| panic!("failed loading {key}.wav: {e}"));
        }
        for i in 0..3 {
            let key = format!("voice_elder_{i}");
            let mp3 = aud.join(format!("{key}.mp3"));
            assert!(mp3.is_file(), "expected neural MP3 {}", mp3.display());
            engine
                .load_file(&key, &mp3)
                .unwrap_or_else(|e| panic!("failed loading {}: {e}", mp3.display()));
        }

        engine.play_bgm("bgm_village", 0.36).expect("play bgm");
        engine.play_sfx("sfx_plant", 0.72, 1.0).expect("play plant");
        engine.play_sfx("sfx_water", 0.72, 1.0).expect("play water");
        engine.play_sfx("sfx_harvest", 0.78, 1.0).expect("play harvest");
        engine.play_voice("voice_elder_0", 0.95).expect("play elder voice");
        assert!(engine.is_ducked());
        engine.stop_voice();
        assert!(!engine.is_ducked());
        assert!(engine.toggle_mute());
    }

    #[test]
    fn loads_tileset_v2_and_resolves_autotile_soil_and_props() {
        let world = World::load(&project_root()).expect("world load");
        let stone = world.terrain_tileset.tile_by_name("stone_0").expect("stone_0");
        assert_eq!(
            stone.props.get("step_sfx"),
            Some(&PropValue::Str("sfx_step_stone".into()))
        );
        assert_eq!(stone.props.get("tillable"), Some(&PropValue::Bool(false)));

        // Farmland bed 1 spans x=6..=11, y=14 -> (6,14) has E=2, (7,14) has E|W=10.
        assert_eq!(world.soil_plot_cardinal_mask(6, 14), 2);
        assert_eq!(world.soil_plot_cardinal_mask(7, 14), 10);
        let resolved = agp::render2d::autotile::solve_cell(
            &world.terrain_tileset,
            1,
            |qx, qy| {
                world
                    .map
                    .plots
                    .iter()
                    .any(|p| p.tx as i32 == qx && p.ty as i32 == qy)
                    .then_some(1)
            },
            7,
            14,
        );
        assert_eq!(resolved, Some(5));
    }

    #[test]
    fn player_jumps_over_low_fence_with_rapier2d_and_autobump() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.autobump_calibrated_count > 10);

        // Bamboo fence at (8.0, 18.0) blocks ground movement South at z=0.
        world.player_x = 8.0;
        world.player_foot_y = 17.2;
        for _ in 0..30 {
            world.step(0.0, 1.0, 1.0 / 60.0);
        }
        assert!(world.player_foot_y < 17.55, "fence should block at z=0: y={}", world.player_foot_y);

        // Jump clears collider_height=0.55 and crosses to South side of fence.
        assert!(world.jump());
        for _ in 0..42 {
            world.step(0.0, 1.0, 1.0 / 60.0);
        }
        assert!(world.player_foot_y > 18.3, "expected jump to clear fence: y={}", world.player_foot_y);
    }

    #[test]
    fn harvest_drop_bounces_with_elevation_state() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert_eq!(world.loot_drops.len(), 1);

        let mut peak_z = 0.0f32;
        let mut bounced = false;
        for _ in 0..100 {
            let prev_vz = world.loot_drops[0].elev.vz;
            world.step(0.0, 0.0, 1.0 / 60.0);
            peak_z = peak_z.max(world.loot_drops[0].elev.z);
            if prev_vz < -1.0 && world.loot_drops[0].elev.vz > 0.5 {
                bounced = true;
            }
        }
        assert!(peak_z > 0.4, "drop should arc upward: peak_z={peak_z}");
        assert!(bounced, "drop should bounce with restitution");
    }

    #[test]
    fn camera2d_deadzone_bounds_and_trauma_work() {
        let mut world = World::load(&project_root()).expect("world load");
        let init_x = world.camera2d.position[0];
        // Small movement inside deadzone does not move camera center
        world.step(0.05, 0.0, 1.0 / 60.0);
        assert!((world.camera2d.position[0] - init_x).abs() < 1e-4);

        world.camera2d.add_trauma(0.6);
        world.step(0.0, 0.0, 0.05);
        assert!(world.camera2d.trauma < 0.6);
        assert!(world.camera2d.bounds.is_some());
    }

    #[test]
    fn action_anim_fires_impact_notify_and_fireflies_emit_at_dusk() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 6.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        world.toggle_dusk();
        for _ in 0..25 {
            world.step(0.0, 0.0, 1.0 / 60.0);
        }
        assert!(
            world.action_notifies.iter().any(|n| n.event == "action_impact"),
            "expected action_impact notify, got {:?}",
            world.action_notifies
        );
        assert!(world.fireflies_emitter.active_count() > 0);
    }

    #[test]
    fn lighting2d_dusk_modulate_and_lantern_pools_evaluate_cleanly() {
        let mut world = World::load(&project_root()).expect("world load");
        let noon_far = world.lighting_at_point([1.0, 1.0]);
        assert!(noon_far[0] > 0.95);

        world.toggle_dusk();
        let dusk_far = world.lighting_at_point([1.0, 1.0]);
        let dusk_window = world.lighting_at_point([8.45, 7.1]);
        assert!(dusk_far[0] < 0.5 && dusk_far[2] > dusk_far[0]);
        assert!(dusk_window[0] > dusk_far[0] + 0.4);
    }

    #[test]
    fn windrest_astar_npc_schedule_paths_around_creek_via_bridge() {
        let mut world = World::load(&project_root()).expect("world load");
        world.clock.minutes_of_day = 1020;
        for _ in 0..240 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(
            world.elder_agent.current_path.len() > 4,
            "expected A* path from plaza across creek"
        );
        assert!(
            world.elder_agent.pos[0] < 12.0,
            "expected Elder crossed to west side, got {:?}",
            world.elder_agent.pos
        );
    }

    #[test]
    fn windrest_inventory_harvest_craft_ship_and_overnight_settlement() {
        let mut world = World::load(&project_root()).expect("world load");
        world.backpack.add_item("fresh_rice", 2, ItemQuality::Normal, &world.item_registry);
        world.craft_rice_cake().expect("craft rice cake");
        assert_eq!(world.ship_crafted_goods(), 1);
        let earned = world.sleep_overnight();
        assert_eq!(earned, 180);
        assert_eq!(world.gold, 280);
        assert_eq!(world.clock.day, 2);
    }

    #[test]
    fn windrest_warp_cottage_and_offmap_machine_tick() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.rice_mill.start_processing("milled_rice", 2, 180));
        world.player_x = 9.0;
        world.player_foot_y = 9.5;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "cottage");
        let _ = world.sleep_overnight();
        assert!(world.rice_mill.ready);
        let collected = world
            .rice_mill
            .collect_ready(&mut world.backpack, &world.item_registry)
            .unwrap()
            .expect("mill output");
        assert_eq!(collected.item_id, "milled_rice");
        assert_eq!(collected.count, 2);
    }

    #[test]
    fn windrest_save_v2_roundtrip_and_tamper_rejection() {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let dir = std::env::temp_dir().join(format!("windrest_save2_{stamp}"));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("slot1.json");

        let mut world = World::load(&project_root()).expect("world load");
        world.gold = 777;
        world.dialogue_flags.insert("elder_blessing".into());
        world.save_v2(&path).expect("save_v2");

        let mut loaded = World::load(&project_root()).expect("world load");
        loaded.load_save_v2(&path).expect("load_save_v2");
        assert_eq!(loaded.gold, 777);
        assert!(loaded.dialogue_flags.contains("elder_blessing"));

        let tampered = fs::read_to_string(&path).unwrap().replace("777", "99999");
        fs::write(&path, tampered).unwrap();
        assert!(loaded.load_save_v2(&path).is_err());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn loads_studio_generated_duckling_sprite_sheet_and_notifies() {
        #[derive(serde::Deserialize)]
        struct ClipNotify {
            frame: usize,
            event: String,
        }
        #[derive(serde::Deserialize)]
        struct ClipEntry {
            fps: f32,
            looping: bool,
            frames: Vec<[u32; 4]>,
            notifies: Vec<ClipNotify>,
        }
        #[derive(serde::Deserialize)]
        struct FrameEntry {
            rect: [u32; 4],
            bump: Option<serde_json::Value>,
        }
        #[derive(serde::Deserialize)]
        struct DuckSheet {
            schema: String,
            name: String,
            atlas: String,
            frame_size: [u32; 2],
            frames: Vec<FrameEntry>,
            clips: std::collections::BTreeMap<String, ClipEntry>,
            sockets: std::collections::BTreeMap<String, [f32; 2]>,
            max_foot_jitter_px: f32,
        }

        let assets = project_root().join("assets");
        let json_path = assets.join("village_duckling.sprite.json");
        let raw = fs::read_to_string(&json_path).expect("read village_duckling.sprite.json");
        let doc: DuckSheet = serde_json::from_str(&raw).expect("parse age.sprite/1");
        assert_eq!(doc.schema, "age.sprite/1");
        assert_eq!(doc.name, "village_duckling");
        assert_eq!(doc.frame_size, [32, 32]);
        assert_eq!(doc.frames.len(), 16);
        assert!(doc.max_foot_jitter_px <= 1.0);
        assert!(doc.frames.iter().all(|f| f.bump.is_some() && f.rect[2] == 32));
        for dir_clip in ["walk_down", "walk_up", "walk_left", "walk_right"] {
            let clip = doc.clips.get(dir_clip).expect("directional clip");
            assert_eq!(clip.frames.len(), 4);
            assert!(clip.looping && clip.fps >= 6.0);
        }
        let walk_down = doc.clips.get("walk_down").unwrap();
        assert!(walk_down.notifies.iter().any(|n| n.event == "quack_step" && n.frame == 1));
        assert!(doc.sockets.contains_key("beak"));

        let png_path = assets.join(&doc.atlas);
        let png_bytes = fs::read(&png_path).expect("read village_duckling.png");
        let im = image::load_from_memory(&png_bytes).expect("decode duckling PNG");
        assert_eq!(im.width(), 128);
        assert_eq!(im.height(), 128);
    }

    #[test]
    fn windrest_four_zones_warp_farm_cottage_town_cave() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.duckling_sheet_loaded);
        assert_eq!(world.current_map, "farm");

        world.warp_to_zone("cottage").expect("warp cottage");
        assert_eq!(world.current_map, "cottage");
        world.player_x = 8.0;
        world.player_foot_y = 10.8;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "farm");

        world.player_x = 35.0;
        world.player_foot_y = 12.5;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "qingxi_town");

        world.player_x = 25.5;
        world.player_foot_y = 4.6;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "spirit_cave");

        let (mod_cave, cave_lights) = world.collect_lights();
        assert!(mod_cave.ambient[0] < 0.35 && cave_lights.len() >= 3);
    }

    #[test]
    fn windrest_spirit_cave_jump_combat_and_ore_mining() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        // Grounded player cannot cross cave chasm at x=11.5
        assert!(!world.can_cross_cave_chasm(11.5));
        assert!(world.jump());
        world.step(0.0, 0.0, 0.1);
        assert!(world.can_cross_cave_chasm(11.5));

        // Combat slime_1 at (8.5, 7.5) and mine west vein at (7.2, 7.5)
        world.player_x = 8.0;
        world.player_foot_y = 7.5;
        assert!(world.attack_or_mine());
        assert!(world.attack_or_mine());
        assert!(!world.cave_enemies[0].alive);
        assert_eq!(world.backpack.count_of("slime_gel"), 1);

        world.player_x = 7.0;
        world.player_foot_y = 7.5;
        assert!(world.attack_or_mine());
        assert!(world.attack_or_mine());
        assert!(world.ore_nodes[0].mined);
        assert!(world.backpack.count_of("spirit_ore") >= 3);
    }

    #[test]
    fn windrest_four_scheduled_npcs_and_branching_dialogue() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.town_npcs.len(), 3); // elder + 3 town/village NPCs = 4 total
        let mut names = vec![world.elder_agent.name.clone()];
        names.extend(world.town_npcs.iter().map(|n| n.name.clone()));
        assert_eq!(names.len(), 4);

        let line = world.talk_to_npc("merchant_su").expect("talk merchant");
        assert!(line.contains("Su Wanniang"));
        assert!(world.dialogue_flags.contains("met_merchant_su"));
        assert_eq!(world.town_npcs[0].friendship, 10);

        let _ = world.talk_to_npc("blacksmith_shi").expect("talk blacksmith");
        let _ = world.talk_to_npc("herbalist_liu").expect("talk herbalist");
        assert_eq!(world.dialogue_flags.len(), 3);
    }

    #[test]
    fn windrest_town_shop_crafting_spirit_ingot_and_economy() {
        let mut world = World::load(&project_root()).expect("world load");
        let tea_before = world.backpack.count_of("tea_seed");
        let spent = world.buy_from_shop("tea_seed", 2).expect("buy tea seeds");
        assert_eq!(spent, 90);
        assert_eq!(world.gold, 10);
        assert_eq!(world.backpack.count_of("tea_seed"), tea_before + 2);

        world.backpack.add_item("spirit_ore", 2, ItemQuality::Normal, &world.item_registry);
        world.craft_spirit_ingot().expect("craft spirit ingot");
        assert_eq!(world.backpack.count_of("spirit_ingot"), 1);

        let earned = world.sell_to_shop("spirit_ingot", 1).expect("sell ingot");
        assert_eq!(earned, 260);
        assert_eq!(world.gold, 270);
    }

    #[test]
    fn windrest_four_seasons_weather_rain_auto_waters_and_save_v2_persists() {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let dir = std::env::temp_dir().join(format!("windrest_w2d4_save_{stamp}"));
        fs::create_dir_all(&dir).unwrap();
        let path = dir.join("slot1.json");

        let mut world = World::load(&project_root()).expect("world load");
        world.map.plots[0].stage = 1;
        world.map.plots[0].watered = false;
        let (season, weather) = world.cycle_season_weather_demo();
        assert_eq!(season, Season::Summer);
        assert_eq!(weather, Weather::Sunny);

        // Rotate all the way around to Spring Rain so crop auto-waters
        world.cycle_season_weather_demo();
        world.cycle_season_weather_demo();
        let (s2, w2) = world.cycle_season_weather_demo();
        assert_eq!(s2, Season::Spring);
        assert_eq!(w2, Weather::Rain);
        assert!(world.map.plots[0].watered);

        let _ = world.talk_to_npc("merchant_su").unwrap();
        world.save_v2(&path).expect("save v2");
        let mut reloaded = World::load(&project_root()).expect("reload");
        reloaded.load_save_v2(&path).expect("load save v2");
        assert_eq!(reloaded.clock.season, Season::Spring);
        assert_eq!(reloaded.clock.weather, Weather::Rain);
        assert_eq!(reloaded.town_npcs[0].friendship, 10);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn windrest_blob47_autotile_resolves_edges_corners_and_live_watering() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm = world.active_zone().clone();
        // Top-left farmland corner (6, 14) has E+S+SE neighbors -> not interior index 46
        let (under, ov) = world.resolve_ground_tile_pair(&farm, 6, 14, 0);
        assert!(under.starts_with("grass_"));
        let ov_name = ov.expect("soil blob47 overlay");
        assert!(ov_name.starts_with("soil_wet_b"), "got {ov_name}");
        assert_ne!(ov_name, "soil_wet_b46", "edge plot must not use fully enclosed interior tile");

        // Watering an adjacent dry plot keeps smooth connected mask while changing dry->wet
        world.player_x = 10.5;
        world.player_foot_y = 13.65;
        world.facing = Facing::South;
        assert!(world.interact());
        let (_, ov_after) = world.resolve_ground_tile_pair(world.active_zone(), 10, 14, 0);
        assert!(ov_after.unwrap().starts_with("soil_wet_b"));
    }

    #[test]
    fn windrest_five_scenes_have_distinct_maps_and_enterable_doors() {
        let mut world = World::load(&project_root()).expect("world load");
        for z in ["farm", "cottage", "qingxi_town", "shop_interior", "spirit_cave"] {
            assert!(world.zones.contains_key(z), "missing zone {z}");
        }
        // Enter farmhouse front door (farm -> cottage)
        world.player_x = 9.2;
        world.player_foot_y = 9.0;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "cottage");
        // Exit cottage south doormat (cottage -> farm)
        world.player_x = 8.0;
        world.player_foot_y = 10.9;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "farm");
        // Enter town -> shop -> exit shop -> cave
        world.warp_to_zone("qingxi_town").unwrap();
        world.player_x = 7.5;
        world.player_foot_y = 6.8;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "shop_interior");
        world.player_x = 8.0;
        world.player_foot_y = 10.9;
        assert!(world.check_and_warp());
        assert_eq!(world.current_map, "qingxi_town");
    }

    #[test]
    fn windrest_hotbar_1_to_9_select_and_multi_crop_planting_harvest() {
        let mut world = World::load(&project_root()).expect("world load");
        world.select_hotbar(4); // Tea Seed
        assert_eq!(world.active_item_id(), Some("tea_seed"));
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert_eq!(world.map.plots[9].crop_kind, CropKind::Tea);
        assert_eq!(world.map.plots[9].stage, 1);

        // Radish seed on slot 6 (index 5) -> empty plot 10 at (10,16)
        world.select_hotbar(5);
        assert_eq!(world.active_item_id(), Some("radish_seed"));
        world.player_x = 10.5;
        assert!(world.interact());
        assert_eq!(world.map.plots[10].crop_kind, CropKind::Radish);

        // Harvest ripe Tea at (7, 14) -> adds tea_leaf
        world.active_action = ACTION_NONE;
        world.player_x = 7.5;
        world.player_foot_y = 13.65;
        assert!(world.interact());
        assert_eq!(world.backpack.count_of("tea_leaf"), 1);

        // Hoe on empty farm grass tiles a brand new plot live!
        world.active_action = ACTION_NONE;
        world.select_hotbar(0);
        world.player_x = 14.5;
        world.player_foot_y = 13.5;
        world.facing = Facing::South;
        let plots_before = world.map.plots.len();
        assert!(world.interact());
        assert_eq!(world.map.plots.len(), plots_before + 1);
    }

    #[test]
    fn windrest_backpack_toggle_and_slot_swap_updates_hotbar() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.backpack_open);
        world.toggle_backpack();
        assert!(world.backpack_open);
        assert_eq!(world.active_item_id(), Some("rice_seed"));
        assert!(world.swap_backpack_slots(3, 6));
        assert_eq!(world.active_item_id(), Some("berry_seed"));
        world.toggle_backpack();
        assert!(!world.backpack_open);
    }

    #[test]
    fn windrest_cottage_bed_sleep_and_shop_interior_purchase() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("cottage").unwrap();
        world.player_x = 2.8;
        world.player_foot_y = 4.4;
        let day_before = world.clock.day;
        assert!(world.interact(), "bed sleep should trigger overnight");
        assert_eq!(world.clock.day, day_before + 1);

        world.warp_to_zone("shop_interior").unwrap();
        world.player_x = 8.0;
        world.player_foot_y = 5.8;
        let gold_before = world.gold;
        assert!(world.interact(), "shop counter should sell seed & greet");
        assert!(world.gold < gold_before);
    }

    #[test]
    fn windrest_hd_atlas_manifest_64px_and_zero_fengqi_refs() {
        let root = project_root();
        let manifest_raw = fs::read_to_string(root.join("assets").join("atlas.manifest.json")).unwrap();
        let val: serde_json::Value = serde_json::from_str(&manifest_raw).unwrap();
        assert_eq!(val["tile_px"], 64);
        assert!(val["atlases"].get("terrain_autotile.png").is_some());
        for sprite in [
            "farmhouse", "shop_building", "forge_building", "cave_entrance",
            "bridge_wood", "bridge_stone", "hud_hotbar_bar", "hud_backpack_panel",
            "icon_hoe", "crop_tea_3", "crop_radish_3", "crop_berry_3",
        ] {
            assert!(val["sprites"].get(sprite).is_some(), "missing HD sprite {sprite}");
        }
        let world = World::load(&root).unwrap();
        assert_eq!(world.manifest.tile_px, 64);
        assert!(world.active_zone().width >= 30);
    }

    #[test]
    fn windrest_inputmap_keyboard_and_mock_gamepad_move_and_buffer() {
        let mut world = World::load(&project_root()).expect("world load");
        let start_x = world.player_x;

        // Analog gamepad stick + South button buffered interact
        let mut mock = agp::input2d::MockGamepadBackend::new(true);
        mock.snapshot.axes[agp::input2d::GamepadAxis::LeftX.index()] = 1.0;
        mock.snapshot.buttons.insert(agp::input2d::GamepadBtn::East); // jump
        use agp::input2d::GamepadBackend;
        world.input_state.set_gamepad(mock.poll());
        world.input_state.step(0.016);
        assert!(world.input_state.consume_buffered("jump"));

        let mv = world
            .input_state
            .get_vector("move_left", "move_right", "move_up", "move_down");
        assert!(mv[0] > 0.8);
        world.step(mv[0], mv[1], 0.10);
        assert!(world.player_x > start_x);
    }

    #[test]
    fn windrest_tween2d_crop_bounce_and_backpack_pop() {
        let mut world = World::load(&project_root()).expect("world load");
        world.toggle_backpack();
        assert!(world.backpack_open);
        assert!(world.backpack_modal_scale()[0] < 0.9);
        world.step(0.0, 0.0, 0.12);
        assert!(world.backpack_modal_scale()[0] > 0.92);

        world.select_hotbar(4); // tea_seed
        world.player_x = 9.5;
        world.player_foot_y = 15.65;
        world.facing = Facing::South;
        assert!(world.interact());
        assert!(world.plot_scale(9)[0] < 0.8);
        for _ in 0..8 {
            world.step(0.0, 0.0, 0.04);
        }
        assert!((world.plot_scale(9)[0] - 1.0).abs() < 1e-3);
    }

    #[test]
    fn windrest_anim_player_zone_fade_and_signal_bus_events() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("cottage").unwrap();
        assert_eq!(world.anim_player.current_clip(), Some("zone_fade"));
        for _ in 0..3 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(world.fade_alpha() > 0.65);
        for _ in 0..6 {
            world.step(0.0, 0.0, 0.05);
        }
        assert!(world.fade_alpha() < 0.05);

        let signals: Vec<String> = world
            .signal_bus
            .history()
            .iter()
            .map(|s| s.signal.clone())
            .collect();
        assert!(signals.iter().any(|s| s == "zone_warped"));
        assert!(signals.iter().any(|s| s == "fade_midpoint"));
        assert!(signals.iter().any(|s| s == "animation_finished"));
    }

    #[test]
    fn windrest_f6_hot_reload_updates_at_vm_and_preserves_state() {
        let base = project_root();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp = std::env::temp_dir().join(format!("windrest_hotreload_{nonce}"));
        fs::create_dir_all(tmp.join("src")).unwrap();
        fs::create_dir_all(tmp.join("assets").join("audio")).unwrap();
        for name in ["village.at", "crops.at", "farmer.at", "ranch.at", "main.at"] {
            fs::copy(base.join("src").join(name), tmp.join("src").join(name)).unwrap();
        }
        for name in [
            "atlas.manifest.json",
            "village_map.json",
            "world_maps.json",
            "terrain.tileset.json",
            "terrain_autotile.png",
            "terrain.png",
            "structures.png",
            "props.png",
            "actors.png",
            "ui.png",
            "input_map.json",
        ] {
            let src = base.join("assets").join(name);
            if src.is_file() {
                fs::copy(src, tmp.join("assets").join(name)).unwrap();
            }
        }

        let mut world = World::load(&tmp).expect("world load");
        world.gold = 777;
        world.player_x = 14.2;
        assert_eq!(world.hot_reload().unwrap(), 0);

        let farmer_src = fs::read_to_string(tmp.join("src").join("farmer.at")).unwrap();
        fs::write(tmp.join("src").join("farmer.at"), farmer_src.replace("4.6", "9.2")).unwrap();

        let changed = world.hot_reload().unwrap();
        assert!(changed >= 1);
        assert_eq!(world.hot_reload_count, 1);
        assert_eq!(world.gold, 777);
        assert!((world.player_x - 14.2).abs() < 1e-4);
        assert!((world.vm.step_dx(1.0, 0.0, 0.1) - 0.92).abs() < 1e-3);
        let _ = fs::remove_dir_all(&tmp);
    }

    #[test]
    fn windrest_inputmap_rebind_persists_roundtrip() {
        let root = project_root();
        let doc = InputMapDoc::load_file(&root.join("assets").join("input_map.json")).unwrap();
        let nonce = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let tmp_file = std::env::temp_dir().join(format!("windrest_rebind_{nonce}.json"));

        let mut modified = doc;
        modified.rebind_action(
            "interact",
            vec![agp::input2d::InputBinding::Key {
                code: "KeyZ".into(),
            }],
        );
        modified.save_file(&tmp_file).unwrap();
        let reloaded = InputMapDoc::load_file(&tmp_file).unwrap();
        let _ = fs::remove_file(&tmp_file);

        let mut state = InputState2D::new(reloaded);
        state.set_key("KeyZ", true);
        state.step(0.016);
        assert!(state.is_action_just_pressed("interact"));
    }

    #[test]
    fn w2d6b_day_night_curve_modulates_dusk_and_noon_cleanly() {
        let mut world = World::load(&project_root()).expect("world load");
        let (mod_noon, _) = world.collect_lights();
        assert!(mod_noon.ambient[0] > 0.95);

        world.toggle_dusk();
        let (mod_dusk, dusk_lights) = world.collect_lights();
        assert!(mod_dusk.enabled);
        assert!(mod_dusk.ambient[0] < 0.50 && mod_dusk.ambient[2] > mod_dusk.ambient[0]);
        assert!(!dusk_lights.is_empty());
        assert!(dusk_lights.iter().all(|l| l.shadow_enabled));
    }

    #[test]
    fn w2d6b_farm_and_cave_collect_occluders_for_structures_and_ores() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm_occ = world.collect_occluders();
        assert!(!farm_occ.is_empty(), "expected farm structure/tree occluders");

        world.warp_to_zone("spirit_cave").expect("warp cave");
        let cave_occ = world.collect_occluders();
        assert_eq!(cave_occ.len(), world.ore_nodes.len());
    }

    #[test]
    fn w2d6b_spirit_cave_follow_lantern_and_ore_shadow_occlusion() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        world.player_x = 6.2;
        world.player_foot_y = 7.5;
        let (_, lights) = world.collect_lights();
        assert!(lights.len() >= 4);
        let follow = lights.last().unwrap();
        assert!((follow.position[0] - 6.2).abs() < 1e-4);

        let occs = world.collect_occluders();
        // Follow lantern at x=6.2 sits left of vein_west (x=7.2); point at x=8.2 behind vein_west is occluded.
        let vis_front = shadow_visibility_at(follow, [6.6, 7.5], &occs);
        let vis_behind = shadow_visibility_at(follow, [8.2, 7.4], &occs);
        assert!(vis_front > 0.85, "expected front clear ({vis_front})");
        assert!(vis_behind < vis_front - 0.5, "expected ore shadow occlusion ({vis_behind} vs {vis_front})");
    }

    #[test]
    fn w2d6b_shadowed_lights_cast_lower_visibility_behind_occluder() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp cave");
        let (modulate, lights) = world.collect_lights();
        let occs = world.collect_occluders();
        let lit = evaluate_light_with_shadows(modulate.ambient, &lights, &occs, [6.5, 7.2]);
        let unshadowed = evaluate_light_at(modulate.ambient, &lights, [8.3, 7.4]);
        let shadowed = evaluate_light_with_shadows(modulate.ambient, &lights, &occs, [8.3, 7.4]);
        assert!(lit[1] > shadowed[1] + 0.15);
        assert!(shadowed[0] <= unshadowed[0] + 1e-4);
    }

    #[test]
    fn w2d7b_farm_collects_creek_water_reflection_regions() {
        let world = World::load(&project_root()).expect("world load");
        let regions = world.collect_water_reflection_regions();
        assert!(
            !regions.is_empty() && regions.len() <= 16,
            "expected merged farm creek reflection regions <= 16, got {}",
            regions.len()
        );
        // Wooden bridge sits around y=12..15, so regions are split around bridge cleanly.
        assert!(regions.iter().any(|r| r.max[1] <= 12.1));
        assert!(regions.iter().any(|r| r.min[1] >= 14.9));
    }

    #[test]
    fn w2d7b_postfx_config_enables_bloom_for_dusk_and_cave() {
        let mut world = World::load(&project_root()).expect("world load");
        let day_fx = world.collect_postfx_config();
        assert!(day_fx.enabled && !day_fx.water_regions.is_empty());

        world.toggle_dusk();
        let dusk_fx = world.collect_postfx_config();
        assert!(dusk_fx.bloom_enabled && dusk_fx.bloom_intensity > day_fx.bloom_intensity);
        assert!(dusk_fx.vignette_strength > day_fx.vignette_strength);

        world.warp_to_zone("spirit_cave").expect("warp cave");
        let cave_fx = world.collect_postfx_config();
        assert!(cave_fx.enabled && cave_fx.bloom_enabled && cave_fx.vignette_strength >= 0.3);
    }

    #[test]
    fn w2d7b_seasonal_gpu_particles_switch_across_four_seasons() {
        let mut world = World::load(&project_root()).expect("world load");
        world.clock.season = Season::Spring;
        let spring = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Summer;
        let summer = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Autumn;
        let autumn = world.seasonal_gpu_particle_config([10.0, 10.0]);
        world.clock.season = Season::Winter;
        let winter = world.seasonal_gpu_particle_config([10.0, 10.0]);

        assert!(!spring.additive && summer.additive);
        assert_eq!(winter.shape, 3);
        assert!(autumn.wind[0] > 0.7 && spring.color_start[0] >= 0.99);
    }

    #[test]
    fn w2d7b_nine_patch_ui_frame_preserves_corners() {
        let world = World::load(&project_root()).expect("world load");
        let entry = world
            .manifest
            .sprites
            .get("hud_backpack_panel")
            .expect("hud_backpack_panel sprite");
        let dims = world.manifest.atlases[&entry.atlas].size;
        let np = NinePatchRect {
            atlas: entry.atlas.clone(),
            rect: entry.rect,
            margins: [18, 18, 18, 18],
            center: [10.0, 5.0],
            size: [11.8, 4.75],
            border_world: [0.3, 0.3, 0.3, 0.3],
            color: [1.0; 4],
        };
        let cmds = np.build_cmds(dims).unwrap();
        assert_eq!(cmds.len(), 9);
        assert!((cmds[0].size[0] - 0.3).abs() < 1e-4);
        assert!((cmds[8].size[1] - 0.3).abs() < 1e-4);
    }

    #[test]
    fn w2d8b_spirit_cave_enables_cave_reverb_bus_effect() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::Dry);
        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::CaveReverb);
        world.warp_to_zone("farm").expect("warp farm");
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::Dry);
    }

    #[test]
    fn w2d8b_farm_and_cave_emit_zone_spatial_audio_emitters() {
        let mut world = World::load(&project_root()).expect("world load");
        let farm_emitters = world.collect_spatial_emitters();
        assert!(farm_emitters.iter().any(|e| e.id == "farm_creek_water"));
        assert!(farm_emitters.iter().any(|e| e.id == "farm_bell_post"));

        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        let cave_emitters = world.collect_spatial_emitters();
        assert!(cave_emitters.iter().any(|e| e.id == "cave_crystal_hum"));
        assert!(cave_emitters.iter().any(|e| e.id.starts_with("cave_")));
    }

    #[test]
    fn w2d8b_spatial_audio_pans_left_right_and_attenuates_over_distance() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 18.0;
        world.player_foot_y = 13.5;
        let listener = world.audio_listener();
        let emitters = world.collect_spatial_emitters();
        let bell_left = emitters.iter().find(|e| e.id == "farm_bell_post").unwrap();
        let creek_right = emitters.iter().find(|e| e.id == "farm_creek_water").unwrap();

        let left_sample = evaluate_spatial_2d(bell_left, listener, 1.0, BusEffectPreset::Dry);
        let right_sample = evaluate_spatial_2d(creek_right, listener, 1.0, BusEffectPreset::Dry);
        assert!(left_sample.pan < -0.2, "bell to west should pan left: {left_sample:?}");
        assert!(right_sample.pan > 0.5, "creek to east should pan right: {right_sample:?}");

        world.player_x = 0.0;
        let far_sample = evaluate_spatial_2d(creek_right, world.audio_listener(), 1.0, BusEffectPreset::Dry);
        assert!(!far_sample.in_range);
        assert_eq!(far_sample.volume, 0.0);
    }

    #[test]
    fn w2d8b_spatial_audio_engine_routes_cave_reverb_with_mock_backend() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("warp spirit_cave");
        let effect = world.zone_bus_effect();
        assert_eq!(effect, BusEffectPreset::CaveReverb);

        let emitter = world.collect_spatial_emitters().into_iter().next().unwrap();
        let listener = world.audio_listener();
        let mut engine = agp::audio::AudioEngine::new_mock(44100);
        let wav_path = project_root()
            .join("assets")
            .join("audio")
            .join(format!("{}.wav", emitter.sound_key));
        engine.load_file(&emitter.sound_key, &wav_path).unwrap();
        engine.set_bus_effect(AudioBus::Ambience, effect);
        let sample = engine.play_sfx_spatial(&emitter, listener, 1.0).unwrap();
        assert!(sample.in_range);
        assert!(sample.reverb_tail);
    }

    #[test]
    fn w2d9b_i18n_switches_between_zh_cn_and_en() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.i18n.active_locale, "zh_CN");
        assert!(world.tr("hud.title").contains("风栖桃源"));
        assert_eq!(world.toggle_locale(), "en");
        assert!(world.tr("hud.title").contains("WindRest Haven"));
        assert_eq!(world.toggle_locale(), "zh_CN");
    }

    #[test]
    fn w2d9b_bbcode_dialogue_typewriter_steps_and_completes() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.elder_pos[0];
        world.player_foot_y = world.elder_pos[1] + 0.8;
        assert!(world.interact());
        assert_eq!(world.dialogue_rich_text.visible_count(), 0);
        world.step(0.0, 0.0, 0.25);
        let mid = world.dialogue_rich_text.visible_count();
        assert!(mid > 0 && mid < world.dialogue_rich_text.total_chars);
        for _ in 0..30 {
            world.step(0.0, 0.0, 0.1);
        }
        assert!(world.dialogue_rich_text.is_complete());
        assert!(world.dialogue_rich_text.visible_text().contains("青溪镇"));
    }

    #[test]
    fn w2d9b_town_plaza_navmesh_paths_cleanly_around_corner() {
        let world = World::load(&project_root()).expect("world load");
        let nav = world.town_plaza_nav_region();
        let path = nav.find_path([16.5, 5.0], [5.0, 12.5]);
        assert!(path.len() >= 3);
        for pt in path {
            assert!(nav.contains_point(pt).is_some(), "pt out of plaza: {pt:?}");
        }
    }

    #[test]
    fn w2d9b_rvo_crowd_keeps_town_npcs_separated() {
        let mut world = World::load(&project_root()).expect("world load");
        if world.town_npcs.len() >= 2 {
            world.town_npcs[0].pos = [8.0, 8.0];
            world.town_npcs[0].current_path = vec![[11, 8]];
            world.town_npcs[1].pos = [11.0, 8.0];
            world.town_npcs[1].current_path = vec![[8, 8]];
            for _ in 0..60 {
                world.step_npc_crowd_avoidance(0.03, true);
            }
            let d = (world.town_npcs[0].pos[0] - world.town_npcs[1].pos[0])
                .hypot(world.town_npcs[0].pos[1] - world.town_npcs[1].pos[1]);
            assert!(d >= 0.75, "expected NPC RVO separation >= 0.75, got {d}");
        }
    }

    #[test]
    fn w2d11b_area2d_cave_and_creek_space_override() {
        let mut world = World::load(&project_root()).expect("world load");
        // Move to farm creek pond area -> WaterDamp + 0.45 damp
        world.player_x = 16.5;
        world.player_foot_y = 11.2;
        world.step(0.0, 0.0, 0.05);
        assert_eq!(world.active_area_bus.as_deref(), Some("WaterDamp"));
        assert!((world.active_area_damp - 0.45).abs() < 1e-4);

        // Warp to spirit_cave -> CaveReverb + 0.20 damp
        world.warp_to_zone("spirit_cave").expect("cave warp");
        assert_eq!(world.active_area_bus.as_deref(), Some("CaveReverb"));
        assert!((world.active_area_damp - 0.20).abs() < 1e-4);
    }

    #[test]
    fn w2d11b_richtext_layout_wraps_cjk_and_en() {
        let mut world = World::load(&project_root()).expect("world load");
        world.dialogue_rich_text.set_text(world.i18n.tr("dialogue.elder_0"));
        world.dialogue_rich_text.skip();
        let spans = world.dialogue_rich_text.visible_spans();
        let layout = agp::gameplay2d::layout_rich_text(&spans, [0.0, 0.0], 260.0, 32.0, 0.2, |c| {
            if c as u32 >= 0x2E80 { 22.0 } else { 11.0 }
        });
        assert!(layout.line_count >= 2, "expected wrapped CJK dialogue, got {}", layout.line_count);
    }

    #[test]
    fn w2d11b_i18n_tr_n_pluralization() {
        let mut world = World::load(&project_root()).expect("world load");
        world.toggle_locale(); // en
        let one = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 1, &[("item", "rice")]);
        let many = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 3, &[("item", "rice")]);
        assert_eq!(one, "Harvested 1 rice!");
        assert_eq!(many, "Harvested 3 rices!");
        world.toggle_locale(); // back to zh_CN
        let zh = world.i18n.tr_n("harvest.crop_one", "harvest.crop_other", 2, &[("item", "rice")]);
        assert!(zh.contains("2"));
    }

    #[test]
    fn w2d11b_area_overlap_events() {
        let mut world = World::load(&project_root()).expect("world load");
        world.warp_to_zone("spirit_cave").expect("cave warp");
        world.step(0.0, 0.0, 0.05);
        assert!(
            world.area_overlap_events.iter().any(|e| e.entered && e.area_name == "spirit_cave_reverb"),
            "expected spirit_cave_reverb enter event, got {:?}",
            world.area_overlap_events
        );
    }

    #[test]
    fn w2d12b_meadow_multimesh_spawns_over_320_blades_and_adapts_to_season() {
        let mut world = World::load(&project_root()).expect("world load");
        let spring = world.collect_meadow_multimesh();
        assert!(spring.len() >= 320, "expected >= 320 farm grass blades, got {}", spring.len());
        world.clock.season = Season::Autumn;
        let autumn = world.collect_meadow_multimesh();
        assert_eq!(autumn.len(), spring.len());
        assert_ne!(spring[0].color, autumn[0].color);
    }

    #[test]
    fn w2d12b_eave_and_canopy_occlusion_triggers_canvas_group_fade() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!((world.player_behind_eave_fade() - 1.0).abs() < 1e-4);
        // Walk behind farmhouse eave (center x=9.8, foot_y=8.9, h=6.5)
        world.player_x = 9.8;
        world.player_foot_y = 7.4;
        assert!((world.player_behind_eave_fade() - 0.52).abs() < 1e-4);
    }

    #[test]
    fn w2d12b_creek_refraction_rects_match_farm_water_regions() {
        let world = World::load(&project_root()).expect("world load");
        let rects = world.collect_creek_refraction_rects();
        let regions = world.collect_water_reflection_regions();
        assert!(!rects.is_empty());
        assert_eq!(rects.len(), regions.len());
        assert!(rects.iter().all(|r| r[2] > 0.2 && r[3] > 0.2));
    }

    #[test]
    fn w2d12b_dusk_directional_light_enables_parallel_shadows_outdoors() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.collect_directional_lights().is_empty());
        world.toggle_dusk();
        let dls = world.collect_directional_lights();
        assert_eq!(dls.len(), 1);
        assert!(dls[0].shadow_enabled && dls[0].intensity > 0.5);
        world.warp_to_zone("cottage").expect("cottage warp");
        assert!(world.collect_directional_lights().is_empty());
    }

    #[test]
    fn w2d13b_duckling_curve2d_loops_smoothly_around_courtyard() {
        let mut world = World::load(&project_root()).expect("world load");
        let len = world.duckling_curve.baked_length();
        assert!(len > 5.0 && len < 14.0, "unexpected duckling loop len: {len}");
        let p0 = world.duckling_pos;
        world.step(0.0, 0.0, 0.8);
        let p1 = world.duckling_pos;
        assert!((p1[0] - p0[0]).hypot(p1[1] - p0[1]) > 0.25);
    }

    #[test]
    fn w2d13b_lantern_jiggle_chains_react_to_wind() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(!world.lantern_jiggles.is_empty());
        let tip0 = world.lantern_jiggles[0].nodes.last().unwrap().pos;
        for _ in 0..20 {
            world.lantern_jiggles[0].step(0.02, [9.0, 0.0]);
        }
        let tip1 = world.lantern_jiggles[0].nodes.last().unwrap().pos;
        assert!(tip1[0] > tip0[0] + 0.08, "expected lantern tassel sway: {tip0:?} -> {tip1:?}");
    }

    #[test]
    fn w2d13b_frustum_culling_filters_offscreen_jiggles_and_grass() {
        let world = World::load(&project_root()).expect("world load");
        let full_blades = world.collect_meadow_multimesh().len();
        let cam_window = world.collect_culled_meadow_multimesh([0.0, 0.0, 12.0, 10.0]).len();
        assert!(cam_window > 0 && cam_window < full_blades);
        let far_jiggles = world.collect_visible_lantern_jiggles([90.0, 90.0, 10.0, 10.0]);
        assert!(far_jiggles.is_empty());
    }

    #[test]
    fn w2d13b_scene_tree_enabler_tracks_camera_visibility() {
        let mut world = World::load(&project_root()).expect("world load");
        let id = world
            .scene_tree
            .spawn(
                "duckling_enabler",
                None,
                Transform2D::from_pos(16.5, 11.2),
                NodeKind2D::VisibleOnScreenEnabler2D {
                    half_extents: [1.0, 1.0],
                    on_screen: false,
                    pause_when_offscreen: true,
                },
            )
            .unwrap();
        let (ent, _) = world
            .scene_tree
            .update_visibility_notifiers([10.0, 6.0, 14.0, 10.0], &mut world.signal_bus);
        assert_eq!(ent, 1);
        assert!(!world.scene_tree.is_node_paused_by_enabler(id));
    }

    #[test]
    fn w2d14b_town_plaza_holed_navmesh_routes_around_well_hole() {
        let world = World::load(&project_root()).expect("world load");
        let nav = world.town_plaza_nav_region();
        // Well interior center must NOT be walkable
        assert!(nav.contains_point([7.1, 6.3]).is_none());
        let path = nav.find_path([4.5, 6.3], [11.5, 6.3]);
        assert!(path.len() >= 3);
        for pt in &path {
            assert!(nav.contains_point(*pt).is_some(), "path entered well hole: {pt:?}");
        }
    }

    #[test]
    fn w2d14b_nav_map_bridges_town_and_riverside_via_navigation_link() {
        let world = World::load(&project_root()).expect("world load");
        let nmap = world.world_nav_map();
        // Mask = 1 (town only) cannot cross to east bank (layer 2)
        let local_only = nmap.find_path([14.0, 4.5], [24.0, 10.5], 1);
        assert_eq!(local_only.len(), 2, "mask 1 should not cross layer-2 bank directly");
        // Mask = 3 (town + east bank + bridge link) bends through bridge `[17.6..21.4, 6.2]`
        let full_path = nmap.find_path([14.0, 4.5], [24.0, 10.5], 3);
        assert!(full_path.len() >= 3, "expected bridged waypoints, got {full_path:?}");
        assert!(full_path.iter().any(|p| (p[0] - 17.6).abs() < 0.25 && (p[1] - 6.2).abs() < 0.25));
        assert!(full_path.iter().any(|p| (p[0] - 21.4).abs() < 0.25 && (p[1] - 6.2).abs() < 0.25));
    }

    #[test]
    fn w2d14b_orca_villagers_avoid_well_obstacle_without_overlap() {
        let mut world = World::load(&project_root()).expect("world load");
        world.current_map = "qingxi_town".into();
        if world.town_npcs.len() >= 2 {
            world.town_npcs[0].pos = [5.2, 6.3];
            world.town_npcs[0].current_path = vec![[10, 6]];
            world.town_npcs[1].pos = [9.2, 6.3];
            world.town_npcs[1].current_path = vec![[4, 6]];
            for _ in 0..80 {
                world.step_npc_crowd_avoidance(0.03, true);
            }
            for npc in &world.town_npcs {
                let d_well = (npc.pos[0] - 7.1).hypot(npc.pos[1] - 6.3);
                assert!(d_well >= 0.9 + 0.40 - 0.05, "villager clipped into well obstacle: {d_well}");
            }
        }
    }

    #[test]
    fn w2d14b_audio_bus_graph_dsp_and_continuous_creek_stream_track_player() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = 16.5;
        world.player_foot_y = 11.2;
        world.step(0.0, 0.0, 0.05);
        assert_eq!(world.zone_bus_effect(), BusEffectPreset::UnderwaterLowpass);
        let gain_far = world.creek_stream.current_volume;
        world.player_x = 22.8;
        world.player_foot_y = 13.0;
        world.step(0.0, 0.0, 0.05);
        let gain_near = world.creek_stream.current_volume;
        assert!(gain_near > gain_far, "continuous SpatialStreamHandle should raise volume near creek: {gain_far} -> {gain_near}");

        let rev_rms = measure_reverb_tail_rms(44100);
        let lpf_db = -measure_lpf_attenuation_db(44100, 650.0, 5500.0);
        assert!(rev_rms > 0.015 && lpf_db > 15.0);
        let mut l = vec![0.9f32; 512];
        let mut r = vec![0.9f32; 512];
        world.audio_dsp.process_bus_block(AudioBus::Ambience, &mut l, &mut r);
        assert!(l.iter().all(|s| s.abs() <= 0.99));
    }

    fn build_agepck01_bytes(files: &[(&str, &[u8])]) -> Vec<u8> {
        let mut header = Vec::from(*b"AGEPCK01");
        header.extend_from_slice(&(files.len() as u32).to_le_bytes());
        let mut index_size = header.len();
        for (p, _) in files {
            index_size += 2 + p.len() + 8 + 8;
        }
        let mut payload = Vec::new();
        let mut cursor = index_size as u64;
        for (p, bytes) in files {
            let sz = bytes.len() as u64;
            header.extend_from_slice(&(p.len() as u16).to_le_bytes());
            header.extend_from_slice(p.as_bytes());
            header.extend_from_slice(&cursor.to_le_bytes());
            header.extend_from_slice(&sz.to_le_bytes());
            payload.extend_from_slice(bytes);
            cursor += sz;
        }
        header.extend_from_slice(&payload);
        header
    }

    #[test]
    fn w2d15_dir_vfs_reads_windrest_assets() {
        let world = World::load(&project_root()).expect("world load");
        let dir_src = DirAssetSource::new(&world.project_root);
        assert_eq!(dir_src.source_kind(), "dir");
        let manifest_vfs = world
            .load_asset_bytes_via_vfs("assets/atlas.manifest.json")
            .expect("vfs read manifest");
        let map_vfs = world
            .load_asset_bytes_via_vfs("assets\\village_map.json")
            .expect("vfs read map");
        let manifest_disk = fs::read(world.project_root.join("assets/atlas.manifest.json")).unwrap();
        assert_eq!(manifest_vfs, manifest_disk);
        assert!(!map_vfs.is_empty());
        assert!(dir_src.read_bytes("../escape.txt").is_err());
    }

    #[test]
    fn w2d15_pck_vfs_roundtrip_loads_windrest_manifest_zero_unpack() {
        let root = project_root();
        let manifest_bytes = fs::read(root.join("assets/atlas.manifest.json")).unwrap();
        let map_bytes = fs::read(root.join("assets/village_map.json")).unwrap();
        let tileset_bytes = fs::read(root.join("assets/terrain.tileset.json")).unwrap();
        let raw_pck = build_agepck01_bytes(&[
            ("assets/atlas.manifest.json", &manifest_bytes),
            ("assets/village_map.json", &map_bytes),
            ("assets/terrain.tileset.json", &tileset_bytes),
        ]);
        let pck = PckAssetSource::from_bytes(&raw_pck).expect("mount pck");
        assert_eq!(pck.source_kind(), "pck");
        assert_eq!(pck.read_bytes("assets/atlas.manifest.json").unwrap(), manifest_bytes);
        let ts = TileSetV2::load_from_source(&pck, "assets/terrain.tileset.json")
            .expect("load tileset from pck");
        assert!(!ts.tiles().is_empty());
    }

    #[test]
    fn w2d15_tileset_v2_baked_polygons_and_alternatives() {
        let ts_bytes = br#"{
            "schema": "age.tileset/2",
            "tile_px": 32,
            "atlases": [
                {"id": "stone", "path": "assets/terrain_autotile.png", "width": 1536, "height": 2048}
            ],
            "tiles": [
                {
                    "id": 1,
                    "name": "plaza_stone",
                    "atlas": "stone",
                    "rect": [0, 0, 64, 64],
                    "nav_polygons": [[[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0]]],
                    "alternatives": [
                        {"id": 1, "flip_h": true, "modulate": [0.9, 0.85, 0.7, 1.0]}
                    ]
                },
                {
                    "id": 2,
                    "name": "well_curb",
                    "atlas": "stone",
                    "rect": [64, 0, 64, 64],
                    "solid": true,
                    "physics_polygons": [[[0.1, 0.1], [0.9, 0.1], [0.9, 0.9], [0.1, 0.9]]],
                    "occluder_polygons": [[[0.15, 0.15], [0.85, 0.15], [0.85, 0.85], [0.15, 0.85]]]
                }
            ]
        }"#;
        let ts = TileSetV2::from_json_bytes(ts_bytes).expect("parse tileset");
        let alt = ts.tile(1).unwrap().alternative(1).expect("alternative 1");
        assert!(alt.flip_h);

        let map_bytes = br#"{
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [{
                "name": "ground",
                "pass": "ground",
                "cells": [
                    {"x": 2, "y": 3, "tile_id": 1, "alternative_id": 0},
                    {"x": 3, "y": 3, "tile_id": 1, "alternative_id": 1},
                    {"x": 4, "y": 3, "tile_id": 2}
                ]
            }]
        }"#;
        let map = TileMapV2::from_json_bytes(map_bytes, ts).expect("parse tilemap");
        assert_eq!(map.bake_physics_polygons().len(), 1);
        assert_eq!(map.bake_nav_polygons().len(), 2);
        assert_eq!(map.bake_occluder_polygons().len(), 1);
    }

    #[test]
    fn w2d15_scenes_collection_places_prefab_instances() {
        let ts_bytes = br#"{
            "schema": "age.tileset/2",
            "atlases": [
                {"id": "props", "path": "assets/props.png", "width": 256, "height": 256}
            ],
            "tiles": [
                {"id": 1, "name": "floor", "atlas": "props", "rect": [0, 0, 32, 32]}
            ],
            "scene_collection": [
                {"id": 100, "name": "lantern", "scene_path": "prefabs/lantern.prefab.json", "offset": [0.5, 0.25]}
            ]
        }"#;
        let ts = TileSetV2::from_json_bytes(ts_bytes).expect("parse tileset");
        let map_bytes = br#"{
            "schema": "age.tilemap/2",
            "projection": {"layout": "square", "tile_w": 1.0, "tile_h": 1.0},
            "tileset": "tileset.json",
            "layers": [{
                "name": "props",
                "pass": "overlay",
                "cells": [
                    {"x": 5, "y": 4, "tile_id": 100},
                    {"x": 8, "y": 6, "tile_id": 100}
                ]
            }]
        }"#;
        let map = TileMapV2::from_json_bytes(map_bytes, ts).expect("parse tilemap");
        let instances = map.collect_scene_instances();
        assert_eq!(instances.len(), 2);
        assert_eq!(instances[0].0, "prefabs/lantern.prefab.json");
        assert!((instances[0].1[0] - 6.0).abs() < 1e-4 && (instances[0].1[1] - 4.75).abs() < 1e-4);
        assert!((instances[1].1[0] - 9.0).abs() < 1e-4 && (instances[1].1[1] - 6.75).abs() < 1e-4);
    }

    #[test]
    fn w2d18_fishing_minigame_catches_fish_advances_quest_and_emits_audio() {
        let mut world = World::load(&project_root()).expect("world load");
        let _ = world.drain_audio_events();
        world.start_fishing().expect("cast");
        assert_eq!(world.active_screen, MenuScreenKind::Fishing);
        assert!(world.drain_audio_events().contains(&AudioEvent::FishCast));

        let mut caught = false;
        for _ in 0..120 {
            let hold = world.fishing.phase == FishingPhase::BiteAlert
                || world.fishing.bar_pos + world.fishing.bar_height * 0.5 < world.fishing.fish_pos;
            if world.step_fishing(0.05, hold) == FishingPhase::Caught {
                caught = true;
                break;
            }
        }
        assert!(caught, "expected fishing mini-game to reach Caught");
        assert_eq!(world.fish_caught, 1);
        assert!(world.backpack.count_of("river_carp") >= 1);
        assert!(world.quests.entries.iter().find(|q| q.id == "catch_fish").unwrap().is_complete());
        assert!(world.drain_audio_events().contains(&AudioEvent::FishCatch));
    }

    #[test]
    fn w2d18_npc_gifting_loved_item_raises_elder_hearts_and_resets_after_sleep() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.elder_agent.pos[0];
        world.player_foot_y = world.elder_agent.pos[1] + 1.0;
        world.backpack.add_item("rice_cake", 1, ItemQuality::Normal, &world.item_registry);

        let r1 = world.gift_nearest_npc(Some("rice_cake")).expect("gift elder");
        assert_eq!(r1.npc_id, "elder");
        assert_eq!(r1.hearts, 1);
        assert_eq!(world.friendships.hearts_of("elder"), 1);
        assert_eq!(world.elder_agent.friendship, 100);
        assert!(world.quests.entries.iter().find(|q| q.id == "befriend_elder").unwrap().is_complete());

        world.backpack.add_item("jade_radish", 2, ItemQuality::Normal, &world.item_registry);
        let r_dup = world.gift_nearest_npc(Some("jade_radish")).expect("second gift same day");
        assert!(r_dup.already_gifted_today);
        assert_eq!(r_dup.delta_points, 0);

        let _ = world.sleep_overnight();
        let r_next_day = world.gift_nearest_npc(Some("jade_radish")).expect("gift after sleep");
        assert!(!r_next_day.already_gifted_today);
        assert!(r_next_day.delta_points > 0);
    }

    #[test]
    fn w2d18_save_slots_one_to_three_atomic_save_list_and_load_roundtrip() {
        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let mut world = World::load(&project_root()).expect("world load");
        world.save_dir = std::env::temp_dir().join(format!("windrest_slots_{stamp}"));

        world.gold = 999;
        world.clock.day = 4;
        world.elder_agent.friendship = 220;
        if let Some(n) = world.friendships.npcs.get_mut("elder") {
            n.points = 220;
        }
        world.save_to_slot(2).expect("save slot 2");
        assert!(!world.save_slots[0].exists);
        assert!(world.save_slots[1].exists);
        assert_eq!(world.save_slots[1].gold, 999);

        world.gold = 10;
        world.clock.day = 1;
        world.load_from_slot(2).expect("load slot 2");
        assert_eq!(world.gold, 999);
        assert_eq!(world.clock.day, 4);
        assert_eq!(world.friendships.hearts_of("elder"), 2);
        let _ = fs::remove_dir_all(&world.save_dir);
    }

    #[test]
    fn w2d18_title_and_modal_menu_focus_navigation_and_confirm() {
        let mut world = World::load(&project_root()).expect("world load");
        world.open_screen(MenuScreenKind::Title);
        assert_eq!(world.active_screen, MenuScreenKind::Title);
        world.menu_move(0, 2);
        assert_eq!(world.menu_focus.selected, 2);
        let msg = world.menu_confirm().expect("toggle locale");
        assert!(msg.contains("Locale -> en"));
        world.menu_move(0, -2);
        assert_eq!(world.menu_focus.selected, 0);
        let _ = world.menu_confirm().expect("enter game");
        assert_eq!(world.active_screen, MenuScreenKind::InGame);
    }

    #[test]
    fn w2d18_shop_crafting_and_quest_log_claim_reward_via_menu_confirm() {
        let mut world = World::load(&project_root()).expect("world load");
        let start_gold = world.gold;
        world.open_screen(MenuScreenKind::Shop);
        let _ = world.menu_confirm().expect("buy focused item");
        assert!(world.gold < start_gold);

        world.backpack.add_item("fresh_rice", 2, ItemQuality::Normal, &world.item_registry);
        let cakes_before = world.backpack.count_of("rice_cake");
        world.open_screen(MenuScreenKind::Crafting);
        let _ = world.menu_confirm().expect("craft focused recipe");
        assert_eq!(world.backpack.count_of("rice_cake"), cakes_before + 1);

        assert!(world.quests.advance("catch_fish", 1));
        world.open_screen(MenuScreenKind::QuestLog);
        world.menu_move(0, 1);
        let gold_before_claim = world.gold;
        let _ = world.menu_confirm().expect("claim catch_fish");
        assert_eq!(world.gold, gold_before_claim + 150);
    }

    #[test]
    fn w2d18_autovm_and_world_load_from_pck_vfs_zero_loose_files() {
        let root = project_root();
        let mut files: Vec<(String, Vec<u8>)> = Vec::new();
        for rel in [
            "src/village.at",
            "src/crops.at",
            "src/farmer.at",
            "src/ranch.at",
            "src/main.at",
            "assets/atlas.manifest.json",
            "assets/village_map.json",
            "assets/world_maps.json",
            "assets/terrain.tileset.json",
            "assets/structures.png",
            "assets/props.png",
            "assets/village_duckling.sprite.json",
            "assets/input_map.json",
        ] {
            files.push((rel.into(), fs::read(root.join(rel)).unwrap()));
        }
        let borrowed: Vec<(&str, &[u8])> = files.iter().map(|(k, v)| (k.as_str(), v.as_slice())).collect();
        let raw_pck = build_agepck01_bytes(&borrowed);

        let stamp = SystemTime::now().duration_since(UNIX_EPOCH).unwrap().as_nanos();
        let iso_dir = std::env::temp_dir().join(format!("windrest_iso_pck_{stamp}"));
        fs::create_dir_all(&iso_dir).unwrap();
        let pck_path = iso_dir.join("WindRestHaven.pck");
        fs::write(&pck_path, raw_pck).unwrap();

        let world = World::load_from_pck(&pck_path, &iso_dir).expect("load_from_pck");
        assert_eq!(world.vfs_source_kind, "pck");
        assert_eq!(world.vfs_entry_count, 13);
        let _ = fs::remove_dir_all(&iso_dir);
    }

    #[test]
    fn w2d18_is_near_water_detects_creek_and_rejects_dry_courtyard() {
        let mut world = World::load(&project_root()).expect("world load");
        world.player_x = world.map.spawn.x;
        world.player_foot_y = world.map.spawn.y;
        assert!(!world.is_near_water());
        world.player_x = 24.0;
        world.player_foot_y = 12.6;
        assert!(world.is_near_water());
    }

    #[test]
    fn w2d18_seasonal_fishing_species_varies_across_seasons() {
        let mut world = World::load(&project_root()).expect("world load");
        world.clock.season = Season::Autumn;
        world.start_fishing().unwrap();
        assert_eq!(world.fishing.fish_id, "golden_koi");
        world.clock.season = Season::Winter;
        world.start_fishing().unwrap();
        assert_eq!(world.fishing.fish_id, "brook_trout");
    }

    #[test]
    fn w2d19_ui_trees_center_and_fit_across_1280x720_and_800x480() {
        let mut world = World::load(&project_root()).expect("world load");
        for (screen, panel_id, focus_idx, expected_focus) in [
            (MenuScreenKind::Title, "title_panel", 1usize, "title_btn_1"),
            (MenuScreenKind::SaveSlots, "slots_panel", 2usize, "slot_btn_2"),
            (MenuScreenKind::QuestLog, "modal_panel", 1usize, "modal_row_1"),
        ] {
            world.active_screen = screen;
            world.menu_focus.selected = focus_idx;
            let tree = match screen {
                MenuScreenKind::Title => crate::ui_render::build_title_ui_tree(&world),
                MenuScreenKind::SaveSlots => crate::ui_render::build_save_slots_ui_tree(&world),
                _ => crate::ui_render::build_modal_list_ui_tree(&world),
            };
            assert_eq!(tree.focused_id.as_deref(), Some(expected_focus));

            for vp in [[1280.0f32, 720.0], [800.0, 480.0]] {
                let layout = tree.compute_layout(vp);
                let panel = layout
                    .rects
                    .get(panel_id)
                    .unwrap_or_else(|| panic!("missing panel {panel_id} at {vp:?}"));
                let cx = panel.x + panel.w * 0.5;
                let cy = panel.y + panel.h * 0.5;
                assert!(
                    (cx - vp[0] * 0.5).abs() <= 2.0 && (cy - vp[1] * 0.5).abs() <= 2.0,
                    "panel {panel_id} not centered at {vp:?}: {panel:?}"
                );
                for (id, rect) in &layout.rects {
                    assert!(
                        rect.w > 0.0
                            && rect.h > 0.0
                            && rect.x >= -0.5
                            && rect.y >= -0.5
                            && rect.x + rect.w <= vp[0] + 0.5
                            && rect.y + rect.h <= vp[1] + 0.5,
                        "node {id} escaped viewport {vp:?}: {rect:?}"
                    );
                }
                let (polys, texts) = tree.build_draw_list(&layout);
                assert!(!polys.is_empty() && !texts.is_empty());
            }
        }
    }

    #[test]
    fn w2d24_seven_zones_ranch_vm_livestock_artisan_cooking_and_festival() {
        let mut world = World::load(&project_root()).expect("world load");
        assert_eq!(world.zones.len(), 7);
        for z in [
            "farm",
            "cottage",
            "qingxi_town",
            "shop_interior",
            "spirit_cave",
            "bamboo_pasture",
            "moon_festival",
        ] {
            assert!(world.zones.contains_key(z), "missing zone {z}");
        }
        assert!(world.manifest.sprites.contains_key("animal_cow_0"));
        assert!(world.manifest.sprites.contains_key("festival_arch"));

        // Verify 5th AutoLang module (`src/ranch.at`) live VM rules
        assert_eq!(world.vm.livestock_quality_tier(700, 240), 3);
        assert_eq!(world.vm.artisan_bonus_price(200, 2), 300);
        assert_eq!(world.vm.fair_rank_code(96), 1);

        // Bamboo pasture livestock -> sleep -> collect -> artisan cheese press -> cooking + buff
        world.warp_to_zone("bamboo_pasture").unwrap();
        assert_eq!(world.feed_and_pet_all_animals(), 3);
        let _ = world.sleep_overnight();
        assert_eq!(world.collect_all_animal_produce().unwrap(), 3);
        assert!(world.backpack.count_of("fresh_milk") >= 1);
        assert!(world.run_artisan_cycle("cheese_press", 3.5).unwrap());
        assert!(world.backpack.count_of("artisan_cheese") >= 1);

        world.backpack.add_item("fresh_rice", 1, ItemQuality::Normal, &world.item_registry);
        let cooked = world.cook_and_eat("osmanthus_cake").unwrap();
        assert!(cooked.contains("osmanthus_cake"));
        assert!(world.buffs.speed_multiplier() > 1.2);

        // Moon festival 9-slot grange fair
        world.warp_to_zone("moon_festival").unwrap();
        let res = world.auto_populate_and_judge_fair().unwrap();
        assert_eq!(res.rank, agp::gameplay2d::FairRank::First);
        assert!(res.total_score >= 90);
    }

    #[test]
    fn w2d24_p1_chunk_streamer_layered_bgm_and_new_ui_trees() {
        let mut world = World::load(&project_root()).expect("world load");
        assert!(world.active_streamed_chunks >= 4);

        world.warp_to_zone("moon_festival").unwrap();
        for _ in 0..16 {
            world.update_layered_bgm_targets(0.1);
        }
        let weights = world.bgm_layer_weights();
        assert!(weights["festival"] > 0.95);
        assert!(weights["explore"] < 0.25);

        for screen in [
            MenuScreenKind::Cooking,
            MenuScreenKind::FestivalFair,
            MenuScreenKind::WorldMap,
            MenuScreenKind::PastureBoard,
        ] {
            world.open_screen(screen);
            let tree = crate::ui_render::build_modal_list_ui_tree(&world);
            let layout = tree.compute_layout([1280.0, 720.0]);
            let (polys, texts) = tree.build_draw_list(&layout);
            assert!(!polys.is_empty() && !texts.is_empty());
        }
    }
