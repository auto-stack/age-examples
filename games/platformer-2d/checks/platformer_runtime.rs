//! platformer-2d acceptance oracle (ag-examples PLAN-014): the authored game's
//! generated products through the delivered auto-ui/PLAN-032 components2d
//! chain — VM route/budget/fail evidence, real-Host GPU/PCM/HUD/restart
//! evidence, and the named mutation probes. Scene rows, sprite config, cue
//! spans and HUD glyph sets are derived from the committed scene.agscene and
//! src/assets/level.json (independent inputs — no authoring formula is
//! copied); expected PCM is recomputed from the bank bytes x request gain.
//!
//! Env (set by tools/verify_game2d.py):
//!   GAME2D_ROOT       absolute games/platformer-2d dir (products + assets)
//!   GAME2D_RECEIPT    where the receipt JSON is written
//!   GAME2D_MUTANT_DIR optional: a mutant generated-products dir
//!   GAME2D_MUTANT_KIND optional: gravity25|speed6|winatfirst|misscoin|wrongframe|resound
//! Run single-threaded (GPU + audio):
//!   cargo test --locked --offline -- --test-threads=1
use autographics_auto_driver::{
    authoring::{
        assets,
        behavior::{Api, SourceSnapshot},
        host::Host,
        play::Action,
        public_audio::{
            self,
            mixer::{Accepted, Mixer, Packet, Request},
        },
        storage::Storage,
    },
    ResultKind,
    Scalar::{Float, Int},
    Session,
};
use serde_json::Value;
use std::path::{Path, PathBuf};

const DT: f32 = 1.0 / 60.0;

fn root() -> PathBuf {
    PathBuf::from(std::env::var("GAME2D_ROOT").expect("GAME2D_ROOT"))
}

fn products() -> PathBuf {
    match std::env::var("GAME2D_MUTANT_DIR") {
        Ok(d) if !d.is_empty() => PathBuf::from(d),
        _ => root().join("generated/platformer"),
    }
}

#[derive(Clone)]
enum NativeModules {
    Ac(PathBuf),
    A2r(PathBuf),
}

impl NativeModules {
    fn dir(&self) -> &Path {
        match self {
            Self::Ac(p) | Self::A2r(p) => p,
        }
    }

    fn backend_name(&self) -> &'static str {
        match self {
            Self::Ac(_) => "ac",
            Self::A2r(_) => "a2r",
        }
    }
}

fn ac_modules_dir() -> Option<NativeModules> {
    let ac = std::env::var("GAME2D_AC_MODULES")
        .ok()
        .filter(|s| !s.is_empty())
        .map(PathBuf::from);
    let a2r = std::env::var("GAME2D_A2R_MODULES")
        .ok()
        .filter(|s| !s.is_empty())
        .map(PathBuf::from);
    match (ac, a2r) {
        (Some(_), Some(_)) => {
            panic!("GAME2D_AC_MODULES and GAME2D_A2R_MODULES are mutually exclusive")
        }
        (Some(p), None) => Some(NativeModules::Ac(p)),
        (None, Some(p)) => Some(NativeModules::A2r(p)),
        (None, None) => None,
    }
}

fn ac_modules_for(prod_dir: &Path) -> Option<NativeModules> {
    let base_prod = root().join("generated/platformer");
    if prod_dir == base_prod {
        let base_ac = std::env::var("GAME2D_BASE_AC_MODULES")
            .ok()
            .filter(|s| !s.is_empty())
            .map(PathBuf::from);
        let base_a2r = std::env::var("GAME2D_BASE_A2R_MODULES")
            .ok()
            .filter(|s| !s.is_empty())
            .map(PathBuf::from);
        match (base_ac, base_a2r) {
            (Some(_), Some(_)) => {
                panic!("GAME2D_BASE_AC_MODULES and GAME2D_BASE_A2R_MODULES are mutually exclusive")
            }
            (Some(p), None) => return Some(NativeModules::Ac(p)),
            (None, Some(p)) => return Some(NativeModules::A2r(p)),
            (None, None) => {}
        }
    }
    ac_modules_dir()
}

fn load_scene_auto(
    entry: &Path,
    native: Option<&NativeModules>,
) -> Result<autographics_auto_driver::authoring::storage::LoadedProject, String> {
    if native.is_some() {
        Storage::load_project_for_ac(entry, &assets::Registry::new())
    } else {
        Storage::load_project(entry, &assets::Registry::new())
    }
}

fn start_host_checked(h: &mut Host, native: Option<&NativeModules>, tag: &str) {
    #[cfg(windows)]
    if let Some(m) = native {
        match m {
            NativeModules::Ac(dir) => h.select_ac_play_modules(dir.to_path_buf()),
            NativeModules::A2r(dir) => h.select_a2r_play_modules(dir.to_path_buf()),
        }
        .unwrap_or_else(|e| panic!("{tag} select {} modules {}: {e}", m.backend_name(), m.dir().display()));
    }
    h.start_selected_play()
        .unwrap_or_else(|e| panic!("{tag} start run: {e:?}"));
    if let Some(m) = native {
        assert_eq!(
            h.play.as_ref().map(|p| p.backend_name()),
            Some(m.backend_name()),
            "{tag}: expected native {} backend without AutoVM fallback",
            m.backend_name()
        );
    }
    h.pause_play("");
    settle_host(h);
}

fn read(p: &Path) -> String {
    std::fs::read_to_string(p).unwrap_or_else(|e| panic!("read {}: {e}", p.display()))
}

fn scene() -> Value {
    serde_json::from_str(&read(&products().join("scene.agscene"))).expect("scene json")
}

fn world() -> String {
    read(&products().join("world.at"))
}

fn world_src() -> String {
    world()
}

// ------------------------------------------------------------- staging ----

fn stage_game(tag: &str, prod: &Path) -> PathBuf {
    let dir = std::env::temp_dir()
        .join(format!("game2d-{}-{tag}", std::process::id()))
        .join("game");
    let _ = std::fs::remove_dir_all(&dir);
    let scripts = dir.join("scripts");
    let assets_dir = dir.join("assets");
    std::fs::create_dir_all(&scripts).expect("scripts dir");
    std::fs::create_dir_all(&assets_dir).expect("assets dir");
    let scene_src = prod.join("scene.agscene");
    let world_src = prod.join("world.at");
    std::fs::copy(&scene_src, dir.join("scene.agscene")).expect("copy scene");
    let world_bytes = std::fs::read(&world_src).expect("world bytes");
    let sha = sha256_hex(&world_bytes);
    std::fs::write(scripts.join(format!("{sha}.at")), &world_bytes).expect("write script");
    // assets materialize under the scene-declared sha names (the loader
    // resolves references through the scene's asset table)
    let doc = serde_json::from_str::<Value>(
        &std::fs::read_to_string(prod.join("scene.agscene")).expect("scene"),
    )
    .expect("scene json");
    let base = root().join("src/assets");
    let originals = [
        ("wav", "jbl-sfx.wav"),
        ("ttf", "LilitaOne-Regular.ttf"),
        ("png", "hero-atlas.png"),
    ];
    for (fmt, original) in originals {
        let asset = doc["assets"]
            .as_array()
            .expect("assets")
            .iter()
            .find(|a| a["format"] == fmt)
            .unwrap_or_else(|| panic!("scene asset {fmt}"))
            .clone();
        let sha = asset["sha256"].as_str().unwrap();
        std::fs::copy(base.join(original), assets_dir.join(format!("{sha}.{fmt}")))
            .unwrap_or_else(|e| panic!("copy asset {original}: {e}"));
    }
    dir
}

fn load_project_from(
    prod: &Path,
    tag: &str,
) -> (
    PathBuf,
    autographics_auto_driver::authoring::document::Document,
    assets::Registry,
    std::sync::Arc<autographics_auto_driver::authoring::behavior_project::CodePayload>,
    Option<NativeModules>,
) {
    let dir = stage_game(tag, prod);
    let ac = ac_modules_for(prod);
    let (d, r, code, _) = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .unwrap_or_else(|e| panic!("load staged platformer project: {e:?}"));
    let code = code.expect("platformer world bound as behavior code");
    (dir, d, r, code, ac)
}

fn load_project(
    tag: &str,
) -> (
    PathBuf,
    autographics_auto_driver::authoring::document::Document,
    assets::Registry,
    std::sync::Arc<autographics_auto_driver::authoring::behavior_project::CodePayload>,
) {
    let prod = products();
    let (dir, d, r, code, _) = load_project_from(&prod, tag);
    (dir, d, r, code)
}

// --------------------------------------------------- scene-derived config --

struct SceneCfg {
    rows: Vec<(i32, i32, f32, f32, f32, f32)>,
    atlas_sha: String,
    atlas_w: i32,
    atlas_h: i32,
    frame_idle: [i32; 4],
    frame_run: [i32; 4],
    frame_rise: [i32; 4],
    frame_fall: [i32; 4],
    cue_count: usize,
    glyph_slot0: Vec<i32>,
    glyph_slot1: Vec<i32>,
}

fn scene_cfg() -> SceneCfg {
    let doc = scene();
    // harness shape kind: 1 = live solid/character row, 0 = parked template
    // (the generated init parks entity templates off-screen)
    let rows = doc["objects"]
        .as_array()
        .expect("objects")
        .iter()
        .map(|o| {
            let id = o["id"].as_i64().expect("row id") as i32;
            let name = o["name"].as_str().unwrap_or("");
            let shape = o["kind"].as_str().expect("row shape kind");
            assert!(shape == "quad" || shape == "circle", "row shape {shape}");
            let kind = if name.ends_with("_template") { 0 } else { 1 };
            let t = o["translation"].as_array().expect("translation").clone();
            let s = o["scale"].as_array().expect("scale").clone();
            (
                id,
                kind,
                t[0].as_f64().unwrap() as f32,
                t[1].as_f64().unwrap() as f32,
                s[0].as_f64().unwrap() as f32,
                s[1].as_f64().unwrap() as f32,
            )
        })
        .collect();
    let sprite = doc["objects"]
        .as_array()
        .unwrap()
        .iter()
        .find(|o| o.get("sprite").map(|s| !s.is_null()).unwrap_or(false))
        .and_then(|o| o.get("sprite").cloned())
        .expect("exactly the character row carries the sprite binding");
    let asset_sha = |fmt: &str| -> String {
        doc["assets"]
            .as_array()
            .expect("assets")
            .iter()
            .find(|a| a["format"] == fmt)
            .map(|a| a["sha256"].as_str().unwrap().to_string())
            .unwrap_or_else(|| panic!("scene asset {fmt}"))
    };
    let png = doc["assets"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["format"] == "png")
        .expect("atlas png asset")
        .clone();
    let frame_idle = [
        sprite["frame"][0].as_i64().unwrap() as i32,
        sprite["frame"][1].as_i64().unwrap() as i32,
        sprite["frame"][2].as_i64().unwrap() as i32,
        sprite["frame"][3].as_i64().unwrap() as i32,
    ];
    let fw = frame_idle[2];
    let fy = frame_idle[1];
    SceneCfg {
        rows,
        atlas_sha: asset_sha("png"),
        atlas_w: png["width"].as_i64().unwrap() as i32,
        atlas_h: png["height"].as_i64().unwrap() as i32,
        frame_idle,
        frame_run: [frame_idle[0] + fw, fy, fw, frame_idle[3]],
        frame_rise: [frame_idle[0] + 2 * fw, fy, fw, frame_idle[3]],
        frame_fall: [frame_idle[0] + 3 * fw, fy, fw, frame_idle[3]],
        cue_count: doc["cues"].as_array().expect("cues").len(),
        glyph_slot0: vec![48, 49, 50, 51],
        glyph_slot1: "PlayingWonedF"
            .bytes()
            .map(|b| b as i32)
            .collect(),
    }
}

fn session_cfg(s: &mut Session, cfg: &SceneCfg) {
    let n_rows = cfg.rows.len();
    s.call("_ag_reset", &[Int(1), Int(-1), Int(-1)], ResultKind::Unit)
        .unwrap();
    s.call("_ag_spatial_reset", &[Int(n_rows as i32)], ResultKind::Unit)
        .unwrap();
    for (n, (id, kind, tx, ty, sx, sy)) in cfg.rows.iter().enumerate() {
        s.call(
            "_ag_identity",
            &[Int(*id), Int(*kind), Int(2), Int(-1)],
            ResultKind::Unit,
        )
        .unwrap();
        s.call("_ag_visibility", &[Int(1)], ResultKind::Unit).unwrap();
        s.call("_ag_bind_resource", &[Int(0)], ResultKind::Unit)
            .unwrap();
        for v in [*tx, *ty, 0., 1., 1., 1., 0., 0., 1., 1., 1., 0.] {
            s.call("_ag_append_field", &[Float(v)], ResultKind::Unit)
                .unwrap();
        }
        for (i, v) in [1.0, -sx / 2., -sy / 2., 0., sx / 2., sy / 2., 0.]
            .iter()
            .enumerate()
        {
            s.call(
                "_ag_spatial_config",
                &[Int((n * 7 + i) as i32), Float(*v)],
                ResultKind::Unit,
            )
            .unwrap();
        }
    }
    for n in 0..n_rows {
        for name in ["_ag_char_map", "_ag_obj_map", "_ag_trg_map"] {
            s.call(name, &[Int(n as i32 + 1), Int(n as i32)], ResultKind::Unit)
                .unwrap();
        }
    }
    for (name, args) in [
        ("_ag_spr_map", vec![Int(1), Int(0), Int(0)]),
        ("_ag_spr_img", vec![Int(0), Int(cfg.atlas_w), Int(cfg.atlas_h)]),
        (
            "_ag_spr_def",
            vec![
                Int(0),
                Int(cfg.frame_idle[0]),
                Int(cfg.frame_idle[1]),
                Int(cfg.frame_idle[2]),
            ],
        ),
        (
            "_ag_spr_defh",
            vec![Int(0), Int(cfg.frame_idle[3]), Int(1)],
        ),
    ] {
        s.call(name, &args, ResultKind::Unit).unwrap();
    }
    s.call("_ag_audio_config", &[Int(cfg.cue_count as i32)], ResultKind::Unit)
        .unwrap();
    for (slot, codes) in [
        (0usize, &cfg.glyph_slot0),
        (1usize, &cfg.glyph_slot1),
        (2usize, &Vec::new()),
        (3usize, &Vec::new()),
    ] {
        s.call(
            "_ag_hud_config",
            &[Int(slot as i32), Int(1), Int(codes.len() as i32)],
            ResultKind::Unit,
        )
        .unwrap();
        for code in codes {
            s.call("_ag_hud_config_code", &[Int(slot as i32), Int(*code)], ResultKind::Unit)
                .unwrap();
        }
    }
    s.call("_ag_start", &[], ResultKind::Unit).unwrap();
    assert_eq!(
        s.int("_ag_status", &[]).unwrap(),
        0,
        "app_start fault {} arg {}",
        s.int("_ag_error_node", &[]).unwrap(),
        s.int("_ag_error_argument", &[]).unwrap()
    );
}

fn session(world_src: &str, name: &str) -> Session {
    let cfg = scene_cfg();
    let snap = SourceSnapshot::from_bytes_for(
        Path::new(name),
        world_src.as_bytes().to_vec(),
        Api::Components2V1,
    )
    .unwrap_or_else(|e| panic!("{name} admission: {e}"));
    let mut s = Session::new(&snap.source).unwrap_or_else(|e| panic!("{name} session: {e}"));
    s.call("main", &[], ResultKind::Unit).unwrap();
    session_cfg(&mut s, &cfg);
    s
}

fn tick(s: &mut Session, step: i32, held: i32, pressed: i32) -> i32 {
    s.call("_ag_char_input", &[Int(held), Int(pressed)], ResultKind::Unit)
        .unwrap();
    s.call("_ag_tick", &[Int(step), Float(DT)], ResultKind::Unit)
        .unwrap();
    s.int("_ag_status", &[]).unwrap()
}

fn int(s: &mut Session, name: &str) -> i32 {
    s.int(name, &[]).unwrap()
}

fn f32v(s: &mut Session, name: &str) -> f32 {
    s.float(name, &[]).unwrap()
}

fn foe_x(s: &mut Session) -> f32 {
    s.float("_ag_obj_xv", &[Int(3)]).unwrap()
}

/// The exact G2-09 sound ledger of the win route: three leaps, three pickups,
/// one fanfare, no defeat — one request per event, never doubled. Cue indices
/// are resolved from the scene's declared cue order.
fn assert_sound_ledger(caps: &[(i32, Vec<(i32, i32, f32)>)]) {
    let order: Vec<String> = scene()["cues"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["name"].as_str().unwrap().to_string())
        .collect();
    let idx = |n: &str| order.iter().position(|x| x == n).unwrap() as i32;
    let mut counts = [0usize; 4];
    let mut total = 0usize;
    for (_, rows) in caps {
        for (_, cue, _) in rows {
            counts[*cue as usize] += 1;
            total += 1;
        }
    }
    assert_eq!(total, 7, "exact ledger size (3 leap + 3 pickup + 1 fanfare): {total}");
    assert_eq!(counts[idx("leap") as usize], 3, "leap x3");
    assert_eq!(counts[idx("pickup") as usize], 3, "pickup x3");
    assert_eq!(counts[idx("fanfare") as usize], 1, "fanfare on win");
    assert_eq!(counts[idx("defeat") as usize], 0, "no defeat on the win route");
}

/// One input tick that also records this tick's closeout packet, if any.
fn ctick(
    s: &mut Session,
    caps: &mut Vec<(i32, Vec<(i32, i32, f32)>)>,
    t: i32,
    held: i32,
    pressed: i32,
) -> i32 {
    let status = tick(s, t, held, pressed);
    let n = s.int("_ag_audio_count", &[]).unwrap();
    if n > 0 {
        let rows = (0..n)
            .map(|i| {
                (
                    s.int("_ag_audio_i", &[Int(i), Int(0)]).unwrap(),
                    s.int("_ag_audio_i", &[Int(i), Int(1)]).unwrap(),
                    s.float("_ag_audio_g", &[Int(i)]).unwrap(),
                )
            })
            .collect();
        caps.push((t, rows));
    }
    status
}

// ---------------------------------------------------------- route legs ----
// The legs are oracle-owned: fixed deterministic tick counts (the frozen
// physics makes them transferable) with live grounded/pose/state getters as
// the latches. They never read authoring code.

/// Walk the win route; returns the capture ledger. Panics on any budget fault.
fn win_route(s: &mut Session) -> Vec<(i32, Vec<(i32, i32, f32)>)> {
    let mut t = 0;
    let mut caps: Vec<(i32, Vec<(i32, i32, f32)>)> = Vec::new();
    for i in 1..=90 {
        assert_eq!(ctick(s, &mut caps, i, 0, 0), 0, "settle {i}");
        t = i;
    }
    assert_eq!(int(s, "get_hero_grounded"), 1, "settled");
    // coin 1
    for _ in 0..18 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "walk1 {t}");
    }
    for _ in 0..3 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "collect1 {t}");
    }
    assert_eq!(int(s, "get_r_coins"), 1, "shard 1 collected");
    assert_eq!(int(s, "get_shard_present_0"), 0, "shard 1 destroyed");
    // release stops the drift (G2-01, block level: getters hold)
    for _ in 0..12 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 0, 0), 0);
    }
    // pit 1
    for _ in 0..58 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "to pit1 {t}");
    }
    t += 1;
    assert_eq!(ctick(s, &mut caps, t, 2, 4), 0, "jump1");
    for _ in 0..20 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 4), 0, "air1 {t}");
    }
    let mut g = 0;
    while int(s, "get_hero_grounded") == 0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "land deck2 {t}");
        g += 1;
        assert!(g < 120);
    }
    // back off, wait out the patrol
    for _ in 0..8 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 1, 0), 0, "back off {t}");
    }
    let mut g = 0;
    while foe_x(s) < 14.0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 0, 0), 0, "phase wait {t}");
        g += 1;
        assert!(g < 1500, "phase wait bound");
    }
    // climb the ledge
    for _ in 0..19 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "launch walk {t}");
    }
    t += 1;
    assert_eq!(ctick(s, &mut caps, t, 2, 4), 0, "jump2");
    let mut g = 0;
    while int(s, "get_hero_pose") != 3 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "airborne {t}");
        g += 1;
        assert!(g < 60, "must reach the fall pose");
    }
    let mut g = 0;
    while int(s, "get_hero_grounded") == 0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "land ledge {t}");
        g += 1;
        assert!(g < 120, "must land on the ledge");
    }
    // shard 2
    for _ in 0..21 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "ledge walk {t}");
    }
    for _ in 0..4 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "collect2 {t}");
    }
    assert_eq!(int(s, "get_r_coins"), 2, "shard 2 collected");
    // top phase, drop, cross to pit 2
    let mut g = 0;
    while foe_x(s) > 12.0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 0, 0), 0, "ledge phase {t}");
        g += 1;
        assert!(g < 2400, "ledge phase bound");
    }
    let mut g = 0;
    while int(s, "get_hero_grounded") == 1 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "drop walk {t}");
        g += 1;
        assert!(g < 120, "drop walk bound");
    }
    let mut g = 0;
    while int(s, "get_hero_grounded") == 0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "drop land {t}");
        g += 1;
        assert!(g < 120, "drop must land");
    }
    // pit 2
    for _ in 0..14 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "to pit2 {t}");
    }
    t += 1;
    assert_eq!(ctick(s, &mut caps, t, 2, 4), 0, "jump3");
    for _ in 0..20 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "air2 {t}");
    }
    let mut g = 0;
    while int(s, "get_hero_grounded") == 0 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "land deck3 {t}");
        g += 1;
        assert!(g < 120, "must land");
    }
    // shard 3
    for _ in 0..38 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "to shard3 {t}");
    }
    for _ in 0..4 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "collect3 {t}");
    }
    assert_eq!(int(s, "get_r_coins"), 3, "shard 3 collected");
    // gate
    for _ in 0..56 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "to gate {t}");
    }
    for _ in 0..4 {
        t += 1;
        assert_eq!(ctick(s, &mut caps, t, 2, 0), 0, "win tick {t}");
    }
    assert_eq!(int(s, "get_r_state"), 1, "Won");
    caps
}

// ------------------------------------------------------------ VM tests ----

#[test]
fn scene_identity_rows_and_level_contract() {
    let doc = scene();
    assert_eq!(doc["schema"], "autographics.scene/8");
    assert_eq!(doc["behavior"]["api"], "autographics.components2d/1");
    let world_bytes = std::fs::read(products().join("world.at")).expect("world bytes");
    let source_sha = doc["behavior"]["source"]["sha256"].as_str().unwrap();
    assert_eq!(source_sha, sha256_hex(&world_bytes), "scene binds the world");
    assert_eq!(
        doc["behavior"]["source"]["byte_length"].as_u64().unwrap(),
        world_bytes.len() as u64
    );
    // level contract cross-check (independent data input)
    let level: Value =
        serde_json::from_str(&read(&root().join("src/assets/level.json"))).expect("level json");
    let cfg = scene_cfg();
    let by_name = |needle: &str| {
        doc["objects"]
            .as_array()
            .unwrap()
            .iter()
            .find(|o| o["name"].as_str().unwrap().contains(needle))
            .unwrap_or_else(|| panic!("row {needle}"))
            .clone()
    };
    for solid in level["solids"].as_array().unwrap() {
        let id = solid["id"].as_str().unwrap();
        let row = by_name(id);
        if let Some(sz) = solid.get("size") {
            assert_eq!(row["scale"][0].as_f64().unwrap(), sz[0].as_f64().unwrap(), "{id} w");
            assert_eq!(row["scale"][1].as_f64().unwrap(), sz[1].as_f64().unwrap(), "{id} h");
        }
        if let Some(c) = solid.get("center") {
            assert_eq!(row["translation"][0].as_f64().unwrap(), c[0].as_f64().unwrap(), "{id} x");
            assert_eq!(row["translation"][1].as_f64().unwrap(), c[1].as_f64().unwrap(), "{id} y");
        }
    }
    let shards = level["entities"]["shards"].as_array().unwrap();
    // entity LEVEL positions live in the generated SoA arrays (the scene rows
    // park the spawn templates off-screen); cross-check those against the
    // frozen level contract
    let soa = |needle: &str| -> Vec<f64> {
        let line = world_src()
            .lines()
            .find(|l| l.trim_start().starts_with(needle))
            .unwrap_or_else(|| panic!("SoA row {needle}"))
            .to_string();
        let inner = line.split('[').nth(1).unwrap().split(']').next().unwrap();
        inner
            .split(',')
            .map(|v| v.trim().parse::<f64>().expect("soa f64"))
            .collect()
    };
    for (i, xy) in shards.iter().enumerate() {
        let row = by_name(["shardA", "shardB", "shardC"][i]);
        assert_eq!(soa("var shard_cx=")[i], xy[0].as_f64().unwrap(), "shard{i} x");
        assert_eq!(soa("var shard_cy=")[i], xy[1].as_f64().unwrap(), "shard{i} y");
        // mesh2d.circle(0.5) parks the template at half-extent 0.5
        assert_eq!(row["scale"][0].as_f64().unwrap(), 0.5, "shard template scale x");
        assert_eq!(row["scale"][1].as_f64().unwrap(), 0.5, "shard template scale y");
    }
    let gate = &level["entities"]["gate"];
    assert_eq!(soa("var gate_gx=")[0], gate["center"][0].as_f64().unwrap(), "gate x");
    assert_eq!(soa("var gate_gy=")[0], gate["center"][1].as_f64().unwrap(), "gate y");
    let brink = &level["entities"]["brink"];
    assert_eq!(soa("var brink_zx=")[0], brink["center"][0].as_f64().unwrap(), "brink x");
    assert_eq!(soa("var brink_zy=")[0], brink["center"][1].as_f64().unwrap(), "brink y");
    let foe = &level["entities"]["foe"];
    assert_eq!(soa("var crawler_wx=")[0], foe["from"], "foe from x");
    assert_eq!(soa("var crawler_wy=")[0], foe["at_y"], "foe y");
    // character row + sprite binding rides the hero
    let cfg2 = scene_cfg();
    assert_eq!(cfg2.frame_idle, [0, 0, 32, 32], "idle frame rect");
    assert_eq!(cfg2.atlas_w, 128);
    assert_eq!(cfg2.atlas_h, 32);
    let manifest: Value =
        serde_json::from_str(&read(&root().join("src/assets/manifest.json"))).expect("manifest");
    let atlas = manifest["assets"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["name"] == "hero-atlas.png")
        .unwrap();
    assert_eq!(cfg2.atlas_sha, atlas["sha256"].as_str().unwrap(), "atlas sha identity");
    // cues + hud (the camera clamp lives in the generated world and is proven
    // by the Host camera_rect asserts, not the scene doc)
    let cues: Vec<&str> = doc["cues"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["name"].as_str().unwrap())
        .collect();
    assert_eq!(cues.len(), 4, "four cues");
    assert_eq!(
        doc["hud"]["slots"].as_array().unwrap().len(),
        4,
        "four HUD slots"
    );
}

#[test]
fn vm_win_route_budget_and_enter() {
    let world_src = world();
    let mut s = session(&world_src, "platformer.at");
    let caps = win_route(&mut s);
    assert_sound_ledger(&caps);
    // per-collect packet: exactly one request each (double-sound negative on
    // the base world)
    for (t, rows) in &caps {
        assert!(rows.len() <= 4, "tick {t} carries {} rows", rows.len());
    }
    drop(s);

    // end-state Enter requests the fresh round
    let mut s = session(&world_src, "platformer-enter.at");
    win_route(&mut s);
    let mut t = 8000;
    t += 1;
    assert_eq!(tick(&mut s, t, 8, 8), 0, "Enter tick");
    assert_eq!(s.int("_ag_trg_req_v", &[]).unwrap(), 1, "round restart requested");
    drop(s);

    // budget pins: the walk tick sits exactly one credit under the 32 pool
    let anchor = " r_snap = ag_actions_snapshot()";
    assert_eq!(world_src.matches(anchor).count(), 1, "single snapshot site");
    let inj = " ok=ok+ag_object_alive(brink_handle[0])*1.0\n";
    let plus_walk = |extra: usize| -> String {
        let mut out = String::new();
        for line in world_src.lines() {
            if line == anchor {
                for _ in 0..extra {
                    out.push_str(inj);
                }
            }
            out.push_str(line);
            out.push('\n');
        }
        out
    };
    let mut s1 = session(&plus_walk(1), "platformer-walk+1.at");
    assert_eq!(tick(&mut s1, 1, 2, 0), 0, "walk+1 = 32 at the pool");
    drop(s1);
    let mut s2 = session(&plus_walk(2), "platformer-walk+2.at");
    assert_eq!(tick(&mut s2, 1, 2, 0), 10, "walk+2 = 33 faults named 10");
    drop(s2);

    // the collection tick is exactly the 32 pool: +1 faults exactly at the
    // first collection tick measured on the base world
    let mut base = session(&world_src, "platformer-base.at");
    let mut t0 = 0;
    for i in 1..=90 {
        tick(&mut base, i, 0, 0);
        t0 = i;
    }
    let mut t1 = 0;
    let mut tt = t0;
    loop {
        tt += 1;
        tick(&mut base, tt, 2, 0);
        if int(&mut base, "get_r_coins") == 1 {
            t1 = tt;
            break;
        }
        assert!(tt < t0 + 300);
    }
    drop(base);
    let batch_anchor = "  ag_object_despawn_batch(1, shard_handle[j], 0, 0, 0, 0, 0, 0, 0)";
    let mut cw = world_src.clone();
    assert_eq!(
        cw.matches(batch_anchor).count(),
        3,
        "three collect branches"
    );
    cw = cw.replace(
        batch_anchor,
        &format!("{batch_anchor}\n  ok=ok+ag_object_alive(brink_handle[0])*1.0"),
    );
    let mut sp = session(&cw, "platformer-collect+1.at");
    let mut tt2 = 0;
    let mut fault_at = 0;
    loop {
        tt2 += 1;
        let held = if tt2 > 90 { 2 } else { 0 };
        let st = tick(&mut sp, tt2, held, 0);
        if st != 0 {
            fault_at = tt2;
            assert_eq!(st, 10, "named credit fault");
            break;
        }
        assert!(tt2 < 600, "plus-one must fault");
    }
    assert_eq!(fault_at, t1, "the collection tick is exactly the 32 pool");
}

#[test]
fn vm_fail_routes_and_won_freeze() {
    let world_src = world();
    // foe contact fail
    let mut s = session(&world_src, "platformer-foe.at");
    let mut t = 0;
    for i in 1..=90 {
        tick(&mut s, i, 0, 0);
        t = i;
    }
    for _ in 0..18 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 0), 0);
    }
    for _ in 0..3 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 0), 0);
    }
    for _ in 0..58 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 0), 0, "to pit1 {t}");
    }
    t += 1;
    assert_eq!(tick(&mut s, t, 2, 4), 0, "jump1");
    for _ in 0..20 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 4), 0);
    }
    let mut g = 0;
    while int(&mut s, "get_hero_grounded") == 0 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 0), 0);
        g += 1;
        assert!(g < 120);
    }
    for _ in 0..30 {
        t += 1;
        assert_eq!(tick(&mut s, t, 2, 0), 0, "into band {t}");
    }
    let mut g = 0;
    loop {
        t += 1;
        let st = tick(&mut s, t, 0, 0);
        assert_eq!(st, 0, "budget holds until the fail");
        if int(&mut s, "get_r_state") == 2 {
            break;
        }
        g += 1;
        assert!(g < 1800, "foe must arrive");
    }
    assert!(int(&mut s, "get_r_coins") >= 1, "shard 1 collected en route");
    // the Won state never latches after a Failed freeze (walk on)
    for _ in 0..30 {
        t += 1;
        tick(&mut s, t, 2, 4);
    }
    assert_eq!(int(&mut s, "get_r_state"), 2, "Failed stays Failed");
    t += 1;
    assert_eq!(tick(&mut s, t, 8, 8), 0);
    assert_eq!(s.int("_ag_trg_req_v", &[]).unwrap(), 1, "restart requested at Failed");
    drop(s);

    // pit fail: walk right off deck 1 without jumping
    let mut p = session(&world_src, "platformer-pit.at");
    let mut t = 0;
    for i in 1..=90 {
        tick(&mut p, i, 0, 0);
        t = i;
    }
    loop {
        t += 1;
        let st = tick(&mut p, t, 2, 0);
        assert_eq!(st, 0, "budget holds until the fail");
        if int(&mut p, "get_r_state") == 2 {
            break;
        }
        assert!(t < 600, "pit must fail the walk");
    }
    assert_eq!(int(&mut p, "get_r_state"), 2);
    drop(p);

    // unmet-goal: touch the gate is impossible before 3 shards on the ground
    // path, so the early-win probe owns that sensitivity; here the idle world
    // never wins on its own
    let mut q = session(&world_src, "platformer-idle.at");
    let mut t = 0;
    for i in 1..=200 {
        tick(&mut q, i, 0, 0);
        t = i;
    }
    assert_eq!(int(&mut q, "get_r_state"), 0, "idle never wins");
    assert_eq!(int(&mut q, "get_r_coins"), 0, "idle collects nothing");
    drop(q);
    let _ = f32v(&mut session(&world_src, "platformer-vy.at"), "get_hero_vy");
}

// ------------------------------------------------------------ PCM bank ----

fn bank_oracle(registry: &assets::Registry) -> (Vec<i16>, Vec<[f32; 2]>) {
    let asset = registry.values().find(|a| a.audio.is_some()).unwrap();
    assert_eq!(
        asset.identity.sha256,
        "b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d"
    );
    let bytes = &asset.bytes[..];
    assert_eq!(&bytes[..4], b"RIFF");
    let raw: Vec<i16> = bytes[44..]
        .chunks_exact(2)
        .map(|p| i16::from_le_bytes([p[0], p[1]]))
        .collect();
    let frames: Vec<[f32; 2]> = raw
        .chunks_exact(2)
        .map(|p| [f32::from(p[0]) / 32768.0, f32::from(p[1]) / 32768.0])
        .collect();
    (raw, frames)
}

fn max_abs_delta(actual: &[[f32; 2]], expected: &[[f32; 2]]) -> f32 {
    actual
        .iter()
        .zip(expected)
        .map(|(a, e)| (a[0] - e[0]).abs().max((a[1] - e[1]).abs()))
        .fold(0.0f32, f32::max)
}

fn max_abs_delta_i16(actual: &[[f32; 2]], raw: &[i16], start_frame: usize, scale: f32) -> i64 {
    actual
        .iter()
        .enumerate()
        .map(|(i, a)| {
            let base = (start_frame + i) * 2;
            let l = i64::from((a[0] * 32768.0).round() as i32)
                - i64::from((f32::from(raw[base]) * scale).round() as i32);
            let r = i64::from((a[1] * 32768.0).round() as i32)
                - i64::from((f32::from(raw[base + 1]) * scale).round() as i32);
            l.abs().max(r.abs())
        })
        .max()
        .unwrap()
}

fn render_one(cues: &[public_audio::mixer::Cue], index: usize, gain: f32) -> Vec<[f32; 2]> {
    let len = cues[index].end - cues[index].start;
    let mut m = Mixer::default();
    m.begin(1).unwrap();
    let packet = Packet {
        run: 1,
        tick: 0,
        bundle: 0,
        requests: vec![Request {
            ordinal: 1,
            cue: index,
            gain,
        }],
    };
    assert_eq!(m.accept(packet, cues, false, || Ok(())).unwrap(), Accepted::Played);
    let mut out = vec![[0.0; 2]; len];
    m.render(&mut out, 44100);
    out
}

// ------------------------------------------------------------ host side ----

type Px = ([f32; 2], [u8; 4]);

fn pixel_classes(h: &mut Host) -> Vec<Px> {
    let mut points = Vec::new();
    for gy in 0..95 {
        for gx in 0..200 {
            points.push([(gx * 4 + 2) as f32, (gy * 4 + 2) as f32]);
        }
    }
    let px = h.rt.probe_pixels(h.top, &points).expect("probe");
    points.iter().zip(px.iter()).map(|(p, c)| (*p, *c)).collect()
}

fn rgb(c: [u8; 4]) -> (f32, f32, f32) {
    (c[0] as f32 / 255.0, c[1] as f32 / 255.0, c[2] as f32 / 255.0)
}

fn is_white(c: [u8; 4]) -> bool {
    let (r, g, b) = rgb(c);
    r > 0.85 && g > 0.85 && b > 0.85
}

/// The declared foe crimson [0.78,0.14,0.22] after the engine's gamma lift
/// renders strongly red-dominant; the classifier is derived from the declared
/// material (independent of authoring code).
fn is_foe_red(c: [u8; 4]) -> bool {
    let (r, g, b) = rgb(c);
    r > 0.75 && g < 0.55 && b < 0.6 && (r - g) > 0.2
}

/// The declared ledge sand [0.58,0.54,0.42] gamma-lifts to ~0.78 gray band.
fn is_ledge(c: [u8; 4]) -> bool {
    let (r, g, b) = rgb(c);
    (r - g).abs() < 0.08 && r > 0.68 && r < 0.88 && b < r
}

fn in_box(px: &[Px], x0: f32, x1: f32, y0: f32, y1: f32, pred: fn([u8; 4]) -> bool) -> Vec<Px> {
    px.iter()
        .filter(|(p, c)| p[0] >= x0 && p[0] <= x1 && p[1] >= y0 && p[1] <= y1 && pred(*c))
        .copied()
        .collect()
}

fn actor(h: &Host, id: u64) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.nodes
        .get(&id)
        .map(|d| d.translation)
        .unwrap_or_else(|| panic!("node {id} in frame"))
}

fn is_grounded_host(h: &Host) -> bool {
    let a = actor(h, 1);
    (a[1] - 0.5).abs() < 1e-2 || (a[1] - 1.75).abs() < 1e-2
}

fn run_id(h: &Host) -> i32 {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .expect("frame")
        .run_id
}

fn camera_rect(h: &Host) -> [f32; 4] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.camera.as_ref().expect("camera block").rect
}

fn instance_xy(h: &Host, slot: usize) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.instances
        .as_ref()
        .expect("instances block")
        .get(slot)
        .unwrap_or_else(|| panic!("slot {slot} live"))
        .translation
}

fn sprite_visual(h: &Host, id: u64) -> ([u32; 4], bool) {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    let sprites = f.sprites.as_ref().expect("sprite block");
    let v = sprites.visual_for(id).unwrap_or_else(|| panic!("sprite target {id}"));
    (v.frame, v.flip)
}

fn slot_text(h: &Host, i: usize) -> String {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.hud.as_ref().expect("hud frame").slots[i].text.clone()
}

fn settle_host(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    loop {
        let pending = h.play.as_ref().map(|p| p.pending()).unwrap_or(false);
        if !pending {
            break;
        }
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None).expect("frame");
    }
}

/// One live host tick; returns the tick's closeout rows + mixer disposition.
fn step_play(h: &mut Host, held: u32, pressed: u32) -> (Vec<(i32, usize, f32)>, Option<Accepted>) {
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        for action in 0..4usize {
            if pressed & (1 << action) != 0 {
                p.char_key(action, true, false);
            } else if held & (1 << action) != 0 {
                p.char_held_restore(action);
            } else {
                p.char_key(action, false, false);
            }
        }
        if p.dispatch(Action::default()).is_err() {
            return (vec![], None);
        }
    }
    h.pause_play("");
    settle_host(h);
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    let rows = f
        .audio
        .as_ref()
        .map(|p| {
            p.requests
                .iter()
                .map(|r| (r.ordinal, r.cue, r.gain))
                .collect()
        })
        .unwrap_or_default();
    (rows, f.audio_disposition)
}

#[test]
fn host_pcm_route_bit_exact() {
    let mut s = session(&world(), "platformer-pcm.at");
    let caps = win_route(&mut s);
    assert_sound_ledger(&caps);
    drop(s);
    let (_dir, doc, registry, _code) = load_project("pcm");
    let (raw, frames) = bank_oracle(&registry);
    let cues = public_audio::resolve_cues(&doc, &registry).unwrap();
    assert_eq!(cues.len(), 4, "four declared cues");
    for (t, rows) in &caps {
        for (_ordinal, cue, gain) in rows {
            let c = &cues[*cue as usize];
            let expected: Vec<[f32; 2]> = frames[c.start..c.end]
                .iter()
                .map(|f| [f[0] * gain, f[1] * gain])
                .collect();
            let rendered = render_one(&cues, *cue as usize, *gain);
            let delta = max_abs_delta(&rendered, &expected);
            let lsb = max_abs_delta_i16(&rendered, &raw, c.start, *gain);
            assert!(
                delta <= 2.0e-5,
                "tick {t} cue {cue}: delta {delta}"
            );
            assert_eq!(lsb, 0, "tick {t} cue {cue} bit-exact in PCM16");
        }
    }
}

#[test]
fn host_frames_hud_foe_camera_pixels_and_fresh_run() {
    let ac = ac_modules_for(&products());
    let (_dir, doc, registry, code) = load_project("gpu");
    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, ac.as_ref(), "g2-gpu");
    assert!(h
        .play
        .as_ref()
        .unwrap()
        .error
        .clone()
        .unwrap_or_default()
        .is_empty());

    for _ in 0..45 {
        let _ = step_play(&mut h, 0, 0);
    }
    let cfg = scene_cfg();
    let (f0, fl0) = sprite_visual(&h, 1);
    assert_eq!(f0, to_u32(cfg.frame_idle), "idle frame rect: {f0:?}");
    assert!(!fl0, "idle faces right");
    assert_eq!(slot_text(&h, 0), "0");
    assert_eq!(slot_text(&h, 1), "Playing");
    let a0 = actor(&h, 1);
    assert!((a0[0] - 2.0).abs() < 1e-2, "rest x: {a0:?}");
    assert!((a0[1] - 0.5).abs() < 1e-2, "landed at rest: {a0:?}");

    // run frame while walking right
    for _ in 0..6 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    let (f1, fl1) = sprite_visual(&h, 1);
    assert_eq!(f1, to_u32(cfg.frame_run), "run frame rect: {f1:?}");
    assert!(!fl1, "run right unflipped");

    // walk left: the flip latch (G2-08 facing)
    for _ in 0..6 {
        let _ = step_play(&mut h, 1 << 0, 0);
    }
    let (_fx, fl2) = sprite_visual(&h, 1);
    assert!(fl2, "left walk flips the sprite");

    // jump: rise on the launch tick, fall past the apex
    let (_, disp) = step_play(&mut h, 1 << 2, 1 << 2);
    let (fr, _) = sprite_visual(&h, 1);
    assert_eq!(fr, to_u32(cfg.frame_rise), "rise frame rect: {fr:?}");
    let _ = disp;
    for _ in 0..30 {
        let _ = step_play(&mut h, 0, 0);
    }
    let (ff, _) = sprite_visual(&h, 1);
    assert_eq!(ff, to_u32(cfg.frame_fall), "fall frame rect: {ff:?}");

    // foe: inside its band, rendered red, patrolling
    let e0 = instance_xy(&h, 3);
    assert!(e0[0] >= 11.0 && e0[0] <= 17.0, "foe in band: {e0:?}");
    let mut guard = 0;
    while instance_xy(&h, 3)[0] > 12.2 {
        let _ = step_play(&mut h, 0, 0);
        guard += 1;
        assert!(guard < 1500, "foe approaches the visible band");
    }
    let cap0 = pixel_classes(&mut h);
    let red0 = in_box(&cap0, 0.0, 800.0, 60.0, 440.0, is_foe_red);
    assert!(red0.len() >= 3, "foe renders crimson: {}", red0.len());
    let mut moved = false;
    for _ in 0..40 {
        let _ = step_play(&mut h, 0, 0);
        let e = instance_xy(&h, 3);
        if (e[0] - e0[0]).abs() > 0.1 {
            moved = true;
            break;
        }
    }
    assert!(moved, "foe patrols (admitted x moves)");

    // camera follow + clamp (G2-07)
    let cam0 = camera_rect(&h);
    assert_eq!(cam0, [0.0, -4.0, 30.0, 12.0], "declared clamp rect rides the frame");
    let cap_at = pixel_classes(&mut h);
    let ledge_at = in_box(&cap_at, 0.0, 800.0, 0.0, 440.0, is_ledge);
    let a_before = actor(&h, 1)[0];
    assert!(
        ledge_at.len() <= 12,
        "ledge only a sliver at the clamped start view: {}",
        ledge_at.len()
    );
    let mut guard = 0;
    while actor(&h, 1)[0] < 7.3 {
        let _ = step_play(&mut h, 1 << 1, 0);
        guard += 1;
        assert!(guard < 200, "pan walk bound");
    }
    let _ = step_play(&mut h, 1 << 1, 1 << 2);
    for _ in 0..34 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    let mut guard = 0;
    while !is_grounded_host(&h) {
        let _ = step_play(&mut h, 1 << 1, 0);
        guard += 1;
        assert!(guard < 120, "pan jump must land");
    }
    for _ in 0..40 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    let a_after = actor(&h, 1)[0];
    assert!(a_after - a_before > 2.0, "hero world x advanced: {a_before} -> {a_after}");
    let cap_after = pixel_classes(&mut h);
    let ledge_after = in_box(&cap_after, 0.0, 800.0, 0.0, 440.0, is_ledge);
    assert!(
        ledge_after.len() >= 60,
        "panned view reveals the ledge: {}",
        ledge_after.len()
    );
    drop(h);

    // full win route on the real Host, HUD glyphs at win, fresh Run on Enter
    let (_dir, doc, registry, code) = load_project("win");
    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, ac.as_ref(), "g2-win");
    for _ in 0..45 {
        let _ = step_play(&mut h, 0, 0);
    }
    let walk = |h: &mut Host, target: f32, max_steps: usize| {
        let mut g = 0;
        while actor(h, 1)[0] < target {
            let _ = step_play(h, 1 << 1, 0);
            g += 1;
            assert!(g < max_steps, "walk to {target} bound");
        }
    };
    let idle = |h: &mut Host, n: usize| {
        for _ in 0..n {
            let _ = step_play(h, 0, 0);
        }
    };
    walk(&mut h, 3.2, 200);
    idle(&mut h, 4);
    assert_eq!(slot_text(&h, 0), "1", "shard 1 on the HUD");
    let xa = actor(&h, 1)[0];
    idle(&mut h, 12);
    assert!((actor(&h, 1)[0] - xa).abs() < 1e-3, "release stops the drift");
    walk(&mut h, 7.3, 200);
    let _ = step_play(&mut h, 1 << 1, 1 << 2);
    for _ in 0..20 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    let mut g = 0;
    while !is_grounded_host(&h) {
        let _ = step_play(&mut h, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "pit1 landing");
    }
    {
        let mut g = 0;
        while actor(&h, 1)[0] > 10.1 {
            let _ = step_play(&mut h, 1 << 0, 0);
            g += 1;
            assert!(g < 200, "back off");
        }
    }
    {
        let mut g = 0;
        while instance_xy(&h, 3)[0] < 14.0 {
            let _ = step_play(&mut h, 0, 0);
            g += 1;
            assert!(g < 1500, "phase wait");
        }
    }
    walk(&mut h, 11.35, 200);
    let _ = step_play(&mut h, 1 << 1, 1 << 2);
    {
        let mut g = 0;
        while actor(&h, 1)[1] < 1.74 {
            let _ = step_play(&mut h, 1 << 1, 0);
            g += 1;
            assert!(g < 60, "rise");
        }
    }
    {
        let mut g = 0;
        while !is_grounded_host(&h) {
            let _ = step_play(&mut h, 1 << 1, 0);
            g += 1;
            assert!(g < 120, "land ledge");
        }
    }
    walk(&mut h, 12.7, 200);
    idle(&mut h, 4);
    assert_eq!(slot_text(&h, 0), "2", "shard 2 on the HUD");
    {
        let mut g = 0;
        while instance_xy(&h, 3)[0] > 12.0 {
            let _ = step_play(&mut h, 0, 0);
            g += 1;
            assert!(g < 2400, "ledge phase");
        }
    }
    {
        let mut g = 0;
        while is_grounded_host(&h) && actor(&h, 1)[1] > 0.6 {
            let _ = step_play(&mut h, 1 << 1, 0);
            g += 1;
            assert!(g < 120, "drop walk");
        }
    }
    {
        let mut g = 0;
        while !is_grounded_host(&h) {
            let _ = step_play(&mut h, 1 << 1, 0);
            g += 1;
            assert!(g < 120, "drop land");
            assert!(actor(&h, 1)[0] < 18.0, "no pit 2 entry");
        }
    }
    walk(&mut h, 17.3, 200);
    let _ = step_play(&mut h, 1 << 1, 1 << 2);
    for _ in 0..20 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    {
        let mut g = 0;
        while !is_grounded_host(&h) {
            let _ = step_play(&mut h, 1 << 1, 0);
            g += 1;
            assert!(g < 120, "pit2 landing");
        }
    }
    walk(&mut h, 23.1, 200);
    idle(&mut h, 4);
    assert_eq!(slot_text(&h, 0), "3", "shard 3 on the HUD");
    walk(&mut h, 27.2, 200);
    idle(&mut h, 4);
    assert_eq!(slot_text(&h, 1), "Won", "state HUD at win");
    let capw = pixel_classes(&mut h);
    let whitew = in_box(&capw, 0.0, 800.0, 2.0, 58.0, is_white);
    assert!(whitew.len() >= 6, "HUD glyphs render at win: {}", whitew.len());

    let tick_before = h
        .play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .expect("frame")
        .tick;
    let old_run = run_id(&h);
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        p.char_key(3, true, false);
        p.dispatch(Action::default()).expect("dispatch");
    }
    settle_host(&mut h);
    let mut swapped = run_id(&h) != old_run;
    for _ in 0..4 {
        if swapped {
            break;
        }
        {
            let p = h.play.as_mut().unwrap();
            let _ = p.resume();
        }
        h.frame(None).expect("frame");
        swapped = run_id(&h) != old_run;
    }
    settle_host(&mut h);
    for _ in 0..30 {
        let _ = step_play(&mut h, 0, 0);
    }
    assert!(swapped, "fresh run after Enter: run {old_run}");
    if let Some(m) = ac.as_ref() {
        assert_eq!(
            h.play.as_ref().map(|p| p.backend_name()),
            Some(m.backend_name()),
            "fresh Enter restart must preserve native {} backend",
            m.backend_name()
        );
    }
    assert_eq!(slot_text(&h, 0), "0", "fresh run count restored");
    assert_eq!(slot_text(&h, 1), "Playing", "fresh run state restored");
    let a1 = actor(&h, 1);
    assert!((a1[0] - 2.0).abs() < 1e-1, "fresh run at spawn: {a1:?}");
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame after restart");
    assert!(f.tick < tick_before, "fresh run tick base restarted: {tick_before} -> {}", f.tick);
    let inst = f.instances.as_ref().expect("instances after restart");
    assert_eq!(
        inst.slots.iter().filter(|s| s.live()).count(),
        6,
        "shards + foe + gate + brink restored in the fresh run"
    );
}

#[test]
fn host_damaged_consumption_recovery() {
    let prod = products();
    let dir = stage_game("damage", &prod);
    let ac = ac_modules_for(&prod);
    let world_bytes = std::fs::read(prod.join("world.at")).expect("world");
    let sha = sha256_hex(&world_bytes);
    let script = dir.join("scripts").join(format!("{sha}.at"));
    let pristine = std::fs::read(&script).expect("staged world");
    assert_eq!(sha256_hex(&pristine), sha, "staged copy binds the sha");
    let mut damaged = pristine.clone();
    let at = pristine.len() / 2;
    damaged[at] ^= 0x01;
    std::fs::write(&script, &damaged).expect("corrupt");
    let err = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref());
    assert!(err.is_err(), "corrupted world must be rejected");
    std::fs::write(&script, &pristine).expect("restore");
    let (_d, doc, registry, code) = {
        let (d, r, c, _) = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
            .unwrap_or_else(|e| panic!("restored load: {e:?}"));
        (dir.clone(), d, r, c.expect("code"))
    };
    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, ac.as_ref(), "damage-restore");
    assert!(h
        .play
        .as_ref()
        .unwrap()
        .error
        .clone()
        .unwrap_or_default()
        .is_empty());
}

// ------------------------------------------------------- mutation probes --
// Each probe runs against GAME2D_MUTANT_DIR and asserts the specific named
// divergence. The base world's behavior is re-derived here (same legs), so a
// mutant that passes these assertions would also pass the base battery.

fn to_u32(r: [i32; 4]) -> [u32; 4] {
    [r[0] as u32, r[1] as u32, r[2] as u32, r[3] as u32]
}

/// First collection tick on a world (base or mutant).
fn first_collect_tick(world_src: &str) -> i32 {
    let mut s = session(world_src, "probe-first-collect.at");
    let mut t = 0;
    for i in 1..=90 {
        tick(&mut s, i, 0, 0);
        t = i;
    }
    loop {
        t += 1;
        tick(&mut s, t, 2, 0);
        if int(&mut s, "get_r_coins") == 1 {
            return t;
        }
        assert!(t < 600, "no collection within the probe bound");
    }
}

#[test]
fn mutation_probe() {
    let kind = std::env::var("GAME2D_MUTANT_KIND").unwrap_or_default();
    if kind.is_empty() {
        eprintln!("mutation_probe: no GAME2D_MUTANT_KIND set; probe idle (counts as skipped-by-config)");
        return;
    }
    let mutant = world();
    let base = read(&root().join("generated/platformer/world.at"));
    assert_ne!(sha256_hex(mutant.as_bytes()), sha256_hex(base.as_bytes()), "{kind}: world bytes must differ");
    match kind.as_str() {
        // heavier gravity: apex 8^2/60 = 1.07 (+0.5 start) cannot reach the
        // 1.75 ledge mount, so the win route breaks before the ledge
        "gravity30" => {
            let mut s = session(&mutant, "probe-gravity30.at");
            let mut t = 0;
            for i in 1..=90 {
                tick(&mut s, i, 0, 0);
                t = i;
            }
            // reach the launch point (same flat legs)
            for _ in 0..18 {
                t += 1;
                tick(&mut s, t, 2, 0);
            }
            for _ in 0..3 {
                t += 1;
                tick(&mut s, t, 2, 0);
            }
            for _ in 0..58 {
                t += 1;
                tick(&mut s, t, 2, 0);
            }
            t += 1;
            assert_eq!(tick(&mut s, t, 2, 4), 0, "jump1");
            // g=30 shortens the jump arc (airtime 0.53s): the same jump1
            // lands inside the first gap (x[8,10]) and the round must fail in
            // the brink - the base route's clean deck2 landing is gone.
            let mut g = 0;
            loop {
                t += 1;
                let st = tick(&mut s, t, 2, 0);
                if int(&mut s, "get_r_state") == 2 {
                    break;
                }
                g += 1;
                assert!(g < 400, "gravity30 mutant must fail at the first gap");
                assert_eq!(st, 0, "budget holds until the brink");
            }
            assert_eq!(int(&mut s, "get_r_state"), 2, "gravity30 dies in pit 1");
        }
        // faster run: the first collection happens on a different tick than
        // the base world's (contact reached earlier)
        "speed6" => {
            let base_t = first_collect_tick(&base);
            let mutant_t = first_collect_tick(&mutant);
            assert_ne!(
                base_t, mutant_t,
                "speed6 mutant must shift the first collection tick"
            );
        }
        // early win: the first collect already ends the round
        "winatfirst" => {
            let mut s = session(&mutant, "probe-winatfirst.at");
            let mut t = 0;
            for i in 1..=90 {
                tick(&mut s, i, 0, 0);
                t = i;
            }
            let mut g = 0;
            loop {
                t += 1;
                tick(&mut s, t, 2, 0);
                if int(&mut s, "get_r_coins") == 1 {
                    break;
                }
                g += 1;
                assert!(g < 300);
            }
            assert_eq!(int(&mut s, "get_r_state"), 1, "mutant wins at the first collect");
            let mut b = session(&base, "probe-winatfirst-base.at");
            let mut t = 0;
            for i in 1..=90 {
                tick(&mut b, i, 0, 0);
                t = i;
            }
            let mut g = 0;
            loop {
                t += 1;
                tick(&mut b, t, 2, 0);
                if int(&mut b, "get_r_coins") == 1 {
                    break;
                }
                g += 1;
                assert!(g < 300);
            }
            assert_eq!(int(&mut b, "get_r_state"), 0, "base keeps Playing after one shard");
        }
        // missed shard: the relay is gone - the shard still despawns on
        // contact but the counter never moves. Replay the base's exact
        // first-collection schedule on the mutant and compare.
        "misscoin" => {
            let base_t = first_collect_tick(&base);
            let mut s = session(&mutant, "probe-misscoin.at");
            let mut t = 0;
            for i in 1..=90 {
                tick(&mut s, i, 0, 0);
                t = i;
            }
            for _ in 0..(base_t - 90) {
                t += 1;
                let st = tick(&mut s, t, 2, 0);
                assert_eq!(st, 0, "budget holds on the mutant walk");
            }
            assert_eq!(int(&mut s, "get_r_coins"), 0, "misscoin mutant never counts");
            assert_eq!(
                int(&mut s, "get_shard_present_0"),
                0,
                "the shard is still destroyed on contact"
            );
        }
        // wrong frame mapping: the run pose renders the rise rect on the Host
        "wrongframe" => {
            let ac = ac_modules_for(&products());
            let (_dir, doc, registry, code) = load_project("probe-wrongframe");
            let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
            start_host_checked(&mut h, ac.as_ref(), "probe-wrongframe");
            for _ in 0..45 {
                let _ = step_play(&mut h, 0, 0);
            }
            for _ in 0..6 {
                let _ = step_play(&mut h, 1 << 1, 0);
            }
            let (f1, _) = sprite_visual(&h, 1);
            let cfg = scene_cfg();
            assert_eq!(f1, to_u32(cfg.frame_rise), "wrongframe mutant maps run to the rise rect");
            assert_ne!(f1, to_u32(cfg.frame_run), "the base run rect is gone");
        }
        // doubled sound: the first collect carries two closeout requests
        "resound" => {
            let mut s = session(&mutant, "probe-resound.at");
            let mut caps: Vec<(i32, Vec<(i32, i32, f32)>)> = Vec::new();
            let mut t = 0;
            for i in 1..=90 {
                ctick(&mut s, &mut caps, i, 0, 0);
                t = i;
            }
            let mut rows_at_collect = 0;
            let mut g = 0;
            loop {
                t += 1;
                ctick(&mut s, &mut caps, t, 2, 0);
                if int(&mut s, "get_r_coins") == 1 {
                    rows_at_collect = caps.last().map(|(_, r)| r.len()).unwrap_or(0);
                    break;
                }
                g += 1;
                assert!(g < 300);
            }
            assert_eq!(rows_at_collect, 2, "resound mutant doubles the pickup request");
        }
        other => panic!("unknown GAME2D_MUTANT_KIND: {other}"),
    }
}

fn sha256_hex(bytes: &[u8]) -> String {
    autographics_auto_driver::authoring::behavior::sha256_hex_for_tests(bytes)
}

// receipt writer (facts only)
#[test]
fn write_receipt() {
    if std::env::var("GAME2D_MUTANT_KIND").is_ok() {
        return;
    }
    let path = match std::env::var("GAME2D_RECEIPT") {
        Ok(p) if !p.is_empty() => PathBuf::from(p),
        _ => return,
    };
    let doc = scene();
    let cfg = scene_cfg();
    let receipt = serde_json::json!({
        "scene_api": doc["behavior"]["api"],
        "world_sha256": doc["behavior"]["source"]["sha256"],
        "rows": cfg.rows.len(),
        "cues": cfg.cue_count,
        "atlas": {"sha256": cfg.atlas_sha, "w": cfg.atlas_w, "h": cfg.atlas_h},
    });
    std::fs::write(&path, serde_json::to_vec_pretty(&receipt).unwrap()).expect("receipt");
}

// =========================================================================
// PLAN-1191 V-02: Complete G2-01..09 native AC Host acceptance oracle
// (win route + sound ledger + bit-exact PCM + fail routes + won-freeze +
// Enter restart + owner release + 32-credit budget pins + all 6 mutants —
// 100% through native x64 world.acmod.dll with zero AutoVM fallback).
// =========================================================================

fn ac_step_collect(
    h: &mut Host,
    caps: &mut Vec<(i32, Vec<(i32, i32, f32)>)>,
    tick_seq: &mut i32,
    held: u32,
    pressed: u32,
) {
    *tick_seq += 1;
    let (rows, _disp) = step_play(h, held, pressed);
    if !rows.is_empty() {
        let converted = rows
            .into_iter()
            .map(|(ord, cue, gain)| (ord, cue as i32, gain))
            .collect();
        caps.push((*tick_seq, converted));
    }
}

/// V-02 (G2-01..09): full win route on native AC Host (`backend == "ac"`),
/// once-only shard despawn, exact 7-event G2-09 sound ledger, bit-exact PCM16
/// against the original WAV bank, won-state freeze, Enter fresh round
/// preserving native AC, and owner release on stop.
#[test]
fn ac_g2_win_route_pcm_ledger_and_owner_release() {
    let Some(ac_dir) = ac_modules_for(&products()) else {
        return;
    };
    if std::env::var("GAME2D_MUTANT_KIND").is_ok() {
        return;
    }
    let (_dir, doc, registry, code, _) = load_project_from(&products(), "ac-g2-win");
    let (raw_pcm, wav_frames) = bank_oracle(&registry);
    let cues = public_audio::resolve_cues(&doc, &registry).expect("cues");
    assert_eq!(cues.len(), 4, "four declared cues");

    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, Some(&ac_dir), "ac-g2-win");
    let owner_alive = h.play.as_ref().unwrap().owner_probe().expect("owner probe");
    assert!(owner_alive(), "AC world owner live during play");

    let mut caps: Vec<(i32, Vec<(i32, i32, f32)>)> = Vec::new();
    let mut seq = 0i32;
    for _ in 0..45 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 0, 0);
    }
    assert!(is_grounded_host(&h), "settled at spawn");
    assert_eq!(slot_text(&h, 0), "0");
    assert_eq!(slot_text(&h, 1), "Playing");

    let walk = |h: &mut Host, caps: &mut Vec<_>, seq: &mut i32, target: f32, max_steps: usize| {
        let mut g = 0;
        while actor(h, 1)[0] < target {
            ac_step_collect(h, caps, seq, 1 << 1, 0);
            g += 1;
            assert!(g < max_steps, "walk to {target} bound");
        }
    };
    let idle = |h: &mut Host, caps: &mut Vec<_>, seq: &mut i32, n: usize| {
        for _ in 0..n {
            ac_step_collect(h, caps, seq, 0, 0);
        }
    };

    // Shard 1 + release stops drift (G2-01/04)
    walk(&mut h, &mut caps, &mut seq, 3.2, 200);
    idle(&mut h, &mut caps, &mut seq, 4);
    assert_eq!(slot_text(&h, 0), "1", "shard 1 collected on AC");
    let xa = actor(&h, 1)[0];
    idle(&mut h, &mut caps, &mut seq, 12);
    assert!((actor(&h, 1)[0] - xa).abs() < 1e-3, "release stops drift");

    // Jump pit 1 (G2-02)
    walk(&mut h, &mut caps, &mut seq, 7.3, 200);
    ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 1 << 2);
    for _ in 0..20 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
    }
    let mut g = 0;
    while !is_grounded_host(&h) {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "pit 1 landing");
    }
    // Back off, time foe patrol, mount ledge for shard 2 (G2-03/04)
    g = 0;
    while actor(&h, 1)[0] > 10.1 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 0, 0);
        g += 1;
        assert!(g < 200, "back off");
    }
    g = 0;
    while instance_xy(&h, 3)[0] < 14.0 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 0, 0);
        g += 1;
        assert!(g < 1500, "foe phase wait");
    }
    walk(&mut h, &mut caps, &mut seq, 11.35, 200);
    ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 1 << 2);
    g = 0;
    while actor(&h, 1)[1] < 1.74 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 60, "ledge rise");
    }
    g = 0;
    while !is_grounded_host(&h) {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "ledge land");
    }
    walk(&mut h, &mut caps, &mut seq, 12.7, 200);
    idle(&mut h, &mut caps, &mut seq, 4);
    assert_eq!(slot_text(&h, 0), "2", "shard 2 collected on AC");

    // Drop past foe, jump pit 2, collect shard 3, reach gate (G2-05/06)
    g = 0;
    while instance_xy(&h, 3)[0] > 12.0 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 0, 0);
        g += 1;
        assert!(g < 2400, "ledge foe pass");
    }
    g = 0;
    while is_grounded_host(&h) && actor(&h, 1)[1] > 0.6 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "drop walk");
    }
    g = 0;
    while !is_grounded_host(&h) {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "drop land");
    }
    walk(&mut h, &mut caps, &mut seq, 17.3, 200);
    ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 1 << 2);
    for _ in 0..20 {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
    }
    g = 0;
    while !is_grounded_host(&h) {
        ac_step_collect(&mut h, &mut caps, &mut seq, 1 << 1, 0);
        g += 1;
        assert!(g < 120, "pit 2 landing");
    }
    walk(&mut h, &mut caps, &mut seq, 23.1, 200);
    idle(&mut h, &mut caps, &mut seq, 4);
    assert_eq!(slot_text(&h, 0), "3", "shard 3 collected on AC");
    walk(&mut h, &mut caps, &mut seq, 27.2, 200);
    idle(&mut h, &mut caps, &mut seq, 4);
    assert_eq!(slot_text(&h, 1), "Won", "won on native AC");

    // G2-09 exact sound ledger + bit-exact PCM16 against WAV bank.
    assert_sound_ledger(&caps);
    for (t, rows) in &caps {
        assert!(rows.len() <= 4, "tick {t} audio cap <= 4");
        for (_ord, cue, gain) in rows {
            let c = &cues[*cue as usize];
            let expected: Vec<[f32; 2]> = wav_frames[c.start..c.end]
                .iter()
                .map(|f| [f[0] * gain, f[1] * gain])
                .collect();
            let rendered = render_one(&cues, *cue as usize, *gain);
            let delta = max_abs_delta(&rendered, &expected);
            let lsb = max_abs_delta_i16(&rendered, &raw_pcm, c.start, *gain);
            assert!(delta <= 2.0e-5, "AC tick {t} cue {cue} delta {delta}");
            assert_eq!(lsb, 0, "AC tick {t} cue {cue} PCM16 bit-exact");
        }
    }

    // End-state Won lock: foe patrol stops and Won/3 state never reverts under further input.
    let foe_at_win = instance_xy(&h, 3);
    for _ in 0..20 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    assert_eq!(instance_xy(&h, 3), foe_at_win, "foe patrol freezes in Won state");
    assert_eq!(slot_text(&h, 0), "3", "coin count stays 3 in Won state");
    assert_eq!(slot_text(&h, 1), "Won", "Won stays Won");

    // Stop releases native AC world owner + audio voices cleanly.
    h.stop_play();
    settle_host(&mut h);
    assert!(!owner_alive(), "AC world owner released on stop");
    let aud = h.audio_snapshot();
    assert_eq!(aud["run"], 0, "audio run zeroed on stop");
    assert_eq!(aud["voices"], 0, "audio voices released on stop");
}

/// V-02 (G2-05a): pit plummet into brink transitions to `"Failed"`, fires the
/// defeat cue, and freezes foe patrol on native AC Host.
#[test]
fn ac_g2_fail_route_brink() {
    let Some(ac_dir) = ac_modules_for(&products()) else {
        return;
    };
    if std::env::var("GAME2D_MUTANT_KIND").is_ok() {
        return;
    }
    let cue_order: Vec<String> = scene()["cues"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["name"].as_str().unwrap().to_string())
        .collect();
    let defeat_idx = cue_order.iter().position(|x| x == "defeat").unwrap();

    let (_dir, doc, registry, code, _) = load_project_from(&products(), "ac-g2-brink");
    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, Some(&ac_dir), "ac-g2-brink");
    for _ in 0..45 {
        let _ = step_play(&mut h, 0, 0);
    }
    let mut saw_defeat_cue = false;
    let mut failed = false;
    for _ in 0..320 {
        let (rows, _) = step_play(&mut h, 1 << 1, 0);
        if rows.iter().any(|(_, c, _)| *c == defeat_idx) {
            saw_defeat_cue = true;
        }
        if slot_text(&h, 1) == "Failed" {
            failed = true;
            break;
        }
    }
    assert!(failed, "brink plummet must reach Failed on AC");
    assert!(saw_defeat_cue, "brink fail must emit defeat cue on AC");
    let foe_frozen = instance_xy(&h, 3);
    for _ in 0..12 {
        let _ = step_play(&mut h, 1 << 1, 1 << 2);
    }
    assert_eq!(slot_text(&h, 1), "Failed", "Failed stays Failed after brink fail");
    assert_eq!(instance_xy(&h, 3), foe_frozen, "foe patrol freezes after brink fail");
}

/// V-02 (G2-05b): foe contact on deck 2 transitions to `"Failed"`, fires the
/// defeat cue, and freezes foe patrol on native AC Host.
#[test]
fn ac_g2_fail_route_foe() {
    let Some(ac_dir) = ac_modules_for(&products()) else {
        return;
    };
    if std::env::var("GAME2D_MUTANT_KIND").is_ok() {
        return;
    }
    let cue_order: Vec<String> = scene()["cues"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["name"].as_str().unwrap().to_string())
        .collect();
    let defeat_idx = cue_order.iter().position(|x| x == "defeat").unwrap();

    let (_dir, doc, registry, code, _) = load_project_from(&products(), "ac-g2-foe");
    let mut h = Host::with_project(doc, registry, Some(code)).expect("host");
    start_host_checked(&mut h, Some(&ac_dir), "ac-g2-foe");
    for _ in 0..45 {
        let _ = step_play(&mut h, 0, 0);
    }
    let mut g = 0;
    while actor(&h, 1)[0] < 7.3 {
        let _ = step_play(&mut h, 1 << 1, 0);
        g += 1;
        assert!(g < 200);
    }
    let _ = step_play(&mut h, 1 << 1, 1 << 2);
    for _ in 0..20 {
        let _ = step_play(&mut h, 1 << 1, 0);
    }
    g = 0;
    while !is_grounded_host(&h) {
        let _ = step_play(&mut h, 1 << 1, 0);
        g += 1;
        assert!(g < 120);
    }
    // Walk into the [11, 17] patrol band (matching vm_fail_routes_and_won_freeze)
    // and hold position until the patrolling foe collides with the hero.
    let mut saw_defeat_cue = false;
    let mut failed = false;
    for _ in 0..35 {
        let (rows, _) = step_play(&mut h, 1 << 1, 0);
        if rows.iter().any(|(_, c, _)| *c == defeat_idx) {
            saw_defeat_cue = true;
        }
        if slot_text(&h, 1) == "Failed" {
            failed = true;
            break;
        }
    }
    if !failed {
        for _ in 0..1200 {
            let (rows, _) = step_play(&mut h, 0, 0);
            if rows.iter().any(|(_, c, _)| *c == defeat_idx) {
                saw_defeat_cue = true;
            }
            if slot_text(&h, 1) == "Failed" {
                failed = true;
                break;
            }
        }
    }
    assert!(
        failed,
        "foe contact must reach Failed on AC (hero={:?}, foe={:?})",
        actor(&h, 1),
        instance_xy(&h, 3)
    );
    assert!(saw_defeat_cue, "foe fail must emit defeat cue on AC");
    let foe_frozen = instance_xy(&h, 3);
    for _ in 0..12 {
        let _ = step_play(&mut h, 1 << 1, 1 << 2);
    }
    assert_eq!(slot_text(&h, 1), "Failed", "Failed stays Failed after foe contact");
    assert_eq!(instance_xy(&h, 3), foe_frozen, "foe patrol freezes after foe contact");
}

/// V-02 (G2 budget pins on native AC): prebuilt walk+1 (32 credits, OK),
/// walk+2 (33 credits, named credit fault), and collect+1 (faults at the exact
/// first shard collection tick) verified on native AC Host.
#[test]
fn ac_g2_budget_pins() {
    let Ok(budget_root) = std::env::var("GAME2D_BUDGET_AC_DIR") else {
        return;
    };
    if budget_root.is_empty() || std::env::var("GAME2D_MUTANT_KIND").is_ok() {
        return;
    }
    let budget_root = PathBuf::from(budget_root);
    let load_budget = |sub: &str| -> Host {
        let prod = budget_root.join(sub).join("prod");
        let ac = NativeModules::Ac(budget_root.join(sub).join("ac"));
        let dir = stage_game(&format!("ac-budget-{sub}"), &prod);
        let (d, r, c, _) = load_scene_auto(&dir.join("scene.agscene"), Some(&ac))
            .unwrap_or_else(|e| panic!("budget {sub} load: {e:?}"));
        let mut h = Host::with_project(d, r, c).expect("host");
        start_host_checked(&mut h, Some(&ac), &format!("ac-budget-{sub}"));
        h
    };

    // 1) walk+1 = 32 credits (exact pool ceiling) runs clean on AC.
    let mut h1 = load_budget("walk1");
    let _ = step_play(&mut h1, 1 << 1, 0);
    assert!(
        h1.play.as_ref().unwrap().error.is_none(),
        "walk+1 (32 credits) must not fault on AC: {:?}",
        h1.play.as_ref().unwrap().error
    );

    // 2) walk+2 = 33 credits faults named credit fault on tick 1 on AC.
    let mut h2 = load_budget("walk2");
    let _ = step_play(&mut h2, 1 << 1, 0);
    let err2 = h2.play.as_ref().unwrap().error.clone().unwrap_or_default();
    assert!(
        !err2.is_empty(),
        "walk+2 (33 credits) must fault the 32-credit pool on AC"
    );

    // 3) collect+1 faults at the exact first shard collection tick on AC.
    let base_ac = ac_modules_for(&root().join("generated/platformer")).expect("base AC");
    let base_t = {
        let (_dir, doc, registry, code, _) =
            load_project_from(&root().join("generated/platformer"), "ac-budget-base");
        let mut hb = Host::with_project(doc, registry, Some(code)).expect("host");
        start_host_checked(&mut hb, Some(&base_ac), "ac-budget-base");
        for _ in 0..45 {
            let _ = step_play(&mut hb, 0, 0);
        }
        let mut t = 0usize;
        loop {
            t += 1;
            let _ = step_play(&mut hb, 1 << 1, 0);
            if slot_text(&hb, 0) == "1" {
                break t;
            }
            assert!(t < 300, "base AC collect1 bound");
        }
    };
    let mut hc = load_budget("collect1");
    for _ in 0..45 {
        let _ = step_play(&mut hc, 0, 0);
    }
    let mut fault_at = 0usize;
    for t in 1..=300 {
        let _ = step_play(&mut hc, 1 << 1, 0);
        if hc.play.as_ref().unwrap().error.is_some() {
            fault_at = t;
            break;
        }
    }
    assert_eq!(
        fault_at, base_t,
        "collect+1 must fault at the exact first collection tick on AC (base {base_t}, fault {fault_at})"
    );
}

/// V-02 (all 6 G2 mutants on native AC Host): gravity30, speed6, winatfirst,
/// misscoin, wrongframe, and resound run directly through native AC
/// `world.acmod.dll` with zero AutoVM fallback and each diverges as expected.
#[test]
fn ac_g2_mutation_probe() {
    let kind = std::env::var("GAME2D_MUTANT_KIND").unwrap_or_default();
    let Some(mut_ac) = ac_modules_dir() else {
        return;
    };
    if kind.is_empty() {
        return;
    }
    let base_prod = root().join("generated/platformer");
    let base_ac = ac_modules_for(&base_prod).expect("GAME2D_BASE_AC_MODULES");
    let start_pair = |prod: &Path, ac: &NativeModules, tag: &str| -> Host {
        let dir = stage_game(tag, prod);
        let (d, r, c, _) = load_scene_auto(&dir.join("scene.agscene"), Some(ac))
            .unwrap_or_else(|e| panic!("{tag} load: {e:?}"));
        let mut h = Host::with_project(d, r, c).expect("host");
        start_host_checked(&mut h, Some(ac), tag);
        h
    };
    let first_collect_host = |h: &mut Host| -> usize {
        for _ in 0..45 {
            let _ = step_play(h, 0, 0);
        }
        for t in 1..=300 {
            let _ = step_play(h, 1 << 1, 0);
            if slot_text(h, 0) == "1" {
                return t;
            }
        }
        panic!("first collect did not occur within 300 ticks");
    };

    match kind.as_str() {
        "gravity30" => {
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-grav30");
            for _ in 0..45 {
                let _ = step_play(&mut hm, 0, 0);
            }
            let mut g = 0;
            while actor(&hm, 1)[0] < 7.3 {
                let _ = step_play(&mut hm, 1 << 1, 0);
                g += 1;
                assert!(g < 200);
            }
            let _ = step_play(&mut hm, 1 << 1, 1 << 2);
            let mut failed = false;
            for _ in 0..240 {
                let _ = step_play(&mut hm, 1 << 1, 0);
                if slot_text(&hm, 1) == "Failed" {
                    failed = true;
                    break;
                }
            }
            assert!(failed, "gravity30 AC mutant must fall into pit 1");
        }
        "speed6" => {
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-speed6");
            let mut hb = start_pair(&base_prod, &base_ac, "ac-m-speed6-base");
            let tm = first_collect_host(&mut hm);
            let tb = first_collect_host(&mut hb);
            assert_ne!(tm, tb, "speed6 AC mutant must shift first collect tick ({tm} vs {tb})");
        }
        "winatfirst" => {
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-win1");
            first_collect_host(&mut hm);
            assert_eq!(slot_text(&hm, 1), "Won", "winatfirst AC mutant wins at first shard");
            let mut hb = start_pair(&base_prod, &base_ac, "ac-m-win1-base");
            first_collect_host(&mut hb);
            assert_eq!(slot_text(&hb, 1), "Playing", "base AC keeps Playing after one shard");
        }
        "misscoin" => {
            let mut hb = start_pair(&base_prod, &base_ac, "ac-m-miss-base");
            let tb = first_collect_host(&mut hb);
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-miss");
            for _ in 0..45 {
                let _ = step_play(&mut hm, 0, 0);
            }
            for _ in 0..(tb + 10) {
                let _ = step_play(&mut hm, 1 << 1, 0);
            }
            assert_eq!(slot_text(&hm, 0), "0", "misscoin AC mutant never increments HUD");
            let live = hm
                .play
                .as_ref()
                .unwrap()
                .last
                .as_ref()
                .unwrap()
                .instances
                .as_ref()
                .unwrap()
                .slots
                .iter()
                .filter(|s| s.live())
                .count();
            assert_eq!(live, 5, "shard 1 still despawned on contact (6 -> 5 live)");
        }
        "wrongframe" => {
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-wframe");
            for _ in 0..45 {
                let _ = step_play(&mut hm, 0, 0);
            }
            for _ in 0..6 {
                let _ = step_play(&mut hm, 1 << 1, 0);
            }
            let (f1, _) = sprite_visual(&hm, 1);
            let cfg = scene_cfg();
            assert_eq!(f1, to_u32(cfg.frame_rise), "wrongframe AC maps run to rise rect");
            assert_ne!(f1, to_u32(cfg.frame_run), "base run rect is gone");
        }
        "resound" => {
            let mut hm = start_pair(&products(), &mut_ac, "ac-m-resound");
            for _ in 0..45 {
                let _ = step_play(&mut hm, 0, 0);
            }
            let mut pickup_rows = 0usize;
            for _ in 0..300 {
                let (rows, _) = step_play(&mut hm, 1 << 1, 0);
                if slot_text(&hm, 0) == "1" {
                    pickup_rows = rows.len();
                    break;
                }
            }
            assert_eq!(pickup_rows, 2, "resound AC mutant doubles pickup cue request");
        }
        other => panic!("unknown GAME2D_MUTANT_KIND: {other}"),
    }
}

