//! PLAN-021 示例级真实窗口验收（054 v2 / metadata 驱动宿主）：
//! 未修改的 054 交付 `MixedRegionsHost` 上打开真实 OS 窗口，posted 注入走
//! CompositionInput→Iced→Session 全链，验证：UI 按钮→Auto→2D/3D、两区域
//! 回传与互斥、两个同定义组件实例隔离、条件卸载/重挂（区域级、代次、另一
//! 实例保持）、真实窗口 resize 后按重读布局继续路由、空闲零 Tick、显式
//! step=N Tick、Stop/新 Run 拒绝旧代事件。报告 JSON 写
//! `--report <dir>/ag021-regions-window.json`，pass 才 exit 0。
//!
//! posted = WM_MOUSEMOVE/LBUTTONDOWN 直投（049/054 先例）；真实 native
//! SendInput/焦点捕获/DPI 真切换是手工/授权门，不在本自动链冒充。
//!
//! Usage: mixed_regions_window --ui <ui.json> --world <world.at> [--probe]
//!        [--report <dir>] [--check]
use agp::host::iced_surface_probe as probe;
use agp::renderer::{GpuDevice, WindowTarget};
use autographics_auto_driver::node_mixed_regions::MixedRegionsUiApp;
use autographics_auto_driver::node_mixed_regions_host::MixedRegionsHost;
use autographics_auto_driver::node_ui::PlatformKey;
use std::path::PathBuf;
use std::sync::Arc;
use std::time::Instant;
use winit::application::ApplicationHandler;
use winit::dpi::LogicalSize;
use winit::event::{ElementState, MouseButton, WindowEvent};
use winit::event_loop::{ActiveEventLoop, ControlFlow, EventLoop};
use winit::window::{Window, WindowId};

const TITLE: &str = "AGE PLAN-021 regions showcase";
const LOGICAL: [f32; 2] = [480.0, 560.0];
const REG2: &str = "Showcase#layer2d";
const REG3: &str = "Showcase#layer3d";
const DIAL_A: &str = "Showcase/pair/a#dial";
const DIAL_B: &str = "Showcase/pair/b#dial";
const TOGGLE: &str = "Showcase/pair#toggle";

#[derive(Default, Clone)]
struct Snapshot {
    scale: f32,
    root_texts: Vec<String>,
    a_texts: Vec<String>,
    b_texts: Vec<String>,
    pair_texts: Vec<String>,
    active_keys: Vec<String>,
    active_count: usize,
    reg2_bounds: [f32; 4],
    reg3_bounds: [f32; 4],
    epoch_a: Option<u64>,
    epoch_b: Option<u64>,
    orbit_x: f32,
    stale: usize,
    clicks_after_run: String,
}

struct App {
    probe: bool,
    report: PathBuf,
    ui_path: String,
    world_path: String,
    logical: [f32; 2],
    window: Option<Arc<Window>>,
    target: Option<WindowTarget>,
    host: Option<MixedRegionsHost>,
    cursor_px: [f32; 2],
    frames: u64,
    started: Instant,
    phase: usize,
    posted_clicks: u32,
    resize_requested: bool,
    resize_applied: bool,
    resize_clicked: bool,
    passed: bool,
    stale: usize,
    clicks_after_run: String,
    start: Snapshot,
    hidden: Snapshot,
    remounted: Snapshot,
    resized: Snapshot,
    steps: Snapshot,
    marks: Vec<(String, u64)>,
    trace: Vec<String>,
    last_phase: usize,
}

impl App {
    fn new(probe: bool, ui: String, world: String, report: PathBuf) -> Self {
        Self {
            probe,
            report,
            ui_path: ui,
            world_path: world,
            logical: LOGICAL,
            window: None,
            target: None,
            host: None,
            cursor_px: [-1.0, -1.0],
            frames: 0,
            started: Instant::now(),
            phase: 0,
            posted_clicks: 0,
            resize_requested: false,
            resize_applied: false,
            resize_clicked: false,
            passed: false,
            stale: 0,
            clicks_after_run: String::new(),
            start: Snapshot::default(),
            hidden: Snapshot::default(),
            remounted: Snapshot::default(),
            resized: Snapshot::default(),
            steps: Snapshot::default(),
            marks: Vec::new(),
            trace: Vec::new(),
            last_phase: usize::MAX,
        }
    }

    fn scale(&self) -> f32 {
        self.window.as_ref().map(|w| w.scale_factor() as f32).unwrap_or(1.0)
    }

    fn bounds_px(&mut self, key: &str) -> Option<(f32, f32)> {
        let scale = self.scale();
        let host = self.host.as_mut()?;
        let r = host.widget_bounds(key)?;
        Some(((r.x + r.w / 2.0) * scale, (r.y + r.h / 2.0) * scale))
    }

    fn rect4(&mut self, key: &str) -> [f32; 4] {
        self.host
            .as_mut()
            .and_then(|h| h.widget_bounds(key))
            .map(|r| [r.x, r.y, r.w, r.h])
            .unwrap_or([0.0; 4])
    }

    fn row_texts(&mut self, path: &str) -> Vec<String> {
        let idx = self.host.as_mut().and_then(|h| h.app().ui.instance_index(path));
        match (idx, self.host.as_mut()) {
            (Some(i), Some(h)) => h.app().ui.texts(i).to_vec(),
            _ => Vec::new(),
        }
    }

    fn snapshot(&mut self) -> Snapshot {
        let (root_texts, a_texts, b_texts, pair_texts, active_keys, active_count, epoch_a, epoch_b, orbit_x) =
            match self.host.as_mut() {
                Some(h) => {
                    let mut keys = h.active_keys();
                    keys.sort();
                    let ea = h.region_epoch(DIAL_A);
                    let eb = h.region_epoch(DIAL_B);
                    let orbit = h
                        .app()
                        .scene_state()
                        .iter()
                        .find(|s| s.path == "Showcase" && s.name == "layer2d")
                        .and_then(|s| {
                            s.elems.iter().find_map(|e| match e {
                                autographics_auto_driver::node_mixed::SceneElemState::Circle {
                                    name,
                                    x,
                                    ..
                                } if name == "orbit" => Some(*x),
                                _ => None,
                            })
                        })
                        .unwrap_or(-1.0);
                    let ac = h.active_count();
                    (h.app().ui.texts(0).to_vec(), Vec::<String>::new(), Vec::<String>::new(), Vec::<String>::new(), keys, ac, ea, eb, orbit)
                }
                None => (Vec::new(), Vec::new(), Vec::new(), Vec::new(), Vec::new(), 0, None, None, -1.0),
            };
        let a_texts = self.row_texts("Showcase/pair/a");
        let b_texts = self.row_texts("Showcase/pair/b");
        let pair_texts = self.row_texts("Showcase/pair");
        let reg2 = self.rect4(REG2);
        let reg3 = self.rect4(REG3);
        Snapshot {
            scale: self.scale(),
            root_texts,
            a_texts,
            b_texts,
            pair_texts,
            active_keys,
            active_count,
            reg2_bounds: reg2,
            reg3_bounds: reg3,
            epoch_a,
            epoch_b,
            orbit_x,
            stale: 0,
            clicks_after_run: String::new(),
        }
    }

    fn post_click(&mut self, key: &str) -> bool {
        if let Some(px) = self.bounds_px(key) {
            probe::os_click_client_once(TITLE, px, true);
            self.posted_clicks += 1;
            self.marks.push((key.to_string(), self.frames));
            true
        } else {
            false
        }
    }

    fn finish(&mut self, e: &ActiveEventLoop) {
        let start = self.start.clone();
        let hidden = self.hidden.clone();
        let remounted = self.remounted.clone();
        let resized = self.resized.clone();
        let steps = self.steps.clone();
        let count = remounted.root_texts.first().cloned().unwrap_or_default();
        let clicks = resized.root_texts.get(1).cloned().unwrap_or_default();
        let a_hidden = hidden.a_texts.get(1).cloned().unwrap_or_default();
        let a_after = remounted.a_texts.get(1).cloned().unwrap_or_default();
        let b_after = remounted.b_texts.get(1).cloned().unwrap_or_default();
        let hidden_ok = hidden.active_count == 3
            && !hidden.active_keys.iter().any(|k| k == DIAL_A)
            && hidden.active_keys.iter().any(|k| k == DIAL_B);
        let remount_ok = remounted.epoch_a.is_some()
            && remounted.epoch_a != hidden.epoch_a
            && remounted.active_keys.iter().any(|k| k == DIAL_A);
        let idle_ok = {
            let s = self.marks.iter().find(|(n, _)| n == "idle_start");
            let e2 = self.marks.iter().find(|(n, _)| n == "idle_end");
            matches!((s, e2), (Some((_, a)), Some((_, b))) if a == b)
        };
        let steps_ok = steps.orbit_x == 5.0;
        let stale_ok = self.stale == 1;
        let resize_ok = self.resize_applied
            && self.resize_clicked
            && resized.root_texts.get(1).cloned().unwrap_or_default() == "3";
        let passed = !self.probe
            || (count == "2"
                && clicks == "3"
                && a_hidden == "3"
                && a_after == "4"
                && b_after == "12"
                && hidden_ok
                && remount_ok
                && idle_ok
                && steps_ok
                && stale_ok
                && resize_ok
                && self.posted_clicks == 12);
        let report = serde_json::json!({
            "title": TITLE,
            "host_chain": "MixedRegionsHost (054 delivered metadata-driven assembly; unmodified engine code)",
            "os_channel": "posted (WM_MOUSEMOVE/LBUTTONDOWN direct injection; real native SendInput/focus/DPI-switch stays a manual/authorized gate)",
            "scale_factor": self.scale(),
            "posted_clicks": self.posted_clicks,
            "frames": self.frames,
            "start": {
                "texts": start.root_texts, "active_keys": start.active_keys, "active_count": start.active_count,
                "reg2_bounds": start.reg2_bounds, "reg3_bounds": start.reg3_bounds,
                "epoch_a": start.epoch_a, "epoch_b": start.epoch_b,
            },
            "mid": { "a_texts": hidden.a_texts, "b_texts": hidden.b_texts, "pair_texts": hidden.pair_texts },
            "hidden": {
                "active_keys": hidden.active_keys, "active_count": hidden.active_count,
                "epoch_a": hidden.epoch_a, "a_value": a_hidden,
            },
            "remounted": {
                "epoch_a": remounted.epoch_a, "active_count": remounted.active_count,
                "a_value": a_after, "b_value": b_after,
            },
            "resize": {
                "requested": self.resize_requested, "applied": self.resize_applied,
                "clicked_after_resize": self.resize_clicked,
                "bounds_before": hidden.reg2_bounds, "bounds_after": resized.reg2_bounds,
                "clicks_after_resize": resized.root_texts.get(1).cloned().unwrap_or_default(),
            },
            "count": count,
            "clicks": clicks,
            "idle_no_tick": idle_ok,
            "steps": { "n": 5, "orbit_x": steps.orbit_x, "ok": steps_ok },
            "new_run": { "stale_rejected": self.stale, "clicks_after_new_run": self.clicks_after_run.clone() },
            "callback_marks": self.marks,
            "trace": self.trace,
            "passed": passed,
        });
        std::fs::create_dir_all(&self.report).ok();
        std::fs::write(
            self.report.join("ag021-regions-window.json"),
            serde_json::to_string_pretty(&report).unwrap(),
        )
        .expect("report");
        eprintln!("AG021 REGIONS WINDOW report: {report}");
        self.passed = passed;
        if self.probe && !passed {
            eprintln!("AG021 REGIONS WINDOW probe FAILED");
        }
        e.exit();
    }

    fn run_phase(&mut self, e: &ActiveEventLoop) {
        if !self.probe {
            return;
        }
        let t = self.started.elapsed().as_millis();
        if self.phase != self.last_phase {
            let tx = self
                .host
                .as_mut()
                .map(|h| h.app().ui.texts(0).to_vec())
                .unwrap_or_default();
            self.trace.push(format!("phase={} t={} texts={tx:?}", self.phase, t));
            self.last_phase = self.phase;
        }
        match (self.phase, t) {
            (0, t) if t >= 1200 => {
                self.phase = 1;
                self.start = self.snapshot();
                self.marks.push(("start".into(), self.frames));
            }
            (1, t) if t >= 1800 => {
                self.phase = 2;
                self.post_click("Showcase#inc");
            }
            (2, t) if t >= 2400 => {
                self.phase = 3;
                self.post_click("Showcase#inc");
            }
            (3, t) if t >= 3000 => {
                self.phase = 4;
                self.post_click(REG2);
            }
            (4, t) if t >= 3600 => {
                self.phase = 5;
                self.post_click(REG3);
            }
            (5, t) if t >= 4200 => {
                self.phase = 6;
                self.post_click(DIAL_A);
            }
            (6, t) if t >= 4800 => {
                self.phase = 7;
                self.post_click("Showcase/pair/a#bump");
            }
            (7, t) if t >= 5100 => {
                self.phase = 8;
                self.post_click("Showcase/pair/a#bump");
            }
            (8, t) if t >= 5400 => {
                self.phase = 9;
                self.post_click("Showcase/pair/b#bump");
            }
            (9, t) if t >= 6000 => {
                self.phase = 10;
                self.post_click(TOGGLE);
            }
            (10, t) if t >= 6600 => {
                self.phase = 11;
                self.hidden = self.snapshot();
            }
            (11, t) if t >= 7200 => {
                self.phase = 12;
                self.post_click(TOGGLE);
            }
            (12, t) if t >= 7800 => {
                self.phase = 13;
                self.post_click(DIAL_A);
            }
            (13, t) if t >= 8400 => {
                self.phase = 14;
                self.remounted = self.snapshot();
                self.resize_requested = true;
                if let Some(w) = &self.window {
                    let _ = w.request_inner_size(LogicalSize::new(640.0, 640.0));
                }
            }
            (14, t) if t >= 9200 => {
                self.phase = 15;
                if self.resize_applied {
                    self.post_click(REG2);
                    self.resize_clicked = true;
                }
            }
            (15, t) if t >= 9800 => {
                self.phase = 16;
                self.resized = self.snapshot();
            }
            (16, t) if t >= 10200 => {
                self.phase = 17;
                let cb = self.callbacks();
                self.marks.push(("idle_start".into(), cb));
            }
            (17, t) if t >= 10800 => {
                self.phase = 18;
                let cb = self.callbacks();
                self.marks.push(("idle_end".into(), cb));
            }
            (18, t) if t >= 11400 => {
                self.phase = 19;
                if let Some(h) = self.host.as_mut() {
                    for _ in 0..5 {
                        let _ = h.step(1.0 / 60.0);
                    }
                }
            }
            (19, t) if t >= 12000 => {
                self.phase = 20;
                self.steps = self.snapshot();
                let mut stale = 0usize;
                let mut clicks = String::new();
                if let Some(h) = self.host.as_mut() {
                    let epoch = h.region_epoch(DIAL_B);
                    if let Some(epoch) = epoch {
                        let app = h.app();
                        if app.enqueue_region_click_at("Showcase/pair/b", "dial", epoch) {
                            app.start_run().expect("new run");
                            let rep = app.drain();
                            stale = rep.stale_rejected;
                            clicks = app.ui.texts(0).get(1).cloned().unwrap_or_default();
                        }
                    }
                    let _ = h.step(0.0);
                }
                self.stale = stale;
                self.clicks_after_run = clicks;
                self.finish(e);
            }
            _ => {}
        }
    }

    fn callbacks(&mut self) -> u64 {
        self.host.as_mut().map(|h| h.app().ui.callbacks).unwrap_or(0)
    }
}

impl ApplicationHandler for App {
    fn resumed(&mut self, e: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let window = Arc::new(
            e.create_window(
                Window::default_attributes()
                    .with_title(TITLE)
                    .with_inner_size(LogicalSize::new(self.logical[0], self.logical[1])),
            )
            .unwrap(),
        );
        let gpu = GpuDevice::new().unwrap();
        let size = window.inner_size();
        let target =
            WindowTarget::new(&gpu, window.clone(), size.width.max(1), size.height.max(1)).unwrap();
        let ui_json = std::fs::read_to_string(&self.ui_path).expect("ui.json");
        let world_at = std::fs::read_to_string(&self.world_path).expect("world.at");
        let app = MixedRegionsUiApp::new(&ui_json, &world_at, "plan021-window").expect("v2 app");
        let fmt = target.format();
        let host = MixedRegionsHost::new(gpu, app, self.logical, Some(fmt)).expect("v2 host");
        self.window = Some(window);
        self.target = Some(target);
        self.host = Some(host);
    }

    fn window_event(&mut self, e: &ActiveEventLoop, _id: WindowId, event: WindowEvent) {
        match event {
            WindowEvent::CloseRequested => self.finish(e),
            WindowEvent::Resized(size) => {
                if size.width > 0 && size.height > 0 {
                    let scale = self.scale();
                    let logical = [size.width as f32 / scale, size.height as f32 / scale];
                    if let Some(h) = self.host.as_mut() {
                        if let Some(t) = self.target.as_mut() {
                            let _ = t.handle_resize(h.rt.gpu(), size.width, size.height);
                        }
                        if h.resize(logical).is_ok() {
                            self.logical = logical;
                            self.resize_applied = true;
                        }
                    }
                }
            }
            WindowEvent::CursorMoved { position, .. } => {
                self.cursor_px = [position.x as f32, position.y as f32];
                let scale = self.scale();
                let logical = [position.x as f32 / scale, position.y as f32 / scale];
                if let Some(h) = self.host.as_mut() {
                    h.pointer_moved(logical);
                }
            }
            WindowEvent::MouseInput {
                state,
                button: MouseButton::Left,
                ..
            } => {
                let pressed = state == ElementState::Pressed;
                if self.cursor_px[0] < 0.0 {
                    return;
                }
                let scale = self.scale();
                let logical = [self.cursor_px[0] / scale, self.cursor_px[1] / scale];
                if let Some(h) = self.host.as_mut() {
                    if pressed {
                        h.pointer_pressed(logical);
                    } else {
                        h.pointer_released();
                    }
                }
            }
            WindowEvent::KeyboardInput { event, .. } => {
                if event.state == ElementState::Pressed {
                    use winit::keyboard::Key as WKey;
                    use winit::keyboard::NamedKey as WNamed;
                    let key = match &event.logical_key {
                        WKey::Named(WNamed::Tab) => Some(PlatformKey::Tab),
                        WKey::Named(WNamed::Enter) => Some(PlatformKey::Enter),
                        _ => None,
                    };
                    if let Some(k) = key {
                        if let Some(h) = self.host.as_mut() {
                            h.key(k);
                        }
                    }
                }
            }
            WindowEvent::RedrawRequested => {
                if let Some(host) = self.host.as_mut() {
                    if let Some(target) = self.target.as_mut() {
                        if let Err(err) = host.frame(Some(target)) {
                            eprintln!("FRAME ERROR: {err}");
                        }
                    } else if let Err(err) = host.frame(None) {
                        eprintln!("FRAME ERROR: {err}");
                    }
                }
                self.frames += 1;
                self.run_phase(e);
            }
            _ => {}
        }
    }

    fn about_to_wait(&mut self, e: &ActiveEventLoop) {
        if let Some(w) = &self.window {
            w.request_redraw();
        }
        e.set_control_flow(ControlFlow::Poll);
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let probe_flag = args.iter().any(|a| a == "--probe");
    let ui = args
        .iter()
        .position(|a| a == "--ui")
        .and_then(|i| args.get(i + 1))
        .cloned()
        .expect("--ui <ui.json>");
    let world = args
        .iter()
        .position(|a| a == "--world")
        .and_then(|i| args.get(i + 1))
        .cloned()
        .expect("--world <world.at>");
    let report = args
        .iter()
        .position(|a| a == "--report")
        .and_then(|i| args.get(i + 1))
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from("D:/autostack/plan-artifacts/plan-021/ag-examples/window-report"));
    if args.iter().any(|a| a == "--check") {
        let ui_json = std::fs::read_to_string(&ui).expect("ui.json");
        let world_at = std::fs::read_to_string(&world).expect("world.at");
        match MixedRegionsUiApp::new(&ui_json, &world_at, "plan021-check") {
            Ok(_) => {
                println!("consumer check: OK (v2 authored products accepted)");
                return;
            }
            Err(e) => {
                eprintln!("consumer check: REFUSED: {e}");
                std::process::exit(1);
            }
        }
    }
    let mut app = App::new(probe_flag, ui, world, report);
    EventLoop::new().unwrap().run_app(&mut app).unwrap();
    if probe_flag && (!app.passed || app.frames == 0) {
        eprintln!("AG021 REGIONS WINDOW: probe did not pass (frames={})", app.frames);
        std::process::exit(1);
    }
}
