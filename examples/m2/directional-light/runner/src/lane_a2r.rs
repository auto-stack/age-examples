//! A2R lane for examples/m2/directional-light: real `ace-a2x-rust` -> `rustc` cdylib (`a2r.mod/1`).
//! Zero AutoVM, zero `.rs` shipped, zero fallback.

use std::{
    cell::RefCell,
    collections::BTreeMap,
    fs,
    path::{Path, PathBuf},
    rc::Rc,
};

use autographics_auto_driver::a2r_asset::{A2rAssetGuest, A2rAssetModule};
use autographics_auto_driver::authoring::gfx_host_arms::{HostRow, NeutralGfxHost};
use serde_json::{json, Value as Json};

use crate::lane::*;

pub fn prebuilt_dir(root: &Path, sources: &Sources) -> PathBuf {
    root.join(&sources.digest()[..16]).join("a2r")
}

fn build_one(
    entry: &str,
    root: &str,
    pairs: Vec<(String, String)>,
    out: &Path,
    project: &Path,
) -> Result<(String, String), String> {
    let module = A2rAssetModule::build_topdown(pairs, entry, Some(root), out, None)
        .map_err(|e| e.to_string())?;
    let receipt: Json = serde_json::from_str(
        &fs::read_to_string(out.join(format!("{entry}.a2rmod.json")))
            .map_err(|e| e.to_string())?,
    )
    .map_err(|e| e.to_string())?;
    let abi = receipt["abi"].as_str().unwrap_or("").to_string();
    let guest = A2rAssetGuest::open_topdown(Rc::clone(&module), project)?;
    drop(guest);
    Ok((module.module_sha256().to_string(), abi))
}

pub fn prepare(project: &Path, sources: &Sources, out_root: &Path) -> Result<Json, String> {
    let dir = prebuilt_dir(out_root, sources);
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(&dir).map_err(|e| format!("{}: {e}", dir.display()))?;
    let mut modules = serde_json::Map::new();

    let (sha_rig, abi_rig) = build_one(
        "main",
        RIG_NODE,
        sources.pairs.clone(),
        &dir.join("main"),
        project,
    )?;
    modules.insert("main".into(), json!({"module_sha256": sha_rig, "table_abi": abi_rig, "root": RIG_NODE}));

    let (sha_m, abi_m) = build_one(
        "scene",
        MARKER_NODE,
        subset_pairs(sources, &["scene"]),
        &dir.join("scene"),
        project,
    )?;
    modules.insert("scene".into(), json!({"module_sha256": sha_m, "table_abi": abi_m, "root": MARKER_NODE}));

    let manifest = json!({
        "schema": "ag-examples.directional-light-prebuilt/1",
        "backend": "a2r",
        "abi": "a2r.mod/1",
        "source_digest": sources.digest(),
        "entry": "main",
        "entry_node": RIG_NODE,
        "modules": modules,
    });
    fs::write(
        dir.join("manifest.json"),
        serde_json::to_vec_pretty(&manifest).map_err(|e| e.to_string())?,
    )
    .map_err(|e| format!("{}: {e}", dir.display()))?;
    Ok(json!({
        "ok": true,
        "backend": "a2r",
        "prebuilt_dir": dir,
        "source_digest": sources.digest(),
        "modules": manifest["modules"].clone(),
    }))
}

struct Run {
    rig: A2rAssetGuest,
    markers: Rc<RefCell<BTreeMap<usize, A2rAssetGuest>>>,
    rows: Vec<HostRow>,
}

pub struct A2rLane {
    project: PathBuf,
    sources: Sources,
    dir: PathBuf,
    initial_rows: Vec<HostRow>,
    run: Run,
}

impl A2rLane {
    pub fn open(project: &Path, sources: Sources, prebuilt_root: &Path) -> Result<Self, String> {
        let dir = prebuilt_dir(prebuilt_root, &sources);
        if !dir.join("manifest.json").is_file() {
            return Err(format!(
                "age-directional-light.prebuilt-missing: no A2R products at {} (run `prepare --backend a2r`)",
                dir.display()
            ));
        }
        let desc = compile_desc_app(&sources)?;
        let initial_rows = rows_from_description(&desc, RIG_NODE)?;
        let run = Self::fresh(project, &sources, &dir, &initial_rows)?;
        Ok(Self {
            project: project.to_path_buf(),
            sources,
            dir,
            initial_rows,
            run,
        })
    }

    fn fresh(
        project: &Path,
        sources: &Sources,
        dir: &Path,
        rows: &[HostRow],
    ) -> Result<Run, String> {
        let rig_mod = A2rAssetModule::load_topdown(sources.pairs.clone(), "main", &dir.join("main"))
            .map_err(|e| format!("load main: {e}"))?;
        let rig = A2rAssetGuest::open_topdown(rig_mod, project)
            .map_err(|e| format!("open main: {e}"))?;

        let marker_src = subset_pairs(sources, &["scene"]);
        let m1_mod = A2rAssetModule::load_topdown(marker_src.clone(), "scene", &dir.join("scene"))
            .map_err(|e| format!("load scene[1]: {e}"))?;
        let m1 = A2rAssetGuest::open_topdown(m1_mod, project)
            .map_err(|e| format!("open scene[1]: {e}"))?;
        let m2_mod = A2rAssetModule::load_topdown(marker_src, "scene", &dir.join("scene"))
            .map_err(|e| format!("load scene[2]: {e}"))?;
        let m2 = A2rAssetGuest::open_topdown(m2_mod, project)
            .map_err(|e| format!("open scene[2]: {e}"))?;

        let mut markers = BTreeMap::new();
        markers.insert(MARKER_A_ROW, m1);
        markers.insert(MARKER_B_ROW, m2);
        Ok(Run { rig, markers: Rc::new(RefCell::new(markers)), rows: rows.to_vec() })
    }

    fn make_host(&self) -> ForwardingHost {
        let markers = Rc::clone(&self.run.markers);
        let rows = self.run.rows.clone();
        let project = self.project.clone();
        ForwardingHost {
            inner: NeutralGfxHost::new(rows.clone(), &project),
            on_dispatch: Box::new(move |row, msg| {
                let mut map = markers.borrow_mut();
                let target = map.get_mut(&(row as usize)).ok_or_else(|| {
                    ace_av::age_gfx::AgeGfxFault::new("bad-instance", format!("row {row} is not a Marker"))
                })?;
                target
                    .dispatch_message_with_graphics(msg, Some(Box::new(NeutralGfxHost::new(vec![], &project))))
                    .map_err(|e| ace_av::age_gfx::AgeGfxFault::new("dispatch", e.to_string()))
            }),
        }
    }
}

impl Lane for A2rLane {
    fn backend(&self) -> &'static str {
        "a2r"
    }

    fn identity(&self) -> String {
        self.run.rig.module_sha256().to_string()
    }

    fn rows(&self) -> Vec<HostRow> {
        self.initial_rows.clone()
    }

    fn products_dir(&self) -> Option<String> {
        Some(self.dir.display().to_string())
    }

    fn send_msg(&mut self, msg: &str) -> Result<(), String> {
        let host = self.make_host();
        self.run
            .rig
            .dispatch_message_with_graphics(msg, Some(Box::new(host)))
            .map_err(|e| e.to_string())
    }

    fn tick(&mut self, dt: f32) -> Result<(), String> {
        let mut host = self.make_host();
        host.inner.set_dt(dt);
        self.run
            .rig
            .tick_with_graphics(Box::new(host))
            .map_err(|e| e.to_string())
    }

    fn state(&self) -> Result<LightRigState, String> {
        let markers = self.run.markers.borrow();
        let a_hits = markers.get(&MARKER_A_ROW).ok_or("missing marker_a")?.read_i32("hits")?;
        let b_hits = markers.get(&MARKER_B_ROW).ok_or("missing marker_b")?.read_i32("hits")?;
        let r = &self.run.rig;
        Ok(LightRigState {
            dir_x: r.read_f32("dir_x")?,
            dir_y: r.read_f32("dir_y")?,
            dir_z: r.read_f32("dir_z")?,
            energy: r.read_f32("energy")?,
            col_r: r.read_f32("col_r")?,
            col_g: r.read_f32("col_g")?,
            col_b: r.read_f32("col_b")?,
            shadow_on: r.read_i32("shadow_on")?,
            caster_x: r.read_f32("caster_x")?,
            caster_y: r.read_f32("caster_y")?,
            caster_z: r.read_f32("caster_z")?,
            light_count: r.read_i32("light_count")?,
            scale_mode: r.read_i32("scale_mode")?,
            last_status: r.read_i32("last_status")?,
            bad_nan: r.read_i32("bad_nan")?,
            marker_a_hits: a_hits,
            marker_b_hits: b_hits,
        })
    }

    fn reset(&mut self) -> Result<(), String> {
        self.run = Self::fresh(&self.project, &self.sources, &self.dir, &self.initial_rows)?;
        Ok(())
    }

    fn controls(&mut self) -> Result<Json, String> {
        Ok(json!({ "ok": true, "backend": "a2r", "abi": "a2r.mod/1" }))
    }

    fn language_refusal(&self, sources: &Sources) -> Result<Json, String> {
        span_error_refusal(sources)
    }
}
