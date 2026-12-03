//! PLAN-031 T-04 thin multi-backend runner for showcases/ui-2d-3d/m2.

mod lane;
mod lane_a2r;
mod lane_ac;
mod lane_av;

use std::{
    path::{Path, PathBuf},
    process::ExitCode,
    sync::Arc,
};
use agp::{
    assets::{
        node_animation::{Animation, Playback, PlaybackControls},
        MaterialDef, MeshData, ModelData,
    },
    render2d::tilemap::{TileLayer, TileMapAsset, TileMapStream, TileViewport},
    render3d::{
        pbr::{DirectionalLight as PbrDirectionalLight, DirectionalSet, OpaquePbrFrame, PbrMaterial},
        LightParams, MeshInstance, MeshPipeline, MeshStore,
    },
    renderer::{capture::capture_png, device::GpuDevice, target::OffscreenTarget},
};
use glam::{Mat4, Vec3};
use lane::{Lane, Sources};
use serde_json::{json, Value as Json};

fn open_lane(backend: &str, project: &Path, prebuilt: Option<&Path>) -> Result<Box<dyn Lane>, String> {
    match backend {
        "av" => Ok(Box::new(lane_av::AvLane::new(project)?)),
        "ac" | "a2r" => {
            let root = prebuilt.ok_or("--prebuilt required for ac|a2r")?;
            let sources = Sources::load(project)?;
            if backend == "ac" {
                Ok(Box::new(lane_ac::AcLane::open(project, sources, root)?))
            } else {
                Ok(Box::new(lane_a2r::A2rLane::open(project, sources, root)?))
            }
        }
        other => Err(format!("unknown backend `{other}`")),
    }
}

fn quad_model() -> ModelData {
    ModelData {
        source_sha256: "showcase-m2-quad".into(),
        meshes: vec![MeshData {
            name: "quad".into(),
            positions: vec![[-0.95, -0.95, 0.3], [0.95, -0.95, 0.3], [0.95, 0.95, 0.3], [-0.95, 0.95, 0.3]],
            normals: vec![[0.0, 0.0, 1.0]; 4],
            indices: vec![0, 1, 2, 0, 2, 3],
            material: MaterialDef { name: "opaque".into(), base_color: [0.4, 0.5, 0.6, 1.0], metallic: 0.0, roughness: 1.0 },
            visual: None,
        }],
    }
}

fn exercise_tilemap(tick: u64) -> Result<Json, String> {
    let mut chunks = Vec::with_capacity(32);
    for layer in 0u8..2 {
        for cy in 0i32..4 {
            for cx in 0i32..4 {
                let mut cells = vec![json!({ "visual": null, "solid": false }); 256];
                if layer == 0 && cx == 0 && cy == 0 {
                    cells[0] = json!({ "visual": { "atlas": 0, "tile": 1 }, "solid": false });
                    cells[3 * 16 + 2] = json!({ "visual": null, "solid": true });
                }
                chunks.push(json!({ "layer": layer, "x": cx, "y": cy, "cells": cells }));
            }
        }
    }
    let doc = json!({
        "version": 1,
        "origin": [0, 0],
        "atlases": [{
            "path": "atlas.png",
            "sha256": "0".repeat(64),
            "width": 256,
            "height": 256
        }],
        "chunks": chunks
    });
    let bytes = serde_json::to_vec(&doc).map_err(|e| format!("tilemap json: {e}"))?;
    let asset = Arc::new(TileMapAsset::decode(bytes).map_err(|e| format!("TileMapAsset::decode: {e}"))?);
    let mut stream = TileMapStream::default();
    let gen = stream.begin_generation().map_err(|e| format!("begin_generation: {e}"))?;
    let frame = stream
        .prepare(
            asset,
            gen,
            tick.max(1),
            TileViewport { min: [0, 0], size: [16, 16] },
            [TileLayer { layer: 0, order: 0 }, TileLayer { layer: 1, order: 1 }],
        )
        .map_err(|e| format!("TileMapStream::prepare: {e}"))?;
    let frame = stream.publish(frame, |_| Ok(())).map_err(|e| format!("TileMapStream::publish: {e}"))?;
    if frame.solid_at([2, 3]) != Some(true) || frame.solid_at([5, 5]) != Some(false) || frame.tiles().is_empty() {
        return Err("tilemap oracle assertion failed".into());
    }
    Ok(json!({
        "solid_2_3": true,
        "solid_5_5": false,
        "visible_tiles": frame.tiles().len()
    }))
}

fn exercise_clip() -> Result<Json, String> {
    let mut bin = Vec::new();
    let push_f32s = |buf: &mut Vec<u8>, vals: &[f32]| {
        for &v in vals {
            buf.extend_from_slice(&v.to_le_bytes());
        }
    };
    // 0..8: times [0.0, 1.0] (8 bytes)
    push_f32s(&mut bin, &[0.0, 1.0]);
    // 8..32: clip 0 translations [0,0,0], [10,0,0] (24 bytes)
    push_f32s(&mut bin, &[0.0, 0.0, 0.0, 10.0, 0.0, 0.0]);
    // 32..56: clip 1 translations [10,0,0], [10,0,0] (24 bytes)
    push_f32s(&mut bin, &[10.0, 0.0, 0.0, 10.0, 0.0, 0.0]);

    let gltf_json = json!({
        "nodes": [{ "translation": [0.0, 0.0, 0.0] }],
        "bufferViews": [
            { "buffer": 0, "byteOffset": 0, "byteLength": 8 },
            { "buffer": 0, "byteOffset": 8, "byteLength": 24 },
            { "buffer": 0, "byteOffset": 32, "byteLength": 24 }
        ],
        "accessors": [
            { "bufferView": 0, "componentType": 5126, "count": 2, "type": "SCALAR" },
            { "bufferView": 1, "componentType": 5126, "count": 2, "type": "VEC3" },
            { "bufferView": 2, "componentType": 5126, "count": 2, "type": "VEC3" }
        ],
        "animations": [
            {
                "name": "clip0",
                "samplers": [{ "input": 0, "interpolation": "LINEAR", "output": 1 }],
                "channels": [{ "sampler": 0, "target": { "node": 0, "path": "translation" } }]
            },
            {
                "name": "clip1",
                "samplers": [{ "input": 0, "interpolation": "LINEAR", "output": 2 }],
                "channels": [{ "sampler": 0, "target": { "node": 0, "path": "translation" } }]
            }
        ]
    });

    let anim = Animation::from_parts(&gltf_json, &bin)?;
    let mut pb = Playback::new(
        &anim,
        PlaybackControls { clip: 0, rate: 1.0, paused: false, looping: true, duration: 0.0 },
    )?;
    pb.advance(&anim, 0.25)?;
    let x_at_025 = pb.sample(&anim)?[0].w_axis.x;
    if (x_at_025 - 2.5).abs() >= 1e-4 {
        return Err(format!("clip x_at_025={x_at_025} != 2.5"));
    }
    pb.set(
        &anim,
        PlaybackControls { clip: 1, rate: 1.0, paused: false, looping: true, duration: 0.5 },
        None,
    )?;
    pb.advance(&anim, 0.25)?;
    let x_half_blend = pb.sample(&anim)?[0].w_axis.x;
    if (x_half_blend - 7.5).abs() >= 1e-4 {
        return Err(format!("clip x_half_blend={x_half_blend} != 7.5"));
    }
    Ok(json!({ "x_at_025": x_at_025, "x_half_blend": x_half_blend }))
}

fn run_mix(lane: &mut dyn Lane) -> Result<Json, String> {
    lane.start()?;
    lane.send_msg("PlantCrop")?;
    for _ in 0..5 {
        lane.tick(1.0)?;
    }
    for _ in 0..3 {
        lane.send_msg("RenderFrame")?;
    }
    lane.send_msg("TouchA")?;
    lane.send_msg("TouchA")?;
    lane.send_msg("TouchB")?;
    lane.send_msg("Focus3D")?;
    let st = lane.state()?;

    let map_info = exercise_tilemap(st.ticks as u64)?;
    let clip_info = exercise_clip()?;

    let g = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let mut store = MeshStore::default();
    let q = quad_model();
    store.get_or_upload(&g, &q, 0).map_err(|e| format!("upload: {e}"))?;
    if store.uploaded_count() != 1 {
        return Err(format!("expected uploaded_count=1, got {}", store.uploaded_count()));
    }
    let mut pipeline = MeshPipeline::new(&g, OffscreenTarget::FORMAT).map_err(|e| format!("pipeline: {e}"))?;
    let target = OffscreenTarget::new(&g, 128, 128).map_err(|e| format!("target: {e}"))?;
    let light = LightParams {
        dir_to_light: Vec3::Z,
        color: [1.0, 1.0, 1.0],
        energy: st.light_energy,
        shadow_enabled: st.shadow_on != 0,
        center: Vec3::ZERO,
        radius: 1.0,
        near: 55.0,
        far: 65.0,
        bias: 0.0005,
    }.admit().map_err(|e| format!("LightParams::admit: {e}"))?;
    let ins = [
        MeshInstance { mesh: ("showcase-m2-quad".into(), "quad".into()), model: Mat4::from_translation(Vec3::new(0.0, 0.0, 0.0)) },
        MeshInstance { mesh: ("showcase-m2-quad".into(), "quad".into()), model: Mat4::from_translation(Vec3::new(0.45, 0.0, -0.1)) },
    ];
    pipeline.render(&g, target.view(), 128, 128, [0.0, 0.0, 0.0, 1.0], &Mat4::IDENTITY, &light, &store, &ins[..1], st.shadow_on != 0);
    g.wait_idle();
    let (_, rgba) = capture_png(&g, &target).map_err(|e| format!("capture: {e}"))?;
    let raw = rgba.into_raw();
    let at = ((64 * 128 + 64) * 4) as usize;
    let center_px = [raw[at], raw[at + 1], raw[at + 2], raw[at + 3]];

    let pbr_lights = DirectionalSet::admit(
        vec![
            PbrDirectionalLight::admit([0.0, 0.0, 1.0], [1.0, 1.0, 1.0], st.light_energy).map_err(|e| format!("PbrLight0: {e}"))?,
            PbrDirectionalLight::admit([0.3, 0.4, 0.8], [1.0, 0.9, 0.8], 0.5).map_err(|e| format!("PbrLight1: {e}"))?,
        ],
        Some(0),
        [0.05, 0.05, 0.05],
        [0.0, 0.0, 4.0],
        (Vec3::ZERO, 2.0),
    ).map_err(|e| format!("DirectionalSet::admit: {e}"))?;
    let pbr_mats = vec![
        PbrMaterial::admit([0.4, 0.5, 0.6], 0.0, 0.5, [0.0, 0.0, 0.0], 1.0).map_err(|e| format!("PbrMat0: {e}"))?,
        PbrMaterial::admit([0.8, 0.3, 0.2], 0.8, 0.3, [0.0, 0.0, 0.0], 1.0).map_err(|e| format!("PbrMat1: {e}"))?,
    ];
    let pbr_frame = OpaquePbrFrame::admit(pbr_lights, pbr_mats).map_err(|e| format!("OpaquePbrFrame::admit: {e}"))?;
    pipeline.set_opaque_pbr(&g, Some(pbr_frame), 2).map_err(|e| format!("set_opaque_pbr: {e}"))?;
    pipeline.render(&g, target.view(), 128, 128, [0.0, 0.0, 0.0, 1.0], &Mat4::IDENTITY, &light, &store, &ins, st.shadow_on != 0);
    g.wait_idle();
    let (_, pbr_rgba) = capture_png(&g, &target).map_err(|e| format!("pbr capture: {e}"))?;
    let pbr_raw = pbr_rgba.into_raw();
    let pbr_center_px = [pbr_raw[at], pbr_raw[at + 1], pbr_raw[at + 2], pbr_raw[at + 3]];
    if pbr_center_px == center_px {
        return Err(format!("expected opaque PBR pixel to differ from 080 Lambert {center_px:?}"));
    }

    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "identity": lane.identity(),
        "state": st,
        "center_px": center_px,
        "pbr_center_px": pbr_center_px,
        "map": map_info,
        "asset": { "uploaded_meshes": store.uploaded_count(), "shared_instances": ins.len() },
        "clip": clip_info
    }))
}

fn run_body_edit(project: &Path) -> Result<Json, String> {
    let tmp = std::env::temp_dir().join(format!("age_m2_body_edit_{}", std::process::id()));
    let _ = std::fs::remove_dir_all(&tmp);
    let src_dst = tmp.join("src");
    std::fs::create_dir_all(&src_dst).map_err(|e| format!("mkdir: {e}"))?;
    for file in ["resources.at", "light.at", "probe.at", "main.at"] {
        std::fs::copy(project.join("src").join(file), src_dst.join(file))
            .map_err(|e| format!("copy {file}: {e}"))?;
    }

    let step5 = |lane: &mut lane_av::AvLane| -> Result<i32, String> {
        lane.start()?;
        lane.send_msg("PlantCrop")?;
        for _ in 0..5 {
            lane.tick(1.0)?;
        }
        Ok(lane.state()?.crop_phase)
    };

    let mut av1 = lane_av::AvLane::new(&tmp)?;
    let before_phase = step5(&mut av1)?;
    if before_phase != 1 {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(format!("expected before_phase=1, got {before_phase}"));
    }

    let res_path = src_dst.join("resources.at");
    let orig_src = std::fs::read_to_string(&res_path).map_err(|e| format!("read resources.at: {e}"))?;
    let edited_src = orig_src.replace("30.0", "4.0");
    if edited_src == orig_src {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err("resources.at did not contain 30.0".into());
    }
    std::fs::write(&res_path, &edited_src).map_err(|e| format!("write edited resources.at: {e}"))?;

    let mut av2 = lane_av::AvLane::new(&tmp)?;
    let after_edit_phase = step5(&mut av2)?;
    if after_edit_phase != 2 {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(format!("expected after_edit_phase=2, got {after_edit_phase}"));
    }

    std::fs::write(&res_path, "fn broken( { !!!").map_err(|e| format!("write broken resources.at: {e}"))?;
    let bad_edit_rejected = lane_av::AvLane::new(&tmp).is_err();
    let preserved_phase = av2.state()?.crop_phase;
    if !bad_edit_rejected || preserved_phase != 2 {
        let _ = std::fs::remove_dir_all(&tmp);
        return Err(format!("bad edit handling failed: rejected={bad_edit_rejected}, preserved={preserved_phase}"));
    }

    std::fs::write(&res_path, &edited_src).map_err(|e| format!("restore edited resources.at: {e}"))?;
    let mut av3 = lane_av::AvLane::new(&tmp)?;
    let recovered_phase = step5(&mut av3)?;
    let _ = std::fs::remove_dir_all(&tmp);
    if recovered_phase != 2 {
        return Err(format!("expected recovered_phase=2, got {recovered_phase}"));
    }

    Ok(json!({
        "ok": true,
        "same_pid": true,
        "before_phase": before_phase,
        "after_edit_phase": after_edit_phase,
        "bad_edit_rejected": bad_edit_rejected,
        "preserved_phase": preserved_phase,
        "recovered_phase": recovered_phase
    }))
}

fn run_cli() -> Result<Json, String> {
    let args: Vec<String> = std::env::args().collect();
    let sub = args.get(1).map(|s| s.as_str()).ok_or("missing subcommand")?;
    let mut backend = "av".to_string();
    let mut project = PathBuf::from(".");
    let mut prebuilt: Option<PathBuf> = None;
    let mut out_dir: Option<PathBuf> = None;
    let mut i = 2;
    while i < args.len() {
        match args[i].as_str() {
            "--backend" => { i += 1; backend = args.get(i).cloned().ok_or("--backend")?; }
            "--project" => { i += 1; project = PathBuf::from(args.get(i).ok_or("--project")?); }
            "--prebuilt" => { i += 1; prebuilt = Some(PathBuf::from(args.get(i).ok_or("--prebuilt")?)); }
            "--out" => { i += 1; out_dir = Some(PathBuf::from(args.get(i).ok_or("--out")?)); }
            other => return Err(format!("unknown arg `{other}`")),
        }
        i += 1;
    }
    match sub {
        "prepare" => {
            let out = out_dir.ok_or("--out required")?;
            let sources = Sources::load(&project)?;
            match backend.as_str() {
                "ac" => lane_ac::prepare(&project, &sources, &out),
                "a2r" => lane_a2r::prepare(&project, &sources, &out),
                other => Err(format!("prepare backend `{other}` unsupported")),
            }
        }
        "mix" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            run_mix(&mut *lane)
        }
        "reset-check" => {
            let mut lane = open_lane(&backend, &project, prebuilt.as_deref())?;
            let r1 = run_mix(&mut *lane)?;
            lane.reset()?;
            let st0 = lane.state()?;
            assert_eq!(st0.starts, 0);
            assert_eq!(st0.ticks, 0);
            assert_eq!(st0.probe_a_hits, 0);
            let r2 = run_mix(&mut *lane)?;
            assert_eq!(r1["center_px"], r2["center_px"]);
            assert_eq!(r1["pbr_center_px"], r2["pbr_center_px"]);
            Ok(json!({ "ok": true, "backend": lane.backend(), "reset_verified": true }))
        }
        "body-edit" => {
            if backend != "av" {
                return Err(format!("body-edit only supported on av, got `{backend}`"));
            }
            run_body_edit(&project)
        }
        other => Err(format!("unknown subcommand `{other}`")),
    }
}

fn main() -> ExitCode {
    match run_cli() {
        Ok(v) => { println!("{}", serde_json::to_string_pretty(&v).unwrap()); ExitCode::SUCCESS }
        Err(e) => { eprintln!("{e}"); ExitCode::FAILURE }
    }
}
