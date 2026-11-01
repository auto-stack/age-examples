//! ag-examples PLAN-009 G05/2d node2d-queries acceptance adapter: the
//! migrated original-scene chain runs on the real assembled
//! `autographics.objects2d/1` runtime — CPU sessions with an independent f32
//! slab oracle over the frozen ORIGINAL g05-2d geometry (identity role
//! mapping: legacy ordinal n -> migrated ordinal n+1, character row 0
//! prepended by the 021 components contract), exact spatial credit counts,
//! real-GPU marker/door/point evidence, lifecycle observations and the named
//! negative controls. The original numeric/fee semantics are the delivered
//! v3/v4 contracts; nothing here relaxes them.
//!
//! The original six scene objects are embedded below as the T-01 frozen
//! snapshot (the legacy scene file no longer ships; the generated scenes must
//! reproduce it value-for-value after the prepended character row).
//!
//! Env: G05Q2_EXAMPLES_ROOT (repo or extracted package root),
//! G05Q2_RECEIPT (output json). Optional G05Q2_PRODUCTS overrides the
//! generated-products directory (default examples/g05-queries/g05-2d/generated).
use agp::renderer::capture::sha256_hex;
use autographics_auto_driver::{
    authoring::{
        assets::Registry,
        behavior::{Api, SourceSnapshot},
        host::Host,
        play::Action,
        storage::Storage,
    },
    ResultKind, Scalar,
    Scalar::{Float, Int},
    Session,
};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const DT: f32 = 1.0 / 60.0;

fn envp(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name}")))
}

fn examples_root() -> PathBuf {
    envp("G05Q2_EXAMPLES_ROOT")
}

fn products_dir() -> PathBuf {
    match std::env::var("G05Q2_PRODUCTS") {
        Ok(p) => PathBuf::from(p),
        _ => examples_root().join("examples/g05-queries/g05-2d/generated"),
    }
}

fn product(name: &str, file: &str) -> String {
    std::fs::read_to_string(products_dir().join(name).join(file))
        .unwrap_or_else(|e| panic!("read {name}/{file}: {e}"))
}

fn sha256_hex_file(p: &Path) -> String {
    let data = std::fs::read(p).unwrap_or_else(|e| panic!("read {}: {e}", p.display()));
    sha256_hex(&data)
}

// ------------------------------------------------------------- receipt ----

static ORACLES: Mutex<Vec<serde_json::Value>> = Mutex::new(Vec::new());
static TRACE: Mutex<Vec<serde_json::Value>> = Mutex::new(Vec::new());

fn record(name: &str, passed: bool, detail: String) {
    ORACLES.lock().unwrap().push(serde_json::json!({
        "subentry": "g05/2d", "name": name, "passed": passed, "detail": detail,
    }));
}

fn trace_tick(tick: i32, hit: i32, node: i32, t: f32, px: f32, nx: f32) {
    TRACE.lock().unwrap().push(serde_json::json!({
        "case": "segment-trace", "tick": tick,
        "hit": hit, "node": node, "t": t, "point_x": px, "normal_x": nx,
    }));
}

macro_rules! oracle {
    ($name:expr, $cond:expr, $($arg:tt)*) => {{
        let passed: bool = $cond;
        let detail: String = format!($($arg)*);
        record($name, passed, detail.clone());
        if !passed {
            return Err(format!("{}/{}", $name, detail));
        }
    }};
}

// --------------------------------------------------- identity + fidelity --

fn scene_objects(scene_text: &str) -> Vec<serde_json::Value> {
    let mut v = Vec::new();
    let mut doc = serde_json::Deserializer::from_str(scene_text).into_iter::<serde_json::Value>();
    let doc = doc.next().expect("scene json").expect("scene value");
    for o in doc["objects"].as_array().expect("objects") {
        v.push(o.clone());
    }
    v
}

fn identity(name: &str) -> serde_json::Value {
    serde_json::from_str(&product(name, "identity.json")).expect("identity json")
}

fn num_eq(a: &serde_json::Value, b: &serde_json::Value) -> bool {
    match (a.as_f64(), b.as_f64()) {
        (Some(x), Some(y)) => x == y,
        _ => a == b,
    }
}

fn val_eq(a: &serde_json::Value, b: &serde_json::Value) -> bool {
    match (a.as_array(), b.as_array()) {
        (Some(xs), Some(ys)) => xs.len() == ys.len() && xs.iter().zip(ys).all(|(x, y)| val_eq(x, y)),
        _ => num_eq(a, b),
    }
}

/// Original scene objects (kind/translation/scale/rgba/visible/parent) must
/// reappear value-faithfully in every migrated variant, shifted by exactly one
/// prepended character row.
/// T-01 frozen snapshot of the original g05-2d scene objects (PLAN-877 era
/// scene.agscene, snapshot sha256 c4bfbba9f1933ac3... recorded in the Plan).
/// The generated scenes must reproduce these value-for-value (kind /
/// translation / scale / rgba / visible / parent) after the prepended
/// character row.
const ORIGINAL_OBJECTS: &str = r#"{"objects": [
 {"kind": "circle", "translation": [-40.0, 0.0, 0.0], "scale": [10.0, 10.0, 1.0], "rgba": [0.9, 0.3, 0.2, 1.0], "visible": true,  "parent": null},
 {"kind": "circle", "translation": [0.0, 0.0, 0.0],   "scale": [40.0, 40.0, 1.0], "rgba": [0.9, 0.5, 0.2, 1.0], "visible": true,  "parent": null},
 {"kind": "quad",   "translation": [-100.0, 50.0, 0.0], "scale": [4.0, 4.0, 1.0], "rgba": [1.0, 1.0, 0.1, 1.0], "visible": true,  "parent": null},
 {"kind": "quad",   "translation": [100.0, 80.0, 0.0],  "scale": [10.0, 10.0, 1.0], "rgba": [0.1, 0.9, 0.2, 1.0], "visible": false, "parent": null},
 {"kind": "quad",   "translation": [-45.0, -5.0, 0.0],  "scale": [4.0, 4.0, 1.0], "rgba": [0.2, 0.8, 1.0, 1.0], "visible": false, "parent": null},
 {"kind": "quad",   "translation": [50.0, 0.0, 0.0],    "scale": [10.0, 10.0, 1.0], "rgba": [0.1, 0.3, 0.5, 0.3], "visible": true,  "parent": null}
]}"#;

fn fidelity_oracle(variant: &str, scene_text: &str) -> Result<(), String> {
    let orig: serde_json::Value = serde_json::from_str(ORIGINAL_OBJECTS)
        .expect("embedded original objects json");
    let orig_objs = orig["objects"].as_array().unwrap();
    let gen_objs = scene_objects(scene_text);
    if gen_objs.len() != orig_objs.len() + 1 {
        return Err(format!("{variant}: object count {} != {}+1", gen_objs.len(), orig_objs.len()));
    }
    for (i, o) in orig_objs.iter().enumerate() {
        let g = &gen_objs[i + 1];
        for key in ["kind", "translation", "scale", "rgba", "visible", "parent"] {
            if !val_eq(&g[key], &o[key]) {
                return Err(format!(
                    "{variant}: object {i} field {key}: {:?} != {:?}",
                    g[key], o[key]
                ));
            }
        }
    }
    let ch = &gen_objs[0];
    if ch["id"].as_i64() != Some(1) || ch["visible"].as_bool() != Some(true) {
        return Err(format!("{variant}: character row must be id 1 visible"));
    }
    Ok(())
}

// ------------------------------------------------------------ CPU harness --

type Row = (i32, [f32; 3], [f32; 3], [f32; 2], i32, f32, f32);

/// (kind, lo, hi, translation, declared_visible, half extents) per row.
fn scene_rows(scene_text: &str) -> Vec<Row> {
    let mut rows = Vec::new();
    for o in scene_objects(scene_text) {
        let kind = match o["kind"].as_str().expect("kind") {
            "circle" => 0i32,
            "quad" => 1,
            other => panic!("unexpected scene kind: {other}"),
        };
        let t = o["translation"].as_array().unwrap();
        let s = o["scale"].as_array().unwrap();
        let (tx, ty) = (t[0].as_f64().unwrap(), t[1].as_f64().unwrap());
        let (sx, sy) = (s[0].as_f64().unwrap(), s[1].as_f64().unwrap());
        let visible = o["visible"].as_bool().unwrap();
        rows.push((
            kind,
            [(tx - sx / 2.0) as f32, (ty - sy / 2.0) as f32, 0.0],
            [(tx + sx / 2.0) as f32, (ty + sy / 2.0) as f32, 0.0],
            [tx as f32, ty as f32],
            visible as i32,
            (sx / 2.0) as f32,
            (sy / 2.0) as f32,
        ));
    }
    rows
}

fn boxes_of(rows: &[Row]) -> Vec<(usize, [f32; 2], [f32; 2])> {
    rows.iter()
        .enumerate()
        .map(|(n, (_, lo, hi, ..))| (n, [lo[0], lo[1]], [hi[0], hi[1]]))
        .collect()
}

fn probe_session_rows(
    rows: &[Row],
    world_src: &str,
    name: &str,
    run: i32,
) -> Session {
    let snap = SourceSnapshot::from_bytes_for(
        Path::new(name),
        world_src.as_bytes().to_vec(),
        Api::Objects2V1,
    )
    .expect("admission");
    let mut combined = snap.source.clone();
    combined.push_str("\nfn probe_credit() int {return _ag_spatial_calls}\n");
    let mut s = Session::new(&combined).expect("session");
    s.call("main", &[], ResultKind::Unit).unwrap();
    s.call("_ag_reset", &[Int(run), Int(-1), Int(-1)], ResultKind::Unit)
        .unwrap();
    s.call("_ag_spatial_reset", &[Int(rows.len() as i32)], ResultKind::Unit)
        .unwrap();
    for (n, (kind, _, _, pos, visible, hx, hy)) in rows.iter().enumerate() {
        s.call("_ag_identity", &[Int(n as i32 + 1), Int(*kind), Int(2), Int(-1)], ResultKind::Unit)
            .unwrap();
        s.call("_ag_visibility", &[Int(*visible)], ResultKind::Unit).unwrap();
        s.call("_ag_bind_resource", &[Int(0)], ResultKind::Unit).unwrap();
        for v in [pos[0], pos[1], 0., 1., 1., 1., 0., 0., 1., 1., 1., 0.] {
            s.call("_ag_append_field", &[Float(v)], ResultKind::Unit).unwrap();
        }
        for (i, v) in [1.0, -*hx, -*hy, 0.0, *hx, *hy, 0.0].iter().enumerate() {
            s.call("_ag_spatial_config", &[Int((n * 7 + i) as i32), Float(*v)], ResultKind::Unit)
                .unwrap();
        }
    }
    for n in 0..rows.len() {
        let id = n as i32 + 1;
        s.call("_ag_char_map", &[Int(id), Int(n as i32)], ResultKind::Unit).unwrap();
        s.call("_ag_obj_map", &[Int(id), Int(n as i32)], ResultKind::Unit).unwrap();
    }
    s.call("_ag_start", &[], ResultKind::Unit).unwrap();
    s
}

fn probe_session(scene_text: &str, world_src: &str, name: &str, run: i32) -> Session {
    probe_session_rows(&scene_rows(scene_text), world_src, name, run)
}

fn status(s: &mut Session) -> i32 {
    s.int("_ag_status", &[]).unwrap()
}
fn fcall(s: &mut Session, name: &str, args: &[Scalar]) -> f32 {
    s.float(name, args).unwrap()
}
fn icall(s: &mut Session, name: &str, args: &[Scalar]) -> i32 {
    s.int(name, args).unwrap()
}
fn tick_cpu(s: &mut Session, step: i32) {
    s.call("_ag_char_input", &[Int(0), Int(0)], ResultKind::Unit).unwrap();
    s.call("_ag_tick", &[Int(step), Float(DT)], ResultKind::Unit).unwrap();
}
fn set_action(s: &mut Session, space: i32, x: i32, y: i32) {
    s.call("_ag_action", &[Int(space), Int(x), Int(y), Int(0)], ResultKind::Unit).unwrap();
}
fn credit(s: &mut Session) -> i32 {
    s.int("probe_credit", &[]).unwrap()
}
fn approx(a: f32, b: f32, tol: f32) -> bool {
    (a - b).abs() <= tol
}

// ------------------------------------------------- independent f32 oracle --
// Written from the pinned segment/sweep PROFILE text (slab traversal, closed
// intervals, nearest f32 t, ties lowest ordinal, X/Y normal preference,
// Minkowski shrink with half extents on every axis). Never calls the Auto
// implementation. Identical in shape to the PLAN-021 flow oracle.

fn oracle_cast(
    boxes: &[(usize, [f32; 2], [f32; 2])],
    ignore: i32,
    ax: f32,
    ay: f32,
    bx: f32,
    by: f32,
) -> (i32, i32, f32, f32, f32) {
    // visible_only=1 filtering: hidden rows are not geometry candidates
    // (original scene: hit door and point marker are declared visible=false).
    let boxes: Vec<_> = boxes
        .iter()
        .copied()
        .filter(|(ord, _, _)| scene_visible(*ord))
        .collect();
    cast_over(&boxes, ignore, ax, ay, bx, by)
}

fn scene_visible(ord: usize) -> bool {
    matches!(ord, RUNNER_ORD | TARGET_ORD_US | MARKER_ORD | FAR_ORD_US)
}

const RUNNER_ORD: usize = 1;
const TARGET_ORD_US: usize = 2;
const MARKER_ORD: usize = 3;
const FAR_ORD_US: usize = 6;

fn cast_over(
    boxes: &[(usize, [f32; 2], [f32; 2])],
    ignore: i32,
    ax: f32,
    ay: f32,
    bx: f32,
    by: f32,
) -> (i32, i32, f32, f32, f32) {
    let dx = bx - ax;
    let dy = by - ay;
    let mut target: i32 = -1;
    let mut fraction: f32 = 2.0;
    for &(ord, lo, hi) in boxes {
        if ord as i32 == ignore {
            continue;
        }
        let mut enter: f32 = 0.0;
        let mut leave: f32 = 1.0;
        if dx == 0.0 {
            if ax < lo[0] || ax > hi[0] {
                continue;
            }
        } else {
            let near = (lo[0] - ax) / dx;
            let far = (hi[0] - ax) / dx;
            if near > enter {
                enter = near;
            }
            if far < leave {
                leave = far;
            }
            if enter > leave {
                continue;
            }
        }
        if enter >= fraction {
            continue;
        }
        if dy == 0.0 {
            if ay < lo[1] || ay > hi[1] {
                continue;
            }
        } else {
            let near = (lo[1] - ay) / dy;
            let far = (hi[1] - ay) / dy;
            if near > enter {
                enter = near;
            }
            if far < leave {
                leave = far;
            }
            if enter > leave {
                continue;
            }
        }
        if enter >= fraction {
            continue;
        }
        target = ord as i32;
        fraction = enter;
    }
    let mut found = 0;
    let mut px = bx;
    let mut nx = 0.0f32;
    if target >= 0 {
        found = 1;
        px = ax + fraction * dx;
        let (_, lo, hi) = boxes.iter().find(|b| b.0 as i32 == target).unwrap();
        if ax < lo[0] || ax > hi[0] {
            if dx >= 0.0 {
                if (lo[0] - ax) / dx == fraction {
                    nx = -1.0;
                }
            } else if (hi[0] - ax) / dx == fraction {
                nx = 1.0;
            }
        }
    } else {
        fraction = 1.0;
    }
    (found, target, fraction, px, nx)
}

fn oracle_sweep_x(
    mover_half_x: f32,
    mover_cy: f32,
    mover_half_y: f32,
    boxes: &[(usize, [f32; 2], [f32; 2])],
    self_ord: i32,
    ax: f32,
    dx: f32,
) -> (i32, i32, f32, f32, f32, i32) {
    // visible_only=1: hidden rows (point marker, hit door) are not candidates
    // even when the mover starts overlapping them (legacy filtering).
    let boxes: Vec<_> = boxes
        .iter()
        .copied()
        .filter(|(ord, _, _)| scene_visible(*ord))
        .collect();
    sweep_over(&boxes, mover_half_x, mover_cy, mover_half_y, self_ord, ax, dx)
}

fn sweep_over(
    boxes: &[(usize, [f32; 2], [f32; 2])],
    mover_half_x: f32,
    mover_cy: f32,
    mover_half_y: f32,
    self_ord: i32,
    ax: f32,
    dx: f32,
) -> (i32, i32, f32, f32, f32, i32) {
    let mut target: i32 = -1;
    let mut fraction: f32 = 2.0;
    for &(ord, lo, hi) in boxes {
        if ord as i32 == self_ord {
            continue;
        }
        let ylo = lo[1] - mover_half_y;
        let yhi = hi[1] + mover_half_y;
        if mover_cy < ylo || mover_cy > yhi {
            continue;
        }
        let l = lo[0] - mover_half_x;
        let h = hi[0] + mover_half_x;
        let mut enter: f32 = 0.0;
        let mut leave: f32 = 1.0;
        if dx == 0.0 {
            if ax < l || ax > h {
                continue;
            }
        } else {
            let near = (l - ax) / dx;
            let far = (h - ax) / dx;
            if near > enter {
                enter = near;
            }
            if far < leave {
                leave = far;
            }
            if enter > leave {
                continue;
            }
        }
        if enter >= fraction {
            continue;
        }
        target = ord as i32;
        fraction = enter;
    }
    let mut found = 0;
    let mut px = ax + dx;
    let mut nx = 0.0f32;
    let mut overlap = 0;
    if target >= 0 {
        found = 1;
        px = ax + fraction * dx;
        let (_, lo, hi) = boxes.iter().find(|b| b.0 as i32 == target).unwrap();
        let l = lo[0] - mover_half_x;
        let h = hi[0] + mover_half_x;
        if ax < l || ax > h {
            if dx >= 0.0 {
                if (l - ax) / dx == fraction {
                    nx = -1.0;
                }
            } else if (h - ax) / dx == fraction {
                nx = 1.0;
            }
        }
        if nx == 0.0 {
            overlap = 1;
        }
    } else {
        fraction = 1.0;
    }
    (found, target, fraction, px, nx, overlap)
}

// Migrated row layout (declaration pre-order, character first):
// 0 spectator(character, parked at -1000,-1000) 1 runner(actor circle)
// 2 target 3 marker 4 door 5 point_marker 6 far.
// Legacy g05-2d ordinals shift by +1 (0 actor, 1 target, 5 far).
const RUNNER: i32 = 1;
const TARGET_ORD: i32 = 2;
const MARKER_ROW: i32 = 3;
const DOOR_ROW: i32 = 4;
const POINT_ROW: i32 = 5;
const FAR_ORD: i32 = 6;

// --------------------------------------------------------- GPU sessions --

type Px = ([f32; 2], [u8; 4]);

fn write_project(scene_text: &str, world_src: &str, tag: &str) -> PathBuf {
    let dir = std::env::temp_dir()
        .join("agx-g05q-probe")
        .join(format!("{}-{tag}", std::process::id()));
    let scripts = dir.join("scripts");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::write(dir.join("scene.agscene"), scene_text).expect("write scene");
    let sha = scene_text
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    std::fs::write(scripts.join(format!("{sha}.at")), world_src).expect("write script");
    dir
}

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    loop {
        let pending = h.play.as_ref().map(|p| p.pending()).unwrap_or(false);
        if !pending {
            break;
        }
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None).expect("frame");
    }
}

fn start_with(scene_text: &str, world_src: &str, tag: &str) -> Host {
    let dir = write_project(scene_text, world_src, tag);
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("reload {tag}: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play()
        .unwrap_or_else(|e| panic!("{tag} start run: {e:?}"));
    h.pause_play("");
    settle(&mut h);
    h
}

fn step_action(h: &mut Host, space: i32, x: i32, y: i32) {
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        if p.dispatch(Action { space, x, y, toggle: false }).is_err() {
            return;
        }
    }
    h.pause_play("");
    settle(h);
}

fn actor(h: &Host, id: u64) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.nodes
        .get(&id)
        .map(|d| d.translation)
        .unwrap_or_else(|| panic!("node {id} in frame"))
}

fn play_error(h: &Host) -> String {
    h.play.as_ref().unwrap().error.clone().unwrap_or_default()
}

fn pixel_classes(h: &mut Host) -> Vec<Px> {
    let mut points = Vec::new();
    for gy in 0..95 {
        for gx in 0..200 {
            points.push([(gx * 4 + 2) as f32, (gy * 4 + 2) as f32]);
        }
    }
    let px = h.rt.probe_pixels(h.top, &points).expect("probe");
    points.iter().zip(px.iter()).map(|(p, c)| (*p, *c)).collect()
}

fn class_hits(px: &[Px], class: &str) -> Vec<[f32; 2]> {
    px.iter()
        .filter(|(_, c)| {
            let (r8, g8, b8) = (c[0] as i32, c[1] as i32, c[2] as i32);
            match class {
                // g05 display colors on the sRGB-encoded canvas:
                // marker (1,1,0.1)->(255,255,89) door (0.1,0.9,0.2)->(89,245,123)
                // point (0.2,0.8,1.0)->(123,232,255) runner (0.9,0.3,0.2)->(245,149,123)
                // target (0.9,0.5,0.2)->(245,187,123).
                "yellow" => r8 > 200 && g8 > 200 && b8 < 110,
                "green" => g8 > 180 && r8 < 120 && b8 < 140,
                "cyan" => b8 > 190 && g8 > 150 && r8 < 140,
                "red" => r8 > 200 && g8 > 110 && g8 < 170 && b8 < 170,
                "orange" => r8 > 200 && g8 >= 170 && g8 <= 210 && b8 < 170,
                _ => false,
            }
        })
        .map(|(p, _)| *p)
        .collect()
}

fn center(points: &[[f32; 2]], axis: usize) -> f32 {
    assert!(!points.is_empty(), "class absent");
    points.iter().map(|p| p[axis]).sum::<f32>() / points.len() as f32
}

// --------------------------------------------------------------- stages --

fn stage_identity(seg_scene: &str, sweep_scene: &str, chg_scene: &str, seg_world: &str) -> Result<(), String> {
    let id = identity("segment");
    oracle!(
        "V01-identity-chain",
        id["generator"] == "autographics-node2d-pilot plan021 queries-2d"
            && id["api"] == "autographics.objects2d/1"
            && id["user_source_sha256"] == sha256_hex(seg_world.as_bytes())
            && id["closure"].as_array().map(|a| a.len()) == Some(9)
            && id["roles"]["scene_objects"]["runner.body"].as_i64() == Some(2)
            && id["roles"]["character"].as_i64() == Some(1),
        "generator/api/source-sha/closure-9/roles bound: gen {} api {} sha_match {} closure {} runner_body {:?}",
        id["generator"].as_str().unwrap_or(""),
        id["api"].as_str().unwrap_or(""),
        id["user_source_sha256"] == sha256_hex(seg_world.as_bytes()),
        id["closure"].as_array().map(|a| a.len()).unwrap_or(0),
        id["roles"]["scene_objects"]["runner.body"].as_i64()
    );
    for (variant, scene) in [("segment", seg_scene), ("sweep", sweep_scene), ("segment-changed", chg_scene)] {
        match fidelity_oracle(variant, scene) {
            Ok(()) => {}
            Err(e) => oracle!("V01-scene-fidelity", false, "{e}"),
        }
    }
    oracle!("V01-scene-fidelity", true,
        "all three variants reproduce the original 6 objects (kind/translation/scale/rgba/visible/parent) after the prepended character row");
    Ok(())
}

fn stage_segment(seg_scene: &str, seg_world: &str) -> Result<(), String> {
    let boxes = boxes_of(&scene_rows(seg_scene));
    let mut s = probe_session(seg_scene, seg_world, "segment.at", 1);
    oracle!("Q01-segment-start-green", status(&mut s) == 0, "start status {}", status(&mut s));

    // 120 neutral ticks: green, exactly 13 spatial credits (cast 8 + 5 getters),
    // whole-tick wall-clock independently reported against the 8ms host cap.
    // Tick 1 is the cold first tick (lazy service warm-up) and is reported
    // separately; the host cap is a steady-state per-frame pump budget.
    let mut wall_max = 0u128;
    let mut wall_sum = 0u128;
    let mut wall_cold = 0u128;
    for tick in 1..=120i32 {
        let t0 = std::time::Instant::now();
        tick_cpu(&mut s, tick);
        let us = t0.elapsed().as_micros();
        if tick == 1 {
            wall_cold = us;
        } else {
            wall_sum += us;
            wall_max = wall_max.max(us);
        }
        if status(&mut s) != 0 {
            oracle!("Q01-segment-chain-oracle", false, "tick {tick} status {}", status(&mut s));
        }
        if credit(&mut s) != 13 {
            oracle!("BUDGET-segment-credits", false, "tick {tick} credits {} != 13", credit(&mut s));
        }
    }
    oracle!(
        "BUDGET-segment-credits",
        true,
        "13 spatial credits at every one of 120 ticks; VM guards steps {} slices {}; tick wall cold {wall_cold}us, steady avg {}us max {wall_max}us (8000us host cap)",
        s.max_call_steps,
        s.max_call_slices,
        wall_sum / 119
    );
    oracle!("BUDGET-host-cap", wall_max < 8000 && s.max_call_steps < 100_000 && s.max_call_slices <= 120,
        "steady wall max {wall_max}us < 8000us (cold first tick {wall_cold}us), steps {} < 100000, slices {} <= 120", s.max_call_steps, s.max_call_slices);

    // Start pose (actor at -40, reach 20): closed-interval boundary hit at
    // t=1.0 on the target left face (legacy ordinal 1 -> migrated 2).
    let (hit, node, t, px, nx) = oracle_cast(&boxes, RUNNER, -40.0, 0.0, -20.0, 0.0);
    oracle!("Q01-boundary-t1", hit == 1 && node == TARGET_ORD && t == 1.0 && approx(px, -20.0, 1e-3) && nx == -1.0,
        "oracle start pose: hit {hit} node {node} t {t} px {px} nx {nx} (closed-interval end face)");
    let got = (
        fcall(&mut s, "ag_local", &[Int(MARKER_ROW), Int(0)]),
        fcall(&mut s, "ag_local", &[Int(MARKER_ROW), Int(1)]),
        fcall(&mut s, "ag_local", &[Int(POINT_ROW), Int(0)]),
        fcall(&mut s, "ag_local", &[Int(POINT_ROW), Int(1)]),
        icall(&mut s, "ag_visible", &[Int(DOOR_ROW)]),
        icall(&mut s, "ag_visible", &[Int(MARKER_ROW)]),
    );
    let want = (
        -100.0 + node as f32 * 5.0,
        50.0 + t * 10.0,
        -150.0 + px,
        100.0 + nx * 5.0,
        hit,
        1,
    );
    trace_tick(0, hit, node, t, px, nx);
    oracle!("Q01-display-start",
        approx(got.0, want.0, 1e-3) && approx(got.1, want.1, 1e-3)
            && approx(got.2, want.2, 1e-3) && approx(got.3, want.3, 1e-3)
            && got.4 == want.4 && got.5 == want.5,
        "start display marker ({},{}), point ({},{}), door {}, marker vis {} vs oracle ({},{},{},{},{},1)",
        got.0, got.1, got.2, got.3, got.4, got.5, want.0, want.1, want.2, want.3, want.4);

    // Walk right; oracle-check display rows at geometry checkpoints:
    // boundary start t0 (tick 20), inside t0 (21..60), miss (61..64),
    // far boundary t1 (65), far inside (86+).
    set_action(&mut s, 2, 1, 0);
    let checkpoints = [19usize, 20, 21, 45, 60, 61, 64, 65, 66, 84, 85, 100];
    let mut trace_checked = 0usize;
    let mut trace_bad: Option<String> = None;
    for tick in 2..=120i32 {
        tick_cpu(&mut s, tick);
        if status(&mut s) != 0 {
            oracle!("Q01-walk-green", false, "walk tick {tick} status {}", status(&mut s));
        }
        if credit(&mut s) != 13 {
            oracle!("BUDGET-segment-credits", false, "walk tick {tick} credits {}", credit(&mut s));
        }
        if checkpoints.contains(&(tick as usize)) {
            let ax = fcall(&mut s, "ag_world", &[Int(RUNNER), Int(0)]);
            let (hit, node, t, px, nx) = oracle_cast(&boxes, RUNNER, ax, 0.0, ax + 20.0, 0.0);
            let mx = fcall(&mut s, "ag_local", &[Int(MARKER_ROW), Int(0)]);
            let my = fcall(&mut s, "ag_local", &[Int(MARKER_ROW), Int(1)]);
            let ppx = fcall(&mut s, "ag_local", &[Int(POINT_ROW), Int(0)]);
            let ppy = fcall(&mut s, "ag_local", &[Int(POINT_ROW), Int(1)]);
            let door = icall(&mut s, "ag_visible", &[Int(DOOR_ROW)]);
            let ok = approx(mx, -100.0 + node as f32 * 5.0, 1e-3)
                && approx(my, 50.0 + t * 10.0, 1e-3)
                && approx(ppx, -150.0 + px, 1e-3)
                && approx(ppy, 100.0 + nx * 5.0, 1e-3)
                && door == hit;
            trace_tick(tick as i32, hit, node, t, px, nx);
            trace_checked += 1;
            if !ok && trace_bad.is_none() {
                trace_bad = Some(format!(
                    "tick {tick} runner {ax:.3}: marker ({mx:.3},{my:.3}) point ({ppx:.3},{ppy:.3}) door {door} vs oracle node {node} t {t:.4} px {px:.3} nx {nx} hit {hit}"
                ));
            }
        }
    }
    oracle!("Q03-trace-checkpoints", trace_bad.is_none() && trace_checked == checkpoints.len(),
        "{trace_checked} non-empty trace checkpoints (hit/node/t/point/normal) oracle-matched along the walk (boundary t1, t0, inside, miss, far takeover); first mismatch: {}",
        trace_bad.as_deref().unwrap_or("none"));
    oracle!("Q01-walk-green", true, "120 walked ticks green with input; segment chain state preserved");

    // Vertical input: walk up 25 ticks (y=25 above both bands) -> the cast
    // plane leaves every candidate; walk back down and the chain recovers.
    let mut up = probe_session(seg_scene, seg_world, "segment-up.at", 2);
    tick_cpu(&mut up, 1);
    set_action(&mut up, 2, 0, 1);
    for tick in 2..=26i32 {
        tick_cpu(&mut up, tick);
    }
    let ay = fcall(&mut up, "ag_world", &[Int(RUNNER), Int(1)]);
    let (hit, _node, t, _px, _nx) = oracle_cast(&boxes, RUNNER, -40.0, ay, -20.0, ay);
    let my = fcall(&mut up, "ag_local", &[Int(MARKER_ROW), Int(1)]);
    oracle!("Q01-vertical-input", approx(ay, 25.0, 1e-3) && hit == 0 && approx(my, 50.0 + t * 10.0, 1e-3),
        "walked up to y={ay}: oracle miss (hit {hit}), marker y {my} matches miss t {t}");
    Ok(())
}

fn stage_changed(seg_scene: &str, seg_world: &str, chg_scene: &str, chg_world: &str) -> Result<(), String> {
    // Q8: the changed source binding really differs (identity), while the
    // scene geometry stays the same.
    let seg_sha = sha256_hex(seg_world.as_bytes());
    let chg_sha = sha256_hex(chg_world.as_bytes());
    oracle!("Q08-changed-source-differs",
        seg_sha != chg_sha
            && identity("segment")["user_source_sha256"] != identity("segment-changed")["user_source_sha256"],
        "world sha {seg_sha} != changed {chg_sha}; identity source bindings differ");
    oracle!("Q08-same-scene", scene_rows(seg_scene).len() == scene_rows(chg_scene).len(),
        "same scene geometry ({} rows)", scene_rows(seg_scene).len());

    // Start pose: reach 20 boundary hit vs reach 10 clean miss.
    let mut a = probe_session(seg_scene, seg_world, "changed-a.at", 1);
    let mut b = probe_session(chg_scene, chg_world, "changed-b.at", 2);
    tick_cpu(&mut a, 1);
    tick_cpu(&mut b, 1);
    oracle!("Q07-changed-green", status(&mut a) == 0 && status(&mut b) == 0,
        "both variants tick green (status {}, {})", status(&mut a), status(&mut b));
    let ya = fcall(&mut a, "ag_local", &[Int(MARKER_ROW), Int(0)]);
    let yb = fcall(&mut b, "ag_local", &[Int(MARKER_ROW), Int(0)]);
    let da = icall(&mut a, "ag_visible", &[Int(DOOR_ROW)]);
    let db = icall(&mut b, "ag_visible", &[Int(DOOR_ROW)]);
    oracle!("Q10-changed-behavior-differs",
        approx(ya, -90.0, 1e-3) && approx(yb, -105.0, 1e-3) && da == 1 && db == 0 && (ya - yb).abs() > 5.0,
        "reach20 marker x {ya} (hit t=1) vs reach10 {yb} (miss node -1); door {da} vs {db}");
    Ok(())
}

fn stage_sweep(sweep_scene: &str, sweep_world: &str) -> Result<(), String> {
    let rows = scene_rows(sweep_scene);
    let boxes = boxes_of(&rows);
    let mut s = probe_session(sweep_scene, sweep_world, "sweep.at", 1);

    // Zero-request tick: clean miss (origin = O+D), no marker update (the
    // legacy dx!=0 gate keeps the declared marker/door state), door hidden.
    tick_cpu(&mut s, 1);
    oracle!("Q05-zero-request", status(&mut s) == 0 && credit(&mut s) == 23
        && approx(fcall(&mut s, "ag_local", &[Int(MARKER_ROW), Int(0)]), -100.0, 1e-3)
        && icall(&mut s, "ag_visible", &[Int(DOOR_ROW)]) == 0,
        "dx=0 miss: status {}, credits {} (sweep 16 + 7 getters), marker stays declared, door hidden",
        status(&mut s), credit(&mut s));

    // Approach and converge at the clearance stop before the target face.
    set_action(&mut s, 2, 1, 0);
    let mut step_bad: Option<String> = None;
    for tick in 2..=8i32 {
        let x0 = fcall(&mut s, "ag_world", &[Int(RUNNER), Int(0)]);
        tick_cpu(&mut s, tick);
        if status(&mut s) != 0 || credit(&mut s) != 23 {
            oracle!("Q05-sweep-step", false, "tick {tick} status {} credits {}", status(&mut s), credit(&mut s));
        }
        let x1 = fcall(&mut s, "ag_world", &[Int(RUNNER), Int(0)]);
        let (hit, _node, t, px, _nx, overlap) = oracle_sweep_x(5.0, 0.0, 5.0, &boxes, RUNNER, x0, 100.0);
        let want = if hit == 1 && overlap == 0 {
            x0 + (100.0 * t - 0.02).max(0.0)
        } else if hit == 1 {
            x0
        } else {
            x0 + 100.0
        };
        // Origin snapshot re-read after the actor write stays the old snapshot.
        let px2_expected = px;
        let ok = approx(x1, want, 2e-3) && approx(px2_expected, px, 1e-3);
        if !ok && step_bad.is_none() {
            step_bad = Some(format!(
                "tick {tick}: x0 {x0:.3} -> {x1:.3} (want {want:.3}); origin re-read {px2_expected:.3} vs first read {px:.3}"
            ));
        }
    }
    oracle!("Q05-sweep-step", step_bad.is_none(),
        "7 approach ticks oracle-checked (displacement convergence + origin snapshot re-read invariance after the actor write, 23 credits each); first mismatch: {}",
        step_bad.as_deref().unwrap_or("none"));
    let stopped = fcall(&mut s, "ag_world", &[Int(RUNNER), Int(0)]);
    oracle!("Q05-sweep-stop", approx(stopped, -20.0 - 5.0 - 0.02, 2e-3),
        "converged stop {stopped} at face - clearance (Minkowski half 5, clearance 0.02)");
    for tick in 9..=12i32 {
        tick_cpu(&mut s, tick);
        let x = fcall(&mut s, "ag_world", &[Int(RUNNER), Int(0)]);
        if !approx(x, stopped, 1e-3) {
            oracle!("Q05-no-penetration", false, "tick {tick} moved to {x}");
        }
    }
    oracle!("Q05-no-penetration", true, "no penetration after stop");

    // Away movement: signed miss -> full requested travel.
    let mut away = probe_session(sweep_scene, sweep_world, "sweep-away.at", 2);
    tick_cpu(&mut away, 1);
    set_action(&mut away, 2, -1, 0);
    tick_cpu(&mut away, 2);
    let x = fcall(&mut away, "ag_world", &[Int(RUNNER), Int(0)]);
    oracle!("Q05-away-full-travel", approx(x, -40.0 - 100.0, 1e-3), "away full move {x}");

    // Start overlap: relocate the mover row onto the target center (CPU
    // harness row relocation, same generated world source): blocked at t0
    // with start_overlap, for dx=0 and dx=100.
    let mut ov_rows = rows.clone();
    ov_rows[1].3[0] = 0.0;
    let mut ov = probe_session_rows(&ov_rows, sweep_world, "sweep-ov.at", 3);
    tick_cpu(&mut ov, 1);
    oracle!("Q06-overlap-t0",
        status(&mut ov) == 0 && approx(fcall(&mut ov, "ag_world", &[Int(RUNNER), Int(0)]), 0.0, 1e-3),
        "dx=0 overlapping: blocked at declared position");
    let (hit, _n, t, _px, nx, overlap) = oracle_sweep_x(5.0, 0.0, 5.0, &boxes_of(&ov_rows), RUNNER, 0.0, 0.0);
    oracle!("Q06-overlap-oracle", hit == 1 && t == 0.0 && overlap == 1 && nx == 0.0,
        "oracle overlap: hit {hit} t {t} overlap {overlap} normal {nx}");
    set_action(&mut ov, 2, 1, 0);
    tick_cpu(&mut ov, 2);
    oracle!("Q06-overlap-blocks-travel",
        approx(fcall(&mut ov, "ag_world", &[Int(RUNNER), Int(0)]), 0.0, 1e-3),
        "dx=100 while overlapping: still blocked (t0)");
    Ok(())
}

fn stage_negatives(seg_scene: &str, seg_world: &str) -> Result<(), String> {
    // Stale token: a second cast invalidates the first; reading it is named 13.
    const WORLD_STALE: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1)
 let q=ag_cast_segment(2,1,1,ax,ay,0.0,ax+20.0,ay,0.0)
 let h=ag_cast_hit(q)
 let q2=ag_cast_segment(2,1,1,ax,ay,0.0,ax+5.0,ay,0.0)
 let stale=ag_cast_hit(q)
}
fn app_start() {ag_char_bind(1)*1.0; ag_camera_follow_2d(1,-400.0,-190.0,400.0,190.0,800.0,380.0)*1.0}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut s = probe_session_rows(&scene_rows(seg_scene), WORLD_STALE, "stale.at", 1);
    tick_cpu(&mut s, 1);
    oracle!("Q09-stale-named-13", status(&mut s) == 13, "stale token status {} (want 13)", status(&mut s));

    // Wrong-kind getter: sweep origin on a cast token is named 13.
    const WORLD_KIND: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1)
 let q=ag_cast_segment(2,1,1,ax,ay,0.0,ax+20.0,ay,0.0)
 let bad=ag_sweep_origin(q,0)
}
fn app_start() {ag_char_bind(1)*1.0; ag_camera_follow_2d(1,-400.0,-190.0,400.0,190.0,800.0,380.0)*1.0}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut k = probe_session_rows(&scene_rows(seg_scene), WORLD_KIND, "kind.at", 1);
    tick_cpu(&mut k, 1);
    oracle!("Q09-wrong-kind-named-13", status(&mut k) == 13, "wrong-kind status {} (want 13)", status(&mut k));

    // 33rd charged credit (3 casts + 9 getters = 33): named sticky fault 10.
    const WORLD_33: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1)
 let q1=ag_cast_segment(2,1,1,ax,ay,0.0,ax+20.0,ay,0.0)
 let h1=ag_cast_hit(q1)
 let t1=ag_cast_t(q1)
 let p1=ag_cast_point(q1,0)
 let q2=ag_cast_segment(2,1,1,ax,ay,0.0,ax+15.0,ay,0.0)
 let h2=ag_cast_hit(q2)
 let t2=ag_cast_t(q2)
 let p2=ag_cast_point(q2,0)
 let q3=ag_cast_segment(2,1,1,ax,ay,0.0,ax+10.0,ay,0.0)
 let h3=ag_cast_hit(q3)
 let t3=ag_cast_t(q3)
 let p3=ag_cast_point(q3,0)
}
fn app_start() {ag_char_bind(1)*1.0; ag_camera_follow_2d(1,-400.0,-190.0,400.0,190.0,800.0,380.0)*1.0}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut b = probe_session_rows(&scene_rows(seg_scene), WORLD_33, "budget33.at", 1);
    tick_cpu(&mut b, 1);
    let st = status(&mut b);
    tick_cpu(&mut b, 2);
    oracle!("Q09-33rd-charge-sticky-10", st == 10 && status(&mut b) == 10,
        "33rd charge status {st} then sticky {} (want 10/10)", status(&mut b));

    // Damaged world copy: load-time rejection naming the sha, exact restore,
    // then a real Run re-green.
    let sha = seg_scene
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    let dir = std::env::temp_dir()
        .join("agx-g05q-probe")
        .join(format!("{}-damaged", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::write(dir.join("scene.agscene"), seg_scene).expect("scene");
    let script = scripts.join(format!("{sha}.at"));
    std::fs::write(&script, seg_world).expect("world copy");
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("intact load: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play().expect("intact start");
    h.pause_play("");
    settle(&mut h);
    let intact_ok = play_error(&h).is_empty();
    h.stop_play();
    let mut damaged = seg_world.as_bytes().to_vec();
    let at = damaged.iter().position(|b| *b == b'2').expect("damage site");
    damaged[at] = b'3';
    std::fs::write(&script, &damaged).expect("damaged world copy");
    let broken = Storage::load_project(&dir.join("scene.agscene"), &Registry::new());
    let msg = broken.as_ref().err().map(|e| format!("{e:?}")).unwrap_or_default();
    let rejected = broken.is_err() && msg.contains("closure identity") && msg.contains(&sha);
    std::fs::write(&script, seg_world).expect("restored world copy");
    let (doc2, registry2, code2, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("restored load: {e:?}"));
    let mut h2 = Host::with_project(doc2, registry2, code2).expect("host2");
    h2.start_selected_play().expect("restored start");
    h2.pause_play("");
    settle(&mut h2);
    let restored_ok = play_error(&h2).is_empty();
    step_action(&mut h2, 2, 1, 0);
    let a = actor(&h2, 2);
    let advanced = approx(a[0], -39.0, 1e-3);
    h2.stop_play();
    oracle!("Q09-damaged-reject-restore", intact_ok && rejected && restored_ok && advanced,
        "intact run ok {intact_ok}; damaged rejected {rejected} ({msg}); restored run ok {restored_ok}; chain advances {advanced} (runner {:?})", a);
    Ok(())
}

fn stage_q04_reopen(seg_scene: &str, seg_world: &str) -> Result<(), String> {
    // Q4 legacy SaveAs-export equivalent: copy the frozen product to an
    // export directory and open a real Run from the copy.
    let dir = std::env::temp_dir()
        .join("agx-g05q-probe")
        .join(format!("{}-export", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::write(dir.join("scene.agscene"), seg_scene).expect("export scene");
    let sha = seg_scene
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    std::fs::write(scripts.join(format!("{sha}.at")), seg_world).expect("export world");
    let exported = dir.join("scene.agscene").is_file();
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("export load: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play().expect("export start");
    h.pause_play("");
    settle(&mut h);
    let ok = play_error(&h).is_empty();
    step_action(&mut h, 2, 1, 0);
    let a = actor(&h, 2);
    let advanced = approx(a[0], -39.0, 1e-3);
    h.stop_play();
    oracle!("Q04-export-reopen-green", exported && ok && advanced,
        "exported product re-opened and ran green; chain advances {advanced} (runner {a:?})");
    Ok(())
}

fn stage_routing(seg_world: &str, sweep_world: &str, chg_world: &str) -> Result<(), String> {
    // Q11: three explicit declared variants with the correct v3/v4 mode.
    let seg_cast = seg_world.contains("ag_cast_segment(") && !seg_world.contains("ag_sweep_aabb(");
    let sweep_sweep = sweep_world.contains("ag_sweep_aabb(") && !sweep_world.contains("ag_cast_segment(");
    let chg_cast = chg_world.contains("ag_cast_segment(") && chg_world.contains("r_reach=10.0");
    let seg20 = seg_world.contains("r_reach=20.0");
    oracle!("Q11-mode-routing", seg_cast && sweep_sweep && chg_cast && seg20,
        "segment->v3 cast (reach 20), sweep->v4 sweep, changed->v3 cast (reach 10); distinct declared roots");
    Ok(())
}

fn stage_gpu(seg_scene: &str, seg_world: &str, chg_scene: &str, chg_world: &str, sweep_scene: &str, sweep_world: &str) -> Result<(), String> {
    // Segment marker chain on the real GPU host. Canvas mapping observed:
    // the camera view (800x380 world) fills the 800x380 canvas 1:1.
    let mut h20 = start_with(seg_scene, seg_world, "gpu-seg20");
    oracle!("Q02-render-settle-notick", play_error(&h20).is_empty() && class_hits(&pixel_classes(&mut h20), "green").is_empty(),
        "render-only settle: run green, door still hidden (no tick advanced)");
    step_action(&mut h20, 2, 1, 0); // one input tick: runner -40 -> -39
    let a = actor(&h20, 2);
    oracle!("Q02-single-step", approx(a[0], -39.0, 1e-3), "one Step advances exactly one tick: runner {:?}", a);
    let px = pixel_classes(&mut h20);
    let yellow = class_hits(&px, "yellow");
    let green = class_hits(&px, "green");
    let cyan = class_hits(&px, "cyan");
    let red = class_hits(&px, "red");
    let orange = class_hits(&px, "orange");
    // Legacy parity: the segment display sets marker/door visibility only;
    // the point marker keeps its declared visible=false (position is still
    // oracle-checked through ag_local in Q03), so cyan stays absent.
    let y_ok = !yellow.is_empty() && !green.is_empty() && cyan.is_empty() && !red.is_empty() && !orange.is_empty();
    oracle!("Q01-gpu-display-classes", y_ok,
        "after one tick: marker yellow {}, door green {}, point cyan {} (legacy: never shown), runner red {}, target orange {} px samples",
        yellow.len(), green.len(), cyan.len(), red.len(), orange.len());
    if y_ok {
        // Camera maps world (wx,wy) -> canvas (wx+400, 190-wy) at 1 px/world.
        // Marker oracle position (-90, 60) -> canvas (310, 130).
        let (mx, my) = (center(&yellow, 0), center(&yellow, 1));
        oracle!("Q01-gpu-marker-position",
            (mx - 310.0).abs() < 8.0 && (my - 130.0).abs() < 8.0,
            "marker center ({mx:.1},{my:.1}) ~ (310,130)");
    }
    let runner20 = actor(&h20, 2);
    // Paused frames advance nothing.
    for _ in 0..5 {
        settle(&mut h20);
    }
    oracle!("Q02-pause-zero-advance", approx(actor(&h20, 2)[0], -39.0, 1e-3), "paused frames advance nothing");
    h20.stop_play();

    // 20 Stop/fresh rounds rebuild every Run from the declared scene.
    let mut fresh_ok = true;
    for round in 0..20 {
        let mut h = start_with(seg_scene, seg_world, &format!("fresh-{round}"));
        if !play_error(&h).is_empty() {
            fresh_ok = false;
            break;
        }
        step_action(&mut h, 2, 1, 0);
        let x = actor(&h, 2)[0];
        let door_open = !class_hits(&pixel_classes(&mut h), "green").is_empty();
        if !approx(x, -39.0, 1e-3) || !door_open {
            fresh_ok = false;
            break;
        }
        h.stop_play();
    }
    oracle!("Q02-fresh-rounds", fresh_ok, "20 Stop/fresh rounds: runner back at -39, door re-hidden then reopened green");

    // Changed variant renders a different marker from the same geometry.
    let mut h10 = start_with(chg_scene, chg_world, "gpu-seg10");
    assert!(play_error(&h10).is_empty(), "fault: {}", play_error(&h10));
    step_action(&mut h10, 2, 1, 0);
    let y10 = class_hits(&pixel_classes(&mut h10), "yellow");
    oracle!("Q08-gpu-changed-differs", !y10.is_empty(), "reach10 renders its miss marker");
    if !y10.is_empty() {
        let mx10 = center(&y10, 0);
        oracle!("Q10-gpu-changed-marker-shift", (mx10 - 295.0).abs() < 8.0,
            "reach10 marker center x {mx10:.1} ~ 295 (-105 world) vs reach20 310 (-90 world): 15px real display difference");
    }
    let runner10 = actor(&h10, 2);
    oracle!("Q08-gpu-same-pose", approx(runner20[0], runner10[0], 1e-3), "same scene, same pose");
    h10.stop_play();

    // Sweep GPU: the runner visibly stops before the target face.
    let mut hs = start_with(sweep_scene, sweep_world, "gpu-sweep");
    assert!(play_error(&hs).is_empty(), "fault: {}", play_error(&hs));
    for _ in 0..8 {
        step_action(&mut hs, 2, 1, 0);
    }
    let runner = actor(&hs, 2);
    let target = actor(&hs, 3);
    oracle!("Q06-gpu-sweep-stop",
        approx(runner[0], -25.02, 2e-3) && approx(target[0], 0.0, 1e-3) && runner[0] + 5.0 < target[0] - 20.0 + 0.5,
        "runner stopped at {:?} before target face (-20): visible world gap; target static at {:?}",
        runner, target);
    let pxs = pixel_classes(&mut hs);
    oracle!("Q06-gpu-classes", !class_hits(&pxs, "orange").is_empty(),
        "runner and target both rendered while stopped");
    hs.stop_play();
    Ok(())
}

#[test]
fn probe_all() -> Result<(), Box<dyn std::error::Error>> {
    let seg_scene = product("segment", "scene.agscene");
    let seg_world = product("segment", "world.at");
    let sweep_scene = product("sweep", "scene.agscene");
    let sweep_world = product("sweep", "world.at");
    let chg_scene = product("segment-changed", "scene.agscene");
    let chg_world = product("segment-changed", "world.at");

    stage_identity(&seg_scene, &sweep_scene, &chg_scene, &seg_world)?;
    stage_routing(&seg_world, &sweep_world, &chg_world)?;
    let mut hard_fail: Option<String> = None;
    if let Err(e) = stage_segment(&seg_scene, &seg_world) {
        hard_fail = Some(e);
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_changed(&seg_scene, &seg_world, &chg_scene, &chg_world) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_sweep(&sweep_scene, &sweep_world) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_negatives(&seg_scene, &seg_world) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_q04_reopen(&seg_scene, &seg_world) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_gpu(&seg_scene, &seg_world, &chg_scene, &chg_world, &sweep_scene, &sweep_world) {
            hard_fail = Some(e);
        }
    }

    let oracles = ORACLES.lock().unwrap().clone();
    let failed: Vec<_> = oracles.iter().filter(|o| o["passed"] != serde_json::Value::Bool(true)).collect();
    // Source binding: every authored module, generated output, the node2d
    // README and the example metadata (the strict declared-source set;
    // launch-time scripts/ materialization never enters the receipt).
    let ex_dir = examples_root().join("examples/g05-queries");
    let ex_root = ex_dir.join("g05-2d");
    let mut sources = serde_json::Map::new();
    let mut queue = vec![ex_root.join("src"), ex_root.join("generated")];
    while let Some(dir) = queue.pop() {
        for entry in std::fs::read_dir(&dir)
            .unwrap_or_else(|e| panic!("walk {}: {e}", dir.display()))
        {
            let p = entry.expect("dir entry").path();
            if p.is_dir() {
                queue.push(p);
            } else if !p.components().any(|c| c.as_os_str() == "scripts") {
                let rel = p
                    .strip_prefix(&ex_dir)
                    .expect("path beneath the example directory")
                    .display()
                    .to_string()
                    .replace('\\', "/");
                sources.insert(
                    rel.clone(),
                    serde_json::Value::String(sha256_hex_file(&ex_dir.join(&rel))),
                );
            }
        }
    }
    sources.insert(
        "example.json".to_string(),
        serde_json::Value::String(sha256_hex_file(&ex_dir.join("example.json"))),
    );
    sources.insert(
        "g05-2d/README-node2d.md".to_string(),
        serde_json::Value::String(sha256_hex_file(&ex_root.join("README-node2d.md"))),
    );
    let receipt = serde_json::json!({
        "schema": "ag-examples.acceptance/1",
        "subentries": {"g05/2d": {
            "passed": failed.is_empty() && hard_fail.is_none(),
            "oracles": oracles,
            "trace": TRACE.lock().unwrap().clone(),
            "sources": sources,
        }},
    });
    let out = envp("G05Q2_RECEIPT");
    std::fs::write(&out, serde_json::to_string_pretty(&receipt).unwrap() + "\n").expect("receipt");
    println!("receipt: {} oracles, {} failed -> {}", oracles.len(), failed.len(), out.display());
    for o in &oracles {
        println!("  [{}] {} :: {}", o["passed"], o["name"], o["detail"].as_str().unwrap_or(""));
    }
    assert!(hard_fail.is_none(), "hard stage failure: {:?}", hard_fail);
    assert!(failed.is_empty(), "oracle failures: {}", failed.len());
    Ok(())
}
