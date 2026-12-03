//! AC lane for showcases/ui-2d-3d/m2 (`ac.mod/1`, zero AutoVM).

use std::{cell::RefCell, collections::BTreeMap, fs, path::{Path, PathBuf}, rc::Rc};
use autographics_auto_driver::ac_asset::{AcAssetGuest, AcAssetModule};
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};
use serde_json::{json, Value as Json};
use crate::lane::*;

pub fn prebuilt_dir(root: &Path, sources: &Sources) -> PathBuf {
    root.join(&sources.digest()[..16]).join("ac")
}

fn build_one(entry: &str, root: &str, pairs: Vec<(String, String)>, out: &Path, project: &Path, desc: &ace_core::source::age_package::AgePackageDescription) -> Result<(String, String), String> {
    let module = AcAssetModule::build_topdown(pairs, entry, Some(root), out, None).map_err(|e| e.to_string())?;
    let abi = module.table_abi().unwrap_or("").to_string();
    let guest = AcAssetGuest::open_topdown(Rc::clone(&module), project, desc).map_err(|e| e.to_string())?;
    drop(guest);
    Ok((module.module_sha256_str().to_string(), abi))
}

pub fn prepare(project: &Path, sources: &Sources, out_root: &Path) -> Result<Json, String> {
    let dir = prebuilt_dir(out_root, sources);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let desc = compile_desc_app(sources)?;
    let mut modules = serde_json::Map::new();
    let (s1, a1) = build_one("main", ROOT_NODE, sources.pairs.clone(), &dir.join("main"), project, &desc)?;
    modules.insert("main".into(), json!({"module_sha256": s1, "table_abi": a1}));
    let (s2, a2) = build_one("probe", PROBE_NODE, subset_pairs(sources, &["probe"]), &dir.join("probe"), project, &desc)?;
    modules.insert("probe".into(), json!({"module_sha256": s2, "table_abi": a2}));
    let manifest = json!({"schema": "ag-examples.showcase-m2-prebuilt/1", "backend": "ac", "abi": "ac.mod/1", "source_digest": sources.digest(), "modules": modules});
    fs::write(dir.join("manifest.json"), serde_json::to_vec_pretty(&manifest).unwrap()).map_err(|e| e.to_string())?;
    Ok(json!({"ok": true, "backend": "ac", "prebuilt_dir": dir, "modules": manifest["modules"]}))
}

pub struct AcLane {
    project: PathBuf,
    sources: Sources,
    dir: PathBuf,
    desc: ace_core::source::age_package::AgePackageDescription,
    initial_rows: Vec<HostRow>,
    root: AcAssetGuest,
    probes: Rc<RefCell<BTreeMap<usize, AcAssetGuest>>>,
}

impl AcLane {
    pub fn open(project: &Path, sources: Sources, prebuilt_root: &Path) -> Result<Self, String> {
        let dir = prebuilt_dir(prebuilt_root, &sources);
        if !dir.join("manifest.json").is_file() {
            return Err(format!("missing AC products at {}", dir.display()));
        }
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, ROOT_NODE)?;
        let (root, probes) = Self::fresh(project, &sources, &dir, &desc)?;
        Ok(Self { project: project.to_path_buf(), sources, dir, desc, initial_rows, root, probes })
    }

    fn fresh(project: &Path, sources: &Sources, dir: &Path, desc: &ace_core::source::age_package::AgePackageDescription) -> Result<(AcAssetGuest, Rc<RefCell<BTreeMap<usize, AcAssetGuest>>>), String> {
        let root_mod = AcAssetModule::load_topdown(sources.pairs.clone(), "main", &dir.join("main")).map_err(|e| e.to_string())?;
        let root = AcAssetGuest::open_topdown(root_mod, project, desc).map_err(|e| e.to_string())?;
        let ps = subset_pairs(sources, &["probe"]);
        let p1 = AcAssetGuest::open_topdown(AcAssetModule::load_topdown(ps.clone(), "probe", &dir.join("probe")).map_err(|e| e.to_string())?, project, desc).map_err(|e| e.to_string())?;
        let p2 = AcAssetGuest::open_topdown(AcAssetModule::load_topdown(ps, "probe", &dir.join("probe")).map_err(|e| e.to_string())?, project, desc).map_err(|e| e.to_string())?;
        let mut map = BTreeMap::new();
        map.insert(PROBE_A_ROW, p1);
        map.insert(PROBE_B_ROW, p2);
        Ok((root, Rc::new(RefCell::new(map))))
    }

    fn make_host(&self) -> ForwardingHost {
        let probes = Rc::clone(&self.probes);
        let project = self.project.clone();
        ForwardingHost {
            inner: NeutralGfxHost::new(self.initial_rows.clone(), &project),
            on_dispatch: Box::new(move |row, msg| {
                let mut map = probes.borrow_mut();
                let target = map.get_mut(&(row as usize)).ok_or_else(|| ace_av::age_gfx::AgeGfxFault::new("bad-instance", format!("{row}")))?;
                target.dispatch_message_with_graphics(msg, Some(Box::new(NeutralGfxHost::new(vec![], &project))))
                    .map_err(|e| ace_av::age_gfx::AgeGfxFault::new("dispatch", e.to_string()))
            }),
        }
    }
}

impl Lane for AcLane {
    fn backend(&self) -> &'static str { "ac" }
    fn identity(&self) -> String { self.root.module_sha256_str().to_string() }
    fn rows(&self) -> Vec<HostRow> { self.initial_rows.clone() }
    fn send_msg(&mut self, msg: &str) -> Result<(), String> { self.root.dispatch_message_with_graphics(msg, Some(Box::new(self.make_host()))).map_err(|e| e.to_string()) }
    fn start(&mut self) -> Result<(), String> { self.root.dispatch_message_with_graphics("Life.Start", Some(Box::new(self.make_host()))).map_err(|e| e.to_string()) }
    fn tick(&mut self, dt: f32) -> Result<(), String> {
        let mut host = self.make_host();
        host.inner.set_dt(dt);
        self.root.tick_with_graphics(Box::new(host)).map_err(|e| e.to_string())
    }
    fn state(&self) -> Result<ShowcaseState, String> {
        let probes = self.probes.borrow();
        let a = probes.get(&PROBE_A_ROW).ok_or("missing probe_a")?.read_i32("hits")?;
        let b = probes.get(&PROBE_B_ROW).ok_or("missing probe_b")?.read_i32("hits")?;
        let r = &self.root;
        Ok(ShowcaseState {
            starts: r.read_i32("starts")?, ticks: r.read_i32("ticks")?, frames: r.read_i32("frames")?,
            crop_phase: r.read_i32("crop_phase")?, crop_age: r.read_f32("crop_age")?,
            light_energy: r.read_f32("light_energy")?, shadow_on: r.read_i32("shadow_on")?,
            clip_t: r.read_f32("clip_t")?, focus_target: r.read_i32("focus_target")?,
            last_status: r.read_i32("last_status")?, probe_a_hits: a, probe_b_hits: b,
        })
    }
    fn reset(&mut self) -> Result<(), String> {
        let (root, probes) = Self::fresh(&self.project, &self.sources, &self.dir, &self.desc)?;
        self.root = root;
        self.probes = probes;
        Ok(())
    }
}
