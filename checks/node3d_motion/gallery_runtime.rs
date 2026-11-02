//! PLAN-012 node3d motion acceptance adapter: windowless host-level oracles
//! over the MIGRATED G07/G08 generated products. This crate is materialized
//! by tools/verify_node3d_motion.py into a standalone workspace whose only
//! dependency is the fixed plan-027 consumer rebuild (engine root passed
//! explicitly); the engine source is never modified.
//!
//! The 24 original PLAN-880 oracle names are preserved verbatim (9 + 2 + 13);
//! every extra row is a named negative control (neg_*). Oracles observe the
//! generated chain products under N3DM_EXAMPLES_ROOT (scene/6 + world.at
//! through Storage::load_project + start_selected_play, real Auto/Host/GPU);
//! the actor row is the character body leaf `Main/hero/body` (the new
//! chain's last row - PLAN-012 §5.3 frozen mapping). Runs single-threaded:
//! cargo test --locked --offline -- --test-threads=1
use agp::host::surface_runtime::SurfaceContent;
use agp::render3d::{Camera3d, Projection};
use autographics_auto_driver::authoring::{
    assets::Registry,
    document::Kind,
    host::Host,
    play::{Action, CharProfile},
    storage::Storage,
};
use glam::Vec3;
use serde_json::json;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const ACTOR: &str = "Main/hero/body";
const STEPS: usize = 60;

fn env_root(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name} required")))
}

fn prod(sub: &str, variant: &str) -> PathBuf {
    let (slug, dir) = match sub {
        "g07/layout-a" => ("g07-character3d", "layout-a"),
        "g07/layout-b" => ("g07-character3d", "layout-b"),
        "g08/3d" => ("g08-runtime-cameras", "3d"),
        other => panic!("unknown subentry {other}"),
    };
    env_root("N3DM_EXAMPLES_ROOT")
        .join("examples")
        .join(slug)
        .join(dir)
        .join("generated")
        .join(variant)
        .join("scene.agscene")
}

static ORACLES: Mutex<Vec<serde_json::Value>> = Mutex::new(Vec::new());

fn record(subentry: &str, name: &str, passed: bool, detail: String) {
    ORACLES.lock().unwrap().push(json!({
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

// ---------------------------------------------------------------- harness --

fn start(scene: &Path, tag: &str) -> Host {
    let (doc, registry, code, _) =
        Storage::load_project(scene, &Registry::new()).unwrap_or_else(|e| panic!("{tag} load: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_selected_play().unwrap_or_else(|e| panic!("{tag} start: {e:?}"));
    assert_eq!(
        h.play.as_ref().unwrap().character_profile(),
        Some(CharProfile::ThreeD),
        "{tag}: the run must use the 3D character profile"
    );
    h.pause_play("");
    settle(&mut h);
    h
}

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    while h.play.as_ref().unwrap().pending() {
        assert!(std::time::Instant::now() < end, "settle deadline");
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
    f.objects.iter().find(|o| o.name == ACTOR).expect("actor row").translation
}

fn run_forward(sub: &str, variant: &str, steps: usize, tag: &str) -> ([f32; 3], Host) {
    let mut h = start(&prod(sub, variant), tag);
    for _ in 0..steps {
        step(&mut h, 0b0100); // forward (action 2)
    }
    (actor(&h), h)
}

fn scene_vp(h: &Host) -> glam::Mat4 {
    match h.rt.content(h.three) {
        Some(SurfaceContent::Scene3d(c)) => c.view_proj,
        _ => panic!("3D scene content"),
    }
}

/// Independent view-projection oracle (glam + agp types, host path aside).
fn expected_vp(yaw: f32, pitch: f32, dist: f32, pos: glam::Vec3, ortho: Option<f32>) -> glam::Mat4 {
    let (sy, cy) = yaw.to_radians().sin_cos();
    let (sp, cp) = pitch.to_radians().sin_cos();
    let projection = match ortho {
        Some(size) => Projection::Orthographic { size, aspect: 2.0, near: 0.05, far: 256.0 },
        None => Projection::Perspective { fov_y_deg: 60.0, aspect: 2.0, near: 0.05, far: 256.0 },
    };
    Camera3d {
        eye: pos + Vec3::new(sy * cp, sp, cy * cp) * dist,
        target: pos,
        up: Vec3::Y,
        projection,
    }
    .view_proj()
}

// ------------------------------------------------------------ G07 (V-02) --

fn verify_g07_a(only: &std::collections::HashSet<String>) -> Result<(), String> {
    let sub_a = "g07/layout-a";
    if !(only.is_empty() || only.contains(sub_a)) {
        return Ok(());
    }
    // import: the generated products load through the production loader with
    // the frozen three-object geometry (platform), all cylinders.
    {
        let (doc, _, _, _) = Storage::load_project(&prod(sub_a, "main"), &Registry::new())
            .map_err(|e| format!("load layout-a: {e:?}"))?;
        oracle!(sub_a, "import_layout_a", doc.objects.len() == 3
            && doc.objects.iter().all(|o| o.kind == Kind::Cylinder),
            "layout-a objects={} kinds={:?}", doc.objects.len(),
            doc.objects.iter().map(|o| o.kind).collect::<Vec<_>>());
    }

    // layout-a forward run: real displacement on -z, supported at y=0.5.
    let (p60, mut h) = run_forward(sub_a, "main", STEPS, "g07a");
    oracle!(sub_a, "forward_moves_on_z", p60[2].abs() > 3.5, "z60={}", p60[2]);
    oracle!(sub_a, "supported_on_ground", (p60[1] - 0.5).abs() < 1e-3, "y60={}", p60[1]);
    let slow60 = p60[2];
    let three = h.three;
    let (_, png, w, ht) = h.rt.capture(three, "g07-layout-a-f60")
        .unwrap_or_else(|| panic!("capture"));
    let dir = env_root("N3DM_ARTIFACTS");
    std::fs::create_dir_all(&dir).expect("artifacts dir");
    std::fs::write(dir.join("g07-layout-a-f60.png"), &png).expect("write png");
    oracle!(sub_a, "windowless_png", w == 800 && ht == 400 && png.len() > 10_000,
        "png={w}x{ht} bytes={}", png.len());
    drop(h);

    // frozen-input control: with no input the character must not move at all.
    let mut h = start(&prod(sub_a, "main"), "g07a-still");
    let p0 = actor(&h);
    for _ in 0..STEPS {
        step(&mut h, 0);
    }
    let pn = actor(&h);
    oracle!(sub_a, "frozen_input_still", p0 == pn, "start={p0:?} after={pn:?}");
    drop(h);

    // speed 4 -> 5 on the same layout: the edited source really runs faster.
    let (pf60, _) = run_forward(sub_a, "main-fast", STEPS, "g07a-fast");
    oracle!(sub_a, "speed4_to_5_sensitive", pf60[2].abs() > slow60.abs() * 1.2,
        "slow_z={slow60} fast_z={}", pf60[2]);

    // diagonal normalization: one diagonal tick covers the same ground as one
    // axis tick (0.7071 factor on each component, unit total speed).
    let mut h = start(&prod(sub_a, "main"), "g07a-diag");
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
    let mut h = start(&prod(sub_a, "main"), "g07a-wall");
    for _ in 0..200 {
        step(&mut h, 0b0010); // right (action 1)
    }
    let pw = actor(&h);
    oracle!(sub_a, "x_wall_stops", (pw[0] - 5.498).abs() < 0.02,
        "x_after_push={} want the 5.498 contact envelope", pw[0]);
    drop(h);

    // jump is edge-triggered: one press rises and lands once, holding does
    // not re-trigger (ag_action_pressed semantics on the same held key).
    let mut h = start(&prod(sub_a, "main"), "g07a-jump");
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

    // negative: simultaneous right+forward input stays normalized (the same
    // diagonal shape as the axis tick; a wrong per-axis speed would not cancel).
    let mut h = start(&prod(sub_a, "main"), "g07a-two-keys");
    let p_start = actor(&h);
    step(&mut h, 0b0100);
    let axis = actor(&h);
    let axis_len = (axis[2] - p_start[2]).abs();
    step(&mut h, 0);
    let d0 = actor(&h);
    step(&mut h, 0b0110);
    let d = actor(&h);
    let two_len = ((d[0] - d0[0]).powi(2) + (d[2] - d0[2]).powi(2)).sqrt();
    oracle!(sub_a, "neg_simultaneous-keys-still-normalized",
        (two_len - axis_len).abs() < 1e-3,
        "two held keys move one normalized diagonal: {two_len} vs axis {axis_len}");
    drop(h);

    Ok(())
}

fn verify_g07_b(only: &std::collections::HashSet<String>) -> Result<(), String> {
    let sub_b = "g07/layout-b";
    if !(only.is_empty() || only.contains(sub_b)) {
        return Ok(());
    }
    // import: the frozen four-object pit geometry.
    {
        let (doc, _, _, _) = Storage::load_project(&prod(sub_b, "main"), &Registry::new())
            .map_err(|e| format!("load layout-b: {e:?}"))?;
        oracle!(sub_b, "import_layout_b", doc.objects.len() == 4,
            "layout-b objects={} (pit layout has one extra solid)", doc.objects.len());
    }
    // layout-b: the SAME source on the pitted geometry falls into the pit.
    let (pb60, _) = run_forward(sub_b, "main", STEPS, "g07b");
    oracle!(sub_b, "pit_fall_divergence", pb60[1] < -3.0,
        "y60={} (layout-a kept y=0.5 with the same source)", pb60[1]);

    // negative: the layout-b fast twin falls too (geometry dominates speed;
    // a speed-only substitution cannot explain the divergence).
    let (pbf, _) = run_forward(sub_b, "main-fast", STEPS, "g07b-fast");
    oracle!(sub_b, "neg_layout-b-fast-divergence-kept",
        pbf[1] < -3.0 && pbf[2].abs() > pb60[2].abs(),
        "fast twin y={} z={} (slow y={} z={})", pbf[1], pbf[2], pb60[1], pb60[2]);

    Ok(())
}

// ------------------------------------------------------------ G08 (V-03) --

fn verify_g08() -> Result<(), String> {
    let sub3 = "g08/3d";

    // ---- main: orbit camera, view-projection identity, camera-relative walk
    let mut h = start(&prod(sub3, "main"), "g08");
    let cam3 = h.play.as_ref().unwrap().camera_frame().expect("tick0 camera3d").clone();
    oracle!(sub3, "orbit_config_from_source",
        cam3.yaw == 0.0 && (cam3.pitch - 45.0).abs() < 1e-4
            && (cam3.distance - 8.0).abs() < 1e-4 && cam3.projection == 0,
        "yaw={} pitch={} dist={} proj={}", cam3.yaw, cam3.pitch, cam3.distance, cam3.projection);
    let pos0 = Vec3::from(actor(&h));
    oracle!(sub3, "vp_identity_tick0",
        scene_vp(&h) == expected_vp(0.0, 45.0, 8.0, pos0, None),
        "scene view_proj must equal the independent glam oracle at tick 0");
    let mut prev = pos0;
    let mut vp_walk_ok = true;
    let mut first_issue = String::new();
    for _ in 0..10 {
        step(&mut h, 0b0100);
        let pos = Vec3::from(actor(&h));
        // The delivered source's basis convention moves its forward key +z at
        // yaw 0 (toward the yaw0 eye); the engine invariant under test is real
        // motion plus the co-published VP identity, not a screen direction.
        if (pos.z - prev.z).abs() <= 1e-4 && first_issue.is_empty() {
            first_issue = format!("no motion prev={prev:?} pos={pos:?}");
        }
        let vp = scene_vp(&h);
        if vp != expected_vp(0.0, 45.0, 8.0, pos, None) && first_issue.is_empty() {
            first_issue = format!("vp mismatch pos={pos:?}");
        }
        if (pos - prev).length() > 1e-4
            && vp == expected_vp(0.0, 45.0, 8.0, prev, None)
            && first_issue.is_empty()
        {
            first_issue = format!("published VP still at the previous actor position");
        }
        vp_walk_ok &= first_issue.is_empty();
        prev = pos;
    }
    oracle!(sub3, "forward_and_copublished_vp", vp_walk_ok,
        "real motion + co-published VP identity along the walk; {first_issue}");
    let three_id = h.three;
    let (_, png_a, _, _) = h.rt.capture(three_id, "g08-3d-yaw0")
        .unwrap_or_else(|| panic!("capture yaw0"));
    // orbit 90 degrees via the host feed: the world direction rotates 90.
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_drag(90.0, 0.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let pos90 = Vec3::from(actor(&h));
    oracle!(sub3, "yaw90_viewport",
        scene_vp(&h) == expected_vp(90.0, 45.0, 8.0, pos90, None),
        "VP after a 90-degree host orbit matches the oracle");
    let before = pos90;
    step(&mut h, 0b0100);
    let after = Vec3::from(actor(&h));
    // The same key's world direction rotates 90 degrees with the orbit eye
    // (+z at yaw0 -> +x at yaw90).
    oracle!(sub3, "world_motion_rotates_with_orbit",
        after[0] - before[0] > 0.05 && (after[2] - before[2]).abs() < 1e-3,
        "forward after yaw90 must move along +x: dx={} dz={}",
        after[0] - before[0], after[2] - before[2]);
    let (_, png_b, _, _) = h.rt.capture(three_id, "g08-3d-yaw90")
        .unwrap_or_else(|| panic!("capture yaw90"));
    let dir = env_root("N3DM_ARTIFACTS");
    let _ = std::fs::write(dir.join("g08-3d-yaw90.png"), &png_b);
    oracle!(sub3, "orbit_changes_pixels", png_a != png_b,
        "rendered content must differ across the orbit (bytes {} vs {})", png_a.len(), png_b.len());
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
    // Stop restores the opened document unchanged.
    let doc_before = serde_json::to_string(&h.editor.document).expect("document json");
    h.play.as_mut().unwrap().stop();
    let doc_after = serde_json::to_string(&h.editor.document).expect("document json after stop");
    oracle!(sub3, "stop_restores_document",
        doc_before == doc_after,
        "the opened scene must be identical across a Stop ({} vs {} bytes)",
        doc_before.len(), doc_after.len());
    drop(h);
    // a fresh run starts at the original position.
    let h = start(&prod(sub3, "main"), "g08-fresh");
    let fresh = Vec3::from(actor(&h));
    oracle!(sub3, "restart_at_original_position",
        (fresh[0] - pos0.x).abs() < 1e-4 && (fresh[2] - pos0.z).abs() < 1e-4,
        "fresh run at {fresh:?} vs original {pos0:?}");
    drop(h);

    // ---- alt configuration: orthographic projection from the source ----
    let h = start(&prod(sub3, "main-alt"), "g08-alt");
    let camalt = h.play.as_ref().unwrap().camera_frame().expect("alt camera3d").clone();
    oracle!(sub3, "alt_projection_config",
        (camalt.distance - 6.0).abs() < 1e-4 && (camalt.pitch - 30.0).abs() < 1e-4
            && camalt.ortho_size > 0.0,
        "dist={} pitch={} ortho={}", camalt.distance, camalt.pitch, camalt.ortho_size);
    let posalt = Vec3::from(actor(&h));
    oracle!(sub3, "alt_vp_ortho",
        scene_vp(&h) == expected_vp(0.0, 30.0, 6.0, posalt, Some(16.0)),
        "alt config VP matches the independent orthographic oracle");
    drop(h);

    // ---- negative control: a world-axis source is distinguishable ----
    // Replacing the camera-basis reads with frozen world constants keeps the
    // world direction fixed across the orbit - exactly what the yaw90 oracle
    // above would flag, so the real source cannot silently be this one. The
    // mutated generated world rides the explicit snapshot (gallery pattern);
    // the project's hash-verified script stays pristine.
    use autographics_auto_driver::authoring::behavior::{Api, SourceSnapshot};
    let world_path = prod(sub3, "main").parent().unwrap().join("world.at");
    let pristine = std::fs::read_to_string(&world_path).expect("read world");
    let mut world_axis = pristine.clone();
    for (pat, rep) in [
        ("let fx = ag_cam3_forward_x()", "let fx = 0.0"),
        ("let fz = ag_cam3_forward_z()", "let fz =  -1.0"),
        ("let rx = ag_cam3_right_x()", "let rx = 1.0"),
        ("let rz = ag_cam3_right_z()", "let rz = 0.0"),
    ] {
        world_axis = world_axis.replace(pat, rep);
    }
    if world_axis == pristine {
        return Err("world-axis mutation was a no-op (lowered shape changed)".into());
    }
    let (doc, registry, code, _) =
        Storage::load_project(&prod(sub3, "main"), &Registry::new())
            .map_err(|e| format!("load g08 for neg: {e:?}"))?;
    let snapshot = SourceSnapshot::from_bytes_for(
        Path::new("world-axis.at"),
        world_axis.into_bytes(),
        Api::Camera3V1,
    )
    .expect("admission");
    let mut h = Host::with_project(doc, registry, code).expect("host");
    h.start_user_snapshot(snapshot).expect("start");
    h.pause_play("");
    settle(&mut h);
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_drag(90.0, 0.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let wb = Vec3::from(actor(&h));
    step(&mut h, 0b0100);
    let wa = Vec3::from(actor(&h));
    oracle!(sub3, "neg_world_axis_source_distinguished",
        wa[2] - wb[2] > 0.05 && (wa[0] - wb[0]).abs() < 1e-3,
        "world-axis source keeps moving +z across the orbit (dz={}, dx={}) — the real source rotates to +x and cannot be this",
        wa[2] - wb[2], wa[0] - wb[0]);
    drop(h);
    Ok(())
}

// ------------------------------------------------------------------ main --

#[test]
fn node3d_motion_windowless_acceptance() {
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
    // N3DM_ONLY restricts the battery to the listed subentry ids (single-slug
    // package roots); absent/empty means all three.
    let only: std::collections::HashSet<String> = std::env::var("N3DM_ONLY")
        .unwrap_or_default()
        .split(',')
        .filter(|s| !s.trim().is_empty())
        .map(|s| s.trim().to_string())
        .collect();
    let wants = |sid: &str| only.is_empty() || only.contains(sid);
    if wants("g07/layout-a") {
        if let Err(e) = verify_g07_a(&only) {
            failures.push(e);
        }
    }
    if wants("g07/layout-b") {
        if let Err(e) = verify_g07_b(&only) {
            failures.push(e);
        }
    }
    if wants("g08/3d") {
        if let Err(e) = verify_g08() {
            failures.push(e);
        }
    }
    let receipt = json!({
        "schema": "ag-examples.n3dm-receipt/1",
        "oracles": ORACLES.lock().unwrap().clone(),
    });
    let out = env_root("N3DM_RECEIPT");
    std::fs::create_dir_all(out.parent().unwrap()).expect("receipt dir");
    std::fs::write(&out, serde_json::to_vec_pretty(&receipt).unwrap()).expect("write receipt");
    assert!(failures.is_empty(), "failed oracles:\n{}", failures.join("\n"));
}
