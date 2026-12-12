//! 《风栖桃源》 (Windrest Haven) — AGE + ACE AutoVM native launcher (`--window` & `--capture-dir`).

mod auto_vm;
mod render;
mod world;

use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Arc;
use std::time::Instant;

use agp::audio::AudioEngine;
use agp::renderer::capture::capture_png;
use agp::renderer::{GpuDevice, OffscreenTarget, WindowTarget};
use serde::Deserialize;
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::keyboard::{Key, NamedKey};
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
            name: "fengqi_homestead.png".into(),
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
        }]
    };

    for shot in shots {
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
    held: BTreeSet<String>,
    last_frame: Instant,
    shot_count: usize,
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
                if let Some(wt) = self.target.as_mut() {
                    let _ = wt.handle_resize(&self.gpu, size.width, size.height);
                }
            }
            WindowEvent::KeyboardInput { event, .. } => {
                let down = event.state == ElementState::Pressed;
                let key_name: Option<&str> = match &event.logical_key {
                    Key::Named(NamedKey::Escape) if down => {
                        if self.world.active_action == world::ACTION_TALK {
                            self.world.close_talk();
                        } else {
                            event_loop.exit();
                        }
                        return;
                    }
                    Key::Named(NamedKey::ArrowUp) => Some("W"),
                    Key::Named(NamedKey::ArrowDown) => Some("S"),
                    Key::Named(NamedKey::ArrowLeft) => Some("A"),
                    Key::Named(NamedKey::ArrowRight) => Some("D"),
                    Key::Named(NamedKey::Space) => {
                        if down && !event.repeat {
                            self.world.interact();
                        }
                        None
                    }
                    Key::Named(NamedKey::F12) if down && !event.repeat => {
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
                        None
                    }
                    Key::Character(c) => match c.as_str() {
                        "w" | "W" => Some("W"),
                        "s" | "S" => Some("S"),
                        "a" | "A" => Some("A"),
                        "d" | "D" => Some("D"),
                        "e" | "E" => {
                            if down && !event.repeat {
                                self.world.interact();
                            }
                            None
                        }
                        "j" | "J" => {
                            if down && !event.repeat {
                                self.world.jump();
                            }
                            None
                        }
                        "t" | "T" => {
                            if down && !event.repeat {
                                self.world.toggle_dusk();
                            }
                            None
                        }
                        "m" | "M" => {
                            if down && !event.repeat {
                                let muted = self.audio.toggle_mute();
                                println!("Audio {}", if muted { "muted" } else { "unmuted" });
                            }
                            None
                        }
                        "c" | "C" => {
                            if down && !event.repeat {
                                let _ = self.world.craft_rice_cake();
                            }
                            None
                        }
                        "b" | "B" => {
                            if down && !event.repeat {
                                let _ = self.world.ship_crafted_goods();
                            }
                            None
                        }
                        "n" | "N" => {
                            if down && !event.repeat {
                                let earned = self.world.sleep_overnight();
                                println!("Slept overnight (+{earned}g -> {}g)", self.world.gold);
                            }
                            None
                        }
                        "f" | "F" => {
                            if down && !event.repeat {
                                let _ = self.world.check_and_warp();
                            }
                            None
                        }
                        "k" | "K" => {
                            if down && !event.repeat {
                                let p = self.project.join("saves").join("slot1.json");
                                let _ = self.world.save_v2(&p);
                            }
                            None
                        }
                        "l" | "L" => {
                            if down && !event.repeat {
                                let p = self.project.join("saves").join("slot1.json");
                                let _ = self.world.load_save_v2(&p);
                            }
                            None
                        }
                        "x" | "X" => {
                            if down && !event.repeat {
                                self.world.attack_or_mine();
                            }
                            None
                        }
                        "p" | "P" => {
                            if down && !event.repeat {
                                let _ = self.world.buy_from_shop("rice_seed", 1);
                            }
                            None
                        }
                        "o" | "O" => {
                            if down && !event.repeat {
                                let _ = self.world.sell_to_shop("spirit_ore", 1);
                            }
                            None
                        }
                        "i" | "I" => {
                            if down && !event.repeat {
                                let _ = self.world.craft_spirit_ingot();
                            }
                            None
                        }
                        "v" | "V" => {
                            if down && !event.repeat {
                                let (season, weather) = self.world.cycle_season_weather_demo();
                                println!("Season: {season:?} | Weather: {weather:?}");
                            }
                            None
                        }
                        "1" => {
                            if down && !event.repeat {
                                let _ = self.world.warp_to_zone("farm");
                            }
                            None
                        }
                        "2" => {
                            if down && !event.repeat {
                                let _ = self.world.warp_to_zone("cottage");
                            }
                            None
                        }
                        "3" => {
                            if down && !event.repeat {
                                let _ = self.world.warp_to_zone("qingxi_town");
                                let _ = self.world.talk_to_npc("merchant_su");
                            }
                            None
                        }
                        "4" => {
                            if down && !event.repeat {
                                let _ = self.world.warp_to_zone("spirit_cave");
                            }
                            None
                        }
                        _ => None,
                    },
                    _ => None,
                };
                if let Some(k) = key_name {
                    if down {
                        self.held.insert(k.to_string());
                    } else {
                        self.held.remove(k);
                    }
                }
            }
            WindowEvent::RedrawRequested => {
                let now = Instant::now();
                let dt = (now - self.last_frame).as_secs_f32();
                self.last_frame = now;

                let mut ix = 0.0f32;
                let mut iy = 0.0f32;
                if self.held.contains("A") { ix -= 1.0; }
                if self.held.contains("D") { ix += 1.0; }
                if self.held.contains("W") { iy -= 1.0; }
                if self.held.contains("S") { iy += 1.0; }
                self.world.step(ix, iy, dt);
                self.audio.update();
                for ev in self.world.drain_audio_events() {
                    match ev {
                        AudioEvent::Footstep(sfx) => {
                            self.step_toggle = !self.step_toggle;
                            let rate = if self.step_toggle { 0.95 } else { 1.06 };
                            let _ = self.audio.play_sfx(sfx, 0.44, rate);
                        }
                        AudioEvent::Plant => {
                            let _ = self.audio.play_sfx("sfx_plant", 0.72, 1.0);
                        }
                        AudioEvent::Water => {
                            let _ = self.audio.play_sfx("sfx_water", 0.72, 1.0);
                        }
                        AudioEvent::Harvest => {
                            let _ = self.audio.play_sfx("sfx_harvest", 0.78, 1.0);
                        }
                        AudioEvent::TalkLine(idx) => {
                            let _ = self.audio.play_sfx("sfx_talk_open", 0.38, 1.0);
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
                            let _ = self.audio.play_sfx("sfx_step_grass", 0.55, 1.25);
                        }
                        AudioEvent::AttackSwing | AudioEvent::OreMined | AudioEvent::EnemyDefeated => {
                            let _ = self.audio.play_sfx("sfx_harvest", 0.65, 1.12);
                        }
                        AudioEvent::ShopTrade | AudioEvent::ZoneWarp | AudioEvent::WeatherChanged => {
                            let _ = self.audio.play_sfx("sfx_talk_open", 0.45, 1.0);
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
        held: BTreeSet::new(),
        last_frame: Instant::now(),
        shot_count: 0,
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
