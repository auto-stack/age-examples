//! Presentation-only GPU host shared by every backend (PLAN-029).
//! Stages the 6 scene rows + target highlight + 3 HUD digits with atlas
//! sprites and writes Auto-computed positions/frames only. Zero gameplay logic.

use std::{
    fs,
    io::Cursor,
    path::{Path, PathBuf},
    time::Instant,
};

use autographics_auto_driver::{
    authoring::{
        assets::Registry,
        document::Layer,
        gfx_host_arms::HostRow,
        host::Host,
        play::{Action, Frame},
        storage::Storage,
    },
    Scalar,
};
use glam::Vec2;
use png::{BitDepth, ColorType, Decoder};
use serde_json::json;

use crate::{lane::FarmingState, sha256_hex};

pub const RENDER_WORLD: &str = "var ok=0.0
fn app_start() {
 ok=ok+ag_char_bind(1)*1.0
 ok=ok+ag_camera_follow_2d(1, 0.0, 0.0, 50.0, 12.0, 12.0, 8.0)
}
fn app_update(dt float) {
}
fn ag_biz_apply(x float, y float, fx int, fy int) int {
 ag_set_local(2, 0, x)
 ag_set_local(2, 1, y)
 ag_sprite_frame(3, fx, fy, 32, 32, 0)
 return 0
}
fn ag_biz_fields(fax int, fay int, fbx int, fby int) int {
 ag_sprite_frame(4, fax, fay, 32, 32, 0)
 ag_sprite_frame(5, fbx, fby, 32, 32, 0)
 return 0
}
fn ag_biz_target(tx float, ty float) int {
 ag_set_local(7, 0, tx)
 ag_set_local(7, 1, ty)
 return 0
}
fn ag_biz_sprite(id int, fx int, fy int) int {
 ag_sprite_frame(id, fx, fy, 32, 32, 0)
 return 0
}
";

pub fn frame_xy(ord: i32) -> (i32, i32) {
    let o = ord.clamp(0, 24);
    ((o % 5) * 32, (o / 5) * 32)
}

fn sprite_rect_for_row(ordinal: usize) -> [i32; 4] {
    match ordinal {
        0 => [128, 0, 32, 32],   // ground_tile
        1 => [0, 0, 32, 32],     // farmer_idle_s
        2 | 3 => [0, 64, 32, 32], // field_empty
        4 | 5 => [128, 32, 32, 32], // wall_tile
        _ => [0, 0, 32, 32],
    }
}

fn stage_gpu(project: &Path, rows: &[HostRow], scratch: &Path) -> Result<(PathBuf, Vec<u8>), String> {
    let atlas_path = project.join("assets").join("atlas.png");
    let atlas = fs::read(&atlas_path).map_err(|e| format!("{}: {e}", atlas_path.display()))?;
    let atlas_sha = sha256_hex(&atlas);
    let decoder = Decoder::new(Cursor::new(&atlas));
    let reader = decoder
        .read_info()
        .map_err(|e| format!("atlas png decode failed: {e}"))?;
    let (aw, ah) = (reader.info().width, reader.info().height);

    let dir = scratch.join(format!("gpu-{}", std::process::id()));
    let _ = fs::remove_dir_all(&dir);
    fs::create_dir_all(dir.join("scripts")).map_err(|e| e.to_string())?;
    fs::create_dir_all(dir.join("assets")).map_err(|e| e.to_string())?;

    let asset_ref = format!("sha256:{atlas_sha}");
    let mut objects = Vec::with_capacity(rows.len() + 5);
    objects.push(json!({
        "id": 1u64,
        "name": "spectator",
        "kind": "quad",
        "translation": [4.0, 4.0, 0.0],
        "scale": [0.8, 1.0, 1.0],
        "yaw": 0.0,
        "pitch": 0.0,
        "rgba": [0.5, 0.5, 0.55, 1.0],
        "visible": false,
        "parent": null,
        "resource": null,
        "sprite": null
    }));
    for row in rows {
        let (rgba, sprite) = match row.ordinal {
            0 => ([0.93, 0.90, 0.81, 1.0], json!(null)),
            4 | 5 => ([0.35, 0.25, 0.18, 1.0], json!(null)),
            _ => (
                [1.0, 1.0, 1.0, 1.0],
                json!({"asset": asset_ref, "frame": sprite_rect_for_row(row.ordinal), "flip": false}),
            ),
        };
        objects.push(json!({
            "id": (row.ordinal as u64) + 2,
            "name": format!("row_{}", row.ordinal),
            "kind": "quad",
            "translation": [row.world[0], row.world[1], 0.0],
            "scale": [row.half[0] * 2.0, row.half[1] * 2.0, 1.0],
            "yaw": 0.0,
            "pitch": 0.0,
            "rgba": rgba,
            "visible": row.visible,
            "parent": null,
            "resource": null,
            "sprite": sprite
        }));
    }
    // id 8: target highlight box (parked offscreen until a field is targeted)
    objects.push(json!({
        "id": 8u64,
        "name": "target_box",
        "kind": "quad",
        "translation": [-100.0, -100.0, 0.0],
        "scale": [1.05, 1.05, 1.0],
        "yaw": 0.0,
        "pitch": 0.0,
        "rgba": [1.0, 1.0, 1.0, 1.0],
        "visible": true,
        "parent": null,
        "resource": null,
        "sprite": {"asset": asset_ref, "frame": [128, 64, 32, 32], "flip": false}
    }));
    // id 9..11: HUD digits (seed, harvested tens, harvested ones)
    for (idx, (name, x)) in [
        ("hud_seed", 0.8f64),
        ("hud_tens", 1.35f64),
        ("hud_ones", 1.8f64),
    ]
    .into_iter()
    .enumerate()
    {
        objects.push(json!({
            "id": 9u64 + idx as u64,
            "name": name,
            "kind": "quad",
            "translation": [x, 7.55, 0.0],
            "scale": [0.42, 0.42, 1.0],
            "yaw": 0.0,
            "pitch": 0.0,
            "rgba": [1.0, 1.0, 1.0, 1.0],
            "visible": true,
            "parent": null,
            "resource": null,
            "sprite": {"asset": asset_ref, "frame": [0, 96, 32, 32], "flip": false}
        }));
    }

    let world_sha = sha256_hex(RENDER_WORLD.as_bytes());
    let scene = json!({
        "behavior": {
            "api": "autographics.sprites2d/1",
            "source": {"format": "auto-source", "sha256": world_sha, "byte_length": RENDER_WORLD.len()},
            "actors": {"two_d": 1, "three_d": null}
        },
        "schema": "autographics.scene/6",
        "document_id": "plan029-farming-gpu",
        "resources": ["circle", "quad", "cylinder", "player", "mob"],
        "objects": objects,
        "groups": [],
        "assets": [{
            "format": "png",
            "sha256": atlas_sha,
            "byte_length": atlas.len(),
            "name": format!("{atlas_sha}.png"),
            "width": aw,
            "height": ah
        }]
    })
    .to_string();
    fs::write(dir.join("scene.agscene"), &scene).map_err(|e| e.to_string())?;
    fs::write(dir.join("scripts").join(format!("{world_sha}.at")), RENDER_WORLD)
        .map_err(|e| e.to_string())?;
    fs::write(dir.join("assets").join(format!("{atlas_sha}.png")), &atlas)
        .map_err(|e| e.to_string())?;
    Ok((dir, atlas))
}

fn pump(host: &mut Host) -> Result<(), String> {
    let deadline = Instant::now() + std::time::Duration::from_secs(31);
    while host.play.as_ref().is_some_and(|p| p.pending()) {
        if Instant::now() > deadline {
            return Err("GPU host did not settle within 31s".into());
        }
        host.frame(None).map_err(|e| format!("host.frame: {e}"))?;
    }
    if let Some(err) = host.play.as_ref().and_then(|p| p.error.clone()) {
        if !err.is_empty() {
            return Err(format!("play fault: {err}"));
        }
    }
    Ok(())
}

pub fn init_gpu_host(
    project: &Path,
    rows: &[HostRow],
    scratch: &Path,
) -> Result<(Host, Vec<u8>), String> {
    let (dir, atlas) = stage_gpu(project, rows, scratch)?;
    let (doc, registry, code, _) =
        Storage::load_project(&dir.join("scene.agscene"), &Registry::new())
            .map_err(|e| format!("Storage::load_project: {e:?}"))?;
    let mut host = Host::with_project(doc, registry, code).map_err(|e| format!("Host: {e}"))?;
    host.start_selected_play()
        .map_err(|e| format!("start_selected_play: {e:?}"))?;
    host.pause_play("");
    pump(&mut host)?;
    Ok((host, atlas))
}

pub fn step_gpu_host(host: &mut Host, st: &FarmingState) -> Result<i32, String> {
    let (fx, fy) = frame_xy(st.facing + st.frame_y);
    let (fax, fay) = frame_xy(8 + st.phase_a);
    let (fbx, fby) = frame_xy(8 + st.phase_b);
    let (tx, ty, _tvis) = match st.target_row {
        2 => (2.0f32, 6.0f32, 1),
        3 => (2.0f32, 7.0f32, 1),
        _ => (-100.0f32, -100.0f32, 0),
    };
    let (sfx, sfy) = frame_xy(15 + st.seed.clamp(0, 9));
    let (tfx, tfy) = frame_xy(15 + st.hud_tens.clamp(0, 9));
    let (ofx, ofy) = frame_xy(15 + st.hud_ones.clamp(0, 9));
    {
        let p = host.play.as_mut().ok_or("play missing")?;
        p.resume().map_err(|e| format!("resume: {e}"))?;
        p.call_script(
            "ag_biz_apply",
            &[
                Scalar::Float(st.player_pos[0]),
                Scalar::Float(st.player_pos[1]),
                Scalar::Int(fx),
                Scalar::Int(fy),
            ],
        )
        .map_err(|e| format!("ag_biz_apply: {e}"))?;
        p.call_script(
            "ag_biz_fields",
            &[
                Scalar::Int(fax),
                Scalar::Int(fay),
                Scalar::Int(fbx),
                Scalar::Int(fby),
            ],
        )
        .map_err(|e| format!("ag_biz_fields: {e}"))?;
        p.call_script(
            "ag_biz_target",
            &[Scalar::Float(tx), Scalar::Float(ty)],
        )
        .map_err(|e| format!("ag_biz_target: {e}"))?;
        for (id, (hx, hy)) in [(9, (sfx, sfy)), (10, (tfx, tfy)), (11, (ofx, ofy))] {
            p.call_script(
                "ag_biz_sprite",
                &[Scalar::Int(id), Scalar::Int(hx), Scalar::Int(hy)],
            )
            .map_err(|e| format!("ag_biz_sprite({id}): {e}"))?;
        }
        p.dispatch(Action {
            space: 0,
            x: 0,
            y: 0,
            toggle: false,
        })
        .map_err(|e| format!("dispatch: {e}"))?;
    }
    host.pause_play("");
    pump(host)?;
    let frame: &Frame = host
        .play
        .as_ref()
        .and_then(|p| p.last.as_ref())
        .ok_or("frame missing")?;
    Ok(frame.tick)
}

pub fn screen_of(host: &Host, world: Vec2) -> Result<Vec2, String> {
    let f = host
        .play
        .as_ref()
        .and_then(|p| p.last.as_ref())
        .ok_or("no frame")?;
    let cam = f.camera.as_ref().ok_or("no camera")?;
    let target = f
        .nodes
        .get(&cam.target_id)
        .ok_or("no camera target")?;
    let centre = cam
        .follow_center_2d(Vec2::new(target.translation[0], target.translation[1]))
        .ok_or("no follow centre")?;
    cam.screen_2d(world, centre)
        .ok_or_else(|| "screen_2d failed".into())
}

pub fn decode_png(bytes: &[u8]) -> Result<(u32, u32, Vec<u8>), String> {
    let decoder = Decoder::new(Cursor::new(bytes));
    let mut reader = decoder.read_info().map_err(|e| format!("png info: {e}"))?;
    let mut buf = vec![0u8; reader.output_buffer_size().ok_or("png buf size")?];
    let info = reader
        .next_frame(&mut buf)
        .map_err(|e| format!("png frame: {e}"))?;
    if info.color_type != ColorType::Rgba || info.bit_depth != BitDepth::Eight {
        return Err(format!(
            "unexpected png format: {:?}/{:?}",
            info.color_type, info.bit_depth
        ));
    }
    buf.truncate(info.buffer_size());
    Ok((info.width, info.height, buf))
}

pub fn tile_colors(atlas_rgba: &[u8], aw: u32, fx: i32, fy: i32) -> Vec<[u8; 3]> {
    let mut colors: Vec<[u8; 3]> = Vec::new();
    for ly in 0..32u32 {
        for lx in 0..32u32 {
            let ax = (fx.max(0) as u32) + lx;
            let ay = (fy.max(0) as u32) + ly;
            let idx = ((ay * aw + ax) * 4) as usize;
            if idx + 4 <= atlas_rgba.len() && atlas_rgba[idx + 3] == 255 {
                let rgb = [atlas_rgba[idx], atlas_rgba[idx + 1], atlas_rgba[idx + 2]];
                if !colors.contains(&rgb) {
                    colors.push(rgb);
                }
            }
        }
    }
    colors
}

pub fn measure_sprite(
    img_w: u32,
    img_h: u32,
    rgba: &[u8],
    colors: &[[u8; 3]],
    proj: Vec2,
) -> (f64, f64, usize, [u8; 3]) {
    let mut sx = 0.0f64;
    let mut sy = 0.0f64;
    let mut count = 0usize;
    let x0 = (proj.x - 28.0).max(0.0) as u32;
    let x1 = (proj.x + 28.0).min(img_w as f32) as u32;
    let y0 = (proj.y - 28.0).max(0.0) as u32;
    let y1 = (proj.y + 28.0).min(img_h as f32) as u32;
    for y in y0..y1 {
        for x in x0..x1 {
            let idx = ((y * img_w + x) * 4) as usize;
            let p = [rgba[idx], rgba[idx + 1], rgba[idx + 2]];
            if colors.iter().any(|c| {
                (i32::from(p[0]) - i32::from(c[0])).abs() <= 4
                    && (i32::from(p[1]) - i32::from(c[1])).abs() <= 4
                    && (i32::from(p[2]) - i32::from(c[2])).abs() <= 4
            }) {
                sx += f64::from(x) + 0.5;
                sy += f64::from(y) + 0.5;
                count += 1;
            }
        }
    }
    // Sample torso pixel corresponding to local (14, 15) in 32x32 tile.
    let sample_x = (proj.x - 2.0).clamp(0.0, (img_w - 1) as f32) as u32;
    let sample_y = (proj.y - 1.0).clamp(0.0, (img_h - 1) as f32) as u32;
    let sidx = ((sample_y * img_w + sample_x) * 4) as usize;
    let sample_rgb = [rgba[sidx], rgba[sidx + 1], rgba[sidx + 2]];
    let (cx, cy) = if count > 0 {
        (sx / count as f64, sy / count as f64)
    } else {
        (0.0, 0.0)
    };
    (cx, cy, count, sample_rgb)
}

pub fn layer_name(row: &HostRow) -> &'static str {
    if matches!(row.layer, Layer::RenderOnly) {
        "render-only"
    } else {
        "collision"
    }
}
