//! Thin UI080 GPU & light admission adapter for examples/m2/directional-light.
//!
//! Consumes ONLY UI080's frozen public ports:
//!   - `autographics_auto_driver::authoring::light_adapter::{admit_declared, AdmitLight, DeclaredLight}`
//!   - `agp::render3d::{LightDef, LightError, MeshInstance, MeshPipeline, MeshStore}`
//!   - `agp::assets::{MaterialDef, MeshData, ModelData}`
//!   - `agp::renderer::{capture::capture_png, device::{DeviceToken, GpuDevice}, target::OffscreenTarget}`
//!
//! Never invents lighting math or duplicates LightDef construction.

use std::{fs, path::Path};

use agp::{
    assets::{MaterialDef, MeshData, ModelData},
    render3d::{LightDef, LightError, MeshInstance, MeshPipeline, MeshStore},
    renderer::{
        capture::capture_png,
        device::{DeviceToken, GpuDevice},
        target::OffscreenTarget,
    },
};
use autographics_auto_driver::authoring::light_adapter::{admit_declared, AdmitLight, DeclaredLight};
use glam::{Mat4, Vec3};
use serde::Deserialize;
use serde_json::{json, Value as Json};
use sha2::{Digest, Sha256};

use crate::lane::LightRigState;

#[derive(Deserialize)]
struct MeshJson {
    schema: String,
    name: String,
    positions: Vec<[f32; 3]>,
    normals: Vec<[f32; 3]>,
    indices: Vec<u32>,
    material: MaterialJson,
}

#[derive(Deserialize)]
struct MaterialJson {
    name: String,
    base_color: [f32; 4],
    metallic: f32,
    roughness: f32,
}

pub fn load_mesh_model(path: &Path) -> Result<ModelData, String> {
    let bytes = fs::read(path).map_err(|e| format!("read {}: {e}", path.display()))?;
    let parsed: MeshJson =
        serde_json::from_slice(&bytes).map_err(|e| format!("parse {}: {e}", path.display()))?;
    if parsed.schema != "ag-examples.mesh/1" {
        return Err(format!("invalid mesh schema `{}` in {}", parsed.schema, path.display()));
    }
    if parsed.positions.is_empty()
        || parsed.positions.len() != parsed.normals.len()
        || parsed.indices.is_empty()
        || parsed.indices.len() % 3 != 0
    {
        return Err(format!("invalid mesh geometry in {}", path.display()));
    }
    let max_idx = parsed.positions.len() as u32;
    if parsed.indices.iter().any(|&i| i >= max_idx) {
        return Err(format!("mesh index out of range in {}", path.display()));
    }
    let sha = format!("{:x}", Sha256::digest(&bytes));
    Ok(ModelData {
        source_sha256: sha,
        meshes: vec![MeshData {
            name: parsed.name,
            positions: parsed.positions,
            normals: parsed.normals,
            indices: parsed.indices,
            material: MaterialDef {
                name: parsed.material.name,
                base_color: parsed.material.base_color,
                metallic: parsed.material.metallic,
                roughness: parsed.material.roughness,
            },
            visual: None,
        }],
    })
}

pub fn admit_from_rig(rig: &LightRigState) -> Result<(LightDef, bool), LightError> {
    if rig.light_count > 1 {
        return Err(LightError::Unsupported(
            "second directional light unsupported (single-light cap)",
        ));
    }
    let dir = if rig.bad_nan != 0 {
        Vec3::new(f32::NAN, 0.0, 1.0)
    } else {
        Vec3::new(rig.dir_x, rig.dir_y, rig.dir_z)
    };
    let declared = DeclaredLight {
        dir_to_light: dir,
        color: [rig.col_r, rig.col_g, rig.col_b],
        energy: rig.energy,
        shadow_enabled: rig.shadow_on != 0,
        center: Vec3::ZERO,
        radius: 1.0,
        near: 55.0,
        far: 65.0,
        bias: 0.0005,
    };
    match admit_declared(declared) {
        AdmitLight::Accepted(params) => {
            let def = params.admit()?;
            Ok((def, params.shadow_enabled))
        }
        AdmitLight::Rejected(err) => Err(err),
    }
}

pub struct GpuScene {
    pub gpu: GpuDevice,
    pub epoch: DeviceToken,
    pub store: MeshStore,
    pub pipeline: MeshPipeline,
    pub last_good: Option<LightDef>,
    pub last_good_shadows: bool,
    pub receiver_key: (String, String),
    pub caster_key: (String, String),
    pub tilted_key: (String, String),
}

impl GpuScene {
    pub fn open(project: &Path) -> Result<Self, String> {
        Self::open_inner(project, None)
    }

    pub fn open_for_window(
        project: &Path,
        win: std::sync::Arc<winit::window::Window>,
        w: u32,
        h: u32,
    ) -> Result<(Self, agp::renderer::target::WindowTarget), String> {
        let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice::new: {e}"))?;
        let wt = agp::renderer::target::WindowTarget::new(&gpu, win, w, h)
            .map_err(|e| format!("WindowTarget: {e}"))?;
        let fmt = wt.format();
        let mut store = MeshStore::default();
        let assets = project.join("assets");
        let recv = load_mesh_model(&assets.join("receiver_plane.json"))?;
        let cast = load_mesh_model(&assets.join("caster_cube.json"))?;
        let tilt = load_mesh_model(&assets.join("tilted_plane.json"))?;
        let (recv_mesh, _) = store.get_or_upload(&gpu, &recv, 0).map_err(|e| format!("upload receiver: {e}"))?;
        let (cast_mesh, _) = store.get_or_upload(&gpu, &cast, 0).map_err(|e| format!("upload caster: {e}"))?;
        let (tilt_mesh, _) = store.get_or_upload(&gpu, &tilt, 0).map_err(|e| format!("upload tilted: {e}"))?;
        let pipeline = MeshPipeline::new(&gpu, fmt).map_err(|e| format!("MeshPipeline::new: {e}"))?;
        let epoch = gpu.token();
        Ok((
            Self {
                gpu,
                epoch,
                store,
                pipeline,
                last_good: None,
                last_good_shadows: true,
                receiver_key: (recv.source_sha256, recv_mesh),
                caster_key: (cast.source_sha256, cast_mesh),
                tilted_key: (tilt.source_sha256, tilt_mesh),
            },
            wt,
        ))
    }

    fn open_inner(project: &Path, _unused: Option<()>) -> Result<Self, String> {
        let gpu = GpuDevice::new().map_err(|e| format!("GpuDevice::new: {e}"))?;
        let epoch = gpu.token();
        let mut store = MeshStore::default();
        let assets = project.join("assets");

        let recv = load_mesh_model(&assets.join("receiver_plane.json"))?;
        let cast = load_mesh_model(&assets.join("caster_cube.json"))?;
        let tilt = load_mesh_model(&assets.join("tilted_plane.json"))?;

        let (recv_mesh, _) = store
            .get_or_upload(&gpu, &recv, 0)
            .map_err(|e| format!("upload receiver: {e}"))?;
        let (cast_mesh, _) = store
            .get_or_upload(&gpu, &cast, 0)
            .map_err(|e| format!("upload caster: {e}"))?;
        let (tilt_mesh, _) = store
            .get_or_upload(&gpu, &tilt, 0)
            .map_err(|e| format!("upload tilted: {e}"))?;

        let pipeline = MeshPipeline::new(&gpu, OffscreenTarget::FORMAT)
            .map_err(|e| format!("MeshPipeline::new: {e}"))?;
        if pipeline.device_ordinal != Some(epoch.ordinal) {
            return Err("pipeline device_ordinal mismatch".into());
        }

        Ok(Self {
            gpu,
            epoch,
            store,
            pipeline,
            last_good: None,
            last_good_shadows: true,
            receiver_key: (recv.source_sha256, recv_mesh),
            caster_key: (cast.source_sha256, cast_mesh),
            tilted_key: (tilt.source_sha256, tilt_mesh),
        })
    }

    pub fn try_reload_receiver(&mut self, path: &Path) -> Result<(), String> {
        let model = load_mesh_model(path)?;
        let (mesh_name, _) = self
            .store
            .get_or_upload(&self.gpu, &model, 0)
            .map_err(|e| format!("upload receiver: {e}"))?;
        self.receiver_key = (model.source_sha256, mesh_name);
        Ok(())
    }

    pub fn render_rig(
        &mut self,
        rig: &LightRigState,
        size: u32,
        disable_shadow_pass: bool,
        capture_path: Option<&Path>,
    ) -> Result<Json, String> {
        let mut admitted = true;
        let mut admission_error: Option<String> = None;

        match admit_from_rig(rig) {
            Ok((def, sh)) => {
                self.last_good = Some(def);
                self.last_good_shadows = sh;
            }
            Err(err) => {
                admitted = false;
                admission_error = Some(err.to_string());
                if self.last_good.is_none() {
                    return Err(format!("light rejected with no last-good: {err}"));
                }
            }
        }

        let light = self.last_good.as_ref().unwrap();
        let shadows = self.last_good_shadows && !disable_shadow_pass;

        let instances = if rig.scale_mode != 0 {
            vec![MeshInstance {
                mesh: self.tilted_key.clone(),
                model: Mat4::from_scale(Vec3::new(2.0, 1.0, 0.5)),
            }]
        } else {
            vec![
                MeshInstance {
                    mesh: self.receiver_key.clone(),
                    model: Mat4::IDENTITY,
                },
                MeshInstance {
                    mesh: self.caster_key.clone(),
                    model: Mat4::from_translation(Vec3::new(
                        rig.caster_x,
                        rig.caster_y,
                        rig.caster_z,
                    )),
                },
            ]
        };

        let target = OffscreenTarget::new(&self.gpu, size, size)
            .map_err(|e| format!("OffscreenTarget::new({size}): {e}"))?;
        let before = self.pipeline.uploads.snapshot();
        let stats = self.pipeline.render(
            &self.gpu,
            target.view(),
            size,
            size,
            [0.0, 0.0, 0.0, 1.0],
            &Mat4::IDENTITY,
            light,
            &self.store,
            &instances,
            shadows,
        );
        self.gpu.wait_idle();
        let delta = self.pipeline.uploads.snapshot().delta_since(&before);
        if delta.buffer_rewrites != 3 {
            return Err(format!(
                "expected 3 uniform buffer rewrites, got {}",
                delta.buffer_rewrites
            ));
        }
        let want_bytes = 224 + 64 * instances.len() as u64;
        if delta.bytes_rewritten != want_bytes {
            return Err(format!(
                "expected {want_bytes} uniform bytes rewritten, got {}",
                delta.bytes_rewritten
            ));
        }

        let (_, rgba) = capture_png(&self.gpu, &target).map_err(|e| format!("capture_png: {e}"))?;
        if let Some(out_png) = capture_path {
            if let Some(p) = out_png.parent() {
                let _ = fs::create_dir_all(p);
            }
            rgba.save(out_png)
                .map_err(|e| format!("save {}: {e}", out_png.display()))?;
        }
        let raw = rgba.into_raw();
        let px = |x: u32, y: u32| -> [u8; 4] {
            let at = ((y * size + x) * 4) as usize;
            [raw[at], raw[at + 1], raw[at + 2], raw[at + 3]]
        };

        let rois = if size == 128 {
            json!({
                "shadow": px(83, 64),
                "lit": px(25, 64),
                "alt_shadow": px(38, 64),
                "center": px(64, 64),
            })
        } else {
            json!({
                "center": px(size / 2, size / 2),
                "lit": px(size / 5, size / 2),
            })
        };

        Ok(json!({
            "admitted": admitted,
            "admission_error": admission_error,
            "shadow_pass_executed": stats.shadow_enabled,
            "draw_calls": stats.draw_calls,
            "instances": stats.instances,
            "buffer_rewrites": delta.buffer_rewrites,
            "bytes_rewritten": delta.bytes_rewritten,
            "device_ordinal": self.epoch.ordinal,
            "mesh_upload_bytes": self.store.uploads.snapshot().bytes_rewritten,
            "rois": rois,
        }))
    }
}
