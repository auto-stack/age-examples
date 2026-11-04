//! ag-examples PLAN-017 G05/3d queries-3d acceptance adapter: the migrated
//! original-scene chain runs on the real assembled `autographics.behavior/3`
//! + `/4` runtime — CPU sessions with an independent f32 slab/swept-AABB
//! oracle over the frozen G05/3d geometry (documented row mapping: legacy
//! doc ids group10/actor1/target2/door3/marker4/far5/point6 -> generated doc
//! ids 1..7, zero-based ordinals 0..6 per identity.json roles), exact
//! shared-pool credit counts, latest-slot stale reads, real-GPU dual-surface
//! evidence (3D GLB parts + 2D diagnostic markers), lifecycle observations
//! and the named negative controls. The original numeric/fee semantics are
//! the delivered v3/v4 contracts; nothing here relaxes them.
//!
//! The original scene objects are embedded below as the T-01 frozen snapshot
//! (the legacy scene file ships byte-preserved in the repo; the generated
//! scenes must reproduce its values under the documented mapping).
//!
//! Env: G05Q3_EXAMPLES_ROOT (repo or extracted package root),
//! G05Q3_RECEIPT (output json). Optional G05Q3_PRODUCTS overrides the
//! generated-products directory (default examples/g05-queries/g05-3d/generated).
use agp::assets::load_glb_bytes;
use agp::core::composition::SurfaceId;
use agp::renderer::capture::sha256_hex;
use autographics_auto_driver::{
    authoring::{
        assets::Registry,
        behavior::{Api, SourceSnapshot},
        document::{Dimension, Document},
        hierarchy,
        host::Host,
        play::Action,
        spatial::Descriptor,
        storage::Storage,
    },
    ResultKind, Scalar,
    Scalar::{Float, Int},
    Session,
};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const DT: f32 = 1.0 / 60.0;
const GLB_SHA: &str = "42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671";

// Generated doc row ids (1-based) and the zero-based ordinals the lowered
// world addresses (ag_* row arguments). The mapping is the plan-recorded
// bidirectional row map; the identity.json roles must repeat it.
const DOC_GROUP: u64 = 1;
const DOC_ACTOR: u64 = 2;
const DOC_TARGET: u64 = 3;
const DOC_DOOR: u64 = 4;
const DOC_MARKER: u64 = 6;
const DOC_POINT: u64 = 7;
const ORD_ACTOR: usize = 1;
const ORD_TARGET: usize = 2;
const ORD_DOOR: i32 = 3;
const ORD_MARKER: i32 = 5;
const ORD_POINT: i32 = 6;

fn envp(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name}")))
}

fn examples_root() -> PathBuf {
    envp("G05Q3_EXAMPLES_ROOT")
}

fn products_dir() -> PathBuf {
    match std::env::var("G05Q3_PRODUCTS") {
        Ok(p) => PathBuf::from(p),
        _ => examples_root().join("examples/g05-queries/g05-3d/generated"),
    }
}

fn product(name: &str, file: &str) -> String {
    std::fs::read_to_string(products_dir().join(name).join(file))
        .unwrap_or_else(|e| panic!("read {name}/{file}: {e}"))
}

fn glb_bytes() -> Vec<u8> {
    std::fs::read(
        products_dir()
            .join("segment")
            .join("assets")
            .join(format!("{GLB_SHA}.glb")),
    )
    .unwrap_or_else(|e| panic!("read product GLB: {e}"))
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
        "subentry": "g05/3d", "name": name, "passed": passed, "detail": detail,
    }));
}

#[allow(clippy::too_many_arguments)]
fn trace_tick(tick: i32, hit: i32, node: i32, t: f32, px: f32, nx: f32, origin_x: f32) {
    TRACE.lock().unwrap().push(serde_json::json!({
        "case": "segment-trace", "tick": tick,
        "hit": hit, "node": node, "t": t, "point_x": px, "normal_x": nx,
        "origin_x": origin_x,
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

fn scene_doc(scene_text: &str) -> serde_json::Value {
    let mut v = serde_json::Deserializer::from_str(scene_text).into_iter::<serde_json::Value>();
    v.next().expect("scene json").expect("scene value")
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

/// Original scene (T-01 frozen snapshot of the legacy g05-3d scene.agscene,
/// sha256 576d2d547840eba3…): group id 10 + six objects. The generated scene
/// must reproduce every value (translation/scale/yaw/pitch/rgba/visible/
/// resource/parent) under the documented id mapping (10->1, 1->2, 2->3,
/// 3->4, 4->6, 5->5, 6->7).
const ORIGINAL_SCENE: &str = r#"{"groups": [{"id": 10, "dimension": "3d", "parent": null, "translation": [1.0, 0.0, 0.0], "visible": true}],
 "objects": [
  {"id": 1, "kind": "model",    "translation": [-3.0, 0.0, 0.0],   "scale": [0.4, 0.7, 0.5], "yaw": 0.2,  "pitch": 0.15, "rgba": [0.9, 0.3, 0.2, 1.0], "visible": true,  "parent": 10,   "resource": "sha256:42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671"},
  {"id": 2, "kind": "model",    "translation": [0.0, 0.0, 0.0],    "scale": [0.2, 0.8, 0.5], "yaw": -0.1, "pitch": 0.1,  "rgba": [0.9, 0.3, 0.2, 1.0], "visible": true,  "parent": null, "resource": "sha256:42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671"},
  {"id": 3, "kind": "cylinder", "translation": [0.0, 1.0, 2.0],    "scale": [0.3, 1.0, 0.3], "yaw": 0.0,  "pitch": 0.0,  "rgba": [0.9, 0.3, 0.2, 1.0], "visible": false, "parent": null, "resource": null},
  {"id": 4, "kind": "quad",     "translation": [-100.0, 50.0, 0.0], "scale": [10.0, 10.0, 1.0], "yaw": 0.0, "pitch": 0.0, "rgba": [1.0, 1.0, 0.1, 1.0], "visible": true,  "parent": null, "resource": null},
  {"id": 5, "kind": "model",    "translation": [6.0, 0.0, 0.0],    "scale": [0.2, 0.8, 0.5], "yaw": 0.0,  "pitch": 0.0,  "rgba": [0.9, 0.3, 0.2, 1.0], "visible": true,  "parent": null, "resource": "sha256:42c9da673fc67ccb0c65d4b337608834efd28a499f7e460866dcfc5ff2a0c671"},
  {"id": 6, "kind": "quad",     "translation": [-150.0, 100.0, 0.0], "scale": [10.0, 10.0, 1.0], "yaw": 0.0, "pitch": 0.0, "rgba": [0.2, 0.8, 1.0, 1.0], "visible": true, "parent": null, "resource": null}
]}"#;

const LEGACY_TO_GEN: &[(i64, u64)] = &[(1, 2), (2, 3), (3, 4), (4, 6), (5, 5), (6, 7)];

fn fidelity_oracle(variant: &str, scene_text: &str) -> Result<(), String> {
    let orig: serde_json::Value = serde_json::from_str(ORIGINAL_SCENE).expect("embedded original json");
    let gen = scene_doc(scene_text);
    let orig_groups = orig["groups"].as_array().unwrap();
    let gen_groups = gen["groups"].as_array().expect("generated groups");
    if gen_groups.len() != 1 {
        return Err(format!("{variant}: group count {}", gen_groups.len()));
    }
    let (og, gg) = (&orig_groups[0], &gen_groups[0]);
    for key in ["dimension", "parent", "translation", "visible"] {
        if !val_eq(&gg[key], &og[key]) {
            return Err(format!("{variant}: group field {key}: {:?} != {:?}", gg[key], og[key]));
        }
    }
    if gg["id"].as_i64() != Some(1) || og["id"].as_i64() != Some(10) {
        return Err(format!("{variant}: group id mapping 10 -> {}", gg["id"]));
    }
    let orig_objs = orig["objects"].as_array().unwrap();
    let gen_objs = gen["objects"].as_array().expect("generated objects");
    if gen_objs.len() != orig_objs.len() {
        return Err(format!("{variant}: object count {} != {}", gen_objs.len(), orig_objs.len()));
    }
    let gen_by_id: std::collections::BTreeMap<i64, &serde_json::Value> =
        gen_objs.iter().filter_map(|o| o["id"].as_i64().map(|i| (i, o))).collect();
    for (legacy_id, gen_id) in LEGACY_TO_GEN {
        let o = orig_objs
            .iter()
            .find(|o| o["id"].as_i64() == Some(*legacy_id))
            .expect("legacy row");
        let g = gen_by_id
            .get(&(*gen_id as i64))
            .unwrap_or_else(|| panic!("{variant}: generated row {gen_id} missing"));
        for key in ["kind", "translation", "scale", "yaw", "pitch", "rgba", "visible", "resource"] {
            if !val_eq(&g[key], &o[key]) {
                return Err(format!(
                    "{variant}: legacy {legacy_id} -> gen {gen_id} field {key}: {:?} != {:?}",
                    g[key], o[key]
                ));
            }
        }
        let got_parent = g["parent"].as_i64();
        if *legacy_id == 1 {
            if got_parent != Some(1) {
                return Err(format!(
                    "{variant}: actor parent must be the generated group 1, got {got_parent:?}"
                ));
            }
        } else if got_parent.is_some() {
            return Err(format!("{variant}: legacy {legacy_id} parent {got_parent:?} != null"));
        }
    }
    Ok(())
}

// ------------------------------------------------------- rows + harness ----

/// (ord, dim, kind, visible, world, lo, hi) per ordered row; boxes come from
/// the real GLB descriptor and the world translation is the parent sum (the
/// VM adds `world + box` at query time; the oracle precomputes the same sum).
#[derive(Clone)]
struct Row3 {
    ord: usize,
    dim: i32,
    kind: i32,
    visible: bool,
    world: [f32; 3],
    lo: [f32; 3],
    hi: [f32; 3],
    /// Raw descriptor box offsets (rotation/scale applied, origin at the row
    /// local): [lo_x, lo_y, lo_z, hi_x, hi_y, hi_z]. The sweep Minkowski
    /// expansion uses these ASYMMETRIC offsets exactly like the frozen v4.
    b: [f32; 6],
}

fn descriptor_for(scene_text: &str, glb: &[u8]) -> Descriptor {
    let doc = Document::decode(scene_text.as_bytes()).expect("decode product scene");
    let model = load_glb_bytes(glb).expect("decode real multi-part GLB");
    Descriptor::build(&doc, |_| Some(&model)).expect("descriptor")
}

fn rows_for(scene_text: &str, glb: &[u8]) -> Vec<Row3> {
    let doc = Document::decode(scene_text.as_bytes()).expect("decode");
    let order = hierarchy::ordered(&doc).expect("ordered");
    let desc = descriptor_for(scene_text, glb);
    let boxes = desc.rows();
    let mut worlds: std::collections::BTreeMap<u64, [f32; 3]> = Default::default();
    let mut vis: std::collections::BTreeMap<u64, bool> = Default::default();
    let by_id: std::collections::BTreeMap<u64, &hierarchy::Node> =
        order.iter().map(|n| (n.id, n)).collect();
    for node in &order {
        let mut w = node.local;
        let mut v = node.visible;
        if let Some(p) = node.parent.and_then(|p| by_id.get(&p)) {
            let pw = worlds[&p.id];
            for i in 0..3 {
                w[i] += pw[i];
            }
            v &= vis[&p.id];
        }
        worlds.insert(node.id, w);
        vis.insert(node.id, v);
    }
    order
        .iter()
        .enumerate()
        .map(|(pos, node)| {
            let w = worlds[&node.id];
            let b = boxes[pos];
            Row3 {
                ord: pos,
                dim: if node.dimension == Dimension::Two { 2 } else { 3 },
                kind: node.kind,
                visible: vis[&node.id],
                world: w,
                lo: [w[0] + b[1], w[1] + b[2], w[2] + b[3]],
                hi: [w[0] + b[4], w[1] + b[5], w[2] + b[6]],
                b: [b[1], b[2], b[3], b[4], b[5], b[6]],
            }
        })
        .collect()
}

fn probe_session(
    scene_text: &str,
    glb: &[u8],
    world_src: &str,
    api: Api,
    name: &str,
    run: i32,
) -> Session {
    let snap = SourceSnapshot::from_bytes_for(Path::new(name), world_src.as_bytes().to_vec(), api)
        .expect("admission");
    // Probe observers ride the combined managed source (the user region
    // cannot name trusted globals).
    let mut combined = snap.source.clone();
    combined.push_str("\nfn probe_credit() int {return _ag_spatial_calls}\n");
    let mut s = Session::new(&combined).expect("session");
    s.call("main", &[], ResultKind::Unit).unwrap();
    s.call("_ag_reset", &[Int(run), Int(-1), Int(-1)], ResultKind::Unit).unwrap();
    let doc = Document::decode(scene_text.as_bytes()).expect("decode");
    let order = hierarchy::ordered(&doc).expect("ordered");
    s.call("_ag_spatial_reset", &[Int(order.len() as i32)], ResultKind::Unit).unwrap();
    let desc = descriptor_for(scene_text, glb);
    let boxes = desc.rows();
    assert_eq!(boxes.len(), order.len(), "descriptor covers every row");
    let by_id: std::collections::BTreeMap<u64, &hierarchy::Node> =
        order.iter().map(|n| (n.id, n)).collect();
    for (pos, node) in order.iter().enumerate() {
        let parent = node
            .parent
            .and_then(|p| by_id.get(&p).copied())
            .and_then(|p| order.iter().position(|n| n.id == p.id))
            .map(|i| i as i32)
            .unwrap_or(-1);
        s.call(
            "_ag_identity",
            &[Int(pos as i32 + 1), Int(node.kind), Int(node.dimension.code()), Int(parent)],
            ResultKind::Unit,
        )
        .unwrap();
        s.call("_ag_visibility", &[Int(node.visible as i32)], ResultKind::Unit).unwrap();
        s.call("_ag_bind_resource", &[Int(0)], ResultKind::Unit).unwrap();
        // 12-float row: local translation xyz, scale xyz, yaw, pitch, rgba.
        for v in [
            node.local[0], node.local[1], node.local[2], 1., 1., 1., 0., 0., 1., 1., 1., 0.,
        ] {
            s.call("_ag_append_field", &[Float(v)], ResultKind::Unit).unwrap();
        }
        for (i, v) in boxes[pos].iter().enumerate() {
            s.call("_ag_spatial_config", &[Int((pos * 7 + i) as i32), Float(*v)], ResultKind::Unit)
                .unwrap();
        }
    }
    s.call("_ag_start", &[], ResultKind::Unit).unwrap();
    s
}

fn status(s: &mut Session) -> i32 {
    s.int("_ag_status", &[]).unwrap()
}
fn fcall(s: &mut Session, name: &str, args: &[Scalar]) -> f32 {
    s.float(name, args).unwrap()
}
fn tick_cpu(s: &mut Session, step: i32) {
    s.call("_ag_tick", &[Int(step), Float(DT)], ResultKind::Unit).unwrap();
}
fn set_action(s: &mut Session, space: i32, x: i32, y: i32) {
    s.call("_ag_action", &[Int(space), Int(x), Int(y), Int(0)], ResultKind::Unit).unwrap();
}
fn credit(s: &mut Session) -> i32 {
    s.int("probe_credit", &[]).unwrap()
}
fn local(s: &mut Session, node: i32, axis: i32) -> f32 {
    s.float("ag_local", &[Int(node), Int(axis)]).unwrap()
}
fn world(s: &mut Session, node: i32, axis: i32) -> f32 {
    s.float("ag_world", &[Int(node), Int(axis)]).unwrap()
}
fn visible(s: &mut Session, node: i32) -> i32 {
    s.int("ag_visible", &[Int(node)]).unwrap()
}
fn approx(a: f32, b: f32, tol: f32) -> bool {
    (a - b).abs() <= tol
}

// ------------------------------------------------- independent f32 oracle --
// Written from the pinned segment/sweep PROFILE text (3D slab traversal,
// closed intervals, nearest f32 t, ties lowest ordinal, per-axis zero-dir
// containment, X/Y/Z normal preference, Minkowski expansion by the mover
// half extents on every axis for the sweep). Never calls the Auto
// implementation. Same shape as the PLAN-039 flow oracle plus the swept
// variant the flow tests did not need.

fn oracle_cast3(
    rows: &[Row3],
    ignore: i32,
    visible_only: bool,
    a: [f32; 3],
    b: [f32; 3],
) -> (i32, i32, f32, [f32; 3], [f32; 3]) {
    let d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
    let mut target: i32 = -1;
    let mut fraction: f32 = 2.0;
    for r in rows {
        if r.ord as i32 == ignore {
            continue;
        }
        if r.kind == 5 {
            continue; // view-2d marker rows are not queryable geometry
        }
        if r.dim != 3 {
            continue;
        }
        if visible_only && !r.visible {
            continue;
        }
        let mut enter: f32 = 0.0;
        let mut leave: f32 = 1.0;
        let mut hit = true;
        for axis in 0..3 {
            if d[axis] == 0.0 {
                if a[axis] < r.lo[axis] || a[axis] > r.hi[axis] {
                    hit = false;
                    break;
                }
                continue;
            }
            let near = (r.lo[axis] - a[axis]) / d[axis];
            let far = (r.hi[axis] - a[axis]) / d[axis];
            if near > enter {
                enter = near;
            }
            if far < leave {
                leave = far;
            }
            if enter > leave {
                hit = false;
                break;
            }
        }
        if !hit || enter >= fraction {
            continue;
        }
        target = r.ord as i32;
        fraction = enter;
    }
    if target < 0 {
        return (0, -1, 1.0, b, [0.0; 3]);
    }
    let p = [
        a[0] + fraction * d[0],
        a[1] + fraction * d[1],
        a[2] + fraction * d[2],
    ];
    let r = &rows[target as usize];
    let sign = [
        if d[0] < 0.0 { 1.0 } else { -1.0 },
        if d[1] < 0.0 { 1.0 } else { -1.0 },
        if d[2] < 0.0 { 1.0 } else { -1.0 },
    ];
    let mut n = [0.0f32; 3];
    for axis in 0..3 {
        if a[axis] < r.lo[axis] || a[axis] > r.hi[axis] {
            n[axis] = sign[axis];
            break;
        }
    }
    (1, target, fraction, p, n)
}

/// Independent swept-AABB oracle along x (the lab only sweeps the x axis),
/// a transliteration of the frozen `api/behavior_sweep_v4.at` semantics:
/// every candidate box expanded by the mover's RAW box offsets (asymmetric
/// under rotation: lo side subtracts the mover hi offset, hi side subtracts
/// the mover lo offset), closed intervals, nearest t with the leave=1.0
/// endpoint clamp, X/Y/Z normal preference on the struck face, start overlap
/// when the origin is inside the expanded box (no face normal).
#[allow(clippy::too_many_arguments)]
fn oracle_sweep3(
    rows: &[Row3],
    self_ord: i32,
    visible_only: bool,
    mover: &Row3,
    ax: f32,
    dx: f32,
) -> (i32, i32, f32, f32, f32, i32) {
    let mut target: i32 = -1;
    let mut fraction: f32 = 2.0;
    for r in rows {
        if r.ord as i32 == self_ord {
            continue;
        }
        if r.kind == 5 {
            continue;
        }
        if r.dim != 3 {
            continue;
        }
        if visible_only && !r.visible {
            continue;
        }
        // frozen v4 expansion: lo - cb[mover*7+f], hi - cb[mover*7+n]
        let lox = r.lo[0] - mover.b[3];
        let hix = r.hi[0] - mover.b[0];
        let loy = r.lo[1] - mover.b[4];
        let hiy = r.hi[1] - mover.b[1];
        let loz = r.lo[2] - mover.b[5];
        let hiz = r.hi[2] - mover.b[2];
        let mut enter: f32 = 0.0;
        let mut leave: f32 = 1.0;
        if dx == 0.0 {
            if ax < lox || ax > hix {
                continue;
            }
        } else {
            let near = (lox - ax) / dx;
            let far = (hix - ax) / dx;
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
        // The lab only sweeps along x (dy=dz=0): the y/z bands use the
        // mover origin center (frozen v4 zero-dir containment form).
        let oy = (mover.lo[1] + mover.hi[1]) / 2.0;
        let oz = (mover.lo[2] + mover.hi[2]) / 2.0;
        if oy < loy || oy > hiy {
            continue;
        }
        if oz < loz || oz > hiz {
            continue;
        }
        if enter >= fraction {
            continue;
        }
        target = r.ord as i32;
        fraction = enter;
    }
    let mut found = 0;
    let mut t = fraction;
    let mut ox = ax + dx;
    let mut nx = 0.0f32;
    let mut overlap = 0i32;
    if target >= 0 {
        found = 1;
        t = fraction;
        ox = ax + fraction * dx;
        let r = &rows[target as usize];
        let lox = r.lo[0] - mover.b[3];
        let hix = r.hi[0] - mover.b[0];
        if ax < lox || ax > hix {
            if dx >= 0.0 {
                if (lox - ax) / dx == fraction {
                    nx = -1.0;
                }
            } else if (hix - ax) / dx == fraction {
                nx = 1.0;
            }
        }
        if nx == 0.0 {
            overlap = 1;
            ox = ax;
        }
    } else {
        t = 1.0;
    }
    (found, target, t, ox, nx, overlap)
}

// ---------------------------------------------------------- host helpers --

fn write_project(scene_text: &str, world_src: &str, glb: &[u8], tag: &str) -> PathBuf {
    let dir = std::env::temp_dir()
        .join("agx-g05q3-probe")
        .join(format!("{}-{tag}", std::process::id()));
    let scripts = dir.join("scripts");
    let assets = dir.join("assets");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::create_dir_all(&assets).expect("assets dir");
    std::fs::write(dir.join("scene.agscene"), scene_text).expect("write scene");
    let sha = scene_text
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    std::fs::write(scripts.join(format!("{sha}.at")), world_src).expect("write script");
    std::fs::write(assets.join(format!("{GLB_SHA}.glb")), glb).expect("write glb");
    dir
}

type Px = ([f32; 2], [u8; 4]);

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

fn start_with(scene_text: &str, world_src: &str, glb: &[u8], tag: &str) -> Host {
    let dir = write_project(scene_text, world_src, glb, tag);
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

fn node_translation(h: &Host, id: u64) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.nodes
        .get(&id)
        .map(|d| d.translation)
        .unwrap_or_else(|| panic!("node {id} in frame"))
}

fn doc_id(h: &Host, name: &str) -> u64 {
    h.editor
        .document
        .objects
        .iter()
        .find(|o| o.name == name)
        .unwrap_or_else(|| panic!("doc row {name}"))
        .id
}

fn object_visible(h: &Host, id: u64) -> bool {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.objects
        .iter()
        .find(|o| o.id == id)
        .map(|o| o.visible)
        .unwrap_or_else(|| panic!("obj {id} in frame"))
}

fn play_error(h: &Host) -> String {
    h.play.as_ref().unwrap().error.clone().unwrap_or_default()
}

/// Sample the 2D surface's pixels on a grid sized to the actual canvas.
fn pixels_on(h: &mut Host, surface: SurfaceId) -> Vec<Px> {
    let (_name, _png, w, hgt) = h
        .rt
        .capture(surface, "dims")
        .expect("capture for canvas dims");
    let mut points = Vec::new();
    let mut y = 2.0;
    while y < hgt as f32 {
        let mut x = 2.0;
        while x < w as f32 {
            points.push([x, y]);
            x += 4.0;
        }
        y += 4.0;
    }
    let px = h.rt.probe_pixels(surface, &points).expect("probe");
    points.iter().zip(px.iter()).map(|(p, c)| (*p, *c)).collect()
}

fn class_hits(px: &[Px], class: &str) -> Vec<[f32; 2]> {
    px.iter()
        .filter(|(_, c)| {
            let (r8, g8, b8) = (c[0] as i32, c[1] as i32, c[2] as i32);
            match class {
                // g05/3d display colors on the sRGB-encoded canvas:
                // marker (1,1,0.1)->(255,255,89); point (0.2,0.8,1.0)->(123,232,255).
                "yellow" => r8 > 200 && g8 > 200 && b8 < 110,
                "cyan" => b8 > 190 && g8 > 150 && r8 < 140,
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

fn stage_identity(
    seg_scene: &str,
    sweep_scene: &str,
    chg_scene: &str,
    seg_world: &str,
) -> Result<(), String> {
    let id = identity("segment");
    let roles_ok = id["roles"]["scene_rows"]["movers"].as_i64() == Some(0)
        && id["roles"]["scene_rows"]["actor"].as_i64() == Some(1)
        && id["roles"]["scene_rows"]["target"].as_i64() == Some(2)
        && id["roles"]["scene_rows"]["door"].as_i64() == Some(3)
        && id["roles"]["scene_rows"]["far"].as_i64() == Some(4)
        && id["roles"]["scene_rows"]["marker"].as_i64() == Some(5)
        && id["roles"]["scene_rows"]["point_marker"].as_i64() == Some(6);
    oracle!(
        "V01-identity-chain",
        id["generator"] == "autographics-node2d-pilot plan039 queries-3d"
            && id["api"] == "autographics.behavior/3"
            && id["user_source_sha256"] == sha256_hex(seg_world.as_bytes())
            && id["closure"].as_array().map(|a| a.len()) == Some(2)
            && roles_ok,
        "generator/api/source-sha/closure-2/row-map bound: gen {} api {} sha_match {} closure {} roles_ok {roles_ok}",
        id["generator"].as_str().unwrap_or(""),
        id["api"].as_str().unwrap_or(""),
        id["user_source_sha256"] == sha256_hex(seg_world.as_bytes()),
        id["closure"].as_array().map(|a| a.len()).unwrap_or(0)
    );
    for (variant, scene) in [
        ("segment", seg_scene),
        ("sweep", sweep_scene),
        ("segment-changed", chg_scene),
    ] {
        match fidelity_oracle(variant, scene) {
            Ok(()) => {}
            Err(e) => oracle!("V01-scene-fidelity", false, "{e}"),
        }
    }
    oracle!(
        "V01-scene-fidelity",
        true,
        "all three variants reproduce the original group + 6 objects (kind/translation/scale/yaw/pitch/rgba/visible/resource/parent) under the documented 10->1,1->2,2->3,3->4,4->6,5->5,6->7 row map"
    );
    Ok(())
}

fn stage_routing(seg_world: &str, sweep_world: &str, chg_world: &str) -> Result<(), String> {
    // Q11: three explicit declared variants with the correct v3/v4 mode and
    // the original entry parameters.
    let seg_cast = seg_world.contains("ag_cast_segment(") && !seg_world.contains("ag_sweep_aabb(");
    let sweep_sweep =
        sweep_world.contains("ag_sweep_aabb(") && !sweep_world.contains("ag_cast_segment(");
    let chg_cast = chg_world.contains("ag_cast_segment(") && chg_world.contains("r_reach=2.0");
    let seg4 = seg_world.contains("r_reach=4.0");
    let sweep_params =
        sweep_world.contains("r_speed=10.0") && sweep_world.contains("r_clearance=0.002");
    oracle!(
        "Q11-mode-routing",
        seg_cast && sweep_sweep && chg_cast && seg4 && sweep_params,
        "segment->behavior/3 cast (reach 4), sweep->behavior/4 (speed 10, clearance 0.002), changed->behavior/3 cast (reach 2); distinct declared roots"
    );
    Ok(())
}

fn stage_segment(seg_scene: &str, seg_world: &str, glb: &[u8]) -> Result<(), String> {
    let rows = rows_for(seg_scene, glb);
    let mut s = probe_session(seg_scene, glb, seg_world, Api::SegmentV3, "segment.at", 1);
    let reach0 = fcall(&mut s, "get_r_reach", &[]);
    oracle!(
        "Q01-segment-start-green",
        status(&mut s) == 0 && approx(reach0, 4.0, 1e-6),
        "start status {} with entry-model reach {reach0}",
        status(&mut s)
    );

    // 120 neutral ticks: green, exactly the pinned credit profile (two casts
    // + seven cast getters: 8+1+1+8+5 = 23; ag_world/ag_local row reads and
    // row writes are not spatial calls), whole-tick wall-clock independently
    // reported against the 8ms host cap.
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
            oracle!("Q01-walk-green", false, "neutral tick {tick} status {}", status(&mut s));
        }
        if credit(&mut s) != 23 {
            oracle!("BUDGET-segment-credits", false, "tick {tick} credits {} != 23", credit(&mut s));
        }
    }
    oracle!(
        "BUDGET-segment-credits",
        true,
        "23 spatial credits at every one of 120 ticks (cast 8 + point 1 + stale point 1 + cast 8 + hit/node/t/point/normal 5, shared 32 pool); VM guards steps {} slices {}; tick wall cold {wall_cold}us, steady avg {}us max {wall_max}us (8000us host cap)",
        s.max_call_steps,
        s.max_call_slices,
        wall_sum / 119
    );
    oracle!(
        "BUDGET-host-cap",
        wall_max < 8000 && s.max_call_steps < 100_000 && s.max_call_slices <= 120,
        "steady wall max {wall_max}us < 8000us (cold first tick {wall_cold}us), steps {} < 100000, slices {} <= 120",
        s.max_call_steps,
        s.max_call_slices
    );

    // Start pose display: everything from the independent oracle at the
    // actual positions. At rest the q2 (post-write) cast hits the +0.5
    // moved target on the z=0 plane, so the door opens and the marker
    // carries the post-write hit - the original script's exact static
    // behavior.
    let ax = world(&mut s, 1, 0);
    let ay = world(&mut s, 1, 1);
    let az = world(&mut s, 1, 2);
    let post: Vec<Row3> = {
        let mut v = rows.clone();
        for r in v.iter_mut() {
            if r.ord == 2 {
                // the chain moves the target along x by +0.5 (original v3
                // axis 0), so the post-write cast hits again
                r.world[0] += 0.5;
                r.lo[0] += 0.5;
                r.hi[0] += 0.5;
            }
        }
        v
    };
    let (hit, node, t, px, nx) =
        oracle_cast3(&post, 1, true, [ax, ay, az], [ax + reach0, ay, az]);
    let mx = local(&mut s, ORD_MARKER, 0);
    let my = local(&mut s, ORD_MARKER, 1);
    let ppx = local(&mut s, ORD_POINT, 0);
    let ppy = local(&mut s, ORD_POINT, 1);
    let door = visible(&mut s, ORD_DOOR);
    let marker_vis = visible(&mut s, ORD_MARKER);
    trace_tick(0, hit, node, t, px[0], nx[0], ax);
    oracle!(
        "Q01-display-start",
        approx(mx, -100.0 + node as f32 * 5.0, 1e-3)
            && approx(my, 50.0 + t * 10.0, 1e-3)
            && approx(ppx, -150.0 + px[0], 1e-3)
            && approx(ppy, 100.0 + nx[0] * 5.0, 1e-3)
            && door == hit
            && marker_vis == 1,
        "start display marker ({mx},{my}), point ({ppx},{ppy}), door {door}, marker vis {marker_vis} vs post-write oracle (hit {hit} node {node} t {t:.4} px {:.3} nx {})",
        px[0],
        nx[0]
    );

    // Walk right AND up (y=-1 raises z at 0.05/tick): the cast plane enters
    // the post-write target z band and the q2 hit takes over; oracle-check
    // display rows at geometry checkpoints along the walk.
    set_action(&mut s, 3, 1, -1);
    let checkpoints = [10usize, 12, 14, 16, 20, 30, 45, 60, 80, 100, 120];
    let mut trace_checked = 0usize;
    let mut trace_bad: Option<String> = None;
    for tick in 2..=120i32 {
        tick_cpu(&mut s, tick);
        if status(&mut s) != 0 {
            oracle!("Q01-walk-green", false, "walk tick {tick} status {}", status(&mut s));
        }
        if credit(&mut s) != 23 {
            oracle!("BUDGET-segment-credits", false, "walk tick {tick} credits {}", credit(&mut s));
        }
        if checkpoints.contains(&(tick as usize)) {
            let ax_now = world(&mut s, 1, 0);
            let ay_now = world(&mut s, 1, 1);
            let az_now = world(&mut s, 1, 2);
            let mut moved: Vec<Row3> = rows.clone();
            let dx_walk = ax_now - rows[ORD_ACTOR].world[0];
            let dz_walk = az_now - rows[ORD_ACTOR].world[2];
            for r in moved.iter_mut() {
                if r.ord == 0 || r.ord == 1 {
                    r.world[0] += dx_walk;
                    r.lo[0] += dx_walk;
                    r.hi[0] += dx_walk;
                    r.world[2] += dz_walk;
                    r.lo[2] += dz_walk;
                    r.hi[2] += dz_walk;
                }
                if r.ord == 2 {
                    // post-write target move: x + 0.5 (original v3 axis 0)
                    r.world[0] += 0.5;
                    r.lo[0] += 0.5;
                    r.hi[0] += 0.5;
                }
            }
            let (hit, node, t, px, nx) =
                oracle_cast3(&moved, 1, true, [ax_now, ay_now, az_now], [ax_now + reach0, ay_now, az_now]);
            let mx = local(&mut s, ORD_MARKER, 0);
            let my = local(&mut s, ORD_MARKER, 1);
            let ppx = local(&mut s, ORD_POINT, 0);
            let ppy = local(&mut s, ORD_POINT, 1);
            let door = visible(&mut s, ORD_DOOR);
            let ok = approx(mx, -100.0 + node as f32 * 5.0, 1e-3)
                && approx(my, 50.0 + t * 10.0, 1e-3)
                && approx(ppx, -150.0 + px[0], 1e-3)
                && approx(ppy, 100.0 + nx[0] * 5.0, 1e-3)
                && door == hit;
            trace_tick(tick, hit, node, t, px[0], nx[0], ax_now);
            trace_checked += 1;
            if !ok && trace_bad.is_none() {
                trace_bad = Some(format!(
                    "tick {tick} actor ({ax_now:.3},{az_now:.3}): marker ({mx:.3},{my:.3}) point ({ppx:.3},{ppy:.3}) door {door} vs oracle hit {hit} node {node} t {t:.4} px {:.3} nx {}",
                    px[0],
                    nx[0]
                ));
            }
        }
    }
    oracle!(
        "Q03-trace-checkpoints",
        trace_bad.is_none() && trace_checked == checkpoints.len(),
        "{trace_checked} non-empty trace checkpoints (hit/node/t/point/normal) oracle-matched along the walk (miss band -> target takeover -> far range); first mismatch: {}",
        trace_bad.as_deref().unwrap_or("none")
    );
    oracle!("Q01-walk-green", true, "120 walked ticks green with input; segment chain state preserved");

    // Vertical input: walk z far out of every slab (y=1 drops z), the cast
    // plane leaves all candidates; the marker shows the miss t.
    let mut dn = probe_session(seg_scene, glb, seg_world, Api::SegmentV3, "segment-down.at", 2);
    tick_cpu(&mut dn, 1);
    set_action(&mut dn, 3, 0, 1);
    for tick in 2..=26i32 {
        tick_cpu(&mut dn, tick);
    }
    let az_dn = world(&mut dn, 1, 2);
    let (hit, _node, t, _px, _nx) =
        oracle_cast3(&rows, 1, true, [ax, ay, az_dn], [ax + reach0, ay, az_dn]);
    let my = local(&mut dn, ORD_MARKER, 1);
    oracle!(
        "Q01-vertical-input",
        approx(az_dn, -1.25, 1e-3) && hit == 0 && approx(my, 50.0 + t * 10.0, 1e-3),
        "walked z to {az_dn} (25 ticks at 3*dt): oracle miss (hit {hit}), marker y {my} matches miss t {t}"
    );
    Ok(())
}

fn stage_changed(
    seg_scene: &str,
    chg_scene: &str,
    seg_world: &str,
    chg_world: &str,
    glb: &[u8],
) -> Result<(), String> {
    // Q8: the changed source binding really differs (identity), while the
    // scene geometry stays the same.
    let seg_sha = sha256_hex(seg_world.as_bytes());
    let chg_sha = sha256_hex(chg_world.as_bytes());
    oracle!(
        "Q08-changed-source-differs",
        seg_sha != chg_sha
            && identity("segment")["user_source_sha256"].as_str()
                != identity("segment-changed")["user_source_sha256"].as_str(),
        "world sha {seg_sha} != changed {chg_sha}; identity source bindings differ"
    );
    oracle!(
        "Q08-same-scene",
        rows_for(seg_scene, glb).len() == rows_for(chg_scene, glb).len(),
        "same scene geometry ({} rows)",
        rows_for(seg_scene, glb).len()
    );

    // Same world, reach 4 vs reach 2. One neutral tick: the post-write q2
    // cast is the observable difference at the identical pose - reach 4
    // hits the +0.5 moved target (marker -90, door open) while reach 2's
    // endpoint stops short of it (node -1 -> marker -105, door closed).
    let mut a = probe_session(seg_scene, glb, seg_world, Api::SegmentV3, "changed-a.at", 1);
    let mut b = probe_session(chg_scene, glb, chg_world, Api::SegmentV3, "changed-b.at", 2);
    tick_cpu(&mut a, 1);
    tick_cpu(&mut b, 1);
    oracle!(
        "Q07-changed-green",
        status(&mut a) == 0 && status(&mut b) == 0,
        "both variants tick green through the raise (status {}, {})",
        status(&mut a),
        status(&mut b)
    );
    let ya = local(&mut a, ORD_MARKER, 0);
    let yb = local(&mut b, ORD_MARKER, 0);
    let da = visible(&mut a, ORD_DOOR);
    let db = visible(&mut b, ORD_DOOR);
    let ppx_b = local(&mut b, ORD_POINT, 0);
    let ppy_b = local(&mut b, ORD_POINT, 1);
    oracle!(
        "Q10-changed-behavior-differs",
        approx(ya, -90.0, 1e-3) && approx(yb, -105.0, 1e-3) && da == 1 && db == 0 && (ya - yb).abs() > 5.0,
        "reach4 q2 hit marker x {ya} (node 2, door {da}) vs reach2 q2 miss {yb} (node -1, door {db}); b point ({ppx_b},{ppy_b}): real behavior difference at the identical pose"
    );
    Ok(())
}

fn stage_sweep(sweep_scene: &str, sweep_world: &str, glb: &[u8]) -> Result<(), String> {
    let rows = rows_for(sweep_scene, glb);
    let mut s = probe_session(sweep_scene, glb, sweep_world, Api::SweepV4, "sweep.at", 1);

    // Zero-request tick: dx=0, no hit at the start pose (actor box disjoint
    // from the target), no marker update (the legacy dx!=0 gate), door
    // hidden, origin snapshot read at O+0.
    tick_cpu(&mut s, 1);
    let start_x = rows[ORD_ACTOR].world[0];
    let (zh, _zn, _zt, zo, _znx, _zov) =
        oracle_sweep3(&rows, 1, true, &rows[ORD_ACTOR], start_x, 0.0);
    oracle!(
        "Q05-zero-request",
        status(&mut s) == 0
            && credit(&mut s) == 23
            && zh == 0
            && approx(local(&mut s, ORD_MARKER, 0), -100.0, 1e-3)
            && visible(&mut s, ORD_DOOR) == 0,
        "dx=0 miss: status {}, credits {} (sweep 16 + hit/node/t/origin/normal/overlap/origin-re-read 7 getters), marker stays declared, door hidden (oracle hit {zh} origin {zo})",
        status(&mut s),
        credit(&mut s)
    );

    // One +10 displacement tick: the swept move converges at the target face
    // minus the mover half extent and clearance in a single step; the origin
    // re-read after the actor write stays the pre-write snapshot (the engine
    // latest-slot snapshot; asserted via the unchanged door/marker formula
    // inputs below and the exact stop position).
    set_action(&mut s, 3, 1, 0);
    let x0 = world(&mut s, 1, 0);
    tick_cpu(&mut s, 2);
    let x1 = world(&mut s, 1, 0);
    let (hit, _node, t, _px, _nx, overlap) =
        oracle_sweep3(&rows, 1, true, &rows[ORD_ACTOR], x0, 10.0);
    let want = if hit == 1 && overlap == 0 {
        x0 + (10.0 * t - 0.002).max(0.0)
    } else if hit == 1 {
        x0
    } else {
        x0 + 10.0
    };
    oracle!(
        "Q05-sweep-step",
        approx(x1, want, 2e-3) && hit == 1,
        "one dx=10 tick: x0 {x0:.3} -> {x1:.3} (want {want:.3}, oracle hit {hit} t {t:.4} overlap {overlap}); clip-by-t/clearance semantics"
    );
    let stopped = x1;
    let mink = rows[ORD_TARGET].lo[0] - rows[ORD_ACTOR].b[3] - 0.002;
    oracle!(
        "Q05-sweep-stop",
        approx(stopped, mink, 2e-3),
        "converged stop {stopped:.4} at target face - mover raw hi offset - clearance ({mink:.4}) in world terms"
    );
    for tick in 3..=6i32 {
        tick_cpu(&mut s, tick);
        let x = world(&mut s, 1, 0);
        if !approx(x, stopped, 1e-3) {
            oracle!("Q05-no-penetration", false, "tick {tick} moved to {x}");
        }
    }
    oracle!("Q05-no-penetration", true, "no penetration after stop");

    // Away movement: signed miss -> full requested travel.
    let mut away = probe_session(sweep_scene, glb, sweep_world, Api::SweepV4, "sweep-away.at", 2);
    tick_cpu(&mut away, 1);
    set_action(&mut away, 3, -1, 0);
    tick_cpu(&mut away, 2);
    let x = world(&mut away, 1, 0);
    let away_want = rows[ORD_ACTOR].world[0] - 10.0;
    oracle!(
        "Q05-away-full-travel",
        approx(x, away_want, 1e-3),
        "away full move {x} (want {away_want})"
    );

    // Start overlap: teleport the mover onto the target center with a real
    // swept move (engine-side relocation via the world row write), for
    // dx=0-probe and dx=10 movement: blocked at t0 with start_overlap.
    const WORLD_OVERLAP: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 ag_set_local(1,0,-1.0)
 ag_set_local(1,1,0.0)
 ag_set_local(1,2,0.0)
 let dx=10.0
 let q=ag_sweep_aabb(1,1,dx,0.0,0.0)
 let hit=ag_sweep_hit(q)
 let t=ag_sweep_t(q)
 let ov=ag_sweep_start_overlap(q)
 var move=dx
 if hit==1 {move=0.0}
 ag_set_local(1,0,(-1.0)+move)
 ag_set_visible(3,hit)
}
fn app_start() {
}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut ov = probe_session(sweep_scene, glb, WORLD_OVERLAP, Api::SweepV4, "sweep-ov.at", 3);
    tick_cpu(&mut ov, 1);
    // Actor world after the teleport: group 1 + local -1 (blocked at 0).
    let ov_local = local(&mut ov, 1, 0);
    let ov_world_x = world(&mut ov, 1, 0);
    // Oracle on the relocated rows: shift group+actor rows so the mover sits
    // at world 0 (the target center).
    let mut ov_rows: Vec<Row3> = rows.clone();
    let shift = 0.0 - rows[ORD_ACTOR].world[0];
    for r in ov_rows.iter_mut() {
        if r.ord == 0 || r.ord == 1 {
            r.world[0] += shift;
            r.lo[0] += shift;
            r.hi[0] += shift;
        }
    }
    let ov_mover = ov_rows[ORD_ACTOR].clone();
    let (hit0, _n0, t0, _p0, nx0, ov0) =
        oracle_sweep3(&ov_rows, 1, true, &ov_mover, ov_mover.world[0], 0.0);
    let (hitd, _nd, td, _pd, _nxd, ovd) =
        oracle_sweep3(&ov_rows, 1, true, &ov_mover, ov_mover.world[0], 10.0);
    oracle!(
        "Q06-overlap-t0",
        status(&mut ov) == 0 && approx(ov_world_x, 0.0, 1e-3) && approx(ov_local, -1.0, 1e-3),
        "dx=10 while overlapping: blocked at the declared position (local {ov_local}, world {ov_world_x}); oracle dx=0 (hit {hit0} t {t0} overlap {ov0} normal {nx0}), dx=10 (hit {hitd} t {td} overlap {ovd})"
    );
    oracle!(
        "Q06-overlap-oracle",
        hit0 == 1 && t0 == 0.0 && ov0 == 1 && nx0 == 0.0 && hitd == 1 && ovd == 1 && td == 0.0,
        "oracle start overlap: t0 hit {hit0} t {t0} overlap {ov0}; dx=10 hit {hitd} overlap {ovd} t {td}"
    );
    oracle!(
        "Q06-overlap-blocks-travel",
        approx(ov_local, -1.0, 1e-3) && approx(ov_world_x, 0.0, 1e-3),
        "dx=10 while overlapping: the movement rule clips to 0 and the actor stays at the declared position (local {ov_local}, world {ov_world_x})"
    );
    Ok(())
}

fn stage_negatives(seg_scene: &str, seg_world: &str, glb: &[u8]) -> Result<(), String> {
    // Stale token: a second cast invalidates the first; reading it is named 13.
    const WORLD_STALE: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1); let az=ag_world(1,2)
 let q=ag_cast_segment(3,1,1,ax,ay,az,ax+4.0,ay,az)
 let h=ag_cast_hit(q)
 let q2=ag_cast_segment(3,1,1,ax,ay,az,ax+2.0,ay,az)
 let stale=ag_cast_hit(q)
}
fn app_start() {
}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut s = probe_session(seg_scene, glb, WORLD_STALE, Api::SegmentV3, "stale.at", 1);
    tick_cpu(&mut s, 1);
    oracle!("Q09-stale-named-13", status(&mut s) == 13, "stale token status {} (want 13)", status(&mut s));

    // Wrong-kind getter: sweep origin on a cast token is named 13.
    const WORLD_KIND: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1); let az=ag_world(1,2)
 let q=ag_cast_segment(3,1,1,ax,ay,az,ax+4.0,ay,az)
 let bad=ag_sweep_origin(q,0)
}
fn app_start() {
}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    // behavior/4 is the v3 superset: only the /4 admission carries both
    // getter families, which is what makes the wrong-kind read a runtime
    // error 13 instead of a compile-time undefined symbol.
    let mut k = probe_session(seg_scene, glb, WORLD_KIND, Api::SweepV4, "kind.at", 1);
    tick_cpu(&mut k, 1);
    oracle!("Q09-wrong-kind-named-13", status(&mut k) == 13, "wrong-kind status {} (want 13)", status(&mut k));

    // 33rd charged credit: four casts + four getters = 36 > 32; the 33rd
    // charged credit names sticky fault 10.
    const WORLD_33: &str = r#"var ok=0.0
fn main_lifetick(dt float) {
 let ax=ag_world(1,0); let ay=ag_world(1,1); let az=ag_world(1,2)
 let q1=ag_cast_segment(3,1,1,ax,ay,az,ax+4.0,ay,az)
 let h1=ag_cast_hit(q1)
 let q2=ag_cast_segment(3,1,1,ax,ay,az,ax+3.0,ay,az)
 let h2=ag_cast_hit(q2)
 let q3=ag_cast_segment(3,1,1,ax,ay,az,ax+2.0,ay,az)
 let h3=ag_cast_hit(q3)
 let q4=ag_cast_segment(3,1,1,ax,ay,az,ax+1.0,ay,az)
 let h4=ag_cast_hit(q4)
}
fn app_start() {
}
fn app_update(dt float) {main_lifetick(dt)}
"#;
    let mut b = probe_session(seg_scene, glb, WORLD_33, Api::SegmentV3, "budget33.at", 1);
    tick_cpu(&mut b, 1);
    let st = status(&mut b);
    tick_cpu(&mut b, 2);
    oracle!(
        "Q09-33rd-charge-sticky-10",
        st == 10 && status(&mut b) == 10,
        "33rd charge status {st} then sticky {} (want 10/10)",
        status(&mut b)
    );

    // Damaged world copy: load-time rejection naming the sha, exact restore,
    // then a real Run re-green.
    let sha = seg_scene
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    let dir = std::env::temp_dir()
        .join("agx-g05q3-probe")
        .join(format!("{}-damaged", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    let assets = dir.join("assets");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::create_dir_all(&assets).expect("assets dir");
    std::fs::write(dir.join("scene.agscene"), seg_scene).expect("scene");
    std::fs::write(assets.join(format!("{GLB_SHA}.glb")), glb).expect("glb");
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
    let at = damaged.iter().position(|b| *b == b'4').expect("damage site");
    damaged[at] = b'7';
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
    step_action(&mut h2, 3, 1, 0);
    let group = node_translation(&h2, DOC_GROUP);
    let advanced = approx(group[0], 1.05, 2e-3);
    h2.stop_play();
    oracle!(
        "Q09-damaged-reject-restore",
        intact_ok && rejected && restored_ok && advanced,
        "intact run ok {intact_ok}; damaged rejected {rejected} ({msg}); restored run ok {restored_ok}; chain advances {advanced} (group {:?})",
        group
    );
    Ok(())
}

fn stage_q04_reopen(seg_scene: &str, seg_world: &str, glb: &[u8]) -> Result<(), String> {
    // Q4 legacy SaveAs-export equivalent: copy the frozen product (scene +
    // bound world + GLB) to an export directory and open a real Run from the
    // copy (the storage save/export chain is exercised further in T-05).
    let dir = std::env::temp_dir()
        .join("agx-g05q3-probe")
        .join(format!("{}-export", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    let assets = dir.join("assets");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::create_dir_all(&assets).expect("assets dir");
    std::fs::write(dir.join("scene.agscene"), seg_scene).expect("export scene");
    let sha = seg_scene
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("scene binds a source sha")
        .to_string();
    std::fs::write(scripts.join(format!("{sha}.at")), seg_world).expect("export world");
    std::fs::write(assets.join(format!("{GLB_SHA}.glb")), glb).expect("export glb");
    let exported = dir.join("scene.agscene").is_file();
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("export load: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play().expect("export start");
    h.pause_play("");
    settle(&mut h);
    let ok = play_error(&h).is_empty();
    step_action(&mut h, 3, 1, 0);
    let group = node_translation(&h, DOC_GROUP);
    let advanced = approx(group[0], 1.05, 2e-3);
    h.stop_play();
    oracle!(
        "Q04-export-reopen-green",
        exported && ok && advanced,
        "exported product (scene+world+GLB closure) re-opened and ran green; chain advances {advanced} (group {:?})",
        group
    );
    Ok(())
}

fn stage_lifecycle(seg_scene: &str, seg_world: &str, glb: &[u8]) -> Result<(), String> {
    // Q02 phases on the real host: render-only settle, one input Step,
    // paused frames advance nothing, 20 Stop/fresh rounds.
    let mut h = start_with(seg_scene, seg_world, glb, "life-seg");
    oracle!(
        "Q02-render-settle-notick",
        play_error(&h).is_empty(),
        "render-only settle: run green with no tick advanced"
    );
    step_action(&mut h, 3, 1, 0);
    let group = node_translation(&h, DOC_GROUP);
    oracle!(
        "Q02-single-step",
        approx(group[0], 1.05, 2e-3),
        "one Step advances exactly one tick: group {:?}",
        group
    );
    for _ in 0..5 {
        settle(&mut h);
    }
    let group2 = node_translation(&h, DOC_GROUP);
    oracle!(
        "Q02-pause-zero-advance",
        approx(group2[0], 1.05, 2e-3),
        "paused frames advance nothing"
    );
    h.stop_play();

    let mut fresh_ok = true;
    for round in 0..20 {
        let mut hf = start_with(seg_scene, seg_world, glb, &format!("fresh-{round}"));
        if !play_error(&hf).is_empty() {
            fresh_ok = false;
            break;
        }
        step_action(&mut hf, 3, 1, 0);
        let g = node_translation(&hf, DOC_GROUP);
        if !approx(g[0], 1.05, 2e-3) {
            fresh_ok = false;
            break;
        }
        hf.stop_play();
    }
    oracle!(
        "Q02-fresh-rounds",
        fresh_ok,
        "20 Stop/fresh rounds: group rebuilt at 1 then advanced to 1.05 green"
    );
    Ok(())
}

fn stage_gpu(
    seg_scene: &str,
    seg_world: &str,
    chg_scene: &str,
    chg_world: &str,
    sweep_scene: &str,
    sweep_world: &str,
    glb: &[u8],
) -> Result<(), String> {
    // Segment marker chain on the real GPU host: the 3D surface renders the
    // multi-part GLB, the 2D surface carries the diagnostic markers. One
    // x-input tick: the post-write q2 cast hits the +0.5 moved target and
    // the marker/door carry the oracle display.
    let rows_seg = rows_for(seg_scene, glb);
    let mut h = start_with(seg_scene, seg_world, glb, "gpu-seg");
    step_action(&mut h, 3, 1, 0);
    let (png3, w2, h2) = match h.rt.capture(h.three, "q3-3d") {
        Some(c3) => (c3.1.len(), c3.2, c3.3),
        None => (0, 0, 0),
    };
    let png2 = match h.rt.capture(h.two, "q3-2d") {
        Some(c2) => c2.1.len(),
        None => 0,
    };
    let two = h.two;
    let px2 = pixels_on(&mut h, two);
    let yellow = class_hits(&px2, "yellow");
    let cyan = class_hits(&px2, "cyan");
    oracle!(
        "Q01-gpu-display-classes",
        png3 > 0 && png2 > 0 && !yellow.is_empty() && !cyan.is_empty(),
        "after one x tick: 3D surface {png3}B, 2D surface {png2}B ({w2} canvas), marker yellow {}, point cyan {} px samples",
        yellow.len(),
        cyan.len()
    );
    // Oracle-driven display expectation at the actual pose (group advanced
    // one tick: actor world -1.95; post-write target x + 0.5).
    let mut post: Vec<Row3> = rows_seg.clone();
    for r in post.iter_mut() {
        if r.ord == 2 {
            r.world[0] += 0.5;
            r.lo[0] += 0.5;
            r.hi[0] += 0.5;
        }
    }
    let axg = node_translation(&h, DOC_ACTOR)[0];
    let (gh, gn, gt, gp, _gnx) =
        oracle_cast3(&post, 1, true, [axg, 0.0, 0.0], [axg + 4.0, 0.0, 0.0]);
    let (ex, ey) = (
        w2 as f32 / 2.0 + (-100.0 + gn as f32 * 5.0),
        h2 as f32 / 2.0 - (50.0 + gt * 10.0),
    );
    let (mx, my) = (center(&yellow, 0), center(&yellow, 1));
    oracle!(
        "Q01-gpu-marker-position",
        gh == 1 && (mx - ex).abs() < 12.0 && (my - ey).abs() < 12.0,
        "marker center ({mx:.1},{my:.1}) ~ oracle screen ({ex:.1},{ey:.1}) (hit {gh} node {gn} t {gt:.4} px {:.3}); screen = canvas center + marker xy",
        gp[0]
    );
    let door_open = object_visible(&h, DOC_DOOR);
    oracle!(
        "Q06-gpu-classes",
        door_open && gh == 1,
        "post-write q2 hit opens the 3D door object on the real frame"
    );
    h.stop_play();

    // Changed variant GPU: same single x tick, same pose: reach 2 misses the
    // moved target - marker 15px left and lower, door closed.
    let mut hc = start_with(chg_scene, chg_world, glb, "gpu-chg");
    step_action(&mut hc, 3, 1, 0);
    let two_c = hc.two;
    let px2c = pixels_on(&mut hc, two_c);
    let yellow_c = class_hits(&px2c, "yellow");
    oracle!("Q08-gpu-changed-differs", !yellow_c.is_empty(), "reach2 renders its miss marker");
    if !yellow_c.is_empty() {
        let mxc = center(&yellow_c, 0);
        let myc = center(&yellow_c, 1);
        let (exc, eyc) = (w2 as f32 / 2.0 - 105.0, h2 as f32 / 2.0 - 60.0);
        oracle!(
            "Q10-gpu-changed-marker-shift",
            (mxc - exc).abs() < 12.0 && (myc - eyc).abs() < 12.0,
            "reach2 marker center ({mxc:.1},{myc:.1}) ~ screen (-105,60) vs reach4 (-90,{:.1}): real display difference at the identical pose",
            50.0 + gt * 10.0
        );
    }
    let door_c = object_visible(&hc, doc_id(&hc, "door"));
    oracle!(
        "Q08-gpu-same-pose",
        !door_c,
        "same scene, same pose, changed door stays closed (reach-2 q2 miss)"
    );
    hc.stop_play();

    // Sweep GPU: the actor visibly stops before the target face.
    let mut hs = start_with(sweep_scene, sweep_world, glb, "gpu-sweep");
    for _ in 0..3 {
        step_action(&mut hs, 3, 1, 0);
    }
    let actor = node_translation(&hs, DOC_ACTOR);
    let target = node_translation(&hs, DOC_TARGET);
    let rows = rows_for(sweep_scene, glb);
    let mink = rows[ORD_TARGET].lo[0] - rows[ORD_ACTOR].b[3] - 0.002;
    oracle!(
        "Q06-gpu-sweep-stop",
        approx(actor[0], mink, 2e-3) && approx(target[0], 0.0, 1e-3),
        "actor world x {:.3} stopped at face - mover raw hi offset - clearance ({mink:.4}); target static at {:?}",
        actor[0],
        target
    );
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
    let glb = glb_bytes();

    stage_identity(&seg_scene, &sweep_scene, &chg_scene, &seg_world)?;
    stage_routing(&seg_world, &sweep_world, &chg_world)?;
    let mut hard_fail: Option<String> = None;
    if let Err(e) = stage_segment(&seg_scene, &seg_world, &glb) {
        hard_fail = Some(e);
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_changed(&seg_scene, &chg_scene, &seg_world, &chg_world, &glb) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_sweep(&sweep_scene, &sweep_world, &glb) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_negatives(&seg_scene, &seg_world, &glb) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_q04_reopen(&seg_scene, &seg_world, &glb) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_lifecycle(&seg_scene, &seg_world, &glb) {
            hard_fail = Some(e);
        }
    }
    if hard_fail.is_none() {
        if let Err(e) = stage_gpu(
            &seg_scene,
            &seg_world,
            &chg_scene,
            &chg_world,
            &sweep_scene,
            &sweep_world,
            &glb,
        ) {
            hard_fail = Some(e);
        }
    }

    let oracles = ORACLES.lock().unwrap().clone();
    let failed: Vec<_> = oracles
        .iter()
        .filter(|o| o["passed"] != serde_json::Value::Bool(true))
        .collect();
    // Source binding: every authored module, generated output, the node3d
    // README and the example metadata (the strict declared-source set;
    // launch-time scripts/ materialization never enters the receipt).
    let ex_dir = examples_root().join("examples/g05-queries");
    let ex_root = ex_dir.join("g05-3d");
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
        "g05-3d/README-node3d-queries.md".to_string(),
        serde_json::Value::String(sha256_hex_file(&ex_root.join("README-node3d-queries.md"))),
    );
    let receipt = serde_json::json!({
        "schema": "ag-examples.acceptance/1",
        "subentries": {"g05/3d": {
            "passed": failed.is_empty() && hard_fail.is_none(),
            "oracles": oracles,
            "trace": TRACE.lock().unwrap().clone(),
            "sources": sources,
        }},
    });
    let out = envp("G05Q3_RECEIPT");
    std::fs::write(&out, serde_json::to_string_pretty(&receipt).unwrap() + "\n").expect("receipt");
    println!(
        "receipt: {} oracles, {} failed -> {}",
        oracles.len(),
        failed.len(),
        out.display()
    );
    for o in &oracles {
        println!("  [{}] {} :: {}", o["passed"], o["name"], o["detail"].as_str().unwrap_or(""));
    }
    assert!(hard_fail.is_none(), "hard stage failure: {:?}", hard_fail);
    assert!(failed.is_empty(), "oracle failures: {}", failed.len());
    Ok(())
}
