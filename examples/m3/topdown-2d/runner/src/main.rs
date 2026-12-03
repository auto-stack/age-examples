//! PLAN-023 thin launcher for examples/m3/topdown-2d (zero gameplay logic).
//!
//! One author source in `src/`, three delivered backends behind the same
//! [`Lane`] contract (see `lane.rs`):
//!   av  : `compile_age_package_with_scenario` + `AgeGfxSession` + `NeutralGfxHost`
//!   ac  : precompiled `ac.mod/1` machine modules + `AcAssetGuest`
//!   a2r : `ace-a2x-rust` -> `rustc` cdylib (`a2r.mod/1`) + `A2rAssetGuest`
//! Presentation goes through `Host`/`Play` (`gpu.rs`): it writes the
//! Auto-computed position and frame only. The host schedules `RouteTouch`;
//! the routing decision is author-face (`instance.dispatch` in `main.at`).
//!
//! Subcommands (all take `--backend av|ac|a2r`, default av):
//!   prepare  --project <dir> --out <dir>            (ac/a2r explicit precompile)
//!   check    --project <dir>
//!   run      --project <dir> [--script <json>] [--os-keys <json>] [--frames <N>]
//!            [--gpu] [--capture-dir <dir>] [--scratch <dir>]
//!   controls --project <dir>
//!   window   --project <dir> [--frames <N>] [--scratch <dir>]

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

use agp::renderer::target::WindowTarget;
use autographics_auto_driver::{
    authoring::{
        host::Host,
        play::{Action, Key},
    },
};
use gpu::{
    decode_png, init_gpu_host, layer_name, measure_sprite, screen_of, step_gpu_host, tile_colors,
};
use serde_json::{json, Value as Json};
use sha2::{Digest, Sha256};
use winit::{
    application::ApplicationHandler,
    event::{ElementState, WindowEvent},
    event_loop::{ActiveEventLoop, ControlFlow, EventLoop},
    keyboard::{Key as WKey, NamedKey},
    window::{Window, WindowId},
};

use lane::{Lane, Sources, TickInput, TickObs, PLAYER_ROW};

fn sha256_hex(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn open_lane(backend: &str, project: &Path, prebuilt_root: Option<&Path>) -> Result<Box<dyn Lane>, String> {
    match backend {
        "av" => Ok(Box::new(lane_av::AvLane::new(project)?)),
        "ac" | "a2r" => {
            let root = prebuilt_root.ok_or("--prebuilt <dir> is required for --backend ac|a2r")?;
            let sources = Sources::load(project)?;
            if backend == "ac" {
                Ok(Box::new(lane_ac::AcLane::open(project, sources, root)?))
            } else {
                Ok(Box::new(lane_a2r::A2rLane::open(project, sources, root)?))
            }
        }
        other => Err(format!("age-topdown2d.backend-unknown: {other:?}")),
    }
}

// ------------------------------- Subcommands --------------------------------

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
        "Space" | "Toggle" => Ok(Key::Toggle),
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
    scratch: &Path,
) -> Result<Json, String> {
    let backend = lane.backend();
    let identity = lane.identity();
    let rows = lane.rows();

    // Validate atlas on startup (bad/missing atlas fails closed via image2d.png).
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

    let mut touches: Vec<Json> = Vec::new();
    let mut trace: Vec<Json> = Vec::new();
    if let Some((host, _, _, _)) = gpu_bundle.as_mut() {
        if let Some(p) = host.play.as_mut() {
            p.input.focus(2);
        }
    }

    for (idx, step) in steps.iter().enumerate() {
        let tick_num = idx + 1;
        let (ix, iy, interact, sampled_space) = if os_keys_path.is_some() {
            let (host, _, _, _) = gpu_bundle.as_mut().ok_or("gpu host required for os-keys")?;
            let paused = step.get("pause").and_then(Json::as_bool).unwrap_or(false);
            if paused {
                host.pause_play("");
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
            (
                action.x as f32,
                action.y as f32,
                step.get("interact").and_then(Json::as_bool).unwrap_or(false),
                action.space,
            )
        } else {
            let ix = step.get("ix").and_then(Json::as_f64).unwrap_or(0.0) as f32;
            let iy = step.get("iy").and_then(Json::as_f64).unwrap_or(0.0) as f32;
            let interact = step.get("interact").and_then(Json::as_bool).unwrap_or(false);
            (ix, iy, interact, 2)
        };

        let obs = lane.tick(TickInput { space: sampled_space, x: ix, y: iy })?;
        let last_node = obs.last_node;
        let credits = obs.credits;
        let (pos, sweep, segment, publishes, frame_ord, frame_flip) = {
            let g = obs.gfx.borrow();
            let last = g.frames().last();
            (
                g.row(PLAYER_ROW).ok_or("missing player row")?.world,
                g.last_sweep(),
                g.last_segment(),
                g.publishes().len(),
                last.map(|f| f.ordinal).unwrap_or(0),
                last.map(|f| f.flip).unwrap_or(0),
            )
        };
        let fx = (frame_ord % 4) * 32;
        let fy = (frame_ord / 4) * 32;

        // Host schedules the author's `on RouteTouch`; the Auto source decides
        // whether the segment hit a Lantern row and calls instance.dispatch.
        if interact {
            lane.route_touch()?;
            touches.push(json!({"tick": tick_num, "last_node": last_node}));
        }

        let want_capture = use_gpu && step.get("capture").and_then(Json::as_bool).unwrap_or(true);
        let gpu_info = if use_gpu {
            let (host, aw, _ah, atlas_rgba) = gpu_bundle.as_mut().ok_or("gpu missing")?;
            let render_tick = step_gpu_host(host, pos[0], pos[1], fx, fy)?;
            if want_capture {
                let (png_sha, bytes, w, h) = host
                    .rt
                    .capture(host.two, &format!("topdown-f{tick_num}"))
                    .ok_or("gpu capture failed")?;
                if let Some(dir) = capture_dir {
                    fs::write(dir.join(format!("frame-{tick_num:03}.png")), &bytes)
                        .map_err(|e| format!("write png: {e}"))?;
                }
                let (iw, ih, rgba) = decode_png(&bytes)?;
                let proj = screen_of(host, glam::Vec2::new(pos[0], pos[1]))?;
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
            "interact": interact,
            "x": pos[0],
            "y": pos[1],
            "last_node": last_node,
            "credits": credits,
            "frame_ord": frame_ord,
            "frame_flip": frame_flip,
            "frame_x": fx,
            "frame_y": fy,
            "publishes": publishes,
            "sweep": sweep.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t, "start_overlap": s.start_overlap})),
            "segment": segment.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t})),
            "gpu": gpu_info
        }));
    }

    let lantern_hits = lane.lantern_hits()?;
    Ok(json!({
        "ok": true,
        "backend": backend,
        "input_hash": identity,
        "identity_kind": if backend == "av" { "package input hash" } else { "module sha256" },
        "ticks": trace.len(),
        "touches_dispatched": touches,
        "lantern_hits": lantern_hits,
        "trace": trace
    }))
}

fn cmd_controls(lane: &mut dyn Lane) -> Result<Json, String> {
    lane.controls()
}

// --------------------------- Live winit Window ------------------------------

struct WindowApp {
    project: PathBuf,
    scratch: PathBuf,
    limit: Option<usize>,
    initial_rows: Vec<lane::HostRow2>,
    lane: Box<dyn Lane>,
    gpu: Option<Host>,
    window: Option<Arc<Window>>,
    target: Option<WindowTarget>,
    frames: usize,
    last_pos: [f32; 2],
    last_frame: (i32, i32),
    last_credits: u32,
    error: Option<String>,
}

impl WindowApp {
    fn step(&mut self, event_loop: &ActiveEventLoop) {
        let Some(gpu) = self.gpu.as_mut() else { return };
        let Some(target) = self.target.as_mut() else { return };
        let action = gpu
            .play
            .as_mut()
            .map(|p| p.input.sample())
            .unwrap_or(Action { space: 2, x: 0, y: 0, toggle: false });
        let obs: TickObs = match self.lane.tick(TickInput { space: action.space, x: action.x as f32, y: action.y as f32 }) {
            Ok(o) => o,
            Err(e) => {
                self.error = Some(e);
                event_loop.exit();
                return;
            }
        };
        let (pos, frame_ord) = {
            let g = obs.gfx.borrow();
            (g.row(PLAYER_ROW).map(|r| r.world).unwrap_or([0.0, 0.0]), g.frames().last().map(|f| f.ordinal).unwrap_or(0))
        };
        let (fx, fy) = ((frame_ord % 4) * 32, (frame_ord / 4) * 32);
        self.last_pos = pos;
        self.last_frame = (fx, fy);
        self.last_credits = obs.credits;
        if let Err(e) = step_gpu_host(gpu, pos[0], pos[1], fx, fy) {
            self.error = Some(e);
            event_loop.exit();
            return;
        }
        if let Err(e) = gpu.frame(Some(target)) {
            self.error = Some(format!("present: {e}"));
            event_loop.exit();
            return;
        }
        self.frames += 1;
        if self.limit.is_some_and(|limit| self.frames >= limit) {
            event_loop.exit();
            return;
        }
        if let Some(w) = &self.window {
            w.request_redraw();
        }
    }
}

impl ApplicationHandler for WindowApp {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title(format!("AGE M2 Topdown-2D ({})", self.lane.backend().to_uppercase()))
            .with_inner_size(winit::dpi::LogicalSize::new(800.0, 380.0));
        let window = match event_loop.create_window(attrs) {
            Ok(w) => Arc::new(w),
            Err(e) => {
                self.error = Some(format!("create_window: {e}"));
                event_loop.exit();
                return;
            }
        };
        let mut gpu = match init_gpu_host(&self.project, &self.initial_rows, &self.scratch) {
            Ok(g) => g.0,
            Err(e) => {
                self.error = Some(e);
                event_loop.exit();
                return;
            }
        };
        if let Some(p) = gpu.play.as_mut() {
            p.input.focus(2);
        }
        let size = window.inner_size();
        gpu.resize(size.width, size.height);
        let target = match WindowTarget::new(gpu.rt.gpu(), window.clone(), size.width, size.height) {
            Ok(t) => t,
            Err(e) => {
                self.error = Some(format!("WindowTarget: {e:?}"));
                event_loop.exit();
                return;
            }
        };
        gpu.rt.set_window_format(target.format());
        self.window = Some(window);
        self.gpu = Some(gpu);
        self.target = Some(target);
        if let Some(w) = &self.window {
            w.request_redraw();
        }
    }

    fn window_event(&mut self, event_loop: &ActiveEventLoop, _id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => event_loop.exit(),
            WindowEvent::Resized(size) => {
                if let Some(gpu) = self.gpu.as_mut() {
                    gpu.resize(size.width, size.height);
                    if let Some(t) = self.target.as_mut() {
                        if let Err(error) = t.handle_resize(gpu.rt.gpu(), size.width, size.height) {
                            self.error = Some(format!("handle_resize: {error:?}"));
                            event_loop.exit();
                        }
                    }
                }
            }
            WindowEvent::KeyboardInput { event, .. } => {
                let down = event.state == ElementState::Pressed;
                match event.logical_key {
                    WKey::Named(NamedKey::Escape) if down => {
                        event_loop.exit();
                        return;
                    }
                    WKey::Character(ref s) if down && s.eq_ignore_ascii_case("r") => {
                        if let Err(e) = self.lane.reset() {
                            self.error = Some(e);
                            event_loop.exit();
                        }
                        return;
                    }
                    _ => {}
                }
                let mapped = match event.logical_key {
                    WKey::Named(NamedKey::ArrowLeft) => Some(Key::Left),
                    WKey::Named(NamedKey::ArrowRight) => Some(Key::Right),
                    WKey::Named(NamedKey::ArrowUp) => Some(Key::Up),
                    WKey::Named(NamedKey::ArrowDown) => Some(Key::Down),
                    WKey::Character(ref s) if s.eq_ignore_ascii_case("a") => Some(Key::Left),
                    WKey::Character(ref s) if s.eq_ignore_ascii_case("d") => Some(Key::Right),
                    WKey::Character(ref s) if s.eq_ignore_ascii_case("w") => Some(Key::Up),
                    WKey::Character(ref s) if s.eq_ignore_ascii_case("s") => Some(Key::Down),
                    WKey::Named(NamedKey::Space) => Some(Key::Toggle),
                    _ => None,
                };
                if let (Some(k), Some(gpu)) = (mapped, self.gpu.as_mut()) {
                    if let Some(p) = gpu.play.as_mut() {
                        p.input.key(k, down, event.repeat);
                    }
                }
            }
            WindowEvent::RedrawRequested => self.step(event_loop),
            _ => {}
        }
    }
}

fn cmd_window(lane: Box<dyn Lane>, limit: Option<usize>, project: &Path, scratch: &Path) -> Result<Json, String> {
    let backend = lane.backend();
    let rows = lane.rows();
    let mut app = WindowApp {
        project: project.to_path_buf(),
        scratch: scratch.to_path_buf(),
        limit,
        initial_rows: rows,
        lane,
        gpu: None,
        window: None,
        target: None,
        frames: 0,
        last_pos: [0.0, 0.0],
        last_frame: (0, 0),
        last_credits: 0,
        error: None,
    };
    let event_loop = EventLoop::new().map_err(|e| format!("EventLoop: {e}"))?;
    event_loop.set_control_flow(ControlFlow::Poll);
    event_loop
        .run_app(&mut app)
        .map_err(|e| format!("run_app: {e}"))?;
    if let Some(err) = app.error {
        return Err(err);
    }
    Ok(json!({
        "ok": true,
        "backend": backend,
        "mode": "window",
        "frames": app.frames,
        "last_pos": app.last_pos,
        "last_frame": [app.last_frame.0, app.last_frame.1],
        "last_credits": app.last_credits
    }))
}

// ---------------------------------- CLI -------------------------------------

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    let Some(cmd) = args.first().map(String::as_str) else {
        eprintln!("usage: age-topdown2d-runner <prepare|check|run|controls|window> --project <dir> [--backend av|ac|a2r] [options]");
        return ExitCode::from(2);
    };
    let get = |flag: &str| -> Option<String> {
        args.iter().position(|a| a == flag).and_then(|i| args.get(i + 1)).cloned()
    };
    let has = |flag: &str| args.iter().any(|a| a == flag);

    let outcome = run_cmd(cmd, &args, get, has);
    match outcome {
        Ok(val) => {
            let text = serde_json::to_string_pretty(&val).unwrap_or_else(|_| "{}".into());
            println!("{text}");
            ExitCode::SUCCESS
        }
        Err(err) => {
            eprintln!("error: {err}");
            ExitCode::FAILURE
        }
    }
}

fn run_cmd(
    cmd: &str,
    args: &[String],
    get: impl Fn(&str) -> Option<String>,
    has: impl Fn(&str) -> bool,
) -> Result<Json, String> {
    let _ = args;
    let project = PathBuf::from(get("--project").ok_or("--project <dir> is required")?)
        .canonicalize()
        .map_err(|e| format!("--project: {e}"))?;
    let backend = get("--backend").unwrap_or_else(|| "av".into());
    let prebuilt = get("--prebuilt").map(PathBuf::from);
    let scratch = get("--scratch")
        .map(PathBuf::from)
        .unwrap_or_else(|| std::env::temp_dir().join("plan023-topdown2d-scratch"));
    let _ = fs::create_dir_all(&scratch);

    let result = match cmd {
        "prepare" => {
            let out = PathBuf::from(get("--out").ok_or("--out <dir> is required")?)
                .canonicalize()
                .map_err(|e| format!("--out: {e}"))?;
            let sources = Sources::load(&project)?;
            match backend.as_str() {
                "ac" => lane_ac::prepare(&project, &sources, &out),
                "a2r" => lane_a2r::prepare(&project, &sources, &out),
                other => Err(format!("age-topdown2d.backend-unsupported: prepare is for ac/a2r, got {other:?}")),
            }
        }
        "check" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_check(&mut *lane, &project)
        }
        "run" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_run(
                &mut *lane,
                &project,
                get("--script").as_deref().map(Path::new),
                get("--os-keys").as_deref().map(Path::new),
                get("--frames").and_then(|s| s.parse().ok()),
                has("--gpu"),
                get("--capture-dir").as_deref().map(Path::new),
                &scratch,
            )
        }
        "controls" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_controls(&mut *lane)
        }
        "window" => {
            let lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            cmd_window(lane, get("--frames").and_then(|s| s.parse().ok()), &project, &scratch)
        }
        other => Err(format!("age-topdown2d.subcommand-unknown: {other:?}")),
    };
    // `--report` mirrors the JSON to a file (kept for scripted verification).
    if let Ok(val) = &result {
        if let Some(rp) = get("--report") {
            let rp = PathBuf::from(rp);
            if let Some(parent) = rp.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let text = serde_json::to_string_pretty(val).unwrap_or_else(|_| "{}".into());
            fs::write(&rp, format!("{text}\n")).map_err(|e| format!("write report {}: {e}", rp.display()))?;
        }
    }
    result
}
