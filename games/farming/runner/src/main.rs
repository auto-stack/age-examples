//! PLAN-029 thin multi-backend launcher for games/farming (zero gameplay logic).
//!
//! Subcommands:
//!   prepare  --backend ac|a2r --project <dir> --out <dir>
//!   check    --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!   run      --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!            [--script <json>] [--os-keys <json>] [--frames <N>]
//!            [--gpu] [--capture-dir <dir>] [--save-path <file>] [--scratch <dir>]
//!   controls --backend av|ac|a2r --project <dir> [--prebuilt <dir>]
//!   window   --backend av|ac|a2r --project <dir> [--prebuilt <dir>] [--frames <N>]
//!            [--save-path <file>] [--qa-report <file>] [--user-data-dir <dir>]
//!
//! Portable mode (no subcommand, or `--portable` / `--qa`):
//!   Reads `player.json` (`schema == "age-farming-player/1"`) beside the exe,
//!   opens the configured `a2r` or `ac` prebuilt modules (zero AV fallback,
//!   zero Rust/Python/repo/network), runs the live OS window, and handles
//!   WASD/Arrows, Space/E (interact), F5 (save), F9 (load), P (pause), Esc (exit).

mod gpu;
mod lane;
mod lane_a2r;
mod lane_ac;
mod lane_av;
mod save_io;

use std::{
    collections::BTreeSet,
    fs,
    path::{Path, PathBuf},
    process::ExitCode,
    sync::Arc,
};

use agp::renderer::target::WindowTarget;
use autographics_auto_driver::authoring::{
    host::Host,
    play::Key,
};
use gpu::{
    decode_png, frame_xy, init_gpu_host, layer_name, measure_sprite, screen_of, step_gpu_host,
    tile_colors,
};
use lane::{Lane, LoadCandidate, Sources, TickInput, DT};
use serde_json::{json, Value as Json};
use sha2::{Digest, Sha256};
use winit::{
    application::ApplicationHandler,
    event::{ElementState, WindowEvent},
    event_loop::{ActiveEventLoop, ControlFlow, EventLoop},
    keyboard::{Key as WKey, NamedKey},
    window::{Window, WindowId},
};

pub fn sha256_hex(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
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
        other => Err(format!("age-farming.backend-unknown: {other:?}")),
    }
}

fn cmd_check(lane: &mut dyn Lane, project: &Path) -> Result<Json, String> {
    let sources = Sources::load(project)?;
    let desc = lane::compile_desc_app(&sources)?;
    let atlas_len = lane.atlas_bytes()?;
    let atlas_bytes = fs::read(project.join("assets").join("atlas.png"))
        .map_err(|e| format!("read atlas.png: {e}"))?;
    if atlas_len as usize != atlas_bytes.len() {
        return Err(format!(
            "atlas length mismatch: {} reported {atlas_len}, file is {}",
            lane.backend(),
            atlas_bytes.len()
        ));
    }
    let components: Vec<String> = desc.components.iter().map(|c| c.name.clone()).collect();
    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "input_hash": lane.identity(),
        "identity_kind": if lane.backend() == "av" { "package input hash" } else { "module sha256" },
        "components": components,
        "rows": lane.rows().iter().map(|r| json!({
            "ordinal": r.ordinal,
            "world": r.world,
            "size": [r.half[0] * 2.0, r.half[1] * 2.0],
            "layer": layer_name(r),
            "visible": r.visible
        })).collect::<Vec<_>>(),
        "atlas_bytes": atlas_len,
        "atlas_sha256": sha256_hex(&atlas_bytes),
        "products_dir": lane.products_dir(),
        "language_refusals": lane.language_refusal(&sources)?
    }))
}

fn parse_key(name: &str) -> Result<Key, String> {
    match name {
        "Left" | "ArrowLeft" | "A" => Ok(Key::Left),
        "Right" | "ArrowRight" | "D" => Ok(Key::Right),
        "Up" | "ArrowUp" | "W" => Ok(Key::Up),
        "Down" | "ArrowDown" | "S" => Ok(Key::Down),
        "Space" | "Toggle" | "E" => Ok(Key::Toggle),
        other => Err(format!("unknown key {other:?}")),
    }
}

fn cmd_run(
    lane: &mut dyn Lane,
    project: &Path,
    script_path: Option<&Path>,
    os_keys_path: Option<&Path>,
    frames_arg: Option<usize>,
    use_gpu: bool,
    capture_dir: Option<&Path>,
    save_path: Option<&Path>,
    scratch: &Path,
) -> Result<Json, String> {
    let backend = lane.backend();
    let identity = lane.identity();
    let rows = lane.rows();
    lane.atlas_bytes()?;

    let need_host = use_gpu || os_keys_path.is_some();
    let mut gpu_bundle = if need_host {
        let (host, atlas_bytes) = init_gpu_host(project, &rows, scratch)?;
        let (aw, ah, atlas_rgba) = decode_png(&atlas_bytes)?;
        Some((host, aw, ah, atlas_rgba))
    } else {
        None
    };

    if let Some(dir) = capture_dir {
        fs::create_dir_all(dir).map_err(|e| format!("create {}: {e}", dir.display()))?;
    }

    let steps: Vec<Json> = if let Some(p) = os_keys_path {
        let raw = fs::read_to_string(p).map_err(|e| format!("{}: {e}", p.display()))?;
        serde_json::from_str(&raw).map_err(|e| format!("parse os-keys: {e}"))?
    } else if let Some(p) = script_path {
        let raw = fs::read_to_string(p).map_err(|e| format!("{}: {e}", p.display()))?;
        serde_json::from_str(&raw).map_err(|e| format!("parse script: {e}"))?
    } else {
        let n = frames_arg.unwrap_or(1);
        (0..n).map(|_| json!({"ix": 0.0, "iy": 0.0})).collect()
    };

    let mut trace: Vec<Json> = Vec::new();
    let mut save_events: Vec<Json> = Vec::new();
    if let Some((host, _, _, _)) = gpu_bundle.as_mut() {
        if let Some(p) = host.play.as_mut() {
            p.input.focus(2);
        }
    }

    for (idx, step) in steps.iter().enumerate() {
        let tick_num = idx + 1;
        let op = step.get("op").and_then(Json::as_str).unwrap_or("tick");
        if op == "reset" {
            lane.reset()?;
            save_events.push(json!({"step": tick_num, "op": "reset", "state": lane.state()?}));
            continue;
        }
        if op == "save" {
            let p = save_path.ok_or("--save-path required for save op")?;
            let sha = save_io::save_atomic(lane, p)?;
            save_events.push(json!({"step": tick_num, "op": "save", "sha256": sha}));
            continue;
        }
        if op == "load" {
            let p = save_path.ok_or("--save-path required for load op")?;
            let expect_err = step.get("expect_error").and_then(Json::as_bool).unwrap_or(false);
            match save_io::load_verified(lane, p) {
                Ok(_) if !expect_err => {
                    save_events.push(json!({"step": tick_num, "op": "load", "ok": true, "state": lane.state()?}));
                }
                Ok(_) => {
                    return Err(format!("step {tick_num}: expected load refusal, but succeeded"));
                }
                Err(e) if expect_err => {
                    save_events.push(json!({"step": tick_num, "op": "load", "ok": false, "refused": e, "state": lane.state()?}));
                }
                Err(e) => return Err(format!("step {tick_num}: load failed: {e}")),
            }
            continue;
        }
        if op == "load_candidate" {
            let cand: LoadCandidate = serde_json::from_value(step["candidate"].clone())
                .map_err(|e| format!("bad candidate: {e}"))?;
            let expect_err = step.get("expect_error").and_then(Json::as_bool).unwrap_or(false);
            match lane.load_candidate(&cand) {
                Ok(code) if !expect_err => {
                    save_events.push(json!({"step": tick_num, "op": "load_candidate", "ok": true, "code": code, "state": lane.state()?}));
                }
                Ok(_) => return Err(format!("step {tick_num}: expected load_candidate refusal")),
                Err(e) if expect_err => {
                    save_events.push(json!({"step": tick_num, "op": "load_candidate", "ok": false, "refused": e, "state": lane.state()?}));
                }
                Err(e) => return Err(format!("step {tick_num}: load_candidate failed: {e}")),
            }
            continue;
        }
        if op == "focus_lost" {
            lane.clear_latch()?;
            save_events.push(json!({"step": tick_num, "op": "focus_lost", "state": lane.state()?}));
            continue;
        }
        if op == "frame_only" {
            if let Some((host, _, _, _)) = gpu_bundle.as_mut() {
                let _ = step_gpu_host(host, &lane.state()?)?;
            }
            trace.push(json!({"step": tick_num, "op": "frame_only", "state": lane.state()?}));
            continue;
        }

        let dt = match step.get("dt") {
            Some(v) if v.as_str() == Some("nan") => f32::NAN,
            Some(v) if v.as_str() == Some("inf") => f32::INFINITY,
            Some(v) if v.as_str() == Some("-inf") => f32::NEG_INFINITY,
            Some(v) => v.as_f64().unwrap_or(f64::from(DT)) as f32,
            None => DT,
        };
        let paused = step.get("pause").and_then(Json::as_bool).unwrap_or(false);

        let (ix, iy, pressed, sampled_space, trigger_interact) = if os_keys_path.is_some() {
            let (host, _, _, _) = gpu_bundle.as_mut().ok_or("gpu host required for os-keys")?;
            if paused {
                host.pause_play("");
                lane.clear_latch()?;
            } else if let Some(events) = step.get("events").and_then(Json::as_array) {
                let p = host.play.as_mut().ok_or("play missing")?;
                for ev in events {
                    let k = parse_key(ev["key"].as_str().ok_or("event.key")?)?;
                    let down = ev["down"].as_bool().ok_or("event.down")?;
                    let repeat = ev.get("repeat").and_then(Json::as_bool).unwrap_or(false);
                    p.input.key(k, down, repeat);
                }
            }
            let action = host.play.as_mut().ok_or("play missing")?.input.sample();
            let edge = lane.sample_edge(action.toggle)?;
            (
                action.x as f32,
                action.y as f32,
                action.toggle,
                action.space,
                edge,
            )
        } else {
            let ix = step.get("ix").and_then(Json::as_f64).unwrap_or(0.0) as f32;
            let iy = step.get("iy").and_then(Json::as_f64).unwrap_or(0.0) as f32;
            let pressed = step.get("pressed").and_then(Json::as_bool).unwrap_or(false);
            let explicit_interact = step.get("interact").and_then(Json::as_bool);
            if paused {
                lane.clear_latch()?;
                (0.0, 0.0, false, 2, false)
            } else if let Some(i) = explicit_interact {
                (ix, iy, pressed, 2, i)
            } else {
                let edge = lane.sample_edge(pressed)?;
                (ix, iy, pressed, 2, edge)
            }
        };

        if paused {
            let st = lane.state()?;
            trace.push(json!({
                "tick": tick_num,
                "paused": true,
                "input": [0.0, 0.0],
                "state": st,
            }));
            continue;
        }

        let obs = lane.tick(TickInput {
            space: sampled_space,
            x: ix,
            y: iy,
            pressed,
            dt,
        })?;
        let interact_status = if trigger_interact {
            Some(lane.interact()?)
        } else {
            None
        };
        let st = lane.state()?;
        let (sweep, segment, publishes) = {
            let g = obs.gfx.borrow();
            (g.last_sweep(), g.last_segment(), g.publishes().len())
        };
        let frame_ord = st.facing + st.frame_y;
        let (fx, fy) = frame_xy(frame_ord);

        let want_capture = use_gpu && step.get("capture").and_then(Json::as_bool).unwrap_or(true);
        let gpu_info = if use_gpu {
            let (host, aw, _ah, atlas_rgba) = gpu_bundle.as_mut().ok_or("gpu missing")?;
            let render_tick = step_gpu_host(host, &st)?;
            if want_capture {
                let (png_sha, bytes, w, h) = host
                    .rt
                    .capture(host.two, &format!("farming-f{tick_num}"))
                    .ok_or("gpu capture failed")?;
                if let Some(dir) = capture_dir {
                    fs::write(dir.join(format!("frame-{tick_num:03}.png")), &bytes)
                        .map_err(|e| format!("write png: {e}"))?;
                }
                let (iw, ih, rgba) = decode_png(&bytes)?;
                let proj = screen_of(
                    host,
                    glam::Vec2::new(st.player_pos[0], st.player_pos[1]),
                )?;
                let colors = tile_colors(atlas_rgba, *aw, fx, fy);
                let (cx, cy, mask_px, sample_rgb) = measure_sprite(iw, ih, &rgba, &colors, proj);
                Some(json!({
                    "render_tick": render_tick,
                    "width": w,
                    "height": h,
                    "png_sha256": png_sha,
                    "projected": [proj.x, proj.y],
                    "centroid": [cx, cy],
                    "delta_px": [(cx - f64::from(proj.x)), (cy - f64::from(proj.y))],
                    "mask_px": mask_px,
                    "sample_rgb": sample_rgb
                }))
            } else {
                Some(json!({ "render_tick": render_tick }))
            }
        } else {
            None
        };

        trace.push(json!({
            "tick": tick_num,
            "input": [ix, iy],
            "dt": if dt.is_finite() { json!(dt) } else { json!(format!("{dt}")) },
            "interact_triggered": trigger_interact,
            "interact_status": interact_status,
            "farmer_credits": obs.farmer_credits,
            "farm_credits": obs.farm_credits,
            "frame_ord": frame_ord,
            "frame_x": fx,
            "frame_y": fy,
            "publishes": publishes,
            "sweep": sweep.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t, "start_overlap": s.start_overlap})),
            "segment": segment.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t})),
            "state": st,
            "gpu": gpu_info
        }));
    }

    Ok(json!({
        "ok": true,
        "backend": backend,
        "input_hash": identity,
        "identity_kind": if backend == "av" { "package input hash" } else { "module sha256" },
        "ticks": trace.len(),
        "final_state": lane.state()?,
        "save_events": save_events,
        "trace": trace
    }))
}

// --------------------------- Live winit Window ------------------------------

struct WindowApp {
    project: PathBuf,
    lane: Box<dyn Lane>,
    save_path: PathBuf,
    max_frames: Option<usize>,
    scratch: PathBuf,
    host: Option<Host>,
    window: Option<Arc<Window>>,
    target: Option<WindowTarget>,
    frames_done: usize,
    paused: bool,
    held_keys: BTreeSet<String>,
    save_count: usize,
    load_count: usize,
    error: Option<String>,
}

impl WindowApp {
    fn step_frame(&mut self) -> Result<(), String> {
        let mut ix = 0.0f32;
        let mut iy = 0.0f32;
        if !self.paused {
            if self.held_keys.contains("A") || self.held_keys.contains("Left") {
                ix -= 1.0;
            }
            if self.held_keys.contains("D") || self.held_keys.contains("Right") {
                ix += 1.0;
            }
            if self.held_keys.contains("W") || self.held_keys.contains("Up") {
                iy += 1.0;
            }
            if self.held_keys.contains("S") || self.held_keys.contains("Down") {
                iy -= 1.0;
            }
            let pressed = self.held_keys.contains("Space") || self.held_keys.contains("E");
            let edge = self.lane.sample_edge(pressed)?;
            self.lane.tick(TickInput {
                space: 2,
                x: ix,
                y: iy,
                pressed,
                dt: DT,
            })?;
            if edge {
                let _ = self.lane.interact()?;
            }
        }
        let st = self.lane.state()?;
        if let Some(host) = self.host.as_mut() {
            let _ = step_gpu_host(host, &st)?;
            if let Some(target) = self.target.as_mut() {
                host.frame(Some(target)).map_err(|e| format!("present: {e}"))?;
            }
        }
        self.frames_done += 1;
        Ok(())
    }
}

impl ApplicationHandler for WindowApp {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title(format!("国风种田首切片 ({})", self.lane.backend()))
            .with_inner_size(winit::dpi::LogicalSize::new(960, 720));
        let win = match event_loop.create_window(attrs) {
            Ok(w) => Arc::new(w),
            Err(e) => {
                self.error = Some(format!("create_window: {e}"));
                event_loop.exit();
                return;
            }
        };
        let rows = self.lane.rows();
        let mut host = match init_gpu_host(&self.project, &rows, &self.scratch) {
            Ok(h) => h.0,
            Err(e) => {
                self.error = Some(e);
                event_loop.exit();
                return;
            }
        };
        if let Some(p) = host.play.as_mut() {
            p.input.focus(2);
        }
        let size = win.inner_size();
        host.resize(size.width, size.height);
        let target = match WindowTarget::new(host.rt.gpu(), Arc::clone(&win), size.width, size.height) {
            Ok(t) => t,
            Err(e) => {
                self.error = Some(format!("WindowTarget: {e:?}"));
                event_loop.exit();
                return;
            }
        };
        host.rt.set_window_format(target.format());
        self.host = Some(host);
        self.target = Some(target);
        self.window = Some(win);
        if let Some(w) = &self.window {
            w.request_redraw();
        }
    }

    fn window_event(
        &mut self,
        event_loop: &ActiveEventLoop,
        _window_id: WindowId,
        event: WindowEvent,
    ) {
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::Focused(false) => {
                self.held_keys.clear();
                let _ = self.lane.clear_latch();
            }
            WindowEvent::KeyboardInput { event, .. } => {
                let down = event.state == ElementState::Pressed;
                let key_name = match &event.logical_key {
                    WKey::Named(NamedKey::Escape) if down => {
                        event_loop.exit();
                        return;
                    }
                    WKey::Named(NamedKey::F5) if down && !event.repeat => {
                        if save_io::save_atomic(&*self.lane, &self.save_path).is_ok() {
                            self.save_count += 1;
                        }
                        return;
                    }
                    WKey::Named(NamedKey::F9) if down && !event.repeat => {
                        if save_io::load_verified(&mut *self.lane, &self.save_path).is_ok() {
                            self.load_count += 1;
                        }
                        return;
                    }
                    WKey::Named(NamedKey::ArrowLeft) => Some("Left"),
                    WKey::Named(NamedKey::ArrowRight) => Some("Right"),
                    WKey::Named(NamedKey::ArrowUp) => Some("Up"),
                    WKey::Named(NamedKey::ArrowDown) => Some("Down"),
                    WKey::Named(NamedKey::Space) => Some("Space"),
                    WKey::Character(s) => match s.as_str() {
                        "a" | "A" => Some("A"),
                        "d" | "D" => Some("D"),
                        "w" | "W" => Some("W"),
                        "s" | "S" => Some("S"),
                        "e" | "E" => Some("E"),
                        "p" | "P" if down && !event.repeat => {
                            self.paused = !self.paused;
                            let _ = self.lane.clear_latch();
                            None
                        }
                        _ => None,
                    },
                    _ => None,
                };
                if let Some(k) = key_name {
                    if down {
                        if !event.repeat {
                            self.held_keys.insert(k.to_string());
                        }
                    } else {
                        self.held_keys.remove(k);
                    }
                }
            }
            WindowEvent::RedrawRequested => {
                if let Err(e) = self.step_frame() {
                    self.error = Some(e);
                    event_loop.exit();
                    return;
                }
                if let Some(limit) = self.max_frames {
                    if self.frames_done >= limit {
                        event_loop.exit();
                    }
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

fn run_window(
    lane: Box<dyn Lane>,
    project: PathBuf,
    save_path: PathBuf,
    max_frames: Option<usize>,
    qa_report: Option<PathBuf>,
    scratch: PathBuf,
) -> Result<Json, String> {
    let backend = lane.backend().to_string();
    let identity = lane.identity();
    let event_loop = EventLoop::new().map_err(|e| format!("EventLoop: {e}"))?;
    event_loop.set_control_flow(ControlFlow::Poll);
    let mut app = WindowApp {
        project,
        lane,
        save_path,
        max_frames,
        scratch,
        host: None,
        window: None,
        target: None,
        frames_done: 0,
        paused: false,
        held_keys: BTreeSet::new(),
        save_count: 0,
        load_count: 0,
        error: None,
    };
    event_loop
        .run_app(&mut app)
        .map_err(|e| format!("run_app: {e}"))?;
    if let Some(err) = app.error {
        return Err(err);
    }
    let final_state = app.lane.state()?;
    let report = json!({
        "ok": true,
        "backend": backend,
        "input_hash": identity,
        "frames": app.frames_done,
        "save_count": app.save_count,
        "load_count": app.load_count,
        "final_state": final_state,
    });
    if let Some(p) = qa_report {
        if let Some(parent) = p.parent() {
            fs::create_dir_all(parent).map_err(|e| e.to_string())?;
        }
        fs::write(&p, serde_json::to_vec_pretty(&report).map_err(|e| e.to_string())?)
            .map_err(|e| format!("write qa_report: {e}"))?;
    }
    Ok(report)
}

fn run_portable(args: &[String]) -> Result<Json, String> {
    let exe_dir = std::env::current_exe()
        .map_err(|e| e.to_string())?
        .parent()
        .ok_or("missing exe parent")?
        .to_path_buf();
    let pj_path = exe_dir.join("player.json");
    let pj_raw = fs::read_to_string(&pj_path)
        .map_err(|e| format!("read {}: {e}", pj_path.display()))?;
    let pj: Json = serde_json::from_str(&pj_raw)
        .map_err(|e| format!("parse player.json: {e}"))?;
    if pj["schema"].as_str() != Some("age-farming-player/1") {
        return Err(format!("invalid player.json schema: {:?}", pj["schema"]));
    }
    let project_rel = pj["project"].as_str().unwrap_or("data/project");
    let project = exe_dir.join(project_rel);
    let (backend, prebuilt_rel) = if let Some(p) = pj["a2r_modules"].as_str() {
        ("a2r", p)
    } else if let Some(p) = pj["ac_modules"].as_str() {
        ("ac", p)
    } else {
        return Err("portable player.json must declare a2r_modules or ac_modules (no AV fallback)".into());
    };
    let prebuilt = exe_dir.join(prebuilt_rel);

    let mut frames = None;
    let mut qa_report = None;
    let mut user_data_dir = None;
    let mut save_path = None;
    let mut i = 0;
    while i < args.len() {
        match args[i].as_str() {
            "--portable" | "--qa" => i += 1,
            "--frames" => {
                frames = Some(args[i + 1].parse().map_err(|e| format!("--frames: {e}"))?);
                i += 2;
            }
            "--qa-report" => {
                qa_report = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--user-data-dir" => {
                user_data_dir = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--save-path" => {
                save_path = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            other => return Err(format!("unknown portable arg {other:?}")),
        }
    }

    let data_dir = user_data_dir.unwrap_or_else(|| {
        std::env::var_os("APPDATA")
            .map(PathBuf::from)
            .unwrap_or_else(|| exe_dir.clone())
            .join("farming")
    });
    fs::create_dir_all(&data_dir).map_err(|e| format!("create user_data_dir: {e}"))?;
    let save_file = save_path.unwrap_or_else(|| data_dir.join("save-v1.json"));
    let scratch = data_dir.join("scratch");
    fs::create_dir_all(&scratch).map_err(|e| format!("create scratch: {e}"))?;

    let mut lane = open_lane(backend, &project, Some(&prebuilt))?;
    lane.atlas_bytes()?;
    let report = run_window(lane, project, save_file, frames, qa_report, scratch)?;
    let _ = fs::write(
        data_dir.join("player-log.txt"),
        serde_json::to_string_pretty(&report).unwrap_or_default(),
    );
    Ok(report)
}

fn dispatch_cli(args: &[String]) -> Result<Json, String> {
    if args.is_empty()
        || args[0].starts_with("--")
    {
        return run_portable(args);
    }
    let cmd = args[0].as_str();
    let mut backend = "av".to_string();
    let mut project: Option<PathBuf> = None;
    let mut prebuilt: Option<PathBuf> = None;
    let mut out: Option<PathBuf> = None;
    let mut script: Option<PathBuf> = None;
    let mut os_keys: Option<PathBuf> = None;
    let mut frames: Option<usize> = None;
    let mut use_gpu = false;
    let mut capture_dir: Option<PathBuf> = None;
    let mut save_path: Option<PathBuf> = None;
    let mut qa_report: Option<PathBuf> = None;
    let mut scratch: Option<PathBuf> = None;

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--backend" => {
                backend = args[i + 1].clone();
                i += 2;
            }
            "--project" => {
                project = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--prebuilt" => {
                prebuilt = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--out" => {
                out = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--script" => {
                script = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--os-keys" => {
                os_keys = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--frames" => {
                frames = Some(args[i + 1].parse().map_err(|e| format!("--frames: {e}"))?);
                i += 2;
            }
            "--gpu" => {
                use_gpu = true;
                i += 1;
            }
            "--capture-dir" => {
                capture_dir = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--save-path" => {
                save_path = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--qa-report" => {
                qa_report = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            "--scratch" => {
                scratch = Some(PathBuf::from(&args[i + 1]));
                i += 2;
            }
            other => return Err(format!("unknown arg {other:?}")),
        }
    }

    let project = project.ok_or("--project <dir> is required")?;
    if cmd == "prepare" {
        let out_dir = out.ok_or("--out <dir> is required for prepare")?;
        let sources = Sources::load(&project)?;
        return match backend.as_str() {
            "ac" => lane_ac::prepare(&project, &sources, &out_dir),
            "a2r" => lane_a2r::prepare(&project, &sources, &out_dir),
            other => Err(format!("prepare only supports ac|a2r, got {other:?}")),
        };
    }

    let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
    let scratch_dir = scratch.unwrap_or_else(|| std::env::temp_dir().join("age-farming-scratch"));
    match cmd {
        "check" => cmd_check(&mut *lane, &project),
        "controls" => lane.controls(),
        "run" => cmd_run(
            &mut *lane,
            &project,
            script.as_deref(),
            os_keys.as_deref(),
            frames,
            use_gpu,
            capture_dir.as_deref(),
            save_path.as_deref(),
            &scratch_dir,
        ),
        "window" => {
            let save = save_path.unwrap_or_else(|| scratch_dir.join("window-save-v1.json"));
            run_window(lane, project, save, frames, qa_report, scratch_dir)
        }
        other => Err(format!("unknown subcommand {other:?}")),
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match dispatch_cli(&args) {
        Ok(val) => {
            println!(
                "{}",
                serde_json::to_string_pretty(&val).unwrap_or_else(|_| "{}".into())
            );
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("error: {e}");
            ExitCode::from(1)
        }
    }
}
