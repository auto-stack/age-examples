//! PLAN-880 gallery acceptance adapter (GY-B): windowless public-API oracles
//! over the ACTUAL G07/G08 example files. This crate is materialized by
//! tools/verify_gyb.py into a standalone workspace whose only dependency is
//! the fixed plan-880 consumer package (engine root passed explicitly); the
//! engine source is never modified.
//!
//! Oracles bind every consumed source by hash (receipt "sources"), so any
//! later source change invalidates the recorded acceptance (strict schema).
//! Runs single-threaded: cargo test --locked --offline -- --test-threads=1
use autographics_auto_driver::authoring::{
    behavior::{Api, SourceSnapshot},
    document::{Document, Kind},
    host::Host,
    play::Action,
};
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const STEPS: usize = 60;

fn env_root(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name} required")))
}

fn ex(rel: &str) -> PathBuf {
    env_root("GYB_EXAMPLES_ROOT").join("examples").join(rel)
}

fn read(rel: &str) -> Vec<u8> {
    std::fs::read(ex(rel)).unwrap_or_else(|e| panic!("read {rel}: {e}"))
}

fn sha_hex(bytes: &[u8]) -> String {
    use std::fmt::Write;
    let digest = sha2(bytes);
    let mut out = String::new();
    for b in digest {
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

// ---------------------------------------------------------------- harness --

static ORACLES: Mutex<Vec<serde_json::Value>> = Mutex::new(Vec::new());

fn record(subentry: &str, name: &str, passed: bool, detail: String) {
    ORACLES.lock().unwrap().push(serde_json::json!({
        "subentry": subentry, "name": name, "passed": passed, "detail": detail,
    }));
}

macro_rules! oracle {
    ($sub:expr, $name:expr, $cond:expr, $($arg:tt)*) => {{
        let passed: bool = $cond;
        let detail: String = format!($($arg)*);
        record($sub, $name, passed, detail.clone());
        if !passed {
            return Err(format!("{}/{}: {}", $sub, $name, detail));
        }
    }};
}

fn load_doc(rel: &str) -> Document {
    let (doc, _meta) = autographics_auto_driver::authoring::storage::Storage::load(&ex(rel))
        .unwrap_or_else(|e| panic!("load {rel}: {e:?}"));
    doc
}

fn start(doc: Document, src_rel: &str, api: Api) -> Host {
    let snapshot =
        SourceSnapshot::from_bytes_for(Path::new(src_rel), read(src_rel), api).expect("admission");
    let mut h = Host::with_project(doc, Default::default(), None).expect("host");
    h.start_user_snapshot(snapshot).expect("start run");
    h
}

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    while h.play.as_ref().unwrap().pending() {
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None).expect("frame");
    }
}

fn step(h: &mut Host, held: i32) {
    h.play.as_mut().unwrap().resume().expect("resume");
    for (action, bit) in [(0usize, 1), (1, 2), (2, 4), (3, 8)] {
        if held & bit != 0 {
            h.play.as_mut().unwrap().char_held_restore(action);
        }
    }
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(h);
}

fn actor(h: &Host) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame").clone();
    f.objects.iter().find(|o| o.id == 1).expect("actor").translation
}

fn snap_png(h: &mut Host, id: agp::core::composition::SurfaceId, name: &str) -> (u32, u32, usize) {
    let (_, png, w, ht) = h.rt.capture(id, name).unwrap_or_else(|| panic!("capture {name}"));
    let dir = env_root("GYB_ARTIFACTS");
    std::fs::create_dir_all(&dir).expect("artifacts dir");
    std::fs::write(dir.join(format!("{name}.png")), &png).expect("write png");
    (w, ht, png.len())
}

// ------------------------------------------------------------ G07 (V-02) --

fn run_forward(src_rel: &str, scene_rel: &str, steps: usize) -> ([f32; 3], Host) {
    let doc = load_doc(scene_rel);
    let mut h = start(doc, src_rel, Api::Character3V1);
    h.pause_play("");
    settle(&mut h);
    for _ in 0..steps {
        step(&mut h, 0b0100); // forward (action 2)
    }
    (actor(&h), h)
}

fn verify_g07() -> Result<(), String> {
    let sub_a = "g07/layout-a";
    let sub_b = "g07/layout-b";
    let scene_a = "g07-character3d/layout-a/scene.agscene";
    let scene_b = "g07-character3d/layout-b/scene.agscene";

    // import: the actual layouts load through the production loader with the
    // frozen three/four-object geometry (platform vs pit).
    let doc_a = load_doc(scene_a);
    oracle!(sub_a, "import_layout_a", doc_a.objects.len() == 3
        && doc_a.objects.iter().all(|o| o.kind == Kind::Cylinder),
        "layout-a objects={} kinds={:?}", doc_a.objects.len(),
        doc_a.objects.iter().map(|o| o.kind).collect::<Vec<_>>());
    let doc_b = load_doc(scene_b);
    oracle!(sub_b, "import_layout_b", doc_b.objects.len() == 4,
        "layout-b objects={} (pit layout has one extra solid)", doc_b.objects.len());

    // layout-a forward run: real displacement on -z, supported at y=0.5.
    let (p60, mut h) = run_forward("g07-character3d/layout-a/main.at", scene_a, STEPS);
    oracle!(sub_a, "forward_moves_on_z", p60[2].abs() > 3.5, "z60={}", p60[2]);
    oracle!(sub_a, "supported_on_ground", (p60[1] - 0.5).abs() < 1e-3, "y60={}", p60[1]);
    let slow60 = p60[2];
    let three = h.three;
    let (w, ht, png_len) = snap_png(&mut h, three, "g07-layout-a-f60");
    oracle!(sub_a, "windowless_png", w == 800 && ht == 400 && png_len > 10_000,
        "png={w}x{ht} bytes={png_len}");
    drop(h);

    // frozen-input control: with no input the character must not move at all.
    let doc = load_doc(scene_a);
    let mut h = start(doc, "g07-character3d/layout-a/main.at", Api::Character3V1);
    h.pause_play("");
    settle(&mut h);
    let p0 = actor(&h);
    for _ in 0..STEPS {
        step(&mut h, 0);
    }
    let pn = actor(&h);
    oracle!(sub_a, "frozen_input_still", p0 == pn, "start={p0:?} after={pn:?}");
    drop(h);

    // speed 4 -> 5 on the same layout: the edited source really runs faster.
    let (pf60, _) = run_forward("g07-character3d/layout-a/main-fast.at", scene_a, STEPS);
    oracle!(sub_a, "speed4_to_5_sensitive", pf60[2].abs() > slow60.abs() * 1.2,
        "slow_z={slow60} fast_z={}", pf60[2]);

    // diagonal normalization: one diagonal tick covers the same ground as one
    // axis tick (0.7071 factor on each component, unit total speed).
    let doc = load_doc(scene_a);
    let mut h = start(doc, "g07-character3d/layout-a/main.at", Api::Character3V1);
    h.pause_play("");
    settle(&mut h);
    let p_start = actor(&h);
    step(&mut h, 0b0100);
    let axis = actor(&h);
    let axis_len = (axis[2] - p_start[2]).abs();
    step(&mut h, 0);
    let diag0 = actor(&h);
    step(&mut h, 0b0110); // right + forward
    let diag = actor(&h);
    let diag_len = ((diag[0] - diag0[0]).powi(2) + (diag[2] - diag0[2]).powi(2)).sqrt();
    oracle!(sub_a, "diagonal_normalized",
        (diag_len - axis_len).abs() < 1e-3 && diag_len > 0.0,
        "axis_tick={axis_len} diag_tick={diag_len}");
    drop(h);

    // +x wall: pushing right into the wall stops at the finite contact
    // envelope (wall inner face x=5.9, character half-width 0.4, clearance
    // 0.002 -> x=5.498).
    let doc = load_doc(scene_a);
    let mut h = start(doc, "g07-character3d/layout-a/main.at", Api::Character3V1);
    h.pause_play("");
    settle(&mut h);
    for _ in 0..200 {
        step(&mut h, 0b0010); // right (action 1)
    }
    let pw = actor(&h);
    oracle!(sub_a, "x_wall_stops", (pw[0] - 5.498).abs() < 0.02,
        "x_after_push={} want the 5.498 contact envelope", pw[0]);
    drop(h);

    // jump is edge-triggered: one press rises and lands once, holding does
    // not re-trigger (ag_action_pressed semantics on the same held key).
    let doc = load_doc(scene_a);
    let mut h = start(doc, "g07-character3d/layout-a/main.at", Api::Character3V1);
    h.pause_play("");
    settle(&mut h);
    let mut apex = 0.0f32;
    // A press edge only registers on a Running dispatch (paused char_key
    // tracks the held state but drops the edge), so resume BEFORE the press.
    // One neutral tick first: `grounded` starts 0 and the source only jumps
    // when the previous tick's move reported support.
    step(&mut h, 0);
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().char_key(4, true, false); // jump key down edge
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    for _ in 0..60 {
        step(&mut h, 0);
        apex = apex.max(actor(&h)[1]);
    }
    let landed = actor(&h);
    // flight ~48 ticks (jump 8, gravity 20): apex well above start, landed
    // exactly once, and holding the key must not re-trigger a second jump.
    oracle!(sub_a, "jump_edge_once",
        apex > 1.5 && (landed[1] - 0.5).abs() < 0.01,
        "apex_y={apex} landed_y={} (key held throughout: no second jump)", landed[1]);
    drop(h);

    // layout-b: the SAME source on the pitted geometry falls into the pit.
    let (pb60, _) = run_forward("g07-character3d/layout-b/main.at", scene_b, STEPS);
    oracle!(sub_b, "pit_fall_divergence", pb60[1] < -3.0,
        "y60={} (layout-a kept y=0.5 with the same source)", pb60[1]);
    Ok(())
}

// ------------------------------------------------------------ G08 (V-03) --

fn scene_vp(h: &Host) -> glam::Mat4 {
    use agp::host::surface_runtime::SurfaceContent;
    match h.rt.content(h.three) {
        Some(SurfaceContent::Scene3d(c)) => c.view_proj,
        _ => panic!("3D scene content"),
    }
}

fn two_commands(h: &Host) -> Vec<agp::renderer::pipeline::DrawCmd> {
    use agp::host::surface_runtime::SurfaceContent;
    match h.rt.content(h.two) {
        Some(SurfaceContent::Game2d(g)) => g.commands.clone(),
        _ => panic!("2D game content"),
    }
}

/// Independent view-projection oracle (glam + agp types, host path aside).
fn expected_vp(
    yaw: f32,
    pitch: f32,
    dist: f32,
    pos: glam::Vec3,
    ortho: Option<f32>,
) -> glam::Mat4 {
    use glam::Vec3;
    use agp::render3d::{Camera3d, Projection};
    let (sy, cy) = yaw.to_radians().sin_cos();
    let (sp, cp) = pitch.to_radians().sin_cos();
    let projection = match ortho {
        Some(size) => Projection::Orthographic {
            size,
            aspect: 2.0,
            near: 0.05,
            far: 256.0,
        },
        None => Projection::Perspective {
            fov_y_deg: 60.0,
            aspect: 2.0,
            near: 0.05,
            far: 256.0,
        },
    };
    Camera3d {
        eye: pos + Vec3::new(sy * cp, sp, cy * cp) * dist,
        target: pos,
        up: Vec3::Y,
        projection,
    }
    .view_proj()
}

fn verify_g08() -> Result<(), String> {
    let sub2 = "g08/2d";
    let sub3 = "g08/3d";
    let scene2 = "g08-runtime-cameras/2d/scene.agscene";
    let scene3 = "g08-runtime-cameras/3d/scene.agscene";

    // ---- 2D: follow/clamp/letterbox through the real host body ----
    let doc = load_doc(scene2);
    let mut h = start(doc, "g08-runtime-cameras/2d/main.at", Api::Camera2V1);
    h.pause_play("");
    settle(&mut h);
    let cam0 = h.play.as_ref().unwrap().camera_frame().expect("tick0 camera").clone();
    let center0 = cam0.follow_center_2d(glam::Vec2::new(2.0, 1.0)).expect("center");
    oracle!(sub2, "tick0_clamp", (center0.x - 6.0).abs() < 1e-4 && (center0.y - 1.0).abs() < 1e-4,
        "center={center0:?} want (6,1)");
    let mut copublish_ok = true;
    for _ in 0..20 {
        step(&mut h, 0b0010); // right
        let play = h.play.as_ref().unwrap();
        let tick = play.tick();
        copublish_ok &= play.camera_frame().map(|c| c.tick == tick).unwrap_or(false);
    }
    let f = h.play.as_ref().unwrap().last.as_ref().unwrap().clone();
    let a20 = f.objects.iter().find(|o| o.id == 1).unwrap().translation;
    let cam = f.camera.clone().expect("camera rides tick 20");
    let c20 = cam.follow_center_2d(glam::Vec2::new(a20[0], a20[1])).unwrap();
    oracle!(sub2, "follow_within_clamp", (c20.x - a20[0].clamp(6.0, 24.0)).abs() < 1e-4,
        "actor_x={} center_x={}", a20[0], c20.x);
    oracle!(sub2, "co_published_same_tick", copublish_ok,
        "camera tick must equal the accepted actor tick along the walk");
    use agp::host::surface_runtime::SurfaceContent;
    let clear = match h.rt.content(h.two) {
        Some(SurfaceContent::Game2d(g)) => g.clear,
        _ => panic!("2D game content"),
    };
    let cmds = two_commands(&h);
    let bars: Vec<_> = cmds
        .iter()
        .filter(|c| c.color == clear && c.size[0] > 100.0 && c.size[1] > 300.0)
        .collect();
    oracle!(sub2, "letterbox_bars", bars.len() == 2
        && bars.iter().all(|b| (b.size[0] - 115.0).abs() < 1e-2 && (b.size[1] - 380.0).abs() < 1e-2),
        "bars={} sizes={:?}", bars.len(), bars.iter().map(|b| b.size).collect::<Vec<_>>());
    let two_id = h.two;
    let (w, ht, len) = snap_png(&mut h, two_id, "g08-2d-f20");
    oracle!(sub2, "windowless_png", w == 800 && ht == 380 && len > 3_000,
        "png={w}x{ht} bytes={len}");
    // paused dispatch moves nothing (step() leaves the play paused)
    let before = actor(&h);
    let _ = h.play.as_mut().unwrap().dispatch(Action::default());
    let after = actor(&h);
    oracle!(sub2, "paused_no_motion", before == after, "before={before:?} after={after:?}");
    drop(h);

    // ---- 2D alt configuration: a different source projects differently ----
    let doc = load_doc(scene2);
    let mut h = start(doc, "g08-runtime-cameras/2d/main-alt.at", Api::Camera2V1);
    h.pause_play("");
    settle(&mut h);
    let cama = h.play.as_ref().unwrap().camera_frame().expect("alt camera").clone();
    let centera = cama.follow_center_2d(glam::Vec2::new(2.0, 1.0)).expect("center");
    oracle!(sub2, "alt_config_projection",
        cama.rect == [4.0, -2.0, 26.0, 10.0] && cama.view == [8.0, 6.0]
            && (centera.x - 8.0).abs() < 1e-4,
        "rect={:?} view={:?} center={centera:?} (x clamps to 8 in [8,22])", cama.rect, cama.view);
    let cleara = match h.rt.content(h.two) {
        Some(SurfaceContent::Game2d(g)) => g.clear,
        _ => panic!("2D game content"),
    };
    let cmds_a = two_commands(&h);
    let bars_a: Vec<_> = cmds_a
        .iter()
        .filter(|c| c.color == cleara && c.size[0] > 100.0 && c.size[1] > 300.0)
        .collect();
    oracle!(sub2, "alt_letterbox_differs", bars_a.len() == 2
        && bars_a.iter().all(|b| (b.size[0] - 146.6667).abs() < 0.5),
        "alt bars={:?}", bars_a.iter().map(|b| b.size).collect::<Vec<_>>());
    drop(h);

    // ---- 3D: orbit camera, view-projection identity, camera-relative walk ----
    let doc = load_doc(scene3);
    let mut h = start(doc, "g08-runtime-cameras/3d/main.at", Api::Camera3V1);
    h.pause_play("");
    settle(&mut h);
    let cam3 = h.play.as_ref().unwrap().camera_frame().expect("tick0 camera3d").clone();
    oracle!(sub3, "orbit_config_from_source",
        cam3.yaw == 0.0 && (cam3.pitch - 45.0).abs() < 1e-4
            && (cam3.distance - 8.0).abs() < 1e-4 && cam3.projection == 0,
        "yaw={} pitch={} dist={} proj={}", cam3.yaw, cam3.pitch, cam3.distance, cam3.projection);
    let pos0 = glam::Vec3::from(actor(&h));
    oracle!(sub3, "vp_identity_tick0",
        scene_vp(&h) == expected_vp(0.0, 45.0, 8.0, pos0, None),
        "scene view_proj must equal the independent glam oracle at tick 0");
    let mut prev = pos0;
    let mut vp_walk_ok = true;
    let mut first_issue = String::new();
    for i in 0..10 {
        step(&mut h, 0b0100);
        let pos = glam::Vec3::from(actor(&h));
        // The delivered sample's basis convention moves its forward key +z at
        // yaw 0 (toward the yaw0 eye); the engine invariant under test is real
        // motion plus the co-published VP identity, not a screen direction.
        if (pos.z - prev.z).abs() <= 1e-4 && first_issue.is_empty() {
            first_issue = format!("tick {i}: no motion prev={prev:?} pos={pos:?}");
        }
        let vp = scene_vp(&h);
        let want = expected_vp(0.0, 45.0, 8.0, pos, None);
        if vp != want && first_issue.is_empty() {
            first_issue = format!("tick {i}: vp mismatch pos={pos:?}");
        }
        if (pos - prev).length() > 1e-4
            && vp == expected_vp(0.0, 45.0, 8.0, prev, None)
            && first_issue.is_empty()
        {
            first_issue = format!("tick {i}: published VP still at the previous actor position");
        }
        vp_walk_ok &= first_issue.is_empty();
        prev = pos;
    }
    oracle!(sub3, "forward_and_copublished_vp", vp_walk_ok,
        "real motion + co-published VP identity along the walk; {first_issue}");
    let three_id = h.three;
    let (_, _, png_a) = snap_png(&mut h, three_id, "g08-3d-yaw0");
    // orbit 90 degrees via the host feed: the world direction rotates 90.
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_drag(90.0, 0.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let pos90 = glam::Vec3::from(actor(&h));
    oracle!(sub3, "yaw90_viewport",
        scene_vp(&h) == expected_vp(90.0, 45.0, 8.0, pos90, None),
        "VP after a 90-degree host orbit matches the oracle");
    let before = pos90;
    step(&mut h, 0b0100);
    let after = glam::Vec3::from(actor(&h));
    // The same key's world direction rotates 90 degrees with the orbit eye
    // (+z at yaw0 -> +x at yaw90).
    oracle!(sub3, "world_motion_rotates_with_orbit",
        after[0] - before[0] > 0.05 && (after[2] - before[2]).abs() < 1e-3,
        "forward after yaw90 must move along +x: dx={} dz={}",
        after[0] - before[0], after[2] - before[2]);
    let (_, _, png_b) = snap_png(&mut h, three_id, "g08-3d-yaw90");
    oracle!(sub3, "orbit_changes_pixels", png_a != png_b,
        "rendered content must differ across the orbit (bytes {} vs {})", png_a, png_b);
    // zoom domain: paused zoom is dropped; running zoom clamps to [4,12].
    h.play.as_mut().unwrap().cam_zoom(-8.0);
    step(&mut h, 0);
    let camz = h.play.as_ref().unwrap().camera_frame().unwrap().clone();
    oracle!(sub3, "paused_zoom_dropped", (camz.distance - 8.0).abs() < 1e-4,
        "paused zoom must not accumulate: dist={}", camz.distance);
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_zoom(-8.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let camz = h.play.as_ref().unwrap().camera_frame().unwrap().clone();
    let want = (8.0 * 1.1f32.powf(8.0)).clamp(4.0, 12.0);
    oracle!(sub3, "zoom_clamps_at_ceiling", (camz.distance - want).abs() < 1e-4,
        "dist={} want clamp {}", camz.distance, want);
    // Stop restores the opened document unchanged; a fresh run starts at the
    // original position.
    let doc_before = serde_json::to_string(&h.editor.document).expect("document json");
    h.play.as_mut().unwrap().stop();
    let doc_after = serde_json::to_string(&h.editor.document).expect("document json after stop");
    oracle!(sub3, "stop_restores_document",
        doc_before == doc_after,
        "the opened scene must be identical across a Stop ({} vs {} bytes)",
        doc_before.len(), doc_after.len());
    drop(h);
    let doc = load_doc(scene3);
    let mut h = start(doc, "g08-runtime-cameras/3d/main.at", Api::Camera3V1);
    h.pause_play("");
    settle(&mut h);
    let fresh = actor(&h);
    oracle!(sub3, "restart_at_original_position",
        (fresh[0] - pos0.x).abs() < 1e-4 && (fresh[2] - pos0.z).abs() < 1e-4,
        "fresh run at {fresh:?} vs original {pos0:?}");
    drop(h);

    // ---- 3D alt configuration: orthographic projection from the source ----
    let doc = load_doc(scene3);
    let mut h = start(doc, "g08-runtime-cameras/3d/main-alt.at", Api::Camera3V1);
    h.pause_play("");
    settle(&mut h);
    let camalt = h.play.as_ref().unwrap().camera_frame().expect("alt camera3d").clone();
    oracle!(sub3, "alt_projection_config",
        (camalt.distance - 6.0).abs() < 1e-4 && (camalt.pitch - 30.0).abs() < 1e-4
            && camalt.ortho_size > 0.0,
        "dist={} pitch={} ortho={}", camalt.distance, camalt.pitch, camalt.ortho_size);
    let posalt = glam::Vec3::from(actor(&h));
    oracle!(sub3, "alt_vp_ortho",
        scene_vp(&h) == expected_vp(0.0, 30.0, 6.0, posalt, Some(16.0)),
        "alt config VP matches the independent orthographic oracle");
    drop(h);

    // ---- negative control: a world-axis source is distinguishable ----
    // Replacing the camera-basis reads with frozen world constants keeps the
    // world direction fixed across the orbit — exactly what the yaw90 oracle
    // above would flag, so the real source cannot silently be this one.
    let mut world_axis = String::from_utf8(read("g08-runtime-cameras/3d/main.at"))
        .expect("3d source utf8");
    for (pat, rep) in [
        ("let fx=ag_cam3_forward_x()", "let fx=0.0"),
        ("let fz=ag_cam3_forward_z()", "let fz= -1.0"),
        ("let rx=ag_cam3_right_x()", "let rx=1.0"),
        ("let rz=ag_cam3_right_z()", "let rz=0.0"),
    ] {
        world_axis = world_axis.replace(pat, rep);
    }
    let doc = load_doc(scene3);
    let snapshot = SourceSnapshot::from_bytes_for(
        Path::new("world-axis.at"),
        world_axis.into_bytes(),
        Api::Camera3V1,
    )
    .expect("admission");
    let mut h = Host::with_project(doc, Default::default(), None).expect("host");
    h.start_user_snapshot(snapshot).expect("start");
    h.pause_play("");
    settle(&mut h);
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_drag(90.0, 0.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let wb = glam::Vec3::from(actor(&h));
    step(&mut h, 0b0100);
    let wa = glam::Vec3::from(actor(&h));
    oracle!(sub3, "neg_world_axis_source_distinguished",
        wa[2] - wb[2] > 0.05 && (wa[0] - wb[0]).abs() < 1e-3,
        "world-axis source keeps moving +z across the orbit (dz={}, dx={}) — the real source rotates to +x and cannot be this",
        wa[2] - wb[2], wa[0] - wb[0]);
    drop(h);
    Ok(())
}

// ------------------------------------------------------------------ main --

fn bound_sources() -> serde_json::Value {
    // Stored keys are relative to the owning example directory (the same base
    // the strict acceptance validator resolves against); the bytes are read
    // from the full examples-root path.
    let mut subs = serde_json::Map::new();
    let mut bind = |subentry: &str, files: &[(&str, &str)]| {
        let mut m = serde_json::Map::new();
        for (store, actual) in files {
            m.insert(store.to_string(), serde_json::Value::String(sha_hex(&read(actual))));
        }
        subs.insert(subentry.to_string(), serde_json::Value::Object(m));
    };
    bind(
        "g07/layout-a",
        &[
            ("layout-a/scene.agscene", "g07-character3d/layout-a/scene.agscene"),
            ("layout-a/main.at", "g07-character3d/layout-a/main.at"),
            ("layout-a/main-fast.at", "g07-character3d/layout-a/main-fast.at"),
        ],
    );
    bind(
        "g07/layout-b",
        &[
            ("layout-b/scene.agscene", "g07-character3d/layout-b/scene.agscene"),
            ("layout-b/main.at", "g07-character3d/layout-b/main.at"),
            ("layout-b/main-fast.at", "g07-character3d/layout-b/main-fast.at"),
        ],
    );
    bind(
        "g08/2d",
        &[
            ("2d/scene.agscene", "g08-runtime-cameras/2d/scene.agscene"),
            ("2d/main.at", "g08-runtime-cameras/2d/main.at"),
            ("2d/main-alt.at", "g08-runtime-cameras/2d/main-alt.at"),
        ],
    );
    bind(
        "g08/3d",
        &[
            ("3d/scene.agscene", "g08-runtime-cameras/3d/scene.agscene"),
            ("3d/main.at", "g08-runtime-cameras/3d/main.at"),
            ("3d/main-alt.at", "g08-runtime-cameras/3d/main-alt.at"),
        ],
    );
    serde_json::Value::Object(subs)
}

#[test]
fn gallery_runtime_windowless_acceptance() {
    // Same guard as the 875 host tests: combined unit parse depth overflows
    // the default main stack on a cold build.
    std::thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(run_all)
        .expect("big-stack thread")
        .join()
        .expect("acceptance body panicked");
}

fn run_all() {
    let mut failures: Vec<String> = Vec::new();
    if let Err(e) = verify_g07() {
        failures.push(e);
    }
    if let Err(e) = verify_g08() {
        failures.push(e);
    }
    let receipt = serde_json::json!({
        "schema": "ag-examples.gyb-receipt/1",
        "runner_sha256": std::env::var("GYB_RUNNER_SHA").unwrap_or_default(),
        "oracles": ORACLES.lock().unwrap().clone(),
        "sources": bound_sources(),
    });
    let out = env_root("GYB_RECEIPT");
    std::fs::create_dir_all(out.parent().unwrap()).expect("receipt dir");
    std::fs::write(&out, serde_json::to_vec_pretty(&receipt).unwrap()).expect("write receipt");
    assert!(failures.is_empty(), "failed oracles:\n{}", failures.join("\n"));
}
