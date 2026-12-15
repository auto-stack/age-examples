//! 《风栖桃源》 (Windrest Haven) — AGE + ACE AutoVM native launcher (`--window`, `--pck`, `--capture-dir`).

mod auto_vm;
mod render;
mod ui_render;
mod world;

use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use agp::assets::{AssetSource, DirAssetSource, PckAssetSource};
use agp::audio::{AudioBus, AudioEngine, AudioListener2d, AudioStreamPlayer2d};
use agp::gameplay2d::Season;
use agp::input2d::{default_gamepad_backend, GamepadBackend};
use agp::renderer::capture::capture_png;
use agp::renderer::{GpuDevice, OffscreenTarget, WindowTarget};
use serde::{Deserialize, Serialize};
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, MouseButton, MouseScrollDelta, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::keyboard::{Key, NamedKey, PhysicalKey};
use winit::window::{Window, WindowId};

use render::{SceneRenderer, VIEW_H_TILES, VIEW_W_TILES};
use world::{AudioEvent, Facing, FishingPhase, MenuScreenKind, World, ACTION_NONE};

#[derive(Debug, Deserialize)]
struct CaptureShot {
    name: String,
    x: f32,
    foot_y: f32,
    facing: Option<String>,
    #[serde(default)]
    dusk: bool,
    #[serde(default)]
    interact: bool,
    #[serde(default = "default_dt")]
    dt: f32,
    #[serde(default)]
    ix: f32,
    #[serde(default)]
    iy: f32,
    #[serde(default)]
    steps: usize,
    #[serde(default)]
    post_interact_dt: f32,
    #[serde(default)]
    post_interact_steps: usize,
    #[serde(default)]
    zone: Option<String>,
    #[serde(default)]
    backpack_open: bool,
    #[serde(default)]
    hotbar: Option<usize>,
    #[serde(default)]
    locale: Option<String>,
    #[serde(default)]
    screen: Option<String>,
    #[serde(default)]
    menu_move: Option<[i32; 2]>,
    #[serde(default)]
    menu_confirm: bool,
    #[serde(default)]
    save_slot: Option<usize>,
    #[serde(default)]
    load_slot: Option<usize>,
    #[serde(default)]
    start_fishing: bool,
    #[serde(default)]
    fish_steps: usize,
    #[serde(default)]
    fish_hold_reel: bool,
    #[serde(default)]
    fish_auto_reel: bool,
    #[serde(default)]
    gift_item: Option<String>,
    #[serde(default)]
    season: Option<String>,
    #[serde(default)]
    viewport: Option<[u32; 2]>,
    #[serde(default)]
    feed_pet_animals: bool,
    #[serde(default)]
    sleep_night: bool,
    #[serde(default)]
    collect_animals: bool,
    #[serde(default)]
    artisan_demo: bool,
    #[serde(default)]
    cook_recipe: Option<String>,
    #[serde(default)]
    judge_fair: bool,
    #[serde(default)]
    bgm_step_sec: f32,
}

#[derive(Debug, Serialize)]
struct RunReport {
    vfs_source_kind: String,
    vfs_entry_count: usize,
    gold: u64,
    season: String,
    fish_caught: u32,
    elder_hearts: u8,
    quests_completed: usize,
    save_slots_populated: usize,
    shots_written: usize,
    world_zones: usize,
    batch_items_submitted: usize,
    batch_draw_calls: usize,
    batch_savings_ratio: f32,
    active_streamed_chunks: usize,
    bgm_layers: std::collections::BTreeMap<String, f32>,
    animals_petted: u32,
    animal_produce_collected: u32,
    artisan_collected: u32,
    dishes_cooked: u32,
    active_buffs: usize,
    fair_score: u32,
    fair_rank: String,
    stretch_letterboxed: bool,
}

fn default_dt() -> f32 {
    0.25
}

fn parse_facing(s: Option<&str>) -> Facing {
    match s {
        Some("north") => Facing::North,
        Some("east") => Facing::East,
        Some("west") => Facing::West,
        _ => Facing::South,
    }
}

fn parse_screen(s: &str) -> MenuScreenKind {
    match s {
        "title" => MenuScreenKind::Title,
        "save_slots" => MenuScreenKind::SaveSlots,
        "backpack" => MenuScreenKind::Backpack,
        "shop" => MenuScreenKind::Shop,
        "crafting" => MenuScreenKind::Crafting,
        "quest_log" => MenuScreenKind::QuestLog,
        "fishing" => MenuScreenKind::Fishing,
        "cooking" => MenuScreenKind::Cooking,
        "festival_fair" => MenuScreenKind::FestivalFair,
        "world_map" => MenuScreenKind::WorldMap,
        "pasture_board" => MenuScreenKind::PastureBoard,
        _ => MenuScreenKind::InGame,
    }
}

fn discover_project_root() -> PathBuf {
    if let Ok(exe) = env::current_exe() {
        if let Some(dir) = exe.parent() {
            if dir.join("assets").join("village_map.json").is_file()
                && dir.join("src").join("main.at").is_file()
            {
                return dir.to_path_buf();
            }
        }
    }
    if let Ok(cwd) = env::current_dir() {
        if cwd.join("assets").join("village_map.json").is_file()
            && cwd.join("src").join("main.at").is_file()
        {
            return cwd;
        }
        let sub = cwd.join("games").join("windrest-haven");
        if sub.join("assets").join("village_map.json").is_file() {
            return sub;
        }
    }
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .unwrap()
        .to_path_buf()
}

fn open_runtime_vfs(
    project: &Path,
    explicit_pck: Option<&Path>,
) -> Result<(Box<dyn AssetSource>, &'static str, usize, PathBuf), String> {
    if let Some(pck_path) = explicit_pck {
        let pck = PckAssetSource::from_file(pck_path)?;
        let n = pck.entry_count();
        let save_root = env::current_dir().unwrap_or_else(|_| {
            pck_path
                .parent()
                .map(Path::to_path_buf)
                .unwrap_or_else(|| PathBuf::from("."))
        });
        return Ok((Box::new(pck), "pck", n, save_root));
    }

    if project.join("assets").join("village_map.json").is_file()
        && project.join("src").join("main.at").is_file()
    {
        let dir = DirAssetSource::new(project);
        let n = dir.entry_count();
        return Ok((Box::new(dir), "dir", n, project.to_path_buf()));
    }

    let sibling_pck = env::current_exe()
        .ok()
        .and_then(|e| e.parent().map(|d| d.join("WindRestHaven.pck")))
        .filter(|p| p.is_file())
        .or_else(|| {
            env::current_dir()
                .ok()
                .map(|c| c.join("WindRestHaven.pck"))
                .filter(|p| p.is_file())
        });
    if let Some(pck_path) = sibling_pck {
        let pck = PckAssetSource::from_file(&pck_path)?;
        let n = pck.entry_count();
        let save_root = pck_path
            .parent()
            .map(Path::to_path_buf)
            .unwrap_or_else(|| PathBuf::from("."));
        return Ok((Box::new(pck), "pck", n, save_root));
    }

    let dir = DirAssetSource::new(project);
    let n = dir.entry_count();
    Ok((Box::new(dir), "dir", n, project.to_path_buf()))
}

fn build_report(world: &World, renderer: &SceneRenderer, shots_written: usize) -> RunReport {
    let bstats = renderer.last_batch_stats();
    let stretch = renderer.last_stretch();
    let (fair_score, fair_rank) = match &world.festivals.last_judgment {
        Some(j) => (j.total_score, format!("{:?}", j.rank)),
        None => (0, "None".into()),
    };
    RunReport {
        vfs_source_kind: world.vfs_source_kind.clone(),
        vfs_entry_count: world.vfs_entry_count,
        gold: world.gold,
        season: format!("{:?}", world.clock.season),
        fish_caught: world.fish_caught,
        elder_hearts: world.friendships.hearts_of("elder"),
        quests_completed: world.quests.completed_count(),
        save_slots_populated: world.save_slots.iter().filter(|s| s.exists).count(),
        shots_written,
        world_zones: world.zones.len(),
        batch_items_submitted: bstats.submitted_items,
        batch_draw_calls: bstats.draw_calls,
        batch_savings_ratio: bstats.batch_savings_ratio,
        active_streamed_chunks: world.active_streamed_chunks,
        bgm_layers: world.bgm_layer_weights(),
        animals_petted: world.animals_petted,
        animal_produce_collected: world.animal_produce_collected,
        artisan_collected: world.artisan_collected,
        dishes_cooked: world.dishes_cooked,
        active_buffs: world.buffs.active_buffs().len(),
        fair_score,
        fair_rank,
        stretch_letterboxed: stretch.letterboxed,
    }
}

fn run_capture(
    project: &Path,
    pck: Option<&Path>,
    out_dir: &Path,
    script_path: Option<&Path>,
    report_path: Option<&Path>,
) -> Result<(), String> {
    fs::create_dir_all(out_dir).map_err(|e| format!("create out_dir: {e}"))?;
    let (vfs, kind, count, save_root) = open_runtime_vfs(project, pck)?;
    let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let mut world = World::load_from_source(&*vfs, kind, count, &save_root)?;
    let renderer = SceneRenderer::new_from_source(&gpu, OffscreenTarget::FORMAT, &*vfs, &world)?;

    let shots: Vec<CaptureShot> = if let Some(sp) = script_path {
        let raw = fs::read_to_string(sp).map_err(|e| format!("read script: {e}"))?;
        serde_json::from_str(&raw).map_err(|e| format!("parse script: {e}"))?
    } else {
        vec![CaptureShot {
            name: "windrest_homestead.png".into(),
            x: world.map.spawn.x,
            foot_y: world.map.spawn.y,
            facing: Some("south".into()),
            dusk: false,
            interact: false,
            dt: 0.25,
            ix: 0.0,
            iy: 0.0,
            steps: 0,
            post_interact_dt: 0.0,
            post_interact_steps: 0,
            zone: None,
            backpack_open: false,
            hotbar: None,
            locale: None,
            screen: None,
            menu_move: None,
            menu_confirm: false,
            save_slot: None,
            load_slot: None,
            start_fishing: false,
            fish_steps: 0,
            fish_hold_reel: false,
            fish_auto_reel: false,
            gift_item: None,
            season: None,
            viewport: None,
            feed_pet_animals: false,
            sleep_night: false,
            collect_animals: false,
            artisan_demo: false,
            cook_recipe: None,
            judge_fair: false,
            bgm_step_sec: 0.0,
        }]
    };

    let mut written = 0usize;
    for shot in shots {
        if let Some(z) = shot.zone.as_deref() {
            let _ = world.warp_to_zone(z);
            world.anim_player.stop();
            if let Some(n) = world.scene_tree.get_mut(world.fade_node) {
                n.modulate[3] = 0.0;
            }
        }
        if let Some(s) = shot.season.as_deref() {
            world.clock.season = match s {
                "summer" => Season::Summer,
                "autumn" => Season::Autumn,
                "winter" => Season::Winter,
                _ => Season::Spring,
            };
        }
        if let Some(hb) = shot.hotbar {
            world.select_hotbar(hb);
        }
        if let Some(loc) = shot.locale.as_deref() {
            let _ = world.i18n.set_locale(loc);
        }
        if let Some(slot) = shot.save_slot {
            world.save_to_slot(slot)?;
        }
        if let Some(slot) = shot.load_slot {
            world.load_from_slot(slot)?;
        }
        if let Some(sc) = shot.screen.as_deref() {
            world.open_screen(parse_screen(sc));
        } else if world.backpack_open != shot.backpack_open {
            world.toggle_backpack();
        }
        if let Some([dx, dy]) = shot.menu_move {
            world.menu_move(dx, dy);
        }
        if shot.menu_confirm {
            let _ = world.menu_confirm();
        }
        world.player_x = shot.x;
        world.player_foot_y = shot.foot_y;
        world.facing = parse_facing(shot.facing.as_deref());
        world.is_dusk = shot.dusk;
        world.walk_timer = 0.0;
        world.is_moving = false;
        world.active_action = ACTION_NONE;
        world.action_timer = 0.0;
        world.talk_line = 0;
        world.fx_particles.clear();
        let _ = world.drain_audio_events();
        if shot.steps > 0 {
            for _ in 0..shot.steps {
                world.step(shot.ix, shot.iy, shot.dt);
            }
        } else {
            world.step(shot.ix, shot.iy, shot.dt);
        }
        if shot.interact {
            world.interact();
        }
        if shot.start_fishing {
            let _ = world.start_fishing();
        }
        for _ in 0..shot.fish_steps {
            let hold = if shot.fish_auto_reel {
                world.fishing.phase == FishingPhase::BiteAlert
                    || world.fishing.bar_pos + world.fishing.bar_height * 0.5
                        < world.fishing.fish_pos
            } else {
                shot.fish_hold_reel
            };
            let _ = world.step_fishing(0.05, hold);
        }
        if let Some(item_id) = shot.gift_item.as_deref() {
            let _ = world.gift_nearest_npc(if item_id.is_empty() { None } else { Some(item_id) });
        }
        if shot.feed_pet_animals {
            world.feed_and_pet_all_animals();
        }
        if shot.sleep_night {
            let _ = world.sleep_overnight();
        }
        if shot.collect_animals {
            let _ = world.collect_all_animal_produce();
        }
        if shot.artisan_demo {
            let _ = world.run_artisan_cycle("cheese_press", 3.5);
            let _ = world.run_artisan_cycle("tea_roaster", 2.5);
        }
        if let Some(rec_id) = shot.cook_recipe.as_deref() {
            let _ = world.cook_and_eat(rec_id);
        }
        if shot.judge_fair {
            let _ = world.auto_populate_and_judge_fair();
        }
        if shot.bgm_step_sec > 0.0 {
            let mut rem = shot.bgm_step_sec;
            while rem > 0.0 {
                let d = rem.min(0.1);
                world.update_layered_bgm_targets(d);
                rem -= d;
            }
        }
        for _ in 0..shot.post_interact_steps {
            world.step(0.0, 0.0, shot.post_interact_dt);
        }
        world.snap_camera(VIEW_W_TILES, VIEW_H_TILES);
        let [out_w, out_h] = shot.viewport.unwrap_or([1280, 720]);
        let target = OffscreenTarget::new(&gpu, out_w.max(1), out_h.max(1))
            .map_err(|e| format!("OffscreenTarget: {e}"))?;
        renderer.render_to_view_sized(&gpu, target.view(), &world, out_w, out_h)?;
        let (png_bytes, _) = capture_png(&gpu, &target)
            .map_err(|e| format!("capture_png: {e}"))?;
        let dst = out_dir.join(&shot.name);
        fs::write(&dst, &png_bytes).map_err(|e| format!("write {}: {e}", dst.display()))?;
        written += 1;
        println!(
            "CAPTURED {} ({} bytes, sprite={})",
            dst.display(),
            png_bytes.len(),
            world.player_sprite_and_flip().0
        );
    }

    if let Some(rp) = report_path {
        if let Some(parent) = rp.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("create report dir: {e}"))?;
        }
        let rep = build_report(&world, &renderer, written);
        let json = serde_json::to_string_pretty(&rep).map_err(|e| format!("report json: {e}"))?;
        fs::write(rp, json).map_err(|e| format!("write report {}: {e}", rp.display()))?;
    }
    Ok(())
}

struct App {
    save_root: PathBuf,
    vfs: Box<dyn AssetSource>,
    world: World,
    gpu: GpuDevice,
    audio: AudioEngine,
    step_toggle: bool,
    window: Option<Arc<Window>>,
    target: Option<WindowTarget>,
    renderer: Option<SceneRenderer>,
    gamepad: Box<dyn GamepadBackend>,
    last_frame: Instant,
    shot_count: usize,
    cursor_px: [f32; 2],
    win_size: [f32; 2],
}

fn load_game_audio_from_source(vfs: &dyn AssetSource, audio: &mut AudioEngine) {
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
        "sfx_fish_cast",
        "sfx_fish_catch",
        "sfx_gift",
        "sfx_ui_move",
    ] {
        let rel = format!("assets/audio/{key}.wav");
        if let Ok(bytes) = vfs.read_bytes(&rel) {
            if let Err(err) = audio.load_bytes(key, bytes) {
                eprintln!("warning: {err}");
            }
        }
    }
    for i in 0..3 {
        let key = format!("voice_elder_{i}");
        let mp3 = format!("assets/audio/{key}.mp3");
        let wav = format!("assets/audio/{key}.wav");
        let bytes = vfs.read_bytes(&mp3).or_else(|_| vfs.read_bytes(&wav));
        if let Ok(b) = bytes {
            if let Err(err) = audio.load_bytes(&key, b) {
                eprintln!("warning: {err}");
            }
        }
    }
}

fn play_world_sfx(
    audio: &mut AudioEngine,
    world: &World,
    listener: AudioListener2d,
    ev: &AudioEvent,
    key: &str,
    vol: f64,
    rate: f64,
) {
    if let Some((pos, bus)) = world.spatial_event_origin(ev) {
        let em = AudioStreamPlayer2d {
            id: key.into(),
            sound_key: key.into(),
            position: pos,
            max_distance: 14.0,
            attenuation_exp: 1.5,
            base_volume: vol,
            bus,
        };
        let _ = audio.play_sfx_spatial(&em, listener, rate);
    } else {
        let _ = audio.play_sfx(key, vol, rate);
    }
}

impl ApplicationHandler for App {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title("风栖桃源 — Windrest Haven (AGE + ACE)")
            .with_inner_size(LogicalSize::new(1280.0, 720.0));
        let win = Arc::new(event_loop.create_window(attrs).expect("create_window"));
        let wt = WindowTarget::new(&self.gpu, win.clone(), 1280, 720)
            .expect("WindowTarget");
        let renderer = SceneRenderer::new_from_source(&self.gpu, wt.format(), &*self.vfs, &self.world)
            .expect("SceneRenderer");
        self.window = Some(win);
        self.target = Some(wt);
        self.renderer = Some(renderer);
        self.last_frame = Instant::now();
    }

    fn window_event(
        &mut self,
        event_loop: &ActiveEventLoop,
        _id: WindowId,
        event: WindowEvent,
    ) {
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::Resized(sz) => {
                self.win_size = [sz.width.max(1) as f32, sz.height.max(1) as f32];
                if let Some(wt) = self.target.as_mut() {
                    let _ = wt.handle_resize(&self.gpu, sz.width, sz.height);
                }
            }
            WindowEvent::CursorMoved { position, .. } => {
                self.cursor_px = [position.x as f32, position.y as f32];
            }
            WindowEvent::MouseInput {
                state: ElementState::Pressed,
                button: MouseButton::Left,
                ..
            } => {
                let wx = self.world.cam_x
                    + (self.cursor_px[0] / self.win_size[0].max(1.0)) * VIEW_W_TILES;
                let wy = self.world.cam_y
                    + (self.cursor_px[1] / self.win_size[1].max(1.0)) * VIEW_H_TILES;
                let bar_cx = self.world.cam_x + VIEW_W_TILES * 0.5;
                let bar_cy = self.world.cam_y + VIEW_H_TILES - 0.84;
                let slot_step = 11.8 * (81.0 / 756.0);
                if (wy - bar_cy).abs() <= 0.65 && (wx - bar_cx).abs() <= 5.9 {
                    let col = ((wx - (bar_cx - 4.5 * slot_step)) / slot_step).floor() as isize;
                    if (0..9).contains(&col) {
                        if self.world.backpack_open {
                            let idx = col as usize;
                            if let Some(prev) = self.world.held_swap_slot.take() {
                                self.world.swap_backpack_slots(prev, idx);
                            } else {
                                self.world.held_swap_slot = Some(idx);
                            }
                            self.world.backpack_cursor = idx;
                        } else {
                            self.world.select_hotbar(col as usize);
                        }
                    }
                } else if self.world.backpack_open {
                    let panel_top = self.world.cam_y + 4.75 - 4.75 * 0.5;
                    for row in 0..3usize {
                        let sy =
                            panel_top + ((64.0 + 33.0 + row as f32 * 74.0) / 304.0) * 4.75;
                        if (wy - sy).abs() <= 0.58 && (wx - bar_cx).abs() <= 5.9 {
                            let col =
                                ((wx - (bar_cx - 4.5 * slot_step)) / slot_step).floor() as isize;
                            if (0..9).contains(&col) {
                                let idx = row * 9 + col as usize;
                                self.world.backpack_cursor = idx;
                                if let Some(prev) = self.world.held_swap_slot.take() {
                                    self.world.swap_backpack_slots(prev, idx);
                                } else {
                                    self.world.held_swap_slot = Some(idx);
                                }
                            }
                        }
                    }
                } else if self.world.active_screen == MenuScreenKind::InGame {
                    self.world.interact();
                }
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let dy = match delta {
                    MouseScrollDelta::LineDelta(_x, y) => y,
                    MouseScrollDelta::PixelDelta(p) => p.y as f32,
                };
                if dy.abs() > 0.01 {
                    let dir = if dy > 0.0 { -1 } else { 1 };
                    if self.world.active_screen != MenuScreenKind::InGame {
                        self.world.menu_move(0, dir);
                    } else {
                        self.world.scroll_hotbar(dir);
                    }
                }
            }
            WindowEvent::KeyboardInput { event, .. } => {
                let down = event.state == ElementState::Pressed;
                if let PhysicalKey::Code(code) = event.physical_key {
                    let key_name = format!("{code:?}");
                    self.world.input_state.set_key(&key_name, down);
                }
                if !down || event.repeat {
                    return;
                }
                match &event.logical_key {
                    Key::Named(NamedKey::Escape) => {
                        if self.world.active_action == world::ACTION_TALK {
                            self.world.close_talk();
                        } else {
                            self.world.menu_cancel();
                        }
                    }
                    Key::Named(NamedKey::ArrowUp)
                        if !matches!(
                            self.world.active_screen,
                            MenuScreenKind::InGame | MenuScreenKind::Fishing
                        ) =>
                    {
                        self.world.menu_move(0, -1);
                    }
                    Key::Named(NamedKey::ArrowDown)
                        if !matches!(
                            self.world.active_screen,
                            MenuScreenKind::InGame | MenuScreenKind::Fishing
                        ) =>
                    {
                        self.world.menu_move(0, 1);
                    }
                    Key::Named(NamedKey::ArrowLeft)
                        if self.world.active_screen == MenuScreenKind::Backpack =>
                    {
                        self.world.menu_move(-1, 0);
                    }
                    Key::Named(NamedKey::ArrowRight)
                        if self.world.active_screen == MenuScreenKind::Backpack =>
                    {
                        self.world.menu_move(1, 0);
                    }
                    Key::Named(NamedKey::Enter)
                        if self.world.active_screen != MenuScreenKind::InGame =>
                    {
                        if let Ok(res) = self.world.menu_confirm() {
                            if res == "quit_requested" {
                                event_loop.exit();
                            }
                        }
                    }
                    Key::Named(NamedKey::F1) => {
                        let _ = self.world.warp_to_zone("farm");
                    }
                    Key::Named(NamedKey::F2) => {
                        let _ = self.world.warp_to_zone("cottage");
                    }
                    Key::Named(NamedKey::F3) => {
                        let _ = self.world.warp_to_zone("qingxi_town");
                    }
                    Key::Named(NamedKey::F4) => {
                        let _ = self.world.warp_to_zone("shop_interior");
                    }
                    Key::Named(NamedKey::F5) => {
                        let _ = self.world.warp_to_zone("spirit_cave");
                    }
                    Key::Named(NamedKey::F6) => {
                        let _ = self.world.save_to_slot(1);
                    }
                    Key::Named(NamedKey::F7) => {
                        let loc = self.world.toggle_locale().to_string();
                        println!("Locale -> {loc}: {}", self.world.tr("hud.title"));
                    }
                    Key::Named(NamedKey::F8) => {
                        let _ = self.world.load_from_slot(1);
                    }
                    Key::Named(NamedKey::F9) => {
                        self.world.open_screen(MenuScreenKind::SaveSlots);
                    }
                    Key::Named(NamedKey::F10) => {
                        let _ = self.world.warp_to_zone("bamboo_pasture");
                    }
                    Key::Named(NamedKey::F11) => {
                        let _ = self.world.warp_to_zone("moon_festival");
                    }
                    Key::Named(NamedKey::F12) => {
                        self.shot_count += 1;
                        if let Ok(off) = OffscreenTarget::new(&self.gpu, 1280, 720) {
                            if let Some(r) = &self.renderer {
                                if r.render_to_view(&self.gpu, off.view(), &self.world).is_ok() {
                                    if let Ok((bytes, _)) = capture_png(&self.gpu, &off) {
                                        let p = self.save_root.join(format!("shot_{}.png", self.shot_count));
                                        let _ = fs::write(&p, bytes);
                                        println!("Saved screenshot {}", p.display());
                                    }
                                }
                            }
                        }
                    }
                    Key::Character(c) => match c.as_str() {
                        "m" | "M" => {
                            let muted = self.audio.toggle_mute();
                            println!("Audio {}", if muted { "muted" } else { "unmuted" });
                        }
                        "u" | "U" => {
                            self.world.open_screen(MenuScreenKind::Shop);
                        }
                        "q" | "Q" => {
                            let next = if self.world.active_screen == MenuScreenKind::QuestLog {
                                MenuScreenKind::InGame
                            } else {
                                MenuScreenKind::QuestLog
                            };
                            self.world.open_screen(next);
                        }
                        "g" | "G" => {
                            let _ = self.world.gift_nearest_npc(None);
                        }
                        "c" | "C" => {
                            if self.world.active_screen == MenuScreenKind::InGame {
                                let _ = self.world.craft_rice_cake();
                            }
                        }
                        "b" | "B" => {
                            let _ = self.world.ship_crafted_goods();
                        }
                        "n" | "N" => {
                            let earned = self.world.sleep_overnight();
                            println!("Slept overnight (+{earned}g -> {}g)", self.world.gold);
                        }
                        "f" | "F" => {
                            if self.world.active_screen == MenuScreenKind::Fishing {
                                let _ = self.world.fishing.hook_bite();
                            } else if self.world.is_near_water() {
                                let _ = self.world.start_fishing();
                            } else {
                                let _ = self.world.check_and_warp();
                            }
                        }
                        "k" | "K" => {
                            let _ = self.world.save_to_slot(1);
                        }
                        "l" | "L" => {
                            let _ = self.world.load_from_slot(1);
                        }
                        "p" | "P" => {
                            let _ = self.world.buy_from_shop("rice_seed", 1);
                        }
                        "o" | "O" => {
                            let _ = self.world.sell_to_shop("spirit_ore", 1);
                        }
                        "v" | "V" => {
                            let (season, weather) = self.world.cycle_season_weather_demo();
                            println!("Season: {season:?} | Weather: {weather:?}");
                        }
                        "z" | "Z" => {
                            let next = if self.world.active_screen == MenuScreenKind::WorldMap {
                                MenuScreenKind::InGame
                            } else {
                                MenuScreenKind::WorldMap
                            };
                            self.world.open_screen(next);
                        }
                        "r" | "R" => {
                            let next = if self.world.active_screen == MenuScreenKind::PastureBoard {
                                MenuScreenKind::InGame
                            } else {
                                MenuScreenKind::PastureBoard
                            };
                            self.world.open_screen(next);
                        }
                        "h" | "H" => {
                            let next = if self.world.active_screen == MenuScreenKind::Cooking {
                                MenuScreenKind::InGame
                            } else {
                                MenuScreenKind::Cooking
                            };
                            self.world.open_screen(next);
                        }
                        "1" => self.world.select_hotbar(0),
                        "2" => self.world.select_hotbar(1),
                        "3" => self.world.select_hotbar(2),
                        "4" => self.world.select_hotbar(3),
                        "5" => self.world.select_hotbar(4),
                        "6" => self.world.select_hotbar(5),
                        "7" => self.world.select_hotbar(6),
                        "8" => self.world.select_hotbar(7),
                        "9" => self.world.select_hotbar(8),
                        _ => {}
                    },
                    _ => {}
                }
            }
            WindowEvent::RedrawRequested => {
                let now = Instant::now();
                let dt = (now - self.last_frame).as_secs_f32().clamp(0.0, 0.05);
                self.last_frame = now;

                self.world.input_state.set_gamepad(self.gamepad.poll());
                self.world.input_state.step(dt);
                if self.world.input_state.is_action_just_pressed("hot_reload") {
                    if let Ok(changed) = self.world.hot_reload() {
                        println!("Hot-reloaded {changed} asset/script file(s)");
                    }
                }
                if self.world.input_state.is_action_just_pressed("toggle_backpack") {
                    self.world.toggle_backpack();
                }
                if self.world.input_state.is_action_just_pressed("toggle_dusk") {
                    self.world.toggle_dusk();
                }
                if self.world.input_state.is_action_just_pressed("craft_ingot") {
                    let _ = self.world.craft_spirit_ingot();
                }
                if self.world.input_state.is_action_just_pressed("hotbar_prev") {
                    self.world.scroll_hotbar(1);
                }
                if self.world.input_state.is_action_just_pressed("hotbar_next") {
                    self.world.scroll_hotbar(-1);
                }
                if self.world.active_screen == MenuScreenKind::Fishing {
                    let hold = self.world.input_state.is_action_pressed("jump");
                    let phase = self.world.step_fishing(dt, hold);
                    if matches!(phase, FishingPhase::Caught | FishingPhase::Escaped)
                        && self.world.fishing.timer > 1.2
                    {
                        self.world.open_screen(MenuScreenKind::InGame);
                    }
                } else if self.world.active_screen == MenuScreenKind::InGame {
                    if self.world.input_state.is_action_just_pressed("attack_or_mine") {
                        self.world.attack_or_mine();
                    }
                    if self.world.input_state.consume_buffered("jump") {
                        self.world.jump();
                    }
                    if self.world.input_state.consume_buffered("interact") {
                        self.world.interact();
                    }
                    let mv = self.world.input_state.get_vector(
                        "move_left",
                        "move_right",
                        "move_up",
                        "move_down",
                    );
                    self.world.step(mv[0], mv[1], dt);
                }
                self.audio.update();
                let listener = self.world.audio_listener();
                let audio_events = self.world.drain_audio_events();
                let mut zone_warped = false;
                for ev in audio_events {
                    match ev {
                        AudioEvent::Footstep(sfx) => {
                            self.step_toggle = !self.step_toggle;
                            let rate = if self.step_toggle { 0.95 } else { 1.06 };
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::Footstep(sfx), sfx, 0.44, rate);
                        }
                        AudioEvent::Plant => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::Plant, "sfx_plant", 0.72, 1.0);
                        }
                        AudioEvent::Water => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::Water, "sfx_water", 0.72, 1.0);
                        }
                        AudioEvent::Harvest => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::Harvest, "sfx_harvest", 0.78, 1.0);
                        }
                        AudioEvent::TalkLine(idx) => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::TalkLine(idx), "sfx_talk_open", 0.38, 1.0);
                            let _ = self.audio.play_voice(&format!("voice_elder_{idx}"), 0.95);
                        }
                        AudioEvent::TalkClose => {
                            self.audio.stop_voice();
                        }
                        AudioEvent::DuskChanged(dusk) => {
                            let _ = self.audio.play_sfx("sfx_dusk", 0.50, 1.0);
                            self.audio.set_bgm_volume(if dusk { 0.26 } else { 0.36 });
                        }
                        AudioEvent::Jump => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::Jump, "sfx_step_grass", 0.55, 1.25);
                        }
                        AudioEvent::AttackSwing | AudioEvent::OreMined | AudioEvent::EnemyDefeated => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::AttackSwing, "sfx_harvest", 0.65, 1.12);
                        }
                        AudioEvent::ShopTrade | AudioEvent::WeatherChanged => {
                            let _ = self.audio.play_sfx("sfx_talk_open", 0.45, 1.0);
                        }
                        AudioEvent::FishCast => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::FishCast, "sfx_fish_cast", 0.72, 1.0);
                        }
                        AudioEvent::FishCatch => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::FishCatch, "sfx_fish_catch", 0.80, 1.0);
                        }
                        AudioEvent::GiftGiven => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::GiftGiven, "sfx_gift", 0.76, 1.0);
                        }
                        AudioEvent::UiMove => {
                            let _ = self.audio.play_sfx("sfx_ui_move", 0.42, 1.0);
                        }
                        AudioEvent::AnimalPetted
                        | AudioEvent::ArtisanReady
                        | AudioEvent::DishCooked
                        | AudioEvent::FairJudged => {
                            play_world_sfx(&mut self.audio, &self.world, listener, &AudioEvent::GiftGiven, "sfx_gift", 0.72, 1.06);
                        }
                        AudioEvent::ZoneWarp => {
                            zone_warped = true;
                        }
                    }
                }
                if zone_warped {
                    let eff = self.world.zone_bus_effect();
                    self.audio.set_bus_effect(AudioBus::Sfx, eff);
                    self.audio.set_bus_effect(AudioBus::Ambience, eff);
                    for em in self.world.collect_spatial_emitters() {
                        if em.bus == AudioBus::Ambience {
                            let _ = self.audio.play_sfx_spatial(&em, listener, 1.0);
                        }
                    }
                }

                if let (Some(wt), Some(r)) = (self.target.as_mut(), self.renderer.as_ref()) {
                    let world = &self.world;
                    let gpu = &self.gpu;
                    let _ = wt.present_frame(gpu, |view| {
                        let _ = r.render_to_view(gpu, view, world);
                    });
                }
            }
            _ => {}
        }
    }

    fn about_to_wait(&mut self, _event_loop: &ActiveEventLoop) {
        if let Some(w) = &self.window {
            w.request_redraw();
        }
    }
}

fn run_window(project: &Path, pck: Option<&Path>, start_title: bool) -> Result<(), String> {
    let (vfs, kind, count, save_root) = open_runtime_vfs(project, pck)?;
    let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let mut world = World::load_from_source(&*vfs, kind, count, &save_root)?;
    if start_title {
        world.open_screen(MenuScreenKind::Title);
    }
    let mut audio = AudioEngine::new_default();
    load_game_audio_from_source(&*vfs, &mut audio);
    let init_eff = world.zone_bus_effect();
    audio.set_bus_effect(AudioBus::Sfx, init_eff);
    audio.set_bus_effect(AudioBus::Ambience, init_eff);
    if audio.has_sound("bgm_village") {
        let _ = audio.play_bgm("bgm_village", 0.36);
    }
    let event_loop = EventLoop::new().map_err(|e| format!("EventLoop: {e}"))?;
    event_loop.set_control_flow(ControlFlow::Poll);
    let mut app = App {
        save_root,
        vfs,
        world,
        gpu,
        audio,
        step_toggle: false,
        window: None,
        target: None,
        renderer: None,
        gamepad: default_gamepad_backend(),
        last_frame: Instant::now(),
        shot_count: 0,
        cursor_px: [0.0, 0.0],
        win_size: [1280.0, 720.0],
    };
    event_loop.run_app(&mut app).map_err(|e| format!("run_app: {e}"))?;
    Ok(())
}

fn main() {
    let args: Vec<String> = env::args().collect();
    let mut project = discover_project_root();
    let mut pck_path: Option<PathBuf> = None;
    let mut capture_dir: Option<PathBuf> = None;
    let mut script_path: Option<PathBuf> = None;
    let mut report_path: Option<PathBuf> = None;
    let mut start_title = false;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--project" if i + 1 < args.len() => {
                project = PathBuf::from(&args[i + 1]);
                i += 2;
            }
            "--pck" if i + 1 < args.len() => {
                pck_path = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--capture-dir" if i + 1 < args.len() => {
                capture_dir = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--script" if i + 1 < args.len() => {
                script_path = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--report" if i + 1 < args.len() => {
                report_path = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--title" => {
                start_title = true;
                i += 1;
            }
            "--window" => {
                i += 1;
            }
            other => {
                eprintln!("Unknown arg: {other}");
                std::process::exit(2);
            }
        }
    }

    let res = if let Some(dir) = capture_dir {
        run_capture(
            &project,
            pck_path.as_deref(),
            &dir,
            script_path.as_deref(),
            report_path.as_deref(),
        )
    } else {
        run_window(&project, pck_path.as_deref(), start_title)
    };
    if let Err(e) = res {
        eprintln!("ERROR: {e}");
        std::process::exit(1);
    }
}
