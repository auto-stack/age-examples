//! Gallery-specific public Storage -> real Auto input -> Host -> GPU checks.
mod pixels;
use autographics_auto_driver::authoring::{
    assets::Registry,
    behavior::{Api, SourceSnapshot},
    host::Host,
    play::{Action, Frame},
    storage::{Fault, Saved, Storage},
};
use serde_json::{json, Value};
use std::{
    fs,
    path::{Path, PathBuf},
    time::{Duration, Instant},
};

fn project() -> PathBuf {
    PathBuf::from(std::env::var("G10B_EXAMPLES_ROOT").unwrap())
        .join("examples/g10-textured-models/animation")
}
fn out() -> PathBuf {
    let p = PathBuf::from(std::env::var("G10B_ARTIFACTS").unwrap());
    fs::create_dir_all(&p).unwrap();
    p
}
fn load(p: &Path) -> Host {
    let (d, a, c, _) = Storage::load_project(p, &Registry::new()).unwrap();
    assert!(c.is_some());
    Host::with_project(d, a, c).unwrap()
}
fn pump(h: &mut Host, success: bool) {
    let end = Instant::now() + Duration::from_secs(40);
    while h.play.as_ref().is_some_and(|p| p.pending()) {
        assert!(Instant::now() < end);
        h.frame(None).unwrap();
    }
    if success {
        assert!(
            h.play.as_ref().unwrap().error.is_none(),
            "{:?}",
            h.play.as_ref().unwrap().error
        );
    }
}
fn start(h: &mut Host, source: Option<&str>) {
    if let Some(s) = source {
        h.start_user_snapshot(
            SourceSnapshot::from_bytes_for(
                Path::new("gallery-control.at"),
                s.as_bytes().to_vec(),
                Api::NodeAnimation3V1,
            )
            .unwrap(),
        )
        .unwrap();
    } else {
        h.start_selected_play().unwrap();
    }
    h.pause_play("");
    pump(h, true);
}
fn input(h: &mut Host, bits: u8, drag: f32, success: bool) {
    let p = h.play.as_mut().unwrap();
    p.resume().unwrap();
    for k in 0..6 {
        p.char_key(k, bits & (1 << k) != 0, false);
    }
    p.cam_drag(drag, 0.);
    p.dispatch(Action::default()).unwrap();
    h.pause_play("");
    pump(h, success);
}
fn last(h: &Host) -> &Frame {
    h.play.as_ref().unwrap().last.as_ref().unwrap()
}
fn capture(h: &mut Host, label: &str) -> String {
    h.frame(None).unwrap();
    let (hash, png, _, _) = h.rt.capture(h.three, label).unwrap();
    fs::write(out().join(format!("{label}.png")), png).unwrap();
    hash
}
fn row(rows: &mut Vec<Value>, name: &str, detail: Value) {
    rows.push(
        json!({"subentry":"g10/animation","name":name,"passed":true,"detail":detail.to_string()}),
    );
}

#[test]
fn g10b_real_auto_gpu_acceptance() {
    let mut rows = vec![];
    pixels::original_four_clips_source_gpu();
    row(
        &mut rows,
        "original_four_clips_source_gpu",
        json!({"states":21,"independent_source_vertices":true,"gpu_silhouette_tolerance":2,"removed_track_controls":true,"shared_instances":true}),
    );
    pixels::camera_relative_input_facing();
    let p = project();
    let main = fs::read_to_string(p.join("main.at")).unwrap();
    let alt = fs::read_to_string(p.join("main-alt.at")).unwrap();
    assert_eq!(alt, main.replace("phase=phase+dt", "phase=phase+dt*2.0"));
    let mut h = load(&p.join("scene.agscene"));
    start(&mut h, None);
    let initial = last(&h).clone();
    assert_eq!(
        initial
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .clip,
        0
    );
    let initial_image = capture(&mut h, "initial-static");
    input(&mut h, 0, 0., true);
    assert_eq!(
        last(&h)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .clip,
        1
    );
    input(&mut h, 2, 0., true);
    assert_eq!(
        last(&h)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .clip,
        2
    );
    let moving = last(&h).nodes[&1].translation;
    assert_ne!(moving, initial.nodes[&1].translation);
    let yaw = last(&h)
        .animations
        .as_ref()
        .unwrap()
        .visual_for(1)
        .unwrap()
        .yaw;
    input(&mut h, 0, 0., true);
    assert_eq!(
        last(&h)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .yaw,
        yaw
    );
    input(&mut h, 16, 0., true);
    assert_eq!(
        last(&h)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .clip,
        3
    );
    assert!(last(&h).nodes[&1].translation[1] > initial.nodes[&1].translation[1]);
    for bits in [1, 2, 4, 8] {
        h.stop_play();
        start(&mut h, None);
        input(&mut h, bits, 20., true);
        assert_ne!(
            last(&h).nodes[&1].translation,
            initial.nodes[&1].translation
        );
        let offset = match bits {
            1 => -std::f32::consts::FRAC_PI_2,
            2 => std::f32::consts::FRAC_PI_2,
            4 => std::f32::consts::PI,
            _ => 0.,
        };
        let expected_yaw = last(&h).camera.as_ref().unwrap().yaw.to_radians() + offset;
        pixels::verify_gallery_pose(&h, expected_yaw);
    }
    row(
        &mut rows,
        "camera_relative_input_facing",
        json!({"actual_gallery_bound_auto":true,"idle_walk_jump":true,"directions":4,"camera_drag":true,"stop_keeps_yaw":true,"independent_gpu_yaw_controls":true}),
    );
    let mut poses = vec![];
    let mut images = vec![];
    let frozen = main.replace("phase=phase+dt", "phase=0.0");
    for (label, code) in [
        ("main", main.as_str()),
        ("alt", alt.as_str()),
        ("frozen", frozen.as_str()),
    ] {
        h.stop_play();
        start(&mut h, Some(code));
        for _ in 0..12 {
            input(&mut h, 0, 0., true);
        }
        poses.push(
            last(&h)
                .animations
                .as_ref()
                .unwrap()
                .visual_for(1)
                .unwrap()
                .phase,
        );
        images.push(capture(&mut h, label));
    }
    assert!((poses[0] - 0.2).abs() < 1e-5 && (poses[1] - 0.4).abs() < 1e-5 && poses[2] == 0.);
    assert_ne!(images[0], images[1]);
    assert_ne!(images[0], images[2]);
    row(
        &mut rows,
        "phase_main_alt_frozen_control",
        json!({"phases":poses,"main_alt_frozen_pixels_differ":true}),
    );
    h.stop_play();
    start(&mut h, None);
    let fresh_run = last(&h).run_id;
    for _ in 0..3 {
        h.frame(None).unwrap();
    }
    assert_eq!(last(&h).tick, 0);
    h.play.as_mut().unwrap().single_step().unwrap();
    pump(&mut h, true);
    assert_eq!(last(&h).tick, 1);
    assert!(
        (last(&h)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .phase
            - 1. / 60.)
            .abs()
            < 1e-6
    );
    h.stop_play();
    start(&mut h, None);
    assert_ne!(last(&h).run_id, fresh_run);
    assert_eq!(last(&h).tick, 0);
    assert_eq!(capture(&mut h, "fresh-static"), initial_image);
    row(
        &mut rows,
        "pause_step_stop_fresh_run",
        json!({"paused_tick":0,"neutral_step_tick":1,"fresh_initial_pixels":true,"distinct_run":true}),
    );

    pixels::pose_shadow_reference();
    let neutral = main.replace(
        "ok=ag_visual_pose(0,1,clip,phase,1,yaw)",
        "ok=ag_visual_pose(0,1,-1,0.0,0,2.0)",
    );
    let mut traces = vec![];
    for source in [main.as_str(), neutral.as_str()] {
        h.stop_play();
        start(&mut h, Some(source));
        let mut trace = vec![];
        for tick in 0..240 {
            input(
                &mut h,
                if tick == 5 {
                    2 | 16
                } else if tick < 120 {
                    2
                } else {
                    1
                },
                if tick == 50 { 15. } else { 0. },
                true,
            );
            let f = last(&h);
            let mut camera = f.camera.clone();
            if let Some(c) = camera.as_mut() {
                c.run_id = 0;
            }
            let mut rounds = f.rounds.clone();
            if let Some(r) = rounds.as_mut() {
                r.run_id = 0;
            }
            trace.push(format!("{:?}|{:?}|{:?}", f.nodes, camera, rounds));
        }
        traces.push(trace);
    }
    assert!(
        traces[0] == traces[1],
        "same-input physics/camera/events differ after excluding Run identity"
    );
    row(
        &mut rows,
        "pose_shadow_physics_independent",
        json!({"independent_shadow_gpu":true,"frozen_shadow_control":true,"same_input_physics_ticks":240}),
    );

    let bad=main.replace("var ok=0","var ok=0\nvar steps=0").replace("phase=phase+dt","steps=steps+1;phase=phase+dt").replace("ok=ag_visual_pose(0,1,clip,phase,1,yaw)","if steps==2 {ok=ag_visual_pose(0,1,4,phase,1,yaw)} else {ok=ag_visual_pose(0,1,clip,phase,1,yaw)}");
    h.stop_play();
    start(&mut h, Some(&bad));
    input(&mut h, 2, 0., true);
    let good = format!("{:?}", last(&h));
    let image = capture(&mut h, "before-bad-clip");
    input(&mut h, 2, 0., false);
    assert!(h
        .play
        .as_ref()
        .unwrap()
        .error
        .as_ref()
        .unwrap()
        .contains("46"));
    assert_eq!(format!("{:?}", last(&h)), good);
    assert_eq!(capture(&mut h, "after-bad-clip"), image);
    h.stop_play();
    start(&mut h, None);
    input(&mut h, 2, 0., true);
    let good = format!("{:?}", last(&h));
    let image = capture(&mut h, "before-prepare");
    h.fail_resource = true;
    input(&mut h, 16, 30., false);
    h.fail_resource = false;
    assert!(h.play.as_ref().unwrap().error.is_some());
    assert_eq!(format!("{:?}", last(&h)), good);
    assert_eq!(capture(&mut h, "after-prepare"), image);
    let recycled = "var old=0\nvar fresh=0\nvar ok=0\nfn app_start(){old=ag_object_spawn(0,1,3.0,0.0,0.0);ok=ag_object_despawn(old);fresh=ag_object_spawn(0,1,4.0,0.0,0.0);ok=ag_char3_bind(1);ok=ag_camera_orbit_3d(1,6.0,30.0,0,0.0)}\nfn app_update(dt float){ok=ag_visual_pose(1,old,1,0.0,1,0.0)}\n";
    h.stop_play();
    start(&mut h, Some(recycled));
    let good = format!("{:?}", last(&h));
    input(&mut h, 0, 0., false);
    assert!(h
        .play
        .as_ref()
        .unwrap()
        .error
        .as_ref()
        .unwrap()
        .contains("33"));
    assert_eq!(format!("{:?}", last(&h)), good);
    // A previous-Run instance token must fail in the next Run, even where
    // the same template/slot has been instantiated again.
    let token_source="var slot=0\nvar ok=0\nfn app_start(){slot=ag_object_spawn(0,1,3.0,0.0,0.0);ok=ag_char3_bind(1);ok=ag_camera_orbit_3d(1,6.0,30.0,0,0.0)}\nfn app_update(dt float){}\n";
    h.stop_play();
    start(&mut h, Some(token_source));
    let token = last(&h).run_id * 524288 + last(&h).instances.as_ref().unwrap().slots[0].generation;
    let stale = token_source.replace(
        "fn app_update(dt float){}",
        &format!("fn app_update(dt float){{ok=ag_visual_pose(1,{token},1,0.0,1,0.0)}}"),
    );
    h.stop_play();
    start(&mut h, Some(&stale));
    let good = format!("{:?}", last(&h));
    input(&mut h, 0, 0., false);
    assert!(h.play.as_ref().unwrap().error.is_some());
    assert_eq!(format!("{:?}", last(&h)), good);
    row(
        &mut rows,
        "stale_identity_last_good",
        json!({"bad_clip46":true,"previous_run_token_rejected":true,"recycled_slot_generation33":true,"prepare_failure":true,"complete_frame_pixels_preserved":true}),
    );

    h.stop_play();
    start(&mut h, None);
    let snapshot = h.resource_snapshot();
    let uploads = snapshot["mesh_uploads"].clone();
    let textures = snapshot["model_texture_uploads"].clone();
    for _ in 0..60 {
        input(&mut h, 4, 0., true);
    }
    let budget = h.play.as_ref().unwrap().callback_high_water().unwrap();
    assert!(budget.0 <= 100000 && budget.1 <= 121);
    assert_eq!(h.resource_snapshot()["mesh_uploads"], uploads);
    assert_eq!(h.resource_snapshot()["model_texture_uploads"], textures);
    let (mut d, a, _, _) = Storage::load_project(
        &project().parent().unwrap().join("textures/scene.agscene"),
        &h.editor.assets,
    )
    .unwrap();
    let (animation_doc, mut union, _, _) =
        Storage::load_project(&project().join("scene.agscene"), &a).unwrap();
    // Keep both accepted projects resident at once; no project-switch cache
    // reset may hide a resource charge. Also preserve texture-source entries.
    for (key, asset) in a {
        union.entry(key).or_insert(asset);
    }
    // Retain the legal alternate image closure alongside the original, as
    // history/pending/current can. It is the eighth distinct raw identity.
    let original = union[&d.assets[0].key()].clone();
    let alternate = out().join("resident-alt");
    fs::create_dir_all(alternate.join("Textures")).unwrap();
    fs::write(alternate.join("model.glb"), original.bytes.as_ref()).unwrap();
    fs::copy(
        project().parent().unwrap().join("textures/checker-alt.png"),
        alternate.join("Textures/colormap.png"),
    )
    .unwrap();
    let alt_asset =
        autographics_auto_driver::authoring::assets::import(&alternate.join("model.glb"), &union)
            .unwrap();
    let mut alt_object = d.objects[0].clone();
    alt_object.id = 102;
    alt_object.resource = Some(alt_asset.identity.key());
    alt_object.translation[0] = 30.;
    d.objects.push(alt_object);
    d.assets.push(alt_asset.identity.clone());
    union.insert(alt_asset.identity.key(), alt_asset);
    let union_assets = union.len();
    assert_eq!(union_assets, 6);
    d.assets.extend(animation_doc.assets);
    let mut actor = animation_doc.objects[0].clone();
    actor.id = 100;
    actor.translation[0] = 20.;
    d.objects.push(actor);
    let mut floor = animation_doc.objects[1].clone();
    floor.id = 101;
    d.objects.push(floor);
    d.behavior = None;
    let mut union_host = Host::with_assets(d, union).unwrap();
    let union_code = main
        .replace("ag_char3_bind(1)", "ag_char3_bind(100)")
        .replace("ag_char3_solid(2)", "ag_char3_solid(101)")
        .replace("ag_camera_orbit_3d(1,", "ag_camera_orbit_3d(100,")
        .replace("ag_trigger_bind(0,1,0,2,", "ag_trigger_bind(0,100,0,101,")
        .replace("ag_visual_pose(0,1,", "ag_visual_pose(0,100,");
    start(&mut union_host, Some(&union_code));
    input(&mut union_host, 0, 0., true);
    let union_snapshot = union_host.resource_snapshot();
    let residency = &union_snapshot["asset_union"];
    assert_eq!(residency["count"].as_u64().unwrap(), 8);
    assert_eq!(residency["raw_bytes"].as_u64().unwrap(), 150787);
    assert!(residency["pose_reserved_cpu_bytes"].as_u64().unwrap() > 0);
    assert!(residency["cpu_total_with_pose_bytes"].as_u64().unwrap() <= 64 * 1024 * 1024);
    assert!(residency["gpu_expected_bytes"].as_u64().unwrap() <= 64 * 1024 * 1024);
    drop(union_host);
    row(
        &mut rows,
        "resource_union_budget",
        json!({"animation_snapshot":snapshot,"resident_union_snapshot":union_snapshot,"union_assets":union_assets,"raw_union_including_alt":8,"callback_steps":budget.0,"callback_slices":budget.1,"warm_mesh_texture_delta":0}),
    );
    h.stop_play();
    let saved = out().join("save-a/scene.agscene");
    fs::create_dir_all(saved.parent().unwrap()).unwrap();
    assert_eq!(
        h.storage.save(&mut h.editor, &saved, Fault::None).unwrap(),
        Saved::Confirmed
    );
    drop(h);
    let moved = out().join("save-b");
    assert!(!moved.exists());
    fs::rename(saved.parent().unwrap(), &moved).unwrap();
    let mut reopened = load(&moved.join("scene.agscene"));
    start(&mut reopened, None);
    assert_eq!(capture(&mut reopened, "reopened-static"), initial_image);
    input(&mut reopened, 2, 0., true);
    assert_eq!(
        last(&reopened)
            .animations
            .as_ref()
            .unwrap()
            .visual_for(1)
            .unwrap()
            .clip,
        2
    );
    reopened.stop_play();
    row(
        &mut rows,
        "save_close_reopen_run",
        json!({"saved_confirmed":true,"cold_move_reopen":true,"fresh_static_pixels":true,"input_walk_after_reopen":true}),
    );
    assert_eq!(rows.len(), 8);
    fs::write(
        std::env::var("G10B_RECEIPT").unwrap(),
        serde_json::to_vec_pretty(&json!({"oracles":rows})).unwrap(),
    )
    .unwrap();
}
