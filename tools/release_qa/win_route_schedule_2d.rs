//! PLAN-028 win-route schedule probe (platformer-2d).
//!
//! QA tooling only — never shipped in a release package. It replays the
//! delivered oracle's win route (`games/platformer-2d/checks/
//! platformer_runtime.rs::win_route`, AG014/AG025 frozen physics) tick by
//! tick through the VM Session and emits the concrete per-tick input stream,
//! so the external real-input driver (verify_game_release.py) can replay the
//! identical route on the packaged product at wall-clock 60 Hz. The two
//! crawler phase waits (`foe_x` thresholds) are resolved here against the
//! frozen physics instead of being guessed open-loop.
//!
//! Env:
//!   GAME2D_ROOT     absolute games/platformer-2d dir (products + src assets)
//!   GAME2D_SCHEDULE output path for the schedule JSON
//! Run (from the QA workspace built by verify_game_release.py):
//!   cargo test --release --locked --offline --test win_route_schedule_2d -- --nocapture
use autographics_auto_driver::{
    authoring::behavior::{Api, SourceSnapshot},
    ResultKind,
    Scalar::{Float, Int},
    Session,
};
use serde_json::{json, Value};
use std::path::{Path, PathBuf};

const DT: f32 = 1.0 / 60.0;

fn root() -> PathBuf {
    PathBuf::from(std::env::var("GAME2D_ROOT").expect("GAME2D_ROOT"))
}

fn read(p: &Path) -> String {
    std::fs::read_to_string(p).unwrap_or_else(|e| panic!("read {}: {e}", p.display()))
}

fn scene() -> Value {
    serde_json::from_str(&read(&root().join("generated/platformer/scene.agscene")))
        .expect("scene json")
}

// ------------------- harness copied from the delivered oracle ------------

struct SceneCfg {
    rows: Vec<(i32, i32, f32, f32, f32, f32)>,
    atlas_w: i32,
    atlas_h: i32,
    frame_idle: [i32; 4],
    cue_count: usize,
    glyph_slot0: Vec<i32>,
    glyph_slot1: Vec<i32>,
}

fn scene_cfg() -> SceneCfg {
    let doc = scene();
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
    SceneCfg {
        rows,
        atlas_w: png["width"].as_i64().unwrap() as i32,
        atlas_h: png["height"].as_i64().unwrap() as i32,
        frame_idle,
        cue_count: doc["cues"].as_array().expect("cues").len(),
        glyph_slot0: vec![48, 49, 50, 51],
        glyph_slot1: "PlayingWonedF".bytes().map(|b| b as i32).collect(),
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
        ("_ag_spr_defh", vec![Int(0), Int(cfg.frame_idle[3]), Int(1)]),
    ] {
        s.call(name, &args, ResultKind::Unit).unwrap();
    }
    s.call(
        "_ag_audio_config",
        &[Int(cfg.cue_count as i32)],
        ResultKind::Unit,
    )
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
            s.call(
                "_ag_hud_config_code",
                &[Int(slot as i32), Int(*code)],
                ResultKind::Unit,
            )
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

fn foe_x(s: &mut Session) -> f32 {
    s.float("_ag_obj_xv", &[Int(3)]).unwrap()
}

// ------------------------- the schedule replay ---------------------------

/// One tick of the route with its input, recorded for the external driver.
struct Route<'a> {
    s: &'a mut Session,
    steps: Vec<(i64, i32, i32)>, // (tick, held, pressed)
}

impl<'a> Route<'a> {
    fn step(&mut self, t: i64, held: i32, pressed: i32) {
        let status = tick(self.s, t as i32, held, pressed);
        assert_eq!(status, 0, "route tick {t} faulted (held {held} pressed {pressed})");
        self.steps.push((t, held, pressed));
    }
    fn fixed(&mut self, t: &mut i64, n: usize, held: i32, pressed: i32, label: &str) {
        for _ in 0..n {
            *t += 1;
            self.step(*t, held, pressed);
        }
        let _ = label;
    }
    /// wait until the predicate holds, bounded like the oracle
    fn wait_until(
        &mut self,
        t: &mut i64,
        n: usize,
        held: i32,
        bound: i64,
        label: &str,
        pred: impl Fn(&mut Session) -> bool,
    ) {
        let mut g = 0;
        while !pred(self.s) {
            *t += 1;
            self.step(*t, held, 0);
            g += 1;
            assert!(g < bound, "{label} bound {bound} exceeded");
        }
        let _ = n;
    }
}

#[test]
fn win_route_schedule_2d() {
    let world_bytes =
        std::fs::read(root().join("generated/platformer/world.at")).expect("world bytes");
    let world_src = String::from_utf8(world_bytes.clone()).expect("world utf8");
    let snap = SourceSnapshot::from_bytes_for(
        Path::new("platformer.at"),
        world_src.as_bytes().to_vec(),
        Api::Components2V1,
    )
    .unwrap_or_else(|e| panic!("admission: {e}"));
    let mut s = Session::new(&snap.source).unwrap_or_else(|e| panic!("session: {e}"));
    s.call("main", &[], ResultKind::Unit).unwrap();
    session_cfg(&mut s, &scene_cfg());

    // The route mirrors checks/platformer_runtime.rs::win_route leg for leg;
    // every divergence would show up as a failed Won assert below.
    let mut t: i64 = 0;
    let mut route = Route { s: &mut s, steps: Vec::new() };
    let coins = |s: &mut Session| int(s, "get_r_coins");
    let grounded = |s: &mut Session| int(s, "get_hero_grounded");
    route.fixed(&mut t, 90, 0, 0, "settle");
    assert_eq!(grounded(route.s), 1, "settled");
    route.fixed(&mut t, 18, 2, 0, "walk1");
    route.fixed(&mut t, 3, 2, 0, "collect1");
    assert_eq!(coins(route.s), 1, "shard 1 collected");
    route.fixed(&mut t, 12, 0, 0, "release drift");
    route.fixed(&mut t, 58, 2, 0, "to pit1");
    t += 1;
    route.step(t, 2, 4); // jump1
    route.fixed(&mut t, 20, 2, 4, "air1");
    route.wait_until(&mut t, 0, 2, 120, "land deck2", |s| grounded(s) == 1);
    route.fixed(&mut t, 8, 1, 0, "back off");
    route.wait_until(&mut t, 0, 0, 1500, "phase wait", |s| foe_x(s) >= 14.0);
    route.fixed(&mut t, 19, 2, 0, "launch walk");
    t += 1;
    route.step(t, 2, 4); // jump2
    route.wait_until(&mut t, 0, 2, 60, "reach fall pose", |s| int(s, "get_hero_pose") == 3);
    route.wait_until(&mut t, 0, 2, 120, "land ledge", |s| grounded(s) == 1);
    route.fixed(&mut t, 21, 2, 0, "ledge walk");
    route.fixed(&mut t, 4, 2, 0, "collect2");
    assert_eq!(coins(route.s), 2, "shard 2 collected");
    route.wait_until(&mut t, 0, 0, 2400, "ledge phase", |s| foe_x(s) <= 12.0);
    route.wait_until(&mut t, 0, 2, 120, "drop walk", |s| grounded(s) == 0);
    route.wait_until(&mut t, 0, 2, 120, "drop land", |s| grounded(s) == 1);
    route.fixed(&mut t, 14, 2, 0, "to pit2");
    t += 1;
    route.step(t, 2, 4); // jump3
    route.fixed(&mut t, 20, 2, 0, "air2");
    route.wait_until(&mut t, 0, 2, 120, "land deck3", |s| grounded(s) == 1);
    route.fixed(&mut t, 38, 2, 0, "to shard3");
    route.fixed(&mut t, 4, 2, 0, "collect3");
    assert_eq!(coins(route.s), 3, "shard 3 collected");
    route.fixed(&mut t, 56, 2, 0, "to gate");
    route.fixed(&mut t, 4, 2, 0, "win tick");
    assert_eq!(int(route.s, "get_r_state"), 1, "Won");
    let won_tick = t;

    // end-state Enter requests the fresh round (oracle: held 8 pressed 8;
    // the request flag is read on the Enter tick itself, before any later
    // tick consumes it)
    t += 1;
    route.step(t, 8, 8); // Enter
    assert_eq!(int(route.s, "_ag_trg_req_v"), 1, "round restart requested");
    t += 1;
    route.step(t, 0, 0); // release (the flag has been observed)

    let doc = json!({
        "game": "platformer-2d",
                "world_bytes": world_bytes.len(),
        "won_tick": won_tick,
        "route_ticks": t,
        "stream": route.steps.iter().map(|(tick, held, pressed)| {
            json!({ "t": tick, "held": held, "pressed": pressed })
        }).collect::<Vec<_>>(),
    });
    let out = std::env::var("GAME2D_SCHEDULE").expect("GAME2D_SCHEDULE");
    std::fs::write(&out, serde_json::to_vec_pretty(&doc).unwrap()).expect("write schedule");
    println!("schedule ticks={} won_tick={won_tick} -> {out}", route.steps.len());
}
