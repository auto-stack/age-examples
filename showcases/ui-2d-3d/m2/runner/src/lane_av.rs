//! Stateful AV lane for showcases/ui-2d-3d/m2.

use std::{
    cell::RefCell,
    collections::{BTreeMap, HashMap, VecDeque},
    path::{Path, PathBuf},
    rc::Rc,
};

use ace_av::age_gfx::AgeGfxHost;
use ace_av_core::abc::{decode_abc, encode_abc};
use ace_av_core::abc_verify::{self, LoadedModule};
use ace_av_core::contract::{ExecOutcome, Value};
use ace_av_core::mir::{
    BlockId, CalleeRef, FnSig, MirBlock, MirConst, MirFieldDef, MirFunction, MirInstr, MirModule,
    MirSlot, MirType, RecordTypeRef, SlotId, SlotKind, Terminator, TypeIdx,
};
use ace_av_core::{execute_entry, mir_verify, CancelFlag, ExecLimits};
use ace_core::source::age_h0::LegacyWidgetAlias;
use ace_core::source::age_package::compile_age_package_event_program_with_node;
use ace_core::source::packages::{PackageModuleInput, PACKAGES_CAPABILITY};
use autographics_auto_driver::ac_asset::AssetProfile;
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};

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
            for a in args { shift_slot(a, offset); }
        }
        MirInstr::HostCall { arg, .. } => shift_slot(arg, offset),
        MirInstr::GlobalGet { dst, .. } | MirInstr::GlobalTake { dst, .. } => shift_slot(dst, offset),
        MirInstr::GlobalSet { dst, src, .. } => { shift_slot(dst, offset); shift_slot(src, offset); }
        MirInstr::Const { dst, .. } => shift_slot(dst, offset),
        MirInstr::Copy { dst, src } | MirInstr::Conv { dst, src } | MirInstr::Clone { dst, src }
        | MirInstr::Move { dst, src } | MirInstr::View { dst, src } | MirInstr::MutRef { dst, src }
        | MirInstr::TextDisplay { dst, src } | MirInstr::FieldGet { dst, base: src, .. }
        | MirInstr::FieldMove { dst, root: src, .. } => { shift_slot(dst, offset); shift_slot(src, offset); }
        MirInstr::Bin { dst, lhs, rhs, .. } | MirInstr::StrCmp { dst, lhs, rhs, .. } => {
            shift_slot(dst, offset); shift_slot(lhs, offset); shift_slot(rhs, offset);
        }
        MirInstr::Un { dst, operand, .. } => { shift_slot(dst, offset); shift_slot(operand, offset); }
        MirInstr::Call { dst, args, .. } => { shift_slot(dst, offset); for a in args { shift_slot(a, offset); } }
        MirInstr::Aggregate { dst, operands, .. } => { shift_slot(dst, offset); for op in operands { shift_slot(op, offset); } }
        MirInstr::BorrowEnd { token } => shift_slot(token, offset),
        MirInstr::Drop { slot } => shift_slot(slot, offset),
        _ => {}
    }
}

fn shift_term_slots(term: &mut Terminator, offset: SlotId) {
    match term {
        Terminator::Jump { .. } => {}
        Terminator::Branch { cond, .. } => shift_slot(cond, offset),
        Terminator::Return { value } => shift_slot(value, offset),
        Terminator::Invoke { message, .. } | Terminator::LangFail { message, .. } => shift_slot(message, offset),
        Terminator::Raise { message, destination, .. } => { shift_slot(message, offset); shift_slot(destination, offset); }
    }
}

fn shift_term_blocks(term: &mut Terminator, block_offset: BlockId) {
    match term {
        Terminator::Jump { target } | Terminator::Raise { target, .. } => *target += block_offset,
        Terminator::Branch { then, else_, .. } => { *then += block_offset; *else_ += block_offset; }
        Terminator::Invoke { normal, unwind, .. } => { *normal += block_offset; *unwind += block_offset; }
        Terminator::Return { .. } | Terminator::LangFail { .. } => {}
    }
}

fn compile_wrapped_entry(
    base_mir: &MirModule,
    target_fn_name: &str,
    cell_indices: &[u32],
    field_names: &[String],
    seed_from_params: bool,
) -> Result<LoadedModule, String> {
    let mut mir = base_mir.clone();
    let target_idx = mir.funcs.iter().position(|f| f.name == target_fn_name)
        .ok_or_else(|| format!("missing `{target_fn_name}`"))?;
    let mut kept_old = Vec::new();
    let mut old_to_new = HashMap::new();
    let mut queue = VecDeque::new();
    old_to_new.insert(target_idx as u32, 0);
    kept_old.push(target_idx as u32);
    queue.push_back(target_idx as u32);
    while let Some(old_id) = queue.pop_front() {
        for b in &mir.funcs[old_id as usize].blocks {
            for instr in &b.instrs {
                if let MirInstr::Call { callee: CalleeRef::Func(cid), .. } = instr {
                    if !old_to_new.contains_key(cid) {
                        let new_id = kept_old.len() as u32;
                        old_to_new.insert(*cid, new_id);
                        kept_old.push(*cid);
                        queue.push_back(*cid);
                    }
                }
            }
        }
    }
    let mut new_funcs = Vec::with_capacity(kept_old.len());
    for old_id in &kept_old {
        let mut func = mir.funcs[*old_id as usize].clone();
        for b in &mut func.blocks {
            for instr in &mut b.instrs {
                if let MirInstr::Call { callee: CalleeRef::Func(id), .. } = instr {
                    *id = old_to_new[id];
                }
            }
        }
        new_funcs.push(func);
    }
    mir.funcs = new_funcs;

    let _i32_ty = ensure_type(&mut mir, MirType::I32);
    let zero_const_idx = ensure_const(&mut mir, MirConst::I32(0));
    let field_tys: Vec<TypeIdx> = cell_indices.iter().map(|&idx| mir.globals[idx as usize].ty).collect();
    let rec_fields: Vec<MirFieldDef> = field_names.iter().zip(&field_tys)
        .map(|(name, &ty)| MirFieldDef { name: name.clone(), ty }).collect();
    let rec_ty_idx = ensure_type(&mut mir, MirType::Record(RecordTypeRef {
        owner_module: "av_state".into(), name: "AvNodeState".into(), fields: rec_fields,
    }));
    let new_sig_idx = ensure_type(&mut mir, MirType::Fn(FnSig {
        params: if seed_from_params { field_tys.clone() } else { vec![] },
        result: rec_ty_idx,
    }));

    let f = &mut mir.funcs[0];
    let n = cell_indices.len();
    let param_count = if seed_from_params { n } else { 0 };
    let cell_base = param_count as SlotId;
    let orig_offset = (param_count + n) as SlotId;
    let mut new_slots = Vec::with_capacity(param_count + n + f.slots.len() + 1);
    if seed_from_params {
        for &ty in &field_tys { new_slots.push(MirSlot { kind: SlotKind::Param, ty, name: None }); }
    }
    for &ty in &field_tys { new_slots.push(MirSlot { kind: SlotKind::Local, ty, name: None }); }
    new_slots.extend(f.slots.iter().cloned());
    let rec_slot = new_slots.len() as SlotId;
    new_slots.push(MirSlot { kind: SlotKind::Temp, ty: rec_ty_idx, name: None });

    let global_pos = |gidx: u32| -> Result<SlotId, String> {
        cell_indices.iter().position(|&x| x == gidx).map(|p| cell_base + p as SlotId)
            .ok_or_else(|| format!("untracked global {gidx}"))
    };
    for block in &mut f.blocks {
        let mut rewritten = Vec::with_capacity(block.instrs.len());
        for mut instr in std::mem::take(&mut block.instrs) {
            shift_instr_slots(&mut instr, orig_offset);
            match instr {
                MirInstr::GlobalGet { dst, global } => {
                    rewritten.push(MirInstr::Copy { dst, src: global_pos(global)? });
                }
                MirInstr::GlobalSet { dst, global, src } => {
                    rewritten.push(MirInstr::Copy { dst: global_pos(global)?, src });
                    rewritten.push(MirInstr::Const { dst, value: zero_const_idx });
                }
                other => rewritten.push(other),
            }
        }
        block.instrs = rewritten;
        shift_term_slots(&mut block.term, orig_offset);
        if matches!(block.term, Terminator::Return { .. }) {
            let operands: Vec<SlotId> = (0..n).map(|i| cell_base + i as SlotId).collect();
            block.instrs.push(MirInstr::Aggregate { dst: rec_slot, record_ty: rec_ty_idx, operands });
            block.term = Terminator::Return { value: rec_slot };
        }
    }
    if seed_from_params {
        for block in &mut f.blocks { shift_term_blocks(&mut block.term, 1); }
        let copy_instrs: Vec<MirInstr> = (0..n).map(|i| MirInstr::Copy { dst: cell_base + i as SlotId, src: i as SlotId }).collect();
        let old_entry = f.entry;
        f.blocks.insert(0, MirBlock { instrs: copy_instrs, term: Terminator::Jump { target: old_entry + 1 } });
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
    mir_verify::verify_mir(&mir).map_err(|e| format!("verify `{target_fn_name}`: {e:?}"))?;
    let wire = encode_abc(&mir).map_err(|e| format!("encode `{target_fn_name}`: {e:?}"))?;
    let decoded = decode_abc(&wire.to_flat()).map_err(|e| format!("decode `{target_fn_name}`: {e:?}"))?;
    abc_verify::verify_abc(decoded, &mir.owner).map_err(|e| format!("admit `{target_fn_name}`: {e:?}"))
}

struct AvGuest {
    cells: Vec<Value>,
    fields: Vec<(String, String)>,
    seed_mod: LoadedModule,
    handlers: BTreeMap<String, LoadedModule>,
}

impl AvGuest {
    fn open(pairs: &[(String, String)], entry: &str, node: &str) -> Result<Self, String> {
        let caps = topdown_caps();
        let prog = compile_age_package_event_program_with_node(
            &app_modules(pairs), &format!("app::{entry}"), LegacyWidgetAlias::Reject, &caps, None, false, Some(node),
        ).map_err(|ds| ds.iter().map(|d| format!("{}: {}", d.code, d.message)).collect::<Vec<_>>().join("; "))?;
        let init_id = "d___age_ev_init".to_string();
        let init_names = [init_id.clone()];
        let base_mir = ace_lowering::lower_checked_owned_with_init(&prog.checked, &init_id, 0, &init_names)
            .map_err(|e| format!("lower `{node}`: {e:?}"))?;
        let cell_indices: Vec<u32> = prog.cell_names.iter()
            .map(|sym| base_mir.globals.iter().position(|g| g.name == *sym).map(|i| i as u32)
                .ok_or_else(|| format!("missing global `{sym}`")))
            .collect::<Result<_, _>>()?;
        let field_names: Vec<String> = prog.fields.iter().map(|(n, _)| n.clone()).collect();
        let seed_mod = compile_wrapped_entry(&base_mir, &init_id, &cell_indices, &field_names, false)?;
        let (seed_out, _) = execute_entry(&seed_mod, &ExecLimits::default(), &CancelFlag::new(false), &[]);
        let cells = match seed_out {
            ExecOutcome::Success { value: Value::Record(rec), .. } => rec.fields.clone(),
            other => return Err(format!("seed `{node}` failed: {other:?}")),
        };
        let mut handlers = BTreeMap::new();
        for h in &prog.handlers {
            let m = compile_wrapped_entry(&base_mir, &h.def_id, &cell_indices, &field_names, true)?;
            handlers.insert(h.msg.clone(), m);
        }
        Ok(Self { cells, fields: prog.fields, seed_mod, handlers })
    }

    fn reset_state(&mut self) -> Result<(), String> {
        let (seed_out, _) = execute_entry(&self.seed_mod, &ExecLimits::default(), &CancelFlag::new(false), &[]);
        self.cells = match seed_out {
            ExecOutcome::Success { value: Value::Record(rec), .. } => rec.fields.clone(),
            other => return Err(format!("reset failed: {other:?}")),
        };
        Ok(())
    }

    fn dispatch(&mut self, msg: &str, host: Option<Box<dyn AgeGfxHost>>) -> Result<(), String> {
        let module = self.handlers.get(msg).ok_or_else(|| format!("unknown handler `{msg}`"))?;
        let _guard = if let Some(h) = host {
            let _prev = ace_av_core::age_gfx::install(h);
            Some(AvGfxGuard)
        } else {
            None
        };
        let (out, _) = execute_entry(module, &ExecLimits::default(), &CancelFlag::new(false), &self.cells);
        self.cells = match out {
            ExecOutcome::Success { value: Value::Record(rec), .. } => rec.fields.clone(),
            ExecOutcome::Infra(m) => return Err(m),
            other => return Err(format!("`{msg}` failed: {other:?}")),
        };
        Ok(())
    }

    fn read_i32(&self, name: &str) -> Result<i32, String> {
        let idx = self.fields.iter().position(|(n, _)| n == name).ok_or_else(|| format!("missing `{name}`"))?;
        match &self.cells[idx] { Value::I32(v) => Ok(*v), other => Err(format!("{name}: {other:?}")) }
    }

    fn read_f32(&self, name: &str) -> Result<f32, String> {
        let idx = self.fields.iter().position(|(n, _)| n == name).ok_or_else(|| format!("missing `{name}`"))?;
        match &self.cells[idx] { Value::F32(v) => Ok(*v), other => Err(format!("{name}: {other:?}")) }
    }
}

pub struct AvLane {
    project: PathBuf,
    sources: Sources,
    initial_rows: Vec<HostRow>,
    root: AvGuest,
    probes: Rc<RefCell<BTreeMap<usize, AvGuest>>>,
    gfx: Rc<RefCell<NeutralGfxHost>>,
}

impl AvLane {
    pub fn new(project: &Path) -> Result<Self, String> {
        let sources = Sources::load(project)?;
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, ROOT_NODE)?;
        let root = AvGuest::open(&sources.pairs, "main", ROOT_NODE)?;
        let probe_src = subset_pairs(&sources, &["probe"]);
        let mut probes = BTreeMap::new();
        probes.insert(PROBE_A_ROW, AvGuest::open(&probe_src, "probe", PROBE_NODE)?);
        probes.insert(PROBE_B_ROW, AvGuest::open(&probe_src, "probe", PROBE_NODE)?);
        let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(initial_rows.clone(), project)));
        Ok(Self { project: project.to_path_buf(), sources, initial_rows, root, probes: Rc::new(RefCell::new(probes)), gfx })
    }

    fn make_host(&self) -> ForwardingHost {
        let probes = Rc::clone(&self.probes);
        let gfx = (*self.gfx).borrow().clone();
        ForwardingHost {
            inner: gfx,
            on_dispatch: Box::new(move |row, msg| {
                let mut map = probes.borrow_mut();
                let target = map.get_mut(&(row as usize))
                    .ok_or_else(|| ace_av::age_gfx::AgeGfxFault::new("bad-instance", format!("row {row}")))?;
                target.dispatch(msg, None).map_err(|e| ace_av::age_gfx::AgeGfxFault::new("dispatch", e))
            }),
        }
    }
}

impl Lane for AvLane {
    fn backend(&self) -> &'static str { "av" }
    fn identity(&self) -> String { self.sources.digest() }
    fn rows(&self) -> Vec<HostRow> { self.initial_rows.clone() }
    fn send_msg(&mut self, msg: &str) -> Result<(), String> { self.root.dispatch(msg, Some(Box::new(self.make_host()))) }
    fn start(&mut self) -> Result<(), String> { self.root.dispatch("Life.Start", Some(Box::new(self.make_host()))) }
    fn tick(&mut self, dt: f32) -> Result<(), String> {
        let mut host = self.make_host();
        host.inner.set_dt(dt);
        self.root.dispatch("Life.Tick", Some(Box::new(host)))
    }
    fn state(&self) -> Result<ShowcaseState, String> {
        let probes = self.probes.borrow();
        let a = probes.get(&PROBE_A_ROW).ok_or("missing probe_a")?.read_i32("hits")?;
        let b = probes.get(&PROBE_B_ROW).ok_or("missing probe_b")?.read_i32("hits")?;
        let r = &self.root;
        Ok(ShowcaseState {
            starts: r.read_i32("starts")?,
            ticks: r.read_i32("ticks")?,
            frames: r.read_i32("frames")?,
            crop_phase: r.read_i32("crop_phase")?,
            crop_age: r.read_f32("crop_age")?,
            light_energy: r.read_f32("light_energy")?,
            shadow_on: r.read_i32("shadow_on")?,
            clip_t: r.read_f32("clip_t")?,
            focus_target: r.read_i32("focus_target")?,
            last_status: r.read_i32("last_status")?,
            probe_a_hits: a,
            probe_b_hits: b,
        })
    }
    fn reset(&mut self) -> Result<(), String> {
        self.root.reset_state()?;
        for p in self.probes.borrow_mut().values_mut() { p.reset_state()?; }
        self.gfx = Rc::new(RefCell::new(NeutralGfxHost::new(self.initial_rows.clone(), &self.project)));
        Ok(())
    }
}
