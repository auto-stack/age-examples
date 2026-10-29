//! ag-examples PLAN-001 G11 acceptance adapter: windowless public-API oracles
//! over the ACTUAL g11/2d + g11/3d project files.
//!
//! Materialized by tools/verify_g11.py into a standalone cargo workspace whose
//! only dependency is the fixed PLAN-002 consumer package (engine root passed
//! explicitly); the engine source is never modified. Every oracle binds the
//! consumed source bytes by hash through the receipt "sources" map, so a later
//! source change invalidates the recorded acceptance (strict gallery schema).
//!
//! The real product Auto drives the main loops unchanged. Controlled variants
//! (same scene, same public API, different app_start / a small counter) isolate
//! one invariant each: same-tick triple, stay, radius geometry, visibility,
//! same-slot generations and same-tick two-party motion.
//! Runs single-threaded: cargo test --locked -- --test-threads=1
use autographics_auto_driver::authoring::{
    behavior::{Api, SourceSnapshot},
    document::{Document, Kind},
    host::Host,
    play::{Action, State},
};
use std::collections::BTreeSet;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const WALK_BUDGET: usize = 8000;

fn env_root(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name} required")))
}

fn ex(rel: &str) -> PathBuf {
    env_root("G11_EXAMPLES_ROOT").join("examples").join(rel)
}

fn read(rel: &str) -> Vec<u8> {
    std::fs::read(ex(rel)).unwrap_or_else(|e| panic!("read {rel}: {e}"))
}

fn text(rel: &str) -> String {
    String::from_utf8(read(rel)).unwrap_or_else(|e| panic!("{rel} utf8: {e}"))
}

fn sha_hex(bytes: &[u8]) -> String {
    use std::fmt::Write;
    let mut out = String::new();
    for b in sha2(bytes) {
        let _ = write!(out, "{b:02x}");
    }
    out
}

/// Minimal SHA-256 (FIPS 180-4) so the adapter needs no external crates.
fn sha2(data: &[u8]) -> [u8; 32] {
    const K: [u32; 64] = [
        0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4,
        0xab1c5ed5, 0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe,
        0x9bdc06a7, 0xc19bf174, 0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f,
        0x4a7484aa, 0x5cb0a9dc, 0x76f988da, 0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7,
        0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967, 0x27b70a85, 0x2e1b2138, 0x4d2c6dfc,
        0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85, 0xa2bfe8a1, 0xa81a664b,
        0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070, 0x19a4c116,
        0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
        0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7,
        0xc67178f2,
    ];
    let mut h: [u32; 8] = [
        0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a, 0x510e527f, 0x9b05688c, 0x1f83d9ab,
        0x5be0cd19,
    ];
    let mut msg = data.to_vec();
    let bitlen = (data.len() as u64) * 8;
    msg.push(0x80);
    while msg.len() % 64 != 56 {
        msg.push(0);
    }
    msg.extend_from_slice(&bitlen.to_be_bytes());
    for block in msg.chunks(64) {
        let mut w = [0u32; 64];
        for (i, chunk) in block.chunks(4).enumerate() {
            w[i] = u32::from_be_bytes([chunk[0], chunk[1], chunk[2], chunk[3]]);
        }
        for i in 16..64 {
            let s0 = w[i - 15].rotate_right(7) ^ w[i - 15].rotate_right(18) ^ (w[i - 15] >> 3);
            let s1 = w[i - 2].rotate_right(17) ^ w[i - 2].rotate_right(19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16]
                .wrapping_add(s0)
                .wrapping_add(w[i - 7])
                .wrapping_add(s1);
        }
        let (mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut hh) =
            (h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7]);
        for i in 0..64 {
            let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
            let ch = (e & f) ^ ((!e) & g);
            let t1 = hh
                .wrapping_add(s1)
                .wrapping_add(ch)
                .wrapping_add(K[i])
                .wrapping_add(w[i]);
            let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
            let maj = (a & b) ^ (a & c) ^ (b & c);
            let t2 = s0.wrapping_add(maj);
            hh = g;
            g = f;
            f = e;
            e = d.wrapping_add(t1);
            d = c;
            c = b;
            b = a;
            a = t1.wrapping_add(t2);
        }
        h[0] = h[0].wrapping_add(a);
        h[1] = h[1].wrapping_add(b);
        h[2] = h[2].wrapping_add(c);
        h[3] = h[3].wrapping_add(d);
        h[4] = h[4].wrapping_add(e);
        h[5] = h[5].wrapping_add(f);
        h[6] = h[6].wrapping_add(g);
        h[7] = h[7].wrapping_add(hh);
    }
    let mut out = [0u8; 32];
    for (i, v) in h.iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&v.to_be_bytes());
    }
    out
}

// ---------------------------------------------------------------- harness --

static ORACLES: Mutex<Vec<serde_json::Value>> = Mutex::new(Vec::new());

fn record(subentry: &str, name: &str, passed: bool, detail: String) {
    ORACLES.lock().unwrap().push(serde_json::json!({
        "subentry": subentry, "name": name, "passed": passed, "detail": detail,
    }));
}

macro_rules! oracle {
    ($sub:expr, $name:expr, $cond:expr, $($arg:tt)*) => {{
        let passed: bool = $cond;
        let detail: String = format!($($arg)*);
        record($sub, $name, passed, detail.clone());
        if !passed {
            return Err(format!("{}/{}: {}", $sub, $name, detail));
        }
    }};
}

fn load_doc(rel: &str) -> Document {
    autographics_auto_driver::authoring::storage::Storage::load(&ex(rel))
        .unwrap_or_else(|e| panic!("load {rel}: {e:?}"))
        .0
}

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    while h.play.as_ref().unwrap().pending() {
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None).expect("frame");
    }
}

fn start_with(scene_rel: &str, name: &str, src: Vec<u8>, api: Api) -> Host {
    let doc = load_doc(scene_rel);
    let snapshot = SourceSnapshot::from_bytes_for(Path::new(name), src, api)
        .unwrap_or_else(|e| panic!("{name} admission: {e:?}"));
    let mut h = Host::with_project(doc, Default::default(), None).expect("host");
    h.start_user_snapshot(snapshot)
        .unwrap_or_else(|e| panic!("{name} start run: {e:?}"));
    h.pause_play("");
    settle(&mut h);
    h
}

fn start_real(scene_rel: &str, src_rel: &str, api: Api) -> Host {
    start_with(scene_rel, src_rel, read(src_rel), api)
}

/// One logical tick with held (no edge) keys. Keys not in the mask are released
/// first so a later tick cannot inherit a previous movement key.
fn step(h: &mut Host, held: u32) {
    let _ = h.play.as_mut().unwrap().resume();
    for action in 0..6usize {
        if held & (1 << action) != 0 {
            h.play.as_mut().unwrap().char_held_restore(action);
        } else {
            h.play.as_mut().unwrap().char_key(action, false, false);
        }
    }
    if h.play.as_mut().unwrap().dispatch(Action::default()).is_err() {
        return;
    }
    h.pause_play("");
    settle(h);
}

/// One restart request: a fresh Enter edge on a Running dispatch, then settle
/// WITHOUT pausing (the adapter consumes the marker only while Running).
fn restart_once(h: &mut Host, action: usize) {
    let _ = h.play.as_mut().unwrap().resume();
    h.play.as_mut().unwrap().char_key(action, true, false);
    h.play
        .as_mut()
        .unwrap()
        .dispatch(Action::default())
        .expect("dispatch");
    settle(h);
}

/// Wait for the swapped run (frames are pumped even when nothing is pending).
fn wait_new_run(h: &mut Host, old: i32, rounds: usize) -> bool {
    for _ in 0..rounds {
        if run_id(h) != old {
            return true;
        }
        let _ = h.play.as_mut().unwrap().resume();
        h.frame(None).expect("frame");
    }
    false
}

fn frame_tick(h: &Host) -> i32 {
    h.play.as_ref().unwrap().tick()
}

fn run_id(h: &Host) -> i32 {
    h.play.as_ref().unwrap().run_id
}

fn actor(h: &Host) -> [f32; 3] {
    let f = h.play.as_ref().unwrap().last.as_ref().expect("frame");
    f.nodes
        .get(&1)
        .map(|d| d.translation)
        .or_else(|| f.nodes.values().next().map(|d| d.translation))
        .expect("actor node")
}

fn play_error(h: &Host) -> String {
    h.play
        .as_ref()
        .unwrap()
        .error
        .clone()
        .unwrap_or_default()
}

fn binding_count(h: &Host) -> usize {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .and_then(|f| f.rounds.as_ref())
        .map(|r| r.bindings.iter().filter(|b| b.is_some()).count())
        .unwrap_or(0)
}

fn live(h: &Host) -> usize {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .and_then(|f| f.instances.as_ref())
        .map(|i| i.live_count())
        .unwrap_or(0)
}

/// (generation, template document id, translation) for a live slot.
fn slot(h: &Host, i: usize) -> Option<(i32, u64, [f32; 3])> {
    let f = h.play.as_ref().unwrap().last.as_ref()?;
    f.instances
        .as_ref()
        .and_then(|inst| inst.get(i))
        .map(|s| (s.generation, s.template_id, s.translation))
}

/// The admitted presentation flag of a live slot (visibility never gates
/// trigger eligibility; the oracle proves that with this read).
fn slot_visible(h: &Host, i: usize) -> Option<bool> {
    let f = h.play.as_ref().unwrap().last.as_ref()?;
    f.instances.as_ref().and_then(|inst| inst.get(i)).map(|s| s.visible)
}

#[derive(Clone, Debug, PartialEq)]
struct Ev {
    tick: i32,
    pair: i32,
    phase: i32,
    source_ref: i32,
    bind_generation: i32,
    geometry: i32,
    run_id: i32,
}

fn events(h: &Host) -> Vec<Ev> {
    let f = match h.play.as_ref().unwrap().last.as_ref() {
        Some(f) => f,
        None => return Vec::new(),
    };
    let rounds = match f.rounds.as_ref() {
        Some(r) => r,
        None => return Vec::new(),
    };
    rounds
        .events
        .iter()
        .map(|e| Ev {
            tick: rounds.tick,
            pair: e.pair,
            phase: e.phase,
            source_ref: e.source_ref,
            bind_generation: e.bind_generation,
            geometry: e.geometry,
            run_id: rounds.run_id,
        })
        .collect()
}

fn restart_requested(h: &Host) -> bool {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .and_then(|f| f.rounds.as_ref())
        .map(|r| r.restart_requested)
        .unwrap_or(false)
}

/// (yaw, pitch, distance, projection)
fn camera_view(h: &Host) -> Option<(f32, f32, f32, i32)> {
    h.play
        .as_ref()
        .unwrap()
        .last
        .as_ref()
        .and_then(|f| f.camera.as_ref())
        .map(|c| (c.yaw, c.pitch, c.distance, c.projection))
}

fn snap_png(h: &mut Host, two: bool, name: &str) -> (u32, u32, usize) {
    let id = if two { h.two } else { h.three };
    let (_, png, w, ht) = h.rt.capture(id, name).unwrap_or_else(|| panic!("capture {name}"));
    let dir = env_root("G11_ARTIFACTS");
    std::fs::create_dir_all(&dir).expect("artifacts dir");
    std::fs::write(dir.join(format!("{name}.png")), &png).expect("write png");
    (w, ht, png.len())
}

/// Replace the whole body of `fn app_start()` in a real source, keeping the
/// real app_update (the product's budget-aware collection loop) intact.
fn with_app_start(src: &str, body: &str) -> String {
    let marker = "fn app_start() {";
    let start = src.find(marker).expect("app_start in the real source");
    let open = start + marker.len();
    let close = src[open..].find("\n}\n").expect("app_start close brace") + open + 1;
    format!("{}{}{}", &src[..open], body, &src[close..])
}

fn substituted(src: &str, pairs: &[(&str, &str)]) -> String {
    let mut out = src.to_string();
    for (from, to) in pairs {
        assert!(out.contains(from), "variant anchor missing: {from}");
        out = out.replace(from, to);
    }
    out
}

// Independent geometry oracles (my own code, not the engine's overlaps()).
// 2D quad/circle half extent = scale/2 (document descriptor rule); 3D built-in
// shape half extent = scale (character box 0.8x1.0x0.8 from scale 0.4/0.5/0.4).
fn closest_distance_2d(center: [f32; 3], half: [f32; 2], source: [f32; 3]) -> f32 {
    let mut d2 = 0.0f32;
    for a in 0..2 {
        let lo = center[a] - half[a];
        let hi = center[a] + half[a];
        let d = if source[a] < lo {
            lo - source[a]
        } else if source[a] > hi {
            source[a] - hi
        } else {
            0.0
        };
        d2 += d * d;
    }
    d2.sqrt()
}

fn closest_distance_3d(center: [f32; 3], half: [f32; 3], source: [f32; 3]) -> f32 {
    let mut d2 = 0.0f32;
    for a in 0..3 {
        let lo = center[a] - half[a];
        let hi = center[a] + half[a];
        let d = if source[a] < lo {
            lo - source[a]
        } else if source[a] > hi {
            source[a] - hi
        } else {
            0.0
        };
        d2 += d * d;
    }
    d2.sqrt()
}

// ------------------------------------------------------------------ 2D ----

fn verify_two() -> Result<(), String> {
    let sub = "g11/2d";
    let scene = "g11-runtime-objects/2d/scene.agscene";
    let main = "g11-runtime-objects/2d/main.at";
    let alt = "g11-runtime-objects/2d/main-alt.at";
    let src_main = text(main);

    let doc = load_doc(scene);
    oracle!(sub, "import_two_templates", doc.objects.len() == 8
        && doc.objects.iter().map(|o| o.kind).collect::<Vec<_>>()
            == vec![Kind::Quad, Kind::Quad, Kind::Circle, Kind::Quad, Kind::Circle,
                    Kind::Circle, Kind::Quad, Kind::Quad],
        "objects={} kinds={:?}", doc.objects.len(),
        doc.objects.iter().map(|o| o.kind).collect::<Vec<_>>());
    let colors: Vec<[f32; 4]> = doc.objects[2..5].iter().map(|o| o.rgba).collect();
    oracle!(sub, "three_distinct_item_templates",
        colors[0] != colors[1] && colors[1] != colors[2] && colors[0] != colors[2]
            && doc.objects[2].scale != doc.objects[4].scale,
        "item colours={colors:?} scales A={:?} C={:?}",
        doc.objects[2].scale, doc.objects[4].scale);

    // ---- the real product run: three collections then the goal ------------
    let mut h = start_real(scene, main, Api::Triggers2V1);
    oracle!(sub, "start_without_fault", play_error(&h).is_empty(),
        "callback fault after app_start: {:?}", play_error(&h));
    oracle!(sub, "tick0_six_pairs_bound", binding_count(&h) == 6,
        "bound pairs={} (3 items + hazard + goal + void zone)", binding_count(&h));
    oracle!(sub, "tick0_six_instances", live(&h) == 6,
        "live={} (3 items + hazard + goal + void zone)", live(&h));
    let tpl: Vec<Option<u64>> = (0..3).map(|i| slot(&h, i).map(|s| s.1)).collect();
    oracle!(sub, "tick0_template_ids", tpl == vec![Some(3), Some(4), Some(5)],
        "slots 0..2 templates={tpl:?} (A=3 B=4 C=5)");
    let gens0: Vec<Option<i32>> = (0..3).map(|i| slot(&h, i).map(|s| s.0)).collect();
    oracle!(sub, "tick0_first_generation", gens0 == vec![Some(1), Some(1), Some(1)],
        "slot generations={gens0:?}");

    let first_run = run_id(&h);
    let mut seen: Vec<Ev> = Vec::new();
    let mut won = false;
    let mut restart_seen = false;
    for _ in 0..WALK_BUDGET {
        seen.extend(events(&h));
        restart_seen |= restart_requested(&h);
        if live(&h) == 3 && seen.iter().any(|e| e.pair == 4 && e.phase == 1) {
            won = true;
            break;
        }
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "walk_collects_three_and_wins", won,
        "live={} enters={} char={:?} bindings={} error={:?}", live(&h),
        seen.iter().filter(|e| e.pair < 3 && e.phase == 1).count(), actor(&h),
        binding_count(&h), play_error(&h));
    oracle!(sub, "three_items_destroyed", live(&h) == 3,
        "live={} after the win (hazard + goal + void zone)", live(&h));
    let enters: Vec<Ev> = seen.iter().filter(|e| e.pair < 3 && e.phase == 1).cloned().collect();
    let pairs: Vec<i32> = enters.iter().map(|e| e.pair).collect();
    let refs: Vec<i32> = enters.iter().map(|e| e.source_ref).collect();
    oracle!(sub, "three_distinct_ids_each_once",
        pairs.len() == 3 && pairs.contains(&0) && pairs.contains(&1) && pairs.contains(&2)
            && refs.iter().copied().collect::<BTreeSet<i32>>().len() == 3,
        "coin enters pairs={pairs:?} distinct handles={refs:?}");
    let ticks: Vec<i32> = enters.iter().map(|e| e.tick).collect();
    oracle!(sub, "collections_are_ordered_ticks",
        ticks.len() == 3 && ticks[0] < ticks[1] && ticks[1] < ticks[2],
        "coin enter ticks={ticks:?} (walk order, one item per moving tick)");
    let post: Vec<&Ev> = seen.iter().filter(|e| e.pair < 3 && e.phase != 1).collect();
    oracle!(sub, "destroyed_items_never_emit_stay_or_exit", post.is_empty(),
        "events after destruction={:?}", post.iter().map(|e| (e.tick, e.pair, e.phase)).collect::<Vec<_>>());
    oracle!(sub, "hazard_never_touched_on_the_walk_line",
        !seen.iter().any(|e| e.pair == 3),
        "hazard events={:?} (radius 0.5 above the line stays silent)",
        seen.iter().filter(|e| e.pair == 3).map(|e| (e.tick, e.phase)).collect::<Vec<_>>());
    oracle!(sub, "win_alone_restarts_nothing", run_id(&h) == first_run && !restart_seen,
        "run={} first={} restart_requested_seen={}", run_id(&h), first_run, restart_seen);
    oracle!(sub, "no_fault_after_the_win",
        play_error(&h).is_empty() && frame_tick(&h) > 0 && !restart_seen,
        "error={:?} tick={} restart_requested={}", play_error(&h), frame_tick(&h), restart_seen);
    let cmds = match h.rt.content(h.two) {
        Some(agp::host::surface_runtime::SurfaceContent::Game2d(g)) => g.commands.len(),
        _ => 0,
    };
    let (w, ht, len) = snap_png(&mut h, true, "g11-2d-won");
    oracle!(sub, "windowless_png_two", w > 0 && ht > 0 && len > 3_000 && cmds > 3,
        "png={w}x{ht} bytes={len} draw_commands={cmds}");

    // Won freezes the product Auto; a fresh Enter opens the next round.
    for _ in 0..2 {
        step(&mut h, 1 << 1);
    }
    let won_x = actor(&h)[0];
    for _ in 0..5 {
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "won_state_freezes_motion", (actor(&h)[0] - won_x).abs() < 1e-6,
        "x={won_x} stays {} while right is held after the win", actor(&h)[0]);
    let won_run = run_id(&h);
    let mut won_restart = false;
    for _ in 0..4 {
        restart_once(&mut h, 3);
        if wait_new_run(&mut h, won_run, 60) {
            won_restart = true;
            break;
        }
    }
    settle(&mut h);
    settle(&mut h);
    let wgen: Vec<Option<i32>> = (0..3).map(|i| slot(&h, i).map(|s| s.0)).collect();
    let wtpl: Vec<Option<u64>> = (0..3).map(|i| slot(&h, i).map(|s| s.1)).collect();
    oracle!(sub, "won_enter_opens_new_round",
        won_restart && frame_tick(&h) == 0 && live(&h) == 6
            && wgen == vec![Some(1), Some(1), Some(1)]
            && wtpl == vec![Some(3), Some(4), Some(5)]
            && (actor(&h)[0] - 2.0).abs() < 1e-3,
        "run {won_run} -> {} tick={} live={} generations={wgen:?} templates={wtpl:?} x={}",
        run_id(&h), frame_tick(&h), live(&h), actor(&h)[0]);
    h.stop_play();

    // ---- goal requires three (the ItemC pair is never bound) --------------
    let skip = substituted(&src_main, &[(" ok=ok+ag_trigger_bind(2, 1, 1, h2, 0, 0.0)\n", "")]);
    let mut h = start_with(scene, "two-skip-c.at", skip.into_bytes(), Api::Triggers2V1);
    let mut goal_enter = false;
    let mut won2 = false;
    let run2 = run_id(&h);
    let mut stays = 0;
    for _ in 0..WALK_BUDGET {
        let ev = events(&h);
        goal_enter |= ev.iter().any(|e| e.pair == 4 && e.phase == 1);
        stays += ev.iter().filter(|e| e.pair == 4 && e.phase == 2).count();
        if run_id(&h) != run2 {
            won2 = true;
            break;
        }
        if stays > 8 {
            break;
        }
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "goal_entered_without_three", goal_enter && stays > 0,
        "pair 4 enter={goal_enter} stays={stays} (the goal was really reached and held)");
    oracle!(sub, "goal_requires_three", !won2 && run_id(&h) == run2,
        "no win/restart with bag=2: run={} first={}", run_id(&h), run2);
    let bag2_run = run_id(&h);
    restart_once(&mut h, 3);
    for _ in 0..20 {
        if run_id(&h) != bag2_run {
            break;
        }
        step(&mut h, 0);
    }
    oracle!(sub, "bag2_goal_enter_does_not_open_a_round", run_id(&h) == bag2_run,
        "Enter with bag=2 must not open a round: run {} stays {}", bag2_run, run_id(&h));
    h.stop_play();

    // ---- parameter twin fails at the hazard -------------------------------
    let mut h = start_real(scene, alt, Api::Triggers2V1);
    let mut seen3: Vec<Ev> = Vec::new();
    let mut hazard_at = None;
    for _ in 0..WALK_BUDGET {
        seen3.extend(events(&h));
        if let Some(e) = seen3.iter().find(|e| e.pair == 3 && e.phase == 1) {
            hazard_at = Some((e.tick, actor(&h)[0]));
            break;
        }
        step(&mut h, 1 << 1);
    }
    let (hz_tick, hz_x) = hazard_at.unwrap_or((-1, -99.0));
    oracle!(sub, "alt_fails_at_hazard", (7.0..9.6).contains(&hz_x),
        "first hazard enter at tick {hz_tick} x={hz_x} (walk line y=0.9)");
    let coin_before = seen3.iter().filter(|e| e.pair < 3 && e.phase == 1).count();
    oracle!(sub, "alt_trajectory_differs", coin_before < 3,
        "alt collected {coin_before} items before the hazard (main collects 3)");
    for _ in 0..2 {
        step(&mut h, 1 << 1);
    }
    let frozen = actor(&h);
    for _ in 0..10 {
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "failed_state_freezes_motion", actor(&h) == frozen,
        "position {:?} stays {:?} while right is held", frozen, actor(&h));

    // ---- fresh Enter restarts into a new run at tick 0 --------------------
    let failed_run = run_id(&h);
    let mut swapped = false;
    for _ in 0..4 {
        restart_once(&mut h, 3);
        if wait_new_run(&mut h, failed_run, 60) {
            swapped = true;
            break;
        }
    }
    settle(&mut h);
    settle(&mut h);
    oracle!(sub, "restart_new_run_tick0", swapped && frame_tick(&h) == 0,
        "run {} -> {} tick={}", failed_run, run_id(&h), frame_tick(&h));
    let gens1: Vec<Option<i32>> = (0..3).map(|i| slot(&h, i).map(|s| s.0)).collect();
    let tpl1: Vec<Option<u64>> = (0..3).map(|i| slot(&h, i).map(|s| s.1)).collect();
    oracle!(sub, "restart_rebirths_items",
        live(&h) == 6 && gens1 == vec![Some(1), Some(1), Some(1)]
            && tpl1 == vec![Some(3), Some(4), Some(5)],
        "live={} generations={gens1:?} templates={tpl1:?}", live(&h));
    let fresh_x = actor(&h)[0];
    oracle!(sub, "restart_restores_initial_state", (fresh_x - 2.0).abs() < 1e-3,
        "x={fresh_x} (scene initial position)");
    oracle!(sub, "restart_admits_empty_tick0",
        events(&h).is_empty() && frame_tick(&h) == 0,
        "tick0 block events={} tick={}", events(&h).len(), frame_tick(&h));
    let mut old_replay = 0usize;
    for _ in 0..6 {
        old_replay += events(&h).iter().filter(|e| e.pair == 3 && e.phase == 1).count();
        step(&mut h, 0);
    }
    oracle!(sub, "old_run_events_not_replayed", old_replay == 0,
        "the old run's failing pair 3 enter appears {} times in the first 6 new ticks", old_replay);
    let settled_run = run_id(&h);
    let _ = h.play.as_mut().unwrap().resume();
    h.play.as_mut().unwrap().char_held_restore(3);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    for _ in 0..20 {
        step(&mut h, 1 << 3);
    }
    oracle!(sub, "held_enter_no_double_restart", run_id(&h) == settled_run,
        "run {} stays {} while Enter is held", settled_run, run_id(&h));
    h.stop_play();

    // ---- out-of-bounds void zone ------------------------------------------
    let mut h = start_real(scene, main, Api::Triggers2V1);
    let mut seen4: Vec<Ev> = Vec::new();
    let mut oob = false;
    for _ in 0..WALK_BUDGET {
        seen4.extend(events(&h));
        if seen4.iter().any(|e| e.pair == 5 && e.phase == 1) {
            oob = true;
            break;
        }
        step(&mut h, 1 << 0);
    }
    oracle!(sub, "void_zone_fails_out_of_bounds", oob && actor(&h)[0] < 0.5,
        "pair 5 enter={oob} x={} (zone beyond the left boundary)", actor(&h)[0]);
    for _ in 0..2 {
        step(&mut h, 1 << 0);
    }
    let frozen = actor(&h);
    for _ in 0..10 {
        step(&mut h, 1 << 0);
    }
    oracle!(sub, "out_of_bounds_freezes_motion", actor(&h) == frozen,
        "position {:?} frozen after the void-zone failure", frozen);
    h.stop_play();

    // ---- pause / Step / Stop (V-03) ---------------------------------------
    let mut h = start_real(scene, main, Api::Triggers2V1);
    let t0 = frame_tick(&h);
    let p0 = actor(&h);
    h.pause_play("");
    let _ = h.play.as_mut().unwrap().dispatch(Action::default());
    settle(&mut h);
    oracle!(sub, "paused_dispatch_no_motion", actor(&h) == p0,
        "paused dispatch: tick {t0} -> {} pos {p0:?} -> {:?} (no motion)", frame_tick(&h), actor(&h));
    let t1 = frame_tick(&h);
    h.play.as_mut().unwrap().single_step().expect("single step");
    settle(&mut h);
    oracle!(sub, "single_step_one_tick", frame_tick(&h) == t1 + 1,
        "tick {t1} -> {} after one neutral step", frame_tick(&h));
    let doc_before = serde_json::to_string(&h.editor.document).expect("document json");
    h.play.as_mut().unwrap().stop();
    let doc_after = serde_json::to_string(&h.editor.document).expect("document json");
    oracle!(sub, "stop_restores_document", doc_before == doc_after,
        "Stop keeps the opened scene unchanged ({} vs {} bytes)", doc_before.len(), doc_after.len());
    h.stop_play();

    // ---- same-tick triple through the REAL product loop -------------------
    let triple = substituted(&src_main, &[
        ("h0=ag_object_spawn(0, 3, 8.0, 1.0, 0.0)", "h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)"),
        ("h1=ag_object_spawn(1, 4, 10.0, 1.0, 0.0)", "h1=ag_object_spawn(1, 4, 2.0, 1.0, 0.0)"),
        ("h2=ag_object_spawn(2, 5, 12.0, 1.0, 0.0)", "h2=ag_object_spawn(2, 5, 2.0, 1.0, 0.0)"),
    ]);
    let mut h = start_with(scene, "two-triple.at", triple.into_bytes(), Api::Triggers2V1);
    let triple_t0 = frame_tick(&h);
    h.play.as_mut().unwrap().single_step().expect("single step");
    settle(&mut h);
    let ev = events(&h);
    let step_enters = ev.iter().filter(|e| e.phase == 1).count();
    oracle!(sub, "single_step_produces_the_geometry_result",
        frame_tick(&h) == triple_t0 + 1 && step_enters >= 3,
        "one neutral step: tick {triple_t0} -> {} emitted {step_enters} enters", frame_tick(&h));
    let triple_block: Option<Vec<Ev>> = Some(ev);
    let ev = triple_block.unwrap_or_default();
    let t_enters: Vec<&Ev> = ev.iter().filter(|e| e.phase == 1).collect();
    let tpairs: Vec<i32> = t_enters.iter().map(|e| e.pair).collect();
    oracle!(sub, "same_tick_three_engine_block",
        t_enters.len() == 3 && tpairs.contains(&0) && tpairs.contains(&1) && tpairs.contains(&2)
            && t_enters.iter().map(|e| e.source_ref).collect::<BTreeSet<i32>>().len() == 3,
        "one tick emitted {} enters pairs={tpairs:?} (three distinct ids)", t_enters.len());
    let before = live(&h);
    step(&mut h, 0);
    oracle!(sub, "same_tick_three_counted_once_each", before == 6 && live(&h) == 3,
        "live {before} -> {} in one callback (three reads, three destroys)", live(&h));
    h.stop_play();

    // ---- stay semantics: a kept-alive item enters once and stays do not score
    // A phase/score-aware variant: item A is never destroyed (so it keeps
    // staying), only its FIRST event may count, and the goal gate is bag>=3.
    // A stay-counting implementation would reach bag>=3 on the way and win.
    let stay = substituted(&src_main, &[
        ("h0=ag_object_spawn(0, 3, 8.0, 1.0, 0.0)", "h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)"),
        ("h3=ag_object_spawn(3, 6, 9.0, hy, 0.0)", "h3=ag_object_spawn(3, 6, 20.0, hy, 0.0)"),
        (" ok=ok+ag_trigger_bind(1, 1, 1, h1, 0, 0.0)\n", ""),
        (" ok=ok+ag_trigger_bind(2, 1, 1, h2, 0, 0.0)\n", ""),
        ("var h5=0", "var h5=0\nvar seen0=0"),
        (" if p==0 {bag=bag+1;ok=ok+ag_object_despawn(h0)}",
         " if p==0 {if seen0==0 {bag=bag+1;seen0=1}}"),
        (" if p==4 {if bag==3 {state=1}}", " if p==4 {if bag>=3 {state=1}}"),
    ]);
    let mut h = start_with(scene, "two-stay.at", stay.into_bytes(), Api::Triggers2V1);
    let mut seen5: Vec<Ev> = Vec::new();
    let mut goal = false;
    for _ in 0..WALK_BUDGET {
        let ev = events(&h);
        goal |= ev.iter().any(|e| e.pair == 4 && e.phase == 1);
        seen5.extend(ev);
        if goal {
            break;
        }
        step(&mut h, 1 << 1);
    }
    let p0: Vec<i32> = seen5.iter().filter(|e| e.pair == 0).map(|e| e.phase).collect();
    oracle!(sub, "stay_not_recounted_one_enter",
        p0.first() == Some(&1) && p0.iter().filter(|p| **p == 1).count() == 1
            && p0.iter().filter(|p| **p == 2).count() >= 5 && live(&h) == 6,
        "pair 0 phases={p0:?} live={} (one enter, many stays, item still alive)", live(&h));
    let stay_run = run_id(&h);
    oracle!(sub, "stay_cannot_be_counted_as_enter",
        goal && run_id(&h) == stay_run && live(&h) == 6,
        "goal reached after {} stays scored only the one enter (bag<3, no round; run={})",
        p0.iter().filter(|p| **p == 2).count(), stay_run);
    h.stop_play();

    // ---- radius geometry: corner outside the circle, tangency, AABB -------
    let geo = "\
var g11t=0
var ok=0
var h4=0
var h5=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char_bind(1)
 ok=ok+ag_char_solid(2)
 ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==1 {
  let ax=ag_world(0,0)
  let ay=ag_world(0,1)
  h4=ag_object_spawn(4, 8, ax+0.9, ay+0.9, 0.0)
  h5=ag_object_spawn(5, 8, ax+0.9, ay+0.5, 0.0)
  ok=ok+ag_trigger_bind(4, 1, 1, h4, 0, 0.0)
  ok=ok+ag_trigger_bind(6, 1, 1, h4, 1, 0.5)
  ok=ok+ag_trigger_bind(7, 1, 1, h5, 1, 0.5)
 }
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "two-geometry.at", geo.as_bytes().to_vec(), Api::Triggers2V1);
    oracle!(sub, "geometry_variant_admits", play_error(&h).is_empty(),
        "variant fault: {:?}", play_error(&h));
    let mut seen6: Vec<Ev> = Vec::new();
    for _ in 0..6 {
        seen6.extend(events(&h));
        step(&mut h, 0);
    }
    let c = actor(&h);
    let half = [0.4f32, 0.5f32];
    let d_corner = closest_distance_2d(c, half, [c[0] + 0.9, c[1] + 0.9, 0.0]);
    let d_tangent = closest_distance_2d(c, half, [c[0] + 0.9, c[1] + 0.5, 0.0]);
    oracle!(sub, "circle_corner_outside_does_not_trigger",
        !seen6.iter().any(|e| e.pair == 6) && d_corner > 0.5,
        "radius pair silent at the AABB corner (closest point {d_corner:.4} > 0.5, AABB would hit)");
    oracle!(sub, "circle_tangent_hits",
        seen6.iter().any(|e| e.pair == 7 && e.phase == 1) && (d_tangent - 0.5).abs() < 0.01,
        "radius pair enters exactly at the 0.5 tangent (d={d_tangent:.4})");
    oracle!(sub, "aabb_and_circle_are_distinguishable",
        seen6.iter().any(|e| e.pair == 4 && e.phase == 1),
        "the same corner instance enters through the AABB pair while the circle stays silent");
    h.stop_play();

    // ---- hidden but alive still triggers ---------------------------------
    let hidden = with_app_start(&src_main, "\n ag_set_local(0,1,0.5)\n ok=ok+ag_char_bind(1)\n \
         ok=ok+ag_char_solid(2)\n ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)\n h3=ag_object_spawn(3, 6, 20.0, 2.4, 0.0)\n h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)\n \
         ok=ok+ag_object_visible(h0, 0)\n ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)\n");
    let mut h = start_with(scene, "two-hidden.at", hidden.into_bytes(), Api::Triggers2V1);
    let mut seen7: Vec<Ev> = Vec::new();
    let mut vis_at_enter: Option<bool> = None;
    for _ in 0..6 {
        let ev = events(&h);
        if vis_at_enter.is_none() && ev.iter().any(|e| e.pair == 0 && e.phase == 1) {
            vis_at_enter = slot_visible(&h, 0);
        }
        seen7.extend(ev);
        if vis_at_enter.is_some() {
            break;
        }
        step(&mut h, 0);
    }
    oracle!(sub, "hidden_instance_still_triggers",
        seen7.iter().any(|e| e.pair == 0 && e.phase == 1)
            && vis_at_enter == Some(false) && live(&h) >= 1,
        "hidden item enter={:?} published visible at the enter tick={vis_at_enter:?} live={}",
        seen7.iter().map(|e| (e.pair, e.phase)).collect::<Vec<_>>(), live(&h));
    h.stop_play();

    // ---- same-slot generations: no auto re-attach, explicit rebind --------
    let oldgen = "\
var g11t=0
var h0=0
var h1=0
var ok=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char_bind(1)
 ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)
 h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==3 {ok=ok+ag_object_despawn(h0)}
 if g11t==4 {h1=ag_object_spawn(0, 4, 2.0, 1.0, 0.0)}
 if g11t==8 {ok=ok+ag_trigger_bind(0, 1, 1, h1, 0, 0.0)}
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "two-oldgen.at", oldgen.as_bytes().to_vec(), Api::Triggers2V1);
    let mut seen8: Vec<Ev> = Vec::new();
    let mut gens: Vec<i32> = Vec::new();
    for _ in 0..12 {
        seen8.extend(events(&h));
        if let Some(s) = slot(&h, 0) {
            gens.push(s.0);
        }
        step(&mut h, 0);
    }
    let enter_ticks: Vec<i32> = seen8
        .iter()
        .filter(|e| e.pair == 0 && e.phase == 1)
        .map(|e| e.tick)
        .collect();
    oracle!(sub, "old_generation_never_auto_reattaches",
        enter_ticks.first() == Some(&1)
            && !seen8.iter().any(|e| e.pair == 0 && e.phase == 1 && e.tick > 1 && e.tick < 8),
        "pair 0 enters at ticks {enter_ticks:?} first={:?} all={:?}",
        enter_ticks.first(),
        seen8.iter().filter(|e| e.pair == 0).map(|e| (e.tick, e.phase)).collect::<Vec<_>>());
    oracle!(sub, "explicit_rebind_enters_new_generation",
        enter_ticks.len() == 2 && *enter_ticks.last().unwrap() >= 8,
        "explicit rebind at tick 8 re-enters the new generation: ticks {enter_ticks:?}");
    oracle!(sub, "same_slot_new_generation_identity", gens.iter().any(|g| *g == 2),
        "slot generations seen={gens:?} (respawn is generation 2)");
    h.stop_play();

    // ---- the old handle cannot operate the new generation -----------------
    let stale = "\
var g11t=0
var h0=0
var h1=0
var ok=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char_bind(1)
 ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)
 h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==3 {ok=ok+ag_object_despawn(h0)}
 if g11t==4 {h1=ag_object_spawn(0, 4, 2.0, 1.0, 0.0)}
 if g11t==5 {ok=ok+ag_object_move(h0, 5.0, 1.0, 0.0)}
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "two-stale.at", stale.as_bytes().to_vec(), Api::Triggers2V1);
    for _ in 0..8 {
        step(&mut h, 0);
    }
    let err = h.play.as_ref().unwrap().error.clone().unwrap_or_default();
    oracle!(sub, "stale_handle_operation_is_rejected", !err.is_empty(),
        "operating the previous generation handle faults: {err:?}");
    h.stop_play();

    // ---- both participants move in one tick: final positions decide -------
    let both = "\
var g11t=0
var ok=0
var h0=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char_bind(1)
 ok=ok+ag_char_solid(2)
 ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)
 h0=ag_object_spawn(0, 3, 3.0, 1.0, 0.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 let hr=ag_action_held(1)
 if hr!=0 {ok=ok+ag_char_move(hr*2.0*dt, 0.0, 0.002)}
 if g11t>1 {ok=ok+ag_object_move(h0, 3.9 - g11t*0.02, 1.0, 0.0)}
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "two-bothmove.at", both.as_bytes().to_vec(), Api::Triggers2V1);
    let mut enter_tick: Option<i32> = None;
    let mut first_overlap: Option<i32> = None;
    for _ in 0..80 {
        let ev = events(&h);
        if let Some(e) = ev.iter().find(|e| e.pair == 0 && e.phase == 1) {
            enter_tick = Some(e.tick);
        }
        if first_overlap.is_none() {
            if let Some((_, _, item)) = slot(&h, 0) {
                if closest_distance_2d(actor(&h), [0.4, 0.5], item) <= 0.3 {
                    first_overlap = Some(frame_tick(&h));
                }
            }
        }
        if enter_tick.is_some() && first_overlap.is_some() {
            break;
        }
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "same_tick_both_moved_enters_on_final_positions",
        enter_tick.is_some() && enter_tick == first_overlap,
        "enter tick={enter_tick:?} equals the first tick whose FINAL positions overlap={first_overlap:?}");
    h.stop_play();

    // ---- control: the item leaves before the evaluate ---------------------
    let away = "\
var g11t=0
var ok=0
var h0=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char_bind(1)
 ok=ok+ag_char_solid(2)
 ok=ok+ag_camera_follow_2d(1, 0.0, -4.0, 30.0, 12.0, 12.0, 8.0)
 h0=ag_object_spawn(0, 3, 2.0, 1.0, 0.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 ok=ok+ag_object_move(h0, 20.0, 1.0, 0.0)
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "two-away.at", away.as_bytes().to_vec(), Api::Triggers2V1);
    let mut seen10: Vec<Ev> = Vec::new();
    for _ in 0..6 {
        seen10.extend(events(&h));
        step(&mut h, 0);
    }
    oracle!(sub, "previous_position_not_used",
        !seen10.iter().any(|e| e.pair == 0 && e.phase == 1),
        "an item that left before the evaluate never enters (no previous-tick geometry)");
    h.stop_play();

    Ok(())
}

// ------------------------------------------------------------------ 3D ----

fn verify_three() -> Result<(), String> {
    let sub = "g11/3d";
    let scene = "g11-runtime-objects/3d/scene.agscene";
    let main = "g11-runtime-objects/3d/main.at";
    let alt = "g11-runtime-objects/3d/main-alt.at";
    let src_main = text(main);

    let doc = load_doc(scene);
    oracle!(sub, "import_three_templates", doc.objects.len() == 8
        && doc.objects.iter().map(|o| o.kind).collect::<Vec<_>>()
            == vec![Kind::Cylinder, Kind::Cylinder, Kind::Mob, Kind::Mob, Kind::Mob,
                    Kind::Cylinder, Kind::Cylinder, Kind::Cylinder],
        "objects={} kinds={:?}", doc.objects.len(),
        doc.objects.iter().map(|o| o.kind).collect::<Vec<_>>());
    let shards: Vec<(Kind, [f32; 3])> = doc.objects[2..5].iter().map(|o| (o.kind, o.scale)).collect();
    oracle!(sub, "three_distinct_shard_templates",
        shards.iter().all(|s| s.0 == Kind::Mob)
            && shards[0].1 != shards[1].1 && shards[1].1 != shards[2].1
            && shards[0].1 != shards[2].1,
        "shard kinds/scales={shards:?} (the 3D material is fixed; size and template id distinguish the ids)");

    let mut h = start_real(scene, main, Api::Triggers3V1);
    oracle!(sub, "start_without_fault", play_error(&h).is_empty(),
        "callback fault after app_start: {:?}", play_error(&h));
    oracle!(sub, "tick0_six_pairs_bound", binding_count(&h) == 6,
        "bound pairs={}", binding_count(&h));
    oracle!(sub, "tick0_six_instances", live(&h) == 6, "live={}", live(&h));
    let cam = camera_view(&h).unwrap_or((-1.0, -1.0, -1.0, -1));
    oracle!(sub, "orbit_camera_from_source",
        cam.0.abs() < 1e-4 && (cam.1 - 45.0).abs() < 1e-4
            && (cam.2 - 8.0).abs() < 1e-4 && cam.3 == 0,
        "yaw={} pitch={} dist={} proj={}", cam.0, cam.1, cam.2, cam.3);
    let mut seen: Vec<Ev> = Vec::new();
    let mut won = false;
    for _ in 0..WALK_BUDGET {
        seen.extend(events(&h));
        if live(&h) == 3 && seen.iter().any(|e| e.pair == 4 && e.phase == 1) {
            won = true;
            break;
        }
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "walk_collects_three_and_wins", won,
        "live={} enters={} char={:?} bindings={} error={:?}", live(&h),
        seen.iter().filter(|e| e.pair < 3 && e.phase == 1).count(), actor(&h),
        binding_count(&h), play_error(&h));
    let enters: Vec<&Ev> = seen.iter().filter(|e| e.pair < 3 && e.phase == 1).collect();
    let pairs: Vec<i32> = enters.iter().map(|e| e.pair).collect();
    let refs: Vec<i32> = enters.iter().map(|e| e.source_ref).collect();
    oracle!(sub, "three_distinct_ids_each_once",
        enters.len() == 3 && pairs.contains(&0) && pairs.contains(&1) && pairs.contains(&2)
            && refs.iter().copied().collect::<BTreeSet<i32>>().len() == 3,
        "shard enters pairs={pairs:?} handles={refs:?}");
    let (w, ht, len) = snap_png(&mut h, false, "g11-3d-won");
    oracle!(sub, "windowless_png_three", w > 0 && ht > 0 && len > 3_000,
        "png={w}x{ht} bytes={len}");
    h.stop_play();

    let mut h = start_real(scene, alt, Api::Triggers3V1);
    let mut seen2: Vec<Ev> = Vec::new();
    let mut hazard_at = None;
    for _ in 0..WALK_BUDGET {
        seen2.extend(events(&h));
        if let Some(e) = seen2.iter().find(|e| e.pair == 3 && e.phase == 1) {
            hazard_at = Some((e.tick, actor(&h)[0]));
            break;
        }
        step(&mut h, 1 << 1);
    }
    let (hz_tick, hz_x) = hazard_at.unwrap_or((-1, -99.0));
    oracle!(sub, "alt_fails_at_hazard", (7.0..9.6).contains(&hz_x),
        "first saw enter at tick {hz_tick} x={hz_x} (sphere radius 0.5 on the line)");
    for _ in 0..2 {
        step(&mut h, 1 << 1);
    }
    let frozen = actor(&h);
    for _ in 0..10 {
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "failed_state_freezes_motion", actor(&h) == frozen,
        "position {:?} stays {:?} while right is held", frozen, actor(&h));
    let failed_run = run_id(&h);
    let mut swapped = false;
    let mut requested = false;
    for _ in 0..4 {
        restart_once(&mut h, 5);
        requested |= restart_requested(&h);
        if wait_new_run(&mut h, failed_run, 60) {
            swapped = true;
            break;
        }
    }
    settle(&mut h);
    settle(&mut h);
    oracle!(sub, "restart_new_run_tick0", swapped && frame_tick(&h) == 0,
        "run {} -> {} tick={} requested_seen={} error={:?}", failed_run, run_id(&h),
        frame_tick(&h), requested, play_error(&h));
    let g3: Vec<Option<i32>> = (0..3).map(|i| slot(&h, i).map(|s| s.0)).collect();
    let t3: Vec<Option<u64>> = (0..3).map(|i| slot(&h, i).map(|s| s.1)).collect();
    oracle!(sub, "restart_rebirths_items",
        live(&h) == 6 && g3 == vec![Some(1), Some(1), Some(1)]
            && t3 == vec![Some(3), Some(4), Some(5)],
        "live={} generations={g3:?} templates={t3:?}", live(&h));
    h.stop_play();

    // ---- camera-relative movement and the off-path void zone --------------
    let mut h = start_real(scene, main, Api::Triggers3V1);
    let (_, _, png0) = snap_png(&mut h, false, "g11-3d-orbit-0");
    h.play.as_mut().unwrap().resume().expect("resume");
    h.play.as_mut().unwrap().cam_drag(90.0, 0.0);
    h.play.as_mut().unwrap().dispatch(Action::default()).expect("dispatch");
    h.pause_play("");
    settle(&mut h);
    let (_, _, png90) = snap_png(&mut h, false, "g11-3d-orbit-90");
    oracle!(sub, "orbit_changes_pixels", png0 != png90,
        "the rendered 3D content changes across the orbit (bytes {} vs {})", png0, png90);
    let cam90 = camera_view(&h).unwrap_or((-1.0, -1.0, -1.0, -1));
    let p0 = actor(&h);
    step(&mut h, 1 << 1);
    let p1 = actor(&h);
    oracle!(sub, "camera_relative_walk_rotates_world_direction",
        (cam90.0 - 90.0).abs() < 1e-3
            && (p1[0] - p0[0]).abs() < 1e-3
            && (p1[2] - p0[2]).abs() > 0.02,
        "yaw={} dx={} dz={} (the same key rotates with the orbit camera)",
        cam90.0, p1[0] - p0[0], p1[2] - p0[2]);
    let mut seen3: Vec<Ev> = Vec::new();
    let mut oob = false;
    for _ in 0..WALK_BUDGET {
        seen3.extend(events(&h));
        if seen3.iter().any(|e| e.pair == 5 && e.phase == 1) {
            oob = true;
            break;
        }
        step(&mut h, 1 << 1);
    }
    oracle!(sub, "camera_relative_walk_reaches_the_void_zone", oob && actor(&h)[2] < -6.0,
        "pair 5 enter={oob} z={} (orbited input walks off the z=-8 boundary)", actor(&h)[2]);
    h.stop_play();

    // ---- sphere geometry: corner outside, tangency, AABB ------------------
    let geo = "\
var g11t=0
var ok=0
var h4=0
var h5=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char3_bind(1)
 ok=ok+ag_char3_solid(2)
 ok=ok+ag_camera_orbit_3d(1, 8.0, 45.0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==1 {
  let ax=ag_world(0,0)
  let ay=ag_world(0,1)
  let az=ag_world(0,2)
  h4=ag_object_spawn(4, 8, ax+0.9, ay+0.9, az)
  h5=ag_object_spawn(5, 8, ax+0.9, ay+0.5, az)
  ok=ok+ag_trigger_bind(4, 1, 1, h4, 0, 0.0)
  ok=ok+ag_trigger_bind(6, 1, 1, h4, 1, 0.5)
  ok=ok+ag_trigger_bind(7, 1, 1, h5, 1, 0.5)
 }
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "three-geometry.at", geo.as_bytes().to_vec(), Api::Triggers3V1);
    let mut seen4: Vec<Ev> = Vec::new();
    for _ in 0..6 {
        seen4.extend(events(&h));
        step(&mut h, 0);
    }
    let c = actor(&h);
    let half = [0.4f32, 0.5f32, 0.4f32];
    let d_corner = closest_distance_3d(c, half, [c[0] + 0.9, c[1] + 0.9, c[2]]);
    let d_tangent = closest_distance_3d(c, half, [c[0] + 0.9, c[1] + 0.5, c[2]]);
    oracle!(sub, "sphere_corner_outside_does_not_trigger",
        !seen4.iter().any(|e| e.pair == 6) && d_corner > 0.5,
        "sphere pair silent at the AABB corner (d={d_corner:.4} > 0.5)");
    oracle!(sub, "sphere_tangent_hits",
        seen4.iter().any(|e| e.pair == 7 && e.phase == 1) && (d_tangent - 0.5).abs() < 0.01,
        "sphere pair enters at the 0.5 tangent (d={d_tangent:.4})");
    oracle!(sub, "aabb_and_sphere_are_distinguishable",
        seen4.iter().any(|e| e.pair == 4 && e.phase == 1),
        "the same corner instance enters through the AABB pair while the sphere stays silent");
    h.stop_play();

    // ---- same-tick triple through the REAL 3D product loop ----------------
    let triple = substituted(&src_main, &[
        ("h0=ag_object_spawn(0, 3, 8.0, 1.0, -3.0)", "h0=ag_object_spawn(0, 3, 3.0, 1.0, -3.0)"),
        ("h1=ag_object_spawn(1, 4, 10.0, 1.0, -3.0)", "h1=ag_object_spawn(1, 4, 3.0, 1.0, -3.0)"),
        ("h2=ag_object_spawn(2, 5, 12.0, 1.0, -3.0)", "h2=ag_object_spawn(2, 5, 3.0, 1.0, -3.0)"),
    ]);
    let mut h = start_with(scene, "three-triple.at", triple.into_bytes(), Api::Triggers3V1);
    let mut block: Option<Vec<Ev>> = None;
    for _ in 0..8 {
        let ev = events(&h);
        if ev.iter().filter(|e| e.phase == 1).count() >= 3 {
            block = Some(ev);
            break;
        }
        step(&mut h, 0);
    }
    let ev = block.unwrap_or_default();
    let t3: Vec<i32> = ev.iter().filter(|e| e.phase == 1).map(|e| e.pair).collect();
    oracle!(sub, "same_tick_three_engine_block",
        t3.len() == 3 && t3.contains(&0) && t3.contains(&1) && t3.contains(&2),
        "one tick emitted {} enters pairs={t3:?}", t3.len());
    let before = live(&h);
    step(&mut h, 0);
    oracle!(sub, "same_tick_three_counted_once_each", before == 6 && live(&h) == 3,
        "live {before} -> {} in one callback (three reads, three destroys)", live(&h));
    h.stop_play();

    Ok(())
}

// --------------------------------------------- G11 3D generations (IR-06) --

/// Engine-level lifecycle parity under triggers3d: a same-slot respawn is a new
/// generation that is never auto-bound, an explicit rebind re-enters it, and
/// the previous generation's handle cannot operate the new instance.
fn verify_three_generations() -> Result<(), String> {
    let sub = "g11/3d";
    let scene = "g11-runtime-objects/3d/scene.agscene";
    let oldgen = "\
var g11t=0
var h0=0
var h1=0
var ok=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char3_bind(1)
 ok=ok+ag_camera_orbit_3d(1, 8.0, 45.0, 0, 0.0)
 h0=ag_object_spawn(0, 3, 3.0, 1.0, -3.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==3 {ok=ok+ag_object_despawn(h0)}
 if g11t==4 {h1=ag_object_spawn(0, 4, 3.0, 1.0, -3.0)}
 if g11t==8 {ok=ok+ag_trigger_bind(0, 1, 1, h1, 0, 0.0)}
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "three-oldgen.at", oldgen.as_bytes().to_vec(), Api::Triggers3V1);
    let mut seen: Vec<Ev> = Vec::new();
    let mut gens: Vec<i32> = Vec::new();
    for _ in 0..12 {
        seen.extend(events(&h));
        if let Some(s) = slot(&h, 0) {
            gens.push(s.0);
        }
        step(&mut h, 0);
    }
    let enter_ticks: Vec<i32> = seen
        .iter()
        .filter(|e| e.pair == 0 && e.phase == 1)
        .map(|e| e.tick)
        .collect();
    oracle!(sub, "old_generation_never_auto_reattaches",
        enter_ticks.first() == Some(&1)
            && !seen.iter().any(|e| e.pair == 0 && e.phase == 1 && e.tick > 1 && e.tick < 8),
        "3D pair 0 enters at ticks {enter_ticks:?} (the tick-4 respawn is not auto-bound)");
    oracle!(sub, "explicit_rebind_enters_new_generation",
        enter_ticks.len() == 2 && *enter_ticks.last().unwrap() >= 8,
        "3D explicit rebind at tick 8 re-enters: ticks {enter_ticks:?}");
    oracle!(sub, "same_slot_new_generation_identity", gens.iter().any(|g| *g == 2),
        "3D slot generations seen={gens:?}");
    h.stop_play();

    let stale = "\
var g11t=0
var h0=0
var h1=0
var ok=0
fn app_start() {
 ag_set_local(0,1,0.5)
 ok=ok+ag_char3_bind(1)
 ok=ok+ag_camera_orbit_3d(1, 8.0, 45.0, 0, 0.0)
 h0=ag_object_spawn(0, 3, 3.0, 1.0, -3.0)
 ok=ok+ag_trigger_bind(0, 1, 1, h0, 0, 0.0)
}
fn app_update(dt float) {
 g11t=g11t+1
 if g11t==3 {ok=ok+ag_object_despawn(h0)}
 if g11t==4 {h1=ag_object_spawn(0, 4, 3.0, 1.0, -3.0)}
 if g11t==5 {ok=ok+ag_object_move(h0, 5.0, 1.0, -3.0)}
 let n=ag_event_next()
 if n==1 {let p=ag_event_pair()}
}
";
    let mut h = start_with(scene, "three-stale.at", stale.as_bytes().to_vec(), Api::Triggers3V1);
    for _ in 0..8 {
        step(&mut h, 0);
    }
    let err = h.play.as_ref().unwrap().error.clone().unwrap_or_default();
    oracle!(sub, "stale_handle_operation_is_rejected", !err.is_empty(),
        "3D previous-generation handle operation faults: {err:?}");
    h.stop_play();
    Ok(())
}
// ------------------------------------------------------------------ main --

fn bound_sources() -> serde_json::Value {
    let mut subs = serde_json::Map::new();
    let mut bind = |subentry: &str, files: &[(&str, &str)]| {
        let mut m = serde_json::Map::new();
        for (store, actual) in files {
            m.insert(store.to_string(), serde_json::Value::String(sha_hex(&read(actual))));
        }
        subs.insert(subentry.to_string(), serde_json::Value::Object(m));
    };
    bind(
        "g11/2d",
        &[
            ("2d/scene.agscene", "g11-runtime-objects/2d/scene.agscene"),
            ("2d/main.at", "g11-runtime-objects/2d/main.at"),
            ("2d/main-alt.at", "g11-runtime-objects/2d/main-alt.at"),
        ],
    );
    bind(
        "g11/3d",
        &[
            ("3d/scene.agscene", "g11-runtime-objects/3d/scene.agscene"),
            ("3d/main.at", "g11-runtime-objects/3d/main.at"),
            ("3d/main-alt.at", "g11-runtime-objects/3d/main-alt.at"),
        ],
    );
    serde_json::Value::Object(subs)
}

#[test]
fn gallery_g11_windowless_acceptance() {
    std::thread::Builder::new()
        .stack_size(64 * 1024 * 1024)
        .spawn(run_all)
        .expect("big-stack thread")
        .join()
        .expect("acceptance body panicked");
}

fn panic_message(p: Box<dyn std::any::Any + Send>) -> String {
    if let Some(s) = p.downcast_ref::<&str>() {
        (*s).to_string()
    } else if let Some(s) = p.downcast_ref::<String>() {
        s.clone()
    } else {
        "non-string panic".to_string()
    }
}

fn run_all() {
    let mut failures: Vec<String> = Vec::new();
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(verify_two)) {
        Ok(Ok(())) => {}
        Ok(Err(e)) => failures.push(e),
        Err(p) => failures.push(format!("verify_two panicked: {}", panic_message(p))),
    }
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(verify_three)) {
        Ok(Ok(())) => {}
        Ok(Err(e)) => failures.push(e),
        Err(p) => failures.push(format!("verify_three panicked: {}", panic_message(p))),
    }
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(verify_three_generations)) {
        Ok(Ok(())) => {}
        Ok(Err(e)) => failures.push(e),
        Err(p) => failures.push(format!("verify_three_generations panicked: {}", panic_message(p))),
    }
    let receipt = serde_json::json!({
        "schema": "ag-examples.g11-receipt/1",
        "runner_sha256": std::env::var("G11_RUNNER_SHA").unwrap_or_default(),
        "oracles": ORACLES.lock().unwrap().clone(),
        "sources": bound_sources(),
    });
    let out = env_root("G11_RECEIPT");
    std::fs::create_dir_all(out.parent().unwrap()).expect("receipt dir");
    std::fs::write(&out, serde_json::to_vec_pretty(&receipt).unwrap()).expect("write receipt");
    assert!(failures.is_empty(), "failed oracles:\n{}", failures.join("\n"));
}
