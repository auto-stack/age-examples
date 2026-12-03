//! AV lane: `compile_age_package_with_scenario` + `AgeGfxSession` + `NeutralGfxHost`.
//!
//! The AV session meters credits and carries fault-13/33 itself. The host
//! wrapper only adds the `age.instance.dispatch.v1` branch: it validates the
//! (row, message) pair against the checked scene instances and records it. AV
//! has no model state that survives a callback (every `run_def` replays its
//! scenario from the initial state; only the host-owned world persists), so
//! `lantern_hits` materialises the Lanterns' state by replaying the recorded
//! deliveries through their real handler in a `ForNode target Send` scenario.

use std::{cell::RefCell, path::{Path, PathBuf}, rc::Rc};

use ace_av::age_gfx::{AgeGfxFault, AgeGfxHost, AgeGfxReturn, AgeGfxSession};
use ace_av_core::contract::Value;
use ace_core::source::age_component::{ComponentScenario, ScenarioOp};
use ace_core::source::age_package::AgePackageCompilation;
use ace_core::source::age_resources::INSTANCE_DISPATCH_SYMBOL;
use serde_json::{json, Value as Json};
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};

use crate::{lane::*, PLAYER_ROW};

fn compile_with_ops(
    modules: &[ace_core::source::packages::PackageModuleInput],
    ops: Vec<ScenarioOp>,
) -> Result<AgePackageCompilation, String> {
    ace_core::source::age_package::compile_age_package_with_scenario(
        modules,
        "topdown2d::main",
        ace_core::source::age_h0::LegacyWidgetAlias::Reject,
        &[ace_core::source::packages::PACKAGES_CAPABILITY.to_string()],
        &ComponentScenario { instances: 2, ops },
    )
    .map_err(|ds| {
        ds.iter()
            .map(|d| format!("{}: {}", d.code, d.message))
            .collect::<Vec<_>>()
            .join("; ")
    })
}

pub fn compile_checked(sources: &Sources) -> Result<(), String> {
    compile_with_ops(&sources.modules(), vec![]).map(|_| ())
}

fn find_components(compiled: &AgePackageCompilation) -> Result<(usize, usize), String> {
    let mut scene_idx = None;
    let mut target_idx = None;
    for (idx, comp) in compiled.description.components.iter().enumerate() {
        if comp.name == SCENE_NODE {
            scene_idx = Some(idx);
        } else if comp.name == TARGET_NODE {
            target_idx = Some(idx);
        }
    }
    match (scene_idx, target_idx) {
        (Some(s), Some(t)) => Ok((s, t)),
        _ => Err(format!("expected components `{SCENE_NODE}` and `{TARGET_NODE}`")),
    }
}

fn state_def(compiled: &AgePackageCompilation, comp_idx: usize, inst: usize, field: &str) -> Result<String, String> {
    let candidates = if comp_idx == 0 {
        vec![format!("__age_state_{inst}_{field}"), format!("__age_state_n0_{inst}_{field}")]
    } else {
        vec![format!("__age_state_n{comp_idx}_{inst}_{field}"), format!("__age_state_{inst}_{field}")]
    };
    for name in &candidates {
        if let Some(sym) = compiled.symbol_of(name) {
            return Ok(format!("d_{sym}"));
        }
    }
    Err(format!("no state symbol among {candidates:?}"))
}

fn fn_def(compiled: &AgePackageCompilation, fn_name: &str) -> Result<String, String> {
    if let Some(sym) = compiled.symbol_of(fn_name) {
        return Ok(format!("d_{sym}"));
    }
    let sym = ace_core::source::packages::fn_symbol("topdown2d", "main", fn_name, "topdown2d::main");
    Ok(format!("d_{sym}"))
}

struct AvShared {
    gfx: Rc<RefCell<NeutralGfxHost>>,
    instances: Vec<ace_core::source::age_package::CheckedSceneInstance>,
    pending: Vec<(usize, String)>,
    /// Validated `(instance index, message)` deliveries of this Run, oldest first.
    delivered: Vec<(usize, String)>,
}

struct AvHost(Rc<RefCell<AvShared>>);

impl AgeGfxHost for AvHost {
    fn dispatch(&mut self, symbol: &str, args: &[Value]) -> Result<AgeGfxReturn, AgeGfxFault> {
        self.0.borrow_mut().gfx.borrow_mut().dispatch(symbol, args)
    }
    fn dispatch_with_ctx(&mut self, symbol: &str, args: &[Value], ctx: &ace_av::age_gfx::AgeGfxCall<'_>) -> Result<AgeGfxReturn, AgeGfxFault> {
        if symbol != INSTANCE_DISPATCH_SYMBOL {
            return self.0.borrow_mut().gfx.borrow_mut().dispatch_with_ctx(symbol, args, ctx);
        }
        let mut sh = self.0.borrow_mut();
        let [row_id, msg_value] = args else {
            return Err(AgeGfxFault::new("bad-args", &format!("instance.dispatch expects (i32, str), got {args:?}")));
        };
        let Value::I32(row_id) = row_id else {
            return Err(AgeGfxFault::new("bad-args", "instance.dispatch row must be i32"));
        };
        let msg = dispatch_message_text(msg_value)?;
        let total = sh.gfx.borrow().rows().len();
        if *row_id < 0 || (*row_id as usize) >= total {
            return Err(AgeGfxFault::new("bad-instance", format!("row ordinal {row_id} out of scene range 0..{total}")));
        }
        let inst = sh
            .instances
            .iter()
            .find(|i| i.row_ordinal == *row_id)
            .ok_or_else(|| AgeGfxFault::new("not-an-instance", format!("scene row {row_id} is not a component instance")))?;
        if !inst.accepted_unit_messages.iter().any(|m| m == &msg) {
            return Err(AgeGfxFault::new(
                "bad-message",
                format!("instance `{}` ({}) does not declare message `{msg}`", inst.row_name, inst.target_node),
            ));
        }
        sh.pending.push((*row_id as usize, msg));
        Ok(AgeGfxReturn::Scalar(Value::I32(1)))
    }
}

struct Run {
    tick_compiled: AgePackageCompilation,
    route_compiled: AgePackageCompilation,
    scene_idx: usize,
    target_idx: usize,
    tick_sym: String,
    route_sym: String,
    shared: Rc<RefCell<AvShared>>,
    session: AgeGfxSession,
}

pub struct AvLane {
    modules: Vec<ace_core::source::packages::PackageModuleInput>,
    project: PathBuf,
    initial_rows: Vec<HostRow>,
    run: Run,
}

impl AvLane {
    pub fn new(project: &Path) -> Result<Self, String> {
        let modules = load_sources(project)?.modules();
        let probe = compile_with_ops(&modules, vec![])?;
        let (scene_idx, target_idx) = find_components(&probe)?;
        let initial_rows = rows_from_description(&probe.description, SCENE_NODE)?;
        let instances = ace_core::source::age_package::checked_scene_instances(&probe.description, "topdown2d::main", SCENE_NODE)
            .map_err(|e| format!("checked scene instances: {e}"))?;
        let run = fresh_run(project, &modules, scene_idx, target_idx, &initial_rows, instances)?;
        Ok(Self { modules, project: project.to_path_buf(), initial_rows, run })
    }
}

fn fresh_run(
    project: &Path,
    modules: &[ace_core::source::packages::PackageModuleInput],
    scene_idx: usize,
    target_idx: usize,
    initial_rows: &[HostRow],
    instances: Vec<ace_core::source::age_package::CheckedSceneInstance>,
) -> Result<Run, String> {
    let tick_compiled = compile_with_ops(modules, vec![ScenarioOp::ForNode {
        node: scene_idx,
        op: Box::new(ScenarioOp::Tick { instance: 0 }),
    }])?;
    let route_compiled = compile_with_ops(modules, vec![ScenarioOp::ForNode {
        node: scene_idx,
        op: Box::new(ScenarioOp::Send { instance: 0, msg: ROUTE_MESSAGE.into() }),
    }])?;
    let _ = target_idx;
    let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(initial_rows.to_vec(), project)));
    let shared = Rc::new(RefCell::new(AvShared { gfx, instances, pending: Vec::new(), delivered: Vec::new() }));
    let session = AgeGfxSession::new(Box::new(AvHost(Rc::clone(&shared))));
    Ok(Run {
        tick_sym: state_def(&tick_compiled, scene_idx, 0, "last_node")?,
        route_sym: state_def(&route_compiled, scene_idx, 0, "touches")?,
        tick_compiled,
        route_compiled,
        scene_idx,
        target_idx,
        shared,
        session,
    })
}

/// AV materialises Lantern state by replaying the recorded deliveries through a
/// fresh scenario (`ForNode target Send`), then reading each instance's `hits`.
fn replay_hits(
    modules: &[ace_core::source::packages::PackageModuleInput],
    target_idx: usize,
    delivered: &[(usize, String)],
) -> Result<[i64; 2], String> {
    let ops: Vec<ScenarioOp> = delivered
        .iter()
        .map(|(inst, msg)| ScenarioOp::ForNode {
            node: target_idx,
            op: Box::new(ScenarioOp::Send { instance: *inst, msg: msg.clone() }),
        })
        .collect();
    let compiled = compile_with_ops(modules, ops)?;
    let mut hits = [0i64; 2];
    for (idx, slot) in hits.iter_mut().enumerate() {
        let sym = state_def(&compiled, target_idx, idx, "hits")?;
        let val = ace_av::age_gfx::execute_without_host(&compiled.checked, &sym)
            .map_err(|e| format!("read Lantern[{idx}].hits ({sym}): {e}"))?;
        *slot = match val {
            Value::I32(n) => i64::from(n),
            Value::I64(n) => n,
            other => return Err(format!("unexpected hits value: {other:?}")),
        };
    }
    Ok(hits)
}

impl Run {
    fn begin(&mut self, input: TickInput) {
        self.shared.borrow_mut().gfx.borrow_mut().set_input(input.space, input.x, input.y, false);
        self.shared.borrow_mut().gfx.borrow_mut().set_dt(DT);
        self.shared.borrow_mut().gfx.borrow_mut().clear_tick_observations();
        self.session.begin_tick();
    }

    /// Record every validated delivery the last callback requested.
    fn drain(&mut self) -> Result<(), String> {
        let mut sh = self.shared.borrow_mut();
        let pending = std::mem::take(&mut sh.pending);
        for (row, msg) in pending {
            let inst = sh
                .instances
                .iter()
                .find(|i| i.row_ordinal as usize == row)
                .cloned()
                .ok_or_else(|| format!("row {row} is not a component instance"))?;
            if inst.target_node != TARGET_NODE || msg != TOUCH_MESSAGE {
                return Err(format!("unexpected instance dispatch ({row}, {msg:?})"));
            }
            sh.delivered.push((inst.instance_index, msg));
        }
        Ok(())
    }
}

impl Lane for AvLane {
    fn backend(&self) -> &'static str {
        "av"
    }

    fn identity(&self) -> String {
        self.run.tick_compiled.identity().input_hash
    }

    fn rows(&self) -> Vec<HostRow> {
        self.initial_rows.clone()
    }

    fn atlas_bytes(&mut self) -> Result<i32, String> {
        let sym = fn_def(&self.run.tick_compiled, "load_atlas")?;
        self.run.session.begin_tick();
        match self.run.session.run_def(&self.run.tick_compiled.checked, &sym)? {
            Value::I32(n) => Ok(n),
            other => Err(format!("load_atlas returned {other:?}")),
        }
    }

    fn tick(&mut self, input: TickInput) -> Result<TickObs, String> {
        self.run.begin(input);
        let ret = self.run.session.run_def(&self.run.tick_compiled.checked, &self.run.tick_sym)?;
        self.run.drain()?;
        let last_node = match ret {
            Value::I32(v) => v,
            other => return Err(format!("tick returned unexpected value: {other:?}")),
        };
        Ok(TickObs {
            gfx: Rc::clone(&self.run.shared.borrow().gfx),
            last_node,
            credits: self.run.session.credits_used(),
        })
    }

    fn route_touch(&mut self) -> Result<(), String> {
        self.run.shared.borrow_mut().gfx.borrow_mut().set_dt(DT);
        self.run.shared.borrow_mut().gfx.borrow_mut().clear_tick_observations();
        self.run.session.begin_tick();
        self.run.session.run_def(&self.run.route_compiled.checked, &self.run.route_sym)?;
        self.run.drain()
    }

    fn lantern_hits(&mut self) -> Result<[i64; 2], String> {
        let delivered = self.run.shared.borrow().delivered.clone();
        replay_hits(&self.modules, self.run.target_idx, &delivered)
    }

    fn reset(&mut self) -> Result<(), String> {
        let instances = self.run.shared.borrow().instances.clone();
        let (scene_idx, target_idx) = (self.run.scene_idx, self.run.target_idx);
        self.run.session.stop();
        self.run = fresh_run(&self.project, &self.modules, scene_idx, target_idx, &self.initial_rows, instances)?;
        Ok(())
    }

    fn language_refusal(&self, sources: &Sources) -> Result<Json, String> {
        stale_token_refusal(sources, compile_checked)
    }

    fn controls(&mut self) -> Result<Json, String> {
        let scene_idx = self.run.scene_idx;
        let rows = self.initial_rows.clone();
        let project = self.project.clone();
        let tick_sym = self.run.tick_sym.clone();
        let peek_sym = fn_def(&self.run.tick_compiled, "peek")?;
        let sweep_sym = fn_def(&self.run.tick_compiled, "sweep_only")?;
        let stale_handle_sym = fn_def(&self.run.tick_compiled, "frame_after_despawn")?;
        let load_atlas_sym = fn_def(&self.run.tick_compiled, "load_atlas")?;
        let load_missing_sym = fn_def(&self.run.tick_compiled, "load_missing")?;
        let checked = self.run.tick_compiled.checked.clone();
        self.reset()?;
        let fresh = || -> Result<(AgeGfxSession, Rc<RefCell<NeutralGfxHost>>), String> {
            let gfx = Rc::new(RefCell::new(NeutralGfxHost::new(rows.clone(), &project)));
            let session = AgeGfxSession::new(Box::new(AvHost(Rc::new(RefCell::new(AvShared {
                gfx: Rc::clone(&gfx),
                instances: Vec::new(),
                pending: Vec::new(),
                delivered: Vec::new(),
            })))));
            Ok((session, gfx))
        };

        // 1. 32-credit budget + 33rd sticky refusal + 48-credit refusal + begin_tick reset
        let (c_tick, err_33, err_sticky, c_reset, err_48) = {
            let (mut s, host) = fresh()?;
            host.borrow_mut().set_input(2, 1.0, 0.0, false);
            host.borrow_mut().set_dt(DT);
            s.begin_tick();
            s.run_def(&checked, &tick_sym)?;
            let c1 = s.credits_used();
            let e33 = s.run_def(&checked, &peek_sym).err().ok_or("33rd credit must refuse")?;
            let esticky = s.run_def(&checked, &peek_sym).err().ok_or("sticky follow-up must refuse")?;
            s.begin_tick();
            s.run_def(&checked, &tick_sym)?;
            let c2 = s.credits_used();
            let e48 = s.run_def(&checked, &sweep_sym).err().ok_or("48 credits must refuse")?;
            (c1, e33, esticky, c2, e48)
        };

        // 2. Stale render handle (fault 33) via frame_after_despawn
        let err_fault33 = {
            let (mut s, _host) = fresh()?;
            s.begin_tick();
            s.run_def(&checked, &stale_handle_sym)
                .err()
                .ok_or("frame_after_despawn must refuse with stale-render-handle")?
        };

        // 3. Stale query token (fault 13) across callback boundary & tick boundary
        let (err_fault13_cb, err_fault13_tick) = {
            let (mut s, host) = fresh()?;
            host.borrow_mut().set_input(2, 1.0, 0.0, false);
            host.borrow_mut().set_dt(DT);
            s.begin_tick();
            s.run_def(&checked, &sweep_sym)?;
            let held = host.borrow().query_book().ok_or("missing query book")?;
            s.run_def(&checked, &peek_sym)?;
            let e_cb = {
                let f = host.borrow().resolve_query_token(held).err().ok_or("stale query token across callback must refuse")?;
                format!("{}: {}", f.code, f.message)
            };
            s.begin_tick();
            s.run_def(&checked, &peek_sym)?;
            let e_tk = {
                let f = host.borrow().resolve_query_token(held).err().ok_or("stale query token across tick must refuse")?;
                format!("{}: {}", f.code, f.message)
            };
            (e_cb, e_tk)
        };

        // 4. Asset identity (load_atlas vs load_missing)
        let (atlas_len, err_missing) = {
            let (mut s, _host) = fresh()?;
            s.begin_tick();
            let len = match s.run_def(&checked, &load_atlas_sym)? {
                Value::I32(n) => n,
                other => return Err(format!("load_atlas: {other:?}")),
            };
            let em = s.run_def(&checked, &load_missing_sym).err().ok_or("load_missing must refuse")?;
            (len, em)
        };

        // 5. Stopped session refuses execution
        let err_stopped = {
            let (mut s, _host) = fresh()?;
            s.stop();
            s.run_def(&checked, &peek_sym).err().ok_or("stopped session must refuse")?
        };

        // 5b. Negative-axis sweep (auto-ui D-04 / V-T5): -X and -Y through
        //     wall_east both report the wall (row 2); pre-fix they skipped it.
        let negative_axis = {
            let mut out = serde_json::Map::new();
            for hook in ["neg_axis_x", "neg_axis_y"] {
                let sym = fn_def(&self.run.tick_compiled, hook)?;
                let (mut s, host) = fresh()?;
                host.borrow_mut().set_dt(DT);
                s.begin_tick();
                match s.run_def(&checked, &sym)? {
                    Value::I32(n) => {
                        out.insert(hook.to_string(), json!(n));
                    }
                    other => return Err(format!("{hook} returned {other:?}")),
                }
            }
            Json::Object(out)
        };

        // 6. 20 consecutive fresh Runs (deterministic trajectories, zero residue)
        let mut first_traj: Option<Vec<[f32; 2]>> = None;
        for run in 1..=20u32 {
            self.reset()?;
            if self.run.session.callback_seq() != 0 || self.run.session.tick_index() != 0 {
                return Err(format!("run {run}: non-zero initial generation"));
            }
            let mut traj = Vec::with_capacity(4);
            for _ in 0..4 {
                let obs = self.tick(TickInput { space: 2, x: 1.0, y: 0.0 })?;
                if obs.credits != 32 {
                    return Err(format!("run {run}: credits {}", obs.credits));
                }
                traj.push(obs.gfx.borrow().row(PLAYER_ROW).ok_or("row")?.world);
            }
            self.run.session.stop();
            if let Some(ref base) = first_traj {
                if base != &traj {
                    return Err(format!("run {run}: trajectory diverged from run 1"));
                }
            } else {
                first_traj = Some(traj);
            }
        }

        // 7. Two same-definition Lantern instances: author-face 2:1 isolation and
        //    fresh-Run restart at 0:0. At x=5.0 the upward segment touches both
        //    rows at equal distance (strict `<` keeps ordinal 4); at x=5.133 only
        //    lantern_b (row 5) is in range.
        self.reset()?;
        let route_script = [(0.0f32, 0.0f32), (1.0, 0.0), (-1.0, 0.0)];
        let mut last_node_seq = Vec::new();
        for (x, y) in route_script {
            let obs = self.tick(TickInput { space: 2, x, y })?;
            last_node_seq.push(obs.last_node);
            self.route_touch()?;
        }
        let hits_2_1 = self.lantern_hits()?;
        let route_credits = self.run.session.credits_used();
        let mut negatives: Vec<(Json, bool)> = Vec::new();
        for (msg, code) in [
            ("BadNonInstance", "not-an-instance"),
            ("BadOob", "bad-instance"),
            ("BadMsg", "bad-message"),
        ] {
            let route = compile_with_ops(&self.modules, vec![ScenarioOp::ForNode {
                node: scene_idx,
                op: Box::new(ScenarioOp::Send { instance: 0, msg: msg.into() }),
            }])?;
            let sym = state_def(&route, scene_idx, 0, "touches")?;
            self.run.session.begin_tick();
            let err = self
                .run
                .session
                .run_def(&route.checked, &sym)
                .err()
                .ok_or_else(|| format!("{msg} must refuse"))?;
            negatives.push((json!({"message": msg, "expected": code, "error": err, "matched": err.contains(code)}), err.contains(code)));
        }
        self.reset()?;
        let hits_0_0 = self.lantern_hits()?;

        Ok(json!({
            "ok": true,
            "backend": "av",
            "budget": {
                "tick_credits": c_tick,
                "reset_tick_credits": c_reset,
                "err_33": err_33,
                "err_sticky": err_sticky,
                "err_48": err_48
            },
            "fault33": err_fault33,
            "fault13_callback": err_fault13_cb,
            "fault13_tick": err_fault13_tick,
            "asset": { "atlas_bytes": atlas_len, "missing_error": err_missing },
            "negative_axis": negative_axis,
            "stopped_session_error": err_stopped,
            "runs_20": { "count": 20, "all_deterministic": true, "trajectory": first_traj },
            "touch_route": {
                "last_node_seq": last_node_seq,
                "hits_2_1": hits_2_1,
                "route_credits": route_credits,
                "negatives": negatives.iter().map(|(j, _)| j.clone()).collect::<Vec<_>>(),
                "negatives_all_matched": negatives.iter().all(|(_, h)| *h),
                "hits_restart_0_0": hits_0_0
            }
        }))
    }
}
