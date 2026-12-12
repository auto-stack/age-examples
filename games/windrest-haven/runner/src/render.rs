//! Thin scene adapter consuming AGE's `agp::render2d::oblique2d` 4-pass renderer.

use std::fs;
use std::path::Path;

use agp::physics2d::project_shadow_scale;
use agp::render2d::lighting2d::Lighting2dPass;
use agp::render2d::oblique2d::{
    Oblique2dRenderer, ObliqueFrame, ObliqueSprite, YSortedSprite, DEFAULT_OBLIQUE_CAPACITY,
};
use agp::render2d::sprite_fx::{SpriteFxCmd, SpriteFxPipeline};
use agp::renderer::GpuDevice;

use crate::world::{World, ACTION_TALK};

pub const VIEW_W_TILES: f32 = 20.0;
pub const VIEW_H_TILES: f32 = 11.25;

pub struct SceneRenderer {
    engine: Oblique2dRenderer,
    fx_pipeline: SpriteFxPipeline,
    lighting_pass: Lighting2dPass,
}

impl SceneRenderer {
    pub fn new(
        gpu: &GpuDevice,
        format: wgpu::TextureFormat,
        project_root: &Path,
        world: &World,
    ) -> Result<Self, String> {
        let mut engine = Oblique2dRenderer::new(gpu, format, DEFAULT_OBLIQUE_CAPACITY)?;
        let assets = project_root.join("assets");
        for (name, info) in &world.manifest.atlases {
            let bytes = fs::read(assets.join(name))
                .map_err(|e| format!("read {name}: {e}"))?;
            engine.register_png(gpu, name, &bytes, Some(&info.sha256))?;
        }
        let fx_pipeline =
            SpriteFxPipeline::new(gpu, format).map_err(|e| format!("SpriteFxPipeline: {e}"))?;
        let lighting_pass = Lighting2dPass::new(gpu, format, 1280, 720)
            .map_err(|e| format!("Lighting2dPass: {e}"))?;
        Ok(Self {
            engine,
            fx_pipeline,
            lighting_pass,
        })
    }

    fn make_cropped_sprite(
        world: &World,
        sprite_key: &str,
        left_x: f32,
        center_y: f32,
        full_size: [f32; 2],
        width_frac: f32,
        color: [f32; 4],
    ) -> Option<ObliqueSprite> {
        let entry = world.manifest.sprites.get(sprite_key)?;
        let frac = width_frac.clamp(0.05, 1.0);
        let crop_px = ((entry.rect[2] as f32) * frac).round().max(1.0) as u32;
        let crop_w = full_size[0] * (crop_px as f32 / entry.rect[2].max(1) as f32);
        Some(ObliqueSprite {
            atlas: entry.atlas.clone(),
            rect: [entry.rect[0], entry.rect[1], crop_px, entry.rect[3]],
            center: [left_x + crop_w * 0.5, center_y],
            size: [crop_w, full_size[1]],
            flip: false,
            color,
        })
    }

    fn make_sprite(
        world: &World,
        sprite_key: &str,
        center: [f32; 2],
        size: [f32; 2],
        flip: bool,
        color: [f32; 4],
    ) -> Option<ObliqueSprite> {
        let entry = world.manifest.sprites.get(sprite_key)?;
        Some(ObliqueSprite {
            atlas: entry.atlas.clone(),
            rect: entry.rect,
            center,
            size,
            flip,
            color,
        })
    }

    fn make_fx_sprite(
        &self,
        world: &World,
        sprite_key: &str,
        center: [f32; 2],
        size: [f32; 2],
        color: [f32; 4],
    ) -> Option<SpriteFxCmd> {
        let entry = world.manifest.sprites.get(sprite_key)?;
        let &dims = self.engine.atlas_sizes().get(&entry.atlas)?;
        SpriteFxCmd::from_atlas_rect(&entry.atlas, dims, entry.rect, center, size, false, color).ok()
    }

    pub fn render_to_view(
        &self,
        gpu: &GpuDevice,
        view: &wgpu::TextureView,
        world: &World,
    ) -> Result<(), String> {
        let left = world.cam_x;
        let top = world.cam_y;
        let right = left + VIEW_W_TILES;
        let bottom = top + VIEW_H_TILES;

        let day_tint = [1.0, 0.99, 0.97, 1.0];

        let mut ground = Vec::with_capacity(320);
        let x0 = (left.floor() as isize - 1).max(0) as usize;
        let x1 = (right.ceil() as usize + 1).min(world.map.width);
        let y0 = (top.floor() as isize - 1).max(0) as usize;
        let y1 = (bottom.ceil() as usize + 1).min(world.map.height);
        let water_phase = world.water_phase();

        for ty in y0..y1 {
            for tx in x0..x1 {
                let mut key = world.map.ground[ty][tx].as_str();
                let anim_key;
                if key.starts_with("water_") {
                    anim_key = format!("water_{}", (tx + ty + water_phase) % 3);
                    key = anim_key.as_str();
                }
                if let Some(s) = Self::make_sprite(
                    world,
                    key,
                    [tx as f32 + 0.5, ty as f32 + 0.5],
                    [1.01, 1.01],
                    false,
                    day_tint,
                ) {
                    ground.push(s);
                }
            }
        }
        for ent in &world.map.entities {
            if ent.is_bridge {
                let cy = ent.foot_y - ent.h * 0.5;
                if let Some(s) =
                    Self::make_sprite(world, &ent.sprite, [ent.x, cy], [ent.w, ent.h], false, day_tint)
                {
                    ground.push(s);
                }
            }
        }

        let mut overlays = Vec::with_capacity(64);
        for ent in &world.map.entities {
            if let Some([sw, sh]) = ent.shadow {
                if let Some(s) = Self::make_sprite(
                    world,
                    "shadow_oval",
                    [ent.x, ent.foot_y - sh * 0.2],
                    [sw, sh],
                    false,
                    [1.0, 1.0, 1.0, if world.is_dusk { 0.55 } else { 0.72 }],
                ) {
                    overlays.push(s);
                }
            }
        }
        let (sh_scale, sh_alpha) = project_shadow_scale(world.player_elev.z, 0.0);
        if let Some(s) = Self::make_sprite(
            world,
            "shadow_oval",
            [world.player_x, world.player_foot_y - 0.04],
            [0.95 * sh_scale, 0.42 * sh_scale],
            false,
            [1.0, 1.0, 1.0, 0.75 * sh_alpha],
        ) {
            overlays.push(s);
        }
        for drop in &world.loot_drops {
            let (ds, da) = project_shadow_scale(drop.elev.z, 0.0);
            if let Some(s) = Self::make_sprite(
                world,
                "shadow_oval",
                [drop.x, drop.y],
                [0.48 * ds, 0.22 * ds],
                false,
                [1.0, 1.0, 1.0, 0.65 * da],
            ) {
                overlays.push(s);
            }
        }
        if let Some(idx) = world.target_plot_index() {
            let p = &world.map.plots[idx];
            if let Some(s) = Self::make_sprite(
                world,
                "target_reticle",
                [p.tx as f32 + 0.5, p.ty as f32 + 0.5],
                [1.04, 1.04],
                false,
                [1.0, 1.0, 1.0, 0.95],
            ) {
                overlays.push(s);
            }
        }

        let mut y_sorted = Vec::with_capacity(96);
        for ent in &world.map.entities {
            if ent.is_bridge {
                continue;
            }
            let cy = ent.foot_y - ent.h * 0.5;
            let sprite_key = if ent.sprite == "elder_s_0" {
                world.elder_sprite()
            } else {
                ent.sprite.as_str()
            };
            if let Some(sprite) =
                Self::make_sprite(world, sprite_key, [ent.x, cy], [ent.w, ent.h], false, day_tint)
            {
                y_sorted.push(YSortedSprite {
                    foot_y: ent.foot_y,
                    sprite,
                });
            }
        }
        for plot in &world.map.plots {
            let sprite_name = match plot.stage {
                1 => Some("crop_sprout"),
                2 => Some("crop_leaf"),
                3 => Some("crop_ripe"),
                _ => None,
            };
            if let Some(sname) = sprite_name {
                if let Some(entry) = world.manifest.sprites.get(sname) {
                    let [w, h] = entry.world_size;
                    let foot_y = plot.ty as f32 + 0.92;
                    let cy = foot_y - h * 0.5;
                    if let Some(sprite) = Self::make_sprite(
                        world,
                        sname,
                        [plot.tx as f32 + 0.5, cy],
                        [w, h],
                        false,
                        day_tint,
                    ) {
                        y_sorted.push(YSortedSprite { foot_y, sprite });
                    }
                }
            }
        }
        let (p_sprite, p_flip) = world.player_sprite_and_flip();
        let [pw, ph] = world
            .manifest
            .sprites
            .get(p_sprite)
            .map(|e| e.world_size)
            .unwrap_or([1.625, 1.875]);
        if let Some(sprite) = Self::make_sprite(
            world,
            p_sprite,
            [
                world.player_x,
                world.player_foot_y - ph * 0.5 - world.player_elev.z * 0.72,
            ],
            [pw, ph],
            p_flip,
            day_tint,
        ) {
            y_sorted.push(YSortedSprite {
                foot_y: world.player_foot_y,
                sprite,
            });
        }
        for drop in &world.loot_drops {
            if let Some(sprite) = Self::make_sprite(
                world,
                drop.sprite,
                [drop.x, drop.y - 0.25 - drop.elev.z * 0.72],
                [0.64, 0.64],
                false,
                day_tint,
            ) {
                y_sorted.push(YSortedSprite {
                    foot_y: drop.y,
                    sprite,
                });
            }
        }

        let mut atmosphere = Vec::with_capacity(64);
        let glow_alpha = if world.is_dusk { 0.92 } else { 0.25 };
        for ent in &world.map.entities {
            if let Some([lx, ly]) = ent.lantern {
                if let Some(s) = Self::make_sprite(
                    world,
                    "lantern_glow",
                    [lx, ly],
                    [2.5, 2.5],
                    false,
                    [1.0, 0.85, 0.55, glow_alpha],
                ) {
                    atmosphere.push(s);
                }
            }
        }
        for [gx, gy] in [[8.45, 7.1], [9.9, 7.1], [29.8, 7.6], [32.9, 7.2]] {
            if let Some(s) = Self::make_sprite(
                world,
                "lantern_glow",
                [gx, gy],
                [2.2, 2.2],
                false,
                [1.0, 0.82, 0.52, glow_alpha],
            ) {
                atmosphere.push(s);
            }
        }
        for p in &world.petals {
            if let Some(s) = Self::make_sprite(
                world,
                "petal",
                [p.x, p.y],
                [0.24, 0.24],
                false,
                [1.0, 1.0, 1.0, 0.88],
            ) {
                atmosphere.push(s);
            }
        }
        for fx in &world.fx_particles {
            let alpha = (1.0 - (fx.age / fx.max_age).powi(2)).clamp(0.0, 1.0);
            if let Some(s) = Self::make_sprite(
                world,
                fx.sprite,
                [fx.x, fx.y],
                [fx.size, fx.size],
                false,
                [1.0, 1.0, 1.0, alpha],
            ) {
                atmosphere.push(s);
            }
        }
        if world.near_elder() || world.active_action == ACTION_TALK {
            let bob = (world.elapsed * 5.0).sin() * 0.06;
            if let Some(s) = Self::make_sprite(
                world,
                world.bubble_sprite(),
                [world.elder_pos[0], world.elder_pos[1] - 2.15 + bob],
                [0.95, 0.84],
                false,
                [1.0, 1.0, 1.0, 0.96],
            ) {
                atmosphere.push(s);
            }
        }
        if world.active_action == ACTION_TALK {
            let box_cx = left + VIEW_W_TILES * 0.5;
            let box_cy = bottom - 1.75;
            let box_left = box_cx - 7.5;
            if let Some(s) = Self::make_sprite(
                world,
                "dialogue_box",
                [box_cx, box_cy],
                [15.0, 3.0],
                false,
                [1.0, 1.0, 1.0, 1.0],
            ) {
                atmosphere.push(s);
            }
            if let Some(s) = Self::make_sprite(
                world,
                world.elder_sprite(),
                [box_left + 1.48, box_cy + 0.06],
                [1.55, 1.78],
                false,
                [1.0, 1.0, 1.0, 1.0],
            ) {
                atmosphere.push(s);
            }
            let line_key = format!("dialogue_line_{}", world.talk_line);
            if let Some(s) = Self::make_cropped_sprite(
                world,
                &line_key,
                box_left + 2.95,
                box_cy + 0.10,
                [11.25, 1.125],
                world.dialogue_reveal(),
                [1.0, 1.0, 1.0, 1.0],
            ) {
                atmosphere.push(s);
            }
        }

        let frame = ObliqueFrame {
            clear_color: wgpu::Color {
                r: 0.14,
                g: 0.22,
                b: 0.11,
                a: 1.0,
            },
            cam_left: left,
            cam_top: top,
            cam_width: VIEW_W_TILES,
            cam_height: VIEW_H_TILES,
            ground,
            overlays,
            y_sorted,
            atmosphere,
        };
        self.engine.render(gpu, view, &frame)?;

        if world.is_dusk {
            let (modulate, lights) = world.collect_lights();
            self.lighting_pass
                .apply(
                    gpu,
                    view,
                    [left, top, VIEW_W_TILES, VIEW_H_TILES],
                    &modulate,
                    &lights,
                    None,
                )
                .map_err(|e| format!("lighting2d: {e}"))?;
        }

        let mut fx_cmds = Vec::with_capacity(64);
        if let Some(&dims) = self.engine.atlas_sizes().get(&world.fireflies_emitter.config.atlas) {
            if let Ok(cmds) = world.fireflies_emitter.emit_cmds(dims) {
                fx_cmds.extend(cmds);
            }
        }
        let hud_x = left + 0.35;
        let hud_y = top + 0.35;
        if let Some(s) = self.make_fx_sprite(
            world,
            "solid_white",
            [hud_x + 1.55, hud_y + 0.28],
            [3.3, 0.68],
            [0.10, 0.08, 0.07, 0.72],
        ) {
            fx_cmds.push(s);
        }
        if let Some(s) = self.make_fx_sprite(
            world,
            "crop_sprout",
            [hud_x + 0.30, hud_y + 0.28],
            [0.44, 0.44],
            [1.0, 1.0, 1.0, 1.0],
        ) {
            fx_cmds.push(s);
        }
        for (i, d) in [(world.seeds / 10).min(9), world.seeds % 10]
            .into_iter()
            .enumerate()
        {
            if let Some(s) = self.make_fx_sprite(
                world,
                &format!("digit_{d}"),
                [hud_x + 0.74 + i as f32 * 0.28, hud_y + 0.28],
                [0.32, 0.32],
                [1.0, 0.96, 0.82, 1.0],
            ) {
                fx_cmds.push(s);
            }
        }
        if let Some(s) = self.make_fx_sprite(
            world,
            "crop_ripe",
            [hud_x + 1.78, hud_y + 0.28],
            [0.46, 0.46],
            [1.0, 1.0, 1.0, 1.0],
        ) {
            fx_cmds.push(s);
        }
        for (i, d) in [(world.harvested / 10).min(9), world.harvested % 10]
            .into_iter()
            .enumerate()
        {
            if let Some(s) = self.make_fx_sprite(
                world,
                &format!("digit_{d}"),
                [hud_x + 2.22 + i as f32 * 0.28, hud_y + 0.28],
                [0.32, 0.32],
                [1.0, 0.96, 0.82, 1.0],
            ) {
                fx_cmds.push(s);
            }
        }
        if !fx_cmds.is_empty() {
            self.fx_pipeline
                .set_ortho_camera_with(gpu.queue(), left, right, bottom, top, world.elapsed);
            self.fx_pipeline
                .render_with(gpu.device(), gpu.queue(), view, &fx_cmds, self.engine.store())
                .map_err(|e| format!("fx render_with: {e}"))?;
        }
        Ok(())
    }
}
