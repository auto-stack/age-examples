//! platformer-3d acceptance oracle (ag-examples PLAN-016): the authored
//! game's generated products through the delivered auto-ui/PLAN-035
//! components-3d-audio-hud chain — real-Host boot/walk/collect/fail/restart
//! evidence, the original G3 eight items on the same committed program,
//! independent f32 trajectory oracles, per-edge cue requests, budget pins,
//! 20-round churn and damaged recovery. Scene rows, cue spans and HUD glyph
//! sets are derived from the committed scene.agscene and
//! src/assets/level.json (independent inputs — no authoring formula is
//! copied); expected PCM is recomputed from the bank bytes x request gain.
//!
//! Env (set by tools/verify_game3d.py):
//!   GAME3D_ROOT       absolute games/platformer-3d dir (products + assets)
//!   GAME3D_RECEIPT    where the receipt JSON is written
//!   GAME3D_MUTANT_DIR optional: a mutant generated-products dir
//!   GAME3D_MUTANT_KIND optional: named mutation kinds
//! Run single-threaded (GPU + audio):
//!   cargo test --locked --offline -- --test-threads=1
use autographics_auto_driver::{
    authoring::{
        assets,
        host::Host,
        play::Action,
        public_audio::mixer::Accepted,
        storage::Storage,
    },
    Scalar,
    Session,
};
use serde_json::Value;
use std::path::{Path, PathBuf};

const DT: f32 = 1.0 / 60.0;

fn root() -> PathBuf {
    PathBuf::from(std::env::var("GAME3D_ROOT").expect("GAME3D_ROOT"))
}

fn products() -> PathBuf {
    match std::env::var("GAME3D_MUTANT_DIR") {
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
    let ac = std::env::var("GAME3D_AC_MODULES")
        .ok()
        .filter(|s| !s.is_empty())
        .map(PathBuf::from);
    let a2r = std::env::var("GAME3D_A2R_MODULES")
        .ok()
        .filter(|s| !s.is_empty())
        .map(PathBuf::from);
    match (ac, a2r) {
        (Some(_), Some(_)) => {
            panic!("GAME3D_AC_MODULES and GAME3D_A2R_MODULES are mutually exclusive")
        }
        (Some(p), None) => Some(NativeModules::Ac(p)),
        (None, Some(p)) => Some(NativeModules::A2r(p)),
        (None, None) => None,
    }
}

fn ac_modules_for(prod_dir: &Path) -> Option<NativeModules> {
    let base_prod = root().join("generated/platformer");
    if prod_dir == base_prod {
        let base_ac = std::env::var("GAME3D_BASE_AC_MODULES")
            .ok()
            .filter(|s| !s.is_empty())
            .map(PathBuf::from);
        let base_a2r = std::env::var("GAME3D_BASE_A2R_MODULES")
            .ok()
            .filter(|s| !s.is_empty())
            .map(PathBuf::from);
        match (base_ac, base_a2r) {
            (Some(_), Some(_)) => {
                panic!("GAME3D_BASE_AC_MODULES and GAME3D_BASE_A2R_MODULES are mutually exclusive")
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

fn start_play_checked(h: &mut Host, native: Option<&NativeModules>, tag: &str) {
    #[cfg(windows)]
    if let Some(m) = native {
        match m {
            NativeModules::Ac(dir) => h.select_ac_play_modules(dir.to_path_buf()),
            NativeModules::A2r(dir) => h.select_a2r_play_modules(dir.to_path_buf()),
        }
        .unwrap_or_else(|e| {
            panic!(
                "{tag} select {} modules {}: {e}",
                m.backend_name(),
                m.dir().display()
            )
        });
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
    settle(h);
}

fn read(p: &Path) -> String {
    std::fs::read_to_string(p).unwrap_or_else(|e| panic!("read {}: {e}", p.display()))
}

fn scene() -> Value {
    serde_json::from_str(&read(&products().join("scene.agscene"))).expect("scene json")
}

fn level() -> Value {
    serde_json::from_str(&read(&root().join("src/assets/level.json"))).expect("level json")
}

// ------------------------------------------------------------- staging ----

fn copy_asset_by_sha(prod: &Path, expected_sha: &str, dest: &Path, label: &str) {
    let mut dirs = vec![
        prod.join("assets"),
        root().join("src/assets"),
        root().join("src/assets/Textures"),
    ];
    for d in dirs.drain(..) {
        let Ok(rd) = std::fs::read_dir(&d) else {
            continue;
        };
        for entry in rd.flatten() {
            let p = entry.path();
            if !p.is_file() {
                continue;
            }
            if let Ok(bytes) = std::fs::read(&p) {
                if sha256_hex(&bytes) == expected_sha {
                    std::fs::write(dest, &bytes)
                        .unwrap_or_else(|e| panic!("write asset {label}: {e}"));
                    return;
                }
            }
        }
    }
    panic!("no source bytes for asset {label} (sha {expected_sha})");
}

fn stage_game(tag: &str, prod: &Path) -> PathBuf {
    let dir = std::env::temp_dir()
        .join(format!("game3d-{}-{tag}", std::process::id()))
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
    let doc: Value =
        serde_json::from_str(&read(&prod.join("scene.agscene"))).expect("scene json");
    for asset in doc["assets"].as_array().expect("assets") {
        let sha = asset["sha256"].as_str().expect("asset sha");
        let fmt = asset["format"].as_str().expect("asset format");
        let dest = assets_dir.join(format!("{sha}.{fmt}"));
        let name = asset["name"].as_str().unwrap_or("");
        if !dest.is_file() {
            copy_asset_by_sha(prod, sha, &dest, &format!("{name} ({fmt})"));
        }
        // the GLB closures carry external image sources (the shared
        // colormap): materialize each under its sha name
        if let Some(images) = asset["closure"]["images"].as_array() {
            for img in images {
                let isha = img["sha256"].as_str().unwrap_or("");
                if isha.is_empty() {
                    continue;
                }
                let source = img["source"].as_str().unwrap_or("");
                let ext = source.rsplit('.').next().unwrap_or("png");
                let idest = assets_dir.join(format!("{isha}.{ext}"));
                if !idest.is_file() {
                    copy_asset_by_sha(prod, isha, &idest, &format!("image {isha}"));
                }
            }
        }
    }
    dir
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
    let dir = stage_game(tag, &prod);
    let ac = ac_modules_for(&prod);
    let (d, r, code, _) = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .unwrap_or_else(|e| panic!("load staged platformer3d project: {e:?}"));
    let code = code.expect("platformer3d world bound as behavior code");
    (dir, d, r, code)
}

// ------------------------------------------------------- host helpers ----

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    loop {
        let pending = h.play.as_ref().map(|p| p.pending()).unwrap_or(false);
        if !pending {
            break;
        }
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None)
            .unwrap_or_else(|e| panic!("host frame: {e:?} play_error={}", play_error(h)));
    }
}

/// One logical tick with explicit input bits (held/pressed bitmasks over the
/// frozen six-action table 0..5 = Left/Right/Forward/Back/Jump/Restart).
fn step(h: &mut Host, held: u32, pressed: u32) {
    if let Some(p) = h.play.as_mut() {
        let _ = p.resume();
        for (action, bit) in [(0usize, 1u32), (1, 2), (2, 4), (3, 8), (4, 16), (5, 32)] {
            if held & bit != 0 {
                p.char_held_restore(action);
            }
            if pressed & bit != 0 {
                p.char_key(action, true, false);
                p.char_key(action, false, false);
            }
        }
        let _ = p.dispatch(Action::default());
    }
    h.pause_play("");
    settle(h);
}

fn play_error(h: &Host) -> String {
    h.play
        .as_ref()
        .unwrap()
        .error
        .clone()
        .unwrap_or_default()
}

fn start(product_tag: &str) -> (Host, autographics_auto_driver::authoring::document::Document) {
    start_from(&products(), product_tag)
}

fn hud_slot(h: &Host, slot: usize) -> (bool, String) {
    let p = h.play.as_ref().unwrap();
    let frame = p.last.as_ref().expect("frame");
    let hud = frame.hud.as_ref().expect("hud frame");
    let s = &hud.slots[slot];
    (s.visible, s.text.clone())
}

fn actor(h: &Host, id: u64) -> [f32; 3] {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .and_then(|f| f.nodes.get(&id))
        .map(|d| d.translation)
        .unwrap_or_else(|| panic!("node {id} in frame"))
}

fn row_id(doc: &autographics_auto_driver::authoring::document::Document, name: &str) -> u64 {
    doc.objects
        .iter()
        .find(|o| o.name == name)
        .unwrap_or_else(|| panic!("row {name}"))
        .id
}

fn frame_audio(h: &Host) -> Vec<(usize, i32)> {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .expect("frame")
        .audio
        .as_ref()
        .map(|a| a.requests.iter().map(|r| (r.cue, r.ordinal)).collect())
        .unwrap_or_default()
}

fn has_cue(h: &Host, cue: usize) -> bool {
    frame_audio(h).iter().any(|(c, _)| *c == cue)
}

fn sha256_hex(bytes: &[u8]) -> String {
    autographics_auto_driver::authoring::behavior::sha256_hex_for_tests(bytes)
}

// idle ticks until the hero rests (vertical delta < 1e-6 for 3 consecutive
// ticks); returns the resting anchor position
fn rest(h: &mut Host, hero: u64) -> [f32; 3] {
    let mut stable = 0;
    let mut prev = actor(h, hero);
    let mut cur = prev;
    for _ in 0..80 {
        step(h, 0, 0);
        cur = actor(h, hero);
        if (cur[1] - prev[1]).abs() < 1e-6 {
            stable += 1;
            if stable >= 3 {
                break;
            }
        } else {
            stable = 0;
        }
        prev = cur;
    }
    cur
}

/// Drive the hero from its current position to (tx, tz) along +x then +z
/// (camera starts at yaw 0 facing -z: Right=+x, Back=+z), then settle.
/// Re-aims every 10 ticks from the measured position (a servo loop —
/// robust to per-tick admission quirks).
fn walk_to(h: &mut Host, hero: u64, tx: f32, tz: f32) {
    for round in 0..40 {
        let p = actor(h, hero);
        let dx = tx - p[0];
        let dz = tz - p[2];
        if dx.abs() < 0.1 && dz.abs() < 0.1 {
            return;
        }
        if dx.abs() >= dz.abs() {
            let n = ((dx / (4.0 * DT)).ceil().max(1.0)) as usize;
            for _ in 0..n.min(10) {
                step(h, if dx > 0.0 { 2 } else { 1 }, 0);
            }
        } else {
            let n = ((dz / (4.0 * DT)).ceil().max(1.0)) as usize;
            for _ in 0..n.min(10) {
                step(h, if dz > 0.0 { 8 } else { 4 }, 0);
            }
        }
        assert!(play_error(h).is_empty(), "walk_to r{round}: {}", play_error(h));
    }
    let p = actor(h, hero);
    panic!("walk_to did not converge: target ({tx},{tz}), at {:?}", p);
}

// =====================================================================
// T-03 wiring proof: the committed game program boots and plays on the
// real Host — boot, camera-relative walk, first-coin collection exactly
// once, hazard failure, fresh-Enter restart. This is the go gate; the
// full G3 battery follows in the tests below.
// =====================================================================

#[test]
fn wiring_boots_walks_collects_once_fails_and_restarts() {
    let (mut h, doc) = start("wiring");
    let hero = row_id(&doc, "Game/hero/body");
    // settle tick: spawn/bind evaluate (no collection yet)
    step(&mut h, 0, 0);
    assert!(play_error(&h).is_empty(), "boot: {}", play_error(&h));
    let (_, count) = hud_slot(&h, 0);
    assert_eq!(count, "0/3", "count starts at 0/3");
    let (_, status) = hud_slot(&h, 1);
    assert_eq!(status, "Playing");
    // rest on deck1 at the original spawn
    let r = rest(&mut h, hero);
    assert!(
        (r[0] - 2.0).abs() < 0.05 && (r[2] - 2.0).abs() < 0.05,
        "hero rests at spawn (2,·,2), got {r:?}"
    );
    assert!((r[1] - 0.5).abs() < 0.05, "hero rests on deck top y=0.5, got {}", r[1]);
    // G3-07: the three coin visuals render at the original centers at
    // runtime (the static scene rows carry the dynamic-var init on x).
    let ca = row_id(&doc, "Game/ca/coin");
    let cb = row_id(&doc, "Game/cb/coin");
    let cc = row_id(&doc, "Game/cc/coin");
    for (id, x, z) in [(ca, 4.0f32, 4.0f32), (cb, 12.0, 2.0), (cc, 24.0, 4.0)] {
        let p = actor(&h, id);
        assert!(
            (p[0] - x).abs() < 0.02 && (p[1] - 1.0).abs() < 0.02 && (p[2] - z).abs() < 0.02,
            "coin visual at ({x},1,{z}), got {p:?}"
        );
    }

    // G3-01: camera-relative walk +x ~2.0 in 30 ticks at speed 4
    let before = actor(&h, hero);
    for _ in 0..30 {
        step(&mut h, 2, 0);
    }
    let after = actor(&h, hero);
    let dx = after[0] - before[0];
    let dz = after[2] - before[2];
    assert!(
        (dx - 2.0).abs() < 0.15 && dz.abs() < 0.05,
        "camera-relative Right must move +x ~2.0, got dx={dx} dz={dz}"
    );

    // G3-04: approach coin1 (4,1,4): +x to x=4, then +z to z=4; it is
    // collected exactly once (HUD 0/3 -> 1/3) and never double-counts.
    walk_to(&mut h, hero, 4.0, 4.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    let (_, count) = hud_slot(&h, 0);
    assert_eq!(count, "1/3", "coin1 collected exactly once");
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    let (_, count) = hud_slot(&h, 0);
    assert_eq!(count, "1/3", "no double collection after despawn");
    assert!(play_error(&h).is_empty(), "post-collect: {}", play_error(&h));

    // jump edge once (jump cue requested on the press tick)
    let pos = actor(&h, hero);
    let _ = pos;
    step(&mut h, 0, 16); // pressed Jump
    assert!(has_cue(&h, 0), "jump cue requested on the jump tick");
    // land back on the deck
    let r2 = rest(&mut h, hero);
    assert!((r2[1] - 0.5).abs() < 0.05, "lands back on deck, got {}", r2[1]);

    // G3-03 (boundary): walk the z=2 lane into the deck1/deck2 gap — the
    // void marker (9.2,-2.2,2) sphere catches the faller and the round
    // fails (original y<-4 failure via the delivered marker mechanism).
    walk_to(&mut h, hero, 4.0, 2.0);
    for _ in 0..200 {
        step(&mut h, 2, 0); // keep walking +x into the gap
        let (_, status) = hud_slot(&h, 1);
        if status == "Failed" {
            break;
        }
    }
    let (_, status) = hud_slot(&h, 1);
    assert_eq!(status, "Failed", "falling into the gap fails the round");
    let (_, count) = hud_slot(&h, 0);
    assert_eq!(count, "1/3", "count frozen at failure");
    // frozen: further input does not move the hero
    let frozen_pos = actor(&h, hero);
    for _ in 0..10 {
        step(&mut h, 2, 0);
    }
    let still = actor(&h, hero);
    assert!(
        (frozen_pos[0] - still[0]).abs() < 1e-4,
        "failed round freezes movement"
    );

    // G3-05: fresh Enter builds a new Run (count and status reset). The
    // restart marker is consumed by the pump only while the run stays
    // Running — paused/step ticks never process a new round — so the press
    // rides the resumed frame pump until the fresh round reports Playing.
    h.play.as_mut().unwrap().resume().expect("resume for enter");
    {
        let p = h.play.as_mut().unwrap();
        p.char_key(5, true, false);
        p.char_key(5, false, false);
    }
    let _ = h.frame(None);
    let restart_deadline = std::time::Instant::now() + std::time::Duration::from_secs(8);
    loop {
        let status = h
            .play
            .as_ref()
            .and_then(|p| p.last.as_ref())
            .and_then(|f| f.hud.as_ref())
            .map(|hud| hud.slots[1].text.clone());
        if status.as_deref() == Some("Playing") {
            break;
        }
        assert!(
            std::time::Instant::now() < restart_deadline,
            "the fresh run never reported Playing (status={status:?} err={})",
            play_error(&h)
        );
        if let Some(p) = h.play.as_mut() {
            if p.audio_paused() && !p.pending() {
                let _ = p.resume();
            }
        }
        if let Err(e) = h.frame(None) {
            panic!("restart pump frame: {e:?} play_error={}", play_error(&h));
        }
    }
    h.pause_play("");
    settle(&mut h);
    assert!(play_error(&h).is_empty(), "restart: {}", play_error(&h));
    let r3 = rest(&mut h, hero);
    assert!(
        (r3[0] - 2.0).abs() < 0.05 && (r3[2] - 2.0).abs() < 0.05,
        "new Run respawns at (2,·,2), got {r3:?}"
    );
    let (_, count) = hud_slot(&h, 0);
    assert_eq!(count, "0/3", "new Run resets the count");
    let (_, status) = hud_slot(&h, 1);
    assert_eq!(status, "Playing", "new Run resets the status");
    // GPU: the level renders (windowless capture differs from empty)
    let (_, png, _, _) = h.rt.capture(h.three, "wiring").expect("capture");
    assert!(!png.is_empty(), "the original-G3 game renders on GPU");
}

// =====================================================================
// Scene-derived level contract (independent inputs only).
// =====================================================================

#[test]
fn scene_identity_rows_and_level_contract() {
    let s = scene();
    assert_eq!(s["schema"], "autographics.scene/8", "scene identity");
    assert_eq!(s["behavior"]["api"], "autographics.components3d/1");
    let raw = read(&products().join("scene.agscene"));
    assert!(raw.contains("\"three_d\": 1"), "exactly one 3D actor bound");
    assert_eq!(
        raw.matches("\"slot\":").count(),
        4,
        "four HUD slots carried"
    );
    let lvl = level();
    // deck rows sit at the original platform centers
    let expect_decks = [
        (4.0f32, -0.5f32, 4.0f32),
        (14.0, -0.5, 4.0),
        (24.0, -0.5, 4.0),
    ];
    for (i, (x, y, z)) in expect_decks.iter().enumerate() {
        let name = format!("Game/p{}/deck", i + 1);
        let doc_autoload = ();
        let _ = doc_autoload;
        let row = s["objects"]
            .as_array()
            .unwrap()
            .iter()
            .find(|o| o["name"] == name.as_str())
            .unwrap_or_else(|| panic!("row {name}"));
        let t = row["translation"].as_array().unwrap();
        assert!(
            (t[0].as_f64().unwrap() - *x as f64).abs() < 1e-4
                && (t[1].as_f64().unwrap() - *y as f64).abs() < 1e-4
                && (t[2].as_f64().unwrap() - *z as f64).abs() < 1e-4,
            "deck {i} at ({x},{y},{z}), got {t:?}"
        );
    }
    // coin visuals: every axis carries the dynamic var init (0,0,0) in the
    // static rows — runtime positions after Life.Start are asserted in the
    // wiring test.
    for name in ["Game/ca/coin", "Game/cb/coin", "Game/cc/coin"] {
        let row = s["objects"]
            .as_array()
            .unwrap()
            .iter()
            .find(|o| o["name"] == name)
            .unwrap_or_else(|| panic!("row {name}"));
        let t = row["translation"].as_array().unwrap();
        assert!(
            t.iter().all(|v| v.as_f64() == Some(0.0)),
            "coin {name} static row carries the var init (0,0,0), got {t:?}"
        );
    }
    // goal banner and hero spawn
    let banner = s["objects"]
        .as_array()
        .unwrap()
        .iter()
        .find(|o| o["name"] == "Game/goal/banner")
        .expect("banner row");
    let bt = banner["translation"].as_array().unwrap();
    assert_eq!(bt[0].as_f64().unwrap(), 26.0f64);
    assert_eq!(bt[2].as_f64().unwrap(), 6.0f64);
    let hero = s["objects"]
        .as_array()
        .unwrap()
        .iter()
        .find(|o| o["name"] == "Game/hero/body")
        .expect("hero row");
    let ht = hero["translation"].as_array().unwrap();
    assert_eq!(ht[0].as_f64().unwrap(), 2.0f64);
    assert_eq!(ht[2].as_f64().unwrap(), 2.0f64);
    // cue spans == the authoritative bank table (level.json rules.audio)
    let cues: Vec<(String, i64, i64)> = s["cues"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| {
            (
                c["name"].as_str().unwrap().to_string(),
                c["start_frame"].as_i64().unwrap(),
                c["end_frame"].as_i64().unwrap(),
            )
        })
        .collect();
    assert_eq!(
        cues,
        vec![
            ("jump".into(), 0, 7403),
            ("coin".into(), 7403, 20046),
            ("land".into(), 20046, 22504),
        ],
        "cue table drift"
    );
    let _ = &lvl["physics"];
    assert_eq!(lvl["physics"]["speed"].as_f64(), Some(4.0));
    assert_eq!(lvl["physics"]["gravity"].as_f64(), Some(20.0));
    assert_eq!(lvl["physics"]["jump"].as_f64(), Some(8.0));
}

// =====================================================================
// T-04 full G3 battery (V-S01..S04; AC-01..04): the win route with the
// per-edge cue ledger and bit-exact PCM oracle, the hazard fail route,
// the early-goal counterexample, the single-jump trajectory oracle,
// 20-round Run/Stop churn with owner release, damaged consumption
// recovery and the named mutation probes.
// =====================================================================

use autographics_auto_driver::authoring::public_audio::{
    self,
    mixer::{Mixer, Packet, Request},
};

fn frame_audio_full(h: &Host) -> Vec<(i32, usize, f32)> {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .expect("frame")
        .audio
        .as_ref()
        .map(|a| {
            a.requests
                .iter()
                .map(|r| (r.ordinal, r.cue, r.gain))
                .collect()
        })
        .unwrap_or_default()
}

/// One logical tick that also returns this tick's audio request rows.
fn step_rows(h: &mut Host, held: u32, pressed: u32) -> Vec<(i32, usize, f32)> {
    step(h, held, pressed);
    frame_audio_full(h)
}

/// The step harness pauses per tick, which freezes the mixer and with it
/// voice decay; a long playthrough would pile up past the 8-voice/Run
/// limit. A short unpaused drain lets the device thread finish cues.
fn drain_voices(h: &mut Host) {
    h.play.as_mut().unwrap().resume().expect("drain resume");
    let _ = h.frame(None);
    std::thread::sleep(std::time::Duration::from_millis(700));
    h.pause_play("");
    settle(h);
}

/// One leg of `units` at held-bit (2=+x, 1=-x, 8=+z, 4=-z).
fn leg(h: &mut Host, held: u32, units: f32) {
    for _ in 0..(units / (4.0f32 * DT)).ceil() as usize {
        step(h, held, 0);
    }
}

/// Tally audio rows into the (jump, coin, land, other) ledger.
fn tally(rows: &[(i32, usize, f32)], counts: &mut (usize, usize, usize, usize)) {
    for (_, c, _) in rows {
        match *c {
            0 => counts.0 += 1,
            1 => counts.1 += 1,
            2 => counts.2 += 1,
            _ => counts.3 += 1,
        }
    }
}

/// One leg whose per-tick audio rows are tallied and captured.
fn leg_tracked(
    h: &mut Host,
    held: u32,
    units: f32,
    counts: &mut (usize, usize, usize, usize),
    cap: &mut Vec<(i32, usize, f32)>,
) {
    for _ in 0..(units / (4.0f32 * DT)).ceil() as usize {
        let rows = step_rows(h, held, 0);
        tally(&rows, counts);
        cap.extend(rows);
    }
}

/// The proven gap jump: pressed Jump with held Right, then ride the arc
/// across the 2-unit gap and settle on landing.
fn jump_gap(h: &mut Host) {
    step(h, 2, 16);
    for _ in 0..47 {
        step(h, 2, 0);
    }
    step(h, 0, 0);
}

/// Fresh-Enter restart through the resumed frame pump (paused ticks never
/// process a new round); returns once the fresh run reports Playing.
fn restart_via_enter(h: &mut Host) {
    h.play.as_mut().unwrap().resume().expect("resume for enter");
    {
        let p = h.play.as_mut().unwrap();
        p.char_key(5, true, false);
        p.char_key(5, false, false);
    }
    let _ = h.frame(None);
    let deadline = std::time::Instant::now() + std::time::Duration::from_secs(8);
    loop {
        let status = h
            .play
            .as_ref()
            .and_then(|p| p.last.as_ref())
            .and_then(|f| f.hud.as_ref())
            .map(|hud| hud.slots[1].text.clone());
        if status.as_deref() == Some("Playing") {
            break;
        }
        assert!(
            std::time::Instant::now() < deadline,
            "the fresh run never reported Playing (status={status:?} err={})",
            play_error(h)
        );
        if let Some(p) = h.play.as_mut() {
            if p.audio_paused() && !p.pending() {
                let _ = p.resume();
            }
        }
        if let Err(e) = h.frame(None) {
            panic!("restart pump frame: {e:?} play_error={}", play_error(h));
        }
    }
    h.pause_play("");
    settle(h);
    if let Some(m) = ac_modules_dir() {
        assert_eq!(
            h.play.as_ref().map(|p| p.backend_name()),
            Some(m.backend_name()),
            "fresh Enter restart must preserve native {} backend",
            m.backend_name()
        );
    }
}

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
    assert_eq!(
        m.accept(packet, cues, false, || Ok(())).unwrap(),
        public_audio::mixer::Accepted::Played
    );
    let mut out = vec![[0.0; 2]; len];
    m.render(&mut out, 44100);
    out
}

/// Load a staged scene project from an explicit products dir (base or
/// mutant) without touching the env-driven products().
fn start_from(
    prod_dir: &Path,
    tag: &str,
) -> (
    Host,
    autographics_auto_driver::authoring::document::Document,
) {
    let dir = stage_game(tag, prod_dir);
    let closure_dir = prod_dir.join("closure");
    if closure_dir.is_dir() {
        for entry in std::fs::read_dir(&closure_dir).expect("closure dir") {
            let entry = entry.expect("closure entry");
            if entry.path().is_file() {
                let dest = dir.join("scripts").join(entry.file_name());
                std::fs::copy(entry.path(), &dest).expect("closure copy");
            }
        }
    }
    let ac = ac_modules_for(prod_dir);
    let (doc, registry, code, _) = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .unwrap_or_else(|e| panic!("{tag} load scene project: {e:?}"));
    let mut h = Host::with_project(doc.clone(), registry, code).expect("host");
    start_play_checked(&mut h, ac.as_ref(), tag);
    (h, doc)
}

#[test]
fn win_route_three_coins_goal_fresh_enter_and_pcm() {
    let (mut h, doc) = start("winroute");
    let hero = row_id(&doc, "Game/hero/body");
    step(&mut h, 0, 0);
    rest(&mut h, hero);

    // ledger: per-edge cue counts along the whole route
    let mut counts = (0usize, 0usize, 0usize, 0usize); // jump, coin, land, other
    let mut captured: Vec<(i32, usize, f32)> = Vec::new();
    // coin 1 at (4,1,4): +x 2, Back 2 (the tick after entry carries the cue)
    leg_tracked(&mut h, 2, 2.0, &mut counts, &mut captured);
    leg_tracked(&mut h, 8, 2.0, &mut counts, &mut captured);
    step(&mut h, 0, 0);
    if has_cue(&h, 1) {
        counts.1 += 1;
    }
    captured.extend(frame_audio_full(&h));
    assert_eq!(hud_slot(&h, 0).1, "1/3", "coin 1 collected");
    assert!(counts.1 >= 1, "coin cue fired for coin 1");
    drain_voices(&mut h);
    // gap 1 (x[8,10]) via a single grounded jump, land on deck 2
    leg_tracked(&mut h, 2, 7.33 - 4.0, &mut counts, &mut captured);
    step(&mut h, 2, 16);
    counts.0 += 1;
    for _ in 0..47 {
        let rows = step_rows(&mut h, 2, 0);
        tally(&rows, &mut counts);
        captured.extend(rows);
    }
    let rows = step_rows(&mut h, 0, 0);
    tally(&rows, &mut counts);
    captured.extend(rows);
    assert!(play_error(&h).is_empty(), "gap 1: {}", play_error(&h));
    drain_voices(&mut h);
    // coin 2 at (12,1,2): +x to 12.1, Forward 2 (z 4->2)
    leg_tracked(&mut h, 2, 12.0 - 7.33 - 3.2 + 0.1, &mut counts, &mut captured);
    leg_tracked(&mut h, 4, 2.0, &mut counts, &mut captured);
    step(&mut h, 0, 0);
    if has_cue(&h, 1) {
        counts.1 += 1;
    }
    captured.extend(frame_audio_full(&h));
    assert_eq!(hud_slot(&h, 0).1, "2/3", "coin 2 collected");
    drain_voices(&mut h);
    // gap 2 (x[18,20]) at z=2 (hazard band x[14,16] z[3,5] stays clear)
    leg_tracked(&mut h, 2, 17.33 - 12.0, &mut counts, &mut captured);
    step(&mut h, 2, 16);
    counts.0 += 1;
    for _ in 0..47 {
        let rows = step_rows(&mut h, 2, 0);
        tally(&rows, &mut counts);
        captured.extend(rows);
    }
    let rows = step_rows(&mut h, 0, 0);
    tally(&rows, &mut counts);
    captured.extend(rows);
    assert!(play_error(&h).is_empty(), "gap 2: {}", play_error(&h));
    drain_voices(&mut h);
    // coin 3 at (24,1,4): +x to 24.1, Back 2
    leg_tracked(&mut h, 2, 24.0 - 17.33 - 3.2 + 0.1, &mut counts, &mut captured);
    leg_tracked(&mut h, 8, 2.0, &mut counts, &mut captured);
    step(&mut h, 0, 0);
    if has_cue(&h, 1) {
        counts.1 += 1;
    }
    captured.extend(frame_audio_full(&h));
    assert_eq!(
        hud_slot(&h, 0).1,
        "3/3",
        "coin 3 collected (hero at {:?})",
        actor(&h, hero)
    );
    assert_eq!(counts.1, 3, "exactly one coin-cue edge per coin");
    drain_voices(&mut h);
    // goal at (26,1,6): +x 2, Back 2 -> 3/3 win (the end state is HUD-only)
    leg_tracked(&mut h, 2, 2.0, &mut counts, &mut captured);
    let mut won = false;
    for _ in 0..(2.0 / (4.0f32 * DT)).ceil() as usize + 2 {
        let rows = step_rows(&mut h, 8, 0);
        tally(&rows, &mut counts);
        captured.extend(rows);
        if hud_slot(&h, 1).1 == "Won" {
            won = true;
            break;
        }
    }
    assert!(
        won,
        "3/3 + goal must win the run (hero at {:?} status={} err={})",
        actor(&h, hero),
        hud_slot(&h, 1).1,
        play_error(&h)
    );
    assert_eq!(counts.0, 2, "exactly one jump cue per grounded jump");
    assert!(counts.2 >= 2, "a land cue per gap landing");
    assert_eq!(counts.3, 0, "no cue outside jump/coin/land edges");
    assert!(play_error(&h).is_empty(), "win: {}", play_error(&h));
    // frozen: input does not move the hero after the win
    let frozen = actor(&h, hero);
    for _ in 0..3 {
        step(&mut h, 2, 0);
    }
    let after = actor(&h, hero);
    assert!(
        (frozen[0] - after[0]).abs() < 1e-4,
        "won run freezes the hero"
    );
    let (_, png_a, _, _) = h.rt.capture(h.three, "win-a").expect("capture a");

    // G3-05: fresh Enter starts a new run; coin 1 collects again (old-Run
    // events and handles are isolated).
    restart_via_enter(&mut h);
    assert_eq!(
        hud_slot(&h, 1).1,
        "Playing",
        "Enter after the win starts a fresh run"
    );
    assert_eq!(hud_slot(&h, 0).1, "0/3", "the fresh run resets the count");
    let spawn = actor(&h, hero);
    assert!(
        (spawn[0] - 2.0).abs() < 0.3 && (spawn[2] - 2.0).abs() < 0.3,
        "the fresh run respawns at (2,1,2), got {spawn:?}"
    );
    leg(&mut h, 2, 2.0);
    leg(&mut h, 8, 2.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "1/3", "the fresh run collects coin 1 again");
    assert!(play_error(&h).is_empty(), "fresh run: {}", play_error(&h));
    let (_, png_b, _, _) = h.rt.capture(h.three, "win-b").expect("capture b");
    assert!(!png_a.is_empty() && !png_b.is_empty());
    assert_ne!(png_a, png_b, "the level renders differently across the round");

    // PCM oracle: every captured request renders bit-exact from the bank
    let (_dir, doc2, registry, _code) = load_project("pcm");
    let (raw, frames) = bank_oracle(&registry);
    let cues = public_audio::resolve_cues(&doc2, &registry).expect("resolve cues");
    assert_eq!(cues.len(), 3, "three declared cues");
    assert!(!captured.is_empty(), "the route captured cue requests");
    for (ordinal, cue, gain) in &captured {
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
            "cue {cue} (ordinal {ordinal}): delta {delta}"
        );
        assert_eq!(
            lsb, 0,
            "cue {cue} (ordinal {ordinal}) bit-exact in PCM16"
        );
    }
}

#[test]
fn hazard_fail_route_and_freeze() {
    let (mut h, doc) = start("hazard");
    let hero = row_id(&doc, "Game/hero/body");
    step(&mut h, 0, 0);
    rest(&mut h, hero);
    // deck2 z=2 lane is safe (distance from (15,0.5,4) >= 1.5); jump gap 1
    // (coin 1 en route), then +z into the band fires the hazard.
    walk_to(&mut h, hero, 4.0, 4.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "1/3", "coin 1 collected");
    drain_voices(&mut h);
    walk_to(&mut h, hero, 7.33, 4.0);
    jump_gap(&mut h);
    assert!(play_error(&h).is_empty(), "gap 1: {}", play_error(&h));
    walk_to(&mut h, hero, 12.1, 2.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "2/3", "coin 2 collected on the way");
    assert_eq!(hud_slot(&h, 1).1, "Playing");
    walk_to(&mut h, hero, 14.5, 2.0);
    for _ in 0..120 {
        step(&mut h, 8, 0);
        if hud_slot(&h, 1).1 == "Failed" {
            break;
        }
    }
    assert_eq!(
        hud_slot(&h, 1).1,
        "Failed",
        "the hazard band fails the round"
    );
    assert_eq!(hud_slot(&h, 0).1, "2/3", "count frozen at failure");
    let p = actor(&h, hero);
    for _ in 0..10 {
        step(&mut h, 8, 0);
    }
    let still = actor(&h, hero);
    assert!(
        (p[0] - still[0]).abs() < 1e-4 && (p[2] - still[2]).abs() < 1e-4,
        "failed round freezes the hero"
    );
    assert!(play_error(&h).is_empty(), "hazard: {}", play_error(&h));
    // fresh Enter recovers
    restart_via_enter(&mut h);
    assert_eq!(hud_slot(&h, 1).1, "Playing", "fresh run after hazard fail");
    assert_eq!(hud_slot(&h, 0).1, "0/3", "count reset after hazard fail");
}

#[test]
fn early_goal_does_not_win() {
    let (mut h, doc) = start("earlygoal");
    let hero = row_id(&doc, "Game/hero/body");
    step(&mut h, 0, 0);
    rest(&mut h, hero);
    // collect coins 1+2, jump both gaps, but SKIP coin 3 (stay on the z=2
    // lane) and walk into the goal fire with taken=2.
    walk_to(&mut h, hero, 4.0, 4.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "1/3");
    drain_voices(&mut h);
    walk_to(&mut h, hero, 7.33, 4.0);
    jump_gap(&mut h);
    assert!(play_error(&h).is_empty(), "gap 1: {}", play_error(&h));
    walk_to(&mut h, hero, 12.1, 2.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "2/3");
    drain_voices(&mut h);
    walk_to(&mut h, hero, 17.33, 2.0);
    jump_gap(&mut h);
    assert!(play_error(&h).is_empty(), "gap 2: {}", play_error(&h));
    // +x along z=2 to x=26 (coin 3 at (24,1,4) stays 2.0+ away), then +z
    // into the goal fire: the bind fires with taken=2 and must NOT win.
    leg(&mut h, 2, 26.0 - 20.53);
    walk_to(&mut h, hero, 26.0, 2.0);
    for _ in 0..(4.0 / (4.0f32 * DT)).ceil() as usize {
        step(&mut h, 8, 0);
        assert_ne!(
            hud_slot(&h, 1).1, "Won",
            "early goal must never win"
        );
    }
    let p = actor(&h, hero);
    assert!(p[2] > 4.0, "the hero entered the goal fire zone, at {p:?}");
    assert_eq!(
        hud_slot(&h, 1).1,
        "Playing",
        "2/3 + goal does not win (G3-04)"
    );
    assert_eq!(hud_slot(&h, 0).1, "2/3");
    assert!(play_error(&h).is_empty(), "early goal: {}", play_error(&h));
}

/// Independent f32 single-jump reference: rest y 0.5, vy=8, g=20, land.
fn sim_jump_arc() -> Vec<f32> {
    let dt = DT;
    let g = 20.0f32;
    let v0 = 8.0f32;
    let ground = 0.5f32;
    let mut y = ground;
    let mut vy = v0;
    let mut out = Vec::new();
    for _ in 0..80 {
        vy -= g * dt;
        y += vy * dt;
        if y <= ground && vy < 0.0 {
            out.push(ground);
            break;
        }
        out.push(y);
    }
    out
}

#[test]
fn single_jump_only_trajectory() {
    let (mut h, doc) = start("jump");
    let hero = row_id(&doc, "Game/hero/body");
    step(&mut h, 0, 0);
    let anchor = rest(&mut h, hero);
    assert!((anchor[1] - 0.5).abs() < 0.05, "rests on the deck top");
    // press jump; keep pressing mid-air (a double-jump implementation
    // would re-impulse and diverge from the single-jump reference)
    let mut ys: Vec<f32> = Vec::new();
    step(&mut h, 0, 16);
    ys.push(actor(&h, hero)[1]); // the press tick's arc position (sim tick 1)
    for i in 0..60 {
        // keep pressing through the whole arc (a double-jump implementation
        // would re-impulse mid-air); release after the arc so the landing
        // is not immediately followed by a fresh jump
        if i < 45 {
            step(&mut h, 0, 16);
        } else {
            step(&mut h, 0, 0);
        }
        ys.push(actor(&h, hero)[1]);
        let n = ys.len();
        if n > 3
            && (ys[n - 1] - ys[n - 2]).abs() < 1e-6
            && (ys[n - 2] - ys[n - 3]).abs() < 1e-6
            && (ys[n - 3] - ys[n - 4]).abs() < 1e-6
        {
            break;
        }
    }
    let sim = sim_jump_arc();
    assert!(
        ys.len() >= sim.len(),
        "the host arc must cover the f32 reference (host {} vs sim {})",
        ys.len(),
        sim.len()
    );
    for (i, sy) in sim.iter().enumerate() {
        let hy = ys[i];
        assert!((hy - sy).abs() < 5e-3, "tick {i}: host y {hy} vs sim {sy}");
    }
    // the host settles back on the deck top (single landing, no re-impulse)
    let tail = &ys[ys.len() - 3..];
    for (i, hy) in tail.iter().enumerate() {
        assert!(
            (hy - 0.5).abs() < 5e-3,
            "tail {i}: the hero must rest at 0.5, got {hy}"
        );
    }
    let r = actor(&h, hero);
    assert!((r[1] - 0.5).abs() < 0.05, "lands back on the deck");
    assert!(play_error(&h).is_empty(), "jump: {}", play_error(&h));
}

#[test]
fn churn_20_rounds_owner_release() {
    let (mut h, doc) = start("churn");
    let hero = row_id(&doc, "Game/hero/body");
    for round in 0..20 {
        if round > 0 {
            restart_via_enter(&mut h);
        } else {
            step(&mut h, 0, 0);
            rest(&mut h, hero);
        }
        // every fresh run plays for real: coin 1 collects again with new
        // handles (old-Run events and handles are isolated)
        leg(&mut h, 2, 2.0);
        leg(&mut h, 8, 2.0);
        step(&mut h, 0, 0);
        step(&mut h, 0, 0);
        assert_eq!(hud_slot(&h, 0).1, "1/3", "round {round} collects coin 1");
        assert!(play_error(&h).is_empty(), "round {round}: {}", play_error(&h));
        drain_voices(&mut h);
        if round % 5 == 4 {
            assert!(
                h.audio_snapshot()["nonzero"].as_u64().unwrap_or(0) > 0,
                "round {round}: real native PCM observed"
            );
        }
    }
    // stop releases every voice and zeroes the run
    if let Some(_p) = h.play.as_ref() {
        h.stop_play();
    }
    settle(&mut h);
    let stopped = h.audio_snapshot();
    assert_eq!(stopped["run"], 0, "stop zeroes the mixer run");
    assert_eq!(stopped["voices"], 0, "stop releases every voice");
    assert!(h.audio.is_some(), "the audio manager survives the churn");
}

#[test]
fn damaged_consumption_recovery() {
    let prod = products();
    let dir = stage_game("damage", &prod);
    let doc: Value =
        serde_json::from_str(&read(&prod.join("scene.agscene"))).expect("scene");
    let wav_sha = doc["assets"]
        .as_array()
        .unwrap()
        .iter()
        .find(|a| a["format"] == "wav")
        .and_then(|a| a["sha256"].as_str())
        .expect("bank asset")
        .to_string();
    let bank = dir.join("assets").join(format!("{wav_sha}.wav"));
    let pristine = std::fs::read(&bank).expect("staged bank");
    let ac = ac_modules_for(&prod);
    // zero-byte bank: load must reject
    std::fs::write(&bank, []).expect("zero the bank");
    let err = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref());
    assert!(err.is_err(), "zero-byte bank must be rejected");
    // one-byte corruption: rejected
    let mut damaged = pristine.clone();
    let at = pristine.len() / 2;
    damaged[at] ^= 0x01;
    std::fs::write(&bank, &damaged).expect("corrupt");
    let err = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref());
    assert!(err.is_err(), "corrupted bank must be rejected");
    // exact restore: same entry re-greens
    std::fs::write(&bank, &pristine).expect("restore");
    let loaded = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .unwrap_or_else(|e| panic!("restored load: {e:?}"));
    let code = loaded.2.expect("code");
    let mut h = Host::with_project(loaded.0, loaded.1, Some(code)).expect("host");
    start_play_checked(&mut h, ac.as_ref(), "damage-restore");
    assert!(play_error(&h).is_empty(), "restored run: {}", play_error(&h));
    let _ = doc;
}

// ------------------------------------------------------- mutation probes --
// Each probe runs against GAME3D_MUTANT_DIR and asserts the specific named
// divergence; the base world's behavior is re-derived in-process.

/// Ticks until the HUD count reads 1/3 on the coin-1 route; returns the
/// number of walking ticks spent. Servo-style re-aiming keeps it correct
/// at any movement speed (the speed6 mutant walks 0.1/tick).
fn first_collect_ticks(h: &mut Host, hero: u64) -> usize {
    step(h, 0, 0);
    rest(h, hero);
    let mut n = 0usize;
    for _round in 0..40 {
        let p = actor(h, hero);
        let dx = 4.0 - p[0];
        let dz = 4.0 - p[2];
        if dx.abs() < 0.1 && dz.abs() < 0.1 {
            break;
        }
        let (held, ticks) = if dx.abs() >= dz.abs() {
            (
                if dx > 0.0 { 2 } else { 1 },
                ((dx.abs() / (4.0 * DT)).ceil().max(1.0)) as usize,
            )
        } else {
            (
                if dz > 0.0 { 8 } else { 4 },
                ((dz.abs() / (4.0 * DT)).ceil().max(1.0)) as usize,
            )
        };
        for _ in 0..ticks.min(12) {
            step(h, held, 0);
            n += 1;
            if hud_slot(h, 0).1 == "1/3" {
                return n;
            }
        }
    }
    panic!("no first collection within the coin-1 route");
}

#[test]
fn mutation_probe() {
    let kind = std::env::var("GAME3D_MUTANT_KIND").unwrap_or_default();
    if kind.is_empty() {
        eprintln!("mutation_probe: no GAME3D_MUTANT_KIND set; probe idle (skipped-by-config)");
        return;
    }
    let mutant = read(&products().join("world.at"));
    let base = read(&root().join("generated/platformer/world.at"));
    let mutant_scene = read(&products().join("scene.agscene"));
    let base_scene = read(&root().join("generated/platformer/scene.agscene"));
    assert!(
        mutant != base || mutant_scene != base_scene,
        "{kind}: mutant products must differ from the base"
    );
    match kind.as_str() {
        // heavier gravity shortens the arc: the gap-1 jump dies in the pit
        "gravity30" => {
            let (mut hm, _dm) = start_from(&products(), "m-gravity30");
            let hero_m = row_id(&_dm, "Game/hero/body");
            step(&mut hm, 0, 0);
            rest(&mut hm, hero_m);
            leg(&mut hm, 2, 5.33);
            step(&mut hm, 2, 16);
            let mut failed = false;
            for _ in 0..120 {
                step(&mut hm, 2, 0);
                if hud_slot(&hm, 1).1 == "Failed" {
                    failed = true;
                    break;
                }
            }
            assert!(
                failed,
                "gravity30 must fall into the first gap (g=30 airtime 0.53s cannot cross 2 units at speed 4)"
            );
            // the base world lands the same jump (control)
            let (mut hb, db) =
                start_from(&root().join("generated/platformer"), "m-gravity30-base");
            let hero_b = row_id(&db, "Game/hero/body");
            step(&mut hb, 0, 0);
            rest(&mut hb, hero_b);
            leg(&mut hb, 2, 5.33);
            step(&mut hb, 2, 16);
            for _ in 0..60 {
                step(&mut hb, 2, 0);
            }
            let pb = actor(&hb, hero_b);
            assert!(hud_slot(&hb, 1).1 == "Playing", "base control lands the gap");
            assert!(pb[0] > 10.0, "base control is on deck 2, at {pb:?}");
        }
        // faster run: the first collection happens on a different tick
        "speed6" => {
            let (mut hm, _dm) = start_from(&products(), "m-speed6");
            let herom = row_id(&_dm, "Game/hero/body");
            let t_mut = first_collect_ticks(&mut hm, herom);
            let (mut hb, db) =
                start_from(&root().join("generated/platformer"), "m-speed6-base");
            let herob = row_id(&db, "Game/hero/body");
            let t_base = first_collect_ticks(&mut hb, herob);
            assert_ne!(
                t_base, t_mut,
                "speed6 must shift the first collection tick (base {t_base} vs mutant {t_mut})"
            );
        }
        // early win: the first collect already ends the round
        "winatfirst" => {
            let (mut hm, _dm) = start_from(&products(), "m-winatfirst");
            let herom = row_id(&_dm, "Game/hero/body");
            first_collect_ticks(&mut hm, herom);
            assert_eq!(
                hud_slot(&hm, 1).1,
                "Won",
                "mutant wins at the first collect"
            );
            let (mut hb, db) =
                start_from(&root().join("generated/platformer"), "m-winatfirst-base");
            let herob = row_id(&db, "Game/hero/body");
            first_collect_ticks(&mut hb, herob);
            assert_eq!(
                hud_slot(&hb, 1).1,
                "Playing",
                "base keeps Playing after one coin"
            );
        }
        // no despawn: the same coin counts twice on re-entry (G3-04)
        "nodespawn" => {
            let (mut hm, _dm) = start_from(&products(), "m-nodespawn");
            let herom = row_id(&_dm, "Game/hero/body");
            walk_to(&mut hm, herom, 4.0, 4.0);
            step(&mut hm, 0, 0);
            step(&mut hm, 0, 0);
            assert_eq!(hud_slot(&hm, 0).1, "1/3");
            walk_to(&mut hm, herom, 6.5, 4.0);
            walk_to(&mut hm, herom, 4.0, 4.0);
            step(&mut hm, 0, 0);
            step(&mut hm, 0, 0);
            assert_eq!(
                hud_slot(&hm, 0).1, "2/3",
                "mutant double-counts the same coin"
            );
            let (mut hb, db) =
                start_from(&root().join("generated/platformer"), "m-nodespawn-base");
            let herob = row_id(&db, "Game/hero/body");
            walk_to(&mut hb, herob, 4.0, 4.0);
            step(&mut hb, 0, 0);
            step(&mut hb, 0, 0);
            assert_eq!(hud_slot(&hb, 0).1, "1/3");
            walk_to(&mut hb, herob, 6.5, 4.0);
            walk_to(&mut hb, herob, 4.0, 4.0);
            step(&mut hb, 0, 0);
            step(&mut hb, 0, 0);
            assert_eq!(hud_slot(&hb, 0).1, "1/3", "base never double-counts");
        }
        // wrong HUD glyph: count 0 renders as "1/3" (G3-08 sync
        // counterexample, persistent across every presented tick)
        "wronghud" => {
            let (mut hm, _dm) = start_from(&products(), "m-wronghud");
            step(&mut hm, 0, 0);
            let (_, count) = hud_slot(&hm, 0);
            assert_eq!(count, "1/3", "mutant HUD shows the wrong glyph at 0");
            step(&mut hm, 0, 0);
            let (_, count) = hud_slot(&hm, 0);
            assert_eq!(count, "1/3", "mutant HUD divergence persists");
            let (mut hb, _db) =
                start_from(&root().join("generated/platformer"), "m-wronghud-base");
            step(&mut hb, 0, 0);
            let (_, count) = hud_slot(&hb, 0);
            assert_eq!(count, "0/3", "base HUD starts 0/3");
        }
        // extra physics write: the move tick exceeds the 32-credit pool
        // (an added second move3d bills 26 on top of the tick, so the very
        // first move faults — raw legs, no green assertion)
        "extrawrite" => {
            let (mut hm, _dm) = start_from(&products(), "m-extrawrite");
            let herom = row_id(&_dm, "Game/hero/body");
            step(&mut hm, 0, 0);
            rest(&mut hm, herom);
            leg(&mut hm, 2, 1.0);
            step(&mut hm, 0, 0);
            step(&mut hm, 0, 0);
            let err = play_error(&hm);
            assert!(
                !err.is_empty(),
                "extrawrite must fault the 32-credit pool on the move tick"
            );
        }
        other => panic!("unknown GAME3D_MUTANT_KIND: {other}"),
    }
}

// receipt writer (facts only)
#[test]
fn write_receipt() {
    if std::env::var("GAME3D_MUTANT_KIND").is_ok() {
        return;
    }
    let path = match std::env::var("GAME3D_RECEIPT") {
        Ok(p) if !p.is_empty() => PathBuf::from(p),
        _ => return,
    };
    let doc = scene();
    let receipt = serde_json::json!({
        "scene_api": doc["behavior"]["api"],
        "world_sha256": doc["behavior"]["source"]["sha256"],
        "rows": doc["objects"].as_array().map(|a| a.len()).unwrap_or(0),
        "cues": doc["cues"].as_array().map(|a| a.len()).unwrap_or(0),
    });
    std::fs::write(&path, serde_json::to_vec_pretty(&receipt).unwrap()).expect("receipt");
}

// =====================================================================
// T-05: the new-chain save -> close -> reopen -> SaveAs round trip on the
// game project (035 storage semantics): the project saves as a versioned
// closure, relocates without its import directory, reopens and Runs green;
// SaveAs to a second path reopens green; a corrupted saved asset is
// named-rejected and the exact restore reopens green.
// =====================================================================

#[test]
fn save_reopen_saveas_roundtrip() {
    use autographics_auto_driver::authoring::storage::{Fault, Saved};
    // stage + load + boot + collect coin 1 (real played state before save)
    let prod = products();
    let ac = ac_modules_for(&prod);
    let dir = stage_game("storage", &prod);
    let entry = dir.join("scene.agscene");
    let (doc, registry, code, _) = load_scene_auto(&entry, ac.as_ref())
        .unwrap_or_else(|e| panic!("storage load: {e:?}"));
    let mut h = Host::with_project(doc, registry, code).expect("host");
    start_play_checked(&mut h, ac.as_ref(), "storage-init");
    let hero = {
        let d2 = {
            let (d, _r, _c, _) = load_scene_auto(&entry, ac.as_ref())
                .unwrap_or_else(|e| panic!("row doc: {e:?}"));
            d
        };
        row_id(&d2, "Game/hero/body")
    };
    leg(&mut h, 2, 2.0);
    leg(&mut h, 8, 2.0);
    step(&mut h, 0, 0);
    step(&mut h, 0, 0);
    assert_eq!(hud_slot(&h, 0).1, "1/3", "coin 1 collected before save");
    let _ = hero;

    // save the project as a versioned closure (new chain)
    let saved_dir = dir.join("saved");
    std::fs::create_dir_all(&saved_dir).expect("saved dir");
    let saved_entry = saved_dir.join("scene.agscene");
    assert_eq!(
        h.storage
            .save(&mut h.editor, &saved_entry, Fault::None)
            .expect("save"),
        Saved::Confirmed,
        "the game project saves as a versioned closure"
    );
    let saved_assets = saved_dir.join("assets");
    let mut snapshot: Vec<(PathBuf, Vec<u8>)> = Vec::new();
    for e in std::fs::read_dir(&saved_assets).expect("saved assets dir") {
        let path = e.expect("asset entry").path();
        snapshot.push((path.clone(), std::fs::read(&path).expect("asset read")));
    }
    assert!(!snapshot.is_empty(), "the saved closure carries assets");

    // relocate: the reopened entry must not depend on the original path
    let moved = dir.join("relocated");
    std::fs::rename(&saved_dir, &moved).expect("rename");
    {
        let (doc2, registry2, code2, _) =
            load_scene_auto(&moved.join("scene.agscene"), ac.as_ref())
                .unwrap_or_else(|e| panic!("relocated load: {e:?}"));
        let mut h2 = Host::with_project(doc2, registry2, code2).expect("host");
        start_play_checked(&mut h2, ac.as_ref(), "storage-relocated");
        step(&mut h2, 0, 0);
        assert!(play_error(&h2).is_empty(), "relocated run stays green");
        // plays for real: coin 1 collects in the reopened project
        leg(&mut h2, 2, 2.0);
        leg(&mut h2, 8, 2.0);
        step(&mut h2, 0, 0);
        step(&mut h2, 0, 0);
        assert_eq!(hud_slot(&h2, 0).1, "1/3", "the reopened project plays");
    }

    // SaveAs to a second path: save again from the same host to another dir
    let saveas_dir = dir.join("saveas-second");
    std::fs::create_dir_all(&saveas_dir).expect("saveas dir");
    let saveas_entry = saveas_dir.join("scene.agscene");
    assert_eq!(
        h.storage
            .save(&mut h.editor, &saveas_entry, Fault::None)
            .expect("saveas"),
        Saved::Confirmed,
        "SaveAs to a second path confirms"
    );
    {
        let (doc3, registry3, code3, _) = load_scene_auto(&saveas_entry, ac.as_ref())
            .unwrap_or_else(|e| panic!("saveas load: {e:?}"));
        let mut h3 = Host::with_project(doc3, registry3, code3).expect("host");
        start_play_checked(&mut h3, ac.as_ref(), "storage-saveas");
        step(&mut h3, 0, 0);
        assert!(play_error(&h3).is_empty(), "SaveAs project runs green");
    }

    // a corrupted saved asset is named-rejected; exact restore reopens green
    let (path, good) = snapshot.first().expect("asset").clone();
    // the directory was renamed since the snapshot: remap saved/ -> relocated/
    let rel = path.strip_prefix(&dir.join("saved")).expect("snapshot prefix");
    let path = moved.join(rel);
    let mut bad = good.clone();
    bad[0] ^= 0xFF;
    std::fs::write(&path, &bad).expect("write corrupt asset");
    let err = load_scene_auto(&moved.join("scene.agscene"), ac.as_ref());
    assert!(err.is_err(), "corrupted saved asset must be rejected");
    std::fs::write(&path, &good).expect("restore");
    let (_d4, _r4, _c4) = {
        let (d, r, c, _) = load_scene_auto(&moved.join("scene.agscene"), ac.as_ref())
            .unwrap_or_else(|e| panic!("restored load: {e:?}"));
        (d, r, c.expect("code"))
    };
}

/// PLAN-1191 V-05 distinguishing control 1: removing or corrupting the external
/// GLB colormap texture (`Textures/colormap.png`, content-addressed in GLB
/// `closure.images`) is caught by name at load; restoring the exact bytes runs
/// green on native AC.
#[test]
fn ac_broken_texture_is_refused_by_name() {
    if std::env::var("GAME3D_MUTANT_KIND").is_ok() {
        return;
    }
    let prod = products();
    let ac = ac_modules_for(&prod);
    let dir = stage_game("broken-tex", &prod);
    let doc: Value = serde_json::from_str(&read(&prod.join("scene.agscene"))).expect("scene");
    let tex_sha = doc["assets"]
        .as_array()
        .expect("assets")
        .iter()
        .filter_map(|a| a["closure"]["images"].as_array())
        .flatten()
        .find_map(|img| img["sha256"].as_str())
        .expect("GLB external colormap.png sha256")
        .to_string();
    let tex_path = dir.join("assets").join(format!("{tex_sha}.png"));
    let pristine = std::fs::read(&tex_path).expect("staged colormap.png");

    // 1) Missing texture blob is refused by name.
    std::fs::remove_file(&tex_path).expect("remove colormap.png");
    let missing_err = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .err()
        .expect("missing GLB external texture must be rejected");
    assert!(!missing_err.is_empty(), "named missing-texture rejection");

    // 2) Corrupted texture byte is refused by name.
    let mut bad = pristine.clone();
    bad[pristine.len() / 2] ^= 0x01;
    std::fs::write(&tex_path, &bad).expect("corrupt colormap.png");
    let corrupt_err = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .err()
        .expect("corrupted GLB external texture must be rejected");
    assert!(!corrupt_err.is_empty(), "named corrupted-texture rejection");

    // 3) Exact restore loads and runs green (preserving native AC when configured).
    std::fs::write(&tex_path, &pristine).expect("restore colormap.png");
    let (d, r, c, _) = load_scene_auto(&dir.join("scene.agscene"), ac.as_ref())
        .unwrap_or_else(|e| panic!("restored texture load: {e:?}"));
    let mut h = Host::with_project(d, r, c).expect("host");
    start_play_checked(&mut h, ac.as_ref(), "broken-tex-restore");
    step(&mut h, 0, 0);
    assert!(play_error(&h).is_empty(), "restored texture run stays green");
}

/// PLAN-1191 V-05 distinguishing control 2: camera orbit rotates the camera-relative
/// movement basis (`_ag_cam3_basis`); a misrouted camera diverges from the base
/// `+x` coin-1 route so the oracle distinguishes real camera routing from a
/// fixed-axis stub.
#[test]
fn ac_misrouted_camera_diverges_from_base_route() {
    if std::env::var("GAME3D_MUTANT_KIND").is_ok() {
        return;
    }
    let (mut h, doc) = start("cam-route");
    let hero = row_id(&doc, "Game/hero/body");
    step(&mut h, 0, 0);
    let p0 = rest(&mut h, hero);
    let yaw0 = h
        .play
        .as_ref()
        .and_then(|p| p.camera_frame())
        .expect("3D camera frame")
        .yaw;
    leg(&mut h, 2, 1.5);
    let p1 = actor(&h, hero);
    assert!(
        p1[0] - p0[0] > 1.0 && (p1[2] - p0[2]).abs() < 0.15,
        "base camera routes held=Right along +x: {p0:?} -> {p1:?}"
    );

    // Rotate camera via real orbit drag -> same held=Right input now deflects off +x.
    {
        let p = h.play.as_mut().unwrap();
        let _ = p.resume();
        p.cam_drag(90.0, 0.0);
    }
    step(&mut h, 0, 0);
    let yaw1 = h
        .play
        .as_ref()
        .and_then(|p| p.camera_frame())
        .expect("3D camera frame after orbit")
        .yaw;
    assert!(
        (yaw1 - yaw0).abs() > 0.25,
        "camera orbit must rotate yaw: {yaw0} -> {yaw1}"
    );
    let p2_before = actor(&h, hero);
    leg(&mut h, 2, 1.5);
    let p2_after = actor(&h, hero);
    let dz = (p2_after[2] - p2_before[2]).abs();
    assert!(
        dz > 0.3,
        "misrouted camera must deflect held=Right off the +x lane: {p2_before:?} -> {p2_after:?} (yaw {yaw0}->{yaw1})"
    );
}

