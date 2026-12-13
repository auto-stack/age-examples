//! 《风栖桃源》 (Windrest Haven) — AGE + ACE AutoVM native launcher (`--window` & `--capture-dir`).

mod auto_vm;
mod render;
mod world;

use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use agp::audio::{AudioBus, AudioEngine, AudioListener2d, AudioStreamPlayer2d};
use agp::input2d::{default_gamepad_backend, GamepadBackend};
use agp::renderer::capture::capture_png;
use agp::renderer::{GpuDevice, OffscreenTarget, WindowTarget};
use serde::Deserialize;
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, MouseButton, MouseScrollDelta, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::keyboard::{Key, NamedKey, PhysicalKey};
use winit::window::{Window, WindowId};

use render::{SceneRenderer, VIEW_H_TILES, VIEW_W_TILES};
use world::{AudioEvent, Facing, World, ACTION_NONE};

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

fn run_capture(
    project: &Path,
    out_dir: &Path,
    script_path: Option<&Path>,
) -> Result<(), String> {
    fs::create_dir_all(out_dir).map_err(|e| format!("create out_dir: {e}"))?;
    let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let mut world = World::load(project)?;
    let target = OffscreenTarget::new(&gpu, 1280, 720)
        .map_err(|e| format!("OffscreenTarget: {e}"))?;
    let renderer = SceneRenderer::new(&gpu, OffscreenTarget::FORMAT, project, &world)?;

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
        }]
    };

    for shot in shots {
        if let Some(z) = shot.zone.as_deref() {
            let _ = world.warp_to_zone(z);
            world.anim_player.stop();
            if let Some(n) = world.scene_tree.get_mut(world.fade_node) {
                n.modulate[3] = 0.0;
            }
        }
        if let Some(hb) = shot.hotbar {
            world.select_hotbar(hb);
        }
        if world.backpack_open != shot.backpack_open {
            world.toggle_backpack();
        }
        if let Some(loc) = shot.locale.as_deref() {
            let _ = world.i18n.set_locale(loc);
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
        for _ in 0..shot.post_interact_steps {
            world.step(0.0, 0.0, shot.post_interact_dt);
        }
        world.snap_camera(VIEW_W_TILES, VIEW_H_TILES);
        renderer.render_to_view(&gpu, target.view(), &world)?;
        let (png_bytes, _) = capture_png(&gpu, &target)
            .map_err(|e| format!("capture_png: {e}"))?;
        let dst = out_dir.join(&shot.name);
        fs::write(&dst, &png_bytes).map_err(|e| format!("write {}: {e}", dst.display()))?;
        println!(
            "CAPTURED {} ({} bytes, sprite={})",
            dst.display(),
            png_bytes.len(),
            world.player_sprite_and_flip().0
        );
    }
    Ok(())
}

struct App {
    project: PathBuf,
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

fn load_game_audio(project: &Path, audio: &mut AudioEngine) {
    let aud_dir = project.join("assets").join("audio");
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
        let p = aud_dir.join(format!("{key}.wav"));
        if p.is_file() {
            if let Err(err) = audio.load_file(key, &p) {
                eprintln!("warning: {err}");
            }
        }
    }
    for i in 0..3 {
        let key = format!("voice_elder_{i}");
        let mp3 = aud_dir.join(format!("{key}.mp3"));
        let wav = aud_dir.join(format!("{key}.wav"));
        let target = if mp3.is_file() { mp3 } else { wav };
        if target.is_file() {
            if let Err(err) = audio.load_file(&key, &target) {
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
        let renderer = SceneRenderer::new(&self.gpu, wt.format(), &self.project, &self.world)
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
            WindowEvent::Resized(size) => {
                self.win_size = [size.width.max(1) as f32, size.height.max(1) as f32];
                if let Some(wt) = self.target.as_mut() {
                    let _ = wt.handle_resize(&self.gpu, size.width, size.height);
                }
            }
            WindowEvent::CursorMoved { position, .. } => {
                self.cursor_px = [position.x as f32, position.y as f32];
            }
            WindowEvent::Focused(false) => {
                self.world.input_state.clear_held();
            }
            WindowEvent::MouseWheel { delta, .. } => {
                let step = match delta {
                    MouseScrollDelta::LineDelta(_, y) => if y > 0.0 { 1 } else if y < 0.0 { -1 } else { 0 },
                    MouseScrollDelta::PixelDelta(p) => if p.y > 0.0 { 1 } else if p.y < 0.0 { -1 } else { 0 },
                };
                if step != 0 {
                    self.world.input_state.push_wheel_step(step);
                }
            }
            WindowEvent::MouseInput { state: ElementState::Pressed, button: MouseButton::Left, .. } => {
                let wx = self.world.cam_x + (self.cursor_px[0] / self.win_size[0].max(1.0)) * VIEW_W_TILES;
                let wy = self.world.cam_y + (self.cursor_px[1] / self.win_size[1].max(1.0)) * VIEW_H_TILES;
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
                        let sy = panel_top + ((64.0 + 33.0 + row as f32 * 74.0) / 304.0) * 4.75;
                        if (wy - sy).abs() <= 0.58 && (wx - bar_cx).abs() <= 5.9 {
                            let col = ((wx - (bar_cx - 4.5 * slot_step)) / slot_step).floor() as isize;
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
                }
            }
            WindowEvent::KeyboardInput { event, .. } => {
                let down = event.state == ElementState::Pressed;
                if let PhysicalKey::Code(code) = event.physical_key {
                    self.world.input_state.set_key(&format!("{code:?}"), down);
                }
                if !down || event.repeat {
                    return;
                }
                match &event.logical_key {
                    Key::Named(NamedKey::Escape) => {
                        if self.world.backpack_open {
                            self.world.toggle_backpack();
                        } else if self.world.active_action == world::ACTION_TALK {
                            self.world.close_talk();
                        } else {
                            event_loop.exit();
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
                    Key::Named(NamedKey::F7) => {
                        let loc = self.world.toggle_locale().to_string();
                        println!("Locale -> {loc}: {}", self.world.tr("hud.title"));
                    }
                    Key::Named(NamedKey::F12) => {
                        self.shot_count += 1;
                        if let Ok(off) = OffscreenTarget::new(&self.gpu, 1280, 720) {
                            if let Some(r) = &self.renderer {
                                if r.render_to_view(&self.gpu, off.view(), &self.world).is_ok() {
                                    if let Ok((bytes, _)) = capture_png(&self.gpu, &off) {
                                        let p = self.project.join(format!("shot_{}.png", self.shot_count));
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
                        "c" | "C" => {
                            let _ = self.world.craft_rice_cake();
                        }
                        "b" | "B" => {
                            let _ = self.world.ship_crafted_goods();
                        }
                        "n" | "N" => {
                            let earned = self.world.sleep_overnight();
                            println!("Slept overnight (+{earned}g -> {}g)", self.world.gold);
                        }
                        "f" | "F" => {
                            let _ = self.world.check_and_warp();
                        }
                        "k" | "K" => {
                            let p = self.project.join("saves").join("slot1.json");
                            let _ = self.world.save_v2(&p);
                        }
                        "l" | "L" => {
                            let p = self.project.join("saves").join("slot1.json");
                            let _ = self.world.load_save_v2(&p);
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

fn run_window(project: &Path) -> Result<(), String> {
    let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let world = World::load(project)?;
    let mut audio = AudioEngine::new_default();
    load_game_audio(project, &mut audio);
    let init_eff = world.zone_bus_effect();
    audio.set_bus_effect(AudioBus::Sfx, init_eff);
    audio.set_bus_effect(AudioBus::Ambience, init_eff);
    if audio.has_sound("bgm_village") {
        let _ = audio.play_bgm("bgm_village", 0.36);
    }
    let event_loop = EventLoop::new().map_err(|e| format!("EventLoop: {e}"))?;
    event_loop.set_control_flow(ControlFlow::Poll);
    let mut app = App {
        project: project.to_path_buf(),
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
    let mut capture_dir: Option<PathBuf> = None;
    let mut script_path: Option<PathBuf> = None;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--project" if i + 1 < args.len() => {
                project = PathBuf::from(&args[i + 1]);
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
        run_capture(&project, &dir, script_path.as_deref())
    } else {
        run_window(&project)
    };
    if let Err(e) = res {
        eprintln!("ERROR: {e}");
        std::process::exit(1);
    }
}
