//! Live ACE AutoVM host compiling and executing `src/{village,crops,farmer,main}.at`
//! via `ace-core` -> `ace-lowering` -> `ace-av-core` (ABC bytecode).

use std::collections::HashMap;
use std::path::Path;

use ace_av_core::abc::{decode_abc, encode_abc};
use ace_av_core::abc_verify::{self, LoadedModule};
use ace_av_core::contract::{ExecOutcome, Value};
use ace_av_core::{execute_entry, mir_verify, CancelFlag, ExecLimits};
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::compile_age_package;
use ace_core::source::packages::{PackageModuleInput, PACKAGES_CAPABILITY};
use ace_lowering::lower_checked_owned;
use agp::assets::{AssetSource, DirAssetSource};

const MODULES: &[&str] = &["village", "crops", "farmer", "ranch", "main"];
const ENTRY_FNS: &[&str] = &[
    "vm_step_dx",
    "vm_step_dy",
    "vm_next_facing",
    "vm_walk_frame",
    "vm_crop_next_stage",
    "vm_crop_next_age",
    "vm_interact_stage",
    "vm_interact_watered",
    "vm_interact_seed_delta",
    "vm_interact_harvest_delta",
    "vm_toggle_dusk",
    "vm_water_frame",
    "vm_interact_action",
    "vm_action_duration_ms",
    "vm_action_frame",
    "vm_npc_talk_frame",
    "vm_bubble_dot_frame",
    "vm_livestock_quality",
    "vm_artisan_bonus_price",
    "vm_fair_rank_code",
];

pub struct AutoVm {
    entries: HashMap<String, LoadedModule>,
    limits: ExecLimits,
    cancel: CancelFlag,
}

impl AutoVm {
    pub fn compile_project(project_root: &Path) -> Result<Self, String> {
        let vfs = DirAssetSource::new(project_root);
        Self::compile_from_source(&vfs)
    }

    /// Compiles `src/{village,crops,farmer,main}.at` directly from an [`AssetSource`] (folder or `.pck`).
    pub fn compile_from_source(vfs: &dyn AssetSource) -> Result<Self, String> {
        let mut inputs = Vec::with_capacity(MODULES.len());
        for &m in MODULES {
            let rel = format!("src/{m}.at");
            let source = vfs
                .read_to_string(&rel)
                .map_err(|e| format!("read {rel}: {e}"))?;
            inputs.push(PackageModuleInput {
                package: "app".into(),
                version: "1.0.0".into(),
                id: m.into(),
                source,
                provider: None,
            });
        }

        let caps = vec![
            PACKAGES_CAPABILITY.to_string(),
            "ac.runtime.text.v1".to_string(),
        ];
        let compiled = compile_age_package(&inputs, "app::main", LegacyWidgetAlias::Reject, &caps)
            .map_err(|ds| {
                ds.iter()
                    .map(|d| format!("{}: {}", d.code, d.message))
                    .collect::<Vec<_>>()
                    .join("; ")
            })?;

        let mut entries = HashMap::with_capacity(ENTRY_FNS.len());
        for &name in ENTRY_FNS {
            let sym = compiled
                .symbol_of(name)
                .ok_or_else(|| format!("missing entry symbol `{name}` in app::main"))?;
            let def_id = format!("d_{sym}");
            let mir = lower_checked_owned(&compiled.checked, &def_id, 0)
                .map_err(|e| format!("lower `{name}`: {e:?}"))?;
            let _checked = mir_verify::verify_mir(&mir)
                .map_err(|e| format!("verify_mir `{name}`: {e:?}"))?;
            let bytes = encode_abc(&mir)
                .map_err(|e| format!("encode_abc `{name}`: {e:?}"))?;
            let flat = bytes.to_flat();
            let decoded = decode_abc(&flat)
                .map_err(|e| format!("decode_abc `{name}`: {e:?}"))?;
            let loaded = abc_verify::verify_abc(decoded, &mir.owner)
                .map_err(|e| format!("verify_abc `{name}`: {e:?}"))?;
            entries.insert(name.to_string(), loaded);
        }

        Ok(Self {
            entries,
            limits: ExecLimits::default(),
            cancel: CancelFlag::new(false),
        })
    }

    fn call(&self, name: &str, args: &[Value]) -> Result<Value, String> {
        let module = self
            .entries
            .get(name)
            .ok_or_else(|| format!("AutoVm entry `{name}` not loaded"))?;
        let (outcome, _trace) = execute_entry(module, &self.limits, &self.cancel, args);
        match outcome {
            ExecOutcome::Success { value, .. } => Ok(value),
            other => Err(format!("AutoVm `{name}` failed: {other:?}")),
        }
    }

    fn call_f32(&self, name: &str, args: &[Value]) -> f32 {
        match self.call(name, args) {
            Ok(Value::F32(v)) => v,
            Ok(other) => panic!("AutoVm `{name}` expected F32, got {other:?}"),
            Err(e) => panic!("{e}"),
        }
    }

    fn call_i32(&self, name: &str, args: &[Value]) -> i32 {
        match self.call(name, args) {
            Ok(Value::I32(v)) => v,
            Ok(other) => panic!("AutoVm `{name}` expected I32, got {other:?}"),
            Err(e) => panic!("{e}"),
        }
    }

    pub fn step_dx(&self, ix: f32, iy: f32, dt: f32) -> f32 {
        self.call_f32("vm_step_dx", &[Value::F32(ix), Value::F32(iy), Value::F32(dt)])
    }

    pub fn step_dy(&self, ix: f32, iy: f32, dt: f32) -> f32 {
        self.call_f32("vm_step_dy", &[Value::F32(ix), Value::F32(iy), Value::F32(dt)])
    }

    pub fn next_facing(&self, ix: f32, iy: f32, cur: i32) -> i32 {
        self.call_i32("vm_next_facing", &[Value::F32(ix), Value::F32(iy), Value::I32(cur)])
    }

    pub fn walk_frame(&self, timer: f32, moving: bool) -> i32 {
        let timer_ms = (timer * 1000.0).max(0.0) as i32;
        self.call_i32(
            "vm_walk_frame",
            &[Value::I32(timer_ms), Value::I32(i32::from(moving))],
        )
    }

    pub fn crop_next_stage(&self, stage: u8, age: f32, dt: f32, watered: bool) -> u8 {
        self.call_i32(
            "vm_crop_next_stage",
            &[
                Value::I32(i32::from(stage)),
                Value::F32(age),
                Value::F32(dt),
                Value::I32(i32::from(watered)),
            ],
        )
        .clamp(0, 3) as u8
    }

    pub fn crop_next_age(&self, stage: u8, age: f32, dt: f32, watered: bool) -> f32 {
        self.call_f32(
            "vm_crop_next_age",
            &[
                Value::I32(i32::from(stage)),
                Value::F32(age),
                Value::F32(dt),
                Value::I32(i32::from(watered)),
            ],
        )
    }

    #[cfg(test)]
    pub fn interact_stage(&self, stage: u8, watered: bool, seeds: u32) -> u8 {
        self.call_i32(
            "vm_interact_stage",
            &[
                Value::I32(i32::from(stage)),
                Value::I32(i32::from(watered)),
                Value::I32(seeds as i32),
            ],
        )
        .clamp(0, 3) as u8
    }

    #[cfg(test)]
    pub fn interact_watered(&self, stage: u8, watered: bool, seeds: u32) -> bool {
        self.call_i32(
            "vm_interact_watered",
            &[
                Value::I32(i32::from(stage)),
                Value::I32(i32::from(watered)),
                Value::I32(seeds as i32),
            ],
        ) != 0
    }

    #[cfg(test)]
    pub fn interact_seed_delta(&self, stage: u8, watered: bool, seeds: u32) -> i32 {
        self.call_i32(
            "vm_interact_seed_delta",
            &[
                Value::I32(i32::from(stage)),
                Value::I32(i32::from(watered)),
                Value::I32(seeds as i32),
            ],
        )
    }

    #[cfg(test)]
    pub fn interact_harvest_delta(&self, stage: u8) -> i32 {
        self.call_i32("vm_interact_harvest_delta", &[Value::I32(i32::from(stage))])
    }

    pub fn toggle_dusk(&self, cur: bool) -> bool {
        self.call_i32("vm_toggle_dusk", &[Value::I32(i32::from(cur))]) != 0
    }

    pub fn water_frame(&self, elapsed: f32) -> usize {
        let elapsed_ms = (elapsed * 1000.0).max(0.0) as i32;
        self.call_i32("vm_water_frame", &[Value::I32(elapsed_ms)])
            .clamp(0, 2) as usize
    }

    #[cfg(test)]
    pub fn interact_action(&self, stage: u8, watered: bool, seeds: u32) -> i32 {
        self.call_i32(
            "vm_interact_action",
            &[
                Value::I32(i32::from(stage)),
                Value::I32(i32::from(watered)),
                Value::I32(seeds as i32),
            ],
        )
    }

    pub fn action_duration_secs(&self, action: i32) -> f32 {
        let ms = self.call_i32("vm_action_duration_ms", &[Value::I32(action)]);
        (ms.max(0) as f32) / 1000.0
    }

    pub fn action_frame(&self, action: i32, elapsed: f32) -> i32 {
        let elapsed_ms = (elapsed * 1000.0).max(0.0) as i32;
        self.call_i32(
            "vm_action_frame",
            &[Value::I32(action), Value::I32(elapsed_ms)],
        )
    }

    pub fn npc_talk_frame(&self, elapsed: f32, talking: bool) -> i32 {
        let elapsed_ms = (elapsed * 1000.0).max(0.0) as i32;
        self.call_i32(
            "vm_npc_talk_frame",
            &[Value::I32(elapsed_ms), Value::I32(i32::from(talking))],
        )
    }

    pub fn bubble_dot_frame(&self, elapsed: f32) -> i32 {
        let elapsed_ms = (elapsed * 1000.0).max(0.0) as i32;
        self.call_i32("vm_bubble_dot_frame", &[Value::I32(elapsed_ms)])
    }

    pub fn livestock_quality_tier(&self, friendship: i32, mood: i32) -> i32 {
        self.call_i32(
            "vm_livestock_quality",
            &[Value::I32(friendship), Value::I32(mood)],
        )
    }

    pub fn artisan_bonus_price(&self, base_price: i32, quality_tier: i32) -> i32 {
        self.call_i32(
            "vm_artisan_bonus_price",
            &[Value::I32(base_price), Value::I32(quality_tier)],
        )
    }

    pub fn fair_rank_code(&self, score: i32) -> i32 {
        self.call_i32("vm_fair_rank_code", &[Value::I32(score)])
    }
}
