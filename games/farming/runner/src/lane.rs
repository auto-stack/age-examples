//! Backend-neutral lane contract for games/farming (PLAN-029).
//!
//! `av`, `ac` and `a2r` consume the *same* author sources in `src/` and expose
//! the same observable tick, interaction, and save/load state through [`Lane`],
//! so `run` / `controls` / `window` / portable mode never branch on a backend.

use std::{cell::RefCell, fs, path::Path, rc::Rc};

use ace_av::age_gfx::{AgeGfxCall, AgeGfxFault, AgeGfxHost, AgeGfxReturn};
use ace_av_core::contract::Value;
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::{
    checked_scene_instances, compile_age_package, AgePackageDescription, AgeRowLayer,
    AgeSceneValue, CheckedSceneInstance,
};
use ace_core::source::age_resources::{
    gfx_by_symbol, gfx_credit_cost, GFX_CALLBACK_CREDIT_BUDGET, INSTANCE_DISPATCH_SYMBOL,
};
use ace_core::source::packages::{PackageModuleInput, PACKAGES_CAPABILITY};
use autographics_auto_driver::ac_asset::AssetProfile;
use autographics_auto_driver::authoring::document::Layer;
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value as Json};

pub const DT: f32 = 1.0 / 60.0;
pub const PLAYER_ROW: usize = 1;
pub const FIELD_A_ROW: usize = 2;
pub const FIELD_B_ROW: usize = 3;

pub const FARM_NODE: &str = "Farm";
pub const FARMER_NODE: &str = "Farmer";
pub const FIELD_VIEW_NODE: &str = "FieldView";

#[derive(Clone, Copy, Debug)]
pub struct TickInput {
    pub space: i32,
    pub x: f32,
    pub y: f32,
    pub pressed: bool,
    pub dt: f32,
}

impl Default for TickInput {
    fn default() -> Self {
        Self {
            space: 2,
            x: 0.0,
            y: 0.0,
            pressed: false,
            dt: DT,
        }
    }
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct FarmingState {
    pub seed: i32,
    pub harvested: i32,
    pub phase_a: i32,
    pub age_a: f32,
    pub phase_b: i32,
    pub age_b: f32,
    pub hud_tens: i32,
    pub hud_ones: i32,
    pub last_status: i32,
    pub facing: i32,
    pub frame_y: i32,
    pub target_row: i32,
    pub edge_prev: i32,
    pub interact_edge: i32,
    pub field_a_frame: i32,
    pub field_b_frame: i32,
    pub player_pos: [f32; 2],
}

#[derive(Clone, Debug, Serialize, Deserialize)]
pub struct LoadCandidate {
    pub version: i32,
    pub seed: i32,
    pub harvested: i32,
    pub phase_a: i32,
    pub age_a: f32,
    pub phase_b: i32,
    pub age_b: f32,
    pub player_pos: [f32; 2],
}

pub struct TickObs {
    pub gfx: Rc<RefCell<NeutralGfxHost>>,
    pub farmer_credits: u32,
    pub farm_credits: u32,
    pub state: FarmingState,
}

pub trait Lane {
    fn backend(&self) -> &'static str;
    fn identity(&self) -> String;
    fn rows(&self) -> Vec<HostRow>;
    fn atlas_bytes(&mut self) -> Result<i32, String>;
    fn tick(&mut self, input: TickInput) -> Result<TickObs, String>;
    fn sample_edge(&mut self, pressed: bool) -> Result<bool, String>;
    fn clear_latch(&mut self) -> Result<(), String>;
    fn interact(&mut self) -> Result<i32, String>;
    fn state(&self) -> Result<FarmingState, String>;
    fn load_candidate(&mut self, cand: &LoadCandidate) -> Result<i32, String>;
    fn reset(&mut self) -> Result<(), String>;
    fn controls(&mut self) -> Result<Json, String>;
    fn products_dir(&self) -> Option<String> {
        None
    }
    fn language_refusal(&self, sources: &Sources) -> Result<Json, String>;
}

// ------------------------------ sources -------------------------------------

pub struct Sources {
    /// `(module id, text)` in package dependency order.
    pub pairs: Vec<(String, String)>,
}

impl Sources {
    pub fn load(project: &Path) -> Result<Self, String> {
        load_sources(project)
    }

    /// SHA-256 over the ordered `(id, text)` pairs: the prebuilt-cache key.
    pub fn digest(&self) -> String {
        use sha2::{Digest, Sha256};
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

pub fn load_sources(project: &Path) -> Result<Sources, String> {
    let src_dir = project.join("src");
    let mut files: Vec<_> = fs::read_dir(&src_dir)
        .map_err(|e| format!("read {}: {e}", src_dir.display()))?
        .filter_map(|e| e.ok().map(|e| e.path()))
        .filter(|p| p.extension().and_then(|s| s.to_str()) == Some("at"))
        .collect();
    files.sort_by_key(|p| match p.file_stem().and_then(|s| s.to_str()) {
        Some("resources") => (0, String::new()),
        Some("save") => (1, String::new()),
        Some("farm") => (2, String::new()),
        Some("field_view") => (3, String::new()),
        Some("farmer") => (4, String::new()),
        Some("main") => (5, String::new()),
        other => (6, other.unwrap_or("").to_string()),
    });
    if files.is_empty() {
        return Err(format!("no .at modules in {}", src_dir.display()));
    }
    let mut pairs = Vec::with_capacity(files.len());
    for path in files {
        let id = path
            .file_stem()
            .and_then(|s| s.to_str())
            .ok_or("non-UTF8 module filename")?
            .to_string();
        let source = fs::read_to_string(&path).map_err(|e| format!("{}: {e}", path.display()))?;
        pairs.push((id, source));
    }
    Ok(Sources { pairs })
}

pub fn subset_pairs(sources: &Sources, ids: &[&str]) -> Vec<(String, String)> {
    sources
        .pairs
        .iter()
        .filter(|(id, _)| ids.contains(&id.as_str()))
        .cloned()
        .collect()
}

pub fn compile_desc_app(sources: &Sources) -> Result<AgePackageDescription, String> {
    let inputs: Vec<PackageModuleInput> = sources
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
    let d = compile_age_package(&inputs, "app::main", LegacyWidgetAlias::Reject, &caps)
        .map_err(|ds| {
            ds.iter()
                .map(|d| format!("{}: {}", d.code, d.message))
                .collect::<Vec<_>>()
                .join("; ")
        })?;
    Ok(d.description)
}

pub fn rows_from_description(
    description: &AgePackageDescription,
    node: &str,
) -> Result<Vec<HostRow>, String> {
    let component = description
        .components
        .iter()
        .find(|c| c.name == node)
        .ok_or_else(|| format!("component `{node}` missing from package description"))?;
    if component.scene.len() > 16 {
        return Err(format!(
            "scene row count {} exceeds PLAN-029 limit 16",
            component.scene.len()
        ));
    }
    component
        .scene
        .iter()
        .enumerate()
        .map(|(ordinal, row)| {
            let floats = |key: &str| -> Option<Vec<f32>> {
                row.cpu.iter().find(|(k, _)| k == key).and_then(|(_, v)| {
                    if let AgeSceneValue::Floats(f) = v {
                        Some(f.clone())
                    } else {
                        None
                    }
                })
            };
            let pos = floats("position").ok_or_else(|| format!("row {ordinal} missing position"))?;
            let size = floats("size").ok_or_else(|| format!("row {ordinal} missing size"))?;
            let visible = row
                .cpu
                .iter()
                .find(|(k, _)| k == "visible")
                .map(|(_, v)| matches!(v, AgeSceneValue::Bool(true)))
                .unwrap_or(true);
            let layer = match row.layer {
                Some(AgeRowLayer::RenderOnly) => Layer::RenderOnly,
                None => Layer::Collision,
            };
            Ok(HostRow {
                ordinal,
                world: [pos[0], pos[1]],
                half: [size[0] * 0.5, size[1] * 0.5],
                layer,
                visible,
            })
        })
        .collect()
}

pub fn scene_instances(
    description: &AgePackageDescription,
) -> Result<Vec<CheckedSceneInstance>, String> {
    checked_scene_instances(description, "app::main", FARM_NODE)
}

// ------------------------ language-level refusals ---------------------------

pub fn with_appended_main(sources: &Sources, extra: &str) -> Sources {
    Sources {
        pairs: sources
            .pairs
            .iter()
            .map(|(id, text)| {
                (
                    id.clone(),
                    if id == "main" {
                        format!("{text}{extra}")
                    } else {
                        text.clone()
                    },
                )
            })
            .collect(),
    }
}

pub fn stale_token_refusal(
    sources: &Sources,
    compile: impl Fn(&Sources) -> Result<(), String>,
) -> Result<Json, String> {
    let stale = with_appended_main(
        sources,
        "\npub fn stale_token() i32 {\n    let s Cast2D = query2d.segment(1, true, 2.0, 2.0, 2.0, 4.0)\n    let q Sweep2D = query2d.sweep(1, true, 0.0, 0.0)\n    return s.node\n}\n",
    );
    let err = compile(&stale)
        .err()
        .ok_or("stale query token must be refused by the checked compile")?;
    Ok(json!({
        "stale_token_refused": err.contains("query-token-stale"),
        "stale_token_error": err
    }))
}

// ------------------------ metered host (AV / AC / A2R) ----------------------

pub fn dispatch_message_text(value: &Value) -> Result<String, AgeGfxFault> {
    let bad = |what: &str| AgeGfxFault::new("bad-args", what);
    match value {
        Value::Str(handle) => String::from_utf8(handle.bytes().to_vec())
            .map_err(|_| bad("non-utf8 dispatch message")),
        Value::StrView(view) => {
            let bytes: &[u8] = match &view.src {
                ace_av_core::contract::StrViewSrc::Share(handle) => handle.bytes(),
                ace_av_core::contract::StrViewSrc::Static { buf } => buf,
            };
            if !bytes.is_ascii() {
                return Err(bad("non-ASCII dispatch message is not a message name"));
            }
            let range = (view.start as usize)..(view.end as usize);
            let slice = bytes
                .get(range)
                .ok_or_else(|| bad("dispatch message range out of bounds"))?;
            Ok(String::from_utf8_lossy(slice).into_owned())
        }
        other => Err(bad(&format!(
            "dispatch message must be text, got {}",
            other.type_name()
        ))),
    }
}

pub struct MeterState {
    pub neutral: NeutralGfxHost,
    pub instances: Vec<CheckedSceneInstance>,
    pub tick: u64,
    pub callback: u64,
    pub query_epoch: u32,
    pub credits_used: u32,
    pub budget_tripped: bool,
    pub dispatch_attempts: usize,
    pub dispatch_successes: usize,
    pub msg_sink: Option<Box<dyn FnMut(usize, &str) -> Result<(), String>>>,
}

impl MeterState {
    pub fn new(
        rows: Vec<HostRow>,
        asset_root: &Path,
        instances: Vec<CheckedSceneInstance>,
    ) -> Self {
        let mut neutral = NeutralGfxHost::new(rows, asset_root);
        neutral.set_dt(DT);
        Self {
            neutral,
            instances,
            tick: 0,
            callback: 0,
            query_epoch: 0,
            credits_used: 0,
            budget_tripped: false,
            dispatch_attempts: 0,
            dispatch_successes: 0,
            msg_sink: None,
        }
    }

    pub fn begin_tick(&mut self) {
        self.tick += 1;
        self.begin_callback();
    }

    pub fn begin_callback(&mut self) {
        self.callback += 1;
        self.query_epoch = 0;
        self.credits_used = 0;
        self.budget_tripped = false;
        self.neutral.clear_tick_observations();
    }
}

pub struct MeteredHost(pub Rc<RefCell<MeterState>>);

impl AgeGfxHost for MeteredHost {
    fn dispatch(&mut self, symbol: &str, args: &[Value]) -> Result<AgeGfxReturn, AgeGfxFault> {
        let mut st = self.0.borrow_mut();
        if st.budget_tripped {
            return Err(AgeGfxFault::new(
                "credits",
                format!(
                    "callback budget already tripped ({}/{}); sticky refusal for {symbol}",
                    st.credits_used, GFX_CALLBACK_CREDIT_BUDGET
                ),
            ));
        }
        let cost = gfx_by_symbol(symbol)
            .map(|spec| gfx_credit_cost(spec.callee))
            .ok_or_else(|| {
                AgeGfxFault::new("unknown-op", format!("unregistered gfx symbol `{symbol}`"))
            })?;
        let next = st.credits_used.saturating_add(cost);
        if next > GFX_CALLBACK_CREDIT_BUDGET {
            st.budget_tripped = true;
            return Err(AgeGfxFault::new(
                "credits",
                format!(
                    "`{symbol}` costs {cost} credit(s), pushing callback to {next} > {GFX_CALLBACK_CREDIT_BUDGET}"
                ),
            ));
        }
        st.credits_used = next;
        if symbol == INSTANCE_DISPATCH_SYMBOL {
            st.dispatch_attempts += 1;
            let [row_id, msg_value] = args else {
                return Err(AgeGfxFault::new(
                    "bad-args",
                    &format!("instance.dispatch expects (i32, str), got {args:?}"),
                ));
            };
            let Value::I32(row_id) = row_id else {
                return Err(AgeGfxFault::new("bad-args", "instance.dispatch row must be i32"));
            };
            let msg = dispatch_message_text(msg_value)?;
            let total = st.neutral.rows().len();
            if *row_id < 0 || (*row_id as usize) >= total {
                return Err(AgeGfxFault::new(
                    "bad-instance",
                    format!("row ordinal {row_id} out of scene range 0..{total}"),
                ));
            }
            let inst = st
                .instances
                .iter()
                .find(|i| i.row_ordinal == *row_id)
                .cloned()
                .ok_or_else(|| {
                    AgeGfxFault::new(
                        "not-an-instance",
                        format!("scene row {row_id} is not a component instance"),
                    )
                })?;
            if !inst.accepted_unit_messages.iter().any(|m| m == &msg) {
                return Err(AgeGfxFault::new(
                    "bad-message",
                    format!(
                        "instance `{}` ({}) does not declare message `{msg}`",
                        inst.row_name, inst.target_node
                    ),
                ));
            }
            let Some(sink) = st.msg_sink.as_mut() else {
                return Err(AgeGfxFault::new(
                    "missing-instance-guest",
                    format!("no mounted instance guest for row {row_id}"),
                ));
            };
            sink(*row_id as usize, &msg)
                .map_err(|e| AgeGfxFault::new("instance-dispatch-failed", e))?;
            st.dispatch_successes += 1;
            return Ok(AgeGfxReturn::Scalar(Value::I32(1)));
        }
        if matches!(symbol, "age.query2d.sweep.v1" | "age.query2d.segment.v1") {
            st.query_epoch += 1;
        }
        let call = AgeGfxCall {
            tick: st.tick,
            callback: st.callback,
            query_epoch: st.query_epoch,
            credits_used: st.credits_used,
            symbol,
        };
        st.neutral.dispatch_with_ctx(symbol, args, &call)
    }
}
