//! Stateful AV lane for games/farming (PLAN-029).
//!
//! Uses `compile_age_package_event_program_with_node` + `lower_checked_owned_with_init`
//! + a synthetic MIR `AvNodeState` wrapper entry (`GlobalSet` params -> `Call`
//! handler -> `GlobalGet` fields -> `Aggregate` record return) compiled to
//! `LoadedModule` and executed via `ace_av_core::av::execute_entry` with
//! `ace_av_core::age_gfx::{install, uninstall}`.
//! Also uses `compile_age_package_with_scenario` + `AgeGfxSession` for the
//! hook-level negative controls (`peek`, `sweep_only`, `frame_after_despawn`,
//! `load_atlas`, `load_missing`, `neg_axis_x`, `neg_axis_y`, `stale_token`).

use std::{
    cell::RefCell,
    collections::{BTreeMap, HashMap, VecDeque},
    path::{Path, PathBuf},
    rc::Rc,
};

use ace_av::age_gfx::{AgeGfxHost, AgeGfxSession};
use ace_av_core::abc::{decode_abc, encode_abc};
use ace_av_core::abc_verify::{self, LoadedModule};
use ace_av_core::contract::{ExecOutcome, Value};
use ace_av_core::mir::{
    BlockId, CalleeRef, FnSig, MirBlock, MirConst, MirFieldDef, MirFunction, MirInstr, MirModule,
    MirSlot, MirType, RecordTypeRef, SlotId, SlotKind, Terminator, TypeIdx,
};
use ace_av_core::{execute_entry, mir_verify, CancelFlag, ExecLimits};
use ace_core::source::age_component::ComponentScenario;
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::{
    compile_age_package_event_program_with_node, compile_age_package_with_scenario,
    AgePackageCompilation,
};
use ace_core::source::packages::{fn_symbol, PackageModuleInput, PACKAGES_CAPABILITY};
use autographics_auto_driver::ac_asset::AssetProfile;
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};
use serde_json::{json, Value as Json};

use crate::lane::*;

struct AvGfxGuard;

impl Drop for AvGfxGuard {
    fn drop(&mut self) {
        let _ = ace_av_core::age_gfx::uninstall();
    }
}

fn app_modules(pairs: &[(String, String)]) -> Vec<PackageModuleInput> {
    pairs
        .iter()
        .map(|(id, source)| PackageModuleInput {
            package: "app".into(),
            version: "1.0.0".into(),
            id: id.clone(),
            source: source.clone(),
            provider: None,
        })
        .collect()
}

fn topdown_caps() -> Vec<String> {
    let mut caps: Vec<String> = vec![PACKAGES_CAPABILITY.into(), "ac.runtime.text.v1".into()];
    caps.extend(AssetProfile::Topdown.capabilities().iter().map(|s| s.to_string()));
    caps
}

fn compile_with_ops(sources: &Sources) -> Result<AgePackageCompilation, String> {
    let caps = topdown_caps();
    compile_age_package_with_scenario(
        &app_modules(&sources.pairs),
        "app::main",
        LegacyWidgetAlias::Reject,
        &caps,
        &ComponentScenario {
            instances: 2,
            ops: vec![],
        },
    )
    .map_err(|ds| {
        ds.iter()
            .map(|d| format!("{}: {}", d.code, d.message))
            .collect::<Vec<_>>()
            .join("; ")
    })
}

pub fn compile_checked(sources: &Sources) -> Result<(), String> {
    compile_with_ops(sources).map(|_| ())
}

fn fn_def(compiled: &AgePackageCompilation, fn_name: &str) -> Result<String, String> {
    if let Some(sym) = compiled.symbol_of(fn_name) {
        return Ok(format!("d_{sym}"));
    }
    let sym = fn_symbol("app", "main", fn_name, "app::main");
    Ok(format!("d_{sym}"))
}

fn ensure_type(mir: &mut MirModule, want: MirType) -> TypeIdx {
    if let Some(idx) = mir.types.iter().position(|t| *t == want) {
        return idx as TypeIdx;
    }
    let idx = mir.types.len() as TypeIdx;
    mir.types.push(want);
    idx
}

fn ensure_const(mir: &mut MirModule, want: MirConst) -> u32 {
    if let Some(idx) = mir.consts.iter().position(|c| *c == want) {
        return idx as u32;
    }
    let idx = mir.consts.len() as u32;
    mir.consts.push(want);
    idx
}

fn shift_slot(s: &mut SlotId, offset: SlotId) {
    *s += offset;
}

fn shift_instr_slots(instr: &mut MirInstr, offset: SlotId) {
    match instr {
        MirInstr::ForeignCall { dst, args, .. } => {
            shift_slot(dst, offset);
            for a in args {
                shift_slot(a, offset);
            }
        }
        MirInstr::SchedSpawn { args, dst, .. } => {
            for a in args {
                shift_slot(a, offset);
            }
            shift_slot(dst, offset);
        }
        MirInstr::SchedSend { handle, msg } => {
            shift_slot(handle, offset);
            shift_slot(msg, offset);
        }
        MirInstr::SchedAsk { handle, msg, dst } => {
            shift_slot(handle, offset);
            shift_slot(msg, offset);
            shift_slot(dst, offset);
        }
        MirInstr::SchedReply { value } => shift_slot(value, offset),
        MirInstr::SchedStop { handle } => shift_slot(handle, offset),
        MirInstr::SchedSleep { .. } => {}
        MirInstr::SchedAwait { future, dst } => {
            shift_slot(future, offset);
            shift_slot(dst, offset);
        }
        MirInstr::SchedFuture { closure, dst } => {
            shift_slot(closure, offset);
            shift_slot(dst, offset);
        }
        MirInstr::SchedDetach { future } => shift_slot(future, offset),
        MirInstr::SchedGo { args, .. } => {
            for a in args {
                shift_slot(a, offset);
            }
        }
        MirInstr::SchedRecv { dst }
        | MirInstr::SchedPort { dst }
        | MirInstr::SchedStopping { dst } => shift_slot(dst, offset),
        MirInstr::HostCall { arg, .. } => shift_slot(arg, offset),
        MirInstr::PlatformCall { dst, args, .. } | MirInstr::HttpCall { dst, args, .. } => {
            shift_slot(dst, offset);
            for a in args {
                shift_slot(a, offset);
            }
        }
        MirInstr::GlobalGet { dst, .. } | MirInstr::GlobalTake { dst, .. } => {
            shift_slot(dst, offset);
        }
        MirInstr::GlobalSet { dst, src, .. } => {
            shift_slot(dst, offset);
            shift_slot(src, offset);
        }
        MirInstr::Const { dst, .. } => shift_slot(dst, offset),
        MirInstr::Copy { dst, src }
        | MirInstr::Conv { dst, src }
        | MirInstr::Clone { dst, src }
        | MirInstr::Move { dst, src }
        | MirInstr::View { dst, src }
        | MirInstr::MutRef { dst, src }
        | MirInstr::StrToOwned { dst, view: src }
        | MirInstr::StrFromChar { dst, ch: src }
        | MirInstr::CharToCodepoint { dst, ch: src }
        | MirInstr::CharFromCodepoint { dst, code: src }
        | MirInstr::StrLen { dst, view: src }
        | MirInstr::StrLenBytes { dst, view: src }
        | MirInstr::StrTrim { dst, view: src }
        | MirInstr::StrUpper { dst, view: src }
        | MirInstr::StrLower { dst, view: src }
        | MirInstr::ListLen { dst, src }
        | MirInstr::ListCap { dst, src }
        | MirInstr::VariantDisc { dst, src }
        | MirInstr::VariantGuard { dst, src, .. }
        | MirInstr::VariantProject { dst, root: src, .. }
        | MirInstr::PlaceGet { dst, src }
        | MirInstr::DynPack { dst, src }
        | MirInstr::DynIs { dst, src, .. }
        | MirInstr::DynTake { dst, src, .. }
        | MirInstr::TextDisplay { dst, src }
        | MirInstr::FieldGet { dst, base: src, .. }
        | MirInstr::FieldMove { dst, root: src, .. } => {
            shift_slot(dst, offset);
            shift_slot(src, offset);
        }
        MirInstr::Bin { dst, lhs, rhs, .. }
        | MirInstr::StrCmp { dst, lhs, rhs, .. } => {
            shift_slot(dst, offset);
            shift_slot(lhs, offset);
            shift_slot(rhs, offset);
        }
        MirInstr::Un { dst, operand, .. } => {
            shift_slot(dst, offset);
            shift_slot(operand, offset);
        }
        MirInstr::Call { dst, args, .. } => {
            shift_slot(dst, offset);
            for a in args {
                shift_slot(a, offset);
            }
        }
        MirInstr::Trace { .. } => {}
        MirInstr::FieldSet { root, value, .. } => {
            shift_slot(root, offset);
            shift_slot(value, offset);
        }
        MirInstr::Aggregate { dst, operands, .. } => {
            shift_slot(dst, offset);
            for op in operands {
                shift_slot(op, offset);
            }
        }
        MirInstr::BorrowEnd { token } => shift_slot(token, offset),
        MirInstr::Drop { slot } => shift_slot(slot, offset),
        MirInstr::StrFind {
            dst,
            text,
            pattern,
            start,
        } => {
            shift_slot(dst, offset);
            shift_slot(text, offset);
            shift_slot(pattern, offset);
            shift_slot(start, offset);
        }
        MirInstr::StrCharAt { dst, view, index } => {
            shift_slot(dst, offset);
            shift_slot(view, offset);
            shift_slot(index, offset);
        }
        MirInstr::StrSlice {
            dst,
            view,
            start,
            end,
        } => {
            shift_slot(dst, offset);
            shift_slot(view, offset);
            shift_slot(start, offset);
            shift_slot(end, offset);
        }
        MirInstr::StrConcat { dst, lhs, rhs } => {
            shift_slot(dst, offset);
            shift_slot(lhs, offset);
            shift_slot(rhs, offset);
        }
        MirInstr::ListNew { dst, .. } | MirInstr::EnvGet { dst, .. } => shift_slot(dst, offset),
        MirInstr::ListGet { dst, base, index }
        | MirInstr::ListRemove {
            dst,
            root: base,
            index,
        }
        | MirInstr::ListFieldGet {
            dst, base, index, ..
        }
        | MirInstr::ListFieldView {
            dst, base, index, ..
        }
        | MirInstr::ListPlace { dst, base, index } => {
            shift_slot(dst, offset);
            shift_slot(base, offset);
            shift_slot(index, offset);
        }
        MirInstr::ListPush { root, value } | MirInstr::PlaceSet { place: root, value } => {
            shift_slot(root, offset);
            shift_slot(value, offset);
        }
        MirInstr::ListInsert { root, index, value }
        | MirInstr::ListSet { root, index, value }
        | MirInstr::ListFieldSet {
            root, index, value, ..
        } => {
            shift_slot(root, offset);
            shift_slot(index, offset);
            shift_slot(value, offset);
        }
        MirInstr::VariantPack { dst, payload, .. } => {
            shift_slot(dst, offset);
            if let Some(p) = payload {
                shift_slot(p, offset);
            }
        }
        MirInstr::VariantSwitch { root, payload, .. } => {
            shift_slot(root, offset);
            if let Some(p) = payload {
                shift_slot(p, offset);
            }
        }
        MirInstr::CreateClosure { dst, captures, .. } => {
            shift_slot(dst, offset);
            for cap in captures {
                shift_slot(&mut cap.src, offset);
            }
        }
        MirInstr::CallClosure { dst, closure, args } => {
            shift_slot(dst, offset);
            shift_slot(closure, offset);
            for a in args {
                shift_slot(a, offset);
            }
        }
        MirInstr::ObjectNew { dst, keys, vals } => {
            shift_slot(dst, offset);
            for k in keys {
                shift_slot(k, offset);
            }
            for v in vals {
                shift_slot(v, offset);
            }
        }
        MirInstr::ObjectGet { dst, obj, key, .. } => {
            shift_slot(dst, offset);
            shift_slot(obj, offset);
            shift_slot(key, offset);
        }
        MirInstr::ObjectSet { obj, key, value } => {
            shift_slot(obj, offset);
            shift_slot(key, offset);
            shift_slot(value, offset);
        }
    }
}

fn shift_term_slots(term: &mut Terminator, offset: SlotId) {
    match term {
        Terminator::Jump { .. } => {}
        Terminator::Branch { cond, .. } => shift_slot(cond, offset),
        Terminator::Return { value } => shift_slot(value, offset),
        Terminator::Invoke { message, .. } | Terminator::LangFail { message, .. } => {
            shift_slot(message, offset);
        }
        Terminator::Raise {
            message,
            destination,
            ..
        } => {
            shift_slot(message, offset);
            shift_slot(destination, offset);
        }
    }
}

fn shift_term_blocks(term: &mut Terminator, block_offset: BlockId) {
    match term {
        Terminator::Jump { target } | Terminator::Raise { target, .. } => {
            *target += block_offset;
        }
        Terminator::Branch { then, else_, .. } => {
            *then += block_offset;
            *else_ += block_offset;
        }
        Terminator::Invoke { normal, unwind, .. } => {
            *normal += block_offset;
            *unwind += block_offset;
        }
        Terminator::Return { .. } | Terminator::LangFail { .. } => {}
    }
}

fn collect_func_callees(f: &MirFunction, out: &mut Vec<u32>) {
    for b in &f.blocks {
        for instr in &b.instrs {
            match instr {
                MirInstr::Call {
                    callee: CalleeRef::Func(id),
                    ..
                }
                | MirInstr::CreateClosure {
                    callee: CalleeRef::Func(id),
                    ..
                } => out.push(*id),
                MirInstr::SchedSpawn { callee, .. } | MirInstr::SchedGo { callee, .. } => {
                    out.push(*callee);
                }
                _ => {}
            }
        }
    }
}

fn remap_func_callees(f: &mut MirFunction, old_to_new: &HashMap<u32, u32>) -> Result<(), String> {
    for b in &mut f.blocks {
        for instr in &mut b.instrs {
            match instr {
                MirInstr::Call {
                    callee: CalleeRef::Func(id),
                    ..
                }
                | MirInstr::CreateClosure {
                    callee: CalleeRef::Func(id),
                    ..
                } => {
                    *id = *old_to_new
                        .get(id)
                        .ok_or_else(|| format!("missing remapped func idx {id}"))?;
                }
                MirInstr::SchedSpawn { callee, .. } | MirInstr::SchedGo { callee, .. } => {
                    *callee = *old_to_new
                        .get(callee)
                        .ok_or_else(|| format!("missing remapped sched func idx {callee}"))?;
                }
                _ => {}
            }
        }
    }
    Ok(())
}

fn compile_wrapped_entry(
    base_mir: &MirModule,
    target_fn_name: &str,
    cell_indices: &[u32],
    field_names: &[String],
    seed_from_params: bool,
) -> Result<LoadedModule, String> {
    let mut mir = base_mir.clone();
    let target_idx = mir
        .funcs
        .iter()
        .position(|f| f.name == target_fn_name)
        .ok_or_else(|| format!("missing lowered function `{target_fn_name}`"))?;

    // Reachability prune: keep only `target_idx` (at index 0) and pure helpers it calls.
    let mut kept_old: Vec<u32> = Vec::new();
    let mut old_to_new: HashMap<u32, u32> = HashMap::new();
    let mut queue: VecDeque<u32> = VecDeque::new();
    old_to_new.insert(target_idx as u32, 0);
    kept_old.push(target_idx as u32);
    queue.push_back(target_idx as u32);
    while let Some(old_id) = queue.pop_front() {
        let mut callees = Vec::new();
        collect_func_callees(&mir.funcs[old_id as usize], &mut callees);
        for cid in callees {
            if !old_to_new.contains_key(&cid) {
                let new_id = kept_old.len() as u32;
                old_to_new.insert(cid, new_id);
                kept_old.push(cid);
                queue.push_back(cid);
            }
        }
    }

    let mut new_funcs: Vec<MirFunction> = Vec::with_capacity(kept_old.len());
    for (pos, old_id) in kept_old.iter().enumerate() {
        let mut func = mir.funcs[*old_id as usize].clone();
        remap_func_callees(&mut func, &old_to_new)?;
        if pos > 0 {
            for b in &func.blocks {
                for instr in &b.instrs {
                    if matches!(
                        instr,
                        MirInstr::GlobalGet { .. }
                            | MirInstr::GlobalSet { .. }
                            | MirInstr::GlobalTake { .. }
                    ) {
                        return Err(format!(
                            "helper `{}` unexpectedly accesses globals in `{target_fn_name}`",
                            func.name
                        ));
                    }
                }
            }
        }
        new_funcs.push(func);
    }
    mir.funcs = new_funcs;

    let _i32_ty = ensure_type(&mut mir, MirType::I32);
    let zero_const_idx = ensure_const(&mut mir, MirConst::I32(0));
    let field_tys: Vec<TypeIdx> = cell_indices
        .iter()
        .map(|&idx| mir.globals[idx as usize].ty)
        .collect();
    let rec_fields: Vec<MirFieldDef> = field_names
        .iter()
        .zip(&field_tys)
        .map(|(name, &ty)| MirFieldDef {
            name: name.clone(),
            ty,
        })
        .collect();
    let rec_ty_idx = ensure_type(
        &mut mir,
        MirType::Record(RecordTypeRef {
            owner_module: "av_state".into(),
            name: "AvNodeState".into(),
            fields: rec_fields,
        }),
    );
    let new_sig_idx = ensure_type(
        &mut mir,
        MirType::Fn(FnSig {
            params: if seed_from_params {
                field_tys.clone()
            } else {
                vec![]
            },
            result: rec_ty_idx,
        }),
    );

    let f = &mut mir.funcs[0];
    if f.slots.iter().any(|s| s.kind == SlotKind::Param) {
        return Err(format!(
            "target `{target_fn_name}` unexpectedly has Param slots"
        ));
    }

    let n = cell_indices.len();
    let param_count = if seed_from_params { n } else { 0 };
    let cell_base = param_count as SlotId;
    let orig_offset = (param_count + n) as SlotId;

    let mut new_slots = Vec::with_capacity(param_count + n + f.slots.len() + 1);
    if seed_from_params {
        for &ty in &field_tys {
            new_slots.push(MirSlot {
                kind: SlotKind::Param,
                ty,
                name: None,
            });
        }
    }
    for &ty in &field_tys {
        new_slots.push(MirSlot {
            kind: SlotKind::Local,
            ty,
            name: None,
        });
    }
    new_slots.extend(f.slots.iter().cloned());
    let rec_slot = new_slots.len() as SlotId;
    new_slots.push(MirSlot {
        kind: SlotKind::Temp,
        ty: rec_ty_idx,
        name: None,
    });

    let global_pos = |gidx: u32| -> Result<SlotId, String> {
        cell_indices
            .iter()
            .position(|&x| x == gidx)
            .map(|p| cell_base + p as SlotId)
            .ok_or_else(|| format!("untracked global index {gidx} in `{target_fn_name}`"))
    };

    for block in &mut f.blocks {
        let mut rewritten = Vec::with_capacity(block.instrs.len());
        for mut instr in std::mem::take(&mut block.instrs) {
            shift_instr_slots(&mut instr, orig_offset);
            match instr {
                MirInstr::GlobalGet { dst, global } => {
                    let cell_slot = global_pos(global)?;
                    rewritten.push(MirInstr::Copy {
                        dst,
                        src: cell_slot,
                    });
                }
                MirInstr::GlobalSet { dst, global, src } => {
                    let cell_slot = global_pos(global)?;
                    rewritten.push(MirInstr::Copy {
                        dst: cell_slot,
                        src,
                    });
                    rewritten.push(MirInstr::Const {
                        dst,
                        value: zero_const_idx,
                    });
                }
                MirInstr::GlobalTake { .. } => {
                    return Err(format!("GlobalTake unsupported in `{target_fn_name}`"));
                }
                other => rewritten.push(other),
            }
        }
        block.instrs = rewritten;
        shift_term_slots(&mut block.term, orig_offset);
        if matches!(block.term, Terminator::Return { .. }) {
            let operands: Vec<SlotId> = (0..n).map(|i| cell_base + i as SlotId).collect();
            block.instrs.push(MirInstr::Aggregate {
                dst: rec_slot,
                record_ty: rec_ty_idx,
                operands,
            });
            block.term = Terminator::Return { value: rec_slot };
        }
    }

    if seed_from_params {
        for block in &mut f.blocks {
            shift_term_blocks(&mut block.term, 1);
        }
        let copy_instrs: Vec<MirInstr> = (0..n)
            .map(|i| MirInstr::Copy {
                dst: cell_base + i as SlotId,
                src: i as SlotId,
            })
            .collect();
        let old_entry = f.entry;
        f.blocks.insert(
            0,
            MirBlock {
                instrs: copy_instrs,
                term: Terminator::Jump {
                    target: old_entry + 1,
                },
            },
        );
        f.entry = 0;
    }

    f.sig = new_sig_idx;
    f.slots = new_slots;
    f.spans.clear();

    mir.globals.clear();
    mir.init.clear();
    mir.entry = 0;
    if !mir.capabilities.iter().any(|c| c == "av.aggregates/1") {
        mir.capabilities.push("av.aggregates/1".to_string());
    }

    mir_verify::verify_mir(&mir)
        .map_err(|e| format!("verify wrapped MIR `{target_fn_name}`: {e:?}"))?;
    let wire = encode_abc(&mir)
        .map_err(|e| format!("encode wrapped `{target_fn_name}`: {e:?}"))?;
    let flat = wire.to_flat();
    let decoded = decode_abc(&flat)
        .map_err(|e| format!("decode wrapped `{target_fn_name}`: {e:?}"))?;
    abc_verify::verify_abc(decoded, &mir.owner)
        .map_err(|e| format!("admit wrapped `{target_fn_name}`: {e:?}"))
}

struct AvGuest {
    cells: Vec<Value>,
    fields: Vec<(String, String)>,
    handlers: BTreeMap<String, LoadedModule>,
}

impl AvGuest {
    fn open(pairs: &[(String, String)], entry: &str, node: &str) -> Result<Self, String> {
        let caps = topdown_caps();
        let prog = compile_age_package_event_program_with_node(
            &app_modules(pairs),
            &format!("app::{entry}"),
            LegacyWidgetAlias::Reject,
            &caps,
            None,
            false,
            Some(node),
        )
        .map_err(|ds| {
            ds.iter()
                .map(|d| format!("{}: {}", d.code, d.message))
                .collect::<Vec<_>>()
                .join("; ")
        })?;
        let init_id = "d___age_ev_init".to_string();
        let init_names = [init_id.clone()];
        let base_mir = ace_lowering::lower_checked_owned_with_init(
            &prog.checked,
            &init_id,
            0,
            &init_names,
        )
        .map_err(|e| format!("lower `{node}`: {e:?}"))?;

        let mut cell_indices = Vec::with_capacity(prog.cell_names.len());
        for name in &prog.cell_names {
            let idx = base_mir
                .globals
                .iter()
                .position(|g| &g.name == name)
                .ok_or_else(|| format!("event cell `{name}` missing from lowered globals"))?;
            cell_indices.push(idx as u32);
        }
        let field_names: Vec<String> = prog.fields.iter().map(|(n, _)| n.clone()).collect();

        let init_mod =
            compile_wrapped_entry(&base_mir, &init_id, &cell_indices, &field_names, false)?;
        let (outcome, _) =
            execute_entry(&init_mod, &ExecLimits::default(), &CancelFlag::new(false), &[]);
        let cells = match outcome {
            ExecOutcome::Success {
                value: Value::Record(rec),
                ..
            } => rec.fields.clone(),
            other => return Err(format!("init `{node}` failed: {other:?}")),
        };

        let mut handlers = BTreeMap::new();
        for h in &prog.handlers {
            let loaded = compile_wrapped_entry(
                &base_mir,
                &h.def_id,
                &cell_indices,
                &field_names,
                true,
            )?;
            handlers.insert(h.msg.clone(), loaded);
        }

        Ok(Self {
            cells,
            fields: prog.fields,
            handlers,
        })
    }

    fn dispatch(
        &mut self,
        msg: &str,
        host: Option<Box<dyn AgeGfxHost>>,
    ) -> Result<(), String> {
        let loaded = self
            .handlers
            .get(msg)
            .ok_or_else(|| format!("missing handler `{msg}`"))?;
        let _guard = if let Some(h) = host {
            let prev = ace_av_core::age_gfx::install(h);
            debug_assert!(prev.is_none(), "nested AGE graphics host registration");
            Some(AvGfxGuard)
        } else {
            None
        };
        let (outcome, _) = execute_entry(
            loaded,
            &ExecLimits::default(),
            &CancelFlag::new(false),
            &self.cells,
        );
        match outcome {
            ExecOutcome::Success {
                value: Value::Record(rec),
                ..
            } => {
                self.cells = rec.fields.clone();
                Ok(())
            }
            ExecOutcome::Infra(m) => Err(m),
            other => Err(format!("handler `{msg}` failed: {other:?}")),
        }
    }

    fn read_value(&self, field: &str) -> Result<&Value, String> {
        let pos = self
            .fields
            .iter()
            .position(|(n, _)| n == field)
            .ok_or_else(|| format!("unknown field `{field}`"))?;
        self.cells
            .get(pos)
            .ok_or_else(|| format!("missing cell {pos} for `{field}`"))
    }

    fn read_i32(&self, field: &str) -> Result<i32, String> {
        match self.read_value(field)? {
            Value::I32(v) => Ok(*v),
            other => Err(format!("field `{field}` expected i32, got {other:?}")),
        }
    }

    fn read_f32(&self, field: &str) -> Result<f32, String> {
        match self.read_value(field)? {
            Value::F32(v) => Ok(*v),
            other => Err(format!("field `{field}` expected f32, got {other:?}")),
        }
    }
}

struct Run {
    farm: AvGuest,
    farmer: AvGuest,
    field_views: Rc<RefCell<BTreeMap<usize, AvGuest>>>,
    state: Rc<RefCell<MeterState>>,
    hook_compiled: AgePackageCompilation,
    hook_session: AgeGfxSession,
}

pub struct AvLane {
    sources: Sources,
    project: PathBuf,
    initial_rows: Vec<HostRow>,
    instances: Vec<ace_core::source::age_package::CheckedSceneInstance>,
    run: Run,
}

impl AvLane {
    pub fn new(project: &Path) -> Result<Self, String> {
        let sources = Sources::load(project)?;
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, FARM_NODE)?;
        let instances = scene_instances(&desc)?;
        let run = Self::fresh(project, &sources, &initial_rows, &instances)?;
        Ok(Self {
            sources,
            project: project.to_path_buf(),
            initial_rows,
            instances,
            run,
        })
    }

    fn fresh(
        project: &Path,
        sources: &Sources,
        rows: &[HostRow],
        instances: &[ace_core::source::age_package::CheckedSceneInstance],
    ) -> Result<Run, String> {
        let farm = AvGuest::open(&sources.pairs, "main", FARM_NODE)?;
        let farmer = AvGuest::open(&subset_pairs(sources, &["farmer"]), "farmer", FARMER_NODE)?;
        let mut fv_map = BTreeMap::new();
        for inst in instances {
            if inst.target_node == FIELD_VIEW_NODE {
                let g = AvGuest::open(
                    &subset_pairs(sources, &["field_view"]),
                    "field_view",
                    FIELD_VIEW_NODE,
                )?;
                fv_map.insert(inst.row_ordinal as usize, g);
            }
        }
        let field_views = Rc::new(RefCell::new(fv_map));
        let state = Rc::new(RefCell::new(MeterState::new(
            rows.to_vec(),
            project,
            instances.to_vec(),
        )));
        let sink_src = Rc::clone(&field_views);
        state.borrow_mut().msg_sink = Some(Box::new(move |row, msg| {
            let mut map = sink_src.borrow_mut();
            let guest = map
                .get_mut(&row)
                .ok_or_else(|| format!("no mounted AV FieldView guest for row {row}"))?;
            guest.dispatch(msg, None)
        }));
        let hook_compiled = compile_with_ops(sources)?;
        let hook_gfx = Rc::new(RefCell::new(NeutralGfxHost::new(rows.to_vec(), project)));
        let hook_session = AgeGfxSession::new(Box::new(HookGfxHost(hook_gfx)));
        Ok(Run {
            farm,
            farmer,
            field_views,
            state,
            hook_compiled,
            hook_session,
        })
    }
}

struct HookGfxHost(Rc<RefCell<NeutralGfxHost>>);

impl AgeGfxHost for HookGfxHost {
    fn dispatch(
        &mut self,
        symbol: &str,
        args: &[Value],
    ) -> Result<ace_av::age_gfx::AgeGfxReturn, ace_av::age_gfx::AgeGfxFault> {
        self.0.borrow_mut().dispatch(symbol, args)
    }
    fn dispatch_with_ctx(
        &mut self,
        symbol: &str,
        args: &[Value],
        ctx: &ace_av::age_gfx::AgeGfxCall<'_>,
    ) -> Result<ace_av::age_gfx::AgeGfxReturn, ace_av::age_gfx::AgeGfxFault> {
        self.0.borrow_mut().dispatch_with_ctx(symbol, args, ctx)
    }
}

impl Lane for AvLane {
    fn backend(&self) -> &'static str {
        "av"
    }

    fn identity(&self) -> String {
        self.run.hook_compiled.identity().input_hash
    }

    fn rows(&self) -> Vec<HostRow> {
        self.initial_rows.clone()
    }

    fn atlas_bytes(&mut self) -> Result<i32, String> {
        let sym = fn_def(&self.run.hook_compiled, "load_atlas")?;
        self.run.hook_session.begin_tick();
        match self
            .run
            .hook_session
            .run_def(&self.run.hook_compiled.checked, &sym)?
        {
            Value::I32(n) => Ok(n),
            other => Err(format!("load_atlas returned {other:?}")),
        }
    }

    fn tick(&mut self, input: TickInput) -> Result<TickObs, String> {
        {
            let mut st = self.run.state.borrow_mut();
            st.begin_tick();
            st.neutral
                .set_input(input.space, input.x, input.y, input.pressed);
            st.neutral.set_dt(input.dt);
        }
        self.run.farmer.dispatch(
            "Life.Tick",
            Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
        )?;
        let farmer_credits = self.run.state.borrow().credits_used;
        {
            self.run.state.borrow_mut().begin_callback();
        }
        self.run.farm.dispatch(
            "Life.Tick",
            Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
        )?;
        let farm_credits = self.run.state.borrow().credits_used;
        let state = self.state()?;
        Ok(TickObs {
            gfx: Rc::new(RefCell::new(self.run.state.borrow().neutral.clone())),
            farmer_credits,
            farm_credits,
            state,
        })
    }

    fn sample_edge(&mut self, pressed: bool) -> Result<bool, String> {
        {
            let mut st = self.run.state.borrow_mut();
            st.begin_callback();
            st.neutral.set_input(2, 0.0, 0.0, pressed);
        }
        self.run.farmer.dispatch(
            "SampleEdge",
            Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
        )?;
        Ok(self.run.farmer.read_i32("interact_edge")? != 0)
    }

    fn clear_latch(&mut self) -> Result<(), String> {
        self.run.farmer.dispatch("ClearLatch", None)
    }

    fn interact(&mut self) -> Result<i32, String> {
        let facing = self.run.farmer.read_i32("facing")?;
        let msg = match facing {
            1 => "InteractE",
            2 => "InteractN",
            3 => "InteractW",
            _ => "InteractS",
        };
        {
            self.run.state.borrow_mut().begin_callback();
        }
        self.run.farm.dispatch(
            msg,
            Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
        )?;
        self.run.farm.read_i32("last_status")
    }

    fn state(&self) -> Result<FarmingState, String> {
        let fvs = self.run.field_views.borrow();
        let fa = fvs
            .get(&FIELD_A_ROW)
            .ok_or("field_a guest missing")?
            .read_i32("visual_frame")?;
        let fb = fvs
            .get(&FIELD_B_ROW)
            .ok_or("field_b guest missing")?
            .read_i32("visual_frame")?;
        let pos = self
            .run
            .state
            .borrow()
            .neutral
            .row(PLAYER_ROW)
            .ok_or("missing player row")?
            .world;
        Ok(FarmingState {
            seed: self.run.farm.read_i32("seed")?,
            harvested: self.run.farm.read_i32("harvested")?,
            phase_a: self.run.farm.read_i32("phase_a")?,
            age_a: self.run.farm.read_f32("age_a")?,
            phase_b: self.run.farm.read_i32("phase_b")?,
            age_b: self.run.farm.read_f32("age_b")?,
            hud_tens: self.run.farm.read_i32("hud_tens")?,
            hud_ones: self.run.farm.read_i32("hud_ones")?,
            last_status: self.run.farm.read_i32("last_status")?,
            facing: self.run.farmer.read_i32("facing")?,
            frame_y: self.run.farmer.read_i32("frame_y")?,
            target_row: self.run.farmer.read_i32("target_row")?,
            edge_prev: self.run.farmer.read_i32("edge_prev")?,
            interact_edge: self.run.farmer.read_i32("interact_edge")?,
            field_a_frame: fa,
            field_b_frame: fb,
            player_pos: pos,
        })
    }

    fn load_candidate(&mut self, cand: &LoadCandidate) -> Result<i32, String> {
        let steps: [(&str, i32, f32, f32); 6] = [
            ("LoadStageVer", cand.version, 0.0, 0.0),
            ("LoadStageSeed", cand.seed, 0.0, 0.0),
            ("LoadStageHarv", cand.harvested, 0.0, 0.0),
            ("LoadStageFieldA", cand.phase_a, cand.age_a, 0.0),
            ("LoadStageFieldB", cand.phase_b, cand.age_b, 0.0),
            ("LoadStagePos", 0, cand.player_pos[0], cand.player_pos[1]),
        ];
        for (msg, sp, x, y) in steps {
            {
                let mut st = self.run.state.borrow_mut();
                st.begin_callback();
                st.neutral.set_input(sp, x, y, false);
            }
            self.run.farm.dispatch(
                msg,
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )?;
        }
        {
            self.run.state.borrow_mut().begin_callback();
        }
        self.run.farm.dispatch(
            "LoadCommit",
            Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
        )?;
        let status = self.run.farm.read_i32("last_status")?;
        if status != 10 {
            return Err(format!("save.validate-refused: code={status}"));
        }
        self.clear_latch()?;
        Ok(status)
    }

    fn reset(&mut self) -> Result<(), String> {
        self.run.hook_session.stop();
        self.run = Self::fresh(&self.project, &self.sources, &self.initial_rows, &self.instances)?;
        Ok(())
    }

    fn language_refusal(&self, sources: &Sources) -> Result<Json, String> {
        stale_token_refusal(sources, compile_checked)
    }

    fn controls(&mut self) -> Result<Json, String> {
        let rows = self.initial_rows.clone();
        let project = self.project.clone();
        let checked = self.run.hook_compiled.checked.clone();
        let peek_sym = fn_def(&self.run.hook_compiled, "peek")?;
        let sweep_sym = fn_def(&self.run.hook_compiled, "sweep_only")?;
        let stale_handle_sym = fn_def(&self.run.hook_compiled, "frame_after_despawn")?;
        let load_atlas_sym = fn_def(&self.run.hook_compiled, "load_atlas")?;
        let load_missing_sym = fn_def(&self.run.hook_compiled, "load_missing")?;

        let fresh = || -> (AgeGfxSession, Rc<RefCell<NeutralGfxHost>>) {
            let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), &project)));
            let session = AgeGfxSession::new(Box::new(HookGfxHost(Rc::clone(&gfx))));
            (session, gfx)
        };

        // 1. 32-credit budget + 33rd sticky refusal + begin_tick reset
        let obs = self.tick(TickInput { x: 1.0, ..Default::default() })?;
        let c_tick = obs.farmer_credits;
        let err_33 = self
            .run
            .farmer
            .dispatch(
                "Life.Tick",
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )
            .err()
            .ok_or("33rd credit must refuse")?;
        let err_sticky = self
            .run
            .farmer
            .dispatch(
                "SampleEdge",
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )
            .err()
            .ok_or("sticky follow-up must refuse")?;
        let tripped = self.run.state.borrow().budget_tripped;
        self.run.state.borrow_mut().begin_callback();
        let _ok = self.sample_edge(false)?;
        let c_reset = self.run.state.borrow().credits_used;

        // 2. Fault-33 stale render handle
        let err_fault33 = {
            let (mut s, _) = fresh();
            s.begin_tick();
            s.run_def(&checked, &stale_handle_sym)
                .err()
                .ok_or("frame_after_despawn must refuse")?
        };

        // 3. Fault-13 stale query token across callback & tick
        let (err_fault13_cb, err_fault13_tick) = {
            let (mut s, host) = fresh();
            host.borrow_mut().set_dt(DT);
            s.begin_tick();
            s.run_def(&checked, &sweep_sym)?;
            let held = host.borrow().query_book().ok_or("missing query book")?;
            s.run_def(&checked, &peek_sym)?;
            let e_cb = host
                .borrow()
                .resolve_query_token(held)
                .err()
                .ok_or("fault13 cb must refuse")?;
            s.begin_tick();
            s.run_def(&checked, &peek_sym)?;
            let e_tk = host
                .borrow()
                .resolve_query_token(held)
                .err()
                .ok_or("fault13 tick must refuse")?;
            (
                format!("{}: {}", e_cb.code, e_cb.message),
                format!("{}: {}", e_tk.code, e_tk.message),
            )
        };

        // 4. Asset identity + stopped session refusal
        let (atlas_len, err_missing) = {
            let (mut s, _) = fresh();
            s.begin_tick();
            let len = match s.run_def(&checked, &load_atlas_sym)? {
                Value::I32(n) => n,
                other => return Err(format!("load_atlas: {other:?}")),
            };
            let em = s
                .run_def(&checked, &load_missing_sym)
                .err()
                .ok_or("load_missing must refuse")?;
            (len, em)
        };
        let err_stopped = {
            let (mut s, _) = fresh();
            s.stop();
            s.run_def(&checked, &peek_sym)
                .err()
                .ok_or("stopped session must refuse")?
        };

        // 5. Negative-axis sweep
        let negative_axis = {
            let mut out = serde_json::Map::new();
            for hook in ["neg_axis_x", "neg_axis_y"] {
                let sym = fn_def(&self.run.hook_compiled, hook)?;
                let (mut s, host) = fresh();
                host.borrow_mut().set_dt(DT);
                s.begin_tick();
                match s.run_def(&checked, &sym)? {
                    Value::I32(n) => {
                        out.insert(hook.to_string(), json!(n));
                    }
                    other => return Err(format!("{hook}: {other:?}")),
                }
            }
            Json::Object(out)
        };

        // 6. instance.dispatch negative controls
        let mut negatives = Vec::new();
        for (msg, code) in [
            ("BadNonInstance", "not-an-instance"),
            ("BadOob", "bad-instance"),
            ("BadMsg", "bad-message"),
        ] {
            self.run.state.borrow_mut().begin_callback();
            let err = self
                .run
                .farm
                .dispatch(
                    msg,
                    Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
                )
                .err()
                .ok_or_else(|| format!("{msg} must refuse"))?;
            let matched = err.contains(code);
            negatives.push(json!({"message": msg, "expected": code, "error": err, "matched": matched}));
        }

        // 7. 20 consecutive fresh Runs
        let mut first_traj: Option<Vec<[f32; 2]>> = None;
        for run in 1..=20u32 {
            self.reset()?;
            let mut traj = Vec::with_capacity(4);
            for _ in 0..4 {
                let obs = self.tick(TickInput { x: 1.0, ..Default::default() })?;
                traj.push(obs.state.player_pos);
            }
            if let Some(ref base) = first_traj {
                if base != &traj {
                    return Err(format!("run {run}: trajectory diverged"));
                }
            } else {
                first_traj = Some(traj);
            }
        }
        self.reset()?;

        Ok(json!({
            "ok": true,
            "backend": "av",
            "budget": {
                "tick_credits": c_tick,
                "err_33": err_33,
                "err_sticky": err_sticky,
                "tripped": tripped,
                "reset_callback_credits": c_reset
            },
            "fault33": err_fault33,
            "fault13_callback": err_fault13_cb,
            "fault13_tick": err_fault13_tick,
            "asset": { "atlas_bytes": atlas_len, "missing_error": err_missing },
            "stopped_session_error": err_stopped,
            "negative_axis": negative_axis,
            "dispatch_negatives": negatives,
            "runs_20": { "count": 20, "all_deterministic": true, "trajectory": first_traj }
        }))
    }
}
