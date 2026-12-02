//! PLAN-023 thin AV launcher for examples/m3/topdown-2d (zero gameplay logic).
//!
//! Implements UI058's documented AG023 AV consumption recipe directly against
//! read-only `auto-ui` (`autographics-auto-driver` + `.sdk-source` ACE crates):
//!   1. Loads the author's `.at` modules dynamically from `<project>/src/`.
//!   2. Compiles through `compile_age_package_with_scenario` (`LegacyWidgetAlias::Reject`).
//!   3. Drives `on Life.Tick` via `AgeGfxSession` + `NeutralGfxHost` (`dispatch_with_ctx`).
//!   4. Presents via `Host`/`Play` (`ag_biz_apply` writes position & frame only — zero business).
//!
//! Subcommands:
//!   check    --project <dir>
//!   run      --project <dir> [--script <json>] [--os-keys <json>] [--frames <N>]
//!            [--gpu] [--capture-dir <dir>] [--report <json>] [--scratch <dir>]
//!   controls --project <dir> [--report <json>]
//!   window   --project <dir> [--frames <N>] [--report <json>] [--scratch <dir>]

use std::{
    cell::RefCell,
    fs,
    io::Cursor,
    path::{Path, PathBuf},
    rc::Rc,
    sync::Arc,
    time::Instant,
};

use ace_av::age_gfx::{AgeGfxCall, AgeGfxFault, AgeGfxHost, AgeGfxReturn, AgeGfxSession};
use ace_av_core::contract::Value;
use ace_core::source::age_component::{ComponentScenario, ScenarioOp};
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::{
    compile_age_package_with_scenario, AgePackageCompilation, AgeRowLayer, AgeSceneValue,
};
use ace_core::source::packages::{PackageModuleInput, PACKAGES_CAPABILITY};
use agp::renderer::target::WindowTarget;
use autographics_auto_driver::{
    authoring::{
        assets::Registry,
        document::Layer,
        gfx_host_arms::{HostRow, NeutralGfxHost},
        host::Host,
        play::{Action, Frame, Key},
        storage::Storage,
    },
    Scalar,
};
use glam::Vec2;
use png::{BitDepth, ColorType, Decoder};
use serde_json::{json, Value as Json};
use sha2::{Digest, Sha256};
use winit::{
    application::ApplicationHandler,
    event::{ElementState, WindowEvent},
    event_loop::{ActiveEventLoop, ControlFlow, EventLoop},
    keyboard::{Key as WKey, NamedKey},
    window::{Window, WindowId},
};

const DT: f32 = 1.0 / 60.0;
const PLAYER_ROW: usize = 1;

/// Presentation-only render world (UI058 T-05 pattern): binds the parked
/// spectator as the fixed camera target and exposes `ag_biz_apply` to write
/// the AV-computed world position and sprite frame onto the player quad.
/// Zero gameplay logic, zero queries, zero motion.
const RENDER_WORLD: &str = "var ok=0.0
fn app_start() {
 ok=ok+ag_char_bind(1)*1.0
 ok=ok+ag_camera_follow_2d(1, 2.0, -4.0, 34.0, 12.0, 12.0, 8.0)
}
fn app_update(dt float) {
}
fn ag_biz_apply(x float, y float, fx int, fy int) int {
 ag_set_local(2, 0, x)
 ag_set_local(2, 1, y)
 ag_sprite_frame(3, fx, fy, 32, 32, 0)
 return 0
}
";

fn sha256_hex(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}

fn load_modules(project: &Path) -> Result<Vec<PackageModuleInput>, String> {
    let src_dir = project.join("src");
    let mut files: Vec<PathBuf> = fs::read_dir(&src_dir)
        .map_err(|e| format!("read {}: {e}", src_dir.display()))?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| p.extension().and_then(|s| s.to_str()) == Some("at"))
        .collect();
    files.sort();
    // Deterministic package order: resources, target, then main (plus any extra sorted).
    files.sort_by_key(|p| match p.file_stem().and_then(|s| s.to_str()) {
        Some("resources") => (0, String::new()),
        Some("target") => (1, String::new()),
        Some("main") => (2, String::new()),
        other => (3, other.unwrap_or("").to_string()),
    });
    if files.is_empty() {
        return Err(format!("no .at modules in {}", src_dir.display()));
    }
    let mut modules = Vec::with_capacity(files.len());
    for path in files {
        let id = path
            .file_stem()
            .and_then(|s| s.to_str())
            .ok_or("non-UTF8 module filename")?
            .to_string();
        let source = fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        modules.push(PackageModuleInput {
            package: "topdown2d".into(),
            version: "1.0.0".into(),
            id,
            source,
            provider: None,
        });
    }
    Ok(modules)
}

fn find_scene_and_target_components(
    compiled: &AgePackageCompilation,
) -> Result<(usize, Option<usize>), String> {
    let mut scene_idx = None;
    let mut target_idx = None;
    for (idx, comp) in compiled.description.components.iter().enumerate() {
        if comp.scene.len() > 1 {
            scene_idx = Some(idx);
        } else if !comp.messages.is_empty() {
            target_idx = Some(idx);
        }
    }
    let scene_idx = scene_idx.ok_or("no scene-owning component with multiple view-2d rows")?;
    Ok((scene_idx, target_idx))
}

fn compile_with_ops(
    modules: &[PackageModuleInput],
    instances: usize,
    ops: Vec<ScenarioOp>,
) -> Result<AgePackageCompilation, String> {
    compile_age_package_with_scenario(
        modules,
        "topdown2d::main",
        LegacyWidgetAlias::Reject,
        &[PACKAGES_CAPABILITY.to_string()],
        &ComponentScenario { instances, ops },
    )
    .map_err(|ds| {
        ds.iter()
            .map(|d| format!("{}: {}", d.code, d.message))
            .collect::<Vec<_>>()
            .join("; ")
    })
}

fn compile_for_tick(project: &Path) -> Result<(Vec<PackageModuleInput>, AgePackageCompilation, usize, Option<usize>), String> {
    let modules = load_modules(project)?;
    // Probe declaration order with an empty scenario first (no hardcoded node index).
    let probe = compile_with_ops(&modules, 2, vec![])?;
    let (scene_idx, target_idx) = find_scene_and_target_components(&probe)?;
    let compiled = compile_with_ops(
        &modules,
        2,
        vec![ScenarioOp::ForNode {
            node: scene_idx,
            op: Box::new(ScenarioOp::Tick { instance: 0 }),
        }],
    )?;
    Ok((modules, compiled, scene_idx, target_idx))
}

fn state_def(compiled: &AgePackageCompilation, comp_idx: usize, inst: usize, field: &str) -> Result<String, String> {
    let candidates = if comp_idx == 0 {
        vec![
            format!("__age_state_{inst}_{field}"),
            format!("__age_state_n0_{inst}_{field}"),
        ]
    } else {
        vec![
            format!("__age_state_n{comp_idx}_{inst}_{field}"),
            format!("__age_state_{inst}_{field}"),
        ]
    };
    for name in &candidates {
        if let Some(sym) = compiled.symbol_of(name) {
            return Ok(format!("d_{sym}"));
        }
    }
    Err(format!("no state symbol among {candidates:?}"))
}

fn fn_def(compiled: &AgePackageCompilation, fn_name: &str) -> Result<String, String> {
    if let Some(sym) = compiled.symbol_of(fn_name) {
        return Ok(format!("d_{sym}"));
    }
    let sym = ace_core::source::packages::fn_symbol("topdown2d", "main", fn_name, "topdown2d::main");
    Ok(format!("d_{sym}"))
}

fn rows_from_scene(compiled: &AgePackageCompilation, scene_idx: usize) -> Result<Vec<HostRow>, String> {
    let scene = &compiled.description.components[scene_idx].scene;
    if scene.len() > 128 {
        return Err(format!("scene row count {} exceeds 128", scene.len()));
    }
    scene
        .iter()
        .enumerate()
        .map(|(ordinal, row)| {
            let floats = |key: &str| -> Option<Vec<f32>> {
                row.cpu.iter().find(|(k, _)| k == key).and_then(|(_, v)| {
                    if let AgeSceneValue::Floats(f) = v {
                        Some(f.clone())
                    } else {
                        None
                    }
                })
            };
            let pos = floats("position").ok_or_else(|| format!("row {ordinal} missing position"))?;
            let size = floats("size").ok_or_else(|| format!("row {ordinal} missing size"))?;
            let visible = row
                .cpu
                .iter()
                .find(|(k, _)| k == "visible")
                .map(|(_, v)| matches!(v, AgeSceneValue::Bool(true)))
                .unwrap_or(true);
            let layer = match row.layer {
                Some(AgeRowLayer::RenderOnly) => Layer::RenderOnly,
                None => Layer::Collision,
            };
            Ok(HostRow {
                ordinal,
                world: [pos[0], pos[1]],
                half: [size[0] * 0.5, size[1] * 0.5],
                layer,
                visible,
            })
        })
        .collect()
}

struct SharedHost(Rc<RefCell<NeutralGfxHost>>);

impl AgeGfxHost for SharedHost {
    fn dispatch(&mut self, symbol: &str, args: &[Value]) -> Result<AgeGfxReturn, AgeGfxFault> {
        self.0.borrow_mut().dispatch(symbol, args)
    }
    fn dispatch_with_ctx(
        &mut self,
        symbol: &str,
        args: &[Value],
        ctx: &AgeGfxCall<'_>,
    ) -> Result<AgeGfxReturn, AgeGfxFault> {
        self.0.borrow_mut().dispatch_with_ctx(symbol, args, ctx)
    }
}

fn observe_target_hits(
    modules: &[PackageModuleInput],
    target_idx: usize,
    touches: &[usize],
) -> Result<[i64; 2], String> {
    let ops: Vec<ScenarioOp> = touches
        .iter()
        .map(|&inst| ScenarioOp::ForNode {
            node: target_idx,
            op: Box::new(ScenarioOp::Send {
                instance: inst,
                msg: "Touch".into(),
            }),
        })
        .collect();
    let compiled = compile_with_ops(modules, 2, ops)?;
    let mut hits = [0i64; 2];
    for inst in 0..2 {
        let def = state_def(&compiled, target_idx, inst, "hits")?;
        let val = ace_av::age_gfx::execute_without_host(&compiled.checked, &def)
            .map_err(|e| format!("read Lantern[{inst}].hits ({def}): {e}"))?;
        hits[inst] = match val {
            Value::I32(n) => i64::from(n),
            Value::I64(n) => n,
            other => return Err(format!("unexpected hits value: {other:?}")),
        };
    }
    Ok(hits)
}

// ------------------------------- GPU Host -----------------------------------

fn sprite_rgba(index: usize) -> [f64; 4] {
    match index {
        0 => [0.18, 0.45, 0.22, 1.0], // ground
        1 => [0.9, 0.3, 0.2, 1.0],    // player (textured)
        2 => [0.55, 0.55, 0.6, 1.0],  // wall_east
        3 => [0.35, 0.35, 0.4, 1.0],  // wall_south
        4 => [1.0, 0.55, 0.15, 1.0],  // lantern_a
        5 => [0.55, 0.15, 0.8, 1.0],  // lantern_b
        _ => [0.5, 0.5, 0.55, 1.0],
    }
}

fn stage_gpu(project: &Path, rows: &[HostRow], scratch: &Path) -> Result<(PathBuf, Vec<u8>), String> {
    let atlas_path = project.join("assets").join("atlas.png");
    let atlas = fs::read(&atlas_path).map_err(|e| format!("{}: {e}", atlas_path.display()))?;
    let atlas_sha = sha256_hex(&atlas);
    let decoder = Decoder::new(Cursor::new(&atlas));
    let reader = decoder
        .read_info()
        .map_err(|e| format!("atlas png decode failed: {e}"))?;
    let (aw, ah) = (reader.info().width, reader.info().height);

    let dir = scratch.join(format!("gpu-{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(dir.join("scripts")).map_err(|e| e.to_string())?;
    fs::create_dir_all(dir.join("assets")).map_err(|e| e.to_string())?;

    let mut objects = Vec::with_capacity(rows.len() + 1);
    objects.push(json!({
        "id": 1u64,
        "name": "spectator",
        "kind": "quad",
        "translation": [-100.0, -100.0, 0.0],
        "scale": [0.8, 1.0, 1.0],
        "yaw": 0.0,
        "pitch": 0.0,
        "rgba": [0.5, 0.5, 0.55, 1.0],
        "visible": false,
        "parent": null,
        "resource": null,
        "sprite": null
    }));
    for row in rows {
        let is_player = row.ordinal == PLAYER_ROW;
        objects.push(json!({
            "id": (row.ordinal as u64) + 2,
            "name": format!("row_{}", row.ordinal),
            "kind": "quad",
            "translation": [row.world[0], row.world[1], 0.0],
            "scale": [row.half[0] * 2.0, row.half[1] * 2.0, 1.0],
            "yaw": 0.0,
            "pitch": 0.0,
            "rgba": sprite_rgba(row.ordinal),
            "visible": row.visible,
            "parent": null,
            "resource": null,
            "sprite": if is_player {
                json!({"asset": format!("sha256:{atlas_sha}"), "frame": [0, 0, 32, 32], "flip": false})
            } else {
                Json::Null
            }
        }));
    }

    let world_sha = sha256_hex(RENDER_WORLD.as_bytes());
    let scene = json!({
        "behavior": {
            "api": "autographics.sprites2d/1",
            "source": {"format": "auto-source", "sha256": world_sha, "byte_length": RENDER_WORLD.len()},
            "actors": {"two_d": 1, "three_d": null}
        },
        "schema": "autographics.scene/6",
        "document_id": "plan023-topdown2d-gpu",
        "resources": ["circle", "quad", "cylinder", "player", "mob"],
        "objects": objects,
        "groups": [],
        "assets": [{
            "format": "png",
            "sha256": atlas_sha,
            "byte_length": atlas.len(),
            "name": format!("{atlas_sha}.png"),
            "width": aw,
            "height": ah
        }]
    })
    .to_string();
    fs::write(dir.join("scene.agscene"), &scene).map_err(|e| e.to_string())?;
    fs::write(dir.join("scripts").join(format!("{world_sha}.at")), RENDER_WORLD)
        .map_err(|e| e.to_string())?;
    fs::write(dir.join("assets").join(format!("{atlas_sha}.png")), &atlas)
        .map_err(|e| e.to_string())?;
    Ok((dir, atlas))
}

fn pump(host: &mut Host) -> Result<(), String> {
    let deadline = Instant::now() + std::time::Duration::from_secs(31);
    while host.play.as_ref().is_some_and(|p| p.pending()) {
        if Instant::now() > deadline {
            return Err("GPU host did not settle within 31s".into());
        }
        host.frame(None).map_err(|e| format!("host.frame: {e}"))?;
    }
    if let Some(err) = host.play.as_ref().and_then(|p| p.error.clone()) {
        if !err.is_empty() {
            return Err(format!("play fault: {err}"));
        }
    }
    Ok(())
}

fn init_gpu_host(project: &Path, rows: &[HostRow], scratch: &Path) -> Result<(Host, Vec<u8>), String> {
    let (dir, atlas) = stage_gpu(project, rows, scratch)?;
    let (doc, registry, code, _) = Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
        .map_err(|e| format!("Storage::load_project: {e:?}"))?;
    let mut host = Host::with_project(doc, registry, code).map_err(|e| format!("Host: {e}"))?;
    host.start_selected_play().map_err(|e| format!("start_selected_play: {e:?}"))?;
    host.pause_play("");
    pump(&mut host)?;
    Ok((host, atlas))
}

fn step_gpu_host(host: &mut Host, x: f32, y: f32, fx: i32, fy: i32) -> Result<i32, String> {
    {
        let p = host.play.as_mut().ok_or("play missing")?;
        p.resume().map_err(|e| format!("resume: {e}"))?;
        p.call_script(
            "ag_biz_apply",
            &[
                Scalar::Float(x),
                Scalar::Float(y),
                Scalar::Int(fx),
                Scalar::Int(fy),
            ],
        )
        .map_err(|e| format!("ag_biz_apply: {e}"))?;
        p.dispatch(Action {
            space: 0,
            x: 0,
            y: 0,
            toggle: false,
        })
        .map_err(|e| format!("dispatch: {e}"))?;
    }
    host.pause_play("");
    pump(host)?;
    let frame: &Frame = host
        .play
        .as_ref()
        .and_then(|p| p.last.as_ref())
        .ok_or("frame missing")?;
    Ok(frame.tick)
}

fn screen_of(host: &Host, world: Vec2) -> Result<Vec2, String> {
    let f = host.play.as_ref().and_then(|p| p.last.as_ref()).ok_or("no frame")?;
    let cam = f.camera.as_ref().ok_or("no camera")?;
    let target = f.nodes.get(&cam.target_id).ok_or("no camera target")?;
    let centre = cam
        .follow_center_2d(Vec2::new(target.translation[0], target.translation[1]))
        .ok_or("no follow centre")?;
    cam.screen_2d(world, centre).ok_or_else(|| "screen_2d failed".into())
}

fn decode_png(bytes: &[u8]) -> Result<(u32, u32, Vec<u8>), String> {
    let decoder = Decoder::new(Cursor::new(bytes));
    let mut reader = decoder.read_info().map_err(|e| format!("png info: {e}"))?;
    let mut buf = vec![0u8; reader.output_buffer_size().ok_or("png buf size")?];
    let info = reader.next_frame(&mut buf).map_err(|e| format!("png frame: {e}"))?;
    if info.color_type != ColorType::Rgba || info.bit_depth != BitDepth::Eight {
        return Err(format!("unexpected png format: {:?}/{:?}", info.color_type, info.bit_depth));
    }
    buf.truncate(info.buffer_size());
    Ok((info.width, info.height, buf))
}

fn tile_colors(atlas_rgba: &[u8], aw: u32, fx: i32, fy: i32) -> Vec<[u8; 3]> {
    let mut colors: Vec<[u8; 3]> = Vec::new();
    for ly in 0..32u32 {
        for lx in 0..32u32 {
            let ax = (fx.max(0) as u32) + lx;
            let ay = (fy.max(0) as u32) + ly;
            let idx = ((ay * aw + ax) * 4) as usize;
            if idx + 4 <= atlas_rgba.len() && atlas_rgba[idx + 3] == 255 {
                let rgb = [atlas_rgba[idx], atlas_rgba[idx + 1], atlas_rgba[idx + 2]];
                if !colors.contains(&rgb) {
                    colors.push(rgb);
                }
            }
        }
    }
    colors
}

fn measure_sprite(
    img_w: u32,
    img_h: u32,
    rgba: &[u8],
    colors: &[[u8; 3]],
    proj: Vec2,
) -> (f64, f64, usize, [u8; 3]) {
    let mut sx = 0.0f64;
    let mut sy = 0.0f64;
    let mut count = 0usize;
    let x0 = (proj.x - 45.0).max(0.0) as u32;
    let x1 = (proj.x + 45.0).min(img_w as f32) as u32;
    let y0 = (proj.y - 45.0).max(0.0) as u32;
    let y1 = (proj.y + 45.0).min(img_h as f32) as u32;
    for y in y0..y1 {
        for x in x0..x1 {
            let idx = ((y * img_w + x) * 4) as usize;
            let p = [rgba[idx], rgba[idx + 1], rgba[idx + 2]];
            if colors.iter().any(|c| {
                (i32::from(p[0]) - i32::from(c[0])).abs() <= 5
                    && (i32::from(p[1]) - i32::from(c[1])).abs() <= 5
                    && (i32::from(p[2]) - i32::from(c[2])).abs() <= 5
            }) {
                sx += f64::from(x) + 0.5;
                sy += f64::from(y) + 0.5;
                count += 1;
            }
        }
    }
    // Sample a body pixel inside the projected sprite box (offset from center arrow).
    let sample_x = (proj.x - 10.0).clamp(0.0, (img_w - 1) as f32) as u32;
    let sample_y = (proj.y - 10.0).clamp(0.0, (img_h - 1) as f32) as u32;
    let sidx = ((sample_y * img_w + sample_x) * 4) as usize;
    let sample_rgb = [rgba[sidx], rgba[sidx + 1], rgba[sidx + 2]];
    let (cx, cy) = if count > 0 {
        (sx / count as f64, sy / count as f64)
    } else {
        (0.0, 0.0)
    };
    (cx, cy, count, sample_rgb)
}

// ------------------------------- Subcommands --------------------------------

fn cmd_check(project: &Path) -> Result<Json, String> {
    let (_modules, compiled, scene_idx, target_idx) = compile_for_tick(project)?;
    let rows = rows_from_scene(&compiled, scene_idx)?;
    let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
    let mut session = AgeGfxSession::new(Box::new(SharedHost(host.clone())));
    session.begin_tick();
    let atlas_def = fn_def(&compiled, "load_atlas")?;
    let atlas_len = match session.run_def(&compiled.checked, &atlas_def)? {
        Value::I32(n) => n,
        other => return Err(format!("load_atlas returned {other:?}")),
    };
    let atlas_bytes = fs::read(project.join("assets").join("atlas.png"))
        .map_err(|e| format!("read atlas.png: {e}"))?;
    if atlas_len as usize != atlas_bytes.len() {
        return Err(format!(
            "atlas length mismatch: AV reported {atlas_len}, file is {}",
            atlas_bytes.len()
        ));
    }
    let components: Vec<String> = compiled
        .description
        .components
        .iter()
        .map(|c| c.name.clone())
        .collect();
    let row_summary: Vec<Json> = rows
        .iter()
        .map(|r| {
            json!({
                "ordinal": r.ordinal,
                "world": r.world,
                "size": [r.half[0] * 2.0, r.half[1] * 2.0],
                "layer": if matches!(r.layer, Layer::RenderOnly) { "render-only" } else { "collision" },
                "visible": r.visible
            })
        })
        .collect();
    Ok(json!({
        "ok": true,
        "backend": "av",
        "input_hash": compiled.identity().input_hash,
        "components": components,
        "scene_component_index": scene_idx,
        "target_component_index": target_idx,
        "rows": row_summary,
        "atlas_bytes": atlas_len,
        "atlas_sha256": sha256_hex(&atlas_bytes)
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
    project: &Path,
    script_path: Option<&Path>,
    os_keys_path: Option<&Path>,
    frames_arg: Option<usize>,
    use_gpu: bool,
    capture_dir: Option<&Path>,
    scratch: &Path,
) -> Result<Json, String> {
    let (modules, compiled, scene_idx, target_idx) = compile_for_tick(project)?;
    let tick_sym = state_def(&compiled, scene_idx, 0, "last_node")?;
    let rows = rows_from_scene(&compiled, scene_idx)?;

    // Validate atlas on startup (bad/missing atlas fails closed via image2d.png).
    {
        let check_host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut check_sess = AgeGfxSession::new(Box::new(SharedHost(check_host)));
        check_sess.begin_tick();
        let atlas_def = fn_def(&compiled, "load_atlas")?;
        check_sess.run_def(&compiled.checked, &atlas_def)?;
    }

    let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
    let mut session = AgeGfxSession::new(Box::new(SharedHost(gfx.clone())));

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

    // Build step schedule from either --script or --os-keys.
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

    let mut touches: Vec<usize> = Vec::new();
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
            let p = host.play.as_mut().ok_or("play missing")?;
            if step.get("pause").and_then(Json::as_bool).unwrap_or(false) {
                host.pause_play("");
            } else {
                if let Some(events) = step.get("events").and_then(Json::as_array) {
                    for ev in events {
                        let k = parse_key(ev["key"].as_str().ok_or("event.key")?)?;
                        let down = ev["down"].as_bool().ok_or("event.down")?;
                        let repeat = ev.get("repeat").and_then(Json::as_bool).unwrap_or(false);
                        p.input.key(k, down, repeat);
                    }
                }
            }
            let p = host.play.as_mut().ok_or("play missing")?;
            let action = p.input.sample();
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

        gfx.borrow_mut().set_input(sampled_space, ix, iy, false);
        gfx.borrow_mut().set_dt(DT);
        gfx.borrow_mut().clear_tick_observations();
        session.begin_tick();
        let ret = session.run_def(&compiled.checked, &tick_sym)?;
        let last_node = match ret {
            Value::I32(v) => v,
            other => return Err(format!("tick returned unexpected value: {other:?}")),
        };
        let credits = session.credits_used();
        let pos = gfx.borrow().row(PLAYER_ROW).ok_or("missing player row")?.world;
        let sweep = gfx.borrow().last_sweep();
        let segment = gfx.borrow().last_segment();
        let frames = gfx.borrow().frames().to_vec();
        let publishes = gfx.borrow().publishes().to_vec();
        let (frame_ord, frame_flip) = frames.last().map(|f| (f.ordinal, f.flip)).unwrap_or((0, 0));
        let fx = (frame_ord % 4) * 32;
        let fy = (frame_ord / 4) * 32;

        // Host-authority interaction routing (IF-TOPDOWN-TOUCH-ROUTE is pending PLAN-103):
        // when the player triggers interact and the Auto segment hit a Lantern row (4 or 5),
        // queue Touch to that exact Lantern instance via 981's ForNode package-order dispatch.
        if interact {
            if let Some(seg) = segment {
                if seg.hit && (seg.node == 4 || seg.node == 5) {
                    touches.push((seg.node - 4) as usize);
                }
            }
        }

        let want_capture = use_gpu
            && step.get("capture").and_then(Json::as_bool).unwrap_or(true);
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
                let proj = screen_of(host, Vec2::new(pos[0], pos[1]))?;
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
            "publishes": publishes.len(),
            "sweep": sweep.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t, "start_overlap": s.start_overlap})),
            "segment": segment.map(|s| json!({"hit": s.hit, "node": s.node, "t": s.t})),
            "gpu": gpu_info
        }));
    }

    let lantern_hits = if let Some(tidx) = target_idx {
        observe_target_hits(&modules, tidx, &touches)?
    } else {
        [0, 0]
    };

    Ok(json!({
        "ok": true,
        "backend": "av",
        "input_hash": compiled.identity().input_hash,
        "ticks": trace.len(),
        "touches_dispatched": touches,
        "lantern_hits": lantern_hits,
        "trace": trace
    }))
}

fn cmd_controls(project: &Path) -> Result<Json, String> {
    let (modules, compiled, scene_idx, target_idx) = compile_for_tick(project)?;
    let tick_sym = state_def(&compiled, scene_idx, 0, "last_node")?;
    let peek_sym = fn_def(&compiled, "peek")?;
    let sweep_sym = fn_def(&compiled, "sweep_only")?;
    let stale_handle_sym = fn_def(&compiled, "frame_after_despawn")?;
    let load_atlas_sym = fn_def(&compiled, "load_atlas")?;
    let load_missing_sym = fn_def(&compiled, "load_missing")?;
    let rows = rows_from_scene(&compiled, scene_idx)?;

    // 1. 32-credit budget + 33rd sticky refusal + 48-credit refusal + begin_tick reset
    let (c_tick, err_33, err_sticky, c_reset, err_48) = {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host.clone())));
        host.borrow_mut().set_input(2, 1.0, 0.0, false);
        host.borrow_mut().set_dt(DT);
        s.begin_tick();
        s.run_def(&compiled.checked, &tick_sym)?;
        let c1 = s.credits_used();
        let e33 = s.run_def(&compiled.checked, &peek_sym).err().ok_or("33rd credit must refuse")?;
        let esticky = s.run_def(&compiled.checked, &peek_sym).err().ok_or("sticky follow-up must refuse")?;
        // Reset on next tick
        s.begin_tick();
        s.run_def(&compiled.checked, &tick_sym)?;
        let c2 = s.credits_used();
        // 48-credit refusal (32 + 16)
        let e48 = s.run_def(&compiled.checked, &sweep_sym).err().ok_or("48 credits must refuse")?;
        (c1, e33, esticky, c2, e48)
    };

    // 2. Stale render handle (fault 33) via frame_after_despawn
    let err_fault33 = {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host)));
        s.begin_tick();
        s.run_def(&compiled.checked, &stale_handle_sym)
            .err()
            .ok_or("frame_after_despawn must refuse with stale-render-handle")?
    };

    // 3. Stale query token (fault 13) across callback boundary & tick boundary
    let (err_fault13_cb, err_fault13_tick) = {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host.clone())));
        host.borrow_mut().set_input(2, 1.0, 0.0, false);
        host.borrow_mut().set_dt(DT);
        s.begin_tick();
        s.run_def(&compiled.checked, &sweep_sym)?;
        let held = host.borrow().query_book().ok_or("missing query book")?;
        s.run_def(&compiled.checked, &peek_sym)?;
        let e_cb = {
            let f = host
                .borrow()
                .resolve_query_token(held)
                .err()
                .ok_or("stale query token across callback must refuse")?;
            format!("{}: {}", f.code, f.message)
        };
        s.begin_tick();
        s.run_def(&compiled.checked, &peek_sym)?;
        let e_tk = {
            let f = host
                .borrow()
                .resolve_query_token(held)
                .err()
                .ok_or("stale query token across tick must refuse")?;
            format!("{}: {}", f.code, f.message)
        };
        (e_cb, e_tk)
    };

    // 4. Asset identity (load_atlas vs load_missing)
    let (atlas_len, err_missing) = {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host)));
        s.begin_tick();
        let len = match s.run_def(&compiled.checked, &load_atlas_sym)? {
            Value::I32(n) => n,
            other => return Err(format!("load_atlas: {other:?}")),
        };
        let em = s
            .run_def(&compiled.checked, &load_missing_sym)
            .err()
            .ok_or("load_missing must refuse")?;
        (len, em)
    };

    // 5. Stopped session refuses execution
    let err_stopped = {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host)));
        s.stop();
        s.run_def(&compiled.checked, &peek_sym)
            .err()
            .ok_or("stopped session must refuse")?
    };

    // 6. 20 consecutive fresh Runs (deterministic trajectories, zero residue, fresh generations)
    let mut first_traj: Option<Vec<[f32; 2]>> = None;
    for run in 1..=20u32 {
        let host = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
        let mut s = AgeGfxSession::new(Box::new(SharedHost(host.clone())));
        if s.callback_seq() != 0 || s.tick_index() != 0 {
            return Err(format!("run {run}: non-zero initial generation"));
        }
        let mut traj = Vec::with_capacity(4);
        for _ in 0..4 {
            host.borrow_mut().set_input(2, 1.0, 0.0, false);
            host.borrow_mut().set_dt(DT);
            s.begin_tick();
            s.run_def(&compiled.checked, &tick_sym)?;
            if s.credits_used() != 32 {
                return Err(format!("run {run}: credits {}", s.credits_used()));
            }
            traj.push(host.borrow().row(PLAYER_ROW).ok_or("row")?.world);
        }
        s.stop();
        if let Some(ref base) = first_traj {
            if base != &traj {
                return Err(format!("run {run}: trajectory diverged from run 1"));
            }
        } else {
            first_traj = Some(traj);
        }
    }

    // 7. Two same-definition Target instances (2:1 isolation via 981 ForNode)
    let tidx = target_idx.ok_or("target component missing")?;
    let hits_2_1 = observe_target_hits(&modules, tidx, &[0, 0, 1])?;
    let hits_0_0 = observe_target_hits(&modules, tidx, &[])?;

    Ok(json!({
        "ok": true,
        "backend": "av",
        "budget": {
            "tick_credits": c_tick,
            "reset_tick_credits": c_reset,
            "err_33": err_33,
            "err_sticky": err_sticky,
            "err_48": err_48
        },
        "fault33": err_fault33,
        "fault13_callback": err_fault13_cb,
        "fault13_tick": err_fault13_tick,
        "asset": {
            "atlas_bytes": atlas_len,
            "missing_error": err_missing
        },
        "stopped_session_error": err_stopped,
        "runs_20": {
            "count": 20,
            "all_deterministic": true,
            "trajectory": first_traj
        },
        "target_isolation": {
            "hits_2_1": hits_2_1,
            "hits_restart_0_0": hits_0_0
        }
    }))
}

// --------------------------- Live winit Window ------------------------------

struct WindowApp {
    project: PathBuf,
    scratch: PathBuf,
    limit: Option<usize>,
    compiled: AgePackageCompilation,
    tick_sym: String,
    initial_rows: Vec<HostRow>,
    gfx: Rc<RefCell<NeutralGfxHost>>,
    session: AgeGfxSession,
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
    fn reset_run(&mut self) {
        let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(
            self.initial_rows.clone(),
            &self.project,
        )));
        self.session.stop();
        self.session = AgeGfxSession::new(Box::new(SharedHost(gfx.clone())));
        self.gfx = gfx;
    }
}

impl ApplicationHandler for WindowApp {
    fn resumed(&mut self, event_loop: &ActiveEventLoop) {
        if self.window.is_some() {
            return;
        }
        let attrs = Window::default_attributes()
            .with_title("AGE M2 Topdown-2D (AV)")
            .with_inner_size(winit::dpi::LogicalSize::new(800.0, 380.0));
        let window = match event_loop.create_window(attrs) {
            Ok(w) => Arc::new(w),
            Err(e) => {
                self.error = Some(format!("create_window: {e}"));
                event_loop.exit();
                return;
            }
        };
        let (mut gpu, _) = match init_gpu_host(&self.project, &self.initial_rows, &self.scratch) {
            Ok(g) => g,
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
                        self.reset_run();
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
            WindowEvent::RedrawRequested => {
                let Some(gpu) = self.gpu.as_mut() else { return };
                let Some(target) = self.target.as_mut() else { return };
                let action = gpu
                    .play
                    .as_mut()
                    .map(|p| p.input.sample())
                    .unwrap_or(Action {
                        space: 2,
                        x: 0,
                        y: 0,
                        toggle: false,
                    });
                self.gfx
                    .borrow_mut()
                    .set_input(action.space, action.x as f32, action.y as f32, false);
                self.gfx.borrow_mut().set_dt(DT);
                self.gfx.borrow_mut().clear_tick_observations();
                self.session.begin_tick();
                if let Err(e) = self.session.run_def(&self.compiled.checked, &self.tick_sym) {
                    self.error = Some(e);
                    event_loop.exit();
                    return;
                }
                self.last_credits = self.session.credits_used();
                let pos = self
                    .gfx
                    .borrow()
                    .row(PLAYER_ROW)
                    .map(|r| r.world)
                    .unwrap_or([0.0, 0.0]);
                let (frame_ord, _flip) = self
                    .gfx
                    .borrow()
                    .frames()
                    .last()
                    .map(|f| (f.ordinal, f.flip))
                    .unwrap_or((0, 0));
                let (fx, fy) = ((frame_ord % 4) * 32, (frame_ord / 4) * 32);
                self.last_pos = pos;
                self.last_frame = (fx, fy);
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
                if let Some(limit) = self.limit {
                    if self.frames >= limit {
                        event_loop.exit();
                        return;
                    }
                }
                if let Some(w) = &self.window {
                    w.request_redraw();
                }
            }
            _ => {}
        }
    }
}

fn cmd_window(project: &Path, limit: Option<usize>, scratch: &Path) -> Result<Json, String> {
    let (_modules, compiled, scene_idx, _target_idx) = compile_for_tick(project)?;
    let tick_sym = state_def(&compiled, scene_idx, 0, "last_node")?;
    let rows = rows_from_scene(&compiled, scene_idx)?;
    let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), project)));
    let session = AgeGfxSession::new(Box::new(SharedHost(gfx.clone())));
    let mut app = WindowApp {
        project: project.to_path_buf(),
        scratch: scratch.to_path_buf(),
        limit,
        compiled,
        tick_sym,
        initial_rows: rows,
        gfx,
        session,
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
        "backend": "av",
        "mode": "window",
        "frames": app.frames,
        "last_pos": app.last_pos,
        "last_frame": [app.last_frame.0, app.last_frame.1],
        "last_credits": app.last_credits
    }))
}

// ---------------------------------- CLI -------------------------------------

fn main() -> std::process::ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    if args.is_empty() {
        eprintln!("usage: age-topdown2d-av-runner <check|run|controls|window> --project <dir> [options]");
        return std::process::ExitCode::from(2);
    }
    let cmd = args[0].as_str();
    let get = |flag: &str| -> Option<String> {
        args.iter()
            .position(|a| a == flag)
            .and_then(|i| args.get(i + 1))
            .cloned()
    };
    let has = |flag: &str| args.iter().any(|a| a == flag);

    let project = match get("--project") {
        Some(p) => PathBuf::from(p),
        None => {
            eprintln!("--project <dir> is required");
            return std::process::ExitCode::from(2);
        }
    };
    let project = match project.canonicalize() {
        Ok(p) => p,
        Err(e) => {
            eprintln!("project {}: {e}", project.display());
            return std::process::ExitCode::FAILURE;
        }
    };
    let report = get("--report").map(PathBuf::from);
    let scratch = get("--scratch")
        .map(PathBuf::from)
        .unwrap_or_else(|| std::env::temp_dir().join("plan023-topdown2d-scratch"));
    let _ = fs::create_dir_all(&scratch);

    let outcome = match cmd {
        "check" => cmd_check(&project),
        "run" => cmd_run(
            &project,
            get("--script").as_deref().map(Path::new),
            get("--os-keys").as_deref().map(Path::new),
            get("--frames").and_then(|s| s.parse().ok()),
            has("--gpu"),
            get("--capture-dir").as_deref().map(Path::new),
            &scratch,
        ),
        "controls" => cmd_controls(&project),
        "window" => cmd_window(
            &project,
            get("--frames").and_then(|s| s.parse().ok()),
            &scratch,
        ),
        other => Err(format!("unknown subcommand {other:?}")),
    };

    match outcome {
        Ok(val) => {
            let text = serde_json::to_string_pretty(&val).unwrap_or_else(|_| "{}".into());
            if let Some(rp) = report {
                if let Some(parent) = rp.parent() {
                    let _ = fs::create_dir_all(parent);
                }
                if let Err(e) = fs::write(&rp, format!("{text}\n")) {
                    eprintln!("write report {}: {e}", rp.display());
                    return std::process::ExitCode::FAILURE;
                }
            }
            println!("{text}");
            std::process::ExitCode::SUCCESS
        }
        Err(err) => {
            eprintln!("error: {err}");
            std::process::ExitCode::FAILURE
        }
    }
}
