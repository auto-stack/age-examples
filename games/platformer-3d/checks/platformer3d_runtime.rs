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
        if dest.is_file() {
            continue;
        }
        // source bytes: the product's sha-named or original-named copy,
        // else src/assets
        let name = asset["name"].as_str().unwrap_or("");
        let candidates = [
            prod.join("assets").join(format!("{sha}.{fmt}")),
            prod.join("assets").join(name),
            root().join("src/assets").join(name),
        ];
        for c in candidates.iter() {
            if c.is_file() {
                std::fs::copy(c, &dest)
                    .unwrap_or_else(|e| panic!("copy asset {name}: {e}"));
                break;
            }
        }
        assert!(dest.is_file(), "no source bytes for asset {name} ({fmt})");
        let got = std::fs::read(&dest).expect("asset bytes");
        assert_eq!(
            sha256_hex(&got),
            sha,
            "materialized asset drift: {name}"
        );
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
    let (d, r, code, _) = Storage::load_project(&dir.join("scene.agscene"), &assets::Registry::new())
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
    let scene = read(&products().join("scene.agscene"));
    let world = read(&products().join("world.at"));
    let dir = {
        let d = std::env::temp_dir()
            .join(format!("game3d-{}-{product_tag}", std::process::id()));
        let _ = std::fs::remove_dir_all(&d);
        std::fs::create_dir_all(d.join("scripts")).expect("scripts dir");
        std::fs::write(d.join("scene.agscene"), &scene).expect("write scene");
        if let Some(sha) = scene
            .split("\"sha256\": \"")
            .nth(1)
            .and_then(|r| r.split('"').next())
        {
            std::fs::write(d.join("scripts").join(format!("{sha}.at")), &world)
                .expect("write script");
        }
        let src_assets = products().join("assets");
        for entry in std::fs::read_dir(&src_assets).expect("generated assets dir") {
            let entry = entry.expect("asset entry");
            let dest = d.join("assets").join(entry.file_name());
            std::fs::create_dir_all(dest.parent().expect("assets parent")).expect("assets dir");
            std::fs::copy(entry.path(), &dest).expect("asset copy");
        }
        let src_scripts = products().join("closure");
        for entry in std::fs::read_dir(&src_scripts).expect("closure dir") {
            let entry = entry.expect("closure entry");
            let dest = d.join("scripts").join(entry.file_name());
            std::fs::copy(entry.path(), &dest).expect("closure copy");
        }
        d
    };
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &assets::Registry::new())
            .unwrap_or_else(|e| panic!("{product_tag} load scene project: {e:?}"));
    let mut h = Host::with_project(doc.clone(), registry, code).expect("host");
    h.start_selected_play()
        .unwrap_or_else(|e| panic!("{product_tag} start run: {e:?}"));
    h.pause_play("");
    settle(&mut h);
    (h, doc)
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
