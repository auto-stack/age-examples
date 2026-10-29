//! PLAN-002 G09 acceptance adapter. It consumes the actual product projects,
//! PNGs and public sprites2d Auto scripts through Storage/SourceSnapshot/Host
//! and reads the offscreen GPU surfaces. No window or input automation runs.
use autographics_auto_driver::authoring::{
    behavior::{Api, SourceSnapshot},
    host::Host,
    play::{Action, Frame, State},
    storage::{Fault, Storage},
};
use glam::Vec2;
use png::{BitDepth, ColorType, Decoder, Encoder};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    fs,
    io::Cursor,
    path::{Path, PathBuf},
    sync::Mutex,
    time::{Duration, Instant},
};

const SLUG: &str = "g09-sprites-and-frames";
const RUNNER_SHA: &str = "c960febaf741e4a896d48be13ad62c8ebea257523c72160e4b97347726d847c4";
static ORACLES: Mutex<Vec<Value>> = Mutex::new(Vec::new());

fn root() -> PathBuf {
    PathBuf::from(std::env::var("G09_EXAMPLES_ROOT").expect("G09_EXAMPLES_ROOT"))
}
fn item() -> PathBuf { root().join("examples").join(SLUG) }
fn artifacts() -> PathBuf {
    let path = PathBuf::from(std::env::var("G09_ARTIFACTS").expect("G09_ARTIFACTS"));
    fs::create_dir_all(&path).expect("create G09 artifacts");
    path
}
fn record(sid: &str, name: &str, passed: bool, detail: impl Into<String>) {
    ORACLES.lock().unwrap().push(json!({
        "subentry": sid, "name": name, "passed": passed, "detail": detail.into(),
    }));
}
fn oracle(sid: &str, name: &str, passed: bool, detail: impl Into<String>) -> Result<(), String> {
    let detail = detail.into();
    record(sid, name, passed, detail.clone());
    if passed { Ok(()) } else { Err(format!("{sid}/{name}: {detail}")) }
}
fn sha(bytes: &[u8]) -> String { format!("{:x}", Sha256::digest(bytes)) }
fn sha_file(path: &Path) -> Result<String, String> {
    Ok(sha(&fs::read(path).map_err(|e| format!("read {}: {e}", path.display()))?))
}
fn read_example(rel: &str) -> Result<Vec<u8>, String> {
    fs::read(item().join(rel)).map_err(|e| format!("read examples/{SLUG}/{rel}: {e}"))
}
fn read_text(path: &Path) -> Result<String, String> {
    String::from_utf8(fs::read(path).map_err(|e| e.to_string())?).map_err(|e| e.to_string())
}

fn load_host(scene: &Path) -> Result<Host, String> {
    let (doc, assets, code, _storage) = Storage::load_project(scene, &Default::default())?;
    Host::with_project(doc, assets, code)
}
fn pump(host: &mut Host) -> Result<(), String> {
    let deadline = Instant::now() + Duration::from_secs(31);
    while host.play.as_ref().is_some_and(|play| play.pending()) {
        if Instant::now() >= deadline { return Err("G09 Play tick exceeded 31 seconds".into()); }
        host.frame(None)?;
    }
    Ok(())
}
fn start(host: &mut Host, script: &Path, source: Option<String>) -> Result<(), String> {
    let bytes = match source {
        Some(text) => text.into_bytes(),
        None => fs::read(script).map_err(|e| format!("read Auto {}: {e}", script.display()))?,
    };
    let snapshot = SourceSnapshot::from_bytes_for(script, bytes, Api::Sprites2V1)?;
    host.start_user_snapshot(snapshot)?;
    host.pause_play("");
    pump(host)?;
    let play = host.play.as_ref().ok_or("Run missing after start")?;
    if play.state != State::Paused { return Err(format!("Run did not settle Paused: {:?}", play.state)); }
    if let Some(error) = &play.error { return Err(format!("Run start faulted: {error}")); }
    Ok(())
}
fn step_raw(host: &mut Host, held: &[usize]) -> Result<(), String> {
    let play = host.play.as_mut().ok_or("Run missing")?;
    if play.state != State::Paused || play.pending() {
        return Err("deterministic input tick requires an idle Paused state".into());
    }
    play.resume()?;
    for action in 0..4usize { play.char_key(action, held.contains(&action), false); }
    play.dispatch(Action::default())?;
    // Request Pause as soon as the input is queued. Host frames now complete
    // exactly that transaction without charging wall-clock debt as playback.
    host.pause_play("");
    pump(host)?;
    Ok(())
}
fn step(host: &mut Host, held: &[usize]) -> Result<(), String> {
    step_raw(host, held)?;
    let play = host.play.as_ref().ok_or("Run missing after tick")?;
    if let Some(error) = &play.error { return Err(error.clone()); }
    if play.state != State::Paused { return Err(format!("tick did not return to Paused: {:?}", play.state)); }
    Ok(())
}
fn frame(host: &Host) -> Result<&Frame, String> {
    host.play.as_ref().and_then(|p| p.last.as_ref()).ok_or_else(|| "accepted Play frame missing".into())
}
fn actor(host: &Host, id: u64) -> Result<[f32; 3], String> {
    frame(host)?.nodes.get(&id).map(|node| node.translation).ok_or_else(|| format!("node {id} missing"))
}
fn visual(host: &Host, id: u64) -> Result<([u32; 4], bool), String> {
    let sprites = frame(host)?.sprites.as_ref().ok_or("sprite block missing")?;
    let visual = sprites.visual_for(id).ok_or_else(|| format!("sprite target {id} missing"))?;
    Ok((visual.frame, visual.flip))
}
fn frame_and_position(host: &Host) -> Result<([u32; 4], bool, [f32; 3], i32), String> {
    Ok((visual(host, 1)?.0, visual(host, 1)?.1, actor(host, 1)?, frame(host)?.tick))
}
fn sprite_center_and_half(host: &Host, id: u64) -> Result<(Vec2, Vec2), String> {
    let f = frame(host)?;
    let camera = f.camera.as_ref().ok_or("camera frame missing")?;
    let position = f.nodes.get(&id).ok_or("sprite node missing")?.translation;
    let point = Vec2::new(position[0], position[1]);
    let follow = camera.follow_center_2d(point).ok_or("camera follow projection missing")?;
    let center = camera.screen_2d(point, follow).ok_or("camera screen projection missing")?;
    let scale = camera.letterbox_2d().ok_or("camera letterbox missing")?.0;
    let object = f.document.objects.iter().find(|o| o.id == id).ok_or("sprite object missing")?;
    Ok((center, Vec2::new(object.scale[0] * scale.x * 0.5, object.scale[1] * scale.y * 0.5)))
}
fn probe(host: &mut Host, xy: [f32; 2]) -> Result<[u8; 4], String> {
    host.rt.probe_pixel(host.two, xy).ok_or_else(|| format!("GPU pixel probe failed at {xy:?}"))
}
fn hero_side_pixels(host: &mut Host) -> Result<([u8; 4], [u8; 4]), String> {
    let (center, half) = sprite_center_and_half(host, 1)?;
    Ok((probe(host, [center.x - half.x * 0.55, center.y])?,
        probe(host, [center.x + half.x * 0.55, center.y])?))
}
fn sprite_cell_pixel(host: &mut Host, source_x: u32, source_y: u32, flipped: bool) -> Result<[u8; 4], String> {
    let (center, half) = sprite_center_and_half(host, 1)?;
    let shown_x = if flipped { 31 - source_x } else { source_x };
    let xy = [
        center.x + ((shown_x as f32 + 0.5) / 32.0 * 2.0 - 1.0) * half.x,
        center.y + ((source_y as f32 + 0.5) / 32.0 * 2.0 - 1.0) * half.y,
    ];
    probe(host, xy)
}
fn save_capture(host: &mut Host, name: &str) -> Result<(), String> {
    let (_, bytes, width, height) = host.rt.capture(host.two, name).ok_or("GPU capture missing")?;
    fs::write(artifacts().join(name), &bytes).map_err(|e| e.to_string())?;
    println!("capture {name}: {width}x{height}, sha256={}", sha(&bytes));
    Ok(())
}

struct Image { width: u32, height: u32, rgba: Vec<u8> }
fn decode_png(bytes: &[u8]) -> Result<Image, String> {
    let decoder = Decoder::new(Cursor::new(bytes));
    let mut reader = decoder.read_info().map_err(|e| e.to_string())?;
    let mut buffer = vec![0; reader.output_buffer_size()];
    let info = reader.next_frame(&mut buffer).map_err(|e| e.to_string())?;
    if info.color_type != ColorType::Rgba || info.bit_depth != BitDepth::Eight {
        return Err("G09 acceptance decoder expected RGBA8".into());
    }
    buffer.truncate(info.buffer_size());
    Ok(Image { width: info.width, height: info.height, rgba: buffer })
}
fn decode_file(path: &Path) -> Result<Image, String> { decode_png(&fs::read(path).map_err(|e| e.to_string())?) }
fn pixel(image: &Image, x: u32, y: u32) -> [u8; 4] {
    let at = ((y * image.width + x) * 4) as usize;
    image.rgba[at..at + 4].try_into().unwrap()
}
fn encode_png(image: &Image, path: &Path) -> Result<(), String> {
    let mut bytes = Vec::new();
    {
        let mut encoder = Encoder::new(&mut bytes, image.width, image.height);
        encoder.set_color(ColorType::Rgba);
        encoder.set_depth(BitDepth::Eight);
        let mut writer = encoder.write_header().map_err(|e| e.to_string())?;
        writer.write_image_data(&image.rgba).map_err(|e| e.to_string())?;
    }
    fs::write(path, bytes).map_err(|e| e.to_string())
}
fn srgb_decode(v: u8) -> f64 {
    let c = f64::from(v) / 255.0;
    if c <= 0.04045 { c / 12.92 } else { ((c + 0.055) / 1.055).powf(2.4) }
}
fn srgb_encode(v: f64) -> u8 {
    let c = if v <= 0.0031308 { 12.92 * v } else { 1.055 * v.powf(1.0 / 2.4) - 0.055 };
    (c.mul_add(255.0, 0.5).floor() as i32).clamp(0, 255) as u8
}
fn composite(src: [u8; 4], dst: [u8; 4]) -> [u8; 4] {
    let alpha = f64::from(src[3]) / 255.0;
    [
        srgb_encode(srgb_decode(src[0]) * alpha + srgb_decode(dst[0]) * (1.0 - alpha)),
        srgb_encode(srgb_decode(src[1]) * alpha + srgb_decode(dst[1]) * (1.0 - alpha)),
        srgb_encode(srgb_decode(src[2]) * alpha + srgb_decode(dst[2]) * (1.0 - alpha)),
        255,
    ]
}
fn near(actual: [u8; 4], expected: [u8; 4], tolerance: u8) -> bool {
    actual.iter().zip(expected).all(|(a, e)| a.abs_diff(e) <= tolerance)
}

#[derive(Debug)]
struct PixelObservation {
    background: [u8; 4],
    samples: Vec<[u8; 4]>,
}

const IDLE_PIXELS: &[(u32, u32)] = &[(16, 9), (19, 9), (16, 18), (8, 20), (23, 20)];
const RUN_A_PIXELS: &[(u32, u32)] = &[(16, 9), (19, 9), (16, 18), (25, 18), (8, 20)];
const RUN_B_PIXELS: &[(u32, u32)] = &[(16, 9), (19, 9), (16, 18), (4, 19), (23, 20)];
const JUMP_PIXELS: &[(u32, u32)] = &[(16, 9), (19, 9), (16, 18), (3, 8), (28, 8)];
const FALL_PIXELS: &[(u32, u32)] = &[(16, 9), (19, 9), (16, 18), (4, 23), (27, 23)];

fn character_pixel_observation(host: &mut Host, points: &[(u32, u32)]) -> Result<PixelObservation, String> {
    let flip = visual(host, 1)?.1;
    let (center, half) = sprite_center_and_half(host, 1)?;
    let background = probe(host, [10.0, 10.0])?;
    let mut samples = Vec::with_capacity(points.len());
    for &(x, y) in points {
        let shown_x = if flip { 31 - x } else { x };
        let xy = [
            center.x + ((shown_x as f32 + 0.5) / 32.0 * 2.0 - 1.0) * half.x,
            center.y + ((y as f32 + 0.5) / 32.0 * 2.0 - 1.0) * half.y,
        ];
        samples.push(probe(host, xy)?);
    }
    Ok(PixelObservation { background, samples })
}

fn expected_character_pixels(image: &Image, frame_x: u32, points: &[(u32, u32)],
                             background: [u8; 4]) -> Vec<[u8; 4]> {
    points.iter().map(|&(x, y)| composite(pixel(image, frame_x + x, y), background)).collect()
}

fn character_pixels_match(observation: &PixelObservation, image: &Image, frame_x: u32,
                          points: &[(u32, u32)]) -> bool {
    let expected = expected_character_pixels(image, frame_x, points, observation.background);
    observation.samples.len() == expected.len()
        && observation.samples.iter().zip(expected).all(|(actual, expected)| near(*actual, expected, 3))
}

fn character_pixels_detail(observation: &PixelObservation, image: &Image, frame_x: u32,
                           points: &[(u32, u32)]) -> String {
    format!("points={points:?}; actual={:?}; expected={:?}; background={:?}",
        observation.samples, expected_character_pixels(image, frame_x, points, observation.background),
        observation.background)
}

fn copy_tree(from: &Path, to: &Path) -> Result<(), String> {
    fs::create_dir_all(to).map_err(|e| e.to_string())?;
    for entry in fs::read_dir(from).map_err(|e| e.to_string())? {
        let entry = entry.map_err(|e| e.to_string())?;
        let target = to.join(entry.file_name());
        if entry.file_type().map_err(|e| e.to_string())?.is_dir() {
            copy_tree(&entry.path(), &target)?;
        } else {
            fs::copy(entry.path(), target).map_err(|e| e.to_string())?;
        }
    }
    Ok(())
}

fn run_atlas() -> Result<(), String> {
    const SID: &str = "g09/atlas";
    let project = item().join("atlas");
    let scene = project.join("scene.agscene");
    let main = project.join("main.at");
    let alt = project.join("main-alt.at");
    let mut host = load_host(&scene)?;

    start(&mut host, &main, None).map_err(|e| format!("atlas main Start: {e}"))?;
    let initial = visual(&host, 1)?;
    step(&mut host, &[]).map_err(|e| format!("atlas main neutral tick: {e}"))?;
    step(&mut host, &[0]).map_err(|e| format!("atlas main flip tick: {e}"))?;
    let (main_frame, main_flip) = visual(&host, 1)?;
    let (left, right) = hero_side_pixels(&mut host)?;
    let border = {
        let (center, half) = sprite_center_and_half(&host, 1)?;
        probe(&mut host, [center.x - half.x * 0.90, center.y])?
    };
    let png_path = project.join("assets/95a08525ebe48c2423f04ecb8105965109c5a1c6b55fb6d15c154f3338a5bbb1.png");
    let image = decode_file(&png_path)?;
    let alpha_source = pixel(&image, 32 + 21, 21);
    let alpha_expected = composite(alpha_source, [0, 0, 0, 255]);
    let alpha_gpu = sprite_cell_pixel(&mut host, 21, 21, true)?;
    let main_screenshot = save_capture(&mut host, "atlas-main-left.png");
    oracle(SID, "atlas_main_frame_flip_left_right",
        initial == ([0, 0, 32, 32], false) && main_frame == [32, 0, 32, 32] && main_flip
            && left == [28, 176, 204, 255] && right == [246, 104, 32, 255],
        format!("initial={initial:?}; tick={} frame={main_frame:?} flip={main_flip}; left={left:?}; right={right:?}", frame(&host)?.tick))?;
    oracle(SID, "atlas_transparent_underlay_layer_order", border == [0, 0, 0, 255],
        format!("transparent source border reveals the black underlay, sample={border:?}"))?;
    oracle(SID, "atlas_half_alpha_cpu_gpu_composite",
        alpha_source == [255, 255, 255, 128] && near(alpha_gpu, alpha_expected, 3),
        format!("source={alpha_source:?}; independent linear-light composite={alpha_expected:?}; GPU={alpha_gpu:?}"))?;
    main_screenshot?;
    host.stop_play();

    start(&mut host, &alt, None).map_err(|e| format!("atlas alt Start: {e}"))?;
    step(&mut host, &[]).map_err(|e| format!("atlas alt neutral tick: {e}"))?;
    step(&mut host, &[0]).map_err(|e| format!("atlas alt flip tick: {e}"))?;
    let (alt_frame, alt_flip) = visual(&host, 1)?;
    let (alt_left, alt_right) = hero_side_pixels(&mut host)?;
    save_capture(&mut host, "atlas-alt-left.png")?;
    oracle(SID, "atlas_alt_cadence_same_tick",
        alt_frame == [64, 0, 32, 32] && alt_flip
            && alt_left == [132, 56, 214, 255] && alt_right == [224, 52, 126, 255],
        format!("same tick={} alt frame={alt_frame:?} flip={alt_flip}; left={alt_left:?}; right={alt_right:?}", frame(&host)?.tick))?;
    host.stop_play();

    let original = read_text(&main)?;
    let wrong_flip = original.replace(
        "status=status+ag_sprite_frame(1, x, 0, 32, 32, facing)",
        "status=status+ag_sprite_frame(1, x, 0, 32, 32, 0)");
    if wrong_flip == original { return Err("flip negative control insertion point missing".into()); }
    start(&mut host, &main, Some(wrong_flip)).map_err(|e| format!("atlas flip control Start: {e}"))?;
    step(&mut host, &[]).map_err(|e| format!("atlas flip control neutral: {e}"))?;
    step(&mut host, &[0]).map_err(|e| format!("atlas flip control input: {e}"))?;
    let (control_frame, control_flip) = visual(&host, 1)?;
    let (control_left, control_right) = hero_side_pixels(&mut host)?;
    oracle(SID, "atlas_flip_negative_control",
        control_frame == [32, 0, 32, 32] && !control_flip
            && control_left == [246, 104, 32, 255] && control_right == [28, 176, 204, 255],
        format!("fixed flip=0 control must reverse the accepted left/right color oracle: {control_left:?}/{control_right:?}"))?;
    host.stop_play();

    let dynamic = original
        .replace("var status=0", "var status=0\nvar old_token=0\nvar new_token=0\nvar stale_result=0")
        .replace(
            "status=status+ag_sprite_frame(1, x, 0, 32, 32, facing)",
            "if phase==1 {old_token=ag_object_spawn(0, 1, 6.0, 0.0, 0.0); status=status+ag_sprite_slot(old_token, 64, 0, 32, 32, 1)}\n if phase==2 {status=status+ag_object_despawn(old_token); new_token=ag_object_spawn(0, 1, 6.0, 0.0, 0.0)}\n if phase==3 {stale_result=ag_sprite_slot(old_token, 32, 0, 32, 32, 0)}\n status=status+ag_sprite_frame(1, x, 0, 32, 32, facing)");
    if dynamic == original { return Err("dynamic sprite control insertion point missing".into()); }
    start(&mut host, &main, Some(dynamic)).map_err(|e| format!("atlas sprite slot Start: {e}"))?;
    step(&mut host, &[])?;
    let f1 = frame(&host)?;
    let slot1 = f1.instances.as_ref().and_then(|x| x.get(0)).ok_or("spawned sprite slot missing")?;
    let visual1 = f1.sprites.as_ref().and_then(|x| x.slot_visual(0)).ok_or("spawned sprite visual missing")?;
    let first_generation = slot1.generation;
    let first_slot_visual = visual1.visual.clone();
    step(&mut host, &[])?;
    let f2 = frame(&host)?;
    let slot2 = f2.instances.as_ref().and_then(|x| x.get(0)).ok_or("respawned sprite slot missing")?;
    let visual2 = f2.sprites.as_ref().and_then(|x| x.slot_visual(0)).ok_or("respawned sprite visual missing")?;
    let generation2 = slot2.generation;
    let default_visual = visual2.visual.clone();
    oracle(SID, "atlas_destroy_respawn_default_sprite",
        first_generation == 1 && first_slot_visual.frame == [64, 0, 32, 32] && first_slot_visual.flip
            && generation2 == 2 && default_visual.frame == [0, 0, 32, 32] && !default_visual.flip,
        format!("slot generation1 visual={first_slot_visual:?}; generation2={generation2} default={default_visual:?}"))?;
    step_raw(&mut host, &[])?;
    let stale = host.play.as_ref().and_then(|p| p.error.clone()).unwrap_or_default();
    let accepted_tick = frame(&host)?.tick;
    let kept = frame(&host)?.sprites.as_ref().and_then(|s| s.slot_visual(0)).map(|v| v.visual.clone());
    oracle(SID, "atlas_stale_handle_rejected",
        stale.contains("33") && accepted_tick == 2 && kept.as_ref().is_some_and(|v| v == &default_visual),
        format!("old-generation write error={stale:?}; last accepted tick={accepted_tick}; slot={kept:?}"))?;
    host.stop_play();

    // Run/Pause/neutral Step/Stop/Save/reopen/fresh Run are exercised on an
    // isolated copy because Storage::save is a real write operation.
    let saved_project = artifacts().join("atlas-save-reopen");
    let _ = fs::remove_dir_all(&saved_project);
    copy_tree(&project, &saved_project)?;
    let saved_scene = saved_project.join("scene.agscene");
    let saved_script = saved_project.join("main.at");
    let mut lifecycle = load_host(&saved_scene)?;
    start(&mut lifecycle, &saved_script, None)?;
    let before = frame(&lifecycle)?.tick;
    for _ in 0..5 { lifecycle.frame(None)?; }
    let paused_still = frame(&lifecycle)?.tick;
    lifecycle.play.as_mut().ok_or("Run missing before Step")?.single_step()?;
    pump(&mut lifecycle)?;
    let after_step = frame(&lifecycle)?.tick;
    let paused_after_step = lifecycle.play.as_ref().is_some_and(|p| p.state == State::Paused);
    lifecycle.stop_play();
    let scene_default = lifecycle.editor.document.objects.iter().find(|o| o.id == 1)
        .and_then(|o| o.sprite.as_ref()).map(|s| (s.frame, s.flip));
    let saved = lifecycle.storage.save(&mut lifecycle.editor, &saved_scene, Fault::None)?;
    let _ = saved;
    drop(lifecycle);
    let mut reopened = load_host(&saved_scene)?;
    start(&mut reopened, &saved_script, None)?;
    let restart = frame(&reopened)?.tick == 0 && visual(&reopened, 1)? == ([0, 0, 32, 32], false);
    oracle(SID, "atlas_pause_step_stop_fresh_run",
        before == 0 && paused_still == before && after_step == before + 1 && paused_after_step
            && scene_default == Some(([0, 0, 32, 32], false)) && restart,
        format!("paused tick {before}->{paused_still}; neutral Step={after_step}; Stop scene default={scene_default:?}; reopened new Run tick0/default={restart}"))?;
    reopened.stop_play();

    // Re-encode only the translucent highlight as opaque. The same pixel/Auto
    // oracle must detect the intentionally wrong GPU result.
    let control_project = artifacts().join("atlas-alpha-opaque-control");
    let _ = fs::remove_dir_all(&control_project);
    copy_tree(&project, &control_project)?;
    let scene_path = control_project.join("scene.agscene");
    let mut doc: Value = serde_json::from_slice(&fs::read(&scene_path).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    let old_name = doc["assets"][0]["name"].as_str().ok_or("asset filename missing")?.to_string();
    let old_path = control_project.join("assets").join(&old_name);
    let mut control_image = decode_file(&old_path)?;
    for y in 20..24 { for x in 0..control_image.width {
        if (4..28).contains(&(x % 32)) {
            let at = ((y * control_image.width + x) * 4 + 3) as usize;
            if control_image.rgba[at] == 128 { control_image.rgba[at] = 255; }
        }
    }}
    let temp_png = control_project.join("assets").join("opaque-control.png");
    encode_png(&control_image, &temp_png)?;
    let new_bytes = fs::read(&temp_png).map_err(|e| e.to_string())?;
    let new_hash = sha(&new_bytes);
    let new_name = format!("{new_hash}.png");
    let new_path = control_project.join("assets").join(&new_name);
    fs::rename(&temp_png, &new_path).map_err(|e| e.to_string())?;
    fs::remove_file(&old_path).map_err(|e| e.to_string())?;
    doc["assets"][0]["sha256"] = json!(new_hash);
    doc["assets"][0]["name"] = json!(new_name);
    doc["assets"][0]["byte_length"] = json!(new_bytes.len());
    for object in doc["objects"].as_array_mut().ok_or("objects missing")? {
        if object["id"] == 1 { object["sprite"]["asset"] = json!(format!("sha256:{new_hash}")); }
    }
    fs::write(&scene_path, serde_json::to_vec_pretty(&doc).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    let control_alpha = pixel(&decode_file(&new_path)?, 32 + 21, 21)[3];
    let mut alpha_control = load_host(&scene_path)?;
    start(&mut alpha_control, &control_project.join("main.at"), None)?;
    step(&mut alpha_control, &[])?;
    step(&mut alpha_control, &[0])?;
    let opaque_gpu = sprite_cell_pixel(&mut alpha_control, 21, 21, true)?;
    oracle(SID, "atlas_alpha_negative_control", control_alpha == 255 && !near(opaque_gpu, alpha_expected, 3)
        && near(opaque_gpu, [255, 255, 255, 255], 3),
        format!("mutated source alpha={control_alpha}; GPU={opaque_gpu:?}; original CPU expectation={alpha_expected:?}"))?;
    alpha_control.stop_play();
    Ok(())
}

fn run_character() -> Result<(), String> {
    const SID: &str = "g09/character";
    let project = item().join("character");
    let scene = project.join("scene.agscene");
    let main = project.join("main.at");
    let alt = project.join("main-alt.at");
    let character_image = decode_file(&project.join(
        "assets/8fde96f66bf875ec06cfe7058348cd572c469413381e8204b1cd5973058998df.png"))?;
    let mut host = load_host(&scene)?;
    start(&mut host, &main, None)?;
    let initial = visual(&host, 1)?;
    host.play.as_mut().ok_or("Run missing before first Step")?.single_step()?;
    pump(&mut host)?;
    let idle = frame_and_position(&host)?;
    let idle_pixels = character_pixel_observation(&mut host, IDLE_PIXELS)?;
    let stale_idle_for_run_a = character_pixel_observation(&mut host, RUN_A_PIXELS)?;
    save_capture(&mut host, "character-idle.png")?;
    for _ in 0..5 { host.frame(None)?; }
    let paused_tick = frame(&host)?.tick;
    step(&mut host, &[1])?;
    let right1 = frame_and_position(&host)?;
    let run_b_pixels = character_pixel_observation(&mut host, RUN_B_PIXELS)?;
    save_capture(&mut host, "character-run-b.png")?;
    step(&mut host, &[1])?;
    let right2 = frame_and_position(&host)?;
    let run_a_pixels = character_pixel_observation(&mut host, RUN_A_PIXELS)?;
    save_capture(&mut host, "character-run-a.png")?;
    step(&mut host, &[0])?;
    let left = frame_and_position(&host)?;
    let left_points = if left.0[0] == 64 { RUN_B_PIXELS } else { RUN_A_PIXELS };
    let left_pixels = character_pixel_observation(&mut host, left_points)?;
    save_capture(&mut host, "character-left-run.png")?;
    let x_before_idle = left.2[0];
    step(&mut host, &[])?;
    let idling = frame_and_position(&host)?;
    let left_idle_pixels = character_pixel_observation(&mut host, IDLE_PIXELS)?;
    save_capture(&mut host, "character-left-idle.png")?;
    let motion_ok = initial == ([0, 0, 32, 32], false)
        && idle.0 == [0, 0, 32, 32] && (idle.2[1] - 0.0).abs() < 0.01
        && right1.2[0] > idle.2[0] && right1.0 == [64, 0, 32, 32] && !right1.1
        && right2.2[0] > right1.2[0] && right2.0 == [32, 0, 32, 32] && !right2.1
        && left.2[0] < right2.2[0] && left.1 && [32, 64].contains(&left.0[0])
        && (idling.2[0] - x_before_idle).abs() < 0.0001
        && idling.0 == [0, 0, 32, 32] && idling.1;
    oracle(SID, "character_idle_run_left_right", motion_ok,
        format!("idle={idle:?}; right1={right1:?}; right2={right2:?}; left={left:?}; idle-again={idling:?}; paused tick={paused_tick}"))?;

    // Hold right with jump so this visual witness faces right and samples the
    // jump sheet without introducing a separate facing-state ambiguity.
    step(&mut host, &[1, 2])?;
    let jump = frame_and_position(&host)?;
    let jump_pixels = character_pixel_observation(&mut host, JUMP_PIXELS)?;
    save_capture(&mut host, "character-jump.png")?;
    let mut falling = None;
    for _ in 0..80 {
        step(&mut host, &[])?;
        let facts = frame_and_position(&host)?;
        if facts.0 == [128, 0, 32, 32] { falling = Some(facts); break; }
    }
    let fall = falling.ok_or("real Auto never selected the falling pose")?;
    let fall_pixels = character_pixel_observation(&mut host, FALL_PIXELS)?;
    save_capture(&mut host, "character-fall.png")?;
    let mut landed = None;
    for _ in 0..100 {
        step(&mut host, &[])?;
        let facts = frame_and_position(&host)?;
        if facts.0 == [0, 0, 32, 32] && (facts.2[1] - 0.0).abs() < 0.02 { landed = Some(facts); break; }
    }
    let landing = landed.ok_or("real Auto did not return to grounded idle")?;
    let landing_pixels = character_pixel_observation(&mut host, IDLE_PIXELS)?;
    save_capture(&mut host, "character-land.png")?;
    oracle(SID, "character_jump_fall_land",
        jump.0 == [96, 0, 32, 32] && jump.2[1] > idling.2[1]
            && fall.0 == [128, 0, 32, 32] && landing.0 == [0, 0, 32, 32]
            && (landing.2[1] - 0.0).abs() < 0.02,
        format!("jump={jump:?}; fall={fall:?}; landed={landing:?}"))?;

    let pose_pixels_ok = character_pixels_match(&idle_pixels, &character_image, 0, IDLE_PIXELS)
        && character_pixels_match(&run_b_pixels, &character_image, 64, RUN_B_PIXELS)
        && character_pixels_match(&run_a_pixels, &character_image, 32, RUN_A_PIXELS)
        && left.1 && ((left.0[0] == 64
            && character_pixels_match(&left_pixels, &character_image, 64, RUN_B_PIXELS))
            || (left.0[0] == 32
                && character_pixels_match(&left_pixels, &character_image, 32, RUN_A_PIXELS)))
        && idling.1 && character_pixels_match(&left_idle_pixels, &character_image, 0, IDLE_PIXELS)
        && character_pixels_match(&jump_pixels, &character_image, 96, JUMP_PIXELS)
        && character_pixels_match(&fall_pixels, &character_image, 128, FALL_PIXELS)
        && character_pixels_match(&landing_pixels, &character_image, 0, IDLE_PIXELS);
    oracle(SID, "character_pose_gpu_pixels", pose_pixels_ok,
        format!("idle: {}; run-b: {}; run-a: {}; left-run(frame={}): {}; left-idle: {}; jump: {}; fall: {}; landing: {}",
            character_pixels_detail(&idle_pixels, &character_image, 0, IDLE_PIXELS),
            character_pixels_detail(&run_b_pixels, &character_image, 64, RUN_B_PIXELS),
            character_pixels_detail(&run_a_pixels, &character_image, 32, RUN_A_PIXELS),
            left.0[0], character_pixels_detail(&left_pixels, &character_image, left.0[0], left_points),
            character_pixels_detail(&left_idle_pixels, &character_image, 0, IDLE_PIXELS),
            character_pixels_detail(&jump_pixels, &character_image, 96, JUMP_PIXELS),
            character_pixels_detail(&fall_pixels, &character_image, 128, FALL_PIXELS),
            character_pixels_detail(&landing_pixels, &character_image, 0, IDLE_PIXELS)))?;
    let reused_idle_matches_run_a = character_pixels_match(
        &stale_idle_for_run_a, &character_image, 32, RUN_A_PIXELS);
    oracle(SID, "character_reused_capture_negative_control", !reused_idle_matches_run_a,
        format!("previous idle GPU sample reused as run-a must mismatch: {}; matches={reused_idle_matches_run_a}",
            character_pixels_detail(&stale_idle_for_run_a, &character_image, 32, RUN_A_PIXELS)))?;

    let camera = frame(&host)?.camera.as_ref().ok_or("follow camera output missing")?;
    let actor_pos = actor(&host, 1)?;
    let follow = camera.follow_center_2d(Vec2::new(actor_pos[0], actor_pos[1])).ok_or("follow center missing")?;
    let screen = camera.screen_2d(Vec2::new(actor_pos[0], actor_pos[1]), follow).ok_or("camera projection missing")?;
    let camera_ok = camera.target_id == 1 && camera.view == [12.0, 8.0]
        && camera.rect == [0.0, -4.0, 30.0, 12.0]
        && screen.x.is_finite() && screen.y.is_finite()
        && (115.0..=685.0).contains(&screen.x) && (0.0..=380.0).contains(&screen.y);
    // Walk right into the low platform. It must stop before the platform
    // center, while the accepted camera continues targeting the real actor.
    for _ in 0..120 { step(&mut host, &[1])?; }
    let blocked_x = actor(&host, 1)?[0];
    let blocked_ok = blocked_x < 4.0;
    oracle(SID, "character_collision_and_camera", camera_ok && blocked_ok,
        format!("follow screen={screen:?}; rightward movement stopped at x={blocked_x:.5}, platform begins at 3.9"))?;

    host.stop_play();
    let saved_project = artifacts().join("character-save-reopen");
    let _ = fs::remove_dir_all(&saved_project);
    copy_tree(&project, &saved_project)?;
    let saved_scene = saved_project.join("scene.agscene");
    let saved_script = saved_project.join("main.at");
    let mut lifecycle = load_host(&saved_scene)?;
    start(&mut lifecycle, &saved_script, None)?;
    let tick0 = frame(&lifecycle)?.tick;
    let default = visual(&lifecycle, 1)?;
    lifecycle.stop_play();
    let saved = lifecycle.storage.save(&mut lifecycle.editor, &saved_scene, Fault::None)?;
    let _ = saved;
    drop(lifecycle);
    let mut reopened = load_host(&saved_scene)?;
    start(&mut reopened, &saved_script, None)?;
    let fresh = frame(&reopened)?.tick == 0 && visual(&reopened, 1)? == ([0, 0, 32, 32], false);
    oracle(SID, "character_pause_step_stop_fresh_run",
        paused_tick == idle.3 && tick0 == 0 && default == ([0, 0, 32, 32], false) && fresh,
        format!("neutral Step/paused tick={idle:?}/{paused_tick}; saved default={default:?}; reopened tick0/default={fresh}"))?;
    reopened.stop_play();

    // A second run of each cadence receives identical input; only the frame
    // cadence may differ, never the fixed-tick character path.
    let compare_cadence = |script: &Path| -> Result<Vec<([u32; 4], bool, [f32; 3])>, String> {
        let mut h = load_host(&scene)?;
        start(&mut h, script, None)?;
        step(&mut h, &[])?;
        let mut rows = vec![];
        for _ in 0..3 {
            step(&mut h, &[1])?;
            let (f, flip, p, _) = frame_and_position(&h)?;
            rows.push((f, flip, p));
        }
        h.stop_play();
        Ok(rows)
    };
    let main_rows = compare_cadence(&main)?;
    let alt_rows = compare_cadence(&alt)?;
    let same_motion = main_rows.iter().zip(&alt_rows)
        .all(|(a, b)| (a.2[0] - b.2[0]).abs() < 0.00001 && (a.2[1] - b.2[1]).abs() < 0.00001)
        && main_rows[1].0 == [32, 0, 32, 32] && alt_rows[1].0 == [64, 0, 32, 32];
    oracle(SID, "character_main_alt_same_motion", same_motion,
        format!("main={main_rows:?}; alt={alt_rows:?}"))?;

    let source = read_text(&main)?;
    let wrong_air = source.replace("if vy>0.0 {x=96} else {x=128}", "if vy>0.0 {x=32} else {x=128}");
    if wrong_air == source { return Err("wrong-air-run negative control insertion point missing".into()); }
    let mut control = load_host(&scene)?;
    start(&mut control, &main, Some(wrong_air))?;
    step(&mut control, &[])?;
    step(&mut control, &[2])?;
    let wrong_rise = visual(&control, 1)?;
    let wrong_rise_pixels = character_pixel_observation(&mut control, JUMP_PIXELS)?;
    let wrong_rise_matches_jump = character_pixels_match(
        &wrong_rise_pixels, &character_image, 96, JUMP_PIXELS);
    oracle(SID, "character_wrong_air_run_negative_control",
        wrong_rise.0 == [32, 0, 32, 32] && !wrong_rise_matches_jump,
        format!("intentional run-pose-on-jump mutation is rejected by the GPU pixel oracle: frame={wrong_rise:?}; {}; matches-jump={wrong_rise_matches_jump}",
            character_pixels_detail(&wrong_rise_pixels, &character_image, 96, JUMP_PIXELS)))?;
    control.stop_play();

    let pad = " if grounded==1 {vy=0.0}";
    if !source.contains(pad) { return Err("32/33-credit insertion point missing".into()); }
    let source32 = source.replacen(pad,
        " let pad0=ag_action_held(3)\n if grounded==1 {vy=0.0}", 1);
    let source33 = source.replacen(pad,
        " let pad0=ag_action_held(3)\n let pad1=ag_action_held(3)\n if grounded==1 {vy=0.0}", 1);
    let mut budget = load_host(&scene)?;
    start(&mut budget, &main, Some(source32))?;
    step(&mut budget, &[])?;
    let pass32 = budget.play.as_ref().and_then(|p| p.error.clone());
    budget.stop_play();
    start(&mut budget, &main, Some(source33))?;
    step_raw(&mut budget, &[])?;
    let fail33 = budget.play.as_ref().and_then(|p| p.error.clone()).unwrap_or_default();
    let query_budget = fail33.contains("10") || fail33.contains("QueryBudget");
    oracle(SID, "character_budget_32_pass_33_refused",
        pass32.is_none() && query_budget,
        format!("32-credit error={pass32:?}; 33-credit error={fail33:?}"))?;
    budget.stop_play();
    host.stop_play();
    Ok(())
}

fn sources() -> Result<Value, String> {
    let example_path = item().join("example.json");
    let example: Value = serde_json::from_slice(&fs::read(&example_path).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    let mut source_map = serde_json::Map::new();
    for sub in example["subentries"].as_array().ok_or("example subentries missing")? {
        let sid = sub["id"].as_str().ok_or("subentry id missing")?;
        let project = sub["project"].as_str().ok_or("subentry project missing")?;
        let scene = sub["scene"].as_str().ok_or("subentry scene missing")?;
        let script = sub["behavior"]["script"].as_str().ok_or("subentry script missing")?;
        let manifest_rel = format!("{project}/asset-manifest.json");
        let manifest: Value = serde_json::from_slice(&read_example(&manifest_rel)?)
            .map_err(|e| e.to_string())?;
        let mut paths = vec!["example.json".to_string(), scene.to_string(), script.to_string(),
            format!("{project}/main-alt.at"), manifest_rel];
        for asset in example_scene_assets(scene)? {
            paths.push(format!("{project}/assets/{}", asset));
        }
        for key in ["generator", "generator_helper"] {
            let root_rel = manifest["asset"][key].as_str().ok_or("generator source path missing")?;
            let prefix = format!("examples/{SLUG}/");
            paths.push(root_rel.strip_prefix(&prefix).ok_or("generator outside G09 item")?.to_string());
        }
        paths.sort();
        paths.dedup();
        let mut row = serde_json::Map::new();
        for rel in paths {
            row.insert(rel.clone(), json!(sha_file(&item().join(&rel))?));
        }
        source_map.insert(sid.to_string(), Value::Object(row));
    }
    Ok(Value::Object(source_map))
}
fn example_scene_assets(scene_rel: &str) -> Result<Vec<String>, String> {
    let doc: Value = serde_json::from_slice(&read_example(scene_rel)?).map_err(|e| e.to_string())?;
    doc["assets"].as_array().ok_or("scene assets missing")?.iter()
        .filter(|a| a["format"] == "png")
        .map(|a| a["name"].as_str().map(str::to_string).ok_or_else(|| "asset name missing".into()))
        .collect()
}
fn write_receipt() -> Result<(), String> {
    let example: Value = serde_json::from_slice(&fs::read(item().join("example.json")).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    let receipt = json!({
        "schema": "ag-examples.g09-receipt/1",
        "engine_runner_sha256": std::env::var("G09_RUNNER_SHA").unwrap_or_else(|_| RUNNER_SHA.into()),
        "oracles": ORACLES.lock().unwrap().clone(),
        "sources": sources()?,
        "license_sources": example["license_sources"].clone(),
    });
    let path = PathBuf::from(std::env::var("G09_RECEIPT").expect("G09_RECEIPT"));
    if let Some(parent) = path.parent() { fs::create_dir_all(parent).map_err(|e| e.to_string())?; }
    fs::write(path, serde_json::to_vec_pretty(&receipt).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())
}

#[test]
fn g09_real_auto_gpu_acceptance() {
    let atlas = run_atlas();
    if let Err(error) = &atlas { record("g09/atlas", "adapter_fatal", false, error.clone()); }
    let character = run_character();
    if let Err(error) = &character { record("g09/character", "adapter_fatal", false, error.clone()); }
    write_receipt().expect("write G09 receipt");
    assert!(atlas.is_ok() && character.is_ok(), "atlas={atlas:?}; character={character:?}");
    let rows = ORACLES.lock().unwrap();
    let failed: Vec<_> = rows.iter().filter(|row| row["passed"] != true).collect();
    assert!(failed.is_empty(), "failed G09 oracles: {failed:?}");
}
