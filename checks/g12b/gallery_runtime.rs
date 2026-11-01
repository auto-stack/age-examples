//! ag-examples PLAN-006 G12b acceptance adapter (checks/g12b): the T-04
//! scaffold over the ACTUAL g12b product files, following the delivered
//! checks/g12a/gallery_runtime.rs consumption pattern.
//!
//! Materialized by tools/verify_g12b.py into a standalone cargo workspace
//! whose only dependencies are the fixed auto-ui/PLAN-023 consumer packages
//! (engine root passed explicitly; the engine source is never modified).
//! Every oracle drives the REAL generated product through the public Host
//! and binds the consumed source bytes by hash through the receipt, so a
//! later source change invalidates the recorded acceptance (strict gallery
//! schema).
//!
//! T-04 scope: the non-GPU smoke controls (each product's scene/8 loads,
//! the embedded world binds the on-disk world bytes by sha256, the bank and
//! font assets load with their pinned identities, and a real Hud2V1 run
//! settles without fault). The GPU/PCM/native/lifecycle oracle bodies are
//! T-05's: the A02/A06 mixer-render comparisons, A03/A08 budgets, H01..H12
//! session/glyph oracles and the alt trajectory diff land in this file as
//! `t05_*` sections; the suite registry in verify_g12b.py refuses to claim
//! them until then.
//!
//! Runs single-threaded on a dedicated 64 MiB stack:
//! cargo test --locked --offline -- --test-threads=1
use autographics_auto_driver::authoring::{
    assets::Registry,
    behavior::{Api, SourceSnapshot},
    host::Host,
    storage::Storage,
};
use serde_json::json;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

const BANK_SHA: &str = "b0b740dc49e51abefff9bb1af830080fe00f817b468614992040d438d6171c3d";
const FONT_SHA: &str = "4444c23631884f411aa7f2fee35061b1756a9927940c62d2a5572acf470b3ffa";
/// (product key, project, product dir) — the strict T-04 product set.
const PRODUCTS: [(&str, &str, &str); 4] = [
    ("audio-main", "audio-node", "generated/main"),
    ("audio-alt", "audio-node", "generated/main-alt"),
    ("hud-main", "hud", "generated"),
    ("hud-alt", "hud", "generated-alt"),
];

fn env_root(name: &str) -> PathBuf {
    PathBuf::from(std::env::var(name).unwrap_or_else(|_| panic!("env {name} required")))
}

fn ex(rel: &str) -> PathBuf {
    env_root("G12B_EXAMPLES_ROOT").join(rel)
}

fn read(rel: &str) -> Vec<u8> {
    std::fs::read(ex(rel)).unwrap_or_else(|e| panic!("read {rel}: {e}"))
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
                .wrapping_add(s1)
                .wrapping_add(w[i - 7]);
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
            let maj = (a & b) ^ ((a & c) ^ (b & c));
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
    ORACLES.lock().unwrap().push(json!({
        "subentry": subentry, "name": name, "passed": passed, "detail": detail,
    }));
}

macro_rules! oracle {
    ($subentry:expr, $name:expr, $cond:expr, $($arg:tt)*) => {{
        let passed: bool = $cond;
        let detail: String = format!($($arg)*);
        record($subentry, $name, passed, detail.clone());
        if !passed {
            return Err(format!("{}/{}: {}", $subentry, $name, detail));
        }
    }};
}

fn settle(h: &mut Host) {
    let end = std::time::Instant::now() + std::time::Duration::from_secs(31);
    while h.play.as_ref().unwrap().pending() {
        assert!(std::time::Instant::now() < end, "host settle deadline");
        h.frame(None).expect("frame");
    }
    assert_ne!(
        h.play.as_ref().unwrap().state,
        autographics_auto_driver::authoring::play::State::Faulted,
        "{:?}",
        h.play.as_ref().unwrap().error
    );
}

// ------------------------------------------------------- T-04 smoke oracles

/// One product end to end without GPU or audio assertions, in the probe-
/// proven staged cold-B form: the committed product dir is copied to
/// G12B_ARTIFACTS/<key>, the world bytes materialize at
/// scripts/<sha>.at next to the scene (the launch-time form), the scene/8
/// project loads from the staged copy with its embedded binding hash-
/// verified by the load path, and a real Hud2V1 run settles without fault.
/// The receipt still binds the ORIGINAL committed file bytes.
fn product_smoke(key: &str, project: &str, dir: &str) -> Result<(), String> {
    let sid = if project == "audio-node" { "g12/audio" } else { "g12/hud" };
    let world_rel = format!("examples/g12-services/{project}/{dir}/world.at");
    let scene_rel = format!("examples/g12-services/{project}/{dir}/scene.agscene");
    let world = read(&world_rel);
    let world_sha = sha_hex(&world);

    let artifacts = env_root("G12B_ARTIFACTS");
    let staged = artifacts.join(key);
    let _ = std::fs::remove_dir_all(&staged);
    std::fs::create_dir_all(staged.join("scripts")).map_err(|e| format!("{key}: stage: {e}"))?;
    std::fs::copy(ex(&scene_rel), staged.join("scene.agscene"))
        .map_err(|e| format!("{key}: stage scene: {e}"))?;
    std::fs::write(staged.join("scripts").join(format!("{world_sha}.at")), &world)
        .map_err(|e| format!("{key}: stage world: {e}"))?;
    // the cold-B assets are the closure asset copies (complete cold input),
    // renamed to the loader's canonical blob names (<sha256>.<ext>); the
    // closure keeps the audio block's display name for the font
    let closure_assets = ex(&format!("examples/g12-services/{project}/{dir}/closure/assets"));
    std::fs::create_dir_all(staged.join("assets")).map_err(|e| format!("{key}: stage assets: {e}"))?;
    for entry in std::fs::read_dir(&closure_assets).map_err(|e| format!("{key}: closure assets: {e}"))? {
        let entry = entry.map_err(|e| format!("{key}: closure assets: {e}"))?;
        let name = entry.file_name();
        let target = if name == "lilita_one_regular.ttf" {
            staged.join("assets").join(format!("{FONT_SHA}.ttf"))
        } else {
            staged.join("assets").join(name)
        };
        std::fs::copy(entry.path(), target).map_err(|e| format!("{key}: stage asset: {e}"))?;
    }

    let (d, r, c, _) = Storage::load_project(&staged.join("scene.agscene"), &Registry::new())
        .map_err(|e| format!("{key}: staged load: {e:?}"))?;
    let code = c.expect("scene/8 embeds its behavior closure");
    oracle!(sid, &format!("{key}_scene_loads"),
        d.schema == "autographics.scene/8"
            && code.identity().sha256 == world_sha
            && d.behavior.as_ref().expect("binding").source.byte_length == world.len(),
        "scene/8 loads from the staged cold form; load-path hash check binds the world bytes {}",
        &world_sha[..16]);

    let snapshot = SourceSnapshot::from_bytes_for(Path::new("world.at"), world.clone(), Api::Hud2V1)
        .map_err(|e| format!("{key}: world admission: {e:?}"))?;
    let mut h = Host::with_project(d, r, Some(code)).map_err(|e| format!("{key}: host: {e:?}"))?;
    h.start_user_snapshot(snapshot)
        .map_err(|e| format!("{key}: start run: {e:?}"))?;
    h.pause_play("");
    settle(&mut h);

    let assets = &h.editor.assets;
    let bank_ok = assets.values().any(|a| {
        a.audio.is_some() && a.identity.sha256 == BANK_SHA && a.bytes.len() == 90060
    });
    let font_ok = assets
        .values()
        .any(|a| a.identity.sha256 == FONT_SHA && a.bytes.len() == 26828);
    oracle!(sid, &format!("{key}_run_settles_and_assets_load"),
        bank_ok && font_ok,
        "Hud2V1 run settles without fault; bank {} (90060 B) and font {} (26828 B) load with pinned identities",
        &BANK_SHA[..12], &FONT_SHA[..12]);

    // T-05 sections land here, keyed by subentry and variant:
    // - audio (g12/audio, main + main-alt): A02/A06 real-action one-shot PCM
    //   through resolve_cues + Mixer vs the independent bank oracle (coin
    //   ratio exactly 0.5 across the alt); A03 held/stay never repeats;
    //   A08 charged-calls worst business branch exactly 32.
    // - hud (g12/hud, main + alt): H01 counts 0..3 with real despawn;
    //   H02 Won/Failed latches + structural pad rule; H04 fresh-Enter
    //   restart; H05 alt trajectory/outcome diff; H10 budget envelope;
    //   H03/H06 glyph pixels + viewport matrix (GPU suite); A04/A05/A07 +
    //   H07/H08/H09/H12 engine-owned mechanics re-runs.
    Ok(())
}

// ------------------------------------------------------------------ main --

#[test]
fn gallery_g12b_windowless_acceptance() {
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
    for (key, project, dir) in PRODUCTS {
        match std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| {
            product_smoke(key, project, dir)?;
            Ok(())
        })) {
            Ok(Ok(())) => {}
            Ok(Err(e)) => failures.push(e),
            Err(p) => failures.push(format!("{key} panicked: {}", panic_message(p))),
        }
    }
    let receipt = json!({
        "schema": "ag-examples.g12b-receipt/1",
        "scope": "t04-smoke",
        "runner_sha256": std::env::var("G12B_RUNNER_SHA").unwrap_or_default(),
        "oracles": ORACLES.lock().unwrap().clone(),
        "t05_suites": ["audio_pcm", "audio_cpu", "hud_cpu", "hud_gpu",
                        "engine_lifecycle", "package_ab"],
    });
    let out = env_root("G12B_RECEIPT");
    std::fs::create_dir_all(out.parent().unwrap()).expect("receipt dir");
    std::fs::write(&out, serde_json::to_vec_pretty(&receipt).unwrap()).expect("write receipt");
    assert!(failures.is_empty(), "failed oracles:\n{}", failures.join("\n"));
}
