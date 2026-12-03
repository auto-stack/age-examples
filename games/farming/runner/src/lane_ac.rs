//! AC lane for games/farming: precompiled `ac.mod/1` machine modules
//! (`AcAssetModule::build_topdown` / `load_topdown`, `AcAssetGuest::open_topdown`).
//! Zero AutoVM, zero AV fallback.

use std::{
    cell::RefCell,
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
    rc::Rc,
};

use autographics_auto_driver::ac_asset::{AcAssetGuest, AcAssetModule};
use autographics_auto_driver::authoring::gfx_host_arms::HostRow;
use serde_json::{json, Value as Json};

use crate::lane::*;

pub const HOOK_MODULES: [(&str, &str); 7] = [
    ("farm", "load_atlas"),
    ("farm-peek", "peek"),
    ("farm-sweep-only", "sweep_only"),
    ("farm-frame-after-despawn", "frame_after_despawn"),
    ("farm-load-missing", "load_missing"),
    ("farm-neg-axis-x", "neg_axis_x"),
    ("farm-neg-axis-y", "neg_axis_y"),
];
pub const FARMER_MODULE: &str = "farmer";
pub const FIELD_VIEW_MODULE: &str = "field_view";

const OVER32_HOOK: &str = "\npub fn over32() i32 {\n    let a Sweep2D = query2d.sweep(1, true, 0.0, 0.0)\n    let b Sweep2D = query2d.sweep(1, true, 0.0, 0.0)\n    let s Cast2D = query2d.segment(1, true, 2.0, 2.0, 2.0, 4.0)\n    return s.node\n}\n";

pub fn prebuilt_dir(root: &Path, sources: &Sources) -> PathBuf {
    root.join(&sources.digest()[..16]).join("ac")
}

fn build_one(
    entry: &str,
    root: &str,
    pairs: Vec<(String, String)>,
    out: &Path,
    hook: Option<&str>,
    project: &Path,
    desc: &ace_core::source::age_package::AgePackageDescription,
) -> Result<(String, String), String> {
    let module = AcAssetModule::build_topdown(pairs, entry, Some(root), out, hook)
        .map_err(|e| e.to_string())?;
    let abi = module.table_abi().unwrap_or("").to_string();
    let guest = AcAssetGuest::open_topdown(Rc::clone(&module), project, desc)
        .map_err(|e| e.to_string())?;
    drop(guest);
    Ok((module.module_sha256_str().to_string(), abi))
}

pub fn prepare(project: &Path, sources: &Sources, out_root: &Path) -> Result<Json, String> {
    let dir = prebuilt_dir(out_root, sources);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let desc = compile_desc_app(sources)?;
    let mut modules = serde_json::Map::new();
    for (name, hook) in HOOK_MODULES {
        let (sha, abi) = build_one(
            "main",
            FARM_NODE,
            sources.pairs.clone(),
            &dir.join(name),
            Some(hook),
            project,
            &desc,
        )?;
        modules.insert(
            name.into(),
            json!({"module_sha256": sha, "table_abi": abi, "hook": hook}),
        );
    }
    {
        let (sha, abi) = build_one(
            "farmer",
            FARMER_NODE,
            subset_pairs(sources, &["farmer"]),
            &dir.join(FARMER_MODULE),
            None,
            project,
            &desc,
        )?;
        modules.insert(
            FARMER_MODULE.into(),
            json!({"module_sha256": sha, "table_abi": abi, "root": FARMER_NODE}),
        );
    }
    {
        let (sha, abi) = build_one(
            "field_view",
            FIELD_VIEW_NODE,
            subset_pairs(sources, &["field_view"]),
            &dir.join(FIELD_VIEW_MODULE),
            None,
            project,
            &desc,
        )?;
        modules.insert(
            FIELD_VIEW_MODULE.into(),
            json!({"module_sha256": sha, "table_abi": abi, "root": FIELD_VIEW_NODE}),
        );
    }
    let refuse = |name: &str, extra: &str, expect: &str| -> Result<String, String> {
        let out = dir.join(format!("_refused-{name}"));
        let err = AcAssetModule::build_topdown(
            with_appended_main(sources, extra).pairs,
            "main",
            Some(FARM_NODE),
            &out,
            None,
        )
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
        "schema": "ag-examples.farming-prebuilt/1",
        "backend": "ac",
        "abi": "ac.mod/1",
        "source_digest": sources.digest(),
        "entry": "main",
        "entry_node": FARM_NODE,
        "static_over32_refusal": refuse("over32", OVER32_HOOK, "lower.age-gfx-credits")?,
        "modules": modules,
    });
    fs::write(
        dir.join("manifest.json"),
        serde_json::to_vec_pretty(&manifest).map_err(|e| e.to_string())?,
    )
    .map_err(|e| format!("{}: {e}", dir.display()))?;
    Ok(json!({
        "ok": true,
        "backend": "ac",
        "prebuilt_dir": dir,
        "source_digest": sources.digest(),
        "modules": manifest["modules"].clone(),
        "static_over32_refusal": manifest["static_over32_refusal"],
    }))
}

struct Run {
    farm: AcAssetGuest,
    farmer: AcAssetGuest,
    field_views: Rc<RefCell<BTreeMap<usize, AcAssetGuest>>>,
    state: Rc<RefCell<MeterState>>,
}

pub struct AcLane {
    project: PathBuf,
    sources: Sources,
    dir: PathBuf,
    desc: ace_core::source::age_package::AgePackageDescription,
    initial_rows: Vec<HostRow>,
    instances: Vec<ace_core::source::age_package::CheckedSceneInstance>,
    run: Run,
}

impl AcLane {
    pub fn open(project: &Path, sources: Sources, prebuilt_root: &Path) -> Result<Self, String> {
        let dir = prebuilt_dir(prebuilt_root, &sources);
        if !dir.join("manifest.json").is_file() {
            return Err(format!(
                "age-farming.prebuilt-missing: no AC products for the current sources at {} (run `prepare --backend ac`)",
                dir.display()
            ));
        }
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, FARM_NODE)?;
        let instances = scene_instances(&desc)?;
        let run = Self::fresh(project, &sources, &dir, &desc, &initial_rows, &instances)?;
        Ok(Self {
            project: project.to_path_buf(),
            sources,
            dir,
            desc,
            initial_rows,
            instances,
            run,
        })
    }

    fn fresh(
        project: &Path,
        sources: &Sources,
        dir: &Path,
        desc: &ace_core::source::age_package::AgePackageDescription,
        rows: &[HostRow],
        instances: &[ace_core::source::age_package::CheckedSceneInstance],
    ) -> Result<Run, String> {
        let farm_mod = AcAssetModule::load_topdown(sources.pairs.clone(), "main", &dir.join("farm"))
            .map_err(|e| format!("load farm: {e}"))?;
        let farm = AcAssetGuest::open_topdown(farm_mod, project, desc)
            .map_err(|e| format!("open farm: {e}"))?;
        let farmer_mod = AcAssetModule::load_topdown(
            subset_pairs(sources, &["farmer"]),
            "farmer",
            &dir.join(FARMER_MODULE),
        )
        .map_err(|e| format!("load farmer: {e}"))?;
        let farmer = AcAssetGuest::open_topdown(farmer_mod, project, desc)
            .map_err(|e| format!("open farmer: {e}"))?;
        let fv_mod = AcAssetModule::load_topdown(
            subset_pairs(sources, &["field_view"]),
            "field_view",
            &dir.join(FIELD_VIEW_MODULE),
        )
        .map_err(|e| format!("load field_view: {e}"))?;
        let mut fv_map = BTreeMap::new();
        for inst in instances {
            if inst.target_node == FIELD_VIEW_NODE {
                let g = AcAssetGuest::open_topdown(Rc::clone(&fv_mod), project, desc)
                    .map_err(|e| format!("open field_view {}: {e}", inst.row_name))?;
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
                .ok_or_else(|| format!("no mounted AC FieldView guest for row {row}"))?;
            guest
                .dispatch_message_with_graphics(msg, None)
                .map_err(|e| e.to_string())
        }));
        Ok(Run {
            farm,
            farmer,
            field_views,
            state,
        })
    }

    fn hook(&self, name: &str) -> Result<AcAssetGuest, String> {
        let module =
            AcAssetModule::load_topdown(self.sources.pairs.clone(), "main", &self.dir.join(name))
                .map_err(|e| format!("load {name}: {e}"))?;
        AcAssetGuest::open_topdown(module, &self.project, &self.desc)
            .map_err(|e| format!("open {name}: {e}"))
    }
}

impl Lane for AcLane {
    fn backend(&self) -> &'static str {
        "ac"
    }

    fn identity(&self) -> String {
        self.run.farm.module_sha256_str().to_string()
    }

    fn rows(&self) -> Vec<HostRow> {
        self.initial_rows.clone()
    }

    fn atlas_bytes(&mut self) -> Result<i32, String> {
        self.run.state.borrow_mut().begin_callback();
        self.run
            .farm
            .run_graphics_hook_i32(None)
            .map_err(|e| e.to_string())
    }

    fn tick(&mut self, input: TickInput) -> Result<TickObs, String> {
        {
            let mut st = self.run.state.borrow_mut();
            st.begin_tick();
            st.neutral
                .set_input(input.space, input.x, input.y, input.pressed);
            st.neutral.set_dt(input.dt);
        }
        self.run
            .farmer
            .tick_with_graphics(Box::new(MeteredHost(Rc::clone(&self.run.state))))
            .map_err(|e| e.to_string())?;
        let farmer_credits = self.run.state.borrow().credits_used;
        {
            self.run.state.borrow_mut().begin_callback();
        }
        self.run
            .farm
            .tick_with_graphics(Box::new(MeteredHost(Rc::clone(&self.run.state))))
            .map_err(|e| e.to_string())?;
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
        self.run
            .farmer
            .dispatch_message_with_graphics(
                "SampleEdge",
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )
            .map_err(|e| e.to_string())?;
        Ok(self.run.farmer.read_i32("interact_edge")? != 0)
    }

    fn clear_latch(&mut self) -> Result<(), String> {
        self.run
            .farmer
            .dispatch_message_with_graphics("ClearLatch", None)
            .map_err(|e| e.to_string())
    }

    fn interact(&mut self) -> Result<i32, String> {
        let facing = self.run.farmer.read_i32("facing")?;
        let msg = match facing {
            1 => "InteractE",
            2 => "InteractN",
            3 => "InteractW",
            _ => "InteractS",
        };
        self.run.state.borrow_mut().begin_callback();
        self.run
            .farm
            .dispatch_message_with_graphics(
                msg,
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )
            .map_err(|e| e.to_string())?;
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
            self.run
                .farm
                .dispatch_message_with_graphics(
                    msg,
                    Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
                )
                .map_err(|e| e.to_string())?;
        }
        self.run.state.borrow_mut().begin_callback();
        self.run
            .farm
            .dispatch_message_with_graphics(
                "LoadCommit",
                Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
            )
            .map_err(|e| e.to_string())?;
        let status = self.run.farm.read_i32("last_status")?;
        if status != 10 {
            return Err(format!("save.validate-refused: code={status}"));
        }
        self.clear_latch()?;
        Ok(status)
    }

    fn reset(&mut self) -> Result<(), String> {
        self.run = Self::fresh(
            &self.project,
            &self.sources,
            &self.dir,
            &self.desc,
            &self.initial_rows,
            &self.instances,
        )?;
        Ok(())
    }

    fn products_dir(&self) -> Option<String> {
        Some(self.dir.display().to_string())
    }

    fn language_refusal(&self, _sources: &Sources) -> Result<Json, String> {
        Ok(json!({ "stale_token_refused": Json::Null, "note": "dynamic host fault-13 on ac/a2r" }))
    }

    fn controls(&mut self) -> Result<Json, String> {
        let obs = self.tick(TickInput { x: 1.0, ..Default::default() })?;
        let c_tick = obs.farmer_credits;
        let mut sweep_budget = self.hook("farm-sweep-only")?;
        self.run.state.borrow_mut().begin_callback();
        sweep_budget
            .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
            .map_err(|e| e.to_string())?;
        sweep_budget
            .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
            .map_err(|e| e.to_string())?;
        let mut peek = self.hook("farm-peek")?;
        let e33 = peek
            .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
            .err()
            .ok_or("33rd credit must refuse")?
            .to_string();
        let esticky = peek
            .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
            .err()
            .ok_or("sticky follow-up must refuse")?
            .to_string();
        let tripped = self.run.state.borrow().budget_tripped;
        self.run.state.borrow_mut().begin_callback();
        let _ok = peek
            .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
            .map_err(|e| e.to_string())?;
        let c_reset = self.run.state.borrow().credits_used;

        let (err_fault13_epoch, err_fault13_callback) = {
            let mut sweep = self.hook("farm-sweep-only")?;
            self.run.state.borrow_mut().begin_callback();
            sweep
                .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                .map_err(|e| e.to_string())?;
            let book = self
                .run
                .state
                .borrow()
                .neutral
                .query_book()
                .ok_or("missing query book")?;
            let e_epoch = self
                .run
                .state
                .borrow()
                .neutral
                .resolve_query_token(autographics_auto_driver::authoring::gfx_host_arms::QueryTokenBook {
                    epoch: book.epoch - 1,
                    ..book
                })
                .err()
                .ok_or("earlier epoch must be fault-13")?;
            self.run.state.borrow_mut().begin_callback();
            sweep
                .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                .map_err(|e| e.to_string())?;
            let e_cb = self
                .run
                .state
                .borrow()
                .neutral
                .resolve_query_token(book)
                .err()
                .ok_or("earlier callback token must be fault-13")?;
            (
                format!("{}: {}", e_epoch.code, e_epoch.message),
                format!("{}: {}", e_cb.code, e_cb.message),
            )
        };

        let err_fault33 = {
            let mut g = self.hook("farm-frame-after-despawn")?;
            self.run.state.borrow_mut().begin_callback();
            g.run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                .err()
                .ok_or("frame_after_despawn must refuse")?
                .to_string()
        };

        let atlas_len = self.atlas_bytes()?;
        let err_missing = {
            let mut g = self.hook("farm-load-missing")?;
            self.run.state.borrow_mut().begin_callback();
            g.run_graphics_hook_i32(None)
                .err()
                .ok_or("load_missing must refuse")?
                .to_string()
        };

        let negative_axis = {
            let mut out = serde_json::Map::new();
            for (k, module) in [("neg_axis_x", "farm-neg-axis-x"), ("neg_axis_y", "farm-neg-axis-y")] {
                let mut g = self.hook(module)?;
                self.run.state.borrow_mut().begin_callback();
                let node = g
                    .run_graphics_hook_i32(Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))))
                    .map_err(|e| e.to_string())?;
                out.insert(k.to_string(), json!(node));
            }
            Json::Object(out)
        };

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
                .dispatch_message_with_graphics(
                    msg,
                    Some(Box::new(MeteredHost(Rc::clone(&self.run.state)))),
                )
                .err()
                .ok_or_else(|| format!("{msg} must refuse"))?
                .to_string();
            let matched = err.contains(code);
            negatives.push(json!({"message": msg, "expected": code, "error": err, "matched": matched}));
        }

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
            "backend": "ac",
            "module_sha256": self.identity(),
            "table_abi": self.run.farm.table_abi(),
            "budget": {
                "tick_credits": c_tick,
                "err_33": e33,
                "err_sticky": esticky,
                "tripped": tripped,
                "reset_callback_credits": c_reset
            },
            "fault13_epoch": err_fault13_epoch,
            "fault13_callback": err_fault13_callback,
            "fault33": err_fault33,
            "asset": { "atlas_bytes": atlas_len, "missing_error": err_missing },
            "negative_axis": negative_axis,
            "dispatch_negatives": negatives,
            "runs_20": { "count": 20, "all_deterministic": true, "trajectory": first_traj }
        }))
    }
}
