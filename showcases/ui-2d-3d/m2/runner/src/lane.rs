//! Backend-neutral lane contract for showcases/ui-2d-3d/m2 (PLAN-031 T-04).

use std::{fs, path::Path};

use ace_av::age_gfx::{AgeGfxCall, AgeGfxFault, AgeGfxHost, AgeGfxReturn};
use ace_av_core::contract::Value;
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::{compile_age_package, AgePackageDescription};
use ace_core::source::packages::{PackageModuleInput, PACKAGES_CAPABILITY};
use autographics_auto_driver::ac_asset::AssetProfile;
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

pub const ROOT_NODE: &str = "ShowcaseM2";
pub const PROBE_NODE: &str = "RegionProbe";
pub const PROBE_A_ROW: usize = 1;
pub const PROBE_B_ROW: usize = 2;

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct ShowcaseState {
    pub starts: i32,
    pub ticks: i32,
    pub frames: i32,
    pub crop_phase: i32,
    pub crop_age: f32,
    pub light_energy: f32,
    pub shadow_on: i32,
    pub clip_t: f32,
    pub focus_target: i32,
    pub last_status: i32,
    pub probe_a_hits: i32,
    pub probe_b_hits: i32,
}

pub trait Lane {
    fn backend(&self) -> &'static str;
    fn identity(&self) -> String;
    fn rows(&self) -> Vec<HostRow>;
    fn send_msg(&mut self, msg: &str) -> Result<(), String>;
    fn start(&mut self) -> Result<(), String>;
    fn tick(&mut self, dt: f32) -> Result<(), String>;
    fn state(&self) -> Result<ShowcaseState, String>;
    fn reset(&mut self) -> Result<(), String>;
}

pub struct Sources {
    pub pairs: Vec<(String, String)>,
}

impl Sources {
    pub fn load(project: &Path) -> Result<Self, String> {
        let src_dir = project.join("src");
        let mut files: Vec<_> = fs::read_dir(&src_dir)
            .map_err(|e| format!("read {}: {e}", src_dir.display()))?
            .filter_map(|e| e.ok().map(|e| e.path()))
            .filter(|p| p.extension().and_then(|s| s.to_str()) == Some("at"))
            .collect();
        files.sort_by_key(|p| match p.file_stem().and_then(|s| s.to_str()) {
            Some("resources") => (0, String::new()),
            Some("light") => (1, String::new()),
            Some("probe") => (2, String::new()),
            Some("main") => (3, String::new()),
            Some(other) => (4, other.to_string()),
            None => (5, String::new()),
        });
        let mut pairs = Vec::with_capacity(files.len());
        for f in files {
            let id = f.file_stem().and_then(|s| s.to_str()).unwrap().to_string();
            let text = fs::read_to_string(&f).map_err(|e| format!("read {}: {e}", f.display()))?;
            pairs.push((id, text));
        }
        Ok(Self { pairs })
    }

    pub fn digest(&self) -> String {
        let mut h = Sha256::new();
        for (id, text) in &self.pairs {
            h.update((id.len() as u64).to_le_bytes());
            h.update(id.as_bytes());
            h.update((text.len() as u64).to_le_bytes());
            h.update(text.as_bytes());
        }
        format!("{:x}", h.finalize())
    }
}

pub fn subset_pairs(sources: &Sources, keep: &[&str]) -> Vec<(String, String)> {
    sources.pairs.iter().filter(|(id, _)| keep.iter().any(|k| k == id)).cloned().collect()
}

pub fn compile_desc_app(sources: &Sources) -> Result<AgePackageDescription, String> {
    let units: Vec<PackageModuleInput> = sources
        .pairs
        .iter()
        .map(|(id, source)| PackageModuleInput {
            package: "app".into(),
            version: "1.0.0".into(),
            id: id.clone(),
            source: source.clone(),
            provider: None,
        })
        .collect();
    let mut caps: Vec<String> = vec![PACKAGES_CAPABILITY.into(), "ac.runtime.text.v1".into()];
    caps.extend(AssetProfile::Topdown.capabilities().iter().map(|s| s.to_string()));
    compile_age_package(&units, "app::main", LegacyWidgetAlias::Reject, &caps)
        .map(|c| c.description)
        .map_err(|ds| ds.iter().map(|d| format!("{}: {}", d.code, d.message)).collect::<Vec<_>>().join("; "))
}

pub fn rows_from_description(desc: &AgePackageDescription, entry_node: &str) -> Result<Vec<HostRow>, String> {
    let comp = desc
        .components
        .iter()
        .find(|c| c.name == entry_node)
        .ok_or_else(|| format!("missing component `{entry_node}`"))?;
    Ok((0..comp.scene.len())
        .map(|ordinal| HostRow {
            ordinal,
            world: [0.0, 0.0],
            half: [0.25, 0.25],
            layer: autographics_auto_driver::authoring::document::Layer::RenderOnly,
            visible: true,
        })
        .collect())
}

pub fn dispatch_message_text(value: &Value) -> Result<String, AgeGfxFault> {
    match value {
        Value::Str(handle) => String::from_utf8(handle.bytes().to_vec())
            .map_err(|_| AgeGfxFault::new("bad-args", "non-utf8 dispatch message")),
        Value::StrView(view) => {
            let bytes: &[u8] = match &view.src {
                ace_av_core::contract::StrViewSrc::Share(handle) => handle.bytes(),
                ace_av_core::contract::StrViewSrc::Static { buf } => buf,
            };
            std::str::from_utf8(bytes)
                .map(|s| s.to_string())
                .map_err(|_| AgeGfxFault::new("bad-args", "non-utf8 dispatch message"))
        }
        other => Err(AgeGfxFault::new("bad-args", format!("expected str, got {other:?}"))),
    }
}

pub struct ForwardingHost {
    pub inner: NeutralGfxHost,
    pub on_dispatch: Box<dyn FnMut(i32, &str) -> Result<(), AgeGfxFault>>,
}

impl ForwardingHost {
    fn handle_dispatch(&mut self, args: &[Value]) -> Result<AgeGfxReturn, AgeGfxFault> {
        let [row_id, msg_value] = args else {
            return Err(AgeGfxFault::new("bad-args", "instance.dispatch expects (i32, str)"));
        };
        let Value::I32(row_id) = row_id else {
            return Err(AgeGfxFault::new("bad-args", "instance.dispatch row must be i32"));
        };
        let msg = dispatch_message_text(msg_value)?;
        (self.on_dispatch)(*row_id, &msg)?;
        Ok(AgeGfxReturn::Scalar(Value::I32(1)))
    }
}

impl AgeGfxHost for ForwardingHost {
    fn dispatch(&mut self, symbol: &str, args: &[Value]) -> Result<AgeGfxReturn, AgeGfxFault> {
        if symbol == ace_core::source::age_resources::INSTANCE_DISPATCH_SYMBOL {
            return self.handle_dispatch(args);
        }
        self.inner.dispatch(symbol, args)
    }

    fn dispatch_with_ctx(
        &mut self,
        symbol: &str,
        args: &[Value],
        ctx: &AgeGfxCall<'_>,
    ) -> Result<AgeGfxReturn, AgeGfxFault> {
        if symbol == ace_core::source::age_resources::INSTANCE_DISPATCH_SYMBOL {
            return self.handle_dispatch(args);
        }
        self.inner.dispatch_with_ctx(symbol, args, ctx)
    }
}
