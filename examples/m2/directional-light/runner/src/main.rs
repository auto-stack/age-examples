//! PLAN-030 thin multi-backend launcher for examples/m2/directional-light.
//!
//! Subcommands:
//!   prepare  --backend ac|a2r --project <dir> --out <dir>
//!   check    --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!   controls --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!   run      --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!            [--script <json>] [--size <N>] [--disable-shadow-pass] [--capture <png>]
//!            [--reload-receiver <json>]
//!   lifecycle --backend av|ac|a2r --project <dir> [--prebuilt <dir>] [--rounds 20]
//!   window   --backend av|ac|a2r --project <dir> [--prebuilt <dir>] [--frames <N>]
//!            [--script-keys <json>] [--report <json>]

mod gpu;
mod lane;
mod lane_a2r;
mod lane_ac;
mod lane_av;

use std::{
    fs,
    path::{Path, PathBuf},
    process::ExitCode,
    sync::Arc,
};

use agp::render3d::{MeshInstance, MeshPipeline};
use agp::renderer::target::{OffscreenTarget, WindowTarget};
use glam::{Mat4, Vec3};
use gpu::GpuScene;
use lane::{Lane, Sources};
use serde::Deserialize;
use serde_json::{json, Value as Json};
use winit::{
    application::ApplicationHandler,
    event::{ElementState, MouseButton, WindowEvent},
    event_loop::{ActiveEventLoop, ControlFlow, EventLoop},
    keyboard::{Key as WKey, NamedKey},
    window::{Window, WindowId},
};

#[derive(Deserialize)]
struct ScriptStep {
    #[serde(default)]
    msg: Option<String>,
    #[serde(default)]
    tick: Option<f32>,
    #[serde(default)]
    disable_shadow_pass: bool,
    #[serde(default = "default_size")]
    size: u32,
    #[serde(default)]
    capture: Option<String>,
    #[serde(default)]
    reset: bool,
}

fn default_size() -> u32 {
    128
}

fn open_lane(
    backend: &str,
    project: &Path,
    prebuilt_root: Option<&Path>,
) -> Result<Box<dyn Lane>, String> {
    match backend {
        "av" => Ok(Box::new(lane_av::AvLane::new(project)?)),
        "ac" | "a2r" => {
            let root = prebuilt_root
                .ok_or("--prebuilt <dir> is required for --backend ac|a2r")?;
            let sources = Sources::load(project)?;
            if backend == "ac" {
                Ok(Box::new(lane_ac::AcLane::open(project, sources, root)?))
            } else {
                Ok(Box::new(lane_a2r::A2rLane::open(project, sources, root)?))
            }
        }
        other => Err(format!("age-directional-light.backend-unknown: {other:?}")),
    }
}

fn cmd_check(lane: &mut dyn Lane, project: &Path) -> Result<Json, String> {
    let sources = Sources::load(project)?;
    let desc = lane::compile_desc_app(&sources)?;
    let mut scene = GpuScene::open(project)?;
    let st = lane.state()?;
    let frame0 = scene.render_rig(&st, 128, false, None)?;
    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "identity": lane.identity(),
        "identity_kind": if lane.backend() == "av" { "package input hash" } else { "module sha256" },
        "components": desc.components.iter().map(|c| c.name.clone()).collect::<Vec<_>>(),
        "rows": lane.rows().len(),
        "products_dir": lane.products_dir(),
        "state": st,
        "frame0": frame0,
        "language_refusals": lane.language_refusal(&sources)?,
    }))
}

fn cmd_run(
    lane: &mut dyn Lane,
    project: &Path,
    script_path: Option<&Path>,
    size_arg: u32,
    disable_shadow_pass: bool,
    capture_arg: Option<&Path>,
    reload_receiver: Option<&Path>,
) -> Result<Json, String> {
    let mut scene = GpuScene::open(project)?;
    let mut reload_error: Option<String> = None;
    if let Some(rp) = reload_receiver {
        if let Err(e) = scene.try_reload_receiver(rp) {
            reload_error = Some(e);
        }
    }

    let steps: Vec<ScriptStep> = if let Some(sp) = script_path {
        let raw = fs::read_to_string(sp).map_err(|e| format!("read {}: {e}", sp.display()))?;
        serde_json::from_str(&raw).map_err(|e| format!("parse {}: {e}", sp.display()))?
    } else {
        vec![ScriptStep {
            msg: None,
            tick: None,
            disable_shadow_pass,
            size: size_arg,
            capture: capture_arg.map(|p| p.display().to_string()),
            reset: false,
        }]
    };

    let mut frames = Vec::with_capacity(steps.len());
    for step in &steps {
        if step.reset {
            lane.reset()?;
        }
        if let Some(m) = &step.msg {
            lane.send_msg(m)?;
        }
        if let Some(dt) = step.tick {
            lane.tick(dt)?;
        }
        let st = lane.state()?;
        let cap = step.capture.as_deref().map(Path::new);
        let frame = scene.render_rig(&st, step.size, step.disable_shadow_pass || disable_shadow_pass, cap)?;
        frames.push(json!({
            "state": st,
            "gpu": frame,
        }));
    }

    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "identity": lane.identity(),
        "reload_error": reload_error,
        "frames": frames,
    }))
}

fn cmd_lifecycle(
    lane: &mut dyn Lane,
    project: &Path,
    rounds: usize,
) -> Result<Json, String> {
    let scene = GpuScene::open(project)?;
    let warm_bytes = scene.store.uploads.snapshot().bytes_rewritten;
    let epoch = scene.epoch.ordinal;

    // Zero-size target must be rejected before creating a broken render target.
    let zero_err = OffscreenTarget::new(&scene.gpu, 0, 128)
        .err()
        .ok_or_else(|| "zero-size OffscreenTarget must be rejected".to_string())?
        .to_string();

    for r in 0..rounds {
        lane.reset()?;
        let st = lane.state()?;
        let mut p = MeshPipeline::new(&scene.gpu, OffscreenTarget::FORMAT)
            .map_err(|e| format!("round {r} MeshPipeline::new: {e}"))?;
        if p.device_ordinal != Some(epoch) {
            return Err(format!("round {r}: device_ordinal mismatch"));
        }
        let (light, shadows) = gpu::admit_from_rig(&st).map_err(|e| format!("admit: {e}"))?;
        let instances = vec![
            MeshInstance { mesh: scene.receiver_key.clone(), model: Mat4::IDENTITY },
            MeshInstance { mesh: scene.caster_key.clone(), model: Mat4::IDENTITY },
        ];
        for size in [64u32, 128u32] {
            let target = OffscreenTarget::new(&scene.gpu, size, size)
                .map_err(|e| format!("round {r} target({size}): {e}"))?;
            p.render(
                &scene.gpu,
                target.view(),
                size,
                size,
                [0.0, 0.0, 0.0, 1.0],
                &Mat4::IDENTITY,
                &light,
                &scene.store,
                &instances,
                shadows,
            );
            scene.gpu.wait_idle();
        }
        drop(p);
        let now_bytes = scene.store.uploads.snapshot().bytes_rewritten;
        if now_bytes != warm_bytes {
            return Err(format!("round {r}: warm mesh re-uploaded ({warm_bytes} -> {now_bytes})"));
        }
    }

    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "rounds": rounds,
        "device_ordinal": epoch,
        "warm_mesh_bytes": warm_bytes,
        "zero_size_refusal": zero_err,
    }))
}

struct WindowApp {
    lane: Box<dyn Lane>,
    project: PathBuf,
    target_frames: usize,
    script_keys: Vec<String>,
    report_path: Option<PathBuf>,
    window: Option<Arc<Window>>,
    target: Option<WindowTarget>,
    scene: Option<GpuScene>,
    rendered_frames: usize,
    key_events_handled: usize,
    mouse_clicks_handled: usize,
    final_state: Option<lane::LightRigState>,
    error: Option<String>,
}

impl WindowApp {
    fn apply_key_name(&mut self, name: &str) {
        let msg = match name {
            "Space" => Some("ToggleShadow"),
            "Digit1" | "1" => Some("SetEnergyZero"),
            "Digit2" | "2" => Some("SetEnergyHalf"),
            "Digit3" | "3" => Some("SetEnergyOne"),
            "ArrowLeft" | "Left" => Some("MoveCasterAway"),
            "ArrowRight" | "Right" => Some("MoveCasterHome"),
            "C" | "c" => Some("SetWarmColor"),
            "W" | "w" => Some("SetWhiteColor"),
            _ => None,
        };
        if let Some(m) = msg {
            if let Err(e) = self.lane.send_msg(m) {
                self.error = Some(e);
            } else {
                self.key_events_handled += 1;
            }
        }
    }
}

impl ApplicationHandler for WindowApp {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title(format!("AGE Directional Light ({})", self.lane.backend()))
            .with_inner_size(winit::dpi::LogicalSize::new(320.0, 320.0));
        match event_loop.create_window(attrs) {
            Ok(win) => {
                let win = Arc::new(win);
                match GpuScene::open_for_window(&self.project, Arc::clone(&win), 320, 320) {
                    Ok((sc, wt)) => {
                        self.scene = Some(sc);
                        self.target = Some(wt);
                        self.window = Some(win);
                        if let Some(w) = &self.window {
                            w.request_redraw();
                        }
                    }
                    Err(e) => {
                        self.error = Some(e);
                        event_loop.exit();
                    }
                }
            }
            Err(e) => {
                self.error = Some(format!("create_window: {e}"));
                event_loop.exit();
            }
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::MouseInput { state: ElementState::Pressed, button: MouseButton::Left, .. } => {
                if let Err(e) = self.lane.send_msg("ToggleShadow") {
                    self.error = Some(e);
                } else {
                    self.mouse_clicks_handled += 1;
                }
            }
            WindowEvent::KeyboardInput { event, .. } if event.state == ElementState::Pressed => {
                match &event.logical_key {
                    WKey::Named(NamedKey::Escape) => event_loop.exit(),
                    WKey::Named(NamedKey::Space) => self.apply_key_name("Space"),
                    WKey::Named(NamedKey::ArrowLeft) => self.apply_key_name("ArrowLeft"),
                    WKey::Named(NamedKey::ArrowRight) => self.apply_key_name("ArrowRight"),
                    WKey::Character(s) => self.apply_key_name(s.as_str()),
                    _ => {}
                }
            }
            WindowEvent::RedrawRequested => {
                if self.rendered_frames < self.script_keys.len() {
                    let k = self.script_keys[self.rendered_frames].clone();
                    self.apply_key_name(&k);
                }
                if let (Some(scene), Some(target)) = (self.scene.as_mut(), self.target.as_mut()) {
                    match self.lane.state().and_then(|st| {
                        let (light, shadows) = gpu::admit_from_rig(&st).map_err(|e| format!("admit: {e}"))?;
                        let instances = vec![
                            MeshInstance { mesh: scene.receiver_key.clone(), model: Mat4::IDENTITY },
                            MeshInstance {
                                mesh: scene.caster_key.clone(),
                                model: Mat4::from_translation(Vec3::new(st.caster_x, st.caster_y, st.caster_z)),
                            },
                        ];
                        target
                            .present_frame(&scene.gpu, |view| {
                                scene.pipeline.render(
                                    &scene.gpu,
                                    view,
                                    320,
                                    320,
                                    [0.0, 0.0, 0.0, 1.0],
                                    &Mat4::IDENTITY,
                                    &light,
                                    &scene.store,
                                    &instances,
                                    shadows,
                                );
                            })
                            .map_err(|e| format!("present_frame: {e}"))?;
                        scene.gpu.wait_idle();
                        Ok(st)
                    }) {
                        Ok(st) => {
                            self.final_state = Some(st);
                            self.rendered_frames += 1;
                        }
                        Err(e) => {
                            self.error = Some(e);
                            event_loop.exit();
                            return;
                        }
                    }
                }
                if self.rendered_frames >= self.target_frames {
                    event_loop.exit();
                } else if let Some(w) = &self.window {
                    w.request_redraw();
                }
            }
            _ => {}
        }
    }
}

fn cmd_window(
    lane: Box<dyn Lane>,
    project: &Path,
    frames: usize,
    script_keys_path: Option<&Path>,
    report_path: Option<&Path>,
) -> Result<Json, String> {
    let script_keys: Vec<String> = if let Some(p) = script_keys_path {
        let raw = fs::read_to_string(p).map_err(|e| format!("read {}: {e}", p.display()))?;
        serde_json::from_str(&raw).map_err(|e| format!("parse {}: {e}", p.display()))?
    } else {
        vec![]
    };
    let backend = lane.backend().to_string();
    let identity = lane.identity();
    let event_loop = EventLoop::new().map_err(|e| format!("EventLoop::new: {e}"))?;
    event_loop.set_control_flow(ControlFlow::Poll);
    let mut app = WindowApp {
        lane,
        project: project.to_path_buf(),
        target_frames: frames.max(1),
        script_keys,
        report_path: report_path.map(Path::to_path_buf),
        window: None,
        target: None,
        scene: None,
        rendered_frames: 0,
        key_events_handled: 0,
        mouse_clicks_handled: 0,
        final_state: None,
        error: None,
    };
    event_loop.run_app(&mut app).map_err(|e| format!("run_app: {e}"))?;
    if let Some(err) = app.error {
        return Err(err);
    }
    let report = json!({
        "ok": true,
        "backend": backend,
        "identity": identity,
        "rendered_frames": app.rendered_frames,
        "key_events_handled": app.key_events_handled,
        "mouse_clicks_handled": app.mouse_clicks_handled,
        "final_state": app.final_state,
    });
    if let Some(rp) = app.report_path {
        if let Some(parent) = rp.parent() {
            let _ = fs::create_dir_all(parent);
        }
        fs::write(&rp, serde_json::to_string_pretty(&report).unwrap())
            .map_err(|e| format!("write {}: {e}", rp.display()))?;
    }
    Ok(report)
}

fn run_cli() -> Result<Json, String> {
    let args: Vec<String> = std::env::args().collect();
    if args.len() < 2 {
        return Err("usage: age-directional-light-runner <prepare|check|controls|run|lifecycle|window> ...".into());
    }
    let sub = args[1].as_str();
    let mut backend = "av".to_string();
    let mut project = PathBuf::from(".");
    let mut prebuilt: Option<PathBuf> = None;
    let mut out_dir: Option<PathBuf> = None;
    let mut script: Option<PathBuf> = None;
    let mut script_keys: Option<PathBuf> = None;
    let mut capture: Option<PathBuf> = None;
    let mut report: Option<PathBuf> = None;
    let mut reload_receiver: Option<PathBuf> = None;
    let mut size: u32 = 128;
    let mut frames: usize = 3;
    let mut rounds: usize = 20;
    let mut disable_shadow_pass = false;

    let mut i = 2;
    while i < args.len() {
        match args[i].as_str() {
            "--backend" => { i += 1; backend = args.get(i).cloned().ok_or("--backend missing value")?; }
            "--project" => { i += 1; project = PathBuf::from(args.get(i).ok_or("--project missing value")?); }
            "--prebuilt" => { i += 1; prebuilt = Some(PathBuf::from(args.get(i).ok_or("--prebuilt missing value")?)); }
            "--out" => { i += 1; out_dir = Some(PathBuf::from(args.get(i).ok_or("--out missing value")?)); }
            "--script" => { i += 1; script = Some(PathBuf::from(args.get(i).ok_or("--script missing value")?)); }
            "--script-keys" => { i += 1; script_keys = Some(PathBuf::from(args.get(i).ok_or("--script-keys missing value")?)); }
            "--capture" => { i += 1; capture = Some(PathBuf::from(args.get(i).ok_or("--capture missing value")?)); }
            "--report" => { i += 1; report = Some(PathBuf::from(args.get(i).ok_or("--report missing value")?)); }
            "--reload-receiver" => { i += 1; reload_receiver = Some(PathBuf::from(args.get(i).ok_or("--reload-receiver missing value")?)); }
            "--size" => { i += 1; size = args.get(i).ok_or("--size missing value")?.parse().map_err(|e| format!("bad --size: {e}"))?; }
            "--frames" => { i += 1; frames = args.get(i).ok_or("--frames missing value")?.parse().map_err(|e| format!("bad --frames: {e}"))?; }
            "--rounds" => { i += 1; rounds = args.get(i).ok_or("--rounds missing value")?.parse().map_err(|e| format!("bad --rounds: {e}"))?; }
            "--disable-shadow-pass" => { disable_shadow_pass = true; }
            other => return Err(format!("unknown flag `{other}`")),
        }
        i += 1;
    }

    match sub {
        "prepare" => {
            let out = out_dir.ok_or("--out <dir> required for prepare")?;
            let sources = Sources::load(&project)?;
            match backend.as_str() {
                "ac" => lane_ac::prepare(&project, &sources, &out),
                "a2r" => lane_a2r::prepare(&project, &sources, &out),
                other => Err(format!("prepare requires --backend ac|a2r, got `{other}`")),
            }
        }
        "check" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_check(&mut *lane, &project)
        }
        "controls" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            lane.controls()
        }
        "run" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_run(
                &mut *lane,
                &project,
                script.as_deref(),
                size,
                disable_shadow_pass,
                capture.as_deref(),
                reload_receiver.as_deref(),
            )
        }
        "lifecycle" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_lifecycle(&mut *lane, &project, rounds)
        }
        "window" => {
            let lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_window(lane, &project, frames, script_keys.as_deref(), report.as_deref())
        }
        other => Err(format!("unknown subcommand `{other}`")),
    }
}

fn main() -> ExitCode {
    match run_cli() {
        Ok(val) => {
            println!("{}", serde_json::to_string_pretty(&val).unwrap());
            ExitCode::SUCCESS
        }
        Err(err) => {
            eprintln!("{err}");
            ExitCode::FAILURE
        }
    }
}
