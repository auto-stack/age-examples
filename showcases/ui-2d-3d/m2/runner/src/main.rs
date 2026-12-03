//! PLAN-031 T-04 thin multi-backend runner for showcases/ui-2d-3d/m2.

mod lane;
mod lane_a2r;
mod lane_ac;
mod lane_av;

use std::{path::{Path, PathBuf}, process::ExitCode};
use agp::{
    assets::{MaterialDef, MeshData, ModelData},
    render3d::{LightParams, MeshInstance, MeshPipeline, MeshStore},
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

    let g = GpuDevice::new().map_err(|e| format!("GpuDevice: {e}"))?;
    let mut store = MeshStore::default();
    let q = quad_model();
    store.get_or_upload(&g, &q, 0).map_err(|e| format!("upload: {e}"))?;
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
    let ins = [MeshInstance { mesh: ("showcase-m2-quad".into(), "quad".into()), model: Mat4::from_translation(Vec3::new(0.0, 0.0, 0.0)) }];
    pipeline.render(&g, target.view(), 128, 128, [0.0, 0.0, 0.0, 1.0], &Mat4::IDENTITY, &light, &store, &ins, st.shadow_on != 0);
    g.wait_idle();
    let (_, rgba) = capture_png(&g, &target).map_err(|e| format!("capture: {e}"))?;
    let raw = rgba.into_raw();
    let at = ((64 * 128 + 64) * 4) as usize;
    let center_px = [raw[at], raw[at + 1], raw[at + 2], raw[at + 3]];

    Ok(json!({
        "ok": true,
        "backend": lane.backend(),
        "identity": lane.identity(),
        "state": st,
        "center_px": center_px,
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
            Ok(json!({ "ok": true, "backend": lane.backend(), "reset_verified": true }))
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
