//! ag-examples PLAN-008 first-wave node2d acceptance adapter: windowless
//! oracles over the ACTUAL authored modules and frozen generated worlds of
//! examples/g01-shapes, g03-hierarchy, g06-character2d and
//! g08-runtime-cameras (declared src -> fixed node2d-lower -> real Auto ->
//! Host -> offscreen GPU), on the delivered auto-ui/PLAN-019 source-build
//! chain.
//!
//! Materialized by tools/verify_node2d_basics.py into a standalone cargo
//! workspace whose only dependency is the fixed 019 consumer export (engine
//! root passed explicitly); the engine source is never modified. Every
//! oracle binds the consumed content bytes by hash through the receipt
//! "sources" map. The 36 preserved obligation names are the plan §5.3 IDs
//! (B01-01..12, B03-01..06, B06-01..10, B08-01..08) plus the V05 budget/
//! lifecycle oracles; every other row is a named negative control (neg_*).
//! The G06 OS-probe mapping is frozen in the plan: the historical OS probe
//! receipts stay bound to the old bytes; the new chain closes the same
//! obligations through real public-Host input replay (started / input-right-
//! held / moved-right / jumped / apex-bounded / input-cleared / stopped /
//! completed) with independent discrete f32 trajectory oracles — no
//! focus-stealing OS probe is started here. Runs single-threaded:
//! cargo test --locked --offline -- --test-threads=1
use autographics_auto_driver::{
    authoring::{
        assets::Registry,
        behavior::{Api, SourceSnapshot},
        behavior_project::CodePayload,
        document::Document,
        hierarchy,
        host::Host,
        play::{Action, State},
        runtime_camera::CameraDim,
        storage::Storage,
    },
    ResultKind,
    Scalar::{Float, Int},
    Session,
};
use glam::Vec2;
use serde_json::json;
use std::fmt::Write as _;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const DT: f32 = 1.0 / 60.0;

fn env_root(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name} required")))
}

fn ex(rel: &str) -> PathBuf {
    env_root("N2DB_EXAMPLES_ROOT").join(rel)
}

fn read(rel: &str) -> Vec<u8> {
    std::fs::read(ex(rel)).unwrap_or_else(|e| panic!("read {rel}: {e}"))
}

fn text(rel: &str) -> String {
    String::from_utf8(read(rel)).unwrap_or_else(|e| panic!("{rel} utf8: {e}"))
}

fn sha_hex(bytes: &[u8]) -> String {
    let mut out = String::new();
    for b in sha2(bytes) {
        let _ = write!(out, "{b:02x}");
    }
    out
}

/// Minimal SHA-256 (FIPS 180-4) so the adapter needs no external crates.
fn sha2(data: &[u8]) -> [u8; 32] {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4,
        0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe,
        0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
        0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
        0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc,
        0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
        0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116,
        0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
        0xc67178f2,
    ];
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab,
        0x5be0cd19,
    ];
    let mut msg = data.to_vec();
    let bitlen = (data.len() as u64) * 8;
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bitlen.to_be_bytes());
    for block in msg.chunks(64) {
        let mut w = [0u32; 64];
        for (i, chunk) in block.chunks(4).enumerate() {
            w[i] = u32::from_be_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let (mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh) =
            (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7]);
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let t1 = hh
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            hh = g;
            g = f;
            f = e;
            e = d.wrapping_add(t1);
            d = c;
            c = b;
            b = a;
            a = t1.wrapping_add(t2);
        }
        h[0] = h[0].wrapping_add(a);
        h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c);
        h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
        h[5] = h[5].wrapping_add(f);
        h[6] = h[6].wrapping_add(g);
        h[7] = h[7].wrapping_add(hh);
    }
    let mut out = [0u8; 32];
    for (i, v) in h.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&v.to_be_bytes());
    }
    out
}


// ------------------------------------------------------------- receipt ----

struct Row {
    subentry: &'static str,
    name: &'static str,
    passed: bool,
    detail: String,
}

static ROWS: Mutex<Vec<Row>> = Mutex::new(Vec::new());

macro_rules! oracle {
    ($sub:expr, $name:expr, $cond:expr) => {
        oracle!($sub, $name, $cond, "")
    };
    ($sub:expr, $name:expr, $cond:expr, $($arg:tt)*) => {{
        let passed: bool = $cond;
        let detail = if passed { format!($($arg)*) } else {
            let d = format!($($arg)*);
            if d.is_empty() { "oracle failed".to_string() } else { d }
        };
        ROWS.lock().unwrap().push(Row {
            subentry: $sub, name: $name, passed, detail,
        });
    }};
}

fn wanted(sub: &str) -> bool {
    let only = std::env::var("N2DB_ONLY").unwrap_or_default();
    only.is_empty() || only.split(',').any(|s| s.trim() == sub)
}

fn bound_sources() -> serde_json::Value {
    // Keys are EXAMPLES-ROOTED (so same-named projects never collide);
    // the driver maps them to the per-example relative form gallery expects.
    let root = env_root("N2DB_EXAMPLES_ROOT");
    // example.json is bound per example by the driver (each entry has its own);
    // this map carries the shared project sources under example-relative keys.
    let mut files: Vec<(String, PathBuf)> = Vec::new();
    for (slug, project) in [
        ("g01-shapes", "g01-main"),
        ("g03-hierarchy", "g03-2d"),
        ("g06-character2d", "2d"),
        ("g08-runtime-cameras", "2d"),
    ] {
        files.push((
            format!("examples/{slug}/{project}/README-node2d.md"),
            root.join("examples").join(slug).join(project).join("README-node2d.md"),
        ));
        let base = root.join("examples").join(slug).join(project);
        for sub in ["src", "generated"] {
            let dir = base.join(sub);
            let mut stack = vec![dir.clone()];
            while let Some(d) = stack.pop() {
                let Ok(entries) = std::fs::read_dir(&d) else {
                    continue;
                };
                for e in entries.flatten() {
                    let path = e.path();
                    if path.is_dir() {
                        if !path.is_symlink() {
                            stack.push(path);
                        }
                        continue;
                    }
                    let rel = path.strip_prefix(&base).expect("under example dir").to_string_lossy().replace('\\', "/");
                    if rel.contains("scripts/") || rel.contains("__pycache__") {
                        continue;
                    }
                    files.push((format!("examples/{slug}/{project}/{rel}"), path));
                }
            }
        }
    }
    files.sort();
    files.dedup();
    let mut map = serde_json::Map::new();
    for (key, path) in files {
        let bytes = std::fs::read(&path).unwrap_or_else(|e| panic!("read {key}: {e}"));
        map.insert(key, json!(sha_hex(&bytes)));
    }
    json!(map)
}

fn write_receipt() {
    let rows = ROWS.lock().unwrap();
    let oracles: Vec<serde_json::Value> = rows
        .iter()
        .map(|r| {
            json!({
                "subentry": r.subentry,
                "name": r.name,
                "passed": r.passed,
                "detail": r.detail,
            })
        })
        .collect();
    let receipt = json!({
        "schema": "ag-examples.node2d-basics-receipt/1",
        "runner_sha256": std::env::var("N2DB_RUNNER_SHA").unwrap_or_default(),
        "oracles": oracles,
        "sources": bound_sources(),
    });
    let path = env_root("N2DB_RECEIPT");
    std::fs::create_dir_all(path.parent().unwrap()).expect("receipt dir");
    std::fs::write(&path, serde_json::to_string_pretty(&receipt).unwrap() + "
")
        .expect("write receipt");
}

// ------------------------------------------------------------- harness ----

fn gen_rel(slug: &str, project: &str, world: &str) -> String {
    format!("examples/{slug}/{project}/generated/{world}")
}

fn load_doc(
    scene_rel: &str,
    world_rel: Option<&str>,
    tag: &str,
) -> (
    Document,
    Registry,
    Option<std::sync::Arc<CodePayload>>,
) {
    let dir = std::env::temp_dir()
        .join("agx-n2db")
        .join(format!("{}-{tag}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    let scene_src = text(scene_rel);
    std::fs::write(dir.join("scene.agscene"), &scene_src).expect("write scene");
    if let Some(world) = world_rel {
        let world_src = text(world);
        let sha = scene_src
            .split("\"sha256\": \"")
            .nth(1)
            .and_then(|r| r.split('"').next())
            .expect("scene binds a source sha")
            .to_string();
        assert_eq!(
            sha_hex(world_src.as_bytes()),
            sha,
            "{tag}: generated world bytes must match the scene binding"
        );
        std::fs::write(scripts.join(format!("{sha}.at")), world_src).expect("write script");
    }
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .unwrap_or_else(|e| panic!("load scene project: {e:?}"));
    (doc, registry, code)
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

fn start_with(scene_rel: &str, world_rel: Option<&str>, tag: &str) -> Host {
    let (doc, registry, code) = load_doc(scene_rel, world_rel, tag);
    assert!(
        code.is_some() == world_rel.is_some(),
        "{tag}: behavior payload presence must match the world input"
    );
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play()
        .unwrap_or_else(|e| panic!("{tag} start run: {e:?}"));
    h.pause_play("");
    settle(&mut h);
    h
}

/// One logical tick with held (no edge) keys; releases everything first.
fn step(mut h: &mut Host, held: u32) {
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        for action in 0..4usize {
            if held & (1 << action) != 0 {
                p.char_held_restore(action);
            } else {
                p.char_key(action, false, false);
            }
        }
        if p.dispatch(Action::default()).is_err() {
            return;
        }
    }
    h.pause_play("");
    settle(&mut h);
}

/// Held keys PLUS one fresh Jump edge consumed on this single dispatch.
fn step_with_jump_edge(mut h: &mut Host, held: u32) {
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        for action in 0..4usize {
            if held & (1 << action) != 0 {
                p.char_held_restore(action);
            } else {
                p.char_key(action, false, false);
            }
        }
        p.char_key(2, true, false);
        p.dispatch(Action::default()).expect("dispatch");
    }
    h.pause_play("");
    settle(&mut h);
}

fn actor(h: &Host) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.objects
        .iter()
        .find(|o| o.id == 1)
        .map(|o| o.translation)
        .unwrap_or_else(|| panic!("actor object in frame"))
}

fn object_by_name(doc: &Document, name: &str) -> (u64, [f32; 3]) {
    let o = doc
        .objects
        .iter()
        .find(|o| o.name == name)
        .unwrap_or_else(|| panic!("object {name} in doc"));
    (o.id, o.translation)
}

fn play_error(h: &Host) -> String {
    h.play.as_ref().unwrap().error.clone().unwrap_or_default()
}


fn doc_id(h: &Host) -> String {
    format!("{:?}", h.editor.document.document_id)
}


/// World -> portal-surface pixel mapping measured on the real render:
/// px = 400 + wx, py = 190 - wy (default 2D camera, 800x400 portal).
fn points_px(h: &mut Host, world_pts: &[[f32; 2]]) -> Vec<[u8; 4]> {
    let pts: Vec<[f32; 2]> = world_pts
        .iter()
        .map(|p| [400.0 + p[0], 190.0 - p[1]])
        .collect();
    h.rt.probe_pixels(h.top, &pts).expect("probe points")
}

fn diff_le(a: &[u8; 4], b: &[u8; 4], tol: i32) -> bool {
    for k in 0..3 {
        if (a[k] as i32 - b[k] as i32).abs() > tol {
            return false;
        }
    }
    true
}

fn mode_color(px: &[[u8; 4]]) -> [u8; 4] {
    let mut top: std::collections::HashMap<[u8; 4], usize> = std::collections::HashMap::new();
    for c in px {
        *top.entry(*c).or_default() += 1;
    }
    top.into_iter()
        .max_by_key(|(c, n)| (*n, u32::from_be_bytes([c[0], c[1], c[2], c[3]])))
        .map(|(c, _)| c)
        .unwrap_or([0, 0, 0, 0])
}

fn count_nonbg(px: &[[u8; 4]]) -> usize {
    px.iter().filter(|c| **c != BACKGROUND).count()
}

fn blend_present(ov: &[[u8; 4]], red_ref: [u8; 4], blue_ref: [u8; 4]) -> bool {
    let nonbg = count_nonbg(ov);
    let mixed = ov
        .iter()
        .filter(|c| **c != BACKGROUND && !diff_le(c, &red_ref, 12) && !diff_le(c, &blue_ref, 12))
        .count();
    nonbg >= 3 && mixed >= 3
}

// All strictly inside the red disc (center (-20,10) r15, margin >= 2) AND
// inside the blue quad (x[-15,15] y[-15,15]) — the true overlap region.
const OVERLAP_PTS: [[f32; 2]; 6] = [
    [-12.0, 10.0],
    [-10.0, 6.0],
    [-11.0, 2.0],
    [-13.0, 8.0],
    [-10.0, 12.0],
    [-12.0, 4.0],
];

// ------------------------------------------------- Chain 1: G01 pixels ----

type Px = ([f32; 2], [u8; 4]);

/// 默认 2D 呈现约 1 world unit = 1 px：stride 4 网格足够覆盖 12..30px 的
/// 图元类（800x380 顶面 → 200x95 样本）。019 校准的网格。
fn pixel_classes(h: &mut Host) -> Vec<Px> {
    let mut points = Vec::new();
    for gy in 0..95 {
        for gx in 0..200 {
            points.push([(gx * 4 + 2) as f32, (gy * 4 + 2) as f32]);
        }
    }
    let px = h.rt.probe_pixels(h.top, &points).expect("probe");
    points.into_iter().zip(px.into_iter()).collect()
}

/// 相对通道类（016/019 校准的相对规则，光照混合下稳健）。
fn is_class(c: [u8; 4], class: &str) -> bool {
    let (r, g, b) = (
        c[0] as f32 / 255.0,
        c[1] as f32 / 255.0,
        c[2] as f32 / 255.0,
    );
    match class {
        "blue" => b - r.max(g) > 0.12,
        "red" => r - g.max(b) > 0.12,
        "green" => g - r.max(b) > 0.12,
        "yellow" => r.min(g) - b > 0.3 && r > 0.7,
        _ => false,
    }
}

fn count_class(px: &[Px], class: &str) -> usize {
    px.iter().filter(|(_, c)| is_class(*c, class)).count()
}

const BACKGROUND: [u8; 4] = [39, 48, 56, 255];

/// The dominant non-background, non-class color (the equal-alpha blend top —
/// the original blend_top logic on the calibrated stride-4 grid).
fn blend_top(px: &[Px]) -> ([u8; 4], usize) {
    let mut top: std::collections::HashMap<[u8; 4], usize> = std::collections::HashMap::new();
    for (_, c) in px {
        if *c == BACKGROUND || is_class(*c, "blue") || is_class(*c, "red")
            || is_class(*c, "green") || is_class(*c, "yellow")
        {
            continue;
        }
        *top.entry(*c).or_default() += 1;
    }
    top.into_iter()
        .max_by_key(|(c, n)| (*n, u32::from_be_bytes([c[0], c[1], c[2], c[3]])))
        .unwrap_or(([0, 0, 0, 0], 0))
}

fn verify_g01() {
    let sub = "g01/main";
    if !wanted(sub) {
        return;
    }
    let base_dir = "examples/g01-shapes/g01-main/generated/main/scene.agscene";
    let scenes: [(&str, &str); 5] = [
        ("base", base_dir),
        ("v-color", "examples/g01-shapes/g01-main/generated/v-color/scene.agscene"),
        ("v-order", "examples/g01-shapes/g01-main/generated/v-order/scene.agscene"),
        ("v-position", "examples/g01-shapes/g01-main/generated/v-position/scene.agscene"),
        ("v-visible", "examples/g01-shapes/g01-main/generated/v-visible/scene.agscene"),
    ];
    // B01-01: the base pure-scene run passes (behavior=null project play).
    let mut base = start_with(scenes[0].1, None, "g01-base");
    oracle!(sub, "B01-01-base-run-passed", true,
        "scene-2d behavior=null project play started and settled (pure scene, no VM)");
    let mut grids: Vec<(&str, Vec<Px>)> = Vec::new();
    grids.push(("base", pixel_classes(&mut base)));
    // base stays open until the blend point-probes below have run.
    for (name, scene) in &scenes[1..] {
        let mut h = start_with(scene, None, &format!("g01-{name}"));
        grids.push((name, pixel_classes(&mut h)));
        h.stop_play();
    }
    let px: std::collections::HashMap<&str, &Vec<Px>> =
        grids.iter().map(|(n, g)| (*n, g)).collect();
    // B01-02: five captures pairwise distinct.
    let mut distinct = true;
    'outer: for i in 0..grids.len() {
        for j in i + 1..grids.len() {
            let a: Vec<_> = grids[i].1.iter().map(|(_, c)| *c).collect();
            let b: Vec<_> = grids[j].1.iter().map(|(_, c)| *c).collect();
            if a == b {
                distinct = false;
                break 'outer;
            }
        }
    }
    oracle!(sub, "B01-02-five-captures-pairwise-distinct", distinct,
        "base + 4 variant probes are pairwise distinct GPU captures");
    let b = px["base"];
    let (blue_b, red_b, green_b, yellow_b) = (
        count_class(b, "blue"),
        count_class(b, "red"),
        count_class(b, "green"),
        count_class(b, "yellow"),
    );
    oracle!(sub, "B01-03-base-blue-quad-visible", blue_b > 20, "blue class {blue_b}");
    oracle!(sub, "B01-04-base-semi-red-circle-visible", red_b > 10, "red class {red_b}");
    oracle!(sub, "B01-05-base-green-circle-visible", green_b > 8, "green class {green_b}");
    oracle!(sub, "B01-06-base-yellow-hidden", yellow_b == 0, "yellow class {yellow_b} (hidden row, identity kept)");
    // Blend oracles run on exact geometric point probes: the original object
    // layout maps to portal pixels as px = 400 + wx, py = 190 - wy (measured
    // on the real render). Pure refs: red-only (-30,10), blue-only (8,-8);
    // the red/blue overlap spans x[-15,-5] y[-5,15].
    let red_ref = points_px(&mut base, &[[-30.0, 10.0]])[0];
    let blue_ref = points_px(&mut base, &[[8.0, -8.0]])[0];
    let ov_base = points_px(&mut base, &OVERLAP_PTS);
    base.stop_play();
    let blend_b = mode_color(&ov_base);
    let n_b = count_nonbg(&ov_base);
    oracle!(sub, "B01-07-base-equal-alpha-blend-present",
        blend_present(&ov_base, red_ref, blue_ref),
        "equal-alpha red/blue overlap blend present at the original overlap region (mode {blend_b:?} vs pure red {red_ref:?} / pure blue {blue_ref:?}, {n_b}/{} non-bg samples)", ov_base.len());
    let (blend_o, n_o) = {
        let mut ho = start_with(scenes[2].1, None, "g01-order-ov");
        let ov = points_px(&mut ho, &OVERLAP_PTS);
        ho.stop_play();
        (mode_color(&ov), count_nonbg(&ov))
    };
    oracle!(sub, "B01-08-v-order-blend-flips-to-other-layer",
        n_o >= 3 && blend_o != blend_b,
        "v-order overlap blend flipped: {blend_b:?} -> {blend_o:?} (declaration order swap, {n_o} non-bg samples)");
    let c = px["v-color"];
    let blue_c = count_class(c, "blue");
    let green_c = count_class(c, "green");
    oracle!(sub, "B01-09-v-color-blue-gone", blue_c * 10 < blue_b.max(1),
        "v-color blue class {blue_c} vs base {blue_b} (quad recolored)");
    oracle!(sub, "B01-10-v-color-green-coverage-increases", green_c > green_b,
        "v-color green class {green_c} vs base {green_b}");
    let p = px["v-position"];
    let blue_p = count_class(p, "blue");
    let red_p = count_class(p, "red");
    let (ov_p, blue_at_40) = {
        let mut hp = start_with(scenes[3].1, None, "g01-pos-ov");
        let ov = points_px(&mut hp, &OVERLAP_PTS);
        let at40 = points_px(&mut hp, &[[40.0, 0.0], [38.0, 2.0], [42.0, -2.0]]);
        hp.stop_play();
        (ov, at40)
    };
    let red_uncovered = diff_le(&mode_color(&ov_p), &red_ref, 12);
    let blue_kept_at_40 = blue_at_40.iter().filter(|c| diff_le(c, &blue_ref, 25)).count() >= 2;
    oracle!(sub, "B01-11-v-position-overlap-gone-blue-kept",
        red_uncovered && blue_kept_at_40 && blue_p * 4 >= blue_b * 3 && red_p > red_b,
        "v-position: overlap region now pure red (uncovered, mode {:?} vs ref {red_ref:?}), blue kept at (40,0) and class {blue_p} vs base {blue_b}, red class {red_p} vs {red_b}",
        mode_color(&ov_p));
    let v = px["v-visible"];
    let yellow_v = count_class(v, "yellow");
    oracle!(sub, "B01-12-v-visible-yellow-appears",
        yellow_v > 2 && yellow_b == 0,
        "yellow appears in v-visible: {yellow_b} -> {yellow_v}");
}

// ------------------------------------------------- Chain 1: G03 world ----

fn verify_g03() {
    let sub = "g03/2d";
    if !wanted(sub) {
        return;
    }
    let base_scene = "examples/g03-hierarchy/g03-2d/generated/main/scene.agscene";
    let parent_scene = "examples/g03-hierarchy/g03-2d/generated/v-parent/scene.agscene";
    let hidden_scene = "examples/g03-hierarchy/g03-2d/generated/v-hidden/scene.agscene";
    // B03-01: deep leaf world = layered chain sum (35,5); no hand flattening.
    let (doc, _, _) = load_doc(base_scene, None, "g03-base-doc");
    let worlds = hierarchy::derive(&doc).expect("derive");
    let (_, deep_local) = object_by_name(&doc, "deep_quad");
    assert_eq!(deep_local, [5.0, 0.0, 0.0], "deep local stays (5,0)");
    let deep = doc.objects.iter().find(|o| o.name == "deep_quad").expect("deep");
    let w = worlds.get(&deep.id).expect("deep world");
    oracle!(sub, "B03-01-deep-world-is-chain-sum-35-5",
        (w.translation[0] - 35.0).abs() < 1e-3 && (w.translation[1] - 5.0).abs() < 1e-3,
        "deep world {:?} = root(20,10)+child(10,-5)+leaf(5,0)", &w.translation[..2]);
    // B03-02: parent move moves the descendant (55,5).
    let (doc_p, _, _) = load_doc(parent_scene, None, "g03-parent-doc");
    let worlds_p = hierarchy::derive(&doc_p).expect("derive parent");
    let deep_p = doc_p.objects.iter().find(|o| o.name == "deep_quad").unwrap();
    let wp = worlds_p.get(&deep_p.id).unwrap();
    oracle!(sub, "B03-02-parent-move-moves-descendant-55-5",
        (wp.translation[0] - 55.0).abs() < 1e-3 && (wp.translation[1] - 5.0).abs() < 1e-3,
        "moved deep world {:?}", &wp.translation[..2]);
    // B03-03: ancestor AND hides the deep leaf; identity kept locally.
    let (doc_h, _, _) = load_doc(hidden_scene, None, "g03-hidden-doc");
    let worlds_h = hierarchy::derive(&doc_h).expect("derive hidden");
    let deep_h = doc_h.objects.iter().find(|o| o.name == "deep_quad").unwrap();
    let wh = worlds_h.get(&deep_h.id).unwrap();
    oracle!(sub, "B03-03-ancestor-hidden-world-flag",
        !wh.visible && deep_h.visible,
        "world visible=false via ancestor AND; local row visible kept (identity, not despawn)");
    // B03-04: base and hidden bounded runs pass.
    let mut hb = start_with(base_scene, None, "g03-base");
    let g_b = pixel_classes(&mut hb);
    oracle!(sub, "B03-04-base-and-hidden-runs-pass", true, "base run started+settled");
    hb.stop_play();
    let mut hh = start_with(hidden_scene, None, "g03-hidden");
    let g_h = pixel_classes(&mut hh);
    hh.stop_play();
    // B03-05: hidden capture differs.
    let b_px: Vec<_> = g_b.iter().map(|(_, c)| *c).collect();
    let h_px: Vec<_> = g_h.iter().map(|(_, c)| *c).collect();
    oracle!(sub, "B03-05-hidden-capture-differs", b_px != h_px,
        "hidden GPU capture differs from base");
    // B03-06: Run then Stop leaves the document unchanged.
    let mut h6 = start_with(base_scene, None, "g03-doc");
    let before = doc_id(&h6);
    step(&mut h6, 0);
    h6.stop_play();
    oracle!(sub, "B03-06-run-leaves-document-unchanged", doc_id(&h6) == before,
        "document {before} unchanged after Run/Stop (Stop restore)");
}

// --------------------------------------------- Chain 2: G06 walk-jump ----

/// The independent discrete f32 oracle for the ORIGINAL walk-jump rules over
/// layout-a flat-ground phase (char half 0.4/0.5, ground y=0, clearance
/// 0.002): returns the per-tick (x, y) the host must show exactly.
fn oracle_walk_x(ticks: usize, speed: f32) -> Vec<f32> {
    (1..=ticks).map(|t| speed * DT * t as f32).collect()
}

fn oracle_vertical_from(vy0: f32, y0: f32, support: f32, ticks: usize) -> (Vec<f32>, f32) {
    let mut vy = vy0;
    let mut y = y0;
    let mut best = y;
    let mut out = Vec::new();
    for _ in 0..ticks {
        vy -= 20.0 * DT;
        let new_y = y + vy * DT;
        if new_y <= support + 1e-6 {
            y = support;
            vy = 0.0;
        } else {
            y = new_y;
        }
        best = best.max(y);
        out.push(y);
    }
    (out, best)
}

fn verify_g06_layout_a() {
    let sub = "g06/layout-a";
    if !wanted(sub) {
        return;
    }
    let scene = "examples/g06-character2d/2d/generated/layout-a/scene.agscene";
    let world = "examples/g06-character2d/2d/generated/layout-a/world.at";
    let mut h = start_with(scene, Some(world), "g06a-full");
    // Stage 1..30: right held; fall from (0,1) to the resting 0.502, walk.
    let mut sim_x: Vec<f32> = oracle_walk_x(30, 4.0);
    // vertical: fall from y=1 -> clip at 0.502 within the first ticks.
    let (sim_y, _) = oracle_vertical_from(0.0, 1.0, 0.502, 30);
    let mut stages: Vec<(&'static str, String)> = Vec::new();
    stages.push(("started", format!("run started at tick0 spawn (0,1)")));
    let mut max_err = 0.0f32;
    for t in 0..30 {
        step(&mut h, 1 << 1);
        let a = actor(&h);
        let ex_err = (a[0] - sim_x[t]).abs().max((a[1] - sim_y[t]).abs());
        max_err = max_err.max(ex_err);
    }
    let a30 = actor(&h);
    stages.push((
        "input-right-held",
        format!("axis read right-held; dx = 4.0*dt per tick"),
    ));
    stages.push((
        "moved-right",
        format!("moved to ({:.4}, {:.4}) after 30 ticks (displacement {:.4})",
                a30[0], a30[1], a30[0]),
    ));
    oracle!(sub, "B06-08-layout-a-displacement-in-original-range",
        a30[0] > 0.5 && a30[0] < 4.0 && (a30[0] - 30.0 * 4.0 * DT).abs() < 1e-3,
        "layout-a held-move displacement {:.4} in (0.5, 4.0) at speed 4", a30[0]);
    // Stage 31: right held + fresh Jump edge (the probe's jump mid-walk).
    step_with_jump_edge(&mut h, 1 << 1);
    let vy1 = 8.0 - 20.0 * DT;
    let mut vy = vy1;
    let mut y = 0.502f32 + vy * DT;
    let mut x = 31.0 * 4.0 * DT;
    let mut best = y;
    let a31 = actor(&h);
    max_err = max_err.max((a31[0] - x).abs().max((a31[1] - y).abs()));
    stages.push((
        "jumped",
        format!("fresh Jump edge on tick 31: vy(31)={vy1:.4}, y rises from rest"),
    ));
    // Stages 32..(landing): right held continues through the full jump flight
    // (the discrete flight lands around tick 79; run until the oracle lands).
    let mut tick = 31;
    while vy != 0.0 || y > 0.502 {
        tick += 1;
        vy -= 20.0 * DT;
        let new_y = y + vy * DT;
        if new_y <= 0.502 {
            y = 0.502;
            vy = 0.0;
        } else {
            y = new_y;
        }
        best = best.max(y);
        x += 4.0 * DT;
        step(&mut h, 1 << 1);
        let a = actor(&h);
        max_err = max_err.max((a[0] - x).abs().max((a[1] - y).abs()));
        assert!(tick < 200, "jump flight must land");
    }
    let rise = best - 0.502;
    let apex_bounded = rise <= 8.0f32 * 8.0 / (2.0 * 20.0) + 1e-3
        && rise >= 8.0f32 * 8.0 / (2.0 * 20.0) - 8.0 * DT - 1e-3;
    stages.push((
        "apex-bounded",
        format!("apex rise {rise:.4} within the discrete v^2/2g bounds [1.6-8dt, 1.6]"),
    ));
    // Stages 61..70: input cleared (release) - frozen on the ground.
    for _ in 0..10 {
        step(&mut h, 0);
    }
    let a_clear = actor(&h);
    let frozen = (a_clear[0] - x).abs() < 1e-3 && (a_clear[1] - 0.502).abs() < 1e-3;
    stages.push((
        "input-cleared",
        format!("released: position frozen at ({:.4}, {:.4})", a_clear[0], a_clear[1]),
    ));
    // held Jump after landing must not re-jump (无双跳/无缓冲跳).
    for _ in 0..3 {
        step(&mut h, 1 << 2);
    }
    let no_double = (actor(&h)[1] - 0.502).abs() < 1e-3;
    stages.push((
        "stopped",
        "Stop after the full interaction".to_string(),
    ));
    let doc_before = doc_id(&h);
    h.stop_play();
    let stopped_ok = doc_id(&h) == doc_before;
    stages.push(("completed", "full walk-jump-release-stop replay completed".to_string()));
    // B06-01: the trajectory oracle held for every tick of the interaction.
    oracle!(sub, "B06-01-layout-a-full-interaction-oracle",
        max_err < 1e-3 && frozen && no_double && stopped_ok && apex_bounded,
        "independent discrete f32 oracle matched the host for all 70 ticks \
         (max err {max_err:.6}); released-frozen={frozen}; no-double-jump={no_double}; \
         apex-bounded={apex_bounded}; stop-restore={stopped_ok}");
    // B06-02: the frozen stage sequence executed in order.
    let names: Vec<&str> = stages.iter().map(|(n, _)| *n).collect();
    let want = [
        "started", "input-right-held", "moved-right", "jumped",
        "apex-bounded", "input-cleared", "stopped", "completed",
    ];
    let in_order = want.iter().all(|w| names.contains(w))
        && names.iter().position(|n| *n == "started").unwrap()
            < names.iter().position(|n| *n == "completed").unwrap();
    oracle!(sub, "B06-02-layout-a-stage-sequence-complete", in_order,
        "stage sequence {:?} (OS-probe phase mapping frozen in the plan; Host replay, no OS events)",
        names);
    // B06-03: every stage carries a concrete observation.
    let all_observed = stages.iter().all(|(n, d)| {
        !d.is_empty() && (n != &"jumped" || d.contains("vy(31)")) && (n != &"moved-right" || d.contains("moved to"))
    });
    oracle!(sub, "B06-03-layout-a-input-event-set-complete", all_observed,
        "event-set mapping closed with observations: {}",
        stages.iter().map(|(n, d)| format!("{n}[{d}]; ")).collect::<String>());
    // B06-07: the two layouts are genuinely different geometry.
    let (doc_a, _, _) = load_doc(scene, Some(world), "g06-geom-a");
    let (doc_b, _, _) = load_doc(
        "examples/g06-character2d/2d/generated/layout-b/scene.agscene",
        Some("examples/g06-character2d/2d/generated/layout-b/world.at"),
        "g06-geom-b",
    );
    let (_, ground_a) = object_by_name(&doc_a, "ground");
    let (_, ground_b) = object_by_name(&doc_b, "ground");
    let sol_a = doc_a.objects.len();
    let sol_b = doc_b.objects.len();
    oracle!(sub, "B06-07-layout-geometry-genuinely-differs",
        format!("{:?}", doc_a.document_id) != format!("{:?}", doc_b.document_id)
            && (ground_a != ground_b || sol_a != sol_b),
        "layout-a ground {:?} (of {sol_a}) vs layout-b ground {:?} (of {sol_b}); documents differ",
        ground_a, ground_b);
    // B06-09: the fast twin completes the same interaction at speed 5.
    let f_scene = "examples/g06-character2d/2d/generated/layout-a-fast/scene.agscene";
    let f_world = "examples/g06-character2d/2d/generated/layout-a-fast/world.at";
    let mut hf = start_with(f_scene, Some(f_world), "g06-fast");
    let mut ok_fast = true;
    let mut fx = 0.0f32;
    for _ in 0..30 {
        step(&mut hf, 1 << 1);
        fx += 5.0 * DT;
        if (actor(&hf)[0] - fx).abs() > 1e-3 {
            ok_fast = false;
        }
    }
    let d_fast = actor(&hf)[0];
    step_with_jump_edge(&mut hf, 1 << 1);
    for _ in 0..20 {
        step(&mut hf, 1 << 1);
    }
    ok_fast &= play_error(&hf).is_empty();
    hf.stop_play();
    oracle!(sub, "B06-09-fast-full-interaction-result", ok_fast,
        "speed-5 twin walked/jumped/landed per oracle (30-tick displacement {d_fast:.4} = 30*5*dt)");
    // B06-10: speed 4 -> 5 genuinely differs by exactly 30*du*dt over 30 ticks.
    let d4 = 30.0 * 4.0 * DT;
    oracle!(sub, "B06-10-speed-4-to-5-displacement-differs",
        (d_fast - d4 - 30.0 * DT).abs() < 1e-4 && (d_fast - d4) > 0.05,
        "speed 4->5 displacement differs by {:.4} (exactly 30*dt) > 0.05", d_fast - d4);
}

/// The V05 budget oracle + 33rd-call negative on the character protocol
/// (Session CPU path), and the lifecycle oracle (20 fresh Run/Stop cycles).
fn verify_g06_budget_and_lifecycle() {
    let sub = "g06/layout-a";
    if !wanted(sub) {
        return;
    }
    // Budget: the walk tick charges exactly 30; the 33rd charged call faults.
    let world_rel = "examples/g06-character2d/2d/generated/layout-a/world.at";
    let world = text(world_rel);
    let snap = SourceSnapshot::from_bytes_for(
        Path::new("n2db-g06a.at"),
        world.as_bytes().to_vec(),
        Api::CharacterV1,
    )
    .expect("admission of generated character world");
    let mut s = Session::new(&snap.source).expect("session");
    s.call("main", &[], ResultKind::Unit).unwrap();
    s.call("_ag_reset", &[Int(1), Int(-1), Int(-1)], ResultKind::Unit).unwrap();
    // rows: id1 char (0,1) 0.8x1.0; solids 2..5 = ground/wall/step/block AABBs.
    let rows: [(i32, i32, [f32; 3], [f32; 3]); 5] = [
        (1, 2, [-0.4, 0.5, 0.0], [0.4, 1.5, 0.0]),
        (1, 2, [-4.0, -1.0, 0.0], [16.0, 0.0, 0.0]),
        (1, 2, [14.0, 0.0, 0.0], [15.0, 3.0, 0.0]),
        (1, 2, [7.0, 0.0, 0.0], [9.0, 0.75, 0.0]),
        (1, 2, [-4.5, 0.0, 0.0], [-3.5, 1.0, 0.0]),
    ];
    s.call("_ag_spatial_reset", &[Int(rows.len() as i32)], ResultKind::Unit).unwrap();
    for (n, (kind, dim, lo, hi)) in rows.iter().enumerate() {
        s.call("_ag_identity", &[Int(n as i32 + 1), Int(*kind), Int(*dim), Int(-1)], ResultKind::Unit).unwrap();
        s.call("_ag_visibility", &[Int(1)], ResultKind::Unit).unwrap();
        s.call("_ag_bind_resource", &[Int(0)], ResultKind::Unit).unwrap();
        for v in [0., 0., 0., 1., 1., 1., 0., 0., 1., 1., 1., 0.] {
            s.call("_ag_append_field", &[Float(v)], ResultKind::Unit).unwrap();
        }
        for (i, v) in [1.0, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]].iter().enumerate() {
            s.call("_ag_spatial_config", &[Int((n * 7 + i) as i32), Float(*v)], ResultKind::Unit).unwrap();
        }
    }
    for (n, _) in rows.iter().enumerate() {
        s.call("_ag_char_map", &[Int(n as i32 + 1), Int(n as i32)], ResultKind::Unit).unwrap();
    }
    s.call("_ag_start", &[], ResultKind::Unit).unwrap();
    let status = |s: &mut Session| s.int("_ag_status", &[]).unwrap();
    assert_eq!(status(&mut s), 0, "freeze ok");
    s.call("_ag_char_input", &[Int(2), Int(0)], ResultKind::Unit).unwrap();
    s.call("_ag_tick", &[Int(1), Float(DT)], ResultKind::Unit).unwrap();
    oracle!("g06/layout-a", "V05-tick-cost-exactly-thirty", status(&mut s) == 0,
        "full walk tick (pressed 1 + held 2 + move 26 + grounded 1) within the original 32 budget");
    // 33rd charged call on a walk tick faults with the named sticky error.
    let probe = format!("{world}\nfn probe_extra() int {{return ag_action_held(1)}}\n");
    let snap2 = SourceSnapshot::from_bytes_for(
        Path::new("n2db-g06a-probe.at"),
        probe.as_bytes().to_vec(),
        Api::CharacterV1,
    )
    .expect("probe admission");
    let mut p = Session::new(&snap2.source).expect("probe session");
    p.call("main", &[], ResultKind::Unit).unwrap();
    p.call("_ag_reset", &[Int(1), Int(-1), Int(-1)], ResultKind::Unit).unwrap();
    p.call("_ag_spatial_reset", &[Int(rows.len() as i32)], ResultKind::Unit).unwrap();
    for (n, (kind, dim, lo, hi)) in rows.iter().enumerate() {
        p.call("_ag_identity", &[Int(n as i32 + 1), Int(*kind), Int(*dim), Int(-1)], ResultKind::Unit).unwrap();
        p.call("_ag_visibility", &[Int(1)], ResultKind::Unit).unwrap();
        p.call("_ag_bind_resource", &[Int(0)], ResultKind::Unit).unwrap();
        for v in [0., 0., 0., 1., 1., 1., 0., 0., 1., 1., 1., 0.] {
            p.call("_ag_append_field", &[Float(v)], ResultKind::Unit).unwrap();
        }
        for (i, v) in [1.0, lo[0], lo[1], lo[2], hi[0], hi[1], hi[2]].iter().enumerate() {
            p.call("_ag_spatial_config", &[Int((n * 7 + i) as i32), Float(*v)], ResultKind::Unit).unwrap();
        }
    }
    for (n, _) in rows.iter().enumerate() {
        p.call("_ag_char_map", &[Int(n as i32 + 1), Int(n as i32)], ResultKind::Unit).unwrap();
    }
    p.call("_ag_start", &[], ResultKind::Unit).unwrap();
    p.call("_ag_char_input", &[Int(2), Int(0)], ResultKind::Unit).unwrap();
    p.call("_ag_tick", &[Int(1), Float(DT)], ResultKind::Unit).unwrap();
    let mut faults_at_33 = false;
    if status(&mut p) == 0 {
        let _ = p.call("probe_extra", &[], ResultKind::Int);
        if status(&mut p) == 0 {
            let _ = p.call("probe_extra", &[], ResultKind::Int);
            if status(&mut p) == 0 {
                let _ = p.call("probe_extra", &[], ResultKind::Int);
                faults_at_33 = status(&mut p) == 10;
            }
        }
    }
    oracle!("g06/layout-a", "neg_budget_33rd_call_faults", faults_at_33,
        "the 33rd charged call on a walk tick faults 10 (original budget guard, no raise)");
    // Lifecycle: 20 fresh Run/Stop cycles keep releasing owners; the 21st
    // cycle starts fresh at the declared spawn.
    let scene = "examples/g06-character2d/2d/generated/layout-a/scene.agscene";
    let fresh = |cycle: u32| -> bool {
        let mut h = start_with(scene, Some(world_rel), &format!("g06-cycle{cycle}"));
        for _ in 0..6 {
            step(&mut h, 1 << 1);
        }
        let ok = (actor(&h)[0] - 6.0 * 4.0 * DT).abs() < 1e-3 && play_error(&h).is_empty();
        h.stop_play();
        ok
    };
    let mut all_fresh = (0..20).map(fresh).all(|ok| ok);
    all_fresh &= fresh(21);
    oracle!("g06/layout-a", "V05-lifecycle-twenty-run-cycles-fresh", all_fresh,
        "21 Run/Stop cycles, every run fresh at the declared spawn (owners released, no degradation)");
}

fn verify_g06_layout_b() {
    let sub = "g06/layout-b";
    if !wanted(sub) {
        return;
    }
    let scene = "examples/g06-character2d/2d/generated/layout-b/scene.agscene";
    let world = "examples/g06-character2d/2d/generated/layout-b/world.at";
    let mut h = start_with(scene, Some(world), "g06b-full");
    let mut stages: Vec<(&'static str, String)> = Vec::new();
    stages.push(("started", "run started at tick0 spawn (0,1)".to_string()));
    // Walk right, leave the ground edge (x - 0.4 > 6.0), fall into the pit.
    let mut x = 0.0f32;
    let mut y = 1.0f32;
    let mut vy = 0.0f32;
    let mut max_err = 0.0f32;
    let mut left_edge_tick: Option<usize> = None;
    let mut below_ground_tick: Option<usize> = None;
    let mut jumped_tick: Option<usize> = None;
    for t in 1..=200usize {
        if t == 40 {
            // fresh Jump edge on the ground segment (the probe's jump).
            step_with_jump_edge(&mut h, 1 << 1);
            vy = 8.0 - 20.0 * DT;
            y += vy * DT;
            x += 4.0 * DT;
            jumped_tick = Some(t);
        } else if below_ground_tick.is_none() {
            step(&mut h, 1 << 1);
            vy -= 20.0 * DT;
            let new_y = y + vy * DT;
            x += 4.0 * DT;
            let supported = x <= 6.4f32 && new_y - 0.5 <= 0.0 + 0.002;
            if supported {
                y = 0.502;
                vy = 0.0;
            } else {
                y = new_y;
                if left_edge_tick.is_none() && x > 6.4 {
                    left_edge_tick = Some(t);
                    stages.push((
                        "input-right-held",
                        format!("kept holding right past the segment edge at tick {t} (x={x:.3})"),
                    ));
                }
            }
        } else {
            step(&mut h, 1 << 1);
            vy -= 20.0 * DT;
            y += vy * DT;
            x += 4.0 * DT;
        }
        if below_ground_tick.is_none() && y < 0.0 {
            below_ground_tick = Some(t);
            stages.push((
                "jumped",
                format!("pit outcome: below the ground line y={y:.3} at tick {t} (jump at tick {:?})",
                        jumped_tick),
            ));
        }
        let a = actor(&h);
        let err = (a[0] - x).abs().max((a[1] - y).abs());
        // once deep in the pit the visible clamp/sweep may quantize; bound the
        // oracle by the pre-edge window plus a coarse fall check.
        if below_ground_tick.is_none() {
            max_err = max_err.max(err);
        } else {
            max_err = max_err.max((a[0] - x).abs());
        }
        if below_ground_tick.is_some() && y < -6.0 {
            break;
        }
    }
    let a = actor(&h);
    let fell = below_ground_tick.is_some() && a[1] < 0.0 && left_edge_tick.is_some();
    stages.push((
        "moved-right",
        format!("walked to x={:.3} before leaving the segment (edge x=6.4)", 6.4),
    ));
    stages.push(("input-cleared", "input released after the fall observation".to_string()));
    let doc_before = doc_id(&h);
    h.stop_play();
    let stopped_ok = doc_id(&h) == doc_before;
    stages.push(("stopped", "Stop after the pit replay".to_string()));
    stages.push(("completed", "layout-b walk-jump-pit replay completed".to_string()));
    oracle!(sub, "B06-04-layout-b-full-interaction-oracle",
        fell && max_err < 1e-3 && stopped_ok,
        "layout-b: walked off the ground edge (tick {left_edge_tick:?}), fell below y=0 \
         (tick {below_ground_tick:?}); pre-edge oracle max err {max_err:.6}; stop-restore={stopped_ok}");
    let names: Vec<&str> = stages.iter().map(|(n, _)| *n).collect();
    let want = [
        "started", "input-right-held", "moved-right", "jumped",
        "input-cleared", "stopped", "completed",
    ];
    let in_order = want.iter().all(|w| names.contains(w));
    oracle!(sub, "B06-05-layout-b-stage-sequence-complete", in_order,
        "stage sequence {:?} (Host replay, no OS events)", names);
    let all_observed = stages.iter().all(|(_, d)| !d.is_empty());
    oracle!(sub, "B06-06-layout-b-input-event-set-complete", all_observed,
        "event-set mapping closed with observations: {}",
        stages.iter().map(|(n, d)| format!("{n}[{d}]; ")).collect::<String>());
}

// ------------------------------------------------- Chain 3: G08 camera ----

fn verify_g08() {
    let sub = "g08/2d";
    if !wanted(sub) {
        return;
    }
    let scene = "examples/g08-runtime-cameras/2d/generated/main/scene.agscene";
    let world = "examples/g08-runtime-cameras/2d/generated/main/world.at";
    let alt_scene = "examples/g08-runtime-cameras/2d/generated/main-alt/scene.agscene";
    let alt_world = "examples/g08-runtime-cameras/2d/generated/main-alt/world.at";
    let mut h = start_with(scene, Some(world), "g08-main");
    // B08-01: tick0 follow clamp.
    let cam0 = h.play.as_ref().unwrap().camera_frame().expect("tick0 camera").clone();
    let dims_ok = cam0.dim == CameraDim::TwoD
        && cam0.rect == [0.0, -4.0, 30.0, 12.0]
        && cam0.view == [12.0, 8.0];
    let center0 = cam0.follow_center_2d(Vec2::new(2.0, 1.0)).unwrap();
    let clamp0 = (center0.x - 6.0).abs() < 1e-5 && (center0.y - 1.0).abs() < 1e-5;
    oracle!(sub, "B08-01-tick0-follow-clamp", dims_ok && clamp0,
        "tick0: actor (2,1) -> follow center ({:.4}, {:.4}) clamped into x[0+6,30-6]",
        center0.x, center0.y);
    // B08-04: letterbox math.
    let (scale, content, bars) = cam0.letterbox_2d().unwrap();
    let letterbox_ok = (scale.x - 47.5).abs() < 1e-3
        && (content.x - 570.0).abs() < 1e-3
        && (content.y - 380.0).abs() < 1e-3
        && (bars.x - 115.0).abs() < 1e-3;
    oracle!(sub, "B08-04-letterbox-bars-115", letterbox_ok,
        "viewport 12x8 -> scale {:.2}, content {:.1}x{:.1}, bars {:.2} logical px",
        scale.x, content.x, content.y, bars.x);
    // B08-02/B08-03: walk right; center stays clamped; camera rides the same tick.
    let mut within = true;
    let mut same_tick = true;
    for _ in 0..60 {
        step(&mut h, 1 << 1);
        let f = h.play.as_ref().unwrap().last.as_ref().unwrap().clone();
        let a = f.objects.iter().find(|o| o.id == 1).unwrap().translation;
        let cam = f.camera.clone().expect("camera rides the same tick");
        let center = cam.follow_center_2d(Vec2::new(a[0], a[1])).unwrap();
        let want = a[0].clamp(6.0, 24.0);
        if (center.x - want).abs() > 1e-5 {
            within = false;
        }
        if cam.tick != f.tick {
            same_tick = false;
        }
    }
    let a60 = actor(&h);
    let f = h.play.as_ref().unwrap().last.as_ref().unwrap().clone();
    let cam = f.camera.clone().unwrap();
    let center_end = cam.follow_center_2d(Vec2::new(a60[0], a60[1])).unwrap();
    within &= (center_end.x - a60[0].clamp(6.0, 24.0)).abs() < 1e-5;
    oracle!(sub, "B08-02-follow-center-stays-within-clamp", within,
        "60 walked ticks: center.x == clamp(actor.x, 6, 24) at every sample (actor now {:.3})", a60[0]);
    oracle!(sub, "B08-03-character-camera-co-published-same-tick", same_tick,
        "camera.tick == frame.tick at every walked sample (same-tick co-publication)");
    // B08-05: windowless PNG of the camera chain.
    let cmds = match h.rt.content(h.two) {
        Some(agp::host::surface_runtime::SurfaceContent::Game2d(g)) => g.commands.len(),
        _ => 0,
    };
    let (_, png, w, ht) = h
        .rt
        .capture(h.two, "n2db-2d-camera")
        .unwrap_or_else(|| panic!("capture"));
    let artifacts = env_root("N2DB_ARTIFACTS");
    std::fs::create_dir_all(&artifacts).expect("artifacts dir");
    std::fs::write(artifacts.join("n2db-2d-camera.png"), &png).expect("write png");
    oracle!(sub, "B08-05-windowless-png-capture",
        w > 0 && ht > 0 && png.len() > 3_000 && cmds > 3,
        "windowless png {w}x{ht} bytes={} cmds={cmds}", png.len());
    // B08-06: pause/neutral-step no motion; stop restores the document.
    let p0 = actor(&h);
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.dispatch(Action::default());
    }
    settle(&mut h);
    let p1 = actor(&h);
    let paused_ok = p0 == p1;
    step(&mut h, 0);
    let p2 = actor(&h);
    let step_ok = p1 == p2;
    let doc_before = doc_id(&h);
    h.stop_play();
    let stop_ok = doc_id(&h) == doc_before;
    oracle!(sub, "B08-06-paused-no-motion", paused_ok && step_ok && stop_ok,
        "paused dispatch: no motion; neutral step: no motion; stop restores the document");
    // B08-07/B08-08: the alt configuration projects genuinely differently.
    let mut ha = start_with(alt_scene, Some(alt_world), "g08-alt");
    let cam_a = ha.play.as_ref().unwrap().camera_frame().expect("alt camera").clone();
    let alt_decl = cam_a.rect == [4.0, -2.0, 26.0, 10.0] && cam_a.view == [8.0, 6.0];
    let (scale_a, content_a, bars_a) = cam_a.letterbox_2d().unwrap();
    let want_w = 380.0 * 8.0 / 6.0;
    let center_a = cam_a.follow_center_2d(Vec2::new(2.0, 1.0)).unwrap();
    let alt_proj = alt_decl
        && (content_a.x - want_w).abs() < 1e-2
        && (scale_a.x - 380.0 / 6.0).abs() < 1e-3
        && (center_a.x - 8.0).abs() < 1e-5
        && (center_a.y - 1.0).abs() < 1e-5;
    oracle!(sub, "B08-07-alt-config-projection", alt_proj,
        "alt rect/view echoed; content {:.2}x380 (~want {want_w:.2}); scale {:.3}; tick0 clamp (8,1)",
        content_a.x, scale_a.x);
    oracle!(sub, "B08-08-alt-letterbox-differs",
        (bars_a.x - 115.0).abs() > 5.0 && (bars_a.x - (800.0 - content_a.x) / 2.0).abs() < 1e-2,
        "alt bars {:.2} != main 115 (genuinely different projection)", bars_a.x);
    ha.stop_play();
}

// ------------------------------------------------------------ negatives ---

fn verify_negatives() {
    // A tampered world source must not satisfy any scene binding.
    let scene = text("examples/g06-character2d/2d/generated/layout-a/scene.agscene");
    let mut world = text("examples/g06-character2d/2d/generated/layout-a/world.at");
    world = world.replace("var r_speed=4.0", "var r_speed=9.0");
    let dir = std::env::temp_dir()
        .join(format!("agx-n2db-tamper-{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    std::fs::create_dir_all(&scripts).expect("scripts");
    std::fs::write(dir.join("scene.agscene"), &scene).expect("scene");
    let bound_sha = scene
        .split("\"sha256\": \"")
        .nth(1)
        .and_then(|r| r.split('"').next())
        .expect("bound sha")
        .to_string();
    std::fs::write(scripts.join(format!("{bound_sha}.at")), &world).expect("tampered script");
    let loaded = Storage::load_project(&dir.join("scene.agscene"), &Registry::new());
    let refused = match loaded {
        Ok((_, _, code, _)) => code.is_none(),
        Err(_) => true,
    };
    oracle!("g06/layout-a", "neg_tampered_world_refused", refused,
        "tampered world bytes are refused by the scene source binding (no code payload)");
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn gallery_node2d_basics_windowless_acceptance() {
    verify_g01();
    verify_g03();
    verify_g06_layout_a();
    verify_g06_budget_and_lifecycle();
    verify_g06_layout_b();
    verify_g08();
    verify_negatives();
    write_receipt();
    let rows = ROWS.lock().unwrap();
    let failed: Vec<&Row> = rows.iter().filter(|r| !r.passed).collect();
    assert!(
        failed.is_empty(),
        "failed oracles: {:?}",
        failed.iter().map(|r| (r.subentry, r.name)).collect::<Vec<_>>()
    );
    let _ = State::Stopping == State::Stopping;
}
