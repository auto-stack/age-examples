//! A2R lane: real `ace-a2x-rust` generation -> `rustc` cdylib (`a2r.mod/1`,
//! `.a2rmod.dll/.json/.a2r-assets.json`) executed by `A2rAssetGuest` with the
//! shared metered host. Zero AutoVM, zero `.rs` shipped, zero fallback.

use std::{
    cell::RefCell,
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
    rc::Rc,
};

use autographics_auto_driver::a2r_asset::{A2rAssetGuest, A2rAssetModule};
use autographics_auto_driver::authoring::gfx_host_arms::HostRow;
use serde_json::{json, Value as Json};

use crate::{lane::*, PLAYER_ROW};

/// One A2R module per graphics hook (a module binds at most one result hook).
/// One A2R module per graphics hook (a module binds at most one result hook).
pub const HOOK_MODULES: [(&str, &str); 7] = [
    ("scout", "load_atlas"),
    ("scout-peek", "peek"),
    ("scout-sweep-only", "sweep_only"),
    ("scout-frame-after-despawn", "frame_after_despawn"),
    ("scout-load-missing", "load_missing"),
    ("scout-neg-axis-x", "neg_axis_x"),
    ("scout-neg-axis-y", "neg_axis_y"),
];
pub const LANTERN_MODULE: &str = "lantern";

const OVER32_HOOK: &str = "\npub fn over32() i32 {\n    let a Sweep2D = query2d.sweep(1, true, 0.0, 0.0)\n    let b Sweep2D = query2d.sweep(1, true, 0.0, 0.0)\n    let s Cast2D = query2d.segment(1, true, 5.0, 0.0, 5.0, 1.0)\n    return s.node\n}\n";

pub fn prebuilt_dir(root: &Path, sources: &Sources) -> PathBuf {
    root.join(&sources.digest()[..16]).join("a2r")
}

fn with_appended_main(sources: &Sources, extra: &str) -> Vec<(String, String)> {
    sources
        .pairs
        .iter()
        .map(|(id, text)| (id.clone(), if id == "main" { format!("{text}{extra}") } else { text.clone() }))
        .collect()
}

fn build(entry: &str, root: &str, sources: Vec<(String, String)>, out: &Path, hook: Option<&str>, project: &Path, _desc: &ace_core::source::age_package::AgePackageDescription) -> Result<(String, String), String> {
    let module = A2rAssetModule::build_topdown(sources, entry, Some(root), out, hook).map_err(|e| e.to_string())?;
    let receipt: Json = serde_json::from_str(&fs::read_to_string(out.join(format!("{entry}.a2rmod.json"))).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    let abi = receipt["abi"].as_str().unwrap_or("").to_string();
    let guest = A2rAssetGuest::open_topdown(Rc::clone(&module), project).map_err(|e| e.to_string())?;
    drop(guest);
    Ok((module.module_sha256().to_string(), abi))
}

/// Explicit precompile stage (needs `ACE_TEXT_RUNTIME_LIB`). Deterministic for a
/// given source digest; daily runs only `load_topdown` these products.
pub fn prepare(project: &Path, sources: &Sources, out_root: &Path) -> Result<Json, String> {
    let dir = prebuilt_dir(out_root, sources);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let desc = compile_desc_app(sources)?;
    let mut modules = serde_json::Map::new();
    for (name, hook) in HOOK_MODULES {
        let (sha, abi) = build("main", SCENE_NODE, sources.pairs.clone(), &dir.join(name), Some(hook), project, &desc)?;
        modules.insert(name.into(), json!({"module_sha256": sha, "table_abi": abi, "hook": hook}));
    }
    {
        let (sha, abi) = build("target", TARGET_NODE, lantern_pairs(sources), &dir.join(LANTERN_MODULE), None, project, &desc)?;
        modules.insert(LANTERN_MODULE.into(), json!({"module_sha256": sha, "table_abi": abi, "root": TARGET_NODE}));
    }
    let refuse = |name: &str, extra: &str, expect: &str| -> Result<String, String> {
        let out = dir.join(format!("_refused-{name}"));
        let err = A2rAssetModule::build_topdown(with_appended_main(sources, extra), "main", Some(SCENE_NODE), &out, None)
            .err()
            .map(|e| e.to_string())
            .ok_or_else(|| format!("{name}: lowering must refuse"))?;
        if !err.contains(expect) {
            return Err(format!("{name}: expected `{expect}` in refusal, got `{err}`"));
        }
        let _ = fs::remove_dir_all(&out);
        Ok(err)
    };
    let manifest = json!({
        "schema": "ag-examples.topdown2d-prebuilt/1",
        "backend": "a2r",
        "abi": "a2r.mod/1",
        "source_digest": sources.digest(),
        "entry": "main",
        "entry_node": SCENE_NODE,
        "static_over32_refusal": refuse("over32", OVER32_HOOK, "lower.age-gfx-credits")?,
        "stale_query_token": "dynamic host fault-13 (controls.fault13_*); native lowering has no static refusal",
        "modules": modules,
    });
    fs::write(dir.join("manifest.json"), serde_json::to_vec_pretty(&manifest).map_err(|e| e.to_string())?)
        .map_err(|e| format!("{}: {e}", dir.display()))?;
    Ok(json!({
        "ok": true,
        "backend": "a2r",
        "prebuilt_dir": dir,
        "source_digest": sources.digest(),
        "modules": manifest["modules"].clone(),
        "static_over32_refusal": manifest["static_over32_refusal"],
    }))
}

struct Run {
    scout: A2rAssetGuest,
    lanterns: Rc<RefCell<BTreeMap<usize, A2rAssetGuest>>>,
    state: Rc<RefCell<MeterState>>,
}

pub struct A2rLane {
    project: PathBuf,
    sources: Sources,
    dir: PathBuf,
    desc: ace_core::source::age_package::AgePackageDescription,
    initial_rows: Vec<HostRow>,
    instances: Vec<ace_core::source::age_package::CheckedSceneInstance>,
    run: Run,
}

impl A2rLane {
    fn module_abi(&self) -> String {
        fs::read_to_string(self.dir.join("scout").join("main.a2rmod.json"))
            .ok()
            .and_then(|t| serde_json::from_str::<Json>(&t).ok())
            .and_then(|j| j["abi"].as_str().map(str::to_owned))
            .unwrap_or_default()
    }

    pub fn open(project: &Path, sources: Sources, prebuilt_root: &Path) -> Result<Self, String> {
        let dir = prebuilt_dir(prebuilt_root, &sources);
        if !dir.join("manifest.json").is_file() {
            return Err(format!(
                "age-topdown2d.prebuilt-missing: no A2R products for the current sources at {} (run `prepare --backend a2r`)",
                dir.display()
            ));
        }
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, SCENE_NODE)?;
        let instances = scene_instances(&desc)?;
        let run = Self::fresh(project, &sources, &dir, &desc, &initial_rows, &instances)?;
        Ok(Self { project: project.to_path_buf(), sources, dir, desc, initial_rows, instances, run })
    }

    fn fresh(project: &Path, sources: &Sources, dir: &Path, _desc: &ace_core::source::age_package::AgePackageDescription, rows: &[HostRow], instances: &[ace_core::source::age_package::CheckedSceneInstance]) -> Result<Run, String> {
        let pairs = sources.pairs.clone();
        let load = |name: &str| A2rAssetModule::load_topdown(pairs.clone(), "main", &dir.join(name)).map_err(|e| format!("load {name}: {e}"));
        let scout = A2rAssetGuest::open_topdown(load("scout")?, project).map_err(|e| format!("open scout: {e}"))?;
        let lantern_pairs = lantern_pairs(sources);
        let lantern_mod = A2rAssetModule::load_topdown(lantern_pairs, "target", &dir.join(LANTERN_MODULE)).map_err(|e| format!("load {LANTERN_MODULE}: {e}"))?;
        let lanterns = instances
            .iter()
            .map(|inst| {
                let g = A2rAssetGuest::open_topdown(Rc::clone(&lantern_mod), project)
                    .map_err(|e| format!("open lantern {}: {e}", inst.row_name))?;
                Ok((inst.row_ordinal as usize, g))
            })
            .collect::<Result<BTreeMap<_, _>, String>>()?;
        Ok(Self::state_with(scout, lanterns, rows, project, instances))
    }

    fn state_with(scout: A2rAssetGuest, lanterns: BTreeMap<usize, A2rAssetGuest>, rows: &[HostRow], project: &Path, instances: &[ace_core::source::age_package::CheckedSceneInstance]) -> Run {
        let state = Rc::new(RefCell::new(MeterState::new(rows.to_vec(), project, instances.to_vec())));
        let shared = Rc::new(RefCell::new(lanterns));
        let sink_src = Rc::clone(&shared);
        state.borrow_mut().touch_sink = Some(Box::new(move |row, msg| {
            let mut map = sink_src.borrow_mut();
            let guest = map.get_mut(&row).ok_or_else(|| format!("no mounted A2R guest for row {row}"))?;
            guest.dispatch_message_with_graphics(msg, None).map_err(|e| e.to_string())
        }));
        Run { scout, lanterns: shared, state }
    }

    fn hook(&self, name: &str) -> Result<A2rAssetGuest, String> {
        let module = A2rAssetModule::load_topdown(self.sources.pairs.clone(), "main", &self.dir.join(name))
            .map_err(|e| format!("load {name}: {e}"))?;
        A2rAssetGuest::open_topdown(module, &self.project).map_err(|e| format!("open {name}: {e}"))
    }
}

impl Lane for A2rLane {
    fn backend(&self) -> &'static str {
        "a2r"
    }

    fn identity(&self) -> String {
        self.run.scout.module_sha256().to_string()
    }

    fn rows(&self) -> Vec<HostRow> {
        self.initial_rows.clone()
    }

    fn atlas_bytes(&mut self) -> Result<i32, String> {
        self.run.state.borrow_mut().begin_callback();
        self.run.scout.run_graphics_hook_i32(None).map_err(|e| e.to_string())
    }

    fn tick(&mut self, input: TickInput) -> Result<TickObs, String> {
        {
            let mut st = self.run.state.borrow_mut();
            st.begin_tick();
            st.neutral.set_input(input.space, input.x, input.y, false);
        }
        self.run.scout.tick_with_graphics(Box::new(MeteredHost(Rc::clone(&self.run.state)))).map_err(|e| e.to_string())?;
        let st = self.run.state.borrow();
        Ok(TickObs {
            gfx: Rc::new(RefCell::new(st.neutral.clone())),
            last_node: self.run.scout.read_i32("last_node")?,
            credits: st.credits_used,
        })
    }

    fn route_touch(&mut self) -> Result<(), String> {
        self.run.state.borrow_mut().begin_callback();
        self.run.scout.dispatch_message_with_graphics(ROUTE_MESSAGE, Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())
    }

    fn lantern_hits(&mut self) -> Result<[i64; 2], String> {
        let mut hits = Vec::new();
        for inst in &self.instances {
            let map = self.run.lanterns.borrow();
            let g = map.get(&(inst.row_ordinal as usize)).ok_or("lantern guest missing")?;
            hits.push(i64::from(g.read_i32("hits")?));
        }
        Ok([hits[0], hits[1]])
    }

    fn reset(&mut self) -> Result<(), String> {
        let dir = self.dir.clone();
        self.run = Self::fresh(&self.project, &self.sources, &dir, &self.desc, &self.initial_rows, &self.instances)?;
        Ok(())
    }

    fn products_dir(&self) -> Option<String> {
        Some(self.dir.display().to_string())
    }

    fn language_refusal(&self, _sources: &Sources) -> Result<Json, String> {
        // Not applicable on this lane: native lowering admits the source and the
        // host token book refuses a stale query record at dispatch (fault-13).
        Ok(json!({ "stale_token_refused": Json::Null, "note": "dynamic host fault-13 on ac/a2r" }))
    }

    fn controls(&mut self) -> Result<Json, String> {
        // 1. Tick = 32 credits; 33rd (peek, 1) refused; sticky follow-up refused;
        //    fresh callback -> peek costs 1.
        let obs = self.tick(TickInput { space: 2, x: 1.0, y: 0.0 })?;
        let c_tick = obs.credits;
        let peek = self.hook("scout-peek")?;
        let e33 = peek.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).err().ok_or("33rd credit must refuse")?.to_string();
        let esticky = peek.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).err().ok_or("sticky follow-up must refuse")?.to_string();
        let tripped = self.run.state.borrow().budget_tripped;
        self.run.state.borrow_mut().begin_callback();
        let _peek_ok = peek.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())?;
        let c_reset = self.run.state.borrow().credits_used;

        // 2. Fault-13: a query token from an earlier epoch / earlier callback is refused.
        let (err_fault13_epoch, err_fault13_callback) = {
            let sweep = self.hook("scout-sweep-only")?;
            self.run.state.borrow_mut().begin_callback();
            sweep.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())?;
            let book = self.run.state.borrow().neutral.query_book().ok_or("missing query book")?;
            self.run.state.borrow().neutral.resolve_query_token(book).map_err(|f| format!("{}: {}", f.code, f.message))?;
            let e_epoch = self.run.state.borrow().neutral.resolve_query_token(autographics_auto_driver::authoring::gfx_host_arms::QueryTokenBook { epoch: book.epoch - 1, ..book }).err().ok_or("earlier epoch must be fault-13")?;
            self.run.state.borrow_mut().begin_callback();
            sweep.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())?;
            let e_cb = self.run.state.borrow().neutral.resolve_query_token(book).err().ok_or("earlier callback token must be fault-13")?;
            (format!("{}: {}", e_epoch.code, e_epoch.message), format!("{}: {}", e_cb.code, e_cb.message))
        };

        // 3. 16 + 16 = 32 via two sweep_only hooks in one callback -> 33rd refused.
        let (c_16_16, err_33rd, err_sticky_2) = {
            let sweep = self.hook("scout-sweep-only")?;
            self.run.state.borrow_mut().begin_callback();
            sweep.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())?;
            sweep.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).map_err(|e| e.to_string())?;
            let c = self.run.state.borrow().credits_used;
            let e1 = peek.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).err().ok_or("16+16+1=33 must refuse")?.to_string();
            let e2 = sweep.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).err().ok_or("sticky after trip must refuse")?.to_string();
            (c, e1, e2)
        };

        // 4. Fault-33 stale render handle.
        let err_fault33 = {
            let g = self.hook("scout-frame-after-despawn")?;
            self.run.state.borrow_mut().begin_callback();
            g.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state))))).err().ok_or("frame_after_despawn must refuse")?.to_string()
        };

        // 5. Asset identity: admitted atlas length vs missing asset refusal.
        let atlas_len = self.atlas_bytes()?;
        let err_missing = {
            let g = self.hook("scout-load-missing")?;
            self.run.state.borrow_mut().begin_callback();
            g.run_graphics_hook_i32(None).err().ok_or("load_missing must refuse")?.to_string()
        };

        // 5b. Negative-axis sweep (auto-ui D-04 / V-T5): -X and -Y through
        //     wall_east both report the wall (row 2); pre-fix they skipped it.
        let negative_axis = {
            let mut out = serde_json::Map::new();
            for module in ["scout-neg-axis-x", "scout-neg-axis-y"] {
                let g = self.hook(module)?;
                self.run.state.borrow_mut().begin_callback();
                let node = g
                    .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                    .map_err(|e| e.to_string())?;
                out.insert(module.to_string(), json!(node));
            }
            Json::Object(out)
        };

        // 6. 20 consecutive fresh Runs.
        let mut first_traj: Option<Vec<[f32; 2]>> = None;
        for run in 1..=20u32 {
            self.reset()?;
            if self.run.state.borrow().callback != 0 {
                return Err(format!("run {run}: non-zero initial callback generation"));
            }
            let mut traj = Vec::with_capacity(4);
            for _ in 0..4 {
                let obs = self.tick(TickInput { space: 2, x: 1.0, y: 0.0 })?;
                if obs.credits != 32 {
                    return Err(format!("run {run}: credits {}", obs.credits));
                }
                traj.push(obs.gfx.borrow().row(PLAYER_ROW).ok_or("row")?.world);
            }
            if let Some(ref base) = first_traj {
                if base != &traj {
                    return Err(format!("run {run}: trajectory diverged from run 1"));
                }
            } else {
                first_traj = Some(traj);
            }
        }

        // 7. Author-face touch route: A:B = 2:1, then frozen negative controls.
        self.reset()?;
        let route_script = [(0.0f32, 0.0f32), (1.0, 0.0), (-1.0, 0.0)];
        let mut last_node_seq = Vec::new();
        for (x, y) in route_script {
            let obs = self.tick(TickInput { space: 2, x, y })?;
            last_node_seq.push(obs.last_node);
            self.route_touch()?;
        }
        let hits_2_1 = self.lantern_hits()?;
        let touches_sent = self.run.scout.read_i32("touches")?;
        let route_credits = {
            self.reset()?;
            self.tick(TickInput { space: 2, x: 0.0, y: 0.0 })?;
            self.route_touch()?;
            self.run.state.borrow().credits_used
        };
        self.reset()?;
        self.tick(TickInput { space: 2, x: 0.0, y: 0.0 })?;
        let miss_credits = {
            // move away from both rows: at x = 6.5 no Lantern is within 2.2 upward
            for _ in 0..12 {
                self.tick(TickInput { space: 2, x: 1.0, y: 0.0 })?;
            }
            self.route_touch()?;
            self.run.state.borrow().credits_used
        };
        let hits_miss = self.lantern_hits()?;
        let mut negatives: Vec<(Json, bool)> = Vec::new();
        for (msg, code) in [
            ("BadNonInstance", "not-an-instance"),
            ("BadOob", "bad-instance"),
            ("BadMsg", "bad-message"),
        ] {
            self.run.state.borrow_mut().begin_callback();
            let err = self
                .run
                .scout
                .dispatch_message_with_graphics(msg, Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                .err()
                .ok_or_else(|| format!("{msg} must refuse"))?
                .to_string();
            let hit = err.contains(code);
            negatives.push((json!({"message": msg, "expected": code, "error": err, "matched": hit}), hit));
        }
        self.reset()?;
        let hits_0_0 = self.lantern_hits()?;

        Ok(json!({
            "ok": true,
            "backend": "a2r",
            "module_sha256": self.identity(),
            "abi": self.module_abi(),
            "budget": {
                "tick_credits": c_tick,
                "err_33": e33,
                "err_sticky": esticky,
                "tripped": tripped,
                "reset_callback_credits": c_reset,
                "credits_16_16": c_16_16,
                "err_16_16_1": err_33rd,
                "err_sticky_after_trip": err_sticky_2
            },
            "fault13_epoch": err_fault13_epoch,
            "fault13_callback": err_fault13_callback,
            "fault33": err_fault33,
            "asset": { "atlas_bytes": atlas_len, "missing_error": err_missing },
            "negative_axis": negative_axis,
            "runs_20": { "count": 20, "all_deterministic": true, "trajectory": first_traj },
            "touch_route": {
                "last_node_seq": last_node_seq,
                "touches_sent_by_scout": touches_sent,
                "hits_2_1": hits_2_1,
                "route_credits": route_credits,
                "miss_route_credits": miss_credits,
                "hits_after_miss": hits_miss,
                "negatives": negatives.iter().map(|(j, _)| j.clone()).collect::<Vec<_>>(),
                "negatives_all_matched": negatives.iter().all(|(_, h)| *h),
                "hits_restart_0_0": hits_0_0
            }
        }))
    }
}
